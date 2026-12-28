extends Node

# What a map file holds of the terrain, and what the game does with a file that asks for
# too much or for nonsense (#694).

const PATH := "user://test_map_file.json"
const SIZE := Vector2i(24, 20)

var _ts: Node = null


class MessageLog:
    extends Logger

    var texts: Array[String] = []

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
        texts.append(rationale if rationale != "" else code)


func _notification(what: int) -> void:
    if what == NOTIFICATION_PREDELETE:
        TerrainSystem.clear()
        TerrainSystem.init_grid(50, 50)
        if FileAccess.file_exists(PATH):
            DirAccess.remove_absolute(PATH)


## A map with everything the editor can do to the ground.
func _build_terrain() -> void:
    _ts.clear()
    _ts.init_grid(SIZE.x, SIZE.y)
    for cell: Vector2i in [Vector2i(20, 8), Vector2i(20, 8), Vector2i(12, 20), Vector2i(26, 20)]:
        _ts.raise_cell(cell)
    _ts.set_vertex(30, 25, 10)
    for stamp: Array in [
        ["cliff01_n", Vector2i(20, 24)],
        ["cliff01_n", Vector2i(21, 24)],
        ["ramp01_n", Vector2i(16, 28)],
        ["wcliff01_n", Vector2i(25, 14)],
    ]:
        TestHelper.assert_true(_ts.stamp_terrain_object_by_id(stamp[0], stamp[1]), stamp[0])
    _ts.unpin_cell(Vector2i(16, 28))
    for x in range(14, 18):
        for z in range(14, 18):
            _ts.set_land_type(Vector2i(x, z), "water" if x < 16 else "ice")
    var patch: Array[Vector2i] = []
    for z in range(16, 24):
        patch.append(Vector2i(22, z))
        patch.append(Vector2i(23, z))
    _ts.paint_land_type(patch, "sand")
    _ts.paint_land_type([Vector2i(22, 18), Vector2i(22, 19)] as Array[Vector2i], "rough")
    _ts.paint_land_type([Vector2i(23, 20)] as Array[Vector2i], "clear")
    _ts.set_cell_tag(Vector2i(20, 20), "02A74D10")
    _ts.set_cell_tag(Vector2i(20, 21), "02A74D10")


## Everything the game can ask about the ground, by cell.
func _terrain() -> Dictionary:
    var terrain := {}
    var extent: int = _ts.grid_cells.x + _ts.grid_cells.y
    for x in extent:
        for z in extent:
            var cell := Vector2i(x, z)
            if not CellUtil.is_in_diamond(cell, _ts.grid_cells):
                continue
            var data: Dictionary = _ts.get_cell(cell)
            if data.is_empty():
                data = _ts._compute_cell_from_vertices(cell)
            terrain[cell] = {
                "cell": data,
                "corners": _ts.get_cell_corner_heights(cell),
                "land": _ts.get_land_type(cell),
                "painted": _ts.get_painted_land_type(cell),
                "layer": _ts.get_land_layer(cell),
                "pin": _ts.get_pin(cell),
                "surface": _ts._surface_corners(cell),
                "tag": _ts.get_cell_tag(cell),
                "cliff_east": _ts.has_cliff_towards(cell, Vector2i.RIGHT),
                "cliff_south": _ts.has_cliff_towards(cell, Vector2i.DOWN),
            }
    return terrain


func _assert_same_terrain(got: Dictionary, expected: Dictionary, msg: String) -> void:
    TestHelper.assert_eq(got.size(), expected.size(), msg + ": number of cells")
    var different: Array = expected.keys().filter(
        func(cell: Vector2i) -> bool: return got.get(cell) != expected[cell]
    )
    TestHelper.assert_eq(different, [], msg + ": cells that differ")


## Fails when the map would prove nothing, because it lacks one kind of ground.
func _assert_covers_everything(terrain: Dictionary) -> void:
    var cells := terrain.values()
    for expected: Array in [
        ["a slope", func(c: Dictionary) -> bool: return c["cell"]["type"] == "slope"],
        ["a cliff", func(c: Dictionary) -> bool: return c["cliff_east"] or c["cliff_south"]],
        ["a ramp", func(c: Dictionary) -> bool: return c["pin"] == "ramp01_n"],
        ["water", func(c: Dictionary) -> bool: return c["painted"] == "water"],
        ["ice", func(c: Dictionary) -> bool: return c["painted"] == "ice"],
        ["LAT", func(c: Dictionary) -> bool: return c["painted"] == "rough" and c["layer"] > 0],
        ["a tag", func(c: Dictionary) -> bool: return c["tag"] == "02A74D10"],
        ["the top height", func(c: Dictionary) -> bool: return c["cell"]["max_height"] == 10],
    ]:
        TestHelper.assert_true(cells.any(expected[1]), "the map has %s" % expected[0])


func _write(map: Dictionary) -> void:
    var file := FileAccess.open(PATH, FileAccess.WRITE)
    file.store_string(JSON.stringify(map))
    file.close()


func _read() -> Dictionary:
    return JSON.parse_string(FileAccess.get_file_as_string(PATH))


func _messages_of(action: Callable) -> Array[String]:
    var messages := MessageLog.new()
    OS.add_logger(messages)
    action.call()
    OS.remove_logger(messages)
    return messages.texts


## The messages of one import, which must return `loads`.
func _import(map: Dictionary, loads: bool) -> Array[String]:
    _write(map)
    var results := []
    var messages := _messages_of(func() -> void: results.append(_ts.import_from_json(PATH)))
    TestHelper.assert_eq(results, [loads], "%s is loaded" % str(map).left(60))
    return messages


func test_a_saved_map_has_no_cells_and_loads_the_same() -> void:
    _build_terrain()
    var before := _terrain()
    _assert_covers_everything(before)
    _ts.export_to_json(PATH)
    TestHelper.assert_true(not _read().has("cells"), "the file has no cells")
    _ts.clear()
    _ts.import_from_json(PATH)
    _assert_same_terrain(_terrain(), before, "saved and loaded")


func test_a_map_made_smaller_saves_only_its_own_cells() -> void:
    _ts.clear()
    _ts.init_grid(SIZE.x, SIZE.y)
    var inside := Vector2i(12, 12)
    var outside := Vector2i(15, 16)
    var both: Array[Vector2i] = [inside, outside]
    TestHelper.assert_eq(_ts.paint_land_type(both, "sand"), both, "both are on the map")
    _ts.init_grid(10, 10)
    _ts.export_to_json(PATH)
    var messages := _import(_read(), true)
    TestHelper.assert_eq(messages, [] as Array[String], "nothing to complain about")
    TestHelper.assert_eq(_ts.get_land_cells(), [inside] as Array[Vector2i], "one cell is left")


func test_the_cells_of_an_old_map_are_ignored() -> void:
    _build_terrain()
    var before := _terrain()
    _ts.export_to_json(PATH)
    var map := _read()
    var wrong := {"height": 9, "max_height": 77, "type": "nonsense", "object_id": "nope"}
    var cells := {}
    for cell: Vector2i in before:
        cells[CellUtil.cell_key_str(cell)] = wrong
    for block: Variant in [cells, "no cells at all"]:
        map["cells"] = block
        _ts.clear()
        TestHelper.assert_eq(_import(map, true), [] as Array[String], "no message")
        _assert_same_terrain(_terrain(), before, "with wrong cells")


func test_the_longest_side_is_512() -> void:
    for size: Array in [[512.0, 512.0], [512.0, 1.0], [1.0, 512.0], [1.0, 1.0], [20.0, 57.0]]:
        TestHelper.assert_eq(
            _ts.read_grid_cells({"grid_cells": size}), Vector2i(size[0], size[1]), str(size)
        )
    TestHelper.assert_eq(_ts.read_grid_cells({"grid_cells": 64.0}), Vector2i(64, 64), "one number")
    for size: Array in [[513.0, 512.0], [512.0, 513.0], [2000.0, 2000.0]]:
        TestHelper.assert_eq(_ts.read_grid_cells({"grid_cells": size}), Vector2i.ZERO, str(size))


func test_the_limit_holds_for_a_file() -> void:
    TestHelper.assert_eq(_import({"grid_cells": [512, 1]}, true), [] as Array[String], "512")
    TestHelper.assert_eq(_ts.grid_cells, Vector2i(512, 1), "512 is loaded")
    TestHelper.assert_eq(_import({"grid_cells": [513, 1]}, false).size(), 1, "513: one message")
    TestHelper.assert_eq(_ts.grid_cells, Vector2i(512, 1), "513 is not")


func test_a_refused_size_leaves_the_terrain_alone() -> void:
    _build_terrain()
    var before := _terrain()
    for size: Variant in [
        [700, 1],
        [0, 20],
        [-20, 20],
        [],
        [20],
        [20, 20, 20],
        ["20", "20"],
        [20.5, 20],
        [[20], 20],
        [1e300, 20],
        {},
        "20",
        true,
        null,
    ]:
        var messages := _import({"grid_cells": size, "vertices": {"20,20": 3}}, false)
        TestHelper.assert_eq(messages.size(), 1, "%s: one message" % [size])
        TestHelper.assert_true("".join(messages).contains("grid_cells"), "it names the reason")
        TestHelper.assert_eq(_ts.grid_cells, SIZE, "%s: the old size" % [size])
    _assert_same_terrain(_terrain(), before, "after the refused files")


func test_a_refused_map_places_nothing() -> void:
    var parent := Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(parent)
    var map := {
        "grid_cells": [20, 20],
        "entities": [{"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "player_id": 0}],
    }
    _write(map)
    TestHelper.assert_eq(MapLoader.load_map_into(PATH, parent).size(), 1, "a good map")
    map["grid_cells"] = [600, 20]
    _write(map)
    TestHelper.assert_eq(MapLoader.load_map_into(PATH, parent).size(), 0, "a refused map")
    TestHelper.assert_eq(_ts.grid_cells, Vector2i(20, 20), "the size of the good map")
    parent.free()


func test_a_file_that_is_no_map_is_refused_with_one_message() -> void:
    _build_terrain()
    var before := _terrain()
    var parent := Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(parent)
    for text: String in ["", "{", "[1, 2]", "[]", "{}", "3", '"text"', "null", "[".repeat(100000)]:
        var file := FileAccess.open(PATH, FileAccess.WRITE)
        file.store_string(text)
        file.close()
        var placed := []
        var messages := _messages_of(
            func() -> void: placed.append_array(MapLoader.load_map_into(PATH, parent))
        )
        TestHelper.assert_eq(messages.size(), 1, "'%s': %s" % [text.left(9), messages])
        TestHelper.assert_eq(placed, [], "nothing is placed")
        TestHelper.assert_eq(
            MapLoader.read_scripting(PATH),
            {"triggers": [], "waypoints": {}, "variables": {}},
            "no scripting"
        )
    _assert_same_terrain(_terrain(), before, "after the refused files")
    parent.free()


func test_entities_with_wrong_types_are_skipped() -> void:
    var good := {"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "player_id": 0}
    var bad: Array = [3, "text", null, [good]]
    for field: String in ["id", "cell", "house_id"]:
        for value: Variant in [3, [], {}, null, true]:
            bad.append(good.merged({field: value}, true))
    for field: String in ["player_id", "rotation_y", "current_health", "bridge_rise"]:
        for value: Variant in ["3", [], {}, null]:
            bad.append(good.merged({field: value}, true))
    var parent := Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(parent)
    _write({"grid_cells": [20, 20], "entities": bad + [good]})
    var placed: Array[Dictionary] = []
    var messages := _messages_of(
        func() -> void: placed.assign(MapLoader.load_map_into(PATH, parent))
    )
    TestHelper.assert_eq(placed.size(), 1, "the good one is on the map")
    TestHelper.assert_eq(messages.size(), 1, "one message: %s" % [messages])
    TestHelper.assert_true("".join(messages).contains(" %d " % bad.size()), "it counts them")
    parent.free()


func test_lists_and_theater_of_the_wrong_type_are_skipped() -> void:
    var parent := Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(parent)
    var map := {
        "grid_cells": [20, 20],
        "theater_id": "temperate",
        "entities": [{"id": "GDI_LIGHT_INFANTRY", "cell": "20,20", "player_id": 0}],
        "start_locations": [{"player_id": 0, "cell": "20,20"}],
    }
    for key: String in ["theater_id", "entities", "start_locations"]:
        for wrong: Variant in [3, {"a": 1}, null, true]:
            _write(map.merged({key: wrong}, true))
            var placed := []
            var messages := _messages_of(
                func() -> void: placed.append_array(MapLoader.load_map_into(PATH, parent))
            )
            TestHelper.assert_eq(messages.size(), 1, "%s %s: %s" % [key, wrong, messages])
            TestHelper.assert_eq(placed.size(), int(key != "entities"), "the rest is loaded")
    parent.free()


func test_a_wrong_start_location_does_not_hide_the_others() -> void:
    var tree := Engine.get_main_loop() as SceneTree
    var parent := Node3D.new()
    var pivot := Node3D.new()
    parent.add_child(pivot)
    tree.root.add_child(parent)
    BoundsSystem.camera_pivot = pivot
    var good := {"player_id": PlayerManager.get_local_player_id(), "cell": "12,20"}
    var bad := [
        3, "text", null, good.merged({"cell": 3}, true), good.merged({"player_id": []}, true)
    ]
    _write({"grid_cells": [20, 20], "start_locations": bad + [good]})
    var messages := _messages_of(func() -> void: MapLoader.load_map_into(PATH, parent))
    TestHelper.assert_eq(messages.size(), 1, "one message: %s" % [messages])
    var expected := CellUtil.cell_to_world(Vector2i(12, 20))
    TestHelper.assert_eq(
        Vector2(pivot.position.x, pivot.position.z), Vector2(expected.x, expected.z), "camera"
    )
    BoundsSystem.camera_pivot = null
    parent.free()


## Pins without corners make the loader look for the place of their object. Here every
## place lacks one cell, so none is ever found.
func test_pins_that_fit_nowhere_cost_little_time() -> void:
    var object := TerrainCatalog.get_object("dcliff01_n")
    TestHelper.assert_true(object != null and object.cells.size() == 20, "a large object")
    var durations: Array[int] = []
    for id: String in ["UNKNOWN", "dcliff01_n"]:
        var pins := {}
        for x in 100:
            for y in 100:
                if (x + 6 * y) % 17 != 0:
                    pins["%d,%d" % [x, y]] = id
        for cell: String in pins.keys():
            var at := cell.split(",")
            if not CellUtil.is_in_diamond(Vector2i(int(at[0]), int(at[1])), Vector2i(50, 50)):
                pins.erase(cell)
        var start := Time.get_ticks_usec()
        TestHelper.assert_eq(
            _import({"grid_cells": [50, 50], "cell_pins": pins}, true), [] as Array[String], id
        )
        durations.append(Time.get_ticks_usec() - start)
        TestHelper.assert_eq(_ts._cell_pins.size(), pins.size(), "the pins are on the map")
        TestHelper.assert_eq(_ts._stamped_corners.size(), 0, "no object fits")
    TestHelper.assert_true(durations[1] < durations[0] + 1000000, "%s us" % [durations])


func test_values_of_the_wrong_type_are_skipped() -> void:
    var good := {
        "vertices": {"20,20": 3},
        "cell_pins": {"20,20": "SOME_CLIFF"},
        "pin_corners": {"20,20": [3, 0, 0, 0]},
        "land_types": {"20,20": "rough"},
        "land_layers": {"20,20": 2},
        "cell_tags": {"20,20": "tag"},
    }
    var numbers: Array = ["3", [3], {}, true, null]
    var ids: Array = [3, ["rough"], {}, true, null, ""]
    var corners: Array = ["3333", 3, [3, 3, 3], [3, 3, 3, "3"], [3, 3, 3, [3]], {}, null]
    var bad := {
        "vertices": numbers,
        "cell_pins": ids,
        "pin_corners": corners,
        "land_types": ids,
        "land_layers": numbers,
        "cell_tags": ids,
    }
    var map := {"grid_cells": [20, 20]}
    var count := 0
    for layer: String in good:
        map[layer] = (good[layer] as Dictionary).duplicate()
        for i in bad[layer].size():
            map[layer]["%d,21" % (15 + i)] = bad[layer][i]
            count += 1
        if layer == "pin_corners":
            for i in corners.size():
                map["cell_pins"]["%d,21" % (15 + i)] = "SOME_CLIFF"
                count -= int(i < ids.size())
        for key: String in ["", "20", "a,b", "20,b", "20,20,0", "-1,20", "4294967316,20", "999,9"]:
            map[layer][key] = good[layer]["20,20"]
            count += 1
    var messages := _import(map, true)
    TestHelper.assert_eq(messages.size(), 1, "one message: %s" % [messages])
    TestHelper.assert_true("".join(messages).contains(" %d " % count), "it counts %d" % count)
    var cell := Vector2i(20, 20)
    TestHelper.assert_eq(_ts.get_vertex(20, 20), 3, "the good vertex")
    TestHelper.assert_eq(_ts.get_pin(cell), "SOME_CLIFF", "the good pin")
    TestHelper.assert_eq(_ts._surface_corners(cell), [3, 0, 0, 0], "its corners")
    TestHelper.assert_eq(_ts.get_painted_land_type(cell), "rough", "the good land type")
    TestHelper.assert_eq(_ts.get_land_layer(cell), 2, "the good layer")
    TestHelper.assert_eq(_ts.get_cell_tag(cell), "tag", "the good tag")
    TestHelper.assert_eq(_ts.get_land_cells(), [cell] as Array[Vector2i], "no other land type")
    TestHelper.assert_eq(_ts.get_vertex(0, 0), 0, "no key falls back to 0,0")
    TestHelper.assert_eq(_ts.cells_with_tag("tag").size(), 1, "no other tag")
    for x in range(15, 22):
        TestHelper.assert_eq(_ts.get_vertex(x, 21), 0, "no height at %d,21" % x)


func test_layers_of_the_wrong_type_are_skipped() -> void:
    for wrong: Variant in [[1, 2], "text", 3, true, null]:
        var map := {"grid_cells": [20, 20], "visible_bounds": wrong}
        for layer: String in _ts.MAP_LAYERS:
            map[layer] = wrong
        TestHelper.assert_eq(_import(map, true).size(), 1, "%s: one message" % [wrong])
        TestHelper.assert_eq(_ts.get_all_cells().size(), 800, "%s: the map is flat" % [wrong])


func test_bounds_of_the_wrong_type_become_the_default() -> void:
    _ts.init_grid(40, 40)
    var default := [5, 5, 4, 4]
    for wrong: Variant in [[7, 7, 7, "7"], [[7], 7, 7, 7], [7, null, 7, 7], [7], "7", 7]:
        BoundsSystem.apply_saved_bounds({"visible_bounds": [9, 9, 9, 9]})
        TestHelper.assert_eq(BoundsSystem.left_inset, 9, "the setup works")
        BoundsSystem.apply_saved_bounds({"visible_bounds": wrong})
        var insets := [
            BoundsSystem.left_inset,
            BoundsSystem.right_inset,
            BoundsSystem.top_inset,
            BoundsSystem.bottom_inset,
        ]
        TestHelper.assert_eq(insets, default, str(wrong))


## The map files of all games.
func _map_files(dir: String) -> Array[String]:
    var files: Array[String] = []
    for file in DirAccess.get_files_at(dir):
        if file.ends_with(".json"):
            var data: Variant = JSON.parse_string(
                FileAccess.get_file_as_string(dir.path_join(file))
            )
            if data is Dictionary and data.has("grid_cells"):
                files.append(dir.path_join(file))
    for sub in DirAccess.get_directories_at(dir):
        files.append_array(_map_files(dir.path_join(sub)))
    return files


func test_the_maps_of_the_games_are_saved_without_cells() -> void:
    var files := _map_files("res://games")
    TestHelper.assert_true(files.size() > 0, "there are maps")
    for path in files:
        var map: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
        TestHelper.assert_true(not map.has("cells"), path)
