# Units stop at a closed way (#596)

## Why

`MovementController` plans the path again when an obstacle appears on it. When it finds no way, the old path stays, and the unit goes on along it into the obstacle. Infantry has a second fault: its path is a straight leg over many cells, and only the end of the leg is checked. It walks through a new building without noticing.

The searches are also expensive. One without a result runs to the limit of the pathfinder, and when a gap closes, a whole group needs one at the same time.

## What Changes

- A unit looks half a cell ahead for a building that was built on its path, and plans again before it.
- Without another way, the order ends and the unit stops on its cell, or beside it when others stand there.
- When units and not a building close the way, the unit waits and looks again ten times, every 0.6 seconds. Then the order ends.
- A new order without a way ends the move before it.
- A search without a way is remembered for a second. Other units with the same way use its result.

## Impact

- Code: `MovementController.gd`, new `DeadEnds.gd`, a counter in `SpatialHash.gd`.
- Tests: `test_movement_closed_way.gd` (new).
- Out of scope: gates (#571), attacking a wall that is in the way.
