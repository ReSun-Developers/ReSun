extends Node

# When triggers with standing events fire again (#717). As in the original, the elapsed time
# starts again whenever a persistent trigger fires.

const SECOND: int = MatchClock.TICKS_PER_SECOND
const VOLATILE: int = 0
const SEMI_PERSISTENT: int = 1
const PERSISTENT: int = 2
const DESTROYED: Dictionary = {"id": 7, "params": []}
const TIMER_EXPIRED: Dictionary = {"id": 14, "params": []}
const RICH: Dictionary = {"id": 12, "params": [500]}
const FLAG_SET: Dictionary = {"id": 27, "params": ["Flag"]}
const FLAG_CLEAR: Dictionary = {"id": 28, "params": ["Flag"]}
const LOCAL_CLEAR: Dictionary = {"id": 37, "params": ["Local"]}

## The frames in which the trigger "t" fired.
var _fired: Array[int] = []


func _after(seconds: int) -> Dictionary:
    return {"id": 13, "params": [seconds]}


func _trigger(id: String, events: Array, persistence: int, tag: Dictionary = {}) -> Dictionary:
    var tags := [{"id": "tag_" + id, "persistence": persistence, "attach": "general"}]
    tags[0].merge(tag, true)
    return {
        "id": id,
        "owner": TriggerEngine.house_for_player(PlayerManager.get_local_player_id()),
        "enabled": true,
        "tags": tags,
        "events": events,
        "actions": [{"id": 11, "params": [id]}],
    }


func _arm(events: Array, persistence: int = PERSISTENT, tag: Dictionary = {}) -> void:
    MatchClock.reset()
    MatchClock.set_paused(false)
    ScenarioState.reset()
    ScenarioState.declare_variables(["Flag"], ["Local"])
    _fired.clear()
    if not TriggerEngine.text_requested.is_connected(_on_text):
        TriggerEngine.text_requested.connect(_on_text)
    var trigger := _trigger("t", events, persistence, tag)
    TestHelper.assert_true(TriggerEngine.arm([trigger]), "the trigger is valid")
    _set_credits(0)


func _on_text(_text: String) -> void:
    _fired.append(MatchClock.frame)


func _set_credits(credits: int) -> void:
    TriggerEngine.notify_credits(PlayerManager.get_local_player_id(), credits)


func _run_until(frame: int) -> void:
    while MatchClock.frame < frame:
        MatchClock._advance_one_tick()


## Something that no trigger here waits for makes all of them look at their events again.
func _look_again_until(frame: int) -> void:
    while MatchClock.frame < frame:
        TriggerEngine.notify_built(TriggerEngine._defs["t"]["owner"], "NOTHING_SPECIAL")
        MatchClock._advance_one_tick()


func _assert_fired(expected: Array[int], what: String) -> void:
    TestHelper.assert_eq(_fired, expected, what)


func _teardown() -> void:
    TriggerEngine.text_requested.disconnect(_on_text)
    TriggerEngine.reset()
    ScenarioState.reset()
    MatchClock.reset()
    MatchClock.set_paused(false)


# The clock reports a deadline at the end of its tick, so the first time is one tick late.
func test_elapsed_time_repeats() -> void:
    _arm([_after(1)])
    _run_until(5 * SECOND + 1)
    _assert_fired([31, 61, 91, 121, 151], "every second")
    _arm([_after(3)])
    _look_again_until(9 * SECOND + 1)
    _assert_fired([91, 181, 271], "every three seconds, however often it is looked at")
    _teardown()


func test_longer_one_of_two_times_counts() -> void:
    _arm([_after(1), _after(2)])
    _run_until(4 * SECOND + 1)
    _assert_fired([61, 121], "every two seconds")
    _teardown()


func test_no_time_at_all_does_not_flood_the_tick() -> void:
    _arm([_after(0)])
    _run_until(20)
    TestHelper.assert_true(_fired.size() > 2, "it repeats: %s" % [_fired])
    for i in range(1, _fired.size()):
        TestHelper.assert_true(_fired[i] > _fired[i - 1], "at most once in a tick")
    _teardown()


func test_time_with_an_event_that_is_always_true() -> void:
    for event: Dictionary in [FLAG_CLEAR, LOCAL_CLEAR]:
        for events: Array in [[_after(1), event], [event, _after(1)]]:
            _arm(events)
            _run_until(3 * SECOND + 1)
            _assert_fired([31, 61, 91], "every second with %s" % [events])
    _arm([_after(1), RICH])
    _set_credits(500)
    _look_again_until(3 * SECOND + 1)
    _assert_fired([31, 61, 91], "every second with enough credits")
    _teardown()


func test_time_with_an_event_that_becomes_true_later() -> void:
    _arm([_after(1), RICH])
    _look_again_until(70)
    _assert_fired([], "the time alone is not enough")
    _set_credits(500)
    _look_again_until(110)
    _assert_fired([71, 101], "at once, and the time starts again there")
    _set_credits(499)
    _look_again_until(200)
    _assert_fired([71, 101], "not without the credits")
    _set_credits(500)
    _look_again_until(231)
    _assert_fired([71, 101, 201, 231], "again with them")
    _teardown()


func test_time_with_an_event_that_happens() -> void:
    _arm([_after(1), DESTROYED])
    TriggerEngine.offer(7)
    _run_until(50)
    _assert_fired([31], "it is remembered, for one time")
    TriggerEngine.offer(7)
    _run_until(100)
    _assert_fired([31, 61], "again after another second")
    TriggerEngine.offer(7)
    _run_until(130)
    _assert_fired([31, 61, 101], "at once when the second is over")
    _teardown()


func test_events_that_stay_true_fire_once() -> void:
    for event: Dictionary in [FLAG_CLEAR, LOCAL_CLEAR, FLAG_SET, RICH]:
        _arm([event])
        ScenarioState.set_global("Flag")
        if event != FLAG_SET:
            ScenarioState.clear_global("Flag")
        _set_credits(500)
        _look_again_until(3 * SECOND)
        _assert_fired([1], "once while %s stays true" % event)
    _set_credits(0)
    _look_again_until(100)
    _set_credits(500)
    _look_again_until(3 * SECOND + 100)
    _assert_fired([1, 101], "again when it becomes true again")
    _teardown()


func test_mission_timer_fires_each_time_it_expires() -> void:
    _arm([TIMER_EXPIRED])
    for i in 2:
        ScenarioState.set_timer(1)
        ScenarioState.start_timer()
        _look_again_until((i + 1) * 100)
        TestHelper.assert_eq(_fired.size(), i + 1, "once each time: %s" % [_fired])
    _teardown()


func test_one_time_trigger_fires_once() -> void:
    for events: Array in [[_after(1)], [_after(1), FLAG_CLEAR]]:
        _arm(events, VOLATILE)
        _look_again_until(4 * SECOND)
        _assert_fired([31], "once with %s" % [events])
        TestHelper.assert_true(TriggerEngine.is_destroyed("t"), "it is gone")
    _teardown()


func test_semi_persistent_trigger_fires_for_the_last_cell() -> void:
    var cells := {"attach": "cell", "cells": ["1,1", "2,2"]}
    _arm([_after(1), {"id": 1, "params": []}], SEMI_PERSISTENT, cells)
    _run_until(2 * SECOND)
    TriggerEngine.offer(1, {"cell": Vector2i(1, 1)})
    _run_until(3 * SECOND)
    _assert_fired([], "one cell is left")
    TriggerEngine.offer(1, {"cell": Vector2i(2, 2)})
    _run_until(6 * SECOND)
    _assert_fired([91], "once, with the last cell")
    _arm([_after(1)], SEMI_PERSISTENT)
    _run_until(3 * SECOND)
    _assert_fired([], "never without a cell or an object")
    _teardown()


func test_pause_stops_the_countdown() -> void:
    _arm([_after(1)])
    _run_until(41)
    MatchClock.set_paused(true)
    MatchClock._process(0.5)
    TestHelper.assert_eq(MatchClock.frame, 41, "no time passes")
    MatchClock.set_paused(false)
    _run_until(61)
    _assert_fired([31, 61], "it goes on where it was")
    _teardown()


func test_enabling_starts_the_countdown_again() -> void:
    _arm([_after(1)])
    _run_until(41)
    TriggerEngine._set_enabled("t", false)
    _run_until(100)
    _assert_fired([31], "nothing while it is disabled")
    TriggerEngine._set_enabled("t", true)
    _run_until(161)
    _assert_fired([31, 131, 161], "a whole second after it is enabled, then every second")
    _teardown()


# The clock reports the end of a countdown after the actions of its tick.
func test_enabling_in_the_tick_in_which_the_countdown_ends() -> void:
    var enabler := _trigger("enabler", [DESTROYED], PERSISTENT)
    enabler["actions"] = [{"id": 53, "params": ["t"]}]
    for persistence: int in [VOLATILE, PERSISTENT]:
        for tick: int in [SECOND - 1, SECOND]:
            _arm([_after(1)])
            var trigger := _trigger("t", [_after(1)], persistence)
            TestHelper.assert_true(TriggerEngine.arm([enabler, trigger]), "both are valid")
            _run_until(tick - 1)
            TriggerEngine.offer(7)
            _run_until(tick + 2 * SECOND + 1)
            var expected: Array[int] = [tick + SECOND + 1]
            if persistence == PERSISTENT:
                expected.append(tick + 2 * SECOND + 1)
            _assert_fired(expected, "a whole second after tick %d" % tick)
    _teardown()


func test_enabling_does_not_repeat_an_event_that_stays_true() -> void:
    _arm([RICH])
    _set_credits(500)
    _look_again_until(10)
    TriggerEngine._set_enabled("t", false)
    _look_again_until(20)
    TriggerEngine._set_enabled("t", true)
    _look_again_until(60)
    _assert_fired([1], "it was true all the time")
    _teardown()


func test_forcing_does_not_touch_the_countdown() -> void:
    _arm([_after(1)])
    _run_until(41)
    TriggerEngine._force_trigger("t")
    _run_until(91)
    _assert_fired([31, 42, 61, 91], "the forced one comes in between")
    _teardown()
