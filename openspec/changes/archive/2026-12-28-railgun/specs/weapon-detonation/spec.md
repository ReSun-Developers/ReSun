## ADDED Requirements

### Requirement: Direct hit of a beam
`WeaponDetonation.strike(weapon, shooter, base_damage, victim)` SHALL damage one entity with the same armor, warhead, damage limits and kill credit as a detonation, without an area and without the overlays of the cell. It SHALL play one impact report when it did damage. Weapons that hit everybody on their way SHALL use it for each victim.

#### Scenario: Several victims
- **WHEN** a beam strikes two entities of different armor
- **THEN** each takes the damage for its own armor, and both kills go to the shooter
