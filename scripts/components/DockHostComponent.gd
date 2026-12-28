class_name DockHostComponent extends Node

## Local offset from the building's top-left cell to the dock cell.
@export_group("Dock Host")
@export var dock_position: Vector3 = Vector3.ZERO
## Rotation in degrees the docker entity snaps to when docking (e.g. -90 for west-facing).
@export var dock_rotation: float = 0.0
## Accepted dock type IDs (e.g. ["harvest"]). Empty = accepts all types.
@export var dock_types: PackedStringArray = PackedStringArray()
## Seconds to wait before promoting the next queued docker after the first.
## Delta-accumulated, so it stays frame-rate independent and scales with game speed.
@export var dock_wait_seconds: float = 0.2
## Seconds without progress after which the current client loses the slot. Progress
## is a cell it has not been on during this approach, the arrival, or cargo unloaded.
@export var stale_timeout: float = 5.0

## Every dock host in the tree, so that a client need not scan all entities.
const GROUP: StringName = &"dock_hosts"

var queue: Array[Node] = []
var current_docker: Node = null
var _entity_data: EntityData = null
var _dock_cell: Vector2i = Vector2i.ZERO
## Seconds accumulated toward the next promotion. Resets to 0 after promoting.
var _wait_seconds: float = 0.0
## Seconds since the current docker last made progress.
var _stale_timer: float = 0.0
## Cells the current docker has been on since it got the slot. A unit that is stuck
## moves to and fro on a few cells; one on a detour keeps finding new ones.
var _approach_cells: Dictionary = {}
## True when the old docker has undocked but the dock cell may still be occupied.
var _awaiting_vacate: bool = false
## Seconds since vacate began. Safety timeout to avoid permanent deadlock.
var _vacate_timer: float = 0.0
## Seconds to wait for the dock cell to clear before promoting anyway.
const VACATE_TIMEOUT: float = 3.0
## Cells looked at in the search for a wait cell.
const WAIT_SEARCH_CELLS: int = 200

## Emitted when a docker is accepted and begins docking.
signal docker_docked(docker: Node)
## Emitted when a docker leaves the dock (finished unloading or cancelled).
signal docker_undocked(docker: Node)
## Emitted when a queue slot becomes available for the next waiting docker.
signal slot_available
## Emitted when a docked client is evicted for taking too long.
signal dock_timeout(docker: Node)


func _ready() -> void:
    if Engine.is_editor_hint():
        return
    add_to_group(GROUP)
    _compute_dock_cell()
    var transition := StructureTransitionComponent.of(get_parent())
    if transition:
        transition.phase_changed.connect(_dismiss_if_closed)
    var power := get_parent().get_node_or_null("PowerComponent") as PowerComponent
    if power:
        power.switched.connect(_dismiss_if_closed)


func _exit_tree() -> void:
    if Engine.is_editor_hint():
        return
    _release_current_docker()
    _clear_queue("host freed")


## A sale or undeploy lets everyone go when the building starts to fold up, and so does
## switching it off.
func _dismiss_if_closed() -> void:
    if not is_open():
        _release_current_docker()
        _clear_queue("host closing")


## False once the building is being sold, undeployed or deleted, and while it is
## switched off.
func is_open() -> bool:
    var building := get_parent()
    if building and building.is_queued_for_deletion():
        return false
    if building and PowerComponent.is_switched_off_on(building):
        return false
    var transition := StructureTransitionComponent.of(building)
    return transition == null or transition.phase != StructureTransitionComponent.Phase.CLOSING


func configure(data: EntityData) -> void:
    _entity_data = data
    dock_position = data.dock_position
    dock_rotation = data.dock_rotation


func _get_foundation() -> Vector2i:
    var fc := get_parent().get_node_or_null("FoundationComponent") as FoundationComponent
    return fc.foundation if fc else Vector2i(1, 1)


func _compute_dock_cell() -> void:
    _dock_cell = CellUtil.world_to_cell(get_dock_world_position())


func get_dock_world_position() -> Vector3:
    var entity: Node3D = get_parent() as Node3D
    if not entity:
        return Vector3.ZERO
    var foundation: Vector2i = _get_foundation()
    var origin_cell: Vector2i = CellUtil.world_to_cell_origin(entity.global_position, foundation)
    var origin_world: Vector3 = CellUtil.cell_to_world(origin_cell)
    return origin_world + entity.global_transform.basis * dock_position


func is_cell_available(cell: Vector2i) -> bool:
    if not SpatialHash.instance:
        return true
    var occ := SpatialHash.instance.get_cell_occupancy(cell)
    return not (occ.building or occ.blocked or occ.reserved)


## Nearest free cell where a unit may wait for the dock or stand after it, or the
## dock cell itself when there is none. Spreads out from the dock over ground that
## `locomotor` can drive on, so there is always a way between the two.
##
## Waiting units must never close the way to the dock. They keep a cell away from it,
## from every pad and from anything impassable, so that no passage is plugged, and they
## use only one colour of the checkerboard: the other colour is connected diagonally.
## Where there is no such cell, any free one off the pads has to do.
func find_wait_cell(locomotor: Locomotor = null) -> Vector2i:
    var fallback := _dock_cell
    var cells: Array[Vector2i] = [_dock_cell]
    var seen: Dictionary = {_dock_cell: true}
    var next := 0
    while next < cells.size() and next < WAIT_SEARCH_CELLS:
        var cell := cells[next]
        next += 1
        var in_the_open := true
        for dx in range(-1, 2):
            for dz in range(-1, 2):
                var neighbor := cell + Vector2i(dx, dz)
                if neighbor == cell:
                    continue
                if not _can_cross(cell, neighbor, locomotor):
                    in_the_open = false
                    continue
                if neighbor == _dock_cell or _is_pad(neighbor):
                    in_the_open = false
                if not seen.has(neighbor):
                    seen[neighbor] = true
                    cells.append(neighbor)
        if _is_pad(cell) or not is_cell_available(cell):
            continue
        if in_the_open and (cell.x + cell.y) % 2 == 0:
            return cell
        if fallback == _dock_cell:
            fallback = cell
    return fallback


func _is_pad(cell: Vector2i) -> bool:
    return SpatialHash.instance != null and SpatialHash.instance.is_bib_cell(cell)


func _can_cross(from: Vector2i, to: Vector2i, locomotor: Locomotor) -> bool:
    if not CellUtil.is_in_diamond(to, TerrainSystem.grid_cells):
        return false
    if SpatialHash.instance:
        if SpatialHash.instance.get_building_cells().has(CellUtil.cell_key(to)):
            return false
    return Pathfinder.can_step(from, to, locomotor)


## Sends a unit that idles on the dock cell to a wait cell, unless it is an enemy's.
## True when anybody but `docker` is on the cell, idle or not.
func clear_dock_cell(docker: Node) -> bool:
    if not SpatialHash.instance:
        return false
    var occupied := false
    for entry: Dictionary in SpatialHash.instance.get_entries(_dock_cell):
        var mover := entry["mc"] as MovementController
        var entity := entry["node"] as Node3D
        if mover == null or entity == docker.get_parent():
            continue
        occupied = true
        if not mover.is_idle() or DeployComponent.is_entity_transitioning(entity):
            continue
        if PlayerManager.is_enemy(resolve_owner_id(self), resolve_owner_id(entity)):
            continue
        var cell := find_wait_cell(mover.get_locomotor_data())
        if cell != _dock_cell:
            mover.step_aside(cell)
    return occupied


## True when `cell` is the dock cell of a host that somebody uses or waits for.
static func is_dock_in_use(tree: SceneTree, cell: Vector2i) -> bool:
    for dock: DockHostComponent in tree.get_nodes_in_group(GROUP):
        if dock._dock_cell == cell:
            return dock.current_docker != null or dock._awaiting_vacate or not dock.queue.is_empty()
    return false


func has_dock_type(type: String) -> bool:
    return dock_types.is_empty() or type in dock_types


func get_entity_id() -> String:
    return _entity_data.id if _entity_data else ""


func get_queue_size() -> int:
    return queue.size()


## Dockers ahead of a newcomer: the current one and the queue. While the dock is
## vacated there is only the queue.
func get_effective_queue_size() -> int:
    return queue.size() + (1 if current_docker else 0)


## Owner id for an entity root or one of its components (-1 when unset).
## Components live one level below their entity, so check the node itself,
## then its parent.
static func resolve_owner_id(node: Node) -> int:
    if node == null:
        return -1
    var stats := node.get_node_or_null("StatsComponent") as StatsComponent
    if stats == null and node.get_parent() != null:
        stats = node.get_parent().get_node_or_null("StatsComponent") as StatsComponent
    return stats.player_id if stats and stats.player_id >= 0 else -1


## True when both nodes belong to the same player with a valid (>= 0) owner id.
static func owners_match(a: Node, b: Node) -> bool:
    var owner_id := resolve_owner_id(a)
    return owner_id >= 0 and owner_id == resolve_owner_id(b)


## Accept a docker into the dock. Returns true if docked immediately, false if queued.
## Nobody gets the slot while a docker vacates: _finish_vacate() hands it to the queue.
func request_dock(docker: Node) -> bool:
    if not is_open() or not owners_match(self, docker):
        return false
    if current_docker == docker:
        return true
    if current_docker == null and not _awaiting_vacate:
        _accept_docker(docker)
        return true
    if docker in queue:
        return false
    queue.append(docker)
    _wait_seconds = 0.0
    return false


func _accept_docker(docker: Node) -> void:
    current_docker = docker
    _stale_timer = 0.0
    _approach_cells.clear()
    _enters_new_cell()
    if SpatialHash.instance:
        SpatialHash.instance.force_reserve(_dock_cell)
    docker_docked.emit(docker)


## True when the current docker is on a cell it has not been on in this approach.
func _enters_new_cell() -> bool:
    var entity := current_docker.get_parent() as Node3D
    if entity == null or not entity.is_inside_tree():
        return false
    var cell := CellUtil.world_to_cell(entity.global_position)
    if _approach_cells.has(cell):
        return false
    _approach_cells[cell] = true
    return true


func _process(delta: float) -> void:
    # Vacate polling — wait for the old docker to physically leave the dock cell.
    if _awaiting_vacate:
        _vacate_timer += delta
        if _is_dock_cell_clear() or _vacate_timer >= VACATE_TIMEOUT:
            _finish_vacate()
        return

    # Stale client detection — evict if the current docker makes no progress.
    if current_docker and stale_timeout > 0.0:
        _stale_timer = 0.0 if _enters_new_cell() else _stale_timer + delta
        if _stale_timer >= stale_timeout:
            var stale_docker := current_docker
            dock_timeout.emit(stale_docker)
            leave_dock(stale_docker)
            return

    if queue.is_empty():
        return
    if current_docker != null:
        return
    _wait_seconds += delta
    if _wait_seconds >= dock_wait_seconds:
        _wait_seconds = 0.0
        # Find first valid client, discard dead entries.
        var docker: Node = null
        while not queue.is_empty():
            var candidate := queue.pop_front() as Node
            if is_instance_valid(candidate):
                docker = candidate
                break
        if docker:
            _accept_docker(docker)
            slot_available.emit()
            if docker.has_method("on_slot_available"):
                docker.on_slot_available()


## Remove a docker from the dock. If queued, removes from queue. If current, frees the slot.
func leave_dock(docker: Node) -> void:
    if current_docker == docker:
        current_docker = null
        _stale_timer = 0.0
        if not queue.is_empty():
            _awaiting_vacate = true
            _vacate_timer = 0.0
        docker_undocked.emit(docker)
        if not _awaiting_vacate and SpatialHash.instance:
            SpatialHash.instance.release_cell(_dock_cell)
    else:
        var idx := queue.find(docker)
        if idx >= 0:
            queue.remove_at(idx)


## Drop the current docker and give the dock cell back, for a host that leaves the
## world. While a docker vacates, the slot is empty but the cell is still held.
func _release_current_docker() -> void:
    var docker := current_docker
    if (docker or _awaiting_vacate) and SpatialHash.instance:
        SpatialHash.instance.release_cell(_dock_cell)
    current_docker = null
    _awaiting_vacate = false
    if is_instance_valid(docker) and docker.has_method("on_dock_cancelled"):
        docker.on_dock_cancelled()


## Purge the queue and notify each client.
func _clear_queue(_reason: String = "") -> void:
    while not queue.is_empty():
        var docker := queue.pop_front() as Node
        # on_dock_cancelled() cleans state without emitting signals — safe during teardown.
        if is_instance_valid(docker) and docker.has_method("on_dock_cancelled"):
            docker.on_dock_cancelled()
    _wait_seconds = 0.0


## Reset the stale timer — called when unloading begins so the timeout
## covers the full unload duration, not just the approach.
func reset_stale_timer() -> void:
    _stale_timer = 0.0


## Returns true if no entity from the "entities" group occupies the dock cell.
func _is_dock_cell_clear() -> bool:
    if not SpatialHash.instance:
        return true
    var entries: Array = SpatialHash.instance.get_entries(_dock_cell)
    return entries.is_empty()


## Release the dock cell reservation and promote the next queued docker.
## Skips dead clients in queue. Caller (_process) already verified the
## dock cell is clear or vacate timeout has elapsed.
func _finish_vacate() -> void:
    _awaiting_vacate = false
    _vacate_timer = 0.0
    if SpatialHash.instance:
        SpatialHash.instance.release_cell(_dock_cell)

    # Find the first valid client in queue, discarding dead entries.
    var next_docker: Node = null
    while not queue.is_empty():
        var candidate := queue.pop_front() as Node
        if is_instance_valid(candidate):
            next_docker = candidate
            break

    if next_docker:
        _accept_docker(next_docker)
        slot_available.emit()
        if current_docker.has_method("on_slot_available"):
            current_docker.on_slot_available()
