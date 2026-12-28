# Maps are data (#679)

## Why

A resource file (`.tres`) can hold a script, and the engine runs it while it loads the file. A mission loaded `<map>_triggers.tres` from beside its map, wherever that map was. All maps are inside the game today. Once a map can come from the player's folder or from a server, its overlay could run any code on the player's computer.

The inspection of the debug menu had the same hole. It showed the values of an entity with markup, and an image tag loads the path it names. `resource_type_id` comes from the map.

## What Changes

- The trigger overlay is loaded only for a map in `res://`, checked on the simplified path. For any other map it is skipped, with one warning when the file exists.
- The debug menu shows values as plain text.
- The rule is part of the map specification: a map is data and never causes a resource outside the game to be loaded.

## Impact

- Code: `MissionBoot.gd`, `DebugMenu.gd`.
- Checked without a finding: `MapLoader`, `MissionMap`, `TerrainSystem`, the trigger parser and engine, and loading in the map editor. They use the texts of a map only as keys of registries that are filled from the game's own data sets.
