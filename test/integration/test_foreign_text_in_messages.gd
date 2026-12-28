extends Node

# What the log says about files that somebody else has written (#722). In a terminal, control
# characters of a mod, a map or a mission could delete lines or look like messages of the game.

const MAIN_SCENE: PackedScene = preload("res://scenes/MainScene.tscn")
const DIR: String = "user://test_foreign_text/"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const YARD: String = "GDI_CONSTRUCTION_YARD"
## Deletes its line in a terminal, starts another one, and turns the direction of the rest.
const CONTROL: String = "\u001b[2K\nWARNING: fake\u009b\u202e\u2028\u007f"
const HOSTILE: String = "Tänk" + CONTROL
## A message can have a few more characters than this from where it comes from.
const LONG: int = 1100

var _gc: Node = null
var _cc: Node = null


## Every message, whatever its kind, also those that are only printed.
class MessageLog:
    extends Logger

    var texts: Array[String] = []

    func _log_error(
        _function: String,
        _file: String,
        _line: int,
        code: String,
        rationale: String,
        _editor_notify: bool,
        _error_type: int,
        _script_backtraces: Array[ScriptBacktrace]
    ) -> void:
        texts.append(rationale if rationale != "" else code)

    func _log_message(message: String, _error: bool) -> void:
        # The line break that print() adds is not part of the text.
        texts.append(message.trim_suffix("\n"))


func _messages_of(action: Callable) -> Array[String]:
    var messages := MessageLog.new()
    OS.add_logger(messages)
    action.call()
    OS.remove_logger(messages)
    return messages.texts


func _write(path: String, text: String) -> void:
    DirAccess.make_dir_recursive_absolute(path.get_base_dir())
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(text)
    file.close()


func _remove(folder: String) -> void:
    if not DirAccess.dir_exists_absolute(folder):
        return
    for name in DirAccess.get_directories_at(folder):
        _remove(folder.path_join(name))
    for name in DirAccess.get_files_at(folder):
        DirAccess.remove_absolute(folder.path_join(name))
    DirAccess.remove_absolute(folder)


## Each of the `starts` begins as many messages as it says, and all messages are one line that
## can be read.
func _expect(texts: Array[String], starts: Dictionary[String, int]) -> void:
    for start in starts:
        var found := texts.filter(func(text: String) -> bool: return text.begins_with(start))
        var seen := "\n".join(texts).c_escape().left(3000)
        TestHelper.assert_eq(found.size(), starts[start], "'%s' in %s" % [start, seen])
    for text in texts:
        TestHelper.assert_true(text.length() <= LONG, "%d characters" % text.length())
        for i in text.length():
            var code := text.unicode_at(i)
            if code < 32 or code in [0x7F, 0x9B, 0x202E, 0x2028]:
                TestHelper.fail("U+%04X in %s" % [code, text.c_escape().left(300)])
                break


## Plays a mission on a map, both full of mistakes.
func _play(map: Dictionary, mission: Mission) -> Array[String]:
    _write(DIR + "map.json", JSON.stringify(map))
    mission.id = "foreign"
    mission.map_path = DIR + "map.json"
    mission.show_briefing = false
    var scene := MAIN_SCENE.instantiate()
    var root := (Engine.get_main_loop() as SceneTree).root
    root.add_child(scene)
    CampaignCatalog._missions["foreign"] = mission
    var texts := _messages_of(func() -> void: GameContext.start_mission("foreign"))
    TestHelper.assert_true(BuildingManager._buildings.size() == 1, "fixture: the map is loaded")
    for child in BuildingManager._preview.get_children():
        child.free()
    _gc.current_mission = null
    (Engine.get_main_loop() as SceneTree).paused = false
    BoundsSystem.camera_pivot = null
    root.remove_child(scene)
    scene.free()
    TriggerEngine.reset()
    ScenarioState.reset()
    MatchClock.reset()
    CampaignCatalog._load_from_context()
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    TerrainCatalog.set_active_theater("")
    TerrainSystem.clear()
    TerrainSystem.init_grid(50, 50)
    _remove(DIR)
    return texts


func _map(extra: Dictionary) -> Dictionary:
    var map := {
        "version": 5,
        "grid_cells": [40, 40],
        "vertices": {},
        "entities": [{"id": YARD, "cell": "30,30", "player_id": 0}],
    }
    map.merge(extra, true)
    return map


func test_map_and_mission() -> void:
    _gc.select_game("ts")
    var rules := {
        HOSTILE: {},
        "global": {HOSTILE: 1},
        "entities": {HOSTILE: {"cost": 1}, SOLDIER: {HOSTILE: 1, "cost": HOSTILE}},
    }
    var trigger := {
        "id": HOSTILE,
        "owner": "GDI",
        "tags": [{"id": "tag", "persistence": 0, "attach": "general"}],
        "events": [{"id": 27, "params": [HOSTILE]}],
        "actions": [{"id": 11, "params": ["text"]}],
    }
    var map := _map(
        {
            "theater_id": HOSTILE,
            "rules": rules,
            "cell_pins": {HOSTILE: "x"},
            "waypoints": {HOSTILE: HOSTILE},
            "variables": {"globals": [], "locals": []},
            "triggers": [trigger, 5],
        }
    )
    map["entities"][0]["upgrades"] = [HOSTILE]
    map["entities"].append({"id": HOSTILE, "cell": "36,36", "player_id": 0})
    var mission := Mission.new()
    mission.rules = rules.duplicate(true)
    mission.player_house = HOSTILE
    mission.home_cell = HOSTILE
    var place := "RulesPatch: %smap.json: " % DIR
    _expect(
        _play(map, mission),
        {
            place + "Tänk": 1,
            place + "global.Tänk": 1,
            place + "entities.Tänk": 1,
            place + "entities.%s.Tänk" % SOLDIER: 1,
            place + "entities.%s.cost" % SOLDIER: 1,
            "RulesPatch: mission foreign: ": 5,
            "TerrainCatalog: unknown theater id 'Tänk": 1,
            "TerrainSystem: skipped 1 entries of %smap.json" % DIR: 1,
            "MapLoader: %s does not take upgrade Tänk" % YARD: 1,
            "EntityFactory: Unknown entity id: Tänk": 1,
            "[PlayerManager] mission player_house 'Tänk": 1,
            "MissionMap: invalid home_cell 'Tänk": 1,
            "MapLoader: skipped 1 entries of 'waypoints'": 1,
            "MapLoader: skipped 2 entries of 'triggers'": 1,
        }
    )


## Two triggers with one id: none is armed, and the message is an error.
func test_triggers_that_are_not_armed() -> void:
    var trigger := {
        "id": HOSTILE,
        "tags": [{"id": "tag", "persistence": 0, "attach": "general"}],
        "events": [{"id": 7, "params": []}],
        "actions": [{"id": 11, "params": ["text"]}],
    }
    var texts := _messages_of(func() -> void: TriggerEngine.arm([trigger, trigger]))
    TriggerEngine.reset()
    _expect(texts, {"TriggerEngine: no trigger is armed, duplicate trigger id 'Tänk": 1})


func test_long_texts() -> void:
    _gc.select_game("ts")
    var long := "x".repeat(5000)
    var rules := {"entities": {long: {"cost": 1}, SOLDIER: {long: 1}}}
    var place := "RulesPatch: %smap.json: entities." % DIR
    var texts := _play(_map({"rules": rules, "theater_id": long}), Mission.new())
    _expect(texts, {place + "xxx": 1, place + SOLDIER: 1, "TerrainCatalog: unknown theater": 1})
    for text in texts:
        if text.begins_with(place + "xxx"):
            TestHelper.assert_true(text.ends_with("x: unknown id"), "the reason is there: " + text)


func test_missions_and_campaigns() -> void:
    var snap := TestHelper.snapshot_game_context(_gc)
    var hostile := HOSTILE.json_escape().replace("\u001b", "\\u001b").replace("\u009b", "\\u009b")
    hostile = hostile.replace("\u2028", "\\u2028").replace("\u202e", "\\u202e")
    hostile = hostile.replace("\u007f", "\\u007f")
    _write(DIR + "a.toml", 'id = "a"\n"%s" = 1\nstarting_credits = "%s"\n' % [hostile, hostile])
    var texts := _messages_of(func() -> void: _cc.register_data_set(DIR, DIR + "none"))
    _remove(DIR)
    TestHelper.restore_game_context(_gc, snap)
    _expect(texts, {"CampaignCatalog: %sa.toml: Tänk" % DIR: 1})


## A mod can add entries under any id, and other messages name them later.
func test_ids_of_mods() -> void:
    _gc.select_game("ts")
    var part := func(mod: String, rules: Dictionary) -> Dictionary:
        return {"source": mod, "rules": rules, "mod": mod, "can_add": true}
    var parts: Array[Dictionary] = [
        part.call("a", {"entities": {HOSTILE: {"_inherits": SOLDIER, "cost": 1}}}),
        part.call(HOSTILE, {"entities": {HOSTILE: {"cost": 2, "locomotor": HOSTILE}}}),
    ]
    var texts := _messages_of(func() -> void: RulesPatch.start_game(parts))
    TestHelper.assert_eq(
        EntityFactory.get_entity_data(HOSTILE).id, HOSTILE, "the id itself is not changed"
    )
    texts.append_array(_messages_of(func() -> void: EntityFactory.create_entity(HOSTILE).free()))
    _gc.select_game("ts")
    _expect(
        texts,
        {
            "RulesPatch: entities.Tänk": 1,
            "RulesPatch: Tänk": 1,
            "EntityFactory: Tänk": 1,
        }
    )


func test_names_that_are_asked_for() -> void:
    var ask := func() -> void:
        GameContext.start_mission(HOSTILE)
        ScenarioState.set_global(HOSTILE)
        ScenarioState.set_local("GDI", HOSTILE)
        AudioManager.play_sound(HOSTILE)
        AudioManager.play_report([HOSTILE])
        AudioManager.play_voice(HOSTILE, "move")
        TerrainSystem.stamp_terrain_object_by_id(HOSTILE, Vector2i(5, 5))
        TerrainSystem.paint_land_type([], HOSTILE)
        TerrainSystem.read_map("user://" + HOSTILE)
        TerrainSystem.pin_cell(Vector2i(30, 30), HOSTILE)
        TerrainCatalog.resolve_cell_art({}, Vector2i(30, 30))
        TerrainSystem.unpin_cell(Vector2i(30, 30))
    _expect(
        _messages_of(ask),
        {
            "GameContext: unknown mission id 'Tänk": 1,
            "ScenarioState: undeclared global 'Tänk": 1,
            "ScenarioState: undeclared local 'Tänk": 1,
            "AudioManager: Unknown sound id: Tänk": 2,
            "AudioManager: Unknown sound id in report list: Tänk": 1,
            "AudioManager: Unknown voice id: Tänk": 1,
            "TerrainSystem: unknown terrain object 'Tänk": 1,
            "TerrainSystem: 'Tänk": 1,
            "TerrainSystem: user://Tänk": 1,
            "TerrainCatalog: pinned object 'Tänk": 1,
        }
    )
