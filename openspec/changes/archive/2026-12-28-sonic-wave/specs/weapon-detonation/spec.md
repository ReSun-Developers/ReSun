## ADDED Requirements

### Requirement: Immune to the own kind
An entity with `type_immune` SHALL take no damage from a shooter with the same entity id and the same player, whatever the weapon. The Disruptor and the Devil's Tongue SHALL have it.

#### Scenario: Two Disruptors of one player
- **WHEN** a Disruptor stands below the wave of another one of the same player
- **THEN** it takes no damage

#### Scenario: Disruptor of another player
- **WHEN** the two belong to different players
- **THEN** it is hurt
