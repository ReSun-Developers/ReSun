# Proposal

## Why

Each cell can have a land type (sand, pavement, green, ...), but the terrain does not show it (#588). The original's LAT system is not enough as a model: every LAT meets only clear, LATs do not work on slopes, and every pair needs its own drawn edge tiles.

## What Changes

- Any LAT can lie next to any other, also on slopes. One mask shader blends them; a new LAT is data only.
- The LAT placed last lies on top and holds the edge inside its own cells. Each cell stores a layer number for this, saved with the map.
- All edges are soft and ragged. The raggedness comes from the position on the map.
- Ground textures per LAT and theater (`GroundArtData`), with generated placeholders for the seven LATs. Water, cliff, shore and road surfaces keep their own art.
- `TerrainSystem.paint_land_type(cells, id)` places a LAT on cells. The LAT brush (#369) and pavement (#585) use it.
- The minimaps follow a change of a land type.

## Capabilities

### New Capabilities
- `lat-blending`: layers, mask, ground textures, runtime changes.

### Modified Capabilities
- `land-types`: `LandType` says whether it is a LAT, its priority and its joins; the map file keeps the layers.
- `terrain-catalog`: registers `GroundArtData` and reports a change of the theater.
- `gameplay-minimap`: a changed land type updates its texel.

## Impact

- Code: `LatGround`, `TerrainRenderer`, `TerrainSystem`, `TerrainCatalog`, both minimaps, one shader and its include.
- The ground of existing maps shows the placeholder texture of clear instead of the test pattern of the terrain model.
- Out of scope: the brush, placing pavement, shorelines (#235), better textures.
