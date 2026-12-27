## ADDED Requirements

### Requirement: Repair impact
The impact of a repair weapon SHALL add the weapon's full amount to the health of a victim the shooter can repair, up to the maximum. Armor multipliers, the damage limits of the rules and the shooter's rank SHALL NOT change the amount. It SHALL NOT damage anything, SHALL NOT touch cell overlays, and SHALL NOT record the shooter as an attacker.

#### Scenario: Last hit is capped
- **WHEN** a repair of 50 hits a tank that lacks 20 health
- **THEN** the tank gets 20 health

#### Scenario: Victim that cannot be repaired
- **WHEN** a repair impact resolves on an enemy
- **THEN** its health does not change
