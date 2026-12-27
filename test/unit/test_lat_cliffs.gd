extends Node

# LATs beside cliffs: no blending across the face, whole ground around its end. The
# cliffs are small terrain objects made here, not the shipped ones.

const SIDES: Array[Vector2i] = [Vector2i.RIGHT, Vector2i.DOWN]

var _ts: Node = null
var _changed: Array[Vector2i] = []


func _on_changed(cell: Vector2i) -> void:
    _changed.append(cell)


func _reset() -> void:
    _ts.clear()
    _ts.init_grid(8, 8)


## Stamps one object: corner heights [nw, ne, se, sw] per cell of the map.
func _stamp(corners: Dictionary[Vector2i, Array], id: String = "test_cliff") -> TerrainObject:
    var obj := TerrainObject.new()
    obj.id = id
    for cell in corners:
        obj.cells["%d,%d" % [cell.x, cell.y]] = {"corners": corners[cell], "land": ""}
    # Known to the catalog, because the renderer and a loaded map look it up.
    TerrainCatalog._objects[id] = obj
    _ts.stamp_terrain_object(obj, Vector2i.ZERO)
    return obj


## High ground in row 6 above low ground in row 7. From x = 8 on the low ground rises, and
## at x = 10 it has reached the high one: there the cliff ends.
func _stamp_ledge() -> void:
    var corners: Dictionary[Vector2i, Array] = {}
    for x in range(5, 12):
        corners[Vector2i(x, 6)] = [2, 2, 2, 2]
        var west := clampi(x - 8, 0, 2)
        var east := clampi(x - 7, 0, 2)
        corners[Vector2i(x, 7)] = [west, east, east, west]
    _stamp(corners)


func _paint_row(y: int, id: String) -> void:
    var cells: Array[Vector2i] = []
    for x in range(5, 12):
        cells.append(Vector2i(x, y))
    TestHelper.assert_eq(_ts.paint_land_type(cells, id).size(), 7, "fixture: %s placed" % id)


func _runner() -> LatShaderRunner:
    var ground := LatGround.new()
    ground.reload()
    return LatShaderRunner.new(ground, GlobalRules.get_current().land_types.keys())


## Points on both sides of the border y = 7 with a foreign LAT: x from..to.
func _mixed(runner: LatShaderRunner, from: float, to: float) -> int:
    var mixed := 0
    for i in 200:
        for y: float in [6.9, 6.999, 7.001, 7.1]:
            var other := "green" if y < 7.0 else "sand"
            if runner.share(Vector2(lerpf(from, to, i / 200.0), y), other) > 0.0:
                mixed += 1
    return mixed


func test_no_blending_across_a_cliff():
    _reset()
    _paint_row(6, "sand")
    _paint_row(7, "green")
    TestHelper.assert_true(_mixed(_runner(), 5, 9.7) > 200, "fixture: they blend without a cliff")
    _stamp_ledge()
    for x in range(5, 10):
        TestHelper.assert_true(
            _ts.has_cliff_towards(Vector2i(x, 6), Vector2i.DOWN), "cliff south of %d" % x
        )
    TestHelper.assert_eq(_mixed(_runner(), 5, 9.7), 0, "no sliver of the other side")


func test_both_layer_orders_stay_on_their_side():
    for order: Array in [[6, "sand", 7, "green"], [7, "green", 6, "sand"]]:
        _reset()
        _stamp_ledge()
        _paint_row(order[0], order[1])
        _paint_row(order[2], order[3])
        TestHelper.assert_eq(_mixed(_runner(), 5, 9.7), 0, "%s placed last" % order[3])


func test_ground_blends_again_where_the_cliff_ends():
    _reset()
    _stamp_ledge()
    _paint_row(6, "sand")
    _paint_row(7, "green")
    TestHelper.assert_true(
        not _ts.has_cliff_towards(Vector2i(10, 6), Vector2i.DOWN), "fixture: no cliff at 10"
    )
    var runner := _runner()
    TestHelper.assert_true(_mixed(runner, 10, 11) > 60, "the high and the risen ground blend")
    # Walk along the row on both sides, past the end of the cliff: no step where the cells
    # with a cliff meet those without.
    for y: float in [6.98, 7.02]:
        for i in 10:
            var x := 10.0
            var near := y + (i - 5) * 0.03
            var a := runner.shares(Vector2(x - 1e-6, near))
            var b := runner.shares(Vector2(x + 1e-6, near))
            for id: String in ["sand", "green"]:
                TestHelper.assert_true(
                    absf(a.get(id, 0.0) - b.get(id, 0.0)) < 0.001, "%s steps at %f" % [id, near]
                )


func test_slopes_and_ramps_keep_blending():
    _reset()
    _paint_row(6, "sand")
    _paint_row(7, "green")
    var flat := _mixed(_runner(), 5, 11)
    TestHelper.assert_true(flat > 200, "fixture: they blend")
    for i in 3:
        _ts.raise_cell(Vector2i(8, 6))
    TestHelper.assert_true(
        _ts.get_cell_max_height(Vector2i(8, 6)) > _ts.get_cell_min_height(Vector2i(8, 8)),
        "fixture: a hill"
    )
    TestHelper.assert_eq(_mixed(_runner(), 5, 11), flat, "same on the hill")
    # A ramp: one stamp whose cells go down step by step and meet along the whole border.
    var ramp: Dictionary[Vector2i, Array] = {}
    for x in range(5, 12):
        ramp[Vector2i(x, 6)] = [2, 2, 1, 1]
        ramp[Vector2i(x, 7)] = [1, 1, 0, 0]
    _reset()
    _stamp(ramp)
    _paint_row(6, "sand")
    _paint_row(7, "green")
    TestHelper.assert_eq(_mixed(_runner(), 5, 11), flat, "same on the ramp")


func test_ramp_beside_a_cliff():
    # The ramp goes down along x = 8. Its top cell still touches the high ground at one
    # corner, its lower cell nowhere.
    _reset()
    _stamp(
        {
            Vector2i(7, 6): [2, 2, 2, 2],
            Vector2i(7, 7): [2, 2, 2, 2],
            Vector2i(8, 6): [2, 2, 1, 1],
            Vector2i(8, 7): [1, 1, 0, 0],
        }
    )
    _ts.paint_land_type([Vector2i(7, 6), Vector2i(7, 7)] as Array[Vector2i], "sand")
    _ts.paint_land_type([Vector2i(8, 6), Vector2i(8, 7)] as Array[Vector2i], "pavement")
    for y in [6, 7]:
        TestHelper.assert_true(_ts.has_cliff_towards(Vector2i(7, y), Vector2i.RIGHT), "cliff")
    TestHelper.assert_true(not _ts.has_cliff_towards(Vector2i(8, 6), Vector2i.DOWN), "ramp")
    var runner := _runner()
    for i in 70:
        var y := 6.27 + i / 41.0
        TestHelper.assert_eq(runner.share(Vector2(7.99, y), "sand"), 1.0, "wall at %f" % y)
        TestHelper.assert_eq(runner.share(Vector2(8.01, y), "sand"), 0.0, "ramp at %f" % y)


func test_no_step_at_any_border_without_a_cliff():
    # Random LATs, layers and cliffs: beside a cliff and round its ends both sides of every
    # other border still agree, and across a cliff only the end of it is shared.
    var random := RandomNumberGenerator.new()
    random.seed = 588
    var lats: Array[String] = ["clear", "sand", "green", "crystal"]
    var borders := {true: 0, false: 0}
    for round_index in 4:
        _reset()
        var corners: Dictionary[Vector2i, Array] = {}
        for x in range(5, 11):
            for y in range(5, 11):
                # Now and then one corner is raised, so that cliffs begin and end anywhere.
                var heights: Array = [0, 0, 0, 0]
                if random.randf() < 0.4:
                    heights[random.randi() % 4] = 2
                corners[Vector2i(x, y)] = heights
        _stamp(corners)
        for cell in corners:
            _ts.set_land_type(cell, lats[random.randi() % 4], random.randi() % 5)
        var runner := _runner()
        for cell in corners:
            for side in SIDES:
                if not corners.has(cell + side):
                    continue
                var here: Array = corners[cell]
                var there: Array = corners[cell + side]
                var ends := [[1, 0], [2, 3]] if side == Vector2i.RIGHT else [[3, 0], [2, 1]]
                var cliff := false
                for pair: Array in ends:
                    cliff = cliff or here[pair[0]] != there[pair[1]]
                TestHelper.assert_eq(_ts.has_cliff_towards(cell, side), cliff, "at %s" % cell)
                borders[cliff] += 1
                if cliff:
                    continue
                var along := Vector2(side.y, side.x)
                for i in 40:
                    var point := Vector2(cell + side) + along * (i + 0.5) / 40.0
                    var a := runner.shares(point - Vector2(side) * 1e-6)
                    var b := runner.shares(point + Vector2(side) * 1e-6)
                    for id in lats:
                        var gap := absf(a.get(id, 0.0) - b.get(id, 0.0))
                        TestHelper.assert_true(gap < 0.002, "%s steps at %s" % [id, point])
    TestHelper.assert_true(borders[true] > 50 and borders[false] > 50, "both kinds: %s" % borders)


func test_cliff_at_the_border_of_the_map():
    # Cells (3, 4) and (3, 5) of an 8x8 map have nothing to the west of them.
    _reset()
    TestHelper.assert_true(not CellUtil.is_in_diamond(Vector2i(2, 4), Vector2i(8, 8)), "fixture")
    _stamp({Vector2i(3, 4): [2, 2, 2, 2], Vector2i(3, 5): [0, 0, 0, 0]})
    _ts.paint_land_type([Vector2i(3, 4)] as Array[Vector2i], "sand")
    _ts.paint_land_type([Vector2i(3, 5)] as Array[Vector2i], "green")
    TestHelper.assert_true(_ts.has_cliff_towards(Vector2i(3, 4), Vector2i.DOWN), "cliff")
    TestHelper.assert_true(
        not _ts.has_cliff_towards(Vector2i(3, 3), Vector2i.DOWN), "none towards the outside"
    )
    var runner := _runner()
    for i in 28:
        TestHelper.assert_eq(runner.share(Vector2(3 + i / 40.0, 4.99), "green"), 0.0, "high")
        TestHelper.assert_eq(runner.share(Vector2(3 + i / 40.0, 5.01), "sand"), 0.0, "low")


func test_cliffs_come_back_with_the_map():
    _reset()
    _stamp_ledge()
    _paint_row(6, "sand")
    _paint_row(7, "green")
    var ground := LatGround.new()
    ground.reload()
    var before := ground.cell_image().get_data()
    var path := "user://test_lat_cliffs.json"
    _ts.export_to_json(path)
    _reset()
    TestHelper.assert_true(not _ts.has_cliff_towards(Vector2i(6, 6), Vector2i.DOWN), "fixture")
    _ts.import_from_json(path)
    DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
    TestHelper.assert_true(_ts.has_cliff_towards(Vector2i(6, 6), Vector2i.DOWN), "cliff is back")
    ground.rebuild_cells()
    TestHelper.assert_true(ground.cell_image().get_data() == before, "same cell texture")


func test_stamping_and_unpinning_report_the_cells_they_change():
    _reset()
    _paint_row(6, "sand")
    _paint_row(7, "green")
    var ground := LatGround.new()
    ground.reload()
    _ts.cliffs_changed.connect(ground.update_cell)
    _ts.cliffs_changed.connect(_on_changed)
    _changed.clear()
    _stamp_ledge()
    TestHelper.assert_true(_changed.has(Vector2i(6, 6)), "stamp is reported")
    var ids := GlobalRules.get_current().land_types.keys()
    TestHelper.assert_eq(_mixed(LatShaderRunner.new(ground, ids), 5, 9.7), 0, "seen at once")
    var stamped := ground.cell_image().get_data()
    ground.rebuild_cells()
    TestHelper.assert_true(ground.cell_image().get_data() == stamped, "same as read anew")
    for x in range(5, 12):
        for y in [6, 7]:
            _ts.unpin_cell(Vector2i(x, y))
    TestHelper.assert_true(not _ts.has_cliff_towards(Vector2i(6, 6), Vector2i.DOWN), "gone")
    TestHelper.assert_true(_mixed(LatShaderRunner.new(ground, ids), 5, 9.7) > 200, "blend again")
    _ts.cliffs_changed.disconnect(ground.update_cell)
    _ts.cliffs_changed.disconnect(_on_changed)
    TerrainCatalog._objects.erase("test_cliff")
    _reset()
