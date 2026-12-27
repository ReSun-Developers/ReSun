# Laser weapons draw their beam (#668)

## Why

`WeaponData.is_laser` is set on the weapons of the Obelisk of Light and the laser turret, and no script reads it. The shot hits, but nothing is visible between the tower and its target.

## What the original does

- Core: a line one pixel wide in `LaserInnerColor` for `LaserDuration` ticks, without fading.
- Glow: a wave that brightens only the red part of the picture and gets weaker over about 22 ticks. Its half width is 34 leptons, 44 with `IsBigLaser`.
- Lines in `LaserOuterColor`, changed at random by up to `LaserOuterSpread`, beside the core. They are left out when the colour is black, and it is black for both weapons.
- The beam goes from the muzzle to the middle of the target and does not move after the shot. It is hidden only when both ends are in the fog.

## What Changes

- A shot of a weapon with `is_laser` draws a beam from the muzzle to what it hits, in the frame of the shot.
- `WeaponData` has the fields of the original for it. The two weapons have the original values.
- Core and glow fade out together over `laser_duration` ticks, as the issue asks. The original cuts the core off and lets the glow go on a little.
- `BeamRenderer` draws all beams of a match in one draw call. It knows nothing about lasers, so railguns and sonic weapons can use it.

## Capabilities

### New Capabilities

- `laser-beam`: beam of laser weapons.

## Impact

- Code: `BeamRenderer.gd`, `Beam.gdshader` (new), `FxSystem.gd`, `WeaponData.gd`, `WeaponDetonation.gd`, `ProjectileController.gd`, `CombatComponent.gd`. Data: `laserfire.tres`, `laserfire2.tres`.
- Damage, range and timing stay as they are.
- Out of scope: beams of railguns and sonic weapons.
