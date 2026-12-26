extends Node

# Guard Area (#498) driven as in a match: factory-spawned units, orders through
# OrderSystem, and every component ticked together. The unit suites use a movement
# stub, so they cannot see a unit that never lands, never settles, or walks back to
# a place it left long ago.

const DT: float = 1.0 / 60.0
const CENTER: Vector2i = Vector2i(60, 60)
const TITAN: String = "GDI_TITAN"
const RIFLE: String = "GDI_LIGHT_INFANTRY"
const JUMPJET: String = "GDI_JUMPJET_INFANTRY"
const APC: String = "GDI_AMPHIBIOUS_APC"
const BUGGY: String = "NOD_ATTACK_BUGGY"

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
    _saved_teams = [_pm.get_player_data(0).team_id, _pm.get_player_data(1).team_id]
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
    _pm.get_player_data(0).team_id = _saved_teams[0]
    _pm.get_player_data(1).team_id = _saved_teams[1]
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
            if not is_instance_valid(entity) or not entity.is_inside_tree():
                continue
            for part in ["MovementController", "CombatComponent", "GuardComponent"]:
                var component := entity.get_node_or_null(part)
                if component:
                    component._physics_process(DT)


## Issues what a click with the given modifier keys would. Returns the cursor.
func _click(
    units: Array[Node3D],
    offset: Vector2i,
    target: Node3D,
    ctrl: bool,
    alt: bool,
    level: int = 0,
) -> CursorState.Type:
    _sm.deselect_all()
    for unit in units:
        _sm.add_entity(unit.get_node("SelectComponent") as SelectComponent)
    var pos := target.global_position if target else CellUtil.cell_to_world(CENTER + offset)
    var modifiers := OrderSystem.build_modifiers_for(ctrl, alt, false, false)
    if target == null:
        modifiers[OrderResult.MOD_TARGET_LEVEL] = level
    var resolution := OrderSystem.resolve(target, CellUtil.world_to_cell(pos), pos, modifiers)
    OrderSystem.issue(resolution.orders)
    return resolution.cursor


func _guard_order(units: Array[Node3D], offset: Vector2i) -> CursorState.Type:
    return _click(units, offset, null, true, true)


func _guard(unit: Node3D) -> GuardComponent:
    return unit.get_node("GuardComponent") as GuardComponent


func _mover(unit: Node3D) -> MovementController:
    return unit.get_node("MovementController") as MovementController


## Displaces a unit without an order, like a nudge from another unit does.
func _shove(unit: Node3D, offset: Vector2i, level: int = 0) -> void:
    _mover(unit).return_to(CellUtil.cell_to_world(CENTER + offset), level)


## Ticks during which the unit was under way.
func _moving_ticks(unit: Node3D, frames: int) -> int:
    var moving := 0
    for i in frames:
        _tick(1)
        if _mover(unit).is_moving():
            moving += 1
    return moving


func _cells_from(unit: Node3D, offset: Vector2i) -> float:
    var away := unit.global_position - CellUtil.cell_to_world(CENTER + offset)
    return Vector2(away.x, away.z).length() / CellUtil.CELL_SIZE


func test_guard_order_moves_engages_and_returns() -> void:
    _setup()
    var titan := _spawn(TITAN, Vector2i(-6, 0))
    var cursor := _guard_order([titan], Vector2i(0, 0))
    _tick(600)
    var arrived := _cells_from(titan, Vector2i(0, 0))
    var stance := _guard(titan).has_guard_area()
    var enemy := _spawn(BUGGY, Vector2i(3, 0), 1)
    var health := enemy.get_node("HealthComponent") as HealthComponent
    health.max_health = 100000
    health.current_health = 100000
    _tick(120)
    var engaged: bool = titan.get_node("CombatComponent").get_target() == enemy
    var hurt: bool = health.current_health < 100000
    var stance_in_combat := _guard(titan).has_guard_area()
    enemy.global_position = CellUtil.cell_to_world(CENTER + Vector2i(20, 0))
    _sh.rebuild()
    _tick(30)
    _shove(titan, Vector2i(5, 0))
    _tick(150)
    var displaced := _cells_from(titan, Vector2i(0, 0))
    _tick(600)
    var returned := _cells_from(titan, Vector2i(0, 0))
    _teardown()
    TestHelper.assert_eq(cursor, CursorState.Type.GUARD, "the click shows the guard cursor")
    TestHelper.assert_true(arrived < 2.0, "the unit drives to the guarded spot")
    TestHelper.assert_true(stance, "it guards after arriving")
    TestHelper.assert_true(engaged and hurt, "it fires at an enemy entering weapon range")
    TestHelper.assert_true(stance_in_combat, "its own engagement does not end the stance")
    TestHelper.assert_true(displaced > 2.0, "fixture: the shove leaves the leash")
    TestHelper.assert_true(returned < 2.0, "it returns to the guarded spot")


## A flying jumpjet hovers higher than the leash is long.
func test_jumpjet_lands_at_the_guarded_spot() -> void:
    _setup()
    var jumpjet := _spawn(JUMPJET, Vector2i(-12, 0))
    _guard_order([jumpjet], Vector2i(0, 0))
    _tick(120)
    var flew := _mover(jumpjet).is_airborne_jumpjet()
    _tick(900)
    var landed := not _mover(jumpjet).is_airborne_jumpjet()
    var arrived := _cells_from(jumpjet, Vector2i(0, 0))
    var stance := _guard(jumpjet).has_guard_area()
    _teardown()
    TestHelper.assert_true(flew, "fixture: the jumpjet flies the distance")
    TestHelper.assert_true(arrived < 2.0, "it reaches the guarded spot")
    TestHelper.assert_true(landed, "it lands there instead of hovering forever")
    TestHelper.assert_true(stance, "it still guards after landing")


## Every cell within the leash of the anchor is taken, so the return ends short.
func test_occupied_anchor_does_not_keep_the_unit_walking() -> void:
    _setup()
    var jumpjet := _spawn(JUMPJET, Vector2i(-2, 0))
    _guard_order([jumpjet], Vector2i(0, 0))
    _tick(200)
    _shove(jumpjet, Vector2i(10, 0))
    _tick(30)
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            _spawn(TITAN, Vector2i(dx, dz))
    _tick(1500)
    var pos_before := jumpjet.global_position
    var moves := _moving_ticks(jumpjet, 300)
    var drift := jumpjet.global_position.distance_to(pos_before)
    var away := _cells_from(jumpjet, Vector2i(0, 0))
    var stance := _guard(jumpjet).has_guard_area()
    _teardown()
    TestHelper.assert_true(away > 2.0, "fixture: the unit cannot get back within the leash")
    TestHelper.assert_eq(moves, 0, "it stops requesting moves")
    TestHelper.assert_true(drift < 0.1, "it stands still")
    TestHelper.assert_true(stance, "it guards from the nearest place it reached")


## The nearest free cell to the taken anchor is the one the unit stands on, so the
## return is an order to its own cell. Vehicles and jumpjets arrive there; for walking
## infantry it is a move without a path, which ends the stance.
func test_return_relocated_onto_the_own_cell_settles() -> void:
    for id in [TITAN, JUMPJET]:
        _setup()
        var unit := _spawn(id, Vector2i(-2, 0))
        _guard_order([unit], Vector2i(0, 0))
        _tick(200)
        var before := _guard(unit).has_guard_area()
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                _spawn(TITAN, Vector2i(dx, dz))
        unit.global_position = CellUtil.cell_to_world(CENTER + Vector2i(-4, -4))
        _sh.rebuild()
        _tick(200)
        var moving := _moving_ticks(unit, 100)
        var away := _cells_from(unit, Vector2i(-4, -4))
        var stance := _guard(unit).has_guard_area()
        _teardown()
        TestHelper.assert_true(before, "fixture: %s guards" % id)
        TestHelper.assert_eq(moving, 0, "%s stands still" % id)
        TestHelper.assert_true(away < 1.0, "%s stays on its cell" % id)
        TestHelper.assert_true(stance, "%s guards from its cell" % id)


## The anchor sits on a bridge deck above water the unit cannot enter.
func test_displaced_unit_returns_along_the_deck() -> void:
    _setup()
    for dz in range(0, 9):
        for dx in range(-1, 2):
            _ts.set_land_type(CENTER + Vector2i(dx, dz), "water")
        _spawn("BRIDGE_HIGH", Vector2i(0, dz))
    var titan := _spawn(TITAN, Vector2i(0, 1))
    var cell := CellUtil.world_to_cell(titan.global_position)
    titan.global_position.y = _ts.get_cell_surface_height(cell, 1)
    _tick(5)
    var on_deck := _mover(titan).get_surface_level()
    _click([titan], Vector2i(0, 2), null, true, true, 1)
    _tick(300)
    var stance := _guard(titan).has_guard_area()
    var orders := [0]
    _mover(titan).movement_started.connect(func() -> void: orders[0] += 1)
    _shove(titan, Vector2i(0, 7), 1)
    _tick(250)
    var displaced := _cells_from(titan, Vector2i(0, 2))
    _tick(500)
    var returned := _cells_from(titan, Vector2i(0, 2))
    var level := _mover(titan).get_surface_level()
    var stance_after := _guard(titan).has_guard_area()
    _teardown()
    TestHelper.assert_eq(on_deck, 1, "fixture: the unit starts on the deck")
    TestHelper.assert_true(stance and displaced > 2.0, "fixture: guards, then leaves the leash")
    TestHelper.assert_true(returned < 0.5, "it returns to its deck cell")
    TestHelper.assert_eq(level, 1, "on the deck, not below it")
    TestHelper.assert_eq(orders[0], 0, "a return move is not announced as an order")
    TestHelper.assert_true(stance_after, "and it still guards")


func test_attack_order_in_range_ends_the_stance() -> void:
    _setup()
    var titan := _spawn(TITAN, Vector2i(0, 0))
    _guard_order([titan], Vector2i(1, 0))
    _tick(200)
    var before := _guard(titan).has_guard_area()
    var enemy := _spawn(BUGGY, Vector2i(3, 0), 1)
    var cursor := _click([titan], Vector2i.ZERO, enemy, false, false)
    var chasing := _mover(titan).is_moving()
    _tick(2)
    var after := _guard(titan).has_guard_area()
    _teardown()
    TestHelper.assert_true(before, "fixture: the unit guards")
    TestHelper.assert_eq(cursor, CursorState.Type.ATTACK, "fixture: an attack order is issued")
    TestHelper.assert_true(not chasing, "fixture: the target is already in range")
    TestHelper.assert_true(not after, "the attack order replaces the guard order")


func test_short_player_move_ends_the_stance() -> void:
    _setup()
    var titan := _spawn(TITAN, Vector2i(0, 0))
    _guard_order([titan], Vector2i(2, 0))
    _tick(300)
    var before := _guard(titan).has_guard_area()
    var from := CellUtil.world_to_cell(titan.global_position) - CENTER
    _click([titan], from + Vector2i(1, 0), null, false, false)
    _tick(200)
    var moved := _cells_from(titan, from)
    var after := _guard(titan).has_guard_area()
    _teardown()
    TestHelper.assert_true(before, "fixture: the unit guards")
    TestHelper.assert_true(moved > 0.5 and moved <= 2.0, "fixture: a move inside the leash")
    TestHelper.assert_true(not after, "a move order of any length replaces the guard order")


## Loads the unit, drives the transport away and unloads there.
func _carry(rifle: Node3D, apc: Node3D, offset: Vector2i) -> void:
    var transport := apc.get_node("TransportComponent") as TransportComponent
    transport.board(rifle)
    apc.global_position = CellUtil.cell_to_world(CENTER + offset)
    _sh.rebuild()
    transport.execute_unload()
    _sh.rebuild()


func test_unloaded_unit_does_not_walk_back_to_its_old_anchor() -> void:
    _setup()
    var rifle := _spawn(RIFLE, Vector2i(-2, 0))
    var apc := _spawn(APC, Vector2i(3, 0))
    _guard_order([rifle], Vector2i(0, 0))
    _tick(300)
    var before := _guard(rifle).has_guard_area()
    _carry(rifle, apc, Vector2i(12, 0))
    var unloaded_in_tree := rifle.is_inside_tree()
    var dropped := _cells_from(rifle, Vector2i(12, 0))
    _tick(300)
    var after := _cells_from(rifle, Vector2i(12, 0))
    _teardown()
    TestHelper.assert_true(before, "fixture: the unit guards before boarding")
    TestHelper.assert_true(unloaded_in_tree and dropped < 3.0, "fixture: unloaded elsewhere")
    TestHelper.assert_true(after < 3.0, "it stays where it was unloaded")


## The order cannot be carried out, so the unit guards where it stands, not the end
## of whatever path it walked last.
func test_unreachable_order_guards_the_current_position() -> void:
    _setup()
    var rifle := _spawn(RIFLE, Vector2i(-2, 0))
    var apc := _spawn(APC, Vector2i(3, 0))
    _click([rifle], Vector2i(0, 0), null, false, false)
    _tick(300)
    _carry(rifle, apc, Vector2i(12, 0))
    var stand := rifle.global_position
    var cell := CellUtil.world_to_cell(stand)
    # Raise the cell into a pillar: every first step is a cliff.
    for x in [cell.x, cell.x + 1]:
        for z in [cell.y, cell.y + 1]:
            _ts._set_vertex_no_cascade(x, z, 8)
    _ts.invalidate_height_snapshot()
    var failures := [0]
    _mover(rifle).pathfinding_failed.connect(func() -> void: failures[0] += 1)
    _guard_order([rifle], Vector2i(-10, 0))
    _tick(2)
    var stance := _guard(rifle).has_guard_area()
    var anchor: Vector3 = _guard(rifle)._guard_area_anchor
    _teardown()
    TestHelper.assert_true(failures[0] > 0, "fixture: the order has no path")
    TestHelper.assert_true(stance, "the unit still guards")
    TestHelper.assert_true(
        Vector2(anchor.x - stand.x, anchor.z - stand.z).length() < 0.1,
        "the anchor is where it stands"
    )


func _set_key(key: Key, pressed: bool) -> void:
    var event := InputEventKey.new()
    event.keycode = key
    event.physical_keycode = key
    event.pressed = pressed
    Input.parse_input_event(event)
    Input.flush_buffered_events()


## The cursor and the click read the same key state, whatever the order the keys
## went down or came up in.
func test_modifier_keys_in_every_order_match_the_order() -> void:
    _setup()
    var titan := _spawn(TITAN, Vector2i(0, 0))
    _sm.deselect_all()
    _sm.add_entity(titan.get_node("SelectComponent") as SelectComponent)
    var ground := CellUtil.cell_to_world(CENTER + Vector2i(4, 0))
    var none := CursorState.Type.MOVE
    var ctrl := CursorState.Type.ATTACK
    var both := CursorState.Type.GUARD
    var steps: Array = [
        [KEY_CTRL, true, ctrl],
        [KEY_ALT, true, both],
        [KEY_CTRL, false, none],
        [KEY_CTRL, true, both],
        [KEY_ALT, false, ctrl],
        [KEY_CTRL, false, none],
    ]
    var seen: Array = []
    for step in steps:
        _set_key(step[0], step[1])
        var resolution := OrderSystem.resolve_probe(OrderProbe.from_ground(ground, 0, false))
        seen.append([resolution.cursor, resolution.orders[0].cursor])
    _teardown()
    for i in steps.size():
        TestHelper.assert_eq(seen[i][0], steps[i][2], "cursor after key step %d" % i)
        TestHelper.assert_eq(seen[i][1], steps[i][2], "order after key step %d" % i)
