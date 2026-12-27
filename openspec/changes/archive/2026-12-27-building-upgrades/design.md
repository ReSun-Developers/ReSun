# Design

## The host takes the upgrade in

An upgrade is not an entity. `UpgradeHostComponent` keeps a list of the installed `EntityData`. In the original the upgrade's building object is deleted as well and the host keeps its type.

The alternative is a second structure on the same cells. It would need exceptions in cell occupancy, selection, targeting, sale, the building count, the triggers and the fog, and it would have to follow its host in each of them.

## Which host

`powers_up_building` names the host. `upgrade_slots` on the host is the original's `Upgrades`.

The original also has `PowersUpToLevel`. A value of -1 means "as long as there is room". The weapons of the tower have 1, 2 and 3, which means "only on a tower without any upgrade", and the tower has no `Upgrades`. One slot gives the same result, so there is no field for the level.

## Weapon

The first upgrade with weapons arms the host. `EntityFactory.replace_weapons` removes the combat, guard and turret components and attaches new ones from the upgrade's data, whose sockets are moved to the slot. Combat and turret then need no knowledge of upgrades. The turret turns at the host's speed, as in the original.

Only the host's `powered` decides whether low power silences the weapon. The original ignores `Powered=yes` on the SAM upgrade. The tower does not need power, so its weapons keep firing.

## Visuals

The upgrade's model is a child of the host's body, like a turret. Owner colour, blackout, the damaged body and the fog ghost then work without further code. A change under fog is drawn when the ghost is released.

An `IDLE` body clip in the upgrade's art names an animation inside its model, which then loops. The loop runs on a copy, because all instances share the imported animation.

## Pointer

The pointer ray is tested against the boxes of the structures (footprint and height) before the ground. The top of a tower covers ground that is some cells behind it, and the player clicks on the tower.

## Power

`PowerGrid` stored power and owner at registration. It now updates the entry when either changes. The structure is not unregistered in between, so the grid does not flicker.

## Sources

- Original rules: `rules.ini` (`GAPOWRUP`, `GAVULC`, `GAROCK`, `GACSAM`, `GACTWR`, `GAPOWR`).
- ModEnc: <https://modenc.renegadeprojects.com/PowersUpBuilding>, <https://modenc.renegadeprojects.com/PowersUpToLevel>, <https://modenc.renegadeprojects.com/Upgrades>
- OpenTS, a reconstruction of the original's code, for the placement check, repair, sale order, weapon and power.
