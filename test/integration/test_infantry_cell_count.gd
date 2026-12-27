extends Node

# A soldier counts once in its cell, however it enters the map (#578).

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const TRANSPORT: String = "GDI_AMPHIBIOUS_APC"
const BARRACKS: String = "GDI_BARRACKS"

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _ef: Node = null
var _pl: Node = null

var _world: Node3D = null
var _entities: Array[Node3D] = []


func _setup() -> void:
    _pl = EntityPlacer
    _world = Node3D.new()
    Engine.get_main_loop().root.add_child(_world)
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()


func _teardown() -> void:
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    _world.free()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _spawn(id: String, cell: Vector2i) -> Node3D:
    var info := {"world_pos": CellUtil.cell_to_world(cell), "player_id": 0, "parent": _world}
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity


func _place(cell: Vector2i) -> Node3D:
    var data: EntityData = _ef.get_entity_data(SOLDIER)
    var entity: Node3D = _pl.place_entity(data, CellUtil.cell_to_world(cell), 0, _world)
    _entities.append(entity)
    return entity


func _tick(frames: int = 1) -> void:
    for i in frames:
        _sh._physics_process(DT)
        for entity in _entities:
            if is_instance_valid(entity) and entity.is_inside_tree() and _mover(entity):
                _mover(entity)._physics_process(DT)


func _tick_until_idle(entity: Node3D) -> void:
    for i in 60 * 20:
        _tick()
        if _mover(entity).is_idle():
            break
    _tick()


func _mover(entity: Node3D) -> MovementController:
    return entity.get_node_or_null("MovementController") as MovementController


func _cell_of(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position)


## Places taken in the cell: soldiers standing there and those on their way.
func _count(cell: Vector2i) -> int:
    return _sh.get_shared_cell_count(cell) + CellReservation.instance.get_claim_count(cell)


func _order(entity: Node3D, cell: Vector2i) -> void:
    _mover(entity).move_to(CellUtil.cell_to_world(cell))


## A soldier standing on the map after entering it `way`.
func _enter(way: String) -> Node3D:
    if way == "placed":
        var placed := _place(CENTER)
        _tick()
        return placed
    if way == "unloaded":
        var apc := _spawn(TRANSPORT, CENTER)
        var soldier := _spawn(SOLDIER, CENTER + Vector2i(6, 0))
        var transport := apc.get_node("TransportComponent") as TransportComponent
        transport.board(soldier)
        _tick()
        transport.execute_unload()
        _tick()
        return soldier
    var barracks := _spawn(BARRACKS, CENTER)
    var produced := _spawn(SOLDIER, CENTER)
    (barracks.get_node("ExitComponent") as ExitComponent).on_unit_produced(produced)
    _tick_until_idle(produced)
    return produced


func test_soldier_counts_once_and_leaves_nothing_behind() -> void:
    for way: String in ["placed", "unloaded", "produced"]:
        for dies: bool in [false, true]:
            _setup()
            var soldier := _enter(way)
            var idle := _mover(soldier).is_idle() and soldier.is_inside_tree()
            var cell := _cell_of(soldier)
            var count := _count(cell)
            if dies:
                soldier.free()
                _tick()
            else:
                _order(soldier, cell + Vector2i(0, 8))
                _tick_until_idle(soldier)
            var moved := dies or _cell_of(soldier) == cell + Vector2i(0, 8)
            var after := _count(cell)
            var at_new := 1 if dies else _count(cell + Vector2i(0, 8))
            _teardown()
            var label := "%s, dies=%s" % [way, dies]
            TestHelper.assert_true(idle, "fixture: standing on the map, " + label)
            TestHelper.assert_true(moved, "fixture: gone from the cell, " + label)
            TestHelper.assert_eq(count, 1, "one place taken, " + label)
            TestHelper.assert_eq(after, 0, "none taken afterwards, " + label)
            TestHelper.assert_eq(at_new, 1, "one place in the new cell, " + label)


func test_cell_takes_as_many_soldiers_as_it_has_places() -> void:
    var places := CellSubPositions.get_slot_count()
    for way: String in ["placed", "unloaded", "produced"]:
        _setup()
        var first := _enter(way)
        var cell := _cell_of(first)
        var others: Array[Node3D] = []
        for i in places:
            others.append(_spawn(SOLDIER, cell + Vector2i(-2 + 2 * i, 7)))
        var full_too_early := false
        for i in others.size():
            if i == places - 2:
                full_too_early = CellReservation.instance.is_cell_full(cell)
            _order(others[i], cell)
            _tick()
        for other in others:
            _tick_until_idle(other)
        var inside := others.filter(func(o: Node3D) -> bool: return _cell_of(o) == cell).size()
        var spots := {}
        for soldier: Node3D in others + [first]:
            if _cell_of(soldier) == cell:
                spots[_mover(soldier).get_assigned_slot()] = true
        _teardown()
        TestHelper.assert_eq(inside, places - 1, "the free places are filled, " + way)
        TestHelper.assert_true(not full_too_early, "not full while a place is left, " + way)
        TestHelper.assert_eq(spots.size(), places, "each on a place of its own, " + way)


func test_soldiers_placed_in_one_frame_get_places_of_their_own() -> void:
    var places := CellSubPositions.get_slot_count()
    for ticked: bool in [false, true]:
        _setup()
        var spots := {}
        for i in places:
            spots[_mover(_place(CENTER)).get_assigned_slot()] = true
            if ticked:
                _tick()
        var count_at_once := _count(CENTER)
        _tick(3)
        var count := _count(CENTER)
        var full := CellReservation.instance.is_cell_full(CENTER)
        _teardown()
        TestHelper.assert_eq(spots.size(), places, "different places, ticked=%s" % ticked)
        TestHelper.assert_eq(count_at_once, places, "counted at once, ticked=%s" % ticked)
        TestHelper.assert_eq(count, places, "counted once each, ticked=%s" % ticked)
        TestHelper.assert_true(full, "the cell is full, ticked=%s" % ticked)


## The claim that is gone now also kept vehicles away from the soldier's cell.
func test_vehicle_ordered_onto_a_soldier_stops_beside_it() -> void:
    for way: String in ["placed", "unloaded", "produced"]:
        _setup()
        var soldier := _enter(way)
        var cell := _cell_of(soldier)
        var tank := _spawn("GDI_WOLVERINE", cell + Vector2i(0, 9))
        SelectionManager.deselect_all()
        SelectionManager.add_entity(tank.get_node("SelectComponent") as SelectComponent)
        SelectionManager.request_move(CellUtil.cell_to_world(cell))
        SelectionManager._process(DT)
        var started := _mover(tank).is_moving()
        _tick_until_idle(tank)
        var gap := _cell_of(tank) - cell
        var stays := is_instance_valid(soldier) and _cell_of(soldier) == cell
        SelectionManager.deselect_all()
        _teardown()
        TestHelper.assert_true(started, "fixture: the vehicle has an order, " + way)
        TestHelper.assert_true(stays, "the soldier stays where it is, " + way)
        TestHelper.assert_eq(maxi(absi(gap.x), absi(gap.y)), 1, "it stops beside it, " + way)
