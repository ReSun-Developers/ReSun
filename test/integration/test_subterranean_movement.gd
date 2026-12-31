extends Node

const DT: float = 1.0 / 30.0
const START: Vector2i = Vector2i(50, 62)
const END: Vector2i = Vector2i(50, 38)
const DIGGERS: Array[String] = ["NOD_SUBTERRANEAN_APC", "NOD_DEVILS_TONGUE"]

var _ts: Node = null
var _sh: Node = null
var _ef: Node = null
var _units: Array[Node3D] = []


func _setup() -> void:
    _ts.init_grid(50, 50)
    _ts.clear()
    BoundsSystem.apply_saved_bounds({})
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()


func _teardown() -> void:
    for unit in _units:
        unit.free()
    _units.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.clear()
    _sh.rebuild()


func _spawn(id: String, cell: Vector2i = START, player: int = 0) -> MovementController:
    var info: Dictionary = {
        "world_pos": CellUtil.cell_to_world(cell),
        "player_id": player,
        "parent": Engine.get_main_loop().root,
    }
    var unit: Node3D = _ef.spawn(id, info)
    _units.append(unit)
    _sh.rebuild()
    return unit.get_node("MovementController") as MovementController


func _cell(mover: MovementController) -> Vector2i:
    return CellUtil.world_to_cell(mover.get_parent().global_position)


func _until(mover: MovementController, done: Callable) -> void:
    for i in 1800:
        if done.call():
            return
        _sh._physics_process(DT)
        mover.tick(DT)
    TestHelper.fail("Timed out at %s" % _cell(mover))


func test_only_diggers_go_below_and_pause_to_dive() -> void:
    for id: String in ["NOD_SUBTERRANEAN_APC", "NOD_DEVILS_TONGUE", "NOD_TICK_TANK"]:
        _setup()
        var mover: MovementController = _spawn(id)
        mover.move_to(CellUtil.cell_to_world(END))
        TestHelper.assert_true(mover.is_moving(), id + " accepts a distant order")
        TestHelper.assert_eq(mover.is_underground(), id in DIGGERS, id + " movement choice")
        for i in 10:
            mover.tick(DT)
        if id in DIGGERS:
            TestHelper.assert_true(
                mover.get_parent().global_position.is_equal_approx(CellUtil.cell_to_world(START)),
                id + " sinks at its starting point before travelling"
            )
        _until(mover, mover.is_idle)
        TestHelper.assert_eq(_cell(mover), END, id + " reaches its destination")
        TestHelper.assert_true(not mover.is_underground(), id + " ends on the surface")
        _teardown()


func test_a_short_order_stays_on_the_surface() -> void:
    for id: String in DIGGERS:
        _setup()
        var mover: MovementController = _spawn(id)
        var phases: Array[int] = []
        mover.dig_phase_changed.connect(func(phase: int) -> void: phases.append(phase))
        var target: Vector2i = START + Vector2i(0, -3)
        mover.move_to(CellUtil.cell_to_world(target))
        _until(mover, mover.is_idle)
        TestHelper.assert_eq(_cell(mover), target, id + " drives on the surface")
        TestHelper.assert_true(phases.is_empty(), id + " never digs")
        _teardown()


func test_locomotor_controls_time_pitch_and_depth() -> void:
    for id: String in DIGGERS:
        _setup()
        var mover: MovementController = _spawn(id)
        var data: Locomotor = mover.get_locomotor_data().duplicate()
        data.subterranean_dive_seconds = 0.6
        data.subterranean_climb_seconds = 1.2
        data.subterranean_pitch_degrees = 45.0
        data.subterranean_depth = 3.0
        mover.apply_locomotor(data)
        var effects: Array[bool] = []
        var arrivals: Array[Vector3] = []
        mover.digging_started.connect(func(up: bool) -> void: effects.append(up))
        mover.arrived.connect(func(at: Vector3) -> void: arrivals.append(at))
        mover.move_to(CellUtil.cell_to_world(END))
        mover.tick(0.3)
        var dive: Transform3D = mover.dig_transform()
        TestHelper.assert_true(is_equal_approx(dive.origin.y, -1.5), "halfway down")
        TestHelper.assert_true(
            is_equal_approx((-dive.basis.z).y, -sqrt(0.5)), id + " nose down 45 degrees"
        )
        TestHelper.assert_true(not mover.is_submerged(), "the body is still visible")
        mover.tick(0.3)
        TestHelper.assert_true(mover.is_submerged(), "hidden after 0.6 seconds")
        TestHelper.assert_eq(mover.dig_transform().origin, Vector3.DOWN * 3.0, "configured depth")
        _until(mover, func() -> bool: return not mover.is_submerged())
        TestHelper.assert_eq(_cell(mover), END, id + " comes up at the target")
        TestHelper.assert_eq(effects, [false, true], "one effect at each end")
        mover.tick(0.6)
        var climb: Transform3D = mover.dig_transform()
        TestHelper.assert_true(is_equal_approx(climb.origin.y, -1.5), "halfway up")
        TestHelper.assert_true(
            is_equal_approx((-climb.basis.z).y, sqrt(0.5)), id + " nose up 45 degrees"
        )
        TestHelper.assert_true(arrivals.is_empty(), "still climbing")
        mover.tick(0.6)
        TestHelper.assert_true(mover.is_idle(), "climb takes 1.2 seconds")
        TestHelper.assert_eq(arrivals, [CellUtil.cell_to_world(END)], "one arrival after climbing")
        TestHelper.assert_eq(mover.dig_transform(), Transform3D.IDENTITY, "back on ground")
        _teardown()


func test_stopping_during_the_dive_reverses_the_pose_without_arrival() -> void:
    _setup()
    var mover: MovementController = _spawn(DIGGERS[0])
    var arrivals: Array[Vector3] = []
    mover.arrived.connect(func(at: Vector3) -> void: arrivals.append(at))
    mover.move_to(CellUtil.cell_to_world(END))
    mover.tick(0.4)
    var pose: Transform3D = mover.dig_transform()
    TestHelper.assert_true(pose.origin.y < 0.0, "the dive has begun")
    mover.stop()
    TestHelper.assert_true(mover.dig_transform().is_equal_approx(pose), "no pop on stop")
    _until(mover, mover.is_idle)
    TestHelper.assert_true(arrivals.is_empty(), "a stop cancels the order")
    TestHelper.assert_eq(_cell(mover), START, "comes back where it went in")
    TestHelper.assert_true(not mover.is_underground(), "stopped above ground")
    _teardown()


func test_long_retarget_stays_below_then_a_short_order_drives_on() -> void:
    _setup()
    var mover: MovementController = _spawn(DIGGERS[1])
    var effects: Array[bool] = []
    mover.digging_started.connect(func(up: bool) -> void: effects.append(up))
    mover.move_to(CellUtil.cell_to_world(END))
    _until(mover, func() -> bool: return _cell(mover).y == 50)
    var far: Vector2i = Vector2i(73, 50)
    mover.move_to(CellUtil.cell_to_world(far))
    TestHelper.assert_true(mover.is_submerged(), "no second dive")
    _until(mover, func() -> bool: return _cell(mover).x == 55)
    var from: Vector2i = _cell(mover)
    var near: Vector2i = from + Vector2i(2, 0)
    mover.move_to(CellUtil.cell_to_world(near))
    _until(mover, func() -> bool: return not mover.is_underground())
    TestHelper.assert_eq(_cell(mover), from, "comes up here for a short order")
    _until(mover, mover.is_idle)
    TestHelper.assert_eq(_cell(mover), near, "finishes the order above ground")
    TestHelper.assert_eq(effects, [false, true], "one dive and one climb")
    _teardown()


func test_taken_exit_during_climb_sends_the_digger_beside_it() -> void:
    _setup()
    var mover: MovementController = _spawn(DIGGERS[0])
    mover.move_to(CellUtil.cell_to_world(END))
    _until(
        mover, func() -> bool: return mover.get_dig_phase() == MovementController.DigPhase.CLIMBING
    )
    TestHelper.assert_eq(_cell(mover), END, "at the destination")
    _spawn("NOD_TICK_TANK", END)
    _until(mover, mover.is_idle)
    var offset: Vector2i = (_cell(mover) - END).abs()
    TestHelper.assert_eq(maxi(offset.x, offset.y), 1, "surfaces beside the tank")
    TestHelper.assert_true(not mover.is_underground(), "order complete")
    _teardown()


func test_a_short_order_across_a_water_ring_digs_to_dry_land() -> void:
    _setup()
    var mover: MovementController = _spawn(DIGGERS[0])
    var near: Vector2i = START + Vector2i(0, -6)
    for x: int in range(-1, 2):
        for y: int in range(-1, 2):
            if x != 0 or y != 0:
                _ts.set_land_type(near + Vector2i(x, y), "water")
    TestHelper.assert_true(not mover.has_terrain_path_to(CellUtil.cell_to_world(near)), "isolated")
    mover.move_to(CellUtil.cell_to_world(near))
    TestHelper.assert_true(mover.is_underground(), "the ground path stops at the shore")
    _until(mover, mover.is_idle)
    TestHelper.assert_eq(_cell(mover), near, "emerges on the island")
    _teardown()


func test_attack_order_below_ground_surfaces_only_when_in_range() -> void:
    for distance: int in [30, 2]:
        _setup()
        var mover: MovementController = _spawn("NOD_DEVILS_TONGUE")
        var combat: CombatComponent = mover.get_parent().get_node("CombatComponent")
        var effects: Array[bool] = []
        mover.digging_started.connect(func(up: bool) -> void: effects.append(up))
        mover.move_to(CellUtil.cell_to_world(END))
        _until(mover, func() -> bool: return _cell(mover).y == 50)
        var here: Vector2i = _cell(mover)
        var target_cell: Vector2i = here + Vector2i.RIGHT * distance
        var target: Node3D = _spawn("NOD_TICK_TANK", target_cell, 1).get_parent()
        TestHelper.assert_true(mover.is_submerged(), "the tank is traveling underground")
        combat.set_target(target)
        TestHelper.assert_eq(combat.get_target(), target, "the attack order is accepted")
        if distance == 30:
            TestHelper.assert_true(mover.is_submerged(), "redirects below ground without surfacing")
            TestHelper.assert_eq(effects, [false], "no dirt or sound reveals its route")
        _until(mover, mover.is_idle)
        TestHelper.assert_eq(effects, [false, true], "a single climb to attack")
        TestHelper.assert_true(not mover.is_underground(), "the tank can fire")
        TestHelper.assert_true(_cell(mover).distance_to(target_cell) <= 4.25, "within weapon range")
        if distance == 2:
            TestHelper.assert_eq(_cell(mover), here, "already in range, so climbs in place")
        _teardown()
