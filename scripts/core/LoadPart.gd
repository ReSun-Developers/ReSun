class_name LoadPart extends RefCounted

## The load inside a model that is shown as a node tree, such as the container in the clip of
## a refinery. It is marked like the one of a harvester, see MovingParts, and sinks in the
## same way, so the two can stand in for each other.

var _node: Node3D = null
## Index of the marked bone when `_node` is a Skeleton3D, or -1.
var _bone: int = -1
## Metres from full to empty.
var _way: float = 0.0
## Direction in which it sinks, in its own axes.
var _down := Vector3.DOWN
## Where it is without having sunk, as the clip left it.
var _full := Transform3D.IDENTITY
## For a marked object that is skinned to the bones of the container: its own copy of the
## skin, and the bind poses in it that sink. The place of such an object has no effect on
## the direction, because its bones turn it afterwards.
var _skin: Skin = null
var _binds: Dictionary[int, Transform3D] = {}


## Every load below `root`. Call it before a clip poses the model.
static func find_all(root: Node3D) -> Array[LoadPart]:
    var result: Array[LoadPart] = []
    _collect(root, Basis.IDENTITY, result)
    return result


## Lets it be where the clip has it, for the clip to move it on. One that it does not move
## would otherwise sink a second time.
func raise() -> void:
    if _skin == null:
        _place(_full)


## Lets it sink from where the clip has it now. `level` is 0 when empty and 1 when full.
func sink(level: float) -> void:
    if _skin != null:
        for bind in _binds:
            var drop := _down * _way * (1.0 - level)
            _skin.set_bind_pose(bind, _binds[bind].translated_local(drop))
        return
    _full = _node.transform if _bone < 0 else (_node as Skeleton3D).get_bone_pose(_bone)
    _place(_full.translated_local(_down * _way * (1.0 - level)))


func _init(node: Node3D, bone: int, way: float, axes: Basis) -> void:
    _node = node
    _bone = bone
    _way = way
    _down = axes.inverse() * Vector3.DOWN
    _full = node.transform if bone < 0 else (node as Skeleton3D).get_bone_pose(bone)


func _place(where: Transform3D) -> void:
    if _bone < 0:
        _node.transform = where
    else:
        (_node as Skeleton3D).set_bone_pose(_bone, where)


## `axes` is how the parent of `node` is turned against the model. A clip may scale a part to
## almost nothing, so scale does not count. What hangs from a load sinks with it already and
## is no load of its own, as on the harvester.
static func _collect(node: Node, axes: Basis, result: Array[LoadPart]) -> void:
    if node is BoneAttachment3D:
        var bone_name := (node as BoneAttachment3D).bone_name
        var holder := node.get_parent() as Skeleton3D
        var held_by := holder.find_bone(bone_name) if holder else -1
        if held_by >= 0:
            if MovingParts.bone_load_way(holder, held_by) > 0.0:
                return
            axes = axes * _turn_of(holder.get_bone_global_rest(held_by))
    elif node is Node3D:
        axes = axes * _turn_of((node as Node3D).transform)
        var way := MovingParts.load_way(node.name)
        if way > 0.0:
            var part := LoadPart.new(node as Node3D, -1, way, axes)
            part._use_skin()
            result.append(part)
            return
    if node is Skeleton3D:
        _collect_bones(node as Skeleton3D, axes, result)
    for child in node.get_children():
        _collect(child, axes, result)


static func _collect_bones(skeleton: Skeleton3D, axes: Basis, result: Array[LoadPart]) -> void:
    for bone in skeleton.get_bone_count():
        var way := MovingParts.load_way(skeleton.get_bone_name(bone))
        var parent := skeleton.get_bone_parent(bone)
        if way > 0.0 and MovingParts.bone_load_way(skeleton, parent) <= 0.0:
            var bone_axes := axes * _turn_of(skeleton.get_bone_global_rest(bone))
            result.append(LoadPart.new(skeleton, bone, way, bone_axes))


## The bones that are a load themselves are left out, because they sink already.
func _use_skin() -> void:
    var mesh := _node as MeshInstance3D
    if mesh == null or mesh.skin == null:
        return
    var skeleton := mesh.get_node_or_null(mesh.skeleton) as Skeleton3D
    if skeleton == null:
        return
    _skin = mesh.skin.duplicate() as Skin
    for bind in _skin.get_bind_count():
        var bone := MovingParts.bone_of_bind(_skin, bind, skeleton)
        if MovingParts.bone_load_way(skeleton, bone) <= 0.0:
            _binds[bind] = _skin.get_bind_pose(bind)
    mesh.skin = _skin


static func _turn_of(place: Transform3D) -> Basis:
    return Basis(place.basis.get_rotation_quaternion())
