extends RefCounted

# Leaves work that runs when the frame ends, after the last test.


class FailsOnExit:
    extends Node

    func _exit_tree() -> void:
        var empty: Dictionary = {}
        empty["missing_on_exit_tree"].clear()


static func _fail_later() -> void:
    var empty: Dictionary = {}
    empty["missing_in_deferred_call"].clear()


func test_passes_then_deferred_calls_fail() -> void:
    var tree := Engine.get_main_loop() as SceneTree
    var node := FailsOnExit.new()
    tree.root.add_child(node)
    node.queue_free()
    _fail_later.call_deferred()
    tree.quit.call_deferred()
    TestHelper.assert_true(true)
