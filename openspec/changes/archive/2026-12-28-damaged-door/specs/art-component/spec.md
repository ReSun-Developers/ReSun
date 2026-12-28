# art-component Specification

## MODIFIED Requirements

### Requirement: Damaged-state clip swap

`ArtComponent` SHALL connect to `HealthComponent.health_changed` and, while an ACTIVE, DOOR, UNDER_DOOR, GATE, PRE_PRODUCTION, CHARGE or FILL clip entry has a non-empty `damaged_model_path`, SHALL hide the normal clip node and show the damaged node (playing the damaged animation; the others have the pose of the normal node) when the health ratio is at or below 0.5, and SHALL show the normal node again and hide the damaged node when the ratio rises above 0.5. Entries without a `damaged_model_path` SHALL be unaffected. An entity without a `HealthComponent` SHALL keep its normal clips.

#### Scenario: Swap below threshold
- **WHEN** health drops to exactly 50% and the entry has a `damaged_model_path`
- **THEN** the normal clip node is hidden and the damaged clip node is visible and playing

#### Scenario: Revert above threshold
- **WHEN** a damaged entity is healed above 50%
- **THEN** the normal clip node becomes visible again and the damaged node is hidden

#### Scenario: No damaged variant
- **WHEN** health falls below 50% and the entry has an empty `damaged_model_path`
- **THEN** the normal clip continues unchanged

#### Scenario: Above threshold unchanged
- **WHEN** health is above 50%
- **THEN** only the normal clip node is visible

## ADDED Requirements

### Requirement: Damaged door
The damaged model of a `DOOR` or `UNDER_DOOR` clip SHALL always be at the same share of its animation as the intact one, and move in the same direction and time, whatever its own length is. So a swap, by damage or by repair, SHALL NOT move or restart the door, whether it is closed, opening, open, closing or stopped by a blackout. The damaged model SHALL play the animation `clip_name`, or its first one if it has none of that name. `clip_finished` SHALL come once, from the intact model. Without a damaged model, or when it cannot be loaded, the intact one SHALL stay. An `UNDER_DOOR` clip SHALL be hidden until the first unit comes out, damaged or not.

#### Scenario: Damaged while the door opens
- **WHEN** a war factory drops to half health while its door is a quarter open
- **THEN** the damaged door shows a quarter open and opens on from there

#### Scenario: Repaired while the door closes
- **WHEN** the factory is repaired above half health while its damaged door closes
- **THEN** the intact door goes on closing from the same position

#### Scenario: Next unit
- **WHEN** a damaged factory gives out the next unit while its door is still open
- **THEN** the damaged door stays open

#### Scenario: Damaged during a blackout
- **WHEN** the door opens for a unit while the factory is without power, and the factory drops to half health
- **THEN** the door goes on opening

#### Scenario: No damaged door
- **WHEN** a factory whose `DOOR` clip has no `damaged_model_path` drops to half health
- **THEN** its intact door stays and goes on
