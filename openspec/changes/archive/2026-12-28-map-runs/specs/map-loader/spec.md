# map-loader Specification Delta

## ADDED Requirements

### Requirement: JSON format v5
The map JSON SHALL be written in format version 5, with the size of the map as `"grid_cells"` and the visible bounds as `"visible_bounds"`. Loaders SHALL remain backward compatible with files of version 3 and 4. The keys `"map_size"` and `"cells"` of such files SHALL be ignored and SHALL NOT be saved again.

#### Scenario: Version field
- **WHEN** a map is exported
- **THEN** the JSON `"version"` field is `5`

#### Scenario: Size and bounds
- **WHEN** a map is exported
- **THEN** the JSON includes `"grid_cells": [x, y]` and `"visible_bounds": [left_inset, right_inset, top_inset, bottom_inset]`, and no `"map_size"`

#### Scenario: Backward compatibility with v3
- **WHEN** MapLoader reads a file with `"version": 3` and no `visible_bounds`
- **THEN** it loads terrain and entities without error, deriving bounds from the fallback

#### Scenario: Old and new file of one map
- **WHEN** the same map is loaded from a file of version 4 and from one of version 5
- **THEN** the terrain is the same cell by cell

### Requirement: One entry covers a run of cells
In `"vertices"`, `"cell_pins"`, `"pin_corners"`, `"land_types"`, `"land_layers"` and `"cell_tags"` of a version 5 map, the key of an entry SHALL be the cell `"x,y"` where a run starts, and its text SHALL hold the values of the cells from there on, with y going up. Values SHALL be separated by one space, and `value*count` SHALL stand for `count` equal ones. A run SHALL end before the first cell without a value. Heights and layers are whole numbers, the corners of a pin are four hexadecimal digits (nw, ne, se, sw), all other values are ids. In an id, a space SHALL be written as `%20`, `*` as `%2A` and `%` as `%25`, so that every id is loaded as it was saved. An entry that is not a text, and every entry of an older map, SHALL be the value of one cell, taken as it is.

#### Scenario: Equal neighbours
- **WHEN** the vertices 18,17 to 18,20 have the heights 1, 2, 2 and 1 and the map is saved
- **THEN** the file has the entry `"18,17": "1 2*2 1"`

#### Scenario: Saving again
- **WHEN** a map is saved, loaded and saved again
- **THEN** both files are the same

#### Scenario: Ids with special characters
- **WHEN** two neighbouring cells have the land type `my land*2` and the map is saved and loaded
- **THEN** the file has `"my%20land%2A2*2"` and both cells have the land type `my land*2`

#### Scenario: Ids of an older map
- **WHEN** a version 4 map has the tag `sand*5` on a cell
- **THEN** this one cell has the tag `sand*5`

### Requirement: Map version of the future
A map file whose `"version"` is higher than the one the game writes, or is no number, SHALL be refused with one message, because its keys may mean something else. A map without the key SHALL load as an old one.

#### Scenario: Map of a newer game
- **WHEN** a map file has `"version": 6`
- **THEN** it is refused with one message, and a map that is open in the map editor stays open

### Requirement: Broken runs
The loader SHALL read a run up to the first value or count that makes no sense, up to the edge of the map, or up to a cell that another entry has set before, and SHALL skip the rest of that entry, because the place of what follows is not known. All other entries SHALL be loaded. The time to load a map SHALL NOT depend on the size of a count.

#### Scenario: Typing error
- **WHEN** an entry is `"4 x*2 4"`
- **THEN** its first cell has the height 4, its other cells are left out, all other entries are loaded, and there is one message

#### Scenario: Huge count
- **WHEN** an entry is `"4*99999999999999999999"`
- **THEN** the cells up to the edge of the map have the height 4, and there is one message

## MODIFIED Requirements

### Requirement: Map dimensions persist and restore
`TerrainSystem.export_to_json` SHALL write the four visible-bounds insets as `visible_bounds`, and `MapLoader` SHALL restore the visible bounds onto `BoundsSystem` when loading a map.

#### Scenario: Round-trip custom visible bounds
- **WHEN** a map with grid `40×40` and insets `(left=5, right=5, top=4, bottom=4)` is exported and then loaded
- **THEN** the JSON `visible_bounds` is `[5, 5, 4, 4]` and after load each `BoundsSystem` inset equals its saved value

#### Scenario: Bounds applied after terrain import
- **WHEN** MapLoader loads a map with `visible_bounds`
- **THEN** it imports terrain first (syncing `BoundsSystem.grid_cells`) and then applies `visible_bounds`, triggering a bounds redraw

#### Scenario: v3 fallback to default insets
- **WHEN** MapLoader loads a file with no `visible_bounds`
- **THEN** `BoundsSystem` visible-bounds insets are set to the default `(5, 5, 4, 4)`

#### Scenario: Clamp negative insets
- **WHEN** a hand-authored `visible_bounds` contains negative values
- **THEN** the recovered insets are clamped to a minimum of `0`

## REMOVED Requirements

### Requirement: JSON format v4
**Reason**: Maps are written in version 5.
**Migration**: Version 3 and 4 files load as before. The editor writes version 5 when it saves.
