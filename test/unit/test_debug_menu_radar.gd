extends Node

# DebugMenu radar override tests — the Force radar online cheat drives
# RadarSystem.force_online, and a new menu shows what is on.

const DEBUG_MENU_SCENE: PackedScene = preload("res://scenes/ui/DebugMenu.tscn")


func _make_menu() -> DebugMenu:
    var tree: SceneTree = Engine.get_main_loop() as SceneTree
    var menu := DEBUG_MENU_SCENE.instantiate() as DebugMenu
    tree.root.add_child(menu)
    return menu


func test_force_radar_toggle_sets_system_and_new_menu_shows_it() -> void:
    RadarSystem.force_online = false
    var menu := _make_menu()
    TestHelper.assert_true(not menu.cb_force_radar.button_pressed, "fixture: it is off")
    menu.cb_force_radar.button_pressed = true
    TestHelper.assert_true(RadarSystem.force_online, "checkbox enables the radar override")
    menu.free()
    menu = _make_menu()
    TestHelper.assert_true(menu.cb_force_radar.button_pressed, "the next menu shows it as on")
    menu.cb_force_radar.button_pressed = false
    TestHelper.assert_true(not RadarSystem.force_online, "checkbox ends the radar override")
    menu.free()


## The menu used to reset itself for every node whose name starts with "Map". That was the
## MapConfig of a map with players, so its cheats went off and those of other maps did not.
func test_map_nodes_change_no_toggle() -> void:
    var menu := _make_menu()
    menu.cb_no_cost.button_pressed = true
    var map := Node.new()
    map.name = "MapConfig"
    (Engine.get_main_loop() as SceneTree).root.add_child(map)
    TestHelper.assert_true(menu.cb_no_cost.button_pressed, "the box stays checked")
    TestHelper.assert_true(Cheats.no_cost, "and the cheat stays on")
    menu.free()
    map.free()
