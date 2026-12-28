# Map files without computed cells, and a size limit (#694)

## Why

- A saved map held one text object per cell under `cells`, 94 % of `gdi01.json`. The loader never read it: every cell is computed from the vertices, pins and land types.
- A map file could ask for any size. A file of a few bytes that asked for 2000 x 2000 cells kept the game busy for minutes.
- A value of the wrong type stopped the import with a script error, halfway through.

## What Changes

- The export no longer writes `cells`. Older maps with the key load as before, and the editor drops it when it saves.
- A map has at most 512 x 512 cells, the limit the map editor already had. Any other size is refused with one message, and the current terrain stays.
- Entries of the wrong type are skipped, with one message for all of them. This also holds for entities, start locations and players.
- A mission does not start without a usable map, and the editor keeps the open map when a file cannot be loaded.
- The three maps of Tiberian Sun are saved again without `cells`.

## Impact

- Code: `TerrainSystem`, `MapLoader`, `MissionMap`, `MissionBoot`, `EditorSaveLoad`, `BoundsSystem`. `import_from_json()` now returns whether it used the file.
- A map saved now still opens in an older build. The version stays 4.
