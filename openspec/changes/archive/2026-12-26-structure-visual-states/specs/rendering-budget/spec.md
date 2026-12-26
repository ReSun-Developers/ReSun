## ADDED Requirements

### Requirement: Model light budget

Lights inside structure models and their clips SHALL have a range of at most 8 world units, and imported model lights SHALL NOT cast shadows. A smaller authored range SHALL be kept.

#### Scenario: Light without an authored range
- **WHEN** a GLB light has no range, which the importer turns into 4096
- **THEN** its range in the game is 8

#### Scenario: Authored range kept
- **WHEN** a GLB light has a range of 5
- **THEN** its range in the game is 5 and it casts no shadow
