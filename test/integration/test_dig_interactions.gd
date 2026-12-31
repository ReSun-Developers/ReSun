extends Node

const START: Vector2i = Vector2i(44, 60)
const DEST: Vector2i = Vector2i(78, 60)
const APC: String = "NOD_SUBTERRANEAN_APC"
const TONGUE: String = "NOD_DEVILS_TONGUE"
const DT: float = 1.0 / 30.0

var _ts: Node
var _sh: Node
var _ef: Node
var _pm: Node
var _units: Array[Node3D] = []


func _setup() -> void:
    _ts.init_grid(60, 60)
    _ts.clear()
    BoundsSystem.apply_saved_bounds({})
    CellReservation.instance.clear()
    _sh.clear_reservations()
    _sh.rebuild()


func _spawn(id: String, cell: Vector2i, player: int) -> Node3D:
    TestHelper.assert_true(BoundsSystem.is_in_map_bounds(cell), "spawn in playable area")
    var info: Dictionary = {
        "world_pos": CellUtil.cell_to_world(cell),
        "player_id": player,
        "parent": Engine.get_main_loop().root,
    }
    var unit: Node3D = _ef.spawn(id, info)
    _units.append(unit)
    _sh.rebuild()
    return unit


func _finish() -> void:
    for unit: Node3D in _units:
        if is_instance_valid(unit):
            unit.free()
    _units.clear()
    _sh.clear_reservations()
    CellReservation.instance.clear()
    _ts.clear()
    _sh.rebuild()


func _dig(unit: Node3D) -> MovementController:
    var mover: MovementController = unit.get_node("MovementController")
    mover.move_to(CellUtil.cell_to_world(DEST))
    for tick: int in 120:
        mover.tick(DT)
        _sh._physics_process(DT)
        if (
            mover.is_underground()
            and unit.global_position.distance_to(CellUtil.cell_to_world(START)) > 2.0
        ):
            break
    TestHelper.assert_true(mover.is_underground(), "long trip leaves the surface")
    return mover


func _arrive(mover: MovementController) -> void:
    for tick: int in 1000:
        mover.tick(DT)
        _sh._physics_process(DT)
        if mover.is_idle() and not mover.is_underground():
            break
    TestHelper.assert_true(mover.is_idle() and not mover.is_underground(), "back above ground")


func test_ground_interactions_are_suspended_only_during_the_dig() -> void:
    for id: String in [APC, TONGUE]:
        _setup()
        var unit: Node3D = _spawn(id, START, 1)
        var tank: Node3D = _spawn("NOD_TICK_TANK", START + Vector2i.DOWN * 3, 0)
        var gun: CombatComponent = tank.get_node("CombatComponent")
        var hp: HealthComponent = unit.get_node("HealthComponent")
        var box: Area3D = unit.get_node("HitboxComponent")
        var layer: int = box.collision_layer
        var pick: SelectComponent = unit.get_node("SelectComponent")
        var pick_layer: int = pick.collision_layer
        TestHelper.assert_true(pick_layer & (1 << 15) != 0, "pointer sees surface unit")
        TestHelper.assert_true(layer != 0 and _sh.is_cell_blocked(START), "surface presence")
        TestHelper.assert_eq(hp.take_damage(2), 2, "ordinary damage on surface")
        var shell: WeaponData = load("res://games/ts/weapons/90mm.tres")
        var hit: WeaponDetonation.Impact = WeaponDetonation.detonate(
            shell, tank, 10, null, unit.global_position
        )
        TestHelper.assert_true(hit.victim == unit and hit.damage > 0, "shell hits on surface")
        gun.set_target(unit)
        TestHelper.assert_eq(gun.get_target(), unit, "target acquired before dive")
        var mover: MovementController = _dig(unit)
        var cell: Vector2i = CellUtil.world_to_cell(unit.global_position)
        var miss: WeaponDetonation.Impact = WeaponDetonation.detonate(
            shell, tank, 10, null, unit.global_position
        )
        TestHelper.assert_true(miss.victim == null and miss.damage == 0, "shot above digger misses")
        TestHelper.assert_true(_sh.get_entries(cell).is_empty(), "absent from ground victims")
        TestHelper.assert_true(_sh.is_cell_free_for_unit_exit(cell), "units can pass overhead")
        TestHelper.assert_eq(box.collision_layer, 0, "no projectile hit")
        TestHelper.assert_eq(pick.collision_layer, 0, "pointer passes through digger")
        TestHelper.assert_true(not unit.is_in_group("drag_selectable"), "cannot box select")
        TestHelper.assert_eq(hp.take_damage(5), 0, "ordinary weapons cannot hit")
        gun._physics_process(DT)
        TestHelper.assert_eq(gun.get_target(), null, "existing lock lost")
        gun.set_target(unit)
        TestHelper.assert_eq(gun.get_target(), null, "cannot reacquire")
        TestHelper.assert_eq(
            (tank.get_node("HealthComponent") as HealthComponent).take_damage(1), 1, "surface tank"
        )
        _arrive(mover)
        TestHelper.assert_true(_sh.is_cell_blocked(DEST), "back in ground grid")
        TestHelper.assert_eq(box.collision_layer, layer, "projectile hitbox restored")
        TestHelper.assert_eq(pick.collision_layer, pick_layer, "click restored")
        TestHelper.assert_true(unit.is_in_group("drag_selectable"), "box select restored")
        TestHelper.assert_eq(hp.take_damage(2), 2, "damage restored")
        _finish()


func test_transport_keeps_passengers_until_surface() -> void:
    _setup()
    var unit: Node3D = _spawn(APC, START, 0)
    var hold: TransportComponent = unit.get_node("TransportComponent")
    var soldier: Node3D = _spawn("GDI_LIGHT_INFANTRY", START + Vector2i.UP, 0)
    TestHelper.assert_true(hold.board(soldier) and hold.can_unload(), "usable on surface")
    var mover: MovementController = _dig(unit)
    hold.execute_unload()
    TestHelper.assert_true(not hold.can_unload() and not soldier.is_inside_tree(), "kept inside")
    _arrive(mover)
    TestHelper.assert_true(hold.can_unload(), "unloading restored")
    hold.execute_unload()
    TestHelper.assert_true(soldier.is_inside_tree(), "passenger ejected")
    _finish()


func test_owner_and_deployed_sensors_see_a_marker_without_a_target() -> void:
    for side: String in ["GDI", "NOD"]:
        _setup()
        var local: int = _pm.get_local_player_id()
        var enemy: int = 1 if local == 0 else 0
        var unit: Node3D = _spawn(TONGUE, START, enemy)
        var mover: MovementController = _dig(unit)
        var pos: Vector2i = CellUtil.world_to_cell(unit.global_position)
        var stats: StatsComponent = unit.get_node("StatsComponent")
        TestHelper.assert_true(not DigComponent.show_marker(unit), "hidden from enemy")
        stats.player_id = local
        TestHelper.assert_true(DigComponent.show_marker(unit), "owner tracks own unit")
        stats.player_id = enemy
        var sensor: Node3D = _spawn(side + "_DEPLOYED_SENSOR_ARRAY", pos + Vector2i(0, 20), enemy)
        TestHelper.assert_true(not DigComponent.show_marker(unit), "foreign sensor cannot help")
        var observer: StatsComponent = sensor.get_node("StatsComponent")
        observer.player_id = local
        TestHelper.assert_true(DigComponent.show_marker(unit), "detected at sight boundary")
        TestHelper.assert_true(CombatComponent.is_out_of_play(unit), "still not a target")
        sensor.global_position = CellUtil.cell_to_world(pos + Vector2i(0, 21))
        TestHelper.assert_true(not DigComponent.show_marker(unit), "outside sensor range")
        _arrive(mover)
        TestHelper.assert_true(not DigComponent.show_marker(unit), "no marker above ground")
        _finish()


func test_dig_effects_are_available_for_both_transitions() -> void:
    _setup()
    var unit: Node3D = _spawn(APC, START, 0)
    var mover: MovementController = unit.get_node("MovementController")
    var data: Locomotor = mover.get_locomotor_data()
    TestHelper.assert_true(
        data.dig_fx != null and data.dig_fx.validate().is_empty(), "dirt particles"
    )
    var sound: AudioData = AudioManager.get_audio_data(data.dig_sound)
    TestHelper.assert_true(
        sound != null and ResourceLoader.exists(sound.path, "AudioStream"), "dig sound"
    )
    var events: Array[bool] = []
    mover.digging_started.connect(func(climbing: bool) -> void: events.append(climbing))
    _dig(unit)
    _arrive(mover)
    TestHelper.assert_eq(events, [false, true], "one effect per end of the journey")
    _finish()


func test_lagged_hover_does_not_keep_attack_cursor_when_unit_dives() -> void:
    _setup()
    var unit: Node3D = _spawn(APC, START, 1)
    var tank: Node3D = _spawn("NOD_TICK_TANK", START + Vector2i.DOWN * 3, 0)
    var selection: SelectComponent = tank.get_node("SelectComponent")
    var enemy: PlayerData = _pm.get_player_data(1)
    var team: int = enemy.team_id
    enemy.team_id = _pm.get_player_data(0).team_id + 1
    var sight: VisionComponent = tank.get_node("VisionComponent")
    sight._physics_process(DT)
    TestHelper.assert_true(ShroudSystem.is_cell_visible_to_local(START), "visible to attacker")
    SelectionManager.select_entity(selection)
    var force: Dictionary = {OrderResult.MOD_FORCE_ATTACK: true}
    var before: int = OrderSystem.get_cursor(unit, START, unit.global_position, force)
    var ground: int = OrderSystem.get_cursor(null, START, unit.global_position, {})
    TestHelper.assert_true(before != ground, "targeting differs from plain ground")
    var mover: MovementController = _dig(unit)
    var cell: Vector2i = CellUtil.world_to_cell(unit.global_position)
    TestHelper.assert_eq(
        OrderSystem.get_cursor(unit, cell, unit.global_position, force),
        OrderSystem.get_cursor(null, cell, unit.global_position, {}),
        "cached entity no longer resolves as an attack target"
    )
    SelectionManager.deselect_all()
    enemy.team_id = team
    _arrive(mover)
    _finish()
