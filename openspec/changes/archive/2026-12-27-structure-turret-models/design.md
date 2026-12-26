# Design

## The turret is a child of the body

Every state a structure's body can be in is applied to a subtree: `TeamColor.apply` and `ModelLights.set_powered` walk it, `refresh_visual` sets its visibility, `GhostDepot` moves it out of the entity and frees it with a tombstone. A turret node under the body needs no code for any of these.

The alternative is a turret node next to the body, as before. Then each path needs a second call, `GhostDepot` needs a list of visuals per entry, and every later body state has to remember the turret.

What it costs:

- There can be two bodies, intact and damaged. `refresh_visual` moves the turret nodes to the one on display with `Node.reparent(body, false)`. One set of turrets is enough, and a hidden body holds none.
- The pivot is relative to the entity, but a body may have an offset of its own (the placeholder box is raised by half its height). The pose is multiplied by the inverse of the body's transform.
- A turret cannot exist without a body. That is wanted: `FogRenderer` has nothing to freeze for a structure without a body, so a lone turret would show its live aim under fog.

## Yaw

`TurretComponent` stays the only owner of the yaw. For a structure it emits `yaw_changed` when a socket has really turned, and `ArtComponent` poses the node. It ignores the signal while the body is a ghost, and poses all turrets when the ghost is released. `UnitMeshRenderer` still polls units; they emit nothing.

A body that lands under fog goes straight into the ghost depot. Its turrets are created at rest and get the real yaw in `refresh_visual`, which skips ghosts, so the ghost does not tell where the turret aims.

## Idle cost

A structure has no movement target, so at yaw 0 without combat aim there is nothing to do. `TurretComponent` then calls `set_physics_process(false)`, and `slew()`, which combat calls to aim, turns it on again. A powered-down turret that is not at rest stays awake, because it returns to rest once power is back.

## Loading

Turret paths are queued in `BatchLoader` together with the damaged body when a structure is configured. If the scene is not there when the body lands, it is loaded synchronously, like clips and damaged bodies. The path follows the theater suffix rule, like every other model of a structure.

## Sources

- Redot class reference, `Node.reparent`, `Node.set_physics_process` (also: `_physics_process` is enabled automatically before `_ready`): <https://github.com/redot-engine/redot-docs/blob/master/classes/class_node.rst>
- Redot shading language, per-instance uniforms. Owner colour and blackout stay on the mesh instance, so one material per model serves all structures: <https://github.com/redot-engine/redot-docs/blob/master/tutorials/shaders/shader_reference/shading_language.rst>
