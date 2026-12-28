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

## Campaign

`games/<game>/campaigns/<id>.toml`.

```toml
id = "gdi"
display_name = "GDI Campaign"
faction_id = "GDI"
missions = ["gdi01"] # in the order they are played
```
