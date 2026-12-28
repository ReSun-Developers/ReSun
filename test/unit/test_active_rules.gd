extends Node

# One owner of the GlobalRules in effect: whoever asks, and however, gets the
# same object. Replaced rules count for everybody until the game is switched or
# unloaded, and the game's own resource never changes.

const FIXTURES := "res://test/fixtures/gamectx"

var _gc: Node = null
var _ef: Node = null
var _pm: Node = null
var _em: Node = null

var _snap: Dictionary = {}


func _setup() -> bool:
    if _gc == null or _ef == null or _pm == null or _em == null:
        TestHelper.fail("autoloads not injected")
        return false
    _snap = TestHelper.snapshot_game_context(_gc)
    _gc.select_game("ts")
    return true


func _teardown() -> void:
    TestHelper.restore_game_context(_gc, _snap)
    _pm._players.clear()
    _pm._local_player_id = 0
    _pm._init_defaults()


func _make_rules() -> GlobalRules:
    var rules := GlobalRules.new()
    rules.starting_credits = 4321
    rules.tech_level = 3
    rules.primary_resource_category = "ore"
    rules.build_speed = 2.0
    rules.refinery_unload_rate = 7.5
    return rules


func _assert_everybody_has(rules: GlobalRules, when: String) -> void:
    TestHelper.assert_true(_gc.rules == rules, "GameContext.rules %s" % when)
    TestHelper.assert_true(_ef.get_global_rules() == rules, "EntityFactory %s" % when)
    TestHelper.assert_true(GlobalRules.get_current() == rules, "GlobalRules %s" % when)


func test_the_game_starts_with_its_own_rules() -> void:
    if not _setup():
        return
    TestHelper.assert_true(_gc.current.rules != null, "ts has rules")
    _assert_everybody_has(_gc.current.rules, "after selecting the game")
    _teardown()


func test_replaced_rules_count_for_everybody() -> void:
    if not _setup():
        return
    var rules := _make_rules()
    _ef.set_global_rules(rules)
    _assert_everybody_has(rules, "after replacing the rules")
    _ef.set_global_rules(null)
    _assert_everybody_has(null, "after replacing the rules with none")
    _teardown()


func test_replaced_rules_reach_players_economy_and_build_time() -> void:
    if not _setup():
        return
    var data := EntityData.new()
    data.cost = 1000
    var mission := Mission.new()
    _pm.begin_mission(mission)
    TestHelper.assert_eq(_pm.get_player_data(0).free_credits, 10000, "credits of ts")

    _ef.set_global_rules(_make_rules())
    _pm.begin_mission(mission)
    for player_id: int in [0, 1]:
        var player: PlayerData = _pm.get_player_data(player_id)
        TestHelper.assert_eq(player.free_credits, 4321, "credits of player %d" % player_id)
        TestHelper.assert_eq(player.tech_level, 3, "tech level of player %d" % player_id)
    TestHelper.assert_eq(_em.get_default_category(), "ore", "category of the economy")
    TestHelper.assert_eq(data.get_build_time(), 120.0, "1000 credits at build speed 2 take 120 s")
    _teardown()


func test_a_standing_refinery_follows_the_rules() -> void:
    if not _setup():
        return
    var refinery := Node3D.new()
    var dock := DockUnloadComponent.new()
    refinery.add_child(dock)
    (Engine.get_main_loop() as SceneTree).root.add_child(refinery)
    TestHelper.assert_true(dock.is_node_ready(), "the refinery stands before the rules change")
    TestHelper.assert_true(dock.get_effective_unload_rate() != 7.5, "rate of ts")
    _ef.set_global_rules(_make_rules())
    TestHelper.assert_eq(dock.get_effective_unload_rate(), 7.5, "rate of the replaced rules")
    refinery.free()
    _teardown()


func test_switching_the_game_drops_replaced_rules() -> void:
    if not _setup():
        return
    var other := GameDefinition.new()
    other.id = "other"
    other.rules = load(FIXTURES + "/rules.tres") as GlobalRules
    _gc._defs["other"] = other
    _ef.set_global_rules(_make_rules())
    _gc.select_game("other")
    _assert_everybody_has(other.rules, "after switching the game")

    # Selecting the same game again is a fresh start as well.
    _ef.set_global_rules(_make_rules())
    _gc.select_game("other")
    _assert_everybody_has(other.rules, "after selecting the same game again")
    _teardown()


func test_unloading_the_game_drops_replaced_rules() -> void:
    if not _setup():
        return
    _ef.set_global_rules(_make_rules())
    _gc.select_game("")
    _assert_everybody_has(null, "after unloading the game")
    _teardown()


func test_a_refused_switch_keeps_replaced_rules() -> void:
    if not _setup():
        return
    var rules := _make_rules()
    _ef.set_global_rules(rules)
    _gc.select_game("no_such_game")
    TestHelper.assert_eq(_gc.current.id, "ts", "the game stays")
    _assert_everybody_has(rules, "after a refused switch")
    _teardown()


func test_listeners_of_a_switch_see_the_new_rules() -> void:
    if not _setup():
        return
    var other := GameDefinition.new()
    other.id = "other"
    other.rules = load(FIXTURES + "/rules.tres") as GlobalRules
    _gc._defs["other"] = other
    _ef.set_global_rules(_make_rules())
    var seen: Array[GlobalRules] = []
    var listener := func(_def: GameDefinition) -> void: seen.append(_gc.rules)
    _gc.game_changed.connect(listener)
    _gc.select_game("other")
    _gc.game_changed.disconnect(listener)
    TestHelper.assert_eq(seen.size(), 1, "one switch")
    TestHelper.assert_true(seen[0] == other.rules, "the rules are set before the signal")
    _teardown()


func test_the_resource_of_the_game_never_changes() -> void:
    if not _setup():
        return
    var path: String = _gc.current.rules.resource_path
    TestHelper.assert_eq(path, "res://games/ts/global_rules.tres", "rules of ts")
    _ef.set_global_rules(_make_rules())
    TestHelper.assert_true(_gc.current.rules != _gc.rules, "the definition keeps its rules")
    TestHelper.assert_true(load(path) == _gc.current.rules, "the cached resource stays")
    TestHelper.assert_eq(_gc.current.rules.starting_credits, 10000, "credits in the cache")
    var on_disk := ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE) as GlobalRules
    TestHelper.assert_eq(on_disk.starting_credits, 10000, "credits on disk")
    _teardown()
