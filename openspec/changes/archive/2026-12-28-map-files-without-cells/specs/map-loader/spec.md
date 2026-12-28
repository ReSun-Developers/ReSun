# map-loader Specification Delta

## ADDED Requirements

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

### Requirement: Terrain values of the wrong type
Loading a map SHALL skip an entry of a terrain key whose cell is not on the map or whose value has the wrong type, and SHALL load all other entries. All skipped entries of a map SHALL cause one message with their number. `"visible_bounds"` with a value that is not a number SHALL count as missing.

#### Scenario: Text as a height
- **WHEN** a map has the vertices `"20,20": 3` and `"21,20": "high"`
- **THEN** the first height is loaded, the second is skipped, and there is one message

## MODIFIED Requirements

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
