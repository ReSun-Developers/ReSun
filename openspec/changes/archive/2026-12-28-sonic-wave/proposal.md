# Sonic waves hurt everybody below them (#672)

## Why

The Disruptor does 1 damage per shot. Its real damage, `AmbientDamage=3` in every tick of its wave, is read by no script. This is the second of three steps; railguns came first, flame weapons follow.

## What Changes

- A shot of a weapon with `is_sonic` is a wave: it grows to the target within 20 ticks, stays there, and is gone after 100. In every tick it does `ambient_damage` to everybody in the cells below it, except the shooter. It follows the turret and the target.
- It is drawn as a flat blue-green rectangle with ripples that run along it, by a `BeamRenderer` of its own.
- `EntityData.type_immune` (TS `TypeImmune`): no damage from the own kind of the same player. Disruptor and Devil's Tongue have it.
- `soniczap.tres`: range 6 instead of 5, as in the original.

## Capabilities

### New Capabilities

- `sonic-weapon`: wave, damage, timing and look of sonic weapons.

### Modified Capabilities

- `weapon-detonation`: immunity to the own kind.
- `combat-firing`: a rank does not shorten the reload of railguns and sonic weapons.

## Impact

- Code: `SonicWave.gd` (new), `CombatComponent.gd`, `WeaponDetonation.gd`, `HealthComponent.gd`, `SpatialHash.gd`, `BeamRenderer.gd`, `SonicWave.gdshader` (new), `FxSystem.gd`, `EntityData.gd`, `StatsComponent.gd`. Data: `soniczap.tres`, `gdi_disruptor.tres`, `nod_devils_tongue.tres`.
