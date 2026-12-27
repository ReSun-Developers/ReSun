# terrain-catalog

## MODIFIED Requirements

### Requirement: TerrainCatalog registry
The system SHALL provide a `TerrainCatalog` autoload (`scripts/core/TerrainCatalog.gd`) that scans the terrain subdirectories (`terrain_objects/`, `art/terrain/`, `theaters/`) of each data-set layer root of the active game — as resolved by GameContext at select time — and caches `TerrainObject`, `TerrainArtData`, `GroundArtData`, and `TheaterData` resources by id. The scan SHALL recurse into subdirectories and register only resources of the expected type. The catalog SHALL expose `get_object(id)`, `get_art(id)`, `get_ground_art(land_type_id)`, and `get_theater(id)`.

#### Scenario: Objects scanned and cached
- **WHEN** the catalog scans `games/ts/terrain_objects/`
- **THEN** every `<base>_<dir>` TerrainObject resolves via `get_object(id)`

#### Scenario: Art entries scanned and cached
- **WHEN** the catalog scans `games/ts/art/terrain/`
- **THEN** every per-element TerrainArtData resolves via `get_art(id)`

#### Scenario: Ground art scanned and cached
- **WHEN** the catalog scans `games/ts/art/terrain/ground/`
- **THEN** every LAT's `GroundArtData` resolves via `get_ground_art(land_type_id)`

#### Scenario: Theaters scanned and cached
- **WHEN** the catalog scans `games/ts/theaters/`
- **THEN** every TheaterData resolves via `get_theater(id)`

#### Scenario: Unknown id returns null
- **WHEN** `get_object`, `get_art`, or `get_theater` is called with an unregistered id
- **THEN** it returns null without error

### Requirement: Active theater from map authority
The system SHALL select the active theater from the map JSON: `MapLoader` SHALL read the map's `theater_id` and pass it to `TerrainCatalog.set_active_theater(theater_id)`. `TerrainCatalog` SHALL expose `get_active_theater()` returning the selected theater, falling back to the first registered theater when none is set. Setting an unknown id SHALL fall back to the first registered theater and emit a warning. `GlobalRules` SHALL NOT own theater selection. The catalog SHALL emit `theater_changed` when the active theater becomes another one.

#### Scenario: Map theater_id selects the theater
- **WHEN** a map with `"theater_id": "snow"` is loaded
- **THEN** `get_active_theater()` returns the `snow` theater

#### Scenario: No active theater uses the first registered
- **WHEN** no theater has been selected
- **THEN** `get_active_theater()` returns the first registered theater

#### Scenario: Unknown theater id falls back
- **WHEN** `set_active_theater("not_a_theater")` is called
- **THEN** the active theater is the first registered and a warning is emitted

#### Scenario: Change is reported
- **WHEN** the active theater changes from `temperate` to `snow`
- **THEN** `theater_changed` is emitted once, and selecting `snow` again emits nothing
