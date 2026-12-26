# Design

## Node type

`Object.set_script` refuses a script whose native base the object does not inherit. It reports an engine error and `get_script()` still returns the script, so neither a null check nor `has_node` finds the fault. The regression test therefore compares each node's class with `Script.get_instance_base_type()`. It walks every entity in the catalogue and requires that each `*_COMPONENT_SCRIPT` constant of the factory was reached, so a new component is covered without editing the test. All other components already match.

Replacing `Node.new()` + `set_script()` by `SCRIPT.new()` in all 24 functions would rule the fault out by construction. That is a refactor of code that works, so it is left out.

## Aim once per tick, by socket

`_aim_turrets` runs once per engaged tick, in and out of range, over the sockets of the `TurretComponent`, and stores which are aimed. Channels read that result. The alternative, a "stepped this frame" guard inside `slew`, fixes only the shared socket and breaks callers that step it several times in one frame.

The body turns before the sockets aim, as before.

## Order of the components

`configure()` runs for every child after all are added, so `TurretComponent` does not depend on its place relative to `CombatComponent` or `ArtComponent`: combat resolves it lazily, and the renderer looks it up in the deferred registration.
