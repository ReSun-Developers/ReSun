extends Node

# Every cell of a map has its tile, however large the map is, and a changed cell changes
# only what is around it (#696).

const RENDERER: GDScript = preload("res://scripts/core/TerrainRenderer.gd")

var _ts: Node = null


func _renderer() -> Node:
    var renderer := Node.new()
    renderer.set_script(RENDERER)
    (Engine.get_main_loop() as SceneTree).root.add_child(renderer)
    return renderer


## The renderer draws at the end of the frame; a test has only one.
func _draw(renderer: Node) -> void:
    renderer.draw_changes()


func _cleanup(renderer: Node) -> void:
    renderer.get_parent().remove_child(renderer)
    renderer.free()
    _ts.clear()
    _ts.init_grid(50, 50)


func _fill(width: int, height: int) -> void:
    _ts.clear()
    _ts.init_grid(width, height)
    for x in width + height:
        for z in width + height:
            if CellUtil.is_in_diamond(Vector2i(x, z), Vector2i(width, height)):
                _ts.compute_and_emit_cell(Vector2i(x, z))


func test_every_cell_of_a_large_map_is_drawn():
    var renderer := _renderer()
    var sizes: Array[Vector2i] = [
        # The largest original map, sizes around the old limit of 10,000 cells, and a strip.
        Vector2i(120, 150),
        Vector2i(71, 71),
        Vector2i(50, 100),
        Vector2i(101, 50),
        Vector2i(20, 300),
    ]
    for size in sizes:
        renderer.clear_all()
        _fill(size.x, size.y)
        _draw(renderer)
        TestHelper.assert_eq(DrawnTiles.count(renderer), 2 * size.x * size.y, "tiles of %s" % size)
    _cleanup(renderer)


func test_every_tile_lies_on_its_own_cell():
    var renderer := _renderer()
    for size: Vector2i in [Vector2i(37, 28), Vector2i(20, 45), Vector2i(1, 1), Vector2i(32, 32)]:
        renderer.clear_all()
        _fill(size.x, size.y)
        _draw(renderer)
        var tiles := DrawnTiles.by_cell(renderer)
        TestHelper.assert_eq(tiles.size(), 2 * size.x * size.y, "one tile per cell of %s" % size)
        for cell in tiles:
            if not CellUtil.is_in_diamond(cell, size):
                TestHelper.fail("tile outside the map %s at %s" % [size, cell])
            var off: Vector3 = tiles[cell]["center"] - CellUtil.cell_to_world(cell)
            if off.length() > 0.01:
                TestHelper.fail("tile of %s is off by %s" % [cell, off])
    _cleanup(renderer)


func test_a_map_that_was_there_before_is_drawn():
    _fill(40, 40)
    var renderer := _renderer()
    _draw(renderer)
    TestHelper.assert_eq(DrawnTiles.count(renderer), 3200, "tiles")
    _cleanup(renderer)


func test_a_raised_cell_shows_across_the_border_of_its_chunk():
    _fill(50, 50)
    var renderer := _renderer()
    _draw(renderer)
    # The corner of four chunks.
    var cell: Vector2i = Vector2i.ONE * RENDERER.CHUNK_SIZE * ceili(50.0 / RENDERER.CHUNK_SIZE)
    TestHelper.assert_true(CellUtil.is_in_diamond(cell, Vector2i(50, 50)), "fixture: on the map")
    _ts.raise_cell(cell)
    _draw(renderer)
    var tiles := DrawnTiles.by_cell(renderer)
    TestHelper.assert_eq(tiles.size(), 5000, "still one tile per cell")
    for z in range(-2, 3):
        for x in range(-2, 3):
            var kind: String = tiles[cell + Vector2i(x, z)]["kind"]
            var expected := "clear01"
            if maxi(absi(x), absi(z)) == 1:
                expected = "slope_corner" if absi(x) == absi(z) else "slope_edge"
            TestHelper.assert_eq(kind, expected, "tile at offset %d,%d" % [x, z])
    TestHelper.assert_true(
        is_equal_approx(tiles[cell]["center"].y, _ts.HEIGHT_STEP), "the cell is one step up"
    )
    _ts.lower_cell(cell)
    _draw(renderer)
    for tile: Dictionary in DrawnTiles.by_cell(renderer).values():
        if tile["kind"] != "clear01" or tile["center"].y != 0.0:
            TestHelper.fail("not flat again: %s" % tile)
    _cleanup(renderer)


func test_any_order_of_changes_ends_with_the_same_picture():
    _fill(40, 30)
    var renderer := _renderer()
    _draw(renderer)
    var random := RandomNumberGenerator.new()
    random.seed = 696
    for step in 60:
        var cell := Vector2i(random.randi_range(25, 40), random.randi_range(25, 40))
        match random.randi() % 4:
            0, 1:
                _ts.raise_cell(cell)
            2:
                _ts.lower_cell(cell)
            3:
                _ts.stamp_terrain_object_by_id("cliff01_n", cell)
        if step % 3 == 0:
            _draw(renderer)
    _draw(renderer)
    var fresh := _renderer()
    _draw(fresh)
    var kinds := {}
    var expected := DrawnTiles.by_cell(fresh)
    for tile: Dictionary in expected.values():
        kinds[tile["kind"]] = true
    TestHelper.assert_true(kinds.size() >= 4, "fixture: several kinds of tile %s" % [kinds.keys()])
    TestHelper.assert_true(DrawnTiles.by_cell(renderer) == expected, "as drawn from nothing")
    _cleanup(fresh)
    _cleanup(renderer)


func test_a_change_leaves_the_rest_of_the_map_alone():
    _fill(120, 100)
    var renderer := _renderer()
    _draw(renderer)
    # Marks every MultiMesh, so that one which is written again loses the mark.
    var before := {}
    for multimesh in DrawnTiles.multimeshes(renderer):
        var buffer := multimesh.buffer
        buffer[7] = -50.0
        multimesh.buffer = buffer
        before[multimesh] = true
    _ts.raise_cell(Vector2i(110, 110))
    _draw(renderer)
    var written := 0
    for multimesh: MultiMesh in before:
        if multimesh.buffer[7] != -50.0:
            written += 1
    TestHelper.assert_true(written >= 1, "the change is drawn")
    TestHelper.assert_true(before.size() > 20, "fixture: %d MultiMeshes" % before.size())
    TestHelper.assert_true(written <= 4, "%d of %d written again" % [written, before.size()])
    _cleanup(renderer)


func test_a_smaller_map_leaves_nothing_of_the_larger_one():
    _fill(60, 60)
    var renderer := _renderer()
    _draw(renderer)
    TestHelper.assert_eq(DrawnTiles.count(renderer), 7200, "fixture: the larger map")
    for key: String in _ts._cells.keys():
        _ts.cell_changed.emit(key, {})
    _fill(20, 25)
    _draw(renderer)
    TestHelper.assert_eq(DrawnTiles.by_cell(renderer).size(), 1000, "only the smaller map")
    renderer.clear_all()
    TestHelper.assert_eq(DrawnTiles.count(renderer), 0, "nothing after clear_all")
    TestHelper.assert_eq(renderer._instances.size(), 0, "nor in the RenderingServer")
    _cleanup(renderer)


# The other tests call draw_changes() themselves. All tests share one frame, so what
# happens at its end is checked there; an error in it fails the run.
func test_changes_are_drawn_at_the_end_of_the_frame():
    var renderer := _renderer()
    # Lets go of the map, which the tests until then change all the time.
    renderer._exit_tree()
    renderer._on_cell_changed("50,50", {})
    TestHelper.assert_eq(renderer._changed_chunks.size(), 1, "waits for the end of the frame")
    _check_drawn.call_deferred(renderer)


static func _check_drawn(renderer: Node) -> void:
    var waiting: int = renderer._changed_chunks.size()
    renderer.free()
    assert(waiting == 0, "changed terrain chunks were not drawn at the end of the frame")


func test_a_cell_without_art_shows_the_placeholder():
    _fill(10, 10)
    var renderer := _renderer()
    var cell := Vector2i(9, 9)
    _ts._cells[CellUtil.cell_key_str(cell)]["object_id"] = "no_such_family"
    _draw(renderer)
    var tiles := DrawnTiles.by_cell(renderer)
    TestHelper.assert_eq(tiles[cell]["kind"], RENDERER.PLACEHOLDER, "placeholder")
    TestHelper.assert_eq(tiles.size(), 200, "one tile per cell")
    _ts.compute_and_emit_cell(cell)
    _draw(renderer)
    TestHelper.assert_eq(DrawnTiles.by_cell(renderer)[cell]["kind"], "clear01", "has art again")
    _cleanup(renderer)
