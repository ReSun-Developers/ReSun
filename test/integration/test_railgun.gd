extends Node

# Railguns (issue #672): everybody on the line takes the ambient damage once. The expected
# values are AmbientDamage times Verses of the original RULES.INI: 200 x 200/175/160/100/25 %
# for the Mammoth Mk. II, 150 x 100/130/150/110/5 % for the Ghost Stalker.

const FROM := Vector2i(50, 50)
const TO := Vector2i(54, 50)
const HEALTH := 5000

var _ef: Node = null
var _ts: Node = null
var _sh: Node = null
var _root: Node3D = null


func _setup() -> void:
    _ts.init_grid(50, 50)
    _root = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_root)
    _drop_beams()


func _teardown() -> void:
    _drop_beams()
    _root.free()
    _sh.rebuild()


func _drop_beams() -> void:
    if is_instance_valid(FxSystem._beams):
        FxSystem._beams.free()


func _ticks(count: int) -> void:
    for i in count:
        MatchClock._advance_one_tick()


func _weapon(id: String) -> WeaponData:
    return load("res://games/ts/weapons/%s.tres" % id) as WeaponData


func _unit(cell: Vector2i, player: int, armor: String = "heavy", offset := Vector3.ZERO) -> Node3D:
    return _put(EntityData.EntityType.VEHICLE, cell, player, armor, offset)


func _put(
    type: int, cell: Vector2i, player: int, armor: String, offset := Vector3.ZERO, wall := false
) -> Node3D:
    var data := EntityData.new()
    data.id = "TEST_THING"
    data.entity_type = type
    data.armor = armor
    data.is_wall = wall
    var entity := Node3D.new()
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.configure(data)
    stats.player_id = player
    entity.add_child(stats)
    var health := HealthComponent.new()
    health.name = "HealthComponent"
    health.max_health = HEALTH
    health.current_health = HEALTH
    entity.add_child(health)
    entity.add_to_group("entities")
    _root.add_child(entity)
    entity.global_position = CellUtil.cell_to_world(cell) + offset
    return entity


func _shooter(weapon: WeaponData, offset := Vector3.ZERO) -> CombatComponent:
    var data := EntityData.new()
    data.id = "TEST_RAILGUN"
    data.weapons = [weapon] as Array[WeaponData]
    data.art_data = ArtData.new()
    data.art_data.primary_fire_offset = Vector3(0, 1, 0)
    var entity := _unit(FROM, 0, "heavy", offset)
    var combat := CombatComponent.new()
    combat.name = "CombatComponent"
    entity.add_child(combat)
    combat.configure(data)
    combat._resolve_siblings()
    return combat


func _fire(combat: CombatComponent, target: Node3D) -> void:
    _sh.rebuild()
    combat.set_target(target, true)
    combat._fire_channel(combat._channels[0])


func _taken(entity: Node3D) -> int:
    return HEALTH - (entity.get_node("HealthComponent") as HealthComponent).current_health


func test_target_takes_the_ambient_damage_once_by_its_armor() -> void:
    _setup()
    var expected := {
        "mechrailgun": {"none": 400, "wood": 350, "light": 320, "heavy": 200, "concrete": 50},
        "ltrail": {"none": 150, "wood": 195, "light": 225, "heavy": 165, "concrete": 8},
    }
    for id: String in expected:
        for armor: String in expected[id]:
            var combat := _shooter(_weapon(id))
            var target := _unit(TO, 1, armor)
            _fire(combat, target)
            TestHelper.assert_eq(_taken(target), expected[id][armor], "%s on %s" % [id, armor])
            target.free()
            combat.get_parent().free()
    _teardown()


func test_everybody_on_the_line_is_hit_friend_and_foe_but_not_the_shooter() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    var next_to_shooter := _unit(FROM, 1, "heavy", Vector3(0.5, 0, 0))
    var enemy := _unit(Vector2i(51, 50), 1, "light")
    var own := _unit(Vector2i(52, 50), 0)
    var second_in_cell := _put(EntityData.EntityType.INFANTRY, Vector2i(52, 50), 1, "none")
    var beside := _unit(Vector2i(52, 51), 1)
    var target := _unit(TO, 1)
    var behind := _unit(TO + Vector2i.RIGHT, 1)
    _fire(combat, target)
    TestHelper.assert_eq(_taken(target), 200, "target")
    TestHelper.assert_eq(_taken(enemy), 320, "enemy in front of it, by its own armor")
    TestHelper.assert_eq(_taken(own), 200, "own unit")
    TestHelper.assert_eq(_taken(second_in_cell), 400, "everybody in a cell")
    TestHelper.assert_eq(_taken(beside), 0, "the cell beside the line")
    TestHelper.assert_eq(_taken(behind), 0, "the line ends at the target")
    TestHelper.assert_eq(_taken(combat.get_parent() as Node3D), 0, "the shooter")
    TestHelper.assert_eq(_taken(next_to_shooter), 0, "the cell of the muzzle is left out")
    _teardown()


## Half a cell (128 leptons, 1 unit) to each side, within the cells that the line crosses.
func test_line_is_half_a_cell_wide_to_each_side() -> void:
    _setup()
    var aside := Vector3(0, 0, 0.8)
    var combat := _shooter(_weapon("mechrailgun"), aside)
    var near := _unit(Vector2i(52, 50), 1, "heavy", Vector3(0, 0, -0.1))
    var far := _unit(Vector2i(52, 50), 1, "heavy", Vector3(0, 0, -0.3))
    var target := _unit(TO, 1, "heavy", aside)
    _fire(combat, target)
    TestHelper.assert_eq(_taken(target), 200, "the shot hits")
    TestHelper.assert_eq(_taken(near), 200, "0.9 beside the line")
    TestHelper.assert_eq(_taken(far), 0, "1.1 beside the line, same cell")
    _teardown()


func test_slanted_line_hits_what_stands_on_it() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    # From (50, 50) to (56, 53): through the middle of (52, 51) and (54, 52).
    var on_line: Array[Node3D] = [_unit(Vector2i(52, 51), 1), _unit(Vector2i(54, 52), 0)]
    var off_line := _unit(Vector2i(52, 53), 1)
    var target := _unit(Vector2i(56, 53), 1)
    _fire(combat, target)
    for unit in on_line:
        TestHelper.assert_eq(_taken(unit), 200, "on the line")
    TestHelper.assert_eq(_taken(target), 200, "target")
    TestHelper.assert_eq(_taken(off_line), 0, "off the line")
    _teardown()


func test_structures_are_hit_in_any_of_their_cells_and_walls_are_not() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    # Three by three cells round (52, 51): the line only crosses its edge.
    var building := _put(EntityData.EntityType.BUILDING, Vector2i(52, 51), 0, "wood")
    var cells: Array[Vector2i] = []
    for x in 3:
        for z in 3:
            cells.append(Vector2i(51 + x, 50 + z))
    _sh.register_building_cells(cells, building)
    var target := _unit(Vector2i(56, 50), 1)
    var wall := _put(
        EntityData.EntityType.BUILDING, Vector2i(55, 50), 0, "concrete", Vector3.ZERO, true
    )
    _fire(combat, target)
    TestHelper.assert_eq(_taken(target), 200, "the shot goes on to the target")
    TestHelper.assert_eq(_taken(building), 350, "own structure, once")
    TestHelper.assert_eq(_taken(wall), 0, "a wall on the way")
    _fire(combat, wall)
    TestHelper.assert_eq(_taken(wall), 50, "a wall that is the target")
    _sh.unregister_building_cells(cells)
    _teardown()


func test_who_is_far_above_or_below_the_line_is_not_hit() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    var on_bridge := _unit(Vector2i(51, 50), 1, "heavy", Vector3(0, 3.26, 0))
    var on_ground := _unit(Vector2i(52, 50), 1)
    var target := _unit(TO, 1)
    _fire(combat, target)
    TestHelper.assert_eq(_taken(on_ground), 200, "on the ground")
    TestHelper.assert_eq(_taken(on_bridge), 0, "on a high bridge over the line")
    var deck := Vector3(0, 3.26, 0)
    var on_deck := _unit(Vector2i(56, 52), 1, "heavy", deck)
    # The same line, one storey higher.
    (combat.get_parent() as Node3D).global_position = (
        CellUtil.cell_to_world(Vector2i(50, 52)) + deck
    )
    var under_line := _unit(Vector2i(53, 52), 1)
    _fire(combat, on_deck)
    TestHelper.assert_eq(_taken(on_deck), 200, "from deck to deck")
    TestHelper.assert_eq(_taken(under_line), 0, "below the deck")
    _teardown()


func test_who_digs_below_the_line_is_not_hit() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    var digger := _unit(Vector2i(52, 50), 1)
    var mover := MovementController.new()
    mover.name = "MovementController"
    digger.add_child(mover)
    mover.set_physics_process(false)
    var target := _unit(TO, 1)
    _fire(combat, target)
    TestHelper.assert_eq(_taken(digger), 200, "on the surface")
    mover._is_subterranean = true
    mover._hybrid_active = true
    mover._state = MovementController.State.MOVING
    TestHelper.assert_true(mover.is_underground(), "fixture: it digs")
    _fire(combat, target)
    TestHelper.assert_eq(_taken(target), 400, "the second shot hits as well")
    TestHelper.assert_eq(_taken(digger), 200, "but not below the ground")
    _teardown()


func _raise(cell: Vector2i, height: int) -> void:
    for corner: Vector2i in [Vector2i.ZERO, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.ONE]:
        _ts._set_vertex_no_cascade(cell.x + corner.x, cell.y + corner.y, height)
    _ts.invalidate_height_snapshot()


## The original leaves out everybody then, also those before the hill.
func test_rising_ground_stops_the_shot_without_damage() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    var before := _unit(Vector2i(51, 50), 1)
    var target := _unit(Vector2i(56, 50), 1)
    _raise(Vector2i(53, 50), 4)
    _fire(combat, target)
    TestHelper.assert_eq([_taken(before), _taken(target)], [0, 0], "behind a hill")
    var end: Vector3 = FxSystem._beams._live[0].to
    TestHelper.assert_eq(
        CellUtil.world_to_cell(end).x in [52, 53], true, "the line ends at the hill: %s" % end
    )
    _raise(Vector2i(53, 50), 0)
    _fire(combat, target)
    TestHelper.assert_eq([_taken(before), _taken(target)], [200, 200], "without the hill")
    _teardown()


func test_ground_shot_hits_who_stands_on_the_way_and_at_the_end() -> void:
    _setup()
    var combat := _shooter(_weapon("ltrail"))
    var on_way := _unit(Vector2i(52, 50), 0)
    var at_end := _unit(TO, 1)
    _sh.rebuild()
    combat.set_ground_target(CellUtil.cell_to_world(TO), true)
    combat._fire_channel(combat._channels[0])
    TestHelper.assert_eq([_taken(on_way), _taken(at_end)], [165, 165], "both")
    _teardown()


## `queue_free` and `free` both happen to units that die.
func test_victims_that_die_do_not_spare_the_others_and_are_credited() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    var first := _unit(Vector2i(51, 50), 1)
    var second := _unit(Vector2i(52, 50), 1)
    var target := _unit(TO, 1)
    var killers: Array = []
    for unit: Node3D in [first, target]:
        var health := unit.get_node("HealthComponent") as HealthComponent
        health.current_health = 10
        health.killed.connect(func(killer: Node3D) -> void: killers.append(killer))
    # The first one takes the second with it.
    var last_words := func() -> void: second.free()
    (first.get_node("HealthComponent") as HealthComponent).health_zero.connect(last_words)
    var last := _unit(Vector2i(53, 50), 1)
    _fire(combat, target)
    var shooter := combat.get_parent() as Node3D
    TestHelper.assert_eq(killers, [shooter, shooter], "both kills go to the shooter")
    TestHelper.assert_true(not is_instance_valid(second), "one was gone before its turn")
    TestHelper.assert_eq(_taken(last), 200, "the one between them is hit")
    TestHelper.assert_true(not combat.is_engaged(), "the engagement is over")
    _teardown()


## A passenger is not in the tree and has no place. The shots went to the middle of the map.
func test_target_that_boards_a_transport_is_let_go() -> void:
    _setup()
    var middle := CellUtil.world_to_cell(Vector3.ZERO)
    var combat := _shooter(_weapon("ltrail"))
    (combat.get_parent() as Node3D).global_position = CellUtil.cell_to_world(
        middle + Vector2i(4, 0)
    )
    var own := _unit(middle, 0)
    var target := _unit(middle + Vector2i(8, 0), 1)
    _sh.rebuild()
    combat.set_target(target, true)
    combat._physics_process(1.0 / 30.0)
    TestHelper.assert_eq(_taken(target), 165, "it is shot at first")
    _root.remove_child(target)
    _sh.rebuild()
    for i in 200:
        combat._physics_process(1.0 / 30.0)
    TestHelper.assert_eq(_taken(own), 0, "nobody else is shot at instead")
    TestHelper.assert_eq(_taken(target), 165, "and it is safe aboard")
    TestHelper.assert_true(not combat.is_engaged(), "the engagement is over")
    target.free()
    _teardown()


## Maps are lit by structures that nobody sees. With their strength of 1 the first shot
## across one turned its light off.
func test_shot_across_an_invisible_light_does_not_put_it_out() -> void:
    _setup()
    for id: String in _ef._entity_cache:
        if not id.begins_with("CIV_INVISIBLE_") and not id.begins_with("CIV_NEGATIVE_"):
            continue
        var lamp: Node3D = _ef.spawn(
            id,
            {
                "world_pos": CellUtil.cell_to_world(Vector2i(52, 50)),
                "player_id": -1,
                "parent": _root
            }
        )
        var combat := _shooter(_weapon("mechrailgun"))
        var target := _unit(TO, 1)
        _fire(combat, target)
        TestHelper.assert_eq(_taken(target), 200, "the shot hits")
        var health := lamp.get_node("HealthComponent") as HealthComponent
        TestHelper.assert_true(health.current_health > 0, "%s is still there" % id)
        for node: Node in [lamp, target, combat.get_parent()]:
            node.free()
    _teardown()


func test_rank_of_the_shooter_raises_the_damage() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    combat.get_parent().get_node("StatsComponent").set_experience(StatsComponent.VETERAN_EXPERIENCE)
    var on_way := _unit(Vector2i(52, 50), 0)
    var target := _unit(TO, 1)
    _fire(combat, target)
    # VeteranCombat=.25
    TestHelper.assert_eq([_taken(on_way), _taken(target)], [250, 250], "a quarter more")
    _teardown()


## ROF is 60, but the original waits for the trail, which lives about 80 ticks.
func test_next_shot_waits_for_the_trail_whatever_the_rank() -> void:
    _setup()
    for rank: float in [0.0, StatsComponent.ELITE_EXPERIENCE]:
        var combat := _shooter(_weapon("ltrail"))
        combat.get_parent().get_node("StatsComponent").set_experience(rank)
        var target := _unit(TO, 1)
        (target.get_node("HealthComponent") as HealthComponent).max_health = 60000
        (target.get_node("HealthComponent") as HealthComponent).current_health = 60000
        _sh.rebuild()
        var shots: Array[int] = []
        combat.weapon_fired.connect(func(_w: WeaponData, _t: Node3D) -> void: shots.append(0))
        combat.set_target(target, true)
        for i in 235:
            combat._physics_process(1.0 / 30.0)
        TestHelper.assert_eq(shots.size(), 3, "at 0, 80 and 160 of 235 ticks")
        target.free()
        combat.get_parent().free()
    _teardown()


func test_shot_draws_a_short_core_and_a_spiral_that_stays() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    var target := _unit(TO, 1)
    _fire(combat, target)
    var live: Array = FxSystem._beams._live
    TestHelper.assert_eq(live.size(), 2, "core and spiral")
    for beam: BeamRenderer.Beam in live:
        TestHelper.assert_eq(
            beam.from, CellUtil.cell_to_world(FROM) + Vector3(0, 1, 0), "from the muzzle"
        )
        TestHelper.assert_eq(beam.to, CellUtil.cell_to_world(TO), "to the target")
    target.free()
    combat.get_parent().free()
    _ticks(9)
    TestHelper.assert_eq(FxSystem._beams.live_count(), 2, "both are there for 9 ticks")
    _ticks(1)
    TestHelper.assert_eq(FxSystem._beams.live_count(), 1, "the core is gone after 10")
    _ticks(69)
    TestHelper.assert_eq(FxSystem._beams.live_count(), 1, "the spiral stays")
    _ticks(1)
    TestHelper.assert_eq(FxSystem._beams.live_count(), 0, "and is gone after 80")
    # A record of a spiral that is used again for a laser has nothing left of it.
    FxSystem._beams.add(Vector3.ZERO, Vector3.ONE, Color.RED, Color.RED, Color.BLACK, 0.2, 5)
    FxSystem._beams.add(Vector3.ZERO, Vector3.ONE, Color.RED, Color.RED, Color.BLACK, 0.2, 5)
    for beam: BeamRenderer.Beam in FxSystem._beams._live:
        TestHelper.assert_eq(BeamRenderer.strip_pose(beam).basis.y, Vector3.ZERO, "no spiral")
    _teardown()


## Burst=1: one shot per attack. The two rails take turns.
func test_mammoth_mk2_fires_one_rail_per_attack() -> void:
    _setup()
    var mammoth: Node3D = _ef.spawn(
        "GDI_MAMMOTH_MK2",
        {"world_pos": CellUtil.cell_to_world(FROM), "player_id": 0, "parent": _root}
    )
    mammoth.rotation.y = -PI / 2
    var combat := mammoth.get_node("CombatComponent") as CombatComponent
    var channel: CombatComponent.FireChannel = null
    for candidate: CombatComponent.FireChannel in combat._channels:
        if candidate.weapon.is_railgun:
            channel = candidate
    TestHelper.assert_true(channel != null, "it has a railgun")
    combat._resolve_siblings()
    var target := _unit(TO, 1)
    _sh.rebuild()
    combat.set_target(target, true)
    var sides: Array[float] = []
    for shot in 3:
        _drop_beams()
        combat._fire_channel(channel)
        TestHelper.assert_eq(_taken(target), 200 * (shot + 1), "200 with each attack")
        sides.append(signf(FxSystem._beams._live[0].from.z - mammoth.global_position.z))
    TestHelper.assert_true(sides[0] != 0.0, "from a rail, not from the middle")
    TestHelper.assert_eq(sides[0], sides[2], "the first rail again")
    TestHelper.assert_eq(sides[0], -sides[1], "the other one in between")
    _teardown()


func test_shipped_railguns_have_the_values_of_the_original() -> void:
    for case: Array in [
        ["mechrailgun", 200, 8.0, Color8(25, 20, 255), Color8(25, 70, 205), 15.0, 0.03],
        ["ltrail", 150, 6.0, Color8(255, 128, 0), Color8(200, 200, 200), 6.0, 0.035],
    ]:
        var weapon := _weapon(case[0])
        TestHelper.assert_true(weapon.is_railgun, "IsRailgun of %s" % case[0])
        TestHelper.assert_eq(
            [weapon.damage, weapon.ambient_damage, weapon.attack_range, weapon.rate_of_fire],
            [0, case[1], case[2], 60.0],
            "Damage, AmbientDamage, Range, ROF"
        )
        TestHelper.assert_eq(weapon.rail_core_color.to_rgba32(), case[3].to_rgba32(), "LaserColor")
        TestHelper.assert_eq(
            weapon.rail_spiral_color.to_rgba32(), case[4].to_rgba32(), "first of ColorList"
        )
        TestHelper.assert_eq(
            weapon.rail_spiral_fade_color.to_rgba32(), Color8(150, 150, 150).to_rgba32(), "last"
        )
        # 128 leptons to a unit.
        TestHelper.assert_true(
            absf(weapon.rail_spiral_radius - case[5] / 128.0) < 0.0001, "SpiralRadius"
        )
        TestHelper.assert_true(
            absf(weapon.rail_spiral_turn - case[6] * 128.0) < 0.0001, "SpiralDeltaPerCoord"
        )
        TestHelper.assert_eq(weapon.validate(), PackedStringArray(), "valid")
