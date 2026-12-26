## ADDED Requirements

### Requirement: Opening spawn

`EntityFactory.spawn` SHALL accept `placement.opening`. When it is true and the entity's art has a `DEPLOY` clip, the structure SHALL start to unfold before it enters the scene tree, so that no system counts it as complete. For any other entity the key SHALL have no effect. The factory SHALL attach a `StructureTransitionComponent` to a building if and only if its art has a `DEPLOY` clip.

#### Scenario: Structure with a clip
- **WHEN** a building with a `DEPLOY` clip is spawned with `opening` true
- **THEN** its owner's power, radar and tech do not change until it is unfolded

#### Scenario: Structure without a clip
- **WHEN** a building without a `DEPLOY` clip is spawned with `opening` true
- **THEN** it is complete at once
