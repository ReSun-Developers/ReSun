class_name CarryallComponent extends Node

## Lets an aircraft pick up one vehicle, fly it somewhere and set it down (#582).
##
## A carried vehicle keeps its place in the scene tree, so its health, rank, load
## and passengers stay as they are. Its components are switched off and it leaves
## the entity groups: it blocks nothing, cannot be selected or hit, and does not
## act. Only its art stays on, and it follows the aircraft.

enum State { EMPTY, APPROACH, LOWER, LOADED }

## Set on a vehicle that an aircraft is on its way to or carries: the aircraft.
const CARRIER_META: StringName = &"carryall_carrier"
## Set on a vehicle while it hangs below an aircraft.
const CARRIED_META: StringName = &"carryall_carried"
const PLAY_GROUPS: Array[StringName] = [&"entities", &"selectable", &"drag_selectable"]
## Distance on the ground plane within which the aircraft counts as above the vehicle.
const ABOVE_DISTANCE: float = 0.05

var _state: State = State.EMPTY
var _cargo_offset: Vector3 = Vector3.ZERO
var _entity: Node3D = null
var _mc: MovementController = null
## The vehicle being fetched or carried.
var _vehicle: Node3D = null
var _vehicle_mc: MovementController = null
## Set the load down at the end of the current flight.
var _set_down_pending: bool = false
## A flight started by this component, not by an order.
var _own_flight: bool = false
var _left_groups: Array[StringName] = []
## Component of the carried vehicle -> its process mode before the lift.
var _paused: Dictionary = {}


func configure(data: EntityData) -> void:
    _cargo_offset = data.cargo_offset


func _ready() -> void:
    _entity = get_parent() as Node3D
    _mc = _entity.get_node_or_null("MovementController") as MovementController
    if _mc == null:
        push_error("CarryallComponent: %s cannot move" % _entity.name)
        set_physics_process(false)
        return
    _mc.movement_started.connect(_on_movement_started)
    var health := _entity.get_node_or_null("HealthComponent") as HealthComponent
    if health:
        health.health_zero.connect(_on_destroyed.bind(health))


## An aircraft removed without being shot down takes its load along.
func _exit_tree() -> void:
    var load_node := _vehicle if _state == State.LOADED else null
    _let_go()
    if is_instance_valid(load_node) and _entity.is_queued_for_deletion():
        load_node.queue_free()


func _physics_process(delta: float) -> void:
    match _state:
        State.APPROACH:
            _tick_approach()
        State.LOWER:
            _tick_lower(delta)
        State.LOADED:
            _hang_load()
            if _set_down_pending and _mc.is_idle():
                _tick_set_down()


## True while `vehicle` hangs below an aircraft and is out of play.
static func is_carried(vehicle: Node) -> bool:
    return is_instance_valid(vehicle) and vehicle.has_meta(CARRIED_META)


func get_load() -> Node3D:
    return _vehicle if _state == State.LOADED else null


func can_pick_up(vehicle: Node3D) -> bool:
    if _mc == null or _state == State.LOADED:
        return false
    if not is_instance_valid(vehicle) or vehicle == _entity or not vehicle.is_inside_tree():
        return false
    var stats := vehicle.get_node_or_null("StatsComponent") as StatsComponent
    var health := vehicle.get_node_or_null("HealthComponent") as HealthComponent
    var mover := vehicle.get_node_or_null("MovementController") as MovementController
    if stats == null or health == null or mover == null:
        return false
    if not stats.is_vehicle() or health.current_health <= 0 or mover.is_flying_mover():
        return false
    if vehicle.has_meta(CARRIER_META) and vehicle.get_meta(CARRIER_META) != _entity:
        return false
    return _is_friendly(stats) and not _is_busy(vehicle, mover)


func pick_up(vehicle: Node3D) -> void:
    if not can_pick_up(vehicle):
        return
    _let_go()
    _vehicle = vehicle
    _vehicle_mc = vehicle.get_node("MovementController") as MovementController
    vehicle.set_meta(CARRIER_META, _entity)
    _hold_still(vehicle)
    # Connected last: only orders given after this one call the lift off.
    _vehicle_mc.movement_started.connect(_abandon)
    vehicle.tree_exiting.connect(_abandon)
    (vehicle.get_node("HealthComponent") as HealthComponent).health_zero.connect(_abandon)
    _fly_to_vehicle()


## Sets the load down below, or on the nearest suitable cell.
func set_down_here() -> void:
    if _state != State.LOADED:
        return
    _mc.stop()
    _set_down_pending = true


## Stop command: calls a lift off; a load stays on the hook.
func cancel_order() -> void:
    _set_down_pending = false
    if _state != State.LOADED:
        _abandon()


func get_order_for_target(
    target: Node3D,
    _target_cell: Vector2i,
    target_pos: Vector3,
    modifiers: Dictionary,
) -> OrderResult:
    if target == null:
        return null
    var queued: bool = modifiers.get(OrderResult.MOD_QUEUED, false)
    if target == _entity:
        if _state != State.LOADED or SelectionManager.selected_entities.size() != 1:
            return null
        return OrderResult.new(
            CursorState.Type.DEPLOY, 15, target, target_pos, queued, set_down_here
        )
    if not can_pick_up(target):
        return null
    return OrderResult.new(
        CursorState.Type.TOTE, 10, target, target_pos, queued, pick_up.bind(target)
    )


func _is_friendly(stats: StatsComponent) -> bool:
    var own := _entity.get_node_or_null("StatsComponent") as StatsComponent
    if own == null:
        return false
    if own.player_id == stats.player_id:
        return true
    if own.player_id < 0 or stats.player_id < 0:
        return false
    return not PlayerManager.is_enemy(own.player_id, stats.player_id)


## Occupied in a way that a lift would tear apart, or out of the hook's reach.
func _is_busy(vehicle: Node3D, mover: MovementController) -> bool:
    if DeployComponent.is_entity_transitioning(vehicle) or mover.is_underground():
        return true
    var transport := vehicle.get_node_or_null("TransportComponent") as TransportComponent
    if transport and transport.is_unloading():
        return true
    # A depot lets its unit go at any time. One that was sent there after this aircraft
    # had claimed it follows the newer order.
    var is_in_repair := RepairClientComponent.has_order(vehicle)
    if is_in_repair and vehicle == _vehicle:
        return true
    var dock := vehicle.get_node_or_null("DockClientComponent") as DockClientComponent
    if (
        dock
        and not is_in_repair
        and (
            dock.get_state() == DockClientComponent.State.ROTATING
            or dock.get_state() == DockClientComponent.State.UNLOADING
        )
    ):
        return true
    var cell := CellUtil.world_to_cell(vehicle.global_position)
    var level := mover.get_surface_level()
    if level == 0 and SpatialHash.instance.get_building_cells().has(CellUtil.cell_key(cell)):
        return true
    # Below a bridge deck.
    return TerrainSystem.get_cell_surface_levels(cell).back() > level


## The vehicle drops what it was doing and waits.
func _hold_still(vehicle: Node3D) -> void:
    RepairClientComponent.abandon(vehicle)
    var harvest := vehicle.get_node_or_null("HarvestComponent") as HarvestComponent
    if harvest:
        harvest.cancel_harvest(true)
    var combat := vehicle.get_node_or_null("CombatComponent") as CombatComponent
    if combat:
        combat.clear_target()
    var guard := vehicle.get_node_or_null("GuardComponent") as GuardComponent
    if guard:
        guard.clear_guard_area()
    _vehicle_mc.stop()


func _fly_to_vehicle() -> void:
    _state = State.APPROACH
    # Stay up until the vehicle stands still below.
    _mc.landing_rule = func(_cell: Vector2i) -> bool: return false
    _mc.rest_height = 0.0
    _own_flight = true
    # At rest it still knows the end of its last path, which may be anywhere.
    _mc.board(
        _vehicle_mc.get_target_position() if _vehicle_mc.is_moving() else _vehicle.global_position
    )
    _own_flight = false


func _tick_approach() -> void:
    if not can_pick_up(_vehicle):
        _abandon()
    elif _mc.is_idle() and _vehicle_mc.is_idle():
        if not _is_above_vehicle():
            _fly_to_vehicle()
            return
        _state = State.LOWER
        _mc.landing_rule = func(_cell: Vector2i) -> bool: return true
        _mc.rest_height = -_cargo_offset.y


func _tick_lower(delta: float) -> void:
    if not can_pick_up(_vehicle):
        _abandon()
        return
    if not _mc.is_idle() or not _vehicle_mc.is_idle() or not _is_above_vehicle():
        # Pushed aside without an order.
        _fly_to_vehicle()
        return
    var ahead := -_vehicle.global_transform.basis.z
    var aligned := _mc.face_toward(_entity.global_position + ahead, delta)
    if aligned and _mc.is_settled():
        _attach()


func _is_above_vehicle() -> bool:
    var apart := _vehicle.global_position - _entity.global_position
    return Vector2(apart.x, apart.z).length() < ABOVE_DISTANCE


func _attach() -> void:
    _state = State.LOADED
    _set_down_pending = false
    _vehicle.set_meta(CARRIED_META, true)
    _vehicle_mc.movement_started.disconnect(_abandon)
    var select := _vehicle.get_node_or_null("SelectComponent") as SelectComponent
    if select:
        if SelectionManager.hovered_entity == select:
            SelectionManager.clear_hover_preview()
        SelectionManager.remove_entity(select)
    var vision := _vehicle.get_node_or_null("VisionComponent") as VisionComponent
    if vision:
        vision.suspend()
    SpatialHash.instance.release_cell(
        CellUtil.world_to_cell(_vehicle.global_position), _vehicle_mc.get_surface_level()
    )
    _vehicle_mc.release_sub_slot()
    for child in _vehicle.get_children():
        if child is ArtComponent or child.process_mode == Node.PROCESS_MODE_DISABLED:
            continue
        _paused[child] = child.process_mode
        child.process_mode = Node.PROCESS_MODE_DISABLED
    for group in PLAY_GROUPS:
        if _vehicle.is_in_group(group):
            _vehicle.remove_from_group(group)
            _left_groups.append(group)
    SpatialHash.instance.rebuild()
    _mc.landing_rule = _can_set_down_on


## The reverse of `_attach()`.
func _detach() -> void:
    for group in _left_groups:
        _vehicle.add_to_group(group)
    _left_groups.clear()
    for child: Variant in _paused:
        if is_instance_valid(child):
            (child as Node).process_mode = _paused[child]
    _paused.clear()
    _vehicle.remove_meta(CARRIED_META)


func _hang_load() -> void:
    _vehicle.global_transform = _entity.global_transform * Transform3D(Basis(), _cargo_offset)


func _can_set_down_on(cell: Vector2i) -> bool:
    # An aircraft may land on a structure's bib to dock there, a load may not.
    if not _mc.is_clear_landing(cell) or SpatialHash.instance.is_bib_cell(cell):
        return false
    var locomotor := _vehicle_mc.get_locomotor_data()
    return locomotor == null or MovementController.can_stand_on(locomotor, cell)


func _tick_set_down() -> void:
    var cell := CellUtil.world_to_cell(_entity.global_position)
    if not _can_set_down_on(cell):
        if _mc.find_landing_cell(cell) == cell:
            # Nowhere to put it: the load stays on the hook until the next order.
            _set_down_pending = false
            return
        _own_flight = true
        _mc.move_to(_entity.global_position)
        _own_flight = false
    elif _mc.is_settled():
        _detach()
        _vehicle_mc.place_at_rest(cell)
        _let_go()
        SpatialHash.instance.rebuild()
        # Off the vehicle and down onto a cell of its own.
        _mc.move_to(_entity.global_position)


func _on_movement_started() -> void:
    if _own_flight:
        return
    if _state == State.LOADED:
        _set_down_pending = true
    elif _state != State.EMPTY:
        _let_go()


## Gives up the vehicle without an order for the aircraft, which lands nearby.
func _abandon() -> void:
    if _state == State.EMPTY:
        return
    _let_go()
    if not _entity.is_inside_tree() or _entity.is_queued_for_deletion():
        return
    if _mc.is_moving():
        _mc.stop()
    else:
        _mc.move_to(_entity.global_position)


## Drops every tie to the vehicle.
func _let_go() -> void:
    if is_instance_valid(_vehicle):
        _vehicle.remove_meta(CARRIER_META)
        if _vehicle_mc.movement_started.is_connected(_abandon):
            _vehicle_mc.movement_started.disconnect(_abandon)
        if _vehicle.tree_exiting.is_connected(_abandon):
            _vehicle.tree_exiting.disconnect(_abandon)
        var health := _vehicle.get_node_or_null("HealthComponent") as HealthComponent
        if health and health.health_zero.is_connected(_abandon):
            health.health_zero.disconnect(_abandon)
    _vehicle = null
    _vehicle_mc = null
    _state = State.EMPTY
    _set_down_pending = false
    _left_groups.clear()
    _paused.clear()
    if _mc:
        _mc.landing_rule = Callable()
        _mc.rest_height = 0.0


## The load goes down with the aircraft, whatever is below, and so does everybody in
## it. The kills are credited to whoever shot the aircraft down.
func _on_destroyed(health: HealthComponent) -> void:
    var load_node := get_load()
    _let_go()
    if load_node == null:
        return
    var attacker := health.last_attacker if is_instance_valid(health.last_attacker) else null
    var victims: Array[Node3D] = [load_node]
    var transport := load_node.get_node_or_null("TransportComponent") as TransportComponent
    if transport:
        victims.append_array(transport.passenger_nodes)
        transport.eject_all()
    for victim in victims:
        var victim_health := victim.get_node_or_null("HealthComponent") as HealthComponent
        if victim_health:
            victim_health.kill(attacker)
