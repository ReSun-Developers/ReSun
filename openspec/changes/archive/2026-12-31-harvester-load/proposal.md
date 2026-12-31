# Harvesters show how much they carry (#742)

## Why

The tiberium behind the windows of a harvester is painted on. Nobody can see whether an enemy harvester is worth a shot, or how long the own one still needs.

## What Changes

- The tiberium is a part of the model that sinks as the hold gets empty. It rises while the harvester harvests and falls while it unloads. This works for tiberium harvesters and the weed eater.
- A model marks the part by the name of the object or bone, `load__` and the way from full to empty in millimetres. It is modelled full.
- The container that the refinery takes off a harvester shows the same level all the time, so nothing jumps when one model takes over from the other.
- Models without the mark look as before.

The level goes to the shader in the free third value of the instance colour that track belts brought in (#743). The way of each vertex goes into the free third value of the vertex channel.

## Decisions

- **Height, not a clip.** A clip per unit that is posed by the load would have to run at the same time as `move`. The unit shader plays one clip at a time, and the level has to get there in either case.
- **The colour does not follow the kind of tiberium.** The crystals keep what is painted on the model, green for tiberium. A colour per unit would need work in the fragment shader for every pixel of every unit with a load, crystals painted in grey, and a rule for mixed loads. The fourth value of the instance colour is still free for it.
- **A unit in fog keeps the load that it was last seen with**, like its place and its colour.

## Impact

- Code: `MovingParts.gd`, `UnitMeshRenderer.set_load()`, `ArtComponent.gd`, `ContainerTransfer.gd`, new `LoadPart.gd` for the container, the shader include of the moving parts.
- `HarvestComponent.set_cargo()` now also emits `TransportComponent.cargo_changed`.
- No model has the mark yet.
