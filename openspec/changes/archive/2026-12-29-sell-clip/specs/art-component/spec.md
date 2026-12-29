## MODIFIED Requirements

### Requirement: Per-animation power gating

On `PowerComponent.power_state_changed(false)`, `ArtComponent` SHALL pause every clip whose entry has `requires_power = true`, regardless of role except a playing `BUILDUP` or `SELL` clip and the `GATE`, `PRE_PRODUCTION`, `CHARGE` and `FILL` clips, and SHALL leave clips with `requires_power = false` playing. On `power_state_changed(true)`, paused `ACTIVE` clips SHALL resume from their preserved playhead; paused one-shot clips SHALL NOT auto-resume and SHALL wait for their next trigger. A `BUILDUP` or `SELL` clip SHALL keep playing, because it stands in for the hidden structure. Clips whose entity has no `PowerComponent` SHALL play unaffected.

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

### Requirement: One-shot lifecycle clips

`ArtComponent` SHALL play role-tagged one-shot clips from sibling signals: a `DOOR` clip plays forward on the factory exit-started trigger and backward on the exit-completed trigger, holding its first frame while idle; a `PRODUCTION` clip plays while a factory is producing/exiting; a `BUILDUP` clip plays once when a building is placed, with the base model, its turrets and all other clips hidden until it finishes and revealed when it completes. A health or power change during buildup SHALL NOT show the base model or another clip early. On placement the clip SHALL be only a visual: the building is usable from the moment it is placed. A building without a `BUILDUP` clip SHALL just appear, without a warning. A clip whose `speed_scale` is 0 or less SHALL NOT hide the building, because it would never finish. Buildup SHALL NOT play for map-load starting bases. A deploy, undeploy or sale plays its clip as a structure transition. A `SELL` clip SHALL be hidden at all other times.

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

#### Scenario: Placed building is usable at once
- **WHEN** a building with a `BUILDUP` clip is placed
- **THEN** its tech, power, radar and production count before the clip has finished

#### Scenario: Map-load base skips buildup
- **WHEN** a starting-base building is created by the map loader rather than placed
- **THEN** no `BUILDUP` clip plays and the building is shown in its normal state

#### Scenario: State change during buildup
- **WHEN** a structure crosses the damaged threshold or loses power while its buildup plays
- **THEN** the base model and ACTIVE clips stay hidden until the buildup finishes

### Requirement: Structure transition clip

`ArtComponent` SHALL show the `BUILDUP` clip in place of the base model, its turrets and all other clips during a structure transition: forward while the structure unfolds, backward while it folds up. A sale of a structure with a usable `SELL` clip SHALL show that clip instead, forward. The clip SHALL play at its own `speed_scale`, because the transition lasts as long as the clip. A model that finishes loading during the transition SHALL start the clip at the elapsed share. When the structure is unfolded, the base model and the other clips SHALL appear. When it is folded up, the base model SHALL NOT appear again. If the structure has no usable `BUILDUP` clip, the base model, its turrets and the other clips SHALL stay visible while it unfolds.

#### Scenario: Unfold
- **WHEN** a structure with a 2 s `BUILDUP` clip is deployed
- **THEN** the clip is at its middle after 1 s, and the base model appears after 2 s

#### Scenario: Fold up
- **WHEN** the structure is undeployed, or sold without a `SELL` clip
- **THEN** the clip plays from its last frame to its first, and the base model does not appear again

#### Scenario: Late model
- **WHEN** the models finish loading after three quarters of the unfolding
- **THEN** the clip starts at three quarters

#### Scenario: Sale during the buildup
- **WHEN** a structure without a `SELL` clip is sold while its `BUILDUP` clip plays
- **THEN** the clip plays backward from its last frame for its full length, and the base model does not appear when it ends

#### Scenario: Deploy without a clip
- **WHEN** a structure without a `BUILDUP` clip is deployed
- **THEN** it shows its normal look from the first frame

#### Scenario: Sale with a SELL clip
- **WHEN** a structure with a `BUILDUP` and a `SELL` clip is sold, at rest or while its buildup plays
- **THEN** the `SELL` clip plays from its first frame to its last, and the base model does not appear again

#### Scenario: Both animations in one model
- **WHEN** a `BUILDUP` and a `SELL` entry name the same model and different animations
- **THEN** each entry plays its own animation

### Requirement: Optional buildup shading

`ArtComponent` SHALL apply `AnimClipData.buildup_shading` only to a `BUILDUP` or `SELL` clip with that resource assigned. On a `SELL` clip the effect SHALL run in reverse, from full colour to grey. On supported opaque surfaces, the effect SHALL use the player's normalized animation position to reveal surface detail over grey grain and blend in the authored material, including the current team colour and power state. The settings SHALL control grain size, noise strength and the start and end of the colour blend. Each player SHALL control its own progress.

#### Scenario: Default settings on an enabled clip
- **WHEN** a buildup with a new `BuildupShading` resource plays forward
- **THEN** the surfaces start grey, colour blends in linearly from 50% to 90%, and the final tenth shows the full material

#### Scenario: Sale or late model load
- **WHEN** a player reverses or seeks to a pose
- **THEN** shading matches that same pose in forward playback, regardless of playback speed or the position of another instance

#### Scenario: Unconfigured buildup or another role
- **WHEN** a buildup has no shading resource or the clip has another role
- **THEN** the clip retains its normal materials

#### Scenario: Shaded SELL clip
- **WHEN** a `SELL` clip with a new `BuildupShading` resource plays
- **THEN** its first tenth shows the full material, colour fades out from 10% to 50%, and it ends grey
