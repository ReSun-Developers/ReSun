## ADDED Requirements

### Requirement: Everybody in a cell
`SpatialHash.get_cell_victims(cell, height, shooter)` SHALL return every living unit in the cell whose feet are at most 0.5 units above and 2.5 units below `height`, and the structure that has the cell in its foundation, whatever their player. It SHALL leave out `shooter`, units under the ground and entities that are gone since the last rebuild.

#### Scenario: Shared cell
- **WHEN** a vehicle and an infantry unit stand in one cell
- **THEN** both are returned

#### Scenario: Edge of a structure
- **WHEN** the cell is a corner of a structure's foundation
- **THEN** the structure is returned once
