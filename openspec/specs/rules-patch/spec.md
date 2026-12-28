# rules-patch Specification

## Purpose
Values of the game that a map or a mission changes for its match, as plain data that is dropped with the match.

## Requirements

### Requirement: Maps and missions change values for their match

A map (`rules` in its JSON) and a mission (`rules` in its TOML) SHALL be able to change exported fields of the global rules, entities, weapons, warheads and projectiles, named by category and id. Only the named fields SHALL change. The changes SHALL be applied in the order map, mission, and the later one SHALL win per field. They SHALL be in effect before anything of the match reads a value.

#### Scenario: Map allows sandbags
- **WHEN** a map sets `buildable` of `GDI_SANDBAGS` to true
- **THEN** the sandbags are in the sidebar, and can be ordered and placed

#### Scenario: Mission over map over game
- **WHEN** a map changes cost and strength of a type and its mission changes the cost
- **THEN** the cost is that of the mission, the strength that of the map, and every other value that of the game

#### Scenario: Placed and built entities
- **WHEN** a map changes the strength of a type, places one, and another is built later
- **THEN** both have the changed strength

#### Scenario: Changed weapon
- **WHEN** a map changes the damage of a weapon
- **THEN** every entity that carries the weapon has the changed one

### Requirement: Changes end with the match

Changes SHALL be made on copies. The resources of the game SHALL NOT be changed. When the match ends, by another match, by a switch of the game, or by its World leaving the tree, the game's own resources SHALL be in effect again. The map editor SHALL show the values of the game.

#### Scenario: Next map without changes
- **WHEN** a match with changes is followed by one without, also with units in production, a selected unit and a structure being placed
- **THEN** all entity types, weapons and rules are the game's own objects with their original values

#### Scenario: Two maps in a row
- **WHEN** two maps in a row change the same type differently
- **THEN** the second match has none of the values of the first

### Requirement: Form of a value

A plain list SHALL replace the old one; `_add` and `_remove` SHALL change it. A table SHALL be merged by key. Another resource SHALL be named by its id and found among those of the game. A choice SHALL be its name or number, a vector a list of numbers, a color a hex text. The `id` of an entry SHALL NOT change.

#### Scenario: One armor of a warhead
- **WHEN** a patch gives `armor_damage_multipliers` one key
- **THEN** the other armors keep their values

#### Scenario: Add to a list
- **WHEN** a map adds a prerequisite and its mission adds another
- **THEN** the type has its own prerequisites and both of these

### Requirement: Mistakes in a patch are reported

An unknown category, id or field and a value of the wrong type SHALL each give one warning with the file or mission, category, id, field and expected type, and be skipped. So SHALL a number outside of the range that the field declares, or beyond 1,000,000,000 when it declares none, and one that is not finite. A name close to a known one SHALL be suggested. The rest SHALL be applied. A change after which the check of the entry itself fails SHALL be reported.

#### Scenario: Number out of range
- **WHEN** a patch sets `cost` to -100 or `sight` to 1,000,000,000
- **THEN** one warning names the field and its range, and the old value stays

#### Scenario: Misspelled field
- **WHEN** a patch sets `buildabel` and `height` of a type
- **THEN** one warning suggests `buildable`, and `height` is changed

### Requirement: A patch is data

Nothing a patch contains SHALL be loaded or passed to the resource loader as a path.

#### Scenario: Path to a resource with a script
- **WHEN** every text of a patch is the path of a resource with a script, and a changed unit appears, fires and dies
- **THEN** the script does not run
