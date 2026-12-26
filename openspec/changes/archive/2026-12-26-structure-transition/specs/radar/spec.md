## MODIFIED Requirements

### Requirement: RadarSystem autoload aggregates per-player radar availability

The system SHALL provide a `RadarSystem` autoload singleton that maintains a registry of all `RadarComponent` nodes present in the scene tree. For each registered component, `RadarSystem` SHALL resolve the owning player via the entity's `StatsComponent.player_id`. A player SHALL be considered radar-available when at least one registered `RadarComponent` owned by that player reports `has_radar() == true`. Registration SHALL be driven by scene-tree `node_added`/`node_removed` signals so that radar structures reach the system through every spawn path (player placement, map-load starting bases, MCV deploy) and leave it on free or destruction. A structure that unfolds after a deploy SHALL be registered when it is unfolded.

#### Scenario: Register on placement
- **WHEN** a building with a `RadarComponent` (`radar = true`) is placed by a player
- **THEN** `RadarSystem.player_has_radar(owner_id)` returns true

#### Scenario: Unregister on destruction or sale
- **WHEN** the last radar-available structure owned by a player is destroyed or sold
- **THEN** `RadarSystem.player_has_radar(owner_id)` returns false

#### Scenario: Per-player isolation
- **WHEN** player 0 owns an online radar and player 1 owns none
- **THEN** `player_has_radar(0)` is true and `player_has_radar(1)` is false

#### Scenario: Entity without RadarComponent is ignored
- **WHEN** an entity without a `RadarComponent` is added or removed
- **THEN** `RadarSystem` availability results are unchanged
