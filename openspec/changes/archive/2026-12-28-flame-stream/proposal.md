# Flame weapons burn everybody in their fire (#672)

## Why

The Devil's Tongue does 1 damage per shot. Its real damage is done by the flames of its shot, which do not exist. This is the last of three steps, after railguns and sonic weapons.

## What Changes

- A shot of a weapon with `use_fire_particles` is a stream of eight flames in 30 ticks. They fly to the target and some way beyond it, and do `ambient_damage` every third tick to everybody in the cell they are in, except the shooter.
- The fire is drawn from the nozzle on by `BeamRenderer`.
- `fireballlauncher.tres`: range 4.25 instead of 4 and `burst` 2, as in the original.

## Capabilities

### New Capabilities

- `flame-weapon`: flames, damage, timing and look of flame weapons.

### Modified Capabilities

- `combat-firing`: a rank does not shorten the reload of flame weapons.

## Impact

- Code: `FlameStream.gd` (new), `CombatComponent.gd`, `BeamRenderer.gd`, `Beam.gdshader`, `FxSystem.gd`, `WeaponData.gd`. Data: `fireballlauncher.tres`.
