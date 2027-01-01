class_name PoseBaker extends RefCounted

## Samples a model's body clips into the pose texture of a UnitClipSet while
## ModelBaker merges its meshes. Every bone of a skinned mesh and every rigid mesh
## node becomes one bone of a single per-model palette, so skinned, node-animated
## and spinning parts all play the same way and surfaces can still merge.
##
## A pose matrix moves a vertex from its place in the baked mesh to its place in
## the clip. A bone that does not move is therefore the identity.
##
## A part that turns on through a clip (wheel, rotor, drill) is stored without its turning
## and the shader adds it. Clip changes blend matrices, which would shrink the part to
## nothing at half a turn.

## Clips are sampled once per logic tick, or as often as needed (doubling up to the
## maximum) to keep every bone's turn between two rows below the limit. The GPU
## interpolates matrices linearly, which shrinks a part by 1 - cos(turn / 2).
const MAX_TURN_PER_ROW: float = 0.35
const MAX_SAMPLE_RATE: int = 240

## Largest texture side every Forward+ GPU supports.
const MAX_TEXTURE_SIZE: int = 16384

## A part that ends a clip this far from where it began, in turns, turns on through it.
## Limbs swing back.
const MIN_TURNS: float = 0.4
## Largest share of its turns by which a turning part may run ahead of or behind an even
## turn in a loop. The links of a track belt turn at its ends only and have no axle.
const MAX_UNEVEN: float = 1.0 / 6.0

const _WEIGHTS: int = 4
## Clips that make a part a turning one. A limb may end anywhere in the die clip.
const _TURNING_ROLES: Array[AnimClipData.Role] = [
    AnimClipData.Role.IDLE, AnimClipData.Role.MOVE, AnimClipData.Role.FIRE
]

var _root: Node3D = null
var _player: AnimationPlayer = null
var _takeoff: Animation = null
var _entries: Dictionary[AnimClipData.Role, AnimClipData] = {}
## One per palette bone: {node, inverse} plus {skeleton, bone, bind} when skinned.
## `inverse` undoes the transform ModelBaker applied to the vertices.
var _bones: Array[Dictionary] = []
## Mesh node -> index of its first palette bone.
var _first_bones: Dictionary[MeshInstance3D, int] = {}
var _rest: Dictionary[Node3D, Transform3D] = {}
## Pairs of palette bones (lower first) that meet in a surface -> a point where
## they do.
var _joints: Dictionary[Vector2i, Vector3] = {}
## Palette bones that share a vertex with another bone.
var _shared_bones: Dictionary[int, bool] = {}
## Every sampled row, 12 floats per bone.
var _poses := PackedFloat32Array()


## Null when the model has none of the clips, so it can take the static path.
static func create(model_root: Node3D, clips: Array[AnimClipData]) -> PoseBaker:
    if clips.is_empty():
        return null
    var players := model_root.find_children("*", "AnimationPlayer", true, false)
    if players.is_empty():
        push_warning("PoseBaker: %s has body clips but no animations" % model_root.name)
        return null
    var baker := PoseBaker.new()
    baker._root = model_root
    baker._player = players[0]
    for clip in clips:
        if baker._player.has_animation(clip.body_animation_name()):
            if clip.role == AnimClipData.Role.TAKING_OFF:
                baker._takeoff = baker._player.get_animation(clip.body_animation_name())
            else:
                baker._entries[clip.role] = clip
        else:
            push_warning(
                (
                    "PoseBaker: %s has no animation '%s'"
                    % [model_root.name, clip.body_animation_name()]
                )
            )
    return null if baker._entries.is_empty() else baker


## Points a surface's vertices at the model palette, in place. `xform` is the
## transform that was baked into its vertices.
func bind_surface(arrays: Array, mesh_node: MeshInstance3D, xform: Transform3D) -> void:
    if not _first_bones.has(mesh_node):
        _first_bones[mesh_node] = _bones.size()
        _add_bones(mesh_node, xform)
    var first := _first_bones[mesh_node]
    var vertex_count: int = arrays[Mesh.ARRAY_VERTEX].size()
    var bones := PackedInt32Array()
    var weights := PackedFloat32Array()
    bones.resize(vertex_count * _WEIGHTS)
    weights.resize(vertex_count * _WEIGHTS)
    if _is_skinned(mesh_node) and arrays[Mesh.ARRAY_BONES] != null:
        _copy_strongest_weights(arrays, first, bones, weights)
    else:
        for i in vertex_count:
            bones[i * _WEIGHTS] = first
            weights[i * _WEIGHTS] = 1.0
    arrays[Mesh.ARRAY_BONES] = bones
    arrays[Mesh.ARRAY_WEIGHTS] = weights
    if _is_skinned(mesh_node) and arrays[Mesh.ARRAY_INDEX] != null:
        _find_joints(arrays)


## Samples every clip. Null when the result does not fit a texture. Moves the
## parts of the model; the caller owns and discards it.
func bake() -> UnitClipSet:
    for node: Node3D in _root.find_children("*", "Node3D", true, false):
        _rest[node] = node.transform
    _reset_pose()
    # Row 0 is the rest pose, which stands in for a missing idle clip.
    var data := _sample_row()
    var row_count: int = 1
    var table := PackedVector4Array()
    for role: AnimClipData.Role in AnimClipData.BODY_ROLES:
        if not _entries.has(role):
            # A unit without a move clip idles while it moves.
            var fallback := Vector4(0.0, 0.0, 1.0, UnitClipSet.BLEND_TICKS)
            table.append(table[0] if role == AnimClipData.Role.MOVE else fallback)
            continue
        var entry := _entries[role]
        var animation := _player.get_animation(entry.body_animation_name())
        var rows := _sample_clip(animation)
        var span := rows.size() - 1
        var loops := role == AnimClipData.Role.IDLE or role == AnimClipData.Role.MOVE
        var ticks := maxf(animation.length, 0.001) * MatchClock.TICKS_PER_SECOND
        table.append(
            Vector4(
                row_count,
                span if loops else -span,
                span / ticks * maxf(entry.speed_scale, 0.001),
                UnitClipSet.BLEND_TICKS
            )
        )
        for row in rows:
            data.append_array(row)
        row_count += rows.size()
    # Height selects a row directly, without another timed GPU clip slot.
    var takeoff_rows: Vector2 = Vector2.ZERO
    if _takeoff:
        var poses: Array[PackedFloat32Array] = _sample_clip(_takeoff)
        takeoff_rows = Vector2(row_count, row_count + poses.size() - 1)
        for pose: PackedFloat32Array in poses:
            data.append_array(pose)
        row_count += poses.size()
    _poses = data.duplicate()
    _reset_pose()
    var turn_row: int = 0
    var turning := _take_out_turns(data, table)
    if not turning.is_empty():
        turn_row = row_count
        row_count += 1
        data.append_array(turning)
    if row_count > MAX_TEXTURE_SIZE or _bones.size() * 3 > MAX_TEXTURE_SIZE:
        push_warning(
            "PoseBaker: %s needs %d poses of %d bones" % [_root.name, row_count, _bones.size()]
        )
        return null
    var image := Image.create_from_data(
        _bones.size() * 3, row_count, false, Image.FORMAT_RGBAF, data.to_byte_array()
    )
    image.convert(Image.FORMAT_RGBAH)
    return UnitClipSet.new(image, table, _entries.keys(), turn_row, takeoff_rows)


## One transform per palette bone that bends every joint as far as the clips ever
## do, for judging LODs. In the bind pose a straight limb looks as if it needs no
## vertices at its joints, and touching parts of different bones look like one.
## Call after bake().
func stress_pose() -> Array[Transform3D]:
    var neighbors: Dictionary[int, Array] = {}
    for joint in _joints:
        var bend := _largest_bend(joint)
        neighbors.get_or_add(joint.x, []).append([joint.y, bend])
        neighbors.get_or_add(joint.y, []).append([joint.x, bend.affine_inverse()])
    var pose: Array[Transform3D] = []
    pose.resize(_bones.size())
    var placed: Dictionary[int, bool] = {}
    for start in _bones.size():
        if placed.has(start):
            continue
        placed[start] = true
        var queue: Array[int] = [start]
        while not queue.is_empty():
            var bone: int = queue.pop_front()
            for neighbor: Array in neighbors.get(bone, []):
                if not placed.has(neighbor[0]):
                    placed[neighbor[0]] = true
                    pose[neighbor[0]] = pose[bone] * neighbor[1]
                    queue.append(neighbor[0])
    return pose


## Bones meet where a triangle spans them, or where their vertices coincide.
func _find_joints(arrays: Array) -> void:
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
    var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
    for i in range(0, indices.size() - 2, 3):
        for k in 3:
            var vertex := indices[i + k]
            var next := indices[i + (k + 1) % 3]
            _add_joint(bones[vertex * _WEIGHTS], bones[next * _WEIGHTS], vertices[vertex])
    var bone_at: Dictionary[Vector3, int] = {}
    for i in vertices.size():
        var bone := bones[i * _WEIGHTS]
        _add_joint(bone_at.get_or_add(vertices[i], bone), bone, vertices[i])


func _add_joint(a: int, b: int, point: Vector3) -> void:
    if a != b:
        _joints.get_or_add(Vector2i(mini(a, b), maxi(a, b)), point)


## The second bone's transform relative to the first, in the sampled row where
## they turn and move apart the most.
func _largest_bend(joint: Vector2i) -> Transform3D:
    var result := Transform3D.IDENTITY
    var largest := 0.0
    var point := _joints[joint]
    for row in _poses.size() / (_bones.size() * 12):
        var first := _sampled_pose(row, joint.x)
        var second := _sampled_pose(row, joint.y)
        if _is_flat(first.basis) or _is_flat(second.basis):
            continue
        var relative := first.affine_inverse() * second
        var turn := relative.basis.get_rotation_quaternion().get_angle()
        var amount := minf(turn, TAU - turn) + point.distance_to(relative * point)
        if amount > largest:
            largest = amount
            result = relative
    return result


func _sampled_pose(row: int, bone: int) -> Transform3D:
    var i := (row * _bones.size() + bone) * 12
    var p := _poses
    return Transform3D(
        Vector3(p[i], p[i + 4], p[i + 8]),
        Vector3(p[i + 1], p[i + 5], p[i + 9]),
        Vector3(p[i + 2], p[i + 6], p[i + 10]),
        Vector3(p[i + 3], p[i + 7], p[i + 11])
    )


func _store_pose(data: PackedFloat32Array, row: int, bone: int, pose: Transform3D) -> void:
    var i := (row * _bones.size() + bone) * 12
    for axis in 3:
        for column in 3:
            data[i + axis * 4 + column] = pose.basis[column][axis]
        data[i + axis * 4 + 3] = pose.origin[axis]


## Removes from the rows in `data` what turning parts turn, evenly over each clip.
## Returns the row that tells the shader how to add it (`pose_turn_row`), empty if no
## part turns.
func _take_out_turns(data: PackedFloat32Array, table: PackedVector4Array) -> PackedFloat32Array:
    var turn_row := PackedFloat32Array()
    for bone in _bones.size():
        if _shared_bones.has(bone):
            continue
        var axis := Vector3.ZERO
        var main_role := AnimClipData.Role.IDLE
        var main_clip := Vector4.ZERO
        for role in _TURNING_ROLES:
            if not _entries.has(role):
                continue
            var clip := table[role - AnimClipData.Role.IDLE]
            var turned := _turning(clip, bone)
            if turned.length() >= maxf(MIN_TURNS * TAU, axis.length()):
                axis = turned
                main_role = role
                main_clip = clip
        if axis == Vector3.ZERO:
            continue
        axis = axis.normalized()
        var pivot := _pivot(main_role, main_clip, bone, axis)
        var turns := Vector4.ZERO
        # The rest pose stands in for clips that the model lacks.
        _take_out_turn(data, bone, Vector4.ZERO, 0.0, axis, pivot, main_clip)
        for role in _entries:
            var clip := table[role - AnimClipData.Role.IDLE]
            var amount := _turning(clip, bone).dot(axis) / TAU
            if clip.y > 0.0 and absf(amount - roundf(amount)) < 0.25:
                # A nodding part turns about a slightly different axis in each clip.
                amount = roundf(amount)
            # A step that the 16-bit texture holds exactly. The rest stays in the poses.
            amount = 0.0 if absf(amount) < MIN_TURNS else snappedf(amount, 1.0 / 64.0)
            turns[role - AnimClipData.Role.IDLE] = amount
            _take_out_turn(data, bone, clip, amount, axis, pivot, main_clip)
        if not _entries.has(AnimClipData.Role.MOVE):
            turns.y = turns.x
        turn_row.resize(_bones.size() * 12)
        for k in 3:
            turn_row[bone * 12 + k] = pivot[k]
            turn_row[bone * 12 + 4 + k] = axis[k]
        for k in 4:
            turn_row[bone * 12 + 8 + k] = turns[k]
    return turn_row


## Turns a bone back in every row of a clip in which it turns `amount` times. A clip that
## starts far from the angle at which `main_clip` does is brought to the same angle.
func _take_out_turn(
    data: PackedFloat32Array,
    bone: int,
    clip: Vector4,
    amount: float,
    axis: Vector3,
    pivot: Vector3,
    main_clip: Vector4
) -> void:
    var offset := 0.0
    var reference := _sampled_pose(int(main_clip.x), bone).basis
    var start := _sampled_pose(int(clip.x), bone).basis
    if not _is_flat(reference) and not _is_flat(start):
        var between := reference.orthonormalized().inverse() * start.orthonormalized()
        var turn := between.get_rotation_quaternion()
        offset = wrapf(2.0 * atan2(Vector3(turn.x, turn.y, turn.z).dot(axis), turn.w), -PI, PI)
        # A small angle belongs to the pose, such as the tilt of an arm, and blends well.
        if absf(offset) < TAU / 8.0:
            offset = 0.0
    var span := int(absf(clip.y))
    for i in span + 1:
        var back := Basis(axis, -offset - TAU * amount * i / maxi(span, 1))
        var row := int(clip.x) + i
        var pose := _sampled_pose(row, bone) * Transform3D(back, pivot - back * pivot)
        _store_pose(data, row, bone, pose)


## What a bone turns on through a clip, as axis * angle in the space of the baked mesh.
## Zero for a part that swings and comes back, and in a loop for one that turns unevenly.
func _turning(clip: Vector4, bone: int) -> Vector3:
    var steps := PackedVector3Array()
    var sum := Vector3.ZERO
    var first := Basis.IDENTITY
    var last := Basis.IDENTITY
    var has_first := false
    for i in int(absf(clip.y)) + 1:
        var basis := _sampled_pose(int(clip.x) + i, bone).basis
        if not _is_flat(basis):
            basis = basis.orthonormalized()
            if has_first:
                sum += _rotation_vector(last.inverse() * basis)
            else:
                first = basis
                has_first = true
            last = basis
        steps.append(sum)
    if sum.length() < MIN_TURNS * TAU:
        return sum
    var axis := sum.normalized()
    var least := 0.0
    var most := 0.0
    for i in steps.size():
        var ahead := steps[i].dot(axis) - sum.length() * i / (steps.size() - 1)
        least = minf(least, ahead)
        most = maxf(most, ahead)
    if clip.y > 0.0 and most - least > MAX_UNEVEN * maxf(sum.length(), TAU):
        return Vector3.ZERO
    if _rotation_vector(first.inverse() * last).length() > 0.1:
        return sum
    # Back in its first pose, it has made whole turns. A limb that circles adds up to a
    # part of a turn, and a part that nods while it turns to a little less than a whole one.
    var turns := roundf(sum.length() / TAU)
    if absf(sum.length() / TAU - turns) > 0.25:
        return Vector3.ZERO
    return axis * turns * TAU


## Axis * angle, the short way round.
func _rotation_vector(basis: Basis) -> Vector3:
    var turn := basis.get_rotation_quaternion()
    if turn.w < 0.0:
        turn = -turn
    var axis := Vector3(turn.x, turn.y, turn.z)
    var sine := axis.length()
    return Vector3.ZERO if sine < 1.0e-6 else axis * (2.0 * atan2(sine, turn.w) / sine)


## The point that a turning bone turns about: the origin of the joint that turns, its own or
## one that it hangs from. That is exact, also while a hull bobs or an arm swings.
func _pivot(role: AnimClipData.Role, clip: Vector4, bone: int, axis: Vector3) -> Vector3:
    var estimate := _point_on_axis(clip, bone)
    var rest := _sampled_pose(0, bone)
    if _is_flat(rest.basis):
        return estimate
    var animation := _player.get_animation(_entries[role].body_animation_name())
    for joint in _joint_chain(bone):
        if _joint_turns(animation, joint, int(absf(clip.y))):
            var origin := rest.affine_inverse() * _joint_origin(joint)
            # Position keys can move the origin itself in a circle. Compared at the same place
            # along the axis, as the hull may move one end of it more than the other.
            var beside := origin + (estimate - origin).slide(axis)
            var circles := _movement(clip, bone, beside) < _movement(clip, bone, origin) / 4.0
            return beside if circles else origin
    return estimate


## A palette bone and all that it hangs from, as [node, skeleton bone or -1].
func _joint_chain(bone: int) -> Array[Array]:
    var result: Array[Array] = []
    var node: Node = _bones[bone]["node"]
    if _bones[bone].has("skeleton"):
        _add_bone_chain(result, _bones[bone]["skeleton"], _bones[bone]["bone"])
    while node != _root and node is Node3D:
        result.append([node, -1])
        if node is BoneAttachment3D and node.get_parent() is Skeleton3D:
            var skeleton := node.get_parent() as Skeleton3D
            _add_bone_chain(result, skeleton, skeleton.find_bone(node.bone_name))
        node = node.get_parent()
    return result


func _add_bone_chain(chain: Array[Array], skeleton: Skeleton3D, bone: int) -> void:
    while bone >= 0:
        chain.append([skeleton, bone])
        bone = skeleton.get_bone_parent(bone)


## Place of a joint in the model, which must be in its rest pose.
func _joint_origin(joint: Array) -> Vector3:
    var place := _model_transform(joint[0])
    if joint[1] >= 0:
        place = place * _bone_transform(joint[0], joint[1])
    return place.origin


## True if the keys of a joint turn it on against its parent.
func _joint_turns(animation: Animation, joint: Array, steps: int) -> bool:
    var path := str(_player.get_node(_player.root_node).get_path_to(joint[0]))
    if joint[1] >= 0:
        path += ":" + (joint[0] as Skeleton3D).get_bone_name(joint[1])
    var track := animation.find_track(NodePath(path), Animation.TYPE_ROTATION_3D)
    if track < 0:
        return false
    var sum := Vector3.ZERO
    var last := Basis(animation.rotation_track_interpolate(track, 0.0))
    for i in range(1, steps + 1):
        var time := animation.length * i / steps
        var next := Basis(animation.rotation_track_interpolate(track, time))
        sum += _rotation_vector(last.inverse() * next)
        last = next
    return sum.length() >= MIN_TURNS * TAU


## Mean square distance of a point on a bone from its middle place in a clip.
func _movement(clip: Vector4, bone: int, point: Vector3) -> float:
    var count := int(absf(clip.y)) + 1
    var sum := Vector3.ZERO
    var squares := 0.0
    var first := _sampled_pose(int(clip.x), bone) * point
    for i in count:
        var way := _sampled_pose(int(clip.x) + i, bone) * point - first
        sum += way
        squares += way.length_squared()
    return maxf(squares / count - (sum / count).length_squared(), 0.0)


## The point of a turning bone that is in the same place again when the bone is turned the
## furthest from where the clip starts.
func _point_on_axis(clip: Vector4, bone: int) -> Vector3:
    var first := _sampled_pose(int(clip.x), bone)
    var result := Vector3.ZERO
    var largest := 0.0
    if _is_flat(first.basis):
        return result
    for i in int(absf(clip.y)) + 1:
        var pose := _sampled_pose(int(clip.x) + i, bone)
        if _is_flat(pose.basis):
            continue
        var step := first.affine_inverse() * pose
        var turn := _rotation_vector(step.basis.orthonormalized())
        var angle := turn.length()
        if angle > largest:
            largest = angle
            var axis := turn / angle
            var across := step.origin.slide(axis)
            result = (across + axis.cross(across) / tan(angle / 2.0)) / 2.0
    return result


## A part scaled to nothing has no rotation and no inverse.
func _is_flat(basis: Basis) -> bool:
    return absf(basis.determinant()) <= 1.0e-9


func _is_skinned(mesh_node: MeshInstance3D) -> bool:
    return mesh_node.skin != null and mesh_node.get_node_or_null(mesh_node.skeleton) is Skeleton3D


func _add_bones(mesh_node: MeshInstance3D, xform: Transform3D) -> void:
    var inverse := xform.affine_inverse()
    if not _is_skinned(mesh_node):
        _bones.append({"node": mesh_node, "inverse": inverse})
        return
    var skeleton := mesh_node.get_node(mesh_node.skeleton) as Skeleton3D
    for i in mesh_node.skin.get_bind_count():
        var bone := mesh_node.skin.get_bind_bone(i)
        if bone < 0:
            bone = skeleton.find_bone(mesh_node.skin.get_bind_name(i))
        (
            _bones
            . append(
                {
                    "node": mesh_node,
                    "inverse": inverse,
                    "skeleton": skeleton,
                    "bone": bone,
                    "bind": mesh_node.skin.get_bind_pose(i),
                }
            )
        )


## Keeps each vertex's four largest weights, largest first (the shader stops at
## the first zero), rescaled to a sum of 1.
func _copy_strongest_weights(
    arrays: Array, first: int, bones: PackedInt32Array, weights: PackedFloat32Array
) -> void:
    var source_bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
    var source_weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
    var stride: int = source_weights.size() / (weights.size() / _WEIGHTS)
    for i in weights.size() / _WEIGHTS:
        var influences: Array[Vector2] = []
        for k in stride:
            influences.append(Vector2(source_weights[i * stride + k], source_bones[i * stride + k]))
        influences.sort()
        influences.reverse()
        var total := 0.0
        for k in _WEIGHTS:
            total += influences[k].x
        if total <= 0.0:
            influences[0] = Vector2(1.0, source_bones[i * stride])
            total = 1.0
        for k in _WEIGHTS:
            bones[i * _WEIGHTS + k] = first + int(influences[k].y)
            weights[i * _WEIGHTS + k] = influences[k].x / total
        if weights[i * _WEIGHTS + 1] > 0.0:
            for k in _WEIGHTS:
                if weights[i * _WEIGHTS + k] > 0.0:
                    _shared_bones[bones[i * _WEIGHTS + k]] = true


## Rows from the clip's start to its end, both included.
func _sample_clip(animation: Animation) -> Array[PackedFloat32Array]:
    var rate := MatchClock.TICKS_PER_SECOND
    while true:
        var span := maxi(1, roundi(animation.length * rate))
        var rows: Array[PackedFloat32Array] = []
        var turn := 0.0
        var previous: Array[Quaternion] = []
        for i in span + 1:
            _reset_pose()
            _apply(animation, animation.length * i / span)
            var rotations: Array[Quaternion] = []
            rows.append(_sample_row(rotations))
            for b in previous.size():
                turn = maxf(turn, previous[b].angle_to(rotations[b]))
            previous = rotations
        if turn <= MAX_TURN_PER_ROW or rate >= MAX_SAMPLE_RATE:
            return rows
        rate *= 2
    return []


func _sample_row(rotations: Array[Quaternion] = []) -> PackedFloat32Array:
    var row := PackedFloat32Array()
    for bone in _bones:
        var pose: Transform3D = _model_transform(bone["node"])
        if bone.has("skeleton"):
            pose = pose * _bone_transform(bone["skeleton"], bone["bone"]) * bone["bind"]
        pose = pose * bone["inverse"]
        var basis := pose.basis
        rotations.append(
            Quaternion.IDENTITY if _is_flat(basis) else basis.get_rotation_quaternion()
        )
        for axis in 3:
            row.append_array([basis.x[axis], basis.y[axis], basis.z[axis], pose.origin[axis]])
    return row


## Transform of a node relative to the model root, like ModelBaker's. The model is
## not in the scene tree, where neither global transforms nor bone attachments
## are updated.
func _model_transform(node: Node) -> Transform3D:
    var result := Transform3D.IDENTITY
    while node != _root and node is Node3D:
        var local: Transform3D = (node as Node3D).transform
        if node is BoneAttachment3D and node.get_parent() is Skeleton3D:
            var skeleton := node.get_parent() as Skeleton3D
            local = _bone_transform(skeleton, skeleton.find_bone(node.bone_name))
        result = local * result
        node = node.get_parent()
    return result


func _bone_transform(skeleton: Skeleton3D, bone: int) -> Transform3D:
    var result := Transform3D.IDENTITY
    while bone >= 0:
        result = skeleton.get_bone_pose(bone) * result
        bone = skeleton.get_bone_parent(bone)
    return result


func _reset_pose() -> void:
    for node in _rest:
        node.transform = _rest[node]
        if node is Skeleton3D:
            (node as Skeleton3D).reset_bone_poses()


func _apply(animation: Animation, time: float) -> void:
    var base := _player.get_node(_player.root_node)
    for track in animation.get_track_count():
        var path := animation.track_get_path(track)
        var node := base.get_node_or_null(NodePath(path.get_concatenated_names())) as Node3D
        if node == null:
            continue
        var skeleton := node as Skeleton3D
        var bone := -1
        if skeleton != null and path.get_subname_count() > 0:
            bone = skeleton.find_bone(path.get_subname(0))
        match animation.track_get_type(track):
            Animation.TYPE_POSITION_3D:
                var value := animation.position_track_interpolate(track, time)
                if bone >= 0:
                    skeleton.set_bone_pose_position(bone, value * skeleton.motion_scale)
                else:
                    node.position = value
            Animation.TYPE_ROTATION_3D:
                var value := animation.rotation_track_interpolate(track, time)
                if bone >= 0:
                    skeleton.set_bone_pose_rotation(bone, value)
                else:
                    node.quaternion = value
            Animation.TYPE_SCALE_3D:
                var value := animation.scale_track_interpolate(track, time)
                if bone >= 0:
                    skeleton.set_bone_pose_scale(bone, value)
                else:
                    node.scale = value
