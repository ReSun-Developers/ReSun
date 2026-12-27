extends Node

# Where a unit goes that cannot stay on the ordered cell: with a crowd, a wall or water around
# that cell (#648), and how a vehicle leaves a taken cell in which it is shut in (#649).

const MAP: Vector2i = Vector2i(64, 64)
const CELL: Vector2i = Vector2i(60, 60)
const DT: float = 1.0 / 60.0
const TANK: String = "GDI_WOLVERINE"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"

var _units: Array[Node3D] = []
var _buildings: Array[Vector2i] = []


func _setup() -> void:
    _teardown()
    # The speeds are random.
    seed(1)


func _teardown() -> void:
    DeadEnds.clear()
    # Kept for a frame, and all tests run in one.
    MovementController._scattered_this_frame.clear()
    for unit in _units:
        if is_instance_valid(unit):
            unit.free()
    _units.clear()
    SpatialHash.instance.unregister_building_cells(_buildings)
    _buildings.clear()
    SpatialHash.instance.clear_reservations()
    SpatialHash.instance.rebuild()
    CellReservation.instance.clear()
    TerrainSystem.init_grid(MAP.x, MAP.y)
    TerrainSystem.clear()


## Cells are offsets from CELL everywhere below.
func _spawn(id: String, offset: Vector2i) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CELL + offset),
        "player_id": 0,
        "parent": (Engine.get_main_loop() as SceneTree).root,
    }
    var unit := EntityFactory.spawn(id, info) as Node3D
    _units.append(unit)
    SpatialHash.instance.rebuild()
    return unit


func _build(offsets: Array[Vector2i]) -> void:
    for offset in offsets:
        _buildings.append(CELL + offset)
    SpatialHash.instance.register_building_cells(_buildings)


## The river leaves no way round: it goes across the whole map.
func _dig_river(x: int, width: int) -> void:
    for z in MAP.y * 2:
        for i in width:
            TerrainSystem.set_land_type(Vector2i(CELL.x + x + i, z), "water")


func _mc(unit: Node3D) -> MovementController:
    return unit.get_node("MovementController") as MovementController


func _cell(unit: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(unit.global_position) - CELL


func _destination(unit: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(_mc(unit).get_target_position()) - CELL


func _is_water(offset: Vector2i) -> bool:
    return TerrainSystem.get_land_type(CELL + offset) == "water"


static func _distance(offset: Vector2i) -> int:
    return maxi(absi(offset.x), absi(offset.y))


func _square(radius: int) -> Array[Vector2i]:
    var offsets: Array[Vector2i] = []
    for x in range(-radius, radius + 1):
        for z in range(-radius, radius + 1):
            offsets.append(Vector2i(x, z))
    return offsets


## Ticks all units until they rest. Returns whether they do. `each_tick` sees every step.
func _drive(seconds: float, each_tick: Callable = Callable()) -> bool:
    for i in int(seconds / DT):
        SpatialHash.instance._physics_process(DT)
        for unit in _units:
            _mc(unit).tick(DT)
        if each_tick.is_valid():
            each_tick.call()
        if _units.all(func(unit: Node3D) -> bool: return _mc(unit).is_idle()):
            return true
    return false


func test_tank_that_loses_its_cell_again_stays_next_to_the_ordered_one() -> void:
    _setup()
    _spawn("GDI_TITAN", Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(-8, 0))
    _mc(tank).move_to(CellUtil.cell_to_world(CELL))
    TestHelper.assert_eq(_destination(tank), Vector2i(-1, 0), "fixture: beside the ordered cell")
    _drive(1.5)
    TestHelper.assert_true(_cell(tank).x in [-6, -5, -4, -3], "fixture: %s" % _cell(tank))
    # The cells in front of the ordered one are taken now, those behind them are not.
    for z in [-1, 0, 1]:
        _spawn("GDI_TITAN", Vector2i(-1, z))
    var at_rest := _drive(30.0)
    var rest := _cell(tank)
    _teardown()
    TestHelper.assert_true(at_rest, "it comes to rest")
    TestHelper.assert_eq(_distance(rest), 1, "next to the ordered cell: %s" % rest)


func test_unit_sent_into_a_large_crowd_goes_to_its_edge() -> void:
    _setup()
    # More than a search for a way to the middle could get around: that one costs the most.
    _build(_square(5))
    var tank := _spawn(TANK, Vector2i(-12, 0))
    var searches := Pathfinder.find_path_call_count
    _mc(tank).move_to(CellUtil.cell_to_world(CELL))
    searches = Pathfinder.find_path_call_count - searches
    var destination := _destination(tank)
    _teardown()
    TestHelper.assert_eq(destination, Vector2i(-6, 0), "the first free cell on its side")
    TestHelper.assert_eq(searches, 0, "and it drives straight there")


func test_group_finds_the_way_round_a_wall() -> void:
    _setup()
    # A wall around the goal, open on the side away from the group.
    var wall: Array[Vector2i] = []
    for offset in _square(6):
        if _distance(offset) == 6 and offset != Vector2i(-6, 0):
            wall.append(offset)
    _build(wall)
    for i in 12:
        _spawn(TANK, Vector2i(9 + 2 * (i / 4), 2 * (i % 4) - 3))
    for unit in _units:
        _mc(unit).move_to(CellUtil.cell_to_world(CELL))
    var at_rest := _drive(60.0)
    var outside := _units.map(_cell).filter(func(c: Vector2i) -> bool: return _distance(c) > 6)
    _teardown()
    TestHelper.assert_true(at_rest, "all come to rest")
    TestHelper.assert_eq(outside, [], "nobody stays outside: there is a way in for all")


func test_group_sent_to_a_river_bank_stays_on_this_side() -> void:
    for id: String in [TANK, SOLDIER]:
        _setup()
        _dig_river(1, 1)
        for i in 12:
            _spawn(id, Vector2i(-8 - 2 * (i / 4), 2 * (i % 4) - 3))
        var searches := Pathfinder.find_path_call_count
        for unit in _units:
            _mc(unit).move_to(CellUtil.cell_to_world(CELL))
        searches = Pathfinder.find_path_call_count - searches
        var destinations := _units.map(_destination)
        var at_rest := _drive(60.0)
        var cells := _units.map(_cell)
        _teardown()
        var is_wrong := func(c: Vector2i) -> bool: return c.x > 0 or _distance(c) > 4
        TestHelper.assert_eq(destinations.filter(is_wrong), [], "%s: sent to this bank" % id)
        TestHelper.assert_eq(searches, 0, "%s: without a search across the river" % id)
        TestHelper.assert_true(at_rest, "%s: all come to rest" % id)
        TestHelper.assert_eq(cells.filter(is_wrong), [], "%s: they rest on it" % id)


func test_cell_on_this_side_of_a_river_goes_before_a_nearer_one() -> void:
    for has_river: bool in [false, true]:
        _setup()
        if has_river:
            _dig_river(1, 1)
        var taken := _square(1)
        for x in range(-2, 2):
            taken.append(Vector2i(x, -2))
        for offset in taken:
            if not (has_river and offset.x == 1):
                _spawn("GDI_TITAN", offset)
        var tank := _spawn(TANK, Vector2i(0, -8))
        _mc(tank).move_to(CellUtil.cell_to_world(CELL))
        var destination := _destination(tank)
        _teardown()
        if has_river:
            TestHelper.assert_eq(destination, Vector2i(-2, -1), "the nearest on this side")
        else:
            TestHelper.assert_eq(destination, Vector2i(2, -2), "control: the nearest of all")


func test_water_around_the_ordered_cell_is_no_replacement() -> void:
    _setup()
    for offset in _square(1):
        if offset != Vector2i.ZERO:
            TerrainSystem.set_land_type(CELL + offset, "water")
    _spawn("GDI_TITAN", Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(-8, 0))
    var searches := Pathfinder.find_path_call_count
    _mc(tank).move_to(CellUtil.cell_to_world(CELL))
    searches = Pathfinder.find_path_call_count - searches
    var destination := _destination(tank)
    _teardown()
    TestHelper.assert_eq(destination, Vector2i(-2, 0), "the nearest cell on land")
    TestHelper.assert_eq(searches, 0, "without a search for a way into the water")


func test_side_of_a_cell_changes_with_the_buildings() -> void:
    _setup()
    var mover := _mc(_spawn(TANK, Vector2i.ZERO)).get_locomotor_data()
    var is_near := func() -> bool:
        return DeadEnds.is_same_side(mover, CELL, 0, CELL + Vector2i(3, 0), 0)
    TestHelper.assert_true(is_near.call(), "control: open ground")
    var wall: Array[Vector2i] = []
    for z in range(-9, 10):
        wall.append(Vector2i(2, z))
    _build(wall)
    TestHelper.assert_true(not is_near.call(), "a wall between")
    SpatialHash.instance.unregister_building_cells(_buildings)
    TestHelper.assert_true(is_near.call(), "the wall is gone")
    _teardown()


func test_units_that_make_room_do_not_go_into_the_water() -> void:
    for has_water: bool in [false, true]:
        _setup()
        for offset in _square(2):
            if has_water and _distance(offset) == 2:
                TerrainSystem.set_land_type(CELL + offset, "water")
        for offset in _square(1):
            _spawn(TANK, offset)
        var middle := _units[4]
        TestHelper.assert_eq(_cell(middle), Vector2i.ZERO, "fixture: shut in by the others")
        var searches := Pathfinder.find_path_call_count
        _mc(middle)._scatter_blockers()
        searches = Pathfinder.find_path_call_count - searches
        var moving := _units.filter(func(unit: Node3D) -> bool: return not _mc(unit).is_idle())
        _teardown()
        if has_water:
            TestHelper.assert_eq(moving.size(), 0, "they stay on land")
            TestHelper.assert_eq(searches, 0, "without a search for a way into the water")
        else:
            TestHelper.assert_true(moving.size() > 0, "control: they make room")


func test_soldier_without_a_way_stops_before_the_water() -> void:
    _setup()
    _dig_river(-2, 2)
    var soldier := _spawn(SOLDIER, Vector2i(-6, 0))
    _mc(soldier).move_to(CellUtil.cell_to_world(CELL + Vector2i(2, 0)))
    var wet: Array[Vector2i] = []
    var look := func() -> void:
        if _is_water(_cell(soldier)):
            wet.append(_cell(soldier))
    var at_rest := _drive(30.0, look)
    var rest := _cell(soldier)
    _teardown()
    TestHelper.assert_true(at_rest, "the soldier comes to rest")
    TestHelper.assert_eq(wet, [] as Array[Vector2i], "never in the water")
    TestHelper.assert_eq(rest.x, -3, "but on the bank: %s" % rest)


## A tank that turns in CELL with another one gets a stop order. Titans stand around both, with
## `corner` on (1, 0), and the only free cell is `way_out`. Returns the cells the tank was on.
func _leave_the_crowd(way_out: Vector2i, corner: String) -> Array[Vector2i]:
    _setup()
    var tank := _spawn(TANK, Vector2i.ZERO)
    # Away from where it looks, so it has to turn first.
    _mc(tank).move_to(tank.global_position + tank.global_basis.z * 6.0 * CellUtil.CELL_SIZE)
    _mc(tank).tick(DT)
    for offset in _square(4):
        if offset in [Vector2i.ZERO, way_out]:
            continue
        if offset == Vector2i(1, 0) and corner == "building":
            _build([offset])
        elif offset != Vector2i(1, 0) and _distance(offset) == 1:
            _spawn("GDI_TITAN", offset)
        else:
            TerrainSystem.set_land_type(CELL + offset, "water")
    _spawn(TANK, Vector2i.ZERO)
    TestHelper.assert_eq(
        _mc(tank).get_state(), MovementController.State.ROTATING, "fixture: it turns"
    )
    _mc(tank).stop()
    var cells: Array[Vector2i] = []
    var look := func() -> void:
        if cells.is_empty() or cells[-1] != _cell(tank):
            cells.append(_cell(tank))
    TestHelper.assert_true(_drive(20.0, look), "all rest, %s before %s" % [corner, way_out])
    _teardown()
    return cells


func test_tank_leaves_a_crowd_only_where_the_line_is_clear() -> void:
    for corner: String in ["building", "water"]:
        var cells := _leave_the_crowd(Vector2i(1, 2), corner)
        TestHelper.assert_eq(cells[-1], Vector2i(1, 2), "past the %s it gets out" % corner)
        # The straight line to this one goes over the corner.
        cells = _leave_the_crowd(Vector2i(2, 1), corner)
        TestHelper.assert_true(Vector2i(1, 0) not in cells, "not over %s: %s" % [corner, cells])


func test_tank_that_centres_itself_forgets_its_last_order() -> void:
    _setup()
    var tank := _spawn(TANK, Vector2i.ZERO)
    _mc(tank).move_to(CellUtil.cell_to_world(CELL + Vector2i(-14, 14)))
    _mc(tank).tick(DT)
    _mc(tank).stop()
    TestHelper.assert_true(_mc(tank).is_idle(), "fixture: that order is over")
    tank.global_position += Vector3(0.3, 0.0, 0.0) * CellUtil.CELL_SIZE
    _spawn("GDI_TITAN", Vector2i.ZERO)
    # As before it deploys. The other one has taken the cell.
    _mc(tank).move_to_point(CellUtil.cell_to_world(CELL))
    var at_rest := _drive(40.0)
    var rest := _cell(tank)
    _teardown()
    TestHelper.assert_true(at_rest, "it comes to rest")
    TestHelper.assert_eq(_distance(rest), 1, "beside the cell: %s" % rest)
