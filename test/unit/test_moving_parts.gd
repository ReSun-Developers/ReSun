extends Node

# Track belts against the ground, on a small tracked vehicle made here. What counts is the
# picture: which point of the belt's texture lies on a piece of ground. The way in the
# texture comes from the outline of the fixture and the UV from the translated shader, so
# neither repeats a formula of MovingParts. The headless renderer drops MultiMesh contents;
# the bucket's "part_states" copy is what gets written to them.

const SCENE_PATH := "res://__test_moving_parts__.tscn"
const SHADER_PATH := "res://shaders/entities/MovingParts.gdshaderinc"
## Metres between two lugs, and what the names of the fixture's parts say.
const REPEAT: float = 0.12
const BELT_NAME := "belt__120"
## Belt from the side as (z, y), in the direction in which it runs while the vehicle drives
## ahead: back on the ground, up at the rear, ahead on top.
const OUTLINE: Array[Vector2] = [
    Vector2(-0.7, 0.0),
    Vector2(0.7, 0.0),
    Vector2(1.0, 0.25),
    Vector2(0.8, 0.5),
    Vector2(-0.8, 0.5),
    Vector2(-1.0, 0.25),
    Vector2(-0.7, 0.0),
]
const INNER: float = 0.4
const OUTER: float = 0.6
const MIDDLE: float = 0.5
## Way in the texture per metre of belt. The strip lies across the texture.
const DENSITY: float = 0.11
const NO_CLIPS: Array[AnimClipData] = []

var _renderer: UnitMeshRenderer
var _container: Node3D
var _material: StandardMaterial3D
var _shader: RefCounted
var _fog_was := false
var _shroud_was := true


func _setup() -> void:
    var root := (Engine.get_main_loop() as SceneTree).root
    _renderer = root.get_node("UnitMeshRenderer") as UnitMeshRenderer
    _renderer.clear_all()
    _container = Node3D.new()
    root.add_child(_container)
    TerrainSystem.init_grid(50, 50)
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    var rules := GlobalRules.get_current()
    _fog_was = rules.fog_of_war
    _shroud_was = rules.shroud_enabled
    rules.fog_of_war = false
    rules.shroud_enabled = false
    _material = StandardMaterial3D.new()
    var script := GDScript.new()
    script.source_code = PoseShaderRunner.translate(FileAccess.get_file_as_string(SHADER_PATH))
    script.reload()
    _shader = script.new() as RefCounted
    _use(_vehicle_scene())


func _teardown() -> void:
    _renderer.clear_all()
    _container.free()
    _forget_model()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _fog_was
    rules.shroud_enabled = _shroud_was
    PlayerManager._players.clear()
    PlayerManager._init_defaults()


func _use(scene: PackedScene) -> void:
    _forget_model()
    scene.take_over_path(SCENE_PATH)
    BatchLoader._cache[SCENE_PATH] = scene


func _forget_model() -> void:
    BatchLoader._cache.erase(SCENE_PATH)
    for key: String in ModelBaker._bake_cache.keys():
        if key.begins_with(SCENE_PATH):
            ModelBaker._bake_cache.erase(key)


# --- Fixture model -----------------------------------------------------------


## The belts are objects called `belt`, below a node that is turned and moved.
func _vehicle_scene(belt: String = BELT_NAME, clip: String = "") -> PackedScene:
    var root := Node3D.new()
    var hull := _mesh_node("Hull", _box(), root, root)
    hull.position.y = 0.5
    var tracks := Node3D.new()
    tracks.name = "Tracks"
    tracks.transform = Transform3D(Basis(Vector3.UP, PI), Vector3(0.1, 0.2, 0.3))
    root.add_child(tracks)
    tracks.owner = root
    for side: float in [-1.0, 1.0]:
        # What the importer makes of Blender's "belt__120.001".
        var node_name := belt if side < 0.0 else belt + "_001"
        var node := _mesh_node(node_name, _belt_mesh(side), tracks, root)
        node.transform = tracks.transform.affine_inverse()
    if not clip.is_empty():
        _add_clip(clip, root)
    return _pack(root)


## One mesh for the whole vehicle, where each belt is a bone called `belt`.
func _skinned_scene(belt: String, clip: String = "") -> PackedScene:
    var root := Node3D.new()
    var skeleton := Skeleton3D.new()
    skeleton.name = "Rig"
    root.add_child(skeleton)
    skeleton.owner = root
    var skin := Skin.new()
    for bone_name: String in ["body", belt, belt + ".001"]:
        var bone := skeleton.add_bone(bone_name)
        skeleton.set_bone_rest(bone, Transform3D(Basis(), Vector3(0.0, 0.1 * bone, 0.0)))
        skin.add_named_bind(bone_name, skeleton.get_bone_global_rest(bone).affine_inverse())
    skeleton.reset_bone_poses()
    var merged: Array = []
    var meshes: Array[Mesh] = [_box(), _belt_mesh(-1.0), _belt_mesh(1.0)]
    for bone in meshes.size():
        var arrays := meshes[bone].surface_get_arrays(0)
        var count: int = arrays[Mesh.ARRAY_VERTEX].size()
        var bones := PackedInt32Array()
        var weights := PackedFloat32Array()
        for i in count:
            bones.append_array([bone, 0, 0, 0])
            weights.append_array([1.0, 0.0, 0.0, 0.0])
        arrays[Mesh.ARRAY_BONES] = bones
        arrays[Mesh.ARRAY_WEIGHTS] = weights
        arrays[Mesh.ARRAY_TANGENT] = null
        if merged.is_empty():
            merged = arrays
            continue
        var first: int = merged[Mesh.ARRAY_VERTEX].size()
        var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
        for i in indices.size():
            indices[i] += first
        arrays[Mesh.ARRAY_INDEX] = indices
        for channel in arrays.size():
            if arrays[channel] != null:
                merged[channel].append_array(arrays[channel])
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, merged)
    mesh.surface_set_material(0, _material)
    var node := _mesh_node("Vehicle", mesh, skeleton, root)
    node.skin = skin
    node.skeleton = NodePath("..")
    if not clip.is_empty():
        _add_clip(clip, root)
    return _pack(root)


func _add_clip(clip: String, root: Node3D) -> void:
    var animation := Animation.new()
    animation.length = 1.0
    var track := animation.add_track(Animation.TYPE_POSITION_3D)
    animation.track_set_path(track, "Rig:body" if root.has_node("Rig") else "Hull")
    animation.position_track_insert_key(track, 0.0, Vector3.ZERO)
    animation.position_track_insert_key(track, 0.5, Vector3(0.0, 0.05, 0.0))
    animation.position_track_insert_key(track, 1.0, Vector3.ZERO)
    var library := AnimationLibrary.new()
    library.add_animation(clip, animation)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root


func _pack(root: Node3D) -> PackedScene:
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _mesh_node(node_name: String, mesh: Mesh, parent: Node, root: Node) -> MeshInstance3D:
    var node := MeshInstance3D.new()
    node.name = node_name
    node.mesh = mesh
    parent.add_child(node)
    node.owner = root
    return node


func _box() -> BoxMesh:
    var box := BoxMesh.new()
    box.material = _material
    return box


## A closed belt: tread, both flanks and the inside. Its strip in the texture starts at the
## front of the ground run.
func _belt_mesh(side: float) -> ArrayMesh:
    var tool := SurfaceTool.new()
    tool.begin(Mesh.PRIMITIVE_TRIANGLES)
    var way := 0.0
    for i in OUTLINE.size() - 1:
        var length := OUTLINE[i].distance_to(OUTLINE[i + 1])
        var a := _rail(OUTLINE[i], side)
        var b := _rail(OUTLINE[i + 1], side)
        var out := Vector3(0.0, 0.25, 0.0) - (a[0] + b[0]) / 2.0
        out = -Vector3(0.0, out.y, out.z)
        # Outer edge, inner edge, and the same two on the inside of the belt.
        for k in 4:
            var facing: Vector3 = [out, Vector3(-side, 0, 0), -out, Vector3(side, 0, 0)][k]
            var next := (k + 1) % 4
            _quad(tool, [a[k], b[k], b[next], a[next]], [way, way + length], k, facing)
        way += length
    tool.index()
    var mesh := tool.commit()
    mesh.surface_set_material(0, _material)
    return mesh


func _rail(point: Vector2, side: float) -> PackedVector3Array:
    var inside := (point - Vector2(0.0, 0.25)) * 0.9 + Vector2(0.0, 0.25)
    return PackedVector3Array(
        [
            Vector3(OUTER * side, point.y, point.x),
            Vector3(INNER * side, point.y, point.x),
            Vector3(INNER * side, inside.y, inside.x),
            Vector3(OUTER * side, inside.y, inside.x),
        ]
    )


func _quad(tool: SurfaceTool, corners: Array, ways: Array, row: int, facing: Vector3) -> void:
    var order: Array[int] = [0, 1, 2, 0, 2, 3]
    var normal: Vector3 = (corners[2] - corners[0]).cross(corners[1] - corners[0])
    if normal.dot(facing) < 0.0:
        order.reverse()
    for i in order:
        var way: float = ways[0] if i in [0, 3] else ways[1]
        var across := 0.02 * (row + int(i >= 2))
        tool.set_uv(Vector2(0.3 + across, 0.1 + way * DENSITY))
        tool.set_normal(facing.normalized())
        tool.add_vertex(corners[i])


# --- What is on display ------------------------------------------------------


func _make_unit(
    at: Transform3D, player_id: int = 0, clips: Array[AnimClipData] = NO_CLIPS
) -> Node3D:
    var entity := Node3D.new()
    var model := Node3D.new()
    entity.add_child(model)
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.player_id = player_id
    entity.add_child(stats)
    _container.add_child(entity)
    entity.global_transform = at
    var registered := _renderer.register(
        entity, SCENE_PATH, model, Transform3D.IDENTITY, false, [], player_id + 1.0, clips
    )
    TestHelper.assert_true(registered, "unit registers")
    return entity


func _bucket(entity: Node3D) -> Dictionary:
    var entry: Dictionary = _renderer._registry[entity]
    return _renderer._buckets[entry["region"]][entry["model_path"]]


## The instance colour of a unit's body.
func _state(entity: Node3D) -> Color:
    var slot: int = _renderer._registry[entity]["slot"]
    TestHelper.assert_true(slot < int(_bucket(entity)["active_count"]), "slot is active")
    return _bucket(entity)["part_states"][slot]


func _mesh() -> ArrayMesh:
    return ModelBaker._bake_cache.values().back()["mesh"]


## The UVs that the shader draws the baked mesh with.
func _drawn_uvs(arrays: Array, state: Color) -> PackedVector2Array:
    var parts: PackedFloat32Array = arrays[Mesh.ARRAY_CUSTOM0]
    var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV].duplicate()
    for i in uvs.size():
        uvs[i] = _shader.call(
            "moving_part_uv",
            uvs[i],
            Vector4(parts[i * 4], parts[i * 4 + 1], parts[i * 4 + 2], parts[i * 4 + 3]),
            Vector4(state.r, state.g, state.b, state.a)
        )
    return uvs


## Which point of the belt, in metres round it, is on display on the ground run of one side
## at `z` in the vehicle's own axes.
func _belt_at(arrays: Array, state: Color, side: float, z: float) -> float:
    var uvs := _drawn_uvs(arrays, state)
    var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var front := NAN
    var rear := NAN
    for i in vertices.size():
        if normals[i].y > -0.9 or vertices[i].y > 0.01 or vertices[i].x * side < 0.0:
            continue
        if is_equal_approx(vertices[i].z, -0.7):
            front = (uvs[i].y - 0.1) / DENSITY
        elif is_equal_approx(vertices[i].z, 0.7):
            rear = (uvs[i].y - 0.1) / DENSITY
    return lerpf(front, rear, (z + 0.7) / 1.4)


## Distance between two places in the texture, which repeats.
func _apart(a: float, b: float) -> float:
    return absf(wrapf(a - b, -REPEAT / 2.0, REPEAT / 2.0))


## Moves a unit and returns how far the lugs of its belts slid over the ground below their
## middle at most, in metres.
func _slip(entity: Node3D, to: Transform3D, arrays: Array) -> float:
    var before := _state(entity)
    var from := entity.global_transform
    entity.global_transform = to
    _renderer._physics_process(1.0 / 60.0)
    var worst := 0.0
    for side: float in [-1.0, 1.0]:
        var ground := from * Vector3(MIDDLE * side, 0.0, 0.1)
        var z := (to.affine_inverse() * ground).z
        var was := _belt_at(arrays, before, side, 0.1)
        worst = maxf(worst, _apart(_belt_at(arrays, _state(entity), side, z), was))
    return worst


func _at(x: float, z: float, yaw: float = 0.0) -> Transform3D:
    return Transform3D(Basis(Vector3.UP, yaw), Vector3(x, 0.0, z))


# --- Belts and ground --------------------------------------------------------


func test_lugs_stay_on_their_place_on_the_ground():
    _setup()
    var unit := _make_unit(_at(5.0, 20.0))
    var arrays := _mesh().surface_get_arrays(0)
    var start := _state(unit)
    var worst := 0.0
    var changes := 0
    var place := unit.global_transform
    # Speeds up, slows down on bad ground, drives a curve uphill.
    for tick in 240:
        var speed := 0.07 * minf(tick / 40.0, 1.0) * (0.4 if tick in range(90, 140) else 1.0)
        var yaw := 0.015 if tick > 150 else 0.0
        var pitch := 0.01 if tick in range(100, 120) else 0.0
        var last := _state(unit)
        place = place * Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch))
        place = place.translated_local(Vector3(0.0, 0.0, -speed))
        worst = maxf(worst, _slip(unit, place, arrays))
        changes += int(_state(unit) != last)
    TestHelper.assert_true(changes > 200, "the belts run (%d)" % changes)
    TestHelper.assert_true(_state(unit) != start, "and are somewhere else in the end")
    TestHelper.assert_true(worst < 0.002, "no lug slides over the ground (%f m)" % worst)
    _teardown()


## The way over many ticks, against the way that was driven: 5.51 m are 45.9166 repeats.
func test_way_of_the_belt_is_the_way_of_the_unit():
    _setup()
    var unit := _make_unit(_at(5.0, 20.0))
    for tick in 580:
        unit.position.z -= 0.0095
        _renderer._physics_process(0.0)
    var state := _state(unit)
    TestHelper.assert_true(absf(state.r - 0.91667) < 0.002, "left belt (%f)" % state.r)
    TestHelper.assert_true(absf(state.g - 0.91667) < 0.002, "right belt (%f)" % state.g)
    for tick in 580:
        unit.position.z += 0.0095
        _renderer._physics_process(0.0)
    state = _state(unit)
    TestHelper.assert_true(
        absf(wrapf(state.r, -0.5, 0.5)) < 0.002, "backward all the way (%f)" % state.r
    )
    _teardown()


func test_turn_on_the_spot_runs_the_belts_against_each_other():
    _setup()
    var unit := _make_unit(_at(20.0, 20.0, 0.4))
    var arrays := _mesh().surface_get_arrays(0)
    var worst := 0.0
    # 30 degrees to the left: the right belt goes ahead by 0.5 * PI / 6 metres.
    for tick in 60:
        var place := _at(20.0, 20.0, 0.4 + PI / 6.0 * (tick + 1) / 60.0)
        worst = maxf(worst, _slip(unit, place, arrays))
    TestHelper.assert_true(worst < 0.002, "no lug slides below the middle (%f m)" % worst)
    var state := _state(unit)
    TestHelper.assert_true(_apart(state.g * REPEAT, 0.261799) < 0.003, "right belt ahead")
    TestHelper.assert_true(_apart(state.r * REPEAT, -0.261799) < 0.003, "left belt back")
    _teardown()


func test_belts_stand_when_the_unit_does():
    _setup()
    var unit := _make_unit(_at(20.0, 20.0))
    unit.position.z -= 0.05
    _renderer._physics_process(0.0)
    var state := _state(unit)
    TestHelper.assert_true(state != MovingParts.AT_REST, "ran before")
    for tick in 5:
        _renderer._physics_process(0.0)
    TestHelper.assert_eq(_state(unit), state, "stands")
    unit.position.x += 0.05
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_state(unit), state, "pushed aside")
    unit.position.y += 0.05
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_state(unit), state, "lifted")
    unit.set_meta(CarryallComponent.CARRIED_META, true)
    unit.position.z -= 0.05
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_state(unit), state, "carried")
    unit.remove_meta(CarryallComponent.CARRIED_META)
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_state(unit), state, "set down")
    unit.position.z -= 0.05
    _renderer._physics_process(0.0)
    TestHelper.assert_true(_state(unit) != state, "and drives on")
    _teardown()


## The whole belt runs as one: after a quarter of a repeat, every point of tread, flanks and
## inside shows what was a quarter of a repeat behind it.
func test_every_face_of_the_belt_runs_the_same_way():
    _setup()
    for scene: PackedScene in [_vehicle_scene(), _skinned_scene(BELT_NAME)]:
        _use(scene)
        var bake := ModelBaker.bake_model(SCENE_PATH, false)
        var arrays := (bake["mesh"] as ArrayMesh).surface_get_arrays(0)
        var rest: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
        var moved := _drawn_uvs(arrays, Color(0.25, 0.25, 1.0, 1.0))
        var belt_vertices := 0
        var worst := 0.0
        for i in rest.size():
            var way := moved[i] - rest[i]
            if _is_hull(arrays, i):
                worst = maxf(worst, way.length())
                continue
            belt_vertices += 1
            worst = maxf(worst, way.distance_to(Vector2(0.0, -0.25 * REPEAT * DENSITY)))
        TestHelper.assert_true(belt_vertices >= 96, "belts found (%d)" % belt_vertices)
        TestHelper.assert_true(worst < 0.0002, "same way everywhere (%f)" % worst)
        TestHelper.assert_eq((bake["mesh"] as ArrayMesh).get_surface_count(), 1, "one draw call")
    _teardown()


## The hull is a box with corners at half a metre.
func _is_hull(arrays: Array, i: int) -> bool:
    return is_equal_approx(absf(arrays[Mesh.ARRAY_VERTEX][i].x), 0.5)


# --- Marks -------------------------------------------------------------------


func test_marks_in_the_names():
    _setup()
    for scene: PackedScene in [
        _vehicle_scene(), _skinned_scene(BELT_NAME), _vehicle_scene("belt__120_2")
    ]:
        _use(scene)
        var parts := MovingParts.of(ModelBaker.bake_model(SCENE_PATH, false)["mesh"])
        TestHelper.assert_true(parts != null, "belts found")
        TestHelper.assert_true(
            parts != null and is_equal_approx(parts.belt_repeat, REPEAT), "with their repeat"
        )
    var warnings := TestHelper.WarningLog.new("MovingParts")
    OS.add_logger(warnings)
    for belt: String in ["belt", "belts__120", "left_belt__120", "Hull__120", "belt__", "belt__x"]:
        _use(_vehicle_scene(belt))
        var mesh: ArrayMesh = ModelBaker.bake_model(SCENE_PATH, false)["mesh"]
        TestHelper.assert_eq(MovingParts.of(mesh), null, "%s is no belt" % belt)
    OS.remove_logger(warnings)
    TestHelper.assert_eq(warnings.texts.size(), 4, "a belt without a length is reported")
    _teardown()


## An object that hangs from a bone needs no mark of its own when the bone has one. The
## importer puts it below a BoneAttachment3D.
func test_belt_that_hangs_from_a_marked_bone():
    _setup()
    for bone_name: String in ["pod", BELT_NAME + ".001"]:
        var root := Node3D.new()
        var skeleton := Skeleton3D.new()
        skeleton.name = "Rig"
        root.add_child(skeleton)
        skeleton.owner = root
        skeleton.add_bone(bone_name)
        var attachment := BoneAttachment3D.new()
        attachment.name = "Attachment"
        skeleton.add_child(attachment)
        attachment.owner = root
        attachment.bone_name = bone_name
        _mesh_node("TrackRight", _belt_mesh(1.0), attachment, root)
        _use(_pack(root))
        var parts := MovingParts.of(ModelBaker.bake_model(SCENE_PATH, false)["mesh"])
        TestHelper.assert_eq(parts != null, bone_name != "pod", "belt on bone %s" % bone_name)
        if parts != null:
            TestHelper.assert_true(is_equal_approx(parts.belt_repeat, REPEAT), "with its repeat")
    _teardown()


## The engine multiplies the vertex colour with the instance colour, so a painted belt would
## run slower than the ground.
func test_vertex_colours_do_not_slow_a_belt():
    _setup()
    var root := Node3D.new()
    var arrays := _belt_mesh(1.0).surface_get_arrays(0)
    var colors := PackedColorArray()
    colors.resize(arrays[Mesh.ARRAY_VERTEX].size())
    colors.fill(Color(0.5, 0.5, 0.5))
    arrays[Mesh.ARRAY_COLOR] = colors
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    _mesh_node(BELT_NAME, mesh, root, root)
    _use(_pack(root))
    var baked: ArrayMesh = ModelBaker.bake_model(SCENE_PATH, false)["mesh"]
    TestHelper.assert_true(MovingParts.of(baked) != null, "belt found")
    TestHelper.assert_eq(
        baked.surface_get_format(0) & Mesh.ARRAY_FORMAT_COLOR, 0, "no vertex colour left"
    )
    _teardown()


## Named, but nothing to move: the unit drives all the same.
func test_belt_without_a_uv_map_stands():
    _setup()
    var root := Node3D.new()
    var arrays := _belt_mesh(1.0).surface_get_arrays(0)
    arrays[Mesh.ARRAY_TEX_UV] = null
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    _mesh_node(BELT_NAME, mesh, root, root)
    _use(_pack(root))
    var warnings := TestHelper.WarningLog.new("without a UV map")
    OS.add_logger(warnings)
    var unit := _make_unit(_at(20.0, 20.0))
    OS.remove_logger(warnings)
    TestHelper.assert_eq(warnings.texts.size(), 1, "it is reported")
    unit.position.z -= 0.05
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_state(unit), MovingParts.AT_REST, "and stands")
    _teardown()


func test_models_without_belts_are_as_before():
    _setup()
    _use(_vehicle_scene("Belt"))
    var unit := _make_unit(_at(20.0, 20.0))
    var mesh := _mesh()
    TestHelper.assert_eq(mesh.surface_get_material(0), _material, "same material")
    TestHelper.assert_eq(
        mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_CUSTOM0, 0, "no further vertex channel"
    )
    var bucket := _bucket(unit)
    TestHelper.assert_true(not (bucket["multimesh"] as MultiMesh).use_colors, "no colours")
    TestHelper.assert_true(not bucket.has("part_states"), "and no copy of them")
    unit.position.z -= 1.0
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(
        _renderer._registry[unit]["part_state"], MovingParts.AT_REST, "nothing to do per frame"
    )
    _teardown()


func test_belts_work_with_body_clips():
    _setup()
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.IDLE
    for scene: PackedScene in [
        _vehicle_scene(BELT_NAME, "idle"), _skinned_scene(BELT_NAME, "idle")
    ]:
        _renderer.clear_all()
        _use(scene)
        var unit := _make_unit(_at(20.0, 20.0), 0, [clip])
        var material := _mesh().surface_get_material(0) as ShaderMaterial
        TestHelper.assert_eq(material.shader, TeamColor.ANIMATED_SHADER, "plays clips")
        TestHelper.assert_eq(_mesh().get_surface_count(), 1, "in one draw call")
        var arrays := _mesh().surface_get_arrays(0)
        var worst := 0.0
        for tick in 20:
            var place := unit.global_transform.translated_local(Vector3(0.0, 0.0, -0.05))
            worst = maxf(worst, _slip(unit, place, arrays))
        TestHelper.assert_true(_state(unit) != MovingParts.AT_REST, "the belts run")
        TestHelper.assert_true(worst < 0.002, "with the ground (%f m)" % worst)
    _teardown()


# --- Instances ---------------------------------------------------------------


func test_state_stays_with_its_unit():
    _setup()
    var units: Array[Node3D] = []
    for i in 3:
        units.append(_make_unit(_at(4.0 + 6.0 * i, 20.0)))
        units[i].position.z -= 0.02 * (i + 1)
    _renderer._physics_process(0.0)
    var state := _state(units[2])
    TestHelper.assert_true(state != _state(units[0]), "each has its own")
    _renderer.unregister(units[0])
    TestHelper.assert_eq(_renderer._registry[units[2]]["slot"], 0, "moved to the free slot")
    TestHelper.assert_eq(_state(units[2]), state, "with its belts")
    _renderer.set_exit_clip(units[2], Vector3(0, 1, 0), Vector3(5, 5, 0))
    TestHelper.assert_eq(_state(units[2]), state, "cut off by a factory")
    TestHelper.assert_true((_bucket(units[2])["multimesh"] as MultiMesh).use_colors, "has colours")
    units[2].position.z -= REPEAT / 2.0
    _renderer._physics_process(0.0)
    TestHelper.assert_true(
        absf(absf(_state(units[2]).r - state.r) - 0.5) < 0.001, "and its belts run"
    )
    TestHelper.assert_true(_renderer.clear_exit_clip(units[2]), "whole again")
    state = _state(units[2])
    # Sixteen whole metres to the side are no way for the belts.
    units[2].position.x += 32.0
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_renderer._registry[units[2]]["region"], Vector2i(1, 0), "other region")
    TestHelper.assert_eq(_state(units[2]), state, "same belts")
    _teardown()


func test_belts_of_a_fog_ghost_stand():
    _setup()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = true
    rules.shroud_enabled = true
    var cell := Vector2i(40, 40)
    var key := ShroudSystem.register_revealer(0, cell, 5)
    ShroudSystem.resolve_dirty()
    var unit := _make_unit(Transform3D(Basis(), CellUtil.cell_to_world(cell)), 1)
    unit.position.z -= 0.05
    _renderer._physics_process(0.0)
    var state := _state(unit)
    TestHelper.assert_true(state != MovingParts.AT_REST, "runs in sight")
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()
    for tick in 3:
        unit.position.z -= 0.05
        _renderer._physics_process(0.0)
    TestHelper.assert_true(_renderer._registry[unit]["fogged"], "frozen in fog")
    TestHelper.assert_eq(_state(unit), state, "with standing belts")
    _teardown()


## A real vehicle on a real way, which begins with a turn on the spot.
func test_belts_of_a_vehicle_from_the_game():
    _setup()
    var art := ArtData.new()
    art.id = "test_tracks"
    art.model_path = SCENE_PATH
    var tank := (
        EntityFactory
        . spawn(
            "NOD_TICK_TANK",
            {
                "world_pos": CellUtil.cell_to_world(Vector2i(20, 20)),
                "player_id": 0,
                "parent": _container,
                "overrides": {"art_data": art},
            }
        )
    )
    var component := tank.get_node("ArtComponent") as ArtComponent
    component._register_with_renderer(component.get_model_root())
    TestHelper.assert_true(_renderer._registry.has(tank), "tank registered")
    var movement := tank.get_node("MovementController") as MovementController
    movement.move_to(CellUtil.cell_to_world(Vector2i(24, 20)))
    var turned := 0
    var driven := 0
    for tick in 600:
        if movement.is_idle() and tick > 0:
            break
        var before := _state(tank)
        var from := tank.global_position
        movement.tick(1.0 / 60.0)
        _renderer._physics_process(0.0)
        var left := wrapf(_state(tank).r - before.r, -0.5, 0.5)
        var right := wrapf(_state(tank).g - before.g, -0.5, 0.5)
        if tank.global_position.distance_to(from) < 0.0001:
            turned += int(left * right < 0.0 and absf(left + right) < 0.01)
        else:
            driven += int(left != 0.0 and right != 0.0)
    TestHelper.assert_true(turned > 5, "belts against each other in the turn (%d)" % turned)
    TestHelper.assert_true(driven > 30, "and both run on the way (%d)" % driven)
    var state := _state(tank)
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_state(tank), state, "and stand at the end")
    _teardown()
