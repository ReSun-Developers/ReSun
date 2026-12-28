# flame-weapon Specification

## Purpose
The flames of flame weapons: how they fly, whom they hurt and how much, when they end, and what the fire looks like.

## Requirements

### Requirement: Flame stream
A shot of a weapon with `use_fire_particles` SHALL let a flame out of the muzzle every 4 logic ticks for 30 ticks. Each SHALL fly 28 leptons per tick in a straight line towards the place where the target is when it leaves, swaying by up to 48 leptons to its sides (16 when it is nearer than 200 leptons), and burn out some way behind it. It SHALL end earlier where the ground is above it. The shot itself SHALL do no damage and spawn no projectile.

#### Scenario: Flight
- **WHEN** a Devil's Tongue fires at a target three cells away
- **THEN** the target is hurt for the first time about 24 ticks later

#### Scenario: Behind the target
- **WHEN** the target is three cells away, one unit stands one cell and another two cells behind it
- **THEN** the first one is hurt and the second one is not

#### Scenario: Hill
- **WHEN** a hill is between the shooter and the target
- **THEN** units before it are hurt and the target is not

### Requirement: Flame damage
A flame SHALL go through 19 stages of `flight time to the target in ticks / 15 + 1` ticks each, one tick more for every other flame. In the first 14 it SHALL do, every third tick, `ambient_damage` by armor and warhead to every unit and structure in its cell, whatever their player. The shooter SHALL be left out, and walls that are not the target. The shooter's rank SHALL NOT change the damage. Kills SHALL be credited to the shooter. The hits SHALL play no impact report.

#### Scenario: Armor
- **WHEN** the flames of a Devil's Tongue (2) hit
- **THEN** each hit takes 12 from infantry without armor, 3 from a wooden structure and 1 from a heavy vehicle

#### Scenario: Own unit in the fire
- **WHEN** an own infantry unit stands in the way of the flames
- **THEN** it is hurt like an enemy

### Requirement: End of the stream
No flame SHALL leave the muzzle any more when the shooter is dead, drives or is lifted by a carryall. The loss of the target SHALL NOT end the stream; when it dies, boards a transport or is lifted, the flames SHALL go to where it was. Flames in the air SHALL fly on in any case.

#### Scenario: Shooter dies
- **WHEN** the shooter is destroyed 10 ticks after the shot
- **THEN** the three flames in the air still hurt whom they meet, and no more follow

### Requirement: Flame reload time
A flame weapon SHALL fire again after `rate_of_fire` logic ticks, but not before the last flame has left. The rank of the shooter SHALL NOT shorten this.

#### Scenario: Elite Devil's Tongue
- **WHEN** a Devil's Tongue with a rate of fire of 50 attacks for 145 ticks
- **THEN** it fires three times, whether it is a rookie or elite

### Requirement: Flame look
The fire SHALL be drawn from the muzzle, or from the last flame after the stream has ended, to the first flame. It SHALL be narrow and bright at the muzzle and get wider, darker and more ragged on its way. It SHALL follow the rules of the `laser-beam` capability for fog, pause and drawing in one call.

#### Scenario: End of the stream
- **WHEN** 40 ticks have passed since the shot
- **THEN** the fire does not touch the muzzle any more
