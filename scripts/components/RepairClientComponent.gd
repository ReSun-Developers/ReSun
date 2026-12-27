class_name RepairClientComponent extends Node

## Takes the order "go to that service depot" for a vehicle or aircraft. The sibling
## DockClientComponent does the driving and queueing; this component keeps the errand
## until the unit is whole, and drives it off the pad afterwards.

## Seconds before a unit that lost its slot asks again.
const RETRY_SECONDS: float = 1.0

## The depot this unit was ordered to, or null.
var _depot: Node3D = null
var _retry: float = 0.0
var _client: DockClientComponent = null


func _ready() -> void:
    _client = get_parent().get_node_or_null("DockClientComponent") as DockClientComponent
    if _client:
        _client.dock_undocked.connect(_on_dock_undocked)
        _client.dock_cancelled.connect(_on_dock_cancelled)
    set_process(false)


func _exit_tree() -> void:
    _set_depot(null)


## True from the order to go to a depot until the unit is whole or the order ends.
static func has_order(entity: Node) -> bool:
    var repair := entity.get_node_or_null("RepairClientComponent") as RepairClientComponent
    # Asked this way because `_depot` may be gone already.
    return repair != null and repair.is_processing()


## Ends the errand for a player order that replaces it.
static func abandon(entity: Node) -> void:
    # Also when the depot is gone: the client must not stop the new order one frame later.
    if has_order(entity):
        var repair := entity.get_node("RepairClientComponent") as RepairClientComponent
        repair._set_depot(null)
        repair._client.cancel()


func get_order_for_target(
    target: Node3D,
    _target_cell: Vector2i,
    target_pos: Vector3,
    modifiers: Dictionary,
) -> OrderResult:
    if not _can_go_to(target) or not _is_damaged():
        return null
    return OrderResult.new(
        CursorState.Type.ENTER,
        15,
        target,
        target_pos,
        modifiers.get(OrderResult.MOD_QUEUED, false),
        func() -> void: go_to(target),
    )


func go_to(depot: Node3D) -> void:
    # The same order again keeps the place in the queue.
    if not _can_go_to(depot) or depot == _depot:
        return
    _drop_other_orders()
    _set_depot(depot)
    _seek()


func _process(delta: float) -> void:
    if not is_instance_valid(_depot):
        _set_depot(null)
        return
    # A target the unit has not picked by itself is an order, and it replaces this one.
    var combat := get_parent().get_node_or_null("CombatComponent") as CombatComponent
    if combat and combat.is_engaged() and not combat.is_holding_ground():
        abandon(get_parent())
        return
    if _retry > 0.0:
        _retry -= delta
        if _retry <= 0.0:
            _seek()


func _seek() -> void:
    if not _can_go_to(_depot):
        # Captured or folding up in the meantime.
        _set_depot(null)
        return
    if not _client.seek_dock(get_parent() as Node3D, _depot):
        _retry = RETRY_SECONDS


func _set_depot(depot: Node3D) -> void:
    _depot = depot
    _retry = 0.0
    set_process(depot != null)


func _can_go_to(target: Node3D) -> bool:
    if _client == null or not is_instance_valid(target):
        return false
    if target.get_node_or_null("DockRepairComponent") == null:
        return false
    var host := target.get_node_or_null("DockHostComponent") as DockHostComponent
    return host != null and host.is_open() and DockHostComponent.owners_match(get_parent(), target)


func _is_damaged() -> bool:
    var health := get_parent().get_node_or_null("HealthComponent") as HealthComponent
    return health != null and not health.is_full_health()


func _drop_other_orders() -> void:
    var entity := get_parent()
    var harvest := entity.get_node_or_null("HarvestComponent") as HarvestComponent
    if harvest:
        harvest.cancel_harvest(true)
    else:
        _client.cancel()
    var transport := entity.get_node_or_null("TransportComponent") as TransportComponent
    if transport:
        transport.cancel_unload()
    var deploy := entity.get_node_or_null("DeployComponent") as DeployComponent
    if deploy:
        deploy.cancel_deploy()
    var combat := entity.get_node_or_null("CombatComponent") as CombatComponent
    if combat:
        combat.clear_target()
    var guard := entity.get_node_or_null("GuardComponent") as GuardComponent
    if guard:
        guard.clear_guard_area()


## The slot is gone: the work is done, or the host gave up on this unit.
func _on_dock_undocked(_docker: Node) -> void:
    if not is_instance_valid(_depot):
        return
    if _is_damaged():
        _retry = RETRY_SECONDS
        return
    var host := _depot.get_node("DockHostComponent") as DockHostComponent
    _set_depot(null)
    _leave_pad(host)


## The depot is gone or cannot be reached.
func _on_dock_cancelled() -> void:
    _set_depot(null)


func _leave_pad(host: DockHostComponent) -> void:
    var entity := get_parent() as Node3D
    var movement := entity.get_node_or_null("MovementController") as MovementController
    if movement == null:
        return
    var cell := host.find_wait_cell(movement.get_locomotor_data())
    if cell != CellUtil.world_to_cell(entity.global_position):
        movement.move_to(CellUtil.cell_to_world(cell))
