## MODIFIED Requirements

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

## ADDED Requirements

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
