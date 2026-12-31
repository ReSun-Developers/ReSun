class_name TestHelper
# Minimal test assertions — no framework, no crashes on failure.
# Tests report through TestHelper only; the runner owns all output.
# Assertions are silent on success; failures accumulate in _errors.


## Collects the warnings whose text contains `needle`, between `OS.add_logger()` and
## `OS.remove_logger()`.
class WarningLog:
    extends Logger

    var texts: Array[String] = []
    var _needle: String

    func _init(needle: String = "") -> void:
        _needle = needle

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
        if error_type == ERROR_TYPE_WARNING and text.contains(_needle):
            texts.append(text)


## How long finish_model_loads() waits for the next model. One model takes seconds on
## a busy hard disk.
const MODEL_LOAD_STALL_MSEC: int = 30000

static var _passed := 0
static var _failed := 0
static var _errors: Array[String] = []
static var _expected_script_errors: Array[String] = []


static func assert_eq(got, expected, msg: String = "") -> void:
    if got == expected:
        _passed += 1
    else:
        _failed += 1
        var err := "expected %s, got %s" % [expected, got]
        if msg != "":
            err = msg + " — " + err
        _errors.append(err)


static func assert_true(value: bool, msg: String = "") -> void:
    if value:
        _passed += 1
    else:
        _failed += 1
        var err := "expected true" if msg == "" else msg
        _errors.append(err)


static func fail(msg: String) -> void:
    _failed += 1
    _errors.append(msg)


## Announces one script error whose text contains `text`. Without it, a script
## error during a test fails the test; with it, a missing error does.
static func expect_script_error(text: String) -> void:
    _expected_script_errors.append(text)


## Called by the runner after each test with the script errors it raised.
static func finish_test(script_errors: Array[String]) -> void:
    for error in script_errors:
        var expected := _expected_script_errors.find_custom(
            func(text: String) -> bool: return error.contains(text)
        )
        if expected == -1:
            fail("script error: " + error)
        else:
            _expected_script_errors.remove_at(expected)
            _passed += 1
    for text in _expected_script_errors:
        fail("expected a script error with '%s', none was raised" % text)
    if _passed + _failed == 0:
        fail("the test ran no assertion")


## The cursor an order targeter would show for `target`: the targeter's order
## cursor, or DEFAULT when it produces no order. Replaces the removed
## component-level `get_cursor_for_target()`.
static func order_cursor(component: Node, target: Node3D) -> CursorState.Type:
    var order: OrderResult = component.get_order_for_target(target, Vector2i.ZERO, Vector3.ZERO, {})
    return order.cursor if order else CursorState.Type.DEFAULT


static func reset() -> void:
    _passed = 0
    _failed = 0
    _errors.clear()
    _expected_script_errors.clear()
    # Process-global cheat statics must not leak between tests (the runner runs
    # all suites in one process and calls this before every test method).
    Cheats.reset()


## Lets BatchLoader finish everything it has queued. Tests run between two frames,
## so nothing else drives it. Fails when no model finishes for a long time.
static func finish_model_loads() -> void:
    var stuck := drive_model_loads(MODEL_LOAD_STALL_MSEC)
    if not stuck.is_empty():
        fail("BatchLoader did not finish, still loading: %s" % ", ".join(stuck))


## Drives BatchLoader until it is idle, or until no model finished for `stall_msec`.
## Then it returns the paths that were still loading and empties the loader, so that
## the next test does not wait for them too. The total time has no limit: hundreds of
## models take as long as the disk needs when their files are not in memory (#735).
## Looked up by path: the runner compiles this file before the autoloads have names.
static func drive_model_loads(stall_msec: int) -> Array[String]:
    var loader: Node = (Engine.get_main_loop() as SceneTree).root.get_node("BatchLoader")
    var stuck: Array[String] = []
    var left: int = loader._queue.size() + loader._in_flight.size()
    var last_finish := Time.get_ticks_msec()
    while left > 0:
        loader._process(0.0)
        OS.delay_msec(1)
        var now_left: int = loader._queue.size() + loader._in_flight.size()
        if now_left != left:
            left = now_left
            last_finish = Time.get_ticks_msec()
        elif Time.get_ticks_msec() - last_finish > stall_msec:
            stuck.assign(loader._in_flight.keys())
            loader._queue.clear()
            loader._in_flight.clear()
            return stuck
    return stuck


## Snapshots GameContext selection state for tests that switch games.
static func snapshot_game_context(gc: Object) -> Dictionary:
    return {"defs": gc._defs.duplicate(), "current": gc._current}


## Restores the snapshot and re-selects the default game so consumers
## re-register real content.
static func restore_game_context(gc: Object, snap: Dictionary) -> void:
    gc._defs = snap["defs"]
    gc._current = snap["current"]
    gc.select_game("ts")


## Snapshots FactionCatalog registration state for tests that load fixture
## faction roots directly.
static func snapshot_faction_catalog(fc: Object) -> Dictionary:
    return {"data_sets": fc._data_sets.duplicate(), "factions": fc._factions.duplicate()}


## Restores the snapshot and re-projects the house roster from it.
static func restore_faction_catalog(fc: Object, snap: Dictionary) -> void:
    fc._data_sets = snap["data_sets"]
    fc._factions = snap["factions"]
    Houses.apply_roster(fc.get_ordered())
