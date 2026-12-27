# Gates open for friendly units (#571)

## Why

A gate is a plain structure. Nothing opens it, so a base closed off with walls and a gate locks in its own units.

## What Changes

- A structure with `EntityData.gate` lets units of its owner and allies through. Their paths may lead through it while it is closed, at no extra cost.
- A unit waits in front of a gate that is not open and makes it open. The gate stays open while anything stands in it and closes after a delay.
- For all other units a gate is a wall, except while it stands open.
- Travel time and close delay are data. The defaults are the original values.
- `ArtComponent` plays the clip with the role `GATE`, holds its end poses, and swaps the barrier to its damaged model together with the body.

## Capabilities

### New Capabilities

- `gates`: who may pass, how a unit waits, when the gate opens and closes.

### Modified Capabilities

- `art-component`: the `GATE` clip; the damaged swap covers it.

## Impact

- Code: new `GateComponent.gd`; a gate registry in `SpatialHash`; a waiting state in `MovementController`; three fields in `EntityData`.
- Data: `gate = true` for the four gates of the TS content.
- Out of scope: the gate sounds (there are no audio files or rules for them yet), placing a gate over walls, wall pieces that join a gate, units that shoot an enemy gate that is in the way.
