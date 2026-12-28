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
| What does it look like? | A flat rectangle from the muzzle to the target, 200 leptons wide everywhere, with straight sides and square ends. Red stays as it is, green and blue get 43 to 80 % more. The picture behind is shifted by up to 3 pixels, which looks like grain. Ripples 25 pixels apart run away from the muzzle, 1 pixel per tick. | `wave.cpp`; screenshots in "TS: A Player's Guide" (forums.cncnet.org), pages with the Disruptor and the "1-shot": ground of 71/58/53 is 73/91/76 in the wave, and it is 13 pixels high where 200 leptons are 13.3 |
| What hides it? | Ground and objects in front of it, such as the refinery it is fired through. It is drawn over what is below. | the same |
| Slopes | It does not follow the ground. It is one plane from the muzzle to 50 leptons above the target. It hurts who stands in the cells below or above it, whatever the height of the ground. Only on a bridge the height decides between the deck and what is below. | `wave.cpp`, `Sonic_Damage` |
| Rank | Neither more damage nor a shorter reload. | OpenTS `Rearm_Delay`; `Sonic_Damage` reads the weapon |
| Shooter dies | The wave fades and does no more damage. | `wave.cpp` |

OpenTS (GPL-3) was read for behaviour only; no code was taken from it. ModEnc could not be read for this, and the original was not run: the ripples in motion are known from OpenTS only. Yuri's Revenge draws its magnetron with the same wave in other colours (Ares manual, "Waves"), and OpenRA draws the Disruptor as a flat, clear cyan strip as well.

## Decisions

- **A node per wave** below the effects of the match, on `MatchClock`. It reads the cells below its line from `SpatialHash`; it never looks at all units.
- **The reach of 6 x 362 leptons** is the range in cell diagonals, so it is taken from `attack_range`.
- **Immunity sits where damage is done**, in `WeaponDetonation`, as in the original. It counts for every weapon.
- **The reach counts to the nearest wall of a structure**, like the range of the weapon. The original measures to the middle, but its range does so as well, with half the size of the structure on top. Measured from wall to middle, a shot at a war factory from its corner would end at once.
- **No impact report.** Every victim is hit 30 times a second, and the original plays nothing for it.
- **A rectangle that shows the picture behind it again**, moved by the ripples and with more green and blue, as in the original. It reads the engine's copy of the screen, which is made once per frame and only while a wave can be seen. It needs another shader than the glowing beams, so waves have a second `BeamRenderer`: one more draw call for all waves.
- **Everything transparent is drawn after the waves.** The copy holds only what is opaque, so anything transparent drawn before a wave would vanish below it. So the cells of the build grid, for example, lie on top of a wave and keep their own colours.
- **The numbers of the original count for colours as they are shown.** The picture here is linear light before tone mapping, so the factors are raised to the power of 2.2.
- **Red gives way where green and blue are cut off.** The original stops at white, and so does this, so that snow does not glow. But snow is almost white here by day, and only cutting off would leave no more than a trace of the wave. So where both green and blue would go beyond white, red is divided by the square root of the smaller excess. On darker ground this changes nothing.
- **The ripples move the picture in world units to the sides of the way**, 0.18 at most, which are the 3 pixels of the original. Towards the edges of the rectangle this goes to zero, so that a unit below an edge stays in one piece. The picture is not moved where the other place is outside the screen or covered by something nearer than the wave.
- **Overlapping waves replace each other.** Each one shows the same picture, so no spot is brighter than one wave, and five Disruptors do not hide their target. In the original they add up.
- **The rectangle is made on the CPU**, as the pose of the instance. So a test can compare what is drawn with who is hurt.

## Deviations

- In the original, the shift goes on up to the edges and looks like grain at its resolution. Here it follows the ripples and is smooth.
- The edge that counts while the wave fades is left out. It makes a difference between directions that no player can know.
- In the original, armor is applied to a number that all victims of a cell share, so the second one takes less. That is a bug and not copied.
- The original cuts off fractions of damage, this project rounds them. So concrete takes 2 per tick here and 1 there (3 x 60 % = 1.8). That is the same for all weapons and not changed here.
- Walls take the damage by their armor here, 2 per tick instead of 3. They are structures with a health of their own.

## Left out

- Tiberium that explodes, cliffs that collapse.
