extends Node

# The mask between LATs. The shares come from the shader's own source (see
# LatShaderRunner), fed with the cell texture that LatGround makes from the terrain.

const GRID := Vector2i(8, 8)
const LATS: Array[String] = ["clear", "rough", "sand", "pavement", "green", "crystal", "mold"]
## Sample positions inside a cell for the pictures: at both borders and in the middle.
const SAMPLES: Array[float] = [0.02, 0.5, 0.98]

var _ts: Node = null


## A fresh map, all clear, with the patches painted one after the other:
## [land type id, [x, y], [x, y], ...].
func _paint(patches: Array) -> void:
    _ts.clear()
    _ts.init_grid(GRID.x, GRID.y)
    for patch: Array in patches:
        var cells: Array[Vector2i] = []
        for i in range(1, patch.size()):
            cells.append(Vector2i(patch[i][0], patch[i][1]))
        var placed: Array[Vector2i] = _ts.paint_land_type(cells, patch[0])
        TestHelper.assert_eq(placed.size(), cells.size(), "fixture: all cells take %s" % patch[0])


func _rect(id: String, from: Vector2i, to: Vector2i) -> Array:
    var patch: Array = [id]
    for x in range(from.x, to.x + 1):
        for y in range(from.y, to.y + 1):
            patch.append([x, y])
    return patch


func _runner() -> LatShaderRunner:
    var ground := LatGround.new()
    ground.reload()
    return LatShaderRunner.new(ground, GlobalRules.get_current().land_types.keys())


## Picture of one LAT over the cells from..to, three samples per cell and axis:
## "#" full, "." none, "+" in between.
func _picture(id: String, from: Vector2i, to: Vector2i) -> String:
    var runner := _runner()
    var rows := PackedStringArray()
    for y in range(from.y, to.y + 1):
        for sy in SAMPLES:
            var row := ""
            for x in range(from.x, to.x + 1):
                for sx in SAMPLES:
                    var share := runner.share(Vector2(x + sx, y + sy), id)
                    row += "#" if share > 0.99 else ("." if share < 0.1 else "+")
            rows.append(row)
    return "\n" + "\n".join(rows)


func _assert_picture(patches: Array, id: String, from: Vector2i, rows: Array, msg: String) -> void:
    _paint(patches)
    var to := from + Vector2i(String(rows[0]).length(), rows.size()) / 3 - Vector2i.ONE
    TestHelper.assert_eq(_picture(id, from, to), "\n" + "\n".join(PackedStringArray(rows)), msg)


func test_single_cell_is_white_in_a_black_ring():
    _assert_picture(
        [["pavement", [7, 7]]],
        "pavement",
        Vector2i(6, 6),
        [
            ".........",
            ".........",
            ".........",
            ".........",
            "....#....",
            ".........",
            ".........",
            ".........",
            ".........",
        ],
        "single cell",
    )


func test_line_keeps_a_solid_middle():
    _assert_picture(
        [["pavement", [6, 7], [7, 7], [8, 7]]],
        "pavement",
        Vector2i(6, 7),
        [
            ".........",
            ".#######.",
            ".........",
        ],
        "line of one cell",
    )


func test_l_shape_has_a_notch_in_the_inner_corner():
    _assert_picture(
        [["pavement", [7, 7], [7, 8], [8, 8]]],
        "pavement",
        Vector2i(7, 7),
        [
            "......",
            ".#....",
            ".#....",
            ".#....",
            ".####.",
            "......",
        ],
        "L shape",
    )


func test_filled_block_has_edges_only_outside():
    _assert_picture(
        [_rect("pavement", Vector2i(6, 6), Vector2i(7, 7))],
        "pavement",
        Vector2i(6, 6),
        [
            "......",
            ".####.",
            ".####.",
            ".####.",
            ".####.",
            "......",
        ],
        "filled block",
    )


func test_diagonal_contact_does_not_connect():
    _assert_picture(
        [["pavement", [7, 7], [8, 8]]],
        "pavement",
        Vector2i(7, 7),
        [
            "......",
            ".#....",
            "......",
            "......",
            "....#.",
            "......",
        ],
        "diagonal contact",
    )


func test_map_border_has_no_edge():
    # Cell (3, 4) of an 8x8 map: nothing above it and to its left.
    TestHelper.assert_true(CellUtil.is_in_diamond(Vector2i(3, 4), GRID), "fixture: on the map")
    TestHelper.assert_true(not CellUtil.is_in_diamond(Vector2i(2, 4), GRID), "fixture: border")
    TestHelper.assert_true(not CellUtil.is_in_diamond(Vector2i(3, 3), GRID), "fixture: border")
    _assert_picture(
        [["pavement", [3, 4]]],
        "pavement",
        Vector2i(3, 4),
        [
            "##.",
            "##.",
            "...",
        ],
        "map border",
    )


func test_pavement_on_green_shows_no_clear():
    _paint([_rect("green", Vector2i(5, 5), Vector2i(9, 9)), ["pavement", [7, 7]]])
    var runner := _runner()
    var mixed := 0
    for i in 60:
        for j in 60:
            var shares := runner.shares(Vector2(6 + i / 20.0, 6 + j / 20.0))
            TestHelper.assert_eq(shares.get("clear", 0.0), 0.0, "no clear in between")
            if shares.get("pavement", 0.0) > 0.1 and shares.get("green", 0.0) > 0.1:
                mixed += 1
    TestHelper.assert_true(mixed > 20, "pavement and green blend with each other")
    TestHelper.assert_eq(runner.share(Vector2(6.99, 7.5), "green"), 1.0, "the green stays full")


func test_the_cell_on_top_holds_the_edge():
    var inside := Vector2(7.02, 7.5)
    var outside := Vector2(6.98, 7.5)
    _paint([_rect("green", Vector2i(6, 6), Vector2i(8, 8)), ["pavement", [7, 7]]])
    var runner := _runner()
    TestHelper.assert_true(runner.share(inside, "green") > 0.9, "pavement cell fades to green")
    TestHelper.assert_eq(runner.share(outside, "green"), 1.0, "green cell stays full")
    _paint([_rect("pavement", Vector2i(6, 6), Vector2i(8, 8)), ["green", [7, 7]]])
    runner = _runner()
    TestHelper.assert_true(runner.share(inside, "pavement") > 0.9, "green cell fades to pavement")
    TestHelper.assert_eq(runner.share(outside, "pavement"), 1.0, "pavement cell stays full")
    _paint([_rect("pavement", Vector2i(6, 6), Vector2i(8, 8)), ["clear", [7, 7]]])
    runner = _runner()
    TestHelper.assert_true(runner.share(inside, "pavement") > 0.9, "clear on top fades as well")
    TestHelper.assert_eq(runner.share(Vector2(7.5, 7.5), "clear"), 1.0, "and has a full middle")


func test_growing_a_patch_leaves_no_edge_inside():
    # The second pavement cell comes later and after a sand cell, so it has another layer.
    _paint([["pavement", [6, 7]], ["sand", [7, 6]], ["pavement", [7, 7]]])
    TestHelper.assert_true(
        _ts.get_land_layer(Vector2i(6, 7)) != _ts.get_land_layer(Vector2i(7, 7)),
        "fixture: different layers"
    )
    var runner := _runner()
    for i in range(-40, 41):
        var point := Vector2(7 + i / 100.0, 7.5)
        TestHelper.assert_true(runner.share(point, "pavement") > 0.999, "solid at %s" % point)


func test_three_lats_with_three_layers_meet_in_one_corner():
    _paint(
        [
            _rect("sand", Vector2i(5, 5), Vector2i(9, 9)),
            _rect("green", Vector2i(7, 5), Vector2i(9, 9)),
            _rect("pavement", Vector2i(5, 7), Vector2i(7, 9)),
        ]
    )
    var layers: Array[int] = []
    for cell in [Vector2i(6, 6), Vector2i(8, 6), Vector2i(7, 7)]:
        layers.append(_ts.get_land_layer(cell))
    TestHelper.assert_true(
        layers[0] < layers[1] and layers[1] < layers[2], "fixture: three layers %s" % [layers]
    )
    var runner := _runner()
    var most := {"sand": 0.0, "green": 0.0, "pavement": 0.0}
    var together := 0
    for i in range(-30, 31):
        for j in range(-30, 31):
            var shares := runner.shares(Vector2(7 + i / 100.0, 7 + j / 100.0))
            for id: String in most:
                most[id] = maxf(most[id], shares.get(id, 0.0))
            if shares.size() == 3 and shares.values().min() > 0.02:
                together += 1
            TestHelper.assert_eq(shares.get("clear", 0.0), 0.0, "no clear at the corner")
    for id: String in most:
        TestHelper.assert_true(most[id] > 0.9, "%s shows at the corner" % id)
    TestHelper.assert_true(together > 0, "all three blend at one point")


func test_no_cell_border_shows_a_step():
    # Every LAT with random layers: both sides of every border have to agree, also where
    # four different LATs meet. Joined pairs are left out: they have no edge on purpose.
    var random := RandomNumberGenerator.new()
    random.seed = 588
    var blended := 0
    for round_index in 3:
        _paint([])
        for x in range(5, 11):
            for y in range(5, 11):
                var id := LATS[random.randi() % LATS.size()]
                _ts.set_land_type(Vector2i(x, y), id, random.randi() % 5)
        var runner := _runner()
        for line in range(6, 11):
            for step in 100:
                var along := 5.02 + step * 0.0579
                if absf(along - roundf(along)) < 0.02:
                    continue
                for swap in 2:
                    var a := Vector2(line - 1e-6, along)
                    var b := Vector2(line + 1e-6, along)
                    if swap == 1:
                        a = Vector2(a.y, a.x)
                        b = Vector2(b.y, b.x)
                    var sides := [runner.shares(a), runner.shares(b)]
                    for id in LATS:
                        var gap := absf(sides[0].get(id, 0.0) - sides[1].get(id, 0.0))
                        TestHelper.assert_true(gap < 0.002, "step of %f in %s at %s" % [gap, id, a])
                    if sides[0].size() > 1:
                        blended += 1
    TestHelper.assert_true(blended > 300, "borders with a blend were reached: %d" % blended)


func test_shares_add_up_and_never_spill_downwards():
    var random := RandomNumberGenerator.new()
    random.seed = 7
    _paint([])
    for x in range(5, 11):
        for y in range(5, 11):
            _ts.set_land_type(Vector2i(x, y), LATS[random.randi() % 7], random.randi() % 5)
    var runner := _runner()
    for i in 1500:
        var point := Vector2(random.randf_range(5, 11), random.randf_range(5, 11))
        var cell := Vector2i(point)
        var sum := 0.0
        var shares := runner.shares(point)
        for id in shares:
            sum += shares[id]
            if id == _ts.get_land_type(cell):
                continue
            var from_below := false
            for x in range(cell.x - 1, cell.x + 2):
                for y in range(cell.y - 1, cell.y + 2):
                    var other := Vector2i(x, y)
                    if (
                        _ts.get_land_type(other) == id
                        and _ts.get_land_layer(other) <= _ts.get_land_layer(cell)
                    ):
                        from_below = true
            TestHelper.assert_true(from_below, "%s spills down into %s" % [id, cell])
        TestHelper.assert_true(absf(sum - 1.0) < 0.0001, "shares add up to 1 at %s" % point)


func test_edge_is_ragged_and_not_repeated():
    _paint([_rect("pavement", Vector2i(5, 7), Vector2i(9, 7))])
    var runner := _runner()
    var profile: Array[Array] = []
    for x in range(6, 9):
        var row: Array = []
        for i in 20:
            row.append(snappedf(runner.share(Vector2(x + i / 20.0, 7.15), "pavement"), 0.01))
        profile.append(row)
        TestHelper.assert_true(row.max() - row.min() > 0.3, "the edge wanders in cell %d" % x)
    TestHelper.assert_true(profile[0] != profile[1], "neighbouring cells differ")
    TestHelper.assert_true(profile[1] != profile[2], "neighbouring cells differ")


func test_pavement_joins_a_road_without_an_edge():
    var beside := Vector2(7.02, 7.5)
    var under := Vector2(7.5, 7.98)
    _paint([])
    _ts.set_land_type(Vector2i(6, 7), "sand")
    _ts.paint_land_type([Vector2i(7, 7)] as Array[Vector2i], "pavement")
    TestHelper.assert_true(_runner().share(beside, "pavement") < 0.1, "fixture: edge to sand")
    _paint([])
    _ts.set_land_type(Vector2i(6, 7), "road")
    _ts.paint_land_type([Vector2i(7, 7)] as Array[Vector2i], "pavement")
    var runner := _runner()
    TestHelper.assert_eq(runner.share(beside, "pavement"), 1.0, "no edge to the road")
    TestHelper.assert_eq(runner.share(Vector2(6.98, 7.5), "road"), 1.0, "the road stays full")
    TestHelper.assert_true(runner.share(under, "pavement") < 0.1, "but one to the clear")


func test_order_is_the_priority_when_no_layer_is_known():
    _paint([])
    _ts.set_land_type(Vector2i(7, 7), "sand")
    _ts.set_land_type(Vector2i(8, 7), "pavement")
    var runner := _runner()
    TestHelper.assert_eq(runner.share(Vector2(7.98, 7.5), "sand"), 1.0, "sand lies below")
    TestHelper.assert_true(runner.share(Vector2(8.02, 7.5), "sand") > 0.9, "pavement on top")


func test_same_edges_after_saving_and_loading():
    var patches := [
        _rect("pavement", Vector2i(5, 5), Vector2i(8, 8)),
        ["green", [6, 6], [7, 6]],
        ["clear", [7, 7]],
        ["sand", [9, 7]],
    ]
    _paint(patches)
    var ground := LatGround.new()
    ground.reload()
    var before := ground.cell_image().get_data()
    var picture := _picture("pavement", Vector2i(5, 5), Vector2i(9, 9))
    TestHelper.assert_true("." in picture and "#" in picture, "fixture: the picture has edges")
    var path := "user://test_lat_layers.json"
    _ts.export_to_json(path)
    _ts.clear()
    _ts.import_from_json(path)
    DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
    ground.rebuild_cells()
    TestHelper.assert_true(ground.cell_image().get_data() == before, "same cell texture")
    TestHelper.assert_eq(
        _picture("pavement", Vector2i(5, 5), Vector2i(9, 9)), picture, "same picture"
    )


func test_changing_a_cell_changes_only_its_surroundings():
    _paint([_rect("green", Vector2i(5, 5), Vector2i(8, 8))])
    var ground := LatGround.new()
    ground.reload()
    var ids := GlobalRules.get_current().land_types.keys()
    var before := LatShaderRunner.new(ground, ids)
    var old_image := ground.cell_image()
    _ts.paint_land_type([Vector2i(7, 7)] as Array[Vector2i], "pavement")
    ground.update_cell(Vector2i(7, 7))
    var after := LatShaderRunner.new(ground, ids)
    var changed: Array[Vector2i] = []
    for x in old_image.get_width():
        for y in old_image.get_height():
            if old_image.get_pixel(x, y) != ground.cell_image().get_pixel(x, y):
                changed.append(Vector2i(x, y))
    TestHelper.assert_eq(changed, [Vector2i(7, 7)] as Array[Vector2i], "one texel changed")
    for x in range(5, 10):
        for y in range(5, 10):
            for sample in [Vector2(0.03, 0.4), Vector2(0.5, 0.5), Vector2(0.96, 0.9)]:
                var point: Vector2 = Vector2(x, y) + sample
                if Vector2i(x, y) != Vector2i(7, 7):
                    TestHelper.assert_eq(
                        after.shares(point), before.shares(point), "unchanged at %s" % point
                    )
    TestHelper.assert_eq(after.share(Vector2(7.5, 7.5), "pavement"), 1.0, "the cell changed")


func test_a_new_lat_as_data_only_blends_with_the_others():
    var rules := GlobalRules.get_current()
    var ash := LandType.new()
    ash.id = "ash"
    ash.is_lat = true
    ash.lat_priority = 2
    rules.land_types["ash"] = ash
    _paint([_rect("green", Vector2i(6, 6), Vector2i(8, 8)), ["ash", [7, 7]]])
    var runner := _runner()
    TestHelper.assert_eq(runner.share(Vector2(7.5, 7.5), "ash"), 1.0, "full in the middle")
    TestHelper.assert_true(runner.share(Vector2(7.02, 7.5), "green") > 0.9, "fades to green")
    _paint([["ash", [7, 7]], ["pavement", [8, 7]]])
    runner = _runner()
    TestHelper.assert_true(runner.share(Vector2(8.02, 7.5), "ash") > 0.9, "lies under pavement")
    rules.land_types.erase("ash")
    _paint([])
