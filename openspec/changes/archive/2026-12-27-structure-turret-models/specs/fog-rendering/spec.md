## MODIFIED Requirements

### Requirement: Structure ghosts keep their last seen look

A structure's fog ghost SHALL keep its turrets, and SHALL keep the damaged state, the power state and the turret yaw it had when it was last seen. Damage, repair, power changes and aiming under fog SHALL NOT change the ghost, and neither SHALL the start of a fold-up. This SHALL also hold when only a part of the foundation was ever explored. When the structure is revealed, it SHALL show its current state.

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

#### Scenario: Partly scouted structure
- **WHEN** only a corner of an enemy structure was explored, it is damaged under fog, and the shroud changes somewhere else
- **THEN** the ghost still shows the intact body

#### Scenario: Folding up under fog
- **WHEN** a ghosted enemy structure starts to fold up for an undeploy
- **THEN** the ghost still shows the body, and the `BUILDUP` clip appears on reveal

#### Scenario: Turret aims under fog
- **WHEN** the turret of a ghosted enemy structure turns to a target
- **THEN** the ghost's turret keeps its last seen yaw, and the current yaw appears on reveal

#### Scenario: Ghost with a turret is cleared
- **WHEN** a ghosted enemy structure was destroyed or sold under fog and its cell becomes visible
- **THEN** the body and the turret are both removed

#### Scenario: Model that loads under fog
- **WHEN** the body of an enemy structure finishes loading while the structure is already fogged
- **THEN** the turret of its ghost stands at rest

#### Scenario: Model that loads with only an edge explored
- **WHEN** the body of an enemy structure finishes loading and only an edge of its foundation was explored, and is fogged
- **THEN** the structure is a ghost at once, and its turret stands at rest

#### Scenario: Structure built under fog
- **WHEN** an enemy structure whose model is already in memory is placed on fogged ground
- **THEN** its ghost, with the turret, stands at the structure
