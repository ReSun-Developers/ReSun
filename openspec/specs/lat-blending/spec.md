# lat-blending Specification

## Purpose
How the ground shows the LAT of each cell: which cell lies on top, how neighbouring LATs blend with one mask, how cliffs and slopes count, and where the ground textures come from.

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
The terrain SHALL blend neighbouring cells with one mask for all pairs of LATs. The edge between two LATs SHALL lie on the border of their cells and reach equally far to both sides, less than a quarter of a cell. The lower cell SHALL draw the part that spills onto it. So a patch SHALL look as large as its cells, also a single cell and a strip one cell wide, and the middle of every cell SHALL be solid. There is no other place for the edge and no setting for it. Which cell lies on top SHALL decide the course of the edge, and which LAT covers the others where more than two meet. All edges SHALL be soft and ragged. The raggedness SHALL depend only on the position on the map. Where more than two LATs meet, all of them SHALL blend, and both sides of every cell border SHALL agree. Land types that join (`joins`) SHALL meet without an edge. The border of the map SHALL have no edge.

#### Scenario: Single cell
- **WHEN** one pavement cell lies on green ground
- **THEN** its middle shows only pavement, pavement and green blend across its border with no clear in between, and the pavement covers as much ground as one cell

#### Scenario: Strip
- **WHEN** a strip of sand one cell wide lies on clear ground
- **THEN** it is one cell wide on average

#### Scenario: Pavement on grass and grass on pavement
- **WHEN** a pavement cell is placed on green ground, and elsewhere on the same kind of map a green cell on pavement at the same place
- **THEN** both cells have the same outline

#### Scenario: Three layers in one corner
- **WHEN** sand, green and pavement with three different layers meet in one corner
- **THEN** all three show there, and no cell border shows a step

#### Scenario: Pavement beside a road
- **WHEN** a pavement cell lies beside a road cell and a clear cell
- **THEN** it has an edge towards the clear cell only

#### Scenario: Same look after loading
- **WHEN** a map is saved and loaded
- **THEN** every edge has the same shape as before

### Requirement: No blending across a cliff
Where the ground of two neighbouring cells does not meet along their whole common border, a cliff stands between them, and neither SHALL show the LAT of the other across it. `TerrainSystem.has_cliff_towards(cell, side)` SHALL answer this from the corner heights that a stamped terrain object gives its cells. A slope goes on across the border, so slopes and ramps SHALL keep blending with all cells they meet. Around the end of a cliff, where the ground is whole again, the cells SHALL blend from the end point on, and no border without a cliff SHALL show a step. A map SHALL load with the cliffs it was saved with (`pin_corners`). A bridge deck is an entity above the ground and SHALL change nothing. Ground on tiles of their own (cliff, shore, water, road) SHALL blend as default ground.

#### Scenario: Two LATs at a cliff
- **WHEN** sand lies on the high side of a cliff and green on the low side
- **THEN** the sand is full up to the face and the green is full from the face on

#### Scenario: The cliff ends
- **WHEN** the low ground rises until it meets the high ground
- **THEN** the LATs blend from that point on, without a step

#### Scenario: Ramp beside a cliff
- **WHEN** a paved ramp leads up between two cliffs
- **THEN** the pavement blends with the ground above and below the ramp and does not show on the high ground beside it

#### Scenario: Stamping at runtime
- **WHEN** a cliff is stamped or a pin is removed
- **THEN** `cliffs_changed(cell)` is emitted for every cell with a changed border and the ground follows at once

### Requirement: LATs on slopes
The mask and the ground texture SHALL be looked up by the position on the map seen from above, so that a patch across a slope or a slope corner has no seam and no gap.

#### Scenario: Patch across a slope
- **WHEN** the same patch lies on flat ground and across a slope
- **THEN** both look the same from above

### Requirement: Slopes stand out
The ground on slopes SHALL be lightened or darkened by the side it faces, on top of the light of the scene, because slopes cannot be built on and have to be seen. The shading SHALL be the same for all LATs and depend only on how the ground falls, so that one slope over several cells has one shade. Flat ground SHALL keep its colour exactly. Each of the eight sides that a slope can face SHALL differ from flat ground. `TheaterData.slope_shading` SHALL be the only setting for the strength; 0 SHALL turn it off.

#### Scenario: Hill
- **WHEN** a hill rises from flat ground of one LAT
- **THEN** both sides that face the camera differ from the flat ground and from each other

#### Scenario: Another theater
- **WHEN** the active theater changes to one with another `slope_shading`
- **THEN** all slopes take the new value

### Requirement: Ground textures per theater
`GroundArtData` SHALL name the texture set of one LAT (albedo, optional normal and roughness), its size on the ground, and replacements per theater. Only the surfaces of the terrain model whose material is listed in `TerrainArtData.ground_materials` SHALL take them; water, cliff, shore and road surfaces SHALL keep their own art. A land type without a texture SHALL show the default ground. Without any ground texture in the theater the terrain SHALL keep the materials of its model.

#### Scenario: New LAT as data
- **WHEN** a land type with `is_lat` and a texture set is added as data only
- **THEN** it can be placed and blends with every existing LAT

#### Scenario: No textures
- **WHEN** no `GroundArtData` resolves for the theater
- **THEN** every tile renders with the material of the terrain model

### Requirement: Changing a LAT at runtime
`TerrainSystem` SHALL emit `land_type_changed(cell)` when the painted land type or the layer of a cell changes. The renderer SHALL then update that cell without rebuilding tiles. Only that cell and the edges on its border SHALL look different.

#### Scenario: One cell changes
- **WHEN** the LAT of one cell changes
- **THEN** no tile instance is rebuilt, and cells that do not touch it keep their look

#### Scenario: Nothing changes
- **WHEN** a cell gets the land type and layer it already has
- **THEN** no signal is emitted
