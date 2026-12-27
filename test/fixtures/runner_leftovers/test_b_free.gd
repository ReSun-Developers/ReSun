extends Node

# Fails when the runner frees it after its last test.


func _notification(what: int) -> void:
    if what == NOTIFICATION_PREDELETE:
        var empty: Dictionary = {}
        empty["missing_on_free"].clear()


func test_passes_then_free_fails() -> void:
    TestHelper.assert_true(true)
