# Design

## The original

Sources: the OpenTS reconstruction (`BuildingClass::Do_MISSION_OPEN`, `Open_Gate`, `UnitClass::Can_Enter_Cell`) and its manual page on walls and gates; ModEnc for `GateCloseDelay`.

- A closed gate of an ally costs a path the same as a free cell. The unit asks it to open when it reaches it and waits until the door is fully open.
- A closed enemy gate is never asked. An enemy gate that stands open can be passed.
- `DeployTime=.044` minutes of 900 frames is the travel time each way, about 40 frames. `GateCloseDelay=.2` is 180 frames.
- The delay counts from the start of the opening, and starts again while anything stands in the footprint of the open gate. A gate that is asked while it closes turns back from where it is.

The project runs its logic at 30 ticks per second, twice the original base, and counts one original frame as one tick, as for weapons and speed.

## A gate stays a building

The cells stay in the set of building cells, so nothing is built, spawned or grown in a gate, open or not. `SpatialHash` also knows which cells belong to a gate. The movement code asks it at the two places where buildings block a unit: the blocked set of a path request, and the check whether a cell is taken.

The blocked set was already made per unit, because crushers and infantry differ. For gates the unit's set loses the cells of the gates it may pass. That costs one check per gate cell and path request, not per unit cell or per searched cell. The A* and the shared terrain cache do not change.

## Waiting

`MovementController` looks half a cell ahead while it moves, so a unit stops in the middle of the cell before the gate. It does this on every step, because a gate can be built or can close after the path was planned. Without gates on the map the check ends at once.

The waiting unit has its own state, `AT_GATE`. `WAIT` means that the destination is taken: it scatters blockers and looks for another destination after a moment, which is wrong here. The unit keeps no reference to the gate. When the gate is sold or destroyed the next look ahead finds none, and the unit goes on.

If the gate does not open for the unit, it was open when the path was planned. The unit plans again and stops if there is no other way.

A unit that has to move aside does not pick a gate cell, because it would keep the gate open.

## Barrier

The gate logic does not wait for a clip and never reads its length. The clip is fitted to the travel time instead, as the original picks its door frame from the share of the travel time. `ArtComponent` sets the pose on every change of state from the travelled share, so a model that loads late, or a gate that turns back, needs no special case. The damaged barrier plays along while it is hidden.
