extends Node

# Finding a refinery (#564), with factory-spawned entities and
# every component ticked together.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const REFINERY: String = "GDI_REFINERY"
const HARVESTER: String = "GDI_HARVESTER"
const FULL_LOAD: float = 28.0
const MOVING: int = DockClientComponent.State.MOVING
const ROTATING: int = DockClientComponent.State.ROTATING
const UNLOADING: int = DockClientComponent.State.UNLOADING
const QUEUED: int = DockClientComponent.State.QUEUED

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _timeouts: int = 0


func _setup() -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()
    _timeouts = 0


func _teardown() -> void:
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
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


func _spawn_refinery(offset: Vector2i) -> Node3D:
    var refinery := _spawn(REFINERY, offset)
    _host(refinery).dock_timeout.connect(func(_docker: Node) -> void: _timeouts += 1)
    return refinery


func _spawn_loaded_harvester(offset: Vector2i) -> Node3D:
    var entity := _spawn(HARVESTER, offset)
    var harvest := _harvest(entity)
    harvest.set_cargo("tiberium_green", FULL_LOAD)
    # No field anywhere, whatever earlier suites left in the tree.
    harvest.harvestable_types = PackedStringArray(["none"])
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


func _tick_until(done: Callable, max_seconds: float) -> bool:
    for i in int(max_seconds / DT):
        if done.call():
            return true
        _tick(1)
    return done.call()


func _harvest(entity: Node3D) -> HarvestComponent:
    return entity.get_node("HarvestComponent") as HarvestComponent


func _client(entity: Node3D) -> DockClientComponent:
    return entity.get_node("DockClientComponent") as DockClientComponent


func _host(entity: Node3D) -> DockHostComponent:
    return entity.get_node("DockHostComponent") as DockHostComponent


func _is_empty(harvester: Node3D) -> bool:
    return _harvest(harvester).get_cargo() <= 0.0


func _uses(harvester: Node3D, refinery: Node3D) -> bool:
    var client := _client(harvester)
    return client._target_host == refinery or client._queued_host == refinery


func _offset_of(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position) - CENTER


# --- Finding a refinery (#564) ---


func test_full_harvester_delivers_over_a_long_distance() -> void:
    _setup()
    var refinery := _spawn_refinery(Vector2i(-30, 0))
    var harvester := _spawn_loaded_harvester(Vector2i(31, 0))
    var distance := (_offset_of(harvester) - (_host(refinery)._dock_cell - CENTER)).length()
    _harvest(harvester)._assess_next_action()
    var found := _uses(harvester, refinery)
    var emptied := _tick_until(func() -> bool: return _is_empty(harvester), 90.0)
    _teardown()
    TestHelper.assert_true(distance >= 59.0, "fixture: about 60 cells away, got %s" % distance)
    TestHelper.assert_true(found, "it finds the refinery")
    TestHelper.assert_true(emptied, "it unloads there")


func test_busy_refinery_is_found_when_it_is_the_only_one() -> void:
    _setup()
    var refinery := _spawn_refinery(Vector2i.ZERO)
    for i in 4:
        var other := _spawn_loaded_harvester(Vector2i(6 + 2 * i, 4))
        _harvest(other).set_target_refinery(refinery)
    var busy := _host(refinery).current_docker != null and _host(refinery).get_queue_size() == 3
    var harvester := _spawn_loaded_harvester(Vector2i(10, 0))
    _harvest(harvester)._assess_next_action()
    var waits := _client(harvester) in _host(refinery).queue
    _teardown()
    TestHelper.assert_true(busy, "fixture: one docked and three waiting")
    TestHelper.assert_true(waits, "the fifth one lines up there")


## The dock of a harvester at the origin's right: a busy refinery and a free one that
## is `extra` cells farther away. One docker counts for ten cells, near or far.
func test_free_refinery_a_little_farther_wins_over_a_busy_one() -> void:
    for near: int in [8, 40]:
        for extra: int in [6, 14]:
            _setup()
            var busy := _spawn_refinery(Vector2i(-near, 0))
            var free := _spawn_refinery(Vector2i(-near - extra, 12))
            var harvester := _spawn_loaded_harvester(Vector2i(0, 0))
            var here := _offset_of(harvester)
            var to_busy := (here - (_host(busy)._dock_cell - CENTER)).length()
            _host(free)._dock_cell = _host(busy)._dock_cell - Vector2i(extra, 0)
            var to_free := (here - (_host(free)._dock_cell - CENTER)).length()
            var client := _client(harvester)
            var found_free_dock := client.find_nearest_host(harvester) == busy
            var first := _spawn_loaded_harvester(Vector2i(-near + 4, 3))
            _harvest(first).set_target_refinery(busy)
            var expected := free if extra < 10 else busy
            var ranked := client.find_nearest_host(harvester) == expected
            _teardown()
            var label := "%d cells away, %d farther" % [near, extra]
            TestHelper.assert_eq(to_free - to_busy, float(extra), "fixture: distances, " + label)
            TestHelper.assert_true(found_free_dock, "the near one wins while free, " + label)
            TestHelper.assert_true(ranked, "ranking with one docked, " + label)


## A river east of the harvester with the nearest refinery behind it.
func _dig_river(land: String) -> void:
    for z in range(0, 120):
        _ts.set_land_type(Vector2i(CENTER.x + 5, z), land)


func test_refinery_that_cannot_be_reached_is_skipped() -> void:
    _setup()
    _dig_river("water")
    var cut_off := _spawn_refinery(Vector2i(9, 0))
    var other := _spawn_refinery(Vector2i(-16, 0))
    var harvester := _spawn_loaded_harvester(Vector2i(1, 1))
    var client := _client(harvester)
    var nearest := client.find_nearest_host(harvester) == cut_off
    _harvest(harvester)._assess_next_action()
    var emptied := _tick_until(func() -> bool: return _is_empty(harvester), 60.0)
    harvester.global_position = CellUtil.cell_to_world(CENTER + Vector2i(1, 1))
    var skipped := client.find_nearest_host(harvester) == other
    _dig_river("")
    _ts.invalidate_height_snapshot()
    var bridged := client.find_nearest_host(harvester) == cut_off
    _teardown()
    TestHelper.assert_true(nearest, "fixture: the refinery across the river is the nearest")
    TestHelper.assert_true(emptied, "it unloads at the one it can reach")
    TestHelper.assert_true(skipped, "the next time it goes there at once")
    TestHelper.assert_true(bridged, "a changed terrain gives the other one a chance")


## Idle units all around block the way only for the moment.
func test_boxed_in_harvester_does_not_give_the_refinery_up() -> void:
    _setup()
    var refinery := _spawn_refinery(Vector2i.ZERO)
    _spawn_refinery(Vector2i(-24, 0))
    var harvester := _spawn_loaded_harvester(Vector2i(10, 0))
    for x in range(-2, 3):
        for z in range(-2, 3):
            if x != 0 or z != 0:
                _spawn_loaded_harvester(Vector2i(10 + x, z))
    var failures: Array[int] = [0]
    var mover := harvester.get_node("MovementController") as MovementController
    mover.pathfinding_failed.connect(func() -> void: failures[0] += 1)
    _harvest(harvester).set_target_refinery(refinery)
    var kept := _client(harvester).get_state() == MOVING and _uses(harvester, refinery)
    _teardown()
    TestHelper.assert_eq(failures[0], 1, "fixture: the first move finds no path")
    TestHelper.assert_true(kept, "it still wants to go there")
