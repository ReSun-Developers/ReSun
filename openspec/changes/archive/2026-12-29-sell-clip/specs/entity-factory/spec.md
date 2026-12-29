## MODIFIED Requirements

### Requirement: Opening spawn

`EntityFactory.spawn` SHALL accept `placement.opening`. When it is true, the structure SHALL start to unfold before it enters the scene tree, so that no system counts it as complete. The factory SHALL attach a `StructureTransitionComponent` to a building whose art lists a `BUILDUP` or `SELL` clip, and to any other entity only when it is spawned with `opening`. Walls and other structures without a clip SHALL carry none.

#### Scenario: Structure with a clip
- **WHEN** a building with a `BUILDUP` clip is spawned with `opening` true
- **THEN** its owner's power, radar and tech do not change until it is unfolded

#### Scenario: Structure without a clip
- **WHEN** a building without a `BUILDUP` clip is spawned with `opening` true
- **THEN** it is complete after `GlobalRules.clipless_deploy_time`

#### Scenario: Placed wall
- **WHEN** a wall is spawned without `opening`
- **THEN** it has no `StructureTransitionComponent`
