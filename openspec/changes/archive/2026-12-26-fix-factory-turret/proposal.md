# Fix turrets on factory-spawned entities (#549)

## Why

`EntityFactory` attaches `TurretComponent.gd`, which extends `Node3D`, to a plain `Node`. The engine rejects the script, so no spawned entity has ever had a working turret. The line dates from the turret system itself (#358). The turret tests build the component by hand and never saw it.

## What Changes

- The factory creates the turret node as `Node3D`.
- Combat aims each `yaw_free` socket once per tick. Until now it aimed per weapon channel, so the Mammoth Mk.II chaingun (a socket without a weapon) turned away from the target, two weapons on one socket turned it at double speed, and a socket in a `STAGGER` burst swung back to rest.
- A structure's turret mesh gets its rest pose when it is built, so a placement preview shows it at the socket.
- A turret holds its yaw while its structure has no power. Combat keeps the target but does not aim, so the idle pass turned the turret back to rest.
- A salvo ends when one of its shots kills the target at once. The next shot had no target and landed on the shooter's own cell.
- The placeholder bodies of the Mammoth Mk.II and the deployed Tick Tank are 0.5 high instead of 1.0. Their sockets sit at 0.5 to 0.7, so the old boxes hid them.

## Impact

- Behaviour that changes in play, all required by the existing specs: the Mammoth's rockets fire before its body has turned and while it drives; the deployed Tick Tank turns its turret before the first shot instead of firing at any bearing at once; shots leave the socket instead of the entity origin. Range, chase and rearm time do not change.
- Code: `EntityFactory.gd`, `CombatComponent.gd`, `TurretComponent.gd`. Data: two art files.
- Out of scope: barrel pitch (#406), structure defence data (#245), sockets for other units.
