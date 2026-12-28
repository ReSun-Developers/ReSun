# sonic-weapon Specification

## Purpose
The wave of sonic weapons: how it grows, follows and fades, whom it hurts and how much, and what it looks like.

## Requirements

### Requirement: Sonic wave
A shot of a weapon with `is_sonic` SHALL be a wave on the straight line from the muzzle to the middle of the target's body, or to the ordered ground point. It SHALL grow to its full length within 20 logic ticks and be gone after 100, fading out from the muzzle on during the last 20. The shot itself SHALL do no damage and spawn no projectile.

#### Scenario: Growing
- **WHEN** a Disruptor fires at a target six cells away
- **THEN** a unit in the first cell is hurt within 3 ticks, and the target after about 19

#### Scenario: Fading
- **WHEN** 95 ticks have passed since the shot
- **THEN** the target is still hurt and a unit in the first cell is not

### Requirement: Sonic damage
In every logic tick the wave SHALL do `ambient_damage`, by armor and warhead, to every unit and structure in each cell below the part of the line it covers, whatever their player. Ground that rises above the line or falls away below it SHALL spare nobody. On a bridge the wave SHALL hurt those on the deck when it passes over that, and else those below. Aircraft in flight, units below the ground, the cell of the muzzle and the shooter SHALL be left out. A structure SHALL take it once for each of its cells. The shooter's rank SHALL NOT change the damage. Kills SHALL be credited to the shooter. The hits SHALL play no impact report.

#### Scenario: Target at full range
- **WHEN** a Disruptor (3 per tick) fires at a target six cells away that does not move
- **THEN** a light vehicle has taken 243 when the wave is over, a heavy one 162

#### Scenario: Own unit in the way
- **WHEN** an own tank stands between the Disruptor and its target
- **THEN** it is hurt as well

#### Scenario: Slope
- **WHEN** a Disruptor at the foot of a slope fires at a target at its top
- **THEN** everybody who stands on the slope between them is hurt

#### Scenario: Beside the wave
- **WHEN** a unit stands one cell beside the line
- **THEN** it is not hurt

### Requirement: Wave follows
The wave SHALL move with the muzzle and with the target in every tick. It SHALL let go and fade out within 20 ticks when the target dies, when the shooter gets another target or none, when the target or the shooter is taken aboard a transport or lifted by a carryall, or when the target is farther away than the range of the weapon in cell diagonals. The distance SHALL be measured like the range, for a structure to its nearest wall. While it fades it SHALL go on doing damage, but not when the shooter is dead.

#### Scenario: Moving target
- **WHEN** the target drives to another cell in range
- **THEN** the wave ends there, and units below the new line are hurt

#### Scenario: Large structure at full range
- **WHEN** a Disruptor fires at a war factory whose nearest wall is six cells away
- **THEN** the wave holds until its end

#### Scenario: Target boards
- **WHEN** the target goes aboard a transport in the middle of the wave
- **THEN** the wave fades where it is

#### Scenario: Target dies
- **WHEN** the target dies in the middle of the wave
- **THEN** the wave fades within 20 ticks and does not turn to another target

#### Scenario: Shooter dies
- **WHEN** the Disruptor is destroyed in the middle of the wave
- **THEN** the wave fades and nobody is hurt any more

### Requirement: Sonic reload time
A sonic weapon SHALL fire again after `rate_of_fire` logic ticks, but not before its wave can be over. The rank of the shooter SHALL NOT shorten this.

#### Scenario: Two waves
- **WHEN** a Disruptor with a rate of fire of 120 attacks for 235 ticks
- **THEN** it fires twice, whether it is a rookie or elite

### Requirement: Sonic look
The wave SHALL be drawn as a flat rectangle from the muzzle to the target: 100 leptons to each side over its whole length, with straight parallel sides and square ends, level from side to side. Its far end SHALL be drawn 50 leptons above the end of the way. It SHALL show the picture behind it with more green and blue, by 43 to 80 % of what is there, so that black stays black and the ground and the units below stay visible. No colour SHALL get brighter than white; red SHALL stay as it is, and give way only where both others reach white. Ripples SHALL run along it, away from the muzzle, and stop when the game is paused. They SHALL move the picture to the sides of the way, by up to 0.18 world units in the middle and not at all at the edges, whatever the zoom and the size of the window. Nearer ground and nearer objects SHALL hide it, and SHALL NOT appear in the moved picture. It SHALL leave every other beam, fire and transparent thing as it is. Where waves overlap, the picture SHALL be no brighter than that of one wave. While no wave can be seen, nothing SHALL be drawn for them. Everybody who stands in the middle of a cell inside the rectangle SHALL be hurt, except in the cell of the muzzle. All waves SHALL be one draw call of their own; for fog and pause the rules of the `laser-beam` capability count.

#### Scenario: Half grown
- **WHEN** 10 ticks have passed since the shot
- **THEN** the rectangle covers the half of the way next to the muzzle

#### Scenario: Several waves on one target
- **WHEN** the waves of five Disruptors meet at one target
- **THEN** the picture there is as bright as that of one wave, and the target can be seen

#### Scenario: Dark and bright ground
- **WHEN** a wave lies over dark ground and over snow
- **THEN** it is dark green or blue on the first and pale cyan on the second, and does not glow
