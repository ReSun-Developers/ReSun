# art-component Specification

## Purpose
ArtComponent presents an entity’s models and animations as its health, power and activity change. It coordinates the visible structure and its clips during placement, deployment and sale.

## Requirements

### Requirement: ArtComponent instantiates animation clip models

`ArtComponent` SHALL instantiate every `ArtData.animations` entry with a non-empty `model_path` as its own child node positioned at that entry's `offset`, independently of the base model. Entries with an empty `model_path` SHALL be skipped without error. A clip whose model fails to load SHALL be skipped with a warning and SHALL NOT block the base model or other clips.

#### Scenario: Clip instantiated at its offset
- **WHEN** an `ArtComponent` finalizes a model whose `ArtData.animations` contains an entry with `model_path = "res://games/ts/assets/models/anim/antenna.glb"` and `offset = Vector3(0, 1.5, 0)`
- **THEN** the clip scene is added as a child of the art component and its local position equals `Vector3(0, 1.5, 0)`

#### Scenario: Empty path is skipped
- **WHEN** an animations entry has an empty `model_path`
- **THEN** no node is instantiated for it and no error is raised

#### Scenario: Missing clip model does not block base art
- **WHEN** one animations entry points at a model path that does not exist
- **THEN** that clip is skipped with a warning, the base model still loads, and the other clips still instantiate

### Requirement: ArtComponent drives the model's own AnimationPlayer

For each instantiated clip, `ArtComponent` SHALL locate the first `AnimationPlayer` contained in the clip's scene and drive that player, rather than creating an empty `AnimationPlayer` of its own. The clip SHALL be played using `clip_name` when non-empty, otherwise the player's first animation. Only `ACTIVE` clips SHALL loop, and only when the entry's `loop` flag is true; every other role is a one-shot and SHALL NOT loop regardless of the flag. The player's `speed_scale` SHALL be set from the entry's `speed_scale`. A clip with no `AnimationPlayer` or no matching animation SHALL be skipped without error.

#### Scenario: Model animation plays
- **WHEN** a clip GLB contains an `AnimationPlayer` with an animation named `"rotate"` and the entry sets `clip_name = "rotate"`, `loop = true`
- **THEN** that player's `"rotate"` animation is playing and its `loop_mode` is `LOOP_LINEAR`

#### Scenario: Animation speed applied
- **WHEN** an entry sets `speed_scale = 0.5`
- **THEN** the clip player's `speed_scale` is `0.5`

#### Scenario: One-shot ignores the loop flag
- **WHEN** a `DOOR` entry has `loop = true` (the default) and `clip_name = "open"`
- **THEN** the clip player's `"open"` animation has `loop_mode = LOOP_NONE`

#### Scenario: Model without animations is inert
- **WHEN** a clip GLB contains no `AnimationPlayer`
- **THEN** the clip node is still instantiated but no player is started and no error is raised

### Requirement: Theater suffix resolution for art paths

When `ArtData.new_theater` is true and the active theater id is non-empty, every art path — the base `ArtData.model_path` and each `animations[].model_path` and `damaged_model_path` — SHALL resolve to `<dir>/<base>_<theater>.<ext>` when that file exists, and SHALL otherwise fall back to the authored generic path. When `new_theater` is false or no theater is active, the authored path SHALL be used unchanged.

#### Scenario: Theater variant exists
- **WHEN** the active theater is `"snow"`, `new_theater` is true, and both `gdi_conyard01.glb` and `gdi_conyard01_snow.glb` exist
- **THEN** `gdi_conyard01_snow.glb` is loaded

#### Scenario: Missing variant falls back to generic
- **WHEN** the active theater is `"snow"`, `new_theater` is true, and only `gdi_conyard01.glb` exists
- **THEN** `gdi_conyard01.glb` is loaded

#### Scenario: Theater disabled
- **WHEN** `new_theater` is false and `gdi_conyard01_snow.glb` exists
- **THEN** the authored `gdi_conyard01.glb` is loaded

#### Scenario: No active theater
- **WHEN** no theater is active and `new_theater` is true
- **THEN** the authored generic path is loaded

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

### Requirement: Posed clips
`ArtComponent.pose_clip(role, share)` SHALL hold every clip of `role`, and its damaged model, at a share of the clip's length from 0 to 1. A clip that is created later SHALL have the last pose given. `PRE_PRODUCTION` and `FILL` clips SHALL be visible on their first frame from the start.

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

### Requirement: Clips hidden while offline
An `ACTIVE` clip with `AnimClipData.hidden_offline = true` SHALL be hidden while its structure is offline, or while its energy barrier is off. An energy barrier that is off SHALL count as offline for the lights, the emissive surfaces and the clips of its model. The pieces of a clip's model SHALL fit the neighbours like those of the body, when the art has `connects_to`.

#### Scenario: Beams of a fence
- **WHEN** a laser fence is switched off
- **THEN** its beam clip is hidden and its body stays, and both have the shape of the run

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
