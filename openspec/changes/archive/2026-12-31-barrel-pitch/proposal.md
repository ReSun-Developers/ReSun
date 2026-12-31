# Turret barrels that tilt up and down (#406)

## Why

A turret could only turn. Its barrel stayed level when the target was in the air or on another height, and the shot left a barrel that pointed somewhere else. In the original the barrels of vehicles and of turrets with a separate barrel tilt. The new model of the Nod Laser Turret needs it first; SAM and AA guns and vehicles follow.

## What Changes

- `SocketData` can let its barrel tilt: `pitch_free`, the joint `pitch_pivot`, and `min_pitch`, `max_pitch`, `rest_pitch` in degrees. The default is off, and then nothing changes.
- `TurretComponent` owns the pitch next to the yaw. Combat aims it, shots wait for it, and the muzzle follows it. Projectiles, beams, flames and muzzle flashes start at the tip of the tilted barrel.
- A turret model marks the part that tilts with an object named `barrel__pitch`. It stays one file with one material.
- `TurretComponent.yaw_changed` is now `aim_changed`.

## Decisions

- **One model with a named part, not two models.** Base and barrel share a material, and one file is loaded, resolved for the theater and swapped. Units draw the barrel as a second instance next to the base. That needs no shader and no data per instance, and fog, factory exits and region changes work because it is one more socket instance.
- **The joint is in the art data, not only in the model.** Aiming and shots must not depend on whether a model is loaded, as for muzzles. A test keeps the two the same.
- **Limits do not stop a weapon.** The angle never decides whether a turret can fire. According to modders the barrels of the original had no limits at all, and came off their bodies when a target was too close; the limits prevent that.
- **Straight at the target.** Lobbed shots do not raise the barrel yet (`FireAngle` in the original).

## Impact

- Code: `SocketData.gd`, `TurretComponent.gd`, `CombatComponent.gd`, `WeaponMuzzle.gd`, `ArtComponent.gd`, `UnitMeshRenderer.gd`, `ModelBaker.gd`, `UnitBakeQueue.gd`, new `TurretBarrel.gd`.
- One more draw call per map region for each unit type with such a turret, none for others.
- Out of scope: recoil, and the models. No shipped art uses the flag yet.
