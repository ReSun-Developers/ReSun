# bridges

## MODIFIED Requirements

### Requirement: Bridge-end stamping and cell-pin persistence
A runtime stamp-to-grid consumer SHALL apply a bridge-end `TerrainObject`'s per-cell `land` and `corners` to the terrain grid at its placement and pin the affected cells using the existing `cell_pins` overlay. The pinned cells SHALL reject later height edits, and the road-cut geometry SHALL remain fixed. Persistence SHALL use the map JSON of all stamps (`cell_pins`, `pin_corners`) and SHALL NOT introduce a section for bridge ends. A map without the `cell_pins` key SHALL load with no stamped ends.

#### Scenario: Stamping applies land and corners
- **WHEN** a bridge-end `TerrainObject` is stamped at a placement
- **THEN** each of its cells receives the object's `land` and `corners` on the grid

#### Scenario: Stamped cells are pinned
- **WHEN** a bridge-end object is stamped
- **THEN** its cells are pinned so later height edits do not deform the cut

#### Scenario: Ends round-trip through cell_pins
- **WHEN** a map with a stamped bridge end is exported and re-imported
- **THEN** the pin entries restore the end cells and their geometry

#### Scenario: Absent key loads clean
- **WHEN** a map with no `cell_pins` key is imported
- **THEN** no cells are pinned or stamped
