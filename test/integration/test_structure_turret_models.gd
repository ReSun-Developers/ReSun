extends Node

# Turret models on structures (issue #552): the model at the socket, and the visual
# states a turret shares with the structure's body.

const GUN := "TEST_GUN_TOWER"
const BODY := "res://__turret_body__.tscn"
const DAMAGED := "res://__turret_damaged__.tscn"
const TURRET := "res://__turret_model__.tscn"
const CLIP := "res://__turret_clip__.tscn"
const REAL_MODEL := "res://games/ts/assets/models/nod_buggy01.glb"
const CELL := Vector2i(40, 40)
const PIVOT := Vector3(0.5, 1.5, -0.25)
const RED := Color8(200, 30, 10)
const BLUE := Color8(10, 40, 220)
const STEP: float = 1.0 / 60.0

var _ef: Node = null
var _bm: Node = null
var _root: Node3D = null
var _socket: SocketData = null
var _saved_rules: Array = []
var _saved_insets: Array = []


## A mesh `mesh_name` under a root that has an offset of its own, as an exported
## model may have, with a gated light. The material has a team mask when asked.
func _scene(mesh_name: String, offset: Vector3, masked := true) -> PackedScene:
    var root := Node3D.new()
    root.name = mesh_name + "Root"
    root.position = offset
    var material := StandardMaterial3D.new()
    material.emission_enabled = true
    material.emission = Color.ORANGE
    material.emission_energy_multiplier = 2.0
    if masked:
        var image := Image.create(4, 4, false, Image.FORMAT_RGBA8)
        image.fill(Color(0.9, 0.9, 0.9, 0.5))
        material.albedo_texture = ImageTexture.create_from_image(image)
    var mesh := MeshInstance3D.new()
    mesh.name = mesh_name
    mesh.mesh = BoxMesh.new()
    (mesh.mesh as BoxMesh).material = material
    root.add_child(mesh)
    mesh.owner = root
    var light := OmniLight3D.new()
    light.name = mesh_name + "Light"
    light.omni_range = 4096.0
    root.add_child(light)
    light.owner = root
    return _pack(root)


func _clip_scene() -> PackedScene:
    var root := Node3D.new()
    var mesh := MeshInstance3D.new()
    mesh.name = "Unfolding"
    mesh.mesh = BoxMesh.new()
    root.add_child(mesh)
    mesh.owner = root
    var library := AnimationLibrary.new()
    var animation := Animation.new()
    animation.length = 1.0
    library.add_animation("unfold", animation)
    var player := AnimationPlayer.new()
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    return _pack(root)


func _pack(root: Node) -> PackedScene:
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _setup(masked := true) -> void:
    var rules := GlobalRules.get_current()
    _saved_rules = [rules.fog_of_war, rules.shroud_enabled]
    rules.fog_of_war = false
    rules.shroud_enabled = false
    TerrainSystem.init_grid(50, 50)
    TerrainSystem.clear()
    PlayerManager._players.clear()
    PlayerManager._local_player_id = 0
    PlayerManager._init_defaults()
    PlayerManager.get_player_data(1).color = RED
    PlayerManager.get_player_data(2).color = BLUE
    BatchLoader._cache[BODY] = _scene("Body", Vector3(0, 0.3, 0), masked)
    BatchLoader._cache[DAMAGED] = _scene("Damaged", Vector3(0.2, 0, 0), masked)
    BatchLoader._cache[TURRET] = _scene("Gun", Vector3.ZERO, masked)
    _socket = SocketData.new()
    _socket.id = "main"
    _socket.pivot.origin = PIVOT
    _socket.model_path = TURRET
    var art := ArtData.new()
    art.id = GUN
    art.is_remappable = true
    art.model_path = BODY
    art.damaged_model_path = DAMAGED
    art.sockets = [_socket]
    var data: EntityData = _ef.get_entity_data("NOD_DEPLOYED_TICK_TANK").duplicate()
    data.id = GUN
    data.art_data = art
    data.strength = 100
    data.powered = true
    data.power = 0
    _ef._entity_cache[GUN] = data
    _root = Node3D.new()
    _tree().root.add_child(_root)


func _teardown() -> void:
    for entity in _root.get_children():
        _bm.unregister_building_entity(entity as Node3D)
    _root.free()
    _root = null
    _ef._entity_cache.erase(GUN)
    for path: String in [BODY, DAMAGED, TURRET, CLIP]:
        BatchLoader._cache.erase(path)
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _saved_rules[0]
    rules.shroud_enabled = _saved_rules[1]
    PlayerManager._players.clear()
    PlayerManager._init_defaults()


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _spawn(cell := CELL, player_id := 1, extra: Dictionary = {}) -> Node3D:
    var placement := {
        "world_pos": CellUtil.cell_to_world(cell), "player_id": player_id, "parent": _root
    }
    placement.merge(extra)
    var entity := _ef.spawn(GUN, placement) as Node3D
    var power := entity.get_node("PowerComponent") as PowerComponent
    power.is_online = true
    return entity


func _turret(entity: Node3D) -> TurretComponent:
    return entity.get_node("TurretComponent") as TurretComponent


func _art(entity: Node3D) -> ArtComponent:
    return entity.get_node("ArtComponent") as ArtComponent


## Turns the turret by 18 degrees per step toward the west or the east.
func _aim(entity: Node3D, direction: Vector3, steps := 1) -> void:
    for i in steps:
        _turret(entity).slew("main", entity.global_position + direction * 1000.0, 0.1)


func _find(scope: Node, node_name: String) -> Node3D:
    return scope.find_child(node_name, true, false) as Node3D


func _shown(scope: Node, node_name: String) -> bool:
    var node: Node = _find(scope, node_name)
    if node == null:
        return false
    while node is Node3D:
        if not (node as Node3D).visible:
            return false
        node = node.get_parent()
    return true


## World yaw in degrees of the drawn gun.
func _drawn_yaw(scope: Node) -> float:
    return rad_to_deg(_find(scope, "Gun").global_transform.basis.get_euler().y)


func _assert_yaw(scope: Node, expected: float, msg: String) -> void:
    var yaw := _drawn_yaw(scope)
    TestHelper.assert_true(absf(yaw - expected) < 0.01, "%s: %.2f degrees" % [msg, yaw])


## Owner colour of the gun as RRGGBB, decoded as documented: 1 + 0xRRGGBB.
func _color(scope: Node) -> String:
    var value: Variant = (_find(scope, "Gun") as MeshInstance3D).get_instance_shader_parameter(
        "team_color"
    )
    return "unset" if value == null else "%06x" % (int(value) - 1)


func _material(scope: Node) -> Material:
    return (_find(scope, "Gun") as MeshInstance3D).get_active_material(0)


## Emission the gun ends up with, for either kind of material.
func _glow(scope: Node) -> float:
    var mesh := _find(scope, "Gun") as MeshInstance3D
    var plain := _material(scope) as StandardMaterial3D
    if plain:
        return plain.emission_energy_multiplier
    var energy: float = (_material(scope) as ShaderMaterial).get_shader_parameter("emission_energy")
    var gate: Variant = mesh.get_instance_shader_parameter("emission_scale")
    return energy * (1.0 if gate == null else float(gate))


func _set_owner(entity: Node3D, player_id: int) -> void:
    (entity.get_node("StatsComponent") as StatsComponent).player_id = player_id


func _set_health(entity: Node3D, health: int) -> void:
    (entity.get_node("HealthComponent") as HealthComponent).current_health = health


func _set_online(entity: Node3D, online: bool) -> void:
    (entity.get_node("PowerComponent") as PowerComponent).set_online(online)


# --- Model -------------------------------------------------------------------


func test_model_is_drawn_at_the_socket_and_follows_the_yaw() -> void:
    _setup()
    var entity := _spawn()
    TestHelper.assert_true(_shown(entity, "Gun"), "the turret model is drawn without a box size")
    if _find(entity, "Gun"):
        TestHelper.assert_true(
            _find(entity, "Gun").global_position.is_equal_approx(entity.position + PIVOT),
            "at the socket, got %s" % (_find(entity, "Gun").global_position - entity.position)
        )
        _aim(entity, Vector3.LEFT, 2)
        _assert_yaw(entity, 36.0, "two steps to the west")
        TestHelper.assert_true(
            _find(entity, "Gun").global_position.is_equal_approx(entity.position + PIVOT),
            "it turns around the socket"
        )
        TestHelper.assert_true(
            _find(entity, "Gun").global_transform.is_equal_approx(
                _turret(entity).get_socket_world_transform("main")
            ),
            "and is drawn where combat aims it"
        )
        var gun_light := _find(entity, "GunLight") as OmniLight3D
        TestHelper.assert_eq(gun_light.omni_range, 8.0, "its lights are capped like the body's")
    _teardown()


func test_model_file_is_loaded_when_it_is_not_cached() -> void:
    _setup()
    _socket.model_path = REAL_MODEL
    _socket.placeholder_size = Vector3.ONE
    var entity := _spawn()
    TestHelper.finish_model_loads()
    var socket := _find(entity, "Socket_main")
    TestHelper.assert_true(socket != null, "the socket is drawn")
    if socket:
        var meshes := socket.find_children("*", "MeshInstance3D", true, false)
        TestHelper.assert_true(not meshes.is_empty(), "with the meshes of the file")
        TestHelper.assert_true(
            (
                not socket is MeshInstance3D
                and (meshes[0] as MeshInstance3D).mesh.get_faces().size() > 36
            ),
            "not the placeholder box"
        )
    _teardown()


func test_unloadable_model_falls_back_to_the_box() -> void:
    _setup()
    var not_3d := Node.new()
    BatchLoader._cache[CLIP] = _pack(not_3d)
    _socket.placeholder_size = Vector3(0.5, 0.3, 0.9)
    for path: String in ["res://__no_such_turret__.glb", CLIP, ""]:
        _socket.model_path = path
        var entity := _spawn()
        var box := _find(entity, "Socket_main") as MeshInstance3D
        TestHelper.assert_true(box != null, "'%s': a box is drawn" % path)
        if box:
            TestHelper.assert_eq(
                box.mesh.get_aabb().size, _socket.placeholder_size, "'%s': of its size" % path
            )
            TestHelper.assert_eq(
                box.get_instance_shader_parameter("team_color"),
                TeamColor.encode(RED),
                "'%s': in the owner's colour" % path
            )
        entity.free()
    _socket.placeholder_size = Vector3.ZERO
    var bare := _spawn()
    TestHelper.assert_true(_shown(bare, "Body"), "no model and no box: the body shows")
    TestHelper.assert_true(_find(bare, "Socket_main") == null, "without a turret")
    _teardown()


# --- Visual states -----------------------------------------------------------


func test_owner_colour_and_blackout_stay_with_one_structure() -> void:
    for masked: bool in [true, false]:
        _setup(masked)
        var first := _spawn()
        var second := _spawn(CELL + Vector2i(3, 0), 2)
        if _find(first, "Gun") == null:
            TestHelper.assert_true(false, "the turret model is drawn")
            _teardown()
            continue
        TestHelper.assert_eq(_material(first), _material(second), "one material for both")
        if masked:
            TestHelper.assert_eq(_color(first), "c81e0a", "the first owner's colour")
            TestHelper.assert_eq(_color(second), "0a28dc", "the second owner's colour")
        _set_online(first, false)
        TestHelper.assert_eq(_glow(first), 0.0, "masked %s: dark in a blackout" % masked)
        TestHelper.assert_eq((_find(first, "GunLight") as Light3D).layers, 0, "its light too")
        TestHelper.assert_eq(_glow(second), 2.0, "masked %s: the other one glows" % masked)
        TestHelper.assert_eq((_find(second, "GunLight") as Light3D).layers, 1, "with its light")
        _set_online(first, true)
        TestHelper.assert_eq(_glow(first), 2.0, "masked %s: power brings it back" % masked)
        if masked:
            _set_owner(first, 2)
            TestHelper.assert_eq(_color(first), "0a28dc", "a new owner recolours it")
        _teardown()


func test_turret_moves_to_the_damaged_body_and_back() -> void:
    _setup()
    var entity := _spawn()
    if _find(entity, "Gun") == null:
        TestHelper.assert_true(false, "the turret model is drawn")
        _teardown()
        return
    _aim(entity, Vector3.LEFT)
    _set_online(entity, false)
    _set_health(entity, 20)
    TestHelper.assert_true(_shown(entity, "Damaged"), "the damaged body shows")
    TestHelper.assert_true(_shown(entity, "Gun"), "with the turret")
    TestHelper.assert_eq(entity.find_children("Gun", "", true, false).size(), 1, "the same one")
    TestHelper.assert_true(
        _find(entity, "Gun").global_position.is_equal_approx(entity.position + PIVOT),
        "still at its socket"
    )
    _assert_yaw(entity, 18.0, "the swap keeps its yaw")
    TestHelper.assert_eq(_glow(entity), 0.0, "and the blackout")
    TestHelper.assert_eq(_color(entity), "c81e0a", "and the colour")
    _aim(entity, Vector3.LEFT)
    _assert_yaw(entity, 36.0, "it keeps turning")
    _set_health(entity, 100)
    TestHelper.assert_true(_shown(entity, "Body") and _shown(entity, "Gun"), "and goes back")
    _assert_yaw(entity, 36.0, "after the repair")
    _teardown()


func test_every_socket_keeps_its_own_turret() -> void:
    _setup()
    # Nodes inside the models may have the names that the turrets want.
    BatchLoader._cache[TURRET] = _scene("Socket_right", Vector3.ZERO)
    BatchLoader._cache[DAMAGED] = _scene("Socket_main", Vector3(0.2, 0, 0))
    var right := SocketData.new()
    right.id = "right"
    right.pivot = Transform3D(Basis(Vector3.UP, 0.7), Vector3(-1, 1, 0))
    right.model_path = TURRET
    var fixed := SocketData.new()
    fixed.id = "fixed"
    fixed.pivot.origin = Vector3(0, 2, 1)
    fixed.yaw_free = false
    fixed.model_path = TURRET
    var sockets: Array[SocketData] = [_socket, right, fixed]
    (_ef.get_entity_data(GUN) as EntityData).art_data.sockets = sockets
    var entity := _spawn()
    var turret := _turret(entity)
    _aim(entity, Vector3.LEFT, 2)
    turret.slew("right", entity.global_position + Vector3.RIGHT * 1000.0, 0.1)
    TestHelper.assert_true(
        not is_equal_approx(turret.get_yaw("main"), turret.get_yaw("right")), "two different aims"
    )
    for health: int in [100, 20, 100]:
        _set_health(entity, health)
        var guns: Array[Node3D] = []
        for mesh: MeshInstance3D in entity.find_children("*", "MeshInstance3D", true, false):
            if mesh.is_visible_in_tree() and mesh != _art(entity).get_model_root().get_child(0):
                guns.append(mesh)
        TestHelper.assert_eq(guns.size(), 3, "health %d: one gun per socket" % health)
        for socket in sockets:
            var pose := turret.get_socket_world_transform(socket.id)
            TestHelper.assert_true(
                guns.any(func(g: Node3D) -> bool: return g.global_transform.is_equal_approx(pose)),
                "health %d: '%s' is drawn where it aims" % [health, socket.id]
            )
    _teardown()


func test_structure_spawned_damaged_has_its_turret() -> void:
    _setup()
    # Damaged before it enters the tree, as a map-placed structure is.
    var entity := _ef.create_entity(GUN) as Node3D
    _set_health(entity, 20)
    _root.add_child(entity)
    TestHelper.assert_true(_shown(entity, "Damaged"), "the damaged body shows")
    TestHelper.assert_true(_shown(entity, "Gun"), "with its turret")
    _teardown()


# --- Clips and previews ------------------------------------------------------


func test_buildup_hides_the_turret_until_it_ends() -> void:
    _setup()
    BatchLoader._cache[CLIP] = _clip_scene()
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.BUILDUP
    clip.model_path = CLIP
    (_ef.get_entity_data(GUN) as EntityData).art_data.animations = [clip]
    ArtComponent._clip_lengths.clear()
    var entity := _spawn()
    TestHelper.assert_true(_shown(entity, "Gun"), "a complete structure shows its turret")
    if _find(entity, "Gun") == null:
        _teardown()
        return
    _art(entity).play_buildup()
    TestHelper.assert_true(_shown(entity, "Unfolding"), "the buildup plays")
    TestHelper.assert_true(not _shown(entity, "Gun"), "without the turret")
    _set_health(entity, 20)
    _aim(entity, Vector3.LEFT)
    _turret(entity)._physics_process(0.0)
    TestHelper.assert_true(not _shown(entity, "Gun"), "damage and aim do not show it early")
    var player := _art(entity).find_children("*", "AnimationPlayer", true, false)[0]
    (player as AnimationPlayer).advance(1.1)
    TestHelper.assert_true(_shown(entity, "Damaged"), "the body shows")
    TestHelper.assert_true(_shown(entity, "Gun"), "with its turret")
    _assert_yaw(entity, 18.0, "at the yaw it has by now")
    StructureTransitionComponent.fold_up(entity, func() -> void: pass)
    TestHelper.assert_true(not _shown(entity, "Gun"), "a sale hides it again")
    _teardown()


func test_placement_preview_is_translucent_and_leaves_the_model_alone() -> void:
    _setup()
    var placed := _spawn()
    _bm.current_building_type = _ef.get_entity_data(GUN)
    _bm._create_building_preview()
    var preview := _bm._building_preview as Node3D
    TestHelper.assert_true(_find(preview, "Gun") != null, "the preview has the turret")
    if _find(preview, "Gun"):
        TestHelper.assert_true(
            (
                _find(preview, "Gun").position.is_equal_approx(Vector3.ZERO)
                and _find(preview, "Socket_main").global_position.is_equal_approx(
                    preview.global_position + PIVOT
                )
            ),
            "at its socket, before any tick"
        )
        var override := (_find(preview, "Gun") as MeshInstance3D).material_override
        TestHelper.assert_true(override is StandardMaterial3D, "drawn as a preview")
        TestHelper.assert_true(
            _material(placed) is ShaderMaterial, "a placed structure keeps its material"
        )
    preview.free()
    _bm._building_preview = null
    _bm.current_building_type = null
    _teardown()


func test_turret_arrives_with_a_body_that_loads_late() -> void:
    _setup()
    var body: PackedScene = BatchLoader._cache[BODY]
    BatchLoader._cache.erase(BODY)
    BatchLoader._in_flight[BODY] = true
    var entity := _spawn()
    TestHelper.assert_true(_find(entity, "Socket_main") == null, "no turret without a body")
    _aim(entity, Vector3.LEFT)
    BatchLoader._in_flight.erase(BODY)
    BatchLoader._cache[BODY] = body
    _art(entity)._on_batch_model_loaded(BODY)
    TestHelper.assert_true(_shown(entity, "Body"), "the body has loaded")
    TestHelper.assert_true(_shown(entity, "Gun"), "and the turret came with it")
    if _find(entity, "Gun"):
        _assert_yaw(entity, 18.0, "at its current yaw")
    _teardown()


# --- Fog ---------------------------------------------------------------------


func _fog_setup() -> void:
    _setup()
    var rules := GlobalRules.get_current()
    _saved_insets = [
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset,
    ]
    rules.fog_of_war = true
    rules.shroud_enabled = true
    BoundsSystem.left_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.x)
    BoundsSystem.right_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.y)
    BoundsSystem.top_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.z)
    BoundsSystem.bottom_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.w)
    TerrainSystem.init_grid(50, 50)


func _fog_teardown() -> void:
    var depot := GhostDepot.get_instance()
    depot.release_all()
    # Tombstones are freed deferred; a leftover one would satisfy the next test.
    for ghost in depot.get_children():
        ghost.free()
    BoundsSystem.left_inset = _saved_insets[0]
    BoundsSystem.right_inset = _saved_insets[1]
    BoundsSystem.top_inset = _saved_insets[2]
    BoundsSystem.bottom_inset = _saved_insets[3]
    _teardown()


func _look() -> int:
    var key: int = ShroudSystem.register_revealer(0, CELL, 5, 0.0, true)
    ShroudSystem.resolve_dirty()
    return key


func _look_away(key: int) -> void:
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()


func test_ghost_keeps_the_turret_as_last_seen_until_reveal() -> void:
    _fog_setup()
    var entity := _spawn()
    var depot := GhostDepot.get_instance()
    var key := _look()
    _aim(entity, Vector3.LEFT)
    _look_away(key)
    TestHelper.assert_true(depot.has_ghost(entity), "the enemy structure is a ghost")
    TestHelper.assert_true(_shown(depot, "Body"), "that shows its body")
    TestHelper.assert_true(_shown(depot, "Gun"), "and its turret")
    if _find(depot, "Gun") == null:
        _fog_teardown()
        return
    _assert_yaw(depot, 18.0, "at the last seen yaw")

    _aim(entity, Vector3.RIGHT, 3)
    _turret(entity)._physics_process(0.0)
    _set_online(entity, false)
    _set_owner(entity, 2)
    _set_health(entity, 20)
    _assert_yaw(depot, 18.0, "aiming under fog does not turn it")
    TestHelper.assert_eq(_glow(depot), 2.0, "a blackout is not revealed")
    TestHelper.assert_eq(_color(depot), "c81e0a", "nor a new owner")
    TestHelper.assert_true(not _shown(entity, "Gun"), "no second turret at the structure")

    key = _look()
    TestHelper.assert_true(not depot.has_ghost(entity), "released on reveal")
    TestHelper.assert_true(_shown(entity, "Damaged"), "the current body shows")
    TestHelper.assert_true(_shown(entity, "Gun"), "with the turret")
    _assert_yaw(entity, -36.0, "at its current yaw")
    TestHelper.assert_eq(_glow(entity), 0.0, "dark")
    TestHelper.assert_eq(_color(entity), "0a28dc", "in the new colour")
    _look_away(key)
    TestHelper.assert_true(_shown(depot, "Damaged"), "the next ghost has the other body")
    _assert_yaw(depot, -36.0, "and the yaw seen now")
    _fog_teardown()


func test_ghost_of_a_removed_structure_goes_with_its_turret() -> void:
    for sold: bool in [false, true]:
        _fog_setup()
        var entity := _spawn()
        var depot := GhostDepot.get_instance()
        _look_away(_look())
        TestHelper.assert_true(_shown(depot, "Gun"), "sold %s: the ghost has a turret" % sold)
        if _find(depot, "Gun") == null:
            _fog_teardown()
            continue
        var gun := _find(depot, "Gun")
        if sold:
            _bm._buildings.append(
                {"node": entity, "type": _ef.get_entity_data(GUN), "player_id": 1}
            )
            # The end of a sale by its owner, who is not the local player.
            _bm._commit_sale(entity)
        else:
            (entity.get_node("HealthComponent") as HealthComponent).take_damage(1000)
        TestHelper.assert_true(entity.is_queued_for_deletion(), "sold %s: it is gone" % sold)
        entity.free()
        TestHelper.assert_true(_shown(depot, "Gun"), "sold %s: the ghost keeps it" % sold)
        var key := _look()
        TestHelper.assert_eq(depot.get_child_count(), 1, "one ghost node")
        var ghost := depot.get_child(0)
        TestHelper.assert_true(
            ghost.is_queued_for_deletion() and ghost.is_ancestor_of(gun),
            "sold %s: a look removes both" % sold
        )
        _look_away(key)
        _fog_teardown()


func test_structure_that_loads_under_fog_does_not_tell_its_aim() -> void:
    _fog_setup()
    _look_away(_look())
    var body: PackedScene = BatchLoader._cache[BODY]
    BatchLoader._cache.erase(BODY)
    BatchLoader._in_flight[BODY] = true
    var entity := _spawn()
    _aim(entity, Vector3.LEFT)
    BatchLoader._in_flight.erase(BODY)
    BatchLoader._cache[BODY] = body
    _art(entity)._on_batch_model_loaded(BODY)
    var depot := GhostDepot.get_instance()
    TestHelper.assert_true(_shown(depot, "Gun"), "the turret is part of the ghost")
    if _find(depot, "Gun"):
        _assert_yaw(depot, 0.0, "at rest")
        _look()
        _assert_yaw(entity, 18.0, "a look shows the aim")
    _fog_teardown()


## Spawns a 3x3 structure without its body, near a revealer that reaches only its
## western edge.
func _spawn_beside_a_look() -> Array:
    (_ef.get_entity_data(GUN) as EntityData).foundation = Vector2i(3, 3)
    var key: int = ShroudSystem.register_revealer(0, CELL + Vector2i(-4, 0), 3, 0.0, true)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_eq(
        ShroudSystem.cell_state_to_local(CELL + Vector2i(-1, 0)),
        ShroudSystem.STATE_VISIBLE,
        "the edge is in sight"
    )
    var body: PackedScene = BatchLoader._cache[BODY]
    BatchLoader._cache.erase(BODY)
    BatchLoader._in_flight[BODY] = true
    var entity := _spawn()
    _aim(entity, Vector3.LEFT)
    BatchLoader._in_flight.erase(BODY)
    BatchLoader._cache[BODY] = body
    return [entity, key]


func test_structure_that_loads_with_a_fogged_edge_does_not_tell_its_aim() -> void:
    _fog_setup()
    var spawned := _spawn_beside_a_look()
    var entity: Node3D = spawned[0]
    _look_away(spawned[1])
    TestHelper.assert_eq(
        ShroudSystem.cell_state_to_local(CELL),
        ShroudSystem.STATE_SHROUD,
        "the centre was never seen"
    )
    _art(entity)._on_batch_model_loaded(BODY)
    var depot := GhostDepot.get_instance()
    TestHelper.assert_true(_shown(depot, "Gun"), "the turret is part of the ghost")
    if _find(depot, "Gun"):
        _aim(entity, Vector3.LEFT)
        _set_online(entity, false)
        _assert_yaw(depot, 0.0, "at rest")
        TestHelper.assert_eq(_glow(depot), 2.0, "a blackout is not revealed")
        _look()
        _assert_yaw(entity, 36.0, "a look shows the aim")
        TestHelper.assert_eq(_glow(entity), 0.0, "and the blackout")
    _fog_teardown()


func test_structure_that_loads_with_an_edge_in_sight_is_live() -> void:
    _fog_setup()
    _look_away(_look())
    var spawned := _spawn_beside_a_look()
    var entity: Node3D = spawned[0]
    TestHelper.assert_eq(
        ShroudSystem.cell_state_to_local(CELL), ShroudSystem.STATE_FOG, "the centre is fogged"
    )
    _art(entity)._on_batch_model_loaded(BODY)
    TestHelper.assert_true(not GhostDepot.get_instance().has_ghost(entity), "no ghost")
    TestHelper.assert_true(_shown(entity, "Gun"), "the turret shows")
    if _find(entity, "Gun"):
        _assert_yaw(entity, 18.0, "with its aim")
    _fog_teardown()


## Its body exists before the structure is in the tree and has a position.
func test_ghost_of_a_structure_built_under_fog_stands_at_the_structure() -> void:
    _fog_setup()
    var world_origin := CellUtil.world_to_cell(Vector3.ZERO)
    for cell: Vector2i in [world_origin, CELL]:
        var key: int = ShroudSystem.register_revealer(0, cell, 5, 0.0, true)
        ShroudSystem.resolve_dirty()
        _look_away(key)
        TestHelper.assert_eq(
            ShroudSystem.cell_state_to_local(cell), ShroudSystem.STATE_FOG, "%s is fogged" % cell
        )
    var entity := _spawn()
    var depot := GhostDepot.get_instance()
    TestHelper.assert_true(depot.has_ghost(entity), "it is a ghost at once")
    TestHelper.assert_true(_shown(depot, "Gun"), "with its turret")
    if _find(depot, "Gun"):
        TestHelper.assert_true(
            _find(depot, "Gun").global_position.is_equal_approx(entity.position + PIVOT),
            "at the structure, got %s" % _find(depot, "Gun").global_position
        )
    _fog_teardown()


# --- Cost --------------------------------------------------------------------


func test_idle_turret_does_not_process() -> void:
    _setup()
    var entity := _spawn()
    var turret := _turret(entity)
    turret._physics_process(STEP)
    TestHelper.assert_true(not turret.is_physics_processing(), "at rest it sleeps")
    _aim(entity, Vector3.LEFT)
    TestHelper.assert_true(turret.is_physics_processing(), "aiming wakes it")
    # The runner calls every tick inside one physics frame; forget the last aim.
    turret._aimed_frame.clear()
    turret._physics_process(0.05)
    TestHelper.assert_true(turret.is_physics_processing(), "it stays awake while it turns back")
    TestHelper.assert_true(absf(rad_to_deg(turret.get_yaw("main")) - 9.0) < 0.01, "half way")
    turret._physics_process(0.05)
    turret._physics_process(0.05)
    TestHelper.assert_eq(turret.get_yaw("main"), 0.0, "back at rest")
    TestHelper.assert_true(not turret.is_physics_processing(), "it sleeps again")
    _teardown()
