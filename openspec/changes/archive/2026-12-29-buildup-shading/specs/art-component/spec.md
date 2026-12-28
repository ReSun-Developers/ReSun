## ADDED Requirements

### Requirement: Optional buildup shading

`ArtComponent` SHALL apply `AnimClipData.buildup_shading` only to a `BUILDUP` clip with that resource assigned. On supported opaque surfaces, the effect SHALL use the player's normalized animation position to reveal surface detail over grey grain and blend in the authored material, including the current team colour and power state. The settings SHALL control grain size, noise strength and the start and end of the colour blend. Each player SHALL control its own progress.

#### Scenario: Default settings on an enabled clip
- **WHEN** a buildup with a new `BuildupShading` resource plays forward
- **THEN** the surfaces start grey, colour blends in linearly from 50% to 90%, and the final tenth shows the full material

#### Scenario: Sale or late model load
- **WHEN** a player reverses or seeks to a pose
- **THEN** shading matches that same pose in forward playback, regardless of playback speed or the position of another instance

#### Scenario: Unconfigured buildup or another role
- **WHEN** a buildup has no shading resource or the clip has another role
- **THEN** the clip retains its normal materials
