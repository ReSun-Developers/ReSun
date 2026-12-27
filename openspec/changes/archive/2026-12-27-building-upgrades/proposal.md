# Building upgrades (#416)

## Why

The component tower's Vulcan cannon, RPG launcher and SAM and the power plant's turbine exist as data, but nothing attaches them to their host. Placed in a match they are structures of their own that float in the air. So they are switched off with `buildable = false`, and a tower has no weapon.

## What Changes

- An upgrade is built from the sidebar like a structure and is placed by clicking a structure of the same owner that takes it. Every other place is refused.
- The host takes the upgrade in. It adds the upgrade's power, carries its weapon and turret, draws its model in a slot, and is repaired completely.
- A sale takes out the newest upgrade first. A destroyed host pays nothing for its upgrades, and a new owner gets them with the host.
- `PowerGrid` follows a structure whose power or owner changes.
- The four GDI upgrades get the cost, tech level, power and prerequisites of the original.
- A map entry can list the upgrades of a structure.
- **Removed:** the unused field `EntityData.upgrades`.

## Capabilities

### New Capabilities

- `building-upgrades`: which host takes an upgrade, and what the upgrade does there.

### Modified Capabilities

- `building-manager`: placement check and sale.
- `build-gate`: what the player has ordered stays in the build list.
- `power-grid`: changes of a registered structure.
- `entity-validation`: an upgrade has no strength of its own.

## Impact

- Code: new `UpgradeHostComponent.gd` and `UpgradeVisual.gd`; changes in `BuildingManager`, `EntityPlacer`, `EntityFactory`, `ArtComponent`, `PowerGrid`, `MapLoader`.
- Art: a host's `power_up1_loc` to `power_up3_loc` are the slots, in world units. The values shipped here fit the placeholder boxes and have to be set again with the real models.
- Out of scope: the plug-ins of the upgrade center (they need superweapons and have no data yet), capture by engineers, power output that falls with health, and computer players that build upgrades.
