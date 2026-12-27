extends Node

# Models that BatchLoader loads ahead of time are baked ahead of time too, one per
# frame, and a unit that is faster than the queue is still drawn at once. Frames are
# stepped by hand, so the engine cannot bake in between.

const DIR := "user://test_unit_bake_queue"
const TIMEOUT_MSEC: int = 20000

var _renderer: UnitMeshRenderer
var _queue: UnitBakeQueue
var _container: Node3D
var _ids: Array[String] = []


func _setup() -> void:
    var root := (Engine.get_main_loop() as SceneTree).root
    _renderer = root.get_node("UnitMeshRenderer") as UnitMeshRenderer
    _renderer.clear_all()
    _queue = _renderer.get_node("UnitBakeQueue") as UnitBakeQueue
    _drain()
    _container = Node3D.new()
    root.add_child(_container)
    DirAccess.make_dir_recursive_absolute(DIR)


func _teardown() -> void:
    _drain()
    _renderer.clear_all()
    _container.free()
    for id in _ids:
        EntityFactory._entity_cache.erase(id)
    _ids.clear()
    for cache: Dictionary in [ModelBaker._bake_cache, BatchLoader._cache]:
        for key: String in cache.keys():
            if key.begins_with(DIR):
                cache.erase(key)
    for file in DirAccess.get_files_at(DIR):
        DirAccess.remove_absolute(DIR.path_join(file))


# --- Fixtures ----------------------------------------------------------------


## A ball dense enough for LODs next to a mirrored one, with one material. The first
## sinks in the "die" animation.
func _save_model(file: String) -> String:
    var root := Node3D.new()
    var material := StandardMaterial3D.new()
    for side: float in [1.0, -1.0]:
        var ball := MeshInstance3D.new()
        ball.name = "Ball" if side > 0.0 else "Mirrored"
        var mesh := SphereMesh.new()
        mesh.material = material
        ball.mesh = mesh
        ball.transform = Transform3D(Basis.from_scale(Vector3(side, 1, 1)), Vector3(side, 0, 0))
        root.add_child(ball)
        ball.owner = root
    var animation := Animation.new()
    animation.length = 0.5
    var track := animation.add_track(Animation.TYPE_POSITION_3D)
    animation.track_set_path(track, "Ball")
    animation.position_track_insert_key(track, 0.0, Vector3.RIGHT)
    animation.position_track_insert_key(track, 0.5, Vector3(1, -1, 0))
    var library := AnimationLibrary.new()
    library.add_animation("die", animation)
    var player := AnimationPlayer.new()
    root.add_child(player)
    player.owner = root
    player.add_animation_library("", library)
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    var path := DIR.path_join(file)
    TestHelper.assert_eq(ResourceSaver.save(scene, path), OK, "%s is saved" % file)
    return path


func _add_entity(
    path: String, clips: Array[AnimClipData] = [], type := EntityData.EntityType.VEHICLE
) -> EntityData:
    var data := EntityData.new()
    data.id = "BAKE_QUEUE_%d" % _ids.size()
    data.entity_type = type
    data.art_data = ArtData.new()
    data.art_data.model_path = path
    data.art_data.animations = clips
    EntityFactory._entity_cache[data.id] = data
    _ids.append(data.id)
    return data


func _die_clip() -> Array[AnimClipData]:
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.DIE
    return [clip]


func _preload(paths: Array[String]) -> void:
    BatchLoader.preload_batch(paths)
    _wait_until(
        func() -> bool: return paths.all(BatchLoader.is_loaded),
        func() -> void: BatchLoader._process(0.0)
    )
    for path in paths:
        TestHelper.assert_true(BatchLoader.is_loaded(path), "%s is loaded" % path.get_file())


## Runs frames of the queue until it has nothing left to do.
func _drain() -> void:
    _wait_until(
        func() -> bool: return not _queue.is_processing(), func() -> void: _queue._process(0.0)
    )
    TestHelper.assert_true(not _queue.is_processing(), "the queue comes to rest")


func _wait_until(done: Callable, step: Callable) -> void:
    var start := Time.get_ticks_msec()
    while not done.call() and Time.get_ticks_msec() - start < TIMEOUT_MSEC:
        step.call()
        OS.delay_msec(1)


func _register(path: String, clips: Array[AnimClipData] = []) -> Dictionary:
    var entity := Node3D.new()
    var model := Node3D.new()
    entity.add_child(model)
    _container.add_child(entity)
    var registered := _renderer.register(
        entity, path, model, Transform3D.IDENTITY, false, [], TeamColor.NONE, clips
    )
    TestHelper.assert_true(registered, "unit registers")
    TestHelper.assert_true(not model.visible, "and its instance is drawn")
    return _renderer._registry[entity]


## Everything the RenderingServer has of a baked mesh, plus its poses.
func _content(bake: Dictionary) -> Array:
    var mesh: ArrayMesh = bake["mesh"]
    var content: Array = []
    for s in mesh.get_surface_count():
        var surface := RenderingServer.mesh_get_surface(mesh.get_rid(), s)
        surface.erase("material")
        content.append(surface)
    var clip_set: UnitClipSet = bake["clip_set"]
    if clip_set:
        content.append(clip_set.texture.get_image().get_data())
        content.append(clip_set._table)
    return content


# --- Tests -------------------------------------------------------------------


func test_preloaded_model_is_baked_before_its_first_unit():
    _setup()
    var walker := _save_model("walker.scn")
    var turret := _save_model("turret.scn")
    var clips := _die_clip()
    var data := _add_entity(walker, clips)
    var socket := SocketData.new()
    socket.id = "main"
    socket.model_path = turret
    data.art_data.sockets.append(socket)
    var walker_key := ModelBaker.bake_key(walker, clips)
    TestHelper.assert_true(walker_key != walker, "the clips are part of the bake")
    _preload([walker, turret])
    TestHelper.assert_true(not ModelBaker.is_baked(walker_key), "loading alone does not bake")
    _drain()
    TestHelper.assert_true(ModelBaker.is_baked(walker_key), "the body is baked with its clips")
    TestHelper.assert_true(ModelBaker.is_baked(turret), "the turret is baked without clips")
    TestHelper.assert_true(not ModelBaker.is_baked(walker), "nothing is baked that nobody draws")

    var ahead: Dictionary = ModelBaker._bake_cache[walker_key]
    var entry := _register(walker, clips)
    TestHelper.assert_eq(entry["mesh"], ahead["mesh"], "the unit uses the mesh baked ahead")
    TestHelper.assert_eq(entry["clips"], ahead["clip_set"], "and its clips")
    ModelBaker._bake_cache.erase(walker_key)
    var direct := _content(ModelBaker.bake_model(walker, false, clips))
    TestHelper.assert_eq(direct.size(), 3, "one surface, a pose texture and its table")
    TestHelper.assert_true(direct[0].get("lods", []).size() > 0, "the mesh has LODs")
    TestHelper.assert_true(_content(ahead) == direct, "same content as a bake on the main thread")
    _teardown()


func test_models_that_load_together_are_baked_in_separate_frames():
    _setup()
    var paths: Array[String] = []
    for i in 4:
        paths.append(_save_model("tank%d.scn" % i))
        _add_entity(paths[i])
    # A second type with the same model needs no bake of its own.
    _add_entity(paths[0])
    _preload(paths)
    var baked := [0]
    var most := [0]
    _wait_until(
        func() -> bool: return not _queue.is_processing(),
        func() -> void:
            _queue._process(0.0)
            var now := paths.filter(ModelBaker.is_baked).size()
            most[0] = maxi(most[0], now - baked[0])
            baked[0] = now
    )
    TestHelper.assert_eq(baked[0], 4, "all are baked")
    TestHelper.assert_eq(most[0], 1, "at most one per frame")
    _teardown()


func test_unit_that_appears_before_its_turn_is_baked_at_once():
    _setup()
    var paths: Array[String] = [_save_model("first.scn"), _save_model("second.scn")]
    for path in paths:
        _add_entity(path)
    _preload(paths)
    _queue._process(0.0)
    TestHelper.assert_true(_queue._job != null, "the worker has the first model")
    TestHelper.assert_eq(paths.filter(ModelBaker.is_baked).size(), 0, "nothing is ready")
    # One is being baked right now, the other is still in the queue.
    for path in paths:
        var entry := _register(path)
        TestHelper.assert_true(entry["slot"] >= 0, "the unit has an instance")
        TestHelper.assert_true((entry["mesh"] as ArrayMesh).get_surface_count() > 0, "with a mesh")
        var mesh: ArrayMesh = entry["mesh"]
        _drain()
        TestHelper.assert_eq(
            ModelBaker._bake_cache[path]["mesh"], mesh, "the queue does not replace a mesh in use"
        )
        TestHelper.assert_eq(_register(path)["mesh"], mesh, "the next unit shares it")
        if path == paths[0]:
            # The queue has baked the second model by now. Start over for that case.
            ModelBaker._bake_cache.erase(paths[1])
            _queue._on_model_loaded(paths[1])
            TestHelper.assert_true(_queue.is_processing(), "the second model is queued")
    _teardown()


func test_only_unit_models_are_baked():
    _setup()
    var structure := _save_model("structure.scn")
    var unused := _save_model("unused.scn")
    var broken := DIR.path_join("broken.scn")
    var plain := Node.new()
    var scene := PackedScene.new()
    scene.pack(plain)
    plain.free()
    TestHelper.assert_eq(ResourceSaver.save(scene, broken), OK, "broken model is saved")
    var soldier := _save_model("soldier.scn")
    _add_entity(structure, [], EntityData.EntityType.BUILDING)
    _add_entity(broken)
    _add_entity(soldier, [], EntityData.EntityType.INFANTRY)
    _preload([structure, unused, broken, soldier])
    _drain()
    TestHelper.assert_true(ModelBaker.is_baked(soldier), "a unit is baked, also after a bad model")
    TestHelper.assert_true(not ModelBaker.is_baked(structure), "structures draw their own nodes")
    TestHelper.assert_true(not ModelBaker.is_baked(unused), "no entity shows this one")
    TestHelper.assert_true(not ModelBaker.is_baked(broken), "a model without Node3D cannot bake")
    _teardown()
