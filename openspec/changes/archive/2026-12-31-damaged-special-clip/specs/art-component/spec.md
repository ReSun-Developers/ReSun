# art-component Specification

## MODIFIED Requirements

### Requirement: Damaged-state clip swap

`ArtComponent` SHALL connect to `HealthComponent.health_changed` and, while an ACTIVE, DOOR, UNDER_DOOR, PRODUCTION, SPECIAL, GATE, PRE_PRODUCTION, CHARGE or FILL clip entry has a non-empty `damaged_model_path`, SHALL hide the normal clip node and show the damaged node (playing the damaged animation; the others have the pose of the normal node) when the health ratio is at or below 0.5, and SHALL show the normal node again and hide the damaged node when the ratio rises above 0.5. Entries without a `damaged_model_path` SHALL be unaffected. An entity without a `HealthComponent` SHALL keep its normal clips.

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

`ArtComponent.play_clip(role, clip_name, loop)` SHALL show every clip of `role` whose model has the animation `clip_name`, and play it from its start, once or in a loop. An empty `clip_name` SHALL mean the animation that the entry names. An animation played once SHALL hold its last frame, and `clip_finished(role, clip_name)` SHALL be emitted at its end. When no clip of the role has the animation, the call SHALL change nothing and return `false`. `rest_clip(role)` SHALL end the playing: a `SPECIAL` clip returns to the first frame of its entry's animation and stays visible, any other role except `ACTIVE` and `DOOR` is hidden. A `SPECIAL` clip SHALL be visible on that first frame from the start. A clip that pauses because of missing power SHALL go on when power returns, and one that is played without power SHALL wait on its first frame. Both calls SHALL leave `GATE`, `PRE_PRODUCTION`, `CHARGE` and `FILL` clips alone, and `play_clip` SHALL return `false` for these roles.

#### Scenario: Played once
- **WHEN** a clip is played without a loop and its animation ends
- **THEN** it holds the last frame and `clip_finished` is emitted

#### Scenario: Special clip at rest
- **WHEN** a structure with a `SPECIAL` clip is idle
- **THEN** the clip is visible on the first frame of its entry's animation

#### Scenario: Played without power
- **WHEN** a service depot without power starts a repair
- **THEN** its light and its arm stand on their first frame until power returns

#### Scenario: Missing animation
- **WHEN** no clip of the role has the asked animation
- **THEN** `play_clip` returns `false` and nothing changes

## ADDED Requirements

### Requirement: Damaged special clip
The damaged model of a `SPECIAL` clip SHALL follow the intact one like the damaged model of a door, in every animation that is played by name and at rest: always at the same share of the animation of the same name, in the same time and with the same loop, whatever its own length is. So a swap, by damage or by repair, SHALL NOT move or restart the clip. The damaged model SHALL NOT be a frame ahead or behind, also when one animation follows another at once. Each `SPECIAL` clip of a structure SHALL do so on its own. Missing power, the `BUILDUP` and `SELL` clips and a new owner SHALL act on both models alike. `clip_finished` SHALL come once, from the intact model. When only the intact model has an animation, the damaged one SHALL hold its pose until the next animation that it has. Without a damaged model, or when it cannot be loaded, the intact one SHALL stay. The damaged model SHALL be loaded ahead of time together with the others.

#### Scenario: Damaged while the arm works
- **WHEN** a service depot drops to half health while its arm extends, works or retracts
- **THEN** the damaged arm goes on from the same place, and ends folded in

#### Scenario: Repaired while the arm works
- **WHEN** the depot rises above half health in the middle of an animation
- **THEN** the intact arm takes over at the same place and goes on

#### Scenario: Blackout
- **WHEN** the depot loses power, is damaged and gets power again
- **THEN** the damaged arm stands where the intact one stopped, and goes on from there

#### Scenario: Two special clips
- **WHEN** a damaged structure plays an animation that only one of its two `SPECIAL` clips has
- **THEN** the damaged model of that clip plays it and the other one stays at rest

#### Scenario: No damaged model
- **WHEN** a structure whose `SPECIAL` clip has no `damaged_model_path` drops to half health
- **THEN** the intact model stays and goes on
