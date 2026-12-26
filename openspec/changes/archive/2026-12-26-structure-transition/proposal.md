# Proposal

## Why

A deploying MCV is replaced by a complete construction yard in one frame, and a yard that packs up or is sold disappears in one frame. Tiberian Sun plays the structure's build-up animation forward for a deploy and backward for an undeploy and a sale. The clip role `DEPLOY` exists since #38, but nothing plays it, because the swap has no time window (#438).

## What Changes

- A structure whose art has a `DEPLOY` clip gets a **structure transition**: it unfolds after a deploy and folds up before an undeploy or a sale.
- The transition lasts `GlobalRules.buildup_time`, counted in `MatchClock` ticks. The clip is stretched to that time.
- While it unfolds, the structure is on the map, reserves its cells and can be destroyed, but gives no tech, power, radar or production.
- While it folds up, it stays a normal, destructible structure. The refund, the removal from tech and trigger counts, and the swap to the unit happen once, at the end.
- In both directions it does not fire, releases no unit, and refuses a sale or an undeploy.
- A structure without a `DEPLOY` clip behaves as before. No shipped art has one yet.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deploy-undeploy`: the structure transition.
- `building-manager`: sale and registration of a structure with a transition.
- `art-component`: the `DEPLOY` clip; it shares the hide-and-reveal logic with `BUILDUP`.
- `entity-factory`: the `opening` placement key.
- `factory-component`, `power-grid`, `radar`: a structure joins when it is unfolded.
- `fog-rendering`: a ghost does not show that its structure folds up.

## Impact

- Code: new `StructureTransitionComponent.gd`; `ArtComponent`, `BuildingManager`, `DeployComponent`, `EntityFactory`, `FactoryComponent`, `ProductionManager`, `PowerGrid`, `RadarSystem`, `CombatComponent`, `TurretComponent`, `SellOrderGenerator`.
- Out of scope: the `GATE`, `CHARGE`, `SPECIAL` and `POWER_UP` roles, new art, sounds, survivors on a sale.
