extends Node

# The beam of laser weapons (issue #668). Colours, duration and width are those of the
# original RULES.INI, or odd values of the fixtures. Time is counted in logic ticks.

const FROM_CELL := Vector2i(50, 50)
const TO_CELL := Vector2i(56, 50)
const MUZZLE := Vector3(0, 3, -0.5)

var _ef: Node = null
var _ss: Node = null
var _ts: Node = null
var _root: Node3D = null
var _real_rules: GlobalRules = null
var _rules: GlobalRules = null


func _setup() -> void:
    _ts.init_grid(50, 50)
    _real_rules = _ef.get_global_rules() as GlobalRules
    _rules = GlobalRules.new()
    _rules.shroud_enabled = false
    _rules.fog_of_war = false
    var line := ProjectileData.new()
    line.id = "TEST_LINE"
    line.is_invisible = true
    line.targets_ground = true
    _rules.projectiles["TEST_LINE"] = line
    var shell := ProjectileData.new()
    shell.id = "TEST_SHELL"
    shell.targets_ground = true
    _rules.projectiles["TEST_SHELL"] = shell
    _ef.set_global_rules(_rules)
    _root = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_root)
    _drop_beams()


func _teardown() -> void:
    _drop_beams()
    _root.free()
    _ef.set_global_rules(_real_rules)
    MatchClock.set_paused(false)


func _drop_beams() -> void:
    if is_instance_valid(FxSystem._beams):
        FxSystem._beams.free()


func _beams() -> Array:
    return FxSystem._beams._live if is_instance_valid(FxSystem._beams) else []


## Number of beams that are drawn.
func _drawn() -> int:
    if not is_instance_valid(FxSystem._beams):
        return 0
    return FxSystem._beams.multimesh.visible_instance_count


func _ticks(count: int) -> void:
    for i in count:
        MatchClock._advance_one_tick()


func _laser(projectile: String, ticks: int = 15) -> WeaponData:
    var weapon := WeaponData.new()
    weapon.id = "TEST_LASER"
    weapon.damage = 30
    weapon.attack_range = 20.0
    weapon.projectile = projectile
    weapon.is_laser = true
    weapon.laser_inner_color = Color(1, 0, 0)
    weapon.laser_duration = ticks
    return weapon


func _shooter(weapon: WeaponData) -> CombatComponent:
    var data := EntityData.new()
    data.id = "TEST_TOWER"
    data.entity_type = EntityData.EntityType.VEHICLE
    data.art_data = ArtData.new()
    data.art_data.primary_fire_offset = MUZZLE
    data.weapons = [weapon] as Array[WeaponData]
    var entity := Node3D.new()
    var combat := CombatComponent.new()
    combat.name = "CombatComponent"
    entity.add_child(combat)
    _root.add_child(entity)
    entity.global_position = CellUtil.cell_to_world(FROM_CELL)
    combat.configure(data)
    combat._resolve_siblings()
    return combat


func _target(health_points: int = 1000, height: float = 2.4) -> Node3D:
    var target := Node3D.new()
    var health := HealthComponent.new()
    health.name = "HealthComponent"
    health.max_health = health_points
    health.current_health = health_points
    target.add_child(health)
    var hitbox := preload("res://scenes/components/HitboxComponent.tscn").instantiate()
    hitbox.name = "HitboxComponent"
    target.add_child(hitbox)
    hitbox.size = Vector3(1, height, 1)
    _root.add_child(target)
    target.global_position = CellUtil.cell_to_world(TO_CELL)
    return target


func _health(target: Node3D) -> int:
    return (target.get_node("HealthComponent") as HealthComponent).current_health


func _shoot(combat: CombatComponent, target: Node3D) -> void:
    combat.set_target(target, true)
    combat._fire_channel(combat._channels[0])


func test_shot_draws_a_beam_from_the_muzzle_to_the_middle_of_the_target() -> void:
    _setup()
    # An invisible projectile, as shipped, and a weapon without a projectile.
    for projectile: String in ["TEST_LINE", ""]:
        _drop_beams()
        var target := _target()
        _shoot(_shooter(_laser(projectile)), target)
        TestHelper.assert_eq(_health(target), 970, "the shot hits, projectile '%s'" % projectile)
        TestHelper.assert_eq(_drawn(), 1, "drawn in the frame of the shot")
        if _beams().size() == 1:
            TestHelper.assert_eq(
                _beams()[0].from, CellUtil.cell_to_world(FROM_CELL) + MUZZLE, "from the muzzle"
            )
            TestHelper.assert_eq(
                _beams()[0].to,
                CellUtil.cell_to_world(TO_CELL) + Vector3(0, 1.2, 0),
                "to the middle of the body"
            )
            var strip := BeamRenderer.strip_pose(_beams()[0])
            TestHelper.assert_eq(strip.origin, _beams()[0].from, "the strip begins there")
            TestHelper.assert_true(
                (strip * Vector3(0, 0, 1)).is_equal_approx(_beams()[0].to), "and ends there"
            )
            var core := BeamRenderer.strip_core(_beams()[0])
            TestHelper.assert_eq(core, Color(1, 0, 0, 1), "red, at full strength")
    _teardown()


func test_other_weapons_draw_no_beam() -> void:
    _setup()
    for projectile: String in ["TEST_LINE", "", "TEST_SHELL"]:
        var weapon := _laser(projectile)
        weapon.is_laser = false
        _shoot(_shooter(weapon), _target())
    TestHelper.assert_eq(_drawn(), 0, "no beam")
    _teardown()


func test_shot_at_the_ground_ends_on_the_ground() -> void:
    _setup()
    var combat := _shooter(_laser("TEST_LINE"))
    var ground := CellUtil.cell_to_world(TO_CELL)
    combat.set_ground_target(ground, true)
    combat._fire_channel(combat._channels[0])
    TestHelper.assert_eq(_beams().size(), 1, "one beam")
    if _beams().size() == 1:
        TestHelper.assert_eq(_beams()[0].to, ground, "ends at the ordered point")
    _teardown()


func test_beam_stays_when_the_target_dies_and_when_the_shooter_goes() -> void:
    _setup()
    var target := _target(10)
    var combat := _shooter(_laser("TEST_LINE"))
    _shoot(combat, target)
    TestHelper.assert_true(_health(target) <= 0, "the target dies from the shot")
    if is_instance_valid(target):
        target.free()
    combat.get_parent().free()
    _ticks(5)
    TestHelper.assert_eq(_drawn(), 1, "still drawn")
    if _beams().size() == 1:
        TestHelper.assert_eq(
            _beams()[0].to,
            CellUtil.cell_to_world(TO_CELL) + Vector3(0, 1.2, 0),
            "to where the target was"
        )
    _teardown()


func test_beam_fades_out_over_its_ticks() -> void:
    _setup()
    _shoot(_shooter(_laser("TEST_LINE", 15)), _target())
    var strength := 1.0
    for tick in 14:
        _ticks(1)
        TestHelper.assert_eq(_drawn(), 1, "drawn after %d ticks" % (tick + 1))
        if _beams().size() != 1:
            break
        var now := BeamRenderer.strip_core(_beams()[0]).a
        TestHelper.assert_true(now < strength, "weaker after %d ticks" % (tick + 1))
        strength = now
    _ticks(1)
    TestHelper.assert_eq(_drawn(), 0, "gone after 15 ticks")
    _teardown()


func test_beam_stops_with_the_clock() -> void:
    _setup()
    _shoot(_shooter(_laser("TEST_LINE", 15)), _target())
    MatchClock.set_paused(true)
    MatchClock._process(10.0)
    TestHelper.assert_eq(_drawn(), 1, "paused: still there")
    TestHelper.assert_eq(_beams()[0].ticks_left, 15, "and as strong as before")
    MatchClock.set_paused(false)
    MatchClock._process(1.0)
    TestHelper.assert_eq(_drawn(), 0, "goes on: gone within a second")
    _teardown()


## The original hides a beam only when both ends are in the fog.
func test_fog_hides_a_beam_only_when_both_ends_are_hidden() -> void:
    _setup()
    _shoot(_shooter(_laser("TEST_LINE", 100)), _target())
    TestHelper.assert_eq(_drawn(), 1, "drawn without fog")
    _rules.fog_of_war = true
    _rules.shroud_enabled = true
    var local := PlayerManager.get_local_player_id()
    _ticks(1)
    TestHelper.assert_eq(_drawn(), 0, "both ends hidden")
    for cell: Vector2i in [FROM_CELL, TO_CELL]:
        var key: int = _ss.register_revealer(local, cell, 2, 0.0, false)
        TestHelper.assert_true(_ss.is_cell_visible_to_local(cell), "one end is visible")
        _ticks(1)
        TestHelper.assert_eq(_drawn(), 1, "drawn as a whole")
        _ss.unregister_revealer(local, key)
        _ticks(1)
        TestHelper.assert_eq(_drawn(), 0, "hidden again")
    _teardown()


func test_many_beams_share_one_renderer_and_are_used_again() -> void:
    _setup()
    var combat := _shooter(_laser("TEST_LINE", 3))
    var target := _target(100000)
    for round_number in 4:
        for i in 70:
            _shoot(combat, target)
        TestHelper.assert_eq(_drawn(), 70, "all are drawn")
        _ticks(3)
        TestHelper.assert_eq(_drawn(), 0, "all are gone")
    TestHelper.assert_eq(FxSystem._beams._free.size(), 70, "no more beams than at one time")
    var renderers := _root.get_tree().root.find_children("Beams*", "BeamRenderer", true, false)
    TestHelper.assert_eq(renderers.size(), 1, "one renderer")
    _teardown()


## The world of the last match can still be there when the next one starts.
func test_beams_go_away_with_their_match() -> void:
    _setup()
    var weapon := _laser("TEST_LINE")
    var last := World.new()
    _root.add_child(last)
    FxSystem.play_laser(weapon, Vector3.ZERO, Vector3(5, 0, 0))
    var old := FxSystem._beams
    TestHelper.assert_true(last.is_ancestor_of(old), "beams belong to the match")
    var next := World.new()
    _root.add_child(next)
    FxSystem.play_laser(weapon, Vector3.ZERO, Vector3(5, 0, 0))
    TestHelper.assert_true(next.is_ancestor_of(FxSystem._beams), "the next match has its own")
    TestHelper.assert_eq(_drawn(), 1, "without the beams of the last one")
    last.free()
    TestHelper.assert_true(not is_instance_valid(old), "which are gone with it")
    _ticks(1)
    TestHelper.assert_eq(_drawn(), 1, "the new beam stays")
    next.free()
    TestHelper.assert_true(not is_instance_valid(FxSystem._beams), "back in the menu: none left")
    _teardown()


func test_look_comes_from_the_weapon() -> void:
    _setup()
    var combat := _shooter(_laser("TEST_LINE"))
    var target := _target()
    var weapon: WeaponData = combat.weapons[0]
    weapon.laser_inner_color = Color(0, 0, 1)
    _shoot(combat, target)
    weapon.laser_outer_color = Color(0, 1, 0)
    weapon.laser_outer_spread = Color(0.5, 0.5, 0.5)
    weapon.is_big_laser = true
    _shoot(combat, target)
    TestHelper.assert_eq(_beams().size(), 2, "two beams")
    if _beams().size() == 2:
        TestHelper.assert_eq(_beams()[0].core, Color(0, 0, 1), "core")
        TestHelper.assert_eq(_beams()[0].glow, Color(0, 0, 1), "black glow = colour of the core")
        TestHelper.assert_eq(_beams()[1].glow, Color(0, 1, 0), "own glow")
        TestHelper.assert_eq(_beams()[1].spread, Color(0.5, 0.5, 0.5), "flicker")
        var thin: Color = FxSystem._beams._strip_glow(_beams()[0])
        var thick: Color = FxSystem._beams._strip_glow(_beams()[1])
        # 34 and 44 leptons, 128 to a unit.
        TestHelper.assert_true(is_equal_approx(thin.a, 0.265625), "thin variant: %s" % thin.a)
        TestHelper.assert_true(is_equal_approx(thick.a, 0.34375), "thick variant: %s" % thick.a)
    _teardown()


func test_shipped_lasers_have_the_values_of_the_original() -> void:
    for case: Array in [["laserfire", true], ["laserfire2", false]]:
        var weapon := load("res://games/ts/weapons/%s.tres" % case[0]) as WeaponData
        TestHelper.assert_true(weapon.is_laser, "%s is a laser" % case[0])
        TestHelper.assert_eq(weapon.is_big_laser, case[1], "IsBigLaser")
        TestHelper.assert_eq(weapon.laser_inner_color, Color8(255, 0, 0), "LaserInnerColor")
        TestHelper.assert_eq(weapon.laser_outer_color, Color8(0, 0, 0), "LaserOuterColor")
        var spread := weapon.laser_outer_spread
        TestHelper.assert_eq(
            [spread.r8, spread.g8, spread.b8], [20, 40, 40], "LaserOuterSpread of %s" % case[0]
        )
        TestHelper.assert_eq(weapon.laser_duration, 15, "LaserDuration")
        TestHelper.assert_eq(weapon.validate(), PackedStringArray(), "valid")
