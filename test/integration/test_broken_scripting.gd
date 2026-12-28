extends Node

# Triggers, waypoints and variables that somebody wrote by hand and got wrong (#702): what
# cannot be read is skipped with one message for its list, and the mission starts with the rest.

const MISSION_BOOT: GDScript = preload("res://scripts/maps/MissionBoot.gd")
const PATH := "user://test_broken_scripting.json"
const TOO_HIGH := "Exponent too high"
## One value of each type that a map file can hold.
const VALUES: Array = ["text", 3.0, null, [[1.0]], {"a": 1.0}, true]
## What a trigger is made of, with the type that belongs there.
const PARTS: Array = [
    [["id"], TYPE_STRING],
    [["owner"], TYPE_STRING],
    [["name"], TYPE_STRING],
    [["enabled"], TYPE_BOOL],
    [["pass_on"], TYPE_BOOL],
    [["difficulty"], TYPE_ARRAY],
    [["difficulty", 0], TYPE_BOOL],
    [["tags"], TYPE_ARRAY],
    [["tags", 0], TYPE_DICTIONARY],
    [["tags", 0, "id"], TYPE_STRING],
    [["tags", 0, "persistence"], TYPE_FLOAT],
    [["tags", 0, "attach"], TYPE_STRING],
    [["tags", 0, "cells"], TYPE_ARRAY],
    [["tags", 0, "cells", 0], TYPE_STRING],
    [["tags", 1, "object"], TYPE_STRING],
    [["events"], TYPE_ARRAY],
    [["events", 0], TYPE_DICTIONARY],
    [["events", 0, "id"], TYPE_FLOAT],
    [["events", 0, "params"], TYPE_ARRAY],
    [["events", 0, "params", 0], TYPE_STRING],
    [["events", 1, "params", 0], TYPE_FLOAT],
    [["actions"], TYPE_ARRAY],
    [["actions", 0], TYPE_DICTIONARY],
    [["actions", 0, "id"], TYPE_FLOAT],
    [["actions", 0, "params"], TYPE_ARRAY],
    [["actions", 0, "params", 0], TYPE_STRING],
    [["actions", 1, "params", 0], TYPE_FLOAT],
]
const NUMBERS: Array = [
    ["tags", 0, "persistence"],
    ["events", 0, "id"],
    ["events", 1, "params", 0],
    ["actions", 0, "id"],
    ["actions", 1, "params", 0],
]


## Everything that is reported, whatever its kind.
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


var _messages: Array[String] = []


func _notification(what: int) -> void:
    if what == NOTIFICATION_PREDELETE:
        TriggerEngine.reset()
        ScenarioState.reset()
        MatchClock.reset()
        if FileAccess.file_exists(PATH):
            DirAccess.remove_absolute(PATH)


## A trigger with every part, which fires on nothing that happens here.
func _full_trigger() -> Dictionary:
    return {
        "id": "full",
        "owner": "GDI",
        "name": "Full",
        "enabled": true,
        "pass_on": false,
        "difficulty": [true, true, false],
        "tags":
        [
            {"id": "tag_full", "persistence": 2.0, "attach": "cell", "cells": ["5,5"]},
            {"id": "tag_object", "attach": "object", "object": "GACNST"},
        ],
        "events": [{"id": 27.0, "params": ["FlagA"]}, {"id": 12.0, "params": [500.0]}],
        "actions": [{"id": 17.0, "params": ["A"]}, {"id": 27.0, "params": [60.0]}],
    }


## A trigger that shows `text` when something is destroyed, after its other `actions`.
func _trigger(id: String, text: String, actions: Array = []) -> Dictionary:
    return {
        "id": id,
        "owner": "GDI",
        "tags": [{"id": "tag_" + id, "persistence": 2.0, "attach": "general"}],
        "events": [{"id": 7.0, "params": []}],
        "actions": actions + [{"id": 11.0, "params": [text]}],
    }


func _map(triggers: Variant, extra: Dictionary = {}) -> Dictionary:
    var map := {
        "version": 5,
        "variables": {"globals": ["FlagA"], "locals": ["LocalA"]},
        "waypoints": {"A": "5,5"},
        "triggers": triggers,
    }
    map.merge(extra, true)
    return map


## `trigger` with another value at the place that `path` leads to.
func _with(trigger: Dictionary, path: Array, value: Variant) -> Dictionary:
    var out := trigger.duplicate(true)
    var parent: Variant = out
    for key: Variant in path.slice(0, -1):
        parent = parent[key]
    parent[path[-1]] = value
    return out


## Starts the scripting of a mission on a map with this text and returns the texts that its
## triggers show when something is destroyed. `_messages` has what was reported at the start.
func _shown_with(map_text: String, changes: Array[Dictionary] = []) -> Array[String]:
    var file := FileAccess.open(PATH, FileAccess.WRITE)
    file.store_string(map_text)
    file.close()
    var mission := Mission.new()
    mission.map_path = PATH
    mission.triggers = changes
    var boot: Node = MISSION_BOOT.new()
    var messages := MessageLog.new()
    OS.add_logger(messages)
    boot._arm_scripting(mission)
    OS.remove_logger(messages)
    # The JSON reader of the engine says this about 1e999, before the game sees the value.
    _messages.assign(messages.texts.filter(func(text: String) -> bool: return text != TOO_HIGH))
    boot.free()
    return _shown_after(func() -> void: TriggerEngine.offer(7, {}))


func _shown_after(what_happens: Callable, ticks: int = 1) -> Array[String]:
    var texts: Array[String] = []
    var sink := func(text: String) -> void: texts.append(text)
    TriggerEngine.text_requested.connect(sink)
    what_happens.call()
    for i in ticks:
        MatchClock._advance_one_tick()
    TriggerEngine.text_requested.disconnect(sink)
    texts.sort()
    return texts


func _assert_skipped(shown: Array[String], named: String, what: String) -> void:
    TestHelper.assert_eq(shown, ["good"] as Array[String], "%s: the other trigger works" % what)
    TestHelper.assert_eq(_messages.size(), 1, "%s: one message, %s" % [what, _messages])
    TestHelper.assert_true(
        "".join(_messages).contains(named), "%s: %s names %s" % [what, _messages, named]
    )


func test_the_triggers_of_these_tests_are_valid() -> void:
    var shown := _shown_with(JSON.stringify(_map([_full_trigger(), _trigger("good", "good")])))
    TestHelper.assert_eq(shown, ["good"] as Array[String], "the good one fires")
    TestHelper.assert_eq(_messages, [] as Array[String], "nothing is reported")
    TestHelper.assert_true(TriggerEngine.has_trigger("full"), "the full one is armed")
    ScenarioState.set_global("FlagA")
    TriggerEngine.notify_credits(PlayerManager.get_local_player_id(), 600)


func test_a_trigger_with_a_wrong_part_is_skipped() -> void:
    for part: Array in PARTS:
        for wrong: Variant in VALUES:
            if typeof(wrong) == part[1]:
                continue
            var broken := _with(_full_trigger(), part[0], wrong)
            var what := "%s = %s" % [part[0], JSON.stringify(wrong)]
            var shown := _shown_with(JSON.stringify(_map([broken, _trigger("good", "good")])))
            _assert_skipped(shown, "entry 1" if part[0] == ["id"] else "full", what)
            TestHelper.assert_true(not TriggerEngine.has_trigger("full"), what + ": not armed")


func test_an_entry_that_is_no_trigger_is_skipped() -> void:
    for wrong: Variant in VALUES:
        var map := _map([_trigger("good", "good"), wrong])
        _assert_skipped(_shown_with(JSON.stringify(map)), "entry 2", JSON.stringify(wrong))


func test_all_broken_triggers_give_one_message() -> void:
    var triggers: Array = VALUES.duplicate()
    for i in 5000:
        triggers.append(_with(_trigger("t%d" % i, "bad"), ["events"], 3))
    triggers.append(_trigger("good", "good"))
    var shown := _shown_with(JSON.stringify(_map(triggers)))
    _assert_skipped(shown, str(VALUES.size() + 5000), "5000 broken ones")
    TestHelper.assert_true("".join(_messages).length() < 1000, "which has a readable length")


func test_scripting_lists_of_the_wrong_type_are_skipped() -> void:
    var good := [_trigger("good", "good")]
    var names := {"globals": ["FlagA"], "locals": ["LocalA"]}
    for wrong: Variant in VALUES:
        var text := JSON.stringify(wrong)
        if not wrong is Array:
            _shown_with(JSON.stringify(_map(wrong)))
            TestHelper.assert_eq(_messages.size(), 1, "triggers = %s: %s" % [text, _messages])
            for key: String in names:
                var map := _map(good, {"variables": names.merged({key: wrong}, true)})
                _assert_skipped(_shown_with(JSON.stringify(map)), key, "%s = %s" % [key, text])
        if not wrong is Dictionary:
            for key: String in ["waypoints", "variables"]:
                var map := _map(good, {key: wrong})
                _assert_skipped(_shown_with(JSON.stringify(map)), key, "%s = %s" % [key, text])
        if not wrong is String:
            var map := _map(good, {"waypoints": {"A": "5,5", "bad": wrong}})
            _assert_skipped(_shown_with(JSON.stringify(map)), "bad", "waypoint = %s" % text)
            TestHelper.assert_eq(ScenarioState.waypoint_ids(), ["A"], "the other waypoint stays")
            for key: String in names:
                map = _map(good, {"variables": names.merged({key: [wrong, "Kept"]}, true)})
                _assert_skipped(_shown_with(JSON.stringify(map)), key, "%s: %s" % [key, text])
                var kept := (
                    ScenarioState.declared_globals()
                    if key == "globals"
                    else ScenarioState.declared_locals()
                )
                TestHelper.assert_eq(kept, ["Kept"], "the other variable stays")


## A trigger can need something that was skipped. It is skipped as well, and only it.
func test_what_was_skipped_takes_only_its_own_triggers_along() -> void:
    var good := _trigger("good", "good")
    var reveal := _trigger("reveal", "bad", [{"id": 17, "params": ["A"]}])
    var set_flag := _trigger("set_flag", "bad", [{"id": 28, "params": ["FlagA"]}])
    for case: Array in [
        [reveal, {"waypoints": {"A": 5}}],
        [reveal, {"waypoints": 5}],
        [reveal, {"waypoints": {"A": "nowhere"}}],
        [set_flag, {"variables": []}],
        [set_flag, {"variables": {"globals": "FlagA"}}],
        [set_flag, {"variables": {"globals": [["FlagA"]]}}],
    ]:
        var shown := _shown_with(JSON.stringify(_map([case[0], good], case[1])))
        TestHelper.assert_eq(shown, ["good"] as Array[String], "%s: the other one works" % case[1])
        TestHelper.assert_eq(_messages.size(), 2, "one message per list: %s" % [_messages])
    _shown_with(JSON.stringify(_map([reveal, good], {"waypoints": {}})))
    TestHelper.assert_true(not TriggerEngine.is_armed(), "a waypoint nobody wrote rejects all")


func test_actions_on_a_skipped_trigger_do_nothing() -> void:
    var bad := _with(_trigger("bad", "bad"), ["owner"], 3)
    var actions: Array = [{"id": 70, "params": ["tag_bad"]}]
    for id in [12, 22, 53, 54]:
        actions.append({"id": id, "params": ["bad"]})
    var map := _map([bad, _trigger("good", "good", actions)])
    _assert_skipped(_shown_with(JSON.stringify(map)), "bad", "actions on it")


func test_numbers_that_the_game_cannot_use() -> void:
    for path: Array in NUMBERS:
        for number: String in ["1e999", "-1e999", "1e300", "-1e300", "1e10", "1.5"]:
            var broken := _with(_full_trigger(), path, "NUMBER")
            var map := JSON.stringify(_map([broken, _trigger("good", "good")]))
            _assert_skipped(
                _shown_with(map.replace('"NUMBER"', number)), "full", "%s = %s" % [path, number]
            )


func test_cells_that_the_game_cannot_use() -> void:
    var good := [_trigger("good", "good")]
    for cell: String in ["99999999999999999999,1", "1,-3000000000", "nan,1", "1e3,1", "1", ""]:
        var map := _map(good, {"waypoints": {"A": "5,5", "far": cell}})
        _assert_skipped(_shown_with(JSON.stringify(map)), "far", "waypoint at '%s'" % cell)


func test_a_mission_with_wrong_values_for_the_triggers_of_its_map() -> void:
    for wrong: String in [
        "actions = 3",
        "owner = 1979-05-27",
        "enabled = 'yes'",
        "events = [{ id = nan }]",
        "events = [{ id = 7, params = 'none' }]",
        "actions = [{ id = 27, params = [inf] }]",
        "actions = [3]",
    ]:
        var errors: Array[String] = []
        var mission := Mission.new()
        var toml := "[[triggers]]\nid = 'changed'\n%s\n" % wrong
        DataFields.apply(mission, TOML.parse_string(toml, errors), errors)
        TestHelper.assert_eq(errors, [] as Array[String], "%s: valid TOML" % wrong)
        var map := _map([_trigger("changed", "bad"), _trigger("good", "good")])
        _assert_skipped(_shown_with(JSON.stringify(map), mission.triggers), "changed", wrong)


func test_a_mission_change_without_an_id_is_skipped() -> void:
    var map := JSON.stringify(_map([_trigger("good", "good")]))
    for change: Dictionary in [{"owner": "Nod"}, {"id": 3, "owner": "Nod"}, {"id": ""}]:
        _assert_skipped(_shown_with(map, [change]), "entry 2", str(change))


func test_ids_that_do_not_exist_reject_all_with_one_message() -> void:
    for path: Array in [["events", 0, "id"], ["actions", 0, "id"]]:
        var triggers: Array = [_trigger("good", "good")]
        for i in 2000:
            triggers.append(_with(_trigger("bad%d" % i, "bad"), path, 999))
        var shown := _shown_with(JSON.stringify(_map(triggers)))
        TestHelper.assert_eq(shown, [] as Array[String], "%s: no trigger is armed" % [path])
        TestHelper.assert_eq(_messages.size(), 1, "one message")
        TestHelper.assert_true("".join(_messages).contains("bad0"), "it names the first")
        TestHelper.assert_true("".join(_messages).length() < 1000, "it has a readable length")


## 2000 actions that each start 2000 more: only what the tick can still run may be kept.
func test_triggers_that_force_each_other_stay_small() -> void:
    var force_b: Array = []
    var force_a: Array = []
    for i in 2000:
        force_b.append({"id": 22, "params": ["b"]})
        force_a.append({"id": 22, "params": ["a"]})
    var a := _trigger("a", "a", [{"id": 11, "params": ["start"]}] + force_b)
    var b := _trigger("b", "b", force_a)
    b["events"] = [{"id": 14}]
    var shown := _shown_with(JSON.stringify(_map([a, b])))
    TestHelper.assert_eq(_messages, [] as Array[String], "both are valid")
    TestHelper.assert_true(shown.has("start"), "they started")
    TestHelper.assert_true(TriggerEngine._journal.is_empty(), "nothing is left for the next tick")
    var messages := MessageLog.new()
    OS.add_logger(messages)
    for i in 5:
        TriggerEngine.offer(7, {})
        MatchClock._advance_one_tick()
    OS.remove_logger(messages)
    TestHelper.assert_eq(messages.texts, [] as Array[String], "it is not reported again and again")

    TriggerEngine.offer(7, {})
    TriggerEngine._actions_this_tick = 0
    TriggerEngine._evaluate_dirty()
    TriggerEngine._drain_journal()
    var waiting: int = TriggerEngine._journal.size()
    TestHelper.assert_true(waiting > 0, "the forced actions wait")
    TestHelper.assert_true(
        waiting <= 2 * TriggerEngine.MAX_ACTIONS_PER_TICK, "%d actions wait" % waiting
    )


func test_triggers_that_enable_each_other_run_once_per_tick() -> void:
    var clock := [{"id": 13, "params": [0]}]
    var a := _trigger("a", "a", [{"id": 53, "params": ["b"]}])
    var b := _trigger("b", "b", [{"id": 53, "params": ["a"]}])
    a["events"] = clock
    b["events"] = clock
    TestHelper.assert_eq(
        _shown_with(JSON.stringify(_map([a, b]))), [] as Array[String], "not before the first tick"
    )
    TestHelper.assert_eq(_messages, [] as Array[String], "both are valid")
    var shown := _shown_after(func() -> void: pass, 30)
    TestHelper.assert_true(shown.has("a") and shown.has("b"), "both fire")
    TestHelper.assert_true(shown.size() <= 60, "at most once per tick: %d" % shown.size())


func test_a_large_mission_starts_at_once() -> void:
    var triggers: Array = []
    var waypoints := {}
    for i in 30000:
        waypoints["w%d" % i] = "5,5"
        triggers.append(_trigger("t%d" % i, "good", [{"id": 48, "params": ["w%d" % i]}]))
    var text := JSON.stringify(_map(triggers, {"waypoints": waypoints}))
    var start := Time.get_ticks_msec()
    _shown_with(text)
    var seconds := (Time.get_ticks_msec() - start) / 1000.0
    TestHelper.assert_true(TriggerEngine.has_trigger("t29999"), "all are armed")
    TestHelper.assert_true(seconds < 15.0, "it takes %.1f s" % seconds)


## What was destroyed is gone when the actions of the trigger run.
func test_actions_on_an_object_that_is_gone_do_nothing() -> void:
    var actions := [{"id": 32, "params": []}, {"id": 63, "params": [10]}]
    _shown_with(JSON.stringify(_map([_trigger("good", "good", actions)])))
    TestHelper.assert_eq(_messages, [] as Array[String], "the trigger is valid")
    var tank := Node3D.new()
    var shown := _shown_after(
        func() -> void:
            TriggerEngine.offer(7, {"object": tank})
            tank.free()
    )
    TestHelper.assert_eq(shown, ["good"] as Array[String], "the rest of its actions runs")


## The original game has no such ids, but anybody can write one.
func test_a_time_event_reaches_a_trigger_with_a_colon_in_its_id() -> void:
    var triggers: Array = []
    for id in ["wave", "wave:1", "time:2:0", ":", "a::"]:
        var trigger := _trigger(id, id)
        trigger["events"] = [{"id": 7, "params": []}, {"id": 13, "params": [1]}]
        triggers.append(trigger)
    var second := MatchClock.TICKS_PER_SECOND
    TestHelper.assert_eq(
        _shown_with(JSON.stringify(_map(triggers))), [] as Array[String], "not at once"
    )
    var shown := _shown_after(func() -> void: pass, second + 1)
    var ids: Array[String] = [":", "a::", "time:2:0", "wave", "wave:1"]
    TestHelper.assert_eq(shown, ids, "each of them after a second")
