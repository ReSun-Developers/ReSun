class_name Mod
extends Resource

## Mod — what the `mod.toml` of a mod says about it. The changes themselves are the files in
## its folder `rules`.

## The name of its folder.
@export var id: String = ""
@export var name: String = ""
@export var version: String = ""
@export var authors: PackedStringArray = PackedStringArray()
@export var license: String = ""
## Ids of the games it is for. Empty: all.
@export var games: PackedStringArray = PackedStringArray()
## Version of the game it was made for. In an older game the log has a warning.
@export var game_version: String = ""
## Ids of mods that have to be there, and come first.
@export var dependencies: PackedStringArray = PackedStringArray()
## Ids of mods that come first when they are there.
@export var load_after: PackedStringArray = PackedStringArray()
## Ids of mods that it does not work with.
@export var conflicts: PackedStringArray = PackedStringArray()

var folder: String = ""
