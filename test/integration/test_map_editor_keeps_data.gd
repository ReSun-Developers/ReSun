extends Node

# What the map editor saves of a loaded map (#680): data it does not know stays,
# data it owns comes from the editor, and nothing gets into another map.

const MAP_EDITOR_SCENE: PackedScene = preload("res://scenes/editor/MapEditor.tscn")
const LOADED := "user://test_keeps_data_loaded.json"
const OTHER := "user://test_keeps_data_other.json"
const SAVED := "user://test_keeps_data_saved.json"
const CELL := Vector2i(20, 20)
const RULES := {
    "GDI_SANDBAGS": {"buildable": true, "cost": 25, "speed": 0.1, "owner": ["GDI", "Nod"]},
    "nested": {"list": [1, 2.5, [-3, null, "x"]], "empty": {}, "none": []},
    "ticks": 9007199254740991,
}

var _ts: Node = null

var _editor: Node3D = null


func _setup() -> void:
    _editor = MAP_EDITOR_SCENE.instantiate()
    (Engine.get_main_loop() as SceneTree).root.add_child(_editor)


func _teardown() -> void:
    _editor.get_parent().remove_child(_editor)
    _editor.queue_free()
    _editor = null
    for path: String in [LOADED, OTHER, SAVED]:
        if FileAccess.file_exists(path):
            DirAccess.remove_absolute(path)
    _ts.clear()
    _ts.init_grid(50, 50)


func _map(extra: Dictionary = {}) -> Dictionary:
    var map := {
        "version": 4,
        "grid_cells": [20, 20],
        "map_size": [20, 20],
        "vertices": {},
        "cells": {"20,20": {"height": 9, "type": "clear"}},
        "entities": [],
        "start_locations": [],
        "visible_bounds": [5, 5, 4, 4],
    }
    map.merge(extra, true)
    return map


func _load(map: Dictionary, path: String = LOADED) -> void:
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(JSON.stringify(map))
    file.close()
    _editor._save_load._on_load_file_selected(path)


func _save() -> Dictionary:
    _editor._save_load._on_save_file_selected(SAVED)
    return JSON.parse_string(FileAccess.get_file_as_string(SAVED))


## The value as a map file gives it back: read from its own JSON text.
func _as_json(value: Variant) -> Variant:
    return JSON.parse_string(JSON.stringify(value))


func test_an_unknown_key_is_saved_unchanged() -> void:
    _setup()
    _load(_map({"rules": RULES, "author_note": "keep me", "revision": 7}))
    var saved := _save()
    TestHelper.assert_eq(saved.get("rules"), _as_json(RULES), "nested object")
    TestHelper.assert_eq(saved.get("author_note"), "keep me", "text")
    TestHelper.assert_eq(saved.get("revision"), 7.0, "number")
    _teardown()


func test_whole_numbers_stay_whole_in_the_file() -> void:
    _setup()
    _load(
        _map(
            {
                "rules": RULES,
                "entities": [{"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "mission_id": 12}]
            }
        )
    )
    _save()
    var text := FileAccess.get_file_as_string(SAVED)
    for expected: String in [
        '"cost": 25,', '"speed": 0.1', "2.5", '"ticks": 9007199254740991', '"mission_id": 12\n'
    ]:
        TestHelper.assert_true(text.contains(expected), "the file contains %s" % expected)
    TestHelper.assert_true(not text.contains("25.0"), "25 is not written as 25.0")
    _teardown()


func test_saving_again_changes_nothing() -> void:
    _setup()
    _load(
        _map(
            {
                "rules": RULES,
                "entities": [{"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "note": [1, 0.5]}]
            }
        )
    )
    _save()
    var first := FileAccess.get_file_as_string(SAVED)
    _save()
    TestHelper.assert_eq(FileAccess.get_file_as_string(SAVED), first, "saved twice")
    _editor._save_load._on_load_file_selected(SAVED)
    _save()
    TestHelper.assert_eq(FileAccess.get_file_as_string(SAVED), first, "loaded and saved again")
    TestHelper.assert_true(first.contains("GDI_SANDBAGS"), "the file has the unknown key")
    _teardown()


func test_players_scripting_and_theater_survive() -> void:
    _setup()
    var kept := {
        "players": [{"player_id": 0, "starting_credits": 5000}],
        "triggers": [{"id": "t1", "events": [{"type": 13, "param": 30}]}],
        "waypoints": {"A": "20,20"},
        "variables": {"globals": ["FlagA"], "locals": []},
        "theater_id": "temperate",
    }
    _load(_map(kept))
    var saved := _save()
    for key: String in kept:
        TestHelper.assert_eq(saved.get(key), _as_json(kept[key]), key)
    for key: String in MapLoader.SCRIPTING_KEYS:
        TestHelper.assert_true(kept.has(key), "%s is covered here" % key)
    _teardown()


func test_broken_scripting_is_saved_unchanged() -> void:
    _setup()
    var values: Array = ["text", 3, 2.5, null, true, [[1], {}], {"a": [null]}]
    var trigger := {"id": 3, "tags": values, "events": {"id": "x"}, "actions": null}
    for broken: Variant in values:
        var kept := {"triggers": broken, "waypoints": broken, "variables": broken}
        _load(_map(kept))
        var saved := _save()
        for key: String in kept:
            TestHelper.assert_true(saved.has(key), "%s = %s is there" % [key, broken])
            TestHelper.assert_eq(saved.get(key), _as_json(broken), key)
    var entries := {
        "triggers": values + [trigger],
        "waypoints": {"A": 5, "B": "nowhere", "C": "1,2", "": null},
        "variables": {"globals": values, "locals": 3, "others": values},
    }
    _load(_map(entries))
    var saved := _save()
    for key: String in entries:
        TestHelper.assert_eq(saved.get(key), _as_json(entries[key]), "entries of " + key)
    _teardown()


func test_nothing_gets_into_the_next_map() -> void:
    _setup()
    var kept := {"rules": RULES, "players": [{"player_id": 0}], "triggers": [{"id": "t1"}]}
    _load(_map(kept))
    var first := _save()
    _load(_map({"author_note": "B"}), OTHER)
    var second := _save()
    for key: String in kept:
        TestHelper.assert_true(first.has(key), "%s is in map A" % key)
        TestHelper.assert_true(not second.has(key), "%s is not in map B" % key)
    TestHelper.assert_eq(second.get("author_note"), "B", "map B keeps its own key")
    _teardown()


func test_nothing_gets_into_a_new_map() -> void:
    _setup()
    var kept := {"rules": RULES, "players": [{"player_id": 0}], "triggers": [{"id": "t1"}]}
    _load(_map(kept.merged({"entities": [{"id": "GDI_LIGHT_INFANTRY", "cell": "20,20"}]})))
    var first := _save()
    TestHelper.assert_eq((first["entities"] as Array).size(), 1, "the loaded map has an entity")
    _editor._apply_new_map(20, 20, 0, 2)
    var second := _save()
    for key: String in kept:
        TestHelper.assert_true(first.has(key), "%s is in the loaded map" % key)
        TestHelper.assert_true(not second.has(key), "%s is not in the new map" % key)
    TestHelper.assert_eq(second["entities"], [], "no entity of the old map")
    _teardown()


## Half of the open map would be worse than none: its terrain cannot be taken away with it.
func test_a_refused_file_leaves_the_open_map_alone() -> void:
    _setup()
    var entities := [
        {"id": "TANK_OF_A_MOD", "cell": "20,20"}, {"id": "GDI_LIGHT_INFANTRY", "cell": "21,20"}
    ]
    var start := {"player_id": 1, "cell": "15,15"}
    _load(
        _map(
            {
                "rules": RULES,
                "entities": entities,
                "start_locations": [start],
                "vertices": {"20,20": 1},
            }
        )
    )
    var before := _save()
    TestHelper.assert_eq((before["entities"] as Array).size(), 2, "the entities are on the map")
    TestHelper.assert_eq((before["start_locations"] as Array).size(), 1, "and the start")
    var closed := [0]
    _editor._save_load.map_closing.connect(func() -> void: closed[0] += 1)
    _editor._save_load._on_load_file_selected("user://no_such_map.json")
    TestHelper.assert_eq(_save(), before, "after a missing file")
    _load(_map({"other": 1, "entities": [entities[0]], "grid_cells": [513, 20]}), OTHER)
    TestHelper.assert_eq(_save(), before, "after a map that is too large")
    TestHelper.assert_eq(closed[0], 0, "the map was never closed")
    _load(_map({"other": 1}), OTHER)
    TestHelper.assert_true(_save().has("other"), "a good map replaces it")
    TestHelper.assert_eq(closed[0], 1, "and closes it")
    _teardown()


func test_an_entity_that_cannot_be_read_is_saved_unchanged() -> void:
    _setup()
    var broken := {"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "player_id": "GDI"}
    _load(_map({"entities": [broken], "start_locations": [3, {"player_id": 1, "cell": [2]}]}))
    TestHelper.assert_eq(_editor._painted_entities.size(), 0, "it is not on the map")
    var saved := _save()
    TestHelper.assert_eq(saved["entities"], [broken], "it is still in the file")
    TestHelper.assert_eq(saved["start_locations"], [], "the wrong starts are not")
    _teardown()


func test_unused_keys_of_an_old_map_are_not_saved() -> void:
    _setup()
    _load(_map({"rules": RULES}))
    var saved := _save()
    for key: String in ["cells", "map_size"]:
        TestHelper.assert_true(not saved.has(key), "%s is gone" % key)
    TestHelper.assert_eq(_ts.get_cell(CELL)["height"], 0, "they changed nothing")
    TestHelper.assert_true(saved.has("rules"), "the rest of the map is there")
    _teardown()


func test_map_settings_keep_the_unknown_keys() -> void:
    _setup()
    _load(_map({"rules": RULES}))
    _editor._apply_map_settings(24, 20)
    var saved := _save()
    TestHelper.assert_eq(saved["grid_cells"], [24.0, 20.0], "the map has its new size")
    TestHelper.assert_eq(saved.get("rules"), _as_json(RULES), "it is still the same map")
    _teardown()


func test_keys_of_the_editor_come_from_the_editor() -> void:
    _setup()
    _load(
        _map(
            {
                "version": 3,
                "map_size": [99, 99],
                "vertices": {"0,0": 1},
                "start_locations": [{"player_id": 1, "cell": "20,20"}],
                "entities": [{"id": "GDI_LIGHT_INFANTRY", "cell": "20,20"}],
            }
        )
    )
    BoundsSystem.left_inset = 7
    _editor._player_start_tool.clear()
    _editor._painted_entities.clear()
    _ts.set_vertex(0, 0, 0)
    var saved := _save()
    TestHelper.assert_eq(saved["version"], 5.0, "version")
    TestHelper.assert_eq(saved["grid_cells"], [20.0, 20.0], "size")
    TestHelper.assert_eq(saved["vertices"], {}, "vertices")
    TestHelper.assert_eq(saved["visible_bounds"], [7.0, 5.0, 4.0, 4.0], "visible bounds")
    TestHelper.assert_eq(saved["start_locations"], [], "start locations")
    TestHelper.assert_eq(saved["entities"], [], "entities")
    _teardown()


func test_what_was_removed_in_the_editor_does_not_come_back() -> void:
    _setup()
    TestHelper.assert_true(CellUtil.is_in_diamond(CELL, Vector2i(20, 20)), "the cell is on the map")
    var overlays := {
        "cell_pins": {"20,20": "SOME_CLIFF"},
        "pin_corners": {"20,20": [0, 0, 1, 1]},
        "cell_tags": {"20,20": "02A74D10"},
        "land_types": {"20,20": "rough"},
        "land_layers": {"20,20": 2},
    }
    _load(_map(overlays))
    var before := _save()
    for key: String in overlays:
        TestHelper.assert_eq((before.get(key, {}) as Dictionary).size(), 1, "%s was loaded" % key)
    _ts.unpin_cell(CELL)
    _ts.clear_cell_tag(CELL)
    _ts.set_land_type(CELL, "clear")
    var after := _save()
    for key: String in overlays:
        TestHelper.assert_true(not after.has(key), "%s is gone" % key)
    _teardown()


func test_unknown_fields_of_an_entity_survive_an_edit() -> void:
    _setup()
    var note := {"group": 3, "path": ["20,20", "21,20"]}
    var entry := {
        "id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "player_id": 1, "ai_note": note, "sleep": true
    }
    _load(_map({"entities": [entry]}))
    TestHelper.assert_true(_editor._painted_entities.has("20,20"), "the entity is on the map")
    _editor._painted_entities["20,20"]["data"]["current_health"] = 40
    var entities: Array = _save()["entities"]
    TestHelper.assert_eq(entities.size(), 1, "one entity")
    var expected := entry.merged({"current_health": 40})
    TestHelper.assert_eq(entities[0], _as_json(expected), "the edit and every other field")
    _teardown()


## The cell of every entity node the editor shows.
func _shown_cells() -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    for child: Node in _editor.get_children():
        if child.has_node("StatsComponent") and not child.is_queued_for_deletion():
            cells.append(CellUtil.world_to_cell((child as Node3D).global_position))
    return cells


func test_an_entity_the_game_does_not_know_is_saved_unchanged() -> void:
    _setup()
    var known := {"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "player_id": 0}
    var unknown := {"id": "TANK_OF_A_MOD", "cell": "21,20", "house_id": "GDI", "group": 3}
    TestHelper.assert_true(EntityFactory.get_entity_data(unknown["id"]) == null, "id is unknown")
    _load(_map({"entities": [known, unknown]}))
    TestHelper.assert_eq(_shown_cells(), [CELL], "only the known entity is shown")
    TestHelper.assert_eq(_save()["entities"], _as_json([known, unknown]), "both are saved")
    _load(_map({"entities": [known]}), OTHER)
    TestHelper.assert_eq(_save()["entities"], _as_json([known]), "the next map does not get it")
    _teardown()


func test_entities_that_share_a_cell_survive() -> void:
    _setup()
    var entities := [
        {"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "player_id": 0},
        {"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "player_id": 1, "ai_note": 2.5},
        {"id": "GDI_LIGHT_INFANTRY", "player_id": 0},
    ]
    _load(_map({"entities": entities}))
    TestHelper.assert_eq(_shown_cells().size(), 3, "all are shown")
    TestHelper.assert_eq(_save()["entities"], _as_json(entities), "all are saved")
    _editor._apply_new_map(20, 20, 0, 2)
    TestHelper.assert_eq(_shown_cells(), [] as Array[Vector2i], "a new map shows none of them")
    TestHelper.assert_eq(_save()["entities"], [], "a new map has none of them")
    _teardown()


func test_loading_a_map_ends_the_selection() -> void:
    _setup()
    _load(_map({"entities": [{"id": "GDI_LIGHT_INFANTRY", "cell": "20,20"}]}))
    var node: Node = _editor._painted_entities["20,20"]["node"]
    _editor._entity_selector.select_component(node.get_node("EditorSelectComponent"))
    TestHelper.assert_true(_editor._entity_properties.visible, "the entity is selected")
    _load(_map(), OTHER)
    TestHelper.assert_true(not _editor._entity_properties.visible, "its panel is closed")
    TestHelper.assert_eq(_editor._entity_selector._selected_components.size(), 0, "none selected")
    _teardown()


func _select_in_browser(id: String) -> CheckBox:
    var browser: Node = _editor.find_child("EntityBrowser", true, false)
    browser._on_search_changed(id)
    TestHelper.assert_eq(browser._entity_list.item_count, 1, "fixture: only %s is listed" % id)
    browser._entity_list.select(0)
    browser._on_entity_selected(0)
    return browser._buildable_check


## The switch for what can be built on a map (#642).
func test_buildable_switch_is_saved_with_the_map() -> void:
    _setup()
    _load(_map({"rules": {"entities": {"GDI_SANDBAGS": {"cost": 5}}, "global": {"x": 1}}}))
    var check: CheckBox = _editor.find_child("EntityBrowser", true, false)._buildable_check
    TestHelper.assert_true(check.disabled, "nothing to switch before a type is selected")
    _select_in_browser("GDI_SANDBAGS")
    TestHelper.assert_eq([check.disabled, check.button_pressed], [false, false], "off in the game")
    check.button_pressed = true
    _select_in_browser("GDI_POWER_PLANT")
    TestHelper.assert_true(check.button_pressed, "on in the game")
    check.button_pressed = false

    var expected := {
        "entities":
        {
            "GDI_SANDBAGS": {"cost": 5.0, "buildable": true},
            "GDI_POWER_PLANT": {"buildable": false},
        },
        "global": {"x": 1.0},
    }
    TestHelper.assert_eq(_save().get("rules"), expected, "saved beside what was there")
    var game: EntityData = EntityFactory.get_entity_data("GDI_SANDBAGS")
    TestHelper.assert_true(not game.buildable, "the entity of the game is not touched")

    _load(_map(), OTHER)
    TestHelper.assert_true(check.button_pressed, "the plant is on again in another map")
    TestHelper.assert_true(not _save().has("rules"), "which has no changes")

    _load(_map({"rules": expected}))
    TestHelper.assert_true(not check.button_pressed, "off when the first is loaded again")
    check.button_pressed = true
    _select_in_browser("GDI_SANDBAGS")
    TestHelper.assert_true(check.button_pressed, "and the sandbags are on")
    check.button_pressed = false
    expected["entities"] = {"GDI_SANDBAGS": {"cost": 5.0}}
    TestHelper.assert_eq(_save().get("rules"), expected, "switched back, nothing is left of it")
    _teardown()


func test_buildable_switch_on_a_new_map() -> void:
    _setup()
    _load(_map({"rules": "broken"}))
    var check := _select_in_browser("GDI_SANDBAGS")
    TestHelper.assert_true(not check.button_pressed, "rules of a wrong type change nothing")
    _editor._apply_new_map(20, 20, 0, 2)
    check.button_pressed = true
    var expected := {"entities": {"GDI_SANDBAGS": {"buildable": true}}}
    TestHelper.assert_eq(_save().get("rules"), expected, "saved with the new map")
    check.button_pressed = false
    TestHelper.assert_true(not _save().has("rules"), "and gone again")
    _teardown()
