# Tweaks and mods (#688)

## Why

Players, server owners and modders could change values only by building the game themselves. The rules patches of maps and missions (#642) already change values safely; the same form works for files of the player.

## What Changes

- `user://tweaks/<game>.toml` changes values for every match.
- `user://mods/<id>/` and `mods/<id>/` beside the executable hold mods: `mod.toml` and `rules/*.toml`. `ModLoader` finds and sorts them.
- `RulesPatch` applies both when the game is loaded. Maps and missions come on top. Mods and tweaks can add entries with `_inherits`.
- `--write-rules` writes all values in effect to `.toml` files.

## Impact

- New: `ModLoader.gd`, `Mod.gd`, `RulesWriter.gd`. Changed: `RulesPatch.gd`, `EntityFactory.gd`, `MissionBoot.gd`, `test/run_tests.gd`.
