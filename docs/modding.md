# Changing the game with text files

| Data | Format |
|---|---|
| Default values of the game (entities, weapons, art, rules) | `.tres`, edited with Redot |
| Maps | JSON, written by the map editor |
| Missions and campaigns | [TOML](https://toml.io) |

Mistakes in a file are written to the log as warnings, with the file and the field. The rest of the file is used.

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
- `weapon_mount_groups` and the tables of `global` cannot be changed. New ids cannot be added.

## Campaign

`games/<game>/campaigns/<id>.toml`.

```toml
id = "gdi"
display_name = "GDI Campaign"
faction_id = "GDI"
missions = ["gdi01"] # in the order they are played
```
