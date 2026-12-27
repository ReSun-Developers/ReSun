# Units leaving a factory are hidden by its hall and door (#658)

## Why

A finished unit stands in the factory from the moment it is spawned. Whatever of it is higher than the hall or reaches past the closed door shows through the building: the head of the Titan, the upper half of the Mammoth Mk. II, long guns.

In the original the unit appears when the door starts to open, and is drawn after the building and before the door. Depth values of the building sprite hide what is behind it. The door closes when the unit has left.

## What Changes

- While a unit leaves a factory with a door, the parts of it that are above the ceiling of the hall, or that the door still covers, are not drawn.
- The cut is measured on the factory's door model. `ArtData.exit_edge` overrides it.
- The bracket and the health bar appear when the unit comes out.
- A cut unit has a shader variant and MultiMesh buckets of its own. Other units keep their shader and their buckets.

## Capabilities

### New Capabilities

- `factory-exit-clip`: what of a unit is hidden, from when to when, and where the cut lies.

## Impact

- Code: new `ExitClip.gd`, `ExitClipMesh.gd` and two shader variants; two functions in `UnitMeshRenderer`; one line each in `ArtComponent` and `SelectionOverlay`; one field in `ArtData`.
- Out of scope: the exit of infantry through a wall (#651), effects at a unit that is still inside, ghosts of factories in the fog.
