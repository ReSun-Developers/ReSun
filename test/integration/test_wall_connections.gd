extends Node

# Walls join what stands beside them (#581). The shape of a wall is read from the
# meshes that are drawn: an arm of the test wall reaches one edge of its cell.

const WALL_MODEL := "res://__wall__.tscn"
const DAMAGED_MODEL := "res://__wall_damaged__.tscn"
const MAP := "user://test_wall_connections.json"
const CELL := Vector2i(40, 40)
const NORTH := Vector2i(0, -1)
const EAST := Vector2i(1, 0)
const SOUTH := Vector2i(0, 1)
const WEST := Vector2i(-1, 0)
## id -> art id, entity type, foundation, whether it blocks its cells.
const ENTITIES := {
    "T_WALL": ["T_WALL", EntityData.EntityType.BUILDING, Vector2i(1, 1), true],
    "T_WALL_OVERLAY": ["T_WALL", EntityData.EntityType.OVERLAY, Vector2i(1, 1), true],
    "T_OTHER_WALL": ["T_OTHER_WALL", EntityData.EntityType.BUILDING, Vector2i(1, 1), true],
    "T_GATE_X": ["T_GATE", EntityData.EntityType.BUILDING, Vector2i(3, 1), true],
    "T_GATE_Z": ["T_GATE", EntityData.EntityType.BUILDING, Vector2i(1, 3), true],
    "T_TOWER": ["T_TOWER", EntityData.EntityType.BUILDING, Vector2i(1, 1), true],
    "T_FLOOR": ["T_FLOOR", EntityData.EntityType.BUILDING, Vector2i(1, 1), false],
}
## Neighbours -> the node that shows with exactly these.
const EXACT := {"lone__0001": [], "corner__1000": [SOUTH, WEST]}


class FakeEditor:
    extends Node3D
    enum Tool { NONE, PLACE_ENTITY }
    var _painted_entities: Dictionary = {}
    var _active_tool: int = Tool.PLACE_ENTITY
    var _hovered_cell := Vector2i.ZERO
    var _player_start_tool: Node = null

    func _cell_origin_world_pos(cell: Vector2i, foundation: Vector2i) -> Vector3:
        return CellUtil.cell_origin_to_world(cell, foundation)


class FakeStartTool:
    extends Node

    func load_data(_data: Array) -> void:
        pass


var _ef: Node = null
var _bm: Node = null
var _root: Node3D = null
var _saved_rules: Array = []
var _saved_insets: Array = []
var _saved_buildings: Array = []
## Shipped entities that _use_shipped() replaced, by id.
var _shipped: Dictionary[String, EntityData] = {}


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


# --- Fixtures ----------------------------------------------------------------


## A wall model: an arm to each side, a piece for exactly one shape each, a part that
## always shows, and one whose name only looks like that of a piece.
func _wall_scene(prefix: String) -> PackedScene:
    var root := Node3D.new()
    var pieces := {
        "arm__aaaa": NORTH,
        "arm__cccc": EAST,
        "arm__f0f0": SOUTH,
        "arm__ff00": WEST,
        "lone__0001": Vector2i.ZERO,
        "corner__1000": Vector2i.ZERO,
        "core": Vector2i.ZERO,
        "Top__Beam": Vector2i.ZERO,
    }
    for piece: String in pieces:
        var mesh := MeshInstance3D.new()
        mesh.name = prefix + piece
        mesh.mesh = BoxMesh.new()
        mesh.position = Vector3(pieces[piece].x, 0, pieces[piece].y) * 0.75
        root.add_child(mesh)
        mesh.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _setup(fog := false) -> void:
    var rules := GlobalRules.get_current()
    _saved_rules = [rules.fog_of_war, rules.shroud_enabled]
    rules.fog_of_war = fog
    rules.shroud_enabled = fog
    _saved_insets = [
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset,
    ]
    BoundsSystem.left_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.x)
    BoundsSystem.right_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.y)
    BoundsSystem.top_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.z)
    BoundsSystem.bottom_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.w)
    TerrainSystem.init_grid(50, 50)
    PlayerManager._players.clear()
    PlayerManager._local_player_id = 0
    PlayerManager._init_defaults()
    _saved_buildings = _bm._buildings.duplicate()
    _bm._buildings.clear()
    BatchLoader._cache[WALL_MODEL] = _wall_scene("")
    BatchLoader._cache[DAMAGED_MODEL] = _wall_scene("damaged_")
    for id: String in ENTITIES:
        var art := ArtData.new()
        art.id = ENTITIES[id][0]
        if art.id == "T_WALL":
            art.model_path = WALL_MODEL
            art.damaged_model_path = DAMAGED_MODEL
            art.connects_to = ["T_WALL", "T_GATE", "T_TOWER"]
        var data := EntityData.new()
        data.id = id
        data.art_data = art
        data.entity_type = ENTITIES[id][1]
        data.foundation = ENTITIES[id][2]
        data.blocks_cells = ENTITIES[id][3]
        data.strength = 100
        data.owner = ["GDI"]
        _ef._entity_cache[id] = data
    _root = Node3D.new()
    _tree().root.add_child(_root)


func _teardown() -> void:
    _root.free()
    _root = null
    var depot := GhostDepot.get_instance()
    depot.release_all()
    for ghost in depot.get_children():
        ghost.free()
    for id: String in ENTITIES:
        _ef._entity_cache.erase(id)
    _ef._entity_cache.merge(_shipped, true)
    _shipped.clear()
    BatchLoader._cache.erase(WALL_MODEL)
    BatchLoader._cache.erase(DAMAGED_MODEL)
    _bm._buildings.assign(_saved_buildings)
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _saved_rules[0]
    rules.shroud_enabled = _saved_rules[1]
    BoundsSystem.left_inset = _saved_insets[0]
    BoundsSystem.right_inset = _saved_insets[1]
    BoundsSystem.top_inset = _saved_insets[2]
    BoundsSystem.bottom_inset = _saved_insets[3]
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    TerrainSystem.clear()
    if FileAccess.file_exists(MAP):
        DirAccess.remove_absolute(ProjectSettings.globalize_path(MAP))


## Gives shipped entities the test model, so that the shape their data leads to can be
## seen whatever art they ship with.
func _use_shipped(ids: Array) -> void:
    for id: String in ids:
        var data: EntityData = _ef.get_entity_data(id)
        _shipped[id] = data
        var art := ArtData.new()
        art.id = data.art_data.id
        art.connects_to = data.art_data.connects_to
        # Only what joins something needs pieces: a tower keeps its placeholder.
        if not art.connects_to.is_empty():
            art.model_path = WALL_MODEL
        var copy := data.duplicate() as EntityData
        copy.art_data = art
        _ef._entity_cache[id] = copy


## Spawns with the footprint origin on `cell`.
func _spawn(id: String, cell: Vector2i, player_id := 0, extra: Dictionary = {}) -> Node3D:
    var foundation: Vector2i = _ef.get_entity_data(id).foundation
    var placement := {
        "world_pos": CellUtil.cell_origin_to_world(cell, foundation),
        "player_id": player_id,
        "parent": _root,
    }
    placement.merge(extra)
    return _ef.spawn(id, placement) as Node3D


func _art(wall: Node3D) -> ArtComponent:
    return wall.get_node("ArtComponent") as ArtComponent


## The sides on which an arm of the wall is drawn. `scope` is the wall, or its model
## where that is a ghost and no longer a child of the wall.
func _arms(scope: Node3D) -> Array[Vector2i]:
    var sides: Array[Vector2i] = []
    for mesh: MeshInstance3D in scope.find_children("*arm*", "MeshInstance3D", true, false):
        if mesh.is_visible_in_tree():
            sides.append(
                Vector2i((mesh.position / 0.75).round().x, (mesh.position / 0.75).round().z)
            )
    sides.sort()
    return sides


func _assert_arms(scope: Node3D, expected: Array, msg: String) -> void:
    var sides: Array[Vector2i] = []
    sides.assign(expected)
    sides.sort()
    TestHelper.assert_eq(_arms(scope), sides, msg)


func _shown(scope: Node3D, node_name: String) -> bool:
    var node := scope.find_child(node_name, true, false) as Node3D
    return node != null and node.is_visible_in_tree()


# --- Shapes ------------------------------------------------------------------


func test_every_combination_of_neighbours() -> void:
    _setup()
    var sides: Array[Vector2i] = [NORTH, EAST, SOUTH, WEST]
    for combination in 16:
        var wall := _spawn("T_WALL", CELL)
        var expected: Array[Vector2i] = []
        var others: Array[Node3D] = []
        for i in 4:
            if (combination >> i) & 1:
                expected.append(sides[i])
                others.append(_spawn("T_WALL", CELL + sides[i]))
        _assert_arms(wall, expected, "neighbours %s" % [expected])
        for i in others.size():
            _assert_arms(others[i], [-expected[i]], "the wall at %s joins back" % expected[i])
        for piece: String in EXACT:
            var fits := expected == Array(EXACT[piece], TYPE_VECTOR2I, "", null)
            TestHelper.assert_eq(_shown(wall, piece), fits, "%s with %s" % [piece, expected])
        TestHelper.assert_true(_shown(wall, "core"), "a part that is no piece always shows")
        TestHelper.assert_true(_shown(wall, "Top__Beam"), "also with two underscores in its name")
        for node: Node3D in others + [wall]:
            node.free()
    _teardown()


func test_diagonals_and_strangers_do_not_join() -> void:
    _setup()
    var wall := _spawn("T_WALL", CELL)
    _spawn("T_WALL", CELL + SOUTH + WEST)
    _spawn("T_OTHER_WALL", CELL + EAST)
    _spawn("T_WALL", CELL + NORTH * 2)
    _assert_arms(wall, [], "corner, another kind of wall, and a gap")
    _spawn("T_WALL", CELL + SOUTH)
    _assert_arms(wall, [SOUTH], "its own kind does join")
    _teardown()


func test_owner_does_not_matter() -> void:
    _setup()
    PlayerManager.get_player_data(1).team_id = PlayerManager.get_player_data(0).team_id
    TestHelper.assert_true(PlayerManager.is_enemy(0, 2), "player 2 is an enemy")
    TestHelper.assert_true(not PlayerManager.is_enemy(0, 1), "player 1 is an ally")
    var wall := _spawn("T_WALL", CELL, 0)
    _spawn("T_WALL", CELL + NORTH, 1)
    _spawn("T_WALL", CELL + EAST, 2)
    _spawn("T_WALL", CELL + SOUTH, -1)
    _assert_arms(wall, [NORTH, EAST, SOUTH], "walls of an ally, an enemy and nobody join")
    _teardown()


func test_gate_is_joined_at_its_ends_only() -> void:
    _setup()
    for id: String in ["T_GATE_X", "T_GATE_Z"]:
        var along: Vector2i = EAST if id == "T_GATE_X" else SOUTH
        var across: Vector2i = SOUTH if id == "T_GATE_X" else EAST
        _spawn(id, CELL)
        var before := _spawn("T_WALL", CELL - along)
        var after := _spawn("T_WALL", CELL + along * 3)
        _assert_arms(before, [along], "%s: wall before it" % id)
        _assert_arms(after, [-along], "%s: wall after it" % id)
        for i in 3:
            for side: Vector2i in [across, -across]:
                var beside := _spawn("T_WALL", CELL + along * i + side)
                TestHelper.assert_true(
                    -side not in _arms(beside), "%s: wall beside cell %d" % [id, i]
                )
                beside.free()
        for node in _root.get_children():
            node.free()
    _teardown()


func test_gate_built_and_lost_between_walls() -> void:
    _setup()
    var west := _spawn("T_WALL", CELL + WEST)
    var east := _spawn("T_WALL", CELL + EAST * 3)
    _assert_arms(west, [], "no gate yet")
    var gate := _spawn("T_GATE_X", CELL)
    _assert_arms(west, [EAST], "west end")
    _assert_arms(east, [WEST], "east end")
    gate.free()
    _assert_arms(west, [], "open again in the west")
    _assert_arms(east, [], "and in the east")
    _teardown()


func test_tower_is_joined_from_every_side() -> void:
    _setup()
    _spawn("T_TOWER", CELL)
    for side: Vector2i in [NORTH, EAST, SOUTH, WEST]:
        _assert_arms(_spawn("T_WALL", CELL + side), [-side], "wall at %s of the tower" % side)
    _teardown()


func test_walls_of_the_map_join_like_built_ones() -> void:
    _setup()
    var overlay := _spawn("T_WALL_OVERLAY", CELL, -1)
    _spawn("T_WALL_OVERLAY", CELL + NORTH, -1)
    var built := _spawn("T_WALL", CELL + EAST)
    _assert_arms(overlay, [NORTH, EAST], "overlay wall")
    _assert_arms(built, [WEST], "built wall")
    _teardown()


func test_floor_under_a_wall_does_not_hide_it() -> void:
    _setup()
    var wall := _spawn("T_WALL", CELL)
    _spawn("T_WALL", CELL + EAST)
    var floor_cell := _spawn("T_FLOOR", CELL + EAST)
    _assert_arms(wall, [EAST], "with a floor on the same cell")
    floor_cell.free()
    _assert_arms(wall, [EAST], "and when the floor is gone")
    _teardown()


## Maps of the original put towers on walls, and the editor and a cheat let anything
## overlap. Whatever goes first, the other one still stands there.
func test_wall_and_tower_on_the_same_cell() -> void:
    for tower_first: bool in [true, false]:
        _setup()
        var wall := _spawn("T_WALL", CELL)
        var both: Array[Node3D] = []
        for id: String in (
            ["T_TOWER", "T_WALL_OVERLAY"] if tower_first else ["T_WALL_OVERLAY", "T_TOWER"]
        ):
            both.append(_spawn(id, CELL + EAST))
        _assert_arms(wall, [EAST], "tower first %s: joined to the cell" % tower_first)
        both[1].free()
        _assert_arms(wall, [EAST], "tower first %s: the older one is left" % tower_first)
        both[0].free()
        _assert_arms(wall, [], "tower first %s: nothing is left" % tower_first)
        _teardown()


func test_stranger_on_the_same_cell_does_not_hide_a_wall() -> void:
    _setup()
    var wall := _spawn("T_WALL", CELL)
    _spawn("T_WALL_OVERLAY", CELL + EAST)
    _spawn("T_OTHER_WALL", CELL + EAST)
    _assert_arms(wall, [EAST], "the wall under it still counts")
    _teardown()


# --- Changes -----------------------------------------------------------------


func test_losing_the_middle_of_a_line_changes_both_neighbours() -> void:
    for sold: bool in [true, false]:
        _setup()
        var walls: Array[Node3D] = []
        for i in 5:
            walls.append(_spawn("T_WALL", CELL + EAST * i))
        _assert_arms(walls[1], [WEST, EAST], "joined on both sides")
        _assert_arms(walls[3], [WEST, EAST], "joined on both sides")
        if sold:
            TestHelper.assert_true(_bm.sell_building(walls[2]), "the sale is accepted")
        else:
            (walls[2].get_node("HealthComponent") as HealthComponent).take_damage(1000)
        TestHelper.assert_true(walls[2].is_queued_for_deletion(), "sold %s: it goes" % sold)
        # The runner has no frames, so nobody empties the queue.
        walls[2].free()
        _assert_arms(walls[1], [WEST], "sold %s: west of the gap" % sold)
        _assert_arms(walls[3], [EAST], "sold %s: east of the gap" % sold)
        _assert_arms(walls[0], [EAST], "sold %s: the end stays" % sold)
        _teardown()


func test_change_does_not_touch_walls_farther_away() -> void:
    _setup()
    var near := _spawn("T_WALL", CELL)
    var far := _spawn("T_WALL", CELL + WEST)
    var mark := far.find_child("arm__aaaa", true, false) as Node3D
    mark.visible = true
    _spawn("T_WALL", CELL + EAST)
    _assert_arms(near, [WEST, EAST], "the neighbour is updated")
    TestHelper.assert_true(mark.visible, "the wall behind it is left alone")
    _teardown()


func test_damaged_wall_keeps_its_shape() -> void:
    _setup()
    var wall := _spawn("T_WALL", CELL)
    var east := _spawn("T_WALL", CELL + EAST)
    var health := wall.get_node("HealthComponent") as HealthComponent
    health.current_health = 40
    TestHelper.assert_true(_shown(wall, "damaged_core"), "the damaged body shows")
    TestHelper.assert_true(not _shown(wall, "core"), "alone")
    _assert_arms(wall, [EAST], "joined as before")
    east.free()
    _spawn("T_WALL", CELL + SOUTH)
    _assert_arms(wall, [SOUTH], "and joined anew while damaged")
    health.current_health = 100
    TestHelper.assert_true(_shown(wall, "core"), "the intact body is back")
    _assert_arms(wall, [SOUTH], "in the shape of now")
    _teardown()


func test_model_that_loads_late() -> void:
    _setup()
    var model: PackedScene = BatchLoader._cache[WALL_MODEL]
    BatchLoader._cache.erase(WALL_MODEL)
    BatchLoader._in_flight[WALL_MODEL] = true
    var wall := _spawn("T_WALL", CELL)
    var east := _spawn("T_WALL", CELL + EAST)
    TestHelper.assert_true(not _shown(wall, "core"), "nothing to see yet")
    BatchLoader._in_flight.erase(WALL_MODEL)
    BatchLoader._cache[WALL_MODEL] = model
    _art(wall)._on_batch_model_loaded(WALL_MODEL)
    TestHelper.assert_true(_shown(wall, "core"), "the model has arrived")
    _assert_arms(wall, [EAST], "joined to a wall without a model")
    east.free()
    _teardown()


# --- Preview -----------------------------------------------------------------


func test_preview_joins_but_is_not_joined() -> void:
    _setup()
    var wall := _spawn("T_WALL", CELL)
    _bm.current_building_type = _ef.get_entity_data("T_WALL")
    _bm._create_building_preview()
    var preview: Node3D = _bm._building_preview
    _bm._preview.visible = true
    _bm._update_preview_mesh(true, CELL + EAST)
    _assert_arms(preview, [WEST], "preview east of the wall")
    _bm._update_preview_mesh(true, CELL + NORTH)
    _assert_arms(preview, [SOUTH], "preview north of the wall")
    _assert_arms(wall, [], "the wall itself does not change")
    _spawn("T_WALL", CELL + NORTH * 2)
    _bm._update_preview_mesh(true, CELL + NORTH)
    _assert_arms(preview, [NORTH, SOUTH], "a wall built meanwhile counts")
    _bm._update_preview_mesh(true, CELL + SOUTH * 5)
    _assert_arms(preview, [], "preview away from walls")
    preview.free()
    _bm._building_preview = null
    _bm._preview.visible = false
    _bm.current_building_type = null
    _teardown()


func test_free_placing_preview_joins() -> void:
    _setup()
    _spawn("T_WALL", CELL)
    var placer: Node = (load("res://scripts/entities/EntityPlacer.gd") as GDScript).new()
    var preview := _spawn("T_WALL", CELL + SOUTH * 5, -1, {"detached": true})
    placer._preview = preview
    placer.update_preview_position(CellUtil.cell_to_world(CELL + WEST))
    _assert_arms(preview, [EAST], "preview west of the wall")
    placer.free()
    _teardown()


# --- Fog ---------------------------------------------------------------------


func _look() -> int:
    var key: int = ShroudSystem.register_revealer(0, CELL, 5, 0.0, true)
    ShroudSystem.resolve_dirty()
    return key


func _look_away(key: int) -> void:
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()


func test_ghost_keeps_the_shape_last_seen() -> void:
    _setup(true)
    var walls: Array[Node3D] = []
    for i in 3:
        walls.append(_spawn("T_WALL", CELL + EAST * i, 1))
    var key := _look()
    _assert_arms(walls[0], [EAST], "seen as a line")
    _look_away(key)
    var depot := GhostDepot.get_instance()
    var models: Array[Node3D] = []
    for wall in walls:
        TestHelper.assert_true(depot.has_ghost(wall), "the enemy wall is a ghost")
        models.append(_art(wall).get_model_root())

    (walls[1].get_node("HealthComponent") as HealthComponent).take_damage(1000)
    walls[1].free()
    _spawn("T_WALL", CELL + NORTH, 1)
    _assert_arms(models[0], [EAST], "the ghost shows neither the loss nor the new wall")
    _assert_arms(models[1], [WEST, EAST], "the lost wall is still shown whole")
    _assert_arms(models[2], [WEST], "and so is the other end")

    key = _look()
    _assert_arms(walls[0], [NORTH], "the truth on the next look")
    _assert_arms(walls[2], [], "the other end stands alone")
    _look_away(key)
    _assert_arms(_art(walls[0]).get_model_root(), [NORTH], "and that is the next ghost")
    _teardown()


func test_first_ghost_of_a_wall_has_its_shape() -> void:
    for late: bool in [false, true]:
        _setup(true)
        _spawn("T_WALL", CELL + WEST, 1)
        _look_away(_look())
        var model: PackedScene = BatchLoader._cache[WALL_MODEL]
        if late:
            BatchLoader._cache.erase(WALL_MODEL)
            BatchLoader._in_flight[WALL_MODEL] = true
        var wall := _spawn("T_WALL", CELL, 1)
        if late:
            BatchLoader._in_flight.erase(WALL_MODEL)
            BatchLoader._cache[WALL_MODEL] = model
            _art(wall)._on_batch_model_loaded(WALL_MODEL)
        TestHelper.assert_true(
            GhostDepot.get_instance().has_ghost(wall), "late %s: built under fog" % late
        )
        _assert_arms(_art(wall).get_model_root(), [WEST], "late %s: one arm, not all" % late)
        _teardown()


# --- Maps and editor ---------------------------------------------------------


## Writes a map with `cells` as walls and a gate at `gate`.
func _write_map(cells: Array[Vector2i], gate: Vector2i) -> void:
    var entities: Array[Dictionary] = [{"id": "T_GATE_X", "cell": "%d,%d" % [gate.x, gate.y]}]
    for cell in cells:
        entities.append({"id": "T_WALL", "cell": "%d,%d" % [cell.x, cell.y], "player_id": 0})
    var file := FileAccess.open(MAP, FileAccess.WRITE)
    file.store_string(
        JSON.stringify({"version": 4, "grid_cells": [50, 50], "vertices": {}, "entities": entities})
    )
    file.close()


## A block of 20 x 20 walls with one hole, and a gate west of its first row.
func _block() -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    for y in 20:
        for x in 20:
            if Vector2i(x, y) != Vector2i(7, 7):
                cells.append(CELL + Vector2i(x, y))
    return cells


func _assert_block(loaded: Dictionary, cells: Array[Vector2i]) -> void:
    var wrong: Array[Vector2i] = []
    for cell in cells:
        var expected: Array[Vector2i] = []
        for side: Vector2i in [NORTH, EAST, SOUTH, WEST]:
            if cell + side in cells or cell + side == CELL + WEST:
                expected.append(side)
        expected.sort()
        if _arms(loaded["%d,%d" % [cell.x, cell.y]]) != expected:
            wrong.append(cell)
    TestHelper.assert_eq(wrong, [] as Array[Vector2i], "every wall has the arms of its neighbours")


func test_map_with_hundreds_of_walls() -> void:
    _setup()
    var cells := _block()
    _write_map(cells, CELL + WEST * 3)
    var nodes := {}
    for entry in MapLoader.load_map_into(MAP, _root):
        nodes[entry["key"]] = entry["node"]
    TestHelper.assert_eq(nodes.size(), 400, "399 walls and the gate are loaded")
    _assert_block(nodes, cells)
    _teardown()


func _editor() -> FakeEditor:
    var editor := FakeEditor.new()
    editor._player_start_tool = FakeStartTool.new()
    editor.add_child(editor._player_start_tool)
    _root.add_child(editor)
    return editor


func _editor_placer(editor: Node3D) -> Node:
    var placer: Node = (load("res://scripts/editor/EntityPlacer.gd") as GDScript).new()
    placer.editor = editor
    editor.add_child(placer)
    return placer


func test_map_editor_joins_what_it_places() -> void:
    _setup()
    var editor := _editor()
    var placer := _editor_placer(editor)
    var wall_at := func(cell: Vector2i) -> Node3D:
        return editor._painted_entities["%d,%d" % [cell.x, cell.y]]["node"]
    placer._selected_entity_id = "T_WALL"
    for i in 3:
        editor._hovered_cell = CELL + EAST * i
        placer._place_entity_on_cell(CELL + EAST * i)
    editor._hovered_cell = CELL + EAST * 3
    placer.on_cell_changed()
    _assert_arms(wall_at.call(CELL + EAST), [WEST, EAST], "middle of the line")
    _assert_arms(wall_at.call(CELL + EAST * 2), [WEST], "the end does not join the preview")
    _assert_arms(placer._preview_entity, [WEST], "the preview joins the end")
    TestHelper.assert_true(
        SpatialHash.instance.is_cell_free_for_build(CELL), "walls in the editor block nothing"
    )

    placer._selected_entity_id = "T_GATE_X"
    placer._place_entity_on_cell(CELL + EAST * 3)
    _assert_arms(wall_at.call(CELL + EAST * 2), [WEST, EAST], "and a gate at the end")
    wall_at.call(CELL + EAST).free()
    _assert_arms(wall_at.call(CELL), [], "west of a deleted wall")
    _assert_arms(wall_at.call(CELL + EAST * 2), [EAST], "east of it")
    _teardown()


func test_map_editor_loads_a_map_over_the_old_one() -> void:
    _setup()
    var editor := _editor()
    var save_load: Node = (load("res://scripts/editor/EditorSaveLoad.gd") as GDScript).new()
    save_load.editor = editor
    editor.add_child(save_load)
    var cells := _block()
    _write_map(cells, CELL + WEST * 3)
    save_load._on_load_file_selected(MAP)
    var old: Array[Node3D] = []
    for entry: Dictionary in editor._painted_entities.values():
        old.append(entry["node"])
    TestHelper.assert_eq(old.size(), 400, "the first map is loaded")
    save_load._on_load_file_selected(MAP)
    # The old entities leave at the end of the frame, when the new ones are there.
    for node in old:
        TestHelper.assert_true(node.is_queued_for_deletion(), "the old map goes")
        node.free()
    var nodes := {}
    for key: String in editor._painted_entities:
        nodes[key] = editor._painted_entities[key]["node"]
    TestHelper.assert_eq(nodes.size(), 400, "the second map is loaded")
    _assert_block(nodes, cells)
    var corner := CELL + Vector2i(19, 19)
    nodes["%d,%d" % [corner.x, corner.y]].free()
    _assert_arms(
        nodes["%d,%d" % [corner.x - 1, corner.y]], [NORTH, WEST], "and still follows changes"
    )
    _teardown()


# --- Shipped data ------------------------------------------------------------


## Both walls join their own gates and the component tower. In the original a Nod wall
## does not join the tower; the project decided that it does. A laser fence has its posts.
func test_shipped_walls_name_their_neighbours() -> void:
    var expected := {
        "GDI_WALL": ["GDI_WALL", "GDI_GATE_A", "GDI_GATE_B", "GDI_COMPONENT_TOWER"],
        "NOD_WALL": ["NOD_WALL", "NOD_GATE_A", "NOD_GATE_B", "GDI_COMPONENT_TOWER"],
        "GDI_SANDBAGS": ["GDI_SANDBAGS", "GDI_GATE_A", "GDI_GATE_B", "GDI_COMPONENT_TOWER"],
        "NOD_LASER_FENCE": ["NOD_LASER_FENCE", "NOD_LASER_FENCE_POST"],
        "NOD_LASER_FENCE_POST": ["NOD_LASER_FENCE", "NOD_LASER_FENCE_POST"],
    }
    for id: String in expected:
        var names: PackedStringArray = _ef.get_entity_data(id).art_data.connects_to
        TestHelper.assert_eq(Array(names), expected[id], "%s joins" % id)
        for other in names:
            TestHelper.assert_eq(
                _ef.get_entity_data(other).art_data.id, other, "%s is an art id" % other
            )


## Each turn puts the kinds on other sides, so every kind meets the tower from every
## side, and one tower always has walls of both factions.
func test_component_tower_joins_the_walls_of_both_factions() -> void:
    var kinds: Array[String] = [
        "GDI_WALL", "NOD_WALL", "GDI_WALL_OVERLAY", "NOD_WALL_OVERLAY", "GDI_SANDBAGS"
    ]
    var sides: Array[Vector2i] = [NORTH, EAST, SOUTH, WEST]
    _setup()
    _use_shipped(kinds + ["GDI_COMPONENT_TOWER"])
    TestHelper.assert_true(PlayerManager.is_enemy(0, 2), "player 2 is an enemy")
    for tower_owner: int in [0, 2]:
        for turn in kinds.size() * 4:
            var turned: Array[String] = []
            for i in 4:
                turned.append(kinds[(turn / 4 + i) % kinds.size()])
            var walls: Array[Node3D] = []
            for i in 4:
                walls.append(_spawn(turned[i], CELL + sides[(i + turn) % 4], 0))
                _assert_arms(walls[i], [], "%s: no tower yet" % turned[i])
            var tower := _spawn("GDI_COMPONENT_TOWER", CELL, tower_owner)
            for i in 4:
                var side := sides[(i + turn) % 4]
                var msg := "%s at %s of a tower of player %d" % [turned[i], side, tower_owner]
                _assert_arms(walls[i], [-side], msg)
            tower.free()
            for i in 4:
                _assert_arms(walls[i], [], "%s: the tower is gone" % turned[i])
                walls[i].free()
    _teardown()


## As in the original, sandbags and concrete walls are different walls (#637).
func test_sandbags_join_sandbags_and_tower_but_no_other_wall() -> void:
    var partners: Array[String] = ["GDI_SANDBAGS", "GDI_COMPONENT_TOWER"]
    var strangers: Array[String] = [
        "GDI_WALL", "NOD_WALL", "GDI_WALL_OVERLAY", "NOD_WALL_OVERLAY", "NOD_LASER_FENCE_POST"
    ]
    _setup()
    _use_shipped(partners + strangers)
    for side: Vector2i in [NORTH, EAST, SOUTH, WEST]:
        var bags := _spawn("GDI_SANDBAGS", CELL)
        for id in partners:
            var partner := _spawn(id, CELL + side, 2)
            _assert_arms(bags, [side], "sandbags join %s at %s" % [id, side])
            partner.free()
        for id in strangers:
            var stranger := _spawn(id, CELL + side)
            _assert_arms(bags, [], "sandbags do not join %s at %s" % [id, side])
            _assert_arms(stranger, [], "%s does not join sandbags" % id)
            stranger.free()
        bags.free()
    _teardown()


func test_sandbags_join_the_ends_of_gdi_gates_only() -> void:
    var gates: Array[String] = ["GDI_GATE_A", "GDI_GATE_B", "NOD_GATE_A", "NOD_GATE_B"]
    _setup()
    _use_shipped(gates + ["GDI_SANDBAGS"])
    for id in gates:
        var size: Vector2i = _ef.get_entity_data(id).foundation
        var along: Vector2i = EAST if size.x > size.y else SOUTH
        var across: Vector2i = SOUTH if size.x > size.y else EAST
        _spawn(id, CELL)
        var before := _spawn("GDI_SANDBAGS", CELL - along)
        var after := _spawn("GDI_SANDBAGS", CELL + along * 3)
        var beside := _spawn("GDI_SANDBAGS", CELL + along + across)
        var is_gdi := id.begins_with("GDI")
        _assert_arms(before, [along] if is_gdi else [], "%s: sandbags before it" % id)
        _assert_arms(after, [-along] if is_gdi else [], "%s: sandbags after it" % id)
        _assert_arms(beside, [], "%s: sandbags beside it" % id)
        for node in _root.get_children():
            node.free()
    _teardown()


func test_laser_fence_and_post_join_only_each_other() -> void:
    var fences: Array[String] = ["NOD_LASER_FENCE", "NOD_LASER_FENCE_POST"]
    var strangers: Array[String] = [
        "GDI_COMPONENT_TOWER",
        "GDI_WALL",
        "NOD_WALL",
        "GDI_WALL_OVERLAY",
        "NOD_WALL_OVERLAY",
        "GDI_SANDBAGS",
    ]
    _setup()
    _use_shipped(fences + strangers)
    for id in fences:
        for side: Vector2i in [NORTH, EAST, SOUTH, WEST]:
            for stranger in strangers:
                var fence := _spawn(id, CELL)
                var other := _spawn(stranger, CELL + side)
                _assert_arms(fence, [], "%s with %s at %s" % [id, stranger, side])
                _assert_arms(other, [], "%s with %s beside it" % [stranger, id])
                for partner_id in fences:
                    var partner := _spawn(partner_id, CELL - side)
                    _assert_arms(fence, [-side], "%s joins %s only" % [id, partner_id])
                    _assert_arms(partner, [side], "%s joins %s back" % [partner_id, id])
                    partner.free()
                other.free()
                fence.free()
    _teardown()
