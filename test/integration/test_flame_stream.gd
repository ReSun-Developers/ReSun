extends "res://test/integration/along_the_way_fixture.gd"

# Flame weapons (issue #672). Values of the original: a flame leaves the nozzle every 4 of
# 30 ticks, so 8 in all; it flies 28 leptons per tick and does Damage 2 by Verses
# 600/148/59/6/2 % every third tick to everybody in its cell. That is 12, 3, 1, 1 and 1 (at
# least 1). A cell is 256 leptons, 9.1 ticks, so each flame hurts three times in a cell that
# it crosses.

const NEAR := Vector2i(53, 50)


func _tongue() -> CombatComponent:
    return _shooter(_weapon("fireballlauncher"))


func _streams() -> Array[Node]:
    return _root.get_children().filter(
        func(node: Node) -> bool: return node is FlameStream and not node.is_queued_for_deletion()
    )


func test_flames_hurt_by_armor() -> void:
    _setup()
    var expected := {"none": 12, "wood": 3, "light": 1, "heavy": 1, "concrete": 1}
    for armor: String in expected:
        var combat := _tongue()
        var on_way := _unit(Vector2i(52, 50), 1, armor)
        var target := _unit(NEAR, 1, armor)
        _fire(combat, target)
        TestHelper.assert_eq(_taken(target), 0, "the shot itself does nothing")
        _ticks(120)
        # Three or four hits of each flame on the way. In the cell of the target every other
        # flame is so old that it hurts only twice.
        for case: Array in [[on_way, 24, 32], [target, 20, 28]]:
            var taken := _taken(case[0])
            TestHelper.assert_eq(taken % expected[armor], 0, "whole hits on %s" % armor)
            var hits: int = taken / expected[armor]
            TestHelper.assert_true(
                hits >= case[1] and hits <= case[2], "%d hits on %s" % [hits, armor]
            )
            case[0].free()
        TestHelper.assert_eq(_streams().size(), 0, "the fire is out")
        combat.get_parent().free()
    _teardown()


## Three hits of a flame in the first cell, then it is in the next one.
func test_first_flame_arrives_after_its_flight() -> void:
    _setup()
    var combat := _tongue()
    var target := _unit(NEAR, 1, "none")
    _fire(combat, target)
    # The near edge of the cell is 2.5 cells = 640 leptons away, 22.9 ticks.
    _ticks(22)
    TestHelper.assert_eq(_taken(target), 0, "not there yet")
    _ticks(3)
    TestHelper.assert_eq(_taken(target), 12, "one hit within the next 3 ticks")
    _teardown()


func test_everybody_in_the_fire_is_hurt_but_not_the_shooter() -> void:
    _setup()
    var combat := _tongue()
    # A level way, on which the flames do not end at the ground.
    combat._art_data.primary_fire_offset = Vector3.ZERO
    var own := _unit(Vector2i(51, 50), 0, "none")
    var infantry := _put(EntityData.EntityType.INFANTRY, Vector2i(51, 50), 1, "none")
    var beside := _unit(Vector2i(52, 51), 1, "none")
    var wall := _put(
        EntityData.EntityType.BUILDING, Vector2i(52, 50), 1, "concrete", Vector3.ZERO, true
    )
    var target := _unit(NEAR, 1, "none")
    var behind := _unit(NEAR + Vector2i.RIGHT, 1, "none")
    # Flight time 27.4 ticks: stages of 2 or 3 ticks, and the 14th ends after at most 41
    # ticks, 4.5 cells from the nozzle.
    var far_behind := _unit(NEAR + Vector2i(2, 0), 1, "none")
    _fire(combat, target)
    _ticks(120)
    TestHelper.assert_true(_taken(own) >= 24 * 12, "own unit")
    TestHelper.assert_eq(_taken(infantry), _taken(own), "everybody in a cell")
    TestHelper.assert_true(_taken(target) >= 20 * 12, "target")
    TestHelper.assert_true(_taken(behind) > 0, "the flames go on behind it")
    TestHelper.assert_eq(_taken(far_behind), 0, "where they only burn out")
    TestHelper.assert_eq(_taken(beside), 0, "beside the fire")
    TestHelper.assert_eq(_taken(wall), 0, "a wall on the way")
    TestHelper.assert_eq(_taken(combat.get_parent() as Node3D), 0, "shooter")
    _fire(combat, wall)
    _ticks(120)
    TestHelper.assert_true(_taken(wall) > 0, "a wall that is the target")
    _teardown()


func test_own_kind_is_immune() -> void:
    _setup()
    var combat := _tongue()
    var kin: Array[Node3D] = [
        combat.get_parent() as Node3D, _unit(Vector2i(52, 50), 0), _unit(Vector2i(51, 50), 1)
    ]
    for unit in kin:
        var stats := unit.get_node("StatsComponent") as StatsComponent
        stats.id = "TEST_TONGUE"
        stats.type_immune = true
    _fire(combat, _unit(NEAR, 1))
    _ticks(120)
    TestHelper.assert_eq(_taken(kin[1]), 0, "of the same player")
    TestHelper.assert_true(_taken(kin[2]) > 0, "of another player")
    _teardown()


func test_flames_in_the_air_go_on_without_shooter_and_target() -> void:
    _setup()
    for shooter_dies: bool in [true, false]:
        var combat := _tongue()
        var shooter := combat.get_parent() as Node3D
        var on_way := _unit(Vector2i(52, 50), 1, "none")
        var target := _unit(NEAR, 1, "none")
        _fire(combat, target)
        # Flames left at ticks 1, 5 and 9; the first has not reached the cell on the way.
        _ticks(10)
        TestHelper.assert_eq(_taken(on_way), 0, "nothing yet")
        if shooter_dies:
            shooter.free()
        else:
            target.free()
        _ticks(110)
        var hits := _taken(on_way) / 12
        if shooter_dies:
            TestHelper.assert_true(hits >= 9 and hits <= 12, "three flames: %d hits" % hits)
        else:
            TestHelper.assert_true(hits >= 24, "the stream does not need its target: %d" % hits)
        TestHelper.assert_eq(_streams().size(), 0, "the fire is out")
        for unit: Variant in [shooter, target, on_way]:
            if is_instance_valid(unit):
                unit.free()
    _teardown()


func test_stream_ends_when_the_shooter_drives_away() -> void:
    _setup()
    var combat := _tongue()
    var mover := MovementController.new()
    mover.name = "MovementController"
    combat.get_parent().add_child(mover)
    mover.set_physics_process(false)
    var on_way := _unit(Vector2i(52, 50), 1, "none")
    _fire(combat, _unit(NEAR, 1))
    _ticks(10)
    mover._state = MovementController.State.MOVING
    _ticks(110)
    var hits := _taken(on_way) / 12
    TestHelper.assert_true(hits >= 9 and hits <= 12, "three flames only: %d hits" % hits)
    _teardown()


## Aboard a transport the target has no place, and the fire turned to the middle of the map.
func test_fire_does_not_follow_who_is_taken_out_of_play() -> void:
    for way: String in ["target boards", "target is lifted"]:
        _setup()
        var middle := CellUtil.world_to_cell(Vector3.ZERO)
        var combat := _tongue()
        # The middle of the map lies to the side of the fire.
        (combat.get_parent() as Node3D).global_position = CellUtil.cell_to_world(
            middle + Vector2i(-2, 2)
        )
        var own := _unit(middle, 0, "none")
        var target := _unit(middle + Vector2i(1, 2), 1, "none")
        var behind := _unit(middle + Vector2i(2, 2), 1, "none")
        _fire(combat, target)
        _ticks(6)
        if way == "target boards":
            _root.remove_child(target)
        else:
            target.set_meta(CarryallComponent.CARRIED_META, true)
            target.global_position += Vector3.UP * 20.0
        _sh.rebuild()
        _ticks(114)
        TestHelper.assert_eq(_taken(own), 0, "%s: nobody in the middle is burnt" % way)
        # Two flames had left before. All eight go to where the target was.
        TestHelper.assert_true(
            _taken(behind) > 2 * 4 * 12, "%s: %d behind it" % [way, _taken(behind)]
        )
        target.free()
        _teardown()


func test_stream_ends_when_the_shooter_is_lifted() -> void:
    _setup()
    var combat := _tongue()
    var on_way := _unit(Vector2i(52, 50), 1, "none")
    _fire(combat, _unit(NEAR, 1))
    _ticks(10)
    combat.get_parent().set_meta(CarryallComponent.CARRIED_META, true)
    _ticks(110)
    var hits := _taken(on_way) / 12
    TestHelper.assert_true(hits >= 9 and hits <= 12, "three flames only: %d hits" % hits)
    _teardown()


func test_fire_follows_the_target_with_new_flames() -> void:
    _setup()
    var combat := _tongue()
    var target := _unit(NEAR, 1, "none")
    var new_way := _unit(Vector2i(52, 52), 1, "none")
    _fire(combat, target)
    _ticks(4)
    target.global_position = CellUtil.cell_to_world(Vector2i(53, 53))
    _sh.rebuild()
    _ticks(116)
    TestHelper.assert_true(_taken(target) > 0, "it is hurt where it went")
    TestHelper.assert_true(_taken(new_way) > 0, "with those on the new way")
    _teardown()


## 48 leptons to both sides, a turn in 50 ticks: the flames of two shots go to both sides.
func test_fire_sways() -> void:
    _setup()
    var combat := _tongue()
    var target := _unit(TO, 1)
    var way := target.global_position - (combat.get_parent() as Node3D).global_position
    var aside: Array[float] = []
    for shot in 2:
        _fire(combat, target)
        _ticks(29)
        var stream := _streams()[-1] as FlameStream
        TestHelper.assert_eq(stream._flames.size(), 8, "fixture: all flames fly")
        for flame: FlameStream.Flame in stream._flames:
            # Where it would pass the target.
            aside.append(flame.step.z / flame.step.x * way.x)
        _ticks(100)
    TestHelper.assert_true(aside.max() > 0.2 and aside.min() < -0.2, "both sides: %s" % [aside])
    var widest := 48.0 / 128.0 + 0.001
    TestHelper.assert_true(aside.max() < widest and aside.min() > -widest, "not farther")
    _teardown()


func test_rising_ground_stops_the_flames() -> void:
    _setup()
    var combat := _tongue()
    var before := _unit(Vector2i(51, 50), 1, "none")
    var target := _unit(TO, 1, "none")
    for corner: Vector2i in [
        Vector2i(53, 50), Vector2i(54, 50), Vector2i(53, 51), Vector2i(54, 51)
    ]:
        _ts._set_vertex_no_cascade(corner.x, corner.y, 4)
    _ts.invalidate_height_snapshot()
    _fire(combat, target)
    _ticks(120)
    TestHelper.assert_true(_taken(before) > 0, "before the hill")
    TestHelper.assert_eq(_taken(target), 0, "behind it")
    _teardown()


func test_kills_are_credited() -> void:
    _setup()
    var combat := _tongue()
    var target := _unit(NEAR, 1, "none")
    var health := target.get_node("HealthComponent") as HealthComponent
    health.current_health = 20
    var killers: Array = []
    health.killed.connect(func(killer: Node3D) -> void: killers.append(killer))
    _fire(combat, target)
    _ticks(120)
    TestHelper.assert_eq(killers, [combat.get_parent()], "one kill, for the shooter")
    _teardown()


func test_rank_changes_neither_damage_nor_rate_of_fire() -> void:
    _setup()
    var taken: Array[int] = []
    for rank: float in [0.0, StatsComponent.ELITE_EXPERIENCE]:
        var combat := _tongue()
        combat.get_parent().get_node("StatsComponent").set_experience(rank)
        var target := _unit(NEAR, 1)
        _sh.rebuild()
        var shots: Array[int] = []
        combat.weapon_fired.connect(func(_w: WeaponData, _t: Node3D) -> void: shots.append(0))
        combat.set_target(target, true)
        for i in 145:
            combat._physics_process(1.0 / 30.0)
            _ticks(1)
        TestHelper.assert_eq(shots.size(), 3, "at 0, 50 and 100 of 145 ticks")
        taken.append(_taken(target))
        target.free()
        combat.get_parent().free()
        _ticks(100)
    TestHelper.assert_true(taken[0] > 0, "it is hurt")
    TestHelper.assert_true(absi(taken[0] - taken[1]) <= 3, "the same with a rank: %s" % [taken])
    _teardown()


func test_fire_is_drawn_from_the_nozzle_to_the_first_flame() -> void:
    _setup()
    var combat := _tongue()
    _fire(combat, _unit(NEAR, 1))
    var nozzle := CellUtil.cell_to_world(FROM) + Vector3(0, 1, 0)
    _ticks(20)
    var strip: BeamRenderer.Beam = FxSystem._beams._live[0]
    var way := strip.from.distance_to(strip.to)
    TestHelper.assert_eq(strip.from, nozzle, "from the nozzle")
    TestHelper.assert_eq(strip.tail, 0.0, "while flames leave it")
    TestHelper.assert_true(
        absf(strip.head * way - 20 * 28.0 / 128.0) < 0.05, "20 ticks of flight: %s" % strip.head
    )
    _ticks(20)
    TestHelper.assert_true(strip.tail > 0.0, "then it leaves the nozzle")
    TestHelper.assert_true(strip.tail < strip.head, "and is shorter")
    _ticks(80)
    TestHelper.assert_eq(FxSystem._beams.live_count(), 0, "nothing left to see")
    _teardown()


func test_shipped_values_are_those_of_the_original() -> void:
    var weapon := _weapon("fireballlauncher")
    TestHelper.assert_true(weapon.use_fire_particles, "UseFireParticles")
    TestHelper.assert_eq(
        [weapon.damage, weapon.ambient_damage, weapon.attack_range, weapon.rate_of_fire],
        [0, 2, 4.25, 50.0],
        "Damage, AmbientDamage, Range, ROF"
    )
    TestHelper.assert_eq(weapon.burst, 2, "Burst")
