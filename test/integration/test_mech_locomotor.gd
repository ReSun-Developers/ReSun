extends Node

# How walkers move (#744): at one speed from the first tick to the last, in straight legs,
# with a turn on the spot at every corner, and with steps while they only turn to aim.
# Tracked units of the same map show that they keep their own way of moving.

const DT: float = 1.0 / 60.0
const WALKERS: Array[String] = ["GDI_TITAN", "GDI_WOLVERINE", "GDI_MAMMOTH_MK2"]
const WALKER: String = "GDI_WOLVERINE"
const TANK: String = "NOD_TICK_TANK"
const START: Vector2i = Vector2i(40, 40)
## Room for rounding when two distances or two directions have to be the same.
const SAME: float = 0.001

var _ts: Node = null
var _sh: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []


func _setup() -> void:
    _ts.init_grid(50, 50)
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
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.clear()
    _sh.rebuild()


func _spawn(id: String, cell: Vector2i, player_id: int = 0) -> Node3D:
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


## Sends the unit off and ticks it until it stands. Each entry: where it is, its forward
## and upward direction, the ground it covered in that tick, and whether it is in motion.
func _walk(unit: Node3D, cell: Vector2i) -> Array[Dictionary]:
    var mover := _mover(unit)
    mover.move_to(CellUtil.cell_to_world(cell))
    var log: Array[Dictionary] = []
    for i in 60 * 60:
        var before := unit.global_position
        _sh._physics_process(DT)
        mover.tick(DT)
        var way := unit.global_position - before
        (
            log
            . append(
                {
                    "at": unit.global_position,
                    "forward": -unit.global_basis.z,
                    "up": unit.global_basis.y,
                    "way": Vector2(way.x, way.z),
                    "in_motion": mover.is_in_motion(),
                }
            )
        )
        if mover.is_idle():
            break
    TestHelper.assert_true(mover.is_idle(), "comes to rest")
    TestHelper.assert_eq(CellUtil.world_to_cell(unit.global_position), cell, "where it was sent")
    return log


## The distances of all ticks in which the unit covered ground.
func _distances(log: Array[Dictionary]) -> Array[float]:
    var out: Array[float] = []
    for entry in log:
        if entry["way"].length() > 0.00001:
            out.append(entry["way"].length())
    return out


func test_a_walker_has_one_speed_from_the_first_tick_to_the_last() -> void:
    for id in WALKERS:
        _setup()
        var unit := _spawn(id, START)
        var mover := _mover(unit)
        var full := mover.move_speed * mover._speed_jitter * DT
        var ways := _distances(_walk(unit, START + Vector2i(8, 0)))
        TestHelper.assert_true(ways.size() > 60, "%s: fixture, a long walk" % id)
        # What is left for the last tick is shorter.
        var last: float = ways.pop_back()
        TestHelper.assert_true(last <= full + SAME, "%s: no jump at the end" % id)
        TestHelper.assert_true(absf(ways[0] - full) < SAME, "%s: full speed at once" % id)
        TestHelper.assert_true(absf(ways.min() - full) < SAME, "%s: never slower" % id)
        TestHelper.assert_true(absf(ways.max() - full) < SAME, "%s: never faster" % id)
        _teardown()


func test_a_tracked_unit_still_speeds_up_and_brakes() -> void:
    _setup()
    var unit := _spawn(TANK, START)
    var ways := _distances(_walk(unit, START + Vector2i(8, 0)))
    var fastest: float = ways.max()
    TestHelper.assert_true(ways[0] < fastest * 0.5, "starts slowly")
    TestHelper.assert_true(ways[-1] < fastest * 0.5, "ends slowly")
    _teardown()


func test_a_walker_stops_at_a_corner_to_turn() -> void:
    _setup()
    var unit := _spawn(WALKER, START)
    var mover := _mover(unit)
    var full := mover.move_speed * mover._speed_jitter * DT
    var target := START + Vector2i(9, 4)
    var changes: Array[bool] = []
    mover.motion_changed.connect(func(on: bool) -> void: changes.append(on))
    var log := _walk(unit, target)
    var turns := 0
    var directions: Array[Vector2] = []
    var was_turning := true
    var last_forward := Vector3.INF
    for entry in log:
        var forward := Vector2(entry["forward"].x, entry["forward"].z).normalized()
        var way: Vector2 = entry["way"]
        if way.length() > 0.00001:
            TestHelper.assert_true(way.normalized().dot(forward) > 0.9999, "walks where it faces")
            if directions.is_empty() or directions[-1].dot(way.normalized()) < 0.9999:
                directions.append(way.normalized())
                TestHelper.assert_true(was_turning, "a new direction only after a stop")
                TestHelper.assert_true(absf(way.length() - full) < SAME, "and at full speed")
            was_turning = false
        elif entry["forward"] != last_forward:
            turns += 1
            was_turning = true
        last_forward = entry["forward"]
    TestHelper.assert_eq(directions.size(), 2, "one diagonal and one straight leg")
    TestHelper.assert_true(turns >= 10, "turns gradually, got %d ticks" % turns)
    TestHelper.assert_eq(changes, [true, false] as Array[bool], "one motion, turns included")
    _teardown()


## At this speed next to nothing is left of the first leg for its last tick.
func test_a_walker_faces_along_its_leg_up_to_the_corner() -> void:
    _setup()
    var unit := _spawn(WALKER, START)
    var mover := _mover(unit)
    var target := START + Vector2i(9, 4)
    mover._speed_jitter = 1.0
    mover.move_to(CellUtil.cell_to_world(target))
    var corner := Vector3.INF
    for i in range(1, mover._waypoints.size() - 1):
        var before := (mover._waypoints[i] - mover._waypoints[i - 1]).normalized()
        if before.dot((mover._waypoints[i + 1] - mover._waypoints[i]).normalized()) < 0.99:
            corner = mover._waypoints[i]
            break
    TestHelper.assert_true(corner.is_finite(), "fixture: a corner")
    var leg := corner - unit.global_position
    leg.y = 0.0
    var left := 0.0005
    mover.move_speed = (leg.length() - left) / (80.0 * DT)
    var short_ticks := 0
    for entry in _walk(unit, target):
        var way: Vector2 = entry["way"]
        if way.length() < 0.00001:
            continue
        var forward := Vector2(entry["forward"].x, entry["forward"].z)
        var along := Vector2(leg.x, leg.z)
        if absf(way.angle_to(along)) > 0.5 and way.length() > left * 2.0:
            break
        short_ticks += 1 if way.length() < left * 2.0 else 0
        var off := absf(rad_to_deg(forward.angle_to(along)))
        TestHelper.assert_true(off < 1.0, "faces along the leg, not %.0f degrees off" % off)
    TestHelper.assert_eq(short_ticks, 1, "fixture: a tiny last step")
    _teardown()


func test_a_tracked_unit_drives_through_a_corner() -> void:
    _setup()
    var unit := _spawn(TANK, START)
    var stops := 0
    var has_started := false
    for entry in _walk(unit, START + Vector2i(9, 4)):
        var stands: bool = entry["way"].length() < 0.00001
        has_started = has_started or not stands
        if has_started and stands and entry["in_motion"]:
            stops += 1
    TestHelper.assert_eq(stops, 0, "no stop on the way")
    _teardown()


## Two walkers that cross close to each other. Neither may leave the line of its leg, and none
## may swing round without a stop to get back to it.
func test_a_walker_is_not_pushed_off_its_way() -> void:
    _setup()
    var units: Array[Node3D] = [_spawn(WALKER, START), _spawn(WALKER, START + Vector2i(5, -4))]
    var ends: Array[Vector2i] = [START + Vector2i(10, 0), START + Vector2i(5, 5)]
    for i in 2:
        _mover(units[i])._speed_jitter = 1.0
        _mover(units[i]).move_to(CellUtil.cell_to_world(ends[i]))
    var legs: Array[Vector3] = [Vector3.RIGHT, Vector3.BACK]
    var nearest := INF
    var most_off := 0.0
    var most_turned := 0.0
    for tick in 600:
        _sh._physics_process(DT)
        for i in 2:
            var mover := _mover(units[i])
            var was_walking := mover.get_state() == MovementController.State.MOVING
            var before := units[i].global_position
            mover.tick(DT)
            var way := units[i].global_position - before
            way.y = 0.0
            if was_walking and way.length() > 0.00001:
                most_off = maxf(most_off, (way - way.project(legs[i])).length())
                var forward := -units[i].global_basis.z
                most_turned = maxf(most_turned, rad_to_deg(forward.angle_to(legs[i])))
        if _mover(units[0]).is_in_motion() and _mover(units[1]).is_in_motion():
            nearest = minf(nearest, units[0].global_position.distance_to(units[1].global_position))
        if _mover(units[0]).is_idle() and _mover(units[1]).is_idle():
            break
    TestHelper.assert_true(nearest < 1.5, "fixture: they come close, %.2f" % nearest)
    TestHelper.assert_true(most_off < SAME, "both stay on their line, off by %.3f" % most_off)
    TestHelper.assert_true(most_turned < 1.0, "and face along it, not %.0f degrees" % most_turned)
    for i in 2:
        var cell := CellUtil.world_to_cell(units[i].global_position)
        TestHelper.assert_eq(cell, ends[i], "walker %d arrives" % i)
    _teardown()


func test_terrain_decides_where_a_walker_goes_but_not_how_fast() -> void:
    var rules := GlobalRules.get_current()
    var mech := rules.get_locomotor("Mech")
    TestHelper.assert_true(mech != null, "registered")
    if mech == null:
        return
    var track := rules.get_locomotor("Track")
    for land: String in rules.land_types:
        TestHelper.assert_eq(
            mech.is_passable(land), track.is_passable(land), "%s: the ground of a tank" % land
        )
        if mech.is_passable(land):
            TestHelper.assert_eq(mech.get_speed_multiplier(land), 1.0, "%s: full speed" % land)
    TestHelper.assert_true(not mech.is_passable("water"), "not through water")
    TestHelper.assert_eq(mech.climb_tolerance, track.climb_tolerance, "climbs like a tank")


func test_walkers_use_the_mech_locomotor() -> void:
    _setup()
    for id in WALKERS:
        var mover := _mover(_spawn(id, START + Vector2i(_entities.size() * 2, 0)))
        TestHelper.assert_eq(mover.get_locomotor_data().id, "Mech", id)
    TestHelper.assert_eq(_mover(_spawn(TANK, START + Vector2i(0, 4))).locomotor, "Track", TANK)
    _teardown()


## Turns the unit to where `target_at` says for `ticks` ticks, and returns its motion changes
## as [tick, in motion].
func _aim(unit: Node3D, ticks: int, target_at: Callable) -> Array[Array]:
    var mover := _mover(unit)
    var changes: Array[Array] = []
    var tick := [0]
    var note := func(on: bool) -> void: changes.append([tick[0], on])
    mover.motion_changed.connect(note)
    for i in ticks:
        tick[0] = i
        mover.tick(DT)
        var yaw := deg_to_rad(target_at.call(i))
        mover.face_toward(
            unit.global_position + Vector3(-sin(yaw), 0.0, -cos(yaw)) * CellUtil.CELL_SIZE * 4, DT
        )
    mover.motion_changed.disconnect(note)
    return changes


func _yaw(unit: Node3D) -> float:
    return rad_to_deg(unit.global_rotation.y)


func test_a_walker_steps_while_it_turns_to_aim() -> void:
    for id in WALKERS:
        _setup()
        var unit := _spawn(id, START)
        var mover := _mover(unit)
        mover.tick(DT)
        var aim := _yaw(unit) + 90.0
        var changes := _aim(unit, 120, func(_i: int) -> float: return aim)
        TestHelper.assert_eq(changes.size(), 2, "%s: starts and stops once" % id)
        if changes.size() == 2:
            var ticks := 90.0 / mover.rotation_speed / DT
            TestHelper.assert_eq(changes[0], [0, true], "%s: at once" % id)
            TestHelper.assert_true(
                absf(changes[1][0] - ticks) <= 3.0,
                "%s: as long as the turn, got %s of %.0f ticks" % [id, changes[1], ticks]
            )
        TestHelper.assert_true(mover.is_idle(), "%s: no move" % id)
        TestHelper.assert_true(
            absf(angle_difference(unit.global_rotation.y, deg_to_rad(aim))) < SAME, "%s: aims" % id
        )
        _teardown()


func test_a_tracked_unit_turns_to_aim_without_motion() -> void:
    _setup()
    var unit := _spawn(TANK, START)
    var before := _yaw(unit)
    var changes := _aim(unit, 120, func(_i: int) -> float: return before + 90.0)
    TestHelper.assert_eq(changes, [] as Array[Array], "tracks stand still")
    TestHelper.assert_true(
        absf(angle_difference(unit.global_rotation.y, deg_to_rad(before + 90.0))) < SAME, "aims"
    )
    _teardown()


func test_small_corrections_do_not_move_the_legs() -> void:
    _setup()
    var unit := _spawn(WALKER, START)
    var start := _yaw(unit)
    # Back and forth in every tick, now and then a bit further, and a very slow turn.
    var trembling := func(i: int) -> float: return start + (2.0 if i % 2 == 0 else -2.0)
    TestHelper.assert_eq(_aim(unit, 120, trembling), [] as Array[Array], "a trembling aim")
    var jumping := func(i: int) -> float: return start - 2.0 + 4.0 * floorf(i / 20.0)
    TestHelper.assert_eq(_aim(unit, 120, jumping), [] as Array[Array], "a few degrees at times")
    var from := _yaw(unit)
    var crawling := func(i: int) -> float: return from + 5.0 * i * DT
    TestHelper.assert_eq(_aim(unit, 300, crawling), [] as Array[Array], "a very slow turn")
    TestHelper.assert_true(absf(_yaw(unit) - from) > 20.0, "fixture: it did turn")
    _teardown()


func test_a_walker_steps_steadily_after_a_moving_target() -> void:
    _setup()
    var unit := _spawn(WALKER, START)
    var from := _yaw(unit)
    var circling := func(i: int) -> float: return from + 30.0 * minf(i, 180.0) * DT
    var changes := _aim(unit, 240, circling)
    TestHelper.assert_eq(changes.size(), 2, "one start and one end, got %s" % [changes])
    if changes.size() == 2:
        TestHelper.assert_true(changes[0][1] and changes[0][0] < 20, "starts early")
        TestHelper.assert_true(absi(changes[1][0] - 181) <= 2, "ends with the target")
    _teardown()


func test_the_steps_end_when_the_target_is_gone() -> void:
    _setup()
    var unit := _spawn(WALKER, START)
    var mover := _mover(unit)
    var aim := _yaw(unit) + 180.0
    _aim(unit, 10, func(_i: int) -> float: return aim)
    TestHelper.assert_true(mover.is_in_motion(), "fixture: in the middle of a turn")
    mover.tick(DT)
    mover.tick(DT)
    TestHelper.assert_true(not mover.is_in_motion(), "stands")
    _teardown()


## A real fight: the target is behind the walker and in range.
func test_a_walker_steps_until_it_shoots() -> void:
    _setup()
    var unit := _spawn(WALKER, START)
    var mover := _mover(unit)
    var combat := unit.get_node("CombatComponent") as CombatComponent
    mover.tick(DT)
    var behind := Vector2i(
        signi(roundi(unit.global_basis.z.x)), signi(roundi(unit.global_basis.z.z))
    )
    var enemy := _spawn(TANK, START + behind * 3, 1)
    var stepped := 0
    var in_motion_at_shot: Array[bool] = []
    combat.weapon_fired.connect(
        func(_w: WeaponData, _t: Node3D) -> void: in_motion_at_shot.append(mover.is_in_motion())
    )
    combat.set_target(enemy)
    for i in 300:
        mover.tick(DT)
        combat._physics_process(DT)
        if not in_motion_at_shot.is_empty():
            break
        stepped += 1 if mover.is_in_motion() else 0
    TestHelper.assert_eq(in_motion_at_shot, [false] as Array[bool], "shoots standing")
    TestHelper.assert_true(stepped > 30, "after half a turn with steps, got %d" % stepped)
    TestHelper.assert_eq(CellUtil.world_to_cell(unit.global_position), START, "on the spot")
    _teardown()


func test_a_walker_that_waits_for_its_place_stands_still() -> void:
    _setup()
    var spot := START + Vector2i(4, 0)
    var other := _spawn(TANK, spot + Vector2i(0, 1))
    var unit := _spawn(WALKER, START)
    var mover := _mover(unit)
    mover.move_to(CellUtil.cell_to_world(spot))
    # Moves in at the last moment, and does not make room.
    var has_waited := false
    for i in 600:
        _sh._physics_process(DT)
        mover.tick(DT)
        if unit.global_position.distance_to(CellUtil.cell_to_world(spot)) < 1.0:
            other.global_position = CellUtil.cell_to_world(spot)
            _sh.rebuild()
        if mover.is_waiting():
            has_waited = true
            TestHelper.assert_true(not mover.is_in_motion(), "legs stand while it waits")
        if mover.is_idle():
            break
    TestHelper.assert_true(has_waited, "fixture: the place was taken")
    TestHelper.assert_true(mover.is_idle(), "settles in the end")
    TestHelper.assert_true(
        CellUtil.world_to_cell(unit.global_position) != spot, "on another cell than the tank"
    )
    _teardown()


func test_a_walker_stays_upright_and_fast_on_a_slope() -> void:
    for id: String in [WALKER, TANK]:
        _setup()
        # A plateau one level up, with a ramp towards the start.
        for x in range(START.x + 3, START.x + 9):
            for y in range(START.y - 5, START.y + 6):
                _ts.set_vertex(x, y, 1)
        var unit := _spawn(id, START)
        var full := _mover(unit).move_speed * _mover(unit)._speed_jitter * DT
        var steepest := 0.0
        var log := _walk(unit, START + Vector2i(5, 0))
        for entry in log:
            steepest = maxf(steepest, rad_to_deg(entry["up"].angle_to(Vector3.UP)))
        TestHelper.assert_true(unit.global_position.y > 0.1, "fixture: %s is on the hill" % id)
        if id == TANK:
            TestHelper.assert_true(steepest > 5.0, "fixture: a tank leans, got %.1f" % steepest)
        else:
            TestHelper.assert_true(steepest < 0.1, "upright, got %.1f degrees" % steepest)
            var ways := _distances(log)
            ways.pop_back()
            TestHelper.assert_true(absf(ways.min() - full) < SAME, "not slower uphill")
        _teardown()


func test_the_same_order_leads_to_the_same_walk() -> void:
    var walks: Array[Array] = []
    for i in 2:
        _setup()
        var unit := _spawn(WALKER, START)
        _mover(unit)._speed_jitter = 1.0
        walks.append(_walk(unit, START + Vector2i(7, -5)))
        _teardown()
    TestHelper.assert_eq(walks[0], walks[1], "tick for tick")
