extends Node

# Map version 5 (#695): one entry of a cell layer covers a run of cells.

const PATH := "user://test_map_runs.json"
const LAYERS_OF_IDS: Array[String] = ["cell_pins", "land_types", "cell_tags"]
const ODD_NAMES: Array[String] = [
    "my land", "sand*5", "*", " ", " a  b ", "100%", "%20", "%2A*2", "%%25", "1*2 3", "hyvä maa+1"
]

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


## The messages of loading a map of 20 x 20 cells with these layers.
func _import(layers: Dictionary, version: int = 5) -> Array[String]:
    var file := FileAccess.open(PATH, FileAccess.WRITE)
    file.store_string(JSON.stringify({"version": version, "grid_cells": [20, 20]}.merged(layers)))
    file.close()
    var messages := MessageLog.new()
    OS.add_logger(messages)
    TestHelper.assert_true(_ts.import_from_json(PATH), "the map loads")
    OS.remove_logger(messages)
    return messages.texts


func _save() -> Dictionary:
    _ts.export_to_json(PATH)
    return JSON.parse_string(FileAccess.get_file_as_string(PATH))


## Heights of the vertices from (x, y) on.
func _heights(x: int, y: int, count: int) -> Array:
    return range(y, y + count).map(func(z: int) -> int: return _ts.get_vertex(x, z))


## The terrain keys as version 4 wrote them, one entry per cell.
func _version_4() -> Dictionary:
    var map := {
        "vertices": {},
        "cell_pins": {},
        "pin_corners": {},
        "land_types": {},
        "land_layers": {},
        "cell_tags": {},
        "map_size": [20, 20],
        "cells": {},
    }
    for x in 41:
        for y in 41:
            var key := "%d,%d" % [x, y]
            var cell := Vector2i(x, y)
            if _ts.get_vertex(x, y) != 0:
                map["vertices"][key] = _ts.get_vertex(x, y)
            if not CellUtil.is_in_diamond(cell, Vector2i(20, 20)):
                continue
            if _ts.is_cell_pinned(cell):
                map["cell_pins"][key] = _ts.get_pin(cell)
                map["pin_corners"][key] = _ts._surface_corners(cell)
            if _ts.get_painted_land_type(cell) != "":
                map["land_types"][key] = _ts.get_painted_land_type(cell)
            if _ts.get_land_layer(cell) != 0:
                map["land_layers"][key] = _ts.get_land_layer(cell)
            if _ts.has_cell_tag(cell):
                map["cell_tags"][key] = _ts.get_cell_tag(cell)
    return map


func _build_terrain() -> void:
    _ts.clear()
    _ts.init_grid(20, 20)
    for y in range(15, 24):
        _ts.raise_cell(Vector2i(12, y))
        _ts.raise_cell(Vector2i(12, y))
    _ts.set_vertex(26, 20, 10)
    TestHelper.assert_true(_ts.stamp_terrain_object_by_id("cliff01_n", Vector2i(20, 24)), "cliff")
    TestHelper.assert_true(_ts.stamp_terrain_object_by_id("cliff01_n", Vector2i(21, 24)), "cliff")
    var patch: Array[Vector2i] = []
    for y in range(12, 20):
        patch.append(Vector2i(18, y))
        _ts.set_land_type(Vector2i(20, y), "water")
        _ts.set_cell_tag(Vector2i(22, y), "02A74D10")
    _ts.paint_land_type(patch, "sand")
    _ts.paint_land_type([Vector2i(18, 15)] as Array[Vector2i], "rough")
    for vx: int in _ts._vertex_grid.size():
        for vz: int in _ts._vertex_grid.size():
            _ts.compute_and_emit_cell(Vector2i(mini(vx, 39), mini(vz, 39)))


## Everything the game can ask about the ground, by cell.
func _terrain() -> Dictionary:
    var terrain := {}
    for x in 40:
        for y in 40:
            var cell := Vector2i(x, y)
            if CellUtil.is_in_diamond(cell, _ts.grid_cells):
                terrain[cell] = [
                    _ts.get_cell(cell),
                    _ts._surface_corners(cell),
                    _ts.get_land_type(cell),
                    _ts.get_land_layer(cell),
                    _ts.get_pin(cell),
                    _ts.get_cell_tag(cell),
                    _ts.has_cliff_towards(cell, Vector2i.RIGHT),
                    _ts.has_cliff_towards(cell, Vector2i.DOWN),
                ]
    return terrain


func _different(a: Dictionary, b: Dictionary) -> Array:
    return a.keys().filter(func(cell: Vector2i) -> bool: return a[cell] != b.get(cell))


func test_equal_neighbours_are_one_entry() -> void:
    _ts.clear()
    _ts.init_grid(20, 20)
    for height: Array in [[18, 17, 1], [18, 18, 2], [18, 19, 2], [18, 20, 1], [18, 22, 10]]:
        _ts._vertex_grid[height[0]][height[1]] = height[2]
    _ts._vertex_grid[19][18] = 2
    for y in range(14, 19):
        _ts.set_land_type(Vector2i(22, y), "sand", 3)
    _ts.pin_cell(Vector2i(12, 20), "SOME_CLIFF")
    _ts._stamped_corners[Vector2i(12, 20)] = [4, 10, 0, 0]
    _ts.set_cell_tag(Vector2i(12, 20), "a tag")
    var map := _save()
    TestHelper.assert_eq(
        map["vertices"], {"18,17": "1 2*2 1", "18,22": "10", "19,18": "2"}, "vertices"
    )
    TestHelper.assert_eq(map["land_types"], {"22,14": "sand*5"}, "land types")
    TestHelper.assert_eq(map["land_layers"], {"22,14": "3*5"}, "land layers")
    TestHelper.assert_eq(map["cell_pins"], {"12,20": "SOME_CLIFF"}, "pins")
    TestHelper.assert_eq(map["pin_corners"], {"12,20": "4a00"}, "corners")
    TestHelper.assert_eq(map["cell_tags"], {"12,20": "a%20tag"}, "tags")
    TestHelper.assert_eq(map["version"], 5.0, "version")
    TestHelper.assert_true(not map.has("map_size"), "no map_size")


func test_version_4_and_5_load_the_same_terrain() -> void:
    _build_terrain()
    var before := _terrain()
    var old := _version_4()
    for layer: String in _ts.MAP_LAYERS:
        TestHelper.assert_true(old[layer].size() > 1, "the map has %s" % layer)
    var new := _save()
    for layer: String in _ts.MAP_LAYERS:
        TestHelper.assert_true(new[layer].size() < old[layer].size(), "fewer %s" % layer)
    for map: Array in [
        [old, 4], [old, 3], [new, 5], [old.merged({"vertices": new["vertices"]}, true), 5]
    ]:
        _ts.clear()
        TestHelper.assert_eq(_import(map[0], map[1]), [] as Array[String], "no message")
        var after := _terrain()
        TestHelper.assert_eq(after.size(), 800, "all cells of the map")
        TestHelper.assert_eq(_different(before, after), [], "cells that differ, v%d" % map[1])


func test_saving_twice_gives_the_same_file() -> void:
    _build_terrain()
    _save()
    var first := FileAccess.get_file_as_string(PATH)
    _save()
    TestHelper.assert_eq(FileAccess.get_file_as_string(PATH), first, "saved again")
    _ts.clear()
    _ts.import_from_json(PATH)
    _save()
    TestHelper.assert_eq(FileAccess.get_file_as_string(PATH), first, "loaded and saved")
    TestHelper.assert_true(first.contains("*"), "the file has runs")


func test_odd_names_survive() -> void:
    var names: Array[String] = []
    for id in ODD_NAMES:
        names.append_array([id, id])
    _ts.clear()
    _ts.init_grid(20, 20)
    for i in names.size():
        var cell := Vector2i(18, 5 + i)
        TestHelper.assert_true(_ts.pin_cell(cell, names[i]), "%s is on the map" % cell)
        _ts.set_land_type(cell, names[i])
        _ts.set_cell_tag(cell, names[i])
    var map := _save()
    for layer in LAYERS_OF_IDS:
        TestHelper.assert_eq(map[layer].size(), 1, "%s is one entry" % layer)
    _ts.clear()
    TestHelper.assert_true(_ts.import_from_json(PATH), "the map loads")
    for i in names.size():
        var cell := Vector2i(18, 5 + i)
        TestHelper.assert_eq(_ts.get_pin(cell), names[i], "pin")
        TestHelper.assert_eq(_ts.get_painted_land_type(cell), names[i], "land type")
        TestHelper.assert_eq(_ts.get_cell_tag(cell), names[i], "tag")


func test_a_name_of_an_old_map_is_no_run() -> void:
    for id in ODD_NAMES:
        var layers := {}
        for layer in LAYERS_OF_IDS:
            layers[layer] = {"18,20": id}
        TestHelper.assert_eq(_import(layers, 4), [] as Array[String], "no message")
        TestHelper.assert_eq(_ts.get_pin(Vector2i(18, 20)), id, "pin")
        TestHelper.assert_eq(_ts.get_painted_land_type(Vector2i(18, 20)), id, "land type")
        TestHelper.assert_eq(_ts.get_cell_tag(Vector2i(18, 20)), id, "tag")
        TestHelper.assert_eq(_ts.get_land_cells().size(), 1, "one cell")


func test_a_broken_run_loses_only_its_own_cells() -> void:
    var good := {"17,10": "1 2*2 3", "19,10": 5}
    TestHelper.assert_eq(_import({"vertices": good}), [] as Array[String], "good runs")
    for broken: Array in [
        ["4*0 4", [0, 0, 0]],
        ["4*-2 4", [0, 0, 0]],
        ["4 4*0 4", [4, 0, 0]],
        ["4 x 4", [4, 0, 0]],
        ["4 x*2 4", [4, 0, 0]],
        ["4 4*x 4", [4, 0, 0]],
        ["4 4* 4", [4, 0, 0]],
        ["4 *2 4", [4, 0, 0]],
        ["4 4*1*1 4", [4, 0, 0]],
        ["4  4", [4, 0, 0]],
        ["4 2.5", [4, 0, 0]],
        ["", [0, 0, 0]],
        [" ", [0, 0, 0]],
        ["4*99999999999999999999999999", [4, 4, 4]],
        ["4*-99999999999999999999999999", [0, 0, 0]],
    ]:
        var messages := _import({"vertices": good.merged({"18,10": broken[0]})})
        TestHelper.assert_eq(messages.size(), 1, "'%s': one message, %s" % [broken[0], messages])
        TestHelper.assert_true("".join(messages).contains("vertices 18,10"), "it names the entry")
        TestHelper.assert_eq(_heights(18, 10, 3), broken[1], "'%s'" % broken[0])
        TestHelper.assert_eq(_heights(17, 9, 6), [0, 1, 2, 2, 3, 0], "the run before")
        TestHelper.assert_eq(_heights(19, 9, 3), [0, 5, 0], "the entry after")


func test_a_height_out_of_range_is_cut_off() -> void:
    TestHelper.assert_eq(
        _import({"vertices": {"18,10": "-3 99 99999999999999999999999999 4"}}),
        [] as Array[String],
        "no message, as for a single cell"
    )
    TestHelper.assert_eq(_heights(18, 10, 5), [0, 10, 10, 4, 0], "heights")


func test_a_run_ends_at_the_edge_of_the_map() -> void:
    var last := Vector2i(18, 38)
    TestHelper.assert_true(CellUtil.is_in_diamond(last, Vector2i(20, 20)), "last cell of its row")
    TestHelper.assert_true(
        not CellUtil.is_in_diamond(last + Vector2i.DOWN, Vector2i(20, 20)), "the next is outside"
    )
    TestHelper.assert_eq(
        _import({"land_types": {"18,37": "sand*2"}}), [] as Array[String], "up to the edge"
    )
    TestHelper.assert_eq(_ts.get_land_cells().size(), 2, "two cells")
    TestHelper.assert_eq(
        _import({"land_types": {"18,37": "sand*3", "19,30": "rough"}}).size(), 1, "over the edge"
    )
    TestHelper.assert_eq(_ts.get_land_cells().size(), 3, "the cells on the map are set")
    TestHelper.assert_eq(_import({"vertices": {"40,39": "2*2"}}), [] as Array[String], "vertices")
    TestHelper.assert_eq(_ts.get_vertex(40, 40), 2, "the last vertex")


func test_broken_corners_are_skipped() -> void:
    var pins := {"cell_pins": {"18,10": "SOME_CLIFF*3"}}
    for broken: String in ["444", "44444", "-444", "+444", "0x44", "44g4", "4.44"]:
        var layers := pins.merged({"pin_corners": {"18,10": "4a00 %s 4444" % broken}})
        TestHelper.assert_eq(_import(layers).size(), 1, "'%s': one message" % broken)
        TestHelper.assert_eq(_ts._surface_corners(Vector2i(18, 10)), [4, 10, 0, 0], "the first")
        TestHelper.assert_eq(_ts._surface_corners(Vector2i(18, 11)), [0, 0, 0, 0], "the second")
        TestHelper.assert_eq(_ts._surface_corners(Vector2i(18, 12)), [0, 0, 0, 0], "the third")


func test_overlapping_and_endless_runs_cost_no_time() -> void:
    var vertices := {}
    for x in 41:
        for y in 41:
            vertices["%d,%d" % [x, y]] = "%d*999999999" % (y % 10 + 1)
    _import({"vertices": {"0,0": "1"}})
    var start := Time.get_ticks_usec()
    _import({"vertices": {"0,0": "1"}})
    var usual := Time.get_ticks_usec() - start
    start = Time.get_ticks_usec()
    var messages := _import(
        {"vertices": vertices, "land_types": {"18,10": " ".join(_many("sand*999999999", 50000))}}
    )
    var hostile := Time.get_ticks_usec() - start
    TestHelper.assert_eq(messages.size(), 1, "one message")
    TestHelper.assert_eq(_heights(5, 0, 3), [1, 1, 1], "the first run keeps its cells")
    TestHelper.assert_true(hostile < usual + 2000000, "%d us instead of %d" % [hostile, usual])


## Each run of a list costs more than a hundred times the memory of its text.
func test_an_entry_is_only_read_as_far_as_a_row_goes() -> void:
    var long := " ".join(_many("1", 100000))
    TestHelper.assert_true(CellRuns.unpack(long, 41).size() <= 42, "the list ends with the row")
    TestHelper.assert_eq(
        _import({"vertices": {"18,0": " ".join(_many("1", 41))}}), [] as Array[String], "a full row"
    )
    TestHelper.assert_eq(_heights(18, 0, 41).count(1), 41, "all of its heights")
    TestHelper.assert_eq(_import({"vertices": {"18,0": long}}).size(), 1, "one message")
    TestHelper.assert_eq(_heights(18, 40, 1), [1], "the row is full")


func test_a_newer_version_is_refused() -> void:
    TestHelper.assert_eq(_import({"vertices": {"18,10": "3"}}), [] as Array[String], "version 5")
    for version: Variant in [6, 5.5, 1e300, "5", null, [5]]:
        var map := {"version": version, "grid_cells": [20, 20], "vertices": {"18,10": "7"}}
        var file := FileAccess.open(PATH, FileAccess.WRITE)
        file.store_string(JSON.stringify(map))
        file.close()
        var messages := MessageLog.new()
        OS.add_logger(messages)
        TestHelper.assert_true(not _ts.import_from_json(PATH), "%s is refused" % [version])
        OS.remove_logger(messages)
        TestHelper.assert_eq(messages.texts.size(), 1, "one message")
        TestHelper.assert_true("".join(messages.texts).contains("version"), "with the reason")
        TestHelper.assert_eq(_heights(18, 10, 1), [3], "the terrain stays")


func _many(text: String, count: int) -> PackedStringArray:
    var texts := PackedStringArray()
    texts.resize(count)
    texts.fill(text)
    return texts
