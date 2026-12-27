extends Node

# Finished units leave their factory one after another (#667). As in the original, the
# next one waits until the last one is out, or will never come out, and then leaves by
# itself. The way to the rally point does not count. Factories and units come from the
# shipped data, models are not needed.

const MAP: Vector2i = Vector2i(64, 64)
const DT: float = 1.0 / 30.0
const OWN: int = 0
const OTHER: int = 1
const WAR_FACTORY: String = "GDI_WAR_FACTORY"
const BARRACKS: String = "GDI_BARRACKS"
const TANK: String = "GDI_WOLVERINE"
const APC: String = "GDI_AMPHIBIOUS_APC"
const TITAN: String = "GDI_TITAN"
const SOLDIER: String = "GDI_LIGHT_INFANTRY"
const HOME: Vector2i = Vector2i(50, 60)
const SECOND_HOME: Vector2i = Vector2i(50, 70)
const FAR: Vector2i = Vector2i(80, 60)
## Longer than opening the door and driving out, shorter than the drive to `FAR`.
const EXIT_SECONDS: float = 6.0

var _entities: Array[Node3D] = []
var _factories: Array[Node3D] = []
## Units in the order in which they came, and the factory of each.
var _units: Array[Node3D] = []
var _origins: Array[Node3D] = []
var _saved: Dictionary = {}


func _root() -> Node:
    return (Engine.get_main_loop() as SceneTree).root


func _setup() -> void:
    _clear_map()
    _saved = {"build_time": Cheats.no_build_time, "teams": [], "credits": []}
    Cheats.no_build_time = true
    for id in 2:
        var player := PlayerManager.get_player_data(id)
        _saved["teams"].append(player.team_id)
        _saved["credits"].append([player.free_credits, player.stored_by_category.duplicate()])
        player.team_id = id
        player.free_credits = 100000
        player.stored_by_category.clear()
        ProductionManager._ready_to_spawn.erase(id)


func _teardown() -> void:
    for key: String in ProductionManager._queues.keys():
        ProductionManager._queues.erase(key)
        ProductionManager._active_index.erase(key)
        ProductionManager._deduction_accums.erase(key)
    for id in 2:
        ProductionManager._ready_to_spawn.erase(id)
    for node: Variant in _entities + _units:
        if is_instance_valid(node):
            BuildingManager.unregister_building_entity(node)
            node.free()
    _entities.clear()
    _factories.clear()
    _units.clear()
    _origins.clear()
    Cheats.no_build_time = _saved["build_time"]
    for id in 2:
        var player := PlayerManager.get_player_data(id)
        player.team_id = _saved["teams"][id]
        player.free_credits = _saved["credits"][id][0]
        player.stored_by_category = _saved["credits"][id][1]
    _clear_map()


func _clear_map() -> void:
    TerrainSystem.init_grid(MAP.x, MAP.y)
    TerrainSystem.clear()
    CellReservation.instance.clear()
    SpatialHash.instance.clear_reservations()
    SpatialHash.instance.rebuild()


func _spawn(id: String, cell: Vector2i, player_id: int = OWN) -> Node3D:
    var at := CellUtil.cell_to_world(cell)
    var data := EntityFactory.get_entity_data(id)
    if data.entity_type == EntityData.EntityType.BUILDING:
        at = CellUtil.cell_origin_to_world(cell, data.foundation)
    var entity := EntityFactory.spawn(
        id, {"world_pos": at, "player_id": player_id, "parent": _root()}
    )
    _entities.append(entity)
    SpatialHash.instance.rebuild()
    return entity


func _add_factory(
    id: String, cell: Vector2i, rally := Vector2i(-1, -1), player_id: int = OWN
) -> Node3D:
    var factory := _spawn(id, cell, player_id)
    _factories.append(factory)
    (factory.get_node("RallyPointComponent") as RallyPointComponent).rally_point = rally
    _exit_of(factory).unit_spawned.connect(
        func(unit: Node3D) -> void:
            _units.append(unit)
            _origins.append(factory)
    )
    return factory


func _exit_of(factory: Node3D) -> ExitComponent:
    return factory.get_node("ExitComponent") as ExitComponent


func _factory_of(factory: Node3D) -> FactoryComponent:
    return factory.get_node("FactoryComponent") as FactoryComponent


func _mover(unit: Node3D) -> MovementController:
    return unit.get_node("MovementController") as MovementController


func _cell(unit: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(unit.global_position)


## Orders units that need no time to build.
func _order(id: String, count: int = 1, player_id: int = OWN) -> void:
    var data := EntityFactory.get_entity_data(id)
    var key: String = ProductionManager.get_queue_key(player_id, data.buildable_queue)
    if not ProductionManager._queues.has(key):
        ProductionManager._queues[key] = []
        ProductionManager._active_index[key] = 0
    ProductionManager._queues[key].append(ProductionQueue.new(data, count))


func _tick() -> void:
    ProductionManager._process(DT)
    for factory: Variant in _factories:
        if is_instance_valid(factory) and factory.is_inside_tree():
            _exit_of(factory)._process(DT)
    SpatialHash.instance._physics_process(DT)
    for unit: Variant in _units:
        if is_instance_valid(unit) and unit.is_inside_tree():
            _mover(unit).tick(DT)


func _run(seconds: float) -> void:
    for i in ceili(seconds / DT):
        _tick()


func _run_until(is_done: Callable, what: String, seconds: float = 60.0) -> void:
    for i in ceili(seconds / DT):
        if is_done.call():
            return
        _tick()
    TestHelper.fail("does not happen: %s" % what)


## Returns false when the units do not come.
func _run_until_count(count: int, seconds: float = EXIT_SECONDS) -> bool:
    _run_until(func() -> bool: return _units.size() >= count, "unit %d comes" % count, seconds)
    TestHelper.assert_eq(_units.size(), count, "number of units")
    return _units.size() == count


func _waiting(player_id: int = OWN) -> Array:
    return ProductionManager.get_ready_spawns(player_id).map(
        func(entry: Dictionary) -> String: return entry["entity_data"].id
    )


func _id(unit: Node3D) -> String:
    return (unit.get_node("StatsComponent") as StatsComponent).id


# --- One after another -------------------------------------------------------


func test_all_units_come_out_without_a_click_while_the_first_still_drives() -> void:
    _setup()
    _add_factory(WAR_FACTORY, HOME, FAR)
    _order(TANK, 5)
    _run_until_count(1)
    _run(DT * 6)
    TestHelper.assert_eq(_waiting().size(), 4, "four units wait")
    for count in range(2, 6):
        if not _run_until_count(count):
            break
        var last := _units[count - 2]
        var gap := last.global_position.distance_to(_units[count - 1].global_position)
        TestHelper.assert_true(
            gap > 2.0 * CellUtil.CELL_SIZE, "unit %d finds the hall empty: %s" % [count, gap]
        )
        if count == 2:
            TestHelper.assert_true(_cell(last).x < FAR.x - 10, "the first one is still on its way")
    TestHelper.assert_eq(_waiting(), [], "nobody waits any more")
    _run(40.0)
    for unit in _units:
        var apart := _cell(unit) - FAR
        TestHelper.assert_true(
            maxi(absi(apart.x), absi(apart.y)) <= 2, "at the rally point: %s" % _cell(unit)
        )
    _teardown()


func test_units_leave_in_the_order_they_were_finished() -> void:
    _setup()
    _add_factory(WAR_FACTORY, HOME, FAR)
    var ids: Array[String] = [TANK, APC, TITAN, TANK]
    for id in ids:
        _order(id)
    _run_until_count(1)
    _run(DT * 5)
    TestHelper.assert_eq(_waiting(), [APC, TITAN, TANK], "the others wait")
    # A click on a waiting unit does not send it to the end of the line.
    ProductionManager.handle_cameo_click(
        OWN, EntityFactory.get_entity_data(APC), MOUSE_BUTTON_LEFT, false
    )
    TestHelper.assert_eq(_waiting(), [APC, TITAN, TANK], "a click changes nothing")
    _run_until_count(4, 4 * EXIT_SECONDS)
    TestHelper.assert_eq(_units.map(_id), ids, "order")
    _teardown()


func test_infantry_leaves_the_barracks_one_after_another() -> void:
    _setup()
    _add_factory(BARRACKS, HOME)
    _order(SOLDIER, 3)
    for count in range(1, 4):
        if not _run_until_count(count):
            break
        for i in count - 1:
            var gap := _units[i].global_position.distance_to(_units[count - 1].global_position)
            TestHelper.assert_true(gap > 0.5, "soldiers %d and %d apart: %s" % [i, count, gap])
    _run(EXIT_SECONDS)
    for unit in _units:
        var key := CellUtil.cell_key(_cell(unit))
        TestHelper.assert_true(
            not SpatialHash.instance.get_building_cells().has(key), "stands outside"
        )
    _teardown()


func test_exit_ends_when_the_unit_is_out_and_the_door_closes_once() -> void:
    _setup()
    var factory := _add_factory(WAR_FACTORY, HOME, FAR)
    var ends: Array[Vector2i] = []
    _exit_of(factory).exit_completed.connect(func() -> void: ends.append(_cell(_units[0])))
    _order(TANK)
    _run_until_count(1)
    TestHelper.assert_true(_factory_of(factory).is_busy, "busy behind the closed door")
    _run_until(func() -> bool: return not ends.is_empty(), "the exit ends", EXIT_SECONDS)
    if ends.is_empty():
        _teardown()
        return
    TestHelper.assert_eq(ends[0].x, HOME.x + 4, "in the first column beside the bib")
    TestHelper.assert_true(not _factory_of(factory).is_busy, "free again")
    _run(40.0)
    TestHelper.assert_eq(_cell(_units[0]), FAR, "fixture: at the rally point")
    TestHelper.assert_eq(ends.size(), 1, "the exit ends once")
    _teardown()


func test_way_to_a_rally_point_behind_the_factory_leads_around_it() -> void:
    _setup()
    _add_factory(WAR_FACTORY, HOME, HOME + Vector2i(-4, 1))
    _order(TANK)
    _run_until_count(1)
    var unit := _units[0]
    _run_until(func() -> bool: return _cell(unit).x > HOME.x + 3, "it is out", EXIT_SECONDS)
    var went_through := false
    for i in ceili(30.0 / DT):
        _tick()
        var key := CellUtil.cell_key(_cell(unit))
        went_through = went_through or SpatialHash.instance.get_building_cells().has(key)
    TestHelper.assert_eq(_cell(unit), HOME + Vector2i(-4, 1), "it gets there")
    TestHelper.assert_true(not went_through, "and not through the factory")
    _teardown()


# --- Units that never arrive -------------------------------------------------


## Runs the first of two units into `phase` and returns it.
func _run_into(phase: String) -> Node3D:
    _add_factory(WAR_FACTORY, HOME, FAR)
    _order(TANK, 2)
    _run_until_count(1)
    var unit := _units[0]
    if phase == "delay":
        _run(0.5)
        TestHelper.assert_eq(_cell(unit), HOME + Vector2i(1, 1), "fixture: in the hall")
    elif phase == "exit":
        var start := unit.global_position.x
        _run_until(func() -> bool: return unit.global_position.x > start + 1.0, "it drives")
        TestHelper.assert_true(_cell(unit).x < HOME.x + 4, "fixture: still inside")
    else:
        _run_until(func() -> bool: return _cell(unit).x > HOME.x + 5, "it is on the way")
        TestHelper.assert_true(_cell(unit).x < FAR.x, "fixture: not there yet")
        TestHelper.assert_eq(_units.size(), 2, "the next one does not wait for it")
    return unit


func test_next_unit_comes_when_one_is_lost() -> void:
    var losses := {
        "destroyed":
        # Finished units leave their factory one after another (#667). As in the original, the
        # next one waits until the last one is out, or will never come out, and then leaves by
        # itself. The way to the rally point does not count. Factories and units come from the
        # shipped data, models are not needed.
        ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
        ## Units in the order in which they came, and the factory of each.
        ## Orders units that need no time to build.
        # --- One after another -------------------------------------------------------
        # A click on a waiting unit does not send it to the end of the line.
        # --- Units that never arrive -------------------------------------------------
        ## Runs the first of two units into `phase` and returns it.
        # Finished units leave their factory one after another (#667). As in the original, the
        # next one waits until the last one is out, or will never come out, and then leaves by
        # itself. The way to the rally point does not count. Factories and units come from the
        # shipped data, models are not needed.
        ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
        ## Units in the order in which they came, and the factory of each.
        ## Orders units that need no time to build.
        # --- One after another -------------------------------------------------------
        # A click on a waiting unit does not send it to the end of the line.
        # --- Units that never arrive -------------------------------------------------
        ## Runs the first of two units into `phase` and returns it.
        # Finished units leave their factory one after another (#667). As in the original, the
        # next one waits until the last one is out, or will never come out, and then leaves by
        # itself. The way to the rally point does not count. Factories and units come from the
        # shipped data, models are not needed.
        ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
        ## Units in the order in which they came, and the factory of each.
        ## Orders units that need no time to build.
        # --- One after another -------------------------------------------------------
        # A click on a waiting unit does not send it to the end of the line.
        # --- Units that never arrive -------------------------------------------------
        ## Runs the first of two units into `phase` and returns it.
        # Finished units leave their factory one after another (#667). As in the original, the
        # next one waits until the last one is out, or will never come out, and then leaves by
        # itself. The way to the rally point does not count. Factories and units come from the
        # shipped data, models are not needed.
        ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
        ## Units in the order in which they came, and the factory of each.
        ## Orders units that need no time to build.
        ## Returns false when the units do not come.
        # --- One after another -------------------------------------------------------
        # A click on a waiting unit does not send it to the end of the line.
        # --- Units that never arrive -------------------------------------------------
        ## Runs the first of two units into `phase` and returns it.
        # Finished units leave their factory one after another (#667). As in the original, the
        # next one waits until the last one is out, or will never come out, and then leaves by
        # itself. The way to the rally point does not count. Factories and units come from the
        # shipped data, models are not needed.
        ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
        ## Units in the order in which they came, and the factory of each.
        ## Orders units that need no time to build.
        # --- One after another -------------------------------------------------------
        # A click on a waiting unit does not send it to the end of the line.
        # --- Units that never arrive -------------------------------------------------
        ## Runs the first of two units into `phase` and returns it.
        # Finished units leave their factory one after another (#667). As in the original, the
        # next one waits until the last one is out, or will never come out, and then leaves by
        # itself. The way to the rally point does not count. Factories and units come from the
        # shipped data, models are not needed.
        ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
        ## Units in the order in which they came, and the factory of each.
        ## Orders units that need no time to build.
        # --- One after another -------------------------------------------------------
        # A click on a waiting unit does not send it to the end of the line.
        # --- Units that never arrive -------------------------------------------------
        ## Runs the first of two units into `phase` and returns it.
        # Finished units leave their factory one after another (#667). As in the original, the
        # next one waits until the last one is out, or will never come out, and then leaves by
        # itself. The way to the rally point does not count. Factories and units come from the
        # shipped data, models are not needed.
        ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
        ## Units in the order in which they came, and the factory of each.
        ## Orders units that need no time to build.
        # --- One after another -------------------------------------------------------
        # A click on a waiting unit does not send it to the end of the line.
        # --- Units that never arrive -------------------------------------------------
        ## Runs the first of two units into `phase` and returns it.
        func(unit: Node3D) -> void:
# Finished units leave their factory one after another (#667). As in the original, the
# next one waits until the last one is out, or will never come out, and then leaves by
# itself. The way to the rally point does not count. Factories and units come from the
# shipped data, models are not needed.

## Longer than opening the door and driving out, shorter than the drive to `FAR`.

## Units in the order in which they came, and the factory of each.

## Orders units that need no time to build.

## Returns false when the units do not come.

# --- One after another -------------------------------------------------------

            # A click on a waiting unit does not send it to the end of the line.

# --- Units that never arrive -------------------------------------------------

## Runs the first of two units into `phase` and returns it.

            # Finished units leave their factory one after another (#667). As in the original, the
            # next one waits until the last one is out, or will never come out, and then leaves by
            # itself. The way to the rally point does not count. Factories and units come from the
            # shipped data, models are not needed.
            ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
            ## Units in the order in which they came, and the factory of each.
            ## Orders units that need no time to build.
            # --- One after another -------------------------------------------------------
            # A click on a waiting unit does not send it to the end of the line.
            # --- Units that never arrive -------------------------------------------------
            ## Runs the first of two units into `phase` and returns it.
            # Finished units leave their factory one after another (#667). As in the original, the
            # next one waits until the last one is out, or will never come out, and then leaves by
            # itself. The way to the rally point does not count. Factories and units come from the
            # shipped data, models are not needed.
            ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
            ## Units in the order in which they came, and the factory of each.
            ## Orders units that need no time to build.
            # --- One after another -------------------------------------------------------
            # A click on a waiting unit does not send it to the end of the line.
            # --- Units that never arrive -------------------------------------------------
            ## Runs the first of two units into `phase` and returns it.
            # Finished units leave their factory one after another (#667). As in the original, the
            # next one waits until the last one is out, or will never come out, and then leaves by
            # itself. The way to the rally point does not count. Factories and units come from the
            # shipped data, models are not needed.
            ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
            ## Units in the order in which they came, and the factory of each.
            ## Orders units that need no time to build.
            # --- One after another -------------------------------------------------------
            # A click on a waiting unit does not send it to the end of the line.
            # --- Units that never arrive -------------------------------------------------
            ## Runs the first of two units into `phase` and returns it.

# Finished units leave their factory one after another (#667). As in the original, the
# next one waits until the last one is out, or will never come out, and then leaves by
# itself. The way to the rally point does not count. Factories and units come from the
# shipped data, models are not needed.

## Longer than opening the door and driving out, shorter than the drive to `FAR`.

## Units in the order in which they came, and the factory of each.

## Orders units that need no time to build.

## Returns false when the units do not come.

# --- One after another -------------------------------------------------------

            # A click on a waiting unit does not send it to the end of the line.

# --- Units that never arrive -------------------------------------------------

## Runs the first of two units into `phase` and returns it.

            # Finished units leave their factory one after another (#667). As in the original, the
            # next one waits until the last one is out, or will never come out, and then leaves by
            # itself. The way to the rally point does not count. Factories and units come from the
            # shipped data, models are not needed.
            ## Longer than opening the door and driving out, shorter than the drive to `FAR`.
            ## Units in the order in which they came, and the factory of each.
            ## Orders units that need no time to build.
            # --- One after another -------------------------------------------------------
            # A click on a waiting unit does not send it to the end of the line.
            # --- Units that never arrive -------------------------------------------------
            ## Runs the first of two units into `phase` and returns it.

# Finished units leave their factory one after another (#667). As in the original, the
# next one waits until the last one is out, or will never come out, and then leaves by
# itself. The way to the rally point does not count. Factories and units come from the
# shipped data, models are not needed.

## Longer than opening the door and driving out, shorter than the drive to `FAR`.

## Units in the order in which they came, and the factory of each.

## Orders units that need no time to build.

# --- One after another -------------------------------------------------------

            # A click on a waiting unit does not send it to the end of the line.

# --- Units that never arrive -------------------------------------------------

## Runs the first of two units into `phase` and returns it.

# Finished units leave their factory one after another (#667). As in the original, the
# next one waits until the last one is out, or will never come out, and then leaves by
# itself. The way to the rally point does not count. Factories and units come from the
# shipped data, models are not needed.

## Longer than opening the door and driving out, shorter than the drive to `FAR`.

## Units in the order in which they came, and the factory of each.

## Orders units that need no time to build.

# --- One after another -------------------------------------------------------

            # A click on a waiting unit does not send it to the end of the line.

# --- Units that never arrive -------------------------------------------------

## Runs the first of two units into `phase` and returns it.

            (unit.get_node("HealthComponent") as HealthComponent).kill(null),
        "freed": func(unit: Node3D) -> void: unit.free(),
        "loaded": func(unit: Node3D) -> void: unit.get_parent().remove_child(unit),
        "carried": func(unit: Node3D) -> void: unit.set_meta(CarryallComponent.CARRIED_META, true),
    }
    for phase: String in ["delay", "exit", "rally"]:
        for loss: String in losses:
            _setup()
            var unit := _run_into(phase)
            var before := _units.size()
            if before == 2:
                _order(TANK)
            losses[loss].call(unit)
            _run(DT * 3)
            if before == 1:
                TestHelper.assert_eq(_units.size(), 2, "%s in %s: next at once" % [loss, phase])
            else:
                _run_until_count(3)
            _run(EXIT_SECONDS)
            var last: Variant = _units.back()
            TestHelper.assert_true(
                is_instance_valid(last) and last.is_inside_tree() and _cell(last).x > HOME.x + 3,
                "%s in %s: it gets out" % [loss, phase]
            )
            TestHelper.assert_true(
                not _factory_of(_factories[0]).is_busy, "and the factory is free"
            )
            _teardown()


func test_unit_with_another_order_goes_there_and_not_to_the_rally_point() -> void:
    _setup()
    var unit := _run_into("exit")
    _run_until(func() -> bool: return _cell(unit).x > HOME.x + 2, "it is on the bib")
    var goal := HOME + Vector2i(6, 12)
    _mover(unit).player_move(CellUtil.cell_to_world(goal), null, TerrainSystem)
    if _run_until_count(2):
        _run(30.0)
    TestHelper.assert_eq(_cell(unit), goal, "where the player has sent it")
    TestHelper.assert_eq(_cell(_units.back()), FAR, "the next one goes to the rally point")
    _teardown()


func test_unit_that_stops_inside_is_sent_out_again() -> void:
    _setup()
    var unit := _run_into("exit")
    _mover(unit)._finish_stop()
    TestHelper.assert_true(_mover(unit).is_idle(), "fixture: it stands")
    _run(DT * 3)
    TestHelper.assert_eq(_units.size(), 1, "the next one does not come on top of it")
    _run_until_count(2)
    TestHelper.assert_true(_cell(unit).x > HOME.x + 3, "it is out")
    _teardown()


func test_unit_that_stops_on_the_bib_is_out_and_stays_there() -> void:
    _setup()
    var unit := _run_into("exit")
    _run_until(func() -> bool: return _cell(unit).x == HOME.x + 3, "it is on the bib")
    _mover(unit)._finish_stop()
    _run(DT * 3)
    TestHelper.assert_eq(_units.size(), 2, "the next one comes")
    TestHelper.assert_eq(_cell(unit).x, HOME.x + 3, "the first one obeys")
    _teardown()


# --- Several factories -------------------------------------------------------


func test_other_factory_helps_out_while_the_primary_one_is_busy() -> void:
    _setup()
    var other := _add_factory(WAR_FACTORY, SECOND_HOME)
    var primary := _add_factory(WAR_FACTORY, HOME)
    _factory_of(primary).set_primary()
    _order(TANK, 3)
    _run(DT * 4)
    TestHelper.assert_eq(_origins, [primary, other] as Array[Node3D], "both at work")
    TestHelper.assert_eq(_waiting(), [TANK], "the third one waits")
    TestHelper.assert_true(_factory_of(primary).is_primary, "the primary one stays primary")
    _run_until_count(3)
    _run(EXIT_SECONDS)
    _order(TANK)
    _run_until_count(4)
    TestHelper.assert_eq(_origins.back(), primary, "free again, the primary one comes first")
    _teardown()


func test_waiting_units_leave_through_a_factory_that_comes_later() -> void:
    for source: String in ["built", "switched on"]:
        _setup()
        # Of the two only the barracks needs power, so only it can be switched off.
        var is_switched := source == "switched on"
        var id := BARRACKS if is_switched else WAR_FACTORY
        var first := _add_factory(id, HOME)
        var second: Node3D = null
        if is_switched:
            second = _add_factory(id, SECOND_HOME)
            _switch(second, true)
        _order(SOLDIER if is_switched else TANK, 2)
        _run(DT * 2)
        TestHelper.assert_eq(_origins, [first] as Array[Node3D], "%s: one waits" % source)
        if second:
            _switch(second, false)
        else:
            second = _add_factory(id, SECOND_HOME)
        _run(DT * 2)
        TestHelper.assert_eq(_origins, [first, second] as Array[Node3D], "%s: it leaves" % source)
        _teardown()


func _switch(factory: Node3D, off: bool) -> void:
    (factory.get_node("PowerComponent") as PowerComponent).set_switched_off(off)


func test_waiting_units_stay_when_their_factory_goes() -> void:
    for loss: String in ["destroyed", "switched off", "sold"]:
        _setup()
        var is_switched := loss == "switched off"
        var id := BARRACKS if is_switched else WAR_FACTORY
        var first := _add_factory(id, HOME)
        var second := _add_factory(id, SECOND_HOME)
        _factory_of(first).set_primary()
        _order(SOLDIER if is_switched else TANK, 4)
        _run(DT * 4)
        TestHelper.assert_eq(_waiting().size(), 2, "%s: two wait" % loss)
        var credits := EconomyManager.get_balance(OWN)
        if is_switched:
            _switch(first, true)
        elif loss == "sold":
            var transition := StructureTransitionComponent.new()
            transition.name = StructureTransitionComponent.COMPONENT_NAME
            transition.phase = StructureTransitionComponent.Phase.CLOSING
            first.add_child(transition)
        else:
            first.free()
        _run(DT * 3)
        TestHelper.assert_eq(_waiting().size(), 2, "%s: they stay" % loss)
        TestHelper.assert_eq(EconomyManager.get_balance(OWN), credits, "%s: no refund" % loss)
        _run_until_count(4, 3 * EXIT_SECONDS)
        TestHelper.assert_eq(
            _origins.slice(2), [second, second] as Array[Node3D], "%s: the other one" % loss
        )
        _teardown()


func test_players_do_not_wait_for_each_other() -> void:
    _setup()
    var own := _add_factory(WAR_FACTORY, HOME)
    var foreign := _add_factory(WAR_FACTORY, SECOND_HOME, Vector2i(-1, -1), OTHER)
    _order(TANK, 2)
    _order(TITAN, 2, OTHER)
    _run(DT * 3)
    TestHelper.assert_eq(_origins, [own, foreign] as Array[Node3D], "one each")
    TestHelper.assert_eq(_waiting(), [TANK], "own")
    TestHelper.assert_eq(_waiting(OTHER), [TITAN], "of the other player")
    _units[1].free()
    _run(DT * 3)
    TestHelper.assert_eq(_origins, [own, foreign, foreign] as Array[Node3D], "its factory is free")
    TestHelper.assert_eq(_waiting(), [TANK], "mine is not")
    _teardown()


func test_infantry_does_not_wait_for_the_war_factory() -> void:
    _setup()
    _add_factory(WAR_FACTORY, HOME)
    var barracks := _add_factory(BARRACKS, SECOND_HOME)
    _order(TANK, 2)
    _run(DT * 3)
    _order(SOLDIER)
    _run(DT * 2)
    TestHelper.assert_eq(_waiting(), [TANK], "fixture: a tank waits")
    TestHelper.assert_eq(_origins.back(), barracks, "the soldier is out")
    _teardown()


# --- The cameo ---------------------------------------------------------------


func test_cancelled_unit_is_refunded_and_does_not_come() -> void:
    _setup()
    _add_factory(WAR_FACTORY, HOME)
    for id: String in [TANK, APC, TITAN]:
        _order(id)
    _run(0.5)
    TestHelper.assert_true(ProductionManager.is_ready_to_spawn(OWN, APC), "shown as ready")
    var data := EntityFactory.get_entity_data(APC)
    var credits := EconomyManager.get_balance(OWN)
    ProductionManager.handle_cameo_click(OWN, data, MOUSE_BUTTON_RIGHT, false)
    TestHelper.assert_eq(EconomyManager.get_balance(OWN), credits + data.cost, "full price back")
    var changes: Array[int] = [0]
    var count := func(_key: String) -> void: changes[0] += 1
    ProductionManager.production_cancelled.connect(count)
    _run_until_count(2)
    ProductionManager.production_cancelled.disconnect(count)
    TestHelper.assert_eq(changes[0], 1, "the sidebar hears that it is no longer ready")
    _run(2.0 * EXIT_SECONDS)
    TestHelper.assert_eq(_units.map(_id), [TANK, TITAN], "the cancelled one does not come")
    _teardown()
