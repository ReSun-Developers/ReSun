extends Node

# Where a shot starts (issue #326). Expected points are worked out by hand from the
# original rule: PrimaryFireFLH is forward, left, height in the frame of the turret or
# the body, the barrel comes on top, and every second shot of a burst has the lateral
# part negated. The entities stand at an odd place and never at the origin.

const PLACE := Vector3(7, 2, -3)
const SHELL := "TEST_SHELL"
const GUIDED := "TEST_GUIDED"
## Seen from above, a quarter turn to the left: the front (-z) points to -x.
const LEFT_TURN: float = PI / 2.0
## Armed, but without a FLH in the original ART.INI: its shots start at the feet there too.
const WITHOUT_FLH: PackedStringArray = [
    "CIV_ADULT_VISCEROID",
    "CIV_MUTANT",
    "CIV_MUTANT_SERGEANT",
    "CIV_MUTANT_SOLDIER",
    "CIV_TECHNICIAN",
    "GDI_CHEM_SPRAY_INFANTRY",
    "GDI_DROP_POD",
    "GDI_HUNTER_SEEKER",
    "NOD_HUNTER_SEEKER",
    "NOD_OXANNA",
]

var _ef: Node = null
var _root: Node3D = null
var _real_rules: GlobalRules = null
## Position of every projectile as it enters the match.
var _starts: Array[Vector3] = []


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _setup() -> void:
    _real_rules = _ef.get_global_rules() as GlobalRules
    var rules := GlobalRules.new()
    rules.shroud_enabled = false
    rules.fog_of_war = false
    rules.default_projectile_speed = 12.0
    for id: String in [SHELL, GUIDED]:
        var projectile := ProjectileData.new()
        projectile.id = id
        projectile.is_guided = id == GUIDED
        projectile.targets_ground = true
        rules.projectiles[id] = projectile
    _ef.set_global_rules(rules)
    _root = Node3D.new()
    _tree().root.add_child(_root)
    _starts.clear()
    _tree().node_added.connect(_on_node_added)


func _teardown() -> void:
    _tree().node_added.disconnect(_on_node_added)
    for entry: Dictionary in FxSystem._active:
        if is_instance_valid(entry["node"]):
            entry["node"].free()
    FxSystem._active.clear()
    _root.free()
    _ef.set_global_rules(_real_rules)


func _on_node_added(node: Node) -> void:
    if node is ProjectileController:
        node.ready.connect(
            func() -> void: _starts.append((node as Node3D).global_position), CONNECT_ONE_SHOT
        )


func _weapon(burst: int = 1, projectile: String = SHELL) -> WeaponData:
    var weapon := WeaponData.new()
    weapon.id = "TEST_GUN"
    weapon.damage = 1
    weapon.burst = burst
    weapon.attack_range = 20.0
    weapon.projectile = projectile
    return weapon


func _socket(id: String, pivot: Vector3, barrel: float, offset := Vector3.ZERO) -> SocketData:
    var socket := SocketData.new()
    socket.id = id
    socket.pivot.origin = pivot
    socket.barrel_length = barrel
    socket.muzzle_offset = offset
    return socket


func _shooter(art: ArtData, weapons: Array[WeaponData], pose := Basis.IDENTITY) -> Node3D:
    var data := EntityData.new()
    data.id = "TEST_SHOOTER"
    data.entity_type = EntityData.EntityType.VEHICLE
    data.art_data = art
    data.weapons = weapons
    var entity := Node3D.new()
    var turret := TurretComponent.new()
    turret.name = "TurretComponent"
    entity.add_child(turret)
    var combat := CombatComponent.new()
    combat.name = "CombatComponent"
    entity.add_child(combat)
    _root.add_child(entity)
    entity.global_transform = Transform3D(pose, PLACE)
    turret.configure(data)
    combat.configure(data)
    combat._resolve_siblings()
    combat.set_ground_target(PLACE + Vector3(0, 0, -20), true)
    return entity


## Fires weapon `index` once and returns the start of the shot, relative to the shooter.
func _fire(entity: Node3D, index: int = 0) -> Vector3:
    var combat := entity.get_node("CombatComponent") as CombatComponent
    var before := _starts.size()
    combat._fire_channel(combat._channels[index])
    TestHelper.assert_eq(_starts.size(), before + 1, "one shot")
    return _starts[-1] - entity.global_position if _starts.size() > before else Vector3.INF


func _assert_at(got: Vector3, expected: Vector3, what: String) -> void:
    TestHelper.assert_true(
        got.distance_to(expected) < 0.001, "%s: expected %s, got %s" % [what, expected, got]
    )


func _body_art() -> ArtData:
    var art := ArtData.new()
    art.id = "TEST_BODY"
    # 1 forward, 0.5 to the right, 0.75 up, and a barrel of 2.
    art.primary_fire_offset = Vector3(0.5, 0.75, -1.0)
    art.primary_barrel_length = 2.0
    # 0.25 behind the middle, 0.6 to the left, 1.5 up, without a barrel.
    art.secondary_fire_offset = Vector3(-0.6, 1.5, 0.25)
    return art


func test_body_muzzle_turns_with_the_body() -> void:
    _setup()
    var art := _body_art()
    _assert_at(_fire(_shooter(art, [_weapon()])), Vector3(0.5, 0.75, -3.0), "facing north")
    var turned := _shooter(art, [_weapon()], Basis(Vector3.UP, LEFT_TURN))
    # Forward is now -x and right is -z.
    _assert_at(_fire(turned), Vector3(-3.0, 0.75, -0.5), "facing west")
    _teardown()


func test_each_weapon_has_its_own_muzzle() -> void:
    _setup()
    var shooter := _shooter(_body_art(), [_weapon(), _weapon(), _weapon()])
    _assert_at(_fire(shooter, 0), Vector3(0.5, 0.75, -3.0), "first weapon")
    _assert_at(_fire(shooter, 1), Vector3(-0.6, 1.5, 0.25), "second weapon")
    _assert_at(_fire(shooter, 2), Vector3(-0.6, 1.5, 0.25), "third weapon")
    # A mount group without sockets keeps the slot of its weapon.
    var combat := shooter.get_node("CombatComponent") as CombatComponent
    var group := WeaponMountGroupData.new()
    group.weapon_index = 1
    combat._build_channels([group], _body_art())
    _assert_at(_fire(shooter, 0), Vector3(-0.6, 1.5, 0.25), "second weapon in a mount group")
    _assert_at(_fire(shooter, 1), Vector3(0.5, 0.75, -3.0), "first weapon beside the group")
    _teardown()


func test_muzzle_leans_with_the_body_on_a_slope() -> void:
    _setup()
    var art := ArtData.new()
    art.primary_fire_offset = Vector3(0, 1.0, -2.0)
    # Nose up by 30 degrees: forward is (0, 0.5, -0.866) and up is (0, 0.866, 0.5).
    var uphill := _shooter(art, [_weapon()], Basis(Vector3.RIGHT, deg_to_rad(30.0)))
    _assert_at(_fire(uphill), Vector3(0, 1.8660, -1.2321), "uphill")
    _teardown()


func test_burst_alternates_between_two_barrels() -> void:
    _setup()
    for with_socket: bool in [false, true]:
        var art := ArtData.new()
        if with_socket:
            art.sockets = [_socket("main", Vector3.ZERO, 0.0, Vector3(-0.25, 0.5, 0))]
        else:
            art.primary_fire_offset = Vector3(-0.25, 0.5, 0)
        var twin := _shooter(art, [_weapon(2)])
        var sides: Array[float] = []
        for i in 4:
            sides.append(_fire(twin).x)
        TestHelper.assert_eq(sides, [-0.25, 0.25, -0.25, 0.25], "burst of 2, %s" % with_socket)
        var triple := _shooter(art, [_weapon(3)])
        sides.clear()
        for i in 4:
            sides.append(_fire(triple).x)
        TestHelper.assert_eq(sides, [-0.25, 0.25, -0.25, -0.25], "burst of 3, %s" % with_socket)
        var single := _shooter(art, [_weapon(1)])
        sides.clear()
        for i in 2:
            sides.append(_fire(single).x)
        TestHelper.assert_eq(sides, [-0.25, -0.25], "single shots, %s" % with_socket)
    _teardown()


func test_turret_muzzle_turns_around_the_pivot() -> void:
    _setup()
    var art := ArtData.new()
    art.primary_fire_offset = Vector3(9, 9, 9)
    # The turret of an elevated weapon, 3 up and 0.5 behind the middle. The barrel starts
    # 0.4 to the right and 0.2 above the pivot and is 1.5 long.
    art.sockets = [_socket("main", Vector3(0, 3, 0.5), 1.5, Vector3(0.4, 0.2, 0))]
    var shooter := _shooter(art, [_weapon()])
    _assert_at(_fire(shooter), Vector3(0.4, 3.2, -1.0), "at rest")
    var turret := shooter.get_node("TurretComponent") as TurretComponent
    turret._yaws["main"] = LEFT_TURN
    _assert_at(_fire(shooter), Vector3(-1.5, 3.2, 0.1), "turret to the left")
    # Body and turret both a quarter turn: the barrel points back, the pivot is at x = 0.5.
    shooter.rotation.y = LEFT_TURN
    _assert_at(_fire(shooter), Vector3(0.1, 3.2, 1.5), "body and turret to the left")
    _teardown()


func test_volley_of_two_sockets_keeps_its_barrels_together() -> void:
    _setup()
    var art := ArtData.new()
    art.sockets = [
        _socket("l", Vector3(-1, 0, 0), 0.0, Vector3(-0.1, 0, 0)),
        _socket("r", Vector3(1, 0, 0), 0.0, Vector3(-0.1, 0, 0)),
    ]
    var shooter := _shooter(art, [_weapon(2)])
    var combat := shooter.get_node("CombatComponent") as CombatComponent
    var group := WeaponMountGroupData.new()
    group.socket_ids = ["l", "r"]
    combat._build_channels([group], art)
    for volley in 2:
        _starts.clear()
        combat._fire_channel(combat._channels[0])
        var side := 0.1 if volley == 1 else -0.1
        TestHelper.assert_eq(_starts.size(), 2, "both sockets fire")
        _assert_at(_starts[0] - PLACE, Vector3(-1 + side, 0, 0), "left pod, volley %d" % volley)
        _assert_at(_starts[1] - PLACE, Vector3(1 + side, 0, 0), "right pod, volley %d" % volley)
    _teardown()


func test_muzzle_effect_and_projectile_share_the_point() -> void:
    _setup()
    var weapon := _weapon()
    weapon.muzzle_fx = FxData.new()
    weapon.muzzle_fx.id = "TestFlash"
    weapon.muzzle_fx.kind = FxData.Kind.PARTICLES
    weapon.muzzle_fx.process_material = ParticleProcessMaterial.new()
    var shooter := _shooter(_body_art(), [weapon], Basis(Vector3.UP, LEFT_TURN))
    var start := _fire(shooter)
    TestHelper.assert_eq(FxSystem.active_count(), 1, "one effect")
    if FxSystem.active_count() == 1:
        var flash: Node3D = FxSystem._active[0]["node"]
        _assert_at(flash.global_position - PLACE, start, "the flash is where the shot starts")
        _assert_at(-flash.global_basis.z, Vector3(-1, 0, 0), "and points along the barrel")
    _teardown()


## A muzzle in front of a target makes the shot fly backwards. It still has to hit.
func test_target_closer_than_the_muzzle_is_hit() -> void:
    _setup()
    for projectile: String in [SHELL, GUIDED]:
        var art := ArtData.new()
        art.primary_fire_offset = Vector3(0, 0.5, -4.0)
        var shooter := _shooter(art, [_weapon(1, projectile)])
        var target := Node3D.new()
        var health := HealthComponent.new()
        health.name = "HealthComponent"
        health.max_health = 50
        health.current_health = 50
        target.add_child(health)
        _root.add_child(target)
        target.global_position = PLACE + Vector3(0, 0, -1.5)
        var combat := shooter.get_node("CombatComponent") as CombatComponent
        combat.set_target(target, true)
        _assert_at(_fire(shooter), Vector3(0, 0.5, -4.0), "beyond the target")
        for shot in _tree().root.find_children("*", "ProjectileController", true, false):
            for i in 60:
                if not shot.is_queued_for_deletion():
                    shot._physics_process(1.0 / 60.0)
        TestHelper.assert_eq(health.current_health, 49, "%s hits" % projectile)
        shooter.free()
        target.free()
    _teardown()


func test_shipped_weapons_have_a_muzzle() -> void:
    var checked := 0
    for id: String in _ef._entity_cache:
        var data := _ef.get_entity_data(id) as EntityData
        if data.weapons.is_empty() or id in WITHOUT_FLH:
            continue
        checked += 1
        var art := data.art_data
        for i in data.weapons.size():
            var offset := art.primary_fire_offset if i == 0 else art.secondary_fire_offset
            TestHelper.assert_true(
                not art.sockets.is_empty() or offset != Vector3.ZERO,
                "%s has a muzzle for weapon %d" % [id, i]
            )
    TestHelper.assert_true(checked > 30, "armed entities checked: %d" % checked)


## Known values: E3 has FLH 100,-25,135 and carries the launcher on the right shoulder,
## TTNK has FLH 0,0,100, a turret 64 in front of the middle and a barrel of 136.
func test_shipped_values_follow_the_original() -> void:
    _setup()
    for case: Array in [
        ["NOD_ROCKET_INFANTRY", Vector3(25, 135, -100)],
        ["NOD_TICK_TANK", Vector3(0, 100, -200)],
        ["GDI_LIGHT_INFANTRY", Vector3(0, 85, -80)],
    ]:
        var art: ArtData = _ef.get_entity_data(case[0]).art_data
        if art.sockets.is_empty():
            _assert_at(_fire(_shooter(art, [_weapon()])), case[1] * 2.0 / 256.0, case[0])
    _teardown()
