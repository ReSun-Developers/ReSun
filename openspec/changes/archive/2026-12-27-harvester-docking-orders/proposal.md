# Orders, eviction and a blocked dock (#565)

## Why

Three cases where a harvester did the wrong thing while its refinery was fine:

1. An order to another refinery was ignored while the harvester was docking.
2. The dock evicted a harvester that needed more than 5 s to arrive, about 7 cells. A partly loaded one then went to a field, even when the player had sent it to the refinery.
3. With five or more harvesters at one refinery and no field, an empty one could stay on the dock cell for good.

## What Changes

- An order to another refinery cancels the current dock. An order to the same one changes nothing.
- The 5 s count from the last progress, not from the start of the approach.
- Waiting and finished harvesters stay off the exits of the dock, on cells that can never close a ring or a passage.
- A harvester that finds an own idle unit on the dock cell sends it away and tries again.

## Impact

- Code: `DockClientComponent.gd`, `DockHostComponent.gd`, `HarvestComponent.gd`, `Pathfinder.gd` (`can_step`), `MovementController.gd` (`get_locomotor_data`).
- A harvester that comes from far away holds the slot for its whole way, as in the original.
- `test_harvester_lost_refinery.gd` expected an eviction on the way as part of its setup. It now expects none.
