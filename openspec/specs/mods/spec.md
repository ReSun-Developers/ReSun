# mods Specification

## Purpose
Text files with which players and modders change values of the game.

## Requirements

### Requirement: Tweaks and mods change values of the game

When a game is loaded, the changes in `rules/*.toml` of all its mods and then `user://tweaks/<game>.toml` SHALL be applied, in the form of a rules patch. For every value the later one SHALL win: game, mods in load order, tweaks, map, mission. The resources of the game SHALL NOT be changed. When two mods change the same value, the log SHALL name both.

#### Scenario: Tweak
- **WHEN** a tweak file changes the cost of a type and the game is started
- **THEN** the type has this cost, and without the file the original one at the next start

#### Scenario: All layers
- **WHEN** a mod, a tweak, a map and a mission change overlapping values of a type
- **THEN** each value comes from the last one that names it, and after the match those of mod and tweak are in effect

#### Scenario: Two mods
- **WHEN** two mods set the same value
- **THEN** that of the later mod is in effect and the log names the value and both mods

### Requirement: Mods are folders with a mod.toml

A mod SHALL be a folder with a `mod.toml` in `user://mods/`, or in `mods/` beside the executable of an exported game. Its `id` SHALL be the name of the folder. A mod whose `games` does not name the game SHALL be ignored. When both places have a mod with the same id, that in `user://mods/` SHALL be used.

#### Scenario: Mod for another game
- **WHEN** a mod names only another game
- **THEN** it changes nothing and gives no message

### Requirement: Load order

Mods SHALL be sorted so that dependencies come first, then by the player's order in `user://mods/order.toml`, then by id. `load_after` SHALL be followed unless it makes an order impossible. The same input SHALL always give the same order.

#### Scenario: Dependency against the player's order
- **WHEN** the player puts a mod before the one it depends on
- **THEN** the dependency is applied first

### Requirement: Broken mods do not stop the game

A mod with a missing or circular dependency, a conflict with an earlier mod, or an unreadable `mod.toml` SHALL be left out with one message, and so SHALL mods that need it. A mod SHALL NOT be left out because of a conflict with one that cannot be used itself. A rules file that cannot be read SHALL give one message. Everything else SHALL be applied and the game SHALL start.

#### Scenario: Circular dependency
- **WHEN** two mods depend on each other and a third one is fine
- **THEN** one message names the two, and the third one is in effect

### Requirement: New entries

Mods and tweaks SHALL be able to add an entity, weapon, warhead or projectile with `_inherits`, the id of the entry it is copied from. The order of the entries in a file and between the files of one mod SHALL NOT matter: a new entry has the values that its parent has after this mod. An id that exists already or is empty SHALL be an error, and entries that inherit from each other in a circle SHALL give one message. Maps and missions SHALL NOT add entries.

#### Scenario: New unit
- **WHEN** a mod adds a unit that inherits from the Titan with another strength and a new weapon
- **THEN** the unit can be created with both, has all other values of the Titan, and the Titan is unchanged

### Requirement: Mods are data

Only `.toml` files of mods and tweaks SHALL be read, as text. No path from or in a mod SHALL reach the resource loader.

#### Scenario: Script in a mod
- **WHEN** the folder of a mod has a script, a resource with a script and `.remap` files
- **THEN** none of them runs

### Requirement: Values can be written to files

With `--write-rules` the game SHALL write every value in effect that a patch can change to `.toml` files in `user://rules/`, one per category, and quit. The files SHALL be valid as the rules of a mod and then change nothing.

#### Scenario: Round trip
- **WHEN** the written files are used as a mod
- **THEN** there is no message and all values are the same

### Requirement: Mods for a newer version of the game

A mod that is used and whose `game_version` is newer than the version of the game SHALL give one warning in the log with the name of the mod and both versions, and SHALL be loaded all the same. An older or equal version, or none, SHALL give no message. A version is one to eight whole numbers of up to nine digits with dots between them. They SHALL be compared as numbers from the first to the last, and a missing one SHALL count as 0. Any other text SHALL give one warning, and the mod SHALL be loaded. The warnings SHALL quote and shorten what the mod says, and SHALL have no control characters.

#### Scenario: Newer version
- **WHEN** a mod made for version 0.10.0 is used in version 0.9.0 of the game
- **THEN** one warning names the mod and both versions, and the mod is in effect

#### Scenario: Same version
- **WHEN** a mod made for version 0.1 is used in version 0.1.0 of the game
- **THEN** there is no message

#### Scenario: Version that cannot be read
- **WHEN** a mod has the `game_version` `"0.2-beta"`
- **THEN** one warning says so, and the mod is in effect
