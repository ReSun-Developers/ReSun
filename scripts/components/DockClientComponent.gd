class_name DockClientComponent extends Node

enum State { IDLE, MOVING, ROTATING, UNLOADING, QUEUED }

## Entity IDs this unit is allowed to dock with (e.g. ["GDI_REFINERY"]). Empty = any.
@export_group("Dock Client")
@export var can_dock_with: PackedStringArray = PackedStringArray()
## Cells added to a host's distance per docker that uses it or waits there. Only
## ranks the hosts: a busy one is still found when there is no better one.
@export var occupancy_penalty: float = 10.0

var _state: int = State.IDLE
var _reserved_host: Node3D = null
var _queued_host: Node3D = null
var _target_host: Node3D = null
var _dock_id: String = ""
var _mc: MovementController = null
var _retry_cooldown: float = 0.0
## The host left the world or cannot be reached; `dock_cancelled` follows on the next tick.
var _host_lost: bool = false
## Hosts that turned out to have no way to them, by instance id. The value is the
## terrain generation it was seen in: a repaired bridge makes the entry void.
var _cut_off_hosts: Dictionary = {}
## Where this unit stood when it last found a host cut off.
var _cut_off_cell: Vector2i = NO_CELL
## Cell this unit has reserved next to a dock, to wait there or to be out of the way.
var _wait_cell: Vector2i = NO_CELL

const DOCK_CELL_RETRY_COOLDOWN: float = 1.0
const NO_CELL: Vector2i = Vector2i.MAX

## Emitted when no compatible dock host is reachable or all are full.
signal dock_slot_failed
## Emitted when docking is cancelled (timeout, pathfinding failure, or player cancel).
signal dock_cancelled
## Emitted when the dock host undocks this client (cargo fully unloaded).
signal dock_undocked(docker: Node)


func _ready() -> void:
    _mc = get_parent().get_node_or_null("MovementController") as MovementController
    if _mc:
        _mc.arrived.connect(_on_arrived)
        _mc.pathfinding_failed.connect(_on_pathfinding_failed)


func _exit_tree() -> void:
    cancel()


func configure(data: EntityData) -> void:
    _dock_id = data.dock
    can_dock_with = [data.dock] if not data.dock.is_empty() else []


func get_dock_id() -> String:
    return _dock_id


## True while `entity` turns or unloads on the pad of a refinery. Nobody may push it off
## then: it would drive around without its container. A depot lets its unit go.
static func is_unloading_entity(entity: Node) -> bool:
    var client := entity.get_node_or_null("DockClientComponent") as DockClientComponent
    return (
        client != null
        and client._state in [State.ROTATING, State.UNLOADING]
        and is_instance_valid(client._target_host)
        and client._target_host.has_node("DockUnloadComponent")
    )


func is_reserved() -> bool:
    return is_instance_valid(_reserved_host)


func get_state() -> int:
    return _state


func _process(delta: float) -> void:
    if _host_lost:
        _host_lost = false
        if _mc:
            _mc.stop()
        dock_cancelled.emit()

    if _retry_cooldown > 0.0:
        _retry_cooldown -= delta
        if _retry_cooldown <= 0.0:
            if _state == State.MOVING and is_instance_valid(_target_host):
                _move_to_dock(_target_host)
            elif _state == State.QUEUED and is_instance_valid(_queued_host):
                if _try_bind_host(_queued_host):
                    _queued_host = null
                    _target_host = _reserved_host
                    _state = State.MOVING
                    _move_to_dock(_target_host)

    match _state:
        State.ROTATING:
            _process_rotation(delta)
        State.UNLOADING:
            pass


func _process_rotation(delta: float) -> void:
    if not is_instance_valid(_target_host):
        _cancel_dock()
        return
    var dock := _target_host.get_node_or_null("DockHostComponent") as DockHostComponent
    if not dock:
        _cancel_dock()
        return
    var repair := _target_host.get_node_or_null("DockRepairComponent") as DockRepairComponent
    if repair:
        # A depot takes the unit the way it stands.
        _state = State.UNLOADING
        repair.begin_repair()
        return
    var entity := get_parent() as Node3D
    if not entity:
        return
    var target_yaw := deg_to_rad(dock.dock_rotation)
    var step := deg_to_rad(_mc.rotation_speed) * delta if _mc else deg_to_rad(180.0) * delta
    var diff := angle_difference(entity.rotation.y, target_yaw)
    if abs(diff) < 0.05:
        entity.rotation.y = target_yaw
        _begin_unload()
    else:
        entity.rotation.y += sign(diff) * minf(step, abs(diff))


func _begin_unload() -> void:
    if not is_instance_valid(_target_host):
        _cancel_dock()
        return
    _state = State.UNLOADING
    var dock_unload := _target_host.get_node_or_null("DockUnloadComponent") as DockUnloadComponent
    if dock_unload:
        dock_unload.begin_unload()


## Attempt to begin docking. Returns true when the client engaged (entered
## MOVING or QUEUED), false when it could not (client busy, retry cooldown, or
## no compatible host found). Callers use the result to schedule a retry rather
## than assuming the seek succeeded. A specific host is an order: it replaces a
## dock at another host, and changes nothing when the client already uses this one.
func seek_dock(parent: Node3D, specific_host: Node3D = null) -> bool:
    if _is_closing(specific_host):
        return false
    if specific_host:
        if specific_host == _target_host or specific_host == _queued_host:
            return true
        if _state != State.IDLE:
            cancel()
    if _state != State.IDLE or _retry_cooldown > 0.0:
        return false

    _host_lost = false
    _disconnect_host_signal()

    var host := specific_host if specific_host else find_nearest_host(parent)
    if not host:
        dock_slot_failed.emit()
        return false
    _cut_off_hosts.erase(host.get_instance_id())
    if _try_bind_host(host):
        _target_host = host
        _state = State.MOVING
        _move_to_dock(host)
    else:
        _queued_host = host
        _state = State.QUEUED
        _move_to_wait_cell(host.get_node_or_null("DockHostComponent") as DockHostComponent)
    return true


func _is_closing(host: Node3D) -> bool:
    if host == null:
        return false
    var dock := host.get_node_or_null("DockHostComponent") as DockHostComponent
    return dock != null and not dock.is_open()


func _move_to_dock(host: Node3D) -> void:
    var dock := host.get_node_or_null("DockHostComponent") as DockHostComponent
    if not dock or not _mc:
        dock_slot_failed.emit()
        return
    var target_pos: Vector3 = dock.get_dock_world_position()
    _mc.move_to(target_pos)


func _move_to_wait_cell(dock: DockHostComponent) -> void:
    _release_wait_cell()
    if not dock or not _mc or not SpatialHash.instance:
        return
    var cell := dock.find_wait_cell(_mc.get_locomotor_data())
    if cell == dock._dock_cell or not SpatialHash.instance.reserve_cell(cell):
        return
    _wait_cell = cell
    _mc.move_to(CellUtil.cell_to_world(cell))


func _release_wait_cell() -> void:
    if _wait_cell != NO_CELL and SpatialHash.instance:
        SpatialHash.instance.release_cell(_wait_cell)
    _wait_cell = NO_CELL


## Drives off when this unit has nothing to do and stands on a dock cell.
func leave_dock_cell() -> void:
    var cell := CellUtil.world_to_cell((get_parent() as Node3D).global_position)
    for dock: DockHostComponent in get_tree().get_nodes_in_group(DockHostComponent.GROUP):
        if dock._dock_cell == cell:
            _move_to_wait_cell(dock)
            return


func _on_arrived(_position: Vector3) -> void:
    match _state:
        State.MOVING:
            if not _target_host:
                return
            # Verify we're at the correct dock cell.
            var dock := _target_host.get_node_or_null("DockHostComponent") as DockHostComponent
            if dock and _mc:
                var my_cell := CellUtil.world_to_cell(get_parent().global_position)
                if my_cell != dock._dock_cell:
                    if dock.clear_dock_cell(self):
                        _retry_cooldown = DOCK_CELL_RETRY_COOLDOWN
                    else:
                        _mc.move_to(CellUtil.cell_to_world(dock._dock_cell))
                    return
            # Arrived — restart the host's stale clock so the (variable-length)
            # approach doesn't eat the rotate+unload budget.
            if dock:
                dock.reset_stale_timer()
            _state = State.ROTATING
        State.QUEUED:
            # Pushed aside, or somebody else took the cell — find another one.
            var my_cell := CellUtil.world_to_cell(get_parent().global_position)
            if my_cell != _wait_cell and is_instance_valid(_queued_host):
                _move_to_wait_cell(
                    _queued_host.get_node_or_null("DockHostComponent") as DockHostComponent
                )
        State.IDLE:
            _release_wait_cell()


func _on_pathfinding_failed() -> void:
    if _state == State.MOVING:
        if _is_target_cut_off():
            _cut_off_hosts[_target_host.get_instance_id()] = (
                TerrainSystem.height_snapshot_generation
            )
            _cut_off_cell = CellUtil.world_to_cell(get_parent().global_position)
            cancel()
            _host_lost = true
            return
        # Somebody is in the way — retry after cooldown.
        if is_instance_valid(_target_host):
            var dock := _target_host.get_node_or_null("DockHostComponent") as DockHostComponent
            if dock:
                dock.clear_dock_cell(self)
        _retry_cooldown = DOCK_CELL_RETRY_COOLDOWN
    elif _state == State.QUEUED:
        # Stay queued — wait cell is just a convenience. Host will promote us.
        pass


## True when the terrain itself leaves no way to the target's dock. Costs a path
## search, so it is asked only after a move has failed.
func _is_target_cut_off() -> bool:
    if not _mc or not is_instance_valid(_target_host):
        return false
    var dock := _target_host.get_node_or_null("DockHostComponent") as DockHostComponent
    return dock != null and not _mc.has_terrain_path_to(dock.get_dock_world_position())


func _cancel_dock() -> void:
    var was_reserved := is_reserved()
    release_reservation()
    _target_host = null
    _state = State.IDLE
    if was_reserved:
        dock_cancelled.emit()


func _disconnect_host_signal() -> void:
    if not is_instance_valid(_reserved_host):
        return
    var dock := _reserved_host.get_node_or_null("DockHostComponent") as DockHostComponent
    if dock and dock.docker_undocked.is_connected(on_dock_undocked):
        dock.docker_undocked.disconnect(on_dock_undocked)


func _try_bind_host(host: Node3D) -> bool:
    if not host:
        return false
    var dock := host.get_node_or_null("DockHostComponent") as DockHostComponent
    if not dock:
        return false
    if dock.request_dock(self):
        _bind_host(host)
        return true
    return false


func _bind_host(host: Node3D) -> void:
    _reserved_host = host
    var dock := host.get_node_or_null("DockHostComponent") as DockHostComponent
    if dock and not dock.docker_undocked.is_connected(on_dock_undocked):
        dock.docker_undocked.connect(on_dock_undocked)


func release_reservation() -> void:
    if not is_instance_valid(_reserved_host):
        return
    var dock := _reserved_host.get_node_or_null("DockHostComponent") as DockHostComponent
    if dock:
        if dock.docker_undocked.is_connected(on_dock_undocked):
            dock.docker_undocked.disconnect(on_dock_undocked)
        dock.leave_dock(self)
    _reserved_host = null
    _queued_host = null


## Fully abort docking from any sub-state: leave the reserved slot or the
## queue, then reset to IDLE. Use for player move commands mid-dock —
## release_reservation() alone leaves _state/_target_host dangling.
func cancel() -> void:
    if is_instance_valid(_reserved_host):
        release_reservation()
    elif is_instance_valid(_queued_host):
        var dock := _queued_host.get_node_or_null("DockHostComponent") as DockHostComponent
        if dock:
            dock.leave_dock(self)
    _reset()


## The best host by distance and queue. One that is known to be cut off comes last, and
## only when the unit has moved since: the way may be open from where it is now.
func find_nearest_host(parent: Node3D, exclude: Node3D = null) -> Node3D:
    var parent_cell := CellUtil.world_to_cell(parent.global_position)
    var nearest: Node3D = null
    var nearest_cost := INF
    var cut_off: Node3D = null
    var cut_off_cost := INF

    for dock: DockHostComponent in get_tree().get_nodes_in_group(DockHostComponent.GROUP):
        var host := dock.get_parent() as Node3D
        if host == null or host == exclude or not host.is_in_group("entities"):
            continue
        if not dock.is_open():
            continue
        if not can_dock_with.is_empty() and dock.get_entity_id() not in can_dock_with:
            continue
        if not DockHostComponent.owners_match(parent, host):
            continue
        var distance := Vector2(parent_cell - dock._dock_cell).length()
        var cost := distance + dock.get_effective_queue_size() * occupancy_penalty
        var cut_off_in: int = _cut_off_hosts.get(host.get_instance_id(), -1)
        if cut_off_in == TerrainSystem.height_snapshot_generation:
            if cost < cut_off_cost:
                cut_off_cost = cost
                cut_off = host
        elif cost < nearest_cost:
            nearest_cost = cost
            nearest = host

    if nearest == null and parent_cell != _cut_off_cell:
        return cut_off
    return nearest


func on_slot_available() -> void:
    if _state != State.QUEUED:
        return
    _release_wait_cell()
    if is_instance_valid(_reserved_host):
        # Already reserved — move to dock.
        _target_host = _reserved_host
        _state = State.MOVING
        _move_to_dock(_reserved_host)
        return
    if is_instance_valid(_queued_host):
        var host := _queued_host
        if _try_bind_host(host):
            _queued_host = null
            _target_host = host
            _state = State.MOVING
            _move_to_dock(host)
        else:
            _retry_cooldown = 0.5


func _reset() -> void:
    _release_wait_cell()
    _target_host = null
    _reserved_host = null
    _queued_host = null
    _retry_cooldown = 0.0
    _host_lost = false
    _state = State.IDLE


func on_dock_undocked(docker: Node) -> void:
    if docker != self:
        return
    _reset()
    dock_undocked.emit(docker)


## Called by the host when it leaves the world (sold, destroyed, match unloaded).
## Only resets: `dock_cancelled` waits for the next `_process`, which never comes
## when this client is leaving the world too. An order given before then wins.
func on_dock_cancelled() -> void:
    _reset()
    _host_lost = true
