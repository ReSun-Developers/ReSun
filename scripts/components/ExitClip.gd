class_name ExitClip extends Node

## Hides what a new unit has above the ceiling or in front of the closed door of its
## factory, so that a tall one steps out as if from behind the front. In TS the unit is
## drawn between the building and its door, from the moment the door starts to open.
##
## ArtComponent adds one to each unit that a factory with a door produces. It is purely
## visual and frees itself when the unit is out or the factory is gone.

const NODE_NAME := "ExitClip"
## A unit is out when its origin is this far past the ceiling's edge. More than the
## length of any unit behind its origin.
const CLEARANCE: float = 2.5
## Fits the clips of both war factories. A part of the unit that appears too late is not
## noticed, one that appears too early sticks out through the door.
const DOOR_EASE: float = 1.5
const _OPEN: float = 1.0e6
const _BOX_META := &"exit_clip_box"

static var _active: Dictionary[Node, ExitClip] = {}

var _factory: Node3D = null
## Factory space: +X is the direction in which the units leave.
var _frame: Transform3D
## Position (x) and height (y) of the ceiling's edge in `_frame`.
var _edge: Vector2
## Solid and bib cells in `_frame`, as x and z.
var _footprint: Rect2
## How far the closed door reaches past the ceiling's edge.
var _door_depth: float = 0.0
var _door_seconds: float = 0.0
var _elapsed: float = 0.0
var _is_out: bool = false
## Meshes outside of UnitMeshRenderer: a placeholder, or a unit without a free instance.
## Mesh node -> its override for all surfaces and those of each surface, before the cut.
var _nodes: Dictionary[MeshInstance3D, Array] = {}


## Starts to clip `unit`, which `factory` has just placed in its hall. `door_clip`
## is the DOOR record of its ArtComponent or empty. Does nothing for a factory without a
## door.
static func begin(unit: Node3D, factory: Node3D, door_clip: Dictionary) -> void:
    if unit == null:
        return
    var door: Node3D = door_clip.get("node")
    var art := (factory.get_node("ArtComponent") as ArtComponent).art_data
    var exit := factory.get_node("ExitComponent") as ExitComponent
    var has_edge := art != null and art.exit_edge.y > 0.0
    if not has_edge and door == null and exit.exit_delay <= 0.0:
        return
    var clip := ExitClip.new()
    clip.name = NODE_NAME
    clip._factory = factory
    clip._measure(exit, door)
    if has_edge:
        clip._edge = art.exit_edge
    clip._door_seconds = exit.exit_delay
    if door:
        clip._door_seconds = ArtComponent.clip_seconds(art, art.first_clip(AnimClipData.Role.DOOR))
        clip._elapsed = _seconds_open(door_clip.get("player"))
    unit.add_child(clip)
    # The unit gets its instance at the end of this frame.
    clip._apply.call_deferred()


## True while nothing or only a part of `unit` can be seen in its factory. Its bracket
## and health bar wait until it comes out.
static func is_hiding(unit: Node3D) -> bool:
    if not _active.has(unit):
        return false
    var clip := _active[unit]
    return (
        not clip._is_out
        and (clip._elapsed < clip._door_seconds or clip._distance_past_edge() < 0.0)
    )


func _enter_tree() -> void:
    _active[get_parent()] = self


func _exit_tree() -> void:
    _active.erase(get_parent())


## A Carryall switches off what its load does not need. The cut stays where the factory is
## and would hide the load on its flight.
func _notification(what: int) -> void:
    if what == NOTIFICATION_DISABLED:
        _finish()


func _process(delta: float) -> void:
    _elapsed += delta
    if _is_out or _has_left():
        _finish()
    else:
        _apply()


func _finish() -> void:
    _is_out = true
    if UnitMeshRenderer.clear_exit_clip(get_parent()):
        _restore_nodes()
        queue_free()


func _measure(exit: ExitComponent, door: Node3D) -> void:
    var way := exit.exit_offset - exit.spawn_offset
    way.y = 0.0
    if way.is_zero_approx():
        way = Vector3.RIGHT
    var forward := Vector3.ZERO
    var axis := way.abs().max_axis_index()
    forward[axis] = signf(way[axis])
    var turn := Transform3D(Basis(forward, Vector3.UP, forward.cross(Vector3.UP)))
    _frame = _factory.global_transform * turn

    var foundation := _factory.get_node_or_null("FoundationComponent") as FoundationComponent
    var cells := foundation.foundation if foundation else Vector2i.ONE
    var solid: Array[Vector2i] = [Vector2i.ZERO]
    if foundation:
        solid = FoundationComponent.occupied_cells(cells, foundation.bib_cells, Vector2i.ZERO)
    var to_frame := turn.affine_inverse()
    var size := Vector3(cells.x, 0.0, cells.y) * CellUtil.CELL_SIZE
    var all := to_frame * AABB(size * -0.5, size)
    _footprint = Rect2(all.position.x, all.position.z, all.size.x, all.size.z)
    _edge = Vector2(-INF, foundation.height if foundation else 1.0)
    for cell in solid:
        var corner := Vector3(cell.x, 0.0, cell.y) * CellUtil.CELL_SIZE - size * 0.5
        var square := AABB(corner, Vector3(CellUtil.CELL_SIZE, 0.0, CellUtil.CELL_SIZE))
        _edge.x = maxf(_edge.x, (to_frame * square).end.x)
    if door:
        # The first unit finds the door closed, the next one maybe not quite.
        if not door.has_meta(_BOX_META):
            door.set_meta(_BOX_META, _box_of(door))
        var box: AABB = door.get_meta(_BOX_META)
        if box.size.y > 0.0:
            # A closed door that leans outward meets the ceiling at its back.
            _edge = Vector2(box.position.x, box.end.y)
            _door_depth = box.size.x


## How far a door that is still closing has come open, as seconds of its clip. One that
## has not moved yet starts again from closed.
static func _seconds_open(player: AnimationPlayer) -> float:
    if player == null or not player.is_playing():
        return 0.0
    var position := player.current_animation_position
    if is_equal_approx(position, player.current_animation_length):
        return 0.0
    return position / player.speed_scale


## Bounds of a model as it is now, in `_frame`.
func _box_of(model: Node3D) -> AABB:
    var box := AABB()
    for mesh: MeshInstance3D in _meshes_under(model):
        var part := _frame.affine_inverse() * mesh.global_transform * mesh.mesh.get_aabb()
        box = part if box.size == Vector3.ZERO else box.merge(part)
    return box


func _has_left() -> bool:
    if not is_instance_valid(_factory) or _factory.is_queued_for_deletion():
        return true
    if not _factory.is_inside_tree():
        return true
    var transition := StructureTransitionComponent.of(_factory)
    if transition and transition.phase == StructureTransitionComponent.Phase.CLOSING:
        return true
    var past := _distance_past_edge()
    var at := _frame.affine_inverse() * (get_parent() as Node3D).global_position
    var is_beside := at.z < _footprint.position.y or at.z > _footprint.end.y
    return past > CLEARANCE or is_beside or at.x < _footprint.position.x


func _distance_past_edge() -> float:
    var at := _frame.affine_inverse() * (get_parent() as Node3D).global_position
    return at.x - _edge.x


func _apply() -> void:
    if not is_inside_tree() or _is_out:
        return
    var forward := _frame.basis.x.normalized()
    var on_edge := _frame * Vector3(_edge.x, 0.0, 0.0)
    var edge := Vector3(forward.x, forward.z, forward.dot(on_edge))
    var slope := _view_slope(forward)
    # Rises with the lower edge of the door, which starts slowly, and on past the ceiling.
    var opened := pow(_elapsed / _door_seconds, DOOR_EASE) if _door_seconds > 0.0 else INF
    var lift := minf(lerpf(-_door_depth * slope, _edge.y, opened), _OPEN)
    var base := _frame.origin.y
    var heights := Vector3(base + _edge.y, base + lift, slope)
    UnitMeshRenderer.set_exit_clip(get_parent(), edge, heights)
    for mesh in _meshes_under(get_parent().get_node_or_null("ArtComponent")):
        if not _nodes.has(mesh) and mesh.is_visible_in_tree():
            _nodes[mesh] = _swap_materials(mesh)
            ExitClipMesh.set_cut(mesh, edge, heights)
    if UnitMeshRenderer.is_ghost(get_parent()):
        return
    for mesh in _nodes:
        if is_instance_valid(mesh):
            ExitClipMesh.set_cut(mesh, edge, heights)


## How much the view drops per unit of way back into the factory, 0 when the camera does
## not look at its front.
func _view_slope(forward: Vector3) -> float:
    var camera := get_viewport().get_camera_3d()
    if camera == null:
        return 0.0
    var view := -camera.global_basis.z
    var inward := -view.dot(forward)
    return maxf(-view.y, 0.0) / inward if inward > 0.1 else 0.0


static func _meshes_under(root: Node) -> Array[MeshInstance3D]:
    var meshes: Array[MeshInstance3D] = []
    if root is MeshInstance3D and root.mesh:
        meshes.append(root)
    for child in root.get_children() if root else []:
        meshes.append_array(_meshes_under(child))
    return meshes


static func _swap_materials(mesh: MeshInstance3D) -> Array[Material]:
    var before: Array[Material] = [mesh.material_override]
    for surface in mesh.get_surface_override_material_count():
        before.append(mesh.get_surface_override_material(surface))
        mesh.set_surface_override_material(
            surface, ExitClipMesh.material_for(mesh.get_active_material(surface))
        )
    mesh.material_override = null
    return before


func _restore_nodes() -> void:
    for mesh in _nodes:
        if is_instance_valid(mesh):
            mesh.material_override = _nodes[mesh].pop_front()
            for surface in _nodes[mesh].size():
                mesh.set_surface_override_material(surface, _nodes[mesh][surface])
    if not _nodes.is_empty():
        # The owner can have changed in the meantime.
        (get_parent().get_node("ArtComponent") as ArtComponent).refresh_team_color()
    _nodes.clear()
