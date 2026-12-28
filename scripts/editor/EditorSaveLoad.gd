extends Node

## The open map is about to go away, its entities are still valid.
signal map_closing

## Another map is open, or none: `is_buildable()` may answer differently.
signal map_changed

## Above this a float no longer holds every whole number.
const MAX_EXACT_INT: float = 9007199254740992.0

var editor: Node3D = null

## The loaded map file. Whatever the editor does not write itself is saved again
## from here, so a map keeps its players, its scripting and any key the editor
## has never heard of.
var _loaded_map: Dictionary = {}

## Entities of the loaded map that have no place in the editor's store, which has
## one per cell and only those of the active game. Each is {"node", "data"}; the
## node is null when the game does not know the id. They are saved unchanged.
var _other_entities: Array[Dictionary] = []

var _save_dialog: FileDialog
var _load_dialog: FileDialog


func setup(ui: CanvasLayer) -> void:
    _save_dialog = FileDialog.new()
    _save_dialog.name = "SaveDialog"
    _save_dialog.file_mode = FileDialog.FILE_MODE_SAVE_FILE
    _save_dialog.access = FileDialog.ACCESS_FILESYSTEM
    _save_dialog.filters = PackedStringArray(["*.json ; JSON Files"])
    _save_dialog.file_selected.connect(_on_save_file_selected)
    ui.add_child(_save_dialog)
    _load_dialog = FileDialog.new()
    _load_dialog.name = "LoadDialog"
    _load_dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
    _load_dialog.access = FileDialog.ACCESS_FILESYSTEM
    _load_dialog.filters = PackedStringArray(["*.json ; JSON Files"])
    _load_dialog.file_selected.connect(_on_load_file_selected)
    ui.add_child(_load_dialog)


func on_save_pressed() -> void:
    _save_dialog.popup_centered(Vector2i(400, 300))


func on_load_pressed() -> void:
    _load_dialog.popup_centered(Vector2i(400, 300))


func _on_save_file_selected(path: String) -> void:
    var entities_array: Array[Dictionary] = []
    for cell_key in editor._painted_entities:
        var entry: Dictionary = editor._painted_entities[cell_key]
        var data: Dictionary = entry.get("data", {})
        var entity_entry := build_entity_entry(data)
        entity_entry["cell"] = cell_key
        entities_array.append(entity_entry)
    for entry in _other_entities:
        entities_array.append(_whole_numbers_as_int(entry["data"]))
    var extra: Dictionary = {
        "entities": entities_array,
        "start_locations": editor._player_start_tool.save_data(),
    }
    TerrainSystem.export_to_json(path, extra, _whole_numbers_as_int(_loaded_map))


## Serializes one tracked-entity data dict into its JSON map entry, with every
## field it has. The legacy `player_id` alias is filled from the house index only
## when the entity carries no explicit slot.
static func build_entity_entry(data: Dictionary) -> Dictionary:
    var entity_entry: Dictionary = _whole_numbers_as_int(data)
    if entity_entry.has("house_id") and not entity_entry.has("player_id"):
        var house_index := Houses.index_for(String(entity_entry["house_id"]))
        if house_index >= 0:
            entity_entry["player_id"] = house_index
    return entity_entry


## A copy in which 5.0 is 5. JSON has one type of number and the engine reads all
## of them as floats, so a 5 from a loaded map would be saved as 5.0.
static func _whole_numbers_as_int(value: Variant) -> Variant:
    if value is float and value == floorf(value) and absf(value) <= MAX_EXACT_INT:
        return int(value)
    if value is Array:
        return (value as Array).map(_whole_numbers_as_int)
    if value is Dictionary:
        var out: Dictionary = {}
        for key: Variant in value:
            out[key] = _whole_numbers_as_int(value[key])
        return out
    return value


func _read_map(path: String) -> Dictionary:
    var file := FileAccess.open(path, FileAccess.READ)
    if not file:
        return {}
    var parsed: Variant = JSON.parse_string(file.get_as_text())
    if not parsed is Dictionary:
        return {}
    var entities: Variant = parsed.get("entities")
    for entity: Variant in entities if entities is Array else []:
        if not entity is Dictionary:
            continue
        var is_readable := MapLoader.is_readable(entity, MapLoader.ENTITY_FIELDS)
        if not is_readable or not EntityFactory.get_entity_data(entity.get("id", "")):
            _other_entities.append({"node": null, "data": entity})
    # The editor writes the vertices and entities in any case, and they are nearly the whole
    # file. The other two are in older maps only, are never read and must not get into the
    # saved one.
    for key: String in ["vertices", "entities", "cells", "map_size"]:
        parsed.erase(key)
    return parsed


## Forgets the open map: its entities and what was kept from its file.
func clear_map() -> void:
    map_closing.emit()
    for entry: Dictionary in editor._painted_entities.values() + _other_entities:
        var node := entry.get("node") as Node3D
        if is_instance_valid(node):
            node.queue_free()
    editor._painted_entities.clear()
    _other_entities.clear()
    _loaded_map = {}
    map_changed.emit()


## Whether an entity type can be built on the open map: what the map says, or the game.
func is_buildable(entity_id: String) -> bool:
    var of_game: bool = EntityFactory.get_entity_data(entity_id).buildable
    var of_map: Variant = _table(_table(_table(_loaded_map, "rules"), "entities"), entity_id).get(
        "buildable"
    )
    return of_map if of_map is bool else of_game


## Lets the open map change whether a type can be built. The map names only what differs from
## the game, see RulesPatch.
func set_buildable(entity_id: String, buildable: bool) -> void:
    var rules := _table(_loaded_map, "rules")
    var entities := _table(rules, "entities")
    var fields := _table(entities, entity_id)
    fields.erase("buildable")
    if buildable != EntityFactory.get_entity_data(entity_id).buildable:
        fields["buildable"] = buildable
    _put(entities, entity_id, fields)
    _put(rules, "entities", entities)
    _put(_loaded_map, "rules", rules)


## The table under `key`, empty when there is none.
static func _table(parent: Dictionary, key: String) -> Dictionary:
    var value: Variant = parent.get(key)
    return value if value is Dictionary else {}


static func _put(parent: Dictionary, key: String, table: Dictionary) -> void:
    if table.is_empty():
        parent.erase(key)
    else:
        parent[key] = table


func _on_load_file_selected(path: String) -> void:
    # A file that is no map leaves the open one as it is.
    if TerrainSystem.read_map(path).is_empty():
        return
    clear_map()
    var loaded := MapLoader.load_map_into(path, editor)
    _loaded_map = _read_map(path)
    map_changed.emit()
    var start_locations: Variant = _loaded_map.get("start_locations")
    editor._player_start_tool.load_data(start_locations if start_locations is Array else [])
    for entry in loaded:
        var key: String = entry.get("key", "")
        var node: Node3D = entry.get("node") as Node3D
        var data: Dictionary = entry.get("data", {})
        if key.is_empty() or editor._painted_entities.has(key):
            _other_entities.append({"node": node, "data": data})
            continue
        editor._painted_entities[key] = {"node": node, "data": data}
        if not is_instance_valid(node):
            continue
        var entity_id: String = data.get("id", "")
        var entity_data := EntityFactory.get_entity_data(entity_id)
        if not entity_data:
            continue
        var select_comp := EditorSelectComponent.new()
        select_comp.name = "EditorSelectComponent"
        node.add_child(select_comp)
        select_comp.configure(entity_data, key, editor._painted_entities[key])
        WallConnections.place(node, entity_data)
