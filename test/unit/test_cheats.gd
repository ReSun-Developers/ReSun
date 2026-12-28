extends Node

# Cheats seam tests — the shared, node-free debug cheat-flag state and the
# DebugMenu panel that writes it.

const DEBUG_MENU_SCENE: PackedScene = preload("res://scenes/ui/DebugMenu.tscn")


func test_flags_default_false_after_reset() -> void:
    Cheats.reset()
    TestHelper.assert_true(not Cheats.no_prereqs, "no_prereqs defaults false")
    TestHelper.assert_true(not Cheats.no_build_time, "no_build_time defaults false")
    TestHelper.assert_true(not Cheats.no_cost, "no_cost defaults false")
    TestHelper.assert_true(not Cheats.place_anywhere, "place_anywhere defaults false")


func test_reset_clears_set_flags() -> void:
    Cheats.no_prereqs = true
    Cheats.no_build_time = true
    Cheats.no_cost = true
    Cheats.place_anywhere = true
    Cheats.reset()
    TestHelper.assert_true(not Cheats.no_prereqs, "reset clears no_prereqs")
    TestHelper.assert_true(not Cheats.no_build_time, "reset clears no_build_time")
    TestHelper.assert_true(not Cheats.no_cost, "reset clears no_cost")
    TestHelper.assert_true(not Cheats.place_anywhere, "reset clears place_anywhere")


func test_flag_is_node_free() -> void:
    # No panel is needed to set or read the state: it lives on the class, so a
    # release build (no panel) reads false for every flag.
    Cheats.reset()
    Cheats.no_prereqs = true
    TestHelper.assert_true(Cheats.no_prereqs, "a flag set reads back with no panel present")
    Cheats.reset()
    TestHelper.assert_true(not Cheats.no_prereqs, "reset clears the flag with no panel present")


func _add_menu() -> DebugMenu:
    var menu := DEBUG_MENU_SCENE.instantiate() as DebugMenu
    (Engine.get_main_loop() as SceneTree).root.add_child(menu)
    return menu


func test_panel_writes_flags() -> void:
    var menu := _add_menu()
    menu.cb_no_cost.button_pressed = true
    TestHelper.assert_true(Cheats.no_cost, "toggling the no-cost checkbox writes Cheats.no_cost")
    menu.cb_no_cost.button_pressed = false
    TestHelper.assert_true(not Cheats.no_cost, "and clears it again")
    menu.free()


## Every match brings a new panel. It must not show a cheat as off that is on.
func test_new_panel_shows_each_flag_as_it_is() -> void:
    var boxes: Dictionary[String, String] = {
        "no_prereqs": "cb_no_prereqs",
        "no_build_time": "cb_no_build_time",
        "no_cost": "cb_no_cost",
        "place_anywhere": "cb_place_anywhere",
    }
    for flag: String in boxes:
        Cheats.reset()
        (Cheats as GDScript).set(flag, true)
        var menu := _add_menu()
        for other: String in boxes:
            var box := menu.get(boxes[other]) as CheckBox
            TestHelper.assert_eq(box.button_pressed, other == flag, "%s: box of %s" % [flag, other])
        TestHelper.assert_true((Cheats as GDScript).get(flag), "%s stays on" % flag)
        TestHelper.assert_true(not EntityPlacer.is_placing(), "and nothing is being placed")
        menu.free()
