# Effects end with their match (#707)

## Why

`FxSystem` kept its effects when a match replaced another one. The old World root had freed their nodes, and the list still held them. From the first frame on, `FxSystem._process` ended with a script error, so no effect of the new match was ever freed. The same mistake, a freed object in a typed variable, showed up in two more places of a normal match: a new unit on the cell of a unit that just died, and a unit that a laser fence or broken ice kills after its last attacker is gone.

## What Changes

- `FxSystem.reset_for_match()` ends all effects. `MissionBoot` calls it before the old World root leaves the tree.
- `FxSystem` drops an effect whose node somebody else has freed.
- `SpatialHash` forgets a unit as soon as it leaves the scene tree, not only at the next rebuild.
- `HealthComponent.kill()` reports no killer when the last attacker is gone.

## Impact

- Code: `FxSystem.gd`, `MissionBoot.gd`, `SpatialHash.gd`, `HealthComponent.gd`.
