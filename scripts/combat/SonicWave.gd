class_name SonicWave extends Node

## The shot of a sonic weapon: a wave that grows from the muzzle to the target, stays
## there, and fades out from the muzzle on. In every logic tick it does the ambient damage
## to everybody in the cells below it, friend and foe, but not to the shooter. It follows
## the turret and the target for as long as the shooter goes on attacking that target.

## Logic ticks from the shot until the wave is gone.
const TICKS: int = 100
## Ticks it takes to grow to its full length, and again to fade out.
const GROW_TICKS: int = 20
## The wave lets go of a target this much farther away than the range of the weapon.
const LOSE_RANGE: float = CellUtil.SQRT2
## Width of the original: 100 leptons to each side.
const HALF_WIDTH: float = 100.0 / 128.0
## The picture ends this much above the end of the way, so that the ground does not hide it:
## 50 leptons, as in the original.
const LIFT := Vector3.UP * (50.0 / 128.0)
## So the reach of `SpatialHash.get_cell_victims` is the same above and below the surface.
const ABOVE_SURFACE: float = (SpatialHash.REACH_DOWN - SpatialHash.REACH_UP) / 2.0

var _weapon: WeaponData = null
var _shooter: Node3D = null
var _combat: CombatComponent = null
var _target: Node3D = null
var _at_ground: bool = false
## Where the wave starts and ends, now.
var _from: Vector3
var _to: Vector3
## Gives the muzzle while the wave follows.
var _muzzle: Callable
var _ticks_left: int = TICKS
## The part of the way that the wave covers, 0 at the muzzle and 1 at the target, in ticks
## of growth.
var _head: int = 0
var _tail: int = 0
var _following: bool = true
var _strip: BeamRenderer.Beam = null
## The cells below the whole way behind that of the muzzle, the height of the surface there
## that is hurt, and the part of the way where each begins. Kept while the ends stay where they are.
var _cells: Array[Vector2i] = []
var _heights: PackedFloat32Array = []
var _starts: PackedFloat32Array = []


## Starts a wave of `combat`'s entity. `target` may be null for a shot at the ground point
## `ground_pos`. `muzzle` returns the transform of the muzzle at any time.
static func fire(
    weapon: WeaponData,
    combat: CombatComponent,
    target: Node3D,
    ground_pos: Vector3,
    muzzle: Callable
) -> SonicWave:
    var wave := SonicWave.new()
    wave._weapon = weapon
    wave._combat = combat
    wave._shooter = combat.get_parent() as Node3D
    wave._target = target
    wave._at_ground = target == null
    wave._muzzle = muzzle
    wave._from = muzzle.call().origin
    wave._to = ground_pos if target == null else WeaponDetonation.body_middle(target)
    World.spawn_container(World.Bucket.EFFECTS, wave._shooter.get_parent()).add_child(wave)
    return wave


func _enter_tree() -> void:
    MatchClock.tick.connect(_on_tick)
    _strip = FxSystem.start_wave(_from, _to + LIFT, HALF_WIDTH)


func _exit_tree() -> void:
    if MatchClock.tick.is_connected(_on_tick):
        MatchClock.tick.disconnect(_on_tick)
    _drop_strip()


func _on_tick(_frame: int) -> void:
    _ticks_left -= 1
    _following = _following and _ticks_left >= GROW_TICKS and _follow()
    if not _following:
        _tail += 1
    if _tail >= GROW_TICKS:
        MatchClock.tick.disconnect(_on_tick)
        _drop_strip()
        queue_free()
        return
    _head = mini(_head + 1, GROW_TICKS)
    _show()
    # A wave without its shooter only fades out.
    if HealthComponent.is_alive(_shooter):
        _damage()


## Moves the ends of the wave to the muzzle and the target. False when the shooter does not
## attack this target any more, or it is too far away.
func _follow() -> bool:
    if not _is_in_play(_shooter) or not (_at_ground or _is_in_play(_target)):
        return false
    var reach := _weapon.attack_range * CellUtil.CELL_SIZE * LOSE_RANGE
    if not _combat.is_attacking(_target, _to, reach):
        return false
    var from: Vector3 = _muzzle.call().origin
    var to := _to if _at_ground else WeaponDetonation.body_middle(_target)
    if from != _from or to != _to:
        _from = from
        _to = to
        _cells.clear()
    return true


static func _is_in_play(entity: Variant) -> bool:
    return HealthComponent.is_alive(entity) and not CombatComponent.is_out_of_play(entity)


func _find_cells() -> void:
    var length := _from.distance_to(_to)
    _heights.clear()
    _starts.clear()
    for point in CellUtil.points_in_cells(_from, _to).slice(1):
        var cell := CellUtil.world_to_cell(point)
        _cells.append(cell)
        _heights.append(_surface_height(cell, point.y))
        _starts.append(_from.distance_to(point) / length)


## The wave hurts who stands in a cell, whether the ground there rises above it or falls away
## below it, as in the original. On a bridge it hurts who is on the deck when it passes over
## that, and else who is below.
static func _surface_height(cell: Vector2i, height: float) -> float:
    var surface: float = TerrainSystem.get_cell_surface_height(cell)
    for level: int in SpatialHash.instance.get_bridge_levels(cell):
        var deck: float = TerrainSystem.get_cell_surface_height(cell, level)
        if height > deck - SpatialHash.REACH_UP:
            surface = deck
    return surface


## A structure takes the damage once for each of its cells below the wave, as in the
## original.
func _damage() -> void:
    if SpatialHash.instance == null:
        return
    if _cells.is_empty():
        _find_cells()
    var tail := float(_tail) / GROW_TICKS
    var head := float(_head) / GROW_TICKS
    for i in _cells.size():
        if _starts[i] > head:
            break
        if i + 1 < _cells.size() and _starts[i + 1] <= tail:
            continue
        var height := _heights[i] + ABOVE_SURFACE
        for victim in SpatialHash.instance.get_cell_victims(_cells[i], height, _shooter):
            # An earlier victim may have taken this one with it.
            if is_instance_valid(victim):
                WeaponDetonation.scorch(_weapon, _shooter, victim)


func _show() -> void:
    if _strip == null:
        return
    _strip.from = _from
    _strip.to = _to + LIFT
    _strip.tail = float(_tail) / GROW_TICKS
    _strip.head = float(_head) / GROW_TICKS


func _drop_strip() -> void:
    if _strip:
        _strip.lasting = false
        # The renderer uses the record again for another beam.
        _strip = null
