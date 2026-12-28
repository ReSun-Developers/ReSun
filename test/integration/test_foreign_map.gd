extends Node

# A map that does not belong to the game is data: whatever it names or brings along,
# no resource outside the game is loaded for it (#679). The hostile resource of these
# tests holds a script that leaves a mark on the engine as soon as it is loaded.

const MISSION_BOOT: GDScript = preload("res://scripts/maps/MissionBoot.gd")
const DEBUG_MENU_SCENE: PackedScene = preload("res://scenes/ui/DebugMenu.tscn")
const GAME_MAP: String = "res://test/fixtures/maps/overlay_map.json"
const DIR: String = "user://foreign_map_test"
const MARK: StringName = &"foreign_map_script_ran"
const HOSTILE_RESOURCE: String = """[gd_resource type="Resource" load_steps=3 format=3]

[ext_resource type="Script" path="res://scripts/triggers/TriggerSet.gd" id="1"]

[sub_resource type="GDScript" id="2"]
script/source = "extends Resource
func _init() -> void:
    Engine.set_meta(&\\"foreign_map_script_ran\\", true)
"

[sub_resource type="Resource" id="3"]
script = SubResource("2")

[resource]
script = ExtResource("1")
triggers = [{ "id": "t1", "actions": [{ "id": 11, "params": ["from the overlay"] }] }]
metadata/hostile = SubResource("3")
"""

var _gc: Node = null
var _pm: Node = null


class WarningLog:
    extends Logger

    var texts: Array[String] = []

    func _log_error(
        _function: String,
        _file: String,
        _line: int,
        code: String,
        rationale: String,
        _editor_notify: bool,
        error_type: int,
        _script_backtraces: Array[ScriptBacktrace]
    ) -> void:
        var text := rationale if rationale != "" else code
        if error_type == ERROR_TYPE_WARNING and text.contains("_triggers.tres"):
            texts.append(text)


func _write(path: String, text: String) -> void:
    DirAccess.make_dir_recursive_absolute(DIR)
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(text)
    file.close()


## Puts a copy of the game map into the player's folder, with a hostile overlay beside it.
func _write_foreign_map(map_name: String, map: Dictionary = _game_map()) -> String:
    var path := DIR.path_join(map_name + ".json")
    _write(path, JSON.stringify(map))
    _write(_overlay_of(path), HOSTILE_RESOURCE)
    return path


func _game_map() -> Dictionary:
    return JSON.parse_string(FileAccess.get_file_as_string(GAME_MAP)) as Dictionary


func _overlay_of(map_path: String) -> String:
    return map_path.get_basename() + "_triggers.tres"


func _remove_files() -> void:
    for file in DirAccess.get_files_at(DIR):
        DirAccess.remove_absolute(DIR.path_join(file))
    DirAccess.remove_absolute(DIR)
    Engine.remove_meta(MARK)


## True when loading `path` runs its script, so that a silent test proves something.
func _is_hostile(path: String) -> bool:
    Engine.remove_meta(MARK)
    ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE)
    var ran := Engine.has_meta(MARK)
    Engine.remove_meta(MARK)
    return ran


## Texts the mission's trigger shows, after arming it from `map_path`.
func _armed_texts(map_path: String, warnings: WarningLog = WarningLog.new()) -> Array[String]:
    var mission := Mission.new()
    mission.map_path = map_path
    var boot: Node = MISSION_BOOT.new()
    OS.add_logger(warnings)
    boot._arm_scripting(mission)
    OS.remove_logger(warnings)
    boot.free()
    return _texts_of_trigger()


func _texts_of_trigger() -> Array[String]:
    var texts: Array[String] = []
    var sink := func(text: String) -> void: texts.append(text)
    TriggerEngine.text_requested.connect(sink)
    TriggerEngine.offer(7, {})
    TriggerEngine._on_tick(1)
    TriggerEngine.text_requested.disconnect(sink)
    TriggerEngine.reset()
    return texts


## The absolute `path` as a res:// path that climbs out of the project folder.
func _climbing_path(prefix: String, path: String) -> String:
    var depth := ProjectSettings.globalize_path("res://").trim_suffix("/").count("/")
    return prefix + "../".repeat(depth) + path.trim_prefix("/")


func test_game_map_applies_its_overlay() -> void:
    var warnings := WarningLog.new()
    for path: String in [GAME_MAP, "res://test/fixtures/../fixtures/maps/overlay_map.json"]:
        TestHelper.assert_eq(
            _armed_texts(path, warnings), ["from the overlay"] as Array[String], path
        )
    TestHelper.assert_eq(warnings.texts.size(), 0, "a game map causes no warning")


func test_foreign_map_starts_without_its_overlay() -> void:
    if _gc == null or _pm == null:
        TestHelper.fail("GameContext/PlayerManager not injected")
        return
    _gc.select_game("ts")
    var path := _write_foreign_map("foreign")
    var tree := Engine.get_main_loop() as SceneTree
    var root := Node.new()
    var gameplay := Node3D.new()
    gameplay.name = "Gameplay"
    root.add_child(gameplay)
    var boot: Node = MISSION_BOOT.new()
    root.add_child(boot)
    tree.root.add_child(root)
    var mission := Mission.new()
    mission.id = "foreign"
    mission.map_path = path
    mission.show_briefing = false
    _gc.current_mission = mission
    var warnings := WarningLog.new()
    OS.add_logger(warnings)
    _gc.mission_started.emit(mission)
    OS.remove_logger(warnings)

    TestHelper.assert_true(
        gameplay.get_node_or_null("World/MissionMap") != null, "the mission starts"
    )
    TestHelper.assert_eq(
        _texts_of_trigger(), ["from the map"] as Array[String], "with the triggers of its map"
    )
    TestHelper.assert_true(not Engine.has_meta(MARK), "the script beside the map does not run")
    TestHelper.assert_eq(warnings.texts.size(), 1, "one warning names the skipped overlay")
    TestHelper.assert_true(_is_hostile(_overlay_of(path)), "fixture: loading it runs the script")

    _gc.current_mission = null
    tree.root.remove_child(root)
    root.free()
    tree.paused = false
    _pm._players.clear()
    _pm._local_player_id = 0
    _pm._init_defaults()
    TerrainSystem.clear()
    TerrainSystem.init_grid(50, 50)
    _remove_files()


func test_foreign_map_without_overlay_is_silent() -> void:
    var path := _write_foreign_map("plain")
    DirAccess.remove_absolute(_overlay_of(path))
    var warnings := WarningLog.new()
    TestHelper.assert_eq(
        _armed_texts(path, warnings), ["from the map"] as Array[String], "its triggers are armed"
    )
    TestHelper.assert_eq(warnings.texts.size(), 0, "nothing was skipped")
    _remove_files()


func test_path_that_climbs_out_of_the_game_is_foreign() -> void:
    var absolute := ProjectSettings.globalize_path(_write_foreign_map("climbing"))
    var paths: Array[String] = [absolute]
    for prefix: String in ["res://", "res:///", "res://./", "res://games/../"]:
        paths.append(_climbing_path(prefix, absolute))
    for path in paths:
        var warnings := WarningLog.new()
        Engine.remove_meta(MARK)
        TestHelper.assert_eq(
            _armed_texts(path, warnings), ["from the map"] as Array[String], "map only: " + path
        )
        TestHelper.assert_true(not Engine.has_meta(MARK), "no script runs: " + path)
        TestHelper.assert_eq(warnings.texts.size(), 1, "one warning: " + path)
        TestHelper.assert_true(_is_hostile(_overlay_of(path)), "fixture: reachable: " + path)
    _remove_files()


## The engine reads the .remap file beside a resource as soon as it is asked whether the
## resource exists, and an object in that file is created on the spot.
func test_remap_file_beside_a_foreign_map_is_not_read() -> void:
    var path := _write_foreign_map("remapped")
    DirAccess.remove_absolute(_overlay_of(path))
    _write(
        _overlay_of(path) + ".remap",
        (
            '[remap]\n\npath=Object(RefCounted,"script":Object(GDScript,"script/source":'
            + '"extends RefCounted\nfunc _init() -> void:\n'
            + '    Engine.set_meta(&\\"%s\\", true)\n"))\n' % MARK
        )
    )
    for map_path: String in [path, ProjectSettings.globalize_path(path)]:
        Engine.remove_meta(MARK)
        TestHelper.assert_eq(
            _armed_texts(map_path), ["from the map"] as Array[String], "map only: " + map_path
        )
        TestHelper.assert_true(not Engine.has_meta(MARK), "no script runs: " + map_path)
    ResourceLoader.exists(_overlay_of(path))
    TestHelper.assert_true(Engine.has_meta(MARK), "fixture: asking for it runs the script")
    _remove_files()


## Every text field of a map JSON holds the path of a hostile resource.
func test_no_text_of_a_map_is_loaded_as_a_path() -> void:
    _gc.select_game("ts")
    var hostile := DIR.path_join("hostile.tres")
    var map := _game_map()
    map["theater_id"] = hostile
    map["cell_pins"] = {"2,2": hostile}
    map["land_types"] = {"2,3": hostile}
    map["cell_tags"] = {"2,2": hostile}
    map["variables"] = {"globals": [hostile], "locals": [hostile]}
    map["waypoints"] = {hostile: "2,2"}
    map["players"] = [
        {
            "player_id": 0,
            "display_name": hostile,
            "faction_id": hostile,
            "starting_units": [hostile],
        }
    ]
    map["entities"] = [
        {"id": hostile, "cell": "2,2"},
        {
            "id": "GDI_POWER_PLANT",
            "cell": "2,3",
            "player_id": 0,
            "house_id": hostile,
            "upgrades": [hostile],
        },
        {"id": "TIBERIUM_RIPARIUS", "cell": "3,3", "resource_type_id": hostile},
        {"id": "BRIDGE", "cell": "3,4", "bridge_land": hostile, "bridge_piece_id": hostile},
    ]
    map["triggers"][0]["actions"] = [
        {"id": 19, "params": [hostile]},
        {"id": 21, "params": [hostile]},
        {"id": 4, "params": [hostile]},
        {"id": 11, "params": [hostile]},
    ]
    var path := _write_foreign_map("texts", map)
    DirAccess.remove_absolute(_overlay_of(path))
    _write(hostile, HOSTILE_RESOURCE)
    var theater := TerrainCatalog.get_active_theater_id()
    var tree := Engine.get_main_loop() as SceneTree
    var mission := Mission.new()
    mission.map_path = path
    _gc.current_mission = mission
    var scene := (load("res://scenes/maps/MissionMap.tscn") as PackedScene).instantiate()
    tree.root.add_child(scene)
    _pm.begin_mission(mission, scene.get_node("MapConfig"))
    var crystals := 0
    for child in scene.get_children():
        if child.has_node("ResourceComponent"):
            crystals += 1
    TestHelper.assert_eq(crystals, 1, "the map is loaded")
    TestHelper.finish_model_loads()
    TestHelper.assert_eq(
        _armed_texts(path), [hostile] as Array[String], "the actions with its texts ran"
    )

    TestHelper.assert_true(not Engine.has_meta(MARK), "no text was loaded as a path")
    TestHelper.assert_true(_is_hostile(hostile), "fixture: loading it runs the script")

    _gc.current_mission = null
    tree.root.remove_child(scene)
    scene.free()
    TerrainCatalog.set_active_theater(theater)
    _pm._players.clear()
    _pm._local_player_id = 0
    _pm._init_defaults()
    TerrainSystem.clear()
    TerrainSystem.init_grid(50, 50)
    _remove_files()


## The inspection of the debug menu formats its text with BBCode, whose image tag loads a path.
func test_inspected_text_is_no_markup() -> void:
    var hostile := DIR.path_join("hostile.tres")
    _write(hostile, HOSTILE_RESOURCE)
    var tree := Engine.get_main_loop() as SceneTree
    var menu := DEBUG_MENU_SCENE.instantiate() as DebugMenu
    tree.root.add_child(menu)
    var entity := Node3D.new()
    var crystal := ResourceComponent.new()
    crystal.name = "ResourceComponent"
    crystal.resource_type_id = "[img]%s[/img]" % hostile
    entity.add_child(crystal)

    menu._show_inspection(entity)

    var shown := menu.inspect_label.get_parsed_text()
    TestHelper.assert_true(
        shown.contains("resource_type_id = " + crystal.resource_type_id), "it is shown as written"
    )
    TestHelper.assert_true(not Engine.has_meta(MARK), "and not loaded")
    TestHelper.assert_true(_is_hostile(hostile), "fixture: loading it runs the script")

    menu.clear_inspection()
    menu.free()
    entity.free()
    _remove_files()
