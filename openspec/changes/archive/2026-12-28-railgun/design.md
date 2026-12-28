# Design

## What the original does

| Question | Answer | Source |
|---|---|---|
| Who takes the damage? | Everybody within `RailgunDamageRadius` (128 leptons, half a cell) of the line, in the cells it enters after the cell of the muzzle; a structure in any cell it crosses. The target always. Each once, own and allied ones too. Never the shooter. The distance to the line also counts upwards: the rails of the Mammoth Mk. II are 158 leptons above the ground, so units in the first third of the way are below the line and take nothing. | OpenTS `techno.cpp`, `Railgun_Beam_Damage`; manual `railgundamageradius` |
| How much? | `AmbientDamage` by armor, the same at every distance. `Damage` belongs to the projectile and is 0 for both railguns. | the same; `RULES.INI` `[MechRailgun]`, `[LtRail]` |
| Does the line go on behind the target? | No, it ends in the middle of the target. | the same |
| Terrain | Ground above the line ends it there. Nobody is damaged then, not even those before the hill. | the same |
| Walls, Tiberium | Not touched, both are overlays. | the same |
| Next shot | Only when the particles of the last one are gone, 70 to 79 ticks, though ROF is 60. A rank does not shorten it. | OpenTS `Can_Fire`, `Rearm_Delay`; the comment on ROF in `RULES.INI` |
| `Burst` | 1: one shot of 200 for the Mammoth Mk. II, 150 for the Ghost Stalker. | `RULES.INI` |
| Look | A straight line in `LaserColor` for 10 ticks, and a spiral of particles that drift outward and turn grey. | `RULES.INI` `[LargeRailgunSys]`, `[SmallRailgunSys]` and their particles |

OpenTS (GPL-3) was read for behaviour only; no code was taken from it. Its railgun code was compared with a reconstruction of game version 2.03, which does the same but without a rank bonus. The Red Alert source of EA has no such weapon. ModEnc could not be read for this. The original was not run.

## Decisions

- **Own path, not `detonate`.** A detonation is one point with a radius; a railgun has many victims and no radius. Both take health in one private function, so armor, rank, kill credit and the impact report are the same.
- **The rank bonus applies**, as in OpenTS. Both units that carry a railgun cannot earn a rank in the original's data, so nothing in the shipped game depends on it.
- **80 ticks.** The original's 70 to 79 plus the tick it takes to notice. The weapon and its trail share the number, `rail_ticks`.
- **Height.** A unit counts when its feet are at most 0.5 units above and 2.5 below the line. A high bridge is more than 3 units above the ground, so the deck and the ground below it stay apart, and so do aircraft.
- **Not above the units next to the shooter.** The original spares units in the first third of the way of the Mammoth Mk. II, see above. Here the height of the muzzle depends on the model, and only half a cell to the sides counts, so these units are hit.
- **Targets aboard a transport** are let go. They have no place in the world, and the line went to the middle of the map.
- **Invisible lights** have the strength of the original, 6000 and 1000 instead of 1. The first shot across one would put it out.
- **Walls** are structures here, not overlays. `is_wall` lets the shot pass over them. A wall that is the target is hit.
- **`ALTERNATE`.** The model has two rails and `Burst=1`. Firing them in turn keeps both in use and the damage right.
- **One strand and its opposite.** A single thin curve is hard to see at the default zoom; the second one makes the spiral readable.

## Who compares weapon damage

Nobody: `damage` is read by the shot itself and by `WeaponData.is_repair`. Guard units choose targets by distance and threat, so a railgun with `damage = 0` is not passed over. `get_effective_damage` returns the ambient damage for railguns, so code that compares it later gets the right number.

## Left out

- In the original neither weapon of a unit can fire while the trail is there. Here only the railgun waits; the missiles of the Mammoth Mk. II go on.
- Cliffs that collapse under a railgun.
