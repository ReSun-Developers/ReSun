extends Node

# Placing LATs on cells: which cells take one, and which cell lies on top.

const CELL := Vector2i(7, 7)
const BESIDE := Vector2i(8, 7)

var _ts: Node = null
var _changed: Array[Vector2i] = []


func _reset() -> void:
    _ts.clear()
    _ts.init_grid(8, 8)
    _changed.clear()


func _place(id: String, cells: Array[Vector2i]) -> Array[Vector2i]:
    return _ts.paint_land_type(cells, id)


func _on_changed(cell: Vector2i) -> void:
    _changed.append(cell)


func test_later_lat_lies_on_top():
    _reset()
    for id: String in ["pavement", "green", "clear", "sand", "pavement"]:
        var below: int = _ts.get_land_layer(BESIDE)
        TestHelper.assert_eq(_place(id, [CELL]), [CELL] as Array[Vector2i], "%s placed" % id)
        if id != _ts.get_land_type(BESIDE):
            TestHelper.assert_true(_ts.get_land_layer(CELL) > below, "%s lies on top" % id)
        _place(id, [BESIDE])
        TestHelper.assert_eq(
            _ts.get_land_layer(BESIDE), _ts.get_land_layer(CELL), "the same %s joins" % id
        )


func test_brush_uses_one_layer_from_its_surroundings():
    _reset()
    _place("sand", [Vector2i(6, 7)])
    _place("green", [Vector2i(5, 7)])
    var highest: int = _ts.get_land_layer(Vector2i(5, 7))
    _place("pavement", [Vector2i(6, 7), CELL, BESIDE])
    for cell: Vector2i in [Vector2i(6, 7), CELL, BESIDE]:
        TestHelper.assert_eq(_ts.get_land_layer(cell), highest + 1, "one above green at %s" % cell)


func test_placing_again_changes_nothing():
    _reset()
    _place("pavement", [CELL])
    var layer: int = _ts.get_land_layer(CELL)
    _ts.land_type_changed.connect(_on_changed)
    _place("pavement", [CELL])
    TestHelper.assert_eq(_changed.size(), 0, "nothing to report")
    TestHelper.assert_eq(_ts.get_land_layer(CELL), layer, "same layer")
    _place("sand", [CELL])
    TestHelper.assert_eq(_changed, [CELL] as Array[Vector2i], "a real change is reported once")
    _ts.land_type_changed.disconnect(_on_changed)


func test_surfaces_with_their_own_tiles_refuse_a_lat():
    for id: String in ["water", "cliff", "road", "railroad"]:
        _reset()
        TestHelper.assert_true(_ts.can_paint_land_type(CELL), "fixture: clear takes a LAT")
        _ts.set_land_type(CELL, id)
        TestHelper.assert_true(not _ts.can_paint_land_type(CELL), "%s refuses" % id)
        var placed := _place("pavement", [CELL, BESIDE])
        TestHelper.assert_eq(placed, [BESIDE] as Array[Vector2i], "only the other cell changes")
        TestHelper.assert_eq(_ts.get_land_type(CELL), id, "%s stays" % id)
        TestHelper.assert_eq(_ts.get_land_type(BESIDE), "pavement", "the other cell has it")


func test_cells_outside_the_map_are_skipped():
    _reset()
    var outside := Vector2i(0, 0)
    TestHelper.assert_eq(
        _place("sand", [outside, CELL]), [CELL] as Array[Vector2i], "only the cell on the map"
    )
    TestHelper.assert_eq(_ts.get_painted_land_type(outside), "", "nothing written outside")


func test_only_lats_can_be_placed():
    _reset()
    TestHelper.assert_eq(_place("sand", [CELL]).size(), 1, "fixture: sand can be placed")
    for id: String in ["water", "no_such_type"]:
        TestHelper.assert_eq(_place(id, [CELL]).size(), 0, "%s is refused" % id)
    TestHelper.assert_eq(_ts.get_land_type(CELL), "sand", "the cell keeps its LAT")


func test_slope_takes_a_lat():
    _reset()
    for cell: Vector2i in [CELL, BESIDE, Vector2i(9, 7)]:
        _ts.compute_and_emit_cell(cell)
    _ts.raise_cell(CELL)
    TestHelper.assert_eq(_ts.get_cell_type(BESIDE), "slope", "fixture: the cell is a slope")
    _place("pavement", [CELL, BESIDE, Vector2i(9, 7)])
    TestHelper.assert_eq(_ts.get_land_type(BESIDE), "pavement", "pavement on the slope")
    TestHelper.assert_eq(
        _ts.get_land_layer(BESIDE), _ts.get_land_layer(CELL), "one patch over flat and slope"
    )


func test_map_file_keeps_the_layers():
    _reset()
    _place("pavement", [CELL, BESIDE])
    _place("clear", [CELL])
    var on_pavement: int = _ts.get_land_layer(CELL)
    TestHelper.assert_true(on_pavement > _ts.get_land_layer(BESIDE), "fixture: clear on top")
    var path := "user://test_land_layers.json"
    _ts.export_to_json(path)
    _ts.clear()
    TestHelper.assert_eq(_ts.get_land_layer(CELL), 0, "fixture: cleared")
    _ts.import_from_json(path)
    TestHelper.assert_eq(_ts.get_land_layer(CELL), on_pavement, "clear lies on top again")
    TestHelper.assert_eq(_ts.get_land_type(BESIDE), "pavement", "land type loaded")
    # An older map has no layers: the priority of the LAT counts.
    var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
    data.erase("land_layers")
    _write(path, data)
    _ts.import_from_json(path)
    var pavement := GlobalRules.get_current().get_land_type("pavement")
    TestHelper.assert_true(pavement.lat_priority > 0, "fixture: pavement has a priority")
    TestHelper.assert_eq(_ts.get_land_layer(BESIDE), pavement.lat_priority, "priority of pavement")
    TestHelper.assert_eq(_ts.get_land_layer(CELL), 0, "clear is the lowest")
    # Broken entries must not stop the load.
    data["land_layers"] = {"7,7": "high", "x": 3, "0,0": 4, "8,7": 70000}
    _write(path, data)
    _ts.import_from_json(path)
    TestHelper.assert_eq(_ts.get_land_layer(CELL), 0, "text is ignored")
    TestHelper.assert_eq(_ts.get_land_layer(BESIDE), _ts.MAX_LAND_LAYER, "too high is limited")
    DirAccess.remove_absolute(ProjectSettings.globalize_path(path))


func _write(path: String, data: Dictionary) -> void:
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_string(JSON.stringify(data))
    file.close()
