extends Node

# Turrets on entities spawned through EntityFactory (issue #549). test_turret_system
# builds the component by hand, so it cannot see a factory that attaches it wrongly.

const ORIGIN := Vector3(61, 0, 61)
const STEP: float = 1.0 / 60.0
## Same tolerance as TurretComponent and MovementController: 5 degrees.
const AIM_DOT: float = 0.996

var _ef: Node = null
var _root: Node3D = null
## Muzzle position of every projectile, in the order fired.
var _muzzles: Array[Vector3] = []
## Models this suite put into the cache of BatchLoader.
var _loaded: Array[String] = []


func _setup() -> void:
    _root = Node3D.new()
    _tree().root.add_child(_root)
    _muzzles.clear()
    _tree().node_added.connect(_on_node_added)


func _teardown() -> void:
    _tree().node_added.disconnect(_on_node_added)
    for entity in _root.get_children():
        BuildingManager.unregister_building_entity(entity as Node3D)
    _root.free()
    _root = null
    for path in _loaded:
        BatchLoader._cache.erase(path)
    _loaded.clear()


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _on_node_added(node: Node) -> void:
    if node is ProjectileController:
        _muzzles.append((node as ProjectileController)._spawn_origin)


func _spawn(entity_id: String, offset: Vector3, extra: Dictionary = {}) -> Node3D:
    var placement := {"world_pos": ORIGIN + offset, "player_id": 0, "parent": _root}
    placement.merge(extra, true)
    _load_models(entity_id)
    return _ef.spawn(entity_id, placement) as Node3D


## An entity is drawn once all its models are loaded. That happens in the background, and
## the runner never waits for a frame.
func _load_models(entity_id: String) -> void:
    var data: EntityData = _ef.get_entity_data(entity_id)
    for path in EntityModels.of_art(data.art_data, data.entity_type):
        if not BatchLoader.is_loaded(path):
            BatchLoader._cache[path] = load(path)
            _loaded.append(path)


func _socket(entity: Node3D, socket_id: String) -> SocketData:
    for socket in (entity.get_node("TurretComponent") as TurretComponent).get_sockets():
        if socket.id == socket_id:
            return socket
    return null


## True when `muzzle` is one barrel away from the socket, level, toward the target.
func _at_muzzle(muzzle: Vector3, entity: Node3D, socket_id: String, target: Node3D) -> bool:
    var socket := _socket(entity, socket_id)
    var turret := entity.get_node("TurretComponent") as TurretComponent
    var frame := turret.get_socket_world_transform(socket_id)
    var in_socket := frame.affine_inverse() * muzzle - socket.muzzle_offset
    if not in_socket.is_equal_approx(Vector3.FORWARD * socket.barrel_length):
        return false
    var to_target := target.global_position - frame.origin
    to_target.y = 0.0
    return (-frame.basis.z).dot(to_target.normalized()) >= AIM_DOT


## One physics tick in engine order: combat, then the turret (priority 50).
func _tick(entity: Node3D) -> void:
    entity.get_node("CombatComponent")._physics_process(STEP)
    entity.get_node("TurretComponent")._physics_process(STEP)


func _faces(pose: Transform3D, target: Node3D) -> bool:
    var to_target := target.global_position - pose.origin
    to_target.y = 0.0
    return (-pose.basis.z).normalized().dot(to_target.normalized()) >= AIM_DOT


## Every component the factory attaches to a catalogue entity sits on a node of
## the native type its script extends.
func test_factory_component_scripts_match_their_nodes() -> void:
    var reached: Dictionary = {}
    var mismatches: Dictionary = {}
    for entity_id: String in _ef._entity_cache:
        var entity := _ef.create_entity(entity_id) as Node3D
        for child in entity.get_children():
            var script := child.get_script() as Script
            if script == null:
                continue
            reached[script] = true
            if not child.is_class(script.get_instance_base_type()):
                mismatches[child.name] = child.get_class()
        entity.free()
    TestHelper.assert_eq(mismatches, {}, "script and node type match")
    TestHelper.assert_true(reached.has(TurretComponent), "the turret was reached")
    TestHelper.assert_true(reached.size() > 25, "as were the others: %d" % reached.size())


func test_spawned_mammoth_fires_from_its_sockets() -> void:
    _setup()
    var mammoth := _spawn("GDI_MAMMOTH_MK2", Vector3.ZERO)
    var target := _spawn("NOD_DEPLOYED_TICK_TANK", Vector3(12, 0, 0), {"player_id": 1})
    var turret := mammoth.get_node("TurretComponent") as TurretComponent
    var combat := mammoth.get_node("CombatComponent") as CombatComponent
    if turret == null:
        TestHelper.assert_true(false, "spawned mammoth has a TurretComponent")
        _teardown()
        return
    var body_aimed: Dictionary = {}
    combat.weapon_fired.connect(
        func(weapon: WeaponData, _t: Node3D) -> void:
            if not body_aimed.has(weapon.id):
                body_aimed[weapon.id] = _faces(mammoth.global_transform, target)
    )
    combat.set_target(target)
    _tick(mammoth)
    TestHelper.assert_eq(body_aimed.size(), 0, "nothing fires while facing 90 degrees away")
    while _muzzles.size() < 2 and mammoth.rotation_degrees.y > -89.0:
        _tick(mammoth)
    TestHelper.assert_eq(_muzzles.size(), 2, "both rocket sockets fire")
    if _muzzles.size() == 2:
        for i in 2:
            TestHelper.assert_true(
                _at_muzzle(_muzzles[i], mammoth, ["rocket_l", "rocket_r"][i], target),
                "rocket %d leaves its socket, got %s" % [i, _muzzles[i]]
            )
    TestHelper.assert_eq(
        body_aimed, {"MammothTusk": false}, "only the turrets fire before the body is aligned"
    )
    for i in 60:
        _tick(mammoth)
    TestHelper.assert_eq(
        body_aimed.get("MechRailgun"), true, "fixed rail sockets wait for the body to turn"
    )
    for socket_id: String in ["rocket_l", "rocket_r", "chaingun", "rail_l", "rail_r"]:
        TestHelper.assert_true(
            _faces(turret.get_socket_world_transform(socket_id), target),
            "%s faces the target" % socket_id
        )
    _teardown()


func test_rendered_sockets_follow_the_spawned_turret() -> void:
    _setup()
    var mammoth := _spawn("GDI_MAMMOTH_MK2", Vector3.ZERO)
    var target := _spawn("NOD_DEPLOYED_TICK_TANK", Vector3(12, 0, 0), {"player_id": 1})
    var art := mammoth.get_node("ArtComponent") as ArtComponent
    art._register_with_renderer(art.get_model_root())
    var entry: Dictionary = UnitMeshRenderer._registry.get(mammoth, {})
    TestHelper.assert_eq(entry.get("sockets", []).size(), 5, "five socket instances")
    TestHelper.assert_true(entry.get("turret") != null, "renderer reads the turret yaw")
    mammoth.get_node("CombatComponent").set_target(target)
    # 0.2 s at 180 deg/s: the body and the turrets are both still turning.
    for i in 12:
        _tick(mammoth)
    for socket: Dictionary in entry.get("sockets", []):
        var pose := UnitMeshRenderer._socket_world(mammoth, socket, entry["turret"])
        var fixed: bool = String(socket["id"]).begins_with("rail")
        var expected: float = -36.0 if fixed else -72.0
        var yaw := rad_to_deg(pose.basis.get_euler().y)
        TestHelper.assert_true(
            absf(yaw - expected) < 1.0,
            "%s drawn at %.1f degrees, expected %.1f" % [socket["id"], yaw, expected]
        )
    _teardown()


func test_spawned_structure_turret_aims_and_fires() -> void:
    _setup()
    var tank := _spawn("NOD_DEPLOYED_TICK_TANK", Vector3.ZERO)
    var target := _spawn("GDI_MAMMOTH_MK2", Vector3(10, 0, 0), {"player_id": 1})
    var drawn := tank.find_child("Socket_main", true, false) as Node3D
    if drawn == null:
        TestHelper.assert_true(false, "spawned structure draws its turret")
        _teardown()
        return
    tank.get_node("CombatComponent").set_target(target)
    _tick(tank)
    TestHelper.assert_eq(_muzzles.size(), 0, "holds fire until the turret is aimed")
    # A quarter turn at 180 deg/s takes 0.5 s.
    for i in 30:
        _tick(tank)
    TestHelper.assert_eq(_muzzles.size(), 1, "one shot")
    TestHelper.assert_true(
        _muzzles.size() == 1 and _at_muzzle(_muzzles[0], tank, "main", target),
        "from the socket, got %s" % [_muzzles]
    )
    TestHelper.assert_true(_faces(drawn.global_transform, target), "drawn turret faces the target")
    TestHelper.assert_eq(tank.rotation, Vector3.ZERO, "the structure itself does not turn")
    _teardown()


func test_powered_down_structure_holds_its_turret() -> void:
    _setup()
    var tank := _spawn("NOD_DEPLOYED_TICK_TANK", Vector3.ZERO, {"overrides": {"powered": true}})
    var target := _spawn("GDI_MAMMOTH_MK2", Vector3(10, 0, 0), {"player_id": 1})
    var turret := tank.get_node("TurretComponent") as TurretComponent
    var combat := tank.get_node("CombatComponent") as CombatComponent
    var power := tank.get_node("PowerComponent") as PowerComponent
    power.is_online = true
    combat.set_target(target)
    for i in 31:
        _tick(tank)
    TestHelper.assert_eq(_muzzles.size(), 1, "aimed and fired while online")
    power.is_online = false
    for i in 30:
        # The runner calls every tick inside one physics frame; forget the last aim.
        turret._aimed_frame.clear()
        _tick(tank)
    TestHelper.assert_true(
        _faces(turret.get_socket_world_transform("main"), target),
        "stays on its target, got yaw %.1f" % rad_to_deg(turret.get_yaw("main"))
    )
    TestHelper.assert_eq(_muzzles.size(), 1, "and holds fire")
    power.is_online = true
    combat.clear_target()
    for i in 31:
        turret._aimed_frame.clear()
        _tick(tank)
    TestHelper.assert_eq(turret.get_yaw("main"), 0.0, "online without a target it returns to rest")
    _teardown()


func test_salvo_ends_when_a_shot_kills_the_target() -> void:
    _setup()
    var weapon := WeaponData.new()
    weapon.id = "KILLER"
    weapon.damage = 1000
    weapon.attack_range = 8.0
    weapon.rate_of_fire = 60.0
    weapon.warhead = "AP"
    # Detonates in the tick it is fired.
    weapon.projectile = "Invisible"
    var weapons: Array[WeaponData] = [weapon]
    var groups: Array[WeaponMountGroupData] = [WeaponMountGroupData.new()]
    groups[0].socket_ids = PackedStringArray(["rocket_l", "rocket_r"])
    var mammoth := _spawn(
        "GDI_MAMMOTH_MK2",
        Vector3.ZERO,
        {"overrides": {"weapons": weapons, "weapon_mount_groups": groups}}
    )
    var combat := mammoth.get_node("CombatComponent") as CombatComponent
    var impacts: Array[Vector3] = []
    var on_impact := func(_type: String, position: Vector3) -> void: impacts.append(position)
    FxSystem.impact_played.connect(on_impact)
    var tough := _spawn(
        "GDI_MAMMOTH_MK2", Vector3(0, 0, -8), {"player_id": 1, "overrides": {"strength": 100000}}
    )
    combat.set_target(tough)
    # The sockets sit beside the axis of the body and turn in a little first.
    for i in 10:
        if impacts.is_empty():
            _tick(mammoth)
    TestHelper.assert_eq(impacts.size(), 2, "both sockets hit a target that survives")
    impacts.clear()
    var weak := _spawn("GDI_MAMMOTH_MK2", Vector3(0, 0, -10), {"player_id": 1})
    weak.get_node("HealthComponent").current_health = 1
    combat.set_target(weak)
    combat._channels[0].cooldown = 0.0
    _tick(mammoth)
    FxSystem.impact_played.disconnect(on_impact)
    TestHelper.assert_true(not combat.is_engaged(), "the first shot kills")
    TestHelper.assert_eq(impacts, [weak.position], "no shot lands on the shooter's own cell")
    TestHelper.assert_true(combat._channels[0].cooldown > 0.0, "the group still rearms")
    _teardown()


func test_structure_preview_draws_turret_at_its_socket() -> void:
    _setup()
    var preview := _spawn("NOD_DEPLOYED_TICK_TANK", Vector3.ZERO, {"detached": true})
    var drawn := preview.find_child("Socket_main", true, false) as Node3D
    TestHelper.assert_true(drawn != null, "preview draws its turret")
    if drawn:
        TestHelper.assert_eq(
            drawn.global_position,
            ORIGIN + _socket(preview, "main").pivot.origin,
            "at the socket without a tick"
        )
    _teardown()
