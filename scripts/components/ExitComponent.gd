class_name ExitComponent extends Node

## Defines where units spawn and exit from a building.
## Offsets are in local space (world units relative to building origin).
## Uses building.to_global() for world positioning, same as DockHostComponent.

## Local-space offset where unit appears inside building.
@export_group("Exit")
@export var spawn_offset: Vector3 = Vector3.ZERO
## Local-space offset where unit exits to (e.g., south side of building).
@export var exit_offset: Vector3 = Vector3.ZERO
## Rotation in degrees the unit faces after exit.
@export var exit_facing: int = 0
## Seconds to wait after spawn before unit starts moving to exit (door animation time).
@export var exit_delay: float = 0.0

## Emitted after unit is positioned at spawn point.
signal unit_spawned(unit: Node3D)
## Emitted when the unit is out of the building or will never come out: destroyed, loaded
## or carried off. The next one may follow.
signal exit_completed

## Until a unit that came to a halt inside is sent out again.
const RETRY_SECONDS: float = 1.0

## The unit inside the building. It can be freed at any time, so `_is_leaving` tells
## whether there is one.
var _unit: Node3D = null
var _is_leaving: bool = false
var _delay_timer: float = 0.0
## Null when the unit has got another order.
var _rally_component: RallyPointComponent = null
## Goal (Vector3) of an order that the unit can only follow once it is out, or null.
var _next_goal: Variant = null


func configure(data: EntityData) -> void:
    spawn_offset = data.spawn_offset
    exit_offset = data.exit_offset
    exit_facing = data.exit_facing
    exit_delay = data.exit_delay


func _process(delta: float) -> void:
    if not _is_leaving:
        return
    if not _is_on_its_own():
        _finish_exit(null)
    elif _delay_timer > 0.0:
        _delay_timer -= delta
        if _delay_timer <= 0.0:
            _start_exit()
    elif _mover_of(_unit) == null or not _is_inside():
        _finish_exit(_unit)
    elif _mover_of(_unit).is_idle():
        # At rest on the bib it is out of the way of the door and the next unit.
        var cell := CellUtil.world_to_cell(_unit.global_position)
        if SpatialHash.instance.is_bib_cell(cell):
            _rally_component = null
            _next_goal = null
            _finish_exit(_unit)
        else:
            _delay_timer = RETRY_SECONDS


func on_unit_produced(unit: Node3D) -> void:
    var building := get_parent() as Node3D
    if not building:
        return

    # Position unit at spawn offset (local space → world)
    unit.global_position = building.to_global(spawn_offset)

    # Set facing
    unit.rotation.y = deg_to_rad(exit_facing)

    _watch_orders(false)
    _unit = unit
    _is_leaving = true
    _next_goal = null
    _rally_component = building.get_node_or_null("RallyPointComponent") as RallyPointComponent
    _watch_orders(true)

    # Defer exit movement until door animation time elapses
    _delay_timer = exit_delay
    if exit_delay <= 0.0:
        _start_exit()

    unit_spawned.emit(unit)


func _start_exit() -> void:
    var mc := _mover_of(_unit)
    if mc:
        mc.release_sub_slot()
    _watch_orders(false)
    _move_to_exit(_unit, (get_parent() as Node3D).to_global(exit_offset))
    _watch_orders(true)


## False when the unit is gone or something else moves it.
func _is_on_its_own() -> bool:
    return (
        is_instance_valid(_unit)
        and _unit.is_inside_tree()
        and not _unit.is_queued_for_deletion()
        and not CarryallComponent.is_carried(_unit)
    )


## Over the footprint, bib included.
func _is_inside() -> bool:
    var foundation := get_parent().get_node_or_null("FoundationComponent") as FoundationComponent
    if foundation == null:
        return false
    var at := _unit.global_position
    var nearest := foundation.nearest_world_point(at)
    return is_equal_approx(nearest.x, at.x) and is_equal_approx(nearest.z, at.z)


func _mover_of(unit: Node3D) -> MovementController:
    return unit.get_node_or_null("MovementController") as MovementController


func _watch_orders(on: bool) -> void:
    var mc := _mover_of(_unit) if is_instance_valid(_unit) else null
    if mc == null or mc.movement_started.is_connected(_on_other_order) == on:
        return
    if on:
        mc.movement_started.connect(_on_other_order)
        mc.order_blocked_inside.connect(_on_order_blocked_inside)
    else:
        mc.movement_started.disconnect(_on_other_order)
        mc.order_blocked_inside.disconnect(_on_order_blocked_inside)


func _on_order_blocked_inside(target: Vector3) -> void:
    _next_goal = target


func _on_other_order() -> void:
    _rally_component = null
    _next_goal = null
    _delay_timer = 0.0


## `unit` is null when it did not come out by itself. The way to the rally point is its
## own business.
func _finish_exit(unit: Node3D) -> void:
    _watch_orders(false)
    var goal: Variant = _next_goal
    if goal == null and _rally_component and _rally_component.has_rally_point():
        goal = _rally_component.get_target_position()
    _unit = null
    _is_leaving = false
    _delay_timer = 0.0
    _rally_component = null
    _next_goal = null
    if unit and goal != null:
        var mc := _mover_of(unit)
        if mc:
            mc.move_to(goal)
    exit_completed.emit()


func _move_to_exit(unit: Node3D, exit_pos: Vector3) -> void:
    var exit_cell := CellUtil.world_to_cell(exit_pos)
    var target_cell := _find_free_near(exit_cell)
    var target_pos := CellUtil.cell_to_world(target_cell)

    # Nudge any idle unit blocking the target cell
    if target_cell != exit_cell:
        _nudge_blocker(target_cell)

    var mc := unit.get_node_or_null("MovementController") as MovementController
    if mc:
        mc.exit_move(target_pos)


func _nudge_blocker(cell: Vector2i) -> void:
    var owner_id := _owner_player_id()
    var entries := SpatialHash.instance.get_entries(cell)
    for entry in entries:
        var mc: MovementController = entry.get("mc", null)
        if mc and mc.is_idle():
            if _entry_is_enemy(entry, owner_id):
                continue
            var free := _find_free_near(cell)
            mc.move_to(CellUtil.cell_to_world(free))
            return


## Player that owns this exit's building — the only side allowed to nudge
## blockers off its own exit (opponents' units must never be moved by it, #164).
func _owner_player_id() -> int:
    var building := get_parent() as Node3D
    if building == null:
        return -1
    var stats := building.get_node_or_null("StatsComponent") as StatsComponent
    return stats.player_id if stats else -1


func _entry_is_enemy(entry: Dictionary, owner_id: int) -> bool:
    if owner_id < 0:
        return false
    var node: Node3D = entry.get("node")
    if not is_instance_valid(node):
        return false
    var stats := node.get_node_or_null("StatsComponent") as StatsComponent
    if not stats or stats.player_id < 0:
        return false
    return PlayerManager.is_enemy(owner_id, stats.player_id)


func _find_free_near(cell: Vector2i) -> Vector2i:
    if _is_cell_available(cell):
        return cell
    for radius in range(1, 6):
        for dx in range(-radius, radius + 1):
            for dz in range(-radius, radius + 1):
                if abs(dx) != radius and abs(dz) != radius:
                    continue
                var candidate := cell + Vector2i(dx, dz)
                if _is_cell_available(candidate):
                    return candidate
    return cell


func _is_cell_available(cell: Vector2i) -> bool:
    return SpatialHash.instance.is_cell_free_for_unit_exit(cell)
