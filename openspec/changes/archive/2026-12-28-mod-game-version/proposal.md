# Warning for mods made for a newer version of the game (#718)

## Why

`game_version` in `mod.toml` was only for the reader. In a game that is too old, a mod gave messages about unknown fields or did half of its work, and nothing said why.

## What Changes

- A mod whose `game_version` is newer than `config/version` in `project.godot` gives one warning with its name and both versions. It is loaded all the same.
- Versions compare as numbers, part by part. One that cannot be read gives one warning.

## Impact

- Code: `ModLoader.gd`. Docs: `docs/modding.md`.
