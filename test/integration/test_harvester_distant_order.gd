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
