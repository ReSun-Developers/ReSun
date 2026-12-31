extends Node

# The Carryall (#582) driven as in a match: factory-spawned units, orders resolved
# from clicks through OrderSystem, and every component ticked together. Components
# that are switched off are not ticked, as in the engine.

const MOUSE_HANDLER_SCENE: PackedScene = preload("res://scenes/hud/MouseHandler.tscn")
const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const HERE: Vector2i = Vector2i(0, 0)
const PICK_UP: Vector2i = Vector2i(4, 0)
const DROP: Vector2i = Vector2i(-4, 3)
const CARRYALL: String = "GDI_CARRYALL"
const BUGGY: String = "NOD_ATTACK_BUGGY"
const APC: String = "GDI_AMPHIBIOUS_APC"
const RIFLE: String = "GDI_LIGHT_INFANTRY"
const TITAN: String = "GDI_TITAN"
const HARVESTER: String = "GDI_HARVESTER"
const MCV: String = "GDI_MCV"
const SHED: String = "GDI_POWER_PLANT"
const TICKED: Array[String] = [
    "MovementController",
    "CombatComponent",
    "GuardComponent",
    "CarryallComponent",
    "VisionComponent"
]

var _ts: Node = null
var _sh: Node = null
var _sm: Node = null
var _pm: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _saved_teams: Array[int] = []
var _saved_grid_cells: Vector2i = Vector2i.ZERO
var _saved_insets: Vector4i = Vector4i.ZERO


func _setup() -> void:
    # Orders are clamped to the visible bounds, and another file may have left its own.
    _saved_grid_cells = BoundsSystem.grid_cells
    _saved_insets = Vector4i(
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset
    )
    _ts.init_grid(60, 60)
    _set_bounds(Vector2i(60, 60), BoundsSystem.DEFAULT_VISIBLE_INSETS)
    _ts.clear()
    CellReservation.instance.clear()
    _saved_teams.clear()
    for player in 3:
        _saved_teams.append(_pm.get_player_data(player).team_id)
    # Player 1 is the enemy, player 2 an ally of player 0.
    _pm.get_player_data(0).team_id = 0
    _pm.get_player_data(1).team_id = 1
    _pm.get_player_data(2).team_id = 0
    ShroudSystem.explore_area(0, CENTER, 25)
    _sh.rebuild()


func _teardown() -> void:
    _sm.deselect_all()
    _sm._pending_moves.clear()
    _sm._pending_index = 0
    for entity in _entities:
        if is_instance_valid(entity):
            if entity.is_inside_tree():
                entity.get_parent().remove_child(entity)
            entity.free()
    _entities.clear()
    for player in 3:
        _pm.get_player_data(player).team_id = _saved_teams[player]
    ShroudSystem.cover_shroud(0)
    CellReservation.instance.clear()
    _ts.init_grid(50, 50)
    _set_bounds(_saved_grid_cells, _saved_insets)
    _ts.clear()
    _sh.rebuild()


func _set_bounds(grid: Vector2i, insets: Vector4i) -> void:
    BoundsSystem.grid_cells = grid
    BoundsSystem.left_inset = insets.x
    BoundsSystem.right_inset = insets.y
    BoundsSystem.top_inset = insets.z
    BoundsSystem.bottom_inset = insets.w


func _spawn(id: String, offset: Vector2i, player_id: int = 0) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": player_id,
        "parent": Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _sh.rebuild()
    return entity


func _tick(frames: int) -> void:
    for i in frames:
        _sh._physics_process(DT)
        _sm._process(DT)
        for entity in _entities:
            for part in TICKED:
                if not is_instance_valid(entity) or not entity.is_inside_tree():
                    break
                var component := entity.get_node_or_null(part)
                if component and component.can_process():
                    component._physics_process(DT)


## Ticks until `done` holds. Returns whether it did within 40 seconds.
func _tick_until(done: Callable) -> bool:
    for i in 2400:
        _tick(1)
        if done.call():
            return true
    return false


## Issues what a click with `units` selected would. Returns the cursor.
func _click(
    units: Array[Node3D], offset: Vector2i, target: Node3D = null, level: int = 0
) -> CursorState.Type:
    _sm.deselect_all()
    for unit in units:
        _sm.add_entity(unit.get_node("SelectComponent") as SelectComponent)
    var pos := target.global_position if target else CellUtil.cell_to_world(CENTER + offset)
    var modifiers := OrderSystem.build_modifiers_for(false, false, false, false)
    if target == null:
        modifiers[OrderResult.MOD_TARGET_LEVEL] = level
    var resolution := OrderSystem.resolve(target, CellUtil.world_to_cell(pos), pos, modifiers)
    OrderSystem.issue(resolution.orders)
    return resolution.cursor


func _cell(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position) - CENTER


func _mover(unit: Node3D) -> MovementController:
    return unit.get_node("MovementController") as MovementController


func _health(unit: Node3D) -> HealthComponent:
    return unit.get_node("HealthComponent") as HealthComponent


func _hook(carryall: Node3D) -> CarryallComponent:
    return carryall.get_node("CarryallComponent") as CarryallComponent


func _is_selected(unit: Node3D) -> bool:
    return _sm.selected_entities.has(unit.get_node("SelectComponent"))


func _is_blocked(offset: Vector2i, level: int = 0) -> bool:
    return _sh.get_blocked_cells(level).has(CellUtil.cell_level_key(CENTER + offset, level))


## Height of the unit above the ground below it.
func _altitude(unit: Node3D) -> float:
    return unit.global_position.y - _ts.get_height_at_world_smooth(unit.global_position)


## Everything on the map has stopped, and the aircraft are down.
func _at_rest(units: Array[Node3D]) -> bool:
    for unit in units:
        if _mover(unit).is_moving():
            return false
        if _mover(unit).is_flying_mover() and not _mover(unit).is_settled():
            return false
    return true


func _lift(carryall: Node3D, vehicle: Node3D) -> void:
    _click([carryall], HERE, vehicle)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _hook(carryall).get_load() == vehicle),
        "setup: the vehicle is on the hook"
    )


## Flies the load to a cell and waits until both stand still.
func _deliver(carryall: Node3D, vehicle: Node3D, offset: Vector2i) -> void:
    _click([carryall], offset)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _hook(carryall).get_load() == null),
        "setup: the vehicle was set down"
    )
    _tick_until(func() -> bool: return _at_rest([carryall, vehicle]))


func _paint(from: Vector2i, to: Vector2i, land: String) -> void:
    for x in range(from.x, to.x + 1):
        for z in range(from.y, to.y + 1):
            _ts.set_land_type(CENTER + Vector2i(x, z), land)


# --- The trip ---


func test_picks_up_flies_and_sets_down() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    var cursor := _click([carryall], PICK_UP, buggy)
    TestHelper.assert_eq(cursor, CursorState.Type.TOTE, "cursor over the vehicle")
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _hook(carryall).get_load() == buggy), "picked up"
    )
    TestHelper.assert_eq(_cell(carryall), PICK_UP, "the Carryall flew to the vehicle")

    cursor = _click([carryall], DROP)
    TestHelper.assert_eq(cursor, CursorState.Type.MOVE, "cursor over free ground")
    _tick(60)
    var hanging := carryall.global_position - buggy.global_position
    TestHelper.assert_true(hanging.is_equal_approx(Vector3(0, 0.8, 0)), "hangs below the aircraft")
    TestHelper.assert_true(_altitude(buggy) > 1.0, "is in the air on the way")

    TestHelper.assert_true(
        _tick_until(func() -> bool: return _hook(carryall).get_load() == null), "set down"
    )
    _tick_until(func() -> bool: return _at_rest([carryall, buggy]))
    TestHelper.assert_eq(_cell(buggy), DROP, "the vehicle stands at the ordered cell")
    TestHelper.assert_true(absf(_altitude(buggy)) < 0.01, "on the ground")
    TestHelper.assert_true(_cell(carryall) != DROP, "the Carryall has made room")
    TestHelper.assert_true(absf(_altitude(carryall)) < 0.01, "and has landed")

    _click([buggy], HERE)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _cell(buggy) == HERE), "the vehicle takes orders again"
    )
    _teardown()


func test_hanging_offset_comes_from_the_data() -> void:
    _setup()
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER),
        "player_id": 0,
        "parent": Engine.get_main_loop().root,
        "overrides": {"cargo_offset": Vector3(0.0, -1.5, 0.25)},
    }
    var carryall := _ef.spawn(CARRYALL, info) as Node3D
    _entities.append(carryall)
    var buggy := _spawn(BUGGY, PICK_UP)
    _lift(carryall, buggy)
    TestHelper.assert_true(absf(_altitude(carryall) - 1.5) < 0.02, "hovers at the hanging height")
    _click([carryall], DROP)
    _tick(90)
    var local := carryall.global_transform.affine_inverse() * buggy.global_position
    TestHelper.assert_true(local.is_equal_approx(Vector3(0.0, -1.5, 0.25)), "hangs at the offset")
    _teardown()


func test_load_keeps_health_rank_cargo_and_passengers() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var harvester := _spawn(HARVESTER, PICK_UP)
    var stats := harvester.get_node("StatsComponent") as StatsComponent
    stats.add_kill_experience(stats.cost * 20)
    var rank := stats.veteran_level
    TestHelper.assert_true(rank > 0, "setup: the vehicle has a rank")
    _health(harvester).take_damage(100)
    var health := _health(harvester).current_health
    var hold := harvester.get_node("TransportComponent") as TransportComponent
    hold.add_cargo("tiberium_green", 5.0)
    _lift(carryall, harvester)
    _deliver(carryall, harvester, DROP)
    TestHelper.assert_eq(_cell(harvester), DROP, "delivered")
    TestHelper.assert_eq(stats.veteran_level, rank, "rank")
    TestHelper.assert_eq(_health(harvester).current_health, health, "health")
    TestHelper.assert_eq(hold.get_cargo_total(), 5.0, "cargo")

    var apc := _spawn(APC, Vector2i(6, 6))
    var rifle := _spawn(RIFLE, Vector2i(7, 7))
    var seats := apc.get_node("TransportComponent") as TransportComponent
    TestHelper.assert_true(seats.board(rifle), "setup: a passenger is aboard")
    _lift(carryall, apc)
    _deliver(carryall, apc, Vector2i(-6, -4))
    TestHelper.assert_eq(seats.passenger_nodes, [rifle] as Array[Node3D], "still aboard")
    TestHelper.assert_true(seats.can_unload(), "and can get out")
    _teardown()


func test_speed_is_the_same_with_a_load() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    var times: Array[int] = []
    for loaded: bool in [false, true]:
        if loaded:
            _lift(carryall, buggy)
        _mover(carryall)._speed_jitter = 1.0
        _click([carryall], Vector2i(-20, 0))
        _tick(150)
        var from := carryall.global_position
        TestHelper.assert_true(_mover(carryall).is_in_motion(), "setup: on the way")
        _tick(30)
        times.append(roundi(from.distance_to(carryall.global_position) * 100.0))
        _click([carryall], Vector2i(10, 0))
        _tick_until(func() -> bool: return _at_rest([carryall]))
    TestHelper.assert_eq(times[1], times[0], "distance in half a second")
    _teardown()


# --- Who and what ---


func test_carries_own_and_allied_vehicles_only() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var liftable: Dictionary = {
        "own vehicle": _spawn(BUGGY, Vector2i(4, 0)),
        "allied vehicle": _spawn(BUGGY, Vector2i(4, 2), 2),
        "largest vehicle": _spawn("GDI_MAMMOTH_MK2", Vector2i(4, 4)),
    }
    var refused: Dictionary = {
        "enemy vehicle": _spawn(BUGGY, Vector2i(-4, 0), 1),
        "infantry": _spawn(RIFLE, Vector2i(-4, 2)),
        "aircraft": _spawn(CARRYALL, Vector2i(-4, 4)),
        "structure": _spawn(SHED, Vector2i(-8, 8)),
    }
    for what: String in liftable:
        TestHelper.assert_eq(
            _click([carryall], HERE, liftable[what]), CursorState.Type.TOTE, "%s: cursor" % what
        )
        _tick(1)
        TestHelper.assert_true(_mover(carryall).is_moving(), "%s: under way" % what)
        _mover(carryall).stop()
        _hook(carryall).cancel_order()
        _tick_until(func() -> bool: return _at_rest([carryall]))
    for what: String in refused:
        var target := refused[what] as Node3D
        var cursor := _click([carryall], HERE, target)
        TestHelper.assert_true(cursor != CursorState.Type.TOTE, "%s: no lift cursor" % what)
        _hook(carryall).pick_up(target)
        _tick(5)
        TestHelper.assert_true(not target.has_meta(CarryallComponent.CARRIER_META), what)
    _teardown()


func test_unowned_vehicle_is_refused() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var truck := _spawn(BUGGY, PICK_UP)
    TestHelper.assert_true(_hook(carryall).can_pick_up(truck), "setup: an own one is accepted")
    (truck.get_node("StatsComponent") as StatsComponent).player_id = -1
    TestHelper.assert_true(not _hook(carryall).can_pick_up(truck), "nobody's vehicle is refused")
    _teardown()


func test_loaded_carryall_refuses_a_second_vehicle() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var first := _spawn(BUGGY, PICK_UP)
    var second := _spawn(TITAN, Vector2i(2, 4))
    TestHelper.assert_true(_hook(carryall).can_pick_up(second), "setup: accepted while empty")
    _lift(carryall, first)
    var cursor := _click([carryall], HERE, second)
    TestHelper.assert_eq(cursor, CursorState.Type.SELECT, "a click selects the second one")
    _hook(carryall).pick_up(second)
    _tick(300)
    TestHelper.assert_eq(_hook(carryall).get_load(), first, "keeps the first one")
    TestHelper.assert_eq(_cell(second), Vector2i(2, 4), "the second one stays")
    _teardown()


func test_busy_or_covered_vehicle_is_refused() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var hook := _hook(carryall)
    var apc := _spawn(APC, PICK_UP)
    var seats := apc.get_node("TransportComponent") as TransportComponent
    for i in 2:
        seats.board(_spawn(RIFLE, Vector2i(8 + i, 8)))
    TestHelper.assert_true(hook.can_pick_up(apc), "a loaded transport is accepted")
    seats.execute_unload()
    TestHelper.assert_true(not hook.can_pick_up(apc), "not while it unloads")
    seats.cancel_unload()
    TestHelper.assert_true(hook.can_pick_up(apc), "accepted again")

    var mcv := _spawn(MCV, Vector2i(4, 4))
    TestHelper.assert_true(hook.can_pick_up(mcv), "an MCV is accepted")
    var deploy := mcv.get_node("DeployComponent") as DeployComponent
    var state: int = deploy._state
    deploy._state = DeployComponent.DeployState.ROTATING_DEPLOY
    TestHelper.assert_true(not hook.can_pick_up(mcv), "not while it deploys")
    deploy._state = state

    var harvester := _spawn(HARVESTER, Vector2i(4, -4))
    TestHelper.assert_true(hook.can_pick_up(harvester), "a harvester is accepted")
    var client := harvester.get_node("DockClientComponent") as DockClientComponent
    client._state = DockClientComponent.State.UNLOADING
    TestHelper.assert_true(not hook.can_pick_up(harvester), "not while it unloads")
    client._state = DockClientComponent.State.IDLE

    var cells: Array[Vector2i] = [CENTER + PICK_UP]
    _sh.register_building_cells(cells)
    TestHelper.assert_true(not hook.can_pick_up(apc), "not inside a structure")
    _sh.unregister_building_cells(cells)
    TestHelper.assert_true(hook.can_pick_up(apc), "accepted outside")
    _teardown()


# --- On the way to the vehicle ---


func test_vehicle_waits_and_a_new_order_calls_the_lift_off() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, Vector2i(12, 0))
    _click([buggy], Vector2i(12, 20))
    _tick(30)
    TestHelper.assert_true(_mover(buggy).is_moving(), "setup: the vehicle drives")
    _click([carryall], HERE, buggy)
    _tick(120)
    TestHelper.assert_true(not _mover(buggy).is_moving(), "it stops for the Carryall")
    TestHelper.assert_eq(_hook(carryall).get_load(), null, "setup: not lifted yet")
    _click([buggy], Vector2i(20, 0))
    _tick_until(func() -> bool: return _at_rest([carryall, buggy]))
    TestHelper.assert_eq(_cell(buggy), Vector2i(20, 0), "it follows the new order")
    TestHelper.assert_eq(_hook(carryall).get_load(), null, "the Carryall let it go")
    TestHelper.assert_true(_hook(carryall).can_pick_up(buggy), "it can be lifted later")
    _teardown()


func test_follows_a_vehicle_that_was_pushed_aside() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, Vector2i(8, 0))
    _click([carryall], HERE, buggy)
    _tick(30)
    # A push by another unit is not an order.
    _mover(buggy).return_to(CellUtil.cell_to_world(CENTER + Vector2i(8, 3)), 0)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _hook(carryall).get_load() == buggy), "still picked up"
    )
    TestHelper.assert_eq(_cell(carryall), Vector2i(8, 3), "at its new cell")
    _teardown()


func test_vehicle_destroyed_or_removed_before_the_lift() -> void:
    for how: String in ["destroyed", "sold", "destroyed below the hook"]:
        _setup()
        var carryall := _spawn(CARRYALL, HERE)
        var buggy := _spawn(BUGGY, PICK_UP)
        _click([carryall], HERE, buggy)
        if how == "destroyed below the hook":
            _tick_until(
                func() -> bool: return _hook(carryall)._state == CarryallComponent.State.LOWER
            )
        else:
            _tick(20)
        TestHelper.assert_eq(_hook(carryall).get_load(), null, "%s: setup, not lifted" % how)
        if how == "sold":
            buggy.get_parent().remove_child(buggy)
        else:
            _health(buggy).kill()
            buggy.get_parent().remove_child(buggy)
        _sh.rebuild()
        _tick(5)
        _tick_until(func() -> bool: return _at_rest([carryall]))
        TestHelper.assert_eq(_hook(carryall).get_load(), null, "%s: nothing on the hook" % how)
        TestHelper.assert_true(absf(_altitude(carryall)) < 0.01, "%s: it lands" % how)
        var other := _spawn(TITAN, Vector2i(-3, 0))
        _lift(carryall, other)
        _teardown()


func test_two_carryalls_and_one_vehicle() -> void:
    _setup()
    var near := _spawn(CARRYALL, HERE)
    var far := _spawn(CARRYALL, Vector2i(-6, 0))
    var buggy := _spawn(BUGGY, PICK_UP)
    # Both selected and sent at once: the first one takes the vehicle.
    TestHelper.assert_eq(_click([near, far], HERE, buggy), CursorState.Type.TOTE, "cursor")
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _hook(near).get_load() == buggy), "one of them lifts it"
    )
    TestHelper.assert_eq(_cell(far), Vector2i(-6, 0), "the other one stays")
    TestHelper.assert_true(not _hook(far).can_pick_up(buggy), "a carried vehicle is refused")
    _deliver(near, buggy, DROP)
    _lift(far, buggy)
    TestHelper.assert_eq(_hook(near).get_load(), null, "the first one has let go")
    _teardown()


func test_carryall_lost_on_the_way_frees_the_vehicle() -> void:
    _setup()
    var lost := _spawn(CARRYALL, HERE)
    var spare := _spawn(CARRYALL, Vector2i(-4, 0))
    var buggy := _spawn(BUGGY, PICK_UP)
    _click([lost], HERE, buggy)
    _tick(20)
    TestHelper.assert_true(not _hook(spare).can_pick_up(buggy), "setup: taken by the first one")
    _health(lost).kill()
    TestHelper.assert_true(_health(buggy).current_health > 0, "the vehicle is unharmed")
    TestHelper.assert_true(_hook(spare).can_pick_up(buggy), "another one may lift it")
    _teardown()


func test_stop_calls_the_lift_off_and_keeps_a_load() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, Vector2i(10, 0))
    var handler := MOUSE_HANDLER_SCENE.instantiate() as MouseHandler
    _sm.add_child(handler)
    handler.selection_manager = _sm
    _click([carryall], HERE, buggy)
    _tick(40)
    handler.apply_selection_hotkey(true)
    _tick_until(func() -> bool: return _at_rest([carryall]))
    TestHelper.assert_eq(_hook(carryall).get_load(), null, "nothing was lifted")
    TestHelper.assert_true(_cell(carryall) != Vector2i(10, 0), "it stopped on the way")

    _lift(carryall, buggy)
    _click([carryall], Vector2i(-10, 0))
    _tick(60)
    handler.apply_selection_hotkey(true)
    _tick(600)
    TestHelper.assert_eq(_hook(carryall).get_load(), buggy, "a stopped Carryall keeps its load")
    TestHelper.assert_true(not _mover(carryall).is_moving(), "and hovers")
    handler.apply_selection_hotkey(false)
    _tick(600)
    TestHelper.assert_eq(_hook(carryall).get_load(), null, "the deploy key sets it down")
    TestHelper.assert_true(absf(_altitude(buggy)) < 0.01, "on the ground")
    handler.free()
    _teardown()


func test_click_on_the_loaded_carryall_sets_down() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    var cursor := _click([carryall], HERE, carryall)
    TestHelper.assert_true(cursor != CursorState.Type.DEPLOY, "nothing to set down while empty")
    _tick_until(func() -> bool: return _at_rest([carryall]))
    _lift(carryall, buggy)
    cursor = _click([carryall], HERE, carryall)
    TestHelper.assert_eq(cursor, CursorState.Type.DEPLOY, "cursor over itself")
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _hook(carryall).get_load() == null), "set down"
    )
    TestHelper.assert_eq(_cell(buggy), PICK_UP, "right below")
    _teardown()


# --- While carried ---


func test_carried_vehicle_is_out_of_play() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var titan := _spawn(TITAN, PICK_UP)
    var enemy := _spawn(TITAN, Vector2i(8, 0), 1)
    (carryall.get_node("SelectComponent") as SelectComponent).is_selectable = true
    # The enemy fires at the vehicle and must lose it with the lift.
    var enemy_combat := enemy.get_node("CombatComponent") as CombatComponent
    enemy_combat.set_target(titan)
    TestHelper.assert_true(enemy_combat.is_engaged(), "setup: the vehicle is under fire")
    _health(titan).max_health = 60000
    _health(titan).current_health = 60000
    _lift(carryall, titan)
    TestHelper.assert_true(not _sh.is_cell_reserved(CENTER + PICK_UP), "its cell is not reserved")
    TestHelper.assert_eq(
        CellReservation.instance.get_claim_count(CENTER + PICK_UP), 0, "and not claimed"
    )
    _click([carryall], Vector2i(-20, 0))
    _tick(30)
    TestHelper.assert_true(not _is_blocked(PICK_UP), "and free once the aircraft is gone")
    TestHelper.assert_true(enemy_combat._target != titan, "the attacker loses its target")
    for group: String in ["entities", "selectable", "drag_selectable"]:
        TestHelper.assert_true(not titan.is_in_group(group), "not in group %s" % group)
    for part: String in [
        "CombatComponent", "GuardComponent", "MovementController", "SelectComponent"
    ]:
        TestHelper.assert_true(not titan.get_node(part).can_process(), "%s is off" % part)
    for x in range(-22, 6):
        for entry in _sh.get_entries(CENTER + Vector2i(x, 0)):
            TestHelper.assert_true(entry["node"] != titan, "occupies no cell")
    _teardown()


## A walker that turns to a target steps on the spot. The lift switches it off in the middle of
## the turn, and it must not go on walking in the air.
func test_walker_lifted_while_it_turns_stops_walking() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var walker := _spawn("GDI_WOLVERINE", PICK_UP)
    var mover := walker.get_node("MovementController") as MovementController
    var combat := walker.get_node("CombatComponent") as CombatComponent
    var enemies: Array[Node3D] = [
        _spawn(TITAN, PICK_UP + Vector2i(3, 0), 1), _spawn(TITAN, PICK_UP + Vector2i(-3, 0), 1)
    ]
    for enemy in enemies:
        _health(enemy).max_health = 60000
        _health(enemy).current_health = 60000
    _click([carryall], HERE, walker)
    var was_stepping := false
    var ticks := 0
    while _hook(carryall)._state != CarryallComponent.State.LOADED and ticks < 2400:
        # Always the enemy behind it, so that it never gets to the end of a turn.
        if _hook(carryall)._state == CarryallComponent.State.LOWER:
            var ahead := -walker.global_basis.z
            combat.set_target(enemies[1] if ahead.x > 0.0 else enemies[0])
        was_stepping = mover.is_in_motion()
        _tick(1)
        ticks += 1
    TestHelper.assert_eq(_hook(carryall)._state, CarryallComponent.State.LOADED, "setup: lifted")
    TestHelper.assert_true(was_stepping, "setup: in the middle of a turn")
    TestHelper.assert_true(not mover.is_in_motion(), "its legs hang still")
    _teardown()


func test_carried_vehicle_ignores_selection_and_group_orders() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    _click([carryall], HERE, buggy)
    _tick_until(func() -> bool: return _hook(carryall)._state == CarryallComponent.State.LOWER)
    # The vehicle is selected, and part of a group order that is still queued.
    _sm.add_entity(buggy.get_node("SelectComponent") as SelectComponent)
    TestHelper.assert_true(_is_selected(buggy), "setup: selected before the lift")
    _tick_until(func() -> bool: return _hook(carryall).get_load() == buggy)
    TestHelper.assert_true(not _is_selected(buggy), "the lift takes it out of the selection")
    TestHelper.assert_true(_is_selected(carryall), "the Carryall stays selected")
    _sm._pending_moves.append(
        [buggy.get_node("SelectComponent"), CellUtil.cell_to_world(CENTER + Vector2i(9, 9)), 0]
    )
    _tick(5)
    TestHelper.assert_true(not _mover(buggy).is_moving(), "the queued order is void")
    TestHelper.assert_eq(_hook(carryall).get_load(), buggy, "the load is still on the hook")
    _deliver(carryall, buggy, DROP)
    TestHelper.assert_eq(_cell(buggy), DROP, "delivered")
    for group: String in ["entities", "selectable", "drag_selectable"]:
        TestHelper.assert_true(buggy.is_in_group(group), "back in group %s" % group)
    _teardown()


func test_group_order_with_the_vehicle_in_it() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, Vector2i(8, 0))
    _click([carryall], HERE, buggy)
    _tick(30)
    _click([carryall, buggy], Vector2i(0, 10))
    _tick_until(func() -> bool: return _at_rest([carryall, buggy]))
    TestHelper.assert_eq(_hook(carryall).get_load(), null, "both moved on their own")
    for unit: Node3D in [carryall, buggy]:
        var apart := (_cell(unit) - Vector2i(0, 10)).abs()
        TestHelper.assert_true(maxi(apart.x, apart.y) <= 3, "%s reaches the group" % unit.name)
    TestHelper.assert_true(_cell(carryall) != _cell(buggy), "each on its own cell")
    _teardown()


func test_cells_before_during_and_after() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    TestHelper.assert_true(_is_blocked(HERE) and _is_blocked(PICK_UP), "both block their cells")
    _click([carryall], HERE, buggy)
    _tick(30)
    TestHelper.assert_true(not _is_blocked(HERE), "the start cell is free after take-off")
    TestHelper.assert_true(_is_blocked(PICK_UP), "the waiting vehicle keeps its cell")
    _tick_until(func() -> bool: return _hook(carryall).get_load() == buggy)
    _click([carryall], DROP)
    _tick(30)
    TestHelper.assert_true(not _is_blocked(PICK_UP), "nobody blocks the pick-up cell")
    _tick_until(func() -> bool: return _hook(carryall).get_load() == null)
    _tick_until(func() -> bool: return _at_rest([carryall, buggy]))
    _tick(2)
    TestHelper.assert_true(_is_blocked(DROP), "the vehicle blocks its new cell")
    TestHelper.assert_true(_is_blocked(_cell(carryall)), "and the Carryall its own")
    TestHelper.assert_true(not _sh.is_cell_reserved(CENTER + DROP), "no reservation is left")
    _teardown()


func test_vision_goes_with_the_carryall_only() -> void:
    _setup()
    ShroudSystem.cover_shroud(0)
    var carryall := _spawn(CARRYALL, HERE)
    var titan := _spawn(TITAN, PICK_UP)
    _tick(2)
    ShroudSystem.explore_area(0, CENTER + Vector2i(-3, 0), 1)
    # Sight of the Titan is far wider than that of the Carryall.
    var edge := CENTER + PICK_UP + Vector2i(5, 0)
    TestHelper.assert_true(ShroudSystem.is_visible(0, edge), "setup: the vehicle sees this cell")
    _lift(carryall, titan)
    _tick(2)
    TestHelper.assert_true(not ShroudSystem.is_visible(0, edge), "a carried vehicle sees nothing")
    TestHelper.assert_true(
        ShroudSystem.is_visible(0, CENTER + _cell(carryall)), "the aircraft does"
    )
    _deliver(carryall, titan, Vector2i(-3, 0))
    TestHelper.assert_eq(_cell(titan), Vector2i(-3, 0), "setup: delivered")
    _tick(2)
    var far_edge := CENTER + Vector2i(-3, 0) + Vector2i(-5, 0)
    TestHelper.assert_true(ShroudSystem.is_visible(0, far_edge), "it sees again after the drop")
    _teardown()


func test_triggers_count_the_carried_vehicle() -> void:
    _setup()
    var player: PlayerData = _pm.get_player_data(0)
    var saved_faction := player.faction_id
    player.faction_id = "GDI"
    var house: String = TriggerEngine.house_for_player(0)
    TriggerEngine.arm([])
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    TriggerEngine.notify_built(house, CARRYALL, carryall)
    TriggerEngine.notify_built(house, BUGGY, buggy)
    var alive := int(TriggerEngine._alive.get(house, 0))
    TestHelper.assert_true(alive >= 2, "setup: both are counted")
    _lift(carryall, buggy)
    _click([carryall], DROP)
    _tick(30)
    TestHelper.assert_eq(int(TriggerEngine._alive.get(house, 0)), alive, "counted while carried")
    _tick_until(func() -> bool: return _hook(carryall).get_load() == null)
    TestHelper.assert_eq(int(TriggerEngine._alive.get(house, 0)), alive, "counted after the drop")
    _tick_until(func() -> bool: return _at_rest([carryall, buggy]))
    _lift(carryall, buggy)
    _health(carryall).kill()
    TestHelper.assert_eq(int(TriggerEngine._alive.get(house, 0)), alive - 2, "both are lost")
    TriggerEngine.reset()
    player.faction_id = saved_faction
    _teardown()


# --- Setting down ---


func test_blocked_cell_is_never_used() -> void:
    for what: String in ["unit", "structure", "bib", "water", "arrives late"]:
        _setup()
        var carryall := _spawn(CARRYALL, HERE)
        var buggy := _spawn(BUGGY, PICK_UP)
        _lift(carryall, buggy)
        match what:
            "unit":
                _spawn(TITAN, DROP)
            "structure":
                _spawn(SHED, DROP)
            "bib":
                _sh.register_bib_cells([CENTER + DROP] as Array[Vector2i])
            "water":
                _paint(DROP - Vector2i.ONE, DROP + Vector2i.ONE, "water")
        _click([carryall], DROP)
        if what == "arrives late":
            _tick(20)
            _spawn(TITAN, DROP)
        TestHelper.assert_true(
            _tick_until(func() -> bool: return _hook(carryall).get_load() == null),
            "%s: set down nearby" % what
        )
        _tick_until(func() -> bool: return _at_rest([carryall, buggy]))
        var cell := CENTER + _cell(buggy)
        TestHelper.assert_true(_cell(buggy) != DROP, "%s: not on the blocked cell" % what)
        var apart := (_cell(buggy) - DROP).abs()
        TestHelper.assert_true(maxi(apart.x, apart.y) <= 4, "%s: but close to it" % what)
        TestHelper.assert_eq(_ts.get_land_type(cell), "clear", "%s: on dry land" % what)
        TestHelper.assert_true(
            not _sh.get_building_cells().has(CellUtil.cell_key(cell)), "%s: not in a wall" % what
        )
        _click([buggy], Vector2i(4, 4))
        TestHelper.assert_true(
            _tick_until(func() -> bool: return _cell(buggy) == Vector2i(4, 4)),
            "%s: it can drive away" % what
        )
        _sh.unregister_bib_cells([CENTER + DROP] as Array[Vector2i])
        _teardown()


func test_keeps_the_load_when_there_is_no_room() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    _paint(Vector2i(-30, -11), Vector2i(-7, 11), "water")
    _lift(carryall, buggy)
    _click([carryall], Vector2i(-18, 0))
    _tick(1200)
    TestHelper.assert_eq(_cell(carryall), Vector2i(-18, 0), "it flew out over the water")
    TestHelper.assert_eq(_hook(carryall).get_load(), buggy, "and kept its load")
    TestHelper.assert_true(_altitude(buggy) > 1.0, "in the air")
    _deliver(carryall, buggy, DROP)
    TestHelper.assert_eq(_cell(buggy), DROP, "the next order works")
    _teardown()


func test_amphibious_vehicle_is_set_down_on_land() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var apc := _spawn(APC, PICK_UP)
    _paint(DROP - Vector2i.ONE, DROP + Vector2i.ONE, "water")
    _lift(carryall, apc)
    _deliver(carryall, apc, DROP)
    TestHelper.assert_eq(_ts.get_land_type(CENTER + _cell(apc)), "clear", "not on the water")
    _teardown()


func test_slope_is_fine() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    var corner := CENTER + DROP
    for z in range(corner.y - 1, corner.y + 3):
        for x in range(corner.x - 4, corner.x + 1):
            _ts._set_vertex_no_cascade(x, z, 1)
    _ts.invalidate_height_snapshot()
    TestHelper.assert_true(
        _ts.get_normal_at_world(CellUtil.cell_to_world(corner)).y < 0.99, "setup"
    )
    _lift(carryall, buggy)
    _deliver(carryall, buggy, DROP)
    TestHelper.assert_eq(_cell(buggy), DROP, "set down on the slope")
    TestHelper.assert_true(absf(_altitude(buggy)) < 0.01, "on the surface")
    TestHelper.assert_true(buggy.global_transform.basis.y.y < 0.99, "and tilted with it")
    _teardown()


func test_bridge_cell_means_the_deck() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    var below := _spawn(TITAN, DROP)
    TestHelper.assert_true(_hook(carryall).can_pick_up(below), "setup: accepted in the open")
    _paint(DROP - Vector2i(1, 1), DROP + Vector2i(1, 1), "water")
    var bridge: Node3D = _ef.create_entity("BRIDGE_HIGH")
    Engine.get_main_loop().root.add_child(bridge)
    bridge.global_position = CellUtil.cell_to_world(CENTER + DROP)
    _entities.append(bridge)
    _sh.rebuild()
    var level: int = _sh.get_bridge_levels(CENTER + DROP).back()
    TestHelper.assert_true(level > 0, "setup: there is a deck")
    TestHelper.assert_true(not _hook(carryall).can_pick_up(below), "out of reach below the deck")
    _lift(carryall, buggy)
    _click([carryall], DROP, null, level)
    _tick_until(func() -> bool: return _hook(carryall).get_load() == null)
    _tick_until(func() -> bool: return _at_rest([carryall, buggy]))
    TestHelper.assert_eq(_cell(buggy), DROP, "set down at the bridge")
    TestHelper.assert_eq(_mover(buggy).get_surface_level(), level, "on the deck")
    var deck: float = _ts.get_cell_surface_height(CENTER + DROP, level)
    TestHelper.assert_true(absf(buggy.global_position.y - deck) < 0.02, "at deck height")
    TestHelper.assert_true(_hook(carryall).can_pick_up(buggy), "and can be lifted from there")
    _teardown()


func test_fogged_ground_is_accepted() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    var far := Vector2i(-18, 0)
    _tick(2)
    TestHelper.assert_true(ShroudSystem.is_explored(0, CENTER + far), "setup: explored")
    TestHelper.assert_true(not ShroudSystem.is_visible(0, CENTER + far), "setup: in the fog")
    _lift(carryall, buggy)
    _deliver(carryall, buggy, far)
    TestHelper.assert_eq(_cell(buggy), far, "set down in the fog")
    _teardown()


func test_unexplored_ground_is_refused() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    var far := Vector2i(-18, 0)
    _lift(carryall, buggy)
    TestHelper.assert_eq(_click([carryall], far), CursorState.Type.MOVE, "setup: explored ground")
    _tick(1)
    TestHelper.assert_true(_mover(carryall).is_moving(), "setup: is accepted")
    _mover(carryall).stop()
    _hook(carryall).cancel_order()
    _tick_until(func() -> bool: return _at_rest([carryall]))
    ShroudSystem.cover_shroud(0)
    _tick(2)
    var before := _cell(carryall)
    TestHelper.assert_eq(_click([carryall], far), CursorState.Type.MOVE_BLOCKED, "cursor")
    _tick(60)
    TestHelper.assert_eq(_cell(carryall), before, "no order")
    # In a group only the others go.
    var titan := _spawn(TITAN, Vector2i(6, 6))
    TestHelper.assert_eq(_click([carryall, titan], far), CursorState.Type.MOVE, "group cursor")
    _tick(5)
    TestHelper.assert_true(_mover(titan).is_moving(), "the ground unit goes")
    TestHelper.assert_true(not _mover(carryall).is_moving(), "the Carryall does not")
    TestHelper.assert_eq(_hook(carryall).get_load(), buggy, "and keeps its load")
    _teardown()


# --- Shot down ---


func test_load_dies_with_the_carryall() -> void:
    for over: String in ["land", "water"]:
        _setup()
        var carryall := _spawn(CARRYALL, HERE)
        var apc := _spawn(APC, PICK_UP)
        var rifle := _spawn(RIFLE, Vector2i(8, 8))
        var enemy := _spawn(TITAN, Vector2i(30, 0), 1)
        TestHelper.assert_true(
            (apc.get_node("TransportComponent") as TransportComponent).board(rifle), "setup"
        )
        _lift(carryall, apc)
        if over == "water":
            _paint(Vector2i(-20, -8), Vector2i(-1, 8), "water")
        _click([carryall], Vector2i(-10, 0))
        _tick(150)
        TestHelper.assert_eq(
            _ts.get_land_type(CENTER + _cell(carryall)) == "water", over == "water", "setup: below"
        )
        var victims: Array[Node3D] = [carryall, apc, rifle]
        var killers: Array[Node3D] = []
        for victim in victims:
            _health(victim).killed.connect(func(killer: Node3D) -> void: killers.append(killer))
        _health(carryall).take_damage(100000, "", enemy)
        for victim in victims:
            TestHelper.assert_true(victim.is_queued_for_deletion(), "over %s: all lost" % over)
        TestHelper.assert_eq(
            killers,
            [enemy, enemy, enemy] as Array[Node3D],
            "over %s: credited to the shooter" % over
        )
        TestHelper.assert_true(not _is_blocked(_cell(apc)), "over %s: no cell is left" % over)
        _teardown()


func test_removed_carryall_takes_its_load_along() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    _lift(carryall, buggy)
    carryall.queue_free()
    carryall.get_parent().remove_child(carryall)
    TestHelper.assert_true(buggy.is_queued_for_deletion(), "no switched-off vehicle stays behind")
    _teardown()


func test_load_lost_in_the_air_frees_the_hook() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    _lift(carryall, buggy)
    _click([carryall], DROP)
    _tick(30)
    # A shot that was already on its way.
    _health(buggy).kill()
    TestHelper.assert_eq(_hook(carryall).get_load(), null, "nothing on the hook")
    _tick_until(func() -> bool: return _at_rest([carryall]))
    TestHelper.assert_true(absf(_altitude(carryall)) < 0.01, "it lands")
    _teardown()


# --- Review findings (#616) ---


func test_vehicle_can_be_lifted_again_and_again() -> void:
    _setup()
    var carryall := _spawn(CARRYALL, HERE)
    var buggy := _spawn(BUGGY, PICK_UP)
    # It has driven before, so it remembers a path that ended somewhere else.
    _click([buggy], Vector2i(8, 0))
    _tick_until(func() -> bool: return _at_rest([buggy]))
    TestHelper.assert_eq(_cell(buggy), Vector2i(8, 0), "setup: it drove")
    for spot: Vector2i in [DROP, Vector2i(2, -6), Vector2i(-7, -7)]:
        _lift(carryall, buggy)
        _deliver(carryall, buggy, spot)
        TestHelper.assert_eq(_cell(buggy), spot, "set down at %s" % spot)
    _teardown()


func test_nobody_boards_a_transport_on_the_hook() -> void:
    for lifted: bool in [false, true]:
        _setup()
        var carryall := _spawn(CARRYALL, Vector2i(3, 0))
        var apc := _spawn(APC, PICK_UP)
        var rifle := _spawn(RIFLE, Vector2i(-6, 0))
        var seats := apc.get_node("TransportComponent") as TransportComponent
        _click([rifle], HERE, apc)
        _tick(10)
        if lifted:
            _lift(carryall, apc)
            TestHelper.assert_eq(seats.current_passengers, 0, "setup: still on its way")
        _tick(900)
        TestHelper.assert_eq(seats.current_passengers, 0 if lifted else 1, "lifted: %s" % lifted)
        TestHelper.assert_eq(rifle.is_inside_tree(), lifted, "lifted %s: outside" % lifted)
        _teardown()


func _missiles() -> Array[Node]:
    var found: Array[Node] = []
    for node: Node in Engine.get_main_loop().root.find_children("*", "Area3D", true, false):
        if node is ProjectileController:
            found.append(node)
    return found


func test_missile_in_flight_misses_a_lifted_vehicle() -> void:
    for lifted: bool in [false, true]:
        _setup()
        var carryall := _spawn(CARRYALL, HERE)
        var titan := _spawn(TITAN, PICK_UP)
        var enemy := _spawn("GDI_ORCA_FIGHTER", Vector2i(1, 3), 1)
        for unit: Node3D in [titan, enemy]:
            unit.get_node("GuardComponent").process_mode = Node.PROCESS_MODE_DISABLED
        # Left over from other tests; only the one missile below counts.
        for old in _missiles():
            old.free()
        if lifted:
            _lift(carryall, titan)
        var combat := enemy.get_node("CombatComponent") as CombatComponent
        var weapon := combat.weapons[0]
        combat._spawn_projectile(
            combat._resolve_projectile(weapon), weapon, titan, enemy.global_position + Vector3.UP
        )
        var missiles := _missiles()
        TestHelper.assert_eq(missiles.size(), 1, "setup: one missile")
        var before := _health(titan).current_health
        for i in 300:
            if missiles[0].is_queued_for_deletion():
                break
            missiles[0]._physics_process(DT)
        TestHelper.assert_true(missiles[0].is_queued_for_deletion(), "the missile is spent")
        missiles[0].free()
        TestHelper.assert_eq(
            _health(titan).current_health < before, not lifted, "hit, lifted: %s" % lifted
        )
        _teardown()


func test_digging_vehicle_is_refused() -> void:
    _setup()
    _paint(Vector2i(-8, -40), Vector2i(8, 40), "water")
    var carryall := _spawn(CARRYALL, Vector2i(-14, 0))
    var apc := _spawn("NOD_SUBTERRANEAN_APC", Vector2i(-12, 0))
    TestHelper.assert_true(_hook(carryall).can_pick_up(apc), "accepted on the surface")
    _click([apc], Vector2i(12, 0))
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _cell(apc).x > -4 and _cell(apc).x < 4),
        "setup: it digs below the water"
    )
    TestHelper.assert_true(not _hook(carryall).can_pick_up(apc), "not while it digs")
    TestHelper.assert_eq(
        _click([carryall], HERE, apc) == CursorState.Type.TOTE, false, "no tote cursor"
    )
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _at_rest([apc])), "it is not stopped below the water"
    )
    TestHelper.assert_eq(_cell(apc), Vector2i(12, 0), "it comes up where it was sent")
    TestHelper.assert_true(_hook(carryall).can_pick_up(apc), "accepted again")
    _teardown()


## A vehicle on the bib of its factory is still cut off at the hall's ceiling (ExitClip).
## In the air nothing may be missing.
func test_vehicle_picked_up_at_its_factory_is_whole() -> void:
    _setup()
    # The middle of a foundation with an even number of columns is between two cells.
    var at := CellUtil.cell_to_world(CENTER + PICK_UP) + Vector3(1, 0, 0)
    var info := {"world_pos": at, "player_id": 0, "parent": Engine.get_main_loop().root}
    var factory := _ef.spawn("GDI_WAR_FACTORY", info) as Node3D
    _entities.append(factory)
    # A ceiling that ends near the bib, whatever the model of the factory looks like.
    var art := factory.get_node("ArtComponent") as ArtComponent
    art.art_data = art.art_data.duplicate() as ArtData
    art.art_data.exit_edge = Vector2(1.0, 1.4)
    var carryall := _spawn(CARRYALL, HERE)
    var titan := _spawn(TITAN, PICK_UP)
    var exit := factory.get_node("ExitComponent") as ExitComponent
    exit.on_unit_produced(titan)
    var clip := titan.get_node("ExitClip") as ExitClip
    exit._process(exit.exit_delay)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _cell(titan).x == PICK_UP.x + 2), "setup: on the bib"
    )
    clip._process(0.1)
    TestHelper.assert_true(not clip.is_queued_for_deletion(), "setup: still cut on the bib")
    _lift(carryall, titan)
    TestHelper.assert_true(clip.is_queued_for_deletion(), "nothing cuts it on the hook")
    _teardown()
