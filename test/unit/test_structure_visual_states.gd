extends Node

# Structure body states (#541, #433): damaged base model, model lights and
# emissive surfaces on a power loss, and how both behave under buildup and fog.
# Bodies are found by the name of the mesh inside each fixture scene, and "shown"
# always means the whole parent chain is visible.

const BASE := "res://__vis_base__.tscn"
const DAMAGED := "res://__vis_damaged__.tscn"
const CLIP := "res://__vis_clip__.tscn"
const ENEMY_CELL := Vector2i(40, 40)
const RED := Color8(200, 30, 10)
const BLUE := Color8(10, 40, 220)

## A glTF document as Blender 5.2 exports it with "Unitless" lighting: point,
## spot, a Blender duplicate name, and a point without a custom distance.
const LIGHTS_GLTF := """{
"asset":{"version":"2.0"},
"extensionsUsed":["KHR_lights_punctual"],
"extensions":{"KHR_lights_punctual":{"lights":[
{"type":"point","color":[1,1,1],"intensity":0.8,"range":5},
{"type":"spot","color":[1,1,1],"intensity":0.8,"range":6,
"spot":{"innerConeAngle":0.42,"outerConeAngle":0.6}},
{"type":"point","color":[1,1,1],"intensity":0.8}]}},
"scene":0,"scenes":[{"nodes":[0,1,2,3]}],
"nodes":[
{"name":"LIGHT_door","extensions":{"KHR_lights_punctual":{"light":0}}},
{"name":"LIGHT_door.001","extensions":{"KHR_lights_punctual":{"light":0}}},
{"name":"LIGHT_ALWAYS_beacon","extensions":{"KHR_lights_punctual":{"light":1}}},
{"name":"LIGHT_nolimit","extensions":{"KHR_lights_punctual":{"light":2}}}]
}"""


## Counts script errors, which abort a function without failing a test.
class ScriptErrorCounter:
    extends Logger
    var count: int = 0

    func _log_error(
        _function: String,
        _file: String,
        _line: int,
        _code: String,
        _rationale: String,
        _editor_notify: bool,
        error_type: int,
        _backtraces: Array[ScriptBacktrace]
    ) -> void:
        if error_type == Logger.ERROR_TYPE_SCRIPT:
            count += 1


var _saved_rules: Array = []
var _container: Node3D = null
## Whether _structure() builds remappable art.
var _remappable: bool = false


func _emissive_material() -> StandardMaterial3D:
    var mat := StandardMaterial3D.new()
    mat.emission_enabled = true
    mat.emission = Color.ORANGE
    mat.emission_energy_multiplier = 2.0
    return mat


## A body scene: a mesh `mesh_name`, a gated light, an exempt light and an
## exempt lamp mesh, all using `mat`.
func _body_scene(mesh_name: String, mat: Material = null) -> PackedScene:
    var root := Node3D.new()
    root.name = mesh_name + "Root"
    var box := BoxMesh.new()
    box.material = mat if mat else _emissive_material()
    for node_name: String in [mesh_name, "LIGHT_ALWAYS_lamp"]:
        var mesh := MeshInstance3D.new()
        mesh.name = node_name
        mesh.mesh = box
        root.add_child(mesh)
        mesh.owner = root
    for light_name: String in ["LIGHT_door", "LIGHT_ALWAYS_beacon"]:
        var light := OmniLight3D.new()
        light.name = light_name
        root.add_child(light)
        light.owner = root
    return _pack(root)


func _clip_scene(mesh_name: String) -> PackedScene:
    var root := Node3D.new()
    var mesh := MeshInstance3D.new()
    mesh.name = mesh_name
    mesh.mesh = BoxMesh.new()
    (mesh.mesh as BoxMesh).material = _emissive_material()
    root.add_child(mesh)
    mesh.owner = root
    var player := AnimationPlayer.new()
    var library := AnimationLibrary.new()
    library.add_animation("play", Animation.new())
    player.add_animation_library("", library)
    root.add_child(player)
    player.owner = root
    return _pack(root)


func _pack(root: Node) -> PackedScene:
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


func _cache_bodies() -> void:
    BatchLoader._cache[BASE] = _body_scene("Intact")
    BatchLoader._cache[DAMAGED] = _body_scene("Damaged")


func _uncache() -> void:
    for path: String in [BASE, DAMAGED, CLIP]:
        BatchLoader._cache.erase(path)


func _art_data(with_damaged: bool, clips: Array[AnimClipData] = []) -> EntityData:
    var data := EntityData.new()
    data.id = "TEST_VISUAL"
    data.entity_type = EntityData.EntityType.BUILDING
    data.art_data = ArtData.new()
    data.art_data.id = "TEST_VISUAL"
    data.art_data.model_path = BASE
    data.art_data.is_remappable = _remappable
    if with_damaged:
        data.art_data.set("damaged_model_path", DAMAGED)
    data.art_data.animations = clips
    return data


func _structure(with_damaged: bool, health := 100, clips: Array[AnimClipData] = []) -> Node3D:
    var entity := Node3D.new()
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.player_id = 1
    stats.entity_type = EntityData.EntityType.BUILDING
    entity.add_child(stats)
    var power := PowerComponent.new()
    power.name = "PowerComponent"
    power.powered = true
    entity.add_child(power)
    var hp := HealthComponent.new()
    hp.name = "HealthComponent"
    hp.max_health = 100
    hp.current_health = health
    entity.add_child(hp)
    var art := ArtComponent.new()
    art.name = "ArtComponent"
    entity.add_child(art)
    art.configure(_art_data(with_damaged, clips))
    return entity


func _art(entity: Node3D) -> ArtComponent:
    return entity.get_node("ArtComponent") as ArtComponent


func _health(entity: Node3D) -> HealthComponent:
    return entity.get_node("HealthComponent") as HealthComponent


func _power(entity: Node3D) -> PowerComponent:
    return entity.get_node("PowerComponent") as PowerComponent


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


## A light is on when it is shown and on a render layer.
func _lit(scope: Node, node_name: String) -> bool:
    return _shown(scope, node_name) and (_find(scope, node_name) as Light3D).layers != 0


func _shown_bodies(scope: Node) -> Array[String]:
    var shown: Array[String] = []
    for body: String in ["Intact", "Damaged"]:
        if _shown(scope, body):
            shown.append(body)
    return shown


func _glow(node: Node3D) -> float:
    if node == null:
        return -1.0
    var mat := (node as MeshInstance3D).get_active_material(0) as StandardMaterial3D
    return mat.emission_energy_multiplier if mat.emission_enabled else 0.0


func _assert_bodies(scope: Node, expected: Array[String], msg: String) -> void:
    TestHelper.assert_eq(_shown_bodies(scope), expected, msg)


func _buildup_clip() -> Array[AnimClipData]:
    BatchLoader._cache[CLIP] = _clip_scene("Scaffold")
    var clip := AnimClipData.new()
    clip.role = AnimClipData.Role.BUILDUP
    clip.model_path = CLIP
    return [clip]


func _finish_buildup(entity: Node3D) -> void:
    var players := _art(entity).find_children("*", "AnimationPlayer", true, false)
    (players[0] as AnimationPlayer).animation_finished.emit(&"play")


# --- Damaged body ------------------------------------------------------------


func test_damaged_body_swaps_both_ways():
    _cache_bodies()
    var entity := _structure(true)
    _assert_bodies(entity, ["Intact"], "full health shows the intact body only")
    _health(entity).current_health = 51
    _assert_bodies(entity, ["Intact"], "above half health the body stays intact")
    _health(entity).current_health = 50
    _assert_bodies(entity, ["Damaged"], "exactly half health shows the damaged body only")
    _health(entity).current_health = 10
    _assert_bodies(entity, ["Damaged"], "further damage keeps the damaged body")
    _health(entity).heal(41)
    _assert_bodies(entity, ["Intact"], "repair above half shows the intact body only")
    entity.free()
    _uncache()


func test_structure_spawned_damaged_shows_damaged_body():
    _cache_bodies()
    var entity := _structure(true, 30)
    _assert_bodies(entity, ["Damaged"], "a structure placed at 30% health starts damaged")
    entity.free()
    _uncache()


func test_no_damaged_model_keeps_the_body():
    _cache_bodies()
    var entity := _structure(false)
    _health(entity).current_health = 10
    _assert_bodies(entity, ["Intact"], "no damaged model leaves the body in place")
    entity.free()
    _uncache()


func test_missing_damaged_model_keeps_the_body():
    _cache_bodies()
    BatchLoader._cache.erase(DAMAGED)
    var entity := _structure(true)
    _health(entity).current_health = 10
    _assert_bodies(entity, ["Intact"], "an unloadable damaged model leaves the body in place")
    entity.free()
    _uncache()


func test_entity_without_art_data_survives_damage():
    # Shipped overlays such as FENCE have health but no ArtData.
    var entity := Node3D.new()
    var hp := HealthComponent.new()
    hp.name = "HealthComponent"
    entity.add_child(hp)
    var art := ArtComponent.new()
    entity.add_child(art)
    var data := EntityData.new()
    data.entity_type = EntityData.EntityType.OVERLAY
    art.configure(data)
    TestHelper.assert_true(art.get_model_root() != null, "the placeholder body is built")
    var errors := ScriptErrorCounter.new()
    OS.add_logger(errors)
    hp.current_health = 20
    OS.remove_logger(errors)
    TestHelper.assert_eq(errors.count, 0, "damage raises no script error")
    TestHelper.assert_true(art.get_model_root().visible, "the placeholder stays")
    entity.free()


func test_damaged_body_uses_the_theater_variant():
    var data := _art_data(true)
    var theater := TerrainCatalog.get_active_theater_id()
    var dir := "user://vis_theater"
    DirAccess.make_dir_recursive_absolute(dir)
    ResourceSaver.save(_body_scene("Damaged"), dir + "/hut.tscn")
    var variant := "/hut_%s.tscn" % theater
    ResourceSaver.save(_body_scene("DamagedTheater"), dir + variant)
    TestHelper.assert_true(not theater.is_empty(), "a theater is active")
    _cache_bodies()
    data.art_data.set("damaged_model_path", dir + "/hut.tscn")
    data.art_data.new_theater = true
    var entity := Node3D.new()
    var hp := HealthComponent.new()
    hp.name = "HealthComponent"
    entity.add_child(hp)
    var art := ArtComponent.new()
    entity.add_child(art)
    art.configure(data)
    TestHelper.finish_model_loads()
    hp.current_health = 20
    TestHelper.assert_true(_shown(entity, "DamagedTheater"), "the theater's damaged body is used")
    TestHelper.assert_true(_find(entity, "Damaged") == null, "the generic one is not loaded")
    entity.free()
    for file: String in ["/hut.tscn", variant]:
        DirAccess.remove_absolute(dir + file)
    DirAccess.remove_absolute(dir)
    _uncache()


func test_unit_tree_stays_hidden_on_damage():
    # UnitMeshRenderer hides a unit's node tree; a state change must not show it.
    _cache_bodies()
    var data := _art_data(true)
    data.entity_type = EntityData.EntityType.VEHICLE
    var entity := Node3D.new()
    var hp := HealthComponent.new()
    hp.name = "HealthComponent"
    entity.add_child(hp)
    var art := ArtComponent.new()
    entity.add_child(art)
    art.configure(data)
    TestHelper.assert_true(art.get_model_root() != null, "the unit model is loaded")
    art.get_model_root().visible = false
    hp.current_health = 20
    _assert_bodies(entity, [], "no node-tree body appears beside the baked mesh")
    entity.free()
    _uncache()


# --- Buildup -----------------------------------------------------------------


func test_damage_during_buildup_shows_damaged_body_afterwards():
    _cache_bodies()
    var entity := _structure(true, 100, _buildup_clip())
    _art(entity).play_buildup()
    _assert_bodies(entity, [], "buildup hides the body")
    _health(entity).current_health = 40
    _assert_bodies(entity, [], "damage during buildup does not pop a body in")
    TestHelper.assert_true(_shown(entity, "Scaffold"), "the buildup clip is still shown")
    _finish_buildup(entity)
    _assert_bodies(entity, ["Damaged"], "the damaged body is revealed after buildup")
    entity.free()
    _uncache()


func test_active_clip_stays_hidden_when_state_changes_during_buildup():
    _cache_bodies()
    var clips := _buildup_clip()
    var active_path := "res://__vis_active__.tscn"
    BatchLoader._cache[active_path] = _clip_scene("Antenna")
    var active := AnimClipData.new()
    active.model_path = active_path
    clips.append(active)
    var entity := _structure(true, 100, clips)
    TestHelper.assert_true(_shown(entity, "Antenna"), "the antenna shows before buildup")
    _art(entity).play_buildup()
    _health(entity).current_health = 40
    _power(entity).set_online(false)
    TestHelper.assert_true(not _shown(entity, "Antenna"), "no antenna on an unbuilt structure")
    _finish_buildup(entity)
    TestHelper.assert_true(_shown(entity, "Antenna"), "the antenna shows after buildup")
    entity.free()
    BatchLoader._cache.erase(active_path)
    _uncache()


func test_blackout_does_not_freeze_buildup():
    _cache_bodies()
    var entity := _structure(true, 100, _buildup_clip())
    _art(entity).play_buildup()
    var players := _art(entity).find_children("*", "AnimationPlayer", true, false)
    var player := players[0] as AnimationPlayer
    TestHelper.assert_true(player.is_playing(), "buildup plays")
    _power(entity).set_online(false)
    TestHelper.assert_true(player.is_playing(), "a blackout must not strand a hidden structure")
    entity.free()
    _uncache()


# --- Power: lights and emissive surfaces -------------------------------------


func test_blackout_turns_off_gated_lights_only():
    _cache_bodies()
    var entity := _structure(true)
    TestHelper.assert_true(_lit(entity, "LIGHT_door"), "the door light is on while online")
    _power(entity).set_online(false)
    TestHelper.assert_true(not _lit(entity, "LIGHT_door"), "the door light is off when offline")
    TestHelper.assert_true(_lit(entity, "LIGHT_ALWAYS_beacon"), "the beacon ignores power")
    _power(entity).set_online(true)
    TestHelper.assert_true(_lit(entity, "LIGHT_door"), "the door light returns with power")
    entity.free()
    _uncache()


func test_blackout_keeps_objects_parented_to_a_light():
    var root := Node3D.new()
    var light := OmniLight3D.new()
    light.name = "LIGHT_door"
    root.add_child(light)
    light.owner = root
    var housing := MeshInstance3D.new()
    housing.name = "Intact"
    housing.mesh = BoxMesh.new()
    var beacon := OmniLight3D.new()
    beacon.name = "LIGHT_ALWAYS_beacon"
    for child: Node3D in [housing, beacon]:
        light.add_child(child)
        child.owner = root
    BatchLoader._cache[BASE] = _pack(root)
    var entity := _structure(false)
    _power(entity).set_online(false)
    TestHelper.assert_true(not _lit(entity, "LIGHT_door"), "the door light is off")
    TestHelper.assert_true(_shown(entity, "Intact"), "the lamp housing stays")
    TestHelper.assert_true(_lit(entity, "LIGHT_ALWAYS_beacon"), "the exempt child stays on")
    entity.free()
    _uncache()


func test_blackout_darkens_emissive_surfaces_only():
    _cache_bodies()
    var entity := _structure(true)
    var body := _find(entity, "Intact")
    var lamp := _find(entity, "LIGHT_ALWAYS_lamp")
    TestHelper.assert_eq(_glow(body), 2.0, "windows glow as authored while online")
    _power(entity).set_online(false)
    TestHelper.assert_eq(_glow(body), 0.0, "windows are dark when offline")
    TestHelper.assert_eq(_glow(lamp), 2.0, "an exempt lamp mesh keeps glowing")
    _power(entity).set_online(true)
    TestHelper.assert_eq(_glow(body), 2.0, "windows glow again with power")
    entity.free()
    _uncache()


func test_blackout_shares_one_dark_material_and_leaves_neighbours_lit():
    _cache_bodies()
    var a := _structure(true)
    var b := _structure(true)
    var lit := _structure(true)
    _power(a).set_online(false)
    _power(b).set_online(false)
    var mesh_a := _find(a, "Intact") as MeshInstance3D
    var mesh_b := _find(b, "Intact") as MeshInstance3D
    TestHelper.assert_eq(_glow(mesh_a), 0.0, "first structure is dark")
    TestHelper.assert_true(
        mesh_a.get_active_material(0) == mesh_b.get_active_material(0),
        "two dark structures of one type share a material"
    )
    TestHelper.assert_eq(_glow(_find(lit, "Intact")), 2.0, "a powered structure stays lit")
    for entity: Node3D in [a, b, lit]:
        entity.free()
    _uncache()


func test_blackout_drives_the_instance_uniform_of_shader_models():
    var shader := Shader.new()
    shader.code = (
        "shader_type spatial; instance uniform float emission_scale = 1.0;"
        + "void fragment() { EMISSION = vec3(emission_scale); }"
    )
    var mat := ShaderMaterial.new()
    mat.shader = shader
    BatchLoader._cache[BASE] = _body_scene("Intact", mat)
    var entity := _structure(false)
    var body := _find(entity, "Intact") as MeshInstance3D
    _power(entity).set_online(false)
    TestHelper.assert_eq(
        body.get_instance_shader_parameter("emission_scale"), 0.0, "offline scales emission to 0"
    )
    TestHelper.assert_true(body.get_active_material(0) == mat, "the shared material is kept")
    _power(entity).set_online(true)
    TestHelper.assert_eq(
        body.get_instance_shader_parameter("emission_scale"), 1.0, "online scales emission to 1"
    )
    entity.free()
    _uncache()


func test_damaged_body_follows_power():
    _cache_bodies()
    var entity := _structure(true)
    _power(entity).set_online(false)
    _health(entity).current_health = 20
    TestHelper.assert_true(_shown(entity, "Damaged"), "damaged body is shown")
    TestHelper.assert_eq(_glow(_find(entity, "Damaged")), 0.0, "damaged while offline is dark")
    _power(entity).set_online(true)
    TestHelper.assert_eq(_glow(_find(entity, "Damaged")), 2.0, "and lights up with power")
    entity.free()
    _uncache()


func test_clip_glow_follows_requires_power():
    _cache_bodies()
    BatchLoader._cache[CLIP] = _clip_scene("Dish")
    for gated: bool in [true, false]:
        var clip := AnimClipData.new()
        clip.model_path = CLIP
        clip.requires_power = gated
        var entity := _structure(false, 100, [clip])
        TestHelper.assert_eq(_glow(_find(entity, "Dish")), 2.0, "clip glows while online")
        _power(entity).set_online(false)
        TestHelper.assert_eq(
            _glow(_find(entity, "Dish")), 0.0 if gated else 2.0, "clip glow, gated=%s" % gated
        )
        entity.free()
    _uncache()


func test_gltf_lights_import_named_unshadowed_and_range_capped():
    var state := GLTFState.new()
    var doc := GLTFDocument.new()
    var err := doc.append_from_buffer(LIGHTS_GLTF.to_utf8_buffer(), "", state)
    TestHelper.assert_eq(err, OK, "the light fixture parses")
    BatchLoader._cache[BASE] = _pack(doc.generate_scene(state))
    var entity := _structure(false)
    var door := _find(entity, "LIGHT_door") as OmniLight3D
    var beacon := _find(entity, "LIGHT_ALWAYS_beacon") as SpotLight3D
    var unlimited := _find(entity, "LIGHT_nolimit") as OmniLight3D
    TestHelper.assert_true(door != null, "a point light imports as OmniLight3D")
    TestHelper.assert_true(beacon != null, "a spot light imports as SpotLight3D")
    TestHelper.assert_true(is_equal_approx(door.light_energy, 0.8), "energy equals intensity")
    TestHelper.assert_eq(door.omni_range, 5.0, "an authored range is kept")
    TestHelper.assert_eq(beacon.spot_range, 6.0, "an authored spot range is kept")
    TestHelper.assert_true(
        unlimited.omni_range <= 8.0, "a light without a range must not cover the whole map"
    )
    for light: Light3D in [door, beacon, unlimited]:
        TestHelper.assert_true(not light.shadow_enabled, "%s casts no shadow" % light.name)
    _power(entity).set_online(false)
    TestHelper.assert_true(not _lit(entity, "LIGHT_door_001"), "duplicate names are gated too")
    TestHelper.assert_true(not _lit(entity, "LIGHT_door"), "imported light is gated")
    TestHelper.assert_true(_lit(entity, "LIGHT_ALWAYS_beacon"), "imported beacon is exempt")
    entity.free()
    _uncache()


# --- Fog ---------------------------------------------------------------------


func _fog_setup() -> void:
    var rules := GlobalRules.get_current()
    _saved_rules = [
        rules.fog_of_war,
        rules.shroud_enabled,
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset,
    ]
    rules.fog_of_war = true
    rules.shroud_enabled = true
    TerrainSystem.init_grid(50, 50)
    BoundsSystem.left_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.x)
    BoundsSystem.right_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.y)
    BoundsSystem.top_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.z)
    BoundsSystem.bottom_inset = int(BoundsSystem.DEFAULT_VISIBLE_INSETS.w)
    PlayerManager._players.clear()
    PlayerManager._local_player_id = 0
    PlayerManager._init_defaults()
    _container = Node3D.new()
    (Engine.get_main_loop() as SceneTree).root.add_child(_container)
    _cache_bodies()


func _fog_teardown() -> void:
    var depot := GhostDepot.get_instance()
    depot.release_all()
    # Tombstones are freed deferred; a leftover one would satisfy the next test.
    for ghost in depot.get_children():
        ghost.free()
    _container.free()
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _saved_rules[0]
    rules.shroud_enabled = _saved_rules[1]
    BoundsSystem.left_inset = _saved_rules[2]
    BoundsSystem.right_inset = _saved_rules[3]
    BoundsSystem.top_inset = _saved_rules[4]
    BoundsSystem.bottom_inset = _saved_rules[5]
    _uncache()


func _enemy_in_sight(health := 100, clips: Array[AnimClipData] = []) -> Node3D:
    var entity := _structure(true, health, clips)
    entity.position = CellUtil.cell_to_world(ENEMY_CELL)
    entity.add_to_group("entities")
    _container.add_child(entity)
    return entity


func _look_at_enemy() -> int:
    var key: int = ShroudSystem.register_revealer(0, ENEMY_CELL, 5, 0.0, true)
    ShroudSystem.resolve_dirty()
    FogRenderer._sync_buildings()
    return key


func _look_away(key: int) -> void:
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()
    FogRenderer._sync_buildings()


func test_damage_and_blackout_under_fog_do_not_change_the_ghost():
    _fog_setup()
    var entity := _enemy_in_sight()
    var depot := GhostDepot.get_instance()
    _look_away(_look_at_enemy())
    TestHelper.assert_true(depot.has_ghost(entity), "the enemy structure is ghosted")
    _assert_bodies(depot, ["Intact"], "the ghost shows the intact body")

    _health(entity).current_health = 20
    _power(entity).set_online(false)
    _assert_bodies(depot, ["Intact"], "damage under fog is not revealed")
    _assert_bodies(entity, [], "no second body shows at the structure")
    TestHelper.assert_eq(_glow(_find(depot, "Intact")), 2.0, "a blackout is not revealed")
    TestHelper.assert_true(_lit(depot, "LIGHT_door"), "the ghost keeps its light")

    _look_at_enemy()
    TestHelper.assert_true(not depot.has_ghost(entity), "the ghost is released on reveal")
    _assert_bodies(entity, ["Damaged"], "reveal shows the current damage")
    TestHelper.assert_eq(_glow(_find(entity, "Damaged")), 0.0, "and the current power state")
    _fog_teardown()


func test_repair_under_fog_keeps_the_damaged_ghost():
    _fog_setup()
    var entity := _enemy_in_sight(20)
    var depot := GhostDepot.get_instance()
    var key := _look_at_enemy()
    _assert_bodies(entity, ["Damaged"], "seen damaged")
    _look_away(key)
    _assert_bodies(depot, ["Damaged"], "the ghost shows the damaged body")
    _health(entity).current_health = 100
    _assert_bodies(depot, ["Damaged"], "repair under fog is not revealed")
    key = _look_at_enemy()
    _assert_bodies(entity, ["Intact"], "reveal shows the repaired body")
    _look_away(key)
    _assert_bodies(depot, ["Intact"], "the next ghost shows the repaired body")
    _fog_teardown()


func test_structure_destroyed_in_fog_keeps_its_last_seen_body():
    _fog_setup()
    var entity := _enemy_in_sight()
    var depot := GhostDepot.get_instance()
    _look_away(_look_at_enemy())
    _health(entity).current_health = 20
    GhostDepot.capture_entity(entity)
    entity.free()
    _assert_bodies(depot, ["Intact"], "the tombstone keeps the last seen body")
    _fog_teardown()


func test_buildup_finishing_under_fog_keeps_damage_secret():
    _fog_setup()
    var entity := _enemy_in_sight(100, _buildup_clip())
    var depot := GhostDepot.get_instance()
    var key := _look_at_enemy()
    _art(entity).play_buildup()
    _look_away(key)
    _health(entity).current_health = 20
    _finish_buildup(entity)
    _assert_bodies(depot, ["Intact"], "the ghost completes without showing the damage")
    _look_at_enemy()
    _assert_bodies(entity, ["Damaged"], "reveal shows the damaged body")
    _fog_teardown()


func test_partly_scouted_structure_keeps_its_ghost():
    # A 5x5 structure seen at its corner only: its centre cell stays unexplored.
    _fog_setup()
    var entity := _structure(true)
    var foundation := FoundationComponent.new()
    foundation.name = "FoundationComponent"
    foundation.foundation = Vector2i(5, 5)
    entity.add_child(foundation)
    entity.position = CellUtil.cell_to_world(ENEMY_CELL)
    entity.add_to_group("entities")
    _container.add_child(entity)
    var depot := GhostDepot.get_instance()
    TestHelper.assert_true(not entity.visible, "the structure starts under shroud")
    var corner := ENEMY_CELL - Vector2i(3, 3)
    var key: int = ShroudSystem.register_revealer(0, corner, 2, 0.0, true)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_true(entity.visible, "the structure is seen at its corner")
    TestHelper.assert_true(
        not ShroudSystem.is_explored(0, ENEMY_CELL), "its centre cell is unexplored"
    )
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()
    _assert_bodies(depot, ["Intact"], "the structure is ghosted")

    _health(entity).current_health = 20
    var elsewhere := ENEMY_CELL - Vector2i(10, 10)
    key = ShroudSystem.register_revealer(0, elsewhere, 1, 0.0, true)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_true(ShroudSystem.is_explored(0, elsewhere), "another area is scouted")
    _assert_bodies(depot, ["Intact"], "scouting elsewhere does not reveal the damage")
    entity.free()
    _assert_bodies(depot, ["Intact"], "destroyed in fog, the ghost stays")
    ShroudSystem.unregister_revealer(0, key)
    ShroudSystem.resolve_dirty()
    _assert_bodies(depot, ["Intact"], "and outlives further shroud changes")
    ShroudSystem.register_revealer(0, corner, 2, 0.0, true)
    ShroudSystem.resolve_dirty()
    TestHelper.assert_eq(depot.get_child_count(), 1, "one ghost node awaits its deferred free")
    TestHelper.assert_true(
        (depot.get_child(0) as Node).is_queued_for_deletion(), "scouting it again clears the ghost"
    )
    _fog_teardown()


# --- Team colour (#539) ------------------------------------------------------


## Bodies with a team mask and emission, one material each. Players 1 and 2 are
## both enemies of the local player.
func _team_setup() -> void:
    _remappable = true
    BatchLoader._cache[BASE] = _body_scene("Intact", _masked_material())
    BatchLoader._cache[DAMAGED] = _body_scene("Damaged", _masked_material())
    PlayerManager.get_player_data(1).color = RED
    PlayerManager.get_player_data(2).color = BLUE


func _team_teardown() -> void:
    _remappable = false
    _uncache()
    PlayerManager._players.clear()
    PlayerManager._init_defaults()


func _masked_material() -> StandardMaterial3D:
    var image := Image.create(4, 4, false, Image.FORMAT_RGBA8)
    image.fill(Color(0.9, 0.9, 0.9, 0.5))
    var mat := _emissive_material()
    mat.albedo_texture = ImageTexture.create_from_image(image)
    return mat


## Owner colour on a mesh as RRGGBB, decoded as documented: 1 + 0xRRGGBB.
func _team_color(scope: Node, node_name: String) -> String:
    var value: Variant = (_find(scope, node_name) as MeshInstance3D).get_instance_shader_parameter(
        "team_color"
    )
    return "unset" if value == null else "%06x" % (int(value) - 1)


## Emission energy the team shader ends up with: the material's, times the gate.
func _team_glow(scope: Node, node_name: String) -> float:
    var mesh := _find(scope, node_name) as MeshInstance3D
    var mat := mesh.get_active_material(0) as ShaderMaterial
    TestHelper.assert_true(mat != null, "%s has the team material" % node_name)
    if mat == null:
        return -1.0
    var gate: Variant = mesh.get_instance_shader_parameter("emission_scale")
    var energy: float = mat.get_shader_parameter("emission_energy")
    return energy * (1.0 if gate == null else float(gate))


func test_damaged_body_has_the_owner_colour():
    _team_setup()
    var entity := _structure(true)
    TestHelper.assert_eq(_team_color(entity, "Intact"), "c81e0a", "intact body")
    _health(entity).current_health = 20
    _assert_bodies(entity, ["Damaged"], "damaged body is on display")
    TestHelper.assert_eq(_team_color(entity, "Damaged"), "c81e0a", "damaged body")
    (entity.get_node("StatsComponent") as StatsComponent).player_id = 2
    TestHelper.assert_eq(_team_color(entity, "Damaged"), "0a28dc", "owner change, damaged body")
    _health(entity).current_health = 100
    _assert_bodies(entity, ["Intact"], "repaired")
    TestHelper.assert_eq(_team_color(entity, "Intact"), "0a28dc", "owner change, intact body")
    entity.free()
    _team_teardown()


func test_blackout_keeps_the_owner_colour():
    _team_setup()
    var entity := _structure(true)
    TestHelper.assert_eq(_team_glow(entity, "Intact"), 2.0, "lit while powered")
    _power(entity).set_online(false)
    TestHelper.assert_eq(_team_glow(entity, "Intact"), 0.0, "dark in a blackout")
    TestHelper.assert_eq(_team_color(entity, "Intact"), "c81e0a", "still coloured")
    # This body does not exist yet, so it is converted during the blackout.
    _health(entity).current_health = 20
    TestHelper.assert_eq(_team_glow(entity, "Damaged"), 0.0, "damaged body is dark")
    TestHelper.assert_eq(_team_color(entity, "Damaged"), "c81e0a", "and coloured")
    TestHelper.assert_eq(
        _find(entity, "LIGHT_ALWAYS_lamp").get_instance_shader_parameter("team_color"),
        _find(entity, "Intact").get_instance_shader_parameter("team_color"),
        "an exempt lamp is coloured too"
    )
    TestHelper.assert_eq(_team_glow(entity, "LIGHT_ALWAYS_lamp"), 2.0, "and stays lit")
    (entity.get_node("StatsComponent") as StatsComponent).player_id = 2
    TestHelper.assert_eq(_team_glow(entity, "Damaged"), 0.0, "owner change does not light it")
    _power(entity).set_online(true)
    TestHelper.assert_eq(_team_glow(entity, "Damaged"), 2.0, "power brings the light back")
    TestHelper.assert_eq(_team_color(entity, "Damaged"), "0a28dc", "in the new colour")
    entity.free()
    _team_teardown()


func test_owner_damage_and_power_changes_stay_secret_until_reveal():
    _fog_setup()
    _team_setup()
    var entity := _enemy_in_sight()
    var depot := GhostDepot.get_instance()
    _look_away(_look_at_enemy())
    TestHelper.assert_true(depot.has_ghost(entity), "the enemy structure is ghosted")

    _health(entity).current_health = 20
    _power(entity).set_online(false)
    (entity.get_node("StatsComponent") as StatsComponent).player_id = 2
    _assert_bodies(depot, ["Intact"], "ghost is still intact")
    _assert_bodies(entity, [], "no second body shows at the structure")
    TestHelper.assert_eq(_team_color(depot, "Intact"), "c81e0a", "in the old colour")
    TestHelper.assert_eq(_team_glow(depot, "Intact"), 2.0, "and lit")

    _look_at_enemy()
    TestHelper.assert_true(not depot.has_ghost(entity), "released on reveal")
    _assert_bodies(entity, ["Damaged"], "damage shows")
    TestHelper.assert_eq(_team_color(entity, "Damaged"), "0a28dc", "new owner shows")
    TestHelper.assert_eq(_team_glow(entity, "Damaged"), 0.0, "blackout shows")

    _health(entity).current_health = 100
    TestHelper.assert_eq(_team_color(entity, "Intact"), "0a28dc", "the former ghost body too")
    TestHelper.assert_eq(_team_glow(entity, "Intact"), 0.0, "and it is dark")
    _fog_teardown()
    _team_teardown()
