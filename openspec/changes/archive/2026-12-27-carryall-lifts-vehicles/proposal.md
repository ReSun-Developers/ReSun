# The Carryall lifts, carries and drops vehicles (#582)

## Why

`EntityData.carryall` was read nowhere. The Carryall was an aircraft that could not do its one job. It did not fly either: units with the `Fly` locomotor looked for a path on the ground and drove around every obstacle, although the `locomotor` spec says they never walk.

## What Changes

- Aircraft fly. They go straight at their target at their flight level, over everything, and come down on a free cell with firm ground. In the air they block no cell. This holds for every type with the `Fly` locomotor.
- An empty Carryall that is ordered onto an own or allied vehicle picks it up. The vehicle waits for it, hangs below it and is out of play until it is set down.
- A loaded Carryall that is ordered to the ground sets the vehicle down there, or on the nearest cell that has room for it. Without such a cell the load stays on the hook.
- Shot down, it takes its load along.
- The Carryall refuses orders to ground that was never explored.

## Capabilities

### New Capabilities

- `carryall`: lifting, carrying and setting down.

### Modified Capabilities

- `locomotor`: flight and landing of the `Fly` locomotor.
- `order-system`: destinations a unit type refuses.

## Impact

- Code: `CarryallComponent.gd` (new). `MovementController.gd` gets a block for flight at its end and three hooks. Small additions in `CombatComponent`, `SelectionManager`, `UnitOrderGenerator`, `MouseHandler`, `CursorState`, `TransportComponent`, `VisionComponent`.
- Data: `EntityData.cargo_offset`, `EntityData.move_to_shroud`, `Locomotor.landing_locomotor`. `EntityData.flight_level`, `EntityData.carryall` and `GlobalRules.flight_level` have a reader now.
- Out of scope (#267): weapons and ammo of aircraft, helipads, build menu and cost of the Carryall, its lift sounds, a crash.
