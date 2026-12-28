# terrain-rendering Specification

## Purpose
How the terrain tiles of a map are drawn: completely on every map size, and at a cost that follows what is seen and what changes.

## Requirements

### Requirement: Every cell is drawn
The terrain SHALL draw exactly one tile for every cell of the map, on maps of up to 512 x 512 (524,288 cells). There SHALL be no fixed number of tiles, neither for the map nor for one kind of tile. A cell without art SHALL show a placeholder.

#### Scenario: Largest original map
- **WHEN** a flat map of 120 x 150 is loaded
- **THEN** 36,000 tiles are drawn, each on its own cell

#### Scenario: Smaller map after a larger one
- **WHEN** a map of 20 x 25 is loaded after one of 60 x 60
- **THEN** 1,000 tiles are drawn and none lies outside the new map

### Requirement: Cost follows what is seen and what changes
The terrain SHALL be split into chunks which the engine can skip when the camera does not see them. A change of cells SHALL only rebuild the chunks these cells are in, once per frame, whatever the size of the map. The result SHALL be the same as if the whole map had been drawn anew, also across the borders of chunks.

#### Scenario: Raising a cell at the corner of four chunks
- **WHEN** a flat cell at the corner of four chunks is raised by one step
- **THEN** the eight cells around it show slopes, in all four chunks, and all other chunks stay as they are

### Requirement: Minimap of the map editor follows single cells
The minimap of the map editor SHALL show a changed cell with the next frame, without reading the other cells of the map again.

#### Scenario: Painting on a large map
- **WHEN** a LAT is painted on one cell of a 512 x 512 map
- **THEN** the minimap shows its color with the next frame and no other cell is read
