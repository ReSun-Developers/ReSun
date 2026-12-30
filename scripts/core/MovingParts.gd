class_name MovingParts extends RefCounted

## The parts of a unit model that move with what the unit does and not with a clip: its
## track belts. A model marks them by the name of the object or bone, see
## docs/model-authoring-contract.md.
##
## ModelBaker writes how each vertex moves into the channel CUSTOM0 of the baked mesh, and
## UnitMeshRenderer how far the parts of each unit have moved into the MultiMesh colour of
## its instance. MovingParts.gdshaderinc puts the two together and holds the layout of both.

## Object or bone name of a belt: this and the length of one repeat in whole millimetres.
const BELT_PREFIX: String = "belt__"
## Instance colour of a unit whose parts have not moved yet.
const AT_REST := Color(0.0, 0.0, 1.0, 1.0)

const _CHANNEL_FORMAT: int = Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
const _CHANNEL_MASK: int = Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
const _MESH_META := &"moving_parts"

## Metres after which the texture of the belts looks the same again, 0 without belts.
var belt_repeat: float = 0.0
## Distance of the left and of the right belts from the middle of the model, in metres.
var _belt_left: float = 0.0
var _belt_right: float = 0.0

var _left_count: int = 0
var _right_count: int = 0
var _has_other_repeat: bool = false


## The moving parts of a baked mesh, or null when it has none.
static func of(mesh: Mesh) -> MovingParts:
    return mesh.get_meta(_MESH_META) as MovingParts if mesh.has_meta(_MESH_META) else null


## Repeat length in metres for every bone index in the surfaces of a mesh node, or a single
## one for a node without a skin. Empty when none of it is a belt.
static func find_belts(node: MeshInstance3D) -> PackedFloat32Array:
    var own := _belt_length(node.name)
    var attachment := node.get_parent() as BoneAttachment3D
    if attachment != null:
        own = maxf(own, _belt_length(attachment.bone_name))
    var repeats := PackedFloat32Array([own])
    var skeleton := node.get_node_or_null(node.skeleton) as Skeleton3D
    if node.skin != null and skeleton != null:
        repeats.resize(node.skin.get_bind_count())
        for i in repeats.size():
            var bone_name := node.skin.get_bind_name(i)
            if bone_name.is_empty():
                bone_name = skeleton.get_bone_name(node.skin.get_bind_bone(i))
            repeats[i] = maxf(own, _belt_length(bone_name))
    return PackedFloat32Array() if repeats.count(0.0) == repeats.size() else repeats


## Exporter and importer add a number to a name that exists twice: only the first counts.
static func _belt_length(part_name: String) -> float:
    if not part_name.begins_with(BELT_PREFIX):
        return 0.0
    var digits := part_name.trim_prefix(BELT_PREFIX).get_slice("_", 0).get_slice(".", 0)
    if not digits.is_valid_int() or digits.to_int() <= 0:
        push_warning("MovingParts: '%s' names no length in millimetres" % part_name)
        return 0.0
    return digits.to_int() / 1000.0


## Adds the channel to a surface, in place, and returns its new format flags. Vertex colours
## go, because the engine multiplies them with the instance colour. The vertices
## must be in model space and the bone indices those of the skin. `belts` is what
## find_belts() said about the node. Every surface of a model needs the channel, or the
## ones with a belt could not merge with the others.
func bind_surface(arrays: Array, flags: int, belts: PackedFloat32Array) -> int:
    var channel := PackedFloat32Array()
    channel.resize(arrays[Mesh.ARRAY_VERTEX].size() * 4)
    if not belts.is_empty() and arrays[Mesh.ARRAY_INDEX] != null:
        if arrays[Mesh.ARRAY_TEX_UV] == null:
            push_warning("MovingParts: a belt without a UV map cannot move")
        else:
            _bind_belts(arrays, _repeats_of(arrays, belts), channel)
    arrays[Mesh.ARRAY_CUSTOM0] = channel
    arrays[Mesh.ARRAY_COLOR] = null
    return flags & ~_CHANNEL_MASK | _CHANNEL_FORMAT


## Notes the parts on the finished mesh, for of().
func attach(mesh: Mesh) -> void:
    mesh.set_meta(_MESH_META, self)


## Instance colour after a unit went from one place to the other. The belts run as far as the
## ground under them passed by: against each other when the unit turns on the spot,
## and not at all for a way to the side.
func advance(state: Color, from: Transform3D, to: Transform3D) -> Color:
    if belt_repeat <= 0.0:
        return state
    var ahead := (to.origin - from.origin).dot((from.basis.z + to.basis.z) * -0.5)
    # Radians to the left. A change of slope is no turn.
    var turn := atan2(to.basis.z.dot(from.basis.x), to.basis.z.dot(from.basis.z))
    state.r = fposmod(state.r + (ahead + turn * _belt_left) / belt_repeat, 1.0)
    state.g = fposmod(state.g + (ahead + turn * _belt_right) / belt_repeat, 1.0)
    return state


## Repeat length per vertex. The strongest bone decides.
func _repeats_of(arrays: Array, belts: PackedFloat32Array) -> PackedFloat32Array:
    var result := PackedFloat32Array()
    result.resize(arrays[Mesh.ARRAY_VERTEX].size())
    if arrays[Mesh.ARRAY_BONES] == null or arrays[Mesh.ARRAY_WEIGHTS] == null:
        result.fill(belts[0])
        return result
    var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
    var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
    var stride := weights.size() / result.size()
    for i in result.size():
        var strongest := i * stride
        for k in range(i * stride + 1, (i + 1) * stride):
            if weights[k] > weights[strongest]:
                strongest = k
        result[i] = belts[bones[strongest]] if bones[strongest] < belts.size() else 0.0
    return result


## Writes how far the texture has to move for one repeat, from the direction in which each
## face runs and from its UVs.
func _bind_belts(arrays: Array, repeats: PackedFloat32Array, channel: PackedFloat32Array) -> void:
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
    var faces := PackedInt32Array()
    var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
    for i in range(0, indices.size() - 2, 3):
        if repeats[indices[i]] > 0.0:
            faces.append_array(indices.slice(i, i + 3))
    var runs := BeltRuns.new(vertices, faces)
    var ways := PackedVector2Array()
    ways.resize(vertices.size())
    # Way in the texture per metre of belt, times the area of the faces.
    var tread_way := 0.0
    var tread_area := 0.0
    for face in runs.directions.size():
        var corners := faces.slice(face * 3, face * 3 + 3)
        var side := vertices[corners[1]] - vertices[corners[0]]
        var other := vertices[corners[2]] - vertices[corners[0]]
        var normal := side.cross(other)
        var area := normal.length()
        if area < 1.0e-9:
            continue
        var run := runs.directions[face].slide(normal / area).normalized()
        # `run` in terms of the two sides, times the square of the area.
        var along := run.dot(side) * other.dot(other) - run.dot(other) * side.dot(other)
        var across := run.dot(other) * side.dot(side) - run.dot(side) * side.dot(other)
        var way := along * (uvs[corners[1]] - uvs[corners[0]])
        way = (way + across * (uvs[corners[2]] - uvs[corners[0]])) / area
        for corner in corners:
            ways[corner] += way
        if face in runs.treads:
            tread_way += way.length()
            tread_area += area
    for i in vertices.size():
        if ways[i] == Vector2.ZERO:
            continue
        _note_belt(vertices[i].x, repeats[i])
        # The picture runs ahead when each point shows what was behind it. As far as on the
        # tread everywhere: a belt with slightly uneven UVs would jump at each repeat.
        var way := ways[i].normalized() * -belt_repeat * tread_way / tread_area
        channel[i * 4] = way.x
        channel[i * 4 + 1] = way.y
        channel[i * 4 + 3] = -1.0 if vertices[i].x < 0.0 else 1.0


func _note_belt(x: float, repeat: float) -> void:
    if belt_repeat <= 0.0:
        belt_repeat = repeat
    elif not is_equal_approx(belt_repeat, repeat) and not _has_other_repeat:
        _has_other_repeat = true
        push_warning("MovingParts: all belts of a model need the same repeat length")
    if x < 0.0:
        _left_count += 1
        _belt_left += (x - _belt_left) / _left_count
    else:
        _right_count += 1
        _belt_right += (x - _belt_right) / _right_count
