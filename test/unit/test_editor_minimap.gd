extends Node

# The map editor's minimap shows the ground of every cell and follows single changes
# without a new look at the whole map (#696).

var _ts: Node = null


func _minimap() -> Control:
    var minimap: Control = load("res://scripts/editor/Minimap.gd").new()
    (Engine.get_main_loop() as SceneTree).root.add_child(minimap)
    return minimap


func _fill(width: int, height: int) -> void:
    _ts.clear()
    _ts.init_grid(width, height)
    for x in width + height:
        for z in width + height:
            if CellUtil.is_in_diamond(Vector2i(x, z), Vector2i(width, height)):
                _ts.compute_and_emit_cell(Vector2i(x, z))


func _assert_color(minimap: Control, cell: Vector2i, expected: Color, msg: String) -> void:
    var shown: Color = minimap._terrain_image.get_pixelv(cell)
    var off := maxf(absf(shown.r - expected.r), absf(shown.g - expected.g))
    off = maxf(off, maxf(absf(shown.b - expected.b), absf(shown.a - expected.a)))
    TestHelper.assert_true(off < 0.01, "%s: %s instead of %s" % [msg, shown, expected])


func test_the_minimap_follows_every_change():
    _fill(12, 9)
    var minimap := _minimap()
    minimap._process(0.0)
    var cell := Vector2i(10, 10)
    var sand := GlobalRules.get_current().get_land_type("sand").color
    _assert_color(minimap, cell, minimap.terrain_color, "plain ground")
    _assert_color(minimap, Vector2i.ZERO, Color(0, 0, 0, 0), "nothing outside the map")
    _ts.raise_cell(cell)
    _ts.paint_land_type([cell + Vector2i(3, 0)] as Array[Vector2i], "sand")
    minimap._process(0.0)
    _assert_color(minimap, cell, minimap.terrain_color, "a raised cell is flat")
    _assert_color(minimap, cell + Vector2i.LEFT, minimap.slope_color, "slope beside it")
    _assert_color(minimap, cell + Vector2i(3, 0), sand, "painted ground")
    var fresh := _minimap()
    TestHelper.assert_true(
        minimap._terrain_image.get_data() == fresh._terrain_image.get_data(), "as seen anew"
    )
    # A mark that a new look at the whole map would wipe out.
    minimap._terrain_image.set_pixel(5, 9, Color.MAGENTA)
    _ts.lower_cell(cell)
    _ts.set_land_type(cell + Vector2i(3, 0), "clear")
    minimap._process(0.0)
    for changed: Vector2i in [cell, cell + Vector2i.LEFT, cell + Vector2i(3, 0)]:
        _assert_color(minimap, changed, minimap.terrain_color, "plain again")
    _assert_color(minimap, Vector2i(5, 9), Color.MAGENTA, "the rest is left alone")
    fresh.free()
    minimap.free()
    _ts.clear()
    _ts.init_grid(50, 50)


func test_a_new_map_takes_over_the_whole_minimap():
    _fill(12, 9)
    var minimap := _minimap()
    minimap._process(0.0)
    _fill(7, 20)
    minimap._process(0.0)
    TestHelper.assert_eq(minimap._terrain_image.get_size(), Vector2i(27, 27), "one texel per cell")
    var wrong := 0
    for x in 27:
        for z in 27:
            var shown: bool = minimap._terrain_image.get_pixel(x, z).a > 0.0
            if shown != CellUtil.is_in_diamond(Vector2i(x, z), Vector2i(7, 20)):
                wrong += 1
    TestHelper.assert_eq(wrong, 0, "exactly the cells of the new map")
    minimap.free()
    _ts.clear()
    _ts.init_grid(50, 50)
