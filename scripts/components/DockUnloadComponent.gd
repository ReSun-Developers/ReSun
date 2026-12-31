class_name DockUnloadComponent extends Node

## Fallback bales per real second when no rules are active.
const DEFAULT_UNLOAD_RATE: float = 2.0
## A load leaves in many small steps whose sum ends just below the whole number.
const ROUNDING: float = 0.001

## Bales drained per real second. Negative = use the active rules'
## `refinery_unload_rate`; 0 = unload disabled (host evicts the docker).
@export var unload_rate: float = -1.0
## Resource categories this dock accepts (e.g. ["tiberium"]). Empty = accepts all.
@export var accepted_resource_categories: PackedStringArray = PackedStringArray()

var _economy_manager: Node = null
## Value not yet booked, per resource category: less than one credit each.
var _unbooked: Dictionary[String, float] = {}
var _transfer: ContainerTransfer = ContainerTransfer.new(self)


func _ready() -> void:
    _economy_manager = EconomyManager
    var dock := get_parent().get_node_or_null("DockHostComponent") as DockHostComponent
    if dock:
        dock.docker_undocked.connect(_on_docker_undocked)
    # A dock that closes lets its docker go without `docker_undocked`.
    var transition := StructureTransitionComponent.of(get_parent())
    if transition:
        transition.phase_changed.connect(_on_transition_phase_changed)
    set_process(false)


func _exit_tree() -> void:
    _transfer.end()


func configure(data: EntityData) -> void:
    accepted_resource_categories = data.accepted_resource_categories


## Effective bales/second: the component override when set (>= 0), otherwise the
## active rules' `refinery_unload_rate`, otherwise the generic fallback.
func get_effective_unload_rate() -> float:
    if unload_rate >= 0.0:
        return unload_rate
    var rules := GlobalRules.get_current()
    if rules:
        return rules.refinery_unload_rate
    return DEFAULT_UNLOAD_RATE


func begin_unload() -> void:
    set_process(true)
    # Reset stale timer so the full unload duration is covered.
    var dock := get_parent().get_node_or_null("DockHostComponent") as DockHostComponent
    if dock:
        dock.reset_stale_timer()


func _on_docker_undocked(_docker: Node) -> void:
    set_process(false)
    _transfer.end()


func _on_transition_phase_changed() -> void:
    _transfer.end()


func _process(delta: float) -> void:
    var dock := get_parent().get_node_or_null("DockHostComponent") as DockHostComponent
    if not dock or not dock.current_docker:
        set_process(false)
        _transfer.end()
        return

    var docker_node := dock.current_docker as Node
    if not is_instance_valid(docker_node):
        dock.leave_dock(docker_node)
        set_process(false)
        return

    # current_docker is the DockClientComponent; cargo lives on its parent entity.
    var entity := docker_node.get_parent() as Node3D
    var transport: TransportComponent = null
    if entity:
        transport = entity.get_node_or_null("TransportComponent") as TransportComponent
    if not transport or transport.get_cargo_total() <= 0.0:
        dock.leave_dock(docker_node)
        return

    # Validate cargo categories — reject if any cargo type is not accepted.
    if not _validate_cargo(transport):
        dock.leave_dock(docker_node)
        return

    var bales_to_unload := get_effective_unload_rate() * delta
    var removed := 0.0
    var rules := GlobalRules.get_current()

    for type_id in transport.cargo.keys():
        var available: float = transport.cargo[type_id]
        var to_remove := minf(bales_to_unload, available)
        if to_remove > 0.0:
            var rt: ResourceType = null
            if rules:
                rt = rules.get_resource_type(type_id)
            var value := rt.value if rt else 1.0
            var category := rules.get_resource_category(type_id) if rt else ""
            _unbooked[category] = _unbooked.get(category, 0.0) + to_remove * value
            transport.remove_cargo(type_id, to_remove)
            bales_to_unload -= to_remove
            removed += to_remove
            if bales_to_unload <= 0.0:
                break

    # Only refresh the host's stale clock on real progress: a docker that cannot
    # drain (e.g. unload_rate <= 0) must still be evicted by the host timeout.
    if removed > 0.0:
        dock.reset_stale_timer()

    _book_value()

    if transport.get_cargo_total() <= 0.0:
        dock.leave_dock(docker_node)
    elif removed > 0.0:
        var seconds_left := transport.get_cargo_total() / get_effective_unload_rate()
        _transfer.advance(entity, delta, seconds_left, transport.get_cargo_share())


## Adds the whole credits of each category to the owner's storage of that category. A type
## that the rules do not know counts as the primary one.
func _book_value() -> void:
    for category in _unbooked:
        var amount := floori(_unbooked[category] + ROUNDING)
        if amount <= 0:
            continue
        _unbooked[category] -= float(amount)
        # Credits belong to the refinery, never to the docker.
        var owner_id := DockHostComponent.resolve_owner_id(get_parent())
        if owner_id >= 0 and _economy_manager:
            _economy_manager.add(owner_id, amount, "harvest", category)


## False when a harvester that collects `categories` could never unload here. An empty list
## stands for every category, on either side.
func accepts_any_of(categories: PackedStringArray) -> bool:
    if accepted_resource_categories.is_empty() or categories.is_empty():
        return true
    for category in categories:
        if category in accepted_resource_categories:
            return true
    return false


func _validate_cargo(transport: TransportComponent) -> bool:
    if accepted_resource_categories.is_empty():
        return true
    var rules := GlobalRules.get_current()
    for type_id in transport.cargo.keys():
        if transport.cargo[type_id] <= 0.0:
            continue
        var category := ""
        if rules:
            category = rules.get_resource_category(type_id)
        if category.is_empty():
            category = type_id
        if category not in accepted_resource_categories:
            return false
    return true
