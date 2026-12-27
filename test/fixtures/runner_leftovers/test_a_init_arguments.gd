extends RefCounted

# The runner cannot make this suite.


func _init(_argument: int) -> void:
    pass


func test_never_runs() -> void:
    TestHelper.assert_true(true)
