extends Node

# Order-to-arrival behaviour of moves whose destination is the unit's own cell or also that of
# other units, of re-targets on a bridge deck, and of the sub-slot claim of an unreachable order.
# Real units and the real SpatialHash registry; only the deck pieces are stubs.

const MAP: Vector2i = Vector2i(64, 64)
const CELL: Vector2i = Vector2i(60, 60)
const DT: float = 1.0 / 60.0
const MAX_TICKS: int = 1800
const DECK_STEPS: int = 4
## Two-lane deck running along x, so a blocked lane leaves a way round on the deck.
const DECK_START: Vector2i = Vector2i(58, 60)
const DECK_LENGTH: int = 6


class StubBridge:
    extends Node3D
    var data: Dictionary = {}

    func get_bridge_cell_data() -> Dictionary:
        return data


var _nodes: Array[Node3D] = []
var _buildings: Array[Vector2i] = []


func _setup() -> void:
    _teardown()
    TerrainSystem.init_grid(MAP.x, MAP.y)
    TerrainSystem.clear()


func _teardown() -> void:
    for node in _nodes:
        if is_instance_valid(node):
            node.free()
    _nodes.clear()
    SpatialHash.instance.unregister_building_cells(_buildings)
    _buildings.clear()
    SpatialHash.instance.clear_reservations()
    SpatialHash.instance.rebuild()
    CellReservation.instance.clear()
    TerrainSystem.init_grid(MAP.x, MAP.y)
    TerrainSystem.clear()


func _spawn(id: String, cell: Vector2i, player_id: int = 0) -> Node3D:
    var parent: Node = (Engine.get_main_loop() as SceneTree).root
    var entity := (
        EntityFactory
        . spawn(
            id,
            {"world_pos": CellUtil.cell_to_world(cell), "player_id": player_id, "parent": parent},
        )
    )
    _nodes.append(entity)
    SpatialHash.instance.rebuild()
    return entity


func _mc(entity: Node3D) -> MovementController:
    return entity.get_node("MovementController") as MovementController


func _cell(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position)


## Counts the controller's order signals into a dictionary.
func _watch(mc: MovementController) -> Dictionary:
    var seen: Dictionary = {"started": 0, "arrived": 0, "failed": 0}
    mc.movement_started.connect(func() -> void: seen["started"] += 1)
    mc.arrived.connect(func(_p: Vector3) -> void: seen["arrived"] += 1)
    mc.pathfinding_failed.connect(func() -> void: seen["failed"] += 1)
    return seen


## Ticks the grid and one controller until it is idle; returns the ticks used.
func _drive(mc: MovementController) -> int:
    var ticks := 0
    while ticks < MAX_TICKS and not mc.is_idle():
        SpatialHash.instance._physics_process(DT)
        mc.tick(DT)
        ticks += 1
    return ticks


func test_vehicle_ordered_to_its_own_cell_settles_and_arrives() -> void:
    for offset: Vector3 in [Vector3.ZERO, Vector3(-0.4, 0.0, 0.3) * CellUtil.CELL_SIZE]:
        _setup()
        var tank := _spawn("GDI_WOLVERINE", CELL)
        tank.global_position += offset
        SpatialHash.instance.rebuild()
        TestHelper.assert_eq(_cell(tank), CELL, "fixture stands on its own cell")
        var mc := _mc(tank)
        var seen := _watch(mc)
        mc.move_to(CellUtil.cell_to_world(CELL))
        _drive(mc)
        TestHelper.assert_eq(
            seen, {"started": 1, "arrived": 1, "failed": 0}, "own-cell order from %s" % offset
        )
        TestHelper.assert_eq(_cell(tank), CELL, "the unit did not wander off its cell")
        var flat := tank.global_position - CellUtil.cell_to_world(CELL)
        flat.y = 0.0
        TestHelper.assert_true(flat.length() < 0.01, "the unit settled on the cell centre")
        _teardown()


func test_harvester_standing_on_the_dock_cell_docks() -> void:
    _setup()
    var refinery := _spawn("GDI_REFINERY", CELL)
    var dock := refinery.get_node("DockHostComponent") as DockHostComponent
    var harvester := _spawn("GDI_HARVESTER", dock._dock_cell)
    var client := harvester.get_node("DockClientComponent") as DockClientComponent
    TestHelper.assert_eq(_cell(harvester), dock._dock_cell, "harvester stands on the dock cell")
    TestHelper.assert_true(client.seek_dock(harvester, refinery), "the refinery accepts it")
    TestHelper.assert_eq(client.get_state(), DockClientComponent.State.MOVING, "it seeks the dock")
    _drive(_mc(harvester))
    TestHelper.assert_eq(
        client.get_state(), DockClientComponent.State.ROTATING, "it starts the docking sequence"
    )
    _teardown()


func test_off_centre_attacker_closes_in_from_its_own_cell() -> void:
    _setup()
    var tank := _spawn("GDI_WOLVERINE", CELL)
    # Out of range where it stands, in range from its own cell's centre.
    tank.global_position.x -= 0.45 * CellUtil.CELL_SIZE
    var combat := tank.get_node("CombatComponent") as CombatComponent
    var weapon_range: float = combat._longest_range_weapon().attack_range * CellUtil.CELL_SIZE
    var enemy := _spawn("NOD_LIGHT_INFANTRY", CELL + Vector2i(8, 0), 1)
    enemy.global_position = (
        tank.global_position + Vector3(weapon_range + 0.2 * CellUtil.CELL_SIZE, 0.0, 0.0)
    )
    SpatialHash.instance.rebuild()
    var mc := _mc(tank)
    var seen := _watch(mc)
    combat.set_target(enemy)
    combat._move_toward_target()
    _drive(mc)
    TestHelper.assert_eq(seen["failed"], 0, "the approach is not reported as a path failure")
    TestHelper.assert_eq(seen["arrived"], 1, "the approach was driven")
    var gap := enemy.global_position - tank.global_position
    gap.y = 0.0
    TestHelper.assert_true(gap.length() <= weapon_range, "the attacker stops inside weapon range")
    _teardown()


func test_unreachable_order_keeps_no_sub_slot_claim() -> void:
    _setup()
    var soldier := _spawn("GDI_LIGHT_INFANTRY", CELL)
    var mc := _mc(soldier)
    var seen := _watch(mc)
    var goal := CELL + Vector2i(5, 0)
    # Control: the same order holds a claim while its destination is reachable.
    mc.move_to(CellUtil.cell_to_world(goal))
    TestHelper.assert_eq(CellReservation.instance.get_claim_count(goal), 1, "reachable: claimed")
    mc._finish_stop()
    TestHelper.assert_eq(CellReservation.instance.get_claim_count(goal), 0, "stop drops the claim")
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            if dx != 0 or dz != 0:
                _buildings.append(CELL + Vector2i(dx, dz))
    SpatialHash.instance.register_building_cells(_buildings)
    mc.move_to(CellUtil.cell_to_world(goal))
    TestHelper.assert_eq(seen["failed"], 1, "a walled-in soldier finds no path")
    TestHelper.assert_eq(CellReservation.instance.get_claim_count(goal), 0, "no claim is left")
    TestHelper.assert_true(not mc.has_sub_slot(), "no booking is left")
    _teardown()


func _build_deck() -> void:
    for x in DECK_LENGTH:
        for lane in 2:
            var bridge := StubBridge.new()
            bridge.data = {
                "surface_height": float(DECK_STEPS) * TerrainSystem.HEIGHT_STEP,
                "is_end": false,
                "piece_id": "deck",
                "level": 1,
            }
            bridge.add_to_group("bridge")
            (Engine.get_main_loop() as SceneTree).root.add_child(bridge)
            bridge.global_position = CellUtil.cell_to_world(DECK_START + Vector2i(x, lane))
            _nodes.append(bridge)
    SpatialHash.instance.rebuild()


func _spawn_on_deck(cell: Vector2i) -> Node3D:
    var tank := _spawn("GDI_WOLVERINE", cell)
    tank.global_position.y = float(DECK_STEPS) * TerrainSystem.HEIGHT_STEP
    _mc(tank).tick(DT)
    SpatialHash.instance.rebuild()
    TestHelper.assert_eq(_mc(tank).get_surface_level(), 1, "fixture stands on the deck")
    return tank


func test_repair_on_a_deck_stays_on_the_deck() -> void:
    _setup()
    _build_deck()
    var tank := _spawn_on_deck(DECK_START)
    var mc := _mc(tank)
    mc.move_speed = 1.0
    var seen := _watch(mc)
    var goal := DECK_START + Vector2i(DECK_LENGTH - 1, 0)
    mc.player_move(CellUtil.cell_to_world(goal), null, null, 1)
    TestHelper.assert_eq(seen["started"], 1, "the deck order was accepted")
    # Ground traffic under the goal is on another surface.
    _spawn("GDI_WOLVERINE", goal)
    # A second tank parks on the lane ahead after the path was planned.
    var blocked := DECK_START + Vector2i(2, 0)
    TestHelper.assert_true(mc.get_remaining_path_cells().has(blocked), "the lane is on the path")
    _spawn_on_deck(blocked)
    _drive(mc)
    TestHelper.assert_eq(seen["failed"], 0, "the repaired path is found")
    TestHelper.assert_eq(_cell(tank), goal, "the tank drives round the blocker to its goal")
    TestHelper.assert_eq(mc.get_surface_level(), 1, "it is still on the deck")
    _teardown()


func test_approach_on_a_deck_ignores_the_unit_parked_below() -> void:
    _setup()
    _build_deck()
    var goal := DECK_START + Vector2i(3, 0)
    var tank := _spawn_on_deck(DECK_START)
    var below := _spawn("GDI_WOLVERINE", goal)
    _mc(below).tick(DT)
    SpatialHash.instance.rebuild()
    TestHelper.assert_eq(_mc(below).get_surface_level(), 0, "the parked tank is on the ground")
    var mc := _mc(tank)
    mc.approach(CellUtil.cell_to_world(goal))
    _drive(mc)
    TestHelper.assert_eq(_cell(tank), goal, "the approach is not relocated")
    TestHelper.assert_eq(mc.get_surface_level(), 1, "the tank is still on the deck")
    _teardown()


## Ticks a ground tank needs to climb onto the deck and cross it.
func _ticks_to_cross_onto_deck(building_below: bool) -> int:
    _setup()
    _build_deck()
    var start := DECK_START - Vector2i(1, 0)
    for vx in [start.x, start.x + 1]:
        for vz in [start.y, start.y + 1]:
            TerrainSystem._set_vertex_no_cascade(vx, vz, DECK_STEPS)
    TerrainSystem.invalidate_height_snapshot()
    var tank := _spawn("GDI_WOLVERINE", start)
    var mc := _mc(tank)
    mc.move_speed = 0.5
    mc._speed_jitter = 1.0
    if building_below:
        _buildings = [DECK_START]
        SpatialHash.instance.register_building_cells(_buildings)
    var goal := DECK_START + Vector2i(3, 0)
    TestHelper.assert_eq(mc.get_surface_level(), 0, "fixture starts on the ground")
    mc.player_move(CellUtil.cell_to_world(goal), null, null, 1)
    TestHelper.assert_true(not mc.is_idle(), "the deck is reachable from the raised ground")
    var ticks := _drive(mc)
    TestHelper.assert_eq(_cell(tank), goal, "the tank crosses to its goal")
    _teardown()
    return ticks


func test_building_under_the_next_deck_cell_does_not_disturb_the_move() -> void:
    var clear_ticks := _ticks_to_cross_onto_deck(false)
    TestHelper.assert_true(clear_ticks > 60, "the crossing outlasts the path-repair interval")
    TestHelper.assert_eq(
        _ticks_to_cross_onto_deck(true), clear_ticks, "a building below costs the crossing nothing"
    )


func test_bib_under_a_deck_does_not_refuse_a_sub_slot() -> void:
    _setup()
    _build_deck()
    var soldier := _spawn("GDI_LIGHT_INFANTRY", CELL + Vector2i(0, 4))
    var bibs: Array[Vector2i] = [DECK_START]
    SpatialHash.instance.register_bib_cells(bibs)
    var mc := _mc(soldier)
    var on_ground := mc._find_nearest_free_sub_slot_cell(DECK_START, false, 0)
    var on_deck := mc._find_nearest_free_sub_slot_cell(DECK_START, false, 1)
    SpatialHash.instance.unregister_bib_cells(bibs)
    TestHelper.assert_true(on_ground != DECK_START, "a bib refuses its ground cell")
    TestHelper.assert_eq(on_deck, DECK_START, "the deck above it stays available")
    _teardown()


## Sends one tank from each offset to CELL, all with the same speed and patience. Returns
## the offsets from CELL at which they rest, or an empty array when one is still moving.
func _rest_after_common_order(offsets: Array[Vector2i]) -> Array[Vector2i]:
    var tanks: Array[Node3D] = []
    for offset in offsets:
        var tank := _spawn("GDI_WOLVERINE", CELL + offset)
        _mc(tank)._speed_jitter = 1.0
        _mc(tank)._wait_threshold = 0.3
        tanks.append(tank)
    for tank in tanks:
        _mc(tank).move_to(CellUtil.cell_to_world(CELL))
    for i in int(20.0 / DT):
        SpatialHash.instance._physics_process(DT)
        for tank in tanks:
            _mc(tank).tick(DT)
    var rest: Array[Vector2i] = []
    for tank in tanks:
        if not _mc(tank).is_idle():
            return []
        rest.append(_cell(tank) - CELL)
    return rest


func test_vehicles_that_reach_one_cell_together_part() -> void:
    var groups: Array[Array] = [
        [Vector2i(-4, 0)],
        [Vector2i(-4, 0), Vector2i(4, 0)],
        [Vector2i(-4, 0), Vector2i(0, 4)],
        [Vector2i(-4, 0), Vector2i(4, 0), Vector2i(0, -4), Vector2i(0, 4)],
    ]
    for group in groups:
        _setup()
        var offsets: Array[Vector2i] = []
        offsets.assign(group)
        var rest := _rest_after_common_order(offsets)
        _teardown()
        TestHelper.assert_eq(rest.size(), group.size(), "all come to rest, from %s" % [group])
        TestHelper.assert_eq(rest.count(Vector2i.ZERO), 1, "one has the ordered cell: %s" % [rest])
        for cell in rest:
            TestHelper.assert_eq(rest.count(cell), 1, "nobody shares a cell: %s" % [rest])
            TestHelper.assert_true(cell.length() < 3.0, "nobody drives far away: %s" % [rest])


func test_vehicle_leaves_a_destination_taken_at_the_last_moment() -> void:
    for is_taken: bool in [false, true]:
        _setup()
        var tank := _spawn("GDI_WOLVERINE", CELL + Vector2i(-4, 0))
        var mc := _mc(tank)
        mc.move_to(CellUtil.cell_to_world(CELL))
        for i in MAX_TICKS:
            if _cell(tank) == CELL + Vector2i(-1, 0):
                break
            SpatialHash.instance._physics_process(DT)
            mc.tick(DT)
        TestHelper.assert_eq(_cell(tank), CELL + Vector2i(-1, 0), "fixture: next to the goal")
        if is_taken:
            _spawn("GDI_WOLVERINE", CELL)
        _drive(mc)
        var rest := _cell(tank) - CELL
        _teardown()
        TestHelper.assert_eq(rest == Vector2i.ZERO, not is_taken, "taken=%s: %s" % [is_taken, rest])
        TestHelper.assert_true(rest.length() < 2.0, "it stays next to the goal: %s" % rest)
