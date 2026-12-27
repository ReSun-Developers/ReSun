## ADDED Requirements

### Requirement: Gate clip
A `GATE` clip SHALL show the barrier of a gate, from closed to open. `ArtComponent` SHALL play it forward while the gate opens and backward while it closes, fitted to `EntityData.gate_travel_ticks` whatever the clip's own length and `speed_scale` are, and SHALL hold the first frame while the gate is closed and the last while it is open. A clip that is created while the gate moves or stands open SHALL start at the gate's present position. A gate without such a clip, or with a model without the named animation, SHALL work the same without a moving barrier.

#### Scenario: Gate opens and closes
- **WHEN** a gate opens, stands open and closes
- **THEN** the clip plays forward, holds its last frame and plays backward to its first

#### Scenario: Model loads late
- **WHEN** the clip is created while the gate stands open
- **THEN** it shows its last frame at once

#### Scenario: Damaged while open
- **WHEN** an open gate drops to half health
- **THEN** the damaged barrier replaces the intact one in the open pose

## MODIFIED Requirements

### Requirement: Damaged-state clip swap

`ArtComponent` SHALL connect to `HealthComponent.health_changed` and, while an ACTIVE or GATE clip entry has a non-empty `damaged_model_path`, SHALL hide the normal clip node and show the damaged node (playing the damaged animation; a GATE clip has the pose of the gate) when the health ratio is at or below 0.5, and SHALL show the normal node again and hide the damaged node when the ratio rises above 0.5. Entries without a `damaged_model_path` SHALL be unaffected. An entity without a `HealthComponent` SHALL keep its normal clips.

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

### Requirement: Per-animation power gating

On `PowerComponent.power_state_changed(false)`, `ArtComponent` SHALL pause every clip whose entry has `requires_power = true`, regardless of role except a playing `BUILDUP` clip and a `GATE` clip, and SHALL leave clips with `requires_power = false` playing. On `power_state_changed(true)`, paused `ACTIVE` clips SHALL resume from their preserved playhead; paused one-shot clips SHALL NOT auto-resume and SHALL wait for their next trigger. A `BUILDUP` clip SHALL keep playing, because it stands in for the hidden structure. Clips whose entity has no `PowerComponent` SHALL play unaffected.

#### Scenario: Power-required clip pauses
- **WHEN** a structure whose `ActiveAnimData` has `requires_power = true` goes offline
- **THEN** that clip's player pauses

#### Scenario: Non-power clip keeps playing
- **WHEN** a structure goes offline and one clip entry has `requires_power = false`
- **THEN** that clip continues playing while a power-required sibling pauses

#### Scenario: Power restored resumes
- **WHEN** a structure returns online after a power pause
- **THEN** each `ACTIVE` clip paused for power resumes from where it paused

#### Scenario: One-shot clip pauses but does not auto-resume
- **WHEN** a playing one-shot clip with `requires_power = true` is paused by a blackout and the structure powers back up
- **THEN** the clip stays paused until it is triggered again

#### Scenario: Entity without PowerComponent unaffected
- **WHEN** an animated entity has no `PowerComponent`
- **THEN** its clips play continuously, unaffected by grid state

#### Scenario: Blackout during buildup
- **WHEN** a structure goes offline while its `BUILDUP` clip plays
- **THEN** the clip keeps playing and the structure is revealed when it finishes

#### Scenario: Blackout during a structure transition
- **WHEN** a structure goes offline while it folds up
- **THEN** the clip keeps playing
