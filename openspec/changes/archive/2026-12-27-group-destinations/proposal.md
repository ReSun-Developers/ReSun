# Units ordered to one cell settle around it (#648, #649)

## Why

Vehicles that find the ordered cell taken all pick the same next cell, make way there again, and each search starts from the last one. Twenty tanks end up to 8 cells away, fifty up to 16. Units that only pass each other also plan the same path again and again.

A vehicle that gets a stop order while it turns, or stands before a gate, stays where it is, even in the cell of another one.

## What Changes

- A unit does not pick a cell to which another unit is already on its way.
- It always looks around the cell it was ordered to, and takes the nearest one to itself of those that are equally close.
- Only a unit at rest or a building on the path is a reason for a new path, not a unit that passes.
- Units that attack together each look for a free cell within range. Without this, the first two points would send some of them to a cell out of range.
- A stop order in a taken cell sends the unit to the nearest free cell, whatever it was doing.
- A vehicle that is shut in by units at rest, in the cell of another one, leaves over them.

## Capabilities

### Modified Capabilities

- `movement-controller`: how a unit picks its cell at a shared destination, when it plans a new path, and what a stop order does in a taken cell.

## Impact

- Code: `MovementController`, `CombatComponent` (passes target and range to the search), `CellUtil.spiral_nearest_free`, `DeadEnds.has_straight_way` (was private).
- Claims are read from the units on the move. Nothing is stored that has to be released.
