# gameplay-minimap

## MODIFIED Requirements

### Requirement: Terrain color bake

The minimap SHALL bake terrain colors when the terrain grid initializes, producing one color per in-diamond cell. A cell's color SHALL be resolved from the terrain color pipeline: the cell's terrain art via `TerrainCatalog.get_cell_art`, combined with the cell's painted land type via `TerrainArtData.minimap_color`, then shaded by the cell's normalized height ratio across the active theater's low/high radar brightness via `TerrainArtData.shade_map_color`. The land type used for terrain color SHALL be the painted land type only; the resource-derived land type SHALL NOT color terrain, because resources are rendered as overlay objects instead. Cells whose resolved color is null SHALL be transparent. The terrain bake SHALL be rebuilt when a new terrain grid initializes. When the land type of a cell changes, only the color of that cell SHALL be resolved again.

#### Scenario: Painted land type colors terrain

- **WHEN** a cell has a painted land type (for example road or rough) and no authored terrain art color
- **THEN** the minimap texel for that cell uses the painted land type's color

#### Scenario: Authored terrain art color wins over land type

- **WHEN** a cell's terrain art defines a minimap color
- **THEN** the minimap texel for that cell uses the authored art color instead of the land type color

#### Scenario: Resource cells are not terrain-colored

- **WHEN** a cell resolves to the resource-derived land type
- **THEN** the terrain bake does NOT use the resource land type color for that cell

#### Scenario: Height shades terrain color

- **WHEN** two cells share a base color but differ in height ratio
- **THEN** the higher cell's minimap texel is brighter, interpolated between the active theater's low and high radar brightness

#### Scenario: Rebake on new grid

- **WHEN** a new map's terrain grid initializes
- **THEN** the minimap terrain bake is regenerated for the new grid dimensions and cell colors

#### Scenario: Land type changes during the game

- **WHEN** a LAT is placed on a cell after the bake
- **THEN** the texel of that cell shows the color of the new land type with the next refresh, and other texels keep theirs
