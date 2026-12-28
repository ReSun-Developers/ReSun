extends Node

# What the user changes on a selected entity in the map editor is what the map holds
# after saving and loading (#623), and the minimap shows every entity (#685).

const MAP_EDITOR_SCENE: PackedScene = preload("res://scenes/editor/MapEditor.tscn")
const MAP := "user://test_entity_edit.json"
const SOLDIER := {"id": "GDI_LIGHT_INFANTRY", "cell": "20,20"}

var _ts: Node = null

var _editor: Node3D = null


func _setup(entities: Array) -> void:
    _editor = MAP_EDITOR_SCENE.instantiate()
    (Engine.get_main_loop() as SceneTree).root.add_child(_editor)
    var map := {
        "version": 4,
        "grid_cells": [20, 20],
        "map_size": [20, 20],
        "vertices": {},
        "cells": {},
        "entities": entities,
        "start_locations": [],
        "visible_bounds": [5, 5, 4, 4],
    }
    var file := FileAccess.open(MAP, FileAccess.WRITE)
    file.store_string(JSON.stringify(map))
    file.close()
    _editor._save_load._on_load_file_selected(MAP)
    for entity: Dictionary in entities:
        TestHelper.assert_true(
            _editor._painted_entities.has(entity["cell"]), "fixture: %s is there" % entity["id"]
        )


func _teardown() -> void:
    _editor.get_parent().remove_child(_editor)
    _editor.queue_free()
    _editor = null
    DirAccess.remove_absolute(MAP)
    _ts.clear()
    _ts.init_grid(50, 50)


func _node(cell: String) -> Node3D:
    return _editor._painted_entities[cell]["node"]


func _select(cell: String) -> void:
    _editor._entity_selector.select_component(_node(cell).get_node("EditorSelectComponent"))


## Saves and loads the map and returns the entry of the only entity at `cell`.
func _reload(cell: String = "20,20") -> Dictionary:
    _editor._save_load._on_save_file_selected(MAP)
    _editor._save_load._on_load_file_selected(MAP)
    _select(cell)
    var map: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MAP))
    for entry: Dictionary in map["entities"]:
        if entry["cell"] == cell:
            return entry
    TestHelper.fail("no entity at %s in the saved map" % cell)
    return {}


## The visible controls of a class in the properties panel.
func _controls(type: String) -> Array[Node]:
    var found: Array[Node] = []
    for row: Node in _editor._entity_properties._vbox.get_children():
        if not row.is_queued_for_deletion():
            found.append_array(row.find_children("*", type, true, false))
    return found


func _dropdown(prefix: String) -> OptionButton:
    for node: Node in _controls("OptionButton"):
        if String(node.name).begins_with(prefix):
            return node
    TestHelper.fail("the panel has no %s" % prefix)
    return OptionButton.new()


func _choose(prefix: String, index: int) -> void:
    var dropdown := _dropdown(prefix)
    dropdown.select(index)
    dropdown.item_selected.emit(index)


func _press(key: Key) -> void:
    var event := InputEventKey.new()
    event.keycode = key
    event.pressed = true
    _editor._input(event)


func _assert_yaw(cell: String, degrees: float, msg: String) -> void:
    var off := absf(angle_difference(_node(cell).rotation.y, deg_to_rad(degrees)))
    TestHelper.assert_true(off < 0.001, "%s: %s is %s off" % [msg, degrees, rad_to_deg(off)])


func test_facing_from_the_panel_survives_save_and_load() -> void:
    _setup([SOLDIER])
    _select("20,20")
    TestHelper.assert_eq(_dropdown("Rotation").text, "N", "fixture: it faces north")
    var facings := {
        "NE": 45.0, "E": 90.0, "SE": 135.0, "S": 180.0, "SW": 225.0, "W": 270.0, "NW": 315.0
    }
    var index := 0
    for facing: String in facings:
        index += 1
        _choose("Rotation", index)
        var saved := _reload()
        TestHelper.assert_eq(saved.get("rotation_y"), facings[facing], "%s is saved" % facing)
        _assert_yaw("20,20", facings[facing], "the loaded entity faces %s" % facing)
        TestHelper.assert_eq(_dropdown("Rotation").text, facing, "the panel shows it")
    _teardown()


func test_an_angle_without_a_name_is_not_shown_as_another() -> void:
    _setup(
        [
            SOLDIER.merged({"rotation_y": 30}),
            SOLDIER.merged({"cell": "22,20", "rotation_y": -90}, true)
        ]
    )
    _select("20,20")
    TestHelper.assert_eq(_dropdown("Rotation").text, "", "30 degrees have no name")
    _select("22,20")
    TestHelper.assert_eq(_dropdown("Rotation").text, "W", "-90 degrees are 270")
    TestHelper.assert_eq(_reload().get("rotation_y"), 30.0, "and looking at it changes nothing")
    _teardown()


func test_r_turns_the_selected_units_and_that_is_saved() -> void:
    var other := SOLDIER.merged({"cell": "22,20", "rotation_y": 315}, true)
    var rest := SOLDIER.merged({"cell": "18,20"}, true)
    var plant := {"id": "GDI_POWER_PLANT", "cell": "20,23"}
    _setup([SOLDIER, other, rest, plant])
    _select("20,20")
    for cell: String in ["22,20", "20,23"]:
        var comp := _node(cell).get_node("EditorSelectComponent") as EditorSelectComponent
        _editor._entity_selector._selected_components.append(comp)
    _press(KEY_R)
    TestHelper.assert_eq(_dropdown("Rotation").text, "NE", "the panel follows")
    _assert_yaw("20,20", 45.0, "turned at once")

    TestHelper.assert_eq(_reload().get("rotation_y"), 45.0, "the first unit")
    _assert_yaw("20,20", 45.0, "the first unit after loading")
    TestHelper.assert_eq(_reload("22,20").get("rotation_y"), 0.0, "315 and 45 are a full turn")
    TestHelper.assert_true(not _reload("18,20").has("rotation_y"), "an unselected unit stays")
    TestHelper.assert_true(not _reload("20,23").has("rotation_y"), "a structure does not turn")
    _teardown()


## Overlay is aligned to the grid. A box around units in a resource field has it in the selection.
func test_r_does_not_turn_overlay_or_structures() -> void:
    var bridge := {"id": "RAIL_BRIDGE_END", "cell": "22,20"}
    var crystal := {"id": "TIBERIUM_GREEN_08", "cell": "18,20"}
    var plant := {"id": "GDI_POWER_PLANT", "cell": "20,23", "rotation_y": 90}
    _setup([SOLDIER, bridge, crystal, plant])
    _select("20,20")
    for cell: String in ["22,20", "18,20", "20,23"]:
        var comp := _node(cell).get_node("EditorSelectComponent") as EditorSelectComponent
        _editor._entity_selector._selected_components.append(comp)
    _press(KEY_R)
    _editor._entity_selector.refresh_slope_tilt()
    _assert_yaw("20,20", 45.0, "the unit turns")
    for cell: String in ["22,20", "18,20", "20,23"]:
        _assert_yaw(cell, 0.0, "%s stays" % cell)
    TestHelper.assert_true(not _reload("18,20").has("rotation_y"), "no angle is saved for it")
    TestHelper.assert_eq(_controls("OptionButton").size(), 1, "the panel offers only the player")
    TestHelper.assert_eq(_reload("20,23").get("rotation_y"), 90.0, "what the map had stays")
    _teardown()


func test_a_turned_unit_keeps_its_facing_when_the_ground_changes() -> void:
    _setup([SOLDIER])
    _select("20,20")
    _choose("Rotation", 2)
    _editor._entity_selector.refresh_slope_tilt()
    _assert_yaw("20,20", 90.0, "it still faces east")
    _teardown()


## R and Backspace were taken from the text that somebody typed with the pointer over the map.
func test_typing_does_not_change_the_selection() -> void:
    _setup([SOLDIER])
    _select("20,20")
    var search: LineEdit = _editor._entity_placer._entity_browser._search_bar
    search.edit()
    TestHelper.assert_true(search.is_editing(), "fixture: somebody types into the search bar")
    _press(KEY_R)
    _press(KEY_BACKSPACE)
    TestHelper.assert_true(_editor._painted_entities.has("20,20"), "the entity is still there")
    _assert_yaw("20,20", 0.0, "and did not turn")

    var click := InputEventMouseButton.new()
    click.button_index = MOUSE_BUTTON_LEFT
    click.pressed = true
    _editor._input(click)
    _press(KEY_R)
    _assert_yaw("20,20", 45.0, "after a click on the map the keys work again")

    # Enter ends the typing, but the field keeps the focus.
    search.edit()
    search.unedit()
    TestHelper.assert_true(search.has_focus(), "fixture: it still has the focus")
    _press(KEY_R)
    _assert_yaw("20,20", 90.0, "and they work after Enter")
    _teardown()


func test_player_from_the_panel_survives_save_and_load() -> void:
    _setup([SOLDIER.merged({"player_id": 0})])
    _select("20,20")
    TestHelper.assert_eq(_dropdown("Player").text, "Player 0", "fixture: owner")
    _choose("Player", 5)
    var saved := _reload()
    TestHelper.assert_eq(saved.get("player_id"), 5.0, "the player is saved")
    TestHelper.assert_true(not saved.has("house_id"), "and no house is made up")
    TestHelper.assert_eq(_dropdown("Player").text, "Player 5", "the panel shows it")
    _teardown()


func test_player_and_house_agree_after_a_change() -> void:
    _setup([SOLDIER.merged({"player_id": 0, "house_id": "GDI"})])
    TestHelper.assert_eq(Houses.index_for("Nod"), 1, "fixture: Nod is the house of player 1")
    TestHelper.assert_eq(Houses.id_for(7), "", "fixture: player 7 has no house")
    _select("20,20")
    _choose("Player", 1)
    var saved := _reload()
    TestHelper.assert_eq(saved.get("player_id"), 1.0, "the player is saved")
    TestHelper.assert_eq(saved.get("house_id"), "Nod", "with its house")
    TestHelper.assert_eq(MapLoader.resolve_house_id(saved), "Nod", "so the game sees one owner")
    _choose("Player", 7)
    saved = _reload()
    TestHelper.assert_eq(saved.get("player_id"), 7.0, "a player without a house")
    TestHelper.assert_eq(MapLoader.resolve_house_id(saved), "", "does not keep the old one")
    _teardown()


func test_panel_shows_the_owner_that_the_map_gives() -> void:
    _setup(
        [
            SOLDIER.merged({"house_id": "Nod"}),
            SOLDIER.merged({"cell": "22,20"}, true),
            SOLDIER.merged({"cell": "18,20", "player_id": 3, "house_id": "GDI"}, true),
        ]
    )
    _select("20,20")
    TestHelper.assert_eq(_dropdown("Player").text, "Player 1", "the player of its house")
    _select("22,20")
    TestHelper.assert_eq(_dropdown("Player").text, "", "nobody owns it")
    _select("18,20")
    TestHelper.assert_eq(_dropdown("Player").text, "Player 3", "a player of its own")
    var saved := _reload("18,20")
    TestHelper.assert_eq(saved.get("player_id"), 3.0, "looking at it changes no player")
    TestHelper.assert_eq(saved.get("house_id"), "GDI", "and no house")
    _teardown()


func test_health_from_the_panel_survives_save_and_load() -> void:
    _setup([SOLDIER])
    _select("20,20")
    var full: int = (_node("20,20").get_node("HealthComponent") as HealthComponent).max_health
    TestHelper.assert_true(full > 10, "fixture: it has more than 10 health")
    (_controls("SpinBox")[0] as SpinBox).value = 10
    TestHelper.assert_eq(_reload().get("current_health"), 10.0, "the health is saved")
    var health := _node("20,20").get_node("HealthComponent") as HealthComponent
    TestHelper.assert_eq(health.current_health, 10, "the loaded entity has it")
    TestHelper.assert_eq(health.max_health, full, "of its full health")
    TestHelper.assert_eq((_controls("SpinBox")[0] as SpinBox).value, 10.0, "the panel shows it")
    # A map entry with 0 would load with full health.
    (_controls("SpinBox")[0] as SpinBox).value = 0
    TestHelper.assert_eq(_reload().get("current_health"), 1.0, "nobody is placed dead")
    _teardown()


## The save dialog opens without taking the focus from the field, so a typed number has to
## count at once. The engine passes it on at the end of the frame, after this test: only the
## switch for it can be checked here.
func test_typed_health_counts_without_enter() -> void:
    _setup([SOLDIER])
    _select("20,20")
    var spin := _controls("SpinBox")[0] as SpinBox
    TestHelper.assert_true(spin.update_on_text_changed, "the health follows the typing")
    _teardown()


## The map has no place for the values of a type, so the panel must not let anybody edit them.
func test_only_what_is_saved_can_be_edited() -> void:
    _setup([{"id": "GDI_BARRACKS", "cell": "20,20", "player_id": 0}])
    _select("20,20")
    var data := EntityFactory.get_entity_data("GDI_BARRACKS")
    TestHelper.assert_true(data.power != 0 and data.cost > 0, "fixture: it has power and a cost")
    TestHelper.assert_eq(_controls("SpinBox").size(), 1, "one number: the health")
    TestHelper.assert_eq(_controls("OptionButton").size(), 1, "one list: the player")
    TestHelper.assert_eq(_controls("CheckBox").size(), 0, "no switch")
    var texts: Array = _controls("Label").map(
        func(node: Node) -> String: return (node as Label).text
    )
    for value: int in [data.strength, data.power, data.cost, data.tech_level]:
        TestHelper.assert_true(texts.has(str(value)), "%d is shown" % value)
    _teardown()


func test_minimap_shows_entities_in_the_color_of_their_owner() -> void:
    var colors: Array[Color] = []
    for player in 2:
        colors.append(PlayerManager.get_player_data(player).color)
    PlayerManager.get_player_data(0).color = Color.RED
    PlayerManager.get_player_data(1).color = Color.BLUE
    var entities := [
        SOLDIER.merged({"player_id": 0}),
        SOLDIER.merged({"cell": "22,20", "player_id": 1}, true),
        SOLDIER.merged({"cell": "18,20", "house_id": "Nod"}, true),
    ]
    TestHelper.assert_eq(Houses.index_for("Nod"), 1, "fixture: Nod is the house of player 1")
    _setup(entities)
    var minimap: Node = _editor.get_node("EditorUI/Minimap")

    minimap._update_entity_dots()
    TestHelper.assert_eq(
        _dots(minimap), {"18,20": Color.BLUE, "20,20": Color.RED, "22,20": Color.BLUE}, "dots"
    )

    _select("22,20")
    _choose("Player", 0)
    minimap._update_entity_dots()
    TestHelper.assert_eq(_dots(minimap)["22,20"], Color.RED, "a new owner shows at once")

    _editor._apply_new_map(20, 20, 0, 2)
    minimap._update_entity_dots()
    TestHelper.assert_eq(_dots(minimap), {}, "an empty map has no dots")
    for player in 2:
        PlayerManager.get_player_data(player).color = colors[player]
    _teardown()


## Cell -> color of each dot, six vertices per dot.
func _dots(minimap: Node) -> Dictionary:
    var mesh: Mesh = minimap._entity_dots_mesh.mesh
    var dots := {}
    if mesh.get_surface_count() == 0:
        return dots
    var arrays := mesh.surface_get_arrays(0)
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
    TestHelper.assert_eq(vertices.size() % 6, 0, "whole dots")
    TestHelper.assert_eq(colors.size(), vertices.size(), "each vertex has a color")
    for first in range(0, vertices.size(), 6):
        var center := Vector3.ZERO
        for i in 6:
            center += vertices[first + i] / 6.0
            TestHelper.assert_eq(colors[first + i], colors[first], "one color per dot")
        var cell := CellUtil.world_to_cell(center)
        dots["%d,%d" % [cell.x, cell.y]] = colors[first]
    return dots
