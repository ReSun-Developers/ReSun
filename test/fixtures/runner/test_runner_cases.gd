extends RefCounted

# Not part of the suite: test_runner_script_errors.gd runs this file in a runner
# of its own. The names say how the runner must judge each test.


func test_fails_error_after_passed_assertion() -> void:
    TestHelper.assert_true(true)
    var node: Node = null
    node.get_name()
    TestHelper.fail("unreachable")


func test_fails_error_in_called_function() -> void:
    _raise_script_error()
    TestHelper.assert_true(true)


func test_fails_other_error_than_announced() -> void:
    TestHelper.expect_script_error("no such text")
    _raise_script_error()


func test_fails_second_error_not_announced() -> void:
    TestHelper.expect_script_error("Cannot call method 'get_child_count'")
    _raise_script_error()
    _raise_script_error()


func test_fails_announced_error_missing() -> void:
    TestHelper.expect_script_error("Cannot call method 'get_child_count'")
    TestHelper.assert_true(true)


func test_fails_no_assertion() -> void:
    pass


func test_fails_handler_with_wrong_arguments() -> void:
    var node := Node.new()
    node.child_order_changed.connect(_needs_an_argument)
    node.add_child(Node.new())
    node.free()
    TestHelper.assert_true(true)


func test_fails_await() -> void:
    TestHelper.assert_true(true)
    await (Engine.get_main_loop() as SceneTree).process_frame
    TestHelper.fail("never reached, and nobody would notice")


func test_fails_endless_recursion() -> void:
    TestHelper.assert_true(true)
    _recurse()


func test_passes_after_failed_tests() -> void:
    TestHelper.assert_true(true)


func test_passes_announced_error() -> void:
    TestHelper.expect_script_error("Cannot call method 'get_child_count'")
    _raise_script_error()


func test_passes_push_error() -> void:
    push_error("wrong data on purpose")
    TestHelper.assert_true(true)


func _recurse() -> void:
    _recurse()


func _needs_an_argument(_node: Node) -> void:
    pass


func _raise_script_error() -> void:
    var node: Node = null
    node.get_child_count()
