extends Node

# The service depot repairs vehicles and aircraft (#572). Factory-spawned entities,
# orders through OrderSystem, every component ticked together. The shipped depot has
# no clips here, so all tests but the one for the clips also show it works without.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const DEPOT: String = "GDI_SERVICE_DEPOT"
const TANK: String = "GDI_TITAN"
const ORCA: String = "GDI_ORCA_FIGHTER"
const HARVESTER: String = "GDI_HARVESTER"
const RIFLE: String = "GDI_LIGHT_INFANTRY"
const MEDIC: String = "GDI_MEDIC"
const REPAIRER: String = "NOD_MOBILE_REPAIR_VEHICLE"
const TICK_TANK: String = "NOD_TICK_TANK"
const HOVER: String = "GDI_HOVER_MLRS"
const CARRYALL: String = "GDI_CARRYALL"
const ARM: String = "res://__depot_arm__.tscn"
const LIGHTS: String = "res://__depot_lights__.tscn"
const LIGHTS_DAMAGED: String = "res://__depot_lights_damaged__.tscn"
const UNLOADING: int = DockClientComponent.State.UNLOADING
const QUEUED: int = DockClientComponent.State.QUEUED

## A Titan costs 1000 and has 400 health. One step is 8 health, so a full repair has 50
## steps of 1000 / 50 * 20 % = 4 credits. 100 health take 13 steps.
const DAMAGE: int = 100
const STEP: int = 8
const STEP_COST: int = 4
const PRICE: int = 52
## 0.016 minutes of 900 frames are 14.4, rounded up to 15 of 30 frames a second.
const STEP_TICKS: int = 30
const CREDITS: int = 1000

var _ts: Node = null
var _sh: Node = null
var _sm: Node = null
var _bm: Node = null
var _em: Node = null
var _pm: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _saved: Dictionary = {}


func _setup(credits: int = CREDITS) -> void:
    # Moves that an earlier suite ordered but never ran.
    _sm._pending_moves.clear()
    _sm._pending_index = 0
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _sh.clear_reservations()
    var data: PlayerData = _pm.get_player_data(0)
    _saved = {
        "free": data.free_credits,
        "stored": data.stored_by_category.duplicate(),
        "teams": range(3).map(func(id: int) -> int: return _pm.get_player_data(id).team_id),
    }
    # Player 2 is an ally of player 0, player 1 an enemy.
    for id in 3:
        _pm.get_player_data(id).team_id = id % 2
    data.free_credits = credits
    data.stored_by_category.clear()
    ShroudSystem.explore_area(0, CENTER, 25)
    _sh.rebuild()


func _teardown() -> void:
    _sm.deselect_all()
    _sm._pending_moves.clear()
    _sm._pending_index = 0
    for path: String in [ARM, LIGHTS, LIGHTS_DAMAGED]:
        BatchLoader._cache.erase(path)
    for entity in _entities:
        if is_instance_valid(entity):
            _bm.unregister_building_entity(entity)
            entity.free()
    _entities.clear()
    # Shots still in flight; later suites count the projectiles under the root.
    for child in Engine.get_main_loop().root.get_children():
        if child is ProjectileController:
            child.free()
    var data: PlayerData = _pm.get_player_data(0)
    data.free_credits = _saved["free"]
    data.stored_by_category = _saved["stored"]
    for id in 3:
        _pm.get_player_data(id).team_id = _saved["teams"][id]
    ShroudSystem.cover_shroud(0)
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _spawn(
    id: String,
    offset: Vector2i,
    damage: int = 0,
    player_id: int = 0,
    overrides: Dictionary = {},
) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": player_id,
        "parent": Engine.get_main_loop().root,
        "overrides": overrides,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _health(entity).current_health -= damage
    _sh.rebuild()
    return entity


## `guard` lets idle units look for targets by themselves.
func _tick(frames: int, guard: bool = false) -> void:
    var bodies: Array[String] = ["MovementController", "CombatComponent", "CarryallComponent"]
    if guard:
        bodies.append("GuardComponent")
    for i in frames:
        _sh._physics_process(DT)
        _sm._process(DT)
        for entity in _entities:
            if not is_instance_valid(entity) or not entity.is_inside_tree():
                continue
            for part in bodies:
                var body := entity.get_node_or_null(part)
                # A unit on the hook of a Carryall is switched off.
                if body and body.can_process():
                    body._physics_process(DT)
            for part in [
                "DockHostComponent",
                "DockRepairComponent",
                "DockClientComponent",
                "RepairClientComponent",
                "HarvestComponent",
                "DeployComponent",
            ]:
                var component := entity.get_node_or_null(part)
                if component and component.is_processing() and component.can_process():
                    component._process(DT)
            if entity.has_node("DockRepairComponent"):
                for player in entity.find_children("*", "AnimationPlayer", true, false):
                    # advance() would also move a paused player.
                    if player.is_playing():
                        player.advance(DT)


func _tick_until(done: Callable, max_frames: int, guard: bool = false) -> bool:
    for i in max_frames:
        if done.call():
            return true
        _tick(1, guard)
    return done.call()


func _health(entity: Node3D) -> HealthComponent:
    return entity.get_node("HealthComponent") as HealthComponent


func _missing(entity: Node3D) -> int:
    return _health(entity).max_health - _health(entity).current_health


func _state(entity: Node3D) -> int:
    return (entity.get_node("DockClientComponent") as DockClientComponent).get_state()


func _host(depot: Node3D) -> DockHostComponent:
    return depot.get_node("DockHostComponent") as DockHostComponent


func _load(carryall: Node3D) -> Node3D:
    return (carryall.get_node("CarryallComponent") as CarryallComponent).get_load()


func _repair(depot: Node3D) -> DockRepairComponent:
    return depot.get_node("DockRepairComponent") as DockRepairComponent


func _cell(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position) - CENTER


## Whether the unit stands somewhere on the 3x3 cells of a depot at the centre.
func _on_plate(entity: Node3D) -> bool:
    return maxi(absi(_cell(entity).x), absi(_cell(entity).y)) <= 1


func _credits() -> int:
    return _em.get_balance(0)


func _click(
    units: Array[Node3D], target: Node3D, offset: Vector2i = Vector2i.ZERO
) -> OrderResolution:
    _sm.deselect_all()
    for unit in units:
        _sm.add_entity(unit.get_node("SelectComponent") as SelectComponent)
    var pos := target.global_position if target else CellUtil.cell_to_world(CENTER + offset)
    var modifiers := OrderSystem.build_modifiers_for(false, false, false, false)
    var resolution := OrderSystem.resolve(target, CellUtil.world_to_cell(pos), pos, modifiers)
    OrderSystem.issue(resolution.orders)
    return resolution


## The stop hotkey for one unit.
func _stop(unit: Node3D) -> void:
    _sm.deselect_all()
    _sm.add_entity(unit.get_node("SelectComponent") as SelectComponent)
    var mouse := MouseHandler.new()
    mouse.selection_manager = _sm
    mouse.apply_selection_hotkey(true)
    mouse.free()


## A depot with a damaged tank on it, some steps into the repair.
func _start_repair(depot: Node3D) -> Node3D:
    var tank := _spawn(TANK, Vector2i(6, 0), DAMAGE)
    _click([tank], depot)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _repair(depot).is_repairing, 900), "the repair starts"
    )
    _tick(STEP_TICKS * 2 + 5)
    TestHelper.assert_eq(_missing(tank), DAMAGE - 3 * STEP, "three steps are done")
    return tank


func test_damaged_tank_is_repaired_for_credits_and_leaves() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(12, 3), DAMAGE)
    var resolution := _click([tank], depot)
    TestHelper.assert_eq(resolution.cursor, CursorState.Type.ENTER, "the cursor shows it may enter")
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _repair(depot).is_repairing, 1800), "the repair starts"
    )
    TestHelper.assert_eq(_cell(tank), Vector2i.ZERO, "on the middle of the plate")
    TestHelper.assert_eq(_missing(tank), DAMAGE - STEP, "with the first step")
    _tick(STEP_TICKS * 11 + 10)
    TestHelper.assert_eq(_missing(tank), DAMAGE - 12 * STEP, "a step every half second")
    TestHelper.assert_eq(_credits(), CREDITS - 12 * STEP_COST, "each one paid")
    _tick(600)
    TestHelper.assert_eq(_missing(tank), 0, "the tank is whole")
    TestHelper.assert_eq(_credits(), CREDITS - PRICE, "the price is right")
    TestHelper.assert_true(not _on_plate(tank), "it made room: %s" % _cell(tank))
    TestHelper.assert_true(not _repair(depot).is_repairing, "the depot rests")
    TestHelper.assert_eq(_host(depot).current_docker, null, "and is free")
    _teardown()


func test_aircraft_and_harvester_are_repaired() -> void:
    for id: String in [ORCA, HARVESTER]:
        _setup()
        var depot := _spawn(DEPOT, Vector2i.ZERO)
        var unit := _spawn(id, Vector2i(8, 0), 50)
        _click([unit], depot)
        _tick(1800)
        TestHelper.assert_eq(_missing(unit), 0, "%s is whole" % id)
        TestHelper.assert_true(_credits() < CREDITS, "%s: it was paid" % id)
        TestHelper.assert_true(not _on_plate(unit), "%s made room" % id)
        _teardown()


func test_order_needs_a_damaged_own_vehicle_and_an_own_depot() -> void:
    # [name, unit, damage, owner of the depot, accepted]
    var cases: Array[Array] = [
        ["damaged tank", TANK, 100, 0, true],
        ["whole tank", TANK, 0, 0, false],
        ["whole harvester", HARVESTER, 0, 0, false],
        ["damaged infantry", MEDIC, 20, 0, false],
        ["depot of the enemy", HARVESTER, 100, 1, false],
    ]
    for case: Array in cases:
        _setup()
        var depot := _spawn(DEPOT, Vector2i.ZERO, 0, case[3])
        var unit := _spawn(case[1], Vector2i(4, 0), case[2])
        var resolution := _click([unit], depot)
        TestHelper.assert_eq(resolution.cursor == CursorState.Type.ENTER, case[4], case[0])
        _tick(300)
        TestHelper.assert_eq(_missing(unit) < case[2], case[4], "%s: repaired" % case[0])
        _teardown()


func test_repair_waits_for_credits() -> void:
    # Enough for two steps and a bit.
    _setup(2 * STEP_COST + 1)
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(6, 0), DAMAGE)
    _click([tank], depot)
    _tick(1200)
    TestHelper.assert_eq(_missing(tank), DAMAGE - 2 * STEP, "two steps, then health stays")
    TestHelper.assert_eq(_credits(), 1, "nothing is taken for a step that is not made")
    TestHelper.assert_eq(_cell(tank), Vector2i.ZERO, "it keeps the place, far beyond any timeout")
    TestHelper.assert_true(not _repair(depot).is_repairing, "the depot shows no work")
    _em.add(0, CREDITS, "test", "", true)
    _tick(900)
    TestHelper.assert_eq(_missing(tank), 0, "it goes on when credits arrive")
    TestHelper.assert_eq(_credits(), 2 * STEP_COST + 1 + CREDITS - PRICE, "for the same price")
    _teardown()


func test_units_are_repaired_one_after_the_other() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var tanks: Array[Node3D] = []
    for z in [-2, 0, 2]:
        tanks.append(_spawn(TANK, Vector2i(6, z), DAMAGE))
    TestHelper.assert_eq(_click(tanks, depot).orders.size(), 3, "all three get the order")
    var most_at_work := 0
    for i in 3600:
        _tick(1)
        var at_work := 0
        for tank in tanks:
            at_work += 1 if _state(tank) == UNLOADING else 0
        most_at_work = maxi(most_at_work, at_work)
    TestHelper.assert_eq(most_at_work, 1, "never two at once")
    for tank in tanks:
        TestHelper.assert_eq(_missing(tank), 0, "each is whole")
        TestHelper.assert_true(not _on_plate(tank), "and off the plate: %s" % _cell(tank))
    TestHelper.assert_eq(_credits(), CREDITS - 3 * PRICE, "three times the price")
    _teardown()


func test_far_unit_arrives_after_the_dock_gave_up_waiting() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(18, 0), DAMAGE)
    var host := _host(depot)
    var evictions: Array[Node] = []
    host.dock_timeout.connect(func(docker: Node) -> void: evictions.append(docker))
    # Shorter than the tank needs for one cell, until the dock has given up once.
    var timeout := host.stale_timeout
    host.stale_timeout = 0.3
    _click([tank], depot)
    _tick(30)
    host.stale_timeout = timeout
    TestHelper.assert_true(evictions.size() > 0, "the dock gave the slot away on the way")
    TestHelper.assert_true(_missing(tank) > 0, "fixture: not repaired yet")
    _tick(3000)
    TestHelper.assert_eq(_missing(tank), 0, "the tank is repaired all the same")
    _teardown()


func test_same_order_again_keeps_the_place_in_the_queue() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var first := _start_repair(depot)
    var second := _spawn(TANK, Vector2i(6, -3), DAMAGE)
    var third := _spawn(TANK, Vector2i(6, 3), DAMAGE)
    _click([second], depot)
    _click([third], depot)
    TestHelper.assert_eq(_state(second), QUEUED, "the second one waits")
    _click([second], depot)
    _click([first], depot)
    TestHelper.assert_eq(_state(first), UNLOADING, "the first one is still at it")
    TestHelper.assert_eq(
        _host(depot).queue,
        (
            [second.get_node("DockClientComponent"), third.get_node("DockClientComponent")]
            as Array[Node]
        ),
        "nobody lost the place"
    )
    _teardown()


func test_lost_depot_ends_the_repair() -> void:
    for how: String in ["sold", "destroyed"]:
        _setup()
        var depot := _spawn(DEPOT, Vector2i.ZERO)
        var tank := _start_repair(depot)
        var waiting := _spawn(TANK, Vector2i(6, 3), DAMAGE)
        _click([waiting], depot)
        TestHelper.assert_eq(_state(waiting), QUEUED, "%s: another one waits" % how)
        var paid := CREDITS - _credits()
        if how == "destroyed":
            _health(depot).kill()
        else:
            TestHelper.assert_true(_bm.sell_building(depot), "it is sold")
        var credits := _credits()
        # The runner never ends a frame, so the queued deletion is done by hand.
        _tick(5)
        depot.free()
        _entities.erase(depot)
        _tick(300)
        TestHelper.assert_eq(paid, 3 * STEP_COST, "%s: only the steps are paid" % how)
        TestHelper.assert_eq(_credits(), credits, "%s: no more is taken" % how)
        TestHelper.assert_eq(_missing(tank), DAMAGE - 3 * STEP, "%s: health stays" % how)
        for unit: Node3D in [tank, waiting]:
            TestHelper.assert_eq(_state(unit), DockClientComponent.State.IDLE, "%s: free" % how)
            _click([unit], null, Vector2i(3, 9 if unit == tank else 12))
            # A move starts in the next frame; a second click would replace it.
            _tick(1)
        _tick(900)
        TestHelper.assert_eq(_cell(tank), Vector2i(3, 9), "%s: it follows orders" % how)
        TestHelper.assert_eq(_cell(waiting), Vector2i(3, 12), "%s: so does the other" % how)
        _teardown()


func test_switched_off_depot_ends_the_repair() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var tank := _start_repair(depot)
    var power := depot.get_node("PowerComponent") as PowerComponent
    power.set_switched_off(true)
    var credits := _credits()
    _tick(STEP_TICKS * 4)
    TestHelper.assert_true(not _repair(depot).is_repairing, "the depot stops working")
    TestHelper.assert_eq(_missing(tank), DAMAGE - 3 * STEP, "the tank gets no more health")
    TestHelper.assert_eq(_credits(), credits, "and its owner pays no more")
    TestHelper.assert_eq(_click([tank], depot).orders.size(), 0, "nobody can be sent there")
    power.set_switched_off(false)
    _click([tank], depot)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _missing(tank) == 0, 1200), "on again, it is repaired"
    )
    _teardown()


func test_new_order_ends_the_repair() -> void:
    for how: String in ["move", "attack", "stop"]:
        _setup()
        var depot := _spawn(DEPOT, Vector2i.ZERO)
        var tank := _start_repair(depot)
        var credits := _credits()
        if how == "move":
            _click([tank], null, Vector2i(9, 4))
        elif how == "attack":
            _click([tank], _spawn(RIFLE, Vector2i(14, 0), 0, 1))
        else:
            _stop(tank)
        _tick(900)
        TestHelper.assert_eq(
            _on_plate(tank), how == "stop", "%s: where it stands: %s" % [how, _cell(tank)]
        )
        TestHelper.assert_eq(_missing(tank), DAMAGE - 3 * STEP, "%s: health stays" % how)
        TestHelper.assert_eq(_credits(), credits, "%s: no more is taken" % how)
        TestHelper.assert_eq(_host(depot).current_docker, null, "%s: the depot is free" % how)
        TestHelper.assert_true(not _repair(depot).is_repairing, "%s: and rests" % how)
        if how == "move":
            TestHelper.assert_eq(_cell(tank), Vector2i(9, 4), "it arrives and does not turn back")
        _teardown()


func test_units_on_the_plate_make_room_for_the_next_one() -> void:
    # Stopped in the middle of its own repair.
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var stopped := _start_repair(depot)
    _stop(stopped)
    _tick(30)
    TestHelper.assert_eq(_cell(stopped), Vector2i.ZERO, "it stands on the pad")
    var hurt := _spawn(TANK, Vector2i(6, 0), DAMAGE)
    _click([hurt], depot)
    _tick(1500)
    TestHelper.assert_eq(_missing(hurt), 0, "the next one is repaired all the same")
    TestHelper.assert_true(not _on_plate(stopped), "the first one made room")
    TestHelper.assert_eq(_missing(stopped), DAMAGE - 3 * STEP, "and got nothing more")
    _teardown()
    # Whole units parked on all free cells.
    _setup()
    depot = _spawn(DEPOT, Vector2i.ZERO)
    var parked: Array[Node3D] = []
    for x in [-1, 0, 1]:
        for z in [-1, 0, 1]:
            if Vector2i(x, z) != Vector2i(-1, 0):
                parked.append(_spawn(TANK, Vector2i(x, z)))
    var bystander := _spawn(TANK, Vector2i(4, 4))
    hurt = _spawn(TANK, Vector2i(6, 0), DAMAGE)
    _tick(60)
    for unit in parked:
        TestHelper.assert_true(_on_plate(unit), "they may stand there while nobody comes")
    _click([hurt], depot)
    _tick(3000)
    TestHelper.assert_eq(_missing(hurt), 0, "a full plate does not keep it out")
    for unit in parked:
        TestHelper.assert_true(not _on_plate(unit), "off the plate: %s" % _cell(unit))
    TestHelper.assert_eq(_cell(bystander), Vector2i(4, 4), "others are left alone")
    _teardown()


func test_nobody_is_sent_onto_water() -> void:
    # The nearest free cells beside the depot are water, which a tank cannot enter.
    _setup()
    for x in range(-9, 10):
        for z in range(-9, 10):
            if x <= -2 or z <= -2:
                _ts.set_land_type(CENTER + Vector2i(x, z), "water")
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var parked: Array[Node3D] = []
    for offset: Vector2i in [Vector2i(-1, -1), Vector2i(0, -1), Vector2i(-1, 1), Vector2i.ZERO]:
        parked.append(_spawn(TANK, offset))
    var hurt := _spawn(TANK, Vector2i(6, 0), DAMAGE)
    _click([hurt], depot)
    _tick(300)
    for unit in parked:
        TestHelper.assert_true(not _on_plate(unit), "parked ones make room: %s" % _cell(unit))
    _tick(1500)
    TestHelper.assert_eq(_missing(hurt), 0, "the tank is repaired")
    TestHelper.assert_true(not _on_plate(hurt), "and leaves over land: %s" % _cell(hurt))
    _teardown()


func test_unit_that_guards_the_pad_waits_until_all_are_repaired() -> void:
    for id: String in [RIFLE, TANK]:
        _setup()
        var depot := _spawn(DEPOT, Vector2i.ZERO)
        var guard := _spawn(id, Vector2i.ZERO)
        var stance := guard.get_node("GuardComponent") as GuardComponent
        stance.set_guard_area(guard.global_position)
        _tick(60, true)
        TestHelper.assert_eq(_cell(guard), Vector2i.ZERO, "%s: it stands on the pad" % id)
        var hurt: Array[Node3D] = []
        for z in 2:
            hurt.append(_spawn(TANK, Vector2i(6, z), DAMAGE))
            _click([hurt[z]], depot)
            _tick(1)
        var are_whole := func() -> bool: return _missing(hurt[0]) + _missing(hurt[1]) == 0
        TestHelper.assert_true(_tick_until(are_whole, 3600, true), "%s: both repaired" % id)
        TestHelper.assert_true(stance.has_guard_area(), "%s: the order is not lost" % id)
        # The last tank may still be on the pad then, so it can end up beside it.
        var is_back := func() -> bool: return _cell(guard).length() < 3.0
        TestHelper.assert_true(not is_back.call(), "%s: it waits: %s" % [id, _cell(guard)])
        TestHelper.assert_true(_tick_until(is_back, 1200, true), "%s: then it goes back" % id)
        _teardown()


func test_enemy_unit_is_not_moved() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var enemy := _spawn(HARVESTER, Vector2i(1, 1), 0, 1)
    var own := _spawn(HARVESTER, Vector2i(1, -1))
    var allied := _spawn(HARVESTER, Vector2i(-1, 1), 0, 2)
    var hurt := _spawn(TANK, Vector2i(6, 0), DAMAGE)
    _click([hurt], depot)
    _tick(300)
    TestHelper.assert_true(not _on_plate(own), "the own one goes")
    TestHelper.assert_true(not _on_plate(allied), "so does one of an ally")
    TestHelper.assert_eq(_cell(enemy), Vector2i(1, 1), "the enemy stays")
    _teardown()


func test_harvester_work_replaces_the_depot_order() -> void:
    for how: String in ["refinery on the way", "refinery on the pad", "tiberium"]:
        _setup()
        var depot := _spawn(DEPOT, Vector2i.ZERO)
        var refinery := _spawn("GDI_REFINERY", Vector2i(-8, 0))
        var harvester := _spawn(HARVESTER, Vector2i(6, 0), 400)
        _click([harvester], depot)
        if how == "refinery on the way":
            _tick(30)
        else:
            TestHelper.assert_true(
                _tick_until(func() -> bool: return _repair(depot).is_repairing, 900),
                "%s: the repair starts" % how
            )
        var missing := _missing(harvester)
        var harvest := harvester.get_node("HarvestComponent") as HarvestComponent
        # Without cargo it would forget the refinery when the dock's timeout ends.
        harvest.set_cargo("tiberium_riparius", 1.0)
        var field: Node3D = null
        if how == "tiberium":
            field = Node3D.new()
            var resource := ResourceComponent.new()
            resource.name = "ResourceComponent"
            field.add_child(resource)
            Engine.get_main_loop().root.add_child(field)
            field.global_position = CellUtil.cell_to_world(CENTER + Vector2i(5, 5))
            harvest.set_target_node(field)
            _tick(300)
            # The cargo is full: on to the refinery, which lets it go afterwards.
            field.free()
            harvest._deliver_cargo(harvester)
        else:
            TestHelper.assert_eq(_click([harvester], refinery).orders.size(), 1, "%s: order" % how)
        var refinery_host := _host(refinery)
        TestHelper.assert_true(
            _tick_until(
                func() -> bool:
                    return _state(harvester) == UNLOADING and refinery_host.current_docker,
                1500
            ),
            "%s: it gets to the refinery" % how
        )
        refinery_host.leave_dock(refinery_host.current_docker)
        _tick(900)
        TestHelper.assert_eq(_missing(harvester), missing, "%s: no more repair" % how)
        TestHelper.assert_true(not _on_plate(harvester), "%s: it does not go back" % how)
        TestHelper.assert_eq(_host(depot).current_docker, null, "%s: the depot is free" % how)
        _teardown()


func test_move_order_together_with_a_deployed_building_ends_the_repair() -> void:
    # With such a building in the selection each unit gets its own move order.
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var yard := _spawn("GDI_CONSTRUCTION_YARD", Vector2i(-9, 0))
    var tank := _start_repair(depot)
    TestHelper.assert_eq(_click([yard, tank], null, Vector2i(9, 4)).orders.size(), 2, "two orders")
    _tick(900)
    TestHelper.assert_eq(_cell(tank), Vector2i(9, 4), "the tank arrives and does not turn back")
    TestHelper.assert_eq(_missing(tank), DAMAGE - 3 * STEP, "health stays")
    _teardown()


func test_order_in_the_frame_the_depot_goes_is_kept() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var tank := _start_repair(depot)
    _bm.unregister_building_entity(depot)
    _entities.erase(depot)
    depot.free()
    _click([tank], null, Vector2i(9, 4))
    _tick(900)
    TestHelper.assert_eq(_cell(tank), Vector2i(9, 4), "the tank goes where it was sent")
    _teardown()


func test_mobile_repair_vehicle_helps_the_depot() -> void:
    # The depot alone takes 38 steps for 300 health.
    for how: String in ["ordered", "by itself"]:
        _setup()
        var depot := _spawn(DEPOT, Vector2i.ZERO)
        var tank := _spawn(TANK, Vector2i(6, 0), 300)
        _click([tank], depot)
        TestHelper.assert_true(
            _tick_until(func() -> bool: return _repair(depot).is_repairing, 900),
            "%s: the depot starts" % how
        )
        var amounts: Array[int] = []
        _health(tank).healed.connect(func(amount: int) -> void: amounts.append(amount))
        var repairer := _spawn(REPAIRER, Vector2i(2, 0))
        var combat := repairer.get_node("CombatComponent") as CombatComponent
        if how == "ordered":
            TestHelper.assert_eq(
                _click([repairer], tank).cursor, CursorState.Type.REPAIR, "it may help"
            )
        _tick(1500, how == "by itself")
        TestHelper.assert_true(50 in amounts and STEP in amounts, "%s: both work" % how)
        TestHelper.assert_eq(_missing(tank), 0, "%s: the tank is whole" % how)
        # The last heal may be a cut-off step or a cut-off shot of the helper. The first
        # step was made before the signal was connected.
        var least := (amounts.count(STEP) + 1) * STEP_COST
        TestHelper.assert_true(
            CREDITS - _credits() in [least, least + STEP_COST],
            "%s: the depot's steps are paid and nothing else" % how
        )
        TestHelper.assert_true(least < 30 * STEP_COST, "%s: fewer than without help" % how)
        TestHelper.assert_true(not _on_plate(tank), "%s: the tank leaves" % how)
        TestHelper.assert_eq(_host(depot).current_docker, null, "%s: the depot is free" % how)
        TestHelper.assert_true(not combat.is_engaged(), "%s: the helper is done" % how)
        _teardown()


func test_unit_mended_on_the_way_pays_nothing() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(9, 0), DAMAGE)
    _click([tank], depot)
    _tick(30)
    _health(tank).heal(DAMAGE)
    _tick(1500)
    TestHelper.assert_eq(_credits(), CREDITS, "nothing to pay for")
    TestHelper.assert_eq(_host(depot).current_docker, null, "the depot is free")
    TestHelper.assert_true(not _on_plate(tank), "nobody blocks it: %s" % _cell(tank))
    _teardown()


func test_mobile_repair_vehicle_is_repaired_while_it_repairs() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var repairer := _spawn(REPAIRER, Vector2i(6, 0), 80)
    _click([repairer], depot)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _repair(depot).is_repairing, 900), "the repair starts"
    )
    # Its own choice of a patient is no order, so the repair goes on.
    var patient := _spawn(TANK, Vector2i(1, 2), DAMAGE)
    _tick(1200, true)
    TestHelper.assert_eq(_missing(patient), 0, "it mends the tank beside the depot")
    TestHelper.assert_eq(_missing(repairer), 0, "and is mended itself")
    TestHelper.assert_eq(_host(depot).current_docker, null, "the depot is free")
    _teardown()


func test_deploy_order_on_the_pad_ends_the_repair_and_frees_the_depot() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var tank := _spawn(TICK_TANK, Vector2i(6, 0), DAMAGE)
    var deploy := tank.get_node("DeployComponent") as DeployComponent
    # An order to the depot replaces the order to deploy.
    tank.rotation.y = PI * 0.5
    TestHelper.assert_true(deploy.execute_deploy(tank), "it starts to deploy")
    TestHelper.assert_true(deploy.is_transitioning(), "and turns")
    _click([tank], depot)
    TestHelper.assert_true(not deploy.is_transitioning(), "the depot order ends that")
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _repair(depot).is_repairing, 900), "the repair starts"
    )
    _click([tank], tank)
    var missing := _missing(tank)
    TestHelper.assert_true(deploy.is_transitioning(), "it obeys the order to deploy")
    TestHelper.assert_true(
        _tick_until(
            func() -> bool: return deploy._state == DeployComponent.DeployState.TRANSFORMING, 900
        ),
        "it gets ready to unfold"
    )
    TestHelper.assert_true(not _on_plate(tank), "beside the depot: %s" % _cell(tank))
    TestHelper.assert_eq(_missing(tank), missing, "without any more repair")
    TestHelper.assert_eq(_host(depot).current_docker, null, "the depot is free")
    _teardown()


func test_hover_vehicle_is_repaired_and_leaves() -> void:
    _setup()
    var depot := _spawn(DEPOT, Vector2i.ZERO)
    var hover := _spawn(HOVER, Vector2i(8, 0), 50)
    var tank := _spawn(TANK, Vector2i(8, 3), DAMAGE)
    _click([hover], depot)
    _click([tank], depot)
    TestHelper.assert_eq(_state(tank), QUEUED, "setup: the tank comes second")
    _tick(3000)
    TestHelper.assert_eq(_missing(hover), 0, "the hover vehicle is whole")
    TestHelper.assert_true(not _on_plate(hover), "and made room: %s" % _cell(hover))
    TestHelper.assert_eq(_missing(tank), 0, "the next one had its turn")
    TestHelper.assert_eq(_host(depot).current_docker, null, "the depot is free")
    _teardown()


# --- Carryall -----------------------------------------------------------------


## Sends the Carryall for `unit` and flies it to `offset`, where it stands on its own again.
func _airlift(carryall: Node3D, unit: Node3D, offset: Vector2i, how: String) -> void:
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _load(carryall) == unit, 1200), "%s: lifted" % how
    )
    _click([carryall], null, offset)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _load(carryall) == null, 1800), "%s: set down" % how
    )
    TestHelper.assert_eq(_cell(unit), offset, "%s: where it was ordered to" % how)


func test_carryall_takes_a_vehicle_away_from_the_depot() -> void:
    for how: String in ["waiting", "driving in", "under repair"]:
        for id: String in [TANK, HARVESTER]:
            var what := "%s, %s" % [id, how]
            _setup()
            var depot := _spawn(DEPOT, Vector2i.ZERO)
            # From far away the next unit gets the pad before the Carryall is there.
            var start := Vector2i(3, -6) if id == TANK else Vector2i(-22, -2)
            var carryall := _spawn(CARRYALL, start)
            var first: Node3D = null
            if how == "waiting":
                first = _start_repair(depot)
            var unit := _spawn(id, Vector2i(9, 0), DAMAGE)
            _click([unit], depot)
            var next := _spawn(TANK, Vector2i(9, 4), DAMAGE)
            _click([next], depot)
            var client := unit.get_node("DockClientComponent") as DockClientComponent
            var host := _host(depot)
            match how:
                "waiting":
                    TestHelper.assert_eq(_state(unit), QUEUED, "%s: setup" % what)
                "driving in":
                    _tick(30)
                    TestHelper.assert_eq(
                        _state(unit), DockClientComponent.State.MOVING, "%s: setup" % what
                    )
                "under repair":
                    TestHelper.assert_true(
                        _tick_until(func() -> bool: return _repair(depot).is_repairing, 900),
                        "%s: setup" % what
                    )
                    _tick(STEP_TICKS + 5)
            var missing := _missing(unit)
            var cursor := _click([carryall], unit).cursor
            TestHelper.assert_eq(cursor, CursorState.Type.TOTE, "%s: it can be lifted" % what)
            TestHelper.assert_true(
                host.current_docker != client and client not in host.queue,
                "%s: it gave its place up at once" % what
            )
            _airlift(carryall, unit, Vector2i(-7, 5), what)
            _tick(3000)
            TestHelper.assert_eq(_missing(unit), missing, "%s: no more repair" % what)
            TestHelper.assert_eq(_cell(unit), Vector2i(-7, 5), "%s: it does not go back" % what)
            var others := 1
            if first:
                others = 2
                TestHelper.assert_eq(_missing(first), 0, "%s: the first one is whole" % what)
            TestHelper.assert_eq(_missing(next), 0, "%s: the next one is served" % what)
            var stats := unit.get_node("StatsComponent") as StatsComponent
            var step_cost := DockRepairComponent.step_cost(stats.cost, _health(unit).max_health)
            @warning_ignore("integer_division")
            var paid := (DAMAGE - missing + STEP - 1) / STEP * step_cost
            TestHelper.assert_eq(
                _credits(), CREDITS - others * PRICE - paid, "%s: only the steps are paid" % what
            )
            TestHelper.assert_eq(host.current_docker, null, "%s: the depot is free" % what)
            _teardown()


func test_order_to_the_depot_calls_the_carryall_off() -> void:
    for how: String in ["free way", "no way out"]:
        _setup()
        var depot := _spawn(DEPOT, Vector2i.ZERO)
        var carryall := _spawn(CARRYALL, Vector2i(-9, 0))
        var tank := _spawn(TANK, Vector2i(9, 0), DAMAGE)
        if how == "no way out":
            for x in [-1, 0, 1]:
                for z in [-1, 0, 1]:
                    if x != 0 or z != 0:
                        _ts.set_land_type(CENTER + Vector2i(9 + x, z), "water")
        _click([carryall], tank)
        _tick(30)
        TestHelper.assert_true(tank.has_meta(CarryallComponent.CARRIER_META), "%s: setup" % how)
        TestHelper.assert_eq(
            _click([tank], depot).cursor, CursorState.Type.ENTER, "%s: the depot order" % how
        )
        _tick(1)
        TestHelper.assert_true(
            not tank.has_meta(CarryallComponent.CARRIER_META), "%s: the Carryall lets go" % how
        )
        _tick(1800)
        TestHelper.assert_eq(_load(carryall), null, "%s: it lifts nothing" % how)
        TestHelper.assert_eq(_missing(tank) == 0, how == "free way", "%s: repaired" % how)
        _teardown()


# --- Arm and lights -----------------------------------------------------------


## A clip scene whose "Part" stands at x = 0 and moves to the given x in each clip.
func _clip_scene(ends: Dictionary, length: float = 0.5) -> PackedScene:
    var root := Node3D.new()
    var part := Node3D.new()
    part.name = "Part"
    root.add_child(part)
    part.owner = root
    var library := AnimationLibrary.new()
    for clip_name: String in ends:
        var animation := Animation.new()
        animation.length = length
        var track := animation.add_track(Animation.TYPE_VALUE)
        animation.track_set_path(track, "Part:position:x")
        animation.track_insert_key(track, 0.0, ends[clip_name][0])
        animation.track_insert_key(track, length, ends[clip_name][1])
        library.add_animation(clip_name, animation)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _spawn_animated_depot(arm_clips: Array[String], damaged_lights: String = "") -> Node3D:
    var ends := {"extend": [1.0, 2.0], "work": [2.0, 3.0], "retract": [2.0, 1.0]}
    for clip_name: String in ends.keys():
        if clip_name not in arm_clips:
            ends.erase(clip_name)
    BatchLoader._cache[ARM] = _clip_scene(ends)
    BatchLoader._cache[LIGHTS] = _clip_scene({"flash": [0.0, 1.0]})
    var arm := AnimClipData.new()
    arm.role = AnimClipData.Role.SPECIAL
    arm.model_path = ARM
    arm.clip_name = "extend"
    var lights := AnimClipData.new()
    lights.role = AnimClipData.Role.PRODUCTION
    lights.model_path = LIGHTS
    lights.damaged_model_path = damaged_lights
    var art := ArtData.new()
    art.animations = [arm, lights]
    return _spawn(DEPOT, Vector2i.ZERO, 0, 0, {"art_data": art})


func _clip_node(depot: Node3D, role: AnimClipData.Role) -> Node3D:
    return depot.get_node("ArtComponent")._first_role(role)["node"]


## Name of the arm clip that runs, or "" when the arm stands still.
func _arm_clip(depot: Node3D) -> String:
    var arm := _clip_node(depot, AnimClipData.Role.SPECIAL)
    var player := arm.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
    return player.current_animation if player.is_playing() else ""


func _arm_x(depot: Node3D) -> float:
    return (_clip_node(depot, AnimClipData.Role.SPECIAL).get_node("Part") as Node3D).position.x


func test_arm_and_lights_show_the_repair() -> void:
    _setup()
    var depot := _spawn_animated_depot(["extend", "work", "retract"])
    var lights := _clip_node(depot, AnimClipData.Role.PRODUCTION)
    TestHelper.assert_true(_clip_node(depot, AnimClipData.Role.SPECIAL).visible, "the arm is there")
    TestHelper.assert_eq(_arm_x(depot), 1.0, "folded in, as in the first frame")
    TestHelper.assert_true(not lights.visible, "the lights are off")
    var tank := _spawn(TANK, Vector2i(6, 0), DAMAGE)
    _click([tank], depot)
    var seen: Array[String] = [""]
    var lights_wrong := 0
    for i in 1800:
        _tick(1)
        if _arm_clip(depot) != seen[-1]:
            seen.append(_arm_clip(depot))
        lights_wrong += 1 if lights.visible != _repair(depot).is_repairing else 0
    TestHelper.assert_eq(_missing(tank), 0, "the tank is whole")
    TestHelper.assert_eq(
        seen, ["", "extend", "work", "retract", ""] as Array[String], "the clips in their order"
    )
    TestHelper.assert_eq(lights_wrong, 0, "lights exactly while it repairs")
    TestHelper.assert_eq(_arm_x(depot), 1.0, "the arm is folded in again")
    _teardown()


func test_arm_finishes_its_way_out_before_it_goes_back() -> void:
    _setup()
    var depot := _spawn_animated_depot(["extend", "work", "retract"])
    var tank := _spawn(TANK, Vector2i(4, 0), DAMAGE)
    _click([tank], depot)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _arm_clip(depot) == "extend", 900), "the arm moves"
    )
    _click([tank], null, Vector2i(9, 4))
    var seen: Array[String] = ["extend"]
    for i in 300:
        _tick(1)
        if _arm_clip(depot) != seen[-1]:
            seen.append(_arm_clip(depot))
    TestHelper.assert_eq(seen, ["extend", "retract", ""] as Array[String], "out and in again")
    _teardown()


func test_missing_arm_clips_are_skipped() -> void:
    for clips: Array[String] in [["work"] as Array[String], ["extend"] as Array[String]]:
        _setup()
        var depot := _spawn_animated_depot(clips)
        var tank := _spawn(TANK, Vector2i(4, 0), DAMAGE)
        _click([tank], depot)
        TestHelper.assert_true(
            _tick_until(func() -> bool: return _arm_clip(depot) == clips[0], 900),
            "%s plays" % clips[0]
        )
        _tick(1200)
        TestHelper.assert_eq(_missing(tank), 0, "%s only: the tank is whole" % clips[0])
        TestHelper.assert_eq(_arm_clip(depot), "", "%s only: the arm rests" % clips[0])
        _teardown()


## Where the part of the lights that can be seen stands: [intact, damaged], null when hidden.
func _lights_seen(depot: Node3D) -> Array:
    var record: Dictionary = depot.get_node("ArtComponent")._first_role(
        AnimClipData.Role.PRODUCTION
    )
    var seen: Array = []
    for key: String in ["node", "damaged_node"]:
        var node: Node3D = record.get(key)
        var is_seen := node != null and node.is_visible_in_tree()
        seen.append(snappedf(node.get_node("Part").position.x, 0.001) if is_seen else null)
    return seen


## A depot with a damaged model of its lights, and a tank on the pad that is being repaired.
## The clip of the damaged model takes longer: only the share of the way counts.
func _spawn_working_depot(depot_damage: int, damaged_lights: String = LIGHTS_DAMAGED) -> Node3D:
    if damaged_lights == LIGHTS_DAMAGED:
        BatchLoader._cache[LIGHTS_DAMAGED] = _clip_scene({"flash": [0.0, 1.0]}, 1.25)
    var depot := _spawn_animated_depot(["work"], damaged_lights)
    _health(depot).current_health -= depot_damage
    TestHelper.assert_eq(_lights_seen(depot), [null, null], "setup: no lights before the work")
    var tank := _spawn(TANK, Vector2i(4, 0), 300)
    _click([tank], depot)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _repair(depot).is_repairing, 900), "setup: it works"
    )
    return depot


func _move_lights(depot: Node3D, seconds: float) -> void:
    for player: AnimationPlayer in depot.find_children("*", "AnimationPlayer", true, false):
        if player.is_playing():
            player.advance(seconds)


## Damage that leaves the depot with less than half of its health.
func _heavy_damage() -> int:
    return ceili((_ef.get_entity_data(DEPOT) as EntityData).strength * 0.6)


func test_damaged_depot_works_with_its_damaged_lights() -> void:
    _setup()
    var depot := _spawn_working_depot(_heavy_damage())
    var worked := 0
    var wrong := 0
    for i in 1500:
        var seen := _lights_seen(depot).map(func(x: Variant) -> bool: return x != null)
        var works := _repair(depot).is_repairing
        worked += 1 if works else 0
        wrong += 1 if seen != [false, works] else 0
        _tick(1)
    # The clip lasts 30 frames, so it has to start over many times.
    TestHelper.assert_true(worked > 300, "it worked for %d frames" % worked)
    TestHelper.assert_eq(wrong, 0, "the damaged lights, from the start to the end of the work")
    TestHelper.assert_true(not _repair(depot).is_repairing, "the work is done")
    for player: AnimationPlayer in depot.find_children("*", "AnimationPlayer", true, false):
        TestHelper.assert_true(not player.is_playing(), "nothing moves unseen after the work")
    _teardown()


func test_lights_go_on_when_the_depot_is_damaged_or_repaired() -> void:
    _setup()
    var depot := _spawn_working_depot(0)
    # From here on only the lights move. One round takes half a second.
    _move_lights(depot, 0.5 - fmod(_lights_position(depot), 0.5))
    _move_lights(depot, 0.2)
    TestHelper.assert_eq(_lights_seen(depot), [0.4, null], "intact")
    _health(depot).current_health -= _heavy_damage()
    TestHelper.assert_eq(_lights_seen(depot), [null, 0.4], "damaged, at the same place")
    _move_lights(depot, 0.2)
    TestHelper.assert_eq(_lights_seen(depot), [null, 0.8], "it goes on")
    _move_lights(depot, 0.2)
    TestHelper.assert_eq(_lights_seen(depot), [null, 0.2], "and starts its next round")
    _health(depot).current_health = _health(depot).max_health
    TestHelper.assert_eq(_lights_seen(depot), [0.2, null], "repaired, at the same place")
    _move_lights(depot, 0.1)
    TestHelper.assert_eq(_lights_seen(depot), [0.4, null], "it goes on")
    _repair(depot)._end()
    TestHelper.assert_eq(_lights_seen(depot), [null, null], "the work ends")
    _health(depot).current_health -= _heavy_damage()
    TestHelper.assert_eq(_lights_seen(depot), [null, null], "damage at rest shows nothing")
    _teardown()


func _lights_position(depot: Node3D) -> float:
    var lights := _clip_node(depot, AnimClipData.Role.PRODUCTION)
    var player := lights.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
    return player.current_animation_position


func test_lights_without_a_damaged_model_stay() -> void:
    for path: String in ["", "res://__depot_no_such_lights__.tscn"]:
        _setup()
        var depot := _spawn_working_depot(0, path)
        _move_lights(depot, 0.5 - fmod(_lights_position(depot), 0.5))
        _move_lights(depot, 0.2)
        _health(depot).current_health -= _heavy_damage()
        TestHelper.assert_eq(_lights_seen(depot), [0.4, null], "damaged, model '%s'" % path)
        _move_lights(depot, 0.2)
        TestHelper.assert_eq(_lights_seen(depot), [0.8, null], "goes on, model '%s'" % path)
        _teardown()
