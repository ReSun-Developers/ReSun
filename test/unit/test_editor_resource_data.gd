extends Node

# Editor resource tools resolve their painted entity from registered data.

const _SAVE_LOAD := preload("res://scripts/editor/EditorSaveLoad.gd")

const CRYSTAL_ID: String = "TEST_PRIMARY_CRYSTAL"
const CRYSTAL_B_ID: String = "TEST_SECONDARY_CRYSTAL"
const TREE_ID: String = "TEST_PRIMARY_TREE"
const CATEGORY: String = "test_ore"

var _ef: Node = null
var _saved_rules: GlobalRules = null


class FakeEditor:
    extends Node3D

    enum Tool { NONE, PAINT_RESOURCE, ERASE, PLACE_ENTITY }

    var _painted_entities: Dictionary = {}
    var _active_tool: int = Tool.PAINT_RESOURCE
    var _hovered_cell: Vector2i = Vector2i(5, 5)
    var _player_start_tool: Node = null

    func _cell_world_pos(cell: Vector2i) -> Vector3:
        return Vector3(float(cell.x), 0.0, float(cell.y))

    func _cell_origin_world_pos(cell: Vector2i, _footprint: Vector2i) -> Vector3:
        return _cell_world_pos(cell)


class FakeStartTool:
    extends Node

    func load_data(_data: Array) -> void:
        pass

    func save_data() -> Array:
        return []


class WarningCounter:
    extends Logger

    var count: int = 0

    func _log_error(
        _function: String,
        _file: String,
        _line: int,
        code: String,
        rationale: String,
        _editor_notify: bool,
        _error_type: int,
        _script_backtraces: Array[ScriptBacktrace]
    ) -> void:
        if (code + rationale).contains("no primary resource"):
            count += 1


func _press(painter: Node, pressed: bool) -> void:
    var event := InputEventMouseButton.new()
    event.button_index = MOUSE_BUTTON_LEFT
    event.pressed = pressed
    painter.handle_input(event)


func _drag_over(painter: Node, editor: Node3D, cell: Vector2i, held := true) -> void:
    editor._hovered_cell = cell
    var event := InputEventMouseMotion.new()
    event.button_mask = MOUSE_BUTTON_MASK_LEFT if held else 0
    painter.handle_input(event)


func _amount_ratio(editor: Node3D, key: String) -> float:
    var node := editor._painted_entities.get(key, {}).get("node") as Node3D
    var res := node.get_node_or_null("ResourceComponent") as ResourceComponent if node else null
    return res.get_amount() / res.get_max_amount() if res else -1.0


func _register(
    id: String,
    resource_type: String,
    strength: int,
    category: String,
    spawner: bool,
    spawned_id: String
) -> void:
    var data := EntityData.new()
    data.id = id
    data.display_name = id
    data.entity_type = EntityData.EntityType.TERRAIN
    data.strength = strength
    data.owner = ["Neutral"]
    data.foundation = Vector2i(1, 1)
    data.resource_category = category
    data.resource_type_id = resource_type
    data.resource_spawner = spawner
    data.spawned_entity_id = spawned_id
    data.procedural_resource_visual = true
    EntityFactory._entity_cache[id] = data


func _setup() -> void:
    _saved_rules = EntityFactory.get_global_rules()
    var rules := GlobalRules.new()
    rules.primary_resource_category = CATEGORY
    EntityFactory.set_global_rules(rules)
    _register(CRYSTAL_ID, "test_green", 420, CATEGORY, false, "")
    _register(TREE_ID, "", 0, "test_ore_tree", true, CRYSTAL_ID)


func _teardown() -> void:
    for id in [CRYSTAL_ID, CRYSTAL_B_ID, TREE_ID]:
        EntityFactory._entity_cache.erase(id)
    EntityFactory.set_global_rules(_saved_rules)


func _make_painter(editor: Node3D) -> Node:
    var painter = preload("res://scripts/editor/ResourcePainter.gd").new()
    painter.editor = editor
    return painter


func _make_placer(editor: Node3D) -> Node:
    var placer = preload("res://scripts/editor/EntityPlacer.gd").new()
    placer.editor = editor
    return placer


func test_paint_uses_registered_crystal_id_type_and_strength() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    _setup()
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    painter._paint_resource_cell(Vector2i(5, 3), "5,3")
    var entry: Dictionary = editor._painted_entities.get("5,3", {})
    TestHelper.assert_eq(
        entry.get("data", {}).get("id", ""), CRYSTAL_ID, "painted id comes from registered data"
    )
    var node := entry.get("node") as Node3D
    TestHelper.assert_true(node != null, "painted entity was created")
    if node:
        TestHelper.assert_true(node.get_parent() == editor, "painted entity is parented to editor")
        var res := node.get_node_or_null("ResourceComponent") as ResourceComponent
        TestHelper.assert_true(res != null, "painted entity has a ResourceComponent")
        if res:
            TestHelper.assert_eq(
                res.resource_type_id, "test_green", "painted type comes from registered data"
            )
        var hp := node.get_node_or_null("HealthComponent") as HealthComponent
        (
            TestHelper
            . assert_eq(
                hp.current_health if hp else -1,
                210,
                "health is strength% of the registered entity's strength",
            )
        )
    var saved := _SAVE_LOAD.build_entity_entry(entry.get("data", {}))
    TestHelper.assert_eq(saved.get("id", ""), CRYSTAL_ID, "saved entry keeps the resolved id")
    TestHelper.assert_eq(
        int(saved.get("current_health", 0)), 210, "saved entry keeps the painted health"
    )
    TestHelper.assert_true(
        not saved.has("resource_type_id"), "saved entry drops the redundant type override"
    )
    painter.free()
    editor.free()
    _teardown()


func test_paint_follows_changed_primary_crystal() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    _setup()
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    painter._paint_resource_cell(Vector2i(1, 1), "1,1")
    (
        TestHelper
        . assert_eq(
            editor._painted_entities.get("1,1", {}).get("data", {}).get("id", ""),
            CRYSTAL_ID,
            "first paint uses the initial primary crystal",
        )
    )
    _register(CRYSTAL_B_ID, "test_blue", 250, CATEGORY, false, "")
    var tree := EntityFactory._entity_cache[TREE_ID] as EntityData
    tree.spawned_entity_id = CRYSTAL_B_ID
    painter._paint_resource_cell(Vector2i(2, 2), "2,2")
    var entry: Dictionary = editor._painted_entities.get("2,2", {})
    (
        TestHelper
        . assert_eq(
            entry.get("data", {}).get("id", ""),
            CRYSTAL_B_ID,
            "paint follows the tree's newly spawned crystal",
        )
    )
    var node := entry.get("node") as Node3D
    var res := node.get_node_or_null("ResourceComponent") as ResourceComponent if node else null
    TestHelper.assert_eq(
        res.resource_type_id if res else "", "test_blue", "paint follows the new resource type"
    )
    var hp := node.get_node_or_null("HealthComponent") as HealthComponent if node else null
    TestHelper.assert_eq(
        hp.current_health if hp else -1, 125, "paint follows the new entity's strength"
    )
    painter.free()
    editor.free()
    _teardown()


func test_place_tree_uses_registered_spawner_id() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    _setup()
    var editor := FakeEditor.new()
    var placer := _make_placer(editor)
    placer._place_tree_on_cell(Vector2i(4, 7))
    var entry: Dictionary = editor._painted_entities.get("4,7", {})
    TestHelper.assert_eq(
        entry.get("data", {}).get("id", ""), TREE_ID, "placed tree id comes from registered data"
    )
    var node := entry.get("node") as Node3D
    TestHelper.assert_true(node != null, "placed tree was created")
    if node:
        (
            TestHelper
            . assert_true(
                node.get_node_or_null("ResourceTreeComponent") != null,
                "placed entity is a resource-tree spawner",
            )
        )
    placer.free()
    editor.free()
    _teardown()


func test_place_tree_replaces_existing_entry() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    _setup()
    var editor := FakeEditor.new()
    var existing := Node3D.new()
    existing.name = "OldEntity"
    editor.add_child(existing)
    editor._painted_entities["4,7"] = {"node": existing, "data": {"id": "OLD_ENTITY"}}
    var placer := _make_placer(editor)
    placer._place_tree_on_cell(Vector2i(4, 7))
    var entry: Dictionary = editor._painted_entities.get("4,7", {})
    TestHelper.assert_eq(
        entry.get("data", {}).get("id", ""), TREE_ID, "occupied cell gets the resolved tree"
    )
    TestHelper.assert_true(entry.get("node") != existing, "occupied cell node is replaced")
    placer.free()
    editor.free()
    _teardown()


func test_no_candidate_leaves_tools_unchanged() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    if (
        not EntityFactory.has_method("get_primary_resource_entity")
        or not EntityFactory.has_method("get_primary_resource_tree_entity")
    ):
        TestHelper.fail("primary resource catalog queries are missing")
        return
    var saved := EntityFactory.get_global_rules()
    var rules := GlobalRules.new()
    rules.primary_resource_category = "missing_category"
    EntityFactory.set_global_rules(rules)
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    painter._paint_resource_cell(Vector2i(9, 9), "9,9")
    TestHelper.assert_true(
        not editor._painted_entities.has("9,9"), "paint adds nothing without a candidate"
    )
    var pod := Node3D.new()
    var pod_res := ResourceComponent.new()
    pod_res.name = "ResourceComponent"
    pod_res.resource_type_id = "test_green"
    pod.add_child(pod_res)
    var pod_hp := HealthComponent.new()
    pod_hp.name = "HealthComponent"
    pod_hp.max_health = 100
    pod_hp.current_health = 100
    pod.add_child(pod_hp)
    editor.add_child(pod)
    editor._painted_entities["7,7"] = {"node": pod, "data": {"id": "KEEP_POD", "strength": 100}}
    painter._paint_resource_cell(Vector2i(7, 7), "7,7")
    (
        TestHelper
        . assert_eq(
            editor._painted_entities["7,7"].get("data", {}).get("strength", -1),
            100,
            "repainting an existing pod is a no-op without a candidate",
        )
    )
    var existing := Node3D.new()
    existing.name = "ExistingEntity"
    editor.add_child(existing)
    editor._painted_entities["8,8"] = {"node": existing, "data": {"id": "KEEP_ME"}}
    var placer := _make_placer(editor)
    placer._place_tree_on_cell(Vector2i(8, 8))
    TestHelper.assert_true(
        editor._painted_entities.has("8,8"), "tree placement keeps the existing entry"
    )
    (
        TestHelper
        . assert_eq(
            editor._painted_entities.get("8,8", {}).get("data", {}).get("id", ""),
            "KEEP_ME",
            "tree placement keeps the existing metadata",
        )
    )
    painter.free()
    placer.free()
    editor.free()
    EntityFactory.set_global_rules(saved)


func test_fallback_without_spawner_uses_first_id() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    if (
        not EntityFactory.has_method("get_primary_resource_entity")
        or not EntityFactory.has_method("get_primary_resource_tree_entity")
    ):
        TestHelper.fail("primary resource catalog queries are missing")
        return
    _setup()
    var rules := GlobalRules.new()
    rules.primary_resource_category = "fallback_category"
    EntityFactory.set_global_rules(rules)
    _register("TEST_Z_CRYSTAL", "test_z", 100, "fallback_category", false, "")
    _register("TEST_A_CRYSTAL", "test_a", 100, "fallback_category", false, "")
    var tree: EntityData = EntityFactory.get_primary_resource_tree_entity()
    var crystal: EntityData = EntityFactory.get_primary_resource_entity()
    TestHelper.assert_true(tree == null, "no spawner means no primary tree")
    (
        TestHelper
        . assert_eq(
            crystal.id if crystal else "",
            "TEST_A_CRYSTAL",
            "fallback picks the first id-ordered crystal",
        )
    )
    EntityFactory._entity_cache.erase("TEST_Z_CRYSTAL")
    EntityFactory._entity_cache.erase("TEST_A_CRYSTAL")
    _teardown()


func test_candidates_without_id_or_type_are_skipped() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    if (
        not EntityFactory.has_method("get_primary_resource_entity")
        or not EntityFactory.has_method("get_primary_resource_tree_entity")
    ):
        TestHelper.fail("primary resource catalog queries are missing")
        return
    _setup()
    EntityFactory._entity_cache.erase(TREE_ID)
    _register("", "test_blank", 100, CATEGORY, false, "")
    _register("TEST_UNTYPED_CRYSTAL", "", 100, CATEGORY, false, "")
    var crystal: EntityData = EntityFactory.get_primary_resource_entity()
    (
        TestHelper
        . assert_eq(
            crystal.id if crystal else "",
            CRYSTAL_ID,
            "candidates with an empty id or type are skipped",
        )
    )
    EntityFactory._entity_cache.erase("")
    EntityFactory._entity_cache.erase("TEST_UNTYPED_CRYSTAL")
    _teardown()


func test_queries_return_null_without_rules() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    if (
        not EntityFactory.has_method("get_primary_resource_entity")
        or not EntityFactory.has_method("get_primary_resource_tree_entity")
    ):
        TestHelper.fail("primary resource catalog queries are missing")
        return
    _setup()
    EntityFactory.set_global_rules(null)
    TestHelper.assert_true(
        EntityFactory.get_primary_resource_tree_entity() == null, "no rules means no primary tree"
    )
    (
        TestHelper
        . assert_true(
            EntityFactory.get_primary_resource_entity() == null,
            "no rules means no primary resource entity",
        )
    )
    _teardown()


func test_real_ts_catalog_resolves_canonical_pair() -> void:
    if _ef == null:
        TestHelper.fail("EntityFactory not injected")
        return
    if (
        not EntityFactory.has_method("get_primary_resource_entity")
        or not EntityFactory.has_method("get_primary_resource_tree_entity")
    ):
        TestHelper.fail("primary resource catalog queries are missing")
        return
    var snap := TestHelper.snapshot_game_context(GameContext)
    GameContext.select_game("ts")
    (
        TestHelper
        . assert_true(
            EntityFactory.get_entity_data("TIBERIUM_BLUE_01") != null,
            "TS registers an overlay crystal variant in the primary category",
        )
    )
    var tree: EntityData = EntityFactory.get_primary_resource_tree_entity()
    var crystal: EntityData = EntityFactory.get_primary_resource_entity()
    TestHelper.assert_true(tree != null, "TS registers a primary resource tree")
    TestHelper.assert_eq(tree.id if tree else "", "TIBERIUM_TREE", "TS primary tree")
    TestHelper.assert_true(crystal != null, "TS registers a primary resource entity")
    TestHelper.assert_eq(crystal.id if crystal else "", "TIBERIUM_RIPARIUS", "TS primary crystal")
    GameContext.select_game("")
    TestHelper.assert_true(
        EntityFactory.get_primary_resource_entity() == null, "unloading the game drops the result"
    )
    TestHelper.restore_game_context(GameContext, snap)


func test_strength_sets_and_adds_partial_amount() -> void:
    _setup()
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    painter.set_strength(30.0)
    for expected: float in [0.3, 0.6, 0.9, 1.0, 1.0]:
        _press(painter, true)
        _press(painter, false)
        TestHelper.assert_true(
            absf(_amount_ratio(editor, "5,5") - expected) < 0.005,
            "amount %f after another 30%% click" % expected
        )
    var node := editor._painted_entities["5,5"].get("node") as Node3D
    var hp := node.get_node("HealthComponent") as HealthComponent
    TestHelper.assert_eq(hp.max_health, 420, "painting never lowers the crystal's full strength")
    painter.free()
    editor.free()
    _teardown()


func test_zero_strength_paints_nothing() -> void:
    _setup()
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    painter.set_strength(0.0)
    _press(painter, true)
    TestHelper.assert_eq(editor._painted_entities.size(), 0, "0% strength creates no crystal")
    painter.set_strength(10.0)
    _press(painter, true)
    TestHelper.assert_eq(editor._painted_entities.size(), 1, "same click paints at 10%")
    painter.free()
    editor.free()
    _teardown()


func test_stroke_paints_each_cell_once() -> void:
    _setup()
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    painter.set_strength(30.0)
    painter.set_radius(2.0)
    _press(painter, true)
    for cell: Vector2i in [Vector2i(5, 5), Vector2i(5, 5), Vector2i(6, 5), Vector2i(5, 5)]:
        _drag_over(painter, editor, cell)
    _press(painter, false)
    TestHelper.assert_eq(editor._painted_entities.size(), 12, "stroke covers a 4x3 block")
    for key: String in editor._painted_entities:
        TestHelper.assert_true(
            absf(_amount_ratio(editor, key) - 0.3) < 0.005, "cell %s got one 30%% dose" % key
        )
    painter.free()
    editor.free()
    _teardown()


func test_stroke_without_candidate_warns_once() -> void:
    _setup()
    EntityFactory.get_global_rules().primary_resource_category = "missing_category"
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    painter.set_radius(3.0)
    var counter := WarningCounter.new()
    OS.add_logger(counter)
    _press(painter, true)
    for x in range(6, 16):
        _drag_over(painter, editor, Vector2i(x, 5))
    _press(painter, false)
    OS.remove_logger(counter)
    TestHelper.assert_eq(counter.count, 1, "one warning for the whole stroke")
    TestHelper.assert_eq(editor._painted_entities.size(), 0, "nothing painted")
    EntityFactory.get_global_rules().primary_resource_category = CATEGORY
    _press(painter, true)
    TestHelper.assert_eq(editor._painted_entities.size(), 25, "same stroke paints once resolvable")
    painter.free()
    editor.free()
    _teardown()


func test_spawner_with_unknown_crystal_is_skipped() -> void:
    _setup()
    # Sorts before TREE_ID, but its crystal is not registered.
    _register("TEST_A_BROKEN_TREE", "", 0, "test_ore_tree", true, "TEST_NOT_REGISTERED")
    TestHelper.assert_eq(
        EntityFactory.get_primary_resource_tree_entity().id, TREE_ID, "next valid spawner wins"
    )
    EntityFactory._entity_cache.erase(TREE_ID)
    TestHelper.assert_true(
        EntityFactory.get_primary_resource_tree_entity() == null, "broken spawner is no candidate"
    )
    TestHelper.assert_eq(
        EntityFactory.get_primary_resource_entity().id, CRYSTAL_ID, "crystal falls back to id order"
    )
    EntityFactory._entity_cache.erase("TEST_A_BROKEN_TREE")
    _teardown()


## Id, type, health and amount of every tracked resource crystal, by cell.
func _crystal_state(editor: Node3D) -> Dictionary:
    var out: Dictionary = {}
    for key: String in editor._painted_entities:
        var node := editor._painted_entities[key].get("node") as Node3D
        var res := node.get_node_or_null("ResourceComponent") as ResourceComponent
        if res == null:
            continue
        var hp := node.get_node("HealthComponent") as HealthComponent
        out[key] = [
            editor._painted_entities[key]["data"]["id"],
            res.resource_type_id,
            hp.current_health,
            hp.max_health,
            "%.1f" % res.get_amount(),
        ]
    return out


## Repo map saved before data-resolved painting: loads unchanged, and painted,
## topped-up, erased and overlay crystals survive save + reload.
func test_repo_map_round_trip_keeps_crystals() -> void:
    var snap := TestHelper.snapshot_game_context(GameContext)
    GameContext.select_game("ts")
    TerrainSystem.clear()
    TerrainSystem.init_grid(50, 50)
    var editor := FakeEditor.new()
    editor._player_start_tool = FakeStartTool.new()
    editor.add_child(editor._player_start_tool)
    (Engine.get_main_loop() as SceneTree).root.add_child(editor)
    var painter := _make_painter(editor)
    var placer := _make_placer(editor)
    var save_load: Node = _SAVE_LOAD.new()
    save_load.editor = editor
    save_load._on_load_file_selected("res://games/ts/assets/test_map01.json")
    var before := _crystal_state(editor)
    TestHelper.assert_eq(before.size(), 290, "map has its 290 crystals")
    for key: String in before:
        if before[key] != ["TIBERIUM_RIPARIUS", "tiberium_green", 150, 150, "11.0"]:
            TestHelper.fail("legacy crystal %s changed: %s" % [key, before[key]])
            break

    var free_cells: Array[Vector2i] = []
    for key: String in TerrainSystem.get_all_cells():
        if not editor._painted_entities.has(key) and free_cells.size() < 3:
            free_cells.append(
                Vector2i(key.get_slice(",", 0).to_int(), key.get_slice(",", 1).to_int())
            )
    var keys: Array[String] = []
    for cell in free_cells:
        keys.append("%d,%d" % [cell.x, cell.y])
    painter.set_strength(40.0)
    painter._paint_resource_cell(free_cells[0], keys[0])
    painter._paint_resource_cell(free_cells[1], keys[1])
    painter._paint_resource_cell(free_cells[1], keys[1])
    placer._selected_entity_id = "TIBERIUM_BLUE_01"
    placer._place_entity_on_cell(free_cells[2])
    painter._erase_resource_cell(free_cells[2], keys[2])
    var legacy_key: String = before.keys()[0]
    painter._erase_resource_cell(Vector2i.ZERO, legacy_key)

    var painted := _crystal_state(editor)
    TestHelper.assert_eq(
        painted.get(keys[0]), ["TIBERIUM_RIPARIUS", "tiberium_green", 120, 300, "4.4"], "40% paint"
    )
    TestHelper.assert_eq(
        painted.get(keys[1]), ["TIBERIUM_RIPARIUS", "tiberium_green", 240, 300, "8.8"], "2x 40%"
    )
    TestHelper.assert_eq(
        painted.get(keys[2]), ["TIBERIUM_BLUE_01", "tiberium_blue", 240, 400, "6.6"], "overlay -40%"
    )
    TestHelper.assert_eq(
        painted.get(legacy_key),
        ["TIBERIUM_RIPARIUS", "tiberium_green", 90, 150, "6.6"],
        "legacy crystal -40%"
    )
    var path := "user://test_editor_resource_round_trip.json"
    save_load._on_save_file_selected(path)
    save_load._on_load_file_selected(path)
    var reloaded := _crystal_state(editor)
    TestHelper.assert_eq(reloaded.size(), 293, "reload keeps every crystal")
    for key: String in painted:
        if reloaded.get(key) != painted[key]:
            TestHelper.fail("%s: saved %s, loaded %s" % [key, painted[key], reloaded.get(key)])

    DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
    for tool: Node in [painter, placer, save_load, editor]:
        tool.free()
    TerrainSystem.clear()
    TerrainSystem.init_grid(50, 50)
    TestHelper.restore_game_context(GameContext, snap)


func _place(editor: Node3D, cell: Vector2i, id: String) -> Node3D:
    var node := (
        EntityFactory.spawn(
            id, {"world_pos": editor._cell_world_pos(cell), "detached": true, "parent": editor}
        )
        as Node3D
    )
    editor._painted_entities["%d,%d" % [cell.x, cell.y]] = {"node": node, "data": {"id": id}}
    return node


## Ids that end up in the map file, by cell.
func _saved_ids(editor: Node3D) -> Dictionary:
    var save_load: Node = _SAVE_LOAD.new()
    save_load.editor = editor
    editor._player_start_tool = FakeStartTool.new()
    var path := "user://test_erase_save.json"
    save_load._on_save_file_selected(path)
    var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
    DirAccess.remove_absolute(path)
    editor._player_start_tool.free()
    save_load.free()
    var ids: Dictionary = {}
    if parsed is Dictionary:
        for entry: Dictionary in parsed.get("entities", []):
            ids[entry.get("cell", "")] = entry.get("id", "")
    return ids


func test_erase_leaves_trees_buildings_and_units_alone() -> void:
    _setup()
    var types := {
        "TEST_ERASE_BUILDING": EntityData.EntityType.BUILDING,
        "TEST_ERASE_VEHICLE": EntityData.EntityType.VEHICLE,
        "TEST_ERASE_INFANTRY": EntityData.EntityType.INFANTRY,
    }
    for id: String in types:
        _register(id, "", 200, "", false, "")
        var data := EntityFactory._entity_cache[id] as EntityData
        data.entity_type = types[id]
        data.procedural_resource_visual = false
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    var expected := {
        "4,4": TREE_ID,
        "5,4": "TEST_ERASE_BUILDING",
        "4,5": "TEST_ERASE_VEHICLE",
        "6,6": "TEST_ERASE_INFANTRY",
    }
    var nodes: Array[Node3D] = []
    for key: String in expected:
        var cell := Vector2i(int(key.get_slice(",", 0)), int(key.get_slice(",", 1)))
        nodes.append(_place(editor, cell, expected[key]))
    _place(editor, Vector2i(5, 5), CRYSTAL_ID)
    TestHelper.assert_eq(_saved_ids(editor).size(), 5, "setup: everything is saved before")

    editor._active_tool = FakeEditor.Tool.ERASE
    painter.set_strength(100.0)
    painter.set_radius(2)
    _press(painter, true)
    _drag_over(painter, editor, Vector2i(5, 4))
    _press(painter, false)
    TestHelper.assert_eq(
        _saved_ids(editor), expected, "only the crystal under the brush leaves the saved map"
    )
    for node in nodes:
        TestHelper.assert_true(
            node != null and not node.is_queued_for_deletion() and node.get_parent() == editor,
            "erase keeps the entity on the map"
        )
    painter.free()
    editor.free()
    for id: String in types:
        EntityFactory._entity_cache.erase(id)
    _teardown()


func test_erase_stroke_removes_strength_once_per_cell() -> void:
    _setup()
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    for cell: Vector2i in [Vector2i(5, 5), Vector2i(6, 5)]:
        _place(editor, cell, CRYSTAL_ID)
    editor._active_tool = FakeEditor.Tool.ERASE
    painter.set_strength(30.0)
    _press(painter, true)
    for cell: Vector2i in [Vector2i(5, 5), Vector2i(6, 5), Vector2i(5, 5), Vector2i(6, 5)]:
        _drag_over(painter, editor, cell)
    _press(painter, false)
    for key: String in ["5,5", "6,5"]:
        TestHelper.assert_true(
            absf(_amount_ratio(editor, key) - 0.7) < 0.005, "one stroke takes 30%% off %s" % key
        )
    editor._hovered_cell = Vector2i(5, 5)
    _press(painter, true)
    _press(painter, false)
    TestHelper.assert_true(
        absf(_amount_ratio(editor, "5,5") - 0.4) < 0.005, "a new click takes off another 30%"
    )
    painter.free()
    editor.free()
    _teardown()


# The editor drops events over its UI, so a button released there is only seen as
# motion without the button.
func test_erase_ends_when_the_button_was_released_over_the_ui() -> void:
    _setup()
    var editor := FakeEditor.new()
    var painter := _make_painter(editor)
    for cell: Vector2i in [Vector2i(5, 5), Vector2i(6, 5), Vector2i(7, 5)]:
        _place(editor, cell, CRYSTAL_ID)
    editor._active_tool = FakeEditor.Tool.ERASE
    painter.set_strength(100.0)
    editor._hovered_cell = Vector2i(5, 5)
    _press(painter, true)
    _drag_over(painter, editor, Vector2i(6, 5))
    _drag_over(painter, editor, Vector2i(7, 5), false)
    TestHelper.assert_eq(
        editor._painted_entities.keys(), ["7,5"], "a cell crossed without the button is kept"
    )
    painter.free()
    editor.free()
    _teardown()


# Erase leaves trees alone, so a tree must be deletable by selection right after
# it was placed, not only after the map was loaded again.
func test_placed_tree_can_be_selected_and_deleted() -> void:
    _setup()
    var editor := FakeEditor.new()
    var placer := _make_placer(editor)
    placer._place_tree_on_cell(Vector2i(4, 7))
    var tree := editor._painted_entities["4,7"].get("node") as Node3D
    var select_comp := tree.get_node_or_null("EditorSelectComponent") as EditorSelectComponent
    TestHelper.assert_true(select_comp != null, "a placed tree can be selected")
    if select_comp:
        var selector: Node = preload("res://scripts/editor/EntitySelector.gd").new()
        selector.editor = editor
        selector.select_component(select_comp)
        selector.delete_selected()
        TestHelper.assert_true(
            not editor._painted_entities.has("4,7") and tree.is_queued_for_deletion(),
            "deleting it removes model and saved entry together"
        )
        selector.free()
    placer.free()
    editor.free()
    _teardown()
