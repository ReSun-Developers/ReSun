# Proposal

## Why

A deploying MCV is replaced by a complete construction yard in one frame, and a yard that packs up or is sold disappears in one frame. Tiberian Sun plays the structure's build-up animation forward for a deploy and backward for an undeploy and a sale. Here only the placement plays the buildup clip. The other three have no time window in which it could play (#438).

## What Changes

- **Placement** does not change: the `BUILDUP` clip plays if there is one, and the building is paid for and usable from the moment it is placed.
- A deploy, undeploy or sale gets a **structure transition**: the structure unfolds after a deploy and folds up before an undeploy or a sale, with the same `BUILDUP` clip forward or backward.
- The transition lasts as long as the clip at its own `speed_scale`, in whole `MatchClock` ticks.
- **Changed:** a deploy without a clip is no longer instant. The structure shows its normal look and is usable after `GlobalRules.clipless_deploy_time` (new, 0.5 s). An undeploy and a sale without a clip stay instant.
- While it unfolds, the structure is on the map, reserves its cells and can be destroyed, but gives no tech, power, radar or production.
- While it folds up, it stays a normal, destructible structure. The refund, the removal from tech and trigger counts, and the swap to the unit happen once, at the end.
- In both directions it does not fire, releases no unit, and refuses a sale or an undeploy.
- No shipped art has a `BUILDUP` clip yet, so today only the 0.5 s after a deploy is noticeable. The `DEPLOY` role stays unused.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deploy-undeploy`: the structure transition.
- `building-manager`: sale and registration of a structure with a transition.
- `art-component`: the `BUILDUP` clip also plays during a transition.
- `entity-factory`: the `opening` placement key.
- `global-rules`: `clipless_deploy_time`.
- `factory-component`, `power-grid`, `radar`: a structure joins when it is unfolded.
- `fog-rendering`: a ghost does not show that its structure folds up.

## Impact

- Code: new `StructureTransitionComponent.gd` and `GlobalRules.clipless_deploy_time`; `ArtComponent`, `BuildingManager`, `DeployComponent`, `EntityFactory`, `FactoryComponent`, `ProductionManager`, `PowerGrid`, `RadarSystem`, `CombatComponent`, `TurretComponent`, `SellOrderGenerator`.
- Out of scope: the `GATE`, `CHARGE`, `SPECIAL` and `POWER_UP` roles, new art, sounds, survivors on a sale.
