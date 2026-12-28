# Missions and campaigns in TOML (#687)

## Why

Missions and campaigns were `.tres` files. A `.tres` can run a script as soon as it is loaded, so a mission made by a player could not be loaded safely. With one text format our own missions and those of players go the same way.

## What Changes

- Missions and campaigns are `.toml` files, read as text by `TomlFile`. No `.tres` is read for them any more.
- `DataFields` sets the fields of a `Mission` or `Campaign` and checks their types. Unknown fields, wrong types and broken files give one message each.
- The trigger overlay `<map>_triggers.tres` is gone. A mission lists its changes to the triggers of the map under `triggers`. Nothing beside a map is loaded any more.
- The export presets include `*.toml`.

## Impact

- New: `addons/toml` (godot-toml 1.0.2, MIT), `TomlFile.gd`, `DataFields.gd`.
- Changed: `CampaignCatalog.gd`, `Mission.gd`, `MissionBoot.gd`. Removed: `TriggerSet.gd`.
