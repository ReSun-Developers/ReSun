extends Node

# A move ends on its target cell, whatever height the unit travels at and whatever height the
# ground has there. Factory-spawned units of every locomotor kind; only the deck is a stub.

const MAP: Vector2i = Vector2i(64, 64)
const START: Vector2i = Vector2i(60, 60)
const GOAL: Vector2i = Vector2i(66, 60)
const FAR_GOAL: Vector2i = Vector2i(80, 60)
const DT: float = 1.0 / 60.0
const MAX_TICKS: int = 1800
const HILL_STEPS: int = 3
const HOVER: String = "GDI_HOVER_MLRS"
const TANK: String = "GDI_WOLVERINE"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const JUMPJET: String = "GDI_JUMPJET_INFANTRY"
const DIGGER: String = "NOD_SUBTERRANEAN_APC"
const AMPHIBIAN: String = "GDI_AMPHIBIOUS_APC"
const AIRCRAFT: String = "GDI_ORCA_FIGHTER"


class StubBridge:
    extends Node3D
    var data: Dictionary = {}

    func get_bridge_cell_data() -> Dictionary:
        return data


var _nodes: Array[Node3D] = []


func _setup() -> void:
    _teardown()


func _teardown() -> void:
    for node in _nodes:
        if is_instance_valid(node):
            node.free()
    _nodes.clear()
    SpatialHash.instance.clear_reservations()
    SpatialHash.instance.rebuild()
    CellReservation.instance.clear()
    TerrainSystem.init_grid(MAP.x, MAP.y)
    TerrainSystem.clear()


func _spawn(id: String, cell: Vector2i) -> Node3D:
    var parent: Node = (Engine.get_main_loop() as SceneTree).root
    var entity := (
        EntityFactory
        . spawn(
            id,
            {"world_pos": CellUtil.cell_to_world(cell), "player_id": 0, "parent": parent},
        )
    )
    _nodes.append(entity)
    SpatialHash.instance.rebuild()
    # Settle at the height the unit has at rest.
    _mc(entity).tick(DT)
    return entity


func _mc(entity: Node3D) -> MovementController:
    return entity.get_node("MovementController") as MovementController


func _cell(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position)


func _tick(mc: MovementController) -> void:
    SpatialHash.instance._physics_process(DT)
    mc.tick(DT)


func _drive(mc: MovementController) -> int:
    var ticks := 0
    while ticks < MAX_TICKS and not mc.is_idle():
        _tick(mc)
        ticks += 1
    return ticks


## Raises the ground from `from_x` eastwards, one step per vertex up to HILL_STEPS.
func _raise_hill(from_x: int) -> void:
    for vx in range(from_x, from_x + 30):
        for vz in range(START.y - 12, START.y + 14):
            TerrainSystem._set_vertex_no_cascade(vx, vz, mini(vx - from_x, HILL_STEPS))
    TerrainSystem.invalidate_height_snapshot()


func _flood(from_x: int, to_x: int) -> void:
    for x in range(from_x, to_x + 1):
        for z in range(START.y - 12, START.y + 13):
            TerrainSystem.set_land_type(Vector2i(x, z), "water")


## Orders the unit to `goal` and checks that the move ends there, once.
func _check_arrival(id: String, goal: Vector2i, what: String) -> Node3D:
    var unit := _spawn(id, START)
    var mc := _mc(unit)
    var rest_above := (
        unit.global_position.y - TerrainSystem.get_height_at_world_smooth(unit.global_position)
    )
    var arrivals: Array[Vector3] = []
    mc.arrived.connect(func(at: Vector3) -> void: arrivals.append(at))
    mc.move_to(CellUtil.cell_to_world(goal))
    TestHelper.assert_true(mc.is_moving(), "%s, %s: the order is accepted" % [id, what])
    var ticks := _drive(mc)
    TestHelper.assert_true(mc.is_idle(), "%s, %s: idle after %d ticks" % [id, what, ticks])
    TestHelper.assert_eq(arrivals.size(), 1, "%s, %s: arrives once" % [id, what])
    TestHelper.assert_eq(_cell(unit), goal, "%s, %s: on its target cell" % [id, what])
    # A jumpjet comes down after the move.
    for i in 600:
        _tick(mc)
    var ground := TerrainSystem.get_height_at_world_smooth(unit.global_position)
    TestHelper.assert_true(
        absf(unit.global_position.y - ground - rest_above) < 0.05,
        "%s, %s: rests as high above the ground as before" % [id, what]
    )
    TestHelper.assert_eq(arrivals.size(), 1, "%s, %s: does not start again" % [id, what])
    return unit


func test_every_kind_of_unit_ends_its_move_on_flat_ground() -> void:
    for id: String in [HOVER, TANK, SOLDIER, JUMPJET, DIGGER, AMPHIBIAN, AIRCRAFT]:
        _setup()
        _check_arrival(id, GOAL, "flat")
        _teardown()


func test_long_moves_of_flying_and_digging_units_end() -> void:
    for id: String in [JUMPJET, DIGGER]:
        _setup()
        _check_arrival(id, FAR_GOAL, "far")
        _teardown()


func test_moves_end_on_a_slope_and_on_high_ground() -> void:
    for id: String in [HOVER, TANK, SOLDIER, JUMPJET, DIGGER]:
        for goal: Vector2i in [GOAL, GOAL + Vector2i(4, 0)]:
            _setup()
            _raise_hill(GOAL.x - 1)
            var ground := TerrainSystem.get_height_at_world_smooth(CellUtil.cell_to_world(goal))
            TestHelper.assert_true(ground > 0.5, "fixture: the goal is above the start")
            _check_arrival(id, goal, "uphill to %s" % goal)
            _teardown()


func test_moves_end_over_water() -> void:
    for id: String in [HOVER, AMPHIBIAN]:
        _setup()
        _flood(START.x + 2, GOAL.x + 4)
        _check_arrival(id, GOAL, "water")
        _teardown()


func test_hover_unit_keeps_its_height_on_the_way_and_on_arrival() -> void:
    _setup()
    var unit := _spawn(HOVER, START)
    var mc := _mc(unit)
    var height := unit.global_position.y
    TestHelper.assert_true(height > 0.5, "fixture: the unit hovers")
    var lowest := [height]
    mc.arrived.connect(func(at: Vector3) -> void: lowest[0] = minf(lowest[0], at.y))
    mc.move_to(CellUtil.cell_to_world(GOAL))
    var ticks := 0
    while ticks < MAX_TICKS and not mc.is_idle():
        _tick(mc)
        lowest[0] = minf(lowest[0], unit.global_position.y)
        ticks += 1
    TestHelper.assert_eq(_cell(unit), GOAL, "the unit got there")
    TestHelper.assert_true(absf(lowest[0] - height) < 0.05, "it never touches the ground")
    _teardown()


func test_hover_unit_that_waited_for_its_cell_settles_at_hover_height() -> void:
    _setup()
    var unit := _spawn(HOVER, START)
    var blocker := _spawn(TANK, GOAL + Vector2i(0, 6))
    var mc := _mc(unit)
    mc._wait_threshold = 100.0
    var height := unit.global_position.y
    mc.move_to(CellUtil.cell_to_world(GOAL))
    blocker.global_position = CellUtil.cell_to_world(GOAL)
    var ticks := 0
    while ticks < MAX_TICKS and not mc.is_waiting():
        _tick(mc)
        ticks += 1
    TestHelper.assert_true(mc.is_waiting(), "fixture: the unit waits for its cell")
    blocker.global_position = CellUtil.cell_to_world(GOAL + Vector2i(0, 6))
    var lowest := unit.global_position.y
    ticks = 0
    while ticks < MAX_TICKS and not mc.is_idle():
        _tick(mc)
        lowest = minf(lowest, unit.global_position.y)
        ticks += 1
    TestHelper.assert_true(mc.is_idle(), "the wait ends")
    TestHelper.assert_eq(_cell(unit), GOAL, "on the target cell")
    TestHelper.assert_true(absf(lowest - height) < 0.05, "it does not sink to the ground")
    _teardown()


func test_stop_ends_on_high_ground() -> void:
    for id: String in [HOVER, TANK, SOLDIER, DIGGER]:
        _setup()
        _raise_hill(START.x - 10)
        var unit := _spawn(id, START)
        var mc := _mc(unit)
        TestHelper.assert_true(unit.global_position.y > 2.0, "fixture: high ground")
        # Diagonal, so that the next cell centre is more than a cell away.
        mc.move_to(CellUtil.cell_to_world(START + Vector2i(5, 5)))
        var ticks := 0
        while ticks < MAX_TICKS and mc.get_state() != MovementController.State.MOVING:
            _tick(mc)
            ticks += 1
        TestHelper.assert_eq(mc.get_state(), MovementController.State.MOVING, "fixture: it drives")
        mc.stop()
        _drive(mc)
        TestHelper.assert_true(mc.is_idle(), "%s: a stopped unit comes to rest" % id)
        _teardown()


func test_straight_move_on_a_deck_ends() -> void:
    _setup()
    var deck_y := float(HILL_STEPS) * TerrainSystem.HEIGHT_STEP
    for x in 3:
        var bridge := StubBridge.new()
        bridge.data = {"surface_height": deck_y, "is_end": false, "piece_id": "deck", "level": 1}
        bridge.add_to_group("bridge")
        (Engine.get_main_loop() as SceneTree).root.add_child(bridge)
        bridge.global_position = CellUtil.cell_to_world(START + Vector2i(x, 0))
        _nodes.append(bridge)
    var unit := _spawn(TANK, START)
    unit.global_position.y = deck_y
    unit.global_position.x += 0.4 * CellUtil.CELL_SIZE
    var mc := _mc(unit)
    mc._idle_snapped = false
    mc.tick(DT)
    TestHelper.assert_eq(mc.get_surface_level(), 1, "fixture stands on the deck")
    mc.move_to_point(CellUtil.cell_to_world(START))
    _drive(mc)
    TestHelper.assert_true(mc.is_idle(), "the short move ends")
    TestHelper.assert_true(absf(unit.global_position.y - deck_y) < 0.05, "still on the deck")
    _teardown()


func test_braking_starts_at_the_same_ground_distance_at_every_height() -> void:
    var speeds: Array[float] = []
    for hover_height: float in [0.0, 6.0]:
        _setup()
        var unit := _spawn(TANK, START)
        var mc := _mc(unit)
        var loco := mc._locomotor_data.duplicate() as Locomotor
        loco.is_hover = true
        loco.accelerate = false
        loco.decelerate = true
        loco.hover_height_override = hover_height
        mc.apply_locomotor(loco)
        mc._hover_height = hover_height
        mc._speed_jitter = 1.0
        mc.tick(DT)
        mc._idle_snapped = false
        mc.tick(DT)
        mc.move_to(CellUtil.cell_to_world(GOAL))
        var goal := CellUtil.cell_to_world(GOAL)
        var ticks := 0
        while ticks < MAX_TICKS and unit.global_position.x < goal.x - 0.3:
            _tick(mc)
            ticks += 1
        TestHelper.assert_true(
            mc._ramp_speed < mc.move_speed, "the unit brakes from height %s" % hover_height
        )
        speeds.append(mc._ramp_speed)
        _teardown()
    TestHelper.assert_true(
        absf(speeds[0] - speeds[1]) < 0.1 * speeds[0], "braking speeds %s" % [speeds]
    )


func test_soldier_and_flying_jumpjet_board_a_transport() -> void:
    for id: String in [SOLDIER, JUMPJET]:
        for steps: int in [4, 14]:
            _setup()
            var transport := _spawn(AMPHIBIAN, START + Vector2i(steps, 0))
            var unit := _spawn(id, START)
            var hold := transport.get_node("TransportComponent") as TransportComponent
            TestHelper.assert_eq(hold.current_passengers, 0, "fixture: the transport is empty")
            (unit.get_node("PassengerComponent") as PassengerComponent)._approach(transport)
            var ticks := 0
            while ticks < MAX_TICKS and hold.current_passengers == 0:
                _tick(_mc(unit))
                ticks += 1
            TestHelper.assert_eq(
                hold.current_passengers, 1, "%s boards from %d cells" % [id, steps]
            )
            _teardown()


func test_high_ground_does_not_make_a_short_way_long_enough_to_fly() -> void:
    for plateau: bool in [false, true]:
        _setup()
        if plateau:
            for vx in range(START.x - 12, START.x + 14):
                for vz in range(START.y - 12, START.y + 14):
                    TerrainSystem._set_vertex_no_cascade(vx, vz, TerrainSystem.MAX_HEIGHT)
            TerrainSystem.invalidate_height_snapshot()
        var unit := _spawn(JUMPJET, START)
        var mc := _mc(unit)
        # Just below the distance from which a jumpjet flies.
        var goal := CellUtil.cell_to_world(START + Vector2i(7, 7))
        mc.move_to(goal)
        TestHelper.assert_true(mc.is_moving(), "fixture: the order is accepted")
        TestHelper.assert_true(not mc.is_airborne_jumpjet(), "it walks, plateau %s" % plateau)
        mc.move_to(CellUtil.cell_to_world(START + Vector2i(8, 8)))
        TestHelper.assert_true(mc.is_airborne_jumpjet(), "control: it flies farther")
        _teardown()
