extends Node

# Where a unit stops to attack: in the hidden map border (#635), and close to its
# maximum range without missing it by a rounding error (#636).

const DT: float = 1.0 / 60.0
const JUMPJET: String = "GDI_JUMPJET_INFANTRY"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const TANK: String = "GDI_WOLVERINE"
const BUGGY: String = "NOD_ATTACK_BUGGY"
const CENTER: Vector2i = Vector2i(60, 60)
## Generous for one attack; a unit that plans the same move forever needs thousands.
const MAX_PATHS: int = 12

var _ts: Node = null
var _sh: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _taken: Array[Vector2i] = []


func _setup() -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    BoundsSystem.apply_saved_bounds({})
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()


func _teardown() -> void:
    for entity in _entities:
        if is_instance_valid(entity):
            entity.free()
    _entities.clear()
    _sh.unregister_building_cells(_taken)
    _taken.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _spawn(id: String, cell: Vector2i, player_id: int) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(cell),
        "player_id": player_id,
        "parent": Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity


func _mover(entity: Node3D) -> MovementController:
    return entity.get_node("MovementController") as MovementController


func _combat(entity: Node3D) -> CombatComponent:
    return entity.get_node("CombatComponent") as CombatComponent


func _cell_of(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position)


func _take(cells: Array) -> void:
    _taken.append_array(cells)
    _sh.register_building_cells(_taken)


func _tick() -> void:
    _sh._physics_process(DT)
    for entity in _entities:
        _mover(entity)._physics_process(DT)
        var combat := _combat(entity)
        combat._chase_retry_after = 0.0  # wall-clock time, the test runs faster
        combat._physics_process(DT)


## Attacks and ticks until the first shot at a target that stands still, for at
## most a minute. `gap` is how far inside its maximum range the attacker is.
func _attack(attacker: Node3D, target: Node3D) -> Dictionary:
    var mover := _mover(attacker)
    var combat := _combat(attacker)
    # A shot that does no harm: the target must not die or fire back.
    combat._channels[0].weapon = combat._channels[0].weapon.duplicate()
    combat._channels[0].weapon.damage = 0
    var paths := mover._path_generation
    combat.set_target(target)
    var ticks := 0
    while ticks < 60 * 60:
        _tick()
        ticks += 1
        if combat._fire_count > 0 and _mover(target).is_idle():
            break
    var reach := combat.get_current_weapon().attack_range * CellUtil.CELL_SIZE
    var offset := target.global_position - attacker.global_position
    return {
        "shots": combat._fire_count,
        "paths": mover._path_generation - paths,
        "gap": reach - Vector2(offset.x, offset.z).length(),
        "cell": _cell_of(attacker),
    }


func test_grounded_jumpjet_follows_into_the_border() -> void:
    for id: String in [SOLDIER, JUMPJET]:
        _setup()
        var at := Vector2i(78, 20)
        var hidden: bool = (
            BoundsSystem.is_in_map_bounds(at) and not BoundsSystem.is_in_play_area(at)
        )
        var result := _attack(_spawn(id, Vector2i(67, 23), 0), _spawn(BUGGY, at, 1))
        _teardown()
        TestHelper.assert_true(hidden, "fixture: the target stands in the border")
        TestHelper.assert_true(result["shots"] > 0, "%s fires, got %s" % [id, result])
        TestHelper.assert_true(result["paths"] <= MAX_PATHS, "%s: few paths" % id)


func test_target_drives_into_the_border_while_it_is_attacked() -> void:
    # Start of the attacker, start of the target, and the cell it drives to.
    for chase: Array in [
        [Vector2i(104, 60), Vector2i(97, 69), Vector2i(99, 79)],
        [Vector2i(23, 74), Vector2i(34, 78), Vector2i(30, 90)],
        [Vector2i(52, 94), Vector2i(50, 101), Vector2i(54, 114)],
    ]:
        for id: String in [SOLDIER, JUMPJET]:
            _setup()
            var attacker := _spawn(id, chase[0], 0)
            var target := _spawn(BUGGY, chase[1], 1)
            var fixture: bool = (
                BoundsSystem.is_in_order_area(chase[1])
                and BoundsSystem.is_in_map_bounds(chase[2])
                and not BoundsSystem.is_in_order_area(chase[2])
            )
            _mover(target).move_to(CellUtil.cell_to_world(chase[2]))
            var result := _attack(attacker, target)
            var arrived: bool = _cell_of(target) == chase[2]
            _teardown()
            var label := "%s after %s: %s" % [id, chase, result]
            TestHelper.assert_true(fixture and arrived, "fixture: out of the area, " + label)
            TestHelper.assert_true(result["shots"] > 0, "it fires, " + label)
            TestHelper.assert_true(result["gap"] >= -0.01, "it is in range, " + label)


## Every cell of the map within `radius` cells of `cell`.
func _map_cells_around(cell: Vector2i, radius: int) -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    for x in range(-radius, radius + 1):
        for z in range(-radius, radius + 1):
            if BoundsSystem.is_in_map_bounds(cell + Vector2i(x, z)):
                cells.append(cell + Vector2i(x, z))
    return cells


func test_firing_position_stays_on_the_map() -> void:
    _setup()
    # The last cell of the map in this direction, with the cells around it taken, and also
    # those a step farther that are in the order area.
    var edge := CENTER
    while BoundsSystem.is_in_map_bounds(edge + Vector2i(1, -1)):
        edge += Vector2i(1, -1)
    var mover := _mover(_spawn(JUMPJET, CENTER, 0))
    var free := mover.find_nearest_free_cell(edge)
    var near := _map_cells_around(edge, 2)
    for cell in _map_cells_around(edge, 3):
        if BoundsSystem.is_in_order_area(cell) and cell not in near:
            near.append(cell)
    _take(near)
    var beside := mover.find_nearest_free_cell(edge)
    var on_map: bool = BoundsSystem.is_in_map_bounds(beside)
    var in_area: bool = BoundsSystem.is_in_order_area(beside)
    var taken := beside in _taken
    _teardown()
    TestHelper.assert_eq(free, edge, "a free cell in the border is used as it is")
    TestHelper.assert_true(on_map and not taken, "a free cell of the map, got %s" % beside)
    TestHelper.assert_true(not in_area, "it need not lie in the order area, got %s" % beside)


func test_firing_position_taken_on_the_way_is_replaced_in_the_border() -> void:
    _setup()
    var goal := Vector2i(78, 20)
    var outside := not _map_cells_around(goal, 1).any(
        func(c: Vector2i) -> bool: return BoundsSystem.is_in_order_area(c)
    )
    var attacker := _spawn(JUMPJET, Vector2i(70, 22), 0)
    var mover := _mover(attacker)
    mover.approach(CellUtil.cell_to_world(goal))
    for i in 60:
        mover._physics_process(DT)
    var under_way := mover.is_moving()
    var walks := not mover.is_airborne_jumpjet()
    _take([goal])
    for i in 60 * 20:
        _sh._physics_process(DT)
        mover._physics_process(DT)
    var offset := _cell_of(attacker) - goal
    var idle := mover.is_idle()
    _teardown()
    TestHelper.assert_true(outside and under_way and walks, "fixture: on foot to the border")
    TestHelper.assert_true(idle, "it stops")
    TestHelper.assert_eq(maxi(absi(offset.x), absi(offset.y)), 1, "beside the cell: %s" % offset)


func test_move_order_after_an_attack_in_the_border_lands_in_the_area() -> void:
    _setup()
    var attacker := _spawn(JUMPJET, Vector2i(67, 23), 0)
    var result := _attack(attacker, _spawn(BUGGY, Vector2i(78, 20), 1))
    var fought_outside: bool = not BoundsSystem.is_in_order_area(result["cell"])
    # The last cell of the order area on this side, with the area around it taken.
    var edge := Vector2i(60, 60)
    while BoundsSystem.is_in_order_area(edge + Vector2i(1, -1)):
        edge += Vector2i(1, -1)
    var around := _map_cells_around(edge, 2)
    _take(around.filter(func(c: Vector2i) -> bool: return BoundsSystem.is_in_order_area(c)))
    var mover := _mover(attacker)
    mover.move_to(CellUtil.cell_to_world(edge))
    for i in 60 * 40:
        _sh._physics_process(DT)
        mover._physics_process(DT)
    var cell := _cell_of(attacker)
    var inside: bool = BoundsSystem.is_in_order_area(cell)
    var landed := mover.is_idle() and not mover.is_airborne_jumpjet()
    var taken := cell in _taken
    _teardown()
    TestHelper.assert_true(fought_outside, "fixture: it fought outside the area")
    TestHelper.assert_true(landed and not taken, "it lands on a free cell, got %s" % cell)
    TestHelper.assert_true(inside, "inside the order area, got %s" % cell)


func test_walk_without_an_attack_stays_in_the_area_when_its_goal_is_taken() -> void:
    _setup()
    # The last cell of the order area on this side. It and its neighbours in the area are
    # taken while the jumpjet walks there, so that the nearest free cells lie outside.
    var edge := CENTER
    while BoundsSystem.is_in_order_area(edge + Vector2i(1, -1)):
        edge += Vector2i(1, -1)
    var mover := _mover(_spawn(JUMPJET, edge + Vector2i(-5, 5), 0))
    mover.move_to(CellUtil.cell_to_world(edge))
    for i in 30:
        mover._physics_process(DT)
    var walks := mover.is_moving() and not mover.is_airborne_jumpjet()
    var around := _map_cells_around(edge, 2)
    _take(around.filter(func(c: Vector2i) -> bool: return BoundsSystem.is_in_order_area(c)))
    for i in 60 * 40:
        _sh._physics_process(DT)
        mover._physics_process(DT)
    var cell := _cell_of(_entities[0])
    var inside: bool = BoundsSystem.is_in_order_area(cell)
    var landed := mover.is_idle() and not mover.is_airborne_jumpjet()
    var taken := cell in _taken
    _teardown()
    TestHelper.assert_true(walks, "fixture: on foot")
    TestHelper.assert_true(landed and not taken, "it stops on a free cell, got %s" % cell)
    TestHelper.assert_true(inside, "inside the order area, got %s" % cell)


func test_airborne_jumpjet_fires_from_every_direction() -> void:
    var silent: Array[Vector2i] = []
    var restless: Array[Vector2i] = []
    var too_close: Array[Vector2i] = []
    var directions := 0
    for x in range(-9, 10, 2):
        for z in range(-9, 10, 2):
            var offset := Vector2i(x, z)
            if offset.length() < 6.0:
                continue
            directions += 1
            _setup()
            var attacker := _spawn(JUMPJET, CENTER, 0)
            # The speed of a unit is random by up to 5%. These speeds hit the fault three times.
            _mover(attacker)._speed_jitter = 0.95 + 0.05 * fposmod(directions * 0.37, 1.0)
            # The target has driven to its place, like any unit in a match.
            var target := _spawn(BUGGY, CENTER + offset + Vector2i(3, 0), 1)
            _mover(target)._speed_jitter = 1.0
            _mover(target).move_to(CellUtil.cell_to_world(CENTER + offset))
            while _mover(target).is_moving():
                _sh._physics_process(DT)
                _mover(target)._physics_process(DT)
            _mover(attacker)._vertical_state = MovementController.VerticalState.AIR
            var result := _attack(attacker, target)
            _teardown()
            if result["shots"] == 0:
                silent.append(offset)
            if result["paths"] > 1:
                restless.append(offset)
            if result["gap"] > 0.1:
                too_close.append(offset)
    TestHelper.assert_eq(directions, 68, "fixture: directions")
    TestHelper.assert_eq(silent, [] as Array[Vector2i], "it fires")
    TestHelper.assert_eq(restless, [] as Array[Vector2i], "one path is enough")
    TestHelper.assert_eq(too_close, [] as Array[Vector2i], "it stops at its maximum range")


func test_airborne_jumpjet_does_not_hover_a_hair_out_of_range() -> void:
    for beyond: float in [0.0, 0.0005, 0.5]:
        _setup()
        var attacker := _spawn(JUMPJET, CENTER, 0)
        var target := _spawn(BUGGY, CENTER + Vector2i(5, 0), 1)
        target.global_position.x += beyond
        _mover(attacker)._vertical_state = MovementController.VerticalState.AIR
        var result := _attack(attacker, target)
        _teardown()
        TestHelper.assert_true(result["shots"] > 0, "%s beyond: %s" % [beyond, result])
        TestHelper.assert_true(result["paths"] <= 1, "%s beyond: %s" % [beyond, result])


## A tank drives down a lane that ends five cells before the target, which is its
## range. Returns its shots at a target that stands `beyond` further away.
func _shots_from_the_end_of_the_lane(beyond: float) -> int:
    _setup()
    var stop := CENTER - Vector2i(5, 0)
    var attacker := _spawn(TANK, stop - Vector2i(4, 0), 0)
    var target := _spawn(BUGGY, CENTER, 1)
    target.global_position.x += beyond
    var wall := _map_cells_around(CENTER, 9)
    _take(
        wall.filter(
            func(c: Vector2i) -> bool: return c != CENTER and (c.y != stop.y or c.x > stop.x)
        )
    )
    var result := _attack(attacker, target)
    _teardown()
    return result["shots"]


func test_ground_unit_at_its_range_is_not_stopped_by_a_rounding_error() -> void:
    TestHelper.assert_true(_shots_from_the_end_of_the_lane(0.0) > 0, "control: exactly in range")
    TestHelper.assert_true(_shots_from_the_end_of_the_lane(0.001) > 0, "a thousandth further away")
    TestHelper.assert_eq(_shots_from_the_end_of_the_lane(0.1), 0, "out of range stays out of range")


func test_the_tolerance_does_not_add_to_the_range() -> void:
    for beyond: float in [0.0, 0.005, 0.02]:
        for hold_ground: bool in [true, false]:
            _setup()
            var attacker := _spawn(TANK, CENTER, 0)
            var target := _spawn(BUGGY, CENTER + Vector2i(5, 0), 1)
            target.global_position.x += beyond
            var combat := _combat(attacker)
            combat.set_target(target, hold_ground)
            combat._physics_process(DT)
            var engaged := combat.is_engaged()
            var drives := _mover(attacker).is_moving()
            _teardown()
            var label := "%s beyond, hold ground %s" % [beyond, hold_ground]
            var in_range := beyond < 0.01
            TestHelper.assert_eq(engaged, in_range or not hold_ground, "keeps target: " + label)
            TestHelper.assert_eq(drives, not in_range and not hold_ground, "drives: " + label)


func test_group_ordered_to_attack_gets_into_range() -> void:
    for id: String in [TANK, SOLDIER]:
        _setup()
        # The target does not fire back or move, and the shots do no harm.
        var target := _spawn(BUGGY, CENTER, 1)
        _entities.erase(target)
        var attackers: Array[Node3D] = []
        for i in 10:
            var cell := CENTER + Vector2i(-16 - 2 * (i / 5), 2 * (i % 5) - 4)
            attackers.append(_spawn(id, cell, 0))
            _mover(attackers[i])._speed_jitter = 1.0
            var channel := _combat(attackers[i])._channels[0]
            channel.weapon = channel.weapon.duplicate()
            channel.weapon.damage = 0
        for attacker in attackers:
            _combat(attacker).set_target(target)
        for i in 60 * 25:
            _tick()
        var out_of_range := 0
        var cells: Dictionary = {}
        for attacker in attackers:
            out_of_range += int(_combat(attacker)._fire_count == 0)
            cells[_cell_of(attacker)] = true
        target.free()
        _teardown()
        TestHelper.assert_eq(out_of_range, 0, "every %s has fired" % id)
        if id == TANK:
            TestHelper.assert_eq(cells.size(), 10, "from a cell of its own")


func test_firing_position_leaves_out_a_cell_another_unit_drives_to() -> void:
    _setup()
    var first := _spawn(TANK, CENTER + Vector2i(-6, 0), 0)
    var second := _mover(_spawn(TANK, CENTER + Vector2i(-6, 2), 0))
    var before := second.find_nearest_free_cell(CENTER)
    _mover(first).move_to(CellUtil.cell_to_world(CENTER))
    var after := second.find_nearest_free_cell(CENTER)
    _teardown()
    TestHelper.assert_eq(before, CENTER, "control: the cell is free")
    TestHelper.assert_eq(after, CENTER + Vector2i(-1, 1), "the nearest beside it")
