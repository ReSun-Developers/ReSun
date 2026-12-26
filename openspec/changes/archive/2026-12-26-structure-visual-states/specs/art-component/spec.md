## ADDED Requirements

### Requirement: Damaged base model

When `ArtData.damaged_model_path` is set, `ArtComponent` SHALL show that model in place of the base model while the health ratio is at or below 0.5, and SHALL show the base model again above 0.5. At most one of the two bodies SHALL be visible at any time. The path SHALL follow the theater suffix rule. An empty or unloadable path SHALL leave the base model in place. Instanced units SHALL ignore the field.

#### Scenario: Swap at the threshold
- **WHEN** a structure with a damaged model drops to exactly 50% health
- **THEN** only the damaged body is visible

#### Scenario: Swap back on repair
- **WHEN** the structure is repaired above 50% health
- **THEN** only the base body is visible

#### Scenario: Damage during buildup
- **WHEN** a structure falls to 40% health while its buildup plays
- **THEN** no body is visible during the buildup, and the damaged body is visible when it finishes

#### Scenario: No damaged model
- **WHEN** a structure without `damaged_model_path` falls below 50% health
- **THEN** its base model stays visible

### Requirement: Power gating of model lights and emissive surfaces

While a structure is offline, `ArtComponent` SHALL turn off every `Light3D` and all surface emission in the visible body, and SHALL restore both when it is online. A node whose name starts with `LIGHT_ALWAYS_` SHALL be exempt together with its children. Turning a light off SHALL NOT hide objects parented to it. In an animation clip, lights and emission SHALL be gated only when the entry has `requires_power = true`. Emission SHALL be scaled through the per-instance shader uniform `emission_scale`; a `BaseMaterial3D`, which cannot declare it, SHALL use one dark copy per material, shared by all entities. Shared materials SHALL NOT be modified.

#### Scenario: Blackout
- **WHEN** a structure with a `LIGHT_door` light and emissive windows goes offline
- **THEN** the light is off and the windows do not emit, until the structure is online again

#### Scenario: Exempt light
- **WHEN** the same structure has a `LIGHT_ALWAYS_beacon` light
- **THEN** the beacon stays on during the blackout

#### Scenario: Object parented to a light
- **WHEN** a lamp housing is a child of `LIGHT_door` and the structure goes offline
- **THEN** the light is off and the housing stays visible

#### Scenario: Other structures are unaffected
- **WHEN** two structures of one type are offline and a third is online
- **THEN** the two share one dark material and the third still emits

#### Scenario: Shader material
- **WHEN** a structure whose shader declares `emission_scale` goes offline
- **THEN** its instance value is 0 and its material is unchanged

## MODIFIED Requirements

### Requirement: Per-animation power gating

On `PowerComponent.power_state_changed(false)`, `ArtComponent` SHALL pause every clip whose entry has `requires_power = true`, regardless of role except `BUILDUP`, and SHALL leave clips with `requires_power = false` playing. On `power_state_changed(true)`, paused `ACTIVE` clips SHALL resume from their preserved playhead; paused one-shot clips SHALL NOT auto-resume and SHALL wait for their next trigger. A `BUILDUP` clip SHALL keep playing, because a paused one would leave the structure hidden. Clips whose entity has no `PowerComponent` SHALL play unaffected.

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

### Requirement: One-shot lifecycle clips

`ArtComponent` SHALL play role-tagged one-shot clips from sibling signals: a `DOOR` clip plays forward on the factory exit-started trigger and backward on the exit-completed trigger, holding its first frame while idle; a `PRODUCTION` clip plays while a factory is producing/exiting; a `BUILDUP` clip plays once when a building is placed, with the base model and ACTIVE clips hidden until it finishes and revealed when it completes. A health or power change during buildup SHALL NOT show the base model or an ACTIVE clip early. Buildup SHALL NOT play for map-load starting bases or deployed structures that did not go through placement.

#### Scenario: Door opens then closes
- **WHEN** a factory begins a unit exit and later reports the exit completed
- **THEN** the `DOOR` clip plays forward to its end frame on start and backward to its first frame on completion

#### Scenario: Idle door holds first frame
- **WHEN** a `DOOR` clip is not playing
- **THEN** the door mesh shows its first frame

#### Scenario: Production clip during exit
- **WHEN** a factory is busy producing or exiting a unit
- **THEN** the `PRODUCTION` clip is playing and stops when the factory is no longer busy

#### Scenario: Buildup reveal on completion
- **WHEN** a building is placed with a `BUILDUP` clip
- **THEN** the base model and ACTIVE clips are hidden while the buildup plays and become visible when it finishes

#### Scenario: Map-load base skips buildup
- **WHEN** a starting-base building is created by the map loader rather than placed
- **THEN** no `BUILDUP` clip plays and the building is shown in its normal state

#### Scenario: State change during buildup
- **WHEN** a structure crosses the damaged threshold or loses power while its buildup plays
- **THEN** the base model and ACTIVE clips stay hidden until the buildup finishes
