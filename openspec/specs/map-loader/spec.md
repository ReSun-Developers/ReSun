# map-loader Specification

## Purpose

Load a JSON map file into the running scene: restore the terrain from its vertices, restore entities through `EntityFactory`, apply saved map dimensions and visible bounds, and restore the optional terrain overlays (cliff cell pins, painted land types) and entity house ownership. `MapEditor` is the writer side, serializing terrain and tracked entities back into the same JSON. Files are versioned, and loaders remain backward compatible with older versions.

## Requirements

### Requirement: MapLoader reads JSON v3 with entities
`MapLoader.gd` SHALL read a JSON map file and restore both terrain data and entities. Each entity SHALL enter the world through the `EntityFactory` spawn seam, with the player id assigned before insertion, so loaded buildings register identically to runtime placements. When loading into the map editor, entities SHALL be spawned detached so they register no live occupancy. An entry of a terrain modifier SHALL change the ground of its foundation and create no entity.

#### Scenario: Load terrain
- **WHEN** MapLoader reads a JSON file with `"vertices"`
- **THEN** `TerrainSystem.import_from_json()` sets those heights and computes every cell of the map from them

#### Scenario: Load entities
- **WHEN** MapLoader reads a JSON file with an `"entities"` array
- **THEN** it spawns each entry through the `EntityFactory` seam with the entry's overrides and player, and the entity is added to the scene

#### Scenario: Loaded buildings register
- **WHEN** a building entry is loaded into a gameplay scene for a given owner
- **THEN** its footprint is registered in SpatialHash and it is registered for that owner's prerequisites, identically to a runtime placement

#### Scenario: Editor load detaches
- **WHEN** MapLoader loads a map into the map editor
- **THEN** each entity is spawned detached and registers no live occupancy

#### Scenario: Empty entities array
- **WHEN** the `"entities"` array is empty or missing
- **THEN** MapLoader skips entity creation (no error)

#### Scenario: Pavement listed as an entity
- **WHEN** the `"entities"` array holds a terrain modifier
- **THEN** its foundation cells get the land type and no entity is created

### Requirement: MapEditor saves entities to JSON
The MapEditor SHALL serialize tracked entities into the `"entities"` array on save, each with all fields it was loaded with, also those the editor does not know. An entity of the loaded map that the editor cannot track SHALL be saved unchanged: one with an id the active game does not have, one without a cell, and a further one on a cell that is taken.

#### Scenario: Save with entities
- **WHEN** the player clicks Save and the editor has painted entities
- **THEN** the JSON includes an `"entities"` array with each entity's id, cell position, and component overrides

#### Scenario: Save without entities
- **WHEN** there are no tracked entities
- **THEN** the `"entities"` array is empty or omitted

#### Scenario: Unknown field of an entity
- **WHEN** a map whose entity has a field the editor does not know is loaded, the entity is edited, and the map is saved
- **THEN** the entity is saved with the edit and with the unknown field unchanged

#### Scenario: Entity of a mod
- **WHEN** a map with an entity whose id the active game does not have is loaded and saved
- **THEN** the entity is not shown and is saved with all its fields

#### Scenario: Two entities on one cell
- **WHEN** a map with two entities on the same cell is loaded and saved
- **THEN** both are in the saved file

### Requirement: MapEditor keeps map data it does not write
The MapEditor SHALL save every top-level key of the loaded map that it does not write itself, with the same value. Whole numbers SHALL stay whole numbers in the file. A key the editor writes SHALL always come from the editor, also when the editor leaves it out because it is empty. Nothing of a map SHALL get into the next loaded map or into a new map.

#### Scenario: Unknown key survives
- **WHEN** a map with a top-level key the editor does not know is loaded and saved
- **THEN** the key is in the saved file with the same numbers, lists and nested objects

#### Scenario: Removed data stays removed
- **WHEN** a map with one cell tag is loaded, the tag is cleared, and the map is saved
- **THEN** the saved file has no `"cell_tags"` key

#### Scenario: Next map
- **WHEN** a map with an unknown key is loaded, then a map without it, and that one is saved
- **THEN** the key is not in the saved file

#### Scenario: New map
- **WHEN** a map with players, triggers and entities is loaded, a new map is made, and that one is saved
- **THEN** the saved file has none of them

### Requirement: JSON format v3
The map JSON SHALL use format version 3.

#### Scenario: Version field
- **WHEN** MapLoader reads a JSON file
- **THEN** it checks the `"version"` field for format compatibility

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

### Requirement: Broken runs
The loader SHALL read a run up to the first value or count that makes no sense, up to the edge of the map, or up to a cell that another entry has set before, and SHALL skip the rest of that entry, because the place of what follows is not known. All other entries SHALL be loaded. The time to load a map SHALL NOT depend on the size of a count.

#### Scenario: Typing error
- **WHEN** an entry is `"4 x*2 4"`
- **THEN** its first cell has the height 4, its other cells are left out, all other entries are loaded, and there is one message

#### Scenario: Huge count
- **WHEN** an entry is `"4*99999999999999999999"`
- **THEN** the cells up to the edge of the map have the height 4, and there is one message

### Requirement: Map version of the future
A map file whose `"version"` is higher than the one the game writes, or is no number, SHALL be refused with one message, because its keys may mean something else. A map without the key SHALL load as an old one.

#### Scenario: Map of a newer game
- **WHEN** a map file has `"version": 6`
- **THEN** it is refused with one message, and a map that is open in the map editor stays open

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

### Requirement: Map files hold no computed cells
`TerrainSystem.export_to_json` SHALL NOT write a `"cells"` key, because every cell follows from the vertices, pins and land types. An older map with the key SHALL load as if it were not there, and the map editor SHALL NOT save it again.

#### Scenario: Save and load
- **WHEN** a map with slopes, cliffs, ramps, water, LAT, ice and tags is saved and loaded
- **THEN** every cell is the same as before and the file has no `"cells"` key

#### Scenario: Old map with wrong cells
- **WHEN** a map whose `"cells"` contradict its vertices is loaded and saved
- **THEN** its terrain is the one of the vertices, and the saved file has no `"cells"` key

### Requirement: Map size limit
A map SHALL have from 1 to 512 cells on each side. A map file with any other `"grid_cells"` (larger, zero, negative, empty, not whole, not a number) SHALL be refused with one message. A refused map SHALL change nothing of the current terrain, SHALL place no entities, and SHALL leave nothing in the map editor that is saved with the next map.

#### Scenario: Largest map
- **WHEN** a map file asks for 512 x 512 cells
- **THEN** its size is accepted

#### Scenario: Map that is too large
- **WHEN** a map file asks for 513 x 512 cells
- **THEN** it is refused with one message and the game goes on

### Requirement: Terrain values of the wrong type
Loading a map SHALL skip an entry of a terrain key whose cell is not on the map or whose value has the wrong type, and SHALL load all other entries. All skipped entries of a map SHALL cause one message with their number. `"visible_bounds"` with a value that is not a number SHALL count as missing.

#### Scenario: Text as a height
- **WHEN** a map has the vertices `"20,20": 3` and `"21,20": "high"`
- **THEN** the first height is loaded, the second is skipped, and there is one message

### Requirement: Files that hold no usable map
A map file that is missing, is no JSON object or is refused for its size SHALL cause one message. A mission with such a map SHALL NOT start, so the player stays in the menu. The map editor SHALL keep the map that is open, with its entities and all its keys.

#### Scenario: Mission with a refused map
- **WHEN** the player starts a mission whose map asks for 513 x 512 cells
- **THEN** no World is created, the menu stays, and no mission is active

#### Scenario: Refused map in the map editor
- **WHEN** a map with entities is open and a file is loaded that is no JSON object
- **THEN** saving writes the open map as before

### Requirement: Entries of the wrong type
An entry of `"entities"`, `"start_locations"` or `"players"` that is no object, or has a field of the wrong type that the loader reads, SHALL be skipped, with one message for each list. A list that is no list and a `"theater_id"` that is no text SHALL count as missing, with one message. All other data of the map SHALL be loaded. The map editor SHALL save a skipped entity unchanged.

#### Scenario: Text as a player number
- **WHEN** a map has two entities and one of them has the `"player_id"` `"GDI"`
- **THEN** the other one is placed, and there is one message

### Requirement: Entity override keys
MapLoader SHALL pass entity overrides using the current field names from EntityData. The override key for resource type SHALL be `resource_type_id` (not the legacy `tiberium_type`).

#### Scenario: Resource entity overrides
- **WHEN** a JSON entity entry has `"resource_type_id": "tiberium_green"`
- **THEN** MapLoader passes `{"resource_type_id": "tiberium_green"}` as overrides to EntityFactory

#### Scenario: Resource amount overrides
- **WHEN** a JSON entity entry has `"resource_amount": 300` and `"resource_max_amount": 300`
- **THEN** MapLoader passes these as overrides to configure the ResourceComponent's HealthComponent

### Requirement: Map JSON persists terrain overlays and entity houses
The map JSON SHALL carry the optional keys `"cell_pins"` (cliff pins), `"pin_corners"` (corner heights of stamped cells), `"land_types"` (painted land-type overrides), `"land_layers"` (which LAT lies on top), `"cell_tags"` (cell-bound scripting tag ids), and per-entity `"house_id"`. All of them SHALL be optional: a map lacking any of them SHALL load without error, and `"player_id"` SHALL remain a valid alias for entity house resolution.

#### Scenario: Cell pins restored
- **WHEN** `TerrainSystem.import_from_json` reads a `"cell_pins"` object
- **THEN** each in-diamond pinned cell is restored to its pinned object id

#### Scenario: Land types restored
- **WHEN** `TerrainSystem.import_from_json` reads a `"land_types"` object
- **THEN** each listed cell records its painted override

#### Scenario: Cell tags restored
- **WHEN** `TerrainSystem.import_from_json` reads a `"cell_tags"` object
- **THEN** each in-diamond cell is bound to its tag id

#### Scenario: Entity house loaded
- **WHEN** MapLoader reads an entity entry with `"house_id": "Nod"`
- **THEN** the created entity records `Nod` as its house

#### Scenario: Legacy map without overlay keys
- **WHEN** MapLoader reads a map with none of `"cell_pins"`, `"land_types"`, `"cell_tags"`, or `"house_id"`
- **THEN** it loads terrain and entities with no pins, no painted overrides, no cell tags, and house resolution falling back to the `player_id` alias

### Requirement: Map JSON carries optional scripting keys

The map JSON SHALL carry the optional top-level keys `"triggers"` (trigger definitions), `"waypoints"`
(named waypoint id to `"x,y"` cell), and `"variables"` (declared global and per-house local variable
names). All three SHALL be optional: a map lacking any of them SHALL load without error. Exporting a
map that defines a non-empty value for any of them SHALL write it back, so an import-then-save
round-trip preserves scripting data. The loaded values SHALL be surfaced to the trigger engine when a
mission starts. A key, or a list of variable names, that has the wrong type SHALL count as missing, and a variable
name that is no text SHALL be skipped, each with one message for the list. The map editor SHALL save all
of it unchanged.

#### Scenario: Round-trip scripting keys
- **WHEN** a map with `"triggers"`, `"waypoints"`, and `"variables"` is loaded and exported
- **THEN** all three keys are present in the exported JSON with the same content

#### Scenario: Absent keys load clean
- **WHEN** a map without any of the three keys is loaded
- **THEN** it loads with no scripting data and no error

#### Scenario: Waypoints are surfaced to the engine
- **WHEN** a mission map declares `"waypoints"`
- **THEN** the named waypoints are available to the trigger engine for the running mission

#### Scenario: Wrong type
- **WHEN** a mission starts on a map whose `"variables"` is a list and whose `"triggers"` are valid
- **THEN** there is one message, and the triggers that need no variable are armed

#### Scenario: Wrong type in the map editor
- **WHEN** a map with the number 5 as `"waypoints"` is loaded in the map editor and saved
- **THEN** the saved map has the number 5 there

### Requirement: Maps are data
A map SHALL never cause a resource outside the game (`res://`) to be loaded, because a resource can hold a script that runs when it is loaded. A text from a map JSON SHALL only select something the game has registered, by its id. It SHALL NOT be used as a path or as part of a path of a resource, and where it is shown it SHALL NOT be read as markup. No file beside a map SHALL be loaded, and the resource loader SHALL NOT be asked about one: it reads a `.remap` file there, which can hold a script too.

#### Scenario: Texts that look like paths
- **WHEN** the ids, houses, theater, pins, land types, tags and trigger parameters of a map hold the path of a resource with a script
- **THEN** the map loads, the unknown ids are skipped or fall back as usual, and the script does not run

#### Scenario: Path that climbs out of the game
- **WHEN** the path of a map is `res://../maps/a.json` and a resource with a script lies beside the map
- **THEN** the mission starts and the script does not run

#### Scenario: Remap file beside a foreign map
- **WHEN** a `<map>_triggers.tres` or its `.remap` with a script lies beside a map outside `res://`
- **THEN** the mission starts and the script does not run

#### Scenario: Text of a map in the debug menu
- **WHEN** an entity whose `resource_type_id` is an image tag with a path is inspected
- **THEN** the tag is shown as it is written and nothing is loaded

### Requirement: MapEditor switches what can be built on a map

The map editor SHALL show for the selected entity type whether it can be built on the open map, and SHALL let the user change that. The change SHALL be saved in the `rules` of the map as `buildable` of the type, and only while it differs from the game. Other changes in `rules` SHALL stay.

#### Scenario: Allow sandbags
- **WHEN** the user selects the sandbags, switches them on and saves the map
- **THEN** the map has `buildable: true` for `GDI_SANDBAGS`, and after loading it the switch is on

#### Scenario: Switch back
- **WHEN** the user switches the sandbags off again and saves
- **THEN** the map no longer names `buildable` for them

#### Scenario: Another map
- **WHEN** a map without changes is opened afterwards
- **THEN** the switch shows the value of the game
