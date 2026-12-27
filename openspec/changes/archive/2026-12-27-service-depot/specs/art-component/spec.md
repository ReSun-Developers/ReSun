## ADDED Requirements

### Requirement: Clips played by name

`ArtComponent.play_clip(role, clip_name, loop)` SHALL show every clip of `role` whose model has the animation `clip_name`, and play it from its start, once or in a loop. An empty `clip_name` SHALL mean the animation that the entry names. An animation played once SHALL hold its last frame, and `clip_finished(role, clip_name)` SHALL be emitted at its end. When no clip of the role has the animation, the call SHALL change nothing and return `false`. `rest_clip(role)` SHALL end the playing: a `SPECIAL` clip returns to the first frame of its entry's animation and stays visible, any other role except `ACTIVE` and `DOOR` is hidden. A `SPECIAL` clip SHALL be visible on that first frame from the start. A clip that pauses because of missing power SHALL go on when power returns. Both calls SHALL leave a `GATE` clip alone, and `play_clip` SHALL return `false` for that role.

#### Scenario: Played once
- **WHEN** a clip is played without a loop and its animation ends
- **THEN** it holds the last frame and `clip_finished` is emitted

#### Scenario: Special clip at rest
- **WHEN** a structure with a `SPECIAL` clip is idle
- **THEN** the clip is visible on the first frame of its entry's animation

#### Scenario: Missing animation
- **WHEN** no clip of the role has the asked animation
- **THEN** `play_clip` returns `false` and nothing changes
