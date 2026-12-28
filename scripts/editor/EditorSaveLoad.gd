extends Node

## Above this a float no longer holds every whole number.
const MAX_EXACT_INT: float = 9007199254740992.0

var editor: Node3D = null

## The loaded map file. Whatever the editor does not write itself is saved again
## from here, so a map keeps its players, its scripting and any key the editor
## has never heard of.
var _loaded_map: Dictionary = {}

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


static func _read_map(path: String) -> Dictionary:
    var file := FileAccess.open(path, FileAccess.READ)
    if not file:
        return {}
    var parsed: Variant = JSON.parse_string(file.get_as_text())
    if not parsed is Dictionary:
        return {}
    # The editor writes these in any case. They are nearly the whole file, and more
    # than a kilobyte of memory per cell.
    for key: String in ["cells", "vertices", "entities"]:
        parsed.erase(key)
    return parsed


## Forgets the open map: its entities and what was kept from its file.
func clear_map() -> void:
    for key in editor._painted_entities:
        var node := editor._painted_entities[key].get("node") as Node3D
        if is_instance_valid(node):
            node.queue_free()
    editor._painted_entities.clear()
    _loaded_map = {}


func _on_load_file_selected(path: String) -> void:
    clear_map()
    var loaded := MapLoader.load_map_into(path, editor)
    _loaded_map = _read_map(path)
    var start_locations: Variant = _loaded_map.get("start_locations")
    editor._player_start_tool.load_data(start_locations if start_locations is Array else [])
    for entry in loaded:
        var key: String = entry.get("key", "")
        if key.is_empty():
            continue
        var node: Node3D = entry.get("node") as Node3D
        var data: Dictionary = entry.get("data", {})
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
