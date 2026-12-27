# The container clip of the refinery and the charge clip of a weapon (#583)

## Why

The new refineries have a clamp that takes the container off the harvester, and nothing in the code can move it. The Obelisk of Light is marked as a weapon that charges, but it fires at once.

## What Changes

- While a harvester unloads, the refinery's `PRE_PRODUCTION` clip carries its container inside and back, and the harvester is drawn without it.
- `EntityData.unloading_class` names the entity whose model a harvester shows during that time.
- `UnitMeshRenderer.set_body()` changes the model of a unit in the same frame. A unit in fog keeps its last known one.
- `WeaponData.charge_ticks` and `charge_sound`: a weapon with `requires_charge` charges before every shot. The `CHARGE` clip shows it.
- `damaged_model_path` works for `PRE_PRODUCTION` and `CHARGE` clips too.
- The Obelisk of Light gets its charge time, its charge sound and its power demand from the original.

## Impact

- Code: `ContainerTransfer.gd` (new), `DockUnloadComponent.gd`, `ArtComponent.gd`, `UnitMeshRenderer.gd`, `EntityModels.gd`, `CombatComponent.gd`, `AnimClipData.gd`, `EntityData.gd`, `WeaponData.gd`.
- Data: both harvesters, `laserfire.tres`, `nod_obelisk_of_light.tres`, `obelpowr.tres`.
- Out of scope: the models themselves, and a charge clip for the Obelisk.
