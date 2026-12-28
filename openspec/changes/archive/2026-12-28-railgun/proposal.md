# Railguns hit everybody on their line (#672)

## Why

Railgun, sonic and flame weapons have `Damage=0` or `1` and do their real damage with `AmbientDamage`, which no script reads. Measured on main, 300 ticks at 3 cells: the Mammoth Mk. II, the Ghost Stalker, the Disruptor and the Devil's Tongue each do 1 damage per shot, the minimum damage of the rules, and only to their target.

This is the first of three steps: railguns. Sonic and flame weapons follow.

## What Changes

- A shot of a weapon with `is_railgun` hits everybody on the straight line to its target once with `ambient_damage`: units and structures of all players, but not the shooter and not walls.
- It has no projectile. Its core is drawn as a short beam, and a spiral around it stays until the weapon may fire again.
- The Mammoth Mk. II fires one rail per attack, in turn. Both rails together did twice the damage of the original.
- `SpatialHash.get_cell_victims` and `WeaponDetonation.strike` are the shared part for the other two weapons.
- `EntityData.is_wall` marks walls.

## Capabilities

### New Capabilities

- `railgun-weapon`: line, damage, timing and look of railguns.

### Modified Capabilities

- `turrets`: fire mode `ALTERNATE`.
- `weapon-detonation`: direct hit of a beam.
- `spatial-hash`: everybody in a cell.

## Impact

- Code: `RailgunShot.gd` (new), `CombatComponent.gd`, `WeaponDetonation.gd`, `SpatialHash.gd`, `BeamRenderer.gd`, `Beam.gdshader`, `FxSystem.gd`, `WeaponData.gd`, `WeaponMountGroupData.gd`, `EntityData.gd`, `StatsComponent.gd`. Data: `mechrailgun.tres`, `ltrail.tres`, `gdi_mammoth_mk2.tres`, three walls.
- Out of scope: cliffs that collapse, the straying colours of the original's particles.
