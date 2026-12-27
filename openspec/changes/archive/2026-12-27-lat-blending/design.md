# Design

## Decisions

### D1. One texture for the map instead of data per tile instance

The renderer draws one MultiMesh per tile mesh. Two ways to tell the shader the LATs:

| | Map texture | Custom data per instance |
|---|---|---|
| Change of one cell | one texel; neighbours look it up | the cell and its eight neighbours, each found in its MultiMesh |
| Tiles larger than a cell (cliffs, ramps) | works, the lookup is by position | one value for many cells |
| Data | 4 bytes per cell | 9 LATs and layers per instance do not fit in 16 bytes |

The map texture wins on all points. It is never filtered, because a mix of two indices is a wrong third one. Terrain3D works the same way.

### D2. Mask from distances, stacked from bottom to top

At a point the shader takes the 3x3 cells around it, sorts them by layer, and stacks them. The share of a layer is a function of two distances: to the nearest cell of that layer, and to the nearest lower one. Distances do not jump at a cell border, so both sides agree without any special case, also where three or four LATs meet. A cell inside its own layer has distance 0 to itself, so higher layers never spill onto lower cells.

The soft and ragged part together stay below one third of a cell. Then the middle of a single cell is solid, and cells outside the 3x3 block cannot matter.

### D3. A layer per cell, not a fixed order per LAT

The owner decided that the LAT placed on top holds the edge. A fixed order cannot do this: the same patch would look larger or smaller depending on the ground below. Placing takes the highest layer among the neighbours outside the brush, plus one if the LAT differs. Two different LATs never tie, because the LAT itself is the second key (sorted by `lat_priority`).

### D4. Texture by position from above

The texture coordinate is the position on the map. Flat ground and slopes then meet without a seam. The steepest walkable slope is 30 degrees, which stretches the texture by 15 %; projecting from three sides would cost three times the texture reads for this.

### D5. Tests run the shader source

CI has no GPU. A test helper translates the mask include to GDScript and runs it on the cell texture that the game makes. A second implementation of the mask for tests could drift from the shader.

## Risks

- The shader costs more than the plain material. Measured on the largest map that the renderer can draw: see the PR.
- At most 32 land types. A warning says when there are more.
