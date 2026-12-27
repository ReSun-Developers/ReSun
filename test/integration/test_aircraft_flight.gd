extends Node

# How aircraft get around (#582): straight through the air, whatever is below, and
# down on a free cell. Driven as in a match, with orders resolved from clicks.

const HOVER_TOOLTIP_SCRIPT: GDScript = preload("res://scripts/ui/HoverTooltip.gd")
const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const TITAN: String = "GDI_TITAN"
const ORCA: String = "GDI_ORCA_FIGHTER"
const SHED: String = "GDI_POWER_PLANT"
const TICKED: Array[String] = ["MovementController", "CombatComponent", "GuardComponent"]

var _ts: Node = null
var _sh: Node = null
var _sm: Node = null
var _pm: Node = null
var _ef: Node = null

var _entities: Array[Node3D] = []
var _saved_teams: Array[int] = []


func _setup() -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    CellReservation.instance.clear()
    _saved_teams.clear()
    for player in 2:
        _saved_teams.append(_pm.get_player_data(player).team_id)
    _pm.get_player_data(0).team_id = 0
    _pm.get_player_data(1).team_id = 1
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
    # Shots still in flight would be counted by later suites.
    for node in Engine.get_main_loop().root.find_children("*", "Node3D", true, false):
        if is_instance_valid(node) and node is ProjectileController:
            node.free()
    for player in 2:
        _pm.get_player_data(player).team_id = _saved_teams[player]
    ShroudSystem.cover_shroud(0)
    CellReservation.instance.clear()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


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


## Issues what a click with `units` selected would.
func _click(units: Array[Node3D], offset: Vector2i, target: Node3D = null) -> void:
    _sm.deselect_all()
    for unit in units:
        _sm.add_entity(unit.get_node("SelectComponent") as SelectComponent)
    var pos := target.global_position if target else CellUtil.cell_to_world(CENTER + offset)
    var modifiers := OrderSystem.build_modifiers_for(false, false, false, false)
    var resolution := OrderSystem.resolve(target, CellUtil.world_to_cell(pos), pos, modifiers)
    OrderSystem.issue(resolution.orders)


func _cell(entity: Node3D) -> Vector2i:
    return CellUtil.world_to_cell(entity.global_position) - CENTER


func _mover(unit: Node3D) -> MovementController:
    return unit.get_node("MovementController") as MovementController


func _altitude(unit: Node3D) -> float:
    return unit.global_position.y - _ts.get_height_at_world_smooth(unit.global_position)


func _is_down(unit: Node3D) -> bool:
    return _mover(unit).is_settled()


## A strip of water between the units (west) and the east side.
func _dig_moat() -> void:
    for x in range(3, 6):
        for z in range(-40, 41):
            _ts.set_land_type(CENTER + Vector2i(x, z), "water")


func test_flies_over_what_stops_a_vehicle() -> void:
    _setup()
    _dig_moat()
    var orca := _spawn(ORCA, Vector2i(0, 0))
    var titan := _spawn(TITAN, Vector2i(0, 2))
    var wall := _spawn(SHED, Vector2i(8, 0))
    var target := Vector2i(12, 0)
    _click([titan], target)
    _tick(600)
    TestHelper.assert_true(_cell(titan).x < 3, "setup: the moat stops a vehicle")
    _click([orca], target)
    var highest := [0.0]
    var over_wall := [false]
    var landed := func() -> bool:
        highest[0] = maxf(highest[0], _altitude(orca))
        over_wall[0] = over_wall[0] or _cell(orca) == _cell(wall)
        return _cell(orca) == target and _is_down(orca)
    TestHelper.assert_true(_tick_until(landed), "the aircraft gets there and lands")
    TestHelper.assert_true(over_wall[0], "in a straight line over the structure")
    # FlightLevel=600 leptons, 256 to a cell of 2 units.
    TestHelper.assert_true(absf(highest[0] - 4.6875) < 0.01, "at the flight level of the rules")
    TestHelper.assert_true(absf(_altitude(orca)) < 0.01, "down on the ground")
    _teardown()


func test_flight_level_of_the_type_wins() -> void:
    _setup()
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER),
        "player_id": 0,
        "parent": Engine.get_main_loop().root,
        "overrides": {"flight_level": 2.5},
    }
    var orca := _ef.spawn(ORCA, info) as Node3D
    _entities.append(orca)
    _click([orca], Vector2i(20, 0))
    _tick(120)
    TestHelper.assert_true(_mover(orca).is_moving(), "setup: on the way")
    TestHelper.assert_true(absf(_altitude(orca) - 2.5) < 0.01, "own flight level")
    _teardown()


func test_blocks_its_cell_only_on_the_ground() -> void:
    _setup()
    var orca := _spawn(ORCA, Vector2i(0, 0))
    _tick(2)
    TestHelper.assert_true(_sh.is_cell_blocked(CENTER), "a landed aircraft blocks its cell")
    _click([orca], Vector2i(14, 0))
    _tick(2)
    for i in 60:
        _tick(1)
        TestHelper.assert_true(
            not _sh.is_cell_blocked(CENTER + _cell(orca)), "nothing is blocked in the air"
        )
    TestHelper.assert_true(_mover(orca).is_moving(), "setup: still flying")
    _tick_until(func() -> bool: return _is_down(orca))
    _tick(2)
    TestHelper.assert_true(_sh.is_cell_blocked(CENTER + Vector2i(14, 0)), "blocked after landing")
    _teardown()


func test_two_aircraft_never_land_on_one_cell() -> void:
    _setup()
    var first := _spawn(ORCA, Vector2i(0, -4))
    var second := _spawn(ORCA, Vector2i(0, 4))
    var target := Vector2i(10, 0)
    _click([first], target)
    _tick(1)
    _click([second], target)
    _tick(1)
    _tick_until(func() -> bool: return _is_down(first) and _is_down(second))
    TestHelper.assert_true(_cell(first) != _cell(second), "each on its own cell")
    for orca: Node3D in [first, second]:
        var apart := (_cell(orca) - target).abs()
        TestHelper.assert_true(maxi(apart.x, apart.y) <= 1, "both next to the target")
    _teardown()


func test_stopped_over_water_lands_on_the_shore() -> void:
    _setup()
    _dig_moat()
    var orca := _spawn(ORCA, Vector2i(0, 0))
    _click([orca], Vector2i(12, 0))
    TestHelper.assert_true(
        _tick_until(func() -> bool: return _cell(orca) == Vector2i(4, 0)), "setup: over the water"
    )
    _mover(orca).stop()
    TestHelper.assert_true(_tick_until(func() -> bool: return _is_down(orca)), "it comes down")
    TestHelper.assert_eq(_ts.get_land_type(CENTER + _cell(orca)), "clear", "on dry land")
    TestHelper.assert_true(_cell(orca).x < 10, "and does not fly on to the target")
    _teardown()


func test_attack_order_flies_into_range_and_fires() -> void:
    _setup()
    _dig_moat()
    var orca := _spawn(ORCA, Vector2i(-6, 0))
    var enemy := _spawn(TITAN, Vector2i(14, 0), 1)
    enemy.get_node("CombatComponent").process_mode = Node.PROCESS_MODE_DISABLED
    var shots := [0]
    var combat := orca.get_node("CombatComponent") as CombatComponent
    combat.weapon_fired.connect(func(_weapon: WeaponData, _target: Node3D) -> void: shots[0] += 1)
    _click([orca], Vector2i.ZERO, enemy)
    TestHelper.assert_true(
        _tick_until(func() -> bool: return shots[0] > 0), "it flies there and fires"
    )
    _teardown()


# --- Several aircraft at one place ---


func _taken_cells(units: Array[Node3D]) -> Dictionary:
    var cells := {}
    for unit in units:
        cells[_cell(unit)] = true
    return cells


func test_aircraft_that_arrive_together_land_apart() -> void:
    _setup()
    var orcas: Array[Node3D] = []
    # Same way and same speed to one cell, not spread out by a group order.
    for start: Vector2i in [Vector2i(-8, 0), Vector2i(8, 0), Vector2i(0, -8), Vector2i(0, 8)]:
        var orca := _spawn(ORCA, start)
        _mover(orca)._speed_jitter = 1.0
        orca.look_at(CellUtil.cell_to_world(CENTER))
        orcas.append(orca)
    for orca in orcas:
        _mover(orca).move_to(CellUtil.cell_to_world(CENTER))
    TestHelper.assert_true(_tick_until(func() -> bool: return orcas.all(_is_down)), "all land")
    TestHelper.assert_eq(_taken_cells(orcas).size(), orcas.size(), "each on a cell of its own")
    TestHelper.assert_true(_taken_cells(orcas).has(Vector2i.ZERO), "one of them where ordered")
    _teardown()


func test_attackers_keep_apart_and_all_fire() -> void:
    for id: String in [ORCA, "NOD_BANSHEE"]:
        _setup()
        var group: Array[Node3D] = []
        var fired := {}
        for i in 5:
            var unit := _spawn(id, Vector2i(-12, i - 2))
            group.append(unit)
            (unit.get_node("CombatComponent") as CombatComponent).weapon_fired.connect(
                func(_weapon: WeaponData, _target: Node3D) -> void: fired[unit] = true
            )
        var enemy := _spawn(TITAN, Vector2i(6, 0), 1)
        enemy.get_node("CombatComponent").process_mode = Node.PROCESS_MODE_DISABLED
        var health := enemy.get_node("HealthComponent") as HealthComponent
        health.max_health = 60000
        health.current_health = 60000
        _click(group, Vector2i.ZERO, enemy)
        TestHelper.assert_true(
            _tick_until(func() -> bool: return fired.size() == group.size()), "%s: all fire" % id
        )
        _tick(300)
        TestHelper.assert_eq(
            _taken_cells(group).size(), group.size(), "%s: no two in one spot" % id
        )
        _teardown()


func test_landing_place_frees_up_for_one_of_two() -> void:
    _setup()
    # Water all around one dry cell, and a vehicle on that cell.
    for x in range(-14, 15):
        for z in range(-14, 15):
            if x != 0 or z != 0:
                _ts.set_land_type(CENTER + Vector2i(x, z), "water")
    var titan := _spawn(TITAN, Vector2i.ZERO)
    var orcas: Array[Node3D] = [_spawn(ORCA, Vector2i(-20, 0)), _spawn(ORCA, Vector2i(20, 0))]
    for orca in orcas:
        _mover(orca).move_to(CellUtil.cell_to_world(CENTER))
    TestHelper.assert_true(
        _tick_until(
            func() -> bool: return orcas.all(func(o: Node3D) -> bool: return _mover(o).is_idle())
        ),
        "both arrive"
    )
    _tick(60)
    for orca in orcas:
        TestHelper.assert_true(_altitude(orca) > 4.0, "no room: stays in the air")
    _entities.erase(titan)
    titan.free()
    _sh.rebuild()
    _tick(300)
    TestHelper.assert_eq(orcas.filter(_is_down).size(), 1, "one of them lands")
    _teardown()


func test_tooltip_of_an_enemy_aircraft() -> void:
    _setup()
    var harpy := _spawn("NOD_HARPY", Vector2i.ZERO, 1)
    var stats := harpy.get_node("StatsComponent") as StatsComponent
    TestHelper.assert_eq(HOVER_TOOLTIP_SCRIPT._enemy_label(stats), "ENEMY UNIT", "on the ground")
    _mover(harpy).move_to(CellUtil.cell_to_world(CENTER + Vector2i(10, 0)))
    _tick(60)
    TestHelper.assert_eq(HOVER_TOOLTIP_SCRIPT._enemy_label(stats), "ENEMY AIRCRAFT", "in the air")
    _tick_until(func() -> bool: return _is_down(harpy))
    TestHelper.assert_eq(HOVER_TOOLTIP_SCRIPT._enemy_label(stats), "ENEMY UNIT", "landed again")
    _teardown()


func test_landed_aircraft_follows_the_ground() -> void:
    _setup()
    var orca := _spawn(ORCA, Vector2i.ZERO)
    _tick(60)
    TestHelper.assert_true(_is_down(orca), "setup: at rest")
    # At rest it does nothing until something changes below or around it.
    orca.global_position = CellUtil.cell_to_world(CENTER + Vector2i(4, 0)) + Vector3.UP
    _tick(60)
    TestHelper.assert_true(absf(_altitude(orca)) < 0.01, "moved from outside: comes down")
    for corner: Vector2i in [Vector2i(4, 0), Vector2i(5, 0), Vector2i(4, 1), Vector2i(5, 1)]:
        _ts.set_vertex(CENTER.x + corner.x, CENTER.y + corner.y, 2)
    # As a bridge does that comes or goes.
    _ts.invalidate_height_snapshot()
    _tick(60)
    TestHelper.assert_true(orca.global_position.y > 1.0, "raised ground lifts it")
    TestHelper.assert_true(absf(_altitude(orca)) < 0.01, "and it stands on it")
    _teardown()
