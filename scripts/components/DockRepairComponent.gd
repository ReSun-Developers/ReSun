class_name DockRepairComponent extends Node

## The service a depot gives to the vehicle or aircraft on its pad: one repair step
## after the other, paid by the owner. Uses the building's DockHostComponent for the
## slot and the queue. Also shows the work: floor lights and arm.

## Emitted when the work starts, pauses, goes on and ends.
signal repairing_changed(is_repairing: bool)

## Frames in the minute that the rules count repair rates in.
const FRAMES_PER_RULE_MINUTE: float = 900.0

var is_repairing: bool = false:
    set(value):
        if value == is_repairing:
            return
        is_repairing = value
        _show_work()
        repairing_changed.emit(value)

var _host: DockHostComponent = null
## The client on the pad, or null.
var _docker: DockClientComponent = null
## Seconds until the next step.
var _step_delay: float = 0.0
var _arm: DepotArm = null


func _ready() -> void:
    _host = get_parent().get_node_or_null("DockHostComponent") as DockHostComponent
    if _host:
        _host.docker_docked.connect(_clear_plate)
    _arm = DepotArm.new(_art())
    set_process(false)


## Sends idle units off the plate when the next unit gets the slot, unless they are an
## enemy's. One that was stopped or parked there would keep everyone else out.
func _clear_plate(docker: Node) -> void:
    var depot := get_parent() as Node3D
    var foundation := depot.get_node_or_null("FoundationComponent") as FoundationComponent
    if foundation == null or SpatialHash.instance == null:
        return
    var pad := CellUtil.world_to_cell(_host.get_dock_world_position())
    var origin := CellUtil.world_to_cell_origin(depot.global_position, foundation.foundation)
    for cell in foundation.get_foundation_cells(origin):
        for entry in SpatialHash.instance.get_entries(cell):
            var unit := entry.node as Node3D
            var movement := entry.mc as MovementController
            if movement == null or unit == docker.get_parent() or not movement.is_idle():
                continue
            if movement.is_airborne_jumpjet() or DeployComponent.is_entity_transitioning(unit):
                continue
            var unit_owner := DockHostComponent.resolve_owner_id(unit)
            if PlayerManager.is_enemy(DockHostComponent.resolve_owner_id(depot), unit_owner):
                continue
            # Straight outwards, so that several units do not head for the same cell.
            var out := pad + (cell - pad) * 2
            var locomotor := movement.get_locomotor_data()
            if (
                cell == pad
                or not _host.is_cell_available(out)
                or not _host._can_cross(cell, out, locomotor)
            ):
                out = _host.find_wait_cell(locomotor)
            movement.step_aside(out)


## Called by the client that has arrived on the pad.
func begin_repair() -> void:
    _docker = _host.current_docker as DockClientComponent
    _step_delay = 0.0
    set_process(true)


func _process(delta: float) -> void:
    if not _is_docker_on_pad():
        _end()
        return
    # Waiting for credits is no reason to lose the slot.
    _host.reset_stale_timer()
    _step_delay -= delta
    if _step_delay <= 0.0:
        _step_delay += step_seconds()
        _step()


func _is_docker_on_pad() -> bool:
    if not is_instance_valid(_docker) or _host.current_docker != _docker:
        return false
    var cell := CellUtil.world_to_cell((_docker.get_parent() as Node3D).global_position)
    if cell == CellUtil.world_to_cell(_host.get_dock_world_position()):
        return true
    # Pushed off the pad: it gives up the slot, and its RepairClientComponent asks again.
    _host.leave_dock(_docker)
    return false


func _end() -> void:
    _docker = null
    is_repairing = false
    set_process(false)


func _step() -> void:
    var entity := _docker.get_parent()
    var health := entity.get_node_or_null("HealthComponent") as HealthComponent
    if health and not health.is_full_health():
        var stats := entity.get_node_or_null("StatsComponent") as StatsComponent
        var cost := step_cost(stats.cost if stats else 0, health.max_health)
        var payer := DockHostComponent.resolve_owner_id(entity)
        # Asked first: a refused deduct() reports missing funds at every step.
        if not Cheats.no_cost and not EconomyManager.can_afford(payer, cost):
            is_repairing = false
            return
        EconomyManager.deduct(payer, cost, "repair")
        health.heal(step_health())
        is_repairing = true
    if health == null or health.is_full_health():
        var docker := _docker
        _end()
        _host.leave_dock(docker)


static func step_health() -> int:
    var rules := GlobalRules.get_current()
    return maxi(rules.repair_step if rules else 8, 1)


## Whole frames, like the original counts them.
static func step_seconds() -> float:
    var rules := GlobalRules.get_current()
    var rate := rules.unit_repair_rate if rules else 0.016
    var fps := rules.logic_fps if rules else 30.0
    return maxf(ceilf(rate * FRAMES_PER_RULE_MINUTE), 1.0) / fps


## Credits for one step. Both divisions drop the remainder, as in the original, so a
## full repair costs a little less than `repair_percent` of the price.
static func step_cost(price: int, max_health: int) -> int:
    var rules := GlobalRules.get_current()
    var percent := rules.repair_percent if rules else 0.2
    @warning_ignore("integer_division")
    var steps := maxi(max_health / step_health(), 1)
    @warning_ignore("integer_division")
    return maxi(int(price / steps * percent), 1)


func _art() -> ArtComponent:
    return get_parent().get_node_or_null("ArtComponent") as ArtComponent


func _show_work() -> void:
    var art := _art()
    if art == null:
        return
    if is_repairing:
        art.play_clip(AnimClipData.Role.PRODUCTION, "", true)
    else:
        art.rest_clip(AnimClipData.Role.PRODUCTION)
    _arm.set_working(is_repairing)
