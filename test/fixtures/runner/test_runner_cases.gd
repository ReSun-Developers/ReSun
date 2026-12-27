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


func test_passes_after_failed_tests() -> void:
    TestHelper.assert_true(true)


func test_passes_announced_error() -> void:
    TestHelper.expect_script_error("Cannot call method 'get_child_count'")
    _raise_script_error()


func test_passes_push_error() -> void:
    push_error("wrong data on purpose")
    TestHelper.assert_true(true)


func _raise_script_error() -> void:
    var node: Node = null
    node.get_child_count()
