## MODIFIED Requirements

### Requirement: Entity placement
Clicking a map cell SHALL place the selected entity at that cell through the `EntityFactory` spawn seam. Single-cell entities are centered on the cell. Multi-cell entities (buildings) use foundation-aware positioning. Editor stamps SHALL be detached so they do not register occupancy in the live world. A terrain modifier SHALL paint its foundation cells and leave no entity; the map file keeps them as land types.

#### Scenario: Place single-cell entity
- **WHEN** user clicks cell (5, 3) with an infantry entity selected
- **THEN** entity is created at cell center (5, 3)

#### Scenario: Place multi-cell building
- **WHEN** user clicks cell (5, 3) with a 2×2 building selected
- **THEN** building is positioned via `_cell_origin_world_pos()` to account for foundation footprint

#### Scenario: Editor stamp does not pollute occupancy
- **WHEN** a building is stamped onto a cell in the editor
- **THEN** no occupancy cells are registered in the live SpatialHash

#### Scenario: Cannot place on occupied cell
- **WHEN** user clicks a cell already occupied by another entity
- **THEN** placement is rejected, no entity is created

#### Scenario: Right-click cancels
- **WHEN** user right-clicks during placement mode
- **THEN** placement mode exits, no entity is placed

#### Scenario: Place pavement in the editor
- **WHEN** user clicks a cell with a terrain modifier selected
- **THEN** its foundation cells get the land type and nothing is added to the entity list
