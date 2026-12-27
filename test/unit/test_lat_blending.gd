extends Node

# The mask between LATs. The shares come from the shader's own source (see
# LatShaderRunner), fed with the cell texture that LatGround makes from the terrain.

const GRID := Vector2i(8, 8)
const LATS: Array[String] = ["clear", "rough", "sand", "pavement", "green", "crystal", "mold"]
## An edge ends before this distance from the border of the cells, on both sides.
const EDGE_REACH := 0.25
## Sample positions inside a cell for the pictures: just past the edges and in the middle.
const SAMPLES: Array[float] = [EDGE_REACH, 0.5, 1.0 - EDGE_REACH]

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
                    row += "#" if share == 1.0 else ("." if share == 0.0 else "+")
            rows.append(row)
    return "\n" + "\n".join(rows)


func _assert_picture(patches: Array, id: String, from: Vector2i, rows: Array, msg: String) -> void:
    _paint(patches)
    var to := from + Vector2i(String(rows[0]).length(), rows.size()) / 3 - Vector2i.ONE
    TestHelper.assert_eq(_picture(id, from, to), "\n" + "\n".join(PackedStringArray(rows)), msg)


func test_single_cell_fills_its_cell():
    _assert_picture(
        [["pavement", [7, 7]]],
        "pavement",
        Vector2i(6, 6),
        [
            ".........",
            ".........",
            ".........",
            "...###...",
            "...###...",
            "...###...",
            ".........",
            ".........",
            ".........",
        ],
        "single cell",
    )


func test_line_is_as_wide_as_its_cells():
    _assert_picture(
        [["pavement", [6, 7], [7, 7], [8, 7]]],
        "pavement",
        Vector2i(5, 6),
        [
            "...............",
            "...............",
            "...............",
            "...#########...",
            "...#########...",
            "...#########...",
            "...............",
            "...............",
            "...............",
        ],
        "line of one cell",
    )


func test_l_shape_leaves_its_inner_corner_free():
    _assert_picture(
        [["pavement", [7, 7], [7, 8], [8, 8]]],
        "pavement",
        Vector2i(7, 7),
        [
            "###...",
            "###...",
            "###...",
            "######",
            "######",
            "######",
        ],
        "L shape",
    )


func test_filled_block_has_no_edges_inside():
    _assert_picture(
        [_rect("pavement", Vector2i(6, 6), Vector2i(7, 7))],
        "pavement",
        Vector2i(5, 5),
        [
            "............",
            "............",
            "............",
            "...######...",
            "...######...",
            "...######...",
            "...######...",
            "...######...",
            "...######...",
            "............",
            "............",
            "............",
        ],
        "filled block",
    )


func test_diagonal_contact_leaves_the_other_two_cells_full():
    _assert_picture(
        [["pavement", [7, 7], [8, 8]]],
        "pavement",
        Vector2i(7, 7),
        [
            "###...",
            "###...",
            "###...",
            "...###",
            "...###",
            "...###",
        ],
        "diagonal contact",
    )


func test_map_border_has_no_edge():
    # Cell (3, 4) of an 8x8 map: nothing above it and to its left.
    TestHelper.assert_true(CellUtil.is_in_diamond(Vector2i(3, 4), GRID), "fixture: on the map")
    TestHelper.assert_true(not CellUtil.is_in_diamond(Vector2i(2, 4), GRID), "fixture: border")
    TestHelper.assert_true(not CellUtil.is_in_diamond(Vector2i(3, 3), GRID), "fixture: border")
    _paint([["pavement", [3, 4]]])
    var runner := _runner()
    for i in 30:
        var along := i / 40.0
        for point: Vector2 in [Vector2(3.001, 4 + along), Vector2(3 + along, 4.001)]:
            TestHelper.assert_eq(runner.share(point, "pavement"), 1.0, "full at %s" % point)
    TestHelper.assert_true(_mean_share(runner, "pavement", 4.0, 4.3, 4.7) < 0.9, "edge to clear")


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


## Mean share of a LAT on the line x = `x` between two values of y.
func _mean_share(
    runner: LatShaderRunner, id: String, x: float, from: float, to: float, count: int = 100
) -> float:
    var sum := 0.0
    for i in count:
        sum += runner.share(Vector2(x, lerpf(from, to, i / float(count))), id)
    return sum / count


func test_a_patch_looks_as_large_as_its_cells():
    # The edge lies on the border of the cells: what it takes from a cell it gives back
    # outside. Single cells and strips are where a patch looked too small.
    _ts.clear()
    _ts.init_grid(16, 16)
    var singles: Array[Vector2i] = []
    for x in range(9, 22, 3):
        for y in range(9, 16, 3):
            singles.append(Vector2i(x, y))
    var strip: Array[Vector2i] = []
    for x in range(9, 21):
        strip.append(Vector2i(x, 19))
    _ts.paint_land_type(singles, "pavement")
    TestHelper.assert_eq(_ts.paint_land_type(strip, "sand").size(), 12, "fixture: strip placed")
    var runner := _runner()
    var area := 0.0
    for cell in singles:
        for i in 30:
            for j in 30:
                var point := Vector2(cell) + Vector2(i + 0.5, j + 0.5) / 15.0 - Vector2.ONE * 0.5
                area += runner.share(point, "pavement") / 225.0
    area /= singles.size()
    TestHelper.assert_true(absf(area - 1.0) < 0.05, "a single cell covers %f cells" % area)
    var width := 0.0
    for i in 400:
        for j in 30:
            width += runner.share(Vector2(10 + i / 40.0, 18.5 + (j + 0.5) / 15.0), "sand") / 6000.0
    TestHelper.assert_true(absf(width - 1.0) < 0.05, "a strip is %f cells wide" % width)


func test_the_edge_reaches_equally_far_to_both_sides():
    _ts.clear()
    _ts.init_grid(16, 16)
    var cells: Array[Vector2i] = []
    for x in range(12, 16):
        for y in range(8, 24):
            cells.append(Vector2i(x, y))
    TestHelper.assert_eq(_ts.paint_land_type(cells, "pavement").size(), 64, "fixture: placed")
    var runner := _runner()
    for distance: float in [0.0, 0.05, 0.1, 0.15]:
        var inside := _mean_share(runner, "pavement", 12 + distance, 9, 23, 600)
        var outside := _mean_share(runner, "pavement", 12 - distance, 9, 23, 600)
        TestHelper.assert_true(
            absf(inside + outside - 1.0) < 0.06,
            "at %f: %f inside, %f outside" % [distance, inside, outside]
        )
    var spilled := _mean_share(runner, "pavement", 11.95, 9, 23, 600)
    TestHelper.assert_true(spilled > 0.1, "the lower cell draws its part: %f" % spilled)


func test_the_cell_on_top_decides_the_course_of_the_edge():
    # The course depends on the place on the map and on who lies on top, not on the LATs.
    var course: Array[Array] = []
    for pair: Array in [["pavement", "green"], ["green", "pavement"], ["clear", "sand"]]:
        _paint([_rect(pair[1], Vector2i(6, 6), Vector2i(8, 8)), [pair[0], [7, 7]]])
        var runner := _runner()
        var row: Array = []
        for i in 40:
            for x: float in [6.92, 7.0, 7.08]:
                row.append(runner.share(Vector2(x, 7 + i / 40.0), pair[0]))
        course.append(row)
    TestHelper.assert_true(course[0].max() > 0.9 and course[0].min() < 0.1, "fixture: an edge")
    TestHelper.assert_eq(course[1], course[0], "green on pavement as pavement on green")
    TestHelper.assert_eq(course[2], course[0], "clear on top as well")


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


func test_shares_add_up_and_come_from_cells_nearby():
    var random := RandomNumberGenerator.new()
    random.seed = 7
    _paint([])
    for x in range(5, 11):
        for y in range(5, 11):
            _ts.set_land_type(Vector2i(x, y), LATS[random.randi() % 7], random.randi() % 5)
    var runner := _runner()
    var spilled := 0
    for i in 1500:
        var point := Vector2(random.randf_range(5, 11), random.randf_range(5, 11))
        var own: String = _ts.get_land_type(Vector2i(point))
        var sum := 0.0
        var shares := runner.shares(point)
        for id in shares:
            sum += shares[id]
            if id == own:
                continue
            spilled += 1
            var near := false
            for side: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.DOWN, Vector2.ONE]:
                var at := point + (side * 2.0 - Vector2.ONE) * EDGE_REACH
                near = near or _ts.get_land_type(Vector2i(at)) == id
            TestHelper.assert_true(near, "%s at %s comes from too far away" % [id, point])
        TestHelper.assert_true(absf(sum - 1.0) < 0.0001, "shares add up to 1 at %s" % point)
    TestHelper.assert_true(spilled > 300, "fixture: LATs blend at many points: %d" % spilled)


func test_four_lats_around_one_corner_blend_without_a_seam():
    # Once round the corner, for every order of the four layers: the shares never jump.
    var around: Array[Vector2i] = [Vector2i(6, 6), Vector2i(7, 6), Vector2i(6, 7), Vector2i(7, 7)]
    var ids: Array[String] = ["sand", "green", "pavement", "crystal"]
    var orders := 0
    for order in 256:
        var layers: Array[int] = [order & 3, order >> 2 & 3, order >> 4 & 3, order >> 6]
        if not (0 in layers and 1 in layers and 2 in layers and 3 in layers):
            continue
        orders += 1
        _paint([])
        for i in 4:
            _ts.set_land_type(around[i], ids[i], layers[i] + 1)
        var runner := _runner()
        for radius: float in [0.01, 0.1]:
            var before := runner.shares(Vector2(7 + radius, 7))
            var seen: Dictionary[String, bool] = {}
            for step in range(1, 361):
                var direction := Vector2.from_angle(TAU * step / 360)
                var shares := runner.shares(Vector2(7, 7) + direction * radius)
                for id in ids:
                    var jump := absf(shares.get(id, 0.0) - before.get(id, 0.0))
                    if jump > 0.05:
                        TestHelper.assert_true(false, "%s jumps by %f, %s" % [id, jump, layers])
                    if shares.get(id, 0.0) > 0.0:
                        seen[id] = true
                before = shares
            TestHelper.assert_true(seen.size() >= 3, "several LATs show at %f: %s" % [radius, seen])
    TestHelper.assert_eq(orders, 24, "every order of four layers")


func test_edge_is_ragged_and_not_repeated():
    _paint([_rect("pavement", Vector2i(5, 7), Vector2i(9, 7))])
    var runner := _runner()
    var profile: Array[Array] = []
    for x in range(6, 9):
        var row: Array = []
        for i in 20:
            row.append(snappedf(runner.share(Vector2(x + i / 20.0, 7.0), "pavement"), 0.01))
        profile.append(row)
        TestHelper.assert_true(row.max() - row.min() > 0.3, "the edge wanders in cell %d" % x)
    TestHelper.assert_true(profile[0] != profile[1], "neighbouring cells differ")
    TestHelper.assert_true(profile[1] != profile[2], "neighbouring cells differ")


func test_pavement_joins_a_road_without_an_edge():
    _paint([])
    _ts.set_land_type(Vector2i(6, 7), "sand")
    _ts.paint_land_type([Vector2i(7, 7)] as Array[Vector2i], "pavement")
    var to_sand := _mean_share(_runner(), "pavement", 7.02, 7.25, 7.75)
    TestHelper.assert_true(to_sand < 0.9, "fixture: edge to sand, %f" % to_sand)
    _paint([])
    _ts.set_land_type(Vector2i(6, 7), "road")
    _ts.paint_land_type([Vector2i(7, 7)] as Array[Vector2i], "pavement")
    var runner := _runner()
    TestHelper.assert_eq(
        _mean_share(runner, "pavement", 7.001, 7.25, 7.75), 1.0, "no edge to the road"
    )
    TestHelper.assert_eq(_mean_share(runner, "road", 6.999, 7.25, 7.75), 1.0, "the road stays full")
    TestHelper.assert_true(
        _mean_share(runner, "pavement", 7.98, 7.25, 7.75) < 0.9, "but one to the clear"
    )


func test_order_is_the_priority_when_no_layer_is_known():
    # Same cells once without layers and once with sand below pavement: the same edge.
    _paint([])
    _ts.set_land_type(Vector2i(7, 7), "sand")
    _ts.set_land_type(Vector2i(8, 7), "pavement")
    var unknown := _picture_row(_runner())
    _ts.set_land_type(Vector2i(7, 7), "sand", 1)
    _ts.set_land_type(Vector2i(8, 7), "pavement", 2)
    TestHelper.assert_eq(unknown, _picture_row(_runner()), "pavement lies on top of sand")
    _ts.set_land_type(Vector2i(7, 7), "sand", 3)
    TestHelper.assert_true(unknown != _picture_row(_runner()), "fixture: the order matters")


## Shares of pavement along the border between the cells (7, 7) and (8, 7).
func _picture_row(runner: LatShaderRunner) -> Array[float]:
    var row: Array[float] = []
    for i in 30:
        row.append(runner.share(Vector2(8.0, 7.2 + i / 50.0), "pavement"))
    return row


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
    var near := Rect2(7, 7, 1, 1).grow(EDGE_REACH)
    var spilled := 0
    for i in 100:
        for j in 100:
            var point := Vector2(5 + i / 20.0, 5 + j / 20.0)
            var same := after.shares(point) == before.shares(point)
            if not near.has_point(point):
                TestHelper.assert_true(same, "unchanged at %s" % point)
            elif not same and Vector2i(point) != Vector2i(7, 7):
                spilled += 1
    TestHelper.assert_true(spilled > 0, "the neighbours draw their part of the edge")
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
    var share := _mean_share(runner, "ash", 7.0, 7.25, 7.75)
    TestHelper.assert_true(share > 0.1 and share < 0.9, "blends with green: %f" % share)
    _paint([["ash", [7, 7]], ["pavement", [8, 7]]])
    runner = _runner()
    share = _mean_share(runner, "ash", 8.0, 7.25, 7.75)
    TestHelper.assert_true(share > 0.1 and share < 0.9, "blends with pavement: %f" % share)
    TestHelper.assert_eq(_mean_share(runner, "clear", 8.0, 7.25, 7.75), 0.0, "and nothing else")
    rules.land_types.erase("ash")
    _paint([])
