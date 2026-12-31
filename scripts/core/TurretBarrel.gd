class_name TurretBarrel extends RefCounted

## The part of a turret model that tilts, for sockets with `SocketData.pitch_free`. The
## model marks it by the name of an object, see docs/model-authoring-contract.md. A model
## without a mark tilts as a whole.

## ALL is the turret as one piece, BASE what only turns, BARREL what tilts as well.
enum Part { ALL, BASE, BARREL }

const MARK: String = "barrel__"


## The pieces that a socket is drawn with.
static func parts_of(socket: SocketData) -> Array[Part]:
    if socket.pitch_free:
        return [Part.BASE, Part.BARREL]
    return [Part.ALL]


## The marked objects of a model. A marked object inside another one tilts with that one
## and is not listed.
static func find(model: Node) -> Array[Node3D]:
    var found: Array[Node3D] = []
    for child in model.get_children():
        if child is Node3D and child.name.begins_with(MARK):
            found.append(child)
        else:
            found.append_array(find(child))
    return found


## Takes the meshes of all other parts out of `model`.
static func keep_only(model: Node3D, part: Part) -> void:
    if part == Part.ALL:
        return
    var barrels := find(model)
    var meshes := model.find_children("*", "MeshInstance3D", true, false)
    if model is MeshInstance3D:
        meshes.append(model)
    for mesh: MeshInstance3D in meshes:
        var tilts := (
            barrels.is_empty()
            or barrels.any(
                func(barrel: Node3D) -> bool: return barrel == mesh or barrel.is_ancestor_of(mesh)
            )
        )
        if tilts != (part == Part.BARREL):
            mesh.mesh = null


## Moves what tilts below a node of its own under `turret`, without moving it in space, and
## returns that node.
static func separate(turret: Node3D) -> Node3D:
    var marked := find(turret)
    var parts: Array[Node] = []
    parts.assign(marked if not marked.is_empty() else turret.get_children())
    var joint := Node3D.new()
    joint.name = "Barrel"
    for part in parts:
        var pose := _pose_in(turret, part)
        part.get_parent().remove_child(part)
        part.owner = null
        joint.add_child(part)
        if part is Node3D:
            (part as Node3D).transform = pose
    turret.add_child(joint)
    return joint


static func _pose_in(turret: Node3D, node: Node) -> Transform3D:
    var pose := Transform3D.IDENTITY
    while node != turret:
        if node is Node3D:
            pose = (node as Node3D).transform * pose
        node = node.get_parent()
    return pose
