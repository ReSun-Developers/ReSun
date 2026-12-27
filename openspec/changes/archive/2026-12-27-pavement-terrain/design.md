# Design

## Rules of the original

| Rule | Source |
|---|---|
| Cost 75, tech level 6, `Adjacent=3`, GDI and Nod, any barracks | `RULES.INI` `[GAPAVE]` |
| 4x4 cells | `ART.INI` `[GAPAVE]` |
| No object remains; cells that cannot change are skipped, one free cell is enough | ModEnc `ToTile`; OpenTS manual |
| Gives no ground to build next to | PPM forum, `BaseNormal=no` |
| Drives like a road | land type in the pavement tile files |
| No tiberium, no burrowing, no craters | `TEMPERAT.INI`, `SNOW.INI`; cncnz.com |

These are files and descriptions; the original was not run to check them.

## Decisions

- **Slopes.** The original refuses them. Here the ground blends on slopes, so they take pavement.
- **One flag per rule on `LandType`.** The rules belong to the ground, not to the thing that placed it, so ground painted by a map behaves the same.
- **The full price for a partial placement**, as in the original.
- **No `building_placed`.** The signal carries a node, and there is none. Mission triggers are told directly, as for upgrades.
- **No ghost.** The marked cells say exactly which cells change; a slab over blocked cells would not.
- **Digging is checked when the order is given, and again where the unit comes up.** The original plans a surface route when the start or the target does not allow burrowing. When a unit arrives below such ground, or is stopped there, it digs on to the nearest cell that allows it (OpenTS source).
- **The preview shows shrouded cells as free**, as in the original, so it gives away nothing that the player has not seen.

## Open

- The original also reveals one cell around the new pavement.
- The original refuses structures under the shroud and allows only pavement there. Here both can be placed, and the preview of a structure still tells which hidden cells are taken.
- The tile sets of paved roads refuse tiberium and burrowing too. The road land type covers dirt roads as well, so it is unchanged.
