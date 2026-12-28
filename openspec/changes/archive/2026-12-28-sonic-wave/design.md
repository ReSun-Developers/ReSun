# Design

## What the original does

| Question | Answer | Source |
|---|---|---|
| How long? | 100 ticks. It grows by a twentieth of the way per tick, stays, and in the last 20 ticks it fades out from the muzzle on. | OpenTS `wave.cpp`, `Wave_Shape_AI`, `Sonic_AI` |
| How often, how much? | In every tick, `AmbientDamage` (3) by armor to everything standing in each cell below it. `Damage=1` is never done. | `wave.cpp`, `Sonic_Damage`; `RULES.INI` `[SonicZap]` |
| How wide? | One cell: those below the middle line, without the cell of the muzzle. It is drawn 200 leptons wide. While it fades, cells below one of its edges count too; which edge depends on the direction on the screen. | `wave.cpp`, `Wave_Recalc_Affected_Cells` |
| Does it follow? | Yes, the turret and the target, in every tick. It lets go and fades when the target dies, the shooter attacks something else, or the target is farther away than 6 x 362 leptons. | `wave.cpp`, `techno.cpp` |
| Own units? | Hurt. `TypeImmune=yes` saves a Disruptor from the Disruptors of its own player, not from those of an ally. The shooter is never hurt. | `RULES.INI` `[SONIC]`, `[SUBTANK]`; OpenTS `Take_Damage`, manual `typeimmune` |
| Structures | Once for each of their cells below the wave. | `wave.cpp`, `Sonic_Damage` |
| Walls | Hurt, by 3 whatever the warhead. | the same |
| Tiberium | Only kinds that explode are set off. | the same |
| Rank | Neither more damage nor a shorter reload. | OpenTS `Rearm_Delay`; `Sonic_Damage` reads the weapon |
| Shooter dies | The wave fades and does no more damage. | `wave.cpp` |

OpenTS (GPL-3) was read for behaviour only; no code was taken from it. ModEnc could not be read for this, and the original was not run.

## Decisions

- **A node per wave** below the effects of the match, on `MatchClock`. It reads the cells below its line from `SpatialHash`; it never looks at all units.
- **The reach of 6 x 362 leptons** is the range in cell diagonals, so it is taken from `attack_range`.
- **Immunity sits where damage is done**, in `WeaponDetonation`, as in the original. It counts for every weapon.
- **The reach counts to the nearest wall of a structure**, like the range of the weapon. The original measures to the middle, but its range does so as well, with half the size of the structure on top. Measured from wall to middle, a shot at a war factory from its corner would end at once.
- **No impact report.** Every victim is hit 30 times a second, and the original plays nothing for it.
- **Rings, not a bent picture.** The original brightens and shifts the picture behind the wave. Reading the screen back would cost a copy of it and its own draw call. Rings with gaps show direction and width as well.

## Deviations

- The edge that counts while the wave fades is left out. It makes a difference between directions that no player can know.
- In the original, armor is applied to a number that all victims of a cell share, so the second one takes less. That is a bug and not copied.
- The original cuts off fractions of damage, this project rounds them. So concrete takes 2 per tick here and 1 there (3 x 60 % = 1.8). That is the same for all weapons and not changed here.
- Walls take the damage by their armor here, 2 per tick instead of 3. They are structures with a health of their own.

## Left out

- Tiberium that explodes, cliffs that collapse.
