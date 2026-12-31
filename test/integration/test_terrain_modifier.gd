extends Node

# Pavement (#585): placing it changes the ground and leaves no entity. Expected values
# are the original's: RULES.INI [GAPAVE] and ART.INI Foundation=, and the behaviour of
# a structure with ToTile=: one free cell is enough, blocked cells keep their ground.

const LatShaderRunner: GDScript = preload("res://test/lat_shader_runner.gd")
const SIDEBAR_SCRIPT: GDScript = preload("res://scripts/ui/Sidebar.gd")
const EDITOR_PLACER: GDScript = preload("res://scripts/editor/EntityPlacer.gd")
const MAP_PATH: String = "user://test_terrain_modifier.json"

const PAVEMENT: String = "GDI_PAVEMENT"
const YARD: String = "TEST_TM_YARD"
const BARRACKS: String = "TEST_TM_BARRACKS"
const PAVE: String = "TEST_TM_PAVE"
const TANK: String = "TEST_TM_TANK"
## North-west cell of the 2x2 yard.
const BASE := Vector2i(60, 60)
## Origin right beside the yard; PAVE covers it and the cells to the east and south.
const SPOT := Vector2i(62, 60)
const COST: int = 75
const REACH: int = 3

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _em: Node = null
var _ef: Node = null

var _root: Node3D = null
var _pid: int = 0
var _saved: Dictionary = {}


class StubBridge:
    extends Node3D

    func get_bridge_cell_data() -> Dictionary:
        return {"surface_height": 3.26, "is_end": false, "piece_id": "a", "level": 1}


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _data(id: String) -> EntityData:
    return _ef.get_entity_data(id) as EntityData


func _structure(id: String, foundation: Vector2i) -> EntityData:
    var data := EntityData.new()
    data.id = id
    data.entity_type = EntityData.EntityType.BUILDING
    data.strength = 100
    data.foundation = foundation
    data.owner = PackedStringArray(["GDI", "Nod"])
    data.buildable = true
    data.tech_level = 1
    data.buildable_queue = "BuildingType"
    data.art_data = ArtData.new()
    data.art_data.id = id
    _ef._entity_cache[id] = data
    return data


## A map with a yard, a factory for structures, and PAVE: 2x2 pavement for 75 credits.
func _setup(credits: int = 1000) -> void:
    _pid = PlayerManager.get_local_player_id()
    _saved = {
        "buildings": _bm._buildings.duplicate(),
        "prereqs": PrerequisiteSystem._player_buildings.duplicate(true),
        "building_cells": _sh._building_cells.duplicate(),
        "resource_cells": _sh._resource_cells.duplicate(),
        "scene": _tree().current_scene,
        "tech": PlayerManager.get_player_data(_pid).tech_level,
        "balance": _em.get_balance(_pid),
        "insets":
        [
            BoundsSystem.left_inset,
            BoundsSystem.right_inset,
            BoundsSystem.top_inset,
            BoundsSystem.bottom_inset,
        ],
    }
    BoundsSystem.apply_saved_bounds({})
    PlayerManager.get_player_data(_pid).tech_level = 10
    _bm._buildings.clear()
    PrerequisiteSystem._player_buildings.clear()
    _sh._building_cells.clear()
    _sh._resource_cells.clear()
    _ts.clear()
    _ts.init_grid(60, 60)
    _root = Node3D.new()
    _tree().root.add_child(_root)
    _tree().current_scene = _root
    _structure(YARD, Vector2i(2, 2)).factory = "BuildingType"
    var pave := _structure(PAVE, Vector2i(2, 2))
    pave.strength = 0
    pave.cost = COST
    pave.adjacent = REACH
    pave.to_land_type = "pavement"
    _spawn(YARD, BASE)
    _sh.rebuild()
    _em.add(_pid, credits - int(_em.get_balance(_pid)), "test")
    TestHelper.assert_eq(_em.get_balance(_pid), credits, "fixture: credits")
    ShroudSystem.explore_all(_pid)


func _teardown() -> void:
    if _bm.is_build_mode:
        _bm.exit_build_mode()
    for child: Node in _bm._preview.get_children():
        child.free()
    _bm.exiting_build_mode = false
    var key: String = ProductionManager.get_queue_key(_pid, "BuildingType")
    ProductionManager._ready_to_place.erase(_pid)
    ProductionManager._queues.erase(key)
    ProductionManager._active_index.erase(key)
    ProductionManager._waiting_for_placement.erase(key)
    Cheats.place_anywhere = false
    _tree().current_scene = _saved["scene"]
    _root.free()
    _root = null
    for id: String in [YARD, BARRACKS, PAVE, TANK]:
        _ef._entity_cache.erase(id)
    PlayerManager.get_player_data(_pid).tech_level = _saved["tech"]
    _em.add(_pid, int(_saved["balance"]) - int(_em.get_balance(_pid)), "test")
    _bm._buildings.assign(_saved["buildings"])
    PrerequisiteSystem._player_buildings = _saved["prereqs"]
    _sh._building_cells = _saved["building_cells"]
    _sh._resource_cells = _saved["resource_cells"]
    BoundsSystem.left_inset = _saved["insets"][0]
    BoundsSystem.right_inset = _saved["insets"][1]
    BoundsSystem.top_inset = _saved["insets"][2]
    BoundsSystem.bottom_inset = _saved["insets"][3]
    _ts.clear()
    _ts.init_grid(50, 50)
    _sh.rebuild()


func _spawn(id: String, origin: Vector2i, player_id: int = _pid) -> Node3D:
    var pos := CellUtil.cell_origin_to_world(origin, _data(id).foundation)
    return _ef.spawn(id, {"world_pos": pos, "player_id": player_id, "parent": _root}) as Node3D


func _block(from: Vector2i, size: Vector2i) -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    for x in size.x:
        for z in size.y:
            cells.append(from + Vector2i(x, z))
    return cells


## Cells of the map that are pavement, in reading order.
func _paved() -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    for cell: Vector2i in _ts.get_land_cells():
        if _ts.get_land_type(cell) == "pavement":
            cells.append(cell)
    cells.sort()
    return cells


func _entity_count() -> int:
    return _root.get_child_count() + _tree().get_nodes_in_group("entities").size()


func _in_sidebar(id: String) -> bool:
    var sidebar := SIDEBAR_SCRIPT.new() as Control
    var tabs: Array[Dictionary] = [{"entity_types": [EntityData.EntityType.BUILDING]}]
    sidebar._tabs = tabs
    sidebar._current_tab = 0
    sidebar.set("_tab_types", [])
    var listed: Array[EntityData] = sidebar._get_current_entities()
    sidebar.free()
    return listed.any(func(data: EntityData) -> bool: return data.id == id)


func _produce(data: EntityData) -> void:
    TestHelper.assert_true(ProductionManager.start_production(_pid, data), "order accepted")
    for i in 600:
        if ProductionManager.is_ready_to_place(_pid, data.id):
            break
        ProductionManager._process(0.1)
    TestHelper.assert_true(ProductionManager.is_ready_to_place(_pid, data.id), "ready to place")


# --- Shipped pavement --------------------------------------------------------


func test_pavement_matches_the_original() -> void:
    var pave := _data(PAVEMENT)
    TestHelper.assert_eq(pave.legacy_id, "GAPAVE", "legacy id")
    TestHelper.assert_eq(pave.cost, 75, "Cost=75")
    TestHelper.assert_eq(pave.tech_level, 6, "TechLevel=6")
    TestHelper.assert_eq(pave.foundation, Vector2i(4, 4), "Foundation=4x4")
    TestHelper.assert_eq(pave.adjacent, 3, "Adjacent=3")
    TestHelper.assert_eq(pave.owner, PackedStringArray(["GDI", "Nod"]), "Owner=GDI,Nod")
    TestHelper.assert_true(pave.is_terrain_modifier(), "it changes the terrain")
    TestHelper.assert_true(pave.validate().is_empty(), "valid: %s" % [pave.validate()])


func test_both_sides_can_build_pavement_with_a_barracks() -> void:
    for barracks: String in ["GDI_BARRACKS", "NOD_HAND_OF_NOD"]:
        _setup()
        TestHelper.assert_true(not _in_sidebar(PAVEMENT), "not without a barracks")
        PrerequisiteSystem.register_building(_pid, _data(barracks))
        TestHelper.assert_true(_in_sidebar(PAVEMENT), "%s offers it" % barracks)
        PlayerManager.get_player_data(_pid).tech_level = 5
        TestHelper.assert_true(not _in_sidebar(PAVEMENT), "not at tech level 5")
        _teardown()


func test_shipped_pavement_covers_sixteen_cells() -> void:
    _setup()
    TestHelper.assert_true(_bm.place_building(_data(PAVEMENT), SPOT), "placed")
    TestHelper.assert_eq(_paved(), _block(SPOT, Vector2i(4, 4)), "4x4 cells")
    TestHelper.assert_eq(_em.get_balance(_pid), 1000 - 75, "for 75 credits")
    _teardown()


# --- Production and credits --------------------------------------------------


func test_produced_pavement_is_paid_once_and_leaves_no_entity() -> void:
    _setup()
    var pave := _data(PAVE)
    _produce(pave)
    TestHelper.assert_eq(_em.get_balance(_pid), 1000 - COST, "paid while it was built")
    ProductionManager.handle_cameo_click(_pid, pave, MOUSE_BUTTON_LEFT, false)
    TestHelper.assert_eq(_bm.current_building_type, pave, "the cameo arms the placement")
    var entities := _entity_count()
    var structures: int = _bm.get_all_buildings().size()
    TestHelper.assert_true(_bm.place_building(pave, SPOT), "placed")
    _bm.exit_build_mode()
    TestHelper.assert_eq(_paved(), _block(SPOT, Vector2i(2, 2)), "the foundation is paved")
    TestHelper.assert_eq(_entity_count(), entities, "no entity")
    TestHelper.assert_eq(_bm.get_all_buildings().size(), structures, "no structure")
    TestHelper.assert_eq(_bm.get_building_at_cell(SPOT), null, "nothing to sell there")
    TestHelper.assert_eq(_em.get_balance(_pid), 1000 - COST, "not paid again")

    TestHelper.assert_true(
        not ProductionManager.is_ready_to_place(_pid, PAVE), "the ready item is used up"
    )
    ProductionManager.handle_cameo_click(_pid, pave, MOUSE_BUTTON_RIGHT, false)
    TestHelper.assert_eq(_em.get_balance(_pid), 1000 - COST, "a right click refunds nothing")
    _produce(pave)
    TestHelper.assert_eq(_em.get_balance(_pid), 1000 - 2 * COST, "the queue goes on")
    _teardown()


func test_cancelled_ready_pavement_is_refunded() -> void:
    _setup()
    var pave := _data(PAVE)
    _produce(pave)
    ProductionManager.handle_cameo_click(_pid, pave, MOUSE_BUTTON_LEFT, false)
    ProductionManager.handle_cameo_click(_pid, pave, MOUSE_BUTTON_RIGHT, false)
    TestHelper.assert_eq(_em.get_balance(_pid), 1000, "all back")
    TestHelper.assert_true(not _bm.is_build_mode, "and nothing left to place")
    TestHelper.assert_eq(_paved().size(), 0, "no pavement")
    _teardown()


func test_unpaid_pavement_is_charged_when_placed() -> void:
    _setup(COST + 10)
    var pave := _data(PAVE)
    TestHelper.assert_true(_bm.place_building(pave, SPOT), "enough credits")
    TestHelper.assert_eq(_em.get_balance(_pid), 10, "charged once")
    TestHelper.assert_true(not _bm.place_building(pave, SPOT + Vector2i(2, 0)), "too poor")
    TestHelper.assert_eq(_em.get_balance(_pid), 10, "nothing taken")
    TestHelper.assert_eq(_paved().size(), 4, "nothing more paved")
    _teardown()


func test_placement_counts_as_built_for_triggers() -> void:
    _setup()
    var armed: bool = TriggerEngine._armed
    var last: Dictionary = TriggerEngine._last_built.duplicate()
    TriggerEngine._armed = true
    var house := TriggerEngine.house_for_player(_pid)
    TestHelper.assert_true(not house.is_empty(), "fixture: the player has a house")
    _bm.place_building(_data(PAVE), SPOT)
    TestHelper.assert_eq(TriggerEngine._last_built.get(house, ""), PAVE, "reported as built")
    TriggerEngine._armed = armed
    TriggerEngine._last_built = last
    _teardown()


# --- Which cells take it -----------------------------------------------------


func test_any_lat_and_a_slope_take_pavement() -> void:
    _setup()
    var lats: Array[String] = ["rough", "sand", "green", "crystal", "mold"]
    for i in lats.size():
        _ts.set_land_type(SPOT + Vector2i(i % 2, i / 2), lats[i])
    var slope := SPOT + Vector2i(1, 3)
    _ts.compute_and_emit_cell(slope)
    _ts.raise_cell(slope + Vector2i(0, 1))
    TestHelper.assert_eq(_ts.get_cell_type(slope), "slope", "fixture: a slope")
    TestHelper.assert_true(not _sh.is_cell_free_for_build(slope), "that no structure can use")
    var height: float = _ts.get_cell_max_height(slope)
    for z in [0, 2]:
        TestHelper.assert_true(_bm.place_building(_data(PAVE), SPOT + Vector2i(0, z)), "placed")
    TestHelper.assert_eq(_paved(), _block(SPOT, Vector2i(2, 4)), "all eight cells")
    TestHelper.assert_eq(_ts.get_cell_max_height(slope), height, "the ground is not levelled")
    _teardown()


## Blocks the north-west cell of SPOT in each way that the original refuses.
func _block_cell(kind: String, cell: Vector2i) -> void:
    match kind:
        "water", "cliff", "road":
            _ts.set_land_type(cell, kind)
        "structure":
            _structure(BARRACKS, Vector2i.ONE)
            _spawn(BARRACKS, cell)
        "tiberium":
            _sh.register_resource_cell(cell)
        "bridge":
            var bridge := StubBridge.new()
            bridge.add_to_group("bridge")
            _root.add_child(bridge)
            bridge.global_position = CellUtil.cell_to_world(cell)
            _sh.rebuild()
            TestHelper.assert_true(_sh.has_bridge_on_cell(cell), "fixture: a bridge")


func test_blocked_cell_keeps_its_ground_and_the_others_change() -> void:
    for kind: String in ["water", "cliff", "road", "structure", "tiberium", "bridge"]:
        _setup()
        _block_cell(kind, SPOT)
        var before: String = _ts.get_painted_land_type(SPOT)
        TestHelper.assert_true(_bm.place_building(_data(PAVE), SPOT), "%s: placed" % kind)
        TestHelper.assert_eq(_ts.get_painted_land_type(SPOT), before, "%s: stays" % kind)
        var free := _block(SPOT, Vector2i(2, 2))
        free.erase(SPOT)
        TestHelper.assert_eq(_paved(), free, "%s: the other three change" % kind)
        TestHelper.assert_eq(_em.get_balance(_pid), 1000 - COST, "%s: full price" % kind)
        _teardown()


func test_units_do_not_block_pavement() -> void:
    _setup()
    var tank := _structure(TANK, Vector2i.ONE)
    tank.entity_type = EntityData.EntityType.VEHICLE
    tank.locomotor = "Track"
    tank.speed = 5.0
    _spawn(TANK, SPOT)
    _sh.rebuild()
    TestHelper.assert_true(not _sh.is_cell_free_for_build(SPOT), "fixture: a unit is there")
    _bm.place_building(_data(PAVE), SPOT)
    TestHelper.assert_eq(_paved(), _block(SPOT, Vector2i(2, 2)), "paved under the unit")
    _teardown()


func test_nothing_to_change_is_refused_and_costs_nothing() -> void:
    _setup()
    var pave := _data(PAVE)
    TestHelper.assert_true(_bm.can_place(pave, SPOT), "fixture: free ground is accepted")
    for cell in _block(SPOT, Vector2i(2, 2)):
        _ts.set_land_type(cell, "water")
    _produce(pave)
    var balance: int = _em.get_balance(_pid)
    TestHelper.assert_true(not _bm.place_building(pave, SPOT), "all water")
    TestHelper.assert_true(ProductionManager.is_ready_to_place(_pid, PAVE), "it stays ready")
    var beside := SPOT + Vector2i(2, 0)
    TestHelper.assert_true(_bm.place_building(pave, beside), "and goes elsewhere")
    TestHelper.assert_true(not _bm.can_place(pave, beside), "paved ground takes no more")
    TestHelper.assert_true(_bm.can_place(pave, beside + Vector2i(1, 0)), "unless a cell is left")
    TestHelper.assert_eq(_em.get_balance(_pid), balance, "no refusal costs anything")
    _teardown()


func test_cheat_places_anywhere_but_not_on_water() -> void:
    _setup()
    var far := BASE + Vector2i(20, 0)
    var pave := _data(PAVE)
    TestHelper.assert_true(not _bm.can_place(pave, far), "too far from the base")
    Cheats.place_anywhere = true
    TestHelper.assert_true(_bm.can_place(pave, far), "the cheat allows it")
    EntityPlacer.start_placing(pave)
    EntityPlacer._commit_at(pave, far + Vector2i(4, 0))
    TestHelper.assert_true(not EntityPlacer.is_placing(), "free placement ends with it")
    TestHelper.assert_eq(_paved(), _block(far + Vector2i(4, 0), Vector2i(2, 2)), "and paves")
    for cell in _block(far, Vector2i(2, 2)):
        _ts.set_land_type(cell, "water")
    TestHelper.assert_true(not _bm.can_place(pave, far), "but water stays water")
    _teardown()


# --- Build area --------------------------------------------------------------


func test_pavement_needs_the_base_and_does_not_extend_it() -> void:
    _setup()
    var pave := _data(PAVE)
    # The yard ends at x = 61; three empty cells may lie between.
    var last := Vector2i(65, 60)
    TestHelper.assert_true(not _bm.can_place(pave, last + Vector2i.RIGHT), "four empty cells")
    TestHelper.assert_true(_bm.place_building(pave, last), "three empty cells")
    TestHelper.assert_true(
        not _bm.can_place(pave, last + Vector2i(2, 0)), "pavement is no base to build from"
    )
    var structure := _structure(BARRACKS, Vector2i.ONE)
    structure.adjacent = REACH
    TestHelper.assert_true(_bm.can_place(structure, last), "a structure fits on it")
    TestHelper.assert_true(
        not _bm.can_place(structure, last + Vector2i(1, 0)), "its reach ends where it did before"
    )
    _teardown()


func test_structure_on_pavement_can_be_sold_and_the_pavement_stays() -> void:
    _setup()
    var structure := _structure(BARRACKS, Vector2i(2, 2))
    structure.cost = 100
    _bm.place_building(_data(PAVE), SPOT)
    TestHelper.assert_true(_bm.place_building(structure, SPOT), "built on pavement")
    TestHelper.assert_eq(_paved().size(), 4, "still paved below")
    var node := _bm.get_building_at_cell(SPOT) as Node3D
    TestHelper.assert_true(_bm.sell_building(node), "sold")
    node.free()
    TestHelper.assert_eq(_bm.get_building_at_cell(SPOT), null, "gone")
    TestHelper.assert_eq(_paved(), _block(SPOT, Vector2i(2, 2)), "the pavement stays")
    TestHelper.assert_true(_sh.is_cell_free_for_build(SPOT), "and can be built on again")
    _teardown()


# --- Preview -----------------------------------------------------------------


func _cursor_colors(origin: Vector2i) -> Array:
    _bm._update_preview_mesh(_bm.can_place(_bm.current_building_type, origin), origin)
    var colors: Dictionary = _bm._grid_overlay.compute_cell_colors()
    return _block(origin, Vector2i(2, 2)).map(
        func(cell: Vector2i) -> String:
            match colors.get(cell):
                PlacementGridOverlay.GREEN_COLOR:
                    return "green"
                PlacementGridOverlay.RED_COLOR:
                    return "red"
            return str(colors.get(cell))
    )


func test_preview_marks_each_cell() -> void:
    _setup()
    _ts.set_land_type(SPOT, "water")
    _bm.enter_build_mode(_data(PAVE))
    TestHelper.assert_eq(_bm._building_preview, null, "no ghost of a structure")
    TestHelper.assert_eq(_cursor_colors(SPOT), ["red", "green", "green", "green"], "water: red")
    TestHelper.assert_eq(
        _cursor_colors(Vector2i(65, 60)), ["green", "green", "green", "green"], "in reach"
    )
    # Its nearest cells are still in the white region, but a click there does nothing.
    TestHelper.assert_eq(
        _cursor_colors(Vector2i(66, 60)), ["red", "red", "red", "red"], "out of reach"
    )
    _teardown()


func test_preview_does_not_tell_what_the_shroud_hides() -> void:
    _setup()
    var rules := GlobalRules.get_current()
    var shroud: bool = rules.shroud_enabled
    rules.shroud_enabled = true
    _block_cell("tiberium", SPOT)
    _structure(BARRACKS, Vector2i.ONE)
    _spawn(BARRACKS, SPOT + Vector2i(1, 1), _pid + 1)
    _bm.enter_build_mode(_data(PAVE))
    ShroudSystem.cover_shroud(_pid)
    TestHelper.assert_true(not ShroudSystem.is_explored(_pid, SPOT), "fixture: under the shroud")
    TestHelper.assert_eq(_cursor_colors(SPOT), ["green", "green", "green", "green"], "no hint")
    for cell in _block(SPOT, Vector2i(2, 2)):
        _ts.set_land_type(cell, "water")
    TestHelper.assert_true(not _bm.can_place(_data(PAVE), SPOT), "fixture: nothing can change")
    TestHelper.assert_eq(_cursor_colors(SPOT), ["green", "green", "green", "green"], "no hint yet")
    TestHelper.assert_eq(
        _cursor_colors(Vector2i(66, 60)), ["red", "red", "red", "red"], "out of reach is no secret"
    )
    ShroudSystem.explore_all(_pid)
    TestHelper.assert_eq(_cursor_colors(SPOT), ["red", "red", "red", "red"], "seen: water")
    rules.shroud_enabled = shroud
    _teardown()


# --- What pavement does ------------------------------------------------------


func test_ground_units_drive_on_pavement_like_on_a_road() -> void:
    _setup()
    var tank := _structure(TANK, Vector2i.ONE)
    tank.entity_type = EntityData.EntityType.VEHICLE
    tank.locomotor = "Track"
    tank.speed = 5.0
    var mover := _spawn(TANK, SPOT).get_node("MovementController") as MovementController
    TestHelper.assert_eq(mover._terrain_speed_factor(), 1.0, "clear ground")
    _bm.place_building(_data(PAVE), SPOT)
    mover._frame_cells.clear()
    TestHelper.assert_eq(mover._terrain_speed_factor(), 1.25, "tracked on pavement")
    var rules := GlobalRules.get_current()
    for id: String in [
        "Foot", "Track", "Wheel", "Mech", "Hover", "Amphibious", "Jumpjet", "Subterranean"
    ]:
        var speeds: Dictionary = rules.get_locomotor(id).terrain_speeds
        TestHelper.assert_eq(speeds["pavement"], speeds["road"], "%s: same as a road" % id)
    _teardown()


## Pavement is ordinary ground for the search for a free cell and for the way out of a factory.
func test_group_settles_on_pavement_and_a_factory_exit_may_lie_on_it() -> void:
    _setup()
    var pave := _data(PAVE)
    pave.foundation = Vector2i(5, 5)
    _bm.place_building(pave, SPOT)
    var middle := SPOT + Vector2i(2, 2)
    TestHelper.assert_true(_sh.is_cell_free_for_unit_exit(middle), "a unit can come out there")
    var tank := _structure(TANK, Vector2i.ONE)
    tank.entity_type = EntityData.EntityType.VEHICLE
    tank.locomotor = "Track"
    tank.speed = 5.0
    var movers: Array[MovementController] = []
    for x in 5:
        var unit := _spawn(TANK, middle + Vector2i(x - 2, 10))
        movers.append(unit.get_node("MovementController") as MovementController)
    _sh.rebuild()
    for mover in movers:
        mover.move_to(CellUtil.cell_to_world(middle))
    TestHelper.assert_true(_drive(movers), "all come to rest")
    var ends := {}
    for mover in movers:
        var end := _cell_of(mover)
        ends[end] = true
        TestHelper.assert_eq(_ts.get_land_type(end), "pavement", "on the pavement: %s" % end)
        var gap := (end - middle).abs()
        TestHelper.assert_true(maxi(gap.x, gap.y) <= 1, "around the ordered cell: %s" % end)
    TestHelper.assert_true(ends.has(middle), "one of them in it")
    TestHelper.assert_eq(ends.size(), movers.size(), "each in its own cell")
    _teardown()


func test_power_mode_does_not_offer_pavement() -> void:
    _setup()
    _bm.place_building(_data(PAVE), SPOT)
    TestHelper.assert_eq(_ts.get_land_type(SPOT), "pavement", "fixture: paved")
    OrderSystem.set_generator(PowerOrderGenerator.new())
    var result := OrderSystem.resolve(null, SPOT, CellUtil.cell_to_world(SPOT), {})
    OrderSystem.cancel()
    TestHelper.assert_eq(result.cursor, CursorState.Type.POWER_BLOCKED, "nothing to switch")
    TestHelper.assert_eq(result.orders.size(), 0, "and no order")
    TestHelper.assert_true(not _data(PAVEMENT).can_switch_power(), "nor by its data")
    _teardown()


func test_tiberium_does_not_spread_onto_pavement() -> void:
    _setup()
    TestHelper.assert_true(_sh.is_cell_free_for_resource(SPOT), "clear ground takes it")
    _ts.set_land_type(SPOT + Vector2i(3, 0), "sand")
    TestHelper.assert_true(_sh.is_cell_free_for_resource(SPOT + Vector2i(3, 0)), "sand too")
    _bm.place_building(_data(PAVE), SPOT)
    TestHelper.assert_true(not _sh.is_cell_free_for_resource(SPOT), "pavement does not")
    _teardown()


## Orders a digging unit from `from` to a target far away and tells whether it digs.
func _digs(from: Vector2i, target: Vector2i) -> bool:
    var tank := _structure(TANK, Vector2i.ONE)
    tank.entity_type = EntityData.EntityType.VEHICLE
    tank.locomotor = "Subterranean"
    tank.speed = 5.0
    var unit := _spawn(TANK, from)
    _sh.rebuild()
    var mover := unit.get_node("MovementController") as MovementController
    mover.move_to(CellUtil.cell_to_world(target))
    TestHelper.assert_true(mover.is_moving(), "the unit moves")
    var digs := mover.is_underground()
    unit.free()
    _sh.rebuild()
    return digs


func test_subterranean_units_neither_dig_in_nor_come_up_on_pavement() -> void:
    _setup()
    var far := SPOT + Vector2i(0, 25)
    TestHelper.assert_true(_digs(far, SPOT), "fixture: that far it digs")
    _bm.place_building(_data(PAVE), SPOT)
    TestHelper.assert_true(not _digs(far, SPOT), "to pavement it drives")
    TestHelper.assert_true(not _digs(SPOT, far), "from pavement too")
    TestHelper.assert_true(_digs(far, SPOT + Vector2i(3, 0)), "beside it, it digs")
    _teardown()


## A digging unit that is on its way underground from `from` to `target`.
func _dig(from: Vector2i, target: Vector2i) -> MovementController:
    var tank := _structure(TANK, Vector2i.ONE)
    tank.entity_type = EntityData.EntityType.VEHICLE
    tank.locomotor = "Subterranean"
    tank.speed = 5.0
    var mover := _spawn(TANK, from).get_node("MovementController") as MovementController
    _sh.rebuild()
    mover.move_to(CellUtil.cell_to_world(target))
    TestHelper.assert_true(mover.is_underground(), "fixture: it digs")
    return mover


func _cell_of(mover: MovementController) -> Vector2i:
    return CellUtil.world_to_cell(mover.get_parent().global_position)


func _gap(cell: Vector2i) -> int:
    var offset := (cell - SPOT).abs()
    return maxi(offset.x, offset.y)


## Where the unit comes up: its cell when it is no longer underground.
func _surfaces_at(mover: MovementController) -> Vector2i:
    for i in 6000:
        if not mover.is_underground():
            break
        mover._physics_process(0.1)
    TestHelper.assert_true(not mover.is_underground(), "it comes up")
    return _cell_of(mover)


func test_unit_under_water_that_is_sent_to_pavement_comes_up_beside_it() -> void:
    _setup()
    _bm.place_building(_data(PAVE), SPOT)
    var lake := SPOT + Vector2i(0, 12)
    var mover := _dig(lake + Vector2i(0, 15), SPOT + Vector2i(0, -15))
    for cell in _block(lake - Vector2i(3, 3), Vector2i(7, 7)):
        _ts.set_land_type(cell, "water")
    mover.get_parent().global_position = CellUtil.cell_to_world(lake)
    _sh.rebuild()
    mover.move_to(CellUtil.cell_to_world(SPOT))
    var end := _surfaces_at(mover)
    TestHelper.assert_true(_ts.get_land_type(end) == "clear", "on clear ground: %s" % end)
    TestHelper.assert_eq(_gap(end), 1, "right beside the pavement")
    _teardown()


func test_unit_does_not_come_up_on_ground_that_was_paved_meanwhile() -> void:
    for side: int in [2, 12]:
        _setup()
        var pave := _data(PAVE)
        pave.foundation = Vector2i(side, side)
        var target := SPOT + pave.foundation / 2
        var mover := _dig(target + Vector2i(0, 25), target)
        _bm.place_building(pave, SPOT)
        TestHelper.assert_eq(_ts.get_land_type(target), "pavement", "fixture: paved")
        var end := _surfaces_at(mover)
        TestHelper.assert_eq(_ts.get_land_type(end), "clear", "%d: beside it, %s" % [side, end])
        var area := Rect2i(SPOT, pave.foundation).grow(1)
        TestHelper.assert_true(area.has_point(end), "%d: right beside it" % side)
        _teardown()


## A unit below the middle of a paved area, 25 cells before its target.
func _dig_below_pavement() -> MovementController:
    var pave := _data(PAVE)
    pave.foundation = Vector2i(8, 8)
    var middle := SPOT + Vector2i(4, 4)
    var mover := _dig(middle + Vector2i(0, 15), middle + Vector2i(0, -25))
    _bm.place_building(pave, SPOT)
    mover.get_parent().global_position = CellUtil.cell_to_world(middle)
    _sh.rebuild()
    TestHelper.assert_eq(_ts.get_land_type(_cell_of(mover)), "pavement", "fixture: below it")
    return mover


func test_unit_that_is_stopped_below_pavement_comes_up_beside_it() -> void:
    _setup()
    var mover := _dig_below_pavement()
    mover.stop()
    var end := _surfaces_at(mover)
    TestHelper.assert_eq(_ts.get_land_type(end), "clear", "beside it: %s" % end)
    TestHelper.assert_true(Rect2i(SPOT, Vector2i(8, 8)).grow(1).has_point(end), "right beside it")
    _teardown()


## Ticks the units until they rest. Returns whether they do.
func _drive(movers: Array[MovementController]) -> bool:
    for i in 6000:
        _sh._physics_process(0.05)
        for mover in movers:
            mover.tick(0.05)
        if movers.all(func(mover: MovementController) -> bool: return mover.is_idle()):
            return true
    return false


func test_stopped_unit_that_finds_its_way_up_taken_does_not_go_on_to_the_old_target() -> void:
    _setup()
    var mover := _dig_below_pavement()
    mover.stop()
    var exit := CellUtil.world_to_cell(mover.get_target_position())
    TestHelper.assert_eq(_ts.get_land_type(exit), "clear", "fixture: it digs to open ground")
    _spawn(TANK, exit)
    _sh.rebuild()
    var at_rest := _drive([mover] as Array[MovementController])
    var end := _cell_of(mover)
    TestHelper.assert_true(at_rest, "it comes to rest")
    TestHelper.assert_true(end != exit, "not in the taken cell")
    var gap := (end - exit).abs()
    TestHelper.assert_eq(maxi(gap.x, gap.y), 1, "right beside it: %s, %s" % [end, exit])
    _teardown()


func test_unit_below_pavement_stays_below_ground_for_a_near_target() -> void:
    _setup()
    var mover := _dig_below_pavement()
    var near := SPOT + Vector2i(4, 12)
    mover.move_to(CellUtil.cell_to_world(near))
    TestHelper.assert_eq(_surfaces_at(mover), near, "it comes up at the target")
    mover.get_parent().free()
    mover = _dig_below_pavement()
    mover.move_to(CellUtil.cell_to_world(SPOT + Vector2i(1, 1)))
    var end := _surfaces_at(mover)
    TestHelper.assert_eq(_ts.get_land_type(end), "clear", "paved target: beside it, %s" % end)
    _teardown()


# --- Look and maps -----------------------------------------------------------


## Share of pavement at a point, given in cells, from the ground shader.
func _share(point: Vector2) -> float:
    var ground := LatGround.new()
    ground.reload()
    var runner: RefCounted = LatShaderRunner.new(
        ground, GlobalRules.get_current().land_types.keys()
    )
    return runner.share(point, "pavement")


func test_patch_has_an_edge_all_round_and_none_inside() -> void:
    _setup()
    for cell in _block(SPOT - Vector2i.ONE, Vector2i(6, 4)):
        _ts.set_land_type(cell, "sand" if cell.x < SPOT.x + 2 else "green")
    var pave := _data(PAVE)
    _bm.place_building(pave, SPOT)
    _bm.place_building(pave, SPOT + Vector2i(2, 0))
    var from := Vector2(SPOT)
    for i in 4:
        var along := i + 0.5
        TestHelper.assert_eq(_share(from + Vector2(along, 1.0)), 1.0, "solid middle, x %d" % i)
        for z in [-0.4, 2.4]:
            TestHelper.assert_eq(_share(from + Vector2(along, z)), 0.0, "ends, %d %.1f" % [i, z])
    for z in [0.5, 1.0, 1.5]:
        TestHelper.assert_eq(_share(from + Vector2(2.0, z)), 1.0, "no edge between the two")
        TestHelper.assert_eq(_share(from + Vector2(-0.4, z)), 0.0, "sand in the west")
        TestHelper.assert_eq(_share(from + Vector2(4.4, z)), 0.0, "green in the east")
    _teardown()


func test_each_changed_cell_is_announced_once() -> void:
    _setup()
    _ts.set_land_type(SPOT, "water")
    var announced: Array[Vector2i] = []
    var listen := func(cell: Vector2i) -> void: announced.append(cell)
    _ts.land_type_changed.connect(listen)
    _bm.place_building(_data(PAVE), SPOT)
    _ts.land_type_changed.disconnect(listen)
    announced.sort()
    TestHelper.assert_eq(announced, _paved(), "minimap and ground hear of these cells")
    TestHelper.assert_eq(announced.size(), 3, "all but the water")
    _teardown()


func _load_map(json: Dictionary, parent: Node) -> Array[Dictionary]:
    var file := FileAccess.open(MAP_PATH, FileAccess.WRITE)
    file.store_string(JSON.stringify(json))
    file.close()
    var loaded := MapLoader.load_map_into(MAP_PATH, parent)
    DirAccess.remove_absolute(MAP_PATH)
    return loaded


func test_pavement_is_kept_in_a_saved_map() -> void:
    _setup()
    _bm.place_building(_data(PAVE), SPOT)
    _ts.export_to_json(MAP_PATH)
    var layer: int = _ts.get_land_layer(SPOT)
    _ts.clear()
    TestHelper.assert_eq(_paved().size(), 0, "fixture: cleared")
    _ts.import_from_json(MAP_PATH)
    DirAccess.remove_absolute(MAP_PATH)
    TestHelper.assert_eq(_paved(), _block(SPOT, Vector2i(2, 2)), "back after loading")
    TestHelper.assert_eq(_ts.get_land_layer(SPOT), layer, "on the same layer")
    _teardown()


func test_map_that_lists_pavement_as_an_entity_gets_paved_ground() -> void:
    _setup()
    var entry: Dictionary = {"id": PAVE, "cell": "%d,%d" % [SPOT.x, SPOT.y], "player_id": _pid}
    var json: Dictionary = {"version": 4, "grid_cells": [60, 60], "entities": [entry]}
    var loaded := _load_map(json, _root)
    TestHelper.assert_eq(loaded.size(), 0, "no entity")
    TestHelper.assert_eq(_paved(), _block(SPOT, Vector2i(2, 2)), "but pavement")
    _teardown()


class StubEditor:
    extends Node3D
    enum Tool { NONE, PLACE_ENTITY }
    var _active_tool: Tool = Tool.PLACE_ENTITY
    var _painted_entities: Dictionary = {}
    var _hovered_cell := Vector2i.ZERO


func test_map_editor_paints_the_ground() -> void:
    _setup()
    var editor := StubEditor.new()
    _root.add_child(editor)
    var placer := EDITOR_PLACER.new() as Node
    placer.editor = editor
    placer._selected_entity_id = PAVE
    placer._place_entity_on_cell(SPOT)
    TestHelper.assert_eq(_paved(), _block(SPOT, Vector2i(2, 2)), "painted")
    TestHelper.assert_eq(editor._painted_entities.size(), 0, "nothing saved as an entity")
    TestHelper.assert_eq(editor.get_child_count(), 0, "no entity in the editor")
    placer.free()
    _teardown()


# --- Data --------------------------------------------------------------------


func test_a_mod_can_add_its_own_terrain_modifier() -> void:
    _setup()
    var moss := LandType.new()
    moss.id = "test_moss"
    moss.is_lat = true
    var rules := GlobalRules.get_current()
    var data := _data(PAVE)
    data.to_land_type = "test_moss"
    TestHelper.assert_eq(data.validate().size(), 1, "unknown land type is reported")
    TestHelper.assert_true(not _bm.can_place(data, SPOT), "and cannot be placed or charged")
    rules.land_types["test_moss"] = moss
    TestHelper.assert_true(data.validate().is_empty(), "valid: %s" % [data.validate()])
    TestHelper.assert_true(_bm.place_building(data, SPOT), "placed")
    TestHelper.assert_eq(_ts.get_land_type(SPOT), "test_moss", "its own ground")
    TestHelper.assert_true(_sh.is_cell_free_for_resource(SPOT), "with its own rules")
    data.to_land_type = "water"
    TestHelper.assert_true(not _bm.can_place(data, SPOT + Vector2i(1, 1)), "water: refused")
    TestHelper.assert_eq(data.validate().size(), 1, "water is no LAT")
    rules.land_types.erase("test_moss")
    _teardown()
