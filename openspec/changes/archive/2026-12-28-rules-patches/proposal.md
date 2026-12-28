# Maps and missions can change values of the game (#642)

## Why

A map or a mission could not change the values of an entity type. Sandbags for one mission would have needed a change of the entity resource, which counts for every map.

## What Changes

- A map has `rules` in its JSON, a mission `rules` in its TOML: category, id and the changed fields. The mission comes on top of its map.
- `RulesPatch` applies them when a match starts and drops them when it ends. It works on copies, which `EntityFactory` and `GameContext` hand out during the match.
- `DataFields` also reads vectors, colors, choices, tables, changes of a list, and other resources by id.
- The map editor has a switch for whether a type can be built on the map.
- The intervals of Tiberium growth and of the growing shroud, and a placing session of the debug cheats, no longer reach into the next match.
- `MapOverride`, a stub without a caller, is gone. `BuildingManager.building_types` is gone, too: only a test read it, and it held the values of the first start.

## Impact

- New: `RulesPatch.gd`. Changed: `DataFields.gd`, `EntityFactory.gd`, `GameContext.gd`, `MissionBoot.gd`, `World.gd`, `MapLoader.gd`, `Mission.gd`, `EditorSaveLoad.gd`, `EntityBrowser.gd`.
