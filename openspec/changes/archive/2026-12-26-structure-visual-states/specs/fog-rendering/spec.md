## ADDED Requirements

### Requirement: Structure ghosts keep their last seen look

A structure's fog ghost SHALL keep the damaged state and the power state it had when it was last seen. Damage, repair and power changes under fog SHALL NOT change the ghost. When the structure is revealed, it SHALL show its current state.

#### Scenario: Damage under fog
- **WHEN** a ghosted enemy structure drops below 50% health
- **THEN** the ghost still shows the intact body, and the damaged body appears on reveal

#### Scenario: Repair under fog
- **WHEN** an enemy structure was last seen damaged and is repaired under fog
- **THEN** the ghost still shows the damaged body, and the intact body appears on reveal

#### Scenario: Blackout under fog
- **WHEN** a ghosted enemy structure loses power
- **THEN** the ghost's lights and emission stay on until reveal

#### Scenario: Destroyed under fog
- **WHEN** a ghosted enemy structure is damaged and then destroyed under fog
- **THEN** the remaining ghost shows the body that was last seen
