# Bake unit models before they first appear (#554)

## Why

`ModelBaker` bakes a model in the frame in which the first unit of its type appears. That takes about 15 ms for a small static model and 25 to 60 ms for an animated one, and several types can appear together.

## What Changes

- Every unit model that `BatchLoader` has loaded ahead of time is baked ahead of time.
- The bake has three steps. The middle one is over 90% of the work and runs on a worker thread.
- The other two run on the main thread, for at most one model per frame.
- A unit that appears before its model's turn is baked at once, as before.

## Decisions

- **Not the whole bake on a thread.** Reading a mesh back and creating meshes, textures and materials go through the RenderingServer, which runs on the main thread in this project, and the shared team-colour materials are plain static dictionaries. The middle step uses only the job's own arrays and its own copy of the model, which is not in the scene tree.
- **No waiting.** A unit that appears while the worker bakes its model does not wait for the worker. It bakes again on the main thread, and the queue drops the worker's result. Waiting could block the main thread behind the model loads that share the worker pool.
- **The hook is `BatchLoader.model_loaded`.** Whoever loads models ahead of time gets the bake without further calls, and nothing is baked that was not loaded. The queue asks `EntityFactory` which units show the model, because body clips are part of the bake.

## Impact

- Code: `UnitBakeQueue.gd` (new, a child of `UnitMeshRenderer`), `ModelBaker.gd`, `UnitClipSet.gd`.
- The map editor loads every model, so it bakes every unit model too. A game started from it finds them ready.
- Out of scope: units that a map places at its start. They are created before their models are loaded, so each appears in the frame its model arrives and is baked then.
