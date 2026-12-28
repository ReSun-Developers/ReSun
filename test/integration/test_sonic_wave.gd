extends "res://test/integration/along_the_way_fixture.gd"

# Sonic weapons (issue #672): a wave does the ambient damage in every tick to everybody
# below it. Values of the original: AmbientDamage 3, Verses 100/100/100/80/60 %. The wave
# takes 20 ticks to reach the target, fades out during the last 20 of its 100, and so lies
# on a target at its range of 6 cells for about 81 ticks. There a heavy vehicle takes
# 3 x 80 % = 2.4, so 2 per tick.

const FAR := Vector2i(56, 50)
const HITS_AT_THE_END := 81
## The original draws the wave 200 leptons wide and ends it 50 above the target. A cell has
## 256 leptons and 2 world units.
const WIDTH := 200.0 / 128.0
const LIFT := 50.0 / 128.0


func _disruptor() -> CombatComponent:
    return _shooter(_weapon("soniczap"))


## Makes `entity` one of the shooter's own kind.
func _same_kind(entity: Node3D) -> Node3D:
    var stats := entity.get_node("StatsComponent") as StatsComponent
    stats.id = "TEST_SHOOTER"
    stats.type_immune = true
    return entity


func _waves() -> Array[Node]:
    return _root.get_children().filter(
        func(node: Node) -> bool: return node is SonicWave and not node.is_queued_for_deletion()
    )


func test_wave_does_its_damage_in_every_tick_by_armor() -> void:
    _setup()
    var expected := {"none": 3, "wood": 3, "light": 3, "heavy": 2, "concrete": 2}
    for armor: String in expected:
        var combat := _disruptor()
        var target := _unit(FAR, 1, armor)
        _fire(combat, target)
        TestHelper.assert_eq(_taken(target), 0, "the shot itself does nothing")
        _ticks(120)
        TestHelper.assert_eq(_taken(target), expected[armor] * HITS_AT_THE_END, armor)
        TestHelper.assert_eq(_waves().size(), 0, "the wave is over")
        target.free()
        combat.get_parent().free()
    _teardown()


func test_wave_grows_and_fades_from_the_muzzle_on() -> void:
    _setup()
    var combat := _disruptor()
    var near := _unit(Vector2i(51, 50), 1, "none")
    var target := _unit(FAR, 1, "none")
    _fire(combat, target)
    _ticks(3)
    TestHelper.assert_true(_taken(near) > 0, "it reaches the first cell at once")
    TestHelper.assert_eq(_taken(target), 0, "and the target not yet")
    _ticks(17)
    TestHelper.assert_true(_taken(target) > 0, "after 20 ticks it is there")
    _ticks(72)
    var near_before := _taken(near)
    var target_before := _taken(target)
    _ticks(3)
    TestHelper.assert_eq(_taken(near), near_before, "after 92 it has left the first cell")
    TestHelper.assert_eq(_taken(target), target_before + 9, "and not yet the target")
    _teardown()


func test_everybody_below_the_wave_is_hurt_but_not_the_shooter() -> void:
    _setup()
    var combat := _disruptor()
    var shooter := _same_kind(combat.get_parent() as Node3D)
    var next_to_shooter := _unit(FROM, 1, "heavy", Vector3(0.5, 0, 0))
    var own := _unit(Vector2i(52, 50), 0, "light")
    var infantry := _put(EntityData.EntityType.INFANTRY, Vector2i(52, 50), 1, "none")
    var own_kind := _same_kind(_unit(Vector2i(53, 50), 0))
    var enemy_kind := _same_kind(_unit(Vector2i(54, 50), 1))
    # It is safe from its own kind only.
    var other_kind := _same_kind(_unit(Vector2i(54, 50), 0))
    (other_kind.get_node("StatsComponent") as StatsComponent).id = "TEST_THING"
    var wall := _put(
        EntityData.EntityType.BUILDING, Vector2i(55, 50), 0, "concrete", Vector3.ZERO, true
    )
    var beside := _unit(Vector2i(53, 51), 1)
    var target := _unit(FAR, 1)
    var behind := _unit(FAR + Vector2i.RIGHT, 1)
    _fire(combat, target)
    _ticks(50)
    TestHelper.assert_true(_taken(own) > 90, "own unit: %d" % _taken(own))
    TestHelper.assert_eq(_taken(infantry), _taken(own), "everybody in a cell")
    TestHelper.assert_eq(_taken(own_kind), 0, "a Disruptor does not hurt those of its player")
    TestHelper.assert_true(_taken(enemy_kind) > 0, "but those of the enemy")
    TestHelper.assert_true(_taken(other_kind) > 0, "and another immune kind of its player")
    TestHelper.assert_true(_taken(wall) > 0, "walls")
    TestHelper.assert_true(_taken(target) > 0, "target")
    TestHelper.assert_eq([_taken(beside), _taken(behind)], [0, 0], "beside and behind it")
    TestHelper.assert_eq(_taken(shooter), 0, "shooter")
    TestHelper.assert_eq(_taken(next_to_shooter), 0, "the cell of the muzzle is left out")
    _teardown()


## The rule belongs to the victim, whatever the weapon.
func test_own_kind_is_immune_to_any_weapon_of_its_player() -> void:
    _setup()
    var combat := _shooter(_weapon("mechrailgun"))
    var target := _unit(TO, 0)
    (target.get_node("StatsComponent") as StatsComponent).id = "TEST_SHOOTER"
    _fire(combat, target)
    TestHelper.assert_eq(_taken(target), 200, "same kind without the flag")
    _same_kind(target)
    _same_kind(combat.get_parent() as Node3D)
    _fire(combat, target)
    TestHelper.assert_eq(_taken(target), 200, "with it")
    _teardown()


func test_structure_is_hurt_in_each_of_its_cells() -> void:
    _setup()
    var combat := _disruptor()
    var building := _put(EntityData.EntityType.BUILDING, Vector2i(53, 50), 1, "wood")
    var cells: Array[Vector2i] = [Vector2i(52, 50), Vector2i(53, 50)]
    _sh.register_building_cells(cells, building)
    _fire(combat, _unit(FAR, 1))
    _ticks(30)
    var before := _taken(building)
    _ticks(10)
    TestHelper.assert_eq(_taken(building) - before, 2 * 3 * 10, "two cells, 3 each, 10 ticks")
    _sh.unregister_building_cells(cells)
    _teardown()


func test_wave_follows_target_and_shooter() -> void:
    _setup()
    var combat := _disruptor()
    var target := _unit(FAR, 1)
    var new_way := _unit(Vector2i(53, 51), 1)
    _fire(combat, target)
    _ticks(30)
    TestHelper.assert_eq(_taken(new_way), 0, "beside the wave")
    target.global_position = CellUtil.cell_to_world(Vector2i(56, 52))
    _sh.rebuild()
    _ticks(1)
    TestHelper.assert_eq(_taken(new_way), 2, "below it when the target has moved")
    var strip: BeamRenderer.Beam = FxSystem._waves._live[0]
    var end := target.global_position + Vector3(0, LIFT, 0)
    TestHelper.assert_true(strip.to.is_equal_approx(end), "the picture follows the target")
    var shooter := combat.get_parent() as Node3D
    shooter.global_position += Vector3(0, 0, 1)
    _ticks(1)
    TestHelper.assert_eq(strip.from, shooter.global_position + Vector3(0, 1, 0), "and the muzzle")
    _teardown()


## Lets go beyond 6 x 362 leptons, 8.48 cells.
func test_wave_lets_go_of_a_target_that_drives_away() -> void:
    _setup()
    var combat := _disruptor()
    var target := _unit(FAR, 1)
    _fire(combat, target)
    _ticks(30)
    for case: Array in [[Vector2i(58, 50), 1], [Vector2i(59, 50), 0]]:
        target.global_position = CellUtil.cell_to_world(case[0])
        _sh.rebuild()
        var before := _taken(target)
        _ticks(1)
        TestHelper.assert_eq(_taken(target) > before, case[1] == 1, "target in %s" % case[0])
    _ticks(20)
    TestHelper.assert_eq(_waves().size(), 0, "it has faded out")
    _teardown()


## The range counts to the nearest wall. The middle of a large structure is then farther away
## than the 8.48 cells at which the wave lets go of a unit.
func test_wave_holds_a_large_structure_at_full_range() -> void:
    _setup()
    # Half the size in world units: 6 x 4 and 4 x 3 cells.
    for case: Array in [
        ["NEU_SCRIN_SHIP", Vector3(6, 0, 0), Vector3.RIGHT],
        ["GDI_WAR_FACTORY", Vector3(4, 0, 3), Vector3(0.8, 0, 0.6)],
    ]:
        var size: Vector2i = _ef.get_entity_data(case[0]).foundation
        var building: Node3D = _ef.spawn(
            case[0],
            {
                "world_pos": CellUtil.cell_origin_to_world(FROM, size),
                "player_id": 1,
                "parent": _root
            }
        )
        var health := building.get_node("HealthComponent") as HealthComponent
        health.max_health = HEALTH
        health.current_health = HEALTH
        var combat := _disruptor()
        var shooter := combat.get_parent() as Node3D
        # 5.99 cells from the nearest wall or corner.
        shooter.global_position = building.global_position + case[1] + case[2] * 11.98
        # As on the Disruptor, the wave starts a little behind its middle.
        combat._art_data.primary_fire_offset = shooter.global_basis.inverse() * case[2] * 0.5
        _fire(combat, building)
        _ticks(100)
        # Both are heavy: 2 in each of about 80 ticks, for one cell at least.
        TestHelper.assert_true(_taken(building) >= 160, "%s: %d" % [case[0], _taken(building)])
        shooter.free()
        building.free()
    _teardown()


## Aboard a transport it is not in the tree, and has no place that the wave could turn to.
func test_wave_lets_go_of_who_is_taken_out_of_play() -> void:
    for way: String in ["target boards", "target is lifted", "shooter is lifted"]:
        _setup()
        var middle := CellUtil.world_to_cell(Vector3.ZERO)
        var combat := _disruptor()
        var shooter := combat.get_parent() as Node3D
        shooter.global_position = CellUtil.cell_to_world(middle + Vector2i(3, 0))
        var own := _unit(middle, 0)
        var target := _unit(middle + Vector2i(6, 0), 1)
        _fire(combat, target)
        _ticks(30)
        TestHelper.assert_true(_taken(target) > 0, "it hurts first")
        match way:
            "target boards":
                _root.remove_child(target)
            "target is lifted":
                target.set_meta(CarryallComponent.CARRIED_META, true)
            "shooter is lifted":
                shooter.set_meta(CarryallComponent.CARRIED_META, true)
        _sh.rebuild()
        _ticks(20)
        TestHelper.assert_eq(_waves().size(), 0, "%s: it fades" % way)
        TestHelper.assert_eq(_taken(own), 0, "%s: it does not turn to the middle" % way)
        target.free()
        _teardown()


## Every victim is hit 30 times a second. The original plays nothing for it.
func test_hits_of_the_wave_report_no_impact() -> void:
    _setup()
    var reports: Array[String] = []
    var note := func(type: String, _at: Vector3) -> void: reports.append(type)
    FxSystem.impact_played.connect(note)
    var target := _unit(FAR, 1)
    _fire(_disruptor(), target)
    _ticks(50)
    FxSystem.impact_played.disconnect(note)
    TestHelper.assert_true(_taken(target) > 0, "it hurts")
    TestHelper.assert_eq(reports.size(), 0, "without a report")
    _teardown()


func test_wave_fades_when_the_target_dies_or_the_order_changes() -> void:
    for way: String in ["dies", "freed", "stop", "other target"]:
        _setup()
        var combat := _disruptor()
        var on_way := _unit(Vector2i(55, 50), 0)
        var other := _unit(Vector2i(50, 54), 1)
        var target := _unit(FAR, 1)
        _fire(combat, target)
        _ticks(30)
        match way:
            "dies":
                (target.get_node("HealthComponent") as HealthComponent).take_damage(HEALTH)
            "freed":
                target.free()
            "stop":
                combat.clear_target()
            "other target":
                combat.set_target(other, true)
        var before := _taken(on_way)
        _ticks(10)
        TestHelper.assert_eq(_taken(on_way) - before, 20, "%s: it still hurts" % way)
        TestHelper.assert_eq(_waves().size(), 1, "%s: it fades" % way)
        _ticks(10)
        TestHelper.assert_eq(_waves().size(), 0, "%s: gone after 20 ticks" % way)
        TestHelper.assert_eq(_taken(other), 0, "%s: it does not turn to another one" % way)
        _ticks(2)
        TestHelper.assert_eq(FxSystem._waves.live_count(), 0, "%s: nothing left to see" % way)
        _teardown()


func test_wave_without_its_shooter_only_fades() -> void:
    for freed: bool in [false, true]:
        _setup()
        var combat := _disruptor()
        var target := _unit(FAR, 1)
        _fire(combat, target)
        _ticks(30)
        var before := _taken(target)
        TestHelper.assert_true(before > 0, "it hurts first")
        var shooter := combat.get_parent()
        if freed:
            shooter.free()
        else:
            (shooter.get_node("HealthComponent") as HealthComponent).take_damage(HEALTH)
        _ticks(5)
        TestHelper.assert_eq(_waves().size(), 1, "it is still there")
        _ticks(20)
        TestHelper.assert_eq(_waves().size(), 0, "and fades out")
        TestHelper.assert_eq(_taken(target), before, "without damage")
        _teardown()


func test_victims_that_die_below_the_wave_are_credited() -> void:
    _setup()
    var combat := _disruptor()
    var on_way := _unit(Vector2i(53, 50), 1)
    var health := on_way.get_node("HealthComponent") as HealthComponent
    health.current_health = 5
    var killers: Array = []
    health.killed.connect(func(killer: Node3D) -> void: killers.append(killer))
    health.health_zero.connect(on_way.queue_free)
    var target := _unit(FAR, 1)
    _fire(combat, target)
    _ticks(120)
    TestHelper.assert_eq(killers, [combat.get_parent()], "one kill, for the shooter")
    TestHelper.assert_eq(_taken(target), 2 * HITS_AT_THE_END, "the target is hurt as ever")
    _teardown()


func test_ground_shot() -> void:
    _setup()
    var combat := _disruptor()
    var on_way := _unit(Vector2i(53, 50), 0)
    var at_end := _unit(FAR, 1)
    _sh.rebuild()
    combat.set_ground_target(CellUtil.cell_to_world(FAR), true)
    combat._fire_channel(combat._channels[0])
    _ticks(120)
    TestHelper.assert_true(_taken(on_way) > 0, "on the way")
    TestHelper.assert_eq(_taken(at_end), 2 * HITS_AT_THE_END, "at the end")
    _teardown()


## The original gives sonic weapons neither the damage nor the rate of fire of a rank.
func test_rank_changes_neither_damage_nor_rate_of_fire() -> void:
    _setup()
    for rank: float in [0.0, StatsComponent.ELITE_EXPERIENCE]:
        var combat := _disruptor()
        combat.get_parent().get_node("StatsComponent").set_experience(rank)
        var target := _unit(FAR, 1)
        _sh.rebuild()
        var shots: Array[int] = []
        combat.weapon_fired.connect(func(_w: WeaponData, _t: Node3D) -> void: shots.append(0))
        combat.set_target(target, true)
        for i in 235:
            combat._physics_process(1.0 / 30.0)
            _ticks(1)
        TestHelper.assert_eq(shots.size(), 2, "at 0 and 120 of 235 ticks")
        TestHelper.assert_eq(_taken(target), 2 * 2 * HITS_AT_THE_END, "two waves")
        target.free()
        combat.get_parent().free()
    _teardown()


func test_wave_strip_shows_the_covered_part_and_ends_with_the_match() -> void:
    _setup()
    var combat := _disruptor()
    var target := _unit(FAR, 1)
    _fire(combat, target)
    _ticks(10)
    var strip: BeamRenderer.Beam = FxSystem._waves._live[0]
    var part := BeamRenderer.wave_part(strip)
    TestHelper.assert_eq([part.r, part.g], [0.0, 0.5], "half the way after 10 ticks")
    var ripples := part.b
    _ticks(80)
    part = BeamRenderer.wave_part(strip)
    TestHelper.assert_eq([part.r, part.g], [0.5, 1.0], "the far half after 90")
    TestHelper.assert_true(part.b > ripples, "the ripples run to the target")
    _waves()[0].free()
    _ticks(1)
    TestHelper.assert_eq(FxSystem._waves.live_count(), 0, "gone with its wave")
    _teardown()


## While the renderer is visible, the engine copies the screen for it in every frame.
func test_waves_cost_nothing_while_none_can_be_seen() -> void:
    _setup()
    var rules := _ef.get_global_rules() as GlobalRules
    var saved := [rules.fog_of_war, rules.shroud_enabled]
    for hidden: bool in [false, true]:
        rules.fog_of_war = hidden
        rules.shroud_enabled = hidden
        var combat := _disruptor()
        var target := _unit(FAR, 1)
        _fire(combat, target)
        TestHelper.assert_eq(FxSystem._waves.visible, not hidden, "new, in the fog: %s" % hidden)
        _ticks(30)
        TestHelper.assert_eq(FxSystem._waves.live_count(), 1, "it is there")
        TestHelper.assert_eq(FxSystem._waves.visible, not hidden, "in the fog: %s" % hidden)
        _ticks(90)
        TestHelper.assert_eq(FxSystem._waves.live_count(), 0, "it is over")
        TestHelper.assert_true(not FxSystem._waves.visible, "nothing to draw")
        target.free()
        combat.get_parent().free()
    rules.fog_of_war = saved[0]
    rules.shroud_enabled = saved[1]
    _teardown()


## Corners of the drawn rectangle: both at the muzzle, then both at the target.
func _corners() -> Array[Vector3]:
    TestHelper.assert_eq(FxSystem._waves.live_count(), 1, "one wave is drawn")
    var pose := BeamRenderer.strip_pose(FxSystem._waves._live[0])
    var corners: Array[Vector3] = []
    for corner: Vector2 in [Vector2(-1, -0.5), Vector2(1, -0.5), Vector2(1, 0.5), Vector2(-1, 0.5)]:
        corners.append(pose * Vector3(corner.x, corner.y, 0))
    return corners


func test_wave_is_drawn_as_a_rectangle() -> void:
    _setup()
    for way: Vector3 in [
        Vector3(12, 0, 0), Vector3(-6, 3, 8), Vector3(5, -1, -5), Vector3(0, 6, 0)
    ]:
        var combat := _disruptor()
        var target := _unit(FROM, 1, "heavy", way)
        _fire(combat, target)
        _ticks(1)
        var at := _corners()
        var muzzle := (combat.get_parent() as Node3D).global_position + Vector3(0, 1, 0)
        var end := target.global_position + Vector3(0, LIFT, 0)
        TestHelper.assert_true(((at[0] + at[1]) / 2).distance_to(muzzle) < 0.001, "from the muzzle")
        TestHelper.assert_true(((at[2] + at[3]) / 2).distance_to(end) < 0.001, "to the target")
        for side: Vector3 in [at[1] - at[0], at[2] - at[3]]:
            TestHelper.assert_true(absf(side.length() - WIDTH) < 0.001, "as wide at both ends")
            TestHelper.assert_true(absf(side.y) < 0.001, "level from side to side")
            TestHelper.assert_true(absf(side.dot(end - muzzle)) < 0.001, "with square ends")
        combat.get_parent().free()
        target.free()
        _drop_beams()
        _ticks(25)
    _teardown()


## All of them are transparent and at the same place for the engine, so without a priority
## the one that was made first is drawn first. A wave shows the opaque picture again, and
## would wipe out a laser that was drawn before it.
func test_wave_is_drawn_below_beams_whoever_fires_first() -> void:
    for first: String in ["wave", "laser"]:
        _setup()
        for shot: String in ["wave", "laser"] if first == "wave" else ["laser", "wave"]:
            if shot == "wave":
                _fire(_disruptor(), _unit(FAR, 1))
            else:
                FxSystem.play_laser(_weapon("laserfire"), Vector3.UP, Vector3(5, 1, 0))
        var wave := FxSystem._waves.material_override
        var beam := FxSystem._beams.material_override
        TestHelper.assert_true(wave.render_priority < beam.render_priority, "%s first" % first)
        _teardown()


## What is drawn is what is hurt: everybody who stands in the middle of a cell inside the
## rectangle, and nobody in a cell that it does not touch.
func test_drawn_rectangle_is_the_area_that_is_hurt() -> void:
    for far: Vector2i in [Vector2i(6, 0), Vector2i(4, 4), Vector2i(-5, 2), Vector2i(-1, -5)]:
        _setup()
        var combat := _disruptor()
        var units: Array[Node3D] = []
        var target: Node3D = null
        for x in range(-7, 8):
            for z in range(-7, 8):
                if Vector2i(x, z) != Vector2i.ZERO:
                    units.append(_unit(FROM + Vector2i(x, z), 1))
                if Vector2i(x, z) == far:
                    target = units[-1]
        _fire(combat, target)
        _ticks(40)
        var drawn := PackedVector2Array()
        for corner in _corners():
            drawn.append(Vector2(corner.x, corner.z))
        var inside := 0
        for unit in units:
            var middle := Vector2(unit.global_position.x, unit.global_position.z)
            var cell := Rect2(middle - Vector2.ONE, Vector2.ONE * 2)
            if Geometry2D.is_point_in_polygon(middle, drawn):
                inside += 1
                TestHelper.assert_true(_taken(unit) > 0, "%s: hurt inside at %s" % [far, middle])
            elif Geometry2D.intersect_polygons(_square(cell), drawn).is_empty():
                TestHelper.assert_eq(_taken(unit), 0, "%s: not hurt at %s" % [far, middle])
        TestHelper.assert_true(inside >= 3, "%s: some stand inside" % far)
        _teardown()


## The wave is one plane, so the ground between its ends can hide it or lie far below it.
## Everybody who stands there is hurt all the same.
func test_height_of_the_ground_below_the_wave_spares_nobody() -> void:
    # Height of the ground in steps for each column of cell corners from the shooter on.
    var grounds := {
        "slope": [0, 0, 1, 2, 3, 4, 4, 4],
        "hill": [0, 0, 1, 2, 2, 1, 0, 0],
        "valley": [4, 4, 3, 2, 1, 2, 4, 4],
        "cliff": [4, 4, 0, 0, 0, 0, 0, 0],
    }
    for name: String in grounds:
        _setup()
        for x in 8:
            for z in 3:
                _ts._set_vertex_no_cascade(FROM.x + x, FROM.y - 1 + z, grounds[name][x])
        _ts.invalidate_height_snapshot()
        var combat := _disruptor()
        _stand(combat.get_parent())
        var units: Array[Node3D] = []
        for x in range(1, 7):
            units.append(_unit(FROM + Vector2i(x, 0), 1))
            _stand(units[-1])
        var flier := _unit(FROM + Vector2i(3, 0), 1)
        _stand(flier)
        flier.global_position.y += 4.0
        _fire(combat, units[-1])
        _ticks(40)
        for i in units.size():
            TestHelper.assert_true(_taken(units[i]) > 0, "%s: hurt in cell %d" % [name, i + 1])
        TestHelper.assert_eq(_taken(flier), 0, "%s: but not in the air" % name)
        _teardown()
    _ts.init_grid(50, 50)


func _stand(unit: Node3D) -> void:
    unit.global_position.y = _ts.get_height_at_world_smooth(unit.global_position)


func test_on_a_bridge_the_height_of_the_wave_decides() -> void:
    const DECK := 3.26
    var middle := FROM + Vector2i(2, 0)
    for over: bool in [false, true]:
        _setup()
        var combat := _disruptor()
        var target := _unit(FAR, 1)
        var below := _unit(middle, 1)
        var on_deck := _unit(middle, 1, "heavy", Vector3(0, DECK, 0))
        if over:
            combat.get_parent().global_position.y += DECK
            target.global_position.y += DECK
        _fire(combat, target)
        _sh._bridge_cells[CellUtil.cell_level_key(middle, 1)] = {"surface_height": DECK, "level": 1}
        _ticks(40)
        var hurt := [_taken(on_deck) > 0, _taken(below) > 0]
        TestHelper.assert_eq(hurt, [over, not over], "deck, below; wave over it: %s" % over)
        _sh._bridge_cells.clear()
        _teardown()


static func _square(rect: Rect2) -> PackedVector2Array:
    return PackedVector2Array(
        [
            rect.position,
            Vector2(rect.end.x, rect.position.y),
            rect.end,
            Vector2(rect.position.x, rect.end.y),
        ]
    )


func test_shipped_values_are_those_of_the_original() -> void:
    var weapon := _weapon("soniczap")
    TestHelper.assert_true(weapon.is_sonic, "IsSonic")
    TestHelper.assert_eq(
        [weapon.ambient_damage, weapon.attack_range, weapon.rate_of_fire],
        [3, 6.0, 120.0],
        "AmbientDamage, Range, ROF"
    )
    for id: String in ["GDI_DISRUPTOR", "NOD_DEVILS_TONGUE"]:
        TestHelper.assert_true(_ef.get_entity_data(id).type_immune, "TypeImmune of %s" % id)
    TestHelper.assert_true(not _ef.get_entity_data("GDI_TITAN").type_immune, "of no other")
    var unit: Node3D = _ef.spawn(
        "GDI_DISRUPTOR", {"world_pos": Vector3.ZERO, "player_id": 0, "parent": _new_root()}
    )
    TestHelper.assert_true(unit.get_node("StatsComponent").type_immune, "on the unit as well")
    TestHelper.assert_eq(unit.get_node("StatsComponent").id, "GDI_DISRUPTOR", "with its kind")
    _teardown()


func _new_root() -> Node3D:
    _setup()
    return _root
