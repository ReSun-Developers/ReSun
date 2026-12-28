# laser-beam Specification

## Purpose
Beam of laser weapons: what it looks like, where it starts and ends, how long it lasts and who sees it.

## Requirements

### Requirement: Laser weapon data
`WeaponData` SHALL describe the beam of a weapon with `is_laser = true`: `laser_inner_color` (core), `laser_outer_color` (glow; black means the colour of the core), `laser_outer_spread` (largest random change of each part of the outer colour, new in every tick), `laser_duration` (logic ticks, default 10) and `is_big_laser` (thick beam). The beam SHALL have a half width of 34 leptons with its glow, a thick one 44.

#### Scenario: Shipped lasers
- **WHEN** the weapons of the Obelisk of Light and the laser turret are loaded
- **THEN** both have a red core, a black outer colour and 15 ticks, and only the Obelisk's beam is thick

### Requirement: Beam of a shot
A shot of a laser weapon SHALL draw a beam in the frame of the shot, from the weapon's muzzle (see the `combat-firing` capability) to the middle of the body it hits, or to the ordered point when it hits nobody. Both ends SHALL stay where they are after the shot, also when the target dies or the shooter is gone. A shot that is not fired SHALL have no beam. The beam SHALL NOT change damage, range or timing.

#### Scenario: Obelisk fires
- **WHEN** the charge of an Obelisk of Light ends with a shot
- **THEN** a beam runs from its tip to the target

#### Scenario: Charge is cancelled
- **WHEN** the Obelisk loses its power during the charge
- **THEN** no beam is drawn

#### Scenario: Target dies
- **WHEN** the target dies from the shot
- **THEN** the beam still ends where the target was

### Requirement: Beam lifetime
A beam SHALL be at full strength in the frame of the shot, get weaker with every logic tick and be gone after its duration. It SHALL stop with the logic clock, and go away with the match.

#### Scenario: Fifteen ticks
- **WHEN** a beam with a duration of 15 has been drawn for 15 ticks
- **THEN** it is gone

#### Scenario: Pause
- **WHEN** the game is paused while a beam is drawn
- **THEN** the beam stays as it is until the game goes on

### Requirement: Beams in the fog
A beam SHALL be hidden from the local player only while both its ends are in cells the player does not see.

#### Scenario: Shot out of the fog
- **WHEN** an Obelisk in the fog fires at a visible unit
- **THEN** the whole beam is drawn

#### Scenario: Both ends hidden
- **WHEN** both ends of a beam are in the fog
- **THEN** it is not drawn

### Requirement: Many beams
All beams of a match SHALL be drawn by one renderer in one draw call, and beams that have ended SHALL be used again.

#### Scenario: Volleys
- **WHEN** 70 beams are fired at once, four times in a row
- **THEN** all are drawn, and no more than 70 beam records exist
