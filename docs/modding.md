# Changing the game with text files

| Data | Format |
|---|---|
| Default values of the game (entities, weapons, art, rules) | `.tres`, edited with Redot |
| Maps | JSON, written by the map editor |
| Missions and campaigns | [TOML](https://toml.io) |
| Tweaks and mods | TOML |

Mistakes in a file are written to the log as warnings, with the file and the field. The rest of the file is used. In these messages `?` stands for a character that is not visible, and `…` for the middle of a long text.

A TOML file has at most 4 MB, 64 levels and 20,000 characters in one text. One with a syntax error is not used at all.

## Mission

`games/<game>/missions/<id>.toml`. The keys are the fields of `scripts/data/Mission.gd`; only `id` is required.

```toml
id = "gdi01"
display_name = "Reinforce Phoenix Base"
map_path = "res://games/ts/maps/gdi01.json"
player_house = "GDI"
starting_credits = 5000 # without it: the value of the map, then of the game
briefing = """
Commander, Nod forces have overrun our forward positions around Phoenix Base.
Reinforce the base and repel the assault before the defenses collapse."""

# Changes a trigger of the map, or adds one when the id is new.
[[triggers]]
id = "reinforcements"
enabled = false
```

## Changed values: rules patch

A map and a mission can change values of the game for their match. What they do not name stays as it is. The mission is applied after its map, so it wins where both change the same field.

In a map (`rules` beside `cells` and `entities`; the map editor keeps it, and writes `buildable` with the switch below the entity list):

```json
"rules": {
  "entities": {
    "GDI_SANDBAGS": { "buildable": true, "strength": 400 }
  }
}
```

In a mission:

```toml
[rules.global]
build_speed = 0.9

[rules.entities.GDI_LIGHT_INFANTRY]
cost = 100
weapons = ["Vulcan"]                              # the id of a weapon
prerequisite_necessary = { _add = ["GDI_RADAR"] } # a plain list replaces the old one

[rules.weapons.Vulcan]
damage = 12

[rules.warheads.SA.armor_damage_multipliers]
light = 0.6 # the other armors stay
```

| Category | Fields | Ids |
|---|---|---|
| `global` | `scripts/data/GlobalRules.gd` | none |
| `entities` | `scripts/data/EntityData.gd` | `games/<game>/entities/` |
| `weapons` | `scripts/data/WeaponData.gd` | `games/<game>/weapons/` |
| `warheads` | `scripts/data/WarheadData.gd` | `games/<game>/warheads/` |
| `projectiles` | `scripts/data/ProjectileData.gd` | `games/<game>/projectiles/` |

- A choice is written by its name (`entity_type = "Building"`), a vector as a list (`foundation = [2, 3]`), a color as `"#ff8000"`.
- `_add` and `_remove` change a list, a table is merged by key.
- A number has to be in the range of its field, `@export_range` in the script, or else between -1,000,000,000 and 1,000,000,000. The message names the range.
- `weapon_mount_groups` and the tables of `global` cannot be changed. New ids cannot be added; a mod can do that.

## Campaign

`games/<game>/campaigns/<id>.toml`.

```toml
id = "gdi"
display_name = "GDI Campaign"
faction_id = "GDI"
missions = ["gdi01"] # in the order they are played
```

## Tweak

`user://tweaks/<game>.toml`: values that you change for yourself, for every match. The categories and fields are those of a rules patch. `user://` is `~/.local/share/redot/app_userdata/ReSun` on Linux and `%APPDATA%\Redot\app_userdata\ReSun` on Windows. The game reads the file when it starts.

```toml
[global]
build_speed = 0.8

[entities.GDI_LIGHT_INFANTRY]
cost = 100
```

## Mod

A folder `user://mods/<id>/`, or `mods/<id>/` beside the executable. `mod.toml` says what it is, each file in `rules/` is a list of changes like a tweak.

`mods/heavy_titan/mod.toml`; only `id` is required, and it is the name of the folder:

```toml
id = "heavy_titan"
name = "Heavy Titan"
version = "1.0"
games = ["ts"] # without it: every game
game_version = "0.1" # version of the game that it was made for
authors = ["Somebody"]
license = "CC0"
dependencies = []          # mods that have to be there, they come first
load_after = ["more_tanks"] # comes first when it is there
conflicts = []             # mods that this one does not work with
```

`mods/heavy_titan/rules/units.toml`:

```toml
# A new entry starts as a copy of another one.
[entities.HEAVY_TITAN]
_inherits = "GDI_TITAN"
display_name = "Heavy Titan"
strength = 900
weapons = ["HeavyCannon"]

[weapons.HeavyCannon]
_inherits = "120mm"
damage = 90
```

- A new entry has the values that its parent has after this mod. The order in the files does not matter, and the parent can be a new entry as well.
- **Order**, the later one wins for each value: the game, mods, tweaks, map, mission. The log names both mods when two change the same value.
- **Order of the mods:** what a mod depends on comes first, then `order = ["one", "another"]` in `user://mods/order.toml`, then the ids by the alphabet.
- **Version of the game:** a mod whose `game_version` is newer than the game is loaded all the same, with one warning in the log. The parts of a version are numbers: 0.10 is newer than 0.9, and 0.1 is the same as 0.1.0. Texts such as `"0.2-beta"` are no versions.
- A mod is only text. Scripts, scenes and resources in its folder are ignored.

## All values of the game

`--write-rules` writes all values in effect to `user://rules/`, one file per category, and ends the game. With `--mission <id>` it writes those of the mission. Copy only what you want to change: a copy of everything also freezes what later versions of the game improve, and takes seconds to read.

```
./resun.x86_64 --headless -- --write-rules
```
