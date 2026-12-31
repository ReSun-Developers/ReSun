extends Node

# Units whose way is closed after the path was planned: they take another way, or stop in front of
# the obstacle. They never drive into it. Factory-spawned units; walls are registered cells.

const MAP: Vector2i = Vector2i(64, 64)
const DT: float = 1.0 / 60.0
const MAX_TICKS: int = 1800
const REST_TICKS: int = 120
const WALL_X: int = 66
const GAP_Z: int = 60
const START: Vector2i = Vector2i(58, 60)
const GOAL: Vector2i = Vector2i(72, 60)
const TANK: String = "GDI_WOLVERINE"
const HOVER: String = "GDI_HOVER_MLRS"
const AMPHIBIAN: String = "GDI_AMPHIBIOUS_APC"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const CRUSHER: String = "GDI_TITAN"
const TRACKED: String = "NOD_TICK_TANK"
const UNITS: Array[String] = [TANK, TRACKED, HOVER, AMPHIBIAN, SOLDIER]

var _nodes: Array[Node3D] = []
var _solid: Array[Vector2i] = []


func _setup() -> void:
    _teardown()


func _teardown() -> void:
    for node in _nodes:
        if is_instance_valid(node):
            node.free()
    _nodes.clear()
    _open(_solid.duplicate())
    SpatialHash.instance.clear_reservations()
    SpatialHash.instance.rebuild()
    CellReservation.instance.clear()
    TerrainSystem.init_grid(MAP.x, MAP.y)
    TerrainSystem.clear()


func _close(cells: Array[Vector2i]) -> void:
    SpatialHash.instance.register_building_cells(cells)
    _solid.append_array(cells)


func _open(cells: Array[Vector2i]) -> void:
    SpatialHash.instance.unregister_building_cells(cells)
    for cell in cells:
        _solid.erase(cell)


## A wall across the whole map, and past its edges, with gaps in the given rows.
func _build_wall(gaps: Array[int]) -> void:
    var cells: Array[Vector2i] = []
    for z in range(-10, 140):
        if z not in gaps:
            cells.append(Vector2i(WALL_X, z))
    _close(cells)


func _spawn(id: String, cell: Vector2i) -> Node3D:
    return _spawn_at(id, CellUtil.cell_to_world(cell))


func _spawn_at(id: String, at: Vector3, player_id: int = 0) -> Node3D:
    var parent: Node = (Engine.get_main_loop() as SceneTree).root
    var info := {"world_pos": at, "player_id": player_id, "parent": parent}
    var entity := EntityFactory.spawn(id, info)
    _nodes.append(entity)
    SpatialHash.instance.rebuild()
    return entity


func _mc(entity: Node3D) -> MovementController:
    return entity.get_node("MovementController") as MovementController


func _cell(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position)


func _tick(units: Array[Node3D]) -> void:
    SpatialHash.instance._physics_process(DT)
    for unit in units:
        _mc(unit).tick(DT)


## Ticks until the unit has not moved for two seconds, longer than it needs to turn round.
## Returns false when it was on one of the forbidden cells. Does not ask whether it is idle:
## a hover unit never is (#594).
func _drive_to_rest(unit: Node3D, forbidden: Array[Vector2i] = _solid) -> bool:
    var units: Array[Node3D] = [unit]
    var stayed_out := true
    var still := 0
    for i in MAX_TICKS:
        var before := unit.global_position
        _tick(units)
        still = still + 1 if unit.global_position.distance_to(before) < 0.001 else 0
        if _cell(unit) in forbidden:
            stayed_out = false
        if still >= REST_TICKS and not _mc(unit).is_waiting():
            break
    TestHelper.assert_true(still >= REST_TICKS, "the unit comes to rest")
    return stayed_out


func _drive_to_column(unit: Node3D, x: int) -> void:
    var units: Array[Node3D] = [unit]
    for i in MAX_TICKS:
        if _cell(unit).x >= x:
            return
        _tick(units)
    TestHelper.fail("fixture: the unit does not reach column %d" % x)


func _count_failures(mc: MovementController) -> Array[int]:
    var failures: Array[int] = [0]
    mc.pathfinding_failed.connect(func() -> void: failures[0] += 1)
    return failures


func test_unit_stops_before_a_gap_that_a_building_closes() -> void:
    for id: String in UNITS:
        # Closed while the unit is far away, near, and right in front of it.
        for column: int in [-1, 59, 63, 65]:
            var what := "%s, closed at column %d" % [id, column]
            _setup()
            _build_wall([GAP_Z])
            var unit := _spawn(id, START)
            var mc := _mc(unit)
            var failures := _count_failures(mc)
            mc.move_to(CellUtil.cell_to_world(GOAL))
            TestHelper.assert_eq(
                CellUtil.world_to_cell(mc.get_target_position()), GOAL, "%s: on its way" % what
            )
            if column >= 0:
                _drive_to_column(unit, column)
                _close([Vector2i(WALL_X, GAP_Z)])
            var stayed_out := _drive_to_rest(unit)
            if column < 0:
                TestHelper.assert_eq(_cell(unit), GOAL, "%s: control, it gets through" % what)
                _teardown()
                continue
            TestHelper.assert_true(stayed_out, "%s: never on a building cell" % what)
            TestHelper.assert_true(_cell(unit).x < WALL_X, "%s: stays on its side" % what)
            TestHelper.assert_eq(_cell(unit).x, WALL_X - 1, "%s: goes up to the wall" % what)
            TestHelper.assert_eq(failures[0], 1, "%s: reports the lost way once" % what)
            _open([Vector2i(WALL_X, GAP_Z)])
            mc.move_to(CellUtil.cell_to_world(GOAL))
            _drive_to_rest(unit)
            TestHelper.assert_eq(_cell(unit), GOAL, "%s: a new order works" % what)
            _teardown()


func test_unit_stops_before_a_real_structure_in_the_gap() -> void:
    for id: String in UNITS:
        _setup()
        _build_wall([GAP_Z, GAP_Z + 1])
        var unit := _spawn(id, START)
        _mc(unit).move_to(CellUtil.cell_to_world(GOAL))
        _drive_to_column(unit, 62)
        var origin := Vector2i(WALL_X, GAP_Z)
        _spawn_at("GDI_POWER_PLANT", CellUtil.cell_origin_to_world(origin, Vector2i(2, 2)))
        for z in [GAP_Z, GAP_Z + 1]:
            TestHelper.assert_true(
                SpatialHash.instance.get_building_cells().has(
                    CellUtil.cell_key(Vector2i(WALL_X, z))
                ),
                "fixture: the plant closes the gap in row %d" % z
            )
        _drive_to_rest(unit)
        var cell := _cell(unit)
        TestHelper.assert_true(cell.x < WALL_X, "%s stays on its side" % id)
        TestHelper.assert_true(
            not SpatialHash.instance.get_building_cells().has(CellUtil.cell_key(cell)),
            "%s stands outside the plant" % id
        )
        _teardown()


func test_unit_takes_the_longer_way_round() -> void:
    for id: String in UNITS:
        for column: int in [60, 63, 65]:
            _setup()
            _build_wall([GAP_Z, GAP_Z + 7])
            var unit := _spawn(id, START)
            var mc := _mc(unit)
            var failures := _count_failures(mc)
            mc.move_to(CellUtil.cell_to_world(GOAL))
            _drive_to_column(unit, column)
            TestHelper.assert_eq(_cell(unit).y, GAP_Z, "fixture: it heads for the near gap")
            _close([Vector2i(WALL_X, GAP_Z)])
            # Infantry cuts corners, also at walls that were always there, so this looks at
            # the closed gap and not at the whole wall.
            var closed: Array[Vector2i] = [Vector2i(WALL_X, GAP_Z)]
            TestHelper.assert_true(_drive_to_rest(unit, closed), "%s: not through it" % id)
            TestHelper.assert_eq(_cell(unit), GOAL, "%s gets there by the other gap" % id)
            TestHelper.assert_eq(failures[0], 0, "%s has a way all the time" % id)
            _teardown()


func test_a_building_beside_the_way_changes_nothing() -> void:
    for id: String in UNITS:
        _setup()
        _build_wall([GAP_Z])
        var unit := _spawn(id, START)
        var mc := _mc(unit)
        mc.move_to(CellUtil.cell_to_world(GOAL))
        _drive_to_column(unit, 60)
        _close([Vector2i(63, GAP_Z + 1), Vector2i(63, GAP_Z - 1)])
        var searches := Pathfinder.find_path_call_count
        TestHelper.assert_true(_drive_to_rest(unit), "%s stays off the buildings" % id)
        TestHelper.assert_eq(_cell(unit), GOAL, "%s arrives" % id)
        TestHelper.assert_eq(Pathfinder.find_path_call_count, searches, "%s keeps its path" % id)
        _teardown()


## A tank parks in the only gap while another one is on its way through it.
func _block_gap_with_a_tank(mover: Node3D) -> Node3D:
    _mc(mover).move_to(CellUtil.cell_to_world(GOAL))
    _drive_to_column(mover, WALL_X - 2)
    var parked := _spawn(TANK, Vector2i(WALL_X, GAP_Z))
    var units: Array[Node3D] = [mover]
    for i in MAX_TICKS:
        if _mc(mover).is_waiting():
            break
        _tick(units)
    TestHelper.assert_true(_mc(mover).is_waiting(), "the unit waits for the gap")
    TestHelper.assert_eq(_cell(mover), Vector2i(WALL_X - 1, GAP_Z), "it waits in front of it")
    return parked


func test_unit_waits_for_a_unit_in_its_way_and_goes_on() -> void:
    for id: String in [TANK, SOLDIER]:
        _setup()
        _build_wall([GAP_Z])
        var mover := _spawn(id, START)
        var failures := _count_failures(_mc(mover))
        var parked := _block_gap_with_a_tank(mover)
        var searches := Pathfinder.find_path_call_count
        var units: Array[Node3D] = [mover]
        for i in 120:
            _tick(units)
        TestHelper.assert_true(_mc(mover).is_waiting(), "%s still waits after two seconds" % id)
        TestHelper.assert_eq(
            Pathfinder.find_path_call_count, searches, "%s does not search meanwhile" % id
        )
        parked.global_position = CellUtil.cell_to_world(GOAL + Vector2i(0, 8))
        _drive_to_rest(mover)
        TestHelper.assert_eq(_cell(mover), GOAL, "%s goes on without a new order" % id)
        TestHelper.assert_eq(failures[0], 0, "%s did not give up" % id)
        _teardown()


func test_unit_gives_up_when_the_way_stays_blocked() -> void:
    _setup()
    _build_wall([GAP_Z])
    var mover := _spawn(TANK, START)
    var mc := _mc(mover)
    var failures := _count_failures(mc)
    _block_gap_with_a_tank(mover)
    var units: Array[Node3D] = [mover]
    var ticks := 0
    while ticks < MAX_TICKS and not mc.is_idle():
        _tick(units)
        ticks += 1
    TestHelper.assert_true(mc.is_idle(), "the order ends")
    var seconds := ticks * DT
    TestHelper.assert_true(seconds > 4.0 and seconds < 8.0, "after ten looks (%.1f s)" % seconds)
    TestHelper.assert_eq(failures[0], 1, "the lost way is reported once")
    TestHelper.assert_eq(_cell(mover), Vector2i(WALL_X - 1, GAP_Z), "it stands before the gap")
    _teardown()


func test_stop_ends_the_wait() -> void:
    _setup()
    _build_wall([GAP_Z])
    var mover := _spawn(TANK, START)
    var parked := _block_gap_with_a_tank(mover)
    _mc(mover).stop()
    TestHelper.assert_true(_mc(mover).is_idle(), "the unit is idle at once")
    parked.global_position = CellUtil.cell_to_world(GOAL)
    _drive_to_rest(mover)
    TestHelper.assert_eq(_cell(mover), Vector2i(WALL_X - 1, GAP_Z), "it does not go on")
    _teardown()


func test_order_without_a_way_ends_the_move_before() -> void:
    for id: String in [TANK, SOLDIER]:
        _setup()
        # A corridor of one row, closed at both ends.
        var cells: Array[Vector2i] = []
        for x in range(57, 66):
            cells.append_array([Vector2i(x, GAP_Z - 1), Vector2i(x, GAP_Z + 1)])
        cells.append_array([Vector2i(57, GAP_Z), Vector2i(65, GAP_Z)])
        _close(cells)
        var unit := _spawn(id, Vector2i(64, GAP_Z))
        var mc := _mc(unit)
        var failures := _count_failures(mc)
        mc.move_to(CellUtil.cell_to_world(START))
        var units: Array[Node3D] = [unit]
        var ticks := 0
        while ticks < MAX_TICKS and unit.global_position.x > CellUtil.cell_to_world(START).x + 11.5:
            _tick(units)
            ticks += 1
        TestHelper.assert_true(mc.is_moving(), "fixture: it is on its way")
        TestHelper.assert_eq(_cell(unit), Vector2i(64, GAP_Z), "fixture: at the closed end")
        mc.move_to(CellUtil.cell_to_world(GOAL))
        TestHelper.assert_eq(failures[0], 1, "%s: there is no way" % id)
        _drive_to_rest(unit)
        TestHelper.assert_eq(_cell(unit), Vector2i(64, GAP_Z), "%s: the old move is over" % id)
        TestHelper.assert_true(mc.is_idle(), "%s: it is idle" % id)
        _teardown()


func test_unit_inside_a_building_still_gets_out() -> void:
    _setup()
    var cells: Array[Vector2i] = []
    for x in range(57, 62):
        for z in range(GAP_Z - 1, GAP_Z + 2):
            cells.append(Vector2i(x, z))
    _close(cells)
    var unit := _spawn(TANK, START)
    _mc(unit).exit_move(CellUtil.cell_to_world(Vector2i(64, GAP_Z)))
    _drive_to_rest(unit)
    TestHelper.assert_eq(_cell(unit), Vector2i(64, GAP_Z), "it left the building")
    _teardown()


func test_group_before_a_closed_gap_shares_the_searches() -> void:
    for id: String in [TANK, SOLDIER]:
        _setup()
        _build_wall([GAP_Z, GAP_Z + 1])
        var units: Array[Node3D] = []
        for i in 24:
            units.append(_spawn(id, Vector2i(62 - i / 6, GAP_Z - 2 + i % 6)))
        for i in units.size():
            var goal := Vector2i(76 - i / 6, GAP_Z - 2 + i % 6)
            _mc(units[i]).move_to(CellUtil.cell_to_world(goal))
        for i in 20:
            _tick(units)
        var closed_early := units.all(func(u: Node3D) -> bool: return _cell(u).x < WALL_X)
        TestHelper.assert_true(closed_early, "fixture: nobody is through yet")
        _close([Vector2i(WALL_X, GAP_Z), Vector2i(WALL_X, GAP_Z + 1)])
        var searches := Pathfinder.find_path_call_count
        var entered: Dictionary = {}
        for i in 600:
            _tick(units)
            for unit in units:
                if _cell(unit).x >= WALL_X:
                    entered[unit] = true
        TestHelper.assert_eq(entered.size(), 0, "%s: nobody enters the wall" % id)
        searches = Pathfinder.find_path_call_count - searches
        TestHelper.assert_true(searches > 0, "%s: fixture: the way was searched" % id)
        # On its own, every unit needs at least one search.
        TestHelper.assert_true(
            searches < units.size(), "%s: %d searches for %d units" % [id, searches, units.size()]
        )
        _teardown()


func test_a_unit_with_a_way_does_not_share_the_dead_end_of_one_without() -> void:
    _setup()
    _build_wall([GAP_Z + 7])
    # A closed pen at the wall, with one unit in it and one beside it.
    var pen: Array[Vector2i] = []
    for x in range(61, 66):
        pen.append_array([Vector2i(x, GAP_Z - 2), Vector2i(x, GAP_Z + 2)])
    for z in range(GAP_Z - 1, GAP_Z + 2):
        pen.append(Vector2i(61, z))
    _close(pen)
    var inside := _spawn(TANK, Vector2i(63, GAP_Z))
    var outside := _spawn(TANK, Vector2i(63, GAP_Z + 4))
    _mc(inside).move_to(CellUtil.cell_to_world(GOAL))
    _mc(outside).move_to(CellUtil.cell_to_world(GOAL + Vector2i(1, 0)))
    _drive_to_rest(inside)
    TestHelper.assert_eq(_cell(inside).x, WALL_X - 1, "control: the pen has no way out")
    _drive_to_rest(outside)
    TestHelper.assert_eq(_cell(outside), GOAL + Vector2i(1, 0), "the other one arrives")
    _teardown()


func test_a_gap_that_opens_is_found_at_once() -> void:
    _setup()
    _build_wall([])
    var first := _spawn(TANK, Vector2i(WALL_X - 1, GAP_Z))
    var second := _spawn(TANK, Vector2i(WALL_X - 1, GAP_Z + 2))
    var failures := _count_failures(_mc(first))
    _mc(first).move_to(CellUtil.cell_to_world(GOAL))
    TestHelper.assert_eq(failures[0], 1, "fixture: there is no way")
    # Not in the row of a unit, so that both have to search for it.
    _open([Vector2i(WALL_X, GAP_Z + 5)])
    _mc(second).move_to(CellUtil.cell_to_world(GOAL + Vector2i(0, 2)))
    _drive_to_rest(second)
    TestHelper.assert_eq(_cell(second), GOAL + Vector2i(0, 2), "the next unit finds the gap")
    _teardown()


# --- A lost way of one unit is not always the lost way of the next one ---


## Orders the unit alone and right after another unit has lost its way.
func _check_after_a_failure(what: String, build: Callable) -> void:
    for after_failure: bool in [false, true]:
        _setup()
        DeadEnds.clear()
        # Returns the unit without a way, the one with a way, and the goal of the second.
        var fixture: Array = build.call()
        var lost: Node3D = fixture[0]
        var unit: Node3D = fixture[1]
        var goal: Vector2i = fixture[2]
        if after_failure:
            _mc(lost).move_to(CellUtil.cell_to_world(GOAL))
            TestHelper.assert_true(
                CellUtil.world_to_cell(_mc(lost).get_target_position()) != GOAL,
                "%s: fixture: the first unit has no way" % what
            )
        _mc(unit).move_to(CellUtil.cell_to_world(goal))
        _drive_to_rest(unit)
        var order := "second" if after_failure else "alone"
        TestHelper.assert_eq(_cell(unit), goal, "%s: arrives when ordered %s" % [what, order])
        _teardown()


func test_a_crusher_drives_over_infantry_that_stops_others() -> void:
    var teams: Array[int] = []
    for player in 2:
        teams.append(PlayerManager.get_player_data(player).team_id)
        PlayerManager.get_player_data(player).team_id = player
    _check_after_a_failure(
        "crusher",
        func() -> Array:
            _build_wall([GAP_Z])
            _spawn_at(SOLDIER, CellUtil.cell_to_world(Vector2i(WALL_X, GAP_Z)), 1)
            var small := _spawn(TANK, Vector2i(62, GAP_Z + 2))
            return [small, _spawn(CRUSHER, Vector2i(62, GAP_Z + 3)), GOAL + Vector2i(0, 2)]
    )
    for player in 2:
        PlayerManager.get_player_data(player).team_id = teams[player]


func test_a_unit_that_closes_the_way_of_others_has_one_itself() -> void:
    _check_after_a_failure(
        "in the gap",
        func() -> Array:
            _build_wall([GAP_Z])
            var in_gap := _spawn(TANK, Vector2i(WALL_X, GAP_Z))
            # Something to walk round behind the gap, so that the unit has to search.
            var cells: Array[Vector2i] = []
            for z in range(GAP_Z - 3, GAP_Z + 4):
                cells.append(Vector2i(WALL_X + 3, z))
            _close(cells)
            return [_spawn(TANK, Vector2i(WALL_X - 2, GAP_Z)), in_gap, GOAL + Vector2i(1, 0)]
    )
    _check_after_a_failure(
        "edge of a block of vehicles",
        func() -> Array:
            var cells: Array[Vector2i] = []
            for z in range(GAP_Z - 6, GAP_Z + 7):
                cells.append(Vector2i(WALL_X, z))
            _close(cells)
            var block: Array[Node3D] = []
            for i in 9:
                block.append(_spawn(TANK, Vector2i(WALL_X - 1 - i / 3, GAP_Z - 1 + i % 3)))
            return [block[4], block[0], GOAL + Vector2i(1, 0)]
    )


func test_a_unit_near_the_way_out_finds_it_when_a_far_one_did_not() -> void:
    for id: String in [TANK, SOLDIER]:
        for after_failure: bool in [false, true]:
            _setup()
            DeadEnds.clear()
            _build_wall([GAP_Z + 24])
            var far := _spawn(id, START)
            var near := _spawn(id, START + Vector2i(0, 12))
            var units: Array[Node3D] = [near]
            if after_failure:
                units.append(far)
            # Under way already: a unit that stands is an obstacle for the search.
            for unit in units:
                _mc(unit).move_to(CellUtil.cell_to_world(_cell(unit) + Vector2i(5, 0)))
            for i in 60:
                _tick(units)
            if after_failure:
                _mc(far).move_to(CellUtil.cell_to_world(GOAL))
            _mc(near).move_to(CellUtil.cell_to_world(GOAL + Vector2i(0, 12)))
            for i in MAX_TICKS:
                _tick(units)
                if _mc(near).is_idle():
                    break
            var what := "%s, after a failure: %s" % [id, after_failure]
            TestHelper.assert_eq(_cell(near), GOAL + Vector2i(0, 12), "%s: arrives" % what)
            if after_failure:
                _drive_to_rest(far)
                TestHelper.assert_true(_cell(far).x < WALL_X, "%s: fixture: too far away" % what)
            _teardown()


func test_soldiers_find_the_way_round_to_a_transport() -> void:
    for after_other: bool in [false, true]:
        _setup()
        DeadEnds.clear()
        var transport := _spawn(AMPHIBIAN, START)
        # A short wall two cells beside the transport, the soldiers right behind it.
        var cells: Array[Vector2i] = []
        for z in range(START.y - 2, START.y + 3):
            cells.append(Vector2i(START.x + 2, z))
        _close(cells)
        var units: Array[Node3D] = [_spawn(SOLDIER, START + Vector2i(3, 0))]
        if after_other:
            units.push_front(_spawn(SOLDIER, START + Vector2i(3, 1)))
        for unit in units:
            (unit.get_node("PassengerComponent") as PassengerComponent)._approach(transport)
        var hold := transport.get_node("TransportComponent") as TransportComponent
        for i in MAX_TICKS:
            var walking: Array[Node3D] = []
            for unit in units:
                if unit.is_inside_tree():
                    walking.append(unit)
            if walking.is_empty():
                break
            _tick(walking)
        TestHelper.assert_eq(
            hold.current_passengers, units.size(), "all of %d board" % units.size()
        )
        _teardown()


func test_lost_ways_are_forgotten_in_game_time() -> void:
    _setup()
    _build_wall([])
    var units: Array[Node3D] = []
    for i in 3:
        units.append(_spawn(SOLDIER, Vector2i(WALL_X - 1, GAP_Z + i)))
    DeadEnds.clear()
    var searches: Array[int] = []
    for i in 3:
        if i == 2:
            for tick in MatchClock.TICKS_PER_SECOND:
                MatchClock._advance_one_tick()
        var before := Pathfinder.find_path_call_count
        _mc(units[i]).move_to(CellUtil.cell_to_world(GOAL + Vector2i(0, i)))
        searches.append(Pathfinder.find_path_call_count - before)
    TestHelper.assert_eq(searches, [1, 0, 1] as Array[int], "searches before and after a second")
    _teardown()


# --- Factories ---


func test_factory_is_free_when_a_new_unit_is_out_whatever_happens_to_its_way() -> void:
    for close: bool in [false, true]:
        _setup()
        _build_wall([GAP_Z])
        var factory := _spawn("GDI_WAR_FACTORY", Vector2i(52, GAP_Z))
        var exit := factory.get_node("ExitComponent") as ExitComponent
        var rally := factory.get_node("RallyPointComponent") as RallyPointComponent
        rally.set_rally_point(GOAL)
        var done: Array[int] = [0]
        exit.exit_completed.connect(func() -> void: done[0] += 1)
        var unit := _spawn(TANK, Vector2i(52, GAP_Z))
        exit.on_unit_produced(unit)
        exit._process(exit.exit_delay)
        exit._process(DT)
        TestHelper.assert_eq(done[0], 0, "still inside")
        _drive_to_column(unit, 55)
        exit._process(DT)
        TestHelper.assert_eq(done[0], 1, "out, and the factory goes on")
        if close:
            _close([Vector2i(WALL_X, GAP_Z)])
        _drive_to_rest(unit)
        exit._process(DT)
        TestHelper.assert_eq(_cell(unit).x < WALL_X, close, "the way is closed: %s" % close)
        TestHelper.assert_eq(done[0], 1, "the exit has ended once, way closed: %s" % close)
        _teardown()
