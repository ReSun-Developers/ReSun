extends Node

## Centralized batch async model loading.
## Fires ResourceLoader.load_threaded_request() in controlled batches,
## polls completion, and signals when each model is available.

## Emitted when a model path finishes loading and is cached.
signal model_loaded(path: String)
## Emitted when a model path could not be loaded. It can be requested again.
signal model_failed(path: String)
## Emitted when all queued and in-flight requests are resolved.
signal batch_complete

## Max concurrent load_threaded_request() calls.
const BATCH_SIZE: int = 4

## Loaded model scenes (model_path -> PackedScene).
var _cache: Dictionary = {}
## Paths waiting to fire a load request.
var _queue: Array[String] = []
## Paths with active load_threaded_request() calls.
var _in_flight: Dictionary = {}
## Paths that failed and did not load since -> whether report_unavailable() has
## written its error. Each path is reported once, however many entities use it.
var _failed: Dictionary[String, bool] = {}


func _ready() -> void:
    set_process(false)


## Queues every path that is not loaded yet. `urgent` puts them in front of the
## queue, for an entity that already waits for them.
func preload_batch(paths: Array, urgent: bool = false) -> void:
    if paths.is_empty():
        return
    var front := 0
    for path: String in paths:
        if path.is_empty() or _cache.has(path) or _in_flight.has(path):
            continue
        if not ResourceLoader.exists(path):
            _fail(path)
        elif urgent:
            _queue.erase(path)
            _queue.insert(front, path)
            front += 1
        elif path not in _queue:
            _queue.append(path)
    _tick()


func preload_path(path: String) -> void:
    preload_batch([path])


func is_loaded(path: String) -> bool:
    return _cache.has(path)


func get_scene(path: String) -> PackedScene:
    return _cache.get(path) as PackedScene


func is_in_flight(path: String) -> bool:
    return _in_flight.has(path)


## True while `path` is queued or loading: model_loaded or model_failed will follow.
func is_pending(path: String) -> bool:
    return not _cache.has(path) and (_in_flight.has(path) or path in _queue)


## Writes one error for a model that no way of loading could get.
func report_unavailable(path: String) -> void:
    if not _failed.get(path, false):
        push_error("BatchLoader: model cannot be loaded: %s" % path)
    _failed[path] = true


## True after report_unavailable(), until `path` loads after all.
func is_unavailable(path: String) -> bool:
    return _failed.get(path, false)


func _fail(path: String) -> void:
    if not _failed.has(path):
        push_warning("BatchLoader: failed to load model: %s" % path)
        _failed[path] = false
    model_failed.emit(path)


func _tick() -> void:
    # Fire requests up to BATCH_SIZE.
    while _in_flight.size() < BATCH_SIZE and not _queue.is_empty():
        var path: String = _queue.pop_front()
        if _cache.has(path) or _in_flight.has(path):
            continue
        if ResourceLoader.load_threaded_request(path) != OK:
            _fail(path)
            continue
        _in_flight[path] = true

    if _in_flight.is_empty() and _queue.is_empty():
        batch_complete.emit()
        set_process(false)
        return

    set_process(true)


func _process(_delta: float) -> void:
    for path: String in _in_flight.keys():
        var status := ResourceLoader.load_threaded_get_status(path)
        if status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
            continue
        _in_flight.erase(path)
        # Fetched after a failure too: the engine keeps a failed request until then
        # and answers every later request for the path with it.
        var scene := ResourceLoader.load_threaded_get(path) as PackedScene
        if scene == null:
            _fail(path)
            continue
        _failed.erase(path)
        _cache[path] = scene
        model_loaded.emit(path)

    _tick()
