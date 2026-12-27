# The first vehicle at a shared destination keeps the cell (#644)

## Why

Vehicles that reach one cell together each take the other for an obstacle. All leave, pick the same next cell, and it starts again. Two harvesters sent to one crystal can drive around as a pair without end.

## What Changes

- A unit at its destination no longer leaves it for another one that is still on its way to the same cell.

## Capabilities

### Modified Capabilities

- `movement-controller`: when a unit at its destination makes way.

## Impact

- Code: `MovementController`, the arrival check while moving and while waiting. The search for a free cell and the occupancy query stay as they are.
