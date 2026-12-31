extends Node

# Instanced unit animation: the baked pose texture against the engine's own
# playback, gameplay state -> clip, and the per-instance state through every
# UnitMeshRenderer slot operation. The headless renderer drops MultiMesh contents
# and shaders, so poses come from the translated shader source (PoseShaderRunner) and
# instance state from the bucket's "custom" copy, which is what gets written to the
# MultiMesh.

const SCENE_PATH := "res://__test_unit_animation__.tscn"
const IDLE := AnimClipData.Role.IDLE
const MOVE := AnimClipData.Role.MOVE
const FIRE := AnimClipData.Role.FIRE
const DIE := AnimClipData.Role.DIE
const LENGTHS := {"idle": 1.0, "move": 0.8, "fire": 0.4, "die": 1.2}
const TICKS := {"idle": 30, "move": 24, "fire": 12, "die": 36}

var _renderer: UnitMeshRenderer
var _container: Node3D
var _scene: PackedScene
var _material: StandardMaterial3D
var _fog_was := false
var _shroud_was := true
var _insets_was := Vector4i.ZERO


func _setup() -> void:
    var root := (Engine.get_main_loop() as SceneTree).root
    _renderer = root.get_node("UnitMeshRenderer") as UnitMeshRenderer
    _renderer.clear_all()
    _container = Node3D.new()
    root.add_child(_container)
    TerrainSystem.init_grid(50, 50)
    _insets_was = _insets()
    _set_insets(BoundsSystem.DEFAULT_VISIBLE_INSETS)
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    var rules := GlobalRules.get_current()
    _fog_was = rules.fog_of_war
    _shroud_was = rules.shroud_enabled
    rules.fog_of_war = false
    rules.shroud_enabled = false
    _material = StandardMaterial3D.new()
    _scene = _model_scene()
    _scene.take_over_path(SCENE_PATH)
    BatchLoader._cache[SCENE_PATH] = _scene


func _teardown() -> void:
    _renderer.clear_all()
    _container.free()
    BatchLoader._cache.erase(SCENE_PATH)
    for key: String in ModelBaker._bake_cache.keys():
        if key.begins_with(SCENE_PATH):
            ModelBaker._bake_cache.erase(key)
    _scene = null
    _set_insets(_insets_was)
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _fog_was
    rules.shroud_enabled = _shroud_was
    PlayerManager._players.clear()
    PlayerManager._init_defaults()


func _insets() -> Vector4i:
    return Vector4i(
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset
    )


func _set_insets(insets: Vector4i) -> void:
    BoundsSystem.left_inset = insets.x
    BoundsSystem.right_inset = insets.y
    BoundsSystem.top_inset = insets.z
    BoundsSystem.bottom_inset = insets.w


# --- Fixture model -----------------------------------------------------------


func _mesh_node(node_name: String, mesh: Mesh, parent: Node, root: Node) -> MeshInstance3D:
    var node := MeshInstance3D.new()
    node.name = node_name
    node.mesh = mesh
    parent.add_child(node)
    node.owner = root
    return node


## A strip of points down a leg, bound to the hip at the top and the knee at the
## bottom. `binds` lists the skeleton bone of each skin index. With `stride` 8 the
## two real influences sit behind empty ones.
func _leg_mesh(x: float, binds: Array[int], stride: int) -> ArrayMesh:
    var box := BoxMesh.new()
    box.size = Vector3(0.2, 1.0, 0.2)
    box.subdivide_height = 4
    var arrays := box.surface_get_arrays(0)
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var bones := PackedInt32Array()
    var weights := PackedFloat32Array()
    for i in vertices.size():
        vertices[i] += Vector3(x, 0.5, 0.0)
        var hip := clampf(vertices[i].y, 0.0, 1.0)
        for k in stride - 2:
            bones.append(0)
            weights.append(0.0)
        bones.append_array([binds.find(0), binds.find(1)])
        weights.append_array([hip, 1.0 - hip])
    arrays[Mesh.ARRAY_VERTEX] = vertices
    arrays[Mesh.ARRAY_BONES] = bones
    arrays[Mesh.ARRAY_WEIGHTS] = weights
    var mesh := ArrayMesh.new()
    var flags := Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if stride == 8 else 0
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, flags)
    mesh.surface_set_material(0, _material)
    return mesh


func _add_leg(skeleton: Skeleton3D, root: Node, x: float, binds: Array[int], stride: int) -> void:
    var leg := _mesh_node("Leg%d" % stride, _leg_mesh(x, binds, stride), skeleton, root)
    var skin := Skin.new()
    for bone in binds:
        skin.add_bind(bone, skeleton.get_bone_global_rest(bone).affine_inverse())
    leg.skin = skin
    leg.skeleton = NodePath("..")


func _box(size: Vector3) -> BoxMesh:
    var box := BoxMesh.new()
    box.size = size
    box.material = _material
    return box


## Two skinned legs with different skins, a pack attached to a bone, and a rotor on
## a scaled, tilted pivot. All with one material.
func _model_scene() -> PackedScene:
    var root := Node3D.new()
    root.name = "Walker"
    var skeleton := Skeleton3D.new()
    skeleton.name = "Rig"
    skeleton.transform = Transform3D(Basis(Vector3.UP, 0.4), Vector3(0.1, 0.0, -0.2))
    root.add_child(skeleton)
    skeleton.owner = root
    skeleton.add_bone("hip")
    skeleton.add_bone("knee")
    skeleton.set_bone_parent(1, 0)
    skeleton.set_bone_rest(0, Transform3D(Basis(), Vector3(0.0, 1.0, 0.0)))
    skeleton.set_bone_rest(1, Transform3D(Basis(), Vector3(0.0, -0.5, 0.0)))
    skeleton.reset_bone_poses()
    _add_leg(skeleton, root, 0.3, [0, 1], 4)
    _add_leg(skeleton, root, -0.3, [1, 0], 8)
    var attachment := BoneAttachment3D.new()
    attachment.name = "Back"
    attachment.bone_name = "hip"
    attachment.transform = skeleton.get_bone_global_rest(0)
    skeleton.add_child(attachment)
    attachment.owner = root
    _mesh_node("Pack", _box(Vector3(0.3, 0.3, 0.2)), attachment, root).position.z = 0.3
    var pivot := Node3D.new()
    pivot.name = "Mast"
    pivot.transform = Transform3D(
        Basis(Vector3.RIGHT, 0.2).scaled(Vector3(0.5, 0.5, 0.5)), Vector3(0.0, 1.6, 0.0)
    )
    root.add_child(pivot)
    pivot.owner = root
    _mesh_node("Rotor", _box(Vector3(2.0, 0.05, 0.1)), pivot, root)
    var player := AnimationPlayer.new()
    player.name = "Player"
    root.add_child(player)
    player.owner = root
    var library := AnimationLibrary.new()
    for clip: String in LENGTHS:
        library.add_animation(clip, _animation(clip))
    player.add_animation_library("", library)
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


## Keys at 30 fps, like an exported Blender action.
func _animation(clip: String) -> Animation:
    var animation := Animation.new()
    animation.length = LENGTHS[clip]
    var hip := animation.add_track(Animation.TYPE_ROTATION_3D)
    animation.track_set_path(hip, "Rig:hip")
    var knee := animation.add_track(Animation.TYPE_ROTATION_3D)
    animation.track_set_path(knee, "Rig:knee")
    var rotor := animation.add_track(Animation.TYPE_ROTATION_3D)
    animation.track_set_path(rotor, "Mast/Rotor")
    var body := -1
    if clip == "die":
        body = animation.add_track(Animation.TYPE_POSITION_3D)
        animation.track_set_path(body, "Rig:hip")
    var frames := roundi(animation.length * 30.0)
    for i in frames + 1:
        var time := i / 30.0
        var t := float(i) / frames
        var swing := 0.0
        match clip:
            "idle":
                swing = 0.1 * sin(TAU * t)
            "move":
                swing = 0.7 * sin(TAU * t)
            "fire":
                swing = -0.4 * sin(PI * t)
            "die":
                swing = 1.4 * t
                animation.position_track_insert_key(body, time, Vector3(0.0, 1.0 - 0.8 * t, 0.0))
        animation.rotation_track_insert_key(hip, time, Quaternion(Vector3.RIGHT, swing))
        animation.rotation_track_insert_key(knee, time, Quaternion(Vector3.RIGHT, -swing))
        # 5 turns per second: 60 degrees between two keys.
        animation.rotation_track_insert_key(rotor, time, Quaternion(Vector3.UP, TAU * 5.0 * time))
    return animation


func _clips(names: Array = ["idle", "move", "fire", "die"]) -> Array[AnimClipData]:
    var clips: Array[AnimClipData] = []
    for clip_name: String in names:
        var clip := AnimClipData.new()
        clip.role = AnimClipData.Role[clip_name.to_upper()]
        clips.append(clip)
    return clips


func _bake(clips: Array[AnimClipData]) -> Dictionary:
    return ModelBaker.bake_model(SCENE_PATH, false, clips)


# --- Reading poses -----------------------------------------------------------


## Every vertex as the engine poses it, in ModelBaker's depth-first order.
func _reference(model: Node3D) -> PackedVector3Array:
    var result := PackedVector3Array()
    for path: String in ["Rig/Leg4", "Rig/Leg8", "Rig/Back/Pack", "Mast/Rotor"]:
        var node := model.get_node(path) as MeshInstance3D
        var arrays := node.mesh.surface_get_arrays(0)
        var to_model := model.global_transform.affine_inverse() * node.global_transform
        var skeleton := node.get_node_or_null(node.skeleton) as Skeleton3D
        var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
        for i in vertices.size():
            var vertex := vertices[i]
            if node.skin:
                vertex = _skin_vertex(node.skin, skeleton, arrays, i)
            result.append(to_model * vertex)
    return result


func _skin_vertex(skin: Skin, skeleton: Skeleton3D, arrays: Array, i: int) -> Vector3:
    var stride: int = arrays[Mesh.ARRAY_BONES].size() / arrays[Mesh.ARRAY_VERTEX].size()
    var result := Vector3.ZERO
    for k in stride:
        var bind: int = arrays[Mesh.ARRAY_BONES][i * stride + k]
        var pose := skeleton.get_bone_global_pose(skin.get_bind_bone(bind))
        result += (
            arrays[Mesh.ARRAY_WEIGHTS][i * stride + k]
            * (pose * skin.get_bind_pose(bind) * (arrays[Mesh.ARRAY_VERTEX][i] as Vector3))
        )
    return result


## Every vertex of the baked mesh as the shader places it at `now`.
func _posed(mesh: ArrayMesh, custom: Color, now: float) -> PackedVector3Array:
    var shader := PoseShaderRunner.new(mesh.surface_get_material(0) as ShaderMaterial)
    return shader.vertices(mesh.surface_get_arrays(0), custom, now)


func _max_distance(a: PackedVector3Array, b: PackedVector3Array) -> float:
    if a.size() != b.size():
        return INF
    var worst := 0.0
    for i in a.size():
        worst = maxf(worst, a[i].distance_to(b[i]))
    return worst


func test_baked_poses_match_the_source_animation():
    _setup()
    var bake := _bake(_clips())
    var mesh: ArrayMesh = bake["mesh"]
    var clip_set: UnitClipSet = bake["clip_set"]
    TestHelper.assert_eq(mesh.get_surface_count(), 1, "both skins and the rigid parts merge")
    var model := _scene.instantiate() as Node3D
    _container.add_child(model)
    var player := model.get_node("Player") as AnimationPlayer
    var skeleton := model.get_node("Rig") as Skeleton3D
    var rest: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
    for role: AnimClipData.Role in AnimClipData.BODY_ROLES:
        var clip: String = AnimClipData.Role.find_key(role).to_lower()
        var worst := 0.0
        var moved := 0.0
        # From the end of the blend to the end of the clip, mostly between source keys.
        for i in 12:
            var ticks := lerpf(UnitClipSet.BLEND_TICKS, TICKS[clip] - 0.01, i / 11.0)
            player.play(clip)
            player.seek(ticks / 30.0, true)
            skeleton.force_update_all_bone_transforms()
            (skeleton.get_node("Back") as BoneAttachment3D).on_skeleton_update()
            var expected := _reference(model)
            var custom := clip_set.start_settled(Color(), role, 0.0, 100.0)
            var start := 100.0 - UnitClipSet.BLEND_TICKS
            var actual := _posed(mesh, custom, start + ticks)
            worst = maxf(worst, _max_distance(actual, expected))
            moved = maxf(moved, _max_distance(expected, rest))
        TestHelper.assert_true(moved > 0.2, "%s moves the model (%.3f)" % [clip, moved])
        TestHelper.assert_true(worst < 0.005, "%s is off by %.4f units" % [clip, worst])
    _teardown()
    _finish()


## A straight arm along Y in one skinned mesh, bent 90 degrees at y = 0 by its
## "idle" clip. Rigid: two halves whose rims coincide, one bone each. Smooth: one
## tube whose weights blend over the joint. Returns [bake result, bent vertices]. With
## `turns_on` the clip is a whole turn instead, bent 90 degrees after a quarter of it.
func _bake_arm(smooth: bool, turns_on: bool = false) -> Array:
    var sides := 12
    var rings := 16
    var arrays: Array = []
    arrays.resize(Mesh.ARRAY_MAX)
    var vertices := PackedVector3Array()
    var normals := PackedVector3Array()
    var bones := PackedInt32Array()
    var weights := PackedFloat32Array()
    var indices := PackedInt32Array()
    var bent := PackedVector3Array()
    var bend := Basis(Vector3.RIGHT, PI / 2.0)
    for ring in rings + 2:
        # The rigid halves both have a ring at the joint.
        var second := ring > rings / 2
        var y := lerpf(-1.0, 1.0, float(ring - int(second)) / rings)
        var upper := clampf(y / 0.15 * 0.5 + 0.5, 0.0, 1.0) if smooth else float(second)
        for side in sides:
            var angle := TAU * side / sides
            var vertex := Vector3(cos(angle) * 0.15, y, sin(angle) * 0.15)
            vertices.append(vertex)
            normals.append(Vector3(cos(angle), 0.0, sin(angle)))
            bones.append_array([0, 1, 0, 0])
            weights.append_array([1.0 - upper, upper, 0.0, 0.0])
            bent.append(vertex * (1.0 - upper) + bend * vertex * upper)
            if ring == rings + 1 or ring == rings / 2:
                continue
            var i := ring * sides + side
            var next := ring * sides + (side + 1) % sides
            indices.append_array([i, i + sides, next, next, i + sides, next + sides])
    arrays[Mesh.ARRAY_VERTEX] = vertices
    arrays[Mesh.ARRAY_NORMAL] = normals
    arrays[Mesh.ARRAY_BONES] = bones
    arrays[Mesh.ARRAY_WEIGHTS] = weights
    arrays[Mesh.ARRAY_INDEX] = indices
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    mesh.surface_set_material(0, _material)
    var root := Node3D.new()
    var skeleton := Skeleton3D.new()
    skeleton.name = "Rig"
    root.add_child(skeleton)
    var arm := _mesh_node("Arm", mesh, skeleton, root)
    arm.skin = Skin.new()
    arm.skeleton = NodePath("..")
    for bone in ["upper", "lower"]:
        arm.skin.add_bind(skeleton.add_bone(bone), Transform3D.IDENTITY)
    var animation := Animation.new()
    animation.length = 1.0
    var track := animation.add_track(Animation.TYPE_ROTATION_3D)
    animation.track_set_path(track, "Rig:lower")
    for i in 9:
        var angle := TAU * i / 8.0 if turns_on else PI / 2.0 * (1.0 - absf(i - 4) / 4.0)
        animation.rotation_track_insert_key(track, i / 8.0, Quaternion(Vector3.RIGHT, angle))
    var library := AnimationLibrary.new()
    library.add_animation("idle", animation)
    var player := AnimationPlayer.new()
    root.add_child(player)
    player.add_animation_library("", library)
    var bake := ModelBaker.bake_merged_mesh(root, false, _clips(["idle"]))
    root.free()
    return [bake, bent]


func _distance_to_surface(
    point: Vector3, vertices: PackedVector3Array, indices: PackedInt32Array
) -> float:
    var nearest := INF
    for i in range(0, indices.size(), 3):
        var a := vertices[indices[i]]
        var b := vertices[indices[i + 1]]
        var c := vertices[indices[i + 2]]
        for edge: Array in [[a, b], [b, c], [c, a]]:
            var on_edge := Geometry3D.get_closest_point_to_segment(point, edge[0], edge[1])
            nearest = minf(nearest, point.distance_to(on_edge))
        var normal := (b - a).cross(c - a)
        if normal.length() < 1.0e-9:
            continue
        normal = normal.normalized()
        var height := normal.dot(point - a)
        var hit: Variant = Geometry3D.ray_intersects_triangle(
            point - normal * (height + signf(height) * 0.01), normal * signf(height), a, b, c
        )
        if hit != null:
            nearest = minf(nearest, absf(height))
    return nearest


func test_lods_keep_their_shape_when_the_model_bends():
    _setup()
    for smooth: bool in [false, true]:
        var kind := "smooth" if smooth else "rigid"
        var arm := _bake_arm(smooth)
        var bent: PackedVector3Array = arm[1]
        var surface := RenderingServer.mesh_get_surface(arm[0]["mesh"].get_rid(), 0)
        var lods: Array = surface["lods"]
        TestHelper.assert_true(lods.size() > 0, "%s: the arm has LODs" % kind)
        for lod: Dictionary in lods:
            var bytes: PackedByteArray = lod["index_data"]
            var indices := PackedInt32Array()
            for i in bytes.size() / 2:
                indices.append(bytes.decode_u16(i * 2))
            var worst := 0.0
            # Both ways: a lost bend moves the surface, a stretched seam adds one.
            for vertex in bent:
                worst = maxf(worst, _distance_to_surface(vertex, bent, indices))
            for i in range(0, indices.size(), 3):
                for k in 3:
                    var middle := (bent[indices[i + k]] + bent[indices[i + (k + 1) % 3]]) / 2.0
                    worst = maxf(
                        worst,
                        _distance_to_surface(middle, bent, arm[0]["mesh"].surface_get_arrays(0)[12])
                    )
            TestHelper.assert_true(
                worst <= ModelBaker.LOD_MAX_ERROR,
                "%s: LOD of %d triangles is %.3f off when bent" % [kind, indices.size() / 3, worst]
            )
    _teardown()


func test_loops_wrap_and_one_shots_hold():
    _setup()
    var clip_set: UnitClipSet = _bake(_clips())["clip_set"]
    for role: AnimClipData.Role in [IDLE, MOVE]:
        var length: int = TICKS["idle" if role == IDLE else "move"]
        TestHelper.assert_eq(clip_set.duration_ticks(role), length, "loop length in ticks")
        var custom := clip_set.start_settled(Color(), role, 0.0, 4.0)
        TestHelper.assert_true(
            absf(clip_set.row_at(custom, 5.0) - clip_set.row_at(custom, 5.0 + 3 * length)) < 0.01,
            "a loop is at the same pose three rounds later"
        )
    for role: AnimClipData.Role in [FIRE, DIE]:
        var length: int = TICKS["fire" if role == FIRE else "die"]
        TestHelper.assert_eq(clip_set.duration_ticks(role), length, "one-shot length in ticks")
        var custom := clip_set.start_settled(Color(), role, 0.0, 4.0)
        var end := clip_set.row_at(custom, float(length))
        TestHelper.assert_true(end > clip_set.row_at(custom, length - 3.0), "still playing")
        _assert_row(clip_set.row_at(custom, length * 5.0), end, "holds the last pose")
    _teardown()
    _finish()


func test_speed_scale_shortens_a_clip():
    _setup()
    var clips := _clips(["fire"])
    clips[0].speed_scale = 2.0
    var fast: UnitClipSet = _bake(clips)["clip_set"]
    TestHelper.assert_eq(fast.duration_ticks(FIRE), 6, "twice the speed takes half the ticks")
    var normal: UnitClipSet = _bake(_clips(["fire"]))["clip_set"]
    TestHelper.assert_eq(normal.duration_ticks(FIRE), 12, "other clip settings are another bake")
    _teardown()
    _finish()


func test_animated_material_keeps_the_look():
    _setup()
    _material.albedo_color = Color(0.2, 0.4, 0.6, 0.3)
    var mesh: ArrayMesh = _bake(_clips())["mesh"]
    var animated := mesh.surface_get_material(0) as ShaderMaterial
    TestHelper.assert_true(animated != null, "an unmasked material is converted")
    TestHelper.assert_eq(animated.shader, TeamColor.ANIMATED_SHADER, "to the pose shader")
    TestHelper.assert_eq(
        animated.get_shader_parameter("base_color"),
        Color(0.2, 0.4, 0.6, 1.0),
        "with its colour, and no team mask from its unused alpha"
    )
    TestHelper.assert_eq(
        TeamColor.shared_material(_material), _material, "the source material is untouched"
    )
    _teardown()
    _finish()


func test_models_without_clips_stay_static():
    _setup()
    var static_mesh: ArrayMesh = _bake([])["mesh"]
    TestHelper.assert_eq(_bake([])["clip_set"], null, "no clips, no clip set")
    TestHelper.assert_eq(
        static_mesh.surface_get_material(0), _material, "static bake keeps the source material"
    )
    var missing := _clips(["fire"])
    missing[0].clip_name = "no_such_animation"
    TestHelper.assert_eq(_bake(missing)["clip_set"], null, "a missing animation is no clip")
    _renderer.set_process(false)
    var entity := _make_unit(Vector3(5, 0, 5), 0, [])
    _renderer.play_clip(entity, MOVE)
    _renderer.play_clip(entity, DIE)
    var custom := _slot(entity)
    TestHelper.assert_eq(Color(0, custom.g, custom.b, custom.a), Color(0, 0, 0, 0), "no state")
    TestHelper.assert_true(not _renderer.is_processing(), "no per-frame work")
    _container.remove_child(entity)
    _renderer.unregister(entity)
    TestHelper.assert_eq(_renderer._active_count, 0, "no corpse")
    entity.free()
    _teardown()
    _finish()


# --- Instance state ----------------------------------------------------------


func _make_unit(pos: Vector3, player_id: int, clips: Array[AnimClipData]) -> Node3D:
    var entity := Node3D.new()
    entity.position = pos
    var model := Node3D.new()
    entity.add_child(model)
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.player_id = player_id
    entity.add_child(stats)
    _container.add_child(entity)
    var registered := _renderer.register(
        entity, SCENE_PATH, model, Transform3D.IDENTITY, false, [], player_id + 1.0, clips
    )
    TestHelper.assert_true(registered, "unit registers")
    return entity


## What the shader sees for a unit's body.
func _slot(entity: Node3D) -> Color:
    var entry: Dictionary = _renderer._registry[entity]
    var bucket: Dictionary = _renderer._buckets[entry["region"]][entry["model_path"]]
    TestHelper.assert_true(entry["slot"] < int(bucket["active_count"]), "slot is active")
    return bucket["custom"][entry["slot"]]


func _shown_clip(entity: Node3D) -> AnimClipData.Role:
    return (IDLE + int(_slot(entity).b)) as AnimClipData.Role


func _shown_row(entity: Node3D) -> float:
    var clip_set: UnitClipSet = _renderer._registry[entity]["clips"]
    return clip_set.row_at(_slot(entity), _renderer._ticks)


## Rows are stored as 32-bit floats.
func _assert_row(got: float, expected: float, msg: String) -> void:
    TestHelper.assert_true(absf(got - expected) < 0.01, "%s (%f, %f)" % [msg, got, expected])


func _advance(ticks: int) -> void:
    for i in ticks:
        MatchClock._advance_one_tick()


func _corpse_count() -> int:
    var count := 0
    for t: Dictionary in _renderer._tombstones.values():
        count += int(t.has("expires"))
    return count


## Dies like EntityFactory's death handling: state change, then out of the tree.
func _kill(entity: Node3D) -> void:
    _renderer.play_clip(entity, DIE)
    _renderer.unregister(entity)
    entity.free()


func test_clip_follows_state():
    _setup()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips())
    TestHelper.assert_true(_renderer.is_processing(), "animation time runs")
    TestHelper.assert_eq(_shown_clip(unit), IDLE, "starts idle")
    _renderer.play_clip(unit, FIRE)
    TestHelper.assert_eq(_shown_clip(unit), FIRE, "fires")
    _advance(TICKS["fire"] - 1)
    TestHelper.assert_eq(_shown_clip(unit), FIRE, "still in the fire clip")
    _advance(1)
    TestHelper.assert_eq(_shown_clip(unit), IDLE, "fire plays once, then idle")
    _advance(TICKS["fire"] * 3)
    TestHelper.assert_eq(_shown_clip(unit), IDLE, "and stays idle")

    _renderer.play_clip(unit, FIRE)
    _advance(5)
    _renderer.play_clip(unit, FIRE)
    _advance(TICKS["fire"] - 1)
    TestHelper.assert_eq(_shown_clip(unit), FIRE, "a second shot restarts the clip")
    _renderer.play_clip(unit, MOVE)
    TestHelper.assert_eq(_shown_clip(unit), MOVE, "moving off interrupts fire")
    _advance(TICKS["fire"] * 2)
    TestHelper.assert_eq(_shown_clip(unit), MOVE, "the interrupted fire clip ends nothing")
    _renderer.play_clip(unit, FIRE)
    TestHelper.assert_eq(_shown_clip(unit), MOVE, "a unit on the move keeps walking")
    _renderer.play_clip(unit, IDLE)
    TestHelper.assert_eq(_shown_clip(unit), IDLE, "stops")
    TestHelper.assert_eq(_slot(unit).r, 1.0, "owner colour survives every change")
    _teardown()
    _finish()


func test_new_clip_blends_from_the_shown_pose():
    _setup()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips())
    _renderer.play_clip(unit, MOVE)
    _advance(17)
    var before := _shown_row(unit)
    _renderer.play_clip(unit, IDLE)
    _assert_row(_slot(unit).a, before, "blends from the row shown at the switch")
    _assert_row(_shown_row(unit), before, "no jump at the switch")
    _teardown()
    _finish()


# --- Parts that turn on ------------------------------------------------------

const CART_CLIPS := {"idle": 30, "move": 24, "fire": 12}
## Turns per clip. The fan turns in both loops, and the move clip starts it half a turn on.
const CART_TURNS := {
    "Wheel": {"move": 3.0},
    "Fan": {"idle": 1.0, "move": 2.0},
    "Barrel": {"fire": 1.0},
}
const AXLES := {
    "Wheel": Vector3(0.7, 0.4, -0.9),
    "Fan": Vector3(0.0, 1.5, 0.6),
    "Barrel": Vector3(0.3, 1.0, 1.0)
}
const SHAFTS := {"Wheel": Vector3.RIGHT, "Fan": Vector3.UP, "Barrel": Vector3.BACK}
## Depth-first order of the meshes, 24 vertices each.
const CART_PARTS: Array[String] = ["Hull", "Wheel", "Fan", "Barrel", "Flash"]


## A hull that sinks 0.1 in its move clip and carries turning parts, each a box that sits
## off its axle, and a flash that only the fire clip shows.
func _use_cart() -> void:
    var root := Node3D.new()
    root.name = "Cart"
    var hull := _mesh_node("Hull", _box(Vector3(0.5, 0.5, 0.5)), root, root)
    for part: String in CART_TURNS:
        var node := _mesh_node(part, _part_mesh(SHAFTS[part]), hull, root)
        node.position = AXLES[part]
    _mesh_node("Flash", _box(Vector3(0.2, 0.2, 0.2)), hull, root).position.z = 2.0
    var player := AnimationPlayer.new()
    player.name = "Player"
    root.add_child(player)
    player.owner = root
    var library := AnimationLibrary.new()
    for clip: String in CART_CLIPS:
        library.add_animation(clip, _cart_animation(clip))
    player.add_animation_library("", library)
    _scene = PackedScene.new()
    _scene.pack(root)
    root.free()
    _scene.take_over_path(SCENE_PATH)
    BatchLoader._cache[SCENE_PATH] = _scene


func _part_mesh(shaft: Vector3) -> ArrayMesh:
    var arrays := _box(Vector3(0.1, 0.1, 0.1) + shaft.abs() * 0.1).surface_get_arrays(0)
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    for i in vertices.size():
        vertices[i] += Vector3(shaft.z, shaft.x, shaft.y) * 0.3
    arrays[Mesh.ARRAY_VERTEX] = vertices
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    mesh.surface_set_material(0, _material)
    return mesh


func _cart_animation(clip: String) -> Animation:
    var animation := Animation.new()
    var ticks: int = CART_CLIPS[clip]
    animation.length = ticks / 30.0
    var hull := animation.add_track(Animation.TYPE_POSITION_3D)
    animation.track_set_path(hull, "Hull")
    var height := -0.1 if clip == "move" else 0.0
    animation.position_track_insert_key(hull, 0.0, Vector3(0.0, height, 0.0))
    var flash := animation.add_track(Animation.TYPE_SCALE_3D)
    animation.track_set_path(flash, "Hull/Flash")
    var shown := Vector3.ONE if clip == "fire" else Vector3.ONE * 1.0e-4
    animation.scale_track_insert_key(flash, 0.0, shown)
    for part: String in CART_TURNS:
        var track := animation.add_track(Animation.TYPE_ROTATION_3D)
        animation.track_set_path(track, "Hull/" + part)
        var turns: float = CART_TURNS[part].get(clip, 0.0)
        var first := 0.5 if part == "Fan" and clip == "move" else 0.0
        for i in ticks + 1:
            var angle := TAU * (first + turns * i / ticks)
            animation.rotation_track_insert_key(track, i / 30.0, Quaternion(SHAFTS[part], angle))
    return animation


## The vertices of one part of the cart as drawn at `now`.
func _drawn(unit: Node3D, part: String, now: float) -> PackedVector3Array:
    var mesh: ArrayMesh = _renderer._registry[unit]["mesh"]
    var first := CART_PARTS.find(part) * 24
    return _posed(mesh, _slot(unit), now).slice(first, first + 24)


func _middle(points: PackedVector3Array) -> Vector3:
    var sum := Vector3.ZERO
    for point in points:
        sum += point
    return sum / points.size()


## Length of the part relative to its mesh, and where it points from its axle.
func _arm(unit: Node3D, part: String, now: float) -> Vector3:
    var axle: Vector3 = AXLES[part] + _middle(_drawn(unit, "Hull", now))
    return (_middle(_drawn(unit, part, now)) - axle) / 0.3


## Follows a part for `ticks` ticks in quarters of a tick. It has to keep its length, stay on
## its axle, never turn back, and turn at most `fastest` degrees per tick. Returns the
## degrees it turned.
func _follow(unit: Node3D, part: String, ticks: int, fastest: float, what: String) -> float:
    var shaft: Vector3 = SHAFTS[part]
    var before := _arm(unit, part, _renderer._ticks)
    var shortest := before.length()
    var off_plane := 0.0
    var least := INF
    var most := -INF
    var total := 0.0
    for i in ticks * 4:
        var arm := _arm(unit, part, _renderer._ticks + (i % 4 + 1) / 4.0)
        if i % 4 == 3:
            _advance(1)
        shortest = minf(shortest, arm.length())
        off_plane = maxf(off_plane, absf(arm.dot(shaft)))
        var step := rad_to_deg(before.signed_angle_to(arm, shaft))
        least = minf(least, step)
        most = maxf(most, step)
        total += step
        before = arm
    TestHelper.assert_true(shortest > 0.98, "%s: %s shrinks to %.2f" % [what, part, shortest])
    TestHelper.assert_true(off_plane < 0.02, "%s: %s leaves its axle" % [what, part])
    TestHelper.assert_true(least > -0.5, "%s: %s turns back by %.1f" % [what, part, -least])
    TestHelper.assert_true(
        most < fastest / 4.0 + 0.5, "%s: %s jumps by %.1f degrees" % [what, part, most]
    )
    return total


func test_wheel_starts_and_stops_where_it_is():
    _setup()
    _use_cart()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips(["idle", "move", "fire"]))
    # 45 degrees per tick: the stops cover every eighth of a turn, and every start follows one.
    for ticks: int in [5, 6, 7, 8, 9, 10, 11, 12]:
        _renderer.play_clip(unit, MOVE)
        var turned := _follow(unit, "Wheel", ticks, 45.0, "start")
        TestHelper.assert_true(absf(turned - 45.0 * ticks) < 2.0, "drives %.0f degrees" % turned)
        _renderer.play_clip(unit, IDLE)
        turned = _follow(unit, "Wheel", 6, 45.0, "stop")
        TestHelper.assert_true(absf(turned) < 1.0, "stands after the stop (%.1f)" % turned)
        _renderer.play_clip(unit, FIRE)
        turned = _follow(unit, "Wheel", TICKS["fire"] + 5, 45.0, "shot")
        TestHelper.assert_eq(_shown_clip(unit), IDLE, "the shot is over")
        TestHelper.assert_true(absf(turned) < 1.0, "stands during a shot (%.1f)" % turned)
    # Back within the blend.
    for role: AnimClipData.Role in [MOVE, IDLE, MOVE, IDLE]:
        _renderer.play_clip(unit, role)
        _follow(unit, "Wheel", 1, 45.0, "short move")
    _teardown()
    _finish()


func test_barrel_finishes_its_turn_when_a_move_interrupts_the_shot():
    _setup()
    _use_cart()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips(["idle", "move", "fire"]))
    var rest := _arm(unit, "Barrel", _renderer._ticks)
    for ticks: int in [3, 6, 9]:
        _renderer.play_clip(unit, FIRE)
        var turned := _follow(unit, "Barrel", ticks, 30.0, "shot")
        TestHelper.assert_true(absf(turned - 30.0 * ticks) < 2.0, "turns %.0f degrees" % turned)
        _renderer.play_clip(unit, MOVE)
        turned += _follow(unit, "Barrel", 6, 90.0, "interrupted")
        TestHelper.assert_true(absf(turned - 360.0) < 2.0, "ends the turn (%.0f)" % turned)
        _renderer.play_clip(unit, IDLE)
        _follow(unit, "Barrel", 6, 1.0, "stop")
        var arm := _arm(unit, "Barrel", _renderer._ticks)
        TestHelper.assert_true(arm.distance_to(rest) < 0.02, "at rest as authored")
    _renderer.play_clip(unit, FIRE)
    TestHelper.assert_true(
        absf(_follow(unit, "Barrel", 18, 30.0, "whole shot") - 360.0) < 2.0, "one turn per shot"
    )
    _teardown()
    _finish()


func test_fan_that_never_stops_keeps_its_size():
    _setup()
    _use_cart()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips(["idle", "move", "fire"]))
    # It catches up with the new clip by less than a turn in the four ticks of the blend.
    for ticks: int in [5, 7, 10, 12]:
        for role: AnimClipData.Role in [MOVE, IDLE]:
            _renderer.play_clip(unit, role)
            _follow(unit, "Fan", 4, 90.0 + 30.0, "change")
            _follow(unit, "Fan", ticks, 30.0 if role == MOVE else 12.0, "after the blend")
    _teardown()
    _finish()


func test_scaled_away_part_and_hull_still_blend():
    _setup()
    _use_cart()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips(["idle", "move", "fire"]))
    var size := func(now: float) -> float:
        var flash := _drawn(unit, "Flash", now)
        return flash[0].distance_to(_middle(flash)) / (Vector3.ONE * 0.1).length()
    TestHelper.assert_true(size.call(_renderer._ticks) < 0.01, "no flash at rest")
    _renderer.play_clip(unit, FIRE)
    _advance(6)
    TestHelper.assert_true(absf(size.call(_renderer._ticks) - 1.0) < 0.01, "flash in the shot")
    _renderer.play_clip(unit, MOVE)
    TestHelper.assert_true(absf(_middle(_drawn(unit, "Hull", _renderer._ticks)).y) < 0.001, "up")
    _advance(2)
    TestHelper.assert_true(absf(size.call(_renderer._ticks) - 0.5) < 0.01, "halfway gone")
    var height := _middle(_drawn(unit, "Hull", _renderer._ticks)).y
    TestHelper.assert_true(absf(height + 0.05) < 0.001, "hull halfway down (%.3f)" % height)
    _advance(2)
    TestHelper.assert_true(size.call(_renderer._ticks) < 0.01, "gone")
    _teardown()
    _finish()


func test_limbs_are_no_turning_parts():
    _setup()
    var mesh: ArrayMesh = _bake(_clips())["mesh"]
    var material := mesh.surface_get_material(0) as ShaderMaterial
    var row: int = material.get_shader_parameter("pose_turn_row")
    var image := (material.get_shader_parameter("pose_texture") as Texture2D).get_image()
    TestHelper.assert_eq(row, image.get_height() - 1, "the rotor has a row of its own")
    var turning: Array[int] = []
    for bone in image.get_width() / 3:
        var axis := image.get_pixel(bone * 3 + 1, row)
        if Vector3(axis.r, axis.g, axis.b).length() > 0.5:
            turning.append(bone)
    # Two bones for each of the two legs, then the pack.
    TestHelper.assert_eq(turning, [5] as Array[int], "only the rotor turns on")
    material = _bake_arm(false)[0]["mesh"].surface_get_material(0)
    TestHelper.assert_eq(
        material.get_shader_parameter("pose_turn_row"), 0, "no extra work without turning parts"
    )
    _teardown()
    _finish()


func test_turning_part_that_blends_into_its_neighbour_keeps_its_poses():
    _setup()
    for smooth: bool in [false, true]:
        var arm := _bake_arm(smooth, true)
        var mesh: ArrayMesh = arm[0]["mesh"]
        var clip_set: UnitClipSet = arm[0]["clip_set"]
        var custom := clip_set.start_settled(Color(), IDLE, 0.0, 0.0)
        var quarter := 30.0 / 4.0 - UnitClipSet.BLEND_TICKS
        var worst := _max_distance(_posed(mesh, custom, quarter), arm[1])
        var kind := "smooth" if smooth else "rigid"
        # Halfway between two rows the smooth arm may be 1 - cos(6 degrees) shorter.
        TestHelper.assert_true(worst < 0.007, "%s joint is off by %.4f" % [kind, worst])
    _teardown()
    _finish()


## A model of boxes that move as told: path -> func(share of the move clip) -> place in the
## parent. Parents come first. The idle clip holds share 0.
func _bake_movers(parts: Dictionary[String, Callable]) -> Dictionary:
    var root := Node3D.new()
    var player := AnimationPlayer.new()
    player.name = "Player"
    var library := AnimationLibrary.new()
    var idle := Animation.new()
    var move := Animation.new()
    idle.length = 0.5
    move.length = LENGTHS["move"]
    for path in parts:
        var parent := root.get_node(path.get_base_dir()) if "/" in path else root
        var part := _mesh_node(path.get_file(), _box(Vector3.ONE * 0.2), parent, root)
        part.transform = parts[path].call(0.0)
        for animation: Animation in [idle, move]:
            var places := animation.add_track(Animation.TYPE_POSITION_3D)
            var turns := animation.add_track(Animation.TYPE_ROTATION_3D)
            animation.track_set_path(places, path)
            animation.track_set_path(turns, path)
            for i in TICKS["move"] + 1 if animation == move else 1:
                var place: Transform3D = parts[path].call(float(i) / TICKS["move"])
                animation.position_track_insert_key(places, i / 30.0, place.origin)
                animation.rotation_track_insert_key(turns, i / 30.0, place.basis)
    library.add_animation("idle", idle)
    library.add_animation("move", move)
    player.add_animation_library("", library)
    root.add_child(player)
    var bake := ModelBaker.bake_merged_mesh(root, false, _clips(["idle", "move"]))
    root.free()
    return bake


## The vertices after a stop `ticks` ticks into the move clip, past the blend.
func _stopped(bake: Dictionary, ticks: int) -> PackedVector3Array:
    var clip_set: UnitClipSet = bake["clip_set"]
    var custom := clip_set.start_settled(Color(), MOVE, 0.0, UnitClipSet.BLEND_TICKS)
    custom = clip_set.start(custom, IDLE, ticks)
    return _posed(bake["mesh"], custom, ticks + UnitClipSet.BLEND_TICKS)


## Swings up and down once per turn of the wheel that it carries.
func _swing_arm(share: float) -> Transform3D:
    var swing := deg_to_rad(20.0) * (1.0 - cos(TAU * share))
    return Transform3D(Basis(Vector3.RIGHT, swing), Vector3.UP)


func _wheel_on_arm(share: float) -> Transform3D:
    return Transform3D(Basis(Vector3.RIGHT, TAU * share), Vector3(0.5, 0.0, 1.0))


## Hangs off the wheel, so that its own origin circles.
func _rim_on_wheel(_share: float) -> Transform3D:
    return Transform3D(Basis.IDENTITY, Vector3(0.0, 0.5, 0.0))


## Its position keys carry its origin around the axle.
func _wheel_beside_axle(share: float) -> Transform3D:
    var turn := Basis(Vector3.RIGHT, TAU * share)
    return Transform3D(turn, Vector3(-0.5, 1.0, 1.0) + turn * Vector3(0.0, 0.3, 0.0))


func test_wheel_stays_on_its_axle_when_the_axle_moves():
    _setup()
    var bake := _bake_movers(
        {
            "Arm": _swing_arm,
            "Arm/Wheel": _wheel_on_arm,
            "Arm/Wheel/Rim": _rim_on_wheel,
            "Loose": _wheel_beside_axle,
        }
    )
    var axle := Vector3(0.5, 1.0, 1.0)
    for ticks in range(0, TICKS["move"], 3):
        var points := _stopped(bake, ticks)
        var off := _middle(points.slice(24, 48)).distance_to(axle)
        TestHelper.assert_true(off < 0.01, "stop at %d: wheel is off by %.3f" % [ticks, off])
        var rim := _middle(points.slice(48, 72)) - axle
        var angle := rad_to_deg(Vector3.UP.signed_angle_to(rim, Vector3.RIGHT))
        var gap := absf(angle_difference(deg_to_rad(angle), TAU * ticks / TICKS["move"]))
        TestHelper.assert_true(absf(rim.length() - 0.5) < 0.01, "rim is %.3f out" % rim.length())
        TestHelper.assert_true(gap < 0.02, "rim stands at %.0f degrees at %d" % [angle, ticks])
        var place := _wheel_beside_axle(float(ticks) / TICKS["move"]).origin
        off = _middle(points.slice(72, 96)).distance_to(place)
        TestHelper.assert_true(off < 0.01, "stop at %d: loose wheel is off by %.3f" % [ticks, off])
    _teardown()
    _finish()


## A link of a track belt around two rollers 2 apart, 0.3 in radius.
func _belt_link(share: float) -> Transform3D:
    var way := share * (4.0 + TAU * 0.3)
    var half := 2.0 + PI * 0.3
    var turn := clampf((fmod(way, half) - 2.0) / 0.3, 0.0, PI)
    var place := Vector3(0.0, 0.0, minf(fmod(way, half), 2.0) - 1.0)
    place += Vector3(0.0, -cos(turn), sin(turn)) * 0.3
    return (
        Transform3D(Basis(Vector3.RIGHT, PI * floorf(way / half)))
        * Transform3D(Basis(Vector3.RIGHT, -turn), place)
    )


## A limb whose tip circles, but which does not turn about itself.
func _circling_limb(share: float) -> Transform3D:
    var around := Basis(Vector3.UP, TAU * share)
    var tilt := Basis(Vector3.RIGHT, deg_to_rad(60.0))
    return Transform3D(around * tilt * around.inverse(), Vector3.UP)


func test_parts_without_an_axle_go_back_to_their_idle_pose():
    _setup()
    var bake := _bake_movers({"Link": _belt_link, "Limb": _circling_limb})
    var clip_set: UnitClipSet = bake["clip_set"]
    var idle := clip_set.start_settled(Color(), IDLE, 0.0, 0.0)
    var authored := _posed(bake["mesh"], idle, 0.0)
    for ticks in range(0, TICKS["move"], 3):
        var off := _max_distance(_stopped(bake, ticks), authored)
        TestHelper.assert_true(off < 0.01, "stop at %d: off by %.3f" % [ticks, off])
    _teardown()
    _finish()


func test_fan_of_a_unit_without_a_move_clip_stands_during_a_shot():
    _setup()
    _use_cart()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips(["idle", "fire"]))
    for ticks: int in [5, 9, 13]:
        var turned := _follow(unit, "Fan", ticks, 12.0, "idle")
        TestHelper.assert_true(absf(turned - 12.0 * ticks) < 2.0, "turns (%.0f)" % turned)
        _renderer.play_clip(unit, FIRE)
        turned = _follow(unit, "Fan", TICKS["fire"], 1.0, "shot")
        TestHelper.assert_true(absf(turned) < 1.0, "stands during the shot (%.1f)" % turned)
    _teardown()
    _finish()


func test_wheel_of_a_fog_ghost_stands_still():
    _setup()
    _use_cart()
    var sighting := _enemy_in_sight(["idle", "move", "fire"])
    var enemy: Node3D = sighting[0]
    _renderer.play_clip(enemy, MOVE)
    _advance(14)
    var seen := _arm(enemy, "Wheel", _renderer._ticks)
    _hide_cell(sighting[1])
    TestHelper.assert_true(_renderer._registry[enemy]["fogged"], "frozen in fog")
    for i in 6:
        var arm := _arm(enemy, "Wheel", _renderer._ticks)
        TestHelper.assert_true(arm.distance_to(seen) < 0.02, "the wheel stands as last seen")
        _advance(1)
    _teardown()
    _finish()


func test_missing_clips_fall_back():
    _setup()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips(["move"]))
    TestHelper.assert_eq(_shown_row(unit), 0.0, "without an idle clip it rests")
    _renderer.play_clip(unit, FIRE)
    TestHelper.assert_eq(_shown_clip(unit), IDLE, "without a fire clip a shot shows nothing")
    _renderer.play_clip(unit, MOVE)
    _advance(10)
    TestHelper.assert_true(_shown_row(unit) > 0.0, "the clip it has plays")
    _kill(unit)
    TestHelper.assert_eq(_renderer._active_count, 0, "without a die clip it vanishes")

    var idler := _make_unit(Vector3(5, 0, 5), 0, _clips(["idle"]))
    var row := _shown_row(idler)
    _renderer.play_clip(idler, MOVE)
    _advance(TICKS["idle"])
    var span: float = _renderer._registry[idler]["clips"]._table[0].y
    TestHelper.assert_true(row > 0.0 and row <= span + 1.0, "idles")
    TestHelper.assert_true(
        _shown_row(idler) >= 1.0 and _shown_row(idler) <= span + 1.0, "and idles while moving"
    )
    _teardown()
    _finish()


func test_squad_does_not_move_in_lockstep():
    _setup()
    var rows: Dictionary = {}
    for i in 8:
        var unit := _make_unit(Vector3(2 + i * 2, 0, 5), 0, _clips())
        _renderer.play_clip(unit, MOVE)
        rows[unit] = null
    _advance(10)
    var distinct: Dictionary = {}
    for unit: Node3D in rows:
        distinct[snappedf(_shown_row(unit), 0.1)] = true
    TestHelper.assert_true(distinct.size() >= 5, "%d of 8 poses differ" % distinct.size())
    _teardown()
    _finish()


func test_state_survives_swap_remove_and_migration():
    _setup()
    var first := _make_unit(Vector3(2, 0, 2), 0, _clips())
    var second := _make_unit(Vector3(4, 0, 4), 1, _clips())
    _advance(3)
    _renderer.play_clip(second, MOVE)
    _advance(9)
    var custom := _slot(second)
    var row := _shown_row(second)
    TestHelper.assert_eq(_renderer._registry[second]["slot"], 1, "second slot")
    _renderer.unregister(first)
    TestHelper.assert_eq(_renderer._registry[second]["slot"], 0, "moved into the freed slot")
    TestHelper.assert_eq(_slot(second), custom, "with its clip, phase and colour")
    second.position = Vector3(2 + UnitMeshRenderer.REGION_SIZE, 0, 2)
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_renderer._registry[second]["region"], Vector2i(1, 0), "changed region")
    TestHelper.assert_eq(_slot(second), custom, "state migrates")
    _assert_row(_shown_row(second), row, "same pose")
    _teardown()
    _finish()


func test_match_clock_reset_does_not_stop_animation():
    _setup()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips())
    _advance(50)
    _renderer.play_clip(unit, FIRE)
    MatchClock.reset()
    _advance(1)
    var row := _shown_row(unit)
    _advance(5)
    TestHelper.assert_true(_shown_row(unit) != row, "keeps playing after the clock restarts")
    _advance(TICKS["fire"])
    TestHelper.assert_eq(_shown_clip(unit), IDLE, "and the shot still ends")
    _teardown()
    _finish()


# --- Fog ---------------------------------------------------------------------

const CELL := Vector2i(40, 40)


## An enemy in a cell the local player sees; `_hide_cell(key)` turns it into fog.
func _enemy_in_sight(clip_names: Array = ["idle", "move", "fire", "die"]) -> Array:
    var rules := GlobalRules.get_current()
    rules.fog_of_war = true
    rules.shroud_enabled = true
    var key := ShroudSystem.register_revealer(0, CELL, 5)
    ShroudSystem.resolve_dirty()
    var unit := _make_unit(CellUtil.cell_to_world(CELL), 1, _clips(clip_names))
    _renderer._physics_process(0.0)
    var entry: Dictionary = _renderer._registry[unit]
    TestHelper.assert_true(not entry["hidden"] and not entry["fogged"], "enemy is in sight")
    return [unit, key]


func _hide_cell(key: int) -> void:
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()
    _renderer._physics_process(0.0)


func test_fog_ghost_freezes_its_pose_until_revealed():
    _setup()
    var sighting := _enemy_in_sight()
    var enemy: Node3D = sighting[0]
    _renderer.play_clip(enemy, MOVE)
    _advance(13)
    var row := _shown_row(enemy)
    _hide_cell(sighting[1])
    TestHelper.assert_true(_renderer._registry[enemy]["fogged"], "frozen in fog")
    _assert_row(_shown_row(enemy), row, "in the pose it had")
    _advance(7)
    _assert_row(_shown_row(enemy), row, "and does not move")
    _renderer.play_clip(enemy, FIRE)
    _renderer.play_clip(enemy, IDLE)
    _renderer.set_team_color(enemy, 9.0)
    _assert_row(_shown_row(enemy), row, "gameplay in fog does not show")
    TestHelper.assert_eq(_slot(enemy).r, 2.0, "nor does a new owner")
    ShroudSystem.register_revealer(0, CELL, 5)
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_shown_clip(enemy), IDLE, "reveal shows the clip it is in now")
    TestHelper.assert_eq(_slot(enemy).r, 9.0, "and the new owner")
    var revealed := _shown_row(enemy)
    _advance(10)
    TestHelper.assert_true(_shown_row(enemy) != revealed, "playing again")
    _teardown()
    _finish()


func test_unit_destroyed_in_fog_stays_frozen():
    _setup()
    var sighting := _enemy_in_sight()
    var enemy: Node3D = sighting[0]
    _renderer.play_clip(enemy, MOVE)
    _advance(13)
    _hide_cell(sighting[1])
    var frozen := _slot(enemy)
    var key: String = _renderer._registry[enemy]["model_path"]
    _kill(enemy)
    TestHelper.assert_eq(_renderer._tombstones.size(), 1, "a ghost stays")
    TestHelper.assert_eq(_corpse_count(), 0, "not a corpse, which would give the death away")
    _advance(TICKS["die"] + UnitMeshRenderer.CORPSE_LINGER_TICKS + 1)
    TestHelper.assert_eq(_renderer._tombstones.size(), 1, "it does not expire")
    var ghost: Dictionary = _renderer._tombstones.values()[0]
    TestHelper.assert_eq(
        _renderer._buckets[ghost["region"]][key]["custom"][ghost["slot"]], frozen, "same pose"
    )
    _teardown()
    _finish()


# --- Death -------------------------------------------------------------------


func test_corpse_plays_the_die_clip_then_disappears():
    _setup()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips())
    var bystander := _make_unit(Vector3(7, 0, 5), 1, _clips())
    var key: String = _renderer._registry[unit]["model_path"]
    _renderer.play_clip(unit, DIE)
    _renderer.play_clip(unit, IDLE)
    TestHelper.assert_eq(_shown_clip(unit), DIE, "death is final")
    _renderer.unregister(unit)
    unit.free()
    TestHelper.assert_eq(_corpse_count(), 1, "the instance outlives its unit")
    var bucket: Dictionary = _renderer._buckets[Vector2i(0, 0)][key]
    TestHelper.assert_eq(int(bucket["active_count"]), 2, "and is still drawn")
    _renderer.unregister(bystander)
    var corpse: Dictionary = _renderer._tombstones.values()[0]
    TestHelper.assert_eq(corpse["slot"], 0, "one slot left")
    TestHelper.assert_eq(int(bucket["custom"][0].b), DIE - IDLE, "which is the corpse")
    _advance(TICKS["die"] + UnitMeshRenderer.CORPSE_LINGER_TICKS - 1)
    TestHelper.assert_eq(_corpse_count(), 1, "lies there for a while")
    _advance(1)
    TestHelper.assert_eq(_corpse_count(), 0, "then goes")
    TestHelper.assert_eq(_renderer._active_count, 0, "nothing left behind")
    TestHelper.assert_true(_renderer._buckets.is_empty(), "bucket freed")
    _teardown()
    _finish()


func test_unit_removed_alive_leaves_no_corpse():
    _setup()
    var unit := _make_unit(Vector3(5, 0, 5), 0, _clips())
    _renderer.unregister(unit)
    TestHelper.assert_eq(_renderer._active_count, 0, "sold, boarded or deployed units vanish")
    _teardown()
    _finish()


func test_unseen_death_leaves_no_corpse():
    _setup()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = true
    rules.shroud_enabled = true
    var enemy := _make_unit(CellUtil.cell_to_world(CELL), 1, _clips())
    _renderer._physics_process(0.0)
    TestHelper.assert_true(_renderer._registry[enemy]["hidden"], "enemy is under the shroud")
    _kill(enemy)
    TestHelper.assert_eq(_renderer._active_count, 0, "no corpse")
    _teardown()
    _finish()


func test_corpses_are_capped():
    _setup()
    var clips := _clips()
    for i in UnitMeshRenderer.MAX_CORPSES:
        _kill(_make_unit(Vector3(5, 0, 5), 0, clips))
    TestHelper.assert_eq(_corpse_count(), UnitMeshRenderer.MAX_CORPSES, "up to the cap")
    var oldest: int = _renderer._tombstones.keys()[0]
    _kill(_make_unit(Vector3(5, 0, 5), 0, clips))
    TestHelper.assert_eq(_corpse_count(), UnitMeshRenderer.MAX_CORPSES, "stays at the cap")
    TestHelper.assert_true(not _renderer._tombstones.has(oldest), "the oldest one went")
    var bucket: Dictionary = _renderer._buckets[Vector2i(0, 0)].values()[0]
    var slots: Dictionary = {}
    for corpse: Dictionary in _renderer._tombstones.values():
        slots[corpse["slot"]] = true
        TestHelper.assert_true(corpse["slot"] < bucket["active_count"], "corpse is drawn")
    TestHelper.assert_eq(slots.size(), UnitMeshRenderer.MAX_CORPSES, "each in its own slot")
    var living := _make_unit(Vector3(5, 0, 5), 0, clips)
    _advance(TICKS["die"] + UnitMeshRenderer.CORPSE_LINGER_TICKS + 1)
    TestHelper.assert_eq(_renderer._registry[living]["slot"], 0, "the living unit remains")
    _teardown()
    _finish()


func test_corpse_makes_room_for_a_living_unit():
    _setup()
    var clips := _clips()
    for i in UnitMeshRenderer.MAX_INSTANCES_PER_REGION - 1:
        _make_unit(Vector3(5, 0, 5), 0, clips)
    _kill(_make_unit(Vector3(5, 0, 5), 0, clips))
    TestHelper.assert_eq(_corpse_count(), 1, "the corpse has the last slot")
    var late := _make_unit(Vector3(5, 0, 5), 0, clips)
    TestHelper.assert_eq(_corpse_count(), 0, "it gives way")
    TestHelper.assert_true(_renderer._registry[late]["slot"] >= 0, "to the living unit")
    _teardown()
    _finish()


func test_clear_all_removes_corpses():
    _setup()
    _kill(_make_unit(Vector3(5, 0, 5), 0, _clips()))
    _renderer.clear_all()
    TestHelper.assert_eq(_renderer._active_count, 0, "map change clears corpses")
    _advance(TICKS["die"] + UnitMeshRenderer.CORPSE_LINGER_TICKS + 1)
    TestHelper.assert_eq(_renderer._active_count, 0, "and their expiry does nothing")
    _teardown()
    _finish()


# --- Gameplay wiring ---------------------------------------------------------


## A real unit from the game data, a rifleman by default, wearing the fixture model.
func _spawn_soldier(cell: Vector2i, id: String = "GDI_LIGHT_INFANTRY") -> Node3D:
    var art := ArtData.new()
    art.id = "test_soldier"
    art.model_path = SCENE_PATH
    art.animations = _clips()
    TestHelper.assert_eq(art.validate(), PackedStringArray(), "body clips need no model path")
    var soldier := (
        EntityFactory
        . spawn(
            id,
            {
                "world_pos": CellUtil.cell_to_world(cell),
                "player_id": 0,
                "parent": _container,
                "overrides": {"art_data": art},
            }
        )
    )
    var component := soldier.get_node("ArtComponent") as ArtComponent
    component._register_with_renderer(component.get_model_root())
    TestHelper.assert_true(_renderer._registry.has(soldier), "soldier registered")
    return soldier


func _walk(movement: MovementController, until_moving: bool) -> bool:
    for i in 600:
        if movement.is_in_motion() == until_moving:
            return true
        movement.tick(1.0 / 60.0)
    return false


func test_soldier_walks_shoots_and_dies():
    _setup()
    var soldier := _spawn_soldier(Vector2i(20, 20))
    var movement := soldier.get_node("MovementController") as MovementController
    var combat := soldier.get_node("CombatComponent") as CombatComponent
    var art := soldier.get_node("ArtComponent") as ArtComponent
    TestHelper.assert_true(art._clips.is_empty(), "no separate clip nodes")
    TestHelper.assert_eq(_shown_clip(soldier), IDLE, "stands")

    movement.move_to_point(soldier.global_position + Vector3(1.5, 0.0, 0.0), true)
    TestHelper.assert_eq(_shown_clip(soldier), MOVE, "walks, also on internal moves")
    TestHelper.assert_true(_walk(movement, false), "arrives")
    TestHelper.assert_eq(_shown_clip(soldier), IDLE, "stands again")

    movement.move_to(CellUtil.cell_to_world(Vector2i(24, 20)))
    TestHelper.assert_eq(_shown_clip(soldier), MOVE, "walks on an order")
    movement.stop()
    TestHelper.assert_true(_walk(movement, false), "stops")
    TestHelper.assert_eq(_shown_clip(soldier), IDLE, "stands after a stop order")

    combat.weapon_fired.emit(combat.get_current_weapon(), null)
    TestHelper.assert_eq(_shown_clip(soldier), FIRE, "shoots")

    (soldier.get_node("HealthComponent") as HealthComponent).kill()
    TestHelper.assert_true(soldier.is_queued_for_deletion(), "gameplay removes it at once")
    TestHelper.assert_eq(_shown_clip(soldier), DIE, "falls")
    soldier.free()
    TestHelper.assert_eq(_corpse_count(), 1, "and leaves a corpse")
    TestHelper.assert_true(_renderer._registry.is_empty(), "but no unit")
    _teardown()
    _finish()


## Turning on the spot to aim is no move. A walker has to step for it, tracks stand still.
func test_only_a_walker_plays_its_move_clip_while_it_turns_to_aim():
    for id: String in ["GDI_WOLVERINE", "NOD_TICK_TANK"]:
        _setup()
        var unit := _spawn_soldier(Vector2i(20, 20), id)
        var movement := unit.get_node("MovementController") as MovementController
        var behind := unit.global_position + unit.global_basis.z * 8.0
        var turning := MOVE if id == "GDI_WOLVERINE" else IDLE
        var ticks := 0
        while not movement.face_toward(behind, 1.0 / 60.0) and ticks < 600:
            TestHelper.assert_eq(_shown_clip(unit), turning, "%s turns" % id)
            movement.tick(1.0 / 60.0)
            ticks += 1
        TestHelper.assert_true(ticks > 10, "%s: fixture, a long turn" % id)
        TestHelper.assert_eq(_shown_clip(unit), IDLE, "%s aims" % id)
        var combat := unit.get_node("CombatComponent") as CombatComponent
        combat.weapon_fired.emit(combat.get_current_weapon(), null)
        TestHelper.assert_eq(_shown_clip(unit), FIRE, "%s: the first shot shows" % id)
        _teardown()
    _finish()


## The legs as drawn at `now`, without the rotor on the mast.
func _legs(unit: Node3D, now: float) -> PackedVector3Array:
    var entry: Dictionary = _renderer._registry[unit]
    return _posed(entry["mesh"], _slot(unit), now).slice(0, -24)


## Turns a walker towards `yaw` for at most `ticks` logic ticks, or lets it stand when `yaw`
## is NAN, and returns the largest way of a point of its legs in a quarter of a tick.
func _turn_and_watch(unit: Node3D, yaw: float, ticks: int) -> float:
    var movement := unit.get_node("MovementController") as MovementController
    var jump := 0.0
    var before := _legs(unit, _renderer._ticks)
    for i in ticks:
        for k in 2:
            if not is_nan(yaw):
                movement.face_toward(
                    unit.global_position + Vector3(-sin(yaw), 0.0, -cos(yaw)) * 8.0, 1.0 / 60.0
                )
            movement.tick(1.0 / 60.0)
        for quarter in 4:
            var legs := _legs(unit, _renderer._ticks + (quarter + 1) / 4.0)
            jump = maxf(jump, _max_distance(before, legs))
            before = legs
        _advance(1)
    return jump


func test_walker_that_turns_again_goes_on_with_its_step():
    _setup()
    var unit := _spawn_soldier(Vector2i(20, 20), "GDI_WOLVERINE")
    (unit.get_node("MovementController") as MovementController).tick(1.0 / 60.0)
    var clip_set: UnitClipSet = _renderer._registry[unit]["clips"]
    var yaw := unit.global_rotation.y
    # In the middle of a long turn, past the blend.
    _turn_and_watch(unit, yaw + PI * 0.99, 6)
    var walking := _turn_and_watch(unit, yaw + PI * 0.99, TICKS["move"] / 2)
    TestHelper.assert_true(walking > 0.01, "fixture: the legs move")
    _turn_and_watch(unit, yaw + PI * 0.99, 30)
    yaw = unit.global_rotation.y
    # Turns of different lengths, so that the walk stops at different points of the step.
    for rest: int in [4, 5, 20]:
        for angle: float in [90.0, 60.0, 120.0, 45.0, 75.0]:
            var stopped_at := clip_set._phase_at(_slot(unit), _renderer._ticks)
            yaw = wrapf(yaw + deg_to_rad(angle), -PI, PI)
            var jump := 0.0
            var ticks := 0
            while ticks == 0 or _shown_clip(unit) == MOVE:
                jump = maxf(jump, _turn_and_watch(unit, yaw, 1))
                ticks += 1
                if _shown_clip(unit) == MOVE:
                    var phase := clip_set._phase_at(_slot(unit), _renderer._ticks)
                    var expected := fposmod(stopped_at + float(ticks) / TICKS["move"], 1.0)
                    TestHelper.assert_true(
                        absf(phase - expected) < 0.001,
                        "tick %d: %.3f of a step, not %.3f" % [ticks, phase, expected]
                    )
            TestHelper.assert_true(ticks > 5, "fixture: a turn of %d ticks" % ticks)
            jump = maxf(jump, _turn_and_watch(unit, yaw, rest))
            TestHelper.assert_true(
                jump < walking * 2.0,
                "%.0f degrees: the legs jump by %.3f, they walk by %.3f" % [angle, jump, walking]
            )
    _teardown()
    _finish()


func test_model_that_loads_during_a_move_starts_walking():
    _setup()
    var soldier := _spawn_soldier(Vector2i(20, 20))
    var art := soldier.get_node("ArtComponent") as ArtComponent
    var movement := soldier.get_node("MovementController") as MovementController
    movement.motion_changed.disconnect(art._on_motion_changed)
    (soldier.get_node("CombatComponent") as CombatComponent).weapon_fired.disconnect(
        art._on_weapon_fired
    )
    (soldier.get_node("HealthComponent") as HealthComponent).health_zero.disconnect(
        art._on_health_zero
    )
    art._unregister_with_renderer()
    movement.move_to_point(soldier.global_position + Vector3(1.5, 0.0, 0.0))
    art._register_with_renderer(art.get_model_root())
    TestHelper.assert_eq(_shown_clip(soldier), MOVE, "picks up the current state")
    _teardown()
    _finish()


## A transport takes its passenger out of the tree and puts it back later.
func test_unit_is_drawn_again_after_leaving_a_transport():
    _setup()
    var soldier := _spawn_soldier(Vector2i(20, 20))
    _container.remove_child(soldier)
    TestHelper.assert_eq(_renderer._active_count, 0, "no instance while aboard")
    _container.add_child(soldier)
    TestHelper.assert_true(_renderer._registry.has(soldier), "registered again")
    TestHelper.assert_eq(_shown_clip(soldier), IDLE, "stands")
    var movement := soldier.get_node("MovementController") as MovementController
    movement.move_to_point(soldier.global_position + Vector3(1.5, 0.0, 0.0))
    TestHelper.assert_eq(_shown_clip(soldier), MOVE, "walks")
    (soldier.get_node("HealthComponent") as HealthComponent).kill()
    soldier.free()
    TestHelper.assert_eq(_corpse_count(), 1, "and dies like any other")
    _teardown()
    _finish()


## It boards out of sight, which leaves a ghost, and is destroyed after unloading.
func test_second_ghost_of_a_unit_replaces_the_first():
    _setup()
    var sighting := _enemy_in_sight()
    var enemy: Node3D = sighting[0]
    var model := enemy.get_child(0) as Node3D
    _hide_cell(sighting[1])
    _renderer.unregister(enemy)
    TestHelper.assert_eq(_renderer._tombstones.size(), 1, "ghost of the boarded unit")
    _renderer.register(enemy, SCENE_PATH, model, Transform3D.IDENTITY, false, [], 2.0, _clips())
    _renderer._physics_process(0.0)
    TestHelper.assert_true(_renderer._registry[enemy]["fogged"], "back, still in fog")
    _kill(enemy)
    TestHelper.assert_eq(_renderer._tombstones.size(), 1, "one ghost per unit")
    TestHelper.assert_eq(_renderer._active_count, 1, "the first one's slot is free")
    _renderer.sweep_ghosts()
    TestHelper.assert_true(_renderer._buckets.is_empty(), "nothing left behind")
    _teardown()
    _finish()


## Probe the intake axis in the real Dropship's pose shader. Two points a metre
## apart on an engine must stay that far apart, including halfway through a turn.
func _intake_probe(mesh: ArrayMesh) -> Array:
    var arrays: Array = mesh.surface_get_arrays(0)
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var joints: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
    var engines: Array[int] = []
    for i: int in vertices.size():
        if absf(vertices[i].x) > 1.3 and joints[4 * i] not in engines:
            engines.append(joints[4 * i])
    TestHelper.assert_eq(engines.size(), 4, "four outboard engines")
    var points: PackedVector3Array = PackedVector3Array()
    var bones: PackedInt32Array = PackedInt32Array()
    var weights: PackedFloat32Array = PackedFloat32Array()
    for engine: int in engines:
        for point: Vector3 in [Vector3.ZERO, Vector3.FORWARD]:
            points.append(point)
            bones.append_array([engine, 0, 0, 0])
            weights.append_array([1.0, 0.0, 0.0, 0.0])
    arrays[Mesh.ARRAY_VERTEX] = points
    arrays[Mesh.ARRAY_BONES] = bones
    arrays[Mesh.ARRAY_WEIGHTS] = weights
    return arrays


func test_dropship_engines_pivot_through_climb_and_descent() -> void:
    _setup()
    var path: String = "res://games/ts/assets/models/aircraft/gdi/gdi_dropship.glb"
    var cached: bool = BatchLoader.is_loaded(path)
    if not cached:
        BatchLoader._cache[path] = load(path)
    # A ridge between flat launch and landing pads. Terrain following in
    # cruise must never send the engines back to their landing position.
    for x: int in range(41, 47):
        for z: int in range(48, 53):
            TerrainSystem._set_vertex_no_cascade(x, z, 3)
    TerrainSystem.invalidate_height_snapshot()
    var start: Vector3 = CellUtil.cell_to_world(Vector2i(30, 50))
    # Fractional heights exercise the return to a loop after a float32
    # position reaches the requested altitude to within rounding error.
    var ship: Node3D = EntityFactory.spawn(
        "GDI_DROPSHIP",
        {
            "world_pos": start,
            "player_id": 0,
            "parent": _container,
            "overrides": {"flight_level": 4.7}
        }
    )
    var art: ArtComponent = ship.get_node("ArtComponent") as ArtComponent
    art._register_with_renderer(art.get_model_root())
    var mover: MovementController = ship.get_node("MovementController") as MovementController
    var mesh: ArrayMesh = _renderer._registry[ship]["mesh"]
    var shader: PoseShaderRunner = PoseShaderRunner.new(
        mesh.surface_get_material(0) as ShaderMaterial
    )
    var probe: Array = _intake_probe(mesh)
    mover.rest_height = 0.1
    var altitude: float = mover._flight_height - mover.rest_height
    var cruise_loop: bool = false
    var shortest: float = 1.0
    var worst: float = 0.0
    var samples: Array[int] = [0, 0, 0, 0]
    var highest: float = 0.0
    var reversed: bool = false
    mover.move_to(CellUtil.cell_to_world(Vector2i(60, 50)))
    for i: int in 700:
        mover.tick(1.0 / 30.0)
        _advance(1)
        var height: float = (ship.global_position.y - start.y - mover.rest_height) / altitude
        highest = maxf(highest, height)
        var stage: int = -1
        if absf(height - 0.5) < 0.03:
            stage = 0 if mover.is_in_motion() else 2
        elif height >= 0.999 and mover.is_in_motion():
            stage = 1
            cruise_loop = cruise_loop or _shown_clip(ship) == MOVE
        elif mover.is_settled():
            stage = 3
        var points: PackedVector3Array = shader.vertices(probe, _slot(ship), _renderer._ticks)
        for k: int in range(0, points.size(), 2):
            var axis: Vector3 = points[k + 1] - points[k]
            shortest = minf(shortest, axis.length())
            if stage >= 0:
                var target: float = [41.0, -8.6, 41.0, 90.0][stage]
                var angle: float = rad_to_deg(atan2(axis.y, -axis.z))
                worst = maxf(worst, absf(angle - target))
                samples[stage] += 1
        if stage == 2 and not reversed:
            # Abort a landing halfway down, then climb again from the same pose.
            mover.move_to(CellUtil.cell_to_world(Vector2i(70, 50)))
            reversed = true
        if stage == 3:
            break
    TestHelper.assert_true(cruise_loop, "move loop resumed at cruise")
    var held: float = _shown_row(ship)
    _advance(10)
    TestHelper.assert_true(_shown_row(ship) != held, "idle loop resumed after touchdown")
    TestHelper.assert_true(highest > 1.1, "rose to clear the ridge")
    TestHelper.assert_true(reversed and ship.global_position.x > start.x + 75.0, "diverted")
    TestHelper.assert_true(samples.min() > 0, "climb, cruise, descent and touchdown %s" % [samples])
    TestHelper.assert_true(shortest > 0.99, "rigid engine length, minimum %.3f" % shortest)
    TestHelper.assert_true(worst < 7.0, "pitch relative to flight phase, error %.2f°" % worst)
    _check_raised_pad_landing(ship, mover, shader, probe)
    _teardown()
    if not cached:
        BatchLoader._cache.erase(path)


## The eastern edge of this raised pad leaves less clearance than a full climb.
## Follow the engines all the way in, especially the first tick of descent.
func _check_raised_pad_landing(
    ship: Node3D, mover: MovementController, shader: PoseShaderRunner, probe: Array
) -> void:
    for x: int in range(47, 52):
        for z: int in range(48, 53):
            TerrainSystem._set_vertex_no_cascade(x, z, 4)
    TerrainSystem.invalidate_height_snapshot()
    var pad: Vector2i = Vector2i(50, 50)
    var low: float = 4.0 * TerrainSystem.HEIGHT_STEP + mover.rest_height
    var arrival: float = 0.0
    var angles: Array[float] = []
    var largest_step: float = 0.0
    var halfway: bool = false
    mover.move_to(CellUtil.cell_to_world(pad))
    for i: int in 480:
        mover.tick(1.0 / 30.0)
        _advance(1)
        if mover.is_in_motion():
            continue
        if angles.is_empty():
            arrival = ship.global_position.y - low
        var points: PackedVector3Array = shader.vertices(probe, _slot(ship), _renderer._ticks)
        for k: int in range(0, points.size(), 2):
            var axis: Vector3 = points[k + 1] - points[k]
            var angle: float = rad_to_deg(atan2(axis.y, -axis.z))
            var engine: int = k >> 1
            if angles.size() <= engine:
                angles.append(angle)
            else:
                largest_step = maxf(largest_step, absf(angle - angles[engine]))
                angles[engine] = angle
            if absf(ship.global_position.y - low - arrival * 0.5) <= 0.051:
                halfway = true
                TestHelper.assert_true(
                    absf(angle - 41.0) < 6.0, "halfway to raised pad: %.1f°" % angle
                )
        if mover.is_settled():
            break
    TestHelper.assert_true(
        mover.is_settled() and CellUtil.world_to_cell(ship.global_position) == pad,
        "landed on first high cell"
    )
    TestHelper.assert_true(
        halfway and arrival > 2.0 and arrival < 3.5, "short descent %.2f" % arrival
    )
    TestHelper.assert_true(largest_step < 8.0, "largest landing step %.2f°" % largest_step)


func test_flyer_leaves_no_corpse_in_the_air():
    _setup()
    var soldier := _spawn_soldier(Vector2i(20, 20))
    var movement := soldier.get_node("MovementController") as MovementController
    movement._is_jumpjet = true
    movement._vertical_state = MovementController.VerticalState.AIR
    TestHelper.assert_true(movement.is_flying_mover(), "in the air")
    (soldier.get_node("HealthComponent") as HealthComponent).kill()
    soldier.free()
    TestHelper.assert_eq(_renderer._active_count, 0, "no corpse")
    _teardown()
    _finish()


func test_invalid_body_clips_are_reported():
    var art := ArtData.new()
    art.id = "bad"
    art.animations = _clips(["fire", "move"])
    art.animations[0].model_path = "res://fire.glb"
    art.animations[1].speed_scale = 0.0
    TestHelper.assert_eq(art.validate().size(), 2, "model path and zero speed")
    _finish()


func _finish() -> void:
    pass
