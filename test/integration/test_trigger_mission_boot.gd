extends Node

# Trigger engine lifecycle across mission boots (arming, declarations, reset).

const MISSION_BOOT: GDScript = preload("res://scripts/maps/MissionBoot.gd")

const PATH := "user://test_trigger_mission.json"


func _write_fixture(trigger_id: String) -> void:
    var data := {
        "version": 4,
        "variables": {"globals": ["FlagA"], "locals": []},
        "waypoints": {"A": "5,5"},
        "triggers":
        [
            {
                "id": trigger_id,
                "owner": "GDI",
                "enabled": true,
                "tags": [{"id": "tag_%s" % trigger_id, "persistence": 2, "attach": "general"}],
                "events": [{"id": 27, "params": ["FlagA"]}],
                "actions": [{"id": 11, "params": ["hi"]}],
            }
        ],
    }
    var file := FileAccess.open(PATH, FileAccess.WRITE)
    file.store_string(JSON.stringify(data))
    file.close()


func _cleanup() -> void:
    if FileAccess.file_exists(PATH):
        DirAccess.remove_absolute(PATH)


func test_arm_on_mission_start() -> void:
    _write_fixture("t1")
    var mission := Mission.new()
    mission.map_path = PATH
    var boot: Node = MISSION_BOOT.new()
    boot._arm_scripting(mission)
    TestHelper.assert_true(TriggerEngine.is_armed(), "engine armed")
    TestHelper.assert_true(TriggerEngine.has_trigger("t1"), "mission trigger armed")
    TestHelper.assert_true(ScenarioState.has_global("FlagA"), "variables declared")
    TestHelper.assert_eq(ScenarioState.get_waypoint("A"), Vector2i(5, 5), "waypoints loaded")
    boot.free()
    _cleanup()


func test_new_match_clears_previous() -> void:
    var mission := Mission.new()
    mission.map_path = PATH
    var boot: Node = MISSION_BOOT.new()
    _write_fixture("t1")
    boot._arm_scripting(mission)
    _write_fixture("t2")
    boot._arm_scripting(mission)
    TestHelper.assert_true(TriggerEngine.has_trigger("t2"), "new trigger armed")
    TestHelper.assert_true(not TriggerEngine.has_trigger("t1"), "previous trigger cleared")
    boot.free()
    _cleanup()


## End-to-end: one occurrence cascades through a variable into a second trigger
## and a win action, all driven by the autoload engine armed from a map fixture.
func test_fixture_cascade_and_win() -> void:
    var data := {
        "version": 4,
        "variables": {"globals": ["FlagA"], "locals": []},
        "waypoints": {},
        "triggers":
        [
            {
                "id": "s",
                "owner": "GDI",
                "enabled": true,
                "tags": [{"id": "ts", "persistence": 2, "attach": "general"}],
                "events": [{"id": 7, "params": []}],
                "actions": [{"id": 28, "params": ["FlagA"]}],
            },
            {
                "id": "v",
                "owner": "GDI",
                "enabled": true,
                "tags": [{"id": "tv", "persistence": 2, "attach": "general"}],
                "events": [{"id": 27, "params": ["FlagA"]}],
                "actions": [{"id": 11, "params": ["flag"]}],
            },
            {
                "id": "w",
                "owner": "GDI",
                "enabled": true,
                "tags": [{"id": "tw", "persistence": 0, "attach": "general"}],
                "events": [{"id": 7, "params": []}],
                "actions": [{"id": 1, "params": ["GDI"]}],
            },
        ],
    }
    var file := FileAccess.open(PATH, FileAccess.WRITE)
    file.store_string(JSON.stringify(data))
    file.close()
    var mission := Mission.new()
    mission.map_path = PATH
    var boot: Node = MISSION_BOOT.new()
    boot._arm_scripting(mission)

    var texts: Array = []
    var won: Array = []
    var text_sink := func(text: String) -> void: texts.append(text)
    var win_sink := func(house: String) -> void: won.append(house)
    TriggerEngine.text_requested.connect(text_sink)
    TriggerEngine.mission_won.connect(win_sink)

    TriggerEngine.offer(7, {})
    TriggerEngine._on_tick(1)
    TriggerEngine._on_tick(2)

    TestHelper.assert_true(ScenarioState.get_global("FlagA"), "action set the global")
    TestHelper.assert_true(texts.has("flag"), "variable cascade fired the second trigger")
    TestHelper.assert_true(won.has("GDI"), "win action fired")

    TriggerEngine.text_requested.disconnect(text_sink)
    TriggerEngine.mission_won.disconnect(win_sink)
    TriggerEngine.reset()
    boot.free()
    _cleanup()


func test_mission_changes_a_trigger_of_its_map() -> void:
    var shown: Array = []
    var texts: Array[String] = []
    var sink := func(text: String) -> void: texts.append(text)
    var errors: Array[String] = []
    var mission := Mission.new()
    var toml := """
    map_path = "res://test/fixtures/maps/overlay_map.json"

    [[triggers]]
    id = "t1"
    actions = [{ id = 11, params = ["from the mission"] }]

    [[triggers]]
    id = "added"
    tags = [{ id = "tag_added", persistence = 2, attach = "general" }]
    events = [{ id = 7 }]
    actions = [{ id = 11, params = ["added"] }]
    """
    DataFields.apply(mission, TOML.parse_string(toml, errors), errors)
    TestHelper.assert_eq(errors, [] as Array[String], "the mission is valid")
    TriggerEngine.text_requested.connect(sink)
    for changes: Array[Dictionary] in [mission.triggers, [] as Array[Dictionary]]:
        mission.triggers = changes
        var boot: Node = MISSION_BOOT.new()
        boot._arm_scripting(mission)
        boot.free()
        TriggerEngine.offer(7, {})
        TriggerEngine._on_tick(1)
        texts.sort()
        shown.append(texts.duplicate())
        texts.clear()
    TriggerEngine.text_requested.disconnect(sink)
    TriggerEngine.reset()
    TestHelper.assert_eq(shown[0], ["added", "from the mission"], "one changed, one added")
    TestHelper.assert_eq(shown[1], ["from the map"], "the next mission has its own triggers")


## Frames in which the mission in PATH shows a text, up to `frame`. `at_start` is called before
## its first tick.
func _frames_with_a_text(frame: int, at_start: Callable) -> Array[int]:
    var frames: Array[int] = []
    var sink := func(_text: String) -> void: frames.append(MatchClock.frame)
    var mission := Mission.new()
    mission.map_path = PATH
    var boot: Node = MISSION_BOOT.new()
    boot._arm_scripting(mission)
    boot.free()
    TriggerEngine.text_requested.connect(sink)
    at_start.call()
    while MatchClock.frame < frame:
        MatchClock._advance_one_tick()
    TriggerEngine.text_requested.disconnect(sink)
    return frames


## A change of a variable starts the elapsed time again (#721), but how a mission begins is
## no change.
func test_variables_at_the_start_of_a_mission() -> void:
    var tags := [{"id": "", "persistence": 0, "attach": "general"}]
    var trigger := func(id: String, events: Array, actions: Array) -> Dictionary:
        return {"id": id, "owner": "GDI", "tags": tags, "events": events, "actions": actions}
    var second := {"id": 13, "params": [1]}
    var text := [{"id": 11, "params": ["t"]}]
    var set_flag := {"id": 28, "params": ["FlagA"]}
    var write := func(triggers: Array) -> void:
        var file := FileAccess.open(PATH, FileAccess.WRITE)
        var variables := {"globals": ["FlagA"], "locals": []}
        file.store_string(JSON.stringify({"variables": variables, "triggers": triggers}))
        file.close()
    var nothing := func() -> void: pass

    write.call([trigger.call("t", [second, {"id": 28, "params": ["FlagA"]}], text)])
    TestHelper.assert_eq(
        _frames_with_a_text(100, nothing), [31] as Array[int], "a second after the start"
    )
    TestHelper.assert_true(ScenarioState.set_global("FlagA"), "the first mission leaves it set")
    TestHelper.assert_eq(
        _frames_with_a_text(100, nothing), [31] as Array[int], "it is clear in the next mission"
    )

    var wait := trigger.call("t", [second, {"id": 27, "params": ["FlagA"]}], text) as Dictionary
    write.call([wait])
    TestHelper.assert_eq(_frames_with_a_text(100, nothing), [] as Array[int], "it is never set")
    var set_it := func() -> void: ScenarioState.set_global("FlagA")
    TestHelper.assert_eq(
        _frames_with_a_text(100, set_it), [30] as Array[int], "set before the first tick"
    )
    for id: String in ["a_first", "z_last"]:
        write.call([wait, trigger.call(id, [{"id": 13, "params": [0]}], [set_flag])])
        # A countdown of 0 seconds ends in tick 2.
        TestHelper.assert_eq(
            _frames_with_a_text(100, nothing), [32] as Array[int], "%s sets it in tick 2" % id
        )
    TriggerEngine.reset()
    ScenarioState.reset()
    MatchClock.reset()
    _cleanup()
