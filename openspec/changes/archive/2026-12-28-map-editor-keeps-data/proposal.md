# The map editor keeps map data it does not know (#680)

## Why

The editor saves only the parts of a map it knows. Loading and saving a map removes every other top-level key without a word; `theater_id` of `gdi01.json` is one of them today. `players` and the scripting keys are special cases, and #642 would need another. Unknown fields of placed entities are lost in the same way. The special cases also stay when the user makes a new map, so its file gets the players and triggers of the map before, and the entities as well.

## What Changes

- The editor keeps the keys of the loaded file and saves each one it does not write itself. This replaces the special cases.
- There is no list of the editor's own keys. The export puts everything it writes into the file first, also what is empty, and a loaded key only fills a gap. Empty overlays are left out afterwards. A tag or land type the user has removed therefore does not come back.
- An entity is saved with every field it was loaded with.
- An entity the editor cannot track is saved unchanged: an unknown id, no cell, or a second one on a cell.
- Kept whole numbers stay whole: 5 is not saved as 5.0.
- A new map starts with no entities and no data of the map before.

## Impact

- Code: `EditorSaveLoad.gd`, `TerrainSystem.export_to_json()`, `MapEditor._apply_new_map()`.
- Map files need no change.
