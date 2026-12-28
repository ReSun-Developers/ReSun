# railgun-weapon Specification

## Purpose
What a railgun shot hits on its way, how much damage it does, how long the weapon needs until the next shot, and what the shot looks like.

## Requirements

### Requirement: Railgun line
A shot of a weapon with `is_railgun` SHALL damage everybody on the straight line from its muzzle to the middle of the target's body, or to the ordered ground point, once and at once. On the line are units whose middle is less than half a cell beside it and whose feet are at most 0.5 units above and 2.5 units below it, and structures with a cell that it crosses. The cell of the muzzle SHALL be left out. The target SHALL always be hit. Units and structures of all players SHALL be hit, the shooter SHALL NOT. A wall SHALL be hit only when it is the target. The line SHALL end at the target. The weapon SHALL NOT spawn a projectile.

#### Scenario: Friend and foe
- **WHEN** a Mammoth Mk. II fires its railgun at a tank, and an enemy and an own unit stand on the line
- **THEN** all three take the damage once, and the Mammoth none

#### Scenario: Beside and behind
- **WHEN** a unit stands one cell beside the line, or one cell behind the target
- **THEN** it takes no damage

#### Scenario: Wall on the way
- **WHEN** a wall stands between the shooter and the target
- **THEN** the target is hit and the wall is not

#### Scenario: Under a bridge
- **WHEN** a unit stands on a high bridge over the line
- **THEN** it takes no damage

### Requirement: Railgun damage
Every victim SHALL take `ambient_damage` with the shooter's rank bonus, by its armor and the weapon's warhead, whatever its distance. `damage` SHALL NOT be used. Kills SHALL be credited to the shooter.

#### Scenario: Armor
- **WHEN** the railgun of the Mammoth Mk. II (200) hits infantry without armor, a light and a heavy vehicle
- **THEN** they take 400, 320 and 200

#### Scenario: Ghost Stalker
- **WHEN** a Ghost Stalker (150) hits infantry without armor, a light and a heavy vehicle
- **THEN** they take 150, 225 and 165

### Requirement: Railgun and terrain
Ground that rises above the line SHALL stop the shot. It SHALL damage nobody then, and its beam SHALL end at the ground.

#### Scenario: Hill
- **WHEN** a hill is between a unit on the line and the target
- **THEN** neither of them is damaged

### Requirement: Railgun rearm time
A railgun SHALL fire again after `rate_of_fire` or `rail_ticks` logic ticks, whichever is longer. The rank of the shooter SHALL NOT shorten this.

#### Scenario: Trail longer than the rate of fire
- **WHEN** a weapon with a rate of fire of 60 and a trail of 80 fires without a break
- **THEN** it fires every 80 ticks, whether the shooter is a rookie or elite

### Requirement: Railgun look
A shot SHALL draw a straight core in `rail_core_color` for 10 logic ticks, and a spiral around it for `rail_ticks` that gets wider, falls apart and turns from `rail_spiral_color` to `rail_spiral_fade_color`. Both SHALL follow the rules of the `laser-beam` capability for fog, pause and drawing in one call.

#### Scenario: Core and spiral
- **WHEN** a railgun with 80 trail ticks fires
- **THEN** the core is gone after 10 ticks and the spiral after 80
