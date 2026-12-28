# Design

## What the original does

| Question | Answer | Source |
|---|---|---|
| What does the damage? | The flames, not the weapon: `Damage=2` of the particle. The weapon has `Damage=0`, `AmbientDamage=2`. | `RULES.INI` `[FireballLauncher]`, `[FireStreamSys]`, `[FireStream]`; OpenTS `particle.cpp`, `Fire_Behavior_AI` |
| How many? | One flame every 4 ticks for 30 ticks. While the vehicle turns to a moving target it aims again and lets out one more every third tick. | OpenTS `partsys.cpp`, `Fire_AI` |
| How far, how fast? | 28 leptons per tick, up to a tenth more or less. 19 stages, each `flight time / 15 + 1` ticks long, one tick more for half of the flames. So they burn out some way behind the target. | `particle.cpp`; `RULES.INI` |
| How often, how wide? | Every third tick up to stage 14, to everybody in the cell of the flame but the shooter. At least 1 per hit. No falloff within the cell: with `Spread=8` it is below the first step. | `particle.cpp`; `combat.cpp`, `Modify_Damage` |
| Does it sway? | Yes, 48 leptons to both sides of the target, 16 when it is nearer than 200 leptons. | `partsys.cpp`, `Fire_AI` |
| Own units? | Hurt. The flames have no owner, so `TypeImmune` does not help and nobody is credited with a kill. | `particle.cpp` |
| Walls | Not touched, they are overlays. | the same |
| `Burst=2` | No effect. Both shots of a burst start at the same point and wait for the same `ROF`. | `RULES.INI`; OpenTS `Rearm_Delay` |
| Shooter dies or drives away | No new flames. Those in the air fly on. | `partsys.cpp`, `techno.cpp` |
| Burning infantry | `InfDeath=4` of the warhead chooses the burning death. | `RULES.INI` `[Fire]` |

OpenTS (GPL-3) was read for behaviour only; no code was taken from it. ModEnc could not be read for this, and the original was not run.

## Decisions

- **Eight records, not particles.** A flame is a position, a step and an age. The picture is one strip from the last to the first flame, so many Devil's Tongues still cost one draw call.
- **Every new flame aims at where the target is now.** The original aims again only while the vehicle turns, which is what it does when its target moves.
- **No chance.** Speed does not vary, and every second flame is the slower one to burn out, so a shot does the same damage every time.
- **`ambient_damage` is the damage of a flame.** There are no particle types in the data, and both numbers are 2.

## Deviations

- Kills are credited to the shooter, and `type_immune` works. A Devil's Tongue that burns the one beside it while the data says it cannot is hard to understand for a player.
- The original cuts off fractions of damage, this project rounds them. So wooden structures take 3 per hit here and 2 there (2 x 148 % = 2.96). That is the same for all weapons and not changed here.
- A flame ends when the ground is above it. In the original it ends when the ground ahead rises at all, so it stops at the foot of a slope that it would clear.
- A wall is hurt when it is the target, as with railguns.

## Left out

- The burning death of infantry, `ProneDamage`, and fires on the ground. Nothing in the project reads these values yet, for any weapon.
- The extra flames while the vehicle turns.
