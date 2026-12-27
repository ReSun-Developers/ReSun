# Shots start at the muzzle (#326)

## Why

`ArtData` has fields for the fire offsets of the original (`PrimaryFireFLH`, `SecondaryFireFLH`, barrel length), but no entity sets them and no script reads them. Body-mounted weapons fire from the unit's feet. The only offset in use is one on the minigun, shared by every unit that carries it. A weapon on a socket fires straight in front of the pivot, so a turret whose barrel is beside or above the pivot (Titan, Mammoth Tank, Hover MLRS) fires from the wrong place.

## What the original does

- FLH is forward, left, height in leptons. It turns with the turret, or with the body of a unit without one. The barrel length comes on top of it, along the barrel.
- Every second shot of a burst has the lateral part negated, so twin barrels fire in turn.
- The Obelisk has a pixel offset instead (`PrimaryFirePixelOffset=11,-26`).

## What Changes

- `WeaponMuzzle.resolve` is the one place that works out the muzzle, for projectiles, muzzle effects and later beams.
- A weapon on a socket uses the socket: pivot, barrel length and the new `SocketData.muzzle_offset`. Any other weapon uses the fire offset of its slot in `ArtData`.
- A weapon with `burst` > 1 changes the side with every attack. ReSun fires one shot per attack so far.
- Fire offsets are in world units and engine axes, like all other positions in `ArtData`.
- The art of all armed entities has the values of the original ART.INI. `burst` of the Hover MLRS missile and the Mammoth Tusk is 2, as in RULES.INI; nothing but the side reads it.
- **Removed:** `WeaponData.fire_offset`, `WeaponData.barrel_length` and `ArtData.barrel_length`. They would be a second source for the same point.
- A laser fence stops a shot whose muzzle reaches over it.

## Capabilities

### Modified Capabilities

- `turrets`: muzzle offset of a socket.
- `combat-firing`: muzzle of a shot.
- `projectile-runtime`: muzzle beyond an energy barrier.

## Impact

- Code: `WeaponMuzzle.gd` (new), `CombatComponent.gd`, `ProjectileController.gd`, `TurretComponent.gd`, `ArtData.gd`, `SocketData.gd`, `WeaponData.gd`. Data: 34 art files, 3 weapons.
- Damage, range checks and rearm time stay as they are.
- Out of scope: barrel pitch (#406), several shots per attack, sockets for more turrets.
