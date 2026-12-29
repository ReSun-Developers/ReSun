## ADDED Requirements

### Requirement: Production clip of a construction yard

On a structure whose `EntityData.factory` is `"BuildingType"`, a `PRODUCTION` clip SHALL be visible from the start and rest on its first frame, except while a `BUILDUP` clip stands in for the structure. It SHALL play forward once when `FactoryComponent.building_delivered` is emitted and then rest on its first frame again. A yard MAY list several such clips, also ones without a mesh, such as a light; they SHALL start together, and each SHALL rest after its own end. A signal that comes while one of them plays SHALL neither restart nor cut any. A signal that comes while the `BUILDUP` clip stands in for the structure SHALL play nothing. A blackout SHALL pause a clip with `requires_power`, and the clip SHALL go on when the power is back. The clip SHALL have no effect on game logic. `PRODUCTION` clips of all other structures SHALL stay hidden at rest.

#### Scenario: Building placed
- **WHEN** a finished building is placed and the clip of the yard that made it is at rest
- **THEN** the clip plays once from its first frame, and shows its first frame again after its end

#### Scenario: Crane and light
- **WHEN** a building is placed by a yard with a crane and a longer light clip
- **THEN** both start together, and the end of the crane does not cut the light

#### Scenario: Second building meanwhile
- **WHEN** another building is placed while the clip plays
- **THEN** the clip goes on from where it is and ends once

#### Scenario: Models load late
- **WHEN** a building is placed before the models of the yard are loaded
- **THEN** nothing plays, and the clip rests on its first frame when it is loaded

#### Scenario: Yard still unfolds
- **WHEN** a building is placed while the placement `BUILDUP` clip of the yard plays
- **THEN** the clip rests on its first frame when the yard appears

#### Scenario: Yard folds up
- **WHEN** the yard is sold while the clip plays
- **THEN** the clip is hidden under the `BUILDUP` clip and does not appear again

#### Scenario: War factory
- **WHEN** a factory of vehicles has a `PRODUCTION` clip
- **THEN** the clip is hidden at rest and shown while a unit leaves
