extends Node

# How full a harvester is can be seen (#742): on its own model over a whole round, in fog, and
# in what the bake makes of the mark. The container in the refinery is in
# test_container_transfer.gd. What counts is how high the load is drawn; the way comes from the
# fixture and the drop from the translated shader. The headless renderer drops MultiMesh
# contents; the bucket's "part_states" copy is what gets written to them.

const SCENE_PATH := "res://__test_harvester_load__.tscn"
const OTHER_PATH := "res://__test_harvester_load_docked__.tscn"
const SHADER_PATH := "res://shaders/entities/MovingParts.gdshaderinc"
const VERTEX_PATH := "res://shaders/entities/TeamColor.gdshaderinc"
const DT: float = 1.0 / 60.0
const CENTER := Vector2i(60, 60)
## What the name of the load says, in metres, and how high its top is when full.
const LOAD_NAME := "load__150"
const WAY: float = 0.15
const FULL_TOP: float = 0.775
const LOAD_WIDTH: float = 0.3
const UNLOADING: int = DockClientComponent.State.UNLOADING

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null

var _entities: Array[Node3D] = []
var _strays: Array[Node] = []
var _shader: RefCounted
var _fog_was := false
var _shroud_was := true


func _setup() -> void:
    UnitMeshRenderer.clear_all()
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()
    # Fields left behind by earlier suites must not attract the harvester.
    _strays = Engine.get_main_loop().get_nodes_in_group("resources")
    for stray in _strays:
        stray.remove_from_group("resources")
    var rules := GlobalRules.get_current()
    _fog_was = rules.fog_of_war
    _shroud_was = rules.shroud_enabled
    rules.fog_of_war = false
    rules.shroud_enabled = false
    _shader = _vertex_shader()
    _use(SCENE_PATH, _scene(LOAD_NAME))


## What the shader of units does to a vertex before any pose, as moved(). Runs the lines of
## its vertex function themselves, so they cannot get lost unnoticed.
func _vertex_shader() -> RefCounted:
    var vertex := FileAccess.get_file_as_string(VERTEX_PATH).get_slice("void vertex()", 1)
    var lines := vertex.get_slice("#ifdef MOVING_PARTS\n", 1).get_slice("#endif", 0)
    TestHelper.assert_true(
        vertex.find("#ifdef MOVING_PARTS") < vertex.find("unit_pose("), "it moves before the pose"
    )
    var script := GDScript.new()
    script.source_code = (
        PoseShaderRunner.translate(FileAccess.get_file_as_string(SHADER_PATH))
        + "\nfunc moved(VERTEX: Vector3, CUSTOM0: Vector4, COLOR: Vector4) -> Vector3:\n"
        + "    var UV := Vector2.ZERO\n"
        + lines.replace(";", "")
        + "\n    return VERTEX\n"
    )
    script.reload()
    return script.new() as RefCounted


func _teardown() -> void:
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    UnitMeshRenderer.clear_all()
    for path: String in [SCENE_PATH, OTHER_PATH]:
        _forget(path)
    for stray in _strays:
        if is_instance_valid(stray):
            stray.add_to_group("resources")
    _strays.clear()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _fog_was
    rules.shroud_enabled = _shroud_was
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _use(path: String, scene: PackedScene) -> void:
    _forget(path)
    scene.take_over_path(path)
    BatchLoader._cache[path] = scene


func _forget(path: String) -> void:
    BatchLoader._cache.erase(path)
    for key: String in ModelBaker._bake_cache.keys():
        if key.begins_with(path):
            ModelBaker._bake_cache.erase(key)


## A hull and a load, which hangs below a node that lies on its side.
func _scene(load_name: String) -> PackedScene:
    var root := Node3D.new()
    var hull := MeshInstance3D.new()
    hull.name = "Hull"
    hull.mesh = BoxMesh.new()
    root.add_child(hull)
    hull.owner = root
    var rig := Node3D.new()
    rig.name = "Rig"
    rig.transform = Transform3D(Basis(Vector3.RIGHT, PI / 2.0), Vector3(0.1, 0.2, 0.3))
    root.add_child(rig)
    rig.owner = root
    var crystals := MeshInstance3D.new()
    crystals.name = load_name
    crystals.mesh = _load_mesh()
    rig.add_child(crystals)
    crystals.owner = root
    crystals.transform = rig.transform.affine_inverse() * _load_place()
    return _pack(root)


## The same as one skinned mesh, in which the load is a bone.
func _skinned_scene(load_name: String) -> PackedScene:
    var root := Node3D.new()
    var skeleton := Skeleton3D.new()
    skeleton.name = "Rig"
    root.add_child(skeleton)
    skeleton.owner = root
    var skin := Skin.new()
    for bone_name: String in ["body", load_name]:
        skeleton.add_bone(bone_name)
        skin.add_named_bind(bone_name, Transform3D.IDENTITY)
    var mesh := ArrayMesh.new()
    for bone in 2:
        var source: Mesh = _load_mesh() if bone else BoxMesh.new()
        var arrays := source.surface_get_arrays(0)
        var place := _load_place() if bone else Transform3D.IDENTITY
        arrays[Mesh.ARRAY_VERTEX] = place * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
        var bones := PackedInt32Array()
        var weights := PackedFloat32Array()
        for i in arrays[Mesh.ARRAY_VERTEX].size():
            bones.append_array([bone, 0, 0, 0])
            weights.append_array([1.0, 0.0, 0.0, 0.0])
        arrays[Mesh.ARRAY_BONES] = bones
        arrays[Mesh.ARRAY_WEIGHTS] = weights
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    var node := MeshInstance3D.new()
    node.name = "Harvester"
    node.mesh = mesh
    node.skin = skin
    skeleton.add_child(node)
    node.owner = root
    node.skeleton = NodePath("..")
    return _pack(root)


func _pack(root: Node3D) -> PackedScene:
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _load_mesh() -> BoxMesh:
    var box := BoxMesh.new()
    box.size = Vector3(LOAD_WIDTH, 0.2, 0.4)
    return box


func _load_place() -> Transform3D:
    return Transform3D(Basis(), Vector3(0.0, FULL_TOP - 0.1, 0.0))


func _spawn(id: String, offset: Vector2i, with_model := false, player_id := 0) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": player_id,
        "parent": Engine.get_main_loop().root,
    }
    if with_model:
        var art := ArtData.new()
        art.id = "test_harvester_load"
        art.model_path = SCENE_PATH
        # This test measures one synthetic box throughout the trip. The real docked
        # chassis loads asynchronously and has no load. Container transfer has its own suite.
        info["overrides"] = {"art_data": art, "unloading_class": ""}
    var entity := EntityFactory.spawn(id, info) as Node3D
    _entities.append(entity)
    if with_model:
        var component := entity.get_node("ArtComponent") as ArtComponent
        # Deferred in the game, and a test has no end of the frame.
        component._register_with_renderer(component.get_model_root())
        TestHelper.assert_true(UnitMeshRenderer._registry.has(entity), "fixture: it is drawn")
    _sh.rebuild()
    return entity


func _tick() -> void:
    _sh._physics_process(DT)
    for entity in _entities:
        if not is_instance_valid(entity) or not entity.is_inside_tree():
            continue
        var mover := entity.get_node_or_null("MovementController")
        if mover:
            mover._physics_process(DT)
        for part: String in [
            "DockHostComponent", "DockUnloadComponent", "DockClientComponent", "HarvestComponent"
        ]:
            var component := entity.get_node_or_null(part)
            if component and component.is_processing():
                component._process(DT)


func _hold(harvester: Node3D) -> TransportComponent:
    return harvester.get_node("TransportComponent") as TransportComponent


## Height at which the top of a part is drawn, in the axes of the harvester.
func _top(harvester: Node3D, of_load := true) -> float:
    var entry: Dictionary = UnitMeshRenderer._registry[harvester]
    var bucket: Dictionary = UnitMeshRenderer._buckets[entry["region"]][entry["model_path"]]
    var state: Color = bucket["part_states"][entry["slot"]]
    return _top_of(entry["mesh"], state, of_load)


func _top_of(mesh: ArrayMesh, state: Color, of_load: bool) -> float:
    var result := -INF
    for surface in mesh.get_surface_count():
        var arrays := mesh.surface_get_arrays(surface)
        var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
        var parts: PackedFloat32Array = arrays[Mesh.ARRAY_CUSTOM0]
        for i in vertices.size():
            if (absf(vertices[i].x) < LOAD_WIDTH / 2.0 + 0.01) != of_load:
                continue
            var part := Vector4(parts[i * 4], parts[i * 4 + 1], parts[i * 4 + 2], parts[i * 4 + 3])
            var shown := Vector4(state.r, state.g, state.b, state.a)
            var drawn: Vector3 = _shader.call("moved", vertices[i], part, shown)
            result = maxf(result, drawn.y)
    return result


func _check_top(harvester: Node3D, expected: float, label: String) -> void:
    var top := _top(harvester)
    TestHelper.assert_true(absf(top - expected) < 0.0005, "%s: %f m" % [label, top])


# --- How high ----------------------------------------------------------------


func test_empty_half_and_full() -> void:
    _setup()
    for id: String in ["GDI_HARVESTER", "NOD_HARVESTER", "NOD_WEED_EATER"]:
        var harvester := _spawn(id, Vector2i.ZERO, true)
        var storage := float(_hold(harvester).storage)
        var type := "vein" if id == "NOD_WEED_EATER" else "tiberium_green"
        TestHelper.assert_true(storage > 0.0, "fixture: %s has a hold" % id)
        _check_top(harvester, FULL_TOP - WAY, id + " empty")
        _hold(harvester).add_cargo(type, storage / 2.0)
        _check_top(harvester, FULL_TOP - WAY / 2.0, id + " half full")
        _hold(harvester).add_cargo(type, storage)
        _check_top(harvester, FULL_TOP, id + " full")
        _hold(harvester).remove_cargo(type, storage)
        _check_top(harvester, FULL_TOP - WAY, id + " empty again")
        TestHelper.assert_true(absf(_top(harvester, false) - 0.5) < 0.001, "the hull stays")
        harvester.free()
    _teardown()


## Two kinds in one hold count together.
func test_mixed_load() -> void:
    _setup()
    var harvester := _spawn("GDI_HARVESTER", Vector2i.ZERO, true)
    var storage := float(_hold(harvester).storage)
    _hold(harvester).add_cargo("tiberium_green", storage / 4.0)
    _hold(harvester).add_cargo("tiberium_blue", storage / 4.0)
    _check_top(harvester, FULL_TOP - WAY / 2.0, "a quarter of each")
    _teardown()


func test_load_from_before_the_model_was_there() -> void:
    _setup()
    var harvester := _spawn("GDI_HARVESTER", Vector2i.ZERO, true)
    var art := harvester.get_node("ArtComponent") as ArtComponent
    UnitMeshRenderer.unregister(harvester, true)
    art._registered = false
    _hold(harvester).set_cargo("tiberium_green", _hold(harvester).storage / 2.0)
    art._model_root.visible = true
    art._register_with_renderer(art.get_model_root())
    _check_top(harvester, FULL_TOP - WAY / 2.0, "half full from the start")
    _teardown()


# --- The whole round ---------------------------------------------------------


func test_round_from_the_field_to_the_dock_and_back() -> void:
    for round_of: Array in [
        ["GDI_HARVESTER", "GDI_REFINERY", "TIBERIUM_RIPARIUS"],
        ["NOD_WEED_EATER", "NOD_TIBERIUM_WASTE_FACILITY", "VEINS"],
    ]:
        _setup()
        _spawn(round_of[1], Vector2i.ZERO)
        for x in 5:
            for z in 5:
                _spawn(round_of[2], Vector2i(10 + x, z - 2))
        var harvester := _spawn(round_of[0], Vector2i(8, 0), true)
        var harvest := harvester.get_node("HarvestComponent") as HarvestComponent
        var client := harvester.get_node("DockClientComponent") as DockClientComponent
        var storage := float(_hold(harvester).storage)
        harvest._assess_next_action()
        var worst := 0.0
        var steps := {"up": 0, "down": 0, "wrong": 0}
        var highest := 0.0
        var last := _top(harvester)
        var has_unloaded := false
        for tick in 60 * 120:
            _tick()
            var top := _top(harvester)
            var is_unloading := client.get_state() == UNLOADING
            has_unloaded = has_unloaded or is_unloading
            var cargo := harvest.get_cargo()
            worst = maxf(worst, absf(top - (FULL_TOP - WAY + WAY * cargo / storage)))
            highest = maxf(highest, top)
            if top > last + 0.00001:
                steps["wrong" if is_unloading else "up"] += 1
            elif top < last - 0.00001:
                steps["down" if has_unloaded else "wrong"] += 1
            last = top
            if has_unloaded and not is_unloading and cargo > 0.2 * storage:
                break
        TestHelper.assert_true(has_unloaded, "%s unloads" % round_of[0])
        TestHelper.assert_true(absf(highest - FULL_TOP) < 0.001, "it was full (%f)" % highest)
        TestHelper.assert_true(last > FULL_TOP - WAY + 0.02, "it fills up again (%f)" % last)
        TestHelper.assert_true(worst < 0.001, "always as high as its cargo (%f m)" % worst)
        TestHelper.assert_true(steps["up"] > 50, "rises bit by bit (%d)" % steps["up"])
        TestHelper.assert_true(steps["down"] > 50, "falls bit by bit (%d)" % steps["down"])
        TestHelper.assert_eq(steps["wrong"], 0, "never the wrong way")
        _teardown()


# --- Marks and models --------------------------------------------------------


func test_marks_in_the_names() -> void:
    _setup()
    var half := Color(0.0, 0.0, 0.5, 1.0)
    for scene: PackedScene in [
        _scene(LOAD_NAME),
        _scene(LOAD_NAME + "_001"),
        _skinned_scene(LOAD_NAME),
        _skinned_scene(LOAD_NAME + ".crystals"),
    ]:
        _use(SCENE_PATH, scene)
        var mesh: ArrayMesh = ModelBaker.bake_model(SCENE_PATH, false)["mesh"]
        TestHelper.assert_true(MovingParts.of(mesh) != null, "the load is found")
        var top := _top_of(mesh, half, true)
        TestHelper.assert_true(absf(top - FULL_TOP + WAY / 2.0) < 0.0005, "half: %f" % top)
        top = _top_of(mesh, half, false)
        TestHelper.assert_true(absf(top - 0.5) < 0.0005, "the hull stays: %f" % top)
        var material := mesh.surface_get_material(0) as ShaderMaterial
        TestHelper.assert_true(
            material == null or material.shader == TeamColor.MOVING_SHADER, "has the shader"
        )
    _use(SCENE_PATH, _scene("Crystals"))
    var plain: ArrayMesh = ModelBaker.bake_model(SCENE_PATH, false)["mesh"]
    TestHelper.assert_eq(MovingParts.of(plain), null, "no mark, no load")
    TestHelper.assert_eq(
        plain.surface_get_format(0) & Mesh.ARRAY_FORMAT_CUSTOM0, 0, "and no further channel"
    )
    _teardown()


## What hangs from a bone, as the importer builds it. The attachment may be called like the
## bone. The bone is turned, so its own down is not that of the model.
func _hanging_scene(bone_name: String, part_name: String) -> PackedScene:
    var root := Node3D.new()
    var skeleton := Skeleton3D.new()
    skeleton.name = "Rig"
    root.add_child(skeleton)
    skeleton.owner = root
    skeleton.add_bone(bone_name)
    skeleton.set_bone_rest(0, Transform3D(Basis(Vector3.RIGHT, 1.2), Vector3(0.0, 0.3, 0.0)))
    skeleton.reset_bone_poses()
    var attachment := BoneAttachment3D.new()
    attachment.name = bone_name
    skeleton.add_child(attachment)
    attachment.owner = root
    attachment.bone_name = bone_name
    attachment.transform = skeleton.get_bone_rest(0)
    var crystals := MeshInstance3D.new()
    crystals.name = part_name
    crystals.mesh = _load_mesh()
    attachment.add_child(crystals)
    crystals.owner = root
    crystals.transform = skeleton.get_bone_rest(0).affine_inverse() * _load_place()
    return _pack(root)


func test_load_that_hangs_from_a_bone() -> void:
    _setup()
    for names: Array in [[LOAD_NAME, "Crystals"], ["body", LOAD_NAME]]:
        var scene := _hanging_scene(names[0], names[1])
        _use(SCENE_PATH, scene)
        var mesh: ArrayMesh = ModelBaker.bake_model(SCENE_PATH, false)["mesh"]
        TestHelper.assert_true(MovingParts.of(mesh) != null, "%s: found" % [names])
        var top := _top_of(mesh, Color(0.0, 0.0, 0.0, 1.0), true)
        TestHelper.assert_true(absf(top - FULL_TOP + WAY) < 0.0005, "%s: %f" % [names, top])
        # The same in a node tree, as the container in the refinery has it.
        var tree := scene.instantiate() as Node3D
        Engine.get_main_loop().root.add_child(tree)
        var loads := LoadPart.find_all(tree)
        TestHelper.assert_eq(loads.size(), 1, "%s: one load, not two" % [names])
        var skeleton := tree.get_node("Rig") as Skeleton3D
        var part := tree.find_child(names[1], true, false) as Node3D
        for round in 2:
            loads[0].raise()
            loads[0].sink(0.0)
        # An attachment follows its bone at the end of the frame.
        var place := skeleton.get_bone_global_pose(0) * part.transform.origin
        TestHelper.assert_true(
            place.distance_to(_load_place().origin + Vector3.DOWN * WAY) < 0.0005,
            "%s: straight down: %s" % [names, place]
        )
        tree.free()
    _teardown()


## Ways to build a load into a container that is a bone. The container in the refinery is a
## node tree, so it has to come to the same result as the baked harvester by itself.
func _build(kind: String) -> PackedScene:
    var root := Node3D.new()
    var skeleton := Skeleton3D.new()
    skeleton.name = "Rig"
    root.add_child(skeleton)
    var bones: Array[String] = ["box"]
    match kind:
        "bone below a marked bone", "object on a bone below a marked bone":
            bones.append_array([LOAD_NAME, "tip"])
        "marked bone below a marked bone":
            bones.append_array([LOAD_NAME, LOAD_NAME + "_001"])
        "marked skinned object on a marked bone":
            bones.append(LOAD_NAME)
    for i in bones.size():
        skeleton.add_bone(bones[i])
        skeleton.set_bone_parent(i, i - 1)
        skeleton.set_bone_rest(i, Transform3D(Basis(Vector3.RIGHT, 1.2), Vector3(0.1, 0.3, 0.0)))
    skeleton.reset_bone_poses()
    var last := bones.size() - 1
    var parts: Array[MeshInstance3D] = []
    if "skinned" in kind or kind.contains("bone below a marked bone") and not "object" in kind:
        var skin := Skin.new()
        skin.add_named_bind(bones[last], skeleton.get_bone_global_rest(last).affine_inverse())
        var arrays := _load_mesh().get_mesh_arrays()
        arrays[Mesh.ARRAY_VERTEX] = (
            _load_place() * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
        )
        var indices := PackedInt32Array()
        indices.resize(arrays[Mesh.ARRAY_VERTEX].size() * 4)
        var weights := PackedFloat32Array()
        weights.resize(indices.size())
        for i in range(0, weights.size(), 4):
            weights[i] = 1.0
        arrays[Mesh.ARRAY_BONES] = indices
        arrays[Mesh.ARRAY_WEIGHTS] = weights
        var mesh := ArrayMesh.new()
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
        var skinned := MeshInstance3D.new()
        skinned.name = LOAD_NAME if "skinned" in kind else "Container"
        skinned.mesh = mesh
        skinned.skin = skin
        skeleton.add_child(skinned)
        skinned.skeleton = NodePath("..")
    else:
        var attachment := BoneAttachment3D.new()
        attachment.name = bones[last]
        skeleton.add_child(attachment)
        attachment.bone_name = bones[last]
        attachment.transform = skeleton.get_bone_global_rest(last)
        var holder: Node3D = attachment
        var names: Array[String] = ["Crystals"]
        if kind == "object below a marked object":
            holder = Node3D.new()
            holder.name = LOAD_NAME
            holder.rotation.x = 0.7
            attachment.add_child(holder)
        elif kind == "marked object below a marked object":
            names = [LOAD_NAME, LOAD_NAME + "_001"]
        for part_name in names:
            var part := MeshInstance3D.new()
            part.name = part_name
            part.mesh = _load_mesh()
            holder.add_child(part)
            part.rotation.x = 0.4
            holder = part
    for node in root.find_children("*", "", true, false):
        node.owner = root
    return _pack(root)


## Every vertex of a node tree where it is drawn. An attachment follows its bone only at the
## end of the frame, so its place is worked out here.
func _drawn(node: Node3D, parent: Transform3D) -> PackedVector3Array:
    var place := parent * node.transform
    if node is BoneAttachment3D:
        var skeleton := node.get_parent() as Skeleton3D
        var bone := skeleton.find_bone((node as BoneAttachment3D).bone_name)
        place = parent * skeleton.get_bone_global_pose(bone)
    var result := PackedVector3Array()
    if node is MeshInstance3D:
        var part := node as MeshInstance3D
        var shape := place
        if part.skin:
            var skeleton := part.get_node(part.skeleton) as Skeleton3D
            var bone := skeleton.find_bone(part.skin.get_bind_name(0))
            shape = place * skeleton.get_bone_global_pose(bone) * part.skin.get_bind_pose(0)
        result = shape * (part.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array)
    for child in node.get_children():
        if child is Node3D:
            result.append_array(_drawn(child, place))
    return result


func test_harvester_and_container_read_a_mark_in_the_same_way() -> void:
    _setup()
    for kind: String in [
        "marked skinned object",
        "marked skinned object on a marked bone",
        "bone below a marked bone",
        "marked bone below a marked bone",
        "object on a bone below a marked bone",
        "object below a marked object",
        "marked object below a marked object",
    ]:
        var scene := _build(kind)
        _use(SCENE_PATH, scene)
        var mesh: ArrayMesh = ModelBaker.bake_model(SCENE_PATH, false)["mesh"]
        TestHelper.assert_true(MovingParts.of(mesh) != null, kind + ": found on the harvester")
        for surface in mesh.get_surface_count():
            var arrays := mesh.surface_get_arrays(surface)
            var parts: PackedFloat32Array = arrays[Mesh.ARRAY_CUSTOM0]
            var half := Vector4(0.0, 0.0, 0.5, 1.0)
            var least := INF
            var most := -INF
            for i in range(0, parts.size(), 4):
                var part := Vector4(parts[i], parts[i + 1], parts[i + 2], parts[i + 3])
                var drawn: Vector3 = _shader.call("moved", Vector3.ZERO, part, half)
                least = minf(least, -drawn.y)
                most = maxf(most, -drawn.y)
            TestHelper.assert_true(
                absf(least - WAY / 2.0) < 0.0001 and absf(most - WAY / 2.0) < 0.0001,
                "%s: all of it sinks once on the harvester: %f to %f" % [kind, least, most]
            )
        # In the refinery, where the clip has turned the container.
        var tree := scene.instantiate() as Node3D
        Engine.get_main_loop().root.add_child(tree)
        var loads := LoadPart.find_all(tree)
        var skeleton := tree.get_node("Rig") as Skeleton3D
        var turn := Transform3D(Basis(Vector3.BACK, 1.1), Vector3(2.0, 1.0, 0.0))
        skeleton.set_bone_pose(0, turn * skeleton.get_bone_rest(0))
        var full := _drawn(tree, Transform3D.IDENTITY)
        for round in 2:
            for part in loads:
                part.raise()
            for part in loads:
                part.sink(0.5)
        var sunk := _drawn(tree, Transform3D.IDENTITY)
        var worst := 0.0
        for i in full.size():
            var expected := full[i] + turn.basis * Vector3.DOWN * WAY / 2.0
            worst = maxf(worst, sunk[i].distance_to(expected))
        TestHelper.assert_true(not full.is_empty(), kind + ": fixture: it has crystals")
        TestHelper.assert_true(
            worst < 0.0005, "%s: the same in the axes of the container (%f)" % [kind, worst]
        )
        # Another refinery with the same model has its own load.
        var other := scene.instantiate() as Node3D
        Engine.get_main_loop().root.add_child(other)
        (other.get_node("Rig") as Skeleton3D).set_bone_pose(0, turn * skeleton.get_bone_rest(0))
        TestHelper.assert_true(
            _drawn(other, Transform3D.IDENTITY)[0].distance_to(full[0]) < 0.0005,
            kind + ": the next container is full"
        )
        other.free()
        tree.free()
    _teardown()


## The engine multiplies the vertex colour with the instance colour, so a painted load would
## look emptier than it is. This model has no belt.
func test_vertex_colours_do_not_change_the_level() -> void:
    _setup()
    var arrays := _load_mesh().get_mesh_arrays()
    var colors := PackedColorArray()
    colors.resize(arrays[Mesh.ARRAY_VERTEX].size())
    colors.fill(Color(0.5, 0.5, 0.5))
    arrays[Mesh.ARRAY_COLOR] = colors
    var painted := ArrayMesh.new()
    painted.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    for part_name: String in ["Crystals", LOAD_NAME]:
        var root := Node3D.new()
        var part := MeshInstance3D.new()
        part.name = part_name
        part.mesh = painted
        root.add_child(part)
        part.owner = root
        _use(SCENE_PATH, _pack(root))
        var mesh: ArrayMesh = ModelBaker.bake_model(SCENE_PATH, false)["mesh"]
        var is_load := part_name == LOAD_NAME
        TestHelper.assert_eq(MovingParts.of(mesh) != null, is_load, part_name + ": marked")
        var has_colors := mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_COLOR != 0
        TestHelper.assert_eq(has_colors, not is_load, part_name + ": keeps its colours")
    _teardown()


func test_model_without_a_load_and_back() -> void:
    _setup()
    _use(OTHER_PATH, _scene("Crystals"))
    var harvester := _spawn("GDI_HARVESTER", Vector2i.ZERO, true)
    var storage := float(_hold(harvester).storage)
    _hold(harvester).add_cargo("tiberium_green", storage)
    TestHelper.assert_true(
        UnitMeshRenderer.set_body(harvester, OTHER_PATH, Transform3D.IDENTITY, false),
        "it gets the other model"
    )
    var entry: Dictionary = UnitMeshRenderer._registry[harvester]
    var bucket: Dictionary = UnitMeshRenderer._buckets[entry["region"]][OTHER_PATH]
    TestHelper.assert_true(not (bucket["multimesh"] as MultiMesh).use_colors, "drawn as before")
    _hold(harvester).remove_cargo("tiberium_green", storage / 2.0)
    UnitMeshRenderer.set_body(harvester, SCENE_PATH, Transform3D.IDENTITY, false)
    _check_top(harvester, FULL_TOP - WAY / 2.0, "back with what is left")
    _teardown()


# --- Fog ---------------------------------------------------------------------


func test_ghost_keeps_the_load_it_was_seen_with() -> void:
    _setup()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = true
    rules.shroud_enabled = true
    var key := ShroudSystem.register_revealer(0, CENTER, 5)
    ShroudSystem.resolve_dirty()
    var harvester := _spawn("NOD_HARVESTER", Vector2i.ZERO, true, 1)
    var storage := float(_hold(harvester).storage)
    _hold(harvester).add_cargo("tiberium_green", storage / 2.0)
    UnitMeshRenderer._physics_process(DT)
    _check_top(harvester, FULL_TOP - WAY / 2.0, "in sight")
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()
    UnitMeshRenderer._physics_process(DT)
    TestHelper.assert_true(UnitMeshRenderer.is_ghost(harvester), "fixture: it is in fog")
    _hold(harvester).add_cargo("tiberium_green", storage)
    UnitMeshRenderer._physics_process(DT)
    _check_top(harvester, FULL_TOP - WAY / 2.0, "the ghost gives nothing away")
    UnitMeshRenderer.set_exit_clip(harvester, Vector3(0, 1, 0), Vector3(5, 5, 0))
    _check_top(harvester, FULL_TOP - WAY / 2.0, "not in another bucket either")
    key = ShroudSystem.register_revealer(0, CENTER, 5)
    ShroudSystem.resolve_dirty()
    UnitMeshRenderer._physics_process(DT)
    _check_top(harvester, FULL_TOP, "seen again")
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()
    _teardown()


## Inspect the baked load channel on the shipped PoC models, including a real chassis swap.
func _has_crystals(mesh: ArrayMesh) -> bool:
    for surface: int in mesh.get_surface_count():
        var channel: Variant = mesh.surface_get_arrays(surface)[Mesh.ARRAY_CUSTOM0]
        if channel is PackedFloat32Array:
            for index: int in range(2, channel.size(), 4):
                if is_equal_approx(channel[index], 0.15):
                    return true
    return false


func test_shipped_load_returns_empty_after_the_docked_chassis() -> void:
    for id: String in ["GDI_HARVESTER", "NOD_HARVESTER"]:
        _setup()
        var unit: Node3D = _spawn(id, Vector2i.ZERO)
        var art: ArtComponent = unit.get_node("ArtComponent")
        var hold: TransportComponent = _hold(unit)
        hold.set_cargo("tiberium_green", hold.storage / 2.0)
        TestHelper.finish_model_loads()
        art._register_with_renderer(art.get_model_root())
        var entry: Dictionary = UnitMeshRenderer._registry.get(unit, {})
        TestHelper.assert_true(not entry.is_empty(), id + " registered with the renderer")
        if not entry.is_empty():
            TestHelper.assert_true(_has_crystals(entry["mesh"]), id + " has a moving load")
            TestHelper.assert_eq(entry["part_state"].b, 0.5, "half full before docking")
            TestHelper.assert_true(art.show_unloading_body(true), "switch to the bare chassis")
            TestHelper.assert_true(not _has_crystals(entry["mesh"]), "no duplicate crystals")
            hold.set_cargo("tiberium_green", 0.0)
            TestHelper.assert_true(art.show_unloading_body(false), "recover the container")
            TestHelper.assert_true(_has_crystals(entry["mesh"]), "moving load restored")
            TestHelper.assert_eq(entry["part_state"].b, 0.0, "empty after unloading")
        _teardown()
