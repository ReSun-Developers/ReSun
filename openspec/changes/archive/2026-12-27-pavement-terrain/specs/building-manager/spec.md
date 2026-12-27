## MODIFIED Requirements

### Requirement: Placement validation

`can_place(building_type, origin_cell)` SHALL check every foundation cell for map bounds and play-area bounds, SHALL delegate cell availability and terrain height variation to `FoundationComponent.footprint_buildable(building_type.foundation, origin_cell)`, and SHALL enforce the adjacency requirement `building_type.adjacent`. The adjacency requirement SHALL measure the number of empty cells between the new footprint and existing friendly footprints (Chebyshev, nearest cells): a building with `adjacent = N > 0` SHALL be placeable when and only when some friendly occupied cell lies within Chebyshev distance `N + 1` of some footprint cell (gap `<= N`). This diverges from Tiberian Sun, where `Adjacent = 0` means must-touch and negative values disable placement — in this remake `adjacent <= 0` SHALL mean no requirement (relied on by construction yard placement). Under debug place-anywhere mode only the map-bounds check applies.

For an upgrade, `can_place` SHALL instead be true only when `origin_cell` is in the footprint of a structure that takes it (see `building-upgrades`), with or without the place-anywhere mode. While an upgrade is being placed, the pointer SHALL pick the structure it is on before the ground behind it, only the footprints of fitting hosts SHALL be marked, and the preview SHALL stand in the slot the upgrade would get.

For a terrain modifier, `can_place` SHALL instead follow `terrain-modifiers`: one foundation cell that can change is enough.

#### Scenario: Valid placement
- **WHEN** all foundation cells are free, in bounds, height variation is within limit, and any adjacency requirement is satisfied
- **THEN** `can_place()` returns true

#### Scenario: Cell occupied by building
- **WHEN** any foundation cell overlaps an existing building's footprint
- **THEN** `can_place()` returns false

#### Scenario: Cell has resource
- **WHEN** any foundation cell contains a resource entity
- **THEN** `can_place()` returns false

#### Scenario: Height variation too steep
- **WHEN** max height - min height across foundation cells exceeds `TerrainSystem.HEIGHT_STEP`
- **THEN** `can_place()` returns false

#### Scenario: Adjacency gap exceeds requirement
- **WHEN** `building_type.adjacent = N > 0` and no friendly building has an occupied cell within Chebyshev distance `N + 1` of any footprint cell (every friendly footprint is more than `N` empty cells away)
- **THEN** `can_place()` returns false

#### Scenario: Adjacency gap within requirement
- **WHEN** `building_type.adjacent = N > 0` and a friendly building has an occupied cell at Chebyshev distance `d` from some footprint cell with `d - 1 <= N` (touching, `d = 1`, always qualifies)
- **THEN** the adjacency check passes

#### Scenario: Adjacent = 2 boundary
- **WHEN** `building_type.adjacent = 2` and the nearest friendly occupied cell is exactly 3 cells (2-cell gap) from the nearest footprint cell
- **THEN** the adjacency check passes
- **WHEN** the nearest friendly occupied cell is exactly 4 cells (3-cell gap) away
- **THEN** the adjacency check fails

#### Scenario: No adjacency requirement
- **WHEN** `building_type.adjacent <= 0`
- **THEN** the adjacency check always passes

#### Scenario: Debug place-anywhere mode
- **WHEN** `Cheats.place_anywhere == true`
- **THEN** only bounds check is enforced, cell/height/adjacency checks are skipped

#### Scenario: Upgrade in place-anywhere mode
- **WHEN** `Cheats.place_anywhere == true` and an upgrade is placed on free ground
- **THEN** `can_place()` returns false

#### Scenario: Terrain modifier on partly blocked ground
- **WHEN** a terrain modifier covers a free cell and a water cell within its reach
- **THEN** `can_place()` returns true

### Requirement: Building placement
`place_building(building_type, origin_cell)` SHALL validate placement, deduct cost (unless the entity is production-paid), enter the entity through the spawn seam, flatten terrain under the footprint via `TerrainSystem.flatten_footprint`, and emit `building_placed`. Footprint occupancy, building-registry entry, prerequisite counts, and death wiring SHALL be established by the spawn seam and the building's own registration lifecycle, not by `place_building`, so map-loaded and deployed buildings receive the same registration. A terrain modifier SHALL change the ground instead: no entity, no flattening and no `building_placed`.

#### Scenario: Place building with deduction
- **WHEN** `place_building()` is called for a building not already paid through the production queue
- **THEN** cost is deducted from the player's credits via EconomyManager

#### Scenario: Place building with skip deduction
- **WHEN** the building's ready entry already exists in the production queue
- **THEN** cost is NOT deducted again

#### Scenario: Place building registers cells
- **WHEN** a 2×2 building is placed at cell (5, 3)
- **THEN** cells (5,3), (6,3), (5,4), (6,4) are registered in SpatialHash

#### Scenario: Place building registers bib cells
- **WHEN** a building with bib cells is placed
- **THEN** bib cells are registered separately in SpatialHash and are excluded from the occupied building cells

#### Scenario: Place building flattens terrain
- **WHEN** a building is placed over a footprint with a one-step height variation
- **THEN** the footprint region is levelled to its maximum height

#### Scenario: Place building resumes production
- **WHEN** a building from the production queue is placed
- **THEN** `ProductionManager.clear_waiting_for_placement()` is called

#### Scenario: Placement does not register twice
- **WHEN** a building is placed through build mode
- **THEN** its footprint is registered exactly once, by its entry into the world, and it appears in the building registry exactly once

#### Scenario: Place a terrain modifier
- **WHEN** `place_building()` is called for a terrain modifier
- **THEN** its cells change their land type, it is paid like a building, and no entity enters the world
