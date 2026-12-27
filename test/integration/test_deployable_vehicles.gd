extends Node

# Tick Tank, artillery, sensor array and ICBM launcher deploy and pack up again
# (#573). The entity data is the shipped one with an empty look, so no model or
# clip matters. The runner never reaches the end of a frame, so the deferred
# entity swap is called directly, as in test_structure_transition.gd.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const FRAMES: int = 900
## 0.5 s without a BUILDUP clip, in 30 Hz logic ticks.
const CLIPLESS_TICKS: int = 15
const YARD: String = "GDI_CONSTRUCTION_YARD"
const MCV: String = "GDI_MCV"
const TANK: String = "NOD_TICK_TANK"
const DUG_IN_TANK: String = "NOD_DEPLOYED_TICK_TANK"
const ARTILLERY: String = "NOD_ARTILLERY"
const DUG_IN_ARTILLERY: String = "NOD_DEPLOYED_ARTILLERY"
const EAST: Vector2i = Vector2i(1, 0)
const NORTH: Vector2i = Vector2i(0, -1)
## Vehicle -> deployed form.
const FORMS: Dictionary = {
    TANK: DUG_IN_TANK,
    ARTILLERY: DUG_IN_ARTILLERY,
    "GDI_MOBILE_SENSOR_ARRAY": "GDI_DEPLOYED_SENSOR_ARRAY",
    "NOD_MOBILE_SENSOR_ARRAY": "NOD_DEPLOYED_SENSOR_ARRAY",
    "NOD_ICBM": "NOD_DEPLOYED_ICBM",
}
## Where the original turns each vehicle before it unfolds: TickTank, SensorArray
## and ICBMLauncher to the lower right of the screen, Artillary to the upper right.
const FACINGS: Dictionary = {
    TANK: EAST,
    ARTILLERY: NORTH,
    "GDI_MOBILE_SENSOR_ARRAY": EAST,
    "NOD_MOBILE_SENSOR_ARRAY": EAST,
    "NOD_ICBM": EAST,
}

var _ts: Node = null
var _sh: Node = null
var _sm: Node = null
var _bm: Node = null
var _ef: Node = null

var _root: Node3D = null
var _pid: int = 0
var _enemy: int = 1
var _saved: Dictionary = {}


func _setup() -> void:
    _pid = PlayerManager.get_local_player_id()
    _enemy = 1 if _pid != 1 else 0
    _saved = {
        "buildings": _bm._buildings.duplicate(),
        "prereqs": PrerequisiteSystem._player_buildings.duplicate(true),
        "cells": _sh._building_cells.duplicate(),
        "data": {},
        "team": PlayerManager.get_player_data(_enemy).team_id,
    }
    PlayerManager.get_player_data(_enemy).team_id = (
        PlayerManager.get_player_data(_pid).team_id + 1
    )
    for vehicle: String in FORMS:
        _neutral_look(vehicle)
        _neutral_look(FORMS[vehicle])
    _bm._buildings.clear()
    _sh._building_cells.clear()
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _root = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_root)
    _sh.rebuild()


func _teardown() -> void:
    _sm.deselect_all()
    for node in _tree().get_nodes_in_group("entities"):
        var stats := node.get_node_or_null("StatsComponent") as StatsComponent
        if stats and (FORMS.has(stats.id) or FORMS.values().has(stats.id) or stats.id == MCV):
            node.free()
    _root.free()
    _root = null
    for id: String in _saved["data"]:
        _ef._entity_cache[id] = _saved["data"][id]
    PlayerManager.get_player_data(_enemy).team_id = _saved["team"]
    _bm._buildings.assign(_saved["buildings"])
    PrerequisiteSystem._player_buildings = _saved["prereqs"]
    _sh._building_cells = _saved["cells"]
    CellReservation.instance.clear()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _neutral_look(id: String) -> void:
    var data := _ef.get_entity_data(id) as EntityData
    TestHelper.assert_true(data != null, "%s exists" % id)
    _saved["data"][id] = data
    var plain := data.duplicate() as EntityData
    plain.art_data = ArtData.new()
    plain.art_data.id = id
    _ef._entity_cache[id] = plain


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _spawn(id: String, offset := Vector2i.ZERO, player_id := -1) -> Node3D:
    var data := _ef.get_entity_data(id) as EntityData
    var origin := CENTER + offset - data.foundation / 2
    var info := {
        "world_pos": CellUtil.cell_origin_to_world(origin, data.foundation),
        "player_id": player_id if player_id >= 0 else _pid,
        "parent": _root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _sh.rebuild()
    return entity


func _alive(id: String) -> Array[Node3D]:
    var found: Array[Node3D] = []
    for node in _tree().get_nodes_in_group("entities"):
        var stats := node.get_node_or_null("StatsComponent") as StatsComponent
        if stats and stats.id == id and not node.is_queued_for_deletion():
            found.append(node as Node3D)
    return found


func _stats(entity: Node3D) -> StatsComponent:
    return entity.get_node("StatsComponent") as StatsComponent


func _health(entity: Node3D) -> HealthComponent:
    return entity.get_node("HealthComponent") as HealthComponent


func _deployer(entity: Node3D) -> DeployComponent:
    return entity.get_node("DeployComponent") as DeployComponent


func _mover(entity: Node3D) -> MovementController:
    return entity.get_node("MovementController") as MovementController


func _select(entity: Node3D) -> void:
    _sm.add_entity(entity.get_node("SelectComponent") as SelectComponent)


func _cell_of(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position)


## Direction the entity looks in, along the closest cell axis.
func _facing(entity: Node3D) -> Vector2i:
    var forward := -entity.global_basis.z
    return Vector2i(roundi(forward.x), roundi(forward.z))


## Runs the frame loop of a unit that deploys until it waits for its swap.
func _run_until_swap(unit: Node3D) -> void:
    var deploy := _deployer(unit)
    for _i in FRAMES:
        if deploy._state == DeployComponent.DeployState.TRANSFORMING:
            return
        _step(unit)
    TestHelper.fail("the unit never gets ready to unfold")


func _step(unit: Node3D) -> void:
    _sh._physics_process(DT)
    for component: String in ["GuardComponent", "CombatComponent", "MovementController"]:
        if unit.has_node(component):
            unit.get_node(component)._physics_process(DT)
    _deployer(unit)._process(DT)


## Orders `unit` to deploy by a click on itself and returns the unfolded form.
func _deploy(unit: Node3D) -> Node3D:
    var id := _stats(unit).id
    var form: String = FORMS[id]
    var deploy := _deployer(unit)
    var order := deploy.get_order_for_target(unit, _cell_of(unit), unit.global_position, {})
    TestHelper.assert_true(order != null, "%s offers to deploy" % id)
    if order == null:
        return null
    var snap := deploy._snapshot_entity(unit)
    order.execute.call()
    _run_until_swap(unit)
    deploy._do_deploy(unit, deploy._target_cell, _ef.get_entity_data(form), snap)
    TestHelper.assert_true(unit.is_queued_for_deletion(), "%s is replaced" % id)
    unit.free()
    var forms := _alive(form)
    TestHelper.assert_eq(forms.size(), 1, "one %s stands there" % form)
    for _i in CLIPLESS_TICKS:
        MatchClock._advance_one_tick()
    _sh.rebuild()
    return forms[0] if forms.size() == 1 else null


## Orders the deployed form to `offset` by a click on the ground and returns the
## vehicle it packs up into.
func _pack_up(structure: Node3D, offset: Vector2i) -> Node3D:
    var id: String = FORMS.find_key(_stats(structure).id)
    var deploy := _deployer(structure)
    var snap := deploy._snapshot_entity(structure)
    var cell := CENTER + offset
    var order := deploy.get_order_for_target(null, cell, CellUtil.cell_to_world(cell), {})
    TestHelper.assert_true(order != null, "%s offers to pack up" % _stats(structure).id)
    if order == null:
        return null
    order.execute.call()
    deploy._do_undeploy(structure, structure.global_position, _ef.get_entity_data(id), snap)
    var units := _alive(id)
    TestHelper.assert_eq(units.size(), 1, "one %s takes its place" % id)
    return units[0] if units.size() == 1 else null


# --- State that carries over -------------------------------------------------


func test_health_rank_owner_and_selection_survive_both_swaps() -> void:
    for id: String in FORMS:
        # A value that a truncated ratio would lose a point of, a wreck, and a rookie.
        for case: Dictionary in [
            {"health": 0.93, "experience": 1.25, "rank": 1, "player": _pid},
            {"health": 0.0, "experience": 2.0, "rank": 2, "player": _enemy},
            {"health": 1.0, "experience": 0.0, "rank": 0, "player": _pid},
        ]:
            _setup()
            var unit := _spawn(id, Vector2i.ZERO, case["player"])
            var hp := maxi(int(_health(unit).max_health * case["health"]), 1)
            _health(unit).current_health = hp
            _stats(unit).set_experience(case["experience"])
            TestHelper.assert_eq(_stats(unit).veteran_level, case["rank"], "%s: rank set" % id)
            _select(unit)

            var form := _deploy(unit)
            if form:
                _check_state(form, hp, case)
                TestHelper.assert_eq(_cell_of(form), CENTER, "%s: on the same cell" % id)
                var again := _pack_up(form, Vector2i(6, 3))
                if again:
                    _check_state(again, hp, case)
                    TestHelper.assert_eq(_cell_of(again), CENTER, "%s: it starts there" % id)
            _teardown()


func _check_state(entity: Node3D, hp: int, case: Dictionary) -> void:
    var id := _stats(entity).id
    TestHelper.assert_eq(_health(entity).current_health, hp, "%s: health" % id)
    TestHelper.assert_eq(_stats(entity).experience, case["experience"], "%s: experience" % id)
    TestHelper.assert_eq(_stats(entity).veteran_level, case["rank"], "%s: rank" % id)
    TestHelper.assert_eq(_stats(entity).player_id, case["player"], "%s: owner" % id)
    TestHelper.assert_eq(
        _sm.selected_entities,
        [entity.get_node("SelectComponent")] as Array[SelectComponent],
        "%s: selected" % id
    )


func test_deploying_again_and_again_does_not_cost_health() -> void:
    _setup()
    for hp in range(1, _ef.get_entity_data(TANK).strength + 1):
        var unit := _spawn(TANK)
        _health(unit).current_health = hp
        var snap := _deployer(unit)._snapshot_entity(unit)
        _health(unit).reset_health()
        _deployer(unit)._apply_snapshot(unit, snap)
        if _health(unit).current_health != hp:
            TestHelper.fail("%d hit points became %d" % [hp, _health(unit).current_health])
        unit.free()
    TestHelper.assert_true(_ef.get_entity_data(TANK).strength > 1, "the range was not empty")
    _teardown()


func test_a_yard_takes_no_rank_from_its_mcv() -> void:
    _setup()
    var mcv := _spawn(MCV)
    _stats(mcv).set_experience(2.0)
    var deploy := _deployer(mcv)
    var snap := deploy._snapshot_entity(mcv)
    deploy._do_deploy(mcv, CENTER - Vector2i.ONE, _ef.get_entity_data(YARD), snap)
    var yard: Node3D = _bm.get_building_at_cell(CENTER)
    TestHelper.assert_true(yard != null, "the yard stands")
    if yard:
        TestHelper.assert_eq(_stats(yard).veteran_level, 0, "without a rank, as before")
        yard.free()
    _teardown()


# --- Facing ------------------------------------------------------------------


func test_vehicle_turns_to_the_side_its_deployed_form_looks_to() -> void:
    for id: String in FORMS:
        for start: Vector2i in [EAST, -EAST, NORTH, -NORTH]:
            _setup()
            # What counts as forward is where the vehicle looks when it drives.
            var unit := _spawn(id, -start * 3)
            _mover(unit).move_to(CellUtil.cell_to_world(CENTER))
            for _i in FRAMES:
                _step(unit)
            TestHelper.assert_eq(_cell_of(unit), CENTER, "%s arrives" % id)
            TestHelper.assert_eq(_facing(unit), start, "%s looks where it drove" % id)
            _deployer(unit).execute_deploy(unit)
            _run_until_swap(unit)
            TestHelper.assert_eq(_facing(unit), FACINGS[id], "%s from %s" % [id, start])
            _teardown()


func test_vehicle_comes_out_the_way_it_went_in() -> void:
    for id: String in FORMS:
        _setup()
        var form := _deploy(_spawn(id))
        if form:
            TestHelper.assert_eq(form.rotation.y, 0.0, "%s: the structure is not turned" % id)
            var unit := _pack_up(form, Vector2i(6, 3))
            if unit:
                TestHelper.assert_eq(_facing(unit), FACINGS[id], "%s" % id)
        _teardown()


# --- Fighting ----------------------------------------------------------------


func test_dug_in_tank_and_artillery_attack_a_target_in_range() -> void:
    # The Tick Tank reaches 6.75 cells and the artillery 18.
    for case: Array in [[TANK, 5, 9], [ARTILLERY, 12, 22]]:
        _setup()
        var form := _deploy(_spawn(case[0]))
        var near := _spawn(MCV, Vector2i(0, case[1]), _enemy)
        var far := _spawn(MCV, Vector2i(0, case[2]), _enemy)
        if form:
            TestHelper.assert_eq(_shots(form, far), 0, "%s: the far one is safe" % case[0])
            TestHelper.assert_true(_shots(form, near) > 0, "%s: fires at the near one" % case[0])
            TestHelper.assert_eq(_cell_of(form), CENTER, "%s: stays put" % case[0])
        _teardown()


## Orders an attack and counts the shots at the target within ten seconds.
func _shots(shooter: Node3D, target: Node3D) -> int:
    var combat := shooter.get_node("CombatComponent") as CombatComponent
    var hits: Array[Node3D] = []
    var on_fired := func(_weapon: WeaponData, at: Node3D) -> void: hits.append(at)
    combat.weapon_fired.connect(on_fired)
    var order := combat.get_order_for_target(target, _cell_of(target), target.global_position, {})
    TestHelper.assert_true(order != null, "the enemy is a target")
    if order:
        order.execute.call()
    for _i in 600:
        combat._physics_process(DT)
    combat.weapon_fired.disconnect(on_fired)
    return hits.count(target)


func test_enemy_in_range_does_not_stop_the_turn() -> void:
    _setup()
    var unit := _spawn(TANK)
    _spawn(MCV, Vector2i(-4, 0), _enemy)
    ShroudSystem.explore_area(_pid, CENTER, 6)
    var combat := unit.get_node("CombatComponent") as CombatComponent
    for _i in 60:
        _step(unit)
    TestHelper.assert_true(combat.is_engaged(), "it fights the enemy to its left")
    TestHelper.assert_eq(_facing(unit), -EAST, "and looks at it")

    _deployer(unit).execute_deploy(unit)
    TestHelper.assert_true(not combat.is_engaged(), "the deploy ends the fight")
    # 180 degrees at 180 degrees a second, and some room.
    for _i in 90:
        _step(unit)
    TestHelper.assert_eq(
        _deployer(unit)._state, DeployComponent.DeployState.TRANSFORMING, "it is ready in time"
    )
    TestHelper.assert_eq(_facing(unit), EAST, "and looks to the right")
    ShroudSystem.cover_shroud(_pid)
    _teardown()


func test_attack_order_waits_for_the_end_of_the_deploy() -> void:
    _setup()
    var unit := _spawn(TANK)
    var enemy := _spawn(MCV, Vector2i(-12, 0), _enemy)
    var combat := unit.get_node("CombatComponent") as CombatComponent
    _deployer(unit).execute_deploy(unit)
    _step(unit)
    combat.set_target(enemy)
    combat.set_ground_target(enemy.global_position)
    TestHelper.assert_true(not combat.is_engaged(), "no target while it deploys")
    TestHelper.assert_true(_mover(unit).is_idle(), "and no drive towards it")

    _deployer(unit).cancel_deploy()
    combat.set_target(enemy)
    TestHelper.assert_true(combat.is_engaged(), "after a stop it takes orders again")
    _teardown()


# --- Blocked ground ----------------------------------------------------------


func _block(radius: int, keep: Vector2i) -> void:
    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            if Vector2i(dx, dz) != keep:
                _ts.set_cell_type(CENTER + Vector2i(dx, dz), "rock")


func test_deploy_without_free_ground_is_refused() -> void:
    for id: String in FORMS:
        _setup()
        _block(8, Vector2i(99, 99))
        var unit := _spawn(id)
        TestHelper.assert_true(not _deployer(unit).execute_deploy(unit), "%s: refused" % id)
        TestHelper.assert_true(not _deployer(unit).is_transitioning(), "%s: not stuck" % id)
        _ts.clear()
        _sh.rebuild()
        _mover(unit).move_to(CellUtil.cell_to_world(CENTER + Vector2i(3, 0)))
        for _i in FRAMES:
            _step(unit)
        TestHelper.assert_eq(_cell_of(unit), CENTER + Vector2i(3, 0), "%s: still drives" % id)
        TestHelper.assert_true(_deployer(unit).execute_deploy(unit), "%s: and deploys" % id)
        _teardown()


func test_occupied_cell_is_left_for_the_next_free_one() -> void:
    _setup()
    var unit := _spawn(TANK)
    _ts.set_cell_type(CENTER, "rock")
    var form := _deploy(unit)
    if form:
        var step := _cell_of(form) - CENTER
        TestHelper.assert_eq(step.length_squared(), 1, "it digs in one cell further")
    _teardown()


func test_vehicle_on_a_bridge_does_not_dig_in_below_it() -> void:
    _setup()
    var unit := _spawn(TANK)
    var deck := _ef.create_entity("BRIDGE_HIGH") as Node3D
    _root.add_child(deck)
    deck.global_position = CellUtil.cell_to_world(CENTER)
    _sh.rebuild()
    TestHelper.assert_true(_sh.has_bridge_on_cell(CENTER), "a deck covers the cell")
    TestHelper.assert_true(_sh.is_cell_free_for_build(CENTER, 0, unit), "with free ground below")
    var cell := _deployer(unit)._find_deploy_cell(unit, _ef.get_entity_data(DUG_IN_TANK))
    TestHelper.assert_eq((cell - CENTER).length_squared(), 1, "it takes the cell next to it")
    deck.free()
    _sh.rebuild()
    cell = _deployer(unit)._find_deploy_cell(unit, _ef.get_entity_data(DUG_IN_TANK))
    TestHelper.assert_eq(cell, CENTER, "without the deck it stays")
    _teardown()


# --- Several at once ---------------------------------------------------------


func test_two_tanks_never_choose_the_same_cell() -> void:
    _setup()
    var hole := Vector2i(0, 2)
    _block(8, hole)
    var first := _spawn(TANK)
    var second := _spawn(TANK, Vector2i(1, 0))
    TestHelper.assert_true(_deployer(first).execute_deploy(first), "the first takes the only cell")
    TestHelper.assert_true(not _deployer(second).execute_deploy(second), "the second is refused")
    TestHelper.assert_true(not _deployer(second).is_transitioning(), "and takes orders")
    _deployer(first).cancel_deploy()
    TestHelper.assert_true(_deployer(second).execute_deploy(second), "after a stop it is free")
    TestHelper.assert_eq(_deployer(second)._target_cell, CENTER + hole, "the same cell")
    second.free()
    TestHelper.assert_true(_deployer(first).execute_deploy(first), "a dead tank holds no cell")
    _teardown()


func test_mcv_keeps_its_whole_footprint_clear_of_a_deploying_tank() -> void:
    _setup()
    var mcv := _spawn(MCV)
    var tank := _spawn(TANK, Vector2i(3, 0))
    TestHelper.assert_true(_deployer(mcv).execute_deploy(mcv), "the MCV deploys on its cell")
    # The closest free cell of the tank belongs to the yard.
    for x in range(2, 10):
        for z in range(-6, 7):
            _ts.set_cell_type(CENTER + Vector2i(x, z), "rock")
    TestHelper.assert_true(_deployer(tank).execute_deploy(tank), "there is room for the tank")
    var step: Vector2i = (_deployer(tank)._target_cell - CENTER).abs()
    TestHelper.assert_true(maxi(step.x, step.y) > 1, "outside the 3x3 cells of the yard")
    _teardown()


func test_tank_whose_cell_is_taken_on_the_way_digs_in_elsewhere() -> void:
    _setup()
    var unit := _spawn(TANK)
    for x in range(-2, 3):
        for z in range(-2, 3):
            _ts.set_cell_type(CENTER + Vector2i(x, z), "rock")
    TestHelper.assert_true(_deployer(unit).execute_deploy(unit), "it heads for a free cell")
    var taken := _deployer(unit)._target_cell
    TestHelper.assert_true(taken != CENTER, "which is not its own")
    _spawn(DUG_IN_TANK, taken - CENTER)
    _run_until_swap(unit)
    TestHelper.assert_true(_deployer(unit)._target_cell != taken, "it chooses another one")
    TestHelper.assert_eq(_cell_of(unit), _deployer(unit)._target_cell, "and stands on it")
    _teardown()


# --- Not a base building -----------------------------------------------------


func test_deployed_vehicle_gives_no_build_radius() -> void:
    _setup()
    var plant := _ef.get_entity_data("NOD_POWER_PLANT").duplicate() as EntityData
    plant.adjacent = 2
    var beside := CENTER + Vector2i(2, 0)
    TestHelper.assert_true(not _bm.can_place(plant, beside), "nothing stands there")
    for form: String in FORMS.values():
        var node := _spawn(form)
        TestHelper.assert_true(not _bm.can_place(plant, beside), "%s: no build radius" % form)
        TestHelper.assert_true(
            _bm._white_cells_in_bounds(plant).is_empty(), "%s: nor in the grid" % form
        )
        node.free()
        _bm._buildings.clear()
    _spawn(YARD, Vector2i(-2, 0))
    TestHelper.assert_true(_bm.can_place(plant, beside), "a yard gives one")
    _teardown()


func test_deployed_vehicle_cannot_be_sold() -> void:
    _setup()
    var generator := SellOrderGenerator.new()
    var balance := EconomyManager.get_balance(_pid)
    for form: String in FORMS.values():
        var node := _spawn(form)
        var resolution := generator.resolve(node, CENTER, node.global_position, {})
        TestHelper.assert_eq(resolution.cursor, CursorState.Type.SELL_BLOCKED, "%s cursor" % form)
        TestHelper.assert_true(resolution.orders.is_empty(), "%s: no order" % form)
        TestHelper.assert_true(not _bm.sell_building(node), "%s: refused" % form)
        TestHelper.assert_true(not node.is_queued_for_deletion(), "%s: still there" % form)
        node.free()
        _bm._buildings.clear()
    TestHelper.assert_eq(EconomyManager.get_balance(_pid), balance, "no money for any of them")
    var yard := _spawn(YARD)
    var sale := generator.resolve(yard, CENTER, yard.global_position, {})
    TestHelper.assert_eq(sale.cursor, CursorState.Type.SELL, "a yard can be sold")
    _teardown()


func test_only_a_one_cell_structure_that_packs_up_is_a_deployed_vehicle() -> void:
    for form: String in FORMS.values():
        TestHelper.assert_true(_ef.get_entity_data(form).is_deployed_vehicle(), form)
    for id: String in [YARD, TANK, MCV, "NOD_LASER_TURRET", "NOD_POWER_PLANT"]:
        TestHelper.assert_true(not _ef.get_entity_data(id).is_deployed_vehicle(), "not %s" % id)


# --- Data --------------------------------------------------------------------


func test_deployed_form_is_worth_as_much_as_its_vehicle() -> void:
    for id: String in FORMS:
        var vehicle := _ef.get_entity_data(id) as EntityData
        var form := _ef.get_entity_data(FORMS[id]) as EntityData
        TestHelper.assert_eq(form.strength, vehicle.strength, "%s: hit points" % id)
        TestHelper.assert_true(not form.buildable, "%s: not for sale in the sidebar" % form.id)
    TestHelper.assert_true(not _ef.get_entity_data("NOD_ICBM").buildable, "missions only")
    TestHelper.assert_eq(
        _ef.get_entity_data(FORMS["NOD_ICBM"]).owner,
        PackedStringArray(["Nod"]),
        "the ICBM launcher stays a Nod unit when deployed (#637)"
    )
    TestHelper.assert_true(
        _ef.get_entity_data("GDI_DEPLOYED_ICBM") == null, "there is no GDI launcher"
    )
    TestHelper.assert_eq(
        _ef.get_entity_data("NOD_DEPLOYED_SENSOR_ARRAY").owner,
        PackedStringArray(["Nod"]),
        "Nod has its own sensor array"
    )


func test_dug_in_tank_and_artillery_earn_a_rank() -> void:
    for form: String in [DUG_IN_TANK, DUG_IN_ARTILLERY]:
        _setup()
        var shooter := _spawn(form)
        var victim := _spawn(MCV, Vector2i(3, 0), _enemy)
        _health(victim).kill(shooter)
        TestHelper.assert_true(_stats(shooter).experience > 0.0, "%s learns from a kill" % form)
        var hunter := _spawn(TANK, Vector2i(0, 3), _enemy)
        _health(shooter).kill(hunter)
        TestHelper.assert_true(_stats(hunter).experience > 0.0, "%s is worth something" % form)
        _teardown()
