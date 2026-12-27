extends Node

# Jumpjets ordered to a place where the cells around the target are taken (#577).

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const JUMPJET: String = "GDI_JUMPJET_INFANTRY"
const GROUND: int = MovementController.VerticalState.GROUND
const AIR: int = MovementController.VerticalState.AIR
## Start cells: near enough to walk, and far enough to fly.
const STARTS: Array[Vector2i] = [Vector2i(-15, 0), Vector2i(-24, 0)]
## Generous for one order with a few detours; the endless search needs thousands.
const MAX_PATHS: int = 12

var _ts: Node = null
var _sh: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _taken: Array[Vector2i] = []


func _setup() -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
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


func _spawn(offset: Vector2i) -> MovementController:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": 0,
        "parent": Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(JUMPJET, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity.get_node("MovementController") as MovementController


## Takes the square of cells up to `radius` around the target, except `gap`.
func _fill(radius: int, gap: Variant = null) -> void:
    for x in range(-radius, radius + 1):
        for z in range(-radius, radius + 1):
            if Vector2i(x, z) != gap:
                _taken.append(CENTER + Vector2i(x, z))
    _sh.register_building_cells(_taken)


func _is_settled(mover: MovementController) -> bool:
    return mover.is_idle() and mover._vertical_state in [GROUND, AIR]


## Orders the unit to the centre and ticks until it settled for a whole second.
func _order_to_centre(mover: MovementController) -> Dictionary:
    var paths := mover._path_generation
    mover.move_to(CellUtil.cell_to_world(CENTER))
    var settled := 0
    var ticks := 0
    while settled < 60 and ticks < 60 * 40:
        _sh._physics_process(DT)
        for entity in _entities:
            (entity.get_node("MovementController") as MovementController)._physics_process(DT)
        settled = settled + 1 if _is_settled(mover) else 0
        ticks += 1
    return {
        "settled": settled >= 60,
        "paths": mover._path_generation - paths,
        "offset": CellUtil.world_to_cell(mover.get_parent().global_position) - CENTER,
        "zone": mover._vertical_state,
    }


func test_full_block_lands_at_the_nearest_free_place() -> void:
    for start: Vector2i in STARTS:
        _setup()
        _fill(4)
        var result := _order_to_centre(_spawn(start))
        _teardown()
        var offset: Vector2i = result["offset"]
        TestHelper.assert_true(result["settled"], "it settles, from %s" % start)
        TestHelper.assert_true(
            result["paths"] <= MAX_PATHS, "from %s: %d paths" % [start, result["paths"]]
        )
        TestHelper.assert_eq(result["zone"], GROUND, "it lands, from %s" % start)
        TestHelper.assert_eq(
            maxi(absi(offset.x), absi(offset.y)), 5, "right next to the block, from %s" % start
        )


func test_one_free_cell_in_the_block_is_used() -> void:
    for gap: Vector2i in [Vector2i(3, -2), Vector2i(4, 4), Vector2i.ZERO]:
        for start: Vector2i in STARTS:
            _setup()
            _fill(4, gap)
            var result := _order_to_centre(_spawn(start))
            _teardown()
            var label := "gap %s from %s" % [gap, start]
            TestHelper.assert_true(result["settled"], "it settles, " + label)
            TestHelper.assert_eq(result["zone"], GROUND, "it lands, " + label)
            TestHelper.assert_eq(result["offset"], gap, "it lands in the gap, " + label)
            TestHelper.assert_true(result["paths"] <= MAX_PATHS, "few paths, " + label)


func test_no_free_place_far_and_wide_ends_in_a_hover() -> void:
    _setup()
    var mover := _spawn(Vector2i(-24, 0))
    var arrivals: Array[int] = [0]
    mover.arrived.connect(func(_position: Vector3) -> void: arrivals[0] += 1)
    _fill(20)
    var result := _order_to_centre(mover)
    # Once there is room the next order ends on the ground as usual.
    _sh.unregister_building_cells(_taken)
    var next := _order_to_centre(mover)
    _teardown()
    TestHelper.assert_true(result["settled"], "the order ends")
    TestHelper.assert_eq(result["offset"], Vector2i.ZERO, "above the target")
    TestHelper.assert_eq(result["zone"], AIR, "in the air")
    TestHelper.assert_true(result["paths"] <= MAX_PATHS, "%d paths" % result["paths"])
    TestHelper.assert_eq(arrivals[0], 2, "each order reports its arrival once")
    TestHelper.assert_eq(next["zone"], GROUND, "the next order lands")


func test_block_filled_while_the_jumpjet_is_under_way() -> void:
    _setup()
    var mover := _spawn(Vector2i(-24, 0))
    mover.move_to(CellUtil.cell_to_world(CENTER))
    for i in 60:
        mover._physics_process(DT)
    var under_way := mover.is_airborne_jumpjet()
    _fill(4)
    var paths := mover._path_generation
    var ticks := 0
    while not (mover.is_idle() and mover._vertical_state == GROUND) and ticks < 60 * 40:
        mover._physics_process(DT)
        ticks += 1
    var cell := CellUtil.world_to_cell(mover.get_parent().global_position)
    var on_block := cell in _taken
    paths = mover._path_generation - paths
    _teardown()
    TestHelper.assert_true(under_way, "fixture: it is in the air")
    TestHelper.assert_true(ticks < 60 * 40, "it lands")
    TestHelper.assert_true(not on_block, "outside the block, got %s" % (cell - CENTER))
    TestHelper.assert_true(paths <= MAX_PATHS, "%d paths" % paths)


func test_group_into_a_full_block_all_settle() -> void:
    _setup()
    _fill(4)
    var movers: Array[MovementController] = []
    for i in 6:
        movers.append(_spawn(Vector2i(-24, i)))
    var before: Array[int] = []
    for mover in movers:
        before.append(mover._path_generation)
        mover.move_to(CellUtil.cell_to_world(CENTER))
    for i in 60 * 30:
        _sh._physics_process(DT)
        for mover in movers:
            mover._physics_process(DT)
    var settled := movers.filter(_is_settled).size()
    var most_paths := 0
    for i in movers.size():
        most_paths = maxi(most_paths, movers[i]._path_generation - before[i])
    _teardown()
    TestHelper.assert_eq(settled, 6, "every unit settles")
    TestHelper.assert_true(most_paths <= MAX_PATHS, "at most %d paths" % most_paths)
