# The service depot repairs units (#572)

## Why

The GDI service depot can be built, but it does nothing. A damaged unit has no way to use it. Its art will get an arm and floor lights, and nothing in the code can play them.

## What Changes

- A damaged vehicle or aircraft can be ordered onto a service depot of its own player. The depot repairs it step by step for credits, one unit at a time, and sends it off the pad when it is whole.
- `EntityData.unit_repair` marks a building that does this.
- A Carryall can take a unit away from the depot, also in the middle of the repair.
- `ArtComponent.play_clip()` and `rest_clip()` play and end an animation of a clip role by name. The depot uses them for its arm and its floor lights.

## Impact

- Code: `DockRepairComponent.gd`, `RepairClientComponent.gd`, `DepotArm.gd` (new), `ArtComponent.gd`, `DockClientComponent.gd`, `DockHostComponent.gd`, `GuardComponent.gd`, `HarvestComponent.gd`, `CarryallComponent.gd`, `EntityFactory.gd`, `EntityData.gd`, and one line in each place where an order cancels harvesting.
- Data: the depot gets a dock, bib cells and the flag.
- Out of scope: the models of the arm and the lights, depots of allies, selling the unit together with the depot, the voice line for a finished repair.
