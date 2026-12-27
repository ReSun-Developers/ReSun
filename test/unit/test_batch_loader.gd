extends Node

# BatchLoader unit tests — cache, batch loading, signal delivery.

var _signal_path: String = ""
var _loaded: Array[String] = []
var _failed: Array[String] = []
var _batches: int = 0


func _on_model_loaded(path: String) -> void:
    _signal_path = path


func test_is_loaded_returns_false_for_unknown_path():
    TestHelper.assert_true(
        not BatchLoader.is_loaded("res://__nonexistent__.tscn"),
        "is_loaded returns false for unknown path"
    )


func test_get_scene_returns_null_for_unknown_path():
    var scene: PackedScene = BatchLoader.get_scene("res://__nonexistent__.tscn")
    TestHelper.assert_true(scene == null, "get_scene returns null for unknown path")


func test_is_in_flight_returns_false_when_idle():
    TestHelper.assert_true(
        not BatchLoader.is_in_flight("res://__nonexistent__.tscn"),
        "is_in_flight returns false when no loads active"
    )


func test_preload_batch_deduplicates():
    var path := "res://games/ts/assets/models/gdi_conyard01.glb"
    BatchLoader._cache.erase(path)
    BatchLoader.preload_batch([path, path, path])
    var in_queue: bool = BatchLoader._queue.has(path)
    var in_flight: bool = BatchLoader.is_in_flight(path)
    TestHelper.assert_true(
        in_queue or in_flight, "preload_batch processes the path (queue or in-flight)"
    )


func test_preload_batch_skips_cached_paths():
    var path := "res://games/ts/assets/models/gdi_conyard01.glb"
    BatchLoader._cache[path] = PackedScene.new()
    var queue_before: int = BatchLoader._queue.size()
    BatchLoader.preload_batch([path])
    TestHelper.assert_eq(
        BatchLoader._queue.size(), queue_before, "preload_batch skips paths already in cache"
    )
    BatchLoader._cache.erase(path)


func test_preload_path_wraps_single_path():
    BatchLoader._cache.erase("res://games/ts/assets/models/gdi_conyard01.glb")
    BatchLoader.preload_path("res://games/ts/assets/models/gdi_conyard01.glb")
    TestHelper.assert_true(
        (
            BatchLoader._queue.size() > 0
            or BatchLoader.is_in_flight("res://games/ts/assets/models/gdi_conyard01.glb")
        ),
        "preload_path adds a single path to the load pipeline"
    )


func _on_loaded(path: String) -> void:
    _loaded.append(path)


func _on_failed(path: String) -> void:
    _failed.append(path)


func _on_batch_complete() -> void:
    _batches += 1


## Lets BatchLoader finish what earlier tests queued, then records its signals.
func _record() -> void:
    _finish_loads()
    _loaded.clear()
    _failed.clear()
    _batches = 0
    BatchLoader.model_loaded.connect(_on_loaded)
    BatchLoader.model_failed.connect(_on_failed)
    BatchLoader.batch_complete.connect(_on_batch_complete)


func _stop_recording() -> void:
    BatchLoader.model_loaded.disconnect(_on_loaded)
    BatchLoader.model_failed.disconnect(_on_failed)
    BatchLoader.batch_complete.disconnect(_on_batch_complete)


func _finish_loads() -> void:
    for i in 5000:
        if BatchLoader._queue.is_empty() and BatchLoader._in_flight.is_empty():
            return
        BatchLoader._process(0.0)
        OS.delay_msec(1)
    TestHelper.fail("BatchLoader did not finish")


func _write_scene(path: String) -> void:
    var root := Node3D.new()
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    ResourceSaver.save(scene, path)


func test_failed_paths_are_reported_and_the_others_load():
    var good := ["user://batch_a.tscn", "user://batch_b.tscn"]
    for path: String in good:
        _write_scene(path)
    var broken := "user://batch_broken.tscn"
    FileAccess.open(broken, FileAccess.WRITE).store_string("[gd_scene format=3]\n[node name=")
    var missing := "user://batch_missing.tscn"
    var not_a_scene := "user://batch_not_a_scene.tres"
    ResourceSaver.save(Gradient.new(), not_a_scene)
    _record()
    BatchLoader.preload_batch([broken, good[0], missing, not_a_scene, good[1]])
    _finish_loads()
    _stop_recording()
    _loaded.sort()
    _failed.sort()
    TestHelper.assert_eq(_loaded, good, "the other models of the batch load")
    TestHelper.assert_eq(_failed, [broken, missing, not_a_scene], "each failure is reported once")
    TestHelper.assert_eq(_batches, 1, "the batch still completes")
    for path: String in [broken, missing, not_a_scene]:
        TestHelper.assert_true(not BatchLoader.is_pending(path), "%s is not pending" % path)
        TestHelper.assert_true(not BatchLoader.is_loaded(path), "%s is not loaded" % path)
    for path: String in good + [broken, not_a_scene]:
        BatchLoader._cache.erase(path)
        DirAccess.remove_absolute(path)


func test_failed_path_can_be_requested_again():
    var path := "user://batch_retry.tscn"
    FileAccess.open(path, FileAccess.WRITE).store_string("[gd_scene format=3]\n[node name=")
    _record()
    BatchLoader.preload_path(path)
    _finish_loads()
    TestHelper.assert_eq(_failed, [path], "setup: the first request fails")
    _write_scene(path)
    BatchLoader.preload_path(path)
    TestHelper.assert_true(BatchLoader.is_pending(path), "the path is loading again")
    _finish_loads()
    _stop_recording()
    TestHelper.assert_eq(_loaded, [path], "the second request loads it")
    TestHelper.assert_true(BatchLoader.is_loaded(path), "and the model is there")
    BatchLoader._cache.erase(path)
    DirAccess.remove_absolute(path)


func test_urgent_paths_load_before_the_queue():
    _finish_loads()
    var paths: Array[String] = []
    for i in BatchLoader.BATCH_SIZE + 3:
        paths.append("user://batch_order_%d.tscn" % i)
        _write_scene(paths[i])
    _record()
    BatchLoader.preload_batch(paths)
    var last: String = paths[-1]
    TestHelper.assert_true(not BatchLoader.is_in_flight(last), "setup: the last path waits")
    TestHelper.assert_true(BatchLoader.is_pending(last), "setup: it is queued")
    BatchLoader.preload_batch([last], true)
    TestHelper.assert_eq(BatchLoader._queue.count(last), 1, "it is not queued twice")
    TestHelper.assert_eq(BatchLoader._queue[0], last, "it is the next one to load")
    _finish_loads()
    _stop_recording()
    TestHelper.assert_eq(_loaded.size(), paths.size(), "every path loads")
    for path in paths:
        BatchLoader._cache.erase(path)
        DirAccess.remove_absolute(path)
