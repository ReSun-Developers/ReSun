# Track belts move with the vehicle (#743)

## Why

Wheels, legs and rotors of a unit move, track belts do not. A tank slides over the ground like a sledge.

## What Changes

- The renderer adds up how far the ground under the left and the right belt of a unit passed by, and the vertex shader moves the texture of the belts by as much.
- A model marks its belts by the name of the object or bone, `belt__` and the length of one repeat of the texture in millimetres. The direction and the scale of the texture come from the mesh when the model is baked.
- Models without the mark are baked and drawn as before.

The way of the state to the shader is described in `design.md`. It also has room for the load of harvesters (#742).

## Impact

- Code: new `MovingParts.gd` and `BeltRuns.gd`, `MovingParts.gdshaderinc` and two shader variants for units without clips; `ModelBaker.gd`, `UnitMeshRenderer.gd`, `TeamColor.gd`, `ExitClipMesh.gd`.
- Docs: authoring contract, glossary.
- No model has the mark yet.
