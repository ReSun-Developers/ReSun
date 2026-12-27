# Finished units leave one after another (#667)

## Why

A factory is busy until its unit has arrived at the rally point. When the unit is destroyed, freed or loaded before that, it never arrives, and the factory gives out no more units for the rest of the match. A unit that is finished meanwhile waits until the player clicks its cameo, even when another factory of the same type is free.

## What Changes

- The exit ends when the unit has left the footprint, or can no longer do so: destroyed, freed, loaded or carried off. The way to the rally point no longer counts.
- A unit that comes to a halt inside is sent out again.
- A unit that gets another order on its way out does not go to the rally point after it.
- Waiting units leave by themselves in the order they were finished, as soon as a factory is free, built or switched on.
- When the primary factory is busy, the unit leaves through another free one.
- Barracks give out one unit at a time as well.

## Impact

- Code: `ExitComponent.gd`, `FactoryComponent.gd`, `ProductionManager.gd`.
- Tests: `test_factory_unit_exit.gd` (new), `test_movement_closed_way.gd`, `test_match_swap.gd`.
- Unchanged: a waiting unit still shows as ready. A left click tries again, a right click cancels it with a full refund.
- Out of scope: the original builds nothing more in a queue while its finished unit waits. ReSun goes on building, as before.
