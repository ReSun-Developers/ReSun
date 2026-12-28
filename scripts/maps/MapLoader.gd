extends Node
class_name MapLoader

const OVERRIDE_KEYS: PackedStringArray = [
    "strength",
    "resource_type_id",
    "resource_regrowth_rate",
    "radius_cells",
    "node_count",
    "spawn_strength",
    "max_spawn_strength",
    # Bridge overlay cells carry their deck kind/land/level/end flag/rise and
    # shared piece id so a multi-level span resolves each deck at its own
    # surface on reload (bridges-walkable-surface: "Bridge entity persistence via
    # the entities array"). Absent keys keep the overlay resource's defaults.
    "bridge_kind",
    "bridge_land",
    "bridge_level",
    "bridge_end",
    "bridge_rise",
    "bridge_piece_id",
]

## The fields that are read here, with the type they have in a map file.
const ENTITY_FIELDS: Dictionary[String, int] = {
    "id": TYPE_STRING,
    "cell": TYPE_STRING,
    "house_id": TYPE_STRING,
    "player_id": TYPE_FLOAT,
    "rotation_y": TYPE_FLOAT,
    "current_health": TYPE_FLOAT,
    "bridge_rise": TYPE_FLOAT,
}
const START_FIELDS: Dictionary[String, int] = {"player_id": TYPE_FLOAT, "cell": TYPE_STRING}

## Names that a message about skipped entries shows at most.
const MAX_SHOWN: int = 5

## Optional top-level scripting keys preserved on a map round-trip.
const SCRIPTING_KEYS: PackedStringArray = ["triggers", "waypoints", "variables"]


## Reads the optional scripting block from a map JSON file. Always returns a
## dictionary with the three keys (empty defaults) so callers can arm blindly. What has the
## wrong type is skipped, and the key "is_incomplete" says so. The triggers and the waypoints
## are checked by those who read them.
static func read_scripting(path: String) -> Dictionary:
    var out := {"triggers": [], "waypoints": {}, "variables": {}}
    var file := FileAccess.open(path, FileAccess.READ)
    if not file:
        return out
    var json: Variant = JSON.parse_string(file.get_as_text())
    file.close()
    if not json is Dictionary:
        return out
    var skipped: Array[String] = []
    for key in SCRIPTING_KEYS:
        out[key] = _read_block(json, key, out[key], skipped)
    var variables: Dictionary = out["variables"]
    for scope: String in ["globals", "locals"]:
        if variables.has(scope):
            variables[scope] = _read_names(variables, scope, skipped)
    if not skipped.is_empty():
        out["is_incomplete"] = true
    return out


## The rules patch of a map JSON file, empty when it has none.
static func read_rules(path: String) -> Dictionary:
    var json: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
    return {"source": path, "rules": json.get("rules", {}) if json is Dictionary else {}}


static func load_map_into(path: String, parent: Node) -> Array[Dictionary]:
    if not TerrainSystem.import_from_json(path):
        return []
    var json: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))

    var theater_id: Variant = json.get("theater_id", "")
    if not theater_id is String:
        push_warning("MapLoader: 'theater_id' of the map is skipped, it is no text")
        theater_id = ""
    # A map without one gets the first theater of the game, not that of the last map.
    TerrainCatalog.set_active_theater(theater_id)

    BoundsSystem.apply_saved_bounds(json)
    var entities := read_list(json, "entities", ENTITY_FIELDS)
    var starts := read_list(json, "start_locations", START_FIELDS)

    # Load the models of the whole map ahead of entity creation.
    var placed: Dictionary[String, EntityData] = {}
    for entry_dict in entities:
        var id: String = entry_dict.get("id", "")
        placed[id] = EntityFactory.get_entity_data(id)
    BatchLoader.preload_batch(EntityModels.of_entities(placed.values()))

    var result: Array[Dictionary] = []
    for entry_dict in entities:
        var entity_id: String = entry_dict.get("id", "")
        if entity_id.is_empty():
            continue
        var overrides: Dictionary = {}
        for key in OVERRIDE_KEYS:
            if entry_dict.has(key):
                overrides[key] = entry_dict[key]

        var entry_player_id: int = entry_dict.get("player_id", -1)
        var entity_data := EntityFactory.get_entity_data(entity_id)
        if entity_data and entity_data.is_upgrade():
            push_warning(
                LogText.clean("MapLoader: upgrade %s is no entity, list it at its host" % entity_id)
            )
            continue
        if entity_data and entity_data.is_fence_section():
            push_warning(
                LogText.clean("MapLoader: %s appears by itself between its posts" % entity_id)
            )
            continue
        var cell_str: String = entry_dict.get("cell", "")
        var has_cell := false
        var cell := Vector2i.ZERO
        var world_pos := Vector3.ZERO
        if not cell_str.is_empty():
            var parts := cell_str.split(",")
            if parts.size() == 2:
                has_cell = true
                cell = Vector2i(parts[0].to_int(), parts[1].to_int())
                # The map editor stores a building's cell as its footprint origin
                # and places the entity at the footprint center. Match that so
                # dock/foundation cells (derived from the entity's world
                # position) line up with where the building visually sits.
                world_pos = placement_position(cell, entity_data)
                if entity_data and entity_data.bridge_kind != EntityData.BridgeKind.NONE:
                    # Deck mesh sits at its walkable surface: the cell's lowest
                    # terrain corner plus the authored rise (matching
                    # BridgeComponent.get_surface_height, so a deck cell abutting a
                    # raised end/cliff does not inherit its corners). The persisted
                    # per-level `bridge_rise` override wins, so a stacked level-2
                    # deck loads above the level-1 deck. Registry-free by design:
                    # the bridge registry may not be rebuilt yet at load time.
                    var deck_rise: float = entity_data.bridge_rise
                    if overrides.has("bridge_rise"):
                        deck_rise = float(overrides["bridge_rise"])
                    world_pos.y = TerrainSystem.get_cell_min_height(cell) + deck_rise
                else:
                    var cell_data: Dictionary = TerrainSystem.get_cell(cell)
                    if not cell_data.is_empty():
                        var h: int = cell_data.get("max_height", cell_data.get("height", 0))
                        world_pos.y = float(h) * TerrainSystem.HEIGHT_STEP

        if entity_data and entity_data.is_terrain_modifier():
            if has_cell:
                TerrainSystem.paint_land_type(
                    FoundationComponent.footprint_cells(entity_data.foundation, cell),
                    entity_data.to_land_type
                )
            continue

        # Editor loads detach: entities render but register no live occupancy.
        # Detected by the map editor's content store (`_painted_entities`), not
        # the `is_map_editor` meta, which non-editor callers also set to skip
        # camera framing.
        var detached: bool = parent.get("_painted_entities") != null
        var entity := (
            (
                EntityFactory
                . spawn(
                    entity_id,
                    {
                        "world_pos": world_pos,
                        "player_id": entry_player_id,
                        "overrides": overrides,
                        "parent": parent,
                        "detached": detached,
                    }
                )
            )
            as Node3D
        )
        if not entity:
            continue

        var house_id := resolve_house_id(entry_dict)
        if not house_id.is_empty():
            entity.set_meta("house_id", house_id)
        if has_cell:
            var rotation_y: float = entry_dict.get("rotation_y", 0.0)
            if rotation_y != 0.0:
                if entity_data and entity_data.entity_type != EntityData.EntityType.BUILDING:
                    _apply_rotation_with_slope(entity, rotation_y)
        var upgrades: Variant = entry_dict.get("upgrades", [])
        for upgrade_id: Variant in upgrades if upgrades is Array else [upgrades]:
            var host := UpgradeHostComponent.of(entity)
            var upgrade := EntityFactory.get_entity_data(str(upgrade_id))
            if host == null or not host.install(upgrade):
                var message := "MapLoader: %s does not take upgrade %s" % [entity_id, upgrade_id]
                push_warning(LogText.clean(message))
        var current_health: int = entry_dict.get("current_health", 0)
        if current_health > 0:
            var hp := entity.get_node_or_null("HealthComponent") as HealthComponent
            if hp:
                hp.current_health = current_health
        result.append({"key": cell_str, "node": entity, "data": entry_dict})

    var nodes: Array[Node3D] = []
    nodes.assign(result.map(func(loaded: Dictionary) -> Node3D: return loaded["node"]))
    FencePostComponent.connect_all(nodes)

    if not parent.has_meta("is_map_editor") and json.has("start_locations"):
        _frame_camera_to_local_start(starts)
    return result


## Whether an entry of a list in a map is an object whose `fields` have the right type.
static func is_readable(entry: Variant, fields: Dictionary[String, int]) -> bool:
    return entry is Dictionary and wrong_field(entry, fields).is_empty()


## The first of the `fields` that has the wrong type, or "".
static func wrong_field(entry: Dictionary, fields: Dictionary[String, int]) -> String:
    for field in fields:
        if not entry.has(field):
            continue
        var type := typeof(entry[field])
        # All numbers of a file are floats, the editor also hands over whole ones.
        if type != fields[field] and not (type == TYPE_INT and fields[field] == TYPE_FLOAT):
            return field
    return ""


## The entries of a list in a map. Those that cannot be read are skipped, with one message
## for all of them.
static func read_list(
    json: Dictionary, key: String, fields: Dictionary[String, int]
) -> Array[Dictionary]:
    var out: Array[Dictionary] = []
    var list: Array = _read_block(json, key, [])
    out.assign(list.filter(is_readable.bind(fields)))
    if out.size() < list.size():
        push_warning(
            (
                "MapLoader: skipped %d entries of '%s' with a value of the wrong type"
                % [list.size() - out.size(), key]
            )
        )
    return out


## One message for all entries of a list or object that are skipped. It names the first ones.
static func report_skipped(key: String, names: Array[String]) -> void:
    if not names.is_empty():
        var message := (
            "MapLoader: skipped %d entries of '%s' that cannot be used: %s"
            % [names.size(), key, first_of(names)]
        )
        push_warning(LogText.clean(message))


## The first few of many texts in one, for a message that anybody can still read.
static func first_of(texts: Array[String]) -> String:
    var shown := texts.slice(0, MAX_SHOWN).map(func(text: String) -> String: return text.left(120))
    var rest := texts.size() - shown.size()
    return ", ".join(shown) + (" and %d more" % rest if rest > 0 else "")


## The list or object under `key`, or `default` when there is none. One of the wrong type is
## skipped with a message, and its key gets into `skipped`.
static func _read_block(
    json: Dictionary, key: String, default: Variant, skipped: Array[String] = []
) -> Variant:
    var value: Variant = json.get(key, default)
    if typeof(value) == typeof(default):
        return value
    var expected := "list" if default is Array else "object"
    push_warning("MapLoader: '%s' of the map is skipped, it is no %s" % [key, expected])
    skipped.append(key)
    return default


## The texts of a list. All other entries are skipped, and get into `skipped`.
static func _read_names(json: Dictionary, key: String, skipped: Array[String]) -> Array[String]:
    var out: Array[String] = []
    var wrong: Array[String] = []
    var list: Array = _read_block(json, key, [], skipped)
    for i in list.size():
        if list[i] is String:
            out.append(list[i])
        else:
            wrong.append("entry %d" % (i + 1))
    report_skipped(key, wrong)
    skipped.append_array(wrong)
    return out


## House id for a map entity entry: an explicit `house_id` wins; legacy entries
## fall back to a `player_id` below the house-list size mapped onto that house.
## Returns "" when the entry carries no house information.
static func resolve_house_id(entry: Dictionary) -> String:
    var house_id: String = entry.get("house_id", "")
    if not house_id.is_empty():
        return house_id
    var legacy_player: int = entry.get("player_id", -1)
    var house_ids := Houses.ids()
    if legacy_player >= 0 and legacy_player < house_ids.size():
        return house_ids[legacy_player]
    return ""


## Gameplay-only: frame the camera on the local player's start location.
## Maps with no `start_locations` key keep the existing default behavior and
## are left untouched. When the key is present, the local player's override is
## used if listed, otherwise the shared default cluster cell.
static func _frame_camera_to_local_start(starts: Array[Dictionary]) -> void:
    var tree: SceneTree = Engine.get_main_loop() as SceneTree
    if not tree:
        return
    var bounds: Node = tree.root.get_node_or_null("BoundsSystem")
    if bounds == null:
        return
    var local_player: int = 0
    var pm: Node = tree.root.get_node_or_null("PlayerManager")
    if pm and pm.has_method("get_local_player_id"):
        local_player = pm.get_local_player_id()
    var override_cell: Vector2i = Vector2i(-999, -999)
    var found := false
    for entry in starts:
        if int(entry.get("player_id", -1)) != local_player:
            continue
        var parts := (entry.get("cell", "") as String).split(",")
        if parts.size() == 2:
            override_cell = Vector2i(parts[0].to_int(), parts[1].to_int())
            found = true
            break
    var start: Vector2i = override_cell if found else bounds.default_start_cell(local_player)
    bounds.center_camera_on_cell(start)


## World position for a map entity. Buildings are placed at the footprint
## center (matching the editor / BuildingManager), everything else at the cell
## center.
static func placement_position(cell: Vector2i, data: EntityData) -> Vector3:
    if data and data.entity_type == EntityData.EntityType.BUILDING:
        return CellUtil.cell_origin_to_world(cell, data.foundation)
    return CellUtil.cell_to_world(cell)


static func _apply_rotation_with_slope(node: Node3D, rotation_y_deg: float) -> void:
    var yaw := deg_to_rad(rotation_y_deg)
    var forward := Vector3(-sin(yaw), 0.0, -cos(yaw))
    var normal := TerrainSystem.get_normal_at_world(node.global_position).normalized()
    if normal.is_equal_approx(Vector3.UP):
        node.rotation.y = yaw
        return
    var projected := (forward - forward.dot(normal) * normal).normalized()
    var right := projected.cross(normal).normalized()
    var basis := Basis()
    basis.x = right
    basis.y = normal
    basis.z = -projected
    node.global_transform.basis = basis
