# art-component Specification

## MODIFIED Requirements

### Requirement: Per-animation power gating

On `PowerComponent.power_state_changed(false)`, `ArtComponent` SHALL pause every clip whose entry has `requires_power = true`, regardless of role except a playing `BUILDUP` clip and the `GATE`, `PRE_PRODUCTION` and `CHARGE` clips, and SHALL leave clips with `requires_power = false` playing. On `power_state_changed(true)`, paused `ACTIVE` clips SHALL resume from their preserved playhead; paused one-shot clips SHALL NOT auto-resume and SHALL wait for their next trigger. A `BUILDUP` clip SHALL keep playing, because it stands in for the hidden structure. Clips whose entity has no `PowerComponent` SHALL play unaffected.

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

### Requirement: Damaged-state clip swap

`ArtComponent` SHALL connect to `HealthComponent.health_changed` and, while an ACTIVE, GATE, PRE_PRODUCTION or CHARGE clip entry has a non-empty `damaged_model_path`, SHALL hide the normal clip node and show the damaged node (playing the damaged animation; the other three have the pose of the normal node) when the health ratio is at or below 0.5, and SHALL show the normal node again and hide the damaged node when the ratio rises above 0.5. Entries without a `damaged_model_path` SHALL be unaffected. An entity without a `HealthComponent` SHALL keep its normal clips.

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

### Requirement: Clips played by name

`ArtComponent.play_clip(role, clip_name, loop)` SHALL show every clip of `role` whose model has the animation `clip_name`, and play it from its start, once or in a loop. An empty `clip_name` SHALL mean the animation that the entry names. An animation played once SHALL hold its last frame, and `clip_finished(role, clip_name)` SHALL be emitted at its end. When no clip of the role has the animation, the call SHALL change nothing and return `false`. `rest_clip(role)` SHALL end the playing: a `SPECIAL` clip returns to the first frame of its entry's animation and stays visible, any other role except `ACTIVE` and `DOOR` is hidden. A `SPECIAL` clip SHALL be visible on that first frame from the start. A clip that pauses because of missing power SHALL go on when power returns. Both calls SHALL leave `GATE`, `PRE_PRODUCTION` and `CHARGE` clips alone, and `play_clip` SHALL return `false` for these roles.

#### Scenario: Played once
- **WHEN** a clip is played without a loop and its animation ends
- **THEN** it holds the last frame and `clip_finished` is emitted

#### Scenario: Special clip at rest
- **WHEN** a structure with a `SPECIAL` clip is idle
- **THEN** the clip is visible on the first frame of its entry's animation

#### Scenario: Missing animation
- **WHEN** no clip of the role has the asked animation
- **THEN** `play_clip` returns `false` and nothing changes

## ADDED Requirements

### Requirement: Posed clips
`ArtComponent.pose_clip(role, share)` SHALL hold every clip of `role`, and its damaged model, at a share of the clip's length from 0 to 1. A clip that is created later SHALL have the last pose given. A `PRE_PRODUCTION` clip SHALL be visible on its first frame from the start.

#### Scenario: Damaged in the middle
- **WHEN** a structure with a posed clip drops to half health
- **THEN** the damaged model shows the same pose

### Requirement: Charge clip
A `CHARGE` clip SHALL be visible only while a weapon of the entity charges, played once and fitted to the time of the charge whatever its own length and `speed_scale` are. It SHALL be hidden with the shot and when the charge is lost.

#### Scenario: Charge
- **WHEN** half of the charge time has passed
- **THEN** the clip is visible at half its length

#### Scenario: Charge lost
- **WHEN** the weapon loses its target during the charge
- **THEN** the clip is hidden at once
