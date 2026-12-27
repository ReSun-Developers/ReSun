extends Node

# A refinery that is sold or destroyed while a harvester uses it (#561), with
# factory-spawned entities and every component ticked together.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const REFINERY: String = "GDI_REFINERY"
const HARVESTER: String = "GDI_HARVESTER"
const SITE_A: Vector2i = Vector2i(0, 0)
const SITE_B: Vector2i = Vector2i(0, 9)
const FULL_LOAD: float = 28.0
const MOVING: int = DockClientComponent.State.MOVING
const ROTATING: int = DockClientComponent.State.ROTATING
const UNLOADING: int = DockClientComponent.State.UNLOADING
const QUEUED: int = DockClientComponent.State.QUEUED
const CLIP: String = "res://__refinery_buildup__.tscn"
const CLIP_SECONDS: float = 4.0
const PHASES: Array[int] = [MOVING, ROTATING, UNLOADING, QUEUED]

var _ts: Node = null
var _sh: Node = null
var _bm: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _cancels: int = 0
var _refinery_art: ArtData = null


func _setup() -> void:
    # The refinery of the game folds up when it is sold; here only where a test says so.
    var data: EntityData = _ef.get_entity_data(REFINERY)
    _refinery_art = data.art_data
    data.art_data = _refinery_art.duplicate() as ArtData
    data.art_data.animations = []
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()
    _cancels = 0


func _teardown() -> void:
    (_ef.get_entity_data(REFINERY) as EntityData).art_data = _refinery_art
    BatchLoader._cache.erase(CLIP)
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


func _spawn(id: String, offset: Vector2i, parent: Node = null) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": 0,
        "parent": parent if parent else Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity


func _spawn_loaded_harvester(offset: Vector2i, parent: Node = null) -> Node3D:
    var entity := _spawn(HARVESTER, offset, parent)
    var harvest := _harvest(entity)
    harvest.set_cargo("tiberium_green", FULL_LOAD)
    # No field anywhere, whatever earlier suites left in the tree.
    harvest.harvestable_types = PackedStringArray(["none"])
    _client(entity).dock_cancelled.connect(func() -> void: _cancels += 1)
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


func _tick_until(done: Callable, max_frames: int) -> bool:
    for i in max_frames:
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


func _mover(entity: Node3D) -> MovementController:
    return entity.get_node("MovementController") as MovementController


## Sends a loaded harvester to `refinery` and ticks until it is in `phase`.
func _bring_to(phase: int, refinery: Node3D, parent: Node = null) -> Node3D:
    if phase == QUEUED:
        var first := _spawn_loaded_harvester(Vector2i(5, 1), parent)
        _harvest(first).set_target_refinery(refinery)
        _tick_until(func() -> bool: return _client(first).get_state() == UNLOADING, 600)
    var harvester := _spawn_loaded_harvester(Vector2i(8, 1), parent)
    _harvest(harvester).set_target_refinery(refinery)
    _tick_until(func() -> bool: return _client(harvester).get_state() == phase, 600)
    if phase == UNLOADING:
        _tick(120)
    elif phase != ROTATING:
        _tick(20)
    return harvester


## The removal as in a match, including the deletion at the end of the frame.
func _lose(refinery: Node3D, sold: bool) -> bool:
    if sold:
        _bm.sell_building(refinery)
    else:
        (refinery.get_node("HealthComponent") as HealthComponent).kill()
    var removed := refinery.is_queued_for_deletion()
    refinery.free()
    _sh.rebuild()
    return removed


func _label(phase: int, sold: bool) -> String:
    var phase_name: String = DockClientComponent.State.keys()[phase]
    return "%s while %s" % ["sold" if sold else "destroyed", phase_name]


func test_harvester_delivers_the_rest_to_another_refinery() -> void:
    for sold: bool in [true, false]:
        for phase in PHASES:
            _setup()
            var refinery := _spawn(REFINERY, SITE_A)
            var other := _spawn(REFINERY, SITE_B)
            var harvester := _bring_to(phase, refinery)
            var reached := _client(harvester).get_state() == phase
            var before := _harvest(harvester).get_cargo()
            var removed := _lose(refinery, sold)
            var kept := _harvest(harvester).get_cargo()
            _tick(2)
            var engaged := _client(harvester)._target_host == other
            engaged = engaged or _client(harvester)._queued_host == other
            var emptied := _tick_until(
                func() -> bool: return _harvest(harvester).get_cargo() <= 0.0, 3600
            )
            _teardown()
            var label := _label(phase, sold)
            TestHelper.assert_true(reached and removed, "fixture: refinery " + label)
            TestHelper.assert_true(before > 0.0, "fixture: loaded, " + label)
            TestHelper.assert_eq(kept, before, "the load is kept, " + label)
            TestHelper.assert_true(engaged, "it heads for the other refinery, " + label)
            TestHelper.assert_true(emptied, "it unloads there, " + label)


func test_harvester_waits_for_a_new_refinery() -> void:
    for sold: bool in [true, false]:
        for phase in PHASES:
            _setup()
            var refinery := _spawn(REFINERY, SITE_A)
            var harvester := _bring_to(phase, refinery)
            var reached := _client(harvester).get_state() == phase
            var before := _harvest(harvester).get_cargo()
            _lose(refinery, sold)
            var lost_at := harvester.global_position
            _tick(600)
            var drift := harvester.global_position.distance_to(lost_at) / CellUtil.CELL_SIZE
            var idle := _client(harvester).get_state() == DockClientComponent.State.IDLE
            var waited := idle and not _mover(harvester).is_moving()
            var kept := _harvest(harvester).get_cargo()
            _spawn(REFINERY, SITE_B)
            var emptied := _tick_until(
                func() -> bool: return _harvest(harvester).get_cargo() <= 0.0, 3600
            )
            _teardown()
            var label := _label(phase, sold)
            TestHelper.assert_true(reached and before > 0.0, "fixture: refinery " + label)
            TestHelper.assert_true(waited, "it leaves the dock state and waits, " + label)
            TestHelper.assert_true(drift <= 2.0, "it stops driving to the lost dock, " + label)
            TestHelper.assert_eq(kept, before, "the load is kept while waiting, " + label)
            TestHelper.assert_true(emptied, "it unloads at the new refinery, " + label)


func test_harvester_with_room_returns_to_the_field() -> void:
    _setup()
    var refinery := _spawn(REFINERY, SITE_A)
    _spawn(REFINERY, SITE_B)
    var harvester := _bring_to(UNLOADING, refinery)
    var cargo := _harvest(harvester).get_cargo()
    _lose(refinery, true)
    var field := _spawn("TIBERIUM_GREEN_12", Vector2i(12, 1))
    _harvest(harvester).harvestable_types = PackedStringArray()
    _tick(2)
    var state := _harvest(harvester)._state
    var targeted := _harvest(harvester)._current_resource == field
    _teardown()
    TestHelper.assert_true(cargo > 0.0 and cargo < FULL_LOAD, "fixture: partly unloaded")
    TestHelper.assert_eq(state, HarvestComponent.State.SEEK_NODE, "it goes back to harvesting")
    TestHelper.assert_true(targeted, "it heads for the field")


func test_order_right_after_the_loss_wins() -> void:
    _setup()
    var refinery := _spawn(REFINERY, SITE_A)
    var near := _spawn(REFINERY, SITE_B)
    var far := _spawn(REFINERY, Vector2i(0, -14))
    var harvester := _bring_to(UNLOADING, refinery)
    _lose(refinery, true)
    var near_is_nearest := _client(harvester).find_nearest_host(harvester) == near
    _harvest(harvester).set_target_refinery(far)
    _tick(5)
    var kept := _client(harvester)._target_host == far
    _teardown()
    TestHelper.assert_true(near_is_nearest, "fixture: the ordered refinery is not the nearest")
    TestHelper.assert_true(kept, "the player's order is kept")


func test_move_order_right_after_the_loss_wins() -> void:
    _setup()
    var refinery := _spawn(REFINERY, SITE_A)
    _spawn(REFINERY, SITE_B)
    var harvester := _bring_to(UNLOADING, refinery)
    _lose(refinery, true)
    var goal := CellUtil.cell_to_world(CENTER + Vector2i(14, 1))
    _mover(harvester).move_to(goal)
    _harvest(harvester).cancel_harvest(true)
    _tick(600)
    var away := harvester.global_position.distance_to(goal)
    var state := _client(harvester).get_state()
    _teardown()
    TestHelper.assert_true(away < CellUtil.CELL_SIZE, "it drives to the ordered cell")
    TestHelper.assert_eq(state, DockClientComponent.State.IDLE, "it does not seek a dock")


func test_dying_refinery_is_not_picked() -> void:
    _setup()
    var refinery := _spawn(REFINERY, SITE_A)
    var other := _spawn(REFINERY, SITE_B)
    var harvester := _spawn_loaded_harvester(Vector2i(8, 1))
    var picked := _client(harvester).find_nearest_host(harvester) == refinery
    _bm.sell_building(refinery)
    var in_tree := refinery.is_inside_tree()
    var skipped := _client(harvester).find_nearest_host(harvester) == other
    _teardown()
    TestHelper.assert_true(picked, "fixture: the refinery is the nearest")
    TestHelper.assert_true(in_tree, "fixture: a sold refinery is in the tree until frame end")
    TestHelper.assert_true(skipped, "the sold refinery is skipped")


## The cell is reserved from the approach on. That includes the gap after a docker
## gave up its approach while others queue: the slot is empty but still held.
func test_dock_cell_reservation_is_released() -> void:
    for vacating: bool in [false, true]:
        _setup()
        var refinery := _spawn(REFINERY, SITE_A)
        var dock_cell: Vector2i = _host(refinery)._dock_cell
        var harvester := _bring_to(MOVING, refinery)
        if vacating:
            var next := _spawn_loaded_harvester(Vector2i(8, 4))
            _harvest(next).set_target_refinery(refinery)
            _client(harvester).cancel()
        var held: bool = _sh.is_cell_reserved(dock_cell)
        var empty := _host(refinery).current_docker == null
        _lose(refinery, true)
        var leaked: bool = _sh.is_cell_reserved(dock_cell)
        _teardown()
        TestHelper.assert_eq(empty, vacating, "fixture: the slot is empty only while vacating")
        TestHelper.assert_true(held, "fixture: the dock cell is reserved")
        TestHelper.assert_true(not leaked, "no reservation stays behind, vacating=%s" % vacating)


## Everyone from the lost refinery arrives at the other one. The first in line needs
## longer than the host's timeout, but it keeps the slot while it drives (#565).
func test_all_harvesters_of_a_lost_refinery_deliver() -> void:
    _setup()
    var refinery := _spawn(REFINERY, SITE_A)
    var other := _spawn(REFINERY, SITE_B)
    var harvesters: Array[Node3D] = []
    for i in 3:
        var harvester := _spawn_loaded_harvester(Vector2i(6 + 2 * i, 1 + i % 2 * 2))
        _harvest(harvester).set_target_refinery(refinery)
        harvesters.append(harvester)
    _tick(400)
    var queued := _host(refinery).get_queue_size()
    var timeouts: Array[int] = [0]
    _host(other).dock_timeout.connect(func(_docker: Node) -> void: timeouts[0] += 1)
    _lose(refinery, false)
    _tick_until(
        func() -> bool:
            return harvesters.all(
                func(harvester: Node3D) -> bool: return _harvest(harvester).get_cargo() <= 0.0
            ),
        7200
    )
    var left: Array = harvesters.map(
        func(harvester: Node3D) -> float: return _harvest(harvester).get_cargo()
    )
    _teardown()
    TestHelper.assert_eq(queued, 2, "fixture: two harvesters queue at the lost refinery")
    TestHelper.assert_eq(timeouts[0], 0, "nobody loses the slot on the way")
    TestHelper.assert_eq(left, [0.0, 0.0, 0.0], "every harvester unloads at the other refinery")


## While a docker leaves the dock cell, the slot is empty but already promised to the
## queue. Someone who asks in that gap lines up: the leaver itself, or a newcomer.
func test_request_while_the_dock_is_vacated_is_queued() -> void:
    for leaver_returns: bool in [true, false]:
        _setup()
        var refinery := _spawn(REFINERY, SITE_A)
        var leaver := _bring_to(MOVING, refinery)
        var next := _spawn_loaded_harvester(Vector2i(8, 4))
        _harvest(next).set_target_refinery(refinery)
        _harvest(leaver).cancel_harvest(true)
        _mover(leaver).stop()
        var asker := leaver if leaver_returns else _spawn_loaded_harvester(Vector2i(10, 4))
        _harvest(asker).set_target_refinery(refinery)
        var gap := _host(refinery).current_docker == null
        var waiting := _client(asker) in _host(refinery).queue
        _tick(2)
        var promoted := _host(refinery).current_docker == _client(next)
        var emptied := _tick_until(func() -> bool: return _harvest(asker).get_cargo() <= 0.0, 7200)
        _teardown()
        var label := "leaver returns" if leaver_returns else "newcomer"
        TestHelper.assert_true(gap, "fixture: the slot is empty, " + label)
        TestHelper.assert_true(waiting, "it waits in the queue, " + label)
        TestHelper.assert_true(promoted, "the first in line gets the slot, " + label)
        TestHelper.assert_true(emptied, "it unloads in the end, " + label)


func test_queue_survives_the_death_of_a_waiting_harvester() -> void:
    _setup()
    var refinery := _spawn(REFINERY, SITE_A)
    var other := _spawn(REFINERY, SITE_B)
    var dead := _bring_to(QUEUED, refinery)
    var last := _spawn_loaded_harvester(Vector2i(10, 4))
    _harvest(last).set_target_refinery(refinery)
    var before := _host(refinery).get_queue_size()
    dead.free()
    var after := _host(refinery).get_queue_size()
    _lose(refinery, true)
    _tick(2)
    var client := _client(last)
    var engaged := client._target_host == other or client._queued_host == other
    _teardown()
    TestHelper.assert_eq(before, 2, "fixture: two harvesters wait")
    TestHelper.assert_eq(after, 1, "a dead harvester leaves the queue")
    TestHelper.assert_true(engaged, "the one behind it heads for the other refinery")


## A refinery whose art has a BUILDUP clip, so that it folds up when it is sold.
func _spawn_folding_refinery(offset: Vector2i) -> Node3D:
    var animation := Animation.new()
    animation.length = CLIP_SECONDS
    var library := AnimationLibrary.new()
    library.add_animation("unfold", animation)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    var root := Node3D.new()
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    BatchLoader._cache[CLIP] = scene
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.BUILDUP
    clip.model_path = CLIP
    var data: EntityData = _ef.get_entity_data(REFINERY)
    var plain := data.art_data
    var art := plain.duplicate() as ArtData
    art.animations = [clip]
    data.art_data = art
    var refinery := _spawn(REFINERY, offset)
    data.art_data = plain
    return refinery


func _is_folding(refinery: Node3D) -> bool:
    var transition := StructureTransitionComponent.of(refinery)
    var closing := transition and transition.phase == StructureTransitionComponent.Phase.CLOSING
    return closing and not refinery.is_queued_for_deletion()


func _uses(harvester: Node3D, refinery: Node3D) -> bool:
    var client := _client(harvester)
    return client._target_host == refinery or client._queued_host == refinery


func test_harvester_is_released_when_the_refinery_starts_to_fold_up() -> void:
    for phase in PHASES:
        _setup()
        var refinery := _spawn_folding_refinery(SITE_A)
        var other := _spawn(REFINERY, SITE_B)
        var harvester := _bring_to(phase, refinery)
        var reached := _client(harvester).get_state() == phase
        var before := _harvest(harvester).get_cargo()
        var held: bool = _sh.is_cell_reserved(_host(refinery)._dock_cell)
        _bm.sell_building(refinery)
        var state := _client(harvester).get_state()
        var leaked: bool = _sh.is_cell_reserved(_host(refinery)._dock_cell)
        _tick(2)
        var engaged := _uses(harvester, other)
        var kept := _harvest(harvester).get_cargo()
        var folding := _is_folding(refinery)
        _teardown()
        var label := _label(phase, true)
        TestHelper.assert_true(reached and before > 0.0, "fixture: folding refinery " + label)
        TestHelper.assert_true(folding, "fixture: it still folds up, " + label)
        TestHelper.assert_eq(state, DockClientComponent.State.IDLE, "free at once, " + label)
        if phase == MOVING:
            TestHelper.assert_true(held, "fixture: dock cell held, " + label)
        TestHelper.assert_true(not leaked, "the dock cell is given back, " + label)
        TestHelper.assert_eq(kept, before, "the load is kept, " + label)
        TestHelper.assert_true(engaged, "it heads for the other refinery, " + label)


func test_folding_refinery_accepts_nobody() -> void:
    _setup()
    var refinery := _spawn_folding_refinery(SITE_A)
    var harvester := _spawn_loaded_harvester(Vector2i(8, 1))
    var client := _client(harvester)
    var found_before := client.find_nearest_host(harvester) == refinery
    _bm.sell_building(refinery)
    var folding := _is_folding(refinery)
    var found := client.find_nearest_host(harvester) != null
    var docked := _host(refinery).request_dock(client)
    var untouched := _host(refinery).current_docker == null and _host(refinery).queue.is_empty()
    _teardown()
    TestHelper.assert_true(found_before, "fixture: it is found before the sale")
    TestHelper.assert_true(folding, "fixture: it folds up")
    TestHelper.assert_true(not found, "a folding refinery is not found")
    TestHelper.assert_true(not docked and untouched, "a request neither docks nor queues")


## The order is refused, and the delivery retry picks the nearest open refinery.
func test_order_to_a_folding_refinery_leads_to_another_one() -> void:
    _setup()
    var refinery := _spawn_folding_refinery(SITE_A)
    var other := _spawn(REFINERY, SITE_B)
    var harvester := _spawn_loaded_harvester(Vector2i(8, 1))
    _bm.sell_building(refinery)
    _harvest(harvester).set_target_refinery(refinery)
    var client_state := _client(harvester).get_state()
    var harvest_state := _harvest(harvester)._state
    var queued := _host(refinery).get_queue_size()
    _tick(int(HarvestComponent.DELIVER_RETRY / DT) + 5)
    var folding := _is_folding(refinery)
    var engaged := _uses(harvester, other)
    _teardown()
    TestHelper.assert_eq(client_state, DockClientComponent.State.IDLE, "it does not wait there")
    TestHelper.assert_eq(queued, 0, "it is not queued there")
    TestHelper.assert_eq(harvest_state, HarvestComponent.State.DELIVERING, "it keeps delivering")
    TestHelper.assert_true(folding, "fixture: the first refinery still folds up")
    TestHelper.assert_true(engaged, "after the retry it heads for the other refinery")


func test_refinery_without_a_clip_is_open_until_the_sale() -> void:
    _setup()
    var refinery := _spawn(REFINERY, SITE_A)
    var harvester := _bring_to(UNLOADING, refinery)
    var clipless := StructureTransitionComponent.of(refinery) == null
    var open := _host(refinery).is_open()
    _bm.sell_building(refinery)
    var gone := refinery.is_queued_for_deletion()
    var closed := not _host(refinery).is_open()
    refinery.free()
    var state := _client(harvester).get_state()
    _teardown()
    TestHelper.assert_true(clipless, "fixture: no clip")
    TestHelper.assert_true(open, "it is open while it stands")
    TestHelper.assert_true(gone and closed, "the sale commits at once and closes it")
    TestHelper.assert_eq(state, DockClientComponent.State.IDLE, "its harvester is released")


## The whole world goes away at once: nobody may start seeking on the way out. The
## container added last leaves the tree first.
func test_match_teardown_starts_nothing() -> void:
    for refinery_leaves_first: bool in [true, false]:
        for phase: int in [MOVING, UNLOADING]:
            _setup()
            var world := Node3D.new()
            Engine.get_main_loop().root.add_child(world)
            var structures := Node3D.new()
            var units := Node3D.new()
            world.add_child(units if refinery_leaves_first else structures)
            world.add_child(structures if refinery_leaves_first else units)
            _spawn(REFINERY, SITE_B, structures)
            var refinery := _spawn(REFINERY, SITE_A, structures)
            var harvester := _bring_to(phase, refinery, units)
            var reached := _client(harvester).get_state() == phase
            var moves: Array[int] = [0]
            _mover(harvester).movement_started.connect(func() -> void: moves[0] += 1)
            Engine.get_main_loop().root.remove_child(world)
            _teardown()
            world.free()
            TestHelper.assert_true(reached, "fixture: docking under way")
            TestHelper.assert_eq(_cancels, 0, "no seek is triggered during teardown")
            TestHelper.assert_eq(moves[0], 0, "no move is issued during teardown")


## Nothing in the game changes a structure's owner yet; the dock must not treat
## a new owner like a lost refinery.
func test_owner_change_does_not_end_the_unload() -> void:
    _setup()
    var refinery := _spawn(REFINERY, SITE_A)
    var harvester := _bring_to(UNLOADING, refinery)
    (refinery.get_node("StatsComponent") as StatsComponent).player_id = 1
    var before := _harvest(harvester).get_cargo()
    _tick(60)
    var state := _client(harvester).get_state()
    var after := _harvest(harvester).get_cargo()
    _teardown()
    TestHelper.assert_eq(state, UNLOADING, "it keeps unloading")
    TestHelper.assert_true(after < before, "cargo keeps draining")
