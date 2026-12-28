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
In every logic tick the wave SHALL do `ambient_damage`, by armor and warhead, to every unit and structure in each cell below the part of the line it covers, whatever their player. The cell of the muzzle and the shooter SHALL be left out. A structure SHALL take it once for each of its cells. The shooter's rank SHALL NOT change the damage. Kills SHALL be credited to the shooter. The hits SHALL play no impact report.

#### Scenario: Target at full range
- **WHEN** a Disruptor (3 per tick) fires at a target six cells away that does not move
- **THEN** a light vehicle has taken 243 when the wave is over, a heavy one 162

#### Scenario: Own unit in the way
- **WHEN** an own tank stands between the Disruptor and its target
- **THEN** it is hurt as well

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
The wave SHALL be drawn as rings around its line with gaps between them that run towards the target, 100 leptons to each side, narrower at the muzzle. It SHALL follow the rules of the `laser-beam` capability for fog, pause and drawing in one call.

#### Scenario: Half grown
- **WHEN** 10 ticks have passed since the shot
- **THEN** the half of the way next to the muzzle has rings
