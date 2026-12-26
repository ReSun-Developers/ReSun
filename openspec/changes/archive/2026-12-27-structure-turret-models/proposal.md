# Real turret models on structures (#552)

## Why

`SocketData.model_path` names a turret model, but only instanced units use it. A structure always draws a box, or nothing if the socket has no `placeholder_size`. That box is also outside everything the body does: it has no owner colour, stays the same in a blackout, and is missing from the fog ghost.

## What Changes

- A structure draws the model of each socket, and falls back to the box as units do.
- The turret becomes a part of the body on display. It gets owner colour, blackout, lights, damaged-body swap, fog ghost and the hiding behind a `BUILDUP` clip from the code that already does this for the body.
- The ghost's turret keeps its last seen yaw.
- A structure's turret at rest no longer runs per physics tick.
- **Changed:** the placeholder box has the owner's colour, as on units. Before it was white.
- **Changed:** a structure whose body has not loaded shows no turret yet. Before the box stood there alone.

## Capabilities

### Modified Capabilities

- `turrets`: structure turret rendering; `model_path` is no longer reserved.
- `fog-rendering`: structure ghosts include the turret.

## Impact

- Code: `ArtComponent.gd` draws the sockets of structures, `TurretComponent.gd` only owns the yaw, `SocketData.gd` has the pose. `ArtComponent.cover_changed` and `is_covered()` are gone; only the turret used them.
- Instanced units do not change.
- Out of scope: new art, animation inside a turret model (#437), barrel pitch (#406), defence weapons (#245), a damaged variant of a turret.
