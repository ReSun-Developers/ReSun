# Runs of equal cells in maps, version 5 (#695)

## Why

A map file had one entry per cell for every layer of the terrain. On a large or raised map these are hundreds of thousands of lines, and the diff of such a map cannot be read.

## What Changes

- One entry covers a run of cells: `"18,17": "1 2*2 1"`. This holds for all six cell layers.
- An id with a space, `*` or `%` is written with `%20`, `%2A` and `%25`. Ids come from data and later from mods, so they can hold anything.
- `map_size` was never read and is no longer written.
- The three maps of Tiberian Sun are saved in the new form.

## Design

- The text is split only in maps of version 5 or higher. In an older map a text is one id, even when it looks like a run.
- The alternative for odd ids was to look up the whole text as a known id before splitting it. This fails when the mod with that id is not installed: the map would lose the id without a message.
- No compression and no base64: a change of a map must stay readable in a pull request.
- A run stops at a cell that another entry has set. No cell is set twice, so many long runs over each other cost no more than one.

## Impact

- Code: `CellRuns` (new), `TerrainSystem`, `EditorSaveLoad`.
- A map saved now does not open in older builds.
