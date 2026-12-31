class_name UnitBakeQueue extends Node

## Bakes unit models before their first unit appears: every model that BatchLoader
## has loaded ahead of time (map, sidebar) and that a unit of the active game shows.
## The expensive middle part of a bake runs on a worker thread. The rest runs here,
## for at most one model per frame. A unit that appears before its model's turn bakes
## it at once (see UnitMeshRenderer.register), and the queue then skips the model.

## Models to bake: {path, is_remappable, clips, part, key}.
var _queue: Array[Dictionary] = []
var _job: ModelBaker.Job = null
var _task: int = -1


func _ready() -> void:
    set_process(false)
    BatchLoader.model_loaded.connect(_on_model_loaded)


func _exit_tree() -> void:
    _queue.clear()
    if _job:
        _finish_job()


func _process(_delta: float) -> void:
    if _job:
        if WorkerThreadPool.is_task_completed(_task):
            _finish_job()
        return
    while not _queue.is_empty():
        var bake: Dictionary = _queue.pop_front()
        if ModelBaker.is_baked(bake["key"]):
            continue
        _job = ModelBaker.start_model(
            bake["path"], bake["is_remappable"], bake["clips"], bake["part"]
        )
        if _job:
            _task = WorkerThreadPool.add_task(ModelBaker.merge_job.bind(_job))
        return
    set_process(false)


func _finish_job() -> void:
    # Also when the task is done: only this gives it back to the pool.
    WorkerThreadPool.wait_for_task_completion(_task)
    ModelBaker.finish_model(_job)
    _job = null


func _on_model_loaded(path: String) -> void:
    var theater := TerrainCatalog.get_active_theater_id()
    for data: EntityData in EntityFactory.get_entities().values():
        var art := data.art_data
        if art == null or not StatsComponent.is_unit_type(data.entity_type):
            continue
        if art.resolve_art_path(art.model_path, theater) == path:
            _add(path, art.is_remappable, art.body_clips())
        for socket in art.sockets:
            if socket and socket.model_path == path:
                for part in TurretBarrel.parts_of(socket):
                    _add(path, art.is_remappable, [], part)


func _add(
    path: String,
    is_remappable: bool,
    clips: Array[AnimClipData] = [],
    part: TurretBarrel.Part = TurretBarrel.Part.ALL,
) -> void:
    var key := ModelBaker.bake_key(path, clips, part)
    if ModelBaker.is_baked(key) or _queue.any(func(b: Dictionary) -> bool: return b["key"] == key):
        return
    var bake: Dictionary = {
        "path": path, "is_remappable": is_remappable, "clips": clips, "part": part, "key": key
    }
    _queue.append(bake)
    set_process(true)
