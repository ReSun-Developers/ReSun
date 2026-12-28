extends "res://test/integration/along_the_way_fixture.gd"

# Shots at somebody who boards a transport (issue #677). A passenger is not in the tree, and
# reading its place gave the middle of the map. A missile turned there when that was nearer than
# the target. Any other shot went off in the air at once and hurt the passenger.

const PROJECTILE_SCENE: PackedScene = preload("res://scenes/components/Projectile.tscn")
const HITBOX_SCENE: PackedScene = preload("res://scenes/components/HitboxComponent.tscn")
const DAMAGE := 100

var _middle: Vector2i
## Where the target stands when it boards.
var _place: Vector2i
var _shooter_unit: Node3D = null
var _target: Node3D = null
var _in_middle: Node3D = null
var _apc: Node3D = null
var _impacts: Array[Vector3] = []


## The shot flies away from the middle of the map, or `past_middle`, three cells beside it.
func _set_up_shot(past_middle := false) -> void:
    _setup()
    _impacts.clear()
    _middle = CellUtil.world_to_cell(Vector3.ZERO)
    _place = _middle + (Vector2i(8, 3) if past_middle else Vector2i(8, 0))
    _shooter_unit = _unit(_middle + (Vector2i(-2, 3) if past_middle else Vector2i(3, 0)), 0)
    _in_middle = _with_hitbox(Vector3.ZERO)
    _target = _put(EntityData.EntityType.INFANTRY, _place, 1, "none")
    _apc = _transport(_place + Vector2i(0, 6))
    _sh.rebuild()


## The physics server learns the place of a body when it enters the tree.
func _with_hitbox(at: Vector3) -> Node3D:
    var entity := _unit(CellUtil.world_to_cell(at), 1)
    _root.remove_child(entity)
    entity.position = at
    var hitbox := HITBOX_SCENE.instantiate() as HitboxComponent
    hitbox.name = "HitboxComponent"
    hitbox.collision_layer = HitboxComponent.LAYER_HITBOX_GROUND
    hitbox.size = Vector3(2, 2, 2)
    entity.add_child(hitbox)
    _root.add_child(entity)
    return entity


func _transport(cell: Vector2i) -> Node3D:
    var entity := _unit(cell, 1)
    var seats := TransportComponent.new()
    seats.name = "TransportComponent"
    seats.passengers = 2
    entity.add_child(seats)
    return entity


func _seats() -> TransportComponent:
    return _apc.get_node("TransportComponent") as TransportComponent


func _missile(guided: bool) -> ProjectileController:
    var weapon := WeaponData.new()
    weapon.id = "TEST_MISSILE"
    weapon.damage = DAMAGE
    weapon.attack_range = 12.0
    weapon.warhead = "TEST_NO_ARMOR"
    weapon.speed = 12.0
    var data := ProjectileData.new()
    data.id = "TEST_MISSILE"
    data.targets_ground = true
    data.is_guided = guided
    data.homing_turn_rate = 10.0
    var missile := PROJECTILE_SCENE.instantiate() as ProjectileController
    missile.setup(data, weapon, _shooter_unit, _target)
    missile.impacted.connect(func(at: Vector3) -> void: _impacts.append(at))
    _root.add_child(missile)
    return missile


func _fly(missile: ProjectileController, frames: int = 600) -> void:
    for i in frames:
        if missile.is_queued_for_deletion():
            return
        missile._physics_process(1.0 / 60.0)


## Shoots, lets the target board in the middle of the flight and calls `then`.
func _shoot_and_board(guided: bool, then: Callable = func() -> void: pass) -> void:
    var missile := _missile(guided)
    _fly(missile, 15)
    TestHelper.assert_true(not missile.is_queued_for_deletion(), "setup: it is in the air")
    TestHelper.assert_true(_seats().board(_target), "setup: the target boards")
    _sh.rebuild()
    _fly(missile, 2)
    then.call()
    _sh.rebuild()
    _fly(missile)
    TestHelper.assert_true(missile.is_queued_for_deletion(), "the shot is spent")


func _assert_impact_at_the_place(label: String) -> void:
    TestHelper.assert_eq(
        _impacts, [CellUtil.cell_to_world(_place)] as Array[Vector3], "%s: impact" % label
    )
    TestHelper.assert_eq(_taken(_in_middle), 0, "%s: the middle of the map" % label)


func test_shot_explodes_where_the_target_boarded() -> void:
    for guided: bool in [true, false]:
        for past_middle: bool in [true, false]:
            _set_up_shot(past_middle)
            var beside := _unit(_place + Vector2i.DOWN, 1, "none")
            var there := _unit(_place, 1, "none", Vector3(0.4, 0, 0))
            _shoot_and_board(guided)
            var label := "guided %s, past the middle %s" % [guided, past_middle]
            _assert_impact_at_the_place(label)
            TestHelper.assert_eq(_taken(there), DAMAGE, "%s: who stands there" % label)
            TestHelper.assert_eq(_taken(beside), 0, "%s: the next cell" % label)
            TestHelper.assert_eq(_taken(_target), 0, "%s: safe aboard" % label)
            TestHelper.assert_eq(_taken(_apc), 0, "%s: the transport elsewhere" % label)
            _teardown()


## Usually the transport itself stands there.
func test_shot_hits_the_transport_that_took_the_target_in() -> void:
    for guided: bool in [true, false]:
        _set_up_shot()
        _apc.global_position = CellUtil.cell_to_world(_place)
        _shoot_and_board(guided)
        _assert_impact_at_the_place("guided %s" % guided)
        TestHelper.assert_eq(_taken(_apc), DAMAGE, "guided %s: the transport" % guided)
        TestHelper.assert_eq(_taken(_target), 0, "guided %s: its passenger" % guided)
        _teardown()


func test_shot_does_not_come_back_for_a_target_that_gets_out() -> void:
    for guided: bool in [true, false]:
        for way: String in ["unloaded", "transport is destroyed"]:
            _set_up_shot()
            _shoot_and_board(
                guided,
                func() -> void:
                    if way == "unloaded":
                        _seats().execute_unload()
                    else:
                        (_apc.get_node("HealthComponent") as HealthComponent).kill()
            )
            var label := "%s, guided %s" % [way, guided]
            TestHelper.assert_true(_target.is_inside_tree(), "%s: setup: it is out" % label)
            TestHelper.assert_true(
                CellUtil.world_to_cell(_target.global_position) != _place, "%s: elsewhere" % label
            )
            _assert_impact_at_the_place(label)
            TestHelper.assert_eq(_taken(_target), 0, "%s: not hit" % label)
            _teardown()


func test_target_dies_aboard() -> void:
    for guided: bool in [true, false]:
        _set_up_shot()
        var there := _unit(_place, 1, "none")
        _shoot_and_board(guided, func() -> void: _target.free())
        _assert_impact_at_the_place("guided %s" % guided)
        TestHelper.assert_eq(_taken(there), DAMAGE, "guided %s: who stands there" % guided)
        _teardown()


## The Carryall hovers over the place, and the weapon cannot even hit aircraft.
func test_shot_at_a_lifted_vehicle_harms_nobody() -> void:
    for guided: bool in [true, false]:
        _set_up_shot()
        var missile := _missile(guided)
        _fly(missile, 15)
        var carryall := _put(EntityData.EntityType.AIRCRAFT, _place, 1, "none", Vector3(0, 6, 0))
        _target.set_meta(CarryallComponent.CARRIED_META, true)
        _target.global_position += Vector3.UP * 5.0
        _sh.rebuild()
        _fly(missile, 2)
        # Set down again elsewhere before the shot arrives.
        _target.remove_meta(CarryallComponent.CARRIED_META)
        _target.global_position = CellUtil.cell_to_world(_place + Vector2i(0, 3))
        _fly(missile)
        var label := "guided %s" % guided
        TestHelper.assert_true(missile.is_queued_for_deletion(), "%s: the shot is spent" % label)
        for unit: Node3D in [_target, carryall, _in_middle]:
            TestHelper.assert_eq(_taken(unit), 0, "%s: nobody is hit" % label)
        _teardown()


## Between boarding and the next tick of the shooter, and of the grid that knows who stands
## where.
func test_nothing_reaches_a_passenger_in_the_tick_of_boarding() -> void:
    for boards: bool in [false, true]:
        _set_up_shot()
        var at := _target.global_position
        if boards:
            TestHelper.assert_true(_seats().board(_target), "setup: the target boards")
        var in_cell: Array[Node3D] = _sh.get_cell_victims(_place, 0.0, _shooter_unit)
        TestHelper.assert_eq(in_cell.has(_target), not boards, "beam, boards %s" % boards)
        var weapon := WeaponData.new()
        weapon.damage = DAMAGE
        weapon.warhead = "TEST_NO_ARMOR"
        WeaponDetonation.detonate(weapon, _shooter_unit, DAMAGE, null, at)
        TestHelper.assert_eq(
            _taken(_target), 0 if boards else DAMAGE, "shot at the ground, boards %s" % boards
        )
        _teardown()


## Hits at once, several times in a row; and the line to the target is drawn in between.
func test_burst_without_flight_ends_when_the_target_boards() -> void:
    _set_up_shot()
    var weapon := WeaponData.new()
    weapon.id = "TEST_GUN"
    weapon.damage = DAMAGE
    weapon.attack_range = 12.0
    weapon.rate_of_fire = 5.0
    weapon.warhead = "TEST_NO_ARMOR"
    var combat := _shooter(weapon)
    (combat.get_parent() as Node3D).global_position = _shooter_unit.global_position
    combat.set_target(_target, true)
    for i in 30:
        combat._physics_process(1.0 / 30.0)
    var before := _taken(_target)
    TestHelper.assert_true(before >= 2 * DAMAGE, "setup: it is under fire")
    TestHelper.assert_true(_seats().board(_target), "setup: the target boards")
    TestHelper.assert_eq(
        combat.get_engagement_position(), CellUtil.cell_to_world(_place), "the line stays there"
    )
    for i in 30:
        combat._physics_process(1.0 / 30.0)
    TestHelper.assert_eq(_taken(_target), before, "no more hits")
    TestHelper.assert_eq(_taken(_in_middle), 0, "nobody in the middle of the map")
    TestHelper.assert_true(not combat.is_engaged(), "the engagement is over")
    _teardown()
