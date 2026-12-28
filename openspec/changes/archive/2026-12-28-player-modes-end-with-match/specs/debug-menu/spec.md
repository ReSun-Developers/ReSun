## MODIFIED Requirements

### Requirement: Debug overlays
The system SHALL provide 7 toggleable debug overlays, each controlled by a checkbox in the Overlays section of the debug panel. Overlays SHALL redraw every frame when enabled and clean up their visuals when disabled.

#### Scenario: Pathfinding overlay
- **WHEN** the "Pathfinding lines" checkbox is enabled
- **THEN** green/gray lines are drawn showing movement paths for entities with active movement commands, also for entities that appear later

#### Scenario: Pathfinding lines end with their entity
- **WHEN** an entity leaves the scene while it moves, or its match ends
- **THEN** its line is removed

#### Scenario: Spatial hash grid overlay
- **WHEN** the "Spatial hash grid" checkbox is enabled
- **THEN** grid lines are drawn for each spatial hash cell that has entities

#### Scenario: Entity bounds overlay
- **WHEN** the "Entity bounds" checkbox is enabled
- **THEN** selection box outlines are drawn around every entity using FoundationComponent.cell_size for buildings and a default 1x1 for non-buildings

#### Scenario: Health bars overlay
- **WHEN** the "Health bars" checkbox is enabled
- **THEN** the existing SelectionOverlay health bars become visible, showing segmented health bars above selected/hovered entities

#### Scenario: Entity IDs overlay
- **WHEN** the "Entity IDs + Health" checkbox is enabled
- **THEN** a Label is drawn above every entity showing StatsComponent.display_name, StatsComponent.id, and HealthComponent current/max health

#### Scenario: Occupied cells overlay
- **WHEN** the "Occupied cells" checkbox is enabled
- **THEN** colored outlines are drawn for occupied cells: green for building cells, red for blocked cells (idle units)

#### Scenario: Map bounds overlay
- **WHEN** the "Map Bounds" checkbox is enabled
- **THEN** `BoundsSystem.show_bounds` becomes true and both outer (red) and visible (blue) bounds meshes become visible, rendering in x-ray mode through terrain

#### Scenario: Overlay cleanup on disable
- **WHEN** user disables an overlay
- **THEN** all meshes and canvas items created by that overlay are removed from the scene

#### Scenario: Overlays stay on in the next match
- **WHEN** a match replaces another one while an overlay is enabled
- **THEN** the overlay stays enabled, and the debug panel of the new match shows its checkbox as checked

### Requirement: Cheat toggles

The system SHALL provide 5 independent cheat toggles in the Cheats section: No prerequisites, No build time, No cost, Place anywhere, Force radar online. Each toggle SHALL persist its state across panel open/close cycles. Cheat flags are stored on the shared `Cheats` value, which the debug panel writes and other systems read directly by identifier — the panel holds no cheat state and consumers do not read it via group reference. The Force radar online toggle SHALL set `RadarSystem.force_online` (the single source of truth for the override), and resetting it SHALL restore normal radar availability.

#### Scenario: No prerequisites toggle
- **WHEN** the "No prerequisites" toggle is enabled
- **THEN** PrerequisiteSystem.can_build() returns true for all entities, bypassing both prerequisite checks and build_limit checks
- **AND** the Sidebar build menu refreshes to show all entities

#### Scenario: No build time toggle
- **WHEN** the "No build time" toggle is enabled
- **THEN** entity build_time is treated as 0, causing ProductionManager to complete production immediately

#### Scenario: No cost toggle
- **WHEN** the "No cost" toggle is enabled
- **THEN** EconomyManager.deduct() is a no-op (returns true without deducting credits)

#### Scenario: Place anywhere toggle
- **WHEN** the "Place anywhere" toggle is enabled
- **THEN** BuildingManager.can_place() returns true for any cell (skips foundation, terrain, and bib checks)
- **AND** EntityPlacer arms the free-placement session for any entity type clicked in the build menu

#### Scenario: Non-building entity placement
- **WHEN** "Place anywhere" is enabled and user clicks a unit/infantry cameo in the build menu
- **THEN** the unit enters placement mode with a preview ghost via EntityPlacer, and clicking a non-blocked ground cell spawns the unit

#### Scenario: Force radar online toggle
- **WHEN** the "Force radar online" toggle is enabled while the local player owns no radar structure
- **THEN** `RadarSystem.force_online` becomes true and the gameplay minimap renders live instead of the offline placeholder

#### Scenario: Cheats stay on in the next match
- **WHEN** a match replaces another one while some cheats are on, whatever the new map contains
- **THEN** these cheats stay on and the debug panel of the new match shows exactly these toggles as on

#### Scenario: Placing ends with the match
- **WHEN** a match starts while "Place anywhere" is on
- **THEN** the toggle stays on, but no free-placement session runs until the player clicks a cameo

## REMOVED Requirements

### Requirement: Scene change reset

**Reason**: Cheats and overlays stay on in the next match, and the panel shows them as they are. The reset ran for any node whose name starts with "Map", so it depended on whether the map had players.
**Migration**: The placing session, its preview and the selection end with the match (see match-root).
