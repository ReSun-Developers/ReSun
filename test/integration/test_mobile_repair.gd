extends Node

# The mobile repair vehicle mends damaged friendly vehicles (#574). Factory-spawned
# units, orders through OrderSystem, every component ticked together.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const REPAIRER: String = "NOD_MOBILE_REPAIR_VEHICLE"
const TANK: String = "GDI_TITAN"
const RIFLE: String = "GDI_LIGHT_INFANTRY"
const MEDIC: String = "GDI_MEDIC"
const JUMPJET: String = "GDI_JUMPJET_INFANTRY"
const POWER_PLANT: String = "GDI_POWER_PLANT"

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
    _saved_teams = []
    for id in 3:
        _saved_teams.append(_pm.get_player_data(id).team_id)
    # Player 2 is an ally of player 0, player 1 an enemy.
    _pm.get_player_data(0).team_id = 0
    _pm.get_player_data(1).team_id = 1
    _pm.get_player_data(2).team_id = 0
    ShroudSystem.explore_area(0, CENTER, 25)
    _sh.rebuild()


func _teardown() -> void:
    _sm.deselect_all()
    for entity in _entities:
        if is_instance_valid(entity):
            if entity.is_inside_tree():
                entity.get_parent().remove_child(entity)
            entity.free()
    _entities.clear()
    # Shots still in flight; later suites count the projectiles under the root.
    for child in Engine.get_main_loop().root.get_children():
        if child is ProjectileController:
            child.free()
    for id in 3:
        _pm.get_player_data(id).team_id = _saved_teams[id]
    ShroudSystem.cover_shroud(0)
    CellReservation.instance.clear()
    _ts.init_grid(50, 50)
    _ts.clear()
    _sh.rebuild()


func _spawn(id: String, offset: Vector2i, damage: int = 0, player_id: int = 0) -> Node3D:
    var info := {
        "world_pos": CellUtil.cell_to_world(CENTER + offset),
        "player_id": player_id,
        "parent": Engine.get_main_loop().root,
    }
    var entity := _ef.spawn(id, info) as Node3D
    _entities.append(entity)
    _health(entity).current_health -= damage
    _sh.rebuild()
    return entity


func _health(entity: Node3D) -> HealthComponent:
    return entity.get_node("HealthComponent") as HealthComponent


func _combat(entity: Node3D) -> CombatComponent:
    return entity.get_node("CombatComponent") as CombatComponent


func _missing(entity: Node3D) -> int:
    return _health(entity).max_health - _health(entity).current_health


## Ticks everything; `guard` lets idle units look for work by themselves.
func _tick(frames: int, guard: bool = false) -> void:
    var parts: Array[String] = ["MovementController", "CombatComponent"]
    if guard:
        parts.append("GuardComponent")
    for i in frames:
        _sh._physics_process(DT)
        for entity in _entities:
            if not is_instance_valid(entity) or not entity.is_inside_tree():
                continue
            for part in parts:
                var component := entity.get_node_or_null(part)
                if component:
                    component._physics_process(DT)


## Clicks on `target` with `unit` selected and returns what the click meant.
func _click(unit: Node3D, target: Node3D, ctrl: bool = false) -> OrderResolution:
    _sm.deselect_all()
    _sm.add_entity(unit.get_node("SelectComponent") as SelectComponent)
    var pos := target.global_position
    var modifiers := OrderSystem.build_modifiers_for(ctrl, false, false, false)
    var resolution := OrderSystem.resolve(target, CellUtil.world_to_cell(pos), pos, modifiers)
    OrderSystem.issue(resolution.orders)
    return resolution


func test_ordered_repair_fills_the_tank_and_stops() -> void:
    _setup()
    var repairer := _spawn(REPAIRER, Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(10, 0), 120)
    var hits: Array[int] = []
    _health(tank).healed.connect(func(amount: int) -> void: hits.append(amount))
    var resolution := _click(repairer, tank)
    TestHelper.assert_eq(resolution.cursor, CursorState.Type.REPAIR, "the cursor shows a repair")
    TestHelper.assert_eq(resolution.orders.size(), 1, "one order")
    _tick(1200)
    # 50 per shot, the last one only up to the maximum.
    TestHelper.assert_eq(hits, [50, 50, 20] as Array[int], "full strength, capped at the maximum")
    TestHelper.assert_eq(_missing(tank), 0, "the tank is whole")
    TestHelper.assert_true(not _combat(repairer).is_engaged(), "the repairer stops")
    TestHelper.assert_eq(_missing(repairer), 0, "nobody shot at it")
    var stats := repairer.get_node("StatsComponent") as StatsComponent
    TestHelper.assert_eq(stats.experience, 0.0, "no experience for a repair")
    TestHelper.assert_eq(_health(tank).last_attacker, null, "a repairer is not an attacker")
    _teardown()


func test_order_is_refused_for_anything_but_a_damaged_friendly_vehicle() -> void:
    # [name, id, damage, player, accepted]
    var cases: Array[Array] = [
        ["own damaged tank", TANK, 100, 0, true],
        ["allied damaged tank", TANK, 100, 2, true],
        ["enemy damaged tank", TANK, 100, 1, false],
        ["own whole tank", TANK, 0, 0, false],
        ["own damaged infantry", RIFLE, 20, 0, false],
        ["own damaged building", POWER_PLANT, 100, 0, false],
    ]
    for case: Array in cases:
        for ctrl: bool in [false, true]:
            _setup()
            var label := "%s, ctrl %s" % [case[0], ctrl]
            var repairer := _spawn(REPAIRER, Vector2i.ZERO)
            var target := _spawn(case[1], Vector2i(3, 0), case[2], case[3])
            var before := _health(target).current_health
            TestHelper.assert_eq(_missing(target), case[2], "%s: set up" % label)
            var resolution := _click(repairer, target, ctrl)
            _tick(300)
            var after := _health(target).current_health
            if case[4]:
                TestHelper.assert_eq(resolution.cursor, CursorState.Type.REPAIR, label)
                TestHelper.assert_true(after > before, "%s: repaired" % label)
            else:
                TestHelper.assert_true(
                    not resolution.cursor in [CursorState.Type.REPAIR, CursorState.Type.ATTACK],
                    "%s: no repair or attack cursor" % label
                )
                TestHelper.assert_eq(after, before, "%s: health unchanged" % label)
                TestHelper.assert_true(not _combat(repairer).is_engaged(), "%s: idle" % label)
            _teardown()


func test_repairer_does_not_repair_itself() -> void:
    _setup()
    var repairer := _spawn(REPAIRER, Vector2i.ZERO, 60)
    var other := _spawn(REPAIRER, Vector2i(3, 0))
    _click(repairer, repairer)
    _tick(300)
    TestHelper.assert_eq(_missing(repairer), 60, "not by an order")
    _click(other, repairer)
    _tick(300)
    TestHelper.assert_eq(_missing(repairer), 0, "but another one repairs it")
    _teardown()


func test_idle_repairer_finds_work_by_itself() -> void:
    _setup()
    var repairer := _spawn(REPAIRER, Vector2i.ZERO)
    var start := repairer.global_position
    var enemy := _spawn(TANK, Vector2i(1, 0), 100, 1)
    (enemy.get_node("StatsComponent") as StatsComponent).player_id = 1
    var whole := _spawn(TANK, Vector2i(0, 1))
    var rifle := _spawn(RIFLE, Vector2i(-1, 0), 20)
    var near := _spawn(TANK, Vector2i(2, 2), 100)
    var second := _spawn(TANK, Vector2i(-3, 0), 60)
    var far := _spawn(TANK, Vector2i(9, 0), 100)
    # The bystanders only stand there; armed ones would fight each other.
    for bystander: Node3D in [enemy, whole, rifle, near, second, far]:
        bystander.get_node("GuardComponent").free()
    _tick(1200, true)
    TestHelper.assert_eq(_missing(near), 0, "the damaged tank in range is repaired")
    TestHelper.assert_eq(_missing(second), 0, "then the next one")
    TestHelper.assert_eq(_missing(enemy), 100, "the enemy is not")
    TestHelper.assert_eq(_missing(rifle), 20, "infantry is not")
    TestHelper.assert_eq(_missing(far), 100, "one out of range is not")
    TestHelper.assert_eq(repairer.global_position, start, "and it does not drive around")
    TestHelper.assert_true(not _combat(repairer).is_engaged(), "it is idle again")
    _teardown()


func test_repair_ends_when_the_target_changes_sides() -> void:
    _setup()
    var repairer := _spawn(REPAIRER, Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(3, 0), 300)
    _click(repairer, tank)
    _tick(120)
    TestHelper.assert_true(_combat(repairer).is_engaged(), "the repair runs")
    var before := _missing(tank)
    TestHelper.assert_true(before > 0 and before < 300, "and is not finished: %d" % before)
    (tank.get_node("StatsComponent") as StatsComponent).player_id = 1
    _tick(600)
    TestHelper.assert_eq(_missing(tank), before, "an enemy gets nothing")
    TestHelper.assert_true(not _combat(repairer).is_engaged(), "the repairer lets go")
    _teardown()


func test_medic_heals_infantry_only() -> void:
    _setup()
    var medic := _spawn(MEDIC, Vector2i.ZERO)
    var tank := _spawn(TANK, Vector2i(1, 0), 100)
    var rifle := _spawn(RIFLE, Vector2i(0, 1), 20)
    _click(medic, tank)
    _tick(300)
    TestHelper.assert_eq(_missing(tank), 100, "a medic does not repair a tank")
    _click(medic, rifle)
    _tick(300)
    TestHelper.assert_eq(_missing(rifle), 0, "it heals infantry")
    _teardown()


func test_flying_unit_is_out_of_reach() -> void:
    _setup()
    var medic := _spawn(MEDIC, Vector2i.ZERO)
    var jumpjet := _spawn(JUMPJET, Vector2i(1, 0), 20)
    var mc := jumpjet.get_node("MovementController") as MovementController
    mc.move_to(CellUtil.cell_to_world(CENTER + Vector2i(1, 12)))
    for i in 60:
        mc._physics_process(DT)
    TestHelper.assert_true(mc.is_flying_mover(), "it is in the air")
    TestHelper.assert_true(not _combat(medic).can_repair(jumpjet), "not while it flies")
    for i in 1200:
        mc._physics_process(DT)
    TestHelper.assert_true(not mc.is_flying_mover(), "it landed")
    TestHelper.assert_true(_combat(medic).can_repair(jumpjet), "but on the ground")
    _teardown()
