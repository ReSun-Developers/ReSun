extends Node

# Finding and using a refinery (#564, #565), with factory-spawned entities and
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


## A river with its only ford so far north that the path search gives up at the bank.
## The refinery behind it is the only one, or one of two behind it.
func test_cut_off_refinery_is_tried_again_from_elsewhere() -> void:
    for count: int in [1, 2]:
        _setup()
        for z in range(0, CENTER.y + 26):
            _ts.set_land_type(Vector2i(CENTER.x + 5, z), "water")
        for i in count:
            _spawn_refinery(Vector2i(9, -14 * i))
        var harvester := _spawn_loaded_harvester(Vector2i(1, 1))
        var client := _client(harvester)
        var mover := harvester.get_node("MovementController") as MovementController
        _harvest(harvester)._assess_next_action()
        _tick(1200)
        var moves: Array[int] = [0]
        var count_move := func() -> void: moves[0] += 1
        mover.movement_started.connect(count_move)
        mover.pathfinding_failed.connect(count_move)
        _tick(600)
        var rests := moves[0] == 0 and client.find_nearest_host(harvester) == null
        for goal: Vector2i in [Vector2i(1, 27), Vector2i(9, 20)]:
            _harvest(harvester).cancel_harvest(true)
            mover.move_to(CellUtil.cell_to_world(CENTER + goal))
            _tick_until(mover.is_idle, 40.0)
        var across := _offset_of(harvester) == Vector2i(9, 20) and not _is_empty(harvester)
        _harvest(harvester)._assess_next_action()
        var emptied := _tick_until(func() -> bool: return _is_empty(harvester), 60.0)
        _teardown()
        var label := "%d refineries" % count
        TestHelper.assert_true(rests, "it waits at the bank without new searches, " + label)
        TestHelper.assert_true(across, "fixture: the player drove it round, " + label)
        TestHelper.assert_true(emptied, "it unloads once it is on the other side, " + label)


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


# --- Orders while docking (#565) ---


## Sends a loaded harvester to `refinery` and ticks until it is in `phase`.
func _bring_to(phase: int, refinery: Node3D) -> Node3D:
    if phase == QUEUED:
        var first := _spawn_loaded_harvester(Vector2i(5, 1))
        _harvest(first).set_target_refinery(refinery)
        _tick_until(func() -> bool: return _client(first).get_state() == UNLOADING, 10.0)
    var harvester := _spawn_loaded_harvester(Vector2i(8, 1))
    _harvest(harvester).set_target_refinery(refinery)
    _tick_until(func() -> bool: return _client(harvester).get_state() == phase, 10.0)
    if phase == UNLOADING:
        _tick(120)
    return harvester


func test_order_to_another_refinery_replaces_the_dock() -> void:
    for phase: int in [MOVING, ROTATING, UNLOADING, QUEUED]:
        _setup()
        var refinery := _spawn_refinery(Vector2i.ZERO)
        var other := _spawn_refinery(Vector2i(0, 9))
        var harvester := _bring_to(phase, refinery)
        var reached := _client(harvester).get_state() == phase
        var before := _harvest(harvester).get_cargo()
        _harvest(harvester).set_target_refinery(other)
        var kept := _harvest(harvester).get_cargo()
        var heading := _uses(harvester, other)
        var client := _client(harvester)
        var left := _host(refinery).current_docker != client
        left = left and not client in _host(refinery).queue
        var next := _spawn_loaded_harvester(Vector2i(8, 4))
        _harvest(next).set_target_refinery(refinery)
        var both := _tick_until(
            func() -> bool: return _is_empty(harvester) and _is_empty(next), 90.0
        )
        _teardown()
        var label := "while " + str(DockClientComponent.State.keys()[phase])
        TestHelper.assert_true(reached and before > 0.0, "fixture: loaded, " + label)
        TestHelper.assert_eq(kept, before, "the rest of the load is kept, " + label)
        TestHelper.assert_true(heading, "it heads for the ordered refinery, " + label)
        TestHelper.assert_true(left, "it gives the old place up, " + label)
        TestHelper.assert_true(both, "it unloads there, and the next one here, " + label)


func test_order_to_the_same_refinery_changes_nothing() -> void:
    for phase: int in [MOVING, ROTATING, UNLOADING, QUEUED]:
        _setup()
        var refinery := _spawn_refinery(Vector2i.ZERO)
        var harvester := _bring_to(phase, refinery)
        var behind := _spawn_loaded_harvester(Vector2i(8, 4))
        _harvest(behind).set_target_refinery(refinery)
        var host := _host(refinery)
        var docked := host.current_docker
        var queue := host.queue.duplicate()
        var moves: Array[int] = [0]
        var mover := harvester.get_node("MovementController") as MovementController
        mover.movement_started.connect(func() -> void: moves[0] += 1)
        _harvest(harvester).set_target_refinery(refinery)
        var state := _client(harvester).get_state()
        var same := host.current_docker == docked and host.queue == queue
        var waiting := queue.size()
        _teardown()
        var label := "while " + str(DockClientComponent.State.keys()[phase])
        TestHelper.assert_eq(waiting, 2 if phase == QUEUED else 1, "fixture: a queue, " + label)
        TestHelper.assert_eq(state, phase, "it goes on, " + label)
        TestHelper.assert_true(same, "slot and queue stay as they are, " + label)
        TestHelper.assert_eq(moves[0], 0, "no new move, " + label)


func test_order_to_a_closing_refinery_keeps_the_dock() -> void:
    _setup()
    var refinery := _spawn_refinery(Vector2i.ZERO)
    var sold := _spawn_refinery(Vector2i(0, 9))
    var harvester := _bring_to(MOVING, refinery)
    _bm.sell_building(sold)
    var closed := not _host(sold).is_open()
    _harvest(harvester).set_target_refinery(sold)
    var kept := _uses(harvester, refinery)
    _teardown()
    TestHelper.assert_true(closed, "fixture: the other one is being sold")
    TestHelper.assert_true(kept, "it stays with the open refinery")


# --- The approach (#565) ---


func test_long_approach_keeps_the_slot() -> void:
    _setup()
    var refinery := _spawn_refinery(Vector2i(-10, 0))
    var harvester := _spawn_loaded_harvester(Vector2i(10, 0))
    var distance := (_offset_of(harvester) - (_host(refinery)._dock_cell - CENTER)).length()
    _harvest(harvester).set_cargo("tiberium_green", 10.0)
    _harvest(harvester).harvestable_types = PackedStringArray()
    var field := _spawn("TIBERIUM_GREEN_12", Vector2i(11, 3))
    var tempted := _harvest(harvester)._find_nearest_resource(harvester.global_position) == field
    _harvest(harvester).set_target_refinery(refinery)
    var unloads := _tick_until(
        func() -> bool: return _client(harvester).get_state() == UNLOADING, 30.0
    )
    var timeouts := _timeouts
    _teardown()
    TestHelper.assert_true(distance >= 15.0, "fixture: a long way, got %s" % distance)
    TestHelper.assert_true(tempted, "fixture: there is a field nearby")
    TestHelper.assert_true(unloads, "it obeys the order")
    TestHelper.assert_eq(timeouts, 0, "it is not evicted on the way")


## Two ways to hang on the way: without moving, and to and fro between two cells.
func test_stuck_harvester_loses_the_slot() -> void:
    for to_and_fro: bool in [false, true]:
        _setup()
        var refinery := _spawn_refinery(Vector2i.ZERO)
        var stuck := _spawn_loaded_harvester(Vector2i(8, 6))
        var next := _spawn_loaded_harvester(Vector2i(8, 0))
        _harvest(stuck).set_target_refinery(refinery)
        _harvest(next).set_target_refinery(refinery)
        var had_slot := _host(refinery).current_docker == _client(stuck)
        var mover := stuck.get_node("MovementController") as MovementController
        var home := stuck.global_position
        # Out of the tick loop, so that nothing but the test moves it.
        mover.name = "Broken"
        var seconds := 0.0
        while _host(refinery).current_docker == _client(stuck) and seconds < 20.0:
            if to_and_fro:
                var aside := int(seconds) % 2 == 1
                stuck.global_position = home + Vector3(CellUtil.CELL_SIZE if aside else 0.0, 0, 0)
            _tick(1)
            seconds += DT
        var emptied := _tick_until(func() -> bool: return _is_empty(next), 40.0)
        _teardown()
        var label := "to and fro" if to_and_fro else "standing"
        TestHelper.assert_true(had_slot, "fixture: the stuck one has the slot, " + label)
        TestHelper.assert_true(
            seconds > 4.0 and seconds < 8.0, "evicted after %.1f s, %s" % [seconds, label]
        )
        TestHelper.assert_true(emptied, "the next one unloads, " + label)


# --- The dock stays usable (#565) ---

## Where the refinery stands. `rows` is the ground around its dock, "#" for water.
const SITES: Dictionary = {
    "open ground": {"offset": Vector2i.ZERO, "rows": []},
    "map corner": {"offset": Vector2i(54, 0), "rows": []},
    "passage to the east":
    {
        "offset": Vector2i(-10, 5),
        "rows":
        [
            "################",
            "................",
            "................",
            "................",
            "................",
            "################",
        ],
    },
}


func _flood_around(dock: Vector2i, rows: Array) -> void:
    for z in rows.size():
        for x in String(rows[z]).length():
            if rows[z][x] == "#":
                _ts.set_land_type(dock + Vector2i(x - 4, z - 2), "water")


## Dry cells near the dock that touch neither the refinery nor its pads.
func _start_cells(dock: Vector2i) -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    for x in range(-9, 11):
        for z in range(-1, 3):
            var cell := dock + Vector2i(x, z)
            if x > -6 and x < 2 or not CellUtil.is_in_diamond(cell, _ts.grid_cells):
                continue
            cells.append(cell - CENTER)
    cells.shuffle()
    return cells


func test_every_harvester_unloads_without_a_field() -> void:
    for site: String in SITES:
        for count: int in [5, 10]:
            for run in 2 if count == 5 else 1:
                _setup()
                seed(run)
                var refinery := _spawn_refinery(SITES[site]["offset"])
                var dock := _host(refinery)._dock_cell
                _flood_around(dock, SITES[site]["rows"])
                var cells := _start_cells(dock)
                var harvesters: Array[Node3D] = []
                for i in count:
                    var harvester := _spawn_loaded_harvester(cells[i])
                    _harvest(harvester).set_cargo("tiberium_green", 4.0)
                    harvesters.append(harvester)
                for harvester in harvesters:
                    _harvest(harvester).set_target_refinery(refinery)
                _tick_until(func() -> bool: return harvesters.all(_is_empty), 20.0 * count)
                var loaded := 0
                for harvester in harvesters:
                    loaded += 0 if _is_empty(harvester) else 1
                _tick(300)
                var blocked: bool = _sh.is_any_entity_on_cell(dock)
                _teardown()
                var label := "%s, %d harvesters, run %d" % [site, count, run]
                TestHelper.assert_eq(harvesters.size(), count, "fixture: " + label)
                TestHelper.assert_eq(loaded, 0, "all unload, " + label)
                TestHelper.assert_true(not blocked, "the dock is free afterwards, " + label)


## True when a unit can still drive from the dock to `goal` with `taken` cells occupied.
func _way_out(dock: Vector2i, goal: Vector2i, taken: Array[Vector2i]) -> bool:
    var cells: Array[Vector2i] = [dock]
    var next := 0
    while next < cells.size() and not cells.has(goal):
        for dx in range(-1, 2):
            for dz in range(-1, 2):
                var cell := cells[next] + Vector2i(dx, dz)
                var near := absi(cell.x - dock.x) <= 14 and absi(cell.y - dock.y) <= 14
                var free: bool = not _sh.get_building_cells().has(CellUtil.cell_key(cell))
                free = free and _ts.get_land_type(cell) != "water"
                if near and free and not cells.has(cell) and not taken.has(cell):
                    cells.append(cell)
        next += 1
    return cells.has(goal)


## Wait cells are handed out one after the other, as to a growing queue.
func test_wait_cells_leave_a_way_out() -> void:
    var lane: Array = [
        "##############", "##############", "....", "##############", "##############"
    ]
    for site: String in ["open ground", "lane one cell wide"]:
        _setup()
        var refinery := _spawn_refinery(Vector2i(-6, 0))
        var dock := _host(refinery)._dock_cell
        if site != "open ground":
            _flood_around(dock, lane)
        var goal := dock + Vector2i(13, 0)
        var open_before := _way_out(dock, goal, [])
        var mover := _spawn_loaded_harvester(Vector2i(20, 0)).get_node("MovementController")
        var taken: Array[Vector2i] = []
        for i in 20:
            var cell := _host(refinery).find_wait_cell(mover.get_locomotor_data())
            if _sh.reserve_cell(cell):
                taken.append(cell)
        var open_after := _way_out(dock, goal, taken)
        _teardown()
        TestHelper.assert_true(open_before, "fixture: a way out, " + site)
        TestHelper.assert_eq(taken.size(), 20, "a cell for each, " + site)
        TestHelper.assert_true(open_after, "the way out stays open, " + site)


func test_unit_parked_on_the_dock_makes_room() -> void:
    for enemy: bool in [false, true]:
        _setup()
        var refinery := _spawn_refinery(Vector2i.ZERO)
        var dock := _host(refinery)._dock_cell
        var parked := _spawn_loaded_harvester(dock - CENTER)
        var owner := parked.get_node("StatsComponent") as StatsComponent
        owner.player_id = 1 if enemy else 0
        var hostile: bool = PlayerManager.is_enemy(0, owner.player_id)
        var harvester := _spawn_loaded_harvester(Vector2i(8, 0))
        _harvest(harvester).set_target_refinery(refinery)
        var emptied := _tick_until(func() -> bool: return _is_empty(harvester), 40.0)
        var moved := CellUtil.world_to_cell(parked.global_position) != dock
        _teardown()
        TestHelper.assert_eq(hostile, enemy, "fixture: owner")
        TestHelper.assert_eq(moved, not enemy, "only an own unit makes room, enemy=%s" % enemy)
        TestHelper.assert_eq(emptied, not enemy, "the harvester unloads, enemy=%s" % enemy)


## Making room is not an order: the player's attack order goes on.
func test_unit_that_makes_room_keeps_its_attack_order() -> void:
    _setup()
    var refinery := _spawn_refinery(Vector2i.ZERO)
    var dock := _host(refinery)._dock_cell
    var tank := _spawn("GDI_TITAN", dock - CENTER)
    var target := _spawn("GDI_TITAN", dock - CENTER + Vector2i(3, 0))
    (target.get_node("StatsComponent") as StatsComponent).player_id = 1
    var combat := tank.get_node("CombatComponent") as CombatComponent
    combat.set_target(target)
    var attacks := combat.get_target() == target
    var harvester := _spawn_loaded_harvester(Vector2i(8, 0))
    _harvest(harvester).set_target_refinery(refinery)
    var emptied := _tick_until(func() -> bool: return _is_empty(harvester), 40.0)
    var moved := CellUtil.world_to_cell(tank.global_position) != dock
    var kept := combat.get_target() == target
    _teardown()
    TestHelper.assert_true(attacks, "fixture: the tank has a target")
    TestHelper.assert_true(moved and emptied, "it makes room and the harvester unloads")
    TestHelper.assert_true(kept, "it still has its target")


func test_wait_cell_is_free_again_when_its_unit_dies() -> void:
    _setup()
    var refinery := _spawn_refinery(Vector2i.ZERO)
    var harvester := _spawn_loaded_harvester(Vector2i(8, 0))
    _harvest(harvester).set_cargo("tiberium_green", 1.0)
    _harvest(harvester).set_target_refinery(refinery)
    var mover := harvester.get_node("MovementController") as MovementController
    _tick_until(func() -> bool: return _is_empty(harvester) and mover.is_moving(), 40.0)
    var goal := CellUtil.world_to_cell(mover.get_target_position())
    var held: bool = _is_empty(harvester) and _sh.is_cell_reserved(goal)
    harvester.free()
    var free: bool = not _sh.is_cell_reserved(goal)
    _teardown()
    TestHelper.assert_true(held, "fixture: it leaves the dock for a cell it has reserved")
    TestHelper.assert_true(free, "nobody holds the cell any more")
