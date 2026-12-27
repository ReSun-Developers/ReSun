# lat-blending Specification

## Purpose
How the ground shows the LAT of each cell: which cell lies on top, how neighbouring LATs blend with one mask, and where the ground textures come from.

## Requirements

### Requirement: Placing a LAT on cells
`TerrainSystem.paint_land_type(cells, land_type_id)` SHALL place a LAT on one or more cells and return the cells that have it. A cell SHALL take a LAT when it is inside the map and its present land type is a LAT, whatever LAT that is and whether the cell is flat or a slope. Other cells SHALL be skipped. `can_paint_land_type(cell)` SHALL answer this for one cell. `set_land_type` stays the raw setter without these checks.

#### Scenario: LAT over another LAT and on a slope
- **WHEN** pavement is placed on a green cell and on a slope cell
- **THEN** both have the land type `pavement`

#### Scenario: Own tiles refuse
- **WHEN** pavement is placed on a water cell and the clear cell beside it
- **THEN** only the clear cell changes

### Requirement: The LAT placed last lies on top
Each cell SHALL have a layer number. All cells of one placement SHALL get the same layer: the highest among the neighbours outside the placement, counted one higher for a neighbour with another land type. A cell without a known layer SHALL have the `lat_priority` of its land type. Cells with equal layers SHALL be ordered by `lat_priority`, then by id.

#### Scenario: Pavement on grass
- **WHEN** one pavement cell is placed on green ground
- **THEN** its layer is higher than that of the cells around it

#### Scenario: Grass into pavement
- **WHEN** one green cell is then placed into a pavement patch
- **THEN** the green cell has the higher layer

#### Scenario: Growing a patch
- **WHEN** a cell is added to a patch of the same LAT
- **THEN** no edge appears between them

### Requirement: Edges between LATs
The terrain SHALL blend neighbouring cells with one mask for all pairs of LATs. The cell with the higher layer SHALL hold the edge inside itself, and nothing SHALL spill onto the lower cell. The mask SHALL come from the eight neighbours: sides and corners that touch the same LAT stay full. The middle of a single cell and of a strip one cell wide SHALL be solid. All edges SHALL be soft and ragged. The raggedness SHALL depend only on the position on the map. Where more than two LATs meet, all of them SHALL blend, and both sides of every cell border SHALL agree. Land types that join (`joins`) SHALL meet without an edge. The border of the map SHALL have no edge.

#### Scenario: Single cell
- **WHEN** one pavement cell lies on green ground
- **THEN** its middle shows only pavement, its border shows green, and the green cells around it show only green, with no clear in between

#### Scenario: Three layers in one corner
- **WHEN** sand, green and pavement with three different layers meet in one corner
- **THEN** all three show there, and no cell border shows a step

#### Scenario: Pavement beside a road
- **WHEN** a pavement cell lies beside a road cell and a clear cell
- **THEN** it has an edge towards the clear cell only

#### Scenario: Same look after loading
- **WHEN** a map is saved and loaded
- **THEN** every edge has the same shape as before

### Requirement: LATs on slopes
The mask and the ground texture SHALL be looked up by the position on the map seen from above, so that a patch across a slope or a slope corner has no seam and no gap.

#### Scenario: Patch across a slope
- **WHEN** the same patch lies on flat ground and across a slope
- **THEN** both look the same from above

### Requirement: Ground textures per theater
`GroundArtData` SHALL name the texture set of one LAT (albedo, optional normal and roughness), its size on the ground, and replacements per theater. Only the surfaces of the terrain model whose material is listed in `TerrainArtData.ground_materials` SHALL take them; water, cliff, shore and road surfaces SHALL keep their own art. A land type without a texture SHALL show the default ground. Without any ground texture in the theater the terrain SHALL keep the materials of its model.

#### Scenario: New LAT as data
- **WHEN** a land type with `is_lat` and a texture set is added as data only
- **THEN** it can be placed and blends with every existing LAT

#### Scenario: No textures
- **WHEN** no `GroundArtData` resolves for the theater
- **THEN** every tile renders with the material of the terrain model

### Requirement: Changing a LAT at runtime
`TerrainSystem` SHALL emit `land_type_changed(cell)` when the painted land type or the layer of a cell changes. The renderer SHALL then update that cell without rebuilding tiles. Only that cell and its eight neighbours SHALL look different.

#### Scenario: One cell changes
- **WHEN** the LAT of one cell changes
- **THEN** no tile instance is rebuilt, and cells that do not touch it keep their look

#### Scenario: Nothing changes
- **WHEN** a cell gets the land type and layer it already has
- **THEN** no signal is emitted
