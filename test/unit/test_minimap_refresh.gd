extends Node

# A refresh of the minimap shows shroud, fog and entities as they are now, but looks only
# at the cells that changed (#703).

const MINIMAP_SCENE: PackedScene = preload("res://scenes/ui/Minimap.tscn")
const ALLY: int = 7
const DOT := Color(0.9, 0.1, 0.8)

var _ts: Node = null
var _saved: Dictionary = {}
var _nodes: Array[Node] = []


func _setup(size: Vector2i) -> Minimap:
    var rules := GlobalRules.get_current()
    _saved = {
        "shroud": rules.shroud_enabled,
        "fog": rules.fog_of_war,
        "insets":
        Vector4i(
            BoundsSystem.left_inset,
            BoundsSystem.right_inset,
            BoundsSystem.top_inset,
            BoundsSystem.bottom_inset
        ),
    }
    rules.shroud_enabled = true
    rules.fog_of_war = true
    PlayerManager.get_player_data(ALLY).team_id = 99
    _new_map(size)
    var minimap := MINIMAP_SCENE.instantiate() as Minimap
    _add(minimap)
    minimap._radar_online = true
    minimap._bake_terrain()
    return minimap


func _new_map(size: Vector2i) -> void:
    _ts.clear()
    _ts.init_grid(size.x, size.y)
    _set_insets(Vector4i(2, 1, 1, 3))
    for x in range(size.x / 2, size.x):
        _ts.set_land_type(Vector2i(x, size.y), "sand")


func _set_insets(insets: Vector4i) -> void:
    BoundsSystem.left_inset = insets.x
    BoundsSystem.right_inset = insets.y
    BoundsSystem.top_inset = insets.z
    BoundsSystem.bottom_inset = insets.w


func _add(node: Node) -> void:
    (Engine.get_main_loop() as SceneTree).root.add_child(node)
    _nodes.append(node)


func _teardown() -> void:
    for node in _nodes:
        if is_instance_valid(node):
            node.free()
    _nodes.clear()
    var rules := GlobalRules.get_current()
    rules.shroud_enabled = _saved["shroud"]
    rules.fog_of_war = _saved["fog"]
    _set_insets(_saved["insets"])
    PlayerManager._players.erase(ALLY)
    _ts.clear()
    _ts.init_grid(50, 50)


func _local() -> int:
    return PlayerManager.get_local_player_id()


func _reveal(center: Vector2i, radius: int = 3, player: int = _local()) -> int:
    return ShroudSystem.register_revealer(player, center, radius, 9.0, false)


func _shown(minimap: Minimap, cell: Vector2i) -> Color:
    var at := Minimap.cell_to_index(cell, minimap._grid_size.x) * 4
    var texels := minimap._working
    return Color8(texels[at], texels[at + 1], texels[at + 2], texels[at + 3])


func _is_color(a: Color, b: Color) -> bool:
    return absf(a.r - b.r) < 0.01 and absf(a.g - b.g) < 0.01 and absf(a.b - b.b) < 0.01


## Compares every cell with the rules of the shroud: black, dimmed or full. Returns how
## many cells are black, dimmed and full.
func _assert_picture(minimap: Minimap, what: String) -> Array[int]:
    var rules := GlobalRules.get_current()
    var counts: Array[int] = [0, 0, 0]
    var wrong := 0
    for x in minimap._grid_size.x:
        for y in minimap._grid_size.y:
            var cell := Vector2i(x, y)
            var expected := Color.BLACK
            if BoundsSystem.is_in_play_area(cell):
                var land: String = _ts.get_painted_land_type(cell)
                expected = rules.get_land_type(land if land else "clear").color
                var explored := ShroudSystem.is_explored(_local(), cell)
                var kind := 2
                if not explored and rules.shroud_enabled:
                    expected = Color.BLACK
                    kind = 0
                elif explored and rules.fog_of_war and not ShroudSystem.is_visible(_local(), cell):
                    expected = expected.darkened(1.0 - Minimap.FOG_DIM)
                    kind = 1
                counts[kind] += 1
            if not _is_color(_shown(minimap, cell), expected):
                wrong += 1
    TestHelper.assert_eq(minimap._grid_size, CellUtil.get_diamond_extent(_ts.grid_cells), what)
    TestHelper.assert_eq(wrong, 0, "%s: cells with a wrong colour" % what)
    return counts


func test_refresh_follows_shroud_and_fog_on_every_map_shape():
    for size: Vector2i in [Vector2i(16, 16), Vector2i(30, 11), Vector2i(9, 26), Vector2i(13, 8)]:
        var minimap := _setup(size)
        var middle := Vector2i.ONE * ((size.x + size.y) / 2)
        minimap._refresh()
        var counts := _assert_picture(minimap, "%s unexplored" % size)
        TestHelper.assert_true(counts[0] > 0 and counts[1] + counts[2] == 0, "all black")
        var key := _reveal(middle)
        _reveal(middle + Vector2i(1, 2))
        # No tick of the shroud between the change and the refresh.
        minimap._refresh()
        counts = _assert_picture(minimap, "%s revealed" % size)
        TestHelper.assert_true(counts[2] > 0 and counts[1] == 0, "some are visible")
        ShroudSystem.unregister_revealer(_local(), key)
        # Announced by the tick instead.
        ShroudSystem.resolve_dirty()
        minimap._refresh()
        counts = _assert_picture(minimap, "%s left" % size)
        TestHelper.assert_true(counts.min() > 0, "shroud, fog and visible: %s" % [counts])
        ShroudSystem.cover_shroud(_local())
        minimap._refresh()
        TestHelper.assert_eq(
            _assert_picture(minimap, "%s covered" % size)[1], 0, "no fog after covering"
        )
        _teardown()


func test_shroud_and_fog_switched_during_the_game():
    var minimap := _setup(Vector2i(14, 10))
    var key := _reveal(Vector2i(12, 12))
    _reveal(Vector2i(13, 13), 2)
    ShroudSystem.unregister_revealer(_local(), key)
    var rules := GlobalRules.get_current()
    for toggles: Array in [[true, false], [false, true], [false, false], [true, true]]:
        rules.shroud_enabled = toggles[0]
        rules.fog_of_war = toggles[1]
        minimap._refresh()
        var counts := _assert_picture(minimap, "shroud, fog %s" % [toggles])
        TestHelper.assert_eq(counts[0] > 0, toggles[0], "black cells")
        TestHelper.assert_eq(counts[1] > 0, toggles[1], "dimmed cells")
        _reveal(Vector2i(10 + toggles.find(true), 11), 1)
        minimap._refresh()
        _assert_picture(minimap, "shroud, fog %s, more revealed" % [toggles])
    _teardown()


func test_what_an_ally_sees_shows_while_allied():
    var minimap := _setup(Vector2i(14, 10))
    var ally := PlayerManager.get_player_data(ALLY)
    ally.team_id = PlayerManager.get_player_data(_local()).team_id
    _new_map(Vector2i(14, 10))
    minimap._bake_terrain()
    _reveal(Vector2i(12, 12), 3, ALLY)
    minimap._refresh()
    TestHelper.assert_true(_assert_picture(minimap, "ally")[2] > 0, "sees with the ally")
    ally.team_id = 99
    minimap._refresh()
    var counts := _assert_picture(minimap, "no ally any more")
    TestHelper.assert_eq(counts[1] + counts[2], 0, "nothing explored")
    _teardown()


func test_a_refresh_leaves_unchanged_cells_alone():
    var minimap := _setup(Vector2i(14, 10))
    _reveal(Vector2i(12, 12))
    minimap._refresh()
    var far := Vector2i(12, 5)
    TestHelper.assert_true(BoundsSystem.is_in_play_area(far), "fixture: on the map")
    TestHelper.assert_eq(_shown(minimap, far), Color.BLACK, "fixture: shrouded")
    # A mark that painting every cell would wipe out.
    Minimap._write_rgba(
        minimap._ground, Minimap.cell_to_index(far, minimap._grid_size.x) * 4, Color.MAGENTA
    )
    _reveal(Vector2i(14, 14))
    ShroudSystem.resolve_dirty()
    minimap._refresh()
    TestHelper.assert_eq(_shown(minimap, far), Color.MAGENTA, "not painted again")
    TestHelper.assert_true(_shown(minimap, Vector2i(14, 14)).r > 0.0, "the new cell is")
    _teardown()


func test_a_new_map_starts_shrouded():
    var minimap := _setup(Vector2i(14, 10))
    _reveal(Vector2i(12, 12))
    minimap._refresh()
    _new_map(Vector2i(8, 21))
    # Changes between the new grid and its bake belong to the new map.
    _reveal(Vector2i(14, 14), 2)
    ShroudSystem.resolve_dirty()
    minimap._refresh()
    minimap._bake_terrain()
    TestHelper.assert_true(_assert_picture(minimap, "just baked")[0] > 0, "black cells")
    minimap._refresh()
    TestHelper.assert_true(_assert_picture(minimap, "new map")[2] > 0, "visible cells")
    _teardown()


func test_shroud_changes_while_the_radar_is_off_show_afterwards():
    var minimap := _setup(Vector2i(14, 10))
    minimap._set_radar_online(false)
    _reveal(Vector2i(12, 12))
    ShroudSystem.resolve_dirty()
    minimap._refresh()
    TestHelper.assert_eq(_shown(minimap, Vector2i(12, 12)), Color.BLACK, "no refresh while off")
    minimap._set_radar_online(true)
    TestHelper.assert_true(_assert_picture(minimap, "radar back")[2] > 0, "visible cells")
    _teardown()


func test_land_painted_under_shroud_and_fog():
    var minimap := _setup(Vector2i(14, 10))
    var fogged := Vector2i(12, 12)
    var key := _reveal(fogged)
    ShroudSystem.unregister_revealer(_local(), key)
    minimap._refresh()
    _ts.paint_land_type([fogged, Vector2i(12, 5)] as Array[Vector2i], "pavement")
    # Outside the map: no colour.
    _ts.set_land_type(Vector2i(-1, 3), "pavement")
    _ts.set_land_type(Vector2i.ZERO, "pavement")
    minimap._refresh()
    TestHelper.assert_eq(_ts.get_painted_land_type(fogged), "pavement", "fixture: painted")
    TestHelper.assert_true(_assert_picture(minimap, "painted")[1] > 0, "dimmed cells")
    _teardown()


## An entity of `foundation` cells whose first cell is `origin`.
func _entity(origin: Vector2i, foundation: Vector2i = Vector2i.ONE, color: Color = DOT) -> Node3D:
    var entity := Node3D.new()
    var art := ArtComponent.new()
    art.name = "ArtComponent"
    art.art_data = ArtData.new()
    art.art_data.color = color
    entity.add_child(art)
    if foundation != Vector2i.ONE:
        var part := FoundationComponent.new()
        part.name = "FoundationComponent"
        part.foundation = foundation
        entity.add_child(part)
    _add(entity)
    var last := CellUtil.cell_to_world(origin + foundation - Vector2i.ONE)
    entity.global_position = (CellUtil.cell_to_world(origin) + last) * 0.5
    entity.add_to_group("entities")
    return entity


func test_dots_follow_shroud_and_fog():
    var minimap := _setup(Vector2i(16, 16))
    var key := _reveal(Vector2i(16, 16))
    var unit := _entity(Vector2i(16, 16))
    var hidden := _entity(Vector2i(16, 24))
    minimap._refresh()
    TestHelper.assert_true(_is_color(_shown(minimap, Vector2i(16, 16)), DOT), "visible: full")
    TestHelper.assert_eq(_shown(minimap, Vector2i(16, 24)), Color.BLACK, "shroud: no dot")
    TestHelper.assert_eq(minimap._cell_targets.values(), [unit], "only the seen one is a target")
    ShroudSystem.unregister_revealer(_local(), key)
    minimap._refresh()
    var dimmed := DOT.darkened(1.0 - Minimap.FOG_DIM)
    TestHelper.assert_true(_is_color(_shown(minimap, Vector2i(16, 16)), dimmed), "fog: dimmed")
    unit.global_position = CellUtil.cell_to_world(Vector2i(17, 16))
    minimap._refresh()
    TestHelper.assert_true(_is_color(_shown(minimap, Vector2i(17, 16)), dimmed), "moved")
    var clear := GlobalRules.get_current().get_land_type("clear").color
    TestHelper.assert_true(
        _is_color(_shown(minimap, Vector2i(16, 16)), clear.darkened(1.0 - Minimap.FOG_DIM)),
        "the ground is back where it stood"
    )
    GlobalRules.get_current().shroud_enabled = false
    minimap._refresh()
    TestHelper.assert_true(_is_color(_shown(minimap, Vector2i(16, 24)), DOT), "no shroud: full")
    TestHelper.assert_eq(minimap._cell_targets.get(Vector2i(16, 24)), hidden, "and a target")
    _teardown()


func test_later_dots_cover_earlier_ones_and_clicks_find_them():
    var minimap := _setup(Vector2i(16, 16))
    _reveal(Vector2i(16, 16), 5)
    var building := _entity(Vector2i(15, 15), Vector2i(3, 2))
    var unit := _entity(Vector2i(16, 16), Vector2i.ONE, Color.CYAN)
    minimap._refresh()
    var building_cells := 0
    for x in range(14, 19):
        for y in range(14, 18):
            var cell := Vector2i(x, y)
            var expected: Node3D = null
            if Rect2i(15, 15, 3, 2).has_point(cell):
                expected = building
                building_cells += 1
            if cell == Vector2i(16, 16):
                expected = unit
            var pixel := Minimap.index_to_pixel(
                Vector2(cell) + Vector2(0.5, 0.5),
                minimap._map_cells,
                minimap._play_insets,
                minimap.size
            )
            TestHelper.assert_eq(minimap._pixel_to_cell(pixel), cell, "cell under the mouse")
            TestHelper.assert_eq(minimap._cell_targets.get(cell), expected, "entity on %s" % cell)
            if expected != null:
                var color := Color.CYAN if expected == unit else DOT
                TestHelper.assert_true(_is_color(_shown(minimap, cell), color), "dot %s" % cell)
    TestHelper.assert_eq(building_cells, 6, "fixture: the whole building was looked at")
    _teardown()


## The HUD of the old match leaves the tree after the new map was loaded and before the bake
## that the new map has asked for.
func test_a_removed_minimap_ignores_its_pending_bake():
    var minimap := _setup(Vector2i(14, 10))
    _new_map(Vector2i(8, 21))
    TestHelper.assert_true(minimap._terrain_pending, "fixture: a bake is pending")
    minimap.get_parent().remove_child(minimap)
    minimap._bake_terrain()
    TestHelper.assert_eq(
        minimap._map_cells, Vector2i(14, 10), "nothing is baked for a HUD that is gone"
    )
    _teardown()


func test_click_on_the_dot_of_an_entity_that_is_gone():
    var minimap := _setup(Vector2i(16, 16))
    var cell := Vector2i(16, 16)
    _reveal(cell)
    var unit := _entity(cell)
    minimap._refresh()
    TestHelper.assert_eq(minimap._cell_targets.get(cell), unit, "fixture: the unit is a target")
    var pivot := Node3D.new()
    _add(pivot)
    var old_pivot: Node3D = BoundsSystem.camera_pivot
    BoundsSystem.camera_pivot = pivot
    unit.free()
    var aside := CellUtil.cell_to_world(Vector2i(14, 17))
    pivot.global_position = aside
    minimap._handle_click(cell)
    var expected := CellUtil.cell_to_world(cell)
    TestHelper.assert_true(expected.distance_to(aside) > 1.0, "fixture: the camera is elsewhere")
    TestHelper.assert_eq(
        Vector2(pivot.global_position.x, pivot.global_position.z),
        Vector2(expected.x, expected.z),
        "the click moves the camera as on empty ground"
    )
    BoundsSystem.camera_pivot = old_pivot
    _teardown()
