class_name MovementController extends Node3D

signal arrived(position: Vector3)
signal movement_started
signal pathfinding_failed
## Emitted before `pathfinding_failed` when an order finds no way because the unit is still
## inside a building. Its way out goes on.
signal order_blocked_inside(target: Vector3)
## Emitted when the unit starts or stops being in motion (turning before a move included,
## waiting for a blocked cell not). A turn that only aims counts if the locomotor
## `steps_to_turn`. Unlike `movement_started` it also covers moves the
## controller issues itself, and every way of stopping. Listeners must not start a
## move: when one ends, the cell claims are released only after this.
signal motion_changed(in_motion: bool)
## A flying unit changed height between its rest position and cruise altitude.
signal flight_progress_changed(share: float)
signal dig_phase_changed(phase: DigPhase)
signal digging_started(climbing: bool)

enum State { IDLE, ROTATING, MOVING, WAIT, AT_GATE }
enum VerticalState { GROUND, ASCENDING, AIR, DESCENDING }
enum DigPhase { SURFACE, DIVING, UNDERGROUND, CLIMBING }

@export_group("Movement")
@export var move_speed: float = 8.0
@export var cell_radius: float = 1.0
@export var rotation_speed: float = 180.0
@export_range(1.0, 45.0) var rotation_angle_threshold: float = 5.0
@export_node_path("MeshInstance3D") var rotation_target_path: NodePath
@export var debug_show_path: bool = false
@export var locomotor: String = ""
@export var movement_zone: String = ""

const REPULSION_STRENGTH: float = 0.1

## A unit that turns on the spot after a moving target does so with steps from this speed
## on, in degrees per second. Below it the feet stay down.
const MIN_STEPPING_TURN_SPEED: float = 10.0

## For a crowd that fills all cells within RELOCATION_RADIUS.
const CROWD_RELOCATION_RADIUS: int = 12
## How far around a taken destination a free cell is searched, in cells. A jumpjet
## flies there, so it may go farther than a unit that has to find a way.
const RELOCATION_RADIUS: int = 4
const JUMPJET_RELOCATION_RADIUS: int = 12
## Search radius for a cell to come up on beside a large paved area.
const BURROW_EXIT_RADIUS: int = 12
## Taken landing places in a row after which a jumpjet ends its move in the air.
const MAX_LANDING_RETRIES: int = 5

## Timing thresholds in seconds, derived from the frame counts they replaced at 60 FPS.
## Delta-accumulated, so they stay frame-rate independent and scale with game speed.
const REPAIR_INTERVAL: float = 10.0 / 60.0
const WAIT_SCATTER_SECONDS: float = 15.0 / 60.0
const WAIT_MIN_SECONDS: float = 10.0 / 60.0
const WAIT_MAX_SECONDS: float = 25.0 / 60.0

## How long a unit stands before units that block its way, and how often it looks whether
## they have gone (the original's PathDelay=.01 minutes and its ten retries).
const PATH_RETRY_SECONDS: float = 0.6
const MAX_PATH_RETRIES: int = 10

static var _scattered_this_frame: Dictionary = {}
static var _last_physics_frame: int = -1

## Frame-scoped smoothed-height memo, shared across all controllers. Terrain is
## static within a physics frame, so the ~3 bilinear reads per unit per tick
## collapse to one read per half-cell bucket. Keyed by half-cell (1m) buckets;
## the cached value is the bucket-center height, so it is deterministic and
## order-independent. Cleared when the process frame advances or when the
## TerrainSystem height snapshot generation changes (grid re-init / direct
## vertex edits).
static var _frame_heights: Dictionary = {}
static var _frame_heights_frame: int = -1

static var _frame_heights_gen: int = -1

## Frame-scoped per-cell cache shared across all controllers: land type and the
## 3×3 avoidance hood for each cell touched by the movement hot path this frame.
## Terrain and occupancy are static within a physics frame, so units sharing a
## cell pay one dict fetch per cell per frame instead of once per unit per tick.
## Keyed by `CellUtil.cell_key(cell)`; cleared when the process frame advances or
## when the TerrainSystem height-snapshot generation changes (grid re-init).
static var _frame_cells: Dictionary = {}
static var _frame_cells_frame: int = -1

static var _frame_cells_gen: int = -1
## Grid-generation at the time `_frame_cells` was built. `SpatialHash.rebuild()`
## replaces the `_grid` arrays the hood references; bumping past this gen
## invalidates the cache so no unit scans a stale array holding freed-node
## entries (crushed infantry).
static var _frame_cells_grid_gen: int = -1
const CELL_KEY_OFFSET: int = 1024
## Surface level of an aircraft in the air. No cell has a surface there, so an
## aircraft overhead neither blocks a cell nor is steered around.
const AIR_LEVEL: int = 99
## Rings searched for a cell to land on when the ordered one is unsuitable.
const LANDING_SCAN_RADIUS: int = 8
## Height above the ground at which a landed aircraft comes to rest. Above 0 it
## hovers there, e.g. with a load on the hook.
var rest_height: float = 0.0:
    set(value):
        rest_height = value
        _idle_snapped = false
## Flight pose progress from rest (0) to cruise (1), driven by vertical travel.
var flight_progress: float = 0.0
## Replaces the check whether the aircraft may come down on a cell:
## func(cell: Vector2i) -> bool.
var landing_rule: Callable = Callable()
var _state: State = State.IDLE:
    set(value):
        var was_in_motion := is_in_motion()
        _state = value
        if value != State.WAIT:
            _path_retries = 0
        if is_in_motion() != was_in_motion:
            motion_changed.emit(is_in_motion())
var _vertical_state: VerticalState = VerticalState.GROUND
var _waypoints: PackedVector3Array = PackedVector3Array()
## Surface level of each waypoint, parallel to `_waypoints` (0 = ground, N = deck
## level). The unit's current surface level is derived from the segment it is on
## so Y is sampled from the deck while on a deck and from the ground beneath one.
var _waypoint_levels: PackedInt32Array = PackedInt32Array()
## Surface level the unit currently stands on / is stepping onto.
var _surface_level: int = 0
var _spline_t: float = 0.0
## Baked per-segment spline data: control points [p0,p1,p2,p3] and 3D length per
## segment, precomputed at path-build time so `_get_spline_pos`/`_get_spline_tangent`
## and the segment-length read index arrays instead of re-evaluating Catmull-Rom
## (and re-deriving control points) ~4x per unit per tick. `_baked_generation`
## guards against stale access when `_waypoints` is rebuilt.
var _baked_controls: Array = []
var _baked_seg_len: PackedFloat32Array = PackedFloat32Array()
var _path_generation: int = 0
var _baked_generation: int = -1
var _rotation_target: Node3D
var _parent: Node3D
var _wait_time: float = 0.0
var _wait_threshold: float = 1.0
var _repair_time: float = 0.0
## Where the current move was sent. A unit that finds the cell taken looks for another one
## around it, however often that happens, so it does not drift away.
var _ordered_cell: Vector2i = Vector2i.ZERO
## Above 0 while the unit stands in WAIT because units closed its way: the number of
## times it has looked. Its waypoints are still those of the closed way. Above
## MAX_PATH_RETRIES the order is over and the unit only moves to the middle of its cell.
var _path_retries: int = 0
## The cell that closed the way, as (x, y, level).
var _obstacle: Vector3i = Vector3i.ZERO
## Where the unit stands meanwhile.
var _stand_position: Vector3 = Vector3.ZERO
var _is_giving_way_up: bool = false
## The last closed cell ahead that turned out not to be in the way, and its path, as
## (x, y, path generation).
var _harmless_cell: Vector3i = Vector3i.MIN
var _speed_jitter: float = 1.0
var _rotation_yaw: float = 0.0

var _shares_cell: bool = false
var _stand_upright: bool = false
var _instant_turn: bool = false
var _organic_path: bool = false
var _steps_to_turn: bool = false
## Steps on the spot, see `Locomotor.steps_to_turn`. Goes on as long as `face_toward` is
## called and turns.
var _is_stepping: bool = false:
    set(value):
        var was_in_motion := is_in_motion()
        _is_stepping = value
        if is_in_motion() != was_in_motion:
            motion_changed.emit(is_in_motion())
## Whether `face_toward` was called since the last tick, the yaw it was last called with
## (NAN after a tick without a call), and how far that yaw has moved without a pause.
var _is_aiming: bool = false
var _aim_yaw: float = NAN
var _aim_drift: float = 0.0
var _crusher: bool = false
var _player_id: int = -1
var _assigned_slot: int = -1
var _sub_slot_position: Vector3 = Vector3.ZERO
var _has_sub_slot: bool = false
var _last_position: Vector3 = Vector3.ZERO
var _idle_snap_cell: Vector2i = Vector2i.ZERO
var _idle_snapped := false
var _veteran_speed_mult: float = 1.0
var _rules: GlobalRules = null
var _locomotor_data: Locomotor = null
var _hover_height: float = 0.0
var _jumpjet_air_height: float = 0.0
var _is_hover: bool = false
var _is_jumpjet: bool = false
var _is_subterranean: bool = false
var _dig_phase: DigPhase = DigPhase.SURFACE
var _dig_progress: float = 0.0
var _dig_origin: Transform3D = Transform3D.IDENTITY
var _resume_surface: bool = false
var _stopping_below: bool = false
var _is_fly: bool = false
var _flight_height: float = 0.0
var _moves_to_shroud: bool = true
var _landing_locomotor: Locomotor = null
## Terrain state in which the aircraft came to rest.
var _rest_generation: int = -1
var _hybrid_active: bool = false
var _land_on_arrival: bool = false
var _landing_retries: int = 0
## The current move leads to a place to fire from, see `_spiral_bounded`.
var _attack_approach: bool = false
## Exact-target move: destination stays put even when occupied (boarding a
## transport); the unit walks a straight final leg onto it and arrives instead
## of waiting for the cell to clear.
var _exact_target: bool = false
var _ice_cracking_weight: float = 2.0
var _weight: float = 1.0
## Raw `EntityData.speed` (TS leptons/frame) stashed by `configure()`. -1 means
## the controller was not configured (scene/editor/test), so `move_speed` keeps
## its export default.
var _speed_leptons: float = -1.0

## Ramp state for Accelerate/Decelerate flags
var _ramp_speed: float = 0.0
var _ramp_accel_rate: float = 0.0
var _ramp_decel_rate: float = 0.0


func configure(data: EntityData) -> void:
    locomotor = data.locomotor
    movement_zone = data.movement_zone
    rotation_speed = data.rotation_speed
    _speed_leptons = data.speed
    _flight_height = data.flight_level
    _moves_to_shroud = data.move_to_shroud
    _apply_speed()


## Resolves the unit's base `move_speed` from `EntityData.speed` (TS leptons
## per frame) through the GlobalRules conversion. Idempotent and called from
## both `configure()` (rules may not resolve yet) and `_ready()` (rules now
## known), so either call order leaves the converted value in force. May resolve
## and cache `_rules` itself when called before `_ready()`. A bare controller
## that was never configured keeps its export default.
func _apply_speed() -> void:
    if _speed_leptons < 0.0:
        return
    if not _rules:
        _rules = GlobalRules.get_current()
    if _rules:
        move_speed = _rules.speed_to_units_per_second(_speed_leptons)


## Slews the entity body toward a world position without touching waypoints or
## emitting movement signals. Returns true when the body faces the target
## within rotation_angle_threshold. Instant-turn locomotors snap and align
## in the same call.
func face_toward(target_pos: Vector3, delta: float) -> bool:
    if not is_instance_valid(_parent):
        return false
    var to_target := target_pos - _parent.global_position
    to_target.y = 0.0
    if to_target.length_squared() < 0.001:
        return true
    var desired_yaw := atan2(-to_target.x, -to_target.z)
    if _instant_turn:
        _rotation_yaw = desired_yaw
        _apply_facing(Vector3(-sin(desired_yaw), 0.0, -cos(desired_yaw)))
        return true
    var step := deg_to_rad(rotation_speed) * delta
    var tolerance := maxf(step, deg_to_rad(rotation_angle_threshold))
    var is_aligned := absf(angle_difference(_rotation_yaw, desired_yaw)) <= tolerance
    if _steps_to_turn:
        _update_stepping(desired_yaw, is_aligned, delta)
    if is_aligned:
        _rotation_yaw = desired_yaw
        _apply_facing(Vector3(-sin(desired_yaw), 0.0, -cos(desired_yaw)))
        return true
    _rotation_yaw += signf(angle_difference(_rotation_yaw, desired_yaw)) * step
    _apply_facing(Vector3(-sin(_rotation_yaw), 0.0, -cos(_rotation_yaw)))
    return false


## Decides whether the unit steps on the spot while `face_toward` turns it. A turn of a few
## degrees needs no step, and after a moving target the steps go on without a break, so
## the legs do not twitch.
func _update_stepping(desired_yaw: float, is_aligned: bool, delta: float) -> void:
    var drift := 0.0 if is_nan(_aim_yaw) else angle_difference(_aim_yaw, desired_yaw)
    var is_following := absf(drift) > deg_to_rad(MIN_STEPPING_TURN_SPEED) * delta
    _aim_drift = _aim_drift + drift if is_following else 0.0
    _aim_yaw = desired_yaw
    _is_aiming = true
    _is_stepping = (
        not is_aligned
        or (
            is_following
            and (_is_stepping or absf(_aim_drift) > deg_to_rad(rotation_angle_threshold))
        )
    )


func _ready() -> void:
    _parent = get_parent() as Node3D
    debug_show_path = OS.is_debug_build() and (debug_show_path or DebugVisualizer.enabled)
    _resolve_rotation_target()
    _speed_jitter = randf_range(0.95, 1.0)
    _wait_threshold = randf_range(WAIT_MIN_SECONDS, WAIT_MAX_SECONDS)
    _rules = GlobalRules.get_current()
    var stats := _parent.get_node_or_null("StatsComponent") as StatsComponent
    if stats:
        _crusher = stats.crusher
        _player_id = stats.player_id
        _weight = stats.weight
        _veteran_speed_mult = _get_veteran_speed_mult(stats.veteran_level)
    _resolve_locomotor()
    _apply_speed()


func _exit_tree() -> void:
    if debug_show_path:
        DebugVisualizer.clear_path(get_path())


func _notification(what: int) -> void:
    # Lifted by a carryall in the middle of a turn: no tick comes that could end the steps.
    if what == NOTIFICATION_DISABLED and _is_stepping:
        _is_stepping = false


func _resolve_locomotor() -> void:
    if not _rules or locomotor.is_empty():
        return
    var data: Locomotor = _rules.get_locomotor(locomotor)
    if data == null:
        push_error(LogText.clean("[MovementController] Unknown locomotor: %s" % locomotor))
        return
    apply_locomotor(data, _rules)


## Mirrors a Locomotor resource onto this controller. Public so tests can build a
## controller from the same resource production uses instead of hand-setting the
## mirrored flags. Resolves rules from the argument, then the cached rules, then
## the active game.
func apply_locomotor(data: Locomotor, rules: GlobalRules = null) -> void:
    _locomotor_data = data
    if data == null:
        return
    var resolved_rules: GlobalRules = rules if rules != null else _rules
    if resolved_rules == null:
        resolved_rules = GlobalRules.get_current()
    _is_hover = data.is_hover
    _is_jumpjet = data.is_jumpjet
    _is_subterranean = data.is_subterranean
    _is_fly = data.is_fly
    if _is_fly and resolved_rules:
        _landing_locomotor = resolved_rules.get_locomotor(data.landing_locomotor)
        if _flight_height <= 0.0:
            _flight_height = resolved_rules.flight_level * (CellUtil.CELL_SIZE / 256.0)
    if data.hover_height_override > 0.0:
        _hover_height = data.hover_height_override
    elif resolved_rules:
        _hover_height = float(resolved_rules.hover_height) * (CellUtil.CELL_SIZE / 256.0)
    else:
        _hover_height = 0.0
    _jumpjet_air_height = data.jumpjet_target_height * TerrainSystem.HEIGHT_STEP
    if resolved_rules:
        _ice_cracking_weight = resolved_rules.ice_cracking_weight
    _shares_cell = data.shares_cell
    _stand_upright = data.stand_upright
    _instant_turn = data.instant_turn
    _organic_path = data.organic_path
    _steps_to_turn = data.steps_to_turn


func get_locomotor_data() -> Locomotor:
    return _locomotor_data


func shares_cell() -> bool:
    return _shares_cell


func _get_veteran_speed_mult(veteran_level: int) -> float:
    if veteran_level <= 0:
        return 1.0
    if not _rules:
        return 1.0
    return _rules.get_veteran_speed_multiplier(veteran_level)


func _slope_coefficient() -> float:
    if not _locomotor_data or _is_hover:
        return 1.0
    var uphill: float = _locomotor_data.uphill_factor
    var downhill: float = _locomotor_data.downhill_factor
    if is_equal_approx(uphill, 1.0) and is_equal_approx(downhill, 1.0):
        return 1.0
    if _waypoints.size() < 2:
        return 1.0
    var seg := _spline_segment()
    var next_idx := mini(seg + 1, _waypoints.size() - 1)
    var probe := CellUtil.cell_to_world(CellUtil.world_to_cell(_waypoints[next_idx]))
    var height_ahead := _memoized_smooth_height(probe)
    var height_now := _memoized_smooth_height(_parent.global_position)
    var grade := height_ahead - height_now
    if absf(grade) < 0.05:
        return 1.0
    return uphill if grade > 0.0 else downhill


func _terrain_speed_factor() -> float:
    if not _locomotor_data or _locomotor_data.is_fly:
        return 1.0
    if _is_jumpjet and _vertical_state != VerticalState.GROUND:
        return 1.0
    var cell := CellUtil.world_to_cell(_parent.global_position)
    if _surface_level > 0:
        # On a deck the terrain figure is skipped: the deck is passed/costed from
        # the land its cell resolves (Road for a road lane, Railroad for a rail
        # middle lane), falling back to Road when the locomotor lacks that row.
        # Bypasses the frame-scoped land cache, which is level-0 keyed.
        # ponytail: deck traffic is rare; fold level into the frame cache only if
        # profiling flags it.
        var deck_land: String = TerrainSystem.get_land_type(cell, _surface_level)
        return _locomotor_data.get_speed_multiplier(_deck_land_row(deck_land))
    return _locomotor_data.get_speed_multiplier(_frame_cell_land(cell))


## Land row a deck surface resolves to for this locomotor's speed: the deck's own
## resolved land when declared, otherwise Road.
func _deck_land_row(deck_land: String) -> String:
    if _locomotor_data.terrain_speeds.has(deck_land):
        return deck_land
    return "road"


func _is_floating() -> bool:
    if _is_hover:
        return true
    return _is_jumpjet and _vertical_state != VerticalState.GROUND


## Frame-scoped smoothed terrain height. Terrain is static within a physics
## frame, so the ~3 `get_height_at_world_smooth` reads per unit per tick
## collapse to one corner-array fetch per cell. The per-cell corner heights are
## cached, then bilinear-interpolated at the exact query position — bit-identical
## to `get_height_at_world_smooth` (no bucket quantization). Unit-independent
## only — the 3x3 avoidance scan stays live per-unit (it reads dynamic neighbor
## positions).
func _ensure_frame_caches_valid() -> void:
    var frame := Engine.get_process_frames()
    var gen: int = TerrainSystem.height_snapshot_generation
    if frame != _frame_heights_frame or gen != _frame_heights_gen:
        _frame_heights.clear()
        _frame_heights_frame = frame
        _frame_heights_gen = gen
    var grid_gen: int = SpatialHash.instance.grid_generation if SpatialHash.instance else -1
    if frame != _frame_cells_frame or gen != _frame_cells_gen or grid_gen != _frame_cells_grid_gen:
        _frame_cells.clear()
        _frame_cells_frame = frame
        _frame_cells_gen = gen
        _frame_cells_grid_gen = grid_gen


## Frame-scoped land type for a cell. Terrain land type is static within a
## physics frame (resource-registry flips land at most at growth/harvest
## boundaries), so the painted-overlay + resource-registry dict reads collapse to
## one per cell per frame for all units on that cell.
func _frame_cell_land(cell: Vector2i) -> String:
    var entry := _frame_cell_entry(cell)
    if not entry.has("land"):
        entry["land"] = TerrainSystem.get_land_type(cell)
    return entry["land"]


## Frame-scoped 3×3 avoidance hood for a cell: the 9 `SpatialHash.get_entries`
## lists around `cell`, fetched once per cell per frame. Units sharing a cell
## read the same hood, and empty neighbor cells answer from the cached empty
## array — no per-unit `get_entries` burst. The cached lists are only read by
## the avoidance scan (never mutated), so sharing them is safe.
func _frame_hood(cell: Vector2i) -> Array:
    var entry := _frame_cell_entry(cell)
    if not entry.has("hood"):
        var hood := []
        hood.resize(9)
        for dx in range(-1, 2):
            for dz in range(-1, 2):
                var entries: Array = SpatialHash.instance.get_entries(cell + Vector2i(dx, dz))
                hood[(dx + 1) * 3 + (dz + 1)] = entries
        entry["hood"] = hood
    return entry["hood"]


func _frame_cell_entry(cell: Vector2i) -> Dictionary:
    _ensure_frame_caches_valid()
    var key := CellUtil.cell_key(cell)
    var entry: Dictionary = _frame_cells.get(key, {})
    if entry.is_empty():
        entry = {}
        _frame_cells[key] = entry
    return entry


## Bridge deck Y at a world position for the unit's current surface level, or NAN
## when the unit's level has no deck there. Kept allocation-free (Vector2i/int
## only) for the movement hot path; callers test with `is_nan`.
func _bridge_deck_height(pos: Vector3) -> float:
    if SpatialHash.instance == null or _surface_level <= 0:
        return NAN
    var cell := CellUtil.world_to_cell(pos)
    if not SpatialHash.instance.has_bridge_on_cell(cell, _surface_level):
        return NAN
    return TerrainSystem.get_cell_surface_height(cell, _surface_level)


func _memoized_smooth_height(pos: Vector3) -> float:
    var deck := _bridge_deck_height(pos)
    if not is_nan(deck):
        return deck
    _ensure_frame_caches_valid()
    var center: float = float(TerrainSystem.grid_cells.x + TerrainSystem.grid_cells.y) * 0.5
    var vx: float = pos.x / CellUtil.CELL_SIZE + center
    var vz: float = pos.z / CellUtil.CELL_SIZE + center
    var x0 := floori(vx)
    var z0 := floori(vz)
    var key := (x0 + CELL_KEY_OFFSET) << 16 | (z0 + CELL_KEY_OFFSET) & 0xFFFF
    var corners: Array = _frame_heights.get(key, [])
    if corners.is_empty():
        corners = TerrainSystem.get_cell_snapshot_corners_raw(Vector2i(x0, z0))
        _frame_heights[key] = corners
    if corners.is_empty():
        # Out-of-diamond cell: fall back to the live query for the exact height.
        return TerrainSystem.get_height_at_world_smooth(pos)
    var fx: float = vx - float(x0)
    var fz: float = vz - float(z0)
    var h00: float = float(corners[0])
    var h10: float = float(corners[1])
    var h01: float = float(corners[2])
    var h11: float = float(corners[3])
    var h0: float = h00 + (h10 - h00) * fx
    var h1: float = h01 + (h11 - h01) * fx
    return (h0 + (h1 - h0) * fz) * TerrainSystem.HEIGHT_STEP


## Frame-scoped terrain normal at a world position. Reuses the same per-cell
## corner-array fetch as `_memoized_smooth_height` (same cell key, same
## `_frame_heights` store), so a unit's snap and facing read the corners once per
## frame per cell. Computes the same cross-product normal as
## `TerrainSystem.get_normal_at_world` (same raw corners, same `edge_z.cross(
## edge_x)` ordering, same `HEIGHT_STEP` scaling) — bit-identical output.
func _memoized_normal(pos: Vector3) -> Vector3:
    _ensure_frame_caches_valid()
    var center: float = float(TerrainSystem.grid_cells.x + TerrainSystem.grid_cells.y) * 0.5
    var vx: float = pos.x / CellUtil.CELL_SIZE + center
    var vz: float = pos.z / CellUtil.CELL_SIZE + center
    var x0 := floori(vx)
    var z0 := floori(vz)
    var key := (x0 + CELL_KEY_OFFSET) << 16 | (z0 + CELL_KEY_OFFSET) & 0xFFFF
    var corners: Array = _frame_heights.get(key, [])
    if corners.is_empty():
        corners = TerrainSystem.get_cell_snapshot_corners_raw(Vector2i(x0, z0))
        _frame_heights[key] = corners
    if corners.is_empty():
        # Out-of-diamond cell: fall back to the live query for the exact normal.
        return TerrainSystem.get_normal_at_world(pos).normalized()
    var h00: float = float(corners[0]) * TerrainSystem.HEIGHT_STEP
    var h10: float = float(corners[1]) * TerrainSystem.HEIGHT_STEP
    var h01: float = float(corners[2]) * TerrainSystem.HEIGHT_STEP
    var edge_x := Vector3(CellUtil.CELL_SIZE, h10 - h00, 0.0)
    var edge_z := Vector3(0.0, h01 - h00, CellUtil.CELL_SIZE)
    return edge_z.cross(edge_x).normalized()


## Split factor while a jumpjet vertically transitions (ascend/descend) at the
## same time as moving forward: each axis gets 50% of move_speed. Pure vertical
## transitions (idle landing) keep full speed.
func _vertical_split_factor() -> float:
    if not _is_jumpjet:
        return 1.0
    if _vertical_state != VerticalState.ASCENDING and _vertical_state != VerticalState.DESCENDING:
        return 1.0
    if _state == State.IDLE:
        return 1.0
    return 0.5


## True while the unit is off the ground: a jumpjet in the air or an aircraft that
## has not come down.
func is_airborne() -> bool:
    return _surface_level == AIR_LEVEL or is_airborne_jumpjet()


## True while a subterranean unit travels below the surface.
func is_underground() -> bool:
    return _is_subterranean and _hybrid_active and _state != State.IDLE


func get_dig_phase() -> DigPhase:
    return _dig_phase


## Only the fully submerged part of a journey hides the model.
func is_submerged() -> bool:
    return _dig_phase == DigPhase.UNDERGROUND


## Local offset of the model. Selection and orders keep the unit's ground position.
func dig_transform() -> Transform3D:
    if _dig_phase == DigPhase.SURFACE:
        return Transform3D.IDENTITY
    var depth: float = _locomotor_data.subterranean_depth
    if is_submerged():
        return Transform3D(Basis.IDENTITY, Vector3.DOWN * depth)
    var climbs: bool = _dig_phase == DigPhase.CLIMBING
    var end: Vector3 = Vector3.ZERO if climbs else Vector3.DOWN * depth
    var progress: float = smoothstep(0.0, 1.0, _dig_progress)
    var pitch: float = deg_to_rad(_locomotor_data.subterranean_pitch_degrees)
    # Reverse an interrupted transition from its current pose, with a shallower arc.
    var travel: float = (end.y - _dig_origin.origin.y) / maxf(depth, 0.001)
    var angle: float = pitch * sin(PI * _dig_progress) * travel
    var base: Basis = _dig_origin.basis.slerp(Basis.IDENTITY, progress)
    return Transform3D(base.rotated(Vector3.RIGHT, angle), _dig_origin.origin.lerp(end, progress))


## Whether the ground lets the unit come up on `cell` and dig in where it is now.
func _can_burrow_to(cell: Vector2i) -> bool:
    if not TerrainSystem.allows_burrowing(cell):
        return false
    var from := CellUtil.world_to_cell(_parent.global_position)
    return is_underground() or TerrainSystem.allows_burrowing(from)


func _burrow_exit_blocked(cell: Vector2i) -> bool:
    return (
        not BoundsSystem.is_in_order_area(cell)
        or not TerrainSystem.allows_burrowing(cell)
        or _is_no_place_to_stay(cell, 0)
        or not Pathfinder._is_terrain_passable(
            _locomotor_data, TerrainSystem.get_land_type(cell), cell
        )
    )


## Nearest free cell on which the ground lets the unit come up; `cell` when there is none.
func _find_burrow_exit(cell: Vector2i) -> Vector2i:
    return CellUtil.spiral_first_free(cell, BURROW_EXIT_RADIUS, _burrow_exit_blocked)


func _set_dig_phase(phase: DigPhase) -> void:
    if _dig_phase == phase:
        return
    _dig_origin = dig_transform()
    _dig_phase = phase
    _dig_progress = 0.0
    dig_phase_changed.emit(phase)
    if phase == DigPhase.DIVING or phase == DigPhase.CLIMBING:
        digging_started.emit(phase == DigPhase.CLIMBING)


func _start_dig() -> void:
    _resume_surface = false
    _state = State.MOVING
    if _dig_phase == DigPhase.SURFACE:
        release_sub_slot()
    if not is_submerged():
        _set_dig_phase(DigPhase.DIVING)


## A unit ordered up into a live fence must touch it. Never choose that fence as a
## substitute exit when looking for open ground.
func _can_climb(cell: Vector2i) -> bool:
    var barrier: EnergyBarrierComponent = SpatialHash.instance.get_energy_barrier(cell)
    if barrier and barrier.is_on and TerrainSystem.allows_burrowing(cell):
        return true
    return not _burrow_exit_blocked(cell)


## Ground can become paved or occupied at any time, even while the nose is coming up.
## Stay below and retry if the entire search area is closed.
func _try_climb() -> void:
    var cell: Vector2i = CellUtil.world_to_cell(_parent.global_position)
    if _can_climb(cell):
        _set_dig_phase(DigPhase.CLIMBING)
        return
    var exit: Vector2i = _find_burrow_exit(cell)
    _exact_target = false
    _ordered_cell = exit
    _set_straight_path(CellUtil.cell_to_world(exit))
    _start_dig()
    _wait_time = PATH_RETRY_SECONDS if exit == cell else 0.0


func _tick_dig(delta: float) -> void:
    if is_submerged():
        _travel_below(delta)
        return
    var climbs: bool = _dig_phase == DigPhase.CLIMBING
    var cell: Vector2i = CellUtil.world_to_cell(_parent.global_position)
    if climbs and not _can_climb(cell):
        _try_climb()
        return
    if not climbs:
        face_toward(_waypoints[-1], delta)
    var duration: float = (
        _locomotor_data.subterranean_climb_seconds
        if climbs
        else _locomotor_data.subterranean_dive_seconds
    )
    _dig_progress = minf(1.0, _dig_progress + delta / maxf(duration, 0.001))
    if not is_equal_approx(_dig_progress, 1.0):
        return
    if not climbs:
        _set_dig_phase(DigPhase.UNDERGROUND)
        return
    _hybrid_active = false
    _set_dig_phase(DigPhase.SURFACE)
    _touch_energy_barrier()
    if _resume_surface:
        _resume_surface = false
    elif _stopping_below:
        _finish_stop()
    else:
        _end_move(cell, true)


## Travel directly below obstacles. No terrain speed, steering, ice or crushing effects.
func _travel_below(delta: float) -> void:
    if _wait_time > 0.0:
        _wait_time -= delta
        if _wait_time <= 0.0:
            _try_climb()
        return
    var direction: Vector3 = _waypoints[-1] - _parent.global_position
    direction.y = 0.0
    var distance: float = direction.length()
    var step: float = move_speed * _speed_jitter * _veteran_speed_mult * delta
    if distance > 0.001:
        _rotation_yaw = atan2(-direction.x, -direction.z)
        _apply_facing(direction)
    _parent.global_position += direction.limit_length(step)
    _parent.global_position.y = TerrainSystem.get_height_at_world_smooth(_parent.global_position)
    _last_position = _parent.global_position
    if distance <= step:
        _spline_t = 1.0
        _try_climb()


func is_airborne_jumpjet() -> bool:
    return _is_jumpjet and _vertical_state != VerticalState.GROUND


## True for movers that should not produce ground cell-entry offers: aircraft
## (fly locomotors) and airborne jumpjets.
func is_flying_mover() -> bool:
    return (_locomotor_data != null and _locomotor_data.is_fly) or is_airborne_jumpjet()


func _num_segments() -> int:
    return maxi(0, _waypoints.size() - 1)


func is_moving() -> bool:
    return _state != State.IDLE


func is_in_motion() -> bool:
    return _state == State.MOVING or _state == State.ROTATING or _is_stepping


func is_idle() -> bool:
    return _state == State.IDLE


func get_state() -> State:
    return _state


func get_surface_level() -> int:
    return _surface_level


func is_exact_move() -> bool:
    return _exact_target


func has_sub_slot() -> bool:
    return _has_sub_slot


func get_sub_slot_position() -> Vector3:
    return _sub_slot_position


func is_waiting() -> bool:
    return _state == State.WAIT


func get_assigned_slot() -> int:
    return _assigned_slot


## Books a sub-slot for `cell` at `level` (default current surface) and moves the
## parent onto it. Returns false when no slot is free.
func place_at_sub_slot(cell: Vector2i, level: int = -1) -> bool:
    _assign_sub_slot_at_cell(cell, level)
    if not _has_sub_slot:
        return false
    _parent.global_position = _sub_slot_position
    return true


## Drops the current booking and every CellReservation claim held by the parent.
func release_sub_slot() -> void:
    _has_sub_slot = false
    CellReservation.instance.release_all(_parent)


## Test entry: advances the controller as a physics tick would.
func tick(delta: float) -> void:
    _physics_process(delta)


func stop() -> void:
    if _is_fly and _state != State.IDLE:
        _stop_flight()
        return
    if _state == State.IDLE:
        return
    if is_underground():
        if not _stopping_below:
            _stopping_below = true
            _resume_surface = false
            _set_straight_path(_parent.global_position)
            _try_climb()
        return
    # A stopped unit no longer boards, so it cannot stay in a taken cell.
    _exact_target = false
    if _state != State.MOVING:
        _stop_here()
    else:
        var seg := _spline_segment()
        var next_idx := mini(seg + 1, _waypoints.size() - 1)
        var next_waypoint := _waypoints[next_idx]
        if _shares_cell and not (_is_jumpjet and _vertical_state != VerticalState.GROUND):
            var current_cell := CellUtil.world_to_cell(_parent.global_position)
            _assign_sub_slot_at_cell(current_cell)
            if _has_sub_slot:
                next_waypoint = _sub_slot_position
            else:
                var free_cell := CellUtil.spiral_first_free(current_cell, 3, _is_cell_occupied)
                _assign_sub_slot_at_cell(free_cell)
                if _has_sub_slot:
                    next_waypoint = _sub_slot_position
                else:
                    next_waypoint = CellUtil.cell_to_world(free_cell)
        else:
            var to_next := next_waypoint - _parent.global_position
            to_next.y = 0.0
            if to_next.length() > CellUtil.CELL_SIZE:
                var candidate := _parent.global_position + to_next.limit_length(CellUtil.CELL_SIZE)
                var candidate_cell := CellUtil.world_to_cell(candidate)
                var current_cell := CellUtil.world_to_cell(_parent.global_position)
                if candidate_cell != current_cell:
                    next_waypoint = CellUtil.cell_to_world(candidate_cell)
            if _shut_gate_at(next_waypoint) != null:
                _stop_here()
                return
        _ordered_cell = CellUtil.world_to_cell(next_waypoint)
        _set_straight_path(next_waypoint)


## Ends the move on the spot. Where another unit is, this one waits as if it had arrived:
## it rests here when the other one goes, or else on the nearest free cell.
func _stop_here() -> void:
    var cell := CellUtil.world_to_cell(_parent.global_position)
    if is_flying_mover() or _is_in_building() or not _is_destination_taken(cell):
        _finish_stop()
        return
    if _shares_cell:
        _assign_sub_slot_at_cell(cell)
    _hybrid_active = false
    _land_on_arrival = false
    _ordered_cell = cell
    _set_straight_path(CellUtil.cell_to_world(cell))
    _wait_time = 0.0
    _path_retries = 0
    _state = State.WAIT


func _set_straight_path(target: Vector3) -> void:
    _waypoints = PackedVector3Array([_parent.global_position, target])
    _waypoint_levels = PackedInt32Array([_surface_level, _surface_level])
    _spline_t = 0.0
    _bake_spline()


func _finish_stop() -> void:
    _waypoints = PackedVector3Array()
    _waypoint_levels = PackedInt32Array()
    _spline_t = 0.0
    _bake_spline()
    _land_on_arrival = false
    _end_move(CellUtil.world_to_cell(_parent.global_position), false)


## Shared arrival tail for stop, moving arrival, and wait arrival. `announce`
## distinguishes a completed move (trigger offer + arrived signal) from a stop.
func _end_move(release_cell: Vector2i, announce: bool) -> void:
    _has_sub_slot = false
    _hybrid_active = false
    _landing_retries = 0
    _ramp_speed = 0.0
    _state = State.IDLE
    _idle_snapped = false
    SpatialHash.instance.release_cell(release_cell, _surface_level)
    # An aircraft keeps its landing place until its next flight.
    if not _is_fly:
        CellReservation.instance.release_all(_parent)
    if debug_show_path:
        DebugVisualizer.clear_path(get_path())
    if not announce:
        return
    if TriggerEngine.is_armed() and not is_flying_mover():
        TriggerEngine.offer(1, {"cell": CellUtil.world_to_cell(_parent.global_position)})
    arrived.emit(_parent.global_position)


## Cancels an airborne jumpjet's current move without losing its air zone, so a
## new order (e.g. an attack) resumes from the air instead of landing first.
func cancel_move_retain_vertical() -> void:
    if not is_airborne_jumpjet():
        return
    if _state != State.IDLE:
        _finish_stop()


## Plain path move.
func move_to(target: Vector3) -> void:
    _set_target_position(target)


## Bounded player order: relocations stay inside the visible order area and the
## player's path-cost cache / terrain source / destination level are used.
func player_move(
    target: Vector3,
    cost_cache: Pathfinder.PathCostCache,
    terrain: Node,
    end_level: int = 0,
) -> void:
    _set_target_position(target, false, false, false, cost_cache, terrain, true, false, end_level)


## Production-exit move: building footprints may be unblocked for the exit path.
func exit_move(target: Vector3) -> void:
    _set_target_position(target, true)


## Combat approach: a jumpjet keeps its current vertical zone.
func approach(target: Vector3) -> void:
    _set_target_position(target, false, true)


## Boarding move: the occupied destination is kept and arrival fires on it.
func board(target: Vector3) -> void:
    _set_target_position(target, false, false, false, null, null, false, true)


## Return to a held position on its surface level (guard area). Silent like a
## re-target: `movement_started` would read as a new order and end the stance.
func return_to(target: Vector3, end_level: int) -> void:
    _retarget(target, false, end_level)


## Makes way for another unit. Silent, so that an attack order or a guard stance goes on.
func step_aside(cell: Vector2i) -> void:
    _retarget(CellUtil.cell_to_world(cell), is_airborne_jumpjet())


## Re-target issued by this controller itself (repair, blocked-arrival settle,
## wait scatter, scatter, nudge). Does not emit `movement_started`.
func _retarget(target: Vector3, keep_zone: bool = false, end_level: int = -1) -> void:
    _set_target_position(target, false, keep_zone, true, null, null, false, false, end_level)


## `internal` marks re-targets issued by this controller itself (repair,
## blocked-arrival settle, wait scatter, nudges) rather than new player orders;
## those do not emit `movement_started`. `end_level` is the destination's surface
## level; -1 keeps the unit on its current surface where the cell has one.
func _set_target_position(
    target: Vector3,
    unblock_buildings: bool = false,
    keep_zone: bool = false,
    internal: bool = false,
    cost_cache: Pathfinder.PathCostCache = null,
    terrain: Node = null,
    bounded: bool = false,
    exact_target: bool = false,
    end_level: int = -1,
) -> void:
    _exact_target = exact_target
    if not internal:
        _landing_retries = 0
    # A re-target goes on with the approach unless it is one that lands.
    _attack_approach = keep_zone and (_attack_approach or not internal)
    if (
        is_nan(target.x)
        or is_nan(target.y)
        or is_nan(target.z)
        or not is_finite(target.x)
        or not is_finite(target.y)
        or not is_finite(target.z)
    ):
        printerr("[MovementController] Ignoring invalid target position: ", target)
        return

    var target_cell := CellUtil.world_to_cell(target)
    if end_level < 0:
        end_level = _level_on_cell(target_cell)

    if _is_fly:
        _set_flight_target(target, exact_target or keep_zone, bounded, internal)
        return

    # Jumpjet flight decision before any ground booking: fly when airborne,
    # when attacking from the air, or when the target is far; otherwise walk
    # on the ground like infantry (default zone GROUND).
    var fly_move := false
    if _is_jumpjet and _locomotor_data:
        if keep_zone:
            fly_move = _vertical_state != VerticalState.GROUND
            # A grounded jumpjet ordered far still takes off even when the
            # caller asked to keep the zone (e.g. combat approach to a distant
            # target), matching the normal-move fly-when-far rule.
            if not fly_move and _locomotor_data.jumpjet_fly_distance > 0.0:
                var fly_dist := _ground_distance(_parent.global_position, target)
                fly_move = fly_dist > _locomotor_data.jumpjet_fly_distance
        elif _vertical_state != VerticalState.GROUND:
            fly_move = true
        else:
            var fly_dist := _ground_distance(_parent.global_position, target)
            var fly_threshold: float = _locomotor_data.jumpjet_fly_distance
            fly_move = fly_threshold > 0.0 and fly_dist > fly_threshold

    # A new path of the same move may already lead to a cell beside the ordered one.
    var is_new_move := (
        not internal
        or not is_moving()
        or target_cell != CellUtil.world_to_cell(get_target_position())
    )
    if is_new_move:
        _ordered_cell = target_cell
    var ordered_cell := _ordered_cell

    var path: PackedVector3Array
    var path_levels: PackedInt32Array = PackedInt32Array()
    var blocked: Dictionary = {}
    var hybrid_fallback := false

    if fly_move:
        # Air move: straight line to the target, no path-cell booking. When the
        # move will land (not keep_zone), reserve a sub-slot at the landing cell
        # so the jumpjet descends onto a sub-slot instead of the cell center.
        _has_sub_slot = false
        hybrid_fallback = true
        if _shares_cell and not keep_zone:
            # Never fly into an occupied landing cell: relocate up front, like
            # the ground branch, before booking so arrival is clean.
            if _is_destination_unusable(target_cell, end_level):
                var free := _find_landing_cell(target_cell, bounded, end_level)
                target = CellUtil.cell_to_world(free)
                target_cell = free
            _assign_sub_slot_at_cell(target_cell, end_level)
            if not _has_sub_slot:
                var free_cell := _find_nearest_free_sub_slot_cell(target_cell, bounded, end_level)
                _assign_sub_slot_at_cell(free_cell, end_level)
                if _has_sub_slot:
                    target = _sub_slot_position
            else:
                target = _sub_slot_position
        # `target` is the exact stop position (clamped attack approach) or the
        # booked landing sub-slot; both are single straight-line fly segments.
        path = PackedVector3Array([target])
        path_levels = PackedInt32Array([end_level])
    else:
        # Ground move: normal infantry booking, then walk pathfinding.
        # Exact-target moves (boarding) keep the occupied destination and walk
        # a straight final leg onto it instead of relocating.
        # A jumpjet's attack approach may stop over water: it ends in the air there.
        var lands := _is_jumpjet and not keep_zone
        if not exact_target and lands and _is_destination_unusable(target_cell, end_level):
            var free := _find_landing_cell(target_cell, bounded, end_level)
            target = CellUtil.cell_to_world(free)
            target_cell = free
        elif not exact_target and _is_destination_lost(target_cell, end_level, is_new_move):
            var free := _find_nearest_free_idle_cell(_ordered_cell, bounded, end_level)
            target = CellUtil.cell_to_world(free)
            target_cell = free
        if _shares_cell:
            _assign_sub_slot_at_cell(target_cell, end_level)
            if not _has_sub_slot:
                var free_cell := _find_nearest_free_sub_slot_cell(target_cell, bounded, end_level)
                _assign_sub_slot_at_cell(free_cell, end_level)
                target_cell = free_cell
                if _has_sub_slot:
                    target = _sub_slot_position
            else:
                target = _sub_slot_position

        blocked = _build_blocked_cells(unblock_buildings)
        var routed: Dictionary = _greedy_or_search_path(
            target, target_cell, blocked, unblock_buildings, cost_cache, terrain, end_level
        )
        path = routed["path"]
        path_levels = routed["levels"]
        var way_end := CellUtil.world_to_cell(
            _parent.global_position if path.is_empty() else path[-1]
        )
        if (
            not exact_target
            and way_end != target_cell
            and _can_go_to_ordered_cell(target_cell, end_level, blocked)
        ):
            # A search has a limit, and this cell may lie just beyond it: behind a wall the
            # cell on the side of the unit has the longest way round. The unit can also look
            # for its place once it gets to the ordered cell.
            routed = _greedy_or_search_path(
                CellUtil.cell_to_world(_ordered_cell),
                _ordered_cell,
                blocked,
                unblock_buildings,
                cost_cache,
                terrain,
                end_level,
                0
            )
            var way: PackedVector3Array = routed["path"]
            if not way.is_empty() and CellUtil.world_to_cell(way[-1]) == _ordered_cell:
                path = way
                path_levels = routed["levels"]
                target_cell = _ordered_cell
                target = CellUtil.cell_to_world(target_cell)
                if _shares_cell:
                    _assign_sub_slot_at_cell(target_cell, end_level)
        if (
            path.is_empty()
            and not _shares_cell
            and target_cell == CellUtil.world_to_cell(_parent.global_position)
            and end_level == _surface_level
        ):
            # Already on the destination cell: there is no path to walk, but the
            # order is reachable. Settle onto the cell and arrive instead of
            # reporting a path failure (a harvester told to dock while standing
            # on the dock cell would otherwise retry forever).
            path = PackedVector3Array([target])
            path_levels = PackedInt32Array([end_level])
        if exact_target and not path.is_empty():
            var last_cell := CellUtil.world_to_cell(path[path.size() - 1])
            # Straight final leg onto the occupied destination (the APC) —
            # skipped when that cell is water: the walker stops at the shore
            # cell and still boards via the arrival range check.
            if last_cell != target_cell and TerrainSystem.get_land_type(target_cell) != "water":
                path.append(target)
                path_levels.append(end_level)

        if _is_jumpjet and _locomotor_data:
            if path.is_empty():
                var same_cell := (
                    CellUtil.world_to_cell(_parent.global_position)
                    == CellUtil.world_to_cell(target)
                )
                if same_cell:
                    # Already at the target cell: settle into the sub-slot on
                    # the ground instead of taking off.
                    path = PackedVector3Array([target])
                    path_levels = PackedInt32Array([end_level])
                else:
                    # Unreachable on foot: fly straight to the target, then land.
                    hybrid_fallback = true
                    path = PackedVector3Array([target])
                    path_levels = PackedInt32Array([end_level])
        elif _is_subterranean and _locomotor_data:
            var dig_dist := _ground_distance(_parent.global_position, target)
            var dig_threshold: float = _locomotor_data.subterranean_dig_distance
            var wants_to_dig := dig_threshold > 0.0 and dig_dist > dig_threshold
            var own_cell := CellUtil.world_to_cell(_parent.global_position)
            # A failed search can return a partial path, e.g. to the shore of an island.
            var has_to_dig: bool = (
                path.is_empty() or CellUtil.world_to_cell(path[-1]) != target_cell
            )
            if is_underground() and not _can_climb(own_cell):
                has_to_dig = true
            if has_to_dig and not TerrainSystem.allows_burrowing(target_cell):
                # No way on the surface, from under water for example: come up beside it.
                target_cell = _find_burrow_exit(target_cell)
                target = CellUtil.cell_to_world(target_cell)
            if (has_to_dig or wants_to_dig) and _can_burrow_to(target_cell):
                hybrid_fallback = true
                path = PackedVector3Array([target])
                path_levels = PackedInt32Array([end_level])

    if _is_jumpjet:
        if _vertical_state == VerticalState.DESCENDING:
            hybrid_fallback = true
        var desired_zone: VerticalState = (
            VerticalState.AIR if hybrid_fallback else VerticalState.GROUND
        )
        _apply_zone_desire(desired_zone)

    _land_on_arrival = _is_jumpjet and hybrid_fallback and not keep_zone
    var was_underground := is_underground()
    _hybrid_active = hybrid_fallback or was_underground

    var end_cell := target_cell if path.is_empty() else CellUtil.world_to_cell(path[-1])
    if path.is_empty() or end_cell != target_cell:
        if internal and _settle_here(target_cell):
            return
        if _shares_cell and not hybrid_fallback:
            # The place booked above is out of reach: a leg to it leads through the obstacle.
            while not path.is_empty():
                var last := path.size() - 1
                _assign_sub_slot_at_cell(CellUtil.world_to_cell(path[last]), path_levels[last])
                if _has_sub_slot:
                    end_cell = CellUtil.world_to_cell(path[last])
                    break
                path.remove_at(last)
                path_levels.remove_at(last)
        # The way ends early, so that is the place to look for a free cell.
        _ordered_cell = end_cell

    if path.is_empty():
        # The destination booked above will never be reached; a kept claim would
        # hold a slot on that cell until the unit's next order.
        release_sub_slot()
        _scatter_blockers()
        if _is_giving_way_up:
            return
        # The old path must not lead the unit into the obstacle. Only a unit inside a
        # building, a factory for example, keeps it: that is its way out.
        if is_moving() and not _is_in_building():
            if internal and _wait_for_way():
                return
            _give_way_up()
        if not internal and _is_in_building():
            order_blocked_inside.emit(CellUtil.cell_to_world(ordered_cell))
        pathfinding_failed.emit()
        return

    if _organic_path and path.size() > 2 and not hybrid_fallback:
        # Smoothed organic paths drop collinear waypoints; re-map each surviving
        # waypoint's level from the pre-smoothing path by cell so deck segments
        # keep their surface.
        var level_by_cell: Dictionary = {}
        for j in path.size():
            var lvl_j: int = path_levels[j] if j < path_levels.size() else 0
            level_by_cell[CellUtil.world_to_cell(path[j])] = lvl_j
        path = Pathfinder.smooth_path(path, blocked)
        var smoothed_levels := PackedInt32Array()
        for j in path.size():
            smoothed_levels.append(int(level_by_cell.get(CellUtil.world_to_cell(path[j]), 0)))
        path_levels = smoothed_levels

    if _shares_cell and _has_sub_slot and path.size() > 0 and not hybrid_fallback:
        path[path.size() - 1] = _sub_slot_position

    # Share the unit's own lane offset across all intermediate waypoints so the
    # whole path runs parallel to the cell-center path (a squad of sharers fans
    # out into parallel lanes). The offset is the booked destination sub-slot's
    # displacement from its cell center — radius < half-cell, so each shifted
    # waypoint stays inside its own cell and path integrity is preserved.
    if _shares_cell and _has_sub_slot and path.size() > 2 and not hybrid_fallback:
        var lane_offset := (
            _sub_slot_position - CellUtil.cell_to_world(CellUtil.world_to_cell(_sub_slot_position))
        )
        for i in range(0, path.size() - 1):
            path[i] += lane_offset

    var full_path: PackedVector3Array = [_parent.global_position]
    full_path.append_array(path)
    var full_levels := PackedInt32Array([_surface_level])
    full_levels.append_array(path_levels)

    # The unit's start is a sub-slot offset, not a cell center, so the first
    # waypoint (cell center or its sub-slot) can point sideways off the line to
    # the destination. When the start has a clear line of sight to the final
    # waypoint, collapse the path to a straight segment — no hump through
    # intermediate cell centers, and no cut corners (LOS is obstacle-aware).
    if _shares_cell and full_path.size() > 2 and not hybrid_fallback:
        if (
            Pathfinder
            . has_line_of_sight(
                CellUtil.world_to_cell(full_path[0]),
                CellUtil.world_to_cell(full_path[full_path.size() - 1]),
                blocked,
            )
        ):
            full_path = PackedVector3Array([full_path[0], full_path[full_path.size() - 1]])
            full_levels = PackedInt32Array([full_levels[0], full_levels[full_levels.size() - 1]])

    if full_levels.size() != full_path.size():
        # Defensive: never let the level sequence drift out of step with the
        # waypoints; fill missing entries with the destination level.
        var repaired := PackedInt32Array()
        for i in full_path.size():
            repaired.append(full_levels[i] if i < full_levels.size() else end_level)
        full_levels = repaired

    for i in range(1, full_path.size()):
        var wp_level: int = full_levels[i]
        if wp_level > 0:
            full_path[i].y = TerrainSystem.get_cell_surface_height(
                CellUtil.world_to_cell(full_path[i]), wp_level
            )
        else:
            full_path[i].y = TerrainSystem.get_height_at_world_smooth(full_path[i])

    _waypoints = full_path
    _waypoint_levels = full_levels
    _bake_spline()
    _spline_t = 0.0
    _wait_time = 0.0
    _repair_time = 0.0
    _last_position = _parent.global_position
    if is_instance_valid(_rotation_target):
        _rotation_yaw = _rotation_target.global_rotation.y
    if _instant_turn:
        _state = State.MOVING
        if is_instance_valid(_rotation_target) and _waypoints.size() > 1:
            var tangent := (_waypoints[1] - _waypoints[0]).normalized()
            var target_yaw := atan2(-tangent.x, -tangent.z)
            _rotation_yaw = target_yaw
            _apply_facing(Vector3(-sin(target_yaw), 0.0, -cos(target_yaw)))
    else:
        _state = State.ROTATING

    if _is_subterranean:
        _stopping_below = false
        if hybrid_fallback:
            _start_dig()
        elif was_underground:
            _resume_surface = true
            _try_climb()

    # Decel-only locomotors start at full speed (TS semantics: no Accelerate = immediate cruise)
    if _locomotor_data and _locomotor_data.decelerate and not _locomotor_data.accelerate:
        _ramp_speed = move_speed
    elif _state == State.IDLE:
        _ramp_speed = 0.0

    if debug_show_path:
        DebugVisualizer.draw_path(get_path(), _parent.global_position, _waypoints, 0)

    # Emit only after _waypoints is set so consumers reading the destination
    # (e.g. SelectComponent's move-target line) never see the stale/empty path.
    if not internal:
        movement_started.emit()


func get_target_position() -> Vector3:
    if _waypoints.is_empty():
        return _parent.global_position
    return _waypoints[_waypoints.size() - 1]


## Cell centres still ahead on the current path, nearest first and de-duplicated
## (empty when idle). Walked at ~half-cell resolution so the first entry is the
## cell the unit is heading into — matching the Stop command's forward stop —
## rather than a far waypoint several cells away. Callers that act on arrival
## (e.g. deploy) use this to continue forward instead of reversing.
func get_remaining_path_cells(max_cells: int = 32) -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    if _state == State.IDLE or _waypoints.is_empty():
        return cells
    var seg := _spline_segment()
    var from := _parent.global_position
    for i in range(seg + 1, _waypoints.size()):
        var to: Vector3 = _waypoints[i]
        _collect_cells_along(from, to, cells, max_cells)
        from = to
        if cells.size() >= max_cells:
            break
    return cells


## Append the cells crossed from `from` to `to`, sampled at half-cell steps.
func _collect_cells_along(from: Vector3, to: Vector3, out: Array[Vector2i], cap: int) -> void:
    var dist := Vector2(to.x - from.x, to.z - from.z).length()
    if dist < 0.001:
        return
    var steps := int(ceil(dist / (CellUtil.CELL_SIZE * 0.5)))
    var last_cell := CellUtil.world_to_cell(from)
    for s in range(1, steps + 1):
        var cell := CellUtil.world_to_cell(from.lerp(to, float(s) / float(steps)))
        if cell == last_cell:
            continue
        last_cell = cell
        if out.is_empty() or out[out.size() - 1] != cell:
            out.append(cell)
        if out.size() >= cap:
            return


## True when the terrain lets the unit walk to `target`; units and buildings are
## ignored. A search that hits its limit ends on the way, so this goes on from there
## like the unit would, until it arrives or gets no closer. Costs whole searches.
func has_terrain_path_to(target: Vector3) -> bool:
    var target_cell := CellUtil.world_to_cell(target)
    var from := _parent.global_position
    var level := _surface_level
    while CellUtil.world_to_cell(from) != target_cell:
        var leg: Dictionary = Pathfinder.find_path_detailed(
            from, target, {}, _locomotor_data, true, null, null, level
        )
        var path: PackedVector3Array = leg["path"]
        if path.is_empty():
            return false
        from = path[path.size() - 1]
        level = leg["levels"][path.size() - 1]
    return true


## Straight-line move to a nearby world point without pathfinding. Used for a
## short reposition inside the unit's current cell (e.g. deploy centring), where
## a pathfinder query from and to the same cell yields no path. Emits
## `movement_started` / `arrived` like a normal move.
func move_to_point(target: Vector3, internal: bool = false) -> void:
    if is_underground():
        _set_target_position(target, false, false, internal)
        return
    var full_path := PackedVector3Array([_parent.global_position, target])
    var full_levels := PackedInt32Array([_surface_level, _surface_level])
    full_path[1].y = TerrainSystem.get_height_at_world_smooth(target)
    if not internal:
        _ordered_cell = CellUtil.world_to_cell(target)
    _waypoints = full_path
    _waypoint_levels = full_levels
    _has_sub_slot = false
    _hybrid_active = false
    _land_on_arrival = false
    _bake_spline()
    _spline_t = 0.0
    _wait_time = 0.0
    _repair_time = 0.0
    _last_position = _parent.global_position
    if _instant_turn:
        _state = State.MOVING
        var tangent := (_waypoints[1] - _waypoints[0]).normalized()
        var target_yaw := atan2(-tangent.x, -tangent.z)
        _rotation_yaw = target_yaw
        _apply_facing(Vector3(-sin(target_yaw), 0.0, -cos(target_yaw)))
    else:
        _state = State.ROTATING
    if _locomotor_data and _locomotor_data.decelerate and not _locomotor_data.accelerate:
        _ramp_speed = move_speed
    if not internal:
        movement_started.emit()


## Greedy-first path resolution: walks bounded greedy descent (`try_greedy_step`)
## from the unit's current cell toward the destination cell. On open terrain the
## walk completes in O(distance) cheap steps, skipping the full A* search. When
## the walk stalls (concave pocket, blocked cells, cliff) or exhausts the budget,
## the walked prefix is kept and the remaining leg is finished with a full
## `find_path` from the stalled cell — so the path is always completed and the
## result degrades gracefully to the pre-greedy behavior.
func _greedy_or_search_path(
    target: Vector3,
    target_cell: Vector2i,
    blocked: Dictionary,
    unblock_buildings: bool,
    cost_cache: Pathfinder.PathCostCache,
    terrain: Node = null,
    end_level: int = 0,
    dead_end_offset: int = DeadEnds.MAX_GOAL_OFFSET,
) -> Dictionary:
    const GREEDY_BUDGET: int = 64
    # Cells that another unit's end may be closer without being worth the way.
    const DEAD_END_TOLERANCE: float = 2.0
    if terrain == null:
        terrain = Pathfinder._get_terrain_system()
    var start_cell := CellUtil.world_to_cell(_parent.global_position)
    var current := start_cell
    var current_level := _surface_level
    var prefix := PackedVector3Array()
    var prefix_levels := PackedInt32Array()
    var prev: Vector2i = current
    var steps := 0
    while (current != target_cell or current_level != end_level) and steps < GREEDY_BUDGET:
        var step: Dictionary = (
            Pathfinder
            . try_greedy_step_detailed(
                current,
                target_cell,
                blocked,
                _locomotor_data,
                prev,
                cost_cache,
                terrain,
                current_level,
                end_level,
            )
        )
        if step["cell"] == Pathfinder.GREEDY_STALL:
            break
        prefix.append(CellUtil.cell_to_world(step["cell"]))
        prefix_levels.append(int(step["level"]))
        prev = current
        current = step["cell"]
        current_level = int(step["level"])
        steps += 1

    if current == target_cell and current_level == end_level and prefix.size() > 0:
        # Greedy completed the whole walk: cell-center waypoints mirror the
        # find_path output shape (start cell excluded).
        return {"path": prefix, "levels": prefix_levels}

    # Greedy stalled or exhausted the budget: finish the remaining leg with A*
    # from the stalled cell (or the original start when greedy never moved).
    var search_start: Vector3 = (
        _parent.global_position if prefix.is_empty() else CellUtil.cell_to_world(current)
    )
    var dead_end: Dictionary = {}
    # On a taken cell, such as that of a transport, no way ever ends. The nearest place is
    # the aim then, so every unit has to look for it.
    var can_share := (
        not unblock_buildings and not blocked.has(CellUtil.cell_level_key(target_cell, end_level))
    )
    if can_share:
        dead_end = DeadEnds.find(
            _locomotor_data,
            current,
            current_level,
            target_cell,
            end_level,
            blocked,
            dead_end_offset
        )
    if not dead_end.is_empty():
        # Another unit has just found out that there is no way. Go where it was sent, or
        # stay here when that is not closer.
        var end_cell: Vector2i = dead_end["cell"]
        if (
            CellUtil.heuristic(current, target_cell)
            <= CellUtil.heuristic(end_cell, target_cell) + DEAD_END_TOLERANCE
        ):
            return {"path": prefix, "levels": prefix_levels}
        target = CellUtil.cell_to_world(end_cell)
        end_level = dead_end["level"]
    var rest: Dictionary = (
        Pathfinder
        . find_path_detailed(
            search_start,
            target,
            blocked,
            _locomotor_data,
            unblock_buildings,
            cost_cache,
            terrain,
            current_level,
            end_level,
        )
    )
    var rest_path: PackedVector3Array = rest["path"]
    var rest_levels: PackedInt32Array = rest["levels"]
    if dead_end.is_empty() and can_share and current != target_cell:
        var end := current if rest_path.is_empty() else CellUtil.world_to_cell(rest_path[-1])
        if end != target_cell:
            var reached_level := current_level if rest_path.is_empty() else rest_levels[-1]
            (
                DeadEnds
                . add(
                    _locomotor_data,
                    current,
                    current_level,
                    target_cell,
                    end_level,
                    end,
                    reached_level,
                    blocked,
                )
            )
    if prefix.is_empty():
        return {"path": rest_path, "levels": rest_levels}
    var combined := prefix
    combined.append_array(rest_path)
    var combined_levels := prefix_levels
    combined_levels.append_array(rest_levels)
    return {"path": combined, "levels": combined_levels}


func validate(data: EntityData) -> PackedStringArray:
    var errors: PackedStringArray = []
    if data.speed <= 0.0:
        errors.append("MovementController: '%s' has speed <= 0" % data.id)
    return errors


func _resolve_rotation_target() -> void:
    if not rotation_target_path.is_empty():
        var resolved := get_node(rotation_target_path) as Node3D
        if is_instance_valid(resolved):
            _rotation_target = resolved

    if not is_instance_valid(_rotation_target):
        _rotation_target = _parent


func _physics_process(delta: float) -> void:
    if Engine.is_editor_hint():
        return

    var frame := Engine.get_process_frames()
    if frame != _last_physics_frame:
        _last_physics_frame = frame
        _scattered_this_frame.clear()

    if _is_fly:
        _tick_flight(delta)
        return
    if _dig_phase != DigPhase.SURFACE:
        _tick_dig(delta)
        return

    if _is_aiming:
        _is_aiming = false
    elif _is_stepping or not is_nan(_aim_yaw):
        # The target is gone, or a move has begun.
        _aim_yaw = NAN
        _is_stepping = false

    match _state:
        State.ROTATING:
            _handle_rotating(delta)
        State.MOVING, State.AT_GATE:
            _handle_moving_movement(delta)
        State.WAIT:
            _handle_wait(delta)
        State.IDLE:
            if _is_jumpjet:
                _update_vertical(delta)
            else:
                _snap_if_idle_cell_changed()


func _handle_rotating(delta: float) -> void:
    if not is_instance_valid(_rotation_target):
        _state = State.MOVING
        return

    var tangent := _to_next_waypoint() if _steps_to_turn else _get_spline_tangent(_spline_t)
    if tangent.length() < 0.01:
        _state = State.MOVING
        return

    var target_yaw := atan2(-tangent.x, -tangent.z)
    var step := deg_to_rad(rotation_speed) * delta

    if (
        abs(angle_difference(_rotation_yaw, target_yaw))
        < max(step, deg_to_rad(rotation_angle_threshold))
    ):
        _spline_t = maxf(_spline_t, 0.001)
        _state = State.MOVING
    else:
        _rotation_yaw += sign(angle_difference(_rotation_yaw, target_yaw)) * step
        _apply_facing(Vector3(-sin(_rotation_yaw), 0.0, -cos(_rotation_yaw)))


## Stops the unit in front of a gate that is not open, and asks it to open. Returns
## whether the unit is held up. A gate that does not open for this unit was open when
## the path was planned, so the unit looks for another way.
func _hold_at_gate() -> bool:
    var gate := _shut_gate_ahead()
    if gate == null:
        return false
    if gate.lets_through(_player_id):
        gate.open()
        # Without acceleration the unit would never get its speed back.
        if _locomotor_data and _locomotor_data.accelerate:
            _ramp_speed = 0.0
        _state = State.AT_GATE
        return true
    var old_path := _path_generation
    _retarget(_waypoints[_waypoints.size() - 1], not _land_on_arrival, _destination_level())
    if _path_generation == old_path:
        _finish_stop()
    return true


## The gate half a cell ahead on the path while it is not fully open, or null.
func _shut_gate_ahead() -> GateComponent:
    if not SpatialHash.instance.has_gates():
        return null
    var pos := _parent.global_position
    var seg := _spline_segment()
    var next := _waypoints[mini(seg + 1, _waypoints.size() - 1)]
    var to_next := next - pos
    to_next.y = 0.0
    var gate := _shut_gate_at(pos + to_next.limit_length(CellUtil.CELL_SIZE * 0.5))
    if gate == null:
        return null
    # A new path would touch the same corner again, so the unit would never get by.
    var from := CellUtil.world_to_cell(_waypoints[seg])
    return gate if gate.is_on_line(from, CellUtil.world_to_cell(next)) else null


## The gate at a point while this unit would have to wait for it, or null.
func _shut_gate_at(point: Vector3) -> GateComponent:
    if _surface_level > 0 or _hybrid_active or is_flying_mover():
        return null
    var sh := SpatialHash.instance
    var gate := sh.get_gate(CellUtil.world_to_cell(point))
    # A unit that is in the gate already has to get out of it.
    if gate == null or gate.is_open():
        return null
    return null if gate == sh.get_gate(CellUtil.world_to_cell(_parent.global_position)) else gate


func _handle_moving_movement(delta: float) -> void:
    _update_surface_level()
    if _hold_at_gate():
        return
    if _state == State.AT_GATE:
        _state = State.MOVING
    var seg := _spline_segment()
    var seg_begin := _get_spline_pos(float(seg))
    var seg_end := _get_spline_pos(float(seg + 1))
    var seg_length := _segment_length(seg)
    # Floating units move horizontally while their Y is owned by the vertical
    # state machine (`_update_vertical` / hover float). Using the 3D segment
    # length here would let `_spline_t` reach the path end after travelling more
    # horizontal distance than the destination needs — overshooting past the
    # stop and then gliding back (the "bounce"). Measure on the XZ plane instead.
    if _is_floating():
        seg_length = Vector2(seg_begin.x - seg_end.x, seg_begin.z - seg_end.z).length()
    if seg_length < 0.01:
        seg_length = 0.01

    if _is_way_closed(seg):
        _retarget(_waypoints[_waypoints.size() - 1], not _land_on_arrival, _destination_level())
        return

    if seg + 1 < _waypoints.size() - 1:
        _repair_time += delta
        if _repair_time >= REPAIR_INTERVAL:
            _repair_time = 0.0
            var next_cell := CellUtil.world_to_cell(_waypoints[seg + 1])
            if (
                not (_is_jumpjet and _vertical_state != VerticalState.GROUND)
                and _is_cell_closed(next_cell, _waypoint_level(seg + 1))
            ):
                _retarget(
                    _waypoints[_waypoints.size() - 1], not _land_on_arrival, _destination_level()
                )
                return

    var parent_pos := _parent.global_position
    var spline_dir := _get_spline_tangent(_spline_t)
    spline_dir.y = 0.0
    spline_dir = spline_dir.normalized()
    # Organic paths (infantry) and mechs walk straight legs between waypoints — no spline
    # arc, which Catmull-Rom sweeps into a wide curve at sharp corners.
    var steering_dir := spline_dir
    if (_organic_path or _steps_to_turn) and _waypoints.size() > 1:
        var to_next := _to_next_waypoint()
        if to_next.length() > 0.001:
            steering_dir = to_next.normalized()
        elif _steps_to_turn:
            # As good as there. The curve already leans into the next leg here.
            steering_dir = Vector3(-sin(_rotation_yaw), 0.0, -cos(_rotation_yaw))
    var direction := steering_dir

    var final_pos := _waypoints[_waypoints.size() - 1]
    var dist_to_final := _ground_distance(parent_pos, final_pos)
    var repulsion_weight := clampf(dist_to_final / (cell_radius * 4.0), 0.0, 1.0)

    var parent_cell := CellUtil.world_to_cell(parent_pos)
    var min_neighbor_dist_ahead: float = INF
    var hood: Array = _frame_hood(parent_cell)

    var hi: int = 0
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            for entry in hood[hi]:
                var node_ref: Object = entry.node
                if not is_instance_valid(node_ref) or node_ref == _parent:
                    continue
                # Level-scoped avoidance: a unit on another surface of the same
                # cell (deck vs ground) is not a neighbour to steer around.
                if int(entry.get("level", 0)) != _surface_level:
                    continue
                var entity_parent := node_ref as Node3D

                var mc := entry.mc as MovementController
                if not mc or mc.is_idle() or mc.is_underground():
                    continue

                if _shares_cell and mc.shares_cell():
                    continue

                var neighbor_dist: float = parent_pos.distance_to(entity_parent.global_position)
                var to_neighbor := (entity_parent.global_position - parent_pos).normalized()
                if to_neighbor.dot(steering_dir) > 0.0 and neighbor_dist < min_neighbor_dist_ahead:
                    min_neighbor_dist_ahead = neighbor_dist

                # A walker that is pushed off its leg would have to swing round to get to
                # the waypoint, so it only slows down.
                if (
                    not _steps_to_turn
                    and neighbor_dist < cell_radius * 2.0
                    and neighbor_dist > 0.01
                ):
                    var push_away: Vector3 = (
                        (parent_pos - entity_parent.global_position).normalized()
                        / squaref(neighbor_dist)
                    )
                    direction += push_away * REPULSION_STRENGTH * repulsion_weight
            hi += 1

    var speed_factor: float = 1.0
    if min_neighbor_dist_ahead < INF:
        var t := clampf(min_neighbor_dist_ahead / (cell_radius * 1.5), 0.0, 1.0)
        speed_factor = 0.3 + 0.7 * smoothstep(0.0, 1.0, t)

    # Update ramp speed when moving (freeze during ROTATING/WAIT)
    if (
        _state == State.MOVING
        and _locomotor_data
        and (_locomotor_data.accelerate or _locomotor_data.decelerate)
    ):
        _update_ramp_speed(delta)

    var deviation := (direction - steering_dir).limit_length(0.3 * repulsion_weight)
    var final_direction := (steering_dir + deviation).normalized()

    if is_instance_valid(_rotation_target):
        var face := Vector3(final_direction.x, 0.0, final_direction.z).normalized()
        if face.length_squared() >= 0.001:
            # Keep the yaw mirror in sync with the body: face_toward and
            # _handle_rotating slew from _rotation_yaw, and a stale value (path
            # start heading) makes the next face_toward snap the vehicle.
            _rotation_yaw = atan2(-face.x, -face.z)
            _apply_facing(face)

    var step := (
        final_direction
        * move_speed
        * _vertical_split_factor()
        * _speed_jitter
        * speed_factor
        * _veteran_speed_mult
        * _slope_coefficient()
        * _terrain_speed_factor()
        * _get_ramp_factor()
        * delta
    )
    if _steps_to_turn:
        step = _step_along_legs(step)
    else:
        _spline_t += step.length() / seg_length

    if _spline_t >= float(_num_segments()):
        _spline_t = float(_num_segments())
        var final_cell := CellUtil.world_to_cell(final_pos)
        # An airborne attack hold hovers at its in-range stop position regardless
        # of what occupies the ground cell below — re-targeting would push it off
        # the range circle and make it bounce back. Only landing moves (and ground
        # movers) re-target off a blocked cell.
        var airborne_hold := is_airborne_jumpjet() and not _land_on_arrival
        var cannot_stop := (
            _is_destination_unusable(final_cell, _destination_level())
            if _land_on_arrival
            else _is_destination_taken(final_cell)
        )
        if not airborne_hold and not _exact_target and cannot_stop:
            if _is_jumpjet:
                # A jumpjet can fly: don't freeze waiting for the cell to clear,
                # glide to the nearest free cell instead (keeping its zone intent).
                var level := _destination_level()
                var free_cell := _find_landing_cell(final_cell, false, level)
                _landing_retries += 1
                if (
                    _landing_retries > MAX_LANDING_RETRIES
                    or _is_destination_unusable(free_cell, level)
                ):
                    # Nowhere to land: the order ends here, hovering.
                    _land_on_arrival = false
                    _apply_zone_desire(VerticalState.AIR)
                    _end_move(final_cell, true)
                    return
                _retarget(CellUtil.cell_to_world(free_cell), not _land_on_arrival, level)
            else:
                _state = State.WAIT
            return

        # The arrival is measured on the ground plane for every unit: hover units and
        # jumpjets travel above the waypoint, and a waypoint set by `stop()` has no
        # height at all. A height difference never closes, so it would strand the unit.
        var to_final := final_pos - _parent.global_position
        to_final.y = 0.0
        var approach_step := to_final.limit_length(
            (
                move_speed
                * _vertical_split_factor()
                * _veteran_speed_mult
                * _slope_coefficient()
                * _terrain_speed_factor()
                * _get_ramp_factor()
                * delta
            )
        )
        if approach_step.length() < 0.001:
            if not _is_jumpjet:
                _snap_to_terrain()
            if _is_jumpjet and _land_on_arrival and _vertical_state != VerticalState.GROUND:
                _vertical_state = VerticalState.DESCENDING
            _end_move(CellUtil.world_to_cell(_parent.global_position), true)
            # A subscriber may have detached or freed the mover (boarding a
            # transport detaches the passenger mid-callback); the cell-tracking
            # tail below must not read the parent once it left the tree.
            if not _parent.is_inside_tree():
                return
        else:
            _parent.global_position += approach_step
            _snap_to_terrain(delta)
    else:
        # A parameter/position mismatch (repulsion, tangent-vs-curve, lerp lag)
        # can leave the unit closer to the final waypoint than _spline_t implies;
        # a full step here would overshoot it — visible as a 1-frame offshoot
        # followed by the approach branch snapping back on the next tick.
        if seg + 1 >= _num_segments():
            var to_final := final_pos - _parent.global_position
            to_final.y = 0.0
            var remaining := to_final.length()
            # A unit already on the final waypoint has no heading, so its step is
            # zero and the path parameter would never advance.
            if remaining <= maxf(step.length(), 0.001):
                step = to_final
                _spline_t = float(_num_segments())
        _parent.global_position += step
        # Organic paths (infantry) steer straight toward each waypoint; the
        # Catmull-Rom spline-position lerp is what dragged them into arcs at
        # corners. Only spline-steered (non-organic) movers lerp toward the curve.
        if not _organic_path and not _steps_to_turn:
            var spline_pos := _get_spline_pos(_spline_t)
            var lerped := _parent.global_position.lerp(spline_pos, 0.2)
            _parent.global_position = Vector3(lerped.x, _parent.global_position.y, lerped.z)
        _snap_to_terrain(delta)
        if _steps_to_turn and _is_at_corner():
            _state = State.ROTATING

    var new_cell := CellUtil.world_to_cell(_parent.global_position)
    var old_cell := CellUtil.world_to_cell(_last_position)
    if new_cell != old_cell:
        _damage_ice(new_cell)
        if _crusher:
            _try_crush(new_cell)
    _last_position = _parent.global_position


## The way to the next waypoint on the ground plane.
func _to_next_waypoint() -> Vector3:
    var next := _waypoints[mini(_spline_segment() + 1, _waypoints.size() - 1)]
    var to_next := next - _parent.global_position
    to_next.y = 0.0
    return to_next


## For a unit that walks in straight legs: advances the path parameter with the real
## position and returns the step, which ends on a corner but leads on through a waypoint
## on a straight line, so the unit keeps its speed there.
func _step_along_legs(step: Vector3) -> Vector3:
    var length := step.length()
    var to_next := _to_next_waypoint()
    var walked := Vector3.ZERO
    while to_next.length() <= length:
        walked += to_next
        length -= to_next.length()
        _spline_t = float(_spline_segment() + 1)
        if _spline_t >= float(_num_segments()) or _is_at_corner():
            return walked
        var seg := _spline_segment()
        to_next = _waypoints[seg + 1] - _waypoints[seg]
        to_next.y = 0.0
        step = to_next
    walked += step.limit_length(length)
    var seg_length := maxf(_segment_length(_spline_segment()), 0.01)
    var left := (to_next - step.limit_length(length)).length()
    _spline_t = float(_spline_segment()) + clampf(1.0 - left / seg_length, 0.001, 0.999)
    return walked


## Whether the unit stands on a waypoint at which its path changes direction.
func _is_at_corner() -> bool:
    var seg := _spline_segment()
    if seg == 0 or _spline_t != float(seg):
        return false
    var before := _waypoints[seg] - _waypoints[seg - 1]
    var after := _waypoints[seg + 1] - _waypoints[seg]
    var turn := Vector2(before.x, before.z).angle_to(Vector2(after.x, after.z))
    return absf(turn) > deg_to_rad(rotation_angle_threshold)


func _is_in_building() -> bool:
    var cell := CellUtil.world_to_cell(_parent.global_position)
    return _surface_level == 0 and _is_building_cell(cell)


func _is_building_cell(cell: Vector2i) -> bool:
    return SpatialHash.instance.get_building_cells().has(CellUtil.cell_key(cell))


## True when a building stands on the path half a cell ahead, so that it was built after
## the path was planned. Infantry walks straight over many cells, so for it this also
## finds a parked vehicle. Others have a waypoint in every cell, and the path repair
## looks at that.
func _is_way_closed(seg: int) -> bool:
    if _surface_level > 0 or _waypoint_level(seg + 1) > 0 or _hybrid_active or is_flying_mover():
        return false
    var pos := _parent.global_position
    var last := _waypoints.size() - 1
    var next := _waypoints[mini(seg + 1, last)]
    var to_next := next - pos
    to_next.y = 0.0
    var cell := CellUtil.world_to_cell(pos + to_next.limit_length(CellUtil.CELL_SIZE * 0.5))
    if not _is_building_cell(cell):
        # A taken destination is no closed way: the unit settles beside it.
        if (
            not _shares_cell
            or not SpatialHash.instance.is_cell_blocked(cell)
            or cell == CellUtil.world_to_cell(_waypoints[last])
        ):
            return false
    var probe := Vector3i(cell.x, cell.y, _path_generation)
    if probe == _harmless_cell or _is_in_building():
        return false
    # A unit that cuts a corner touches a building beside its path. A new path would do
    # the same, so only the cells of the path itself count.
    var from := CellUtil.world_to_cell(_waypoints[seg])
    if not Pathfinder.has_line_of_sight(from, CellUtil.world_to_cell(next), _build_blocked_cells()):
        return true
    _harmless_cell = probe
    return false


## True when the unit was sent to `target_cell` in place of the ordered one, and could also
## go to that one first: it is not near it yet, and nobody rests there.
func _can_go_to_ordered_cell(target_cell: Vector2i, level: int, blocked: Dictionary) -> bool:
    return (
        target_cell != _ordered_cell
        and not _is_near_ordered_cell()
        and not blocked.has(CellUtil.cell_level_key(_ordered_cell, level))
        and not (_shares_cell and _is_cell_unavailable_for_sub_slot(_ordered_cell, level))
    )


func _is_near_ordered_cell() -> bool:
    var apart := CellUtil.world_to_cell(_parent.global_position) - _ordered_cell
    return maxi(absi(apart.x), absi(apart.y)) <= RELOCATION_RADIUS


## Ends the move here when the unit is close to the ordered cell and was only on its way to a
## replacement for it that cannot be reached: this cell is as good.
func _settle_here(target_cell: Vector2i) -> bool:
    if target_cell == _ordered_cell or not _is_near_ordered_cell() or not _take_stand():
        return false
    move_to_point(_stand_position, true)
    return true


## Lets the unit stand on its cell while units block its way. False when there is nothing
## to wait for: a building is in the way, the unit has waited long enough, or another
## unit has its cell.
func _wait_for_way() -> bool:
    if _path_retries == 0:
        var level := _waypoint_level(_spline_segment() + 1)
        var obstacle := CellUtil.world_to_cell(get_target_position())
        for cell in get_remaining_path_cells(2):
            if _is_cell_occupied(cell, level):
                obstacle = cell
                break
        if level == 0 and _is_building_cell(obstacle):
            return false
        _obstacle = Vector3i(obstacle.x, obstacle.y, level)
    if _path_retries >= MAX_PATH_RETRIES or not _take_stand():
        return false
    if _path_retries == 0:
        _wait_time = 0.0
        _ramp_speed = 0.0
        _state = State.WAIT
        _path_retries = 1
    return true


## Finds the unit a place on its own cell. False when others have taken it.
func _take_stand() -> bool:
    var cell := CellUtil.world_to_cell(_parent.global_position)
    if _is_cell_occupied(cell, _surface_level):
        return false
    _stand_position = CellUtil.cell_to_world(cell)
    if _shares_cell:
        _assign_sub_slot_at_cell(cell)
        _stand_position = _sub_slot_position
        return _has_sub_slot
    return true


func _handle_closed_way(delta: float) -> void:
    var to_stand := _stand_position - _parent.global_position
    to_stand.y = 0.0
    _parent.global_position += to_stand.limit_length(move_speed * delta)
    _snap_to_terrain(delta)
    if _path_retries > MAX_PATH_RETRIES:
        if to_stand.length() < 0.001:
            _finish_stop()
        return
    if _wait_time < PATH_RETRY_SECONDS:
        return
    _wait_time = 0.0
    _path_retries += 1
    if _path_retries > MAX_PATH_RETRIES:
        _give_way_up()
        pathfinding_failed.emit()
        return
    # A new search is only worth its cost when the obstacle has moved.
    if _is_cell_occupied(Vector2i(_obstacle.x, _obstacle.y), _obstacle.z):
        return
    DeadEnds.clear()
    _retarget(_waypoints[_waypoints.size() - 1], not _land_on_arrival, _destination_level())


## Ends the order: the unit comes to rest on its cell, or beside it when others are there.
func _give_way_up() -> void:
    if not _take_stand():
        var cell := CellUtil.world_to_cell(_parent.global_position)
        var free := _find_free_cell_in_sight(cell, _surface_level)
        if free != cell:
            var old_path := _path_generation
            _is_giving_way_up = true
            _retarget(CellUtil.cell_to_world(free), false, _surface_level)
            _is_giving_way_up = false
            if _path_generation != old_path:
                return
            if not _shares_cell:
                # Shut in by units at rest: over them, rather than two in one cell.
                move_to_point(CellUtil.cell_to_world(free), true)
                return
        _stand_position = _parent.global_position
    _set_straight_path(_stand_position)
    _state = State.WAIT
    _path_retries = MAX_PATH_RETRIES + 1


## Nearest free cell without a building or a cliff between, so that it is on the same side
## of a wall.
func _find_free_cell_in_sight(cell: Vector2i, level: int) -> Vector2i:
    var buildings: Dictionary = {}
    if level == 0:
        buildings = SpatialHash.instance.get_building_cells().duplicate()
    var claimed := _get_claimed_cells()
    var is_unusable := func(c: Vector2i) -> bool:
        return (
            _is_no_place_to_stay(c, level)
            or claimed.has(CellUtil.cell_level_key(c, level))
            or (_shares_cell and _is_cell_unavailable_for_sub_slot(c, level))
            or not DeadEnds.has_straight_way(_locomotor_data, cell, level, c, level, buildings)
            or not _is_line_clear(cell, c, level, buildings)
        )
    return CellUtil.spiral_first_free(cell, CROWD_RELOCATION_RADIUS, is_unusable)


## True when the straight line from the unit on `cell` to another cell touches no building
## and nothing that does not carry the unit.
func _is_line_clear(cell: Vector2i, to: Vector2i, level: int, buildings: Dictionary) -> bool:
    var start := _parent.global_position
    var end := CellUtil.cell_to_world(to)
    var steps := ceili(_ground_distance(start, end) / (CellUtil.CELL_SIZE * 0.1))
    for i in steps:
        var touched := CellUtil.world_to_cell(start.lerp(end, float(i) / steps))
        if (
            touched != cell
            and (buildings.has(CellUtil.cell_key(touched)) or not _can_rest_on(touched, level))
        ):
            return false
    return true


func _handle_wait(delta: float) -> void:
    _wait_time += delta
    if _path_retries > 0:
        _handle_closed_way(delta)
        return
    if _is_jumpjet:
        _update_vertical(delta)

    # Fire the mid-wait scatter once, on the tick that crosses the threshold.
    if _wait_time >= WAIT_SCATTER_SECONDS and _wait_time - delta < WAIT_SCATTER_SECONDS:
        _scatter_blockers()

    if _wait_time > _wait_threshold:
        _wait_time = 0.0
        _scatter_blockers()
        var target := _waypoints[_waypoints.size() - 1]
        var level := _destination_level()
        var cell := CellUtil.world_to_cell(target)
        # Nothing to plan where it stands while another unit only passes through.
        if (
            cell != CellUtil.world_to_cell(_parent.global_position)
            or _is_destination_lost(cell, level, false)
        ):
            # Leads to another cell. Keep the move's zone intent: an attack hold stays
            # airborne, a landing move still lands.
            _retarget(target, _is_jumpjet and not _land_on_arrival, level)
        return

    var final_cell := CellUtil.world_to_cell(_waypoints[_waypoints.size() - 1])
    if _exact_target or not _is_destination_taken(final_cell):
        var cell_center := CellUtil.cell_to_world(final_cell)
        var wait_target := _sub_slot_position if _has_sub_slot else cell_center
        # The unit keeps its own height: the target is a point on the map, at height 0.
        wait_target.y = _parent.global_position.y
        _parent.global_position = _parent.global_position.lerp(wait_target, 0.3)
        var has_arrived := _parent.global_position.distance_to(wait_target) < 0.05
        if not _is_jumpjet:
            if has_arrived:
                _parent.global_position = wait_target
            _snap_to_terrain()
        if has_arrived:
            if _is_jumpjet and _land_on_arrival and _vertical_state != VerticalState.GROUND:
                _vertical_state = VerticalState.DESCENDING
            _end_move(final_cell, true)
        return


## Distance on the ground plane, for everything that asks how far a unit still has to
## go: its height above a waypoint is no way to travel.
static func _ground_distance(a: Vector3, b: Vector3) -> float:
    return Vector2(a.x - b.x, a.z - b.z).length()


func squaref(v: float) -> float:
    return v * v


func _try_crush(cell: Vector2i) -> void:
    var enemies: Array = SpatialHash.instance.get_crushable_enemies_on_cell(cell, _player_id)
    for enemy in enemies:
        if not is_instance_valid(enemy):
            continue
        var hc := (enemy as Node3D).get_node_or_null("HealthComponent") as HealthComponent
        if hc:
            hc.kill(get_parent() as Node3D)


## One-time weight-based damage to breakable surfaces (ice) on cell entry.
## Units below the cracking threshold deal none, and floating units (hover,
## jumpjet flight) do not touch the surface. Damage is per entry, not per tick.
## Only active when the game enables the breakable-ice mechanic.
func _damage_ice(cell: Vector2i) -> void:
    if (
        not _breakable_ice_enabled()
        or _is_floating()
        or _weight < _ice_cracking_weight
        or SpatialHash.instance == null
    ):
        return
    for ice in SpatialHash.instance.get_ice_entities_on_cell(cell):
        if not is_instance_valid(ice):
            continue
        var hc := (ice as Node3D).get_node_or_null("HealthComponent") as HealthComponent
        if hc:
            hc.take_damage(roundi(_weight))


## True when the active game enables breakable-ice.
func _breakable_ice_enabled() -> bool:
    return GameContext.has_feature("breakable_ice")


func _apply_facing(direction: Vector3) -> void:
    if not is_instance_valid(_rotation_target):
        return
    var forward := Vector3(direction.x, 0.0, direction.z).normalized()
    if forward.length_squared() < 0.001:
        return
    var normal := (
        Vector3.UP if _stand_upright else _memoized_normal(_parent.global_position).normalized()
    )
    var projected := (forward - forward.dot(normal) * normal).normalized()
    if projected.length_squared() < 0.001:
        return
    var right := projected.cross(normal).normalized()
    var rot_basis := Basis()
    rot_basis.x = right
    rot_basis.y = normal
    rot_basis.z = -projected
    _rotation_target.global_transform.basis = rot_basis


## Books a sub-slot for the destination cell. `level` defaults to the mover's
## current surface; callers booking a deck destination pass the resolved
## `end_level` so the claim and the booked world Y land on the target surface.
func _assign_sub_slot_at_cell(cell: Vector2i, level: int = -1) -> void:
    var assign_level: int = _surface_level if level < 0 else level
    _has_sub_slot = false
    var slot: int = CellReservation.instance.reserve_sub_slot(
        cell, _parent, _assigned_slot, assign_level
    )
    if slot < 0:
        return
    _assigned_slot = slot
    _sub_slot_position = CellSubPositions.get_sub_position(cell, slot, -1, assign_level)
    _has_sub_slot = true


func _spline_segment() -> int:
    return clampi(floori(_spline_t), 0, maxi(0, _num_segments() - 1))


## Resolves the surface level the unit currently stands on from its cell and the
## path's per-waypoint levels. The level of either end of the current segment is
## used only while the unit's cell actually carries a deck at that level, so a
## unit on a deck stays at deck height until it physically leaves the deck cell
## and a unit under a deck never samples the deck above it.
func _update_surface_level() -> void:
    if _waypoint_levels.is_empty():
        _surface_level = _resolve_idle_surface_level()
        return
    var cell := CellUtil.world_to_cell(_parent.global_position)
    var seg := _spline_segment()
    var start_level: int = _waypoint_levels[clampi(seg, 0, _waypoint_levels.size() - 1)]
    var end_level: int = _waypoint_levels[clampi(seg + 1, 0, _waypoint_levels.size() - 1)]
    if start_level > 0 and _cell_has_surface(cell, start_level):
        _surface_level = start_level
    elif end_level > 0 and _cell_has_surface(cell, end_level):
        _surface_level = end_level
    else:
        _surface_level = 0


## Surface level of a waypoint, or the current surface when no level is recorded.
func _waypoint_level(index: int) -> int:
    return _waypoint_levels[index] if index < _waypoint_levels.size() else _surface_level


## Surface level the current move ends on, so a re-target stays on that surface.
func _destination_level() -> int:
    return _waypoint_level(_waypoints.size() - 1)


## Surface level of `cell` for a caller that names none: the unit's own level when
## the cell carries that deck, otherwise ground.
func _level_on_cell(cell: Vector2i) -> int:
    if _surface_level > 0 and _cell_has_surface(cell, _surface_level):
        return _surface_level
    return 0


func _cell_has_surface(cell: Vector2i, level: int) -> bool:
    if SpatialHash.instance == null:
        return true
    return SpatialHash.instance.has_bridge_on_cell(cell, level)


## Precomputes per-segment Catmull-Rom control points and 3D lengths from
## `_waypoints` at path-build time. Called from `_set_target_position`; guarded by
## `_path_generation` so any `_waypoints` rebuild invalidates stale baked data.
func _bake_spline() -> void:
    _path_generation += 1
    _baked_generation = _path_generation
    _baked_controls = []
    _baked_seg_len = PackedFloat32Array()
    var n := _waypoints.size()
    if n < 2:
        return
    _baked_seg_len.resize(n - 1)
    for i in range(n - 1):
        var p0 := _waypoints[maxi(0, i - 1)]
        var p1 := _waypoints[i]
        var p2 := _waypoints[mini(n - 1, i + 1)]
        var p3 := _waypoints[mini(n - 1, i + 2)]
        _baked_controls.append([p0, p1, p2, p3])
        _baked_seg_len[i] = p1.distance_to(p2)


## Segment length read, precomputed at bake time. Falls back to a live distance
## when the baked data is stale (path rebuilt without baking).
func _segment_length(seg: int) -> float:
    if _baked_generation == _path_generation and seg >= 0 and seg < _baked_seg_len.size():
        return _baked_seg_len[seg]
    return _waypoints[seg].distance_to(_waypoints[seg + 1])


func _get_spline_pos(t: float) -> Vector3:
    var n := _waypoints.size()
    var seg := clampi(floori(t), 0, maxi(0, n - 2))
    var local_t := clampf(t - float(seg), 0.0, 1.0)
    if _baked_generation == _path_generation and seg < _baked_controls.size():
        var c: Array = _baked_controls[seg]
        return SplineUtil._catmull_rom(c[0], c[1], c[2], c[3], local_t)
    return SplineUtil.evaluate(_waypoints, t)


func _get_spline_tangent(t: float) -> Vector3:
    var n := _waypoints.size()
    var seg := clampi(floori(t), 0, maxi(0, n - 2))
    var local_t := clampf(t - float(seg), 0.0, 1.0)
    if _baked_generation == _path_generation and seg < _baked_controls.size():
        var c: Array = _baked_controls[seg]
        return SplineUtil._catmull_rom_tangent(c[0], c[1], c[2], c[3], local_t)
    return SplineUtil.tangent(_waypoints, t)


func _build_blocked_cells(unblock_buildings: bool = false) -> Dictionary:
    var result: Dictionary = SpatialHash.instance.get_blocked_cells(_surface_level).duplicate()
    var cell := CellUtil.world_to_cell(_parent.global_position)
    result.erase(CellUtil.cell_level_key(cell, _surface_level))
    SpatialHash.instance.unblock_gates_for(result, _player_id)
    if not _shares_cell and _crusher:
        result.merge(SpatialHash.instance.get_crusher_blocking_cells(_player_id))
    elif not _shares_cell:
        result.merge(SpatialHash.instance.get_shared_cells(_surface_level))
    if unblock_buildings:
        for key in SpatialHash.instance.get_building_cells():
            result.erase(key)
    else:
        var building_cells := SpatialHash.instance.get_building_cells()
        for key in SpatialHash.instance.get_reserved():
            if not building_cells.has(key):
                result.erase(key)
    return result


## True when the destination cell is occupied at `level` (default: see
## `_level_on_cell`). Buildings are permanent, ground-only facts (a deck above one
## is walkable, and so is a gate that lets this unit through), and grid entries with
## no MovementController are not mobile occupants. A sharing mover ignores other
## sharing units.
func _is_cell_occupied(cell: Vector2i, level: int = -1) -> bool:
    var query_level: int = level if level >= 0 else _level_on_cell(cell)
    # Registry probes settle most cells without allocating a snapshot: this runs
    # per spiral candidate and every tick for each waiting unit.
    var sh := SpatialHash.instance
    if not sh.has_entries(cell):
        return query_level == 0 and sh.is_building_solid_for(cell, _player_id)
    var idle_blocker := (
        sh.is_cell_blocked(cell, query_level)
        or (not _shares_cell and sh.get_shared_cell_count(cell, query_level) > 0)
    )
    # The registries count this unit too, so its own cell needs the snapshot.
    if idle_blocker and cell != CellUtil.world_to_cell(_parent.global_position):
        return true
    var occ := sh.get_cell_occupancy(cell, query_level, _parent)
    if occ.blocked or occ.moving:
        return true
    if occ.building and sh.is_building_solid_for(cell, _player_id):
        return true
    if _shares_cell:
        return false
    return occ.shared_count > 0 or occ.shared_moving


## True when a path cannot lead over the cell. Units that are only passing do not count: a
## new path would be the same one, and units that meet would plan again and again.
func _is_cell_closed(cell: Vector2i, level: int) -> bool:
    var sh := SpatialHash.instance
    return (
        sh.is_cell_blocked(cell, level)
        or (not _shares_cell and sh.get_shared_cell_count(cell, level) > 0)
        or (level == 0 and sh.is_building_solid_for(cell, _player_id))
    )


## True when a unit at its destination has to leave the cell to somebody else. Of several
## units on their way to one cell the first one there keeps it. If each made way for the
## others, all would go on to the same next cell together, again and again.
func _is_destination_taken(cell: Vector2i) -> bool:
    if not _is_cell_occupied(cell):
        return false
    var level := _level_on_cell(cell)
    if level == 0 and SpatialHash.instance.is_building_solid_for(cell, _player_id):
        return true
    for entry in SpatialHash.instance.get_entries(cell, level):
        var other := entry.mc as MovementController
        if not is_instance_valid(other) or other == self:
            continue
        if _shares_cell and other._shares_cell:
            continue
        if not other._is_heading_for(cell):
            return true
    return false


## True when the unit has to go to another cell instead. A new move leaves the cell also to a
## unit that is on its way there. Once a move has begun the cell is its own: units that only
## pass through do not count, they will be gone.
func _is_destination_lost(cell: Vector2i, level: int, is_new_move: bool) -> bool:
    if not is_new_move:
        return (
            _is_cell_closed(cell, level)
            or SpatialHash.instance.get_entries(cell, level).any(_is_standing_in_the_way)
        )
    return (
        _is_cell_occupied(cell, level)
        or _get_claimed_cells().has(CellUtil.cell_level_key(cell, level))
    )


## True for a unit that waits on this cell for its way to another one to clear.
func _is_standing_in_the_way(entry: Dictionary) -> bool:
    if not is_instance_valid(entry.mc) or entry.mc == self:
        return false
    var other := entry.mc as MovementController
    return other._path_retries > 0 and not (_shares_cell and other._shares_cell)


## True while the unit is on its way to this cell and can still go elsewhere. The state is
## the live one: the registry learns only in the next frame that a unit has come to rest.
func _is_heading_for(cell: Vector2i) -> bool:
    return (
        is_moving()
        and not _exact_target
        and _path_retries == 0
        and not is_flying_mover()
        and CellUtil.world_to_cell(get_target_position()) == cell
    )


## Nearest passable cell to `cell`: the cell itself when passable, otherwise a
## spiral search for the closest free cell. Considers blocked cells, building
## footprints, gates, present units, cells other units drive to, and cells farther
## than `reach` from `target_pos`. Public for chasing destinations
## (CombatComponent) that must never aim into a blocked or building cell. Falls
## back to the unit's own cell (always passable) when the radius is exhausted,
## so it never returns a blocked destination. For a jumpjet it is a place to fire
## from, not to land on: any cell of the map will do.
func find_nearest_free_cell(
    cell: Vector2i, target_pos: Vector3 = Vector3.ZERO, reach: float = INF
) -> Vector2i:
    # Jumpjets book no places in the air. Kept in range here, all would hover at one point.
    var limit := INF if _is_jumpjet else reach
    var claimed := _get_claimed_cells()
    var is_unfit := func(c: Vector2i) -> bool:
        var gap := target_pos - CellUtil.cell_to_world(c)
        return (
            Vector2(gap.x, gap.z).length() > limit
            or claimed.has(CellUtil.cell_level_key(c, _level_on_cell(c)))
            or _is_no_place_to_stay(c)
            # A jumpjet also fires from above the water.
            or (not _is_jumpjet and not _can_rest_on(c, _level_on_cell(c)))
            or (_shares_cell and not _is_jumpjet and _is_cell_unavailable_for_sub_slot(c))
        )
    var free := _spiral_bounded(cell, false, is_unfit, true)
    if not is_unfit.call(free):
        return free
    return CellUtil.world_to_cell(_parent.global_position)


## True for an occupied cell and for a gate: a unit that waits in one keeps it open.
## A bridge above a gate is free: the gate stands on the ground.
func _is_no_place_to_stay(cell: Vector2i, level: int = -1) -> bool:
    var query_level: int = level if level >= 0 else _level_on_cell(cell)
    if query_level == 0 and SpatialHash.instance.get_gate(cell) != null:
        return true
    return _is_cell_occupied(cell, query_level)


func _find_nearest_free_idle_cell(
    cell: Vector2i, bounded: bool = false, level: int = -1
) -> Vector2i:
    var claimed := _get_claimed_cells()
    var is_taken := func(c: Vector2i) -> bool:
        var query_level: int = level if level >= 0 else _level_on_cell(c)
        return (
            claimed.has(CellUtil.cell_level_key(c, query_level))
            or _is_no_place_to_stay(c, query_level)
            or not _can_rest_on(c, query_level)
        )
    # Rather on this side of a river or a wall than on the other.
    var center_level: int = level if level >= 0 else _level_on_cell(cell)
    var is_cut_off := func(c: Vector2i) -> bool:
        var to_level: int = level if level >= 0 else _level_on_cell(c)
        return (
            is_taken.call(c)
            or not DeadEnds.is_same_side(_locomotor_data, cell, center_level, c, to_level)
        )
    # Without a free cell the unit would be sent to the taken one, and a search for a way
    # there costs the most: it goes on until its limit.
    var free := _spiral_bounded(cell, bounded, is_taken, _attack_approach, CROWD_RELOCATION_RADIUS)
    if is_cut_off.call(free):
        var near := _spiral_bounded(
            cell, bounded, is_cut_off, _attack_approach, CROWD_RELOCATION_RADIUS
        )
        if not is_cut_off.call(near):
            return near
    return free


## Cells to which other units are on their way and where this one could not stay with them,
## by `CellUtil.cell_level_key`. Read from the units, so a claim ends with the move. What an
## enemy is up to is not known.
func _get_claimed_cells() -> Dictionary:
    var claimed: Dictionary = {}
    for entry: Dictionary in SpatialHash.instance.all_entries():
        # A unit that was just freed stays registered until the next frame.
        if not is_instance_valid(entry.mc):
            continue
        var other: MovementController = entry.mc
        if other._state == State.IDLE or other == self or (_shares_cell and other._shares_cell):
            continue
        var other_id: int = entry.player_id
        if (
            other_id != _player_id
            and _player_id >= 0
            and other_id >= 0
            and PlayerManager.is_enemy(_player_id, other_id)
        ):
            continue
        if other.is_flying_mover() or other.is_underground():
            continue
        var cell := CellUtil.world_to_cell(other.get_target_position())
        claimed[CellUtil.cell_level_key(cell, other._destination_level())] = true
    return claimed


func _find_nearest_free_sub_slot_cell(
    cell: Vector2i, bounded: bool = false, level: int = -1
) -> Vector2i:
    return _spiral_bounded(
        cell, bounded, func(c: Vector2i) -> bool: return _is_cell_unavailable_for_sub_slot(c, level)
    )


## Spiral relocation that respects the player-order area when `bounded` is set:
## cells outside the order diamond (the visible outline inset by
## `BoundsSystem.ORDER_EDGE_INSET`, see `BoundsSystem.is_in_order_area`) count
## as occupied so an occupied-cell sidestep can't push the destination past the
## margin. AI/auto controllers leave `bounded` false and keep unbounded
## behavior, except jumpjets: no missing path stops them at the edge. They land
## inside the order area, and stay on the map when they look for a place to fire from.
func _spiral_bounded(
    cell: Vector2i,
    bounded: bool,
    is_occupied: Callable,
    to_fire: bool = _attack_approach,
    radius: int = JUMPJET_RELOCATION_RADIUS if _is_jumpjet else RELOCATION_RADIUS
) -> Vector2i:
    var own_cell := CellUtil.world_to_cell(_parent.global_position)
    if not bounded and not _is_jumpjet:
        return CellUtil.spiral_nearest_free(cell, radius, is_occupied, own_cell)
    var is_in_area: Callable = (
        BoundsSystem.is_in_map_bounds if to_fire and not bounded else BoundsSystem.is_in_order_area
    )
    return CellUtil.spiral_nearest_free(
        cell,
        radius,
        func(c: Vector2i) -> bool:
            if not is_in_area.call(c):
                return true
            return is_occupied.call(c),
        own_cell
    )


## True when a jumpjet cannot land on the cell: it is taken or a gate, or it is water or a
## cliff, which no missing path keeps the jumpjet away from.
func _is_destination_unusable(cell: Vector2i, level: int = -1) -> bool:
    var query_level: int = level if level >= 0 else _level_on_cell(cell)
    return not _can_rest_on(cell, query_level) or _is_no_place_to_stay(cell, query_level)


## True when the ground of the cell, or its deck at `level`, carries the unit.
func _can_rest_on(cell: Vector2i, level: int) -> bool:
    if not _locomotor_data:
        return true
    if level > 0:
        return _cell_has_surface(cell, level)
    return Pathfinder._is_terrain_passable(_locomotor_data, TerrainSystem.get_land_type(cell), cell)


func _find_landing_cell(cell: Vector2i, bounded: bool, level: int) -> Vector2i:
    return _spiral_bounded(
        cell, bounded, func(c: Vector2i) -> bool: return _is_destination_unusable(c, level)
    )


func _is_cell_unavailable_for_sub_slot(cell: Vector2i, level: int = -1) -> bool:
    var query_level: int = level if level >= 0 else _level_on_cell(cell)
    if not _can_rest_on(cell, query_level):
        return true
    if SpatialHash.instance.is_cell_blocked(cell, query_level):
        return true
    var key := CellUtil.cell_key(cell)
    # Buildings and bibs are ground-only facts.
    if (
        query_level == 0
        and (
            SpatialHash.instance.get_building_cells().has(key)
            or SpatialHash.instance.is_bib_cell(cell)
        )
    ):
        return true
    return CellReservation.instance.is_cell_full(cell, query_level)


func _scatter_blockers() -> void:
    var cell := CellUtil.world_to_cell(_parent.global_position)
    # ponytail: scatter only when truly boxed in — a free adjacent cell means
    # the mover can sidestep on its own; firing on any wait/path-fail shoved
    # idle vehicles around whenever infantry merely moved nearby.
    var boxed_in := true
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            if dx == 0 and dz == 0:
                continue
            if not SpatialHash.instance.is_cell_blocked(cell + Vector2i(dx, dz), _surface_level):
                boxed_in = false
                break
        if not boxed_in:
            break
    if not boxed_in:
        return
    var blocked := SpatialHash.instance.get_blocked_cells(_surface_level)
    for radius in range(1, 4):
        for dx in range(-radius, radius + 1):
            for dz in range(-radius, radius + 1):
                if abs(dx) != radius and abs(dz) != radius:
                    continue
                var ncell := cell + Vector2i(dx, dz)
                var nkey := CellUtil.cell_level_key(ncell, _surface_level)
                if not blocked.has(nkey):
                    continue
                if _scattered_this_frame.has(nkey):
                    continue
                var push_dir := Vector2i(sign(dx), sign(dz))
                var push_cell := ncell + push_dir
                if SpatialHash.instance.is_cell_blocked(push_cell, _surface_level):
                    continue
                var scatter_targets: Array[MovementController] = []
                for entry in SpatialHash.instance.get_entries(ncell, _surface_level):
                    var mc := entry.mc as MovementController
                    if (
                        mc
                        and mc != self
                        and mc.is_idle()
                        and not DeployComponent.is_entity_transitioning(mc._parent)
                        and not DockClientComponent.is_unloading_entity(mc._parent)
                        and not _is_enemy_unit(mc)
                        and mc._can_rest_on(push_cell, _surface_level)
                    ):
                        scatter_targets.append(mc)
                if scatter_targets.is_empty():
                    continue
                if not SpatialHash.instance.reserve_cell(push_cell, _surface_level):
                    continue
                _scattered_this_frame[nkey] = true
                SpatialHash.instance.force_reserve(ncell, _surface_level)
                for target in scatter_targets:
                    (
                        target
                        . _retarget(
                            CellUtil.cell_to_world(push_cell),
                            target.is_airborne_jumpjet(),
                            _surface_level,
                        )
                    )


func nudge_from_cell(blocking_cell: Vector2i) -> bool:
    var entries := SpatialHash.instance.get_entries(blocking_cell)
    for entry in entries:
        var mc := entry.mc as MovementController
        if mc and mc.is_idle():
            if _is_enemy_unit(mc) or DeployComponent.is_entity_transitioning(mc._parent):
                continue
            var free := _find_nearest_free_idle_cell(blocking_cell)
            mc._retarget(CellUtil.cell_to_world(free), mc.is_airborne_jumpjet())
            return true
    return false


## True when `other` is owned by an enemy player. Units without a resolvable
## owner on either side (missing StatsComponent or unset player_id) cannot be
## classified and are treated as non-hostile, matching the deploy scatter
## precedent (#164: opponents must never move each other's units).
func _is_enemy_unit(other: MovementController) -> bool:
    if other == null or other._parent == null:
        return false
    var own_stats := _parent.get_node_or_null("StatsComponent") as StatsComponent
    var other_stats := other._parent.get_node_or_null("StatsComponent") as StatsComponent
    if own_stats == null or other_stats == null:
        return false
    if own_stats.player_id < 0 or other_stats.player_id < 0:
        return false
    return PlayerManager.is_enemy(own_stats.player_id, other_stats.player_id)


## Resolves the surface level the unit stands on while idle from its own Y: the
## level whose walkable height is nearest the unit's current Y within a small
## tolerance (well under half a height step), tie-breaking to the lower level.
## Returns 0 when no surface matches. Floating/air units own their Y, so they are
## left on their current level.
func _resolve_idle_surface_level() -> int:
    if _is_floating():
        return _surface_level
    var pos_y: float = _parent.global_position.y
    var cell := CellUtil.world_to_cell(_parent.global_position)
    var tolerance: float = 0.25 * TerrainSystem.HEIGHT_STEP
    var best_level: int = 0
    var best_delta: float = INF
    for level in TerrainSystem.get_cell_surface_levels(cell):
        var delta: float = absf(TerrainSystem.get_cell_surface_height(cell, level) - pos_y)
        if delta > tolerance:
            continue
        # Levels iterate ascending, so a strictly-smaller test keeps the lower
        # level on a tie.
        if delta < best_delta:
            best_delta = delta
            best_level = level
    return best_level


func _snap_if_idle_cell_changed() -> void:
    var cell := CellUtil.world_to_cell(_parent.global_position)
    if _idle_snapped and cell == _idle_snap_cell:
        return
    _surface_level = _resolve_idle_surface_level()
    var idle_y := _memoized_smooth_height(_parent.global_position)
    _parent.global_position.y = idle_y + (_hover_height if _is_floating() else 0.0)
    _idle_snap_cell = cell
    _idle_snapped = true


func _snap_to_terrain(delta: float = 0.0) -> void:
    if _is_jumpjet:
        _update_vertical(delta)
        return
    var terrain_y := _memoized_smooth_height(_parent.global_position)
    var target_y := terrain_y + (_hover_height if _is_floating() else 0.0)
    _parent.global_position.y = lerpf(_parent.global_position.y, target_y, 0.95)


func _update_vertical(delta: float) -> void:
    if not _is_jumpjet:
        return
    var deck := _bridge_deck_height(_parent.global_position)
    var terrain_y := (
        deck
        if not is_nan(deck)
        else TerrainSystem.get_height_at_world_smooth(_parent.global_position)
    )
    match _vertical_state:
        VerticalState.GROUND:
            _parent.global_position.y = terrain_y
        VerticalState.AIR:
            _parent.global_position.y = terrain_y + _jumpjet_air_height
        VerticalState.ASCENDING:
            var target_air_y := terrain_y + _jumpjet_air_height
            _parent.global_position.y += move_speed * _vertical_split_factor() * delta
            if _parent.global_position.y >= target_air_y:
                _parent.global_position.y = target_air_y
                _vertical_state = VerticalState.AIR
        VerticalState.DESCENDING:
            _parent.global_position.y -= move_speed * _vertical_split_factor() * delta
            if _parent.global_position.y <= terrain_y:
                _parent.global_position.y = terrain_y
                _vertical_state = VerticalState.GROUND
                _land_on_arrival = false
                _touch_energy_barrier()


## For a unit that comes to the ground from above or below, which no blocked cell stops.
func _touch_energy_barrier() -> void:
    var cell := CellUtil.world_to_cell(_parent.global_position)
    var barrier := SpatialHash.instance.get_energy_barrier(cell)
    if barrier:
        barrier.touch(_parent)


func _apply_zone_desire(desired: VerticalState) -> void:
    if not _is_jumpjet:
        return
    if desired == _vertical_state:
        return
    match _vertical_state:
        VerticalState.GROUND:
            if desired == VerticalState.AIR:
                _vertical_state = VerticalState.ASCENDING
        VerticalState.AIR:
            if desired == VerticalState.GROUND:
                _vertical_state = VerticalState.DESCENDING
        VerticalState.ASCENDING:
            _vertical_state = (
                VerticalState.DESCENDING
                if desired == VerticalState.GROUND
                else VerticalState.ASCENDING
            )
        VerticalState.DESCENDING:
            _vertical_state = (
                VerticalState.ASCENDING
                if desired == VerticalState.AIR
                else VerticalState.DESCENDING
            )


func get_order_for_target(
    target: Node3D,
    _target_cell: Vector2i,
    target_pos: Vector3,
    modifiers: Dictionary,
) -> OrderResult:
    # An entity target only yields a move under ALT force-move; otherwise the
    # click is a selection/targeting concern and this component stays silent.
    if target and not modifiers.get(OrderResult.MOD_FORCE_MOVE, false):
        return null
    var queued: bool = modifiers.get(OrderResult.MOD_QUEUED, false)
    return OrderResult.new(
        CursorState.Type.MOVE,
        5,
        null,
        target_pos,
        queued,
        func() -> void:
            RepairClientComponent.abandon(_parent)
            move_to(target_pos),
    )


## Returns the ramp factor (0.0 to 1.0) to apply to the step speed.
## When locomotor has neither accelerate nor decelerate, returns 1.0 (no ramping).
func _get_ramp_factor() -> float:
    if not _locomotor_data:
        return 1.0
    if not _locomotor_data.accelerate and not _locomotor_data.decelerate:
        return 1.0
    return clampf(_ramp_speed / move_speed, 0.0, 1.0)


## Update the ramp speed for the current frame based on accelerate/decelerate flags.
## This is called during MOVING state only (rotating and wait freeze the ramp).
func _update_ramp_speed(delta: float) -> void:
    # Initialize ramp rates lazily (needed because configure is called after _ready).
    # ponytail: no _ramp_speed reset here — it would clobber the decel-only cruise
    # start from the move intents; field default and IDLE branch already zero it.
    if _ramp_accel_rate == 0.0 and _rules:
        _ramp_accel_rate = move_speed / _rules.ramp_accel_time
        _ramp_decel_rate = move_speed / _rules.ramp_decel_time

    if _locomotor_data.accelerate:
        # Accelerate toward cruise (move_speed). Factors like split/veteran/slope/terrain
        # multiply on top via the step chain, not inside the ramp target.
        _ramp_speed = move_toward(_ramp_speed, move_speed, _ramp_accel_rate * delta)

    if _locomotor_data.decelerate and not _waypoints.is_empty():
        # Decelerate: compute braking envelope from remaining distance
        var dist_remaining := _ground_distance(get_target_position(), _parent.global_position)
        var decel_limit := sqrt(2.0 * _ramp_decel_rate * dist_remaining)
        # Only apply crawl floor while braking envelope is the limiting term.
        # This lets fresh moves start from 0, while still preventing Zeno creep near arrival.
        if decel_limit < move_speed:
            _ramp_speed = minf(_ramp_speed, decel_limit)
            if _rules:
                var crawl_floor: float = move_speed * _rules.ramp_crawl_fraction
                _ramp_speed = maxf(_ramp_speed, crawl_floor)


# --- Flight (fly locomotors) ---
#
# Aircraft fly straight at their target, over everything, and come down on the
# topmost surface of the cell they stop on.


## Straight flight to `target`. A target the aircraft may not come down on is
## replaced by the nearest cell where it may, unless `keep_target` is set.
func _set_flight_target(target: Vector3, keep_target: bool, bounded: bool, internal: bool) -> void:
    if not keep_target:
        target = CellUtil.cell_to_world(find_landing_cell(CellUtil.world_to_cell(target), bounded))
    target.y = _surface_height_at(target)
    CellReservation.instance.reserve_sub_slot(
        CellUtil.world_to_cell(target), _parent, -1, AIR_LEVEL
    )
    _exact_target = keep_target
    _has_sub_slot = false
    _waypoints = PackedVector3Array([_parent.global_position, target])
    _waypoint_levels = PackedInt32Array([AIR_LEVEL, AIR_LEVEL])
    _bake_spline()
    _spline_t = 0.0
    if is_instance_valid(_rotation_target):
        _rotation_yaw = _rotation_target.global_rotation.y
    _state = State.ROTATING
    if debug_show_path:
        DebugVisualizer.draw_path(get_path(), _parent.global_position, _waypoints, 0)
    if not internal:
        movement_started.emit()


func _tick_flight(delta: float) -> void:
    if _state == State.IDLE:
        _settle(delta)
        return
    _surface_level = AIR_LEVEL
    _approach_height(_flight_height, delta)
    var target := get_target_position()
    var to_target := target - _parent.global_position
    to_target.y = 0.0
    var aligned := face_toward(target, delta)
    if _state == State.ROTATING and not aligned:
        return
    _state = State.MOVING
    var step := move_speed * _speed_jitter * _veteran_speed_mult * delta
    if to_target.length() > step:
        _parent.global_position += to_target.normalized() * step
        return
    _parent.global_position += to_target
    var cell := CellUtil.world_to_cell(target)
    # The cell may have been taken since the order.
    if not _exact_target and not can_land_on(cell):
        var free := find_landing_cell(cell)
        if free != cell:
            _set_flight_target(CellUtil.cell_to_world(free), false, false, true)
            return
    SpatialHash.instance.release_cell(cell, _top_level(cell))
    _end_move(cell, true)


## Comes to rest, or stays up while there is something below.
func _settle(delta: float) -> void:
    var generation: int = TerrainSystem.height_snapshot_generation
    if (
        _idle_snapped
        and _parent.global_position == _last_position
        and _rest_generation == generation
    ):
        return
    if _surface_level == AIR_LEVEL:
        var cell := CellUtil.world_to_cell(_parent.global_position)
        if not can_land_on(cell):
            _approach_height(_flight_height, delta)
            return
        # Taken from here on, so that nothing drives below while it comes down.
        _surface_level = _top_level(cell)
    var before := _parent.global_position.y
    _approach_height(rest_height, delta)
    _idle_snapped = _parent.global_position.y == before
    _last_position = _parent.global_position
    _rest_generation = generation


## Flies on to the next cell and stops there, like a ground unit.
func _stop_flight() -> void:
    var ahead := Vector3.ZERO
    if _state == State.MOVING:
        ahead = get_target_position() - _parent.global_position
        ahead.y = 0.0
    var stop_pos := _parent.global_position + ahead.limit_length(CellUtil.CELL_SIZE)
    _set_flight_target(stop_pos, false, false, true)


func _approach_height(height: float, delta: float) -> void:
    var climb := move_speed * 0.5 * delta
    var before: float = _parent.global_position.y
    var target_y: float = _surface_height_at(_parent.global_position) + height
    _parent.global_position.y = move_toward(before, target_y, climb)
    var goal: float = 1.0 if height == _flight_height else 0.0
    if _flight_height <= rest_height or flight_progress == goal:
        return
    # Cover the same fraction of the remaining pose as of the remaining travel.
    # This keeps cruise steady over ridges, fits a landing to the actual clearance
    # on arrival and lets an interrupted landing reverse from the current pose.
    var after: float = _parent.global_position.y
    var share: float = goal
    # The transform stores float32, while the target height is a float64.
    if not is_equal_approx(after, target_y):
        var step: float = clampf(inverse_lerp(before, target_y, after), 0.0, 1.0)
        share = lerpf(flight_progress, goal, step)
    if share != flight_progress:
        flight_progress = share
        flight_progress_changed.emit(share)


## True when an aircraft has come down to its rest height.
func is_settled() -> bool:
    var rest_y := _surface_height_at(_parent.global_position) + rest_height
    return (
        _state == State.IDLE
        and _surface_level != AIR_LEVEL
        and absf(_parent.global_position.y - rest_y) < 0.01
    )


## False when an order of the local player may not send this unit to `cell`: some
## types do not fly to ground that was never explored (TS `MoveToShroud`).
func accepts_destination(cell: Vector2i) -> bool:
    return (
        _moves_to_shroud
        or not ShroudSystem.is_grid_ready()
        or ShroudSystem.cell_state_to_local(cell) != ShroudSystem.STATE_SHROUD
    )


func can_land_on(cell: Vector2i) -> bool:
    if landing_rule.is_valid():
        return landing_rule.call(cell)
    return is_clear_landing(cell)


## True when the cell is free and firm ground: the topmost surface counts, so a
## bridge deck is fine where the ground below it is not.
func is_clear_landing(cell: Vector2i) -> bool:
    if not BoundsSystem.is_in_play_area(cell):
        return false
    var level := _top_level(cell)
    if _landing_locomotor and not can_stand_on(_landing_locomotor, cell):
        return false
    return not _is_cell_occupied(cell, level) and not _is_air_claimed(cell)


## True when another aircraft flies to `cell` or waits above it. The spatial hash
## knows aircraft in the air by where they are, not by where they come down. Of
## several that wait for one cell, the first in its slots may land.
func _is_air_claimed(cell: Vector2i) -> bool:
    if not _is_fly:
        return false
    for slot in CellSubPositions.get_slot_count():
        var claimant := CellReservation.instance.get_slot_owner(cell, slot, AIR_LEVEL)
        if claimant:
            return claimant != _parent
    return false


## True when the topmost surface of `cell` is passable for `mover`.
static func can_stand_on(mover: Locomotor, cell: Vector2i) -> bool:
    var land: String = TerrainSystem.get_land_type(cell, _top_level(cell))
    return Pathfinder._is_terrain_passable(mover, land, cell)


## Nearest cell the aircraft may come down on; `cell` itself when there is none.
func find_landing_cell(cell: Vector2i, bounded: bool = false) -> Vector2i:
    return CellUtil.spiral_first_free(
        cell,
        LANDING_SCAN_RADIUS,
        func(c: Vector2i) -> bool:
            if bounded and not BoundsSystem.is_in_order_area(c):
                return true
            return not can_land_on(c)
    )


## Nearest cell to `stop_pos` from which an aircraft reaches `target_pos` and which
## no other aircraft has taken. The own cell when there is none.
func find_firing_cell(stop_pos: Vector3, target_pos: Vector3, reach: float) -> Vector2i:
    var is_unfit := func(cell: Vector2i) -> bool:
        var gap := target_pos - CellUtil.cell_to_world(cell)
        if Vector2(gap.x, gap.z).length() > reach:
            return true
        return _is_cell_occupied(cell) or _is_air_claimed(cell)
    var wanted := CellUtil.world_to_cell(stop_pos)
    var found := CellUtil.spiral_first_free(wanted, LANDING_SCAN_RADIUS, is_unfit)
    if is_unfit.call(found):
        return CellUtil.world_to_cell(_parent.global_position)
    return found


## Puts a unit that was carried onto the topmost surface of `cell`, standing still.
func place_at_rest(cell: Vector2i) -> void:
    _parent.global_position = CellUtil.cell_to_world(cell)
    _parent.global_position.y = _surface_height_at(_parent.global_position)
    _surface_level = _top_level(cell)
    _last_position = _parent.global_position
    _idle_snapped = false
    if is_instance_valid(_rotation_target):
        _rotation_yaw = _rotation_target.global_rotation.y
        _apply_facing(-_rotation_target.global_transform.basis.z)


static func _top_level(cell: Vector2i) -> int:
    return TerrainSystem.get_cell_surface_levels(cell).back()


static func _surface_height_at(pos: Vector3) -> float:
    var cell := CellUtil.world_to_cell(pos)
    var level := _top_level(cell)
    if level > 0:
        return TerrainSystem.get_cell_surface_height(cell, level)
    return TerrainSystem.get_height_at_world_smooth(pos)
