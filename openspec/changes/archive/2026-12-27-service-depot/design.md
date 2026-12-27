# Design

- **Original rules.** A step comes every `URepairRate` minutes of 900 frames, rounded up to 15 frames, and adds `RepairStep` health. It costs `RepairPercent` of the price divided by the number of steps, with integer divisions and at least one credit. It is paid before the health is added. Without the credits the unit stays parked and the depot tries again.
- **Time base.** Frames become seconds with `logic_fps`, as for weapons. A step takes half a second.
- **Reuse of the dock.** `DockHostComponent` and `DockClientComponent` keep the slot, the queue and the driving. `DockRepairComponent` takes the place that `DockUnloadComponent` has at a refinery. The depot does not turn the unit.
- **`RepairClientComponent` holds the errand.** The host can give the slot away while a unit is still on its way. The unit then asks again until it is whole or gets another order.
- **Carryall.** A Carryall ordered to a unit ends its errand, so the depot is free before the aircraft arrives. The original refuses a unit that is in contact with a depot. Here the player may take it away, as with a move order.
- **Clips.** An arm is one `SPECIAL` entry whose model holds all its animations. The structure asks for them by name, so an art file needs no new fields. Gameplay never waits for a clip.
