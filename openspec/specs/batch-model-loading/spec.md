## ADDED Requirements

### Requirement: BatchLoader manages batched async model loading
`BatchLoader` SHALL be an autoload singleton that coordinates model loading across the application. It SHALL maintain a queue of model paths, fire `ResourceLoader.load_threaded_request()` in controlled batches, poll for completion, and signal for each path whether its model is available or could not be loaded.

#### Scenario: Batch preload fires requests in controlled batch size
- **WHEN** `BatchLoader.preload_batch(paths)` is called with N paths
- **THEN** it SHALL fire up to `BATCH_SIZE` concurrent `load_threaded_request()` calls and hold the remaining paths in a queue until prior requests complete

#### Scenario: Urgent paths
- **WHEN** `preload_batch(paths, true)` is called while other paths are queued
- **THEN** these paths SHALL be loaded before the queued ones, and a path that was queued already SHALL NOT be loaded twice

#### Scenario: Model becomes available after batch load completes
- **WHEN** a threaded load for a model path reports `THREAD_LOAD_LOADED`
- **THEN** `BatchLoader` SHALL store the `PackedScene` in its cache, emit `model_loaded(path)`, and fire the next queued request

#### Scenario: Batch load fails for a path
- **WHEN** a path does not exist, its threaded load fails, or the resource is not a `PackedScene`
- **THEN** `BatchLoader` SHALL emit `model_failed(path)`, write a warning the first time, and continue with the other paths

#### Scenario: Failed path is requested again
- **WHEN** a path failed, its file is repaired, and the path is requested again
- **THEN** `BatchLoader` SHALL load it and emit `model_loaded(path)`

#### Scenario: Batch completes all paths
- **WHEN** all queued and in-flight requests are resolved
- **THEN** `BatchLoader` SHALL emit `batch_complete` and stop `_process()` polling

#### Scenario: Idle cost when no loads are in flight
- **WHEN** `BatchLoader` has no queued or in-flight requests
- **THEN** `_process()` SHALL NOT be called (disabled via `set_process(false)`)

### Requirement: BatchLoader provides cache access for consumers
`BatchLoader` SHALL expose its loaded model cache to other components via `is_loaded(path)` and `get_scene(path)` methods. It SHALL also expose `is_in_flight(path)` so consumers can distinguish between "not requested" and "currently loading".

#### Scenario: Consumer checks if model is cached
- **WHEN** a consumer calls `BatchLoader.is_loaded(path)` for a path that has been loaded
- **THEN** it SHALL return `true`

#### Scenario: Consumer retrieves cached model
- **WHEN** a consumer calls `BatchLoader.get_scene(path)` for a cached path
- **THEN** it SHALL return the `PackedScene` (or `null` if not cached)

#### Scenario: Consumer checks if model is in-flight
- **WHEN** a consumer calls `BatchLoader.is_in_flight(path)` for a path with an active request
- **THEN** it SHALL return `true`

### Requirement: MapLoader pre-warms BatchLoader before entity creation
`MapLoader.load_map_into()` SHALL pass all models of the map's entities (see "One list of the models of an entity") to `BatchLoader.preload_batch()` before the entity creation loop.

#### Scenario: Map load pre-warms models
- **WHEN** `load_map_into()` parses a map JSON
- **THEN** the models of its entities, and of what they deploy or undeploy into, SHALL be requested before any entity is created

#### Scenario: Map with no models
- **WHEN** a map has no entities with a model
- **THEN** no load is started

### Requirement: MapEditor pre-warms all entity models on startup
`MapEditor._ready()` SHALL pass all models of every entity in `EntityFactory` to `BatchLoader.preload_batch()`.

#### Scenario: Editor startup pre-warms all models
- **WHEN** the MapEditor scene is loaded
- **THEN** the models of all entities SHALL be requested

### Requirement: Sidebar pre-warms models on prerequisite change
`Sidebar` SHALL pass all models of everything the player can build to `BatchLoader.preload_batch()` when it is ready and whenever `PrerequisiteSystem.prerequisites_changed` fires. This SHALL cover every tab, not only the open one.

#### Scenario: Prerequisite change pre-warms new items
- **WHEN** `prerequisites_changed` fires and a new structure becomes available while the infantry tab is open
- **THEN** its body, damaged body, turrets, clips, and the models of what it deploys or undeploys into SHALL be requested

#### Scenario: Initial sidebar load pre-warms available items
- **WHEN** `Sidebar._ready()` completes setup
- **THEN** the models of all initially available items SHALL be requested

### Requirement: One list of the models of an entity
`EntityModels` SHALL be the only place that decides which model files an entity can show: its body, its damaged body (structures only), the model of each socket, each clip with a model of its own, the damaged variant of each clip whose role can show one, and the same for what it deploys or undeploys into. Each path SHALL be resolved for the active theater and listed once. Everything that loads models ahead of time SHALL use this list.

#### Scenario: Structure with every kind of model
- **WHEN** a structure has a damaged body, a clip with a damaged variant, and two sockets with the same turret model
- **THEN** the list SHALL hold all five files once each

#### Scenario: Building placed after the batch
- **WHEN** the listed models have loaded and the structure is placed and then damaged
- **THEN** its body, turrets, clips and damaged body SHALL be shown without another load
