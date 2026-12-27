## ADDED Requirements

### Requirement: Repair weapons
A weapon with negative damage SHALL be a repair weapon and SHALL pass validation. A unit whose weapons are all repair weapons SHALL offer its order only on a friend it can repair: own or allied, damaged, alive, not itself, and on the ground. Infantry SHALL repair infantry only. Any other repairer SHALL repair vehicles and aircraft only. The order SHALL show the `REPAIR` cursor. Force-fire SHALL NOT widen this. The engagement SHALL end when the target no longer qualifies.

#### Scenario: Ordered onto a damaged tank
- **WHEN** a mobile repair vehicle is ordered onto a damaged own tank out of range
- **THEN** it drives into range, repairs the tank to full health and stops

#### Scenario: Refused targets
- **WHEN** the target is an enemy, a friend at full health, infantry or a building
- **THEN** no repair or attack order is produced and the target's health does not change

#### Scenario: Target changes sides
- **WHEN** the tank under repair gets an owner hostile to the repairer
- **THEN** the repair ends at once

#### Scenario: Medic
- **WHEN** a medic is ordered onto a damaged tank and then onto damaged infantry
- **THEN** it heals only the infantry
