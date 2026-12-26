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


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _on_node_added(node: Node) -> void:
    if node is ProjectileController:
        _muzzles.append((node as ProjectileController)._spawn_origin)


func _spawn(entity_id: String, offset: Vector3, extra: Dictionary = {}) -> Node3D:
    var placement := {"world_pos": ORIGIN + offset, "player_id": 0, "parent": _root}
    placement.merge(extra, true)
    return _ef.spawn(entity_id, placement) as Node3D


## One physics tick in engine order: combat, then the turret (priority 50).
func _tick(entity: Node3D) -> void:
    entity.get_node("CombatComponent")._physics_process(STEP)
    entity.get_node("TurretComponent")._physics_process(STEP)


func _faces(pose: Transform3D, target: Node3D) -> bool:
    var to_target := target.global_position - pose.origin
    to_target.y = 0.0
    return (-pose.basis.z).normalized().dot(to_target.normalized()) >= AIM_DOT


## Every *_COMPONENT_SCRIPT the factory declares, attached to at least one real
## entity, sits on a node of the native type the script extends.
func test_factory_component_scripts_match_their_nodes() -> void:
    var pending: Dictionary = {}
    var constants: Dictionary = _ef.get_script().get_script_constant_map()
    for constant: String in constants:
        if constant.ends_with("_COMPONENT_SCRIPT"):
            pending[constants[constant]] = constant
    TestHelper.assert_true(pending.size() > 20, "factory component scripts found")
    var mismatches: Dictionary = {}
    for entity_id: String in _ef._entity_cache:
        var entity := _ef.create_entity(entity_id) as Node3D
        for child in entity.get_children():
            var script := child.get_script() as Script
            if script == null:
                continue
            pending.erase(script)
            if not child.is_class(script.get_instance_base_type()):
                mismatches[child.name] = child.get_class()
        entity.free()
    TestHelper.assert_eq(mismatches, {}, "script and node type match")
    TestHelper.assert_eq(pending.values(), [], "every component script was reached")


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
        var to_body := mammoth.global_transform.affine_inverse()
        for i in 2:
            var pivot := Vector3(-0.5 if i == 0 else 0.5, 0.6, 0.2)
            TestHelper.assert_true(
                (to_body * _muzzles[i]).is_equal_approx(pivot),
                "rocket %d leaves its socket, got %s" % [i, to_body * _muzzles[i]]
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
    var mesh := tank.get_node_or_null("TurretComponent/Socket_main") as MeshInstance3D
    if mesh == null:
        TestHelper.assert_true(false, "spawned structure draws its turret")
        _teardown()
        return
    tank.get_node("CombatComponent").set_target(target)
    _tick(tank)
    TestHelper.assert_eq(_muzzles.size(), 0, "holds fire until the turret is aimed")
    # A quarter turn at 180 deg/s takes 0.5 s.
    for i in 30:
        _tick(tank)
    TestHelper.assert_eq(_muzzles, [ORIGIN + Vector3(0, 0.7, 0)], "one shot, from the socket")
    TestHelper.assert_true(_faces(mesh.global_transform, target), "drawn turret faces the target")
    TestHelper.assert_eq(tank.rotation, Vector3.ZERO, "the structure itself does not turn")
    _teardown()


func test_structure_preview_draws_turret_at_its_socket() -> void:
    _setup()
    var preview := _spawn("NOD_DEPLOYED_TICK_TANK", Vector3.ZERO, {"detached": true})
    var mesh := preview.get_node_or_null("TurretComponent/Socket_main") as MeshInstance3D
    TestHelper.assert_true(mesh != null, "preview draws its turret")
    if mesh:
        TestHelper.assert_eq(
            mesh.global_position, ORIGIN + Vector3(0, 0.7, 0), "at the socket without a tick"
        )
    _teardown()
