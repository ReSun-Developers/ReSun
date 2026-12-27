class_name FencePostComponent extends Node

## A post of a laser fence. Holds a `FenceRun` to a post of the same owner on each side,
## and switches the runs with its own state. Runs appear only when the post is placed,
## when its map is loaded, and when it changes its owner.

const COMPONENT_NAME: String = "FencePostComponent"

var data: EntityData = null
## Side of the post (WallConnections.SIDES) -> the run that starts there.
var runs: Dictionary[Vector2i, FenceRun] = {}

var _power: PowerComponent = null
var _stats: StatsComponent = null
var _transition: StructureTransitionComponent = null


static func of(entity: Node) -> FencePostComponent:
    if not is_instance_valid(entity):
        return null
    return entity.get_node_or_null(COMPONENT_NAME) as FencePostComponent


## Connects the posts of a map once all of its entities are there.
static func connect_all(entities: Array[Node3D]) -> void:
    var cells: Array[Vector2i] = []
    for entity in entities:
        var post := of(entity)
        if post and entity.is_inside_tree() and not entity.has_meta(EntityFactory.DETACHED_META):
            cells.append_array(post._connect_runs())
    # The tiberium of the map is not in the spatial hash yet.
    FenceRun.burn_resources(cells)


func configure(entity_data: EntityData) -> void:
    data = entity_data


func _ready() -> void:
    var entity := get_parent() as Node3D
    if Engine.is_editor_hint() or entity == null or entity.has_meta(EntityFactory.DETACHED_META):
        return
    _stats = entity.get_node_or_null("StatsComponent") as StatsComponent
    _stats.player_id_changed.connect(_on_owner_changed)
    _power = entity.get_node_or_null("PowerComponent") as PowerComponent
    if _power:
        _power.power_state_changed.connect(_on_power_state_changed)
    _transition = StructureTransitionComponent.of(entity)
    if _transition:
        _transition.phase_changed.connect(_on_phase_changed)
        _transition.opened.connect(_on_opened)
    var health := entity.get_node_or_null("HealthComponent") as HealthComponent
    if health:
        health.health_zero.connect(_remove_runs.bind(true))


func _exit_tree() -> void:
    _remove_runs(false)


func player_id() -> int:
    return _stats.player_id if _stats else -1


func cell() -> Vector2i:
    return CellUtil.world_to_cell((get_parent() as Node3D).global_position)


## Destroyed or sold: it is still there until the end of the frame.
func is_lost() -> bool:
    var health := get_parent().get_node_or_null("HealthComponent") as HealthComponent
    return get_parent().is_queued_for_deletion() or (health and health.current_health <= 0)


## Complete, with power and not being sold.
func is_working() -> bool:
    if StructureTransitionComponent.is_active_on(get_parent()):
        return false
    return _power == null or _power.is_online


func connect_runs() -> void:
    var cells := _connect_runs()
    if cells.any(SpatialHash.instance.has_resource_cell):
        FenceRun.burn_resources(cells)


## Shows an arm on each side that has a run.
func show_runs() -> void:
    var art := get_parent().get_node_or_null("ArtComponent") as ArtComponent
    if art:
        art.join_sides(FenceRun.mask_of(runs.keys()))


func _connect_runs() -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    if is_lost():
        return cells
    for found in FenceRun.find(data, cell(), player_id()):
        if not runs.has(found.side):
            found.build(self)
            cells.append_array(found.cells)
    show_runs()
    return cells


func _remove_runs(destroyed: bool) -> void:
    for run: FenceRun in runs.values():
        run.remove(destroyed)


func _refresh_runs() -> void:
    for run: FenceRun in runs.values():
        run.refresh()


func _on_power_state_changed(_is_online: bool) -> void:
    _refresh_runs()


## The end of the opening is left to `opened`: the power grid counts the post only then,
## and the fence must not flash up in a base without power.
func _on_phase_changed() -> void:
    if _transition.phase != StructureTransitionComponent.Phase.IDLE:
        _refresh_runs()


func _on_opened() -> void:
    # The power grid follows the owner from now on, and has to hear of a change first.
    _stats.player_id_changed.disconnect(_on_owner_changed)
    _stats.player_id_changed.connect(_on_owner_changed)
    _refresh_runs()


func _on_owner_changed() -> void:
    _remove_runs(false)
    connect_runs()
