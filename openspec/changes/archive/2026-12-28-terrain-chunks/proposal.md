# Terrain without a limit to the number of cells (#696)

## Why

`TerrainRenderer` had one MultiMesh of 10,000 instances per kind of tile and left out every further cell without a message. A map has 2 x width x height cells, so the ground of a 100 x 100 map was half missing, and of a 120 x 150 map, the largest original one, almost three quarters. Map files and the editor allow 512 x 512, which is 524,288 cells. The same 10,000 places were set aside for each of the 79 tile meshes, also for small maps.

In the editor, a change to one cell made the minimap build its picture of the whole map again: 0.35 s on a 120 x 150 map, 3.5 s on 512 x 512.

## What Changes

- The terrain is split into chunks of 16 x 16 cells with one MultiMesh per kind of tile, as large as needed. The engine skips chunks outside the camera's view.
- Chunks with changed cells are built again once, at the end of the frame, from what `TerrainSystem` holds then.
- The minimap of the editor is a texture with one texel per cell. A changed cell writes its texel.

## Impact

- Code: `TerrainRenderer.gd`, `scripts/editor/Minimap.gd`.
- Map files and the look of the terrain do not change.
