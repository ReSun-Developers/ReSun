extends Node

# Harvest orders to fields that are far away, cut off or behind traffic (#576), with
# factory-spawned entities and every component ticked together.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const HARVESTER: String = "GDI_HARVESTER"
const CRYSTAL: String = "TIBERIUM_RIPARIUS"
const HARVESTING: int = HarvestComponent.State.HARVESTING

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _strays: Array[Node] = []


func _setup() -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()
    # Fields left behind by earlier suites must not attract the harvester.
    _strays = Engine.get_main_loop().get_nodes_in_group("resources")
    for stray in _strays:
        stray.remove_from_group("resources")


func _teardown() -> void:
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    for stray in _strays:
        if is_instance_valid(stray):
            stray.add_to_group("resources")
    _strays.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _spawn(id: String, offset: Vector2i) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": 0,
        "parent": Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity


func _tick(frames: int) -> void:
    for i in frames:
        _sh._physics_process(DT)
        for entity in _entities:
            if not is_instance_valid(entity) or not entity.is_inside_tree():
                continue
            var mover := entity.get_node_or_null("MovementController")
            if mover:
                mover._physics_process(DT)
            for part in [
                "DockHostComponent",
                "DockUnloadComponent",
                "DockClientComponent",
                "HarvestComponent",
            ]:
                var component := entity.get_node_or_null(part)
                if component and component.is_processing():
                    component._process(DT)


## Seconds until `done`, or -1.0 when that takes longer than `max_seconds`.
func _seconds_until(done: Callable, max_seconds: float) -> float:
    for i in int(max_seconds / DT):
        if done.call():
            return i * DT
        _tick(1)
    return max_seconds if done.call() else -1.0


func _harvest(entity: Node3D) -> HarvestComponent:
    return entity.get_node("HarvestComponent") as HarvestComponent


func _offset_of(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position) - CENTER


func _collects_at(harvester: Node3D, offset: Vector2i) -> bool:
    return (
        _harvest(harvester)._state == HARVESTING
        and _harvest(harvester).get_cargo() > 0.0
        and _offset_of(harvester) == offset
    )


## A river across the whole map, `x` cells east of the centre, three cells wide.
func _dig_river(x: int, land: String = "water") -> void:
    for z in range(0, 120):
        for i in 3:
            _ts.set_land_type(Vector2i(CENTER.x + x + i, z), land)


func test_order_to_a_field_25_cells_away_is_carried_out() -> void:
    _setup()
    var field := _spawn(CRYSTAL, Vector2i(15, 0))
    # Nearer than the ordered one: where a dropped order would lead.
    var near := _spawn(CRYSTAL, Vector2i(-10, 6))
    var harvester := _spawn(HARVESTER, Vector2i(-10, 0))
    _harvest(harvester).set_target_node(field)
    var seconds := _seconds_until(
        func() -> bool: return _harvest(harvester).get_cargo() > 0.0, 60.0
    )
    var at := _offset_of(harvester)
    var near_untouched := (
        (near.get_node("ResourceComponent") as ResourceComponent).get_amount()
        == (near.get_node("ResourceComponent") as ResourceComponent).get_max_amount()
    )
    _teardown()
    TestHelper.assert_true(seconds > 5.0, "fixture: a drive of over 5 s, got %s" % seconds)
    TestHelper.assert_eq(at, Vector2i(15, 0), "it collects at the ordered field")
    TestHelper.assert_true(near_untouched, "the nearer field is left alone")


func test_field_behind_a_river_is_given_up_for_another_one() -> void:
    # Control without the river: the same order is carried out.
    for river: bool in [false, true]:
        _setup()
        if river:
            _dig_river(5)
        var cut_off := _spawn(CRYSTAL, Vector2i(9, 0))
        _spawn(CRYSTAL, Vector2i(10, 0))
        _spawn(CRYSTAL, Vector2i(-14, 0))
        var harvester := _spawn(HARVESTER, Vector2i(0, 0))
        _harvest(harvester).set_target_node(cut_off)
        var expected := Vector2i(-14, 0) if river else Vector2i(9, 0)
        var seconds := _seconds_until(
            func() -> bool: return _harvest(harvester).get_cargo() > 0.0, 60.0
        )
        var at := _offset_of(harvester)
        _teardown()
        TestHelper.assert_true(seconds >= 0.0, "it collects somewhere, river=%s" % river)
        TestHelper.assert_eq(at, expected, "where it collects, river=%s" % river)


func test_only_field_out_of_reach_is_never_harvested_from_afar() -> void:
    _setup()
    _dig_river(5)
    var cut_off := _spawn(CRYSTAL, Vector2i(9, 0))
    var harvester := _spawn(HARVESTER, Vector2i(0, 0))
    _harvest(harvester).set_target_node(cut_off)
    var seconds := _seconds_until(
        func() -> bool: return _harvest(harvester)._state == HarvestComponent.State.HIBERNATE, 30.0
    )
    # It becomes reachable later: the next tries of the idle harvester find it.
    var empty := _harvest(harvester).get_cargo() == 0.0
    _dig_river(5, "clear")
    var later := _seconds_until(
        func() -> bool: return _collects_at(harvester, Vector2i(9, 0)), 60.0
    )
    _teardown()
    TestHelper.assert_true(seconds >= 0.0, "it gives up within 30 s")
    TestHelper.assert_true(empty, "nothing was collected across the river")
    TestHelper.assert_true(later >= 0.0, "it goes there once the way is open")


func test_harvester_held_up_by_traffic_still_arrives() -> void:
    _setup()
    # One dry cell through the river, taken by a parked vehicle.
    _dig_river(5)
    for i in 3:
        _ts.set_land_type(CENTER + Vector2i(5 + i, 0), "clear")
    var field := _spawn(CRYSTAL, Vector2i(12, 0))
    _spawn(CRYSTAL, Vector2i(-14, 0))
    var harvester := _spawn(HARVESTER, Vector2i(0, 0))
    var parked := _spawn(HARVESTER, Vector2i(6, 0))
    _harvest(harvester).set_target_node(field)
    _seconds_until(func() -> bool: return _offset_of(harvester).x >= 5, 10.0)
    var stopped_at := _offset_of(harvester)
    _tick(int(7.0 / DT))
    var held_at := _offset_of(harvester)
    (parked.get_node("MovementController") as MovementController).move_to(
        CellUtil.cell_to_world(CENTER + Vector2i(14, 8))
    )
    var seconds := _seconds_until(
        func() -> bool: return _collects_at(harvester, Vector2i(12, 0)), 40.0
    )
    _teardown()
    TestHelper.assert_eq(stopped_at, Vector2i(5, 0), "fixture: it reaches the parked vehicle")
    TestHelper.assert_eq(held_at, stopped_at, "fixture: it is held up for 7 s")
    TestHelper.assert_true(seconds >= 0.0, "it goes on to the ordered field")


func test_field_that_vanishes_on_the_way_is_replaced_at_once() -> void:
    _setup()
    var field := _spawn(CRYSTAL, Vector2i(25, 0))
    _spawn(CRYSTAL, Vector2i(-6, 0))
    var harvester := _spawn(HARVESTER, Vector2i(0, 0))
    _harvest(harvester).set_target_node(field)
    _seconds_until(func() -> bool: return _offset_of(harvester).x > 0, 10.0)
    var under_way := _offset_of(harvester).x > 0
    field.free()
    _tick(2)
    var heading := CellUtil.world_to_cell(
        (harvester.get_node("MovementController") as MovementController).get_target_position()
    )
    _teardown()
    TestHelper.assert_true(under_way, "fixture: it is on its way")
    TestHelper.assert_eq(heading - CENTER, Vector2i(-6, 0), "it turns to the other field")


## The report of #306: a full harvester sent to a field ended up idle there.
func test_full_harvester_visits_the_field_and_then_unloads() -> void:
    _setup()
    _spawn("GDI_REFINERY", Vector2i(-8, 0))
    var field := _spawn(CRYSTAL, Vector2i(5, 0))
    var harvester := _spawn(HARVESTER, Vector2i(0, 0))
    _harvest(harvester).set_cargo("tiberium_green", 28.0)
    _harvest(harvester).set_target_node(field)
    var reached := _seconds_until(
        func() -> bool: return _offset_of(harvester) == Vector2i(5, 0), 20.0
    )
    var unloaded := _seconds_until(
        func() -> bool: return _harvest(harvester).get_cargo() <= 0.0, 40.0
    )
    _teardown()
    TestHelper.assert_true(reached >= 0.0, "it drives to the field first")
    TestHelper.assert_true(unloaded >= 0.0, "it unloads at the refinery afterwards")


## A whole group sent to one crystal: whoever finds no room next to it collects from
## the crystals around, and nobody leaves for another field.
func test_group_ordered_to_one_crystal_stays_in_its_field() -> void:
    _setup()
    # The speeds are random. With these, two harvesters arrive as a pair that must part.
    seed(36)
    for x in range(-3, 4):
        for z in range(-3, 4):
            _spawn(CRYSTAL, Vector2i(x, z))
    _spawn(CRYSTAL, Vector2i(0, -25))
    var field: Node3D = _entities[24]
    var harvesters: Array[Node3D] = []
    for i in 12:
        harvesters.append(_spawn(HARVESTER, Vector2i(-14 + 2 * (i / 4), 2 * (i % 4) - 3)))
    var target := _offset_of(field)
    for harvester in harvesters:
        _harvest(harvester).set_target_node(field)
    _tick(int(35.0 / DT))
    # The last one has to drive a second round. The limit is for harvesters that never get
    # to work.
    _seconds_until(
        func() -> bool:
            return harvesters.all(func(h: Node3D) -> bool: return _harvest(h).get_cargo() > 0.0),
        25.0
    )
    var idlers := 0
    var strays := 0
    for harvester in harvesters:
        var offset := _offset_of(harvester)
        idlers += int(_harvest(harvester).get_cargo() <= 0.0)
        strays += int(maxi(absi(offset.x), absi(offset.y)) > 4)
    _teardown()
    TestHelper.assert_eq(target, Vector2i.ZERO, "fixture: ordered to the middle of the field")
    TestHelper.assert_eq(idlers, 0, "everyone has collected something")
    TestHelper.assert_eq(strays, 0, "everyone is at the ordered field")


func test_crystal_at_hand_is_taken_when_the_ordered_one_is_walled_in() -> void:
    _setup()
    var field := _spawn(CRYSTAL, Vector2i(0, 0))
    _spawn(CRYSTAL, Vector2i(-3, 0))
    _spawn(CRYSTAL, Vector2i(-25, 0))
    for x in range(-1, 2):
        for z in range(-1, 2):
            if Vector2i(x, z) != Vector2i.ZERO:
                _spawn(HARVESTER, Vector2i(x, z))
    var harvester := _spawn(HARVESTER, Vector2i(-8, 0))
    _harvest(harvester).set_target_node(field)
    _seconds_until(func() -> bool: return _harvest(harvester).get_cargo() > 0.0, 40.0)
    var at := _offset_of(harvester)
    _teardown()
    TestHelper.assert_true(maxi(absi(at.x + 3), absi(at.y)) <= 1, "at the next one, got %s" % at)


func test_waiting_next_to_a_crowded_crystal_needs_few_paths() -> void:
    _setup()
    var field := _spawn(CRYSTAL, Vector2i(0, 0))
    for x in range(-1, 2):
        for z in range(-1, 2):
            _spawn(HARVESTER, Vector2i(x, z))
    var harvester := _spawn(HARVESTER, Vector2i(-8, 0))
    var mover := harvester.get_node("MovementController") as MovementController
    _harvest(harvester).set_target_node(field)
    _seconds_until(func() -> bool: return mover.is_idle(), 10.0)
    var stopped_at := _offset_of(harvester)
    var paths := mover._path_generation
    _tick(int(6.0 / DT))
    paths = mover._path_generation - paths
    _teardown()
    TestHelper.assert_eq(
        maxi(absi(stopped_at.x), absi(stopped_at.y)), 2, "fixture: it waits behind the crowd"
    )
    TestHelper.assert_true(paths >= 1 and paths <= 6, "%d paths in 6 s" % paths)


## Gives up the home field, collects at the second one, and when that one is gone takes
## the home field or the farther third one. Returns the offset it collects at last.
func _field_after_giving_up_home(jammed: bool, opens: bool) -> Vector2i:
    _setup()
    _dig_river(5)
    if jammed:
        for i in 3:
            _ts.set_land_type(CENTER + Vector2i(5 + i, 0), "clear")
    var home := _spawn(CRYSTAL, Vector2i(12, 0))
    var second := _spawn(CRYSTAL, Vector2i(-14, 0))
    _spawn(CRYSTAL, Vector2i(-14, -35))
    var harvester := _spawn(HARVESTER, Vector2i(0, 0))
    var parked := _spawn(HARVESTER, Vector2i(6, 0)) if jammed else null
    _harvest(harvester).set_target_node(home)
    var moved_on := _seconds_until(
        func() -> bool: return _collects_at(harvester, Vector2i(-14, 0)), 40.0
    )
    TestHelper.assert_true(moved_on >= 0.0, "fixture: it goes to the second field first")
    if jammed:
        (parked.get_node("MovementController") as MovementController).move_to(
            CellUtil.cell_to_world(CENTER + Vector2i(20, 8))
        )
        _tick(int(5.0 / DT))
    elif opens:
        _dig_river(5, "clear")
        # What a repaired bridge or a raised cell does.
        _ts.invalidate_height_snapshot()
    second.free()
    _tick(2)
    var before := _harvest(harvester).get_cargo()
    _seconds_until(func() -> bool: return _harvest(harvester).get_cargo() > before, 60.0)
    var at := _offset_of(harvester)
    _teardown()
    return at


func test_field_given_up_in_a_jam_is_used_again() -> void:
    TestHelper.assert_eq(
        _field_after_giving_up_home(true, false), Vector2i(12, 0), "back to the home field"
    )


func test_cut_off_field_is_left_out_until_the_terrain_changes() -> void:
    TestHelper.assert_eq(
        _field_after_giving_up_home(false, false), Vector2i(-14, -35), "still cut off"
    )
    TestHelper.assert_eq(
        _field_after_giving_up_home(false, true), Vector2i(12, 0), "the way is open again"
    )
