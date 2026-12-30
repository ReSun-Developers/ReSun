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


## Every load below `root`. Call it before a clip poses the model.
static func find_all(root: Node3D) -> Array[LoadPart]:
    var result: Array[LoadPart] = []
    _collect(root, Basis.IDENTITY, result)
    return result


## Lets it be where the clip has it, for the clip to move it on. One that it does not move
## would otherwise sink a second time.
func raise() -> void:
    _place(_full)


## Lets it sink from where the clip has it now. `level` is 0 when empty and 1 when full.
func sink(level: float) -> void:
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
## almost nothing, so scale does not count.
static func _collect(node: Node, axes: Basis, result: Array[LoadPart]) -> void:
    if node is BoneAttachment3D:
        # It follows its bone, so what hangs from a marked one sinks already.
        var attachment := node as BoneAttachment3D
        if MovingParts.load_way(attachment.bone_name) > 0.0:
            return
        var holder := node.get_parent() as Skeleton3D
        var held_by := holder.find_bone(attachment.bone_name) if holder else -1
        if held_by >= 0:
            axes = axes * _turn_of(holder.get_bone_global_rest(held_by))
    elif node is Node3D:
        axes = axes * _turn_of((node as Node3D).transform)
        var way := MovingParts.load_way(node.name)
        if way > 0.0:
            result.append(LoadPart.new(node as Node3D, -1, way, axes))
    if node is Skeleton3D:
        var skeleton := node as Skeleton3D
        for bone in skeleton.get_bone_count():
            var bone_way := MovingParts.load_way(skeleton.get_bone_name(bone))
            if bone_way > 0.0:
                var bone_axes := axes * _turn_of(skeleton.get_bone_global_rest(bone))
                result.append(LoadPart.new(skeleton, bone, bone_way, bone_axes))
    for child in node.get_children():
        _collect(child, axes, result)


static func _turn_of(place: Transform3D) -> Basis:
    return Basis(place.basis.get_rotation_quaternion())
