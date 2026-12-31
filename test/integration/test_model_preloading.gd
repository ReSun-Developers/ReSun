extends Node

# Loading models ahead of time (issue #568): which models an entity needs, that the
# sidebar, a map and the map editor load all of them, and what an entity does while
# they are missing. The models are real files, removed once they should be in memory.

const TOWER := "TEST_PRELOAD_TOWER"
const KIT := "TEST_PRELOAD_KIT"
const DIR := "user://model_preloading"
const BODY := DIR + "/body.tscn"
const DAMAGED := DIR + "/damaged.tscn"
const TURRET := DIR + "/turret.tscn"
const CLIP := DIR + "/clip.tscn"
const CLIP_DAMAGED := DIR + "/clip_damaged.tscn"
const KIT_BODY := DIR + "/kit.tscn"
const TOWER_MODELS: Array[String] = [BODY, DAMAGED, TURRET, CLIP, CLIP_DAMAGED]
const SIDEBAR_SCENE := preload("res://scenes/ui/Sidebar.tscn")
const MAP_EDITOR_SCENE := preload("res://scenes/editor/MapEditor.tscn")

var _root: Node3D = null


func _setup() -> void:
    TerrainSystem.init_grid(50, 50)
    TerrainSystem.clear()
    DirAccess.make_dir_recursive_absolute(DIR)
    # What earlier suites queued must not delay or count as ours.
    TestHelper.finish_model_loads()
    for path: String in TOWER_MODELS + [KIT_BODY]:
        _write_model(path)
    var idle := AnimClipData.new()
    idle.model_path = CLIP
    idle.damaged_model_path = CLIP_DAMAGED
    var art := _art(BODY)
    art.damaged_model_path = DAMAGED
    art.animations = [idle]
    art.sockets = [_socket("left"), _socket("right")]
    var tower: EntityData = EntityFactory.get_entity_data("NOD_DEPLOYED_TICK_TANK").duplicate()
    tower.id = TOWER
    tower.art_data = art
    tower.strength = 100
    tower.undeploys_into = KIT
    var kit := EntityData.new()
    kit.id = KIT
    kit.entity_type = EntityData.EntityType.VEHICLE
    kit.art_data = _art(KIT_BODY)
    kit.deploys_into = TOWER
    EntityFactory._entity_cache[TOWER] = tower
    EntityFactory._entity_cache[KIT] = kit
    _root = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_root)


func _teardown() -> void:
    for entity in _root.get_children():
        BuildingManager.unregister_building_entity(entity as Node3D)
    _root.free()
    EntityFactory._entity_cache.erase(TOWER)
    EntityFactory._entity_cache.erase(KIT)
    TestHelper.finish_model_loads()
    for path: String in TOWER_MODELS + [KIT_BODY]:
        BatchLoader._cache.erase(path)
    _remove_files()
    TerrainSystem.clear()


func _remove_files() -> void:
    for file in DirAccess.get_files_at(DIR):
        DirAccess.remove_absolute(DIR.path_join(file))


## A model whose mesh is named after its file, with an animation to play.
func _write_model(path: String) -> void:
    var root := Node3D.new()
    var mesh := MeshInstance3D.new()
    mesh.name = path.get_file().get_basename()
    mesh.mesh = BoxMesh.new()
    root.add_child(mesh)
    mesh.owner = root
    var library := AnimationLibrary.new()
    library.add_animation("idle", Animation.new())
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    ResourceSaver.save(scene, path)


func _art(model_path: String) -> ArtData:
    var art := ArtData.new()
    art.id = "TEST_PRELOAD"
    art.model_path = model_path
    return art


func _socket(id: String) -> SocketData:
    var socket := SocketData.new()
    socket.id = id
    socket.model_path = TURRET
    return socket


func _tower_data() -> EntityData:
    return EntityFactory.get_entity_data(TOWER)


func _spawn() -> Node3D:
    return EntityFactory.spawn(
        TOWER,
        {"world_pos": CellUtil.cell_to_world(Vector2i(40, 40)), "player_id": 0, "parent": _root}
    )


## Whether a mesh from the file at `path` is drawn on `entity`.
func _shown(entity: Node3D, path: String) -> bool:
    var node: Node = entity.find_child(path.get_file().get_basename(), true, false)
    if node == null:
        return false
    while node is Node3D:
        if not (node as Node3D).visible:
            return false
        node = node.get_parent()
    return true


func _sorted(paths: Array) -> Array:
    var copy := Array(paths)
    copy.sort()
    return copy


func _assert_requested(paths: Array, who: String) -> void:
    for path: String in paths:
        TestHelper.assert_true(
            BatchLoader.is_pending(path) or BatchLoader.is_loaded(path),
            "%s loads %s" % [who, path.get_file()]
        )


func _assert_not_requested() -> void:
    for path: String in TOWER_MODELS + [KIT_BODY]:
        TestHelper.assert_true(
            not BatchLoader.is_pending(path) and not BatchLoader.is_loaded(path),
            "setup: %s was not asked for" % path.get_file()
        )


# --- The list ----------------------------------------------------------------


func test_list_holds_every_model_once() -> void:
    _setup()
    var tower := _tower_data()
    var kit := EntityFactory.get_entity_data(KIT)
    var expected := _sorted(TOWER_MODELS + [KIT_BODY])
    TestHelper.assert_eq(
        _sorted(EntityModels.of_entities([tower])), expected, "with what it undeploys into"
    )
    TestHelper.assert_eq(
        _sorted(EntityModels.of_entities([kit])), expected, "with what it deploys into"
    )
    TestHelper.assert_eq(
        _sorted(EntityModels.of_entities([tower, null, kit, tower])),
        expected,
        "shared models are listed once"
    )
    TestHelper.assert_eq(
        EntityModels.of_entities([tower])[0], BODY, "the body comes first, it is needed first"
    )
    _teardown()


func test_list_leaves_out_what_is_never_shown() -> void:
    var body_clip := AnimClipData.new()
    body_clip.role = AnimClipData.Role.MOVE
    body_clip.model_path = CLIP
    var buildup := AnimClipData.new()
    buildup.role = AnimClipData.Role.BUILDUP
    buildup.damaged_model_path = CLIP_DAMAGED
    var art := _art(BODY)
    art.damaged_model_path = DAMAGED
    art.animations = [null, body_clip, buildup]
    art.sockets = [null, SocketData.new()]
    var none: Array[String] = []
    TestHelper.assert_eq(
        EntityModels.of_art(art, EntityData.EntityType.VEHICLE),
        [BODY] as Array[String],
        "a unit has no damaged body, a clip inside its model no file"
    )
    TestHelper.assert_eq(
        EntityModels.of_art(art, EntityData.EntityType.BUILDING),
        [BODY, DAMAGED] as Array[String],
        "a structure has one; its buildup has no damaged variant"
    )
    TestHelper.assert_eq(
        EntityModels.of_art(ArtData.new(), EntityData.EntityType.BUILDING), none, "empty art"
    )
    TestHelper.assert_eq(EntityModels.of_entities([EntityData.new()]), none, "no art at all")


func test_list_has_the_damaged_models_of_clips() -> void:
    var roles: Array[AnimClipData.Role] = [
        AnimClipData.Role.DOOR,
        AnimClipData.Role.UNDER_DOOR,
        AnimClipData.Role.PRODUCTION,
        AnimClipData.Role.SPECIAL,
    ]
    for role in roles:
        var clip := AnimClipData.new()
        clip.role = role
        clip.model_path = CLIP
        clip.damaged_model_path = CLIP_DAMAGED
        var art := _art(BODY)
        art.animations = [clip]
        TestHelper.assert_eq(
            EntityModels.of_art(art, EntityData.EntityType.BUILDING),
            [BODY, CLIP, CLIP_DAMAGED] as Array[String],
            "both models of %s" % AnimClipData.Role.find_key(role)
        )


func test_list_uses_the_theater_variant() -> void:
    _setup()
    var theater := TerrainCatalog.get_active_theater_id()
    TestHelper.assert_true(not theater.is_empty(), "setup: a theater is active")
    var variant := "%s/body_%s.tscn" % [DIR, theater]
    _write_model(variant)
    var art := _art(BODY)
    art.damaged_model_path = DAMAGED
    TestHelper.assert_eq(
        EntityModels.of_art(art, EntityData.EntityType.BUILDING)[0], BODY, "only when it is asked"
    )
    art.new_theater = true
    TestHelper.assert_eq(
        EntityModels.of_art(art, EntityData.EntityType.BUILDING),
        [variant, DAMAGED] as Array[String],
        "the variant where there is one"
    )
    _teardown()


# --- Who loads them ----------------------------------------------------------


func test_sidebar_loads_the_models_of_every_tab() -> void:
    _setup()
    Cheats.no_prereqs = true
    var local := PlayerManager.get_local_player_id()
    TestHelper.assert_true(
        PrerequisiteSystem.can_build(local, _tower_data()), "setup: the tower can be built"
    )
    _assert_not_requested()
    var sidebar := SIDEBAR_SCENE.instantiate()
    _root.add_child(sidebar)
    _assert_requested(TOWER_MODELS + [KIT_BODY], "the sidebar")

    TestHelper.finish_model_loads()
    for path: String in TOWER_MODELS + [KIT_BODY]:
        BatchLoader._cache.erase(path)
    _assert_not_requested()
    sidebar._switch_tab(1)
    sidebar._on_prerequisites_changed(local)
    _assert_requested(TOWER_MODELS, "the sidebar on another tab")
    Cheats.reset()
    _root.remove_child(sidebar)
    sidebar.free()
    _teardown()


func test_map_loads_the_models_of_its_entities() -> void:
    _setup()
    _assert_not_requested()
    var map := {
        "grid_cells": [50, 50],
        "entities": [{"id": KIT, "cell": "40,40"}, {"id": "NO_SUCH_ENTITY", "cell": "1,1"}, {}]
    }
    var path := DIR + "/map.json"
    FileAccess.open(path, FileAccess.WRITE).store_string(JSON.stringify(map))
    MapLoader.load_map_into(path, _root)
    _assert_requested(TOWER_MODELS + [KIT_BODY], "the map")
    _teardown()


func test_map_editor_loads_the_models_of_all_entities() -> void:
    _setup()
    _assert_not_requested()
    var editor := MAP_EDITOR_SCENE.instantiate()
    (Engine.get_main_loop() as SceneTree).root.add_child(editor)
    _assert_requested(TOWER_MODELS + [KIT_BODY], "the map editor")
    editor.free()
    _teardown()


# --- Placing -----------------------------------------------------------------


func test_placing_after_the_batch_needs_no_file() -> void:
    _setup()
    BatchLoader.preload_batch(EntityModels.of_entities([_tower_data()]))
    TestHelper.finish_model_loads()
    _remove_files()
    TestHelper.assert_true(not FileAccess.file_exists(TURRET), "setup: the files are gone")
    var tower := _spawn()
    for path: String in [BODY, TURRET, CLIP]:
        TestHelper.assert_true(_shown(tower, path), "%s is drawn at once" % path.get_file())
    (tower.get_node("HealthComponent") as HealthComponent).current_health = 20
    for path: String in [DAMAGED, TURRET, CLIP_DAMAGED]:
        TestHelper.assert_true(_shown(tower, path), "%s is drawn on damage" % path.get_file())
    TestHelper.assert_true(not _shown(tower, BODY), "in place of the intact body")
    TestHelper.assert_true(BatchLoader._queue.is_empty(), "nothing is queued")
    TestHelper.assert_true(BatchLoader._in_flight.is_empty(), "nothing is loading")
    _teardown()


func test_missing_models_load_in_the_background() -> void:
    _setup()
    BatchLoader.preload_path(BODY)
    TestHelper.finish_model_loads()
    TestHelper.assert_true(BatchLoader.is_loaded(BODY), "setup: only the body is there")
    var tower := _spawn()
    for path: String in [DAMAGED, TURRET, CLIP, CLIP_DAMAGED]:
        TestHelper.assert_true(BatchLoader.is_pending(path), "%s is loading" % path.get_file())
    TestHelper.assert_true(not _shown(tower, BODY), "the body waits for its turret and clip")
    TestHelper.finish_model_loads()
    for path: String in [BODY, TURRET, CLIP]:
        TestHelper.assert_true(_shown(tower, path), "then %s is drawn" % path.get_file())
    _teardown()


func test_broken_turret_and_clip_do_not_hold_the_body_back() -> void:
    _setup()
    for path: String in [TURRET, CLIP]:
        FileAccess.open(path, FileAccess.WRITE).store_string("[gd_scene format=3]\n[node name=")
    var tower := _spawn()
    TestHelper.assert_true(not _shown(tower, BODY), "setup: the models are loading")
    TestHelper.finish_model_loads()
    TestHelper.assert_true(_shown(tower, BODY), "the body is drawn without them")
    TestHelper.assert_true(not _shown(tower, TURRET), "the broken turret is not")
    _teardown()


# An enemy building that goes up in explored fog leaves only its body as a ghost,
# whether its models were loaded before or arrive later.
func test_clips_that_load_late_stay_hidden_in_fog() -> void:
    _setup()
    _check_fog(CLIP)


## A yard that is damaged unseen must not show its crane, intact or damaged.
func test_damaged_crane_stays_hidden_in_fog() -> void:
    _setup()
    var yard := _tower_data()
    yard.factory = FactoryComponent.BUILDING_QUEUE
    yard.art_data.animations[0].role = AnimClipData.Role.PRODUCTION
    _check_fog(CLIP_DAMAGED)


## An enemy tower appears in fog, is damaged there if `clip` is the damaged one, and is then
## seen by a scout.
func _check_fog(clip: String) -> void:
    var rules := GlobalRules.get_current()
    var fog_was := rules.fog_of_war
    var shroud_was := rules.shroud_enabled
    rules.fog_of_war = true
    rules.shroud_enabled = true
    var local := PlayerManager.get_local_player_id()
    TestHelper.assert_true(PlayerManager.is_enemy(local, 1), "setup: player 1 is an enemy")
    var cell := Vector2i(40, 40)
    ShroudSystem.explore_area(local, cell, 3)
    ShroudSystem.resolve_dirty()
    BatchLoader.preload_path(BODY)
    TestHelper.finish_model_loads()
    var tower := EntityFactory.spawn(
        TOWER, {"world_pos": CellUtil.cell_to_world(cell), "player_id": 1, "parent": _root}
    )
    TestHelper.assert_true(BatchLoader.is_pending(CLIP), "setup: the clip loads late")
    TestHelper.finish_model_loads()
    var depot := GhostDepot.get_instance()
    TestHelper.assert_true(depot.has_ghost(tower), "setup: its body is a ghost")
    TestHelper.assert_true(tower.find_child("clip", true, false) != null, "setup: it is there")
    var is_damaged := clip == CLIP_DAMAGED
    if is_damaged:
        (tower.get_node("HealthComponent") as HealthComponent).current_health = 20
    for path: String in [CLIP, CLIP_DAMAGED]:
        TestHelper.assert_true(not _shown(tower, path), "%s: not through the fog" % path)

    ShroudSystem.register_revealer(local, cell, 5, 0.0, true)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_true(not depot.has_ghost(tower), "a scout releases the ghost")
    for path: String in [DAMAGED if is_damaged else BODY, TURRET, clip]:
        TestHelper.assert_true(_shown(tower, path), "and sees %s" % path.get_file())
    TestHelper.assert_eq(_shown(tower, CLIP), not is_damaged, "one of the two clips")
    rules.fog_of_war = fog_was
    rules.shroud_enabled = shroud_was
    _teardown()
