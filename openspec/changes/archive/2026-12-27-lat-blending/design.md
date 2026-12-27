# Design

## Decisions

### D1. One texture for the map instead of data per tile instance

The renderer draws one MultiMesh per tile mesh. Two ways to tell the shader the LATs:

| | Map texture | Custom data per instance |
|---|---|---|
| Change of one cell | one texel; neighbours look it up | the cell and its eight neighbours, each found in its MultiMesh |
| Tiles larger than a cell (cliffs, ramps) | works, the lookup is by position | one value for many cells |
| Data | 4 bytes per cell, cliffs included | 9 LATs and layers per instance do not fit in 16 bytes |

The map texture wins on all points. It is never filtered, because a mix of two indices is a wrong third one. Terrain3D works the same way.

### D2. Mask from distances, stacked from bottom to top

At a point the shader takes the four cells around the nearest corner, sorts them by layer, and stacks them. The share of a layer is a function of two distances: to the nearest cell of that layer, and to the nearest lower one. Distances do not jump at a cell border, so both sides agree without any special case, also where three or four LATs meet.

The difference of the two distances is 0 on the cell border, positive in the higher cell and negative in the lower one. The soft step sits at 0, moved by the ragged line, which goes as far to one side as to the other. So the edge is centred on the border. A cell cannot draw outside itself; the lower cell draws the part that spills over, because it finds the same distances.

The first version kept the whole edge inside the higher cell. Single cells and strips looked too small, so the owner moved it to the border. There is no setting for it: two edge styles would mean two rules for every later feature.

The edge ends 0.165 cells from the border. As this is below one half, the middle of a cell is solid, and only the four cells around the nearest corner matter instead of the nine around the cell. Points farther from every border need one lookup.

### D3. A layer per cell, not a fixed order per LAT

The owner decided that the LAT placed on top decides the edge. A fixed order cannot do this: the same patch would look larger or smaller depending on the ground below. Placing takes the highest layer among the neighbours outside the brush, plus one if the LAT differs. Two different LATs never tie, because the LAT itself is the second key (sorted by `lat_priority`).

### D4. Texture by position from above

The texture coordinate is the position on the map. Flat ground and slopes then meet without a seam. The steepest walkable slope is 30 degrees, which stretches the texture by 15 %; projecting from three sides would cost three times the texture reads for this.

### D5. Tests run the shader source

CI has no GPU. A test helper translates the mask include to GDScript and runs it on the cell texture that the game makes. A second implementation of the mask for tests could drift from the shader.

### D6. Cliffs from the heights of the stamped cells

The vertex grid has one height per corner, so it cannot say that the ground is torn between two cells: the stamp that writes last wins. The authored corners of the stamped objects can. `TerrainSystem` keeps them per cell, and two neighbours have a cliff between them if their heights differ on the common border. Any difference counts. In the terrain model such borders have a face, also the one-step ones beside a ramp. The land type `cliff` is no help: the shipped cliff cells are flat ground above and below the face, and it is the border that matters, not the cell.

The map file keeps these corners (`pin_corners`). The pins alone name the object of a cell, but not which of its cells it is. Guessing that on load worked for single whole stamps only: a stamp that had lost a cell came back without its cliff, and two equal pieces in a row or two stamps that meet could come back with other heights. Maps without the key are still rebuilt from the pins.

Two bits per cell (cliff to the east, to the south) say it to the shader, so both sides read the same bit. The four cells around a corner form a ring. With one gap in the ring, the two cells at the gap still meet at the corner, so they see each other from the corner on; with two gaps or more, only the cells in the same piece do. This keeps every border without a cliff free of steps.

A cliff tile whose face runs diagonally through a cell has two heights in one cell. The mask sees cells only, so there the ground is cut at the border of that cell.

### D7. Slope shading as a factor on the colour

The sun of the game stands in the south. It leaves the slopes to the east and west almost as bright as flat ground, and ambient light weakens the rest. The shader multiplies the colour by 2^(strength * fall towards the light). Flat ground has fall 0, so the factor is exactly 1; it can never become negative, and it needs no knowledge of the LAT.

The direction is close to the sun but turned 22.5 degrees off the grid. So no slope lies square to it, and all eight sides stand out. It is a constant, since the sun of the game does not move. The strength is one value per theater, `TheaterData.slope_shading`, because snow will need another one than grass.

Changing the light of the scene instead would also change units, structures and flat ground.

## Risks

- The shader costs more than the plain material. Measured on the largest map that the renderer can draw: see the PR.
- At most 32 land types. A warning says when there are more.
