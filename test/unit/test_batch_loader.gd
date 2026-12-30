extends Node

# BatchLoader unit tests — cache, batch loading, signal delivery.


## Loads paths that begin with PREFIX, as slowly as a busy disk: one after the other,
## each in `load_msec`. Those named "held" hang until `held_until` (in ticks). That is a
## time and not a signal, so that a helper that never gives up fails its test instead of
## hanging the whole run.
class SlowLoader:
    extends ResourceFormatLoader

    const PREFIX := "user://batch_slow_"

    var load_msec: int = 0
    var held_until: int = 0
    var _disk := Mutex.new()

    func _recognize_path(path: String, _type: StringName) -> bool:
        return path.begins_with(PREFIX)

    func _get_recognized_extensions() -> PackedStringArray:
        return PackedStringArray(["tscn"])

    func _handles_type(type: StringName) -> bool:
        return type == &"PackedScene"

    func _get_resource_type(_path: String) -> String:
        return "PackedScene"

    func _load(path: String, _original: String, _sub_threads: bool, _cache_mode: int) -> Variant:
        while path.contains("held") and Time.get_ticks_msec() < held_until:
            OS.delay_msec(1)
        _disk.lock()
        OS.delay_msec(load_msec)
        _disk.unlock()
        return PackedScene.new()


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
    TestHelper.finish_model_loads()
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
    TestHelper.finish_model_loads()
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
    TestHelper.finish_model_loads()
    TestHelper.assert_eq(_failed, [path], "setup: the first request fails")
    _write_scene(path)
    BatchLoader.preload_path(path)
    TestHelper.assert_true(BatchLoader.is_pending(path), "the path is loading again")
    TestHelper.finish_model_loads()
    _stop_recording()
    TestHelper.assert_eq(_loaded, [path], "the second request loads it")
    TestHelper.assert_true(BatchLoader.is_loaded(path), "and the model is there")
    BatchLoader._cache.erase(path)
    DirAccess.remove_absolute(path)


func test_urgent_paths_load_before_the_queue():
    TestHelper.finish_model_loads()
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
    TestHelper.finish_model_loads()
    _stop_recording()
    TestHelper.assert_eq(_loaded.size(), paths.size(), "every path loads")
    for path in paths:
        BatchLoader._cache.erase(path)
        DirAccess.remove_absolute(path)


func _slow_paths(names: Array) -> Array[String]:
    var paths: Array[String] = []
    for id: Variant in names:
        paths.append("%s%s.tscn" % [SlowLoader.PREFIX, id])
        _write_scene(paths[-1])
    return paths


## Removes `slow` and everything about `paths`, also after a failure: a thread must not
## run a loader that is gone, and the engine keeps each request until it is fetched.
func _stop_slow_loads(slow: SlowLoader, paths: Array[String]) -> void:
    slow.load_msec = 0
    slow.held_until = 0
    for path in paths:
        BatchLoader._queue.erase(path)
        BatchLoader._in_flight.erase(path)
        while (
            ResourceLoader.load_threaded_get_status(path)
            != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE
        ):
            ResourceLoader.load_threaded_get(path)
        BatchLoader._cache.erase(path)
        DirAccess.remove_absolute(path)
    ResourceLoader.remove_resource_format_loader(slow)


# A slow disk is no fault: loads that keep finishing are waited for, however long all
# of them take together (#735).
func test_slow_loads_that_keep_finishing_are_waited_for():
    TestHelper.finish_model_loads()
    var slow := SlowLoader.new()
    slow.load_msec = 100
    ResourceLoader.add_resource_format_loader(slow, true)
    var paths := _slow_paths(range(12))
    var start := Time.get_ticks_msec()
    BatchLoader.preload_batch(paths)
    var stuck := TestHelper.drive_model_loads(1000)
    var took := Time.get_ticks_msec() - start
    TestHelper.assert_true(took > 1000, "setup: together they take longer than one may")
    TestHelper.assert_eq(stuck, [] as Array[String], "none of them counts as stuck")
    for path in paths:
        TestHelper.assert_true(BatchLoader.is_loaded(path), "%s is loaded" % path.get_file())
    _stop_slow_loads(slow, paths)


func test_a_stuck_load_is_not_left_for_the_next_test():
    TestHelper.finish_model_loads()
    var slow := SlowLoader.new()
    ResourceLoader.add_resource_format_loader(slow, true)
    var held := _slow_paths(range(BatchLoader.BATCH_SIZE).map(func(i: int): return "held%d" % i))
    var waiting := _slow_paths(["waiting"])
    slow.held_until = Time.get_ticks_msec() + 10000
    BatchLoader.preload_batch(held + waiting)
    TestHelper.assert_eq(TestHelper.drive_model_loads(200), held, "the loads that hang are named")
    for path in held + waiting:
        TestHelper.assert_true(not BatchLoader.is_pending(path), "%s is dropped" % path.get_file())

    slow.held_until = 0
    BatchLoader.preload_batch(held + waiting)
    TestHelper.assert_eq(
        TestHelper.drive_model_loads(5000), [] as Array[String], "they can be requested again"
    )
    for path in held + waiting:
        TestHelper.assert_true(BatchLoader.is_loaded(path), "%s is loaded" % path.get_file())
    _stop_slow_loads(slow, held + waiting)
