# art-component Specification

## MODIFIED Requirements

### Requirement: Damaged-state clip swap

`ArtComponent` SHALL connect to `HealthComponent.health_changed` and, while an ACTIVE, DOOR, UNDER_DOOR, PRODUCTION, GATE, PRE_PRODUCTION, CHARGE or FILL clip entry has a non-empty `damaged_model_path`, SHALL hide the normal clip node and show the damaged node (playing the damaged animation; the others have the pose of the normal node) when the health ratio is at or below 0.5, and SHALL show the normal node again and hide the damaged node when the ratio rises above 0.5. Entries without a `damaged_model_path` SHALL be unaffected. An entity without a `HealthComponent` SHALL keep its normal clips.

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

### Requirement: Damaged production clip
The damaged model of a `PRODUCTION` clip SHALL follow the intact one like the damaged model of a door: always at the same share of its animation, in the same time and with the same loop, whatever its own length is. So a swap, by damage or by repair, SHALL NOT move or restart the clip. This holds for the crane of a construction yard, also at rest, for a factory while a unit leaves, also after the end of its clip, and for a service depot that repairs. Where the clip is hidden at rest, both models SHALL be hidden and stopped. The `BUILDUP` and `SELL` clips SHALL hide both. `clip_finished` SHALL come once, from the intact model. Without a damaged model, or when it cannot be loaded, the intact one SHALL stay. The damaged model SHALL be loaded ahead of time together with the others.

#### Scenario: Damaged depot repairs a unit
- **WHEN** a service depot at or below half health repairs a unit
- **THEN** only the damaged model of its `PRODUCTION` clip is shown, in a loop until the repair ends

#### Scenario: Depot is repaired while it works
- **WHEN** the depot rises above half health while it repairs a unit
- **THEN** the intact model takes over at the same place of the clip and goes on

#### Scenario: Damaged after the end of the clip
- **WHEN** a war factory drops to half health after its clip has ended, but while the unit still leaves
- **THEN** the damaged model shows its last frame until the unit is out

#### Scenario: Damaged crane
- **WHEN** a construction yard drops to half health while its crane works
- **THEN** the damaged crane goes on from the same pose, ends once and rests on its first frame

#### Scenario: No damaged model
- **WHEN** a structure whose `PRODUCTION` clip has no `damaged_model_path` drops to half health
- **THEN** the intact model stays and goes on
