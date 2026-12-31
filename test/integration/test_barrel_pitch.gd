extends Node

# Turret barrels that tilt up and down (issue #406). Most sockets here have the measures of
# the Nod Laser Turret: a socket 1.24 above the ground, the joint 0.31 below it, a barrel
# that ends 1.42 in front of it, and limits of -15 and 50 degrees. Expected points are
# worked out by hand or follow from what aiming means: the target is on the barrel's line.

const DIR := "user://test_barrel_pitch"
const HITBOX_SCENE: PackedScene = preload("res://scenes/components/HitboxComponent.tscn")
const GUN := "TEST_PITCH_GUN"
const TOWER := "TEST_PITCH_TOWER"
const SHELL := "TEST_PITCH_SHELL"
const CELL := Vector2i(40, 40)
const STEP: float = 1.0 / 60.0
const TIMEOUT_MSEC: int = 20000

var _ef: Node = null
var _bm: Node = null
var _root: Node3D = null
var _data: EntityData = null
var _socket: SocketData = null
var _saved_rules: Array = []


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _laser_socket() -> SocketData:
    var socket := SocketData.new()
    socket.id = "main"
    socket.pivot.origin = Vector3(0, 1.24, 0)
    socket.barrel_length = 1.42
    socket.pitch_free = true
    socket.pitch_pivot = Vector3(0, -0.31, 0)
    socket.min_pitch = -15.0
    socket.max_pitch = 50.0
    return socket


func _setup(type := EntityData.EntityType.BUILDING) -> void:
    var rules := GlobalRules.get_current()
    _saved_rules = [rules.fog_of_war, rules.shroud_enabled]
    rules.fog_of_war = false
    rules.shroud_enabled = false
    var shell := ProjectileData.new()
    shell.id = SHELL
    shell.targets_ground = true
    rules.projectiles[SHELL] = shell
    TerrainSystem.init_grid(50, 50)
    TerrainSystem.clear()
    PlayerManager._players.clear()
    PlayerManager._local_player_id = 0
    PlayerManager._init_defaults()
    DirAccess.make_dir_recursive_absolute(DIR)
    _socket = _laser_socket()
    var weapon := WeaponData.new()
    weapon.id = "TEST_PITCH_WEAPON"
    weapon.damage = 1
    weapon.attack_range = 20.0
    weapon.rate_of_fire = 30.0
    weapon.projectile = SHELL
    _data = EntityData.new()
    _data.id = GUN
    _data.entity_type = type
    _data.strength = 100
    _data.rotation_speed = 90.0
    _data.weapons = [weapon]
    _data.art_data = ArtData.new()
    _data.art_data.id = GUN
    _data.art_data.sockets = [_socket]
    _ef._entity_cache[GUN] = _data
    _root = Node3D.new()
    _tree().root.add_child(_root)


func _teardown() -> void:
    for entity in _root.get_children():
        if entity.has_meta("gun"):
            _bm.unregister_building_entity(entity as Node3D)
    _root.free()
    _ef._entity_cache.erase(GUN)
    (UnitMeshRenderer.get_node("UnitBakeQueue") as UnitBakeQueue)._queue.clear()
    for cache: Dictionary in [ModelBaker._bake_cache, BatchLoader._cache]:
        for key: String in cache.keys():
            if key.begins_with(DIR):
                cache.erase(key)
    for file in DirAccess.get_files_at(DIR):
        DirAccess.remove_absolute(DIR.path_join(file))
    var rules := GlobalRules.get_current()
    rules.projectiles.erase(SHELL)
    rules.fog_of_war = _saved_rules[0]
    rules.shroud_enabled = _saved_rules[1]
    PlayerManager._players.clear()
    PlayerManager._init_defaults()


func _spawn(cell := CELL) -> Node3D:
    var placement := {"world_pos": CellUtil.cell_to_world(cell), "player_id": 1, "parent": _root}
    var entity := _ef.spawn(GUN, placement) as Node3D
    entity.set_meta("gun", true)
    TestHelper.finish_model_loads()
    if _data.entity_type == EntityData.EntityType.VEHICLE:
        # The game does this at the end of the frame.
        var art := entity.get_node("ArtComponent") as ArtComponent
        art._register_with_renderer(art.get_model_root())
    return entity


func _turret(entity: Node3D) -> TurretComponent:
    return entity.get_node("TurretComponent") as TurretComponent


func _combat(entity: Node3D) -> CombatComponent:
    return entity.get_node("CombatComponent") as CombatComponent


func _pitch(entity: Node3D) -> float:
    return rad_to_deg(_turret(entity).get_pitch("main"))


func _assert_pitch(entity: Node3D, expected: float, msg: String) -> void:
    var pitch := _pitch(entity)
    TestHelper.assert_true(
        absf(pitch - expected) < 0.01, "%s: %.2f degrees, got %.2f" % [msg, expected, pitch]
    )


func _muzzle(entity: Node3D, mirrored := false) -> Transform3D:
    return WeaponMuzzle.resolve(entity, _data.art_data, 0, _turret(entity), "main", mirrored)


func _assert_at(got: Vector3, expected: Vector3, msg: String) -> void:
    TestHelper.assert_true(
        got.distance_to(expected) < 0.001, "%s: expected %s, got %s" % [msg, expected, got]
    )


## Aims at a point relative to the entity's place until nothing moves any more.
func _aim(entity: Node3D, offset: Vector3) -> void:
    var target := entity.global_position + offset
    for i in 100:
        _turret(entity).slew("main", target, 0.1)
        _turret(entity).elevate("main", target, 0.1)


## Something with a hitbox in the air or on the ground; beams end in its middle.
func _target(place: Vector3, height := 0.0) -> Node3D:
    var target := Node3D.new()
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.player_id = 2
    target.add_child(stats)
    var health := HealthComponent.new()
    health.name = "HealthComponent"
    target.add_child(health)
    if height > 0.0:
        var hitbox := HITBOX_SCENE.instantiate() as HitboxComponent
        hitbox.size = Vector3(1, height, 1)
        target.add_child(hitbox)
    _root.add_child(target)
    health.max_health = 100000
    health.current_health = 100000
    target.global_position = place
    return target


## Runs combat and then the turret's own pass, as in a physics tick.
func _tick(entity: Node3D, delta := STEP) -> void:
    _turret(entity)._aimed_frame.clear()
    _combat(entity)._physics_process(delta)
    _turret(entity)._physics_process(delta)


# --- Aiming ------------------------------------------------------------------


func test_known_angles() -> void:
    _setup()
    # A plain barrel of 5 with the joint in the pivot. 3 up on 4 ahead makes a hypotenuse of 5.
    _socket.pivot.origin = Vector3(0, 1, 0)
    _socket.pitch_pivot = Vector3.ZERO
    _socket.barrel_length = 5.0
    var entity := _spawn()
    var place := entity.global_position
    _aim(entity, Vector3(0, 31, -40))
    _assert_pitch(entity, 36.87, "3 up on 4 ahead")
    _assert_at(_muzzle(entity).origin - place, Vector3(0, 4, -4), "the tip")
    # The same to the west: the barrel turns first and tilts then.
    _aim(entity, Vector3(-40, 31, 0))
    _assert_pitch(entity, 36.87, "the same to the west")
    _assert_at(_muzzle(entity).origin - place, Vector3(-4, 4, 0), "the tip in the west")
    _aim(entity, Vector3(0, -9, -100))
    _assert_pitch(entity, -5.71, "10 down on 100 ahead")
    _teardown()


func test_muzzle_turns_about_a_joint_below_the_socket() -> void:
    _setup()
    var entity := _spawn()
    var place := entity.global_position
    _assert_at(_muzzle(entity).origin - place, Vector3(0, 1.24, -1.42), "level")
    # Far above the limit of 50 degrees. From the joint the tip is 1.42 ahead and 0.31 up:
    # 1.42 cos 50 - 0.31 sin 50 = 0.6753 and 0.31 cos 50 + 1.42 sin 50 = 1.2870.
    _aim(entity, Vector3(0, 100, -10))
    _assert_pitch(entity, 50.0, "upper limit")
    _assert_at(_muzzle(entity).origin - place, Vector3(0, 2.2170, -0.6753), "tilted up")
    _aim(entity, Vector3(0, -100, -10))
    _assert_pitch(entity, -15.0, "lower limit")
    _teardown()


func test_barrel_line_goes_through_the_target() -> void:
    _setup()
    var joints: Array[Vector3] = [Vector3.ZERO, Vector3(0, -0.31, 0), Vector3(0, 0.2, -0.6)]
    var rests: Array[Basis] = [Basis.IDENTITY, Basis(Vector3.RIGHT, deg_to_rad(10.0))]
    var bodies: Array[Basis] = [
        Basis.IDENTITY,
        Basis(Vector3.UP, 0.7),
        Basis(Vector3.UP, 2.5) * Basis(Vector3.RIGHT, deg_to_rad(20.0)),
        Basis(Vector3(1, 0, 1).normalized(), deg_to_rad(-15.0)),
    ]
    _socket.min_pitch = -80.0
    _socket.max_pitch = 80.0
    var entity := _spawn()
    var checked := 0
    for joint in joints:
        for rest in rests:
            _socket.pitch_pivot = joint
            _socket.muzzle_offset = Vector3(0, 0.1, 0)
            _socket.pivot.basis = rest
            for body in bodies:
                entity.global_transform = Transform3D(body, entity.global_position)
                for offset: Vector3 in [
                    Vector3(3, 0.2, 1), Vector3(-8, 6, 5), Vector3(0, -2, -12), Vector3(5, 9, 7)
                ]:
                    _aim(entity, offset)
                    var muzzle := _muzzle(entity)
                    var target := entity.global_position + offset
                    var along := (target - muzzle.origin).normalized()
                    var miss := rad_to_deg(along.angle_to(-muzzle.basis.z))
                    TestHelper.assert_true(
                        miss < 0.1,
                        "joint %s, rest %s, target %s: off by %.3f" % [joint, rest, offset, miss]
                    )
                    checked += 1
    TestHelper.assert_eq(checked, 96, "every case ran")
    _teardown()


func test_targets_on_top_of_the_turret_stay_within_the_limits() -> void:
    _setup()
    var entity := _spawn()
    for offset: Vector3 in [
        Vector3(0, 9, 0),
        Vector3(0, 0.93, 0),
        Vector3(0, 1.24, 0),
        Vector3(0, 0, 0),
        Vector3(0, 1.1, -0.01),
        Vector3(0.05, 0.9, 0)
    ]:
        _aim(entity, offset)
        var pitch := _pitch(entity)
        TestHelper.assert_true(
            pitch >= -15.001 and pitch <= 50.001, "%s gives %.2f degrees" % [offset, pitch]
        )
    _aim(entity, Vector3(0, 9, 0))
    _assert_pitch(entity, 50.0, "straight above")
    _teardown()


func test_pitch_moves_at_the_rotation_speed_and_then_holds() -> void:
    _setup()
    var entity := _spawn()
    var turret := _turret(entity)
    var target := entity.global_position + Vector3(0, 100, -10)
    var aimed: Array[bool] = []
    for expected: float in [9.0, 18.0, 27.0, 36.0, 45.0, 50.0]:
        aimed.append(turret.elevate("main", target, 0.1))
        _assert_pitch(entity, expected, "90 degrees per second")
    TestHelper.assert_eq(aimed[0], false, "far from its aim")
    TestHelper.assert_eq(aimed[5], true, "aimed at the limit, though the target is above it")
    var changes := [0]
    turret.aim_changed.connect(func(_id: String) -> void: changes[0] += 1)
    for i in 20:
        turret.elevate("main", target, 0.1)
    TestHelper.assert_eq(changes[0], 0, "and does not tremble there")
    # A small bob of the target is followed and not jumped to.
    turret.elevate("main", entity.global_position + Vector3(0, 1.24, -40), 0.01)
    _assert_pitch(entity, 49.1, "0.9 degrees in a hundredth of a second")
    _teardown()


func test_without_a_target_the_barrel_goes_back_to_rest() -> void:
    _setup()
    _socket.rest_pitch = 20.0
    var entity := _spawn()
    var turret := _turret(entity)
    _assert_pitch(entity, 20.0, "starts at rest")
    _aim(entity, Vector3(0, 1.24, -30))
    _assert_pitch(entity, 0.0, "level target")
    TestHelper.assert_true(turret.is_physics_processing(), "aiming wakes the turret")
    turret._aimed_frame.clear()
    turret._physics_process(0.1)
    _assert_pitch(entity, 9.0, "on its way back")
    TestHelper.assert_true(turret.is_physics_processing(), "awake while it moves")
    for i in 3:
        turret._physics_process(0.1)
    _assert_pitch(entity, 20.0, "back at rest")
    TestHelper.assert_true(not turret.is_physics_processing(), "asleep at rest")
    _teardown()


func test_power_loss_holds_the_pitch() -> void:
    _setup()
    _data.powered = true
    var entity := _spawn()
    var power := entity.get_node("PowerComponent") as PowerComponent
    power.is_online = true
    _aim(entity, Vector3(0, 100, -10))
    _turret(entity)._aimed_frame.clear()
    power.is_online = false
    _turret(entity)._physics_process(0.1)
    _assert_pitch(entity, 50.0, "without power it holds still")
    power.is_online = true
    _turret(entity)._physics_process(0.1)
    _assert_pitch(entity, 41.0, "with power it goes back")
    _teardown()


func test_socket_without_the_flag_does_not_tilt() -> void:
    _setup()
    _socket.pitch_free = false
    _socket.rest_pitch = 30.0
    var entity := _spawn()
    var target := _target(entity.global_position + Vector3(0, 12, -10))
    _combat(entity).set_target(target)
    for i in 30:
        _tick(entity)
    _assert_pitch(entity, 0.0, "stays level")
    _assert_at(
        _muzzle(entity).origin - entity.global_position, Vector3(0, 1.24, -1.42), "and its muzzle"
    )
    TestHelper.assert_true(
        _turret(entity).elevate("main", target.global_position, 0.1), "counts as aimed"
    )
    _teardown()


# --- Firing ------------------------------------------------------------------


func test_shot_waits_for_the_barrel_and_leaves_its_tip() -> void:
    _setup()
    var entity := _spawn()
    # An aircraft 2 high: its middle is 9 above the ground, 8.07 above the joint.
    var target := _target(entity.global_position + Vector3(0, 8, -12), 2.0)
    var starts: Array[Vector3] = []
    var on_node := func(node: Node) -> void:
        if node is ProjectileController:
            node.ready.connect(
                func() -> void: starts.append((node as Node3D).global_position), CONNECT_ONE_SHOT
            )
    _tree().node_added.connect(on_node)
    _combat(entity).set_target(target)
    var ticks := 0
    while starts.is_empty() and ticks < 120:
        _tick(entity)
        ticks += 1
    _tree().node_added.disconnect(on_node)
    TestHelper.assert_eq(starts.size(), 1, "one shot")
    # About 33 degrees at 1.5 degrees per tick, less the tolerance of 5 degrees.
    TestHelper.assert_true(ticks > 15 and ticks < 25, "after the barrel is up: %d ticks" % ticks)
    if not starts.is_empty():
        _assert_at(starts[0], _muzzle(entity).origin, "from the tip")
        TestHelper.assert_true(
            starts[0].y - entity.global_position.y > 1.7, "which is up: %s" % starts[0]
        )
    for i in 30:
        _tick(entity)
    var muzzle := _muzzle(entity)
    var middle := target.global_position + Vector3.UP
    TestHelper.assert_true(
        (middle - muzzle.origin).normalized().dot(-muzzle.basis.z) > 0.99999,
        "the barrel points at the middle of the target"
    )
    _teardown()


func test_targets_outside_the_limits_are_fired_at() -> void:
    for yaw_free: bool in [true, false]:
        for offset: Vector3 in [Vector3(0, 40, -8), Vector3(0, -30, -8)]:
            _setup()
            _socket.yaw_free = yaw_free
            var entity := _spawn()
            _combat(entity).set_target(_target(entity.global_position + offset))
            var fired := [0]
            _combat(entity).weapon_fired.connect(
                func(_w: WeaponData, _t: Node3D) -> void: fired[0] += 1
            )
            _tick(entity)
            var early: int = fired[0]
            for i in 60:
                _tick(entity)
            var name := "turns %s, %s" % [yaw_free, offset]
            TestHelper.assert_eq(early, 0, name + ": waits for the barrel")
            TestHelper.assert_true(fired[0] > 0, name + ": fires at the limit")
            _assert_pitch(entity, 50.0 if offset.y > 0.0 else -15.0, name)
            _teardown()


func test_both_barrels_of_a_pair_tilt() -> void:
    _setup()
    _socket.muzzle_offset = Vector3(0.25, 0, 0)
    var entity := _spawn()
    _aim(entity, Vector3(0, 100, -10))
    var place := entity.global_position
    _assert_at(_muzzle(entity).origin - place, Vector3(0.25, 2.2170, -0.6753), "right")
    _assert_at(_muzzle(entity, true).origin - place, Vector3(-0.25, 2.2170, -0.6753), "left")
    _teardown()


# --- Models ------------------------------------------------------------------


func _box(node_name: String, size: Vector3, place: Vector3) -> MeshInstance3D:
    var node := MeshInstance3D.new()
    node.name = node_name
    node.position = place
    node.mesh = BoxMesh.new()
    (node.mesh as BoxMesh).size = size
    return node


## A turret as Blender exports it: a swivel base, and in it the barrel with its origin on the
## joint. A coil hangs on the barrel, a second marked object stands beside the base.
func _save_turret(barrel_name := "barrel__pitch") -> String:
    var root := Node3D.new()
    var base := _box("Base", Vector3(0.6, 0.4, 0.6), Vector3(0, -0.2, 0))
    var barrel := Node3D.new()
    barrel.name = barrel_name
    barrel.position = Vector3(0, -0.11, 0)
    # Relative to the turret the joint is at -0.31, the pipe at 0 and it ends at -1.42.
    var pipe := _box("Pipe", Vector3(0.1, 0.1, 1.42), Vector3(0, 0.31, -0.71))
    var coil := _box("Coil", Vector3(0.2, 0.2, 0.2), Vector3(0, 0, 0.5))
    var sight := _box(barrel_name + "_001", Vector3(0.1, 0.1, 0.1), Vector3(0.3, 0, 0))
    root.add_child(base)
    base.add_child(barrel)
    barrel.add_child(pipe)
    pipe.add_child(coil)
    root.add_child(sight)
    for node: Node in [base, barrel, pipe, coil, sight]:
        node.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    var path := DIR.path_join("turret_%s.tscn" % barrel_name)
    TestHelper.assert_eq(ResourceSaver.save(scene, path), OK, "the turret is saved")
    _socket.model_path = path
    return path


func _find(scope: Node, node_name: String) -> Node3D:
    return scope.find_child(node_name, true, false) as Node3D


## Checks a turret drawn as nodes at the upper limit against points worked out by hand.
func _assert_drawn_up(entity: Node3D, msg: String) -> void:
    var place := entity.global_position
    var pipe := _find(entity, "Pipe")
    _assert_at(
        pipe.global_transform * Vector3(0, 0, -0.71) - place,
        Vector3(0, 2.2170, -0.6753),
        msg + ": end of the pipe"
    )
    _assert_at(_find(entity, "Base").global_position - place, Vector3(0, 1.04, 0), msg + ": base")
    TestHelper.assert_true(
        _find(entity, "Base").global_basis.is_equal_approx(Basis.IDENTITY), msg + ": base is level"
    )
    for node_name: String in ["Coil", "barrel__pitch_001"]:
        TestHelper.assert_true(
            _find(entity, node_name).global_basis.is_equal_approx(pipe.global_basis),
            "%s: %s tilts too" % [msg, node_name]
        )


func test_structure_tilts_the_marked_part_only() -> void:
    _setup()
    _save_turret()
    var entity := _spawn()
    var place := entity.global_position
    TestHelper.assert_true(_find(entity, "Pipe") != null, "the turret is drawn")
    _assert_at(_find(entity, "Pipe").global_position - place, Vector3(0, 1.24, -0.71), "at rest")
    _assert_at(
        _find(entity, "barrel__pitch_001").global_position - place, Vector3(0.3, 1.24, 0), "sight"
    )
    _aim(entity, Vector3(0, 100, -10))
    _assert_drawn_up(entity, "intact")
    _aim(entity, Vector3(-10, 100, 0))
    _assert_at(
        _find(entity, "Pipe").global_transform * Vector3(0, 0, -0.71),
        _muzzle(entity).origin,
        "it also turns, and the pipe ends at the muzzle"
    )
    _teardown()


func test_barrel_on_the_damaged_body_and_after_a_buildup() -> void:
    _setup()
    _save_turret()
    var body := PackedScene.new()
    var body_root := Node3D.new()
    body_root.position = Vector3(0.2, 0.1, 0)
    body.pack(body_root)
    body_root.free()
    for part: String in ["body", "damaged"]:
        ResourceSaver.save(body, DIR.path_join(part + ".tscn"))
    _data.art_data.model_path = DIR.path_join("body.tscn")
    _data.art_data.damaged_model_path = DIR.path_join("damaged.tscn")
    var entity := _spawn()
    _aim(entity, Vector3(0, 100, -10))
    var art := entity.get_node("ArtComponent") as ArtComponent
    var health := entity.get_node("HealthComponent") as HealthComponent
    var intact := art.get_model_root()
    health.current_health = 20
    TestHelper.assert_true(art.get_model_root() != intact, "the damaged body shows")
    _assert_drawn_up(entity, "damaged")
    health.current_health = 100
    _assert_drawn_up(entity, "repaired")
    # While a clip covers the structure the body is hidden, and the turret moves on.
    art._cover = {"node": null}
    art.refresh_visual()
    TestHelper.assert_true(not _find(entity, "Pipe").is_visible_in_tree(), "hidden by a clip")
    _aim(entity, Vector3(0, 1.24, -30))
    _aim(entity, Vector3(0, 100, -10))
    art._cover = {}
    art.refresh_visual()
    TestHelper.assert_true(_find(entity, "Pipe").is_visible_in_tree(), "shown again")
    _assert_drawn_up(entity, "after the clip")
    _teardown()


func test_turret_without_a_mark_tilts_as_a_whole() -> void:
    _setup()
    for has_model: bool in [true, false]:
        if has_model:
            _save_turret("gun")
        else:
            _socket.model_path = ""
            _socket.placeholder_size = Vector3(0.2, 0.2, 1.0)
        var entity := _spawn()
        _aim(entity, Vector3(0, 100, -10))
        var meshes := _find(entity, "Socket_main").find_children("*", "MeshInstance3D", true, false)
        TestHelper.assert_eq(meshes.size(), 4 if has_model else 1, "model %s" % has_model)
        for mesh: MeshInstance3D in meshes:
            TestHelper.assert_true(
                mesh.global_transform.basis.is_equal_approx(Basis(Vector3.RIGHT, deg_to_rad(50.0))),
                "model %s: %s tilts" % [has_model, mesh.name]
            )
        _bm.unregister_building_entity(entity)
        entity.free()
    _teardown()


## Every instance that the unit's turret is drawn with: {mesh, pose}. The pose is asked from
## the renderer, because the headless server does not keep the transforms of instances.
func _instances(entity: Node3D) -> Array[Dictionary]:
    var drawn: Array[Dictionary] = []
    for part: Dictionary in UnitMeshRenderer._registry.get(entity, {}).get("sockets", []):
        var bucket: Dictionary = UnitMeshRenderer._buckets[part["region"]][part["key"]]
        var pose := UnitMeshRenderer._socket_world(entity, part, _turret(entity))
        drawn.append({"mesh": (bucket["multimesh"] as MultiMesh).mesh, "pose": pose})
    return drawn


func test_unit_draws_the_barrel_as_an_instance_of_its_own() -> void:
    _setup(EntityData.EntityType.VEHICLE)
    UnitMeshRenderer.clear_all()
    _save_turret()
    var entity := _spawn()
    var place := entity.global_position
    TestHelper.assert_true(UnitMeshRenderer._registry.has(entity), "drawn as an instance")
    var drawn := _instances(entity)
    TestHelper.assert_eq(drawn.size(), 2, "base and barrel")
    if drawn.size() == 2:
        var base: AABB = drawn[0]["mesh"].get_aabb()
        var barrel: AABB = drawn[1]["mesh"].get_aabb()
        TestHelper.assert_true(
            base.is_equal_approx(AABB(Vector3(-0.3, -0.4, -0.3), Vector3(0.6, 0.4, 0.6))),
            "the base has the swivel only: %s" % base
        )
        _assert_at(barrel.position, Vector3(-0.1, -0.1, -1.42), "the barrel has the rest")
        _aim(entity, Vector3(0, 100, -10))
        drawn = _instances(entity)
        _assert_at(drawn[0]["pose"].origin - place, Vector3(0, 1.24, 0), "the base")
        TestHelper.assert_true(
            drawn[0]["pose"].basis.is_equal_approx(Basis.IDENTITY), "does not tilt"
        )
        _assert_at(
            drawn[1]["pose"] * Vector3(0, 0, -1.42) - place,
            Vector3(0, 2.2170, -0.6753),
            "the end of the barrel is up"
        )
    UnitMeshRenderer.clear_all()
    _teardown()


func test_unit_without_a_mark_or_model_tilts_as_a_whole() -> void:
    _setup(EntityData.EntityType.VEHICLE)
    for has_model: bool in [true, false]:
        UnitMeshRenderer.clear_all()
        if has_model:
            _save_turret("gun")
        else:
            _socket.model_path = ""
            _socket.placeholder_size = Vector3(0.2, 0.2, 1.0)
        var entity := _spawn()
        _aim(entity, Vector3(0, 100, -10))
        var drawn := _instances(entity)
        TestHelper.assert_eq(drawn.size(), 1, "model %s: one instance" % has_model)
        if not drawn.is_empty():
            _assert_at(
                drawn[0]["pose"] * Vector3(0, 0, -1.42) - entity.global_position,
                Vector3(0, 2.2170, -0.6753),
                "model %s: it tilts" % has_model
            )
        UnitMeshRenderer.clear_all()
        entity.free()
    _teardown()


func test_unit_that_only_turns_is_one_instance() -> void:
    _setup(EntityData.EntityType.VEHICLE)
    UnitMeshRenderer.clear_all()
    _save_turret()
    _socket.pitch_free = false
    var entity := _spawn()
    _aim(entity, Vector3(0, 100, -10))
    var drawn := _instances(entity)
    TestHelper.assert_eq(drawn.size(), 1, "the marks mean nothing without the flag")
    if not drawn.is_empty():
        TestHelper.assert_true(drawn[0]["pose"].basis.is_equal_approx(Basis.IDENTITY), "level")
        TestHelper.assert_eq(
            ModelBaker.bake_key(_socket.model_path),
            UnitMeshRenderer._registry[entity]["sockets"][0]["key"],
            "in the same bucket as before"
        )
    UnitMeshRenderer.clear_all()
    _teardown()


func test_both_parts_are_baked_ahead_of_time() -> void:
    _setup(EntityData.EntityType.VEHICLE)
    var path := _save_turret()
    var queue := UnitMeshRenderer.get_node("UnitBakeQueue") as UnitBakeQueue
    queue._on_model_loaded(path)
    var start := Time.get_ticks_msec()
    while queue.is_processing() and Time.get_ticks_msec() - start < TIMEOUT_MSEC:
        queue._process(STEP)
        OS.delay_msec(1)
    for part: TurretBarrel.Part in [TurretBarrel.Part.BASE, TurretBarrel.Part.BARREL]:
        var key := ModelBaker.bake_key(path, [], part)
        TestHelper.assert_true(ModelBaker.is_baked(key), "part %d is baked" % part)
    TestHelper.assert_true(
        not ModelBaker.is_baked(ModelBaker.bake_key(path)), "and not the turret in one piece"
    )
    _teardown()


# --- Fog and upgrades --------------------------------------------------------


func _look() -> int:
    var key: int = ShroudSystem.register_revealer(0, CELL, 5, 0.0, true)
    ShroudSystem.resolve_dirty()
    return key


func _look_away(key: int) -> void:
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()


## An empty body, so that only the turret of a structure can be seen.
func _save_body(file: String) -> String:
    var root := Node3D.new()
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    var path := DIR.path_join(file)
    TestHelper.assert_eq(ResourceSaver.save(scene, path), OK, "%s is saved" % file)
    return path


func test_fog_ghost_keeps_the_tilt_as_last_seen() -> void:
    _setup()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = true
    rules.shroud_enabled = true
    var insets := [
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset,
    ]
    BoundsSystem.apply_saved_bounds({})
    TerrainSystem.init_grid(50, 50)
    _save_turret()
    _data.art_data.model_path = _save_body("body.tscn")
    _data.art_data.damaged_model_path = _save_body("damaged.tscn")
    var depot := GhostDepot.get_instance()
    var entity := _spawn()
    var place := entity.global_position
    var key := _look()
    _aim(entity, Vector3(0, 100, -10))
    _look_away(key)
    TestHelper.assert_true(depot.has_ghost(entity), "the enemy structure is a ghost")
    TestHelper.assert_true(_find(depot, "Pipe") != null, "that has the barrel")
    if _find(depot, "Pipe"):
        # What happens unseen: the barrel goes down to its lower limit, and the body breaks.
        _aim(entity, Vector3(0, -100, -10))
        (entity.get_node("HealthComponent") as HealthComponent).current_health = 20
        _assert_at(
            _find(depot, "Pipe").global_transform * Vector3(0, 0, -0.71) - place,
            Vector3(0, 2.2170, -0.6753),
            "the ghost keeps its barrel up"
        )
        key = _look()
        TestHelper.assert_true(not depot.has_ghost(entity), "released by a look")
        # 0.93 + 0.31 cos 15 - 1.42 sin 15 = 0.8619 and 1.42 cos 15 + 0.31 sin 15 = 1.4518.
        _assert_at(
            _find(entity, "Pipe").global_transform * Vector3(0, 0, -0.71) - place,
            Vector3(0, 0.8619, -1.4518),
            "which shows where the barrel is now"
        )
        TestHelper.assert_true(_find(entity, "Pipe").is_visible_in_tree(), "on the damaged body")
        _look_away(key)
    depot.release_all()
    BoundsSystem.left_inset = insets[0]
    BoundsSystem.right_inset = insets[1]
    BoundsSystem.top_inset = insets[2]
    BoundsSystem.bottom_inset = insets[3]
    _teardown()


## The gun as an upgrade of a tower, like the SAM of the component tower.
func test_gun_on_an_upgraded_tower_tilts() -> void:
    _setup()
    _save_turret()
    _data.powers_up_building = TOWER
    var tower_data := EntityData.new()
    tower_data.id = TOWER
    tower_data.entity_type = EntityData.EntityType.BUILDING
    tower_data.strength = 100
    tower_data.rotation_speed = 45.0
    tower_data.upgrade_slots = 1
    tower_data.art_data = ArtData.new()
    tower_data.art_data.id = TOWER
    tower_data.art_data.model_path = _save_body("body.tscn")
    tower_data.art_data.damaged_model_path = _save_body("damaged.tscn")
    tower_data.art_data.power_up1_loc = Vector3(0.5, 2.0, 0)
    _ef._entity_cache[TOWER] = tower_data
    var placement := {"world_pos": CellUtil.cell_to_world(CELL), "player_id": 1, "parent": _root}
    var tower := _ef.spawn(TOWER, placement) as Node3D
    tower.set_meta("gun", true)
    TestHelper.finish_model_loads()
    var host := UpgradeHostComponent.of(tower)
    TestHelper.assert_true(host.install(_data), "the gun is plugged in")
    var target := tower.global_position + Vector3(0.5, 100, -10)
    _turret(tower).elevate("main", target, 0.1)
    _assert_pitch(tower, 4.5, "at the speed of the tower, not at the 90 of the gun")
    _aim(tower, Vector3(0.5, 100, -10))
    # The tip of the laser turret at 50 degrees, moved by the place of the upgrade.
    var tip := tower.global_position + Vector3(0.5, 4.2170, -0.6753)
    _assert_at(_muzzle(tower).origin, tip, "muzzle")
    var health := tower.get_node("HealthComponent") as HealthComponent
    for hits: int in [100, 20]:
        health.current_health = hits
        var pipe := _find(tower, "Pipe")
        TestHelper.assert_true(pipe.is_visible_in_tree(), "drawn at health %d" % hits)
        _assert_at(pipe.global_transform * Vector3(0, 0, -0.71), tip, "barrel at %d" % hits)
    host.remove_last()
    TestHelper.assert_true(_find(tower, "Pipe") == null, "gone with the upgrade")
    host.install(_data)
    _assert_at(
        _find(tower, "Pipe").global_transform * Vector3(0, 0, -0.71),
        tower.global_position + Vector3(0.5, 3.24, -1.42),
        "a new one starts at rest"
    )
    _ef._entity_cache.erase(TOWER)
    _teardown()


# --- Data --------------------------------------------------------------------


func test_validation_of_the_limits() -> void:
    var art := ArtData.new()
    art.id = "TEST_LIMITS"
    var socket := _laser_socket()
    art.sockets = [socket]
    TestHelper.assert_eq(art.validate().size(), 0, "the laser turret is valid")
    # min, max, rest
    for limits: Vector3 in [
        Vector3(20, 10, 15),
        Vector3(-15, 50, 60),
        Vector3(-15, 50, -20),
        Vector3(-100, 50, 0),
        Vector3(-15, 95, 0)
    ]:
        socket.min_pitch = limits.x
        socket.max_pitch = limits.y
        socket.rest_pitch = limits.z
        socket.pitch_free = true
        var errors := art.validate()
        TestHelper.assert_eq(errors.size(), 1, "%s is an error" % limits)
        if not errors.is_empty():
            TestHelper.assert_true("TEST_LIMITS" in errors[0], "that names the art")
        socket.pitch_free = false
        TestHelper.assert_eq(art.validate().size(), 0, "%s does not matter when fixed" % limits)


## What is wrong with the joint of a socket's model, or "".
func _joint_error(socket: SocketData, scene: PackedScene) -> String:
    var model := scene.instantiate() as Node3D
    var error := ""
    var marked := TurretBarrel.find(model)
    if marked.is_empty():
        error = "no object is called %s..." % TurretBarrel.MARK
    else:
        error = "pitch_pivot %s is not the origin of a marked object" % socket.pitch_pivot
        for node in marked:
            # The axis runs from side to side, so x does not matter.
            var off := TurretBarrel._pose_in(model, node).origin - socket.pitch_pivot
            if Vector2(off.y, off.z).length() < 0.01:
                error = ""
    model.free()
    return error


func test_joint_check_finds_a_wrong_joint() -> void:
    _setup()
    var good := load(_save_turret()) as PackedScene
    TestHelper.assert_eq(_joint_error(_socket, good), "", "the joint of the model")
    _socket.pitch_pivot.y = -0.28
    TestHelper.assert_true("pitch_pivot" in _joint_error(_socket, good), "3 cm off")
    var bare := load(_save_turret("gun")) as PackedScene
    TestHelper.assert_true("barrel__" in _joint_error(_socket, bare), "no mark")
    _teardown()


func test_game_models_have_the_joint_of_their_art_data() -> void:
    var sockets := 0
    for data: EntityData in _ef.get_entities().values():
        if data.art_data == null:
            continue
        for socket in data.art_data.sockets:
            sockets += 1
            if socket.pitch_free and ResourceLoader.exists(socket.model_path):
                var error := _joint_error(socket, load(socket.model_path) as PackedScene)
                TestHelper.assert_eq(error, "", "%s, socket %s" % [data.id, socket.id])
    TestHelper.assert_true(sockets > 5, "the game's sockets were checked: %d" % sockets)
