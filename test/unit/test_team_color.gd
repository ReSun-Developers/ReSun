extends Node

# Owner colour on models: encoding, mask detection, node-tree application, and
# per-instance data through every UnitMeshRenderer slot operation. The dummy
# rasterizer drops MultiMesh contents, so renderer assertions read the bucket's
# "custom" copy, which is what gets written to the MultiMesh.

const MODEL_PATH := "res://games/ts/assets/models/nod_buggy01.glb"
const SCENE_PATH := "res://__test_team_color__.tscn"
const SOCKET_KEY := "__socket:team_color_test"
const RED := Color8(200, 30, 10)
const BLUE := Color8(10, 40, 220)
const GREEN := Color8(20, 180, 60)

var _renderer: UnitMeshRenderer
var _container: Node3D
var _fog_was := false
var _shroud_was := true
var _insets_was := Vector4i.ZERO


func _setup() -> void:
    var root := (Engine.get_main_loop() as SceneTree).root
    _renderer = root.get_node("UnitMeshRenderer") as UnitMeshRenderer
    _renderer.clear_all()
    _container = Node3D.new()
    root.add_child(_container)
    TerrainSystem.init_grid(50, 50)
    _insets_was = _insets()
    _set_insets(BoundsSystem.DEFAULT_VISIBLE_INSETS)
    PlayerManager._players.clear()
    PlayerManager._init_defaults()
    PlayerManager.get_player_data(0).color = RED
    PlayerManager.get_player_data(1).color = BLUE
    var rules := GlobalRules.get_current()
    _fog_was = rules.fog_of_war
    _shroud_was = rules.shroud_enabled


func _teardown() -> void:
    _renderer.clear_all()
    BatchLoader._cache.erase(SCENE_PATH)
    _container.free()
    _set_insets(_insets_was)
    var rules := GlobalRules.get_current()
    rules.fog_of_war = _fog_was
    rules.shroud_enabled = _shroud_was
    PlayerManager._players.clear()
    PlayerManager._init_defaults()


func _insets() -> Vector4i:
    return Vector4i(
        BoundsSystem.left_inset,
        BoundsSystem.right_inset,
        BoundsSystem.top_inset,
        BoundsSystem.bottom_inset
    )


func _set_insets(insets: Vector4i) -> void:
    BoundsSystem.left_inset = insets.x
    BoundsSystem.right_inset = insets.y
    BoundsSystem.top_inset = insets.z
    BoundsSystem.bottom_inset = insets.w


## Independent reading of the documented encoding: 1 + 0xRRGGBB.
func _decode(value: float) -> String:
    if value == 0.0:
        return "none"
    return "%06x" % (int(value) - 1)


func _hex(color: Color) -> String:
    return color.to_html(false)


func _texture(format: Image.Format) -> ImageTexture:
    var image := Image.create(4, 4, false, format)
    image.fill(Color(0.9, 0.9, 0.9, 0.5))
    return ImageTexture.create_from_image(image)


func _material(format: Image.Format) -> StandardMaterial3D:
    var material := StandardMaterial3D.new()
    material.albedo_texture = _texture(format)
    return material


func _model_scene(material: Material) -> PackedScene:
    var root := Node3D.new()
    var box := BoxMesh.new()
    box.material = material
    var mesh_node := MeshInstance3D.new()
    mesh_node.name = "Body"
    mesh_node.mesh = box
    root.add_child(mesh_node)
    mesh_node.owner = root
    var scene := PackedScene.new()
    scene.pack(root)
    root.free()
    return scene


## Structure or unit whose ArtComponent loads SCENE_PATH (or a placeholder when
## `scene` is null) through the synchronous cache path, before it has an owner,
## like EntityFactory.create_entity followed by spawn.
func _make_entity(
    scene: PackedScene, player_id: int, remappable: bool, type: EntityData.EntityType
) -> Node3D:
    var data := EntityData.new()
    data.entity_type = type
    data.art_data = ArtData.new()
    data.art_data.is_remappable = remappable
    if scene != null:
        BatchLoader._cache[SCENE_PATH] = scene
        data.art_data.model_path = SCENE_PATH
    var entity := Node3D.new()
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.entity_type = type
    entity.add_child(stats)
    var art := ArtComponent.new()
    art.name = "ArtComponent"
    entity.add_child(art)
    art.configure(data)
    stats.player_id = player_id
    _container.add_child(entity)
    return entity


func _art(entity: Node3D) -> ArtComponent:
    return entity.get_node("ArtComponent") as ArtComponent


func _body(entity: Node3D) -> MeshInstance3D:
    var model := _art(entity).get_model_root()
    if model is MeshInstance3D:
        return model as MeshInstance3D
    return model.get_node("Body") as MeshInstance3D


func _node_color(entity: Node3D) -> String:
    var value: Variant = _body(entity).get_instance_shader_parameter("team_color")
    return "unset" if value == null else _decode(value)


func _make_unit(pos: Vector3, player_id: int, color: Color, sockets: Array = []) -> Node3D:
    var entity := Node3D.new()
    entity.position = pos
    var model := Node3D.new()
    entity.add_child(model)
    var stats := StatsComponent.new()
    stats.name = "StatsComponent"
    stats.player_id = player_id
    entity.add_child(stats)
    _container.add_child(entity)
    var registered := _renderer.register(
        entity, MODEL_PATH, model, Transform3D.IDENTITY, true, sockets, TeamColor.encode(color)
    )
    TestHelper.assert_true(registered, "unit registers")
    return entity


func _socket(id: String) -> Dictionary:
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, BoxMesh.new().surface_get_arrays(0))
    return {"id": id, "key": SOCKET_KEY, "mesh": mesh, "pivot": Transform3D.IDENTITY}


func _slot_color(key: String, region: Vector2i, slot: int) -> String:
    var bucket: Dictionary = _renderer._buckets[region][key]
    TestHelper.assert_true(slot >= 0 and slot < int(bucket["active_count"]), "slot is active")
    return _decode((bucket["custom"][slot] as Color).r)


## Colour in the entity's current body slot; asserts every socket agrees.
func _unit_color(entity: Node3D) -> String:
    var entry: Dictionary = _renderer._registry[entity]
    var body := _slot_color(MODEL_PATH, entry["region"], entry["slot"])
    for socket: Dictionary in entry["sockets"]:
        TestHelper.assert_eq(
            _slot_color(SOCKET_KEY, socket["region"], socket["slot"]), body, "socket matches body"
        )
    return body


func _fog_on() -> void:
    var rules := GlobalRules.get_current()
    rules.fog_of_war = true
    rules.shroud_enabled = true


func test_encoding_known_values():
    TestHelper.assert_eq(TeamColor.encode(Color8(255, 0, 0)), 16711681.0, "red is 1 + 0xff0000")
    TestHelper.assert_eq(TeamColor.encode(Color8(0, 0, 1)), 2.0, "lowest blue step")
    TestHelper.assert_eq(TeamColor.encode(Color.BLACK), 1.0, "black is a colour, not NONE")
    TestHelper.assert_true(TeamColor.encode(Color.BLACK) != TeamColor.NONE, "NONE is reserved")


func test_encoding_is_exact_in_32_bit_floats():
    # The top of the range is where a 32-bit float would run out of integers.
    var stored := PackedFloat32Array()
    for code: int in [0xffffff, 0xfffffe, 0xfffffd, 0x800001, 0x000000]:
        stored.append(TeamColor.encode(Color.hex((code << 8) | 0xff)))
        TestHelper.assert_eq(_decode(stored[-1]), "%06x" % code, "code survives")


func test_opaque_masked_material_is_converted_once():
    var source := _material(Image.FORMAT_RGBA8)
    source.roughness = 0.3
    source.normal_enabled = true
    source.normal_texture = _texture(Image.FORMAT_RGB8)
    var shared := TeamColor.shared_material(source) as ShaderMaterial
    TestHelper.assert_true(shared != null, "masked material converts")
    TestHelper.assert_true(TeamColor.shared_material(source) == shared, "one material per source")
    TestHelper.assert_eq(
        shared.get_shader_parameter("base_texture"), source.albedo_texture, "base colour kept"
    )
    TestHelper.assert_eq(
        shared.get_shader_parameter("normal_texture"), source.normal_texture, "normal kept"
    )
    TestHelper.assert_eq(shared.get_shader_parameter("roughness"), source.roughness, "factor kept")


func test_materials_without_a_mask_are_untouched():
    var no_alpha := _material(Image.FORMAT_RGB8)
    TestHelper.assert_true(TeamColor.shared_material(no_alpha) == no_alpha, "RGB texture")
    var glass := _material(Image.FORMAT_RGBA8)
    glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    TestHelper.assert_true(TeamColor.shared_material(glass) == glass, "transparent material")
    var plain := StandardMaterial3D.new()
    TestHelper.assert_true(TeamColor.shared_material(plain) == plain, "untextured material")
    TestHelper.assert_true(TeamColor.shared_material(null) == null, "no material")


func test_opaque_alpha_is_not_a_mask():
    # BC7 always reports an alpha channel, even for a PNG without one.
    for compressed: bool in [false, true]:
        var image := Image.create(8, 8, true, Image.FORMAT_RGBA8)
        image.fill(Color(0.9, 0.9, 0.9, 1.0))
        var masked_image := image.duplicate() as Image
        masked_image.fill_rect(Rect2i(0, 0, 4, 4), Color(0.9, 0.9, 0.9, 0.5))
        if compressed:
            image.compress(Image.COMPRESS_BPTC)
            masked_image.compress(Image.COMPRESS_BPTC)
            TestHelper.assert_eq(image.get_format(), Image.FORMAT_BPTC_RGBA, "BC7 fixture")
        var masked := StandardMaterial3D.new()
        masked.albedo_texture = ImageTexture.create_from_image(masked_image)
        TestHelper.assert_true(TeamColor.shared_material(masked) != masked, "mask is found")
        TestHelper.assert_eq(
            masked.albedo_texture.get_image().is_compressed(), compressed, "texture not modified"
        )
        var opaque := StandardMaterial3D.new()
        opaque.albedo_texture = ImageTexture.create_from_image(image)
        TestHelper.assert_true(
            TeamColor.shared_material(opaque) == opaque, "opaque alpha keeps the material"
        )


func test_features_the_shader_drops_are_named():
    var source := _material(Image.FORMAT_RGBA8)
    source.roughness_texture = _texture(Image.FORMAT_RGB8)
    source.ao_enabled = true
    source.ao_texture = source.roughness_texture
    TestHelper.assert_eq(TeamColor.unsupported_features(source).size(), 0, "contract material")
    source.cull_mode = BaseMaterial3D.CULL_DISABLED
    source.vertex_color_use_as_albedo = true
    source.uv1_scale = Vector3(2, 2, 1)
    source.ao_texture = _texture(Image.FORMAT_RGB8)
    source.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    TestHelper.assert_eq(TeamColor.unsupported_features(source).size(), 5, "each loss is named")


func test_structures_of_two_owners_share_one_material():
    _setup()
    var scene := _model_scene(_material(Image.FORMAT_RGBA8))
    var a := _make_entity(scene, 0, true, EntityData.EntityType.BUILDING)
    var b := _make_entity(scene, 1, true, EntityData.EntityType.BUILDING)
    TestHelper.assert_eq(_node_color(a), _hex(RED), "player 0 colour")
    TestHelper.assert_eq(_node_color(b), _hex(BLUE), "player 1 colour")
    var material := _body(a).get_active_material(0)
    TestHelper.assert_true(material is ShaderMaterial, "team material applied")
    TestHelper.assert_true(material == _body(b).get_active_material(0), "no per-entity copy")
    _teardown()


func test_non_remappable_and_unmasked_models_are_unchanged():
    _setup()
    var masked := _material(Image.FORMAT_RGBA8)
    var plain := _material(Image.FORMAT_RGB8)
    var building := EntityData.EntityType.BUILDING
    var a := _make_entity(_model_scene(masked), 0, false, building)
    TestHelper.assert_true(
        _body(a).get_active_material(0) == masked, "non-remappable keeps its own"
    )
    TestHelper.assert_eq(_node_color(a), "unset", "non-remappable has no colour")
    var b := _make_entity(_model_scene(plain), 0, true, building)
    TestHelper.assert_true(_body(b).get_active_material(0) == plain, "unmasked keeps its own")
    TestHelper.assert_eq(_node_color(b), "unset", "unmasked has no colour")
    _teardown()


func test_placeholder_shows_owner_and_grey_when_unowned():
    _setup()
    var building := EntityData.EntityType.BUILDING
    var owned := _make_entity(null, 1, true, building)
    var unowned := _make_entity(null, -1, true, building)
    TestHelper.assert_eq(_node_color(owned), _hex(BLUE), "placeholder shows the owner")
    TestHelper.assert_eq(_node_color(unowned), "666666", "unowned placeholder keeps its grey")
    TestHelper.assert_true(
        _body(owned).get_active_material(0) == _body(unowned).get_active_material(0),
        "placeholders share one material"
    )
    _teardown()


func test_owner_change_and_roster_rebuild_refresh_structures():
    _setup()
    var scene := _model_scene(_material(Image.FORMAT_RGBA8))
    var entity := _make_entity(scene, 0, true, EntityData.EntityType.BUILDING)
    TestHelper.assert_eq(_node_color(entity), _hex(RED), "starts red")
    (entity.get_node("StatsComponent") as StatsComponent).player_id = 1
    TestHelper.assert_eq(_node_color(entity), _hex(BLUE), "follows the new owner")
    PlayerManager.get_player_data(1).color = GREEN
    PlayerManager.players_changed.emit()
    TestHelper.assert_eq(_node_color(entity), _hex(GREEN), "follows the rebuilt roster")
    _teardown()


func test_structure_ghost_keeps_last_known_colour_until_released():
    _setup()
    var scene := _model_scene(_material(Image.FORMAT_RGBA8))
    var entity := _make_entity(scene, 1, true, EntityData.EntityType.BUILDING)
    var art := _art(entity)
    var depot := _renderer.ghost_depot
    depot.reparent_in(entity, art.get_model_root(), art, Vector2i(10, 10))
    TestHelper.assert_true(depot.has_ghost(entity), "model frozen")
    (entity.get_node("StatsComponent") as StatsComponent).player_id = 0
    TestHelper.assert_eq(_node_color(entity), _hex(BLUE), "ghost keeps the last-known owner")
    depot.release_entry(entity)
    TestHelper.assert_eq(_node_color(entity), _hex(RED), "released model shows the new owner")
    _teardown()


func test_unit_registration_passes_owner_and_leaves_animation_floats_free():
    _setup()
    var infantry := EntityData.EntityType.INFANTRY
    # A placeholder unit has no slot: it is coloured through its node tree.
    var placeholder := _make_entity(null, 1, true, infantry)
    TestHelper.assert_eq(_node_color(placeholder), _hex(BLUE), "node-tree unit coloured")
    var entity := _make_entity(_model_scene(null), 0, true, infantry)
    var art := _art(entity)
    art._resolved_model_path = MODEL_PATH
    art._register_with_renderer(art.get_model_root())
    TestHelper.assert_true(_renderer._registry.has(entity), "unit registered")
    TestHelper.assert_eq(_unit_color(entity), _hex(RED), "instance has the owner colour")
    var entry: Dictionary = _renderer._registry[entity]
    var custom: Color = _renderer._buckets[entry["region"]][MODEL_PATH]["custom"][entry["slot"]]
    TestHelper.assert_eq(Vector3(custom.g, custom.b, custom.a), Vector3.ZERO, "yzw stay free")
    (entity.get_node("StatsComponent") as StatsComponent).player_id = 1
    TestHelper.assert_eq(_unit_color(entity), _hex(BLUE), "owner change reaches the instance")
    _teardown()


func test_only_visible_model_trees_are_tinted():
    # Each tinted mesh takes 1 of about 4096 places in the instance uniform buffer,
    # hidden or not, so an instanced unit must not tint its hidden tree.
    _setup()
    var vehicle := EntityData.EntityType.VEHICLE
    var scene := _model_scene(_material(Image.FORMAT_RGBA8))
    var unit := _make_entity(scene, 0, true, vehicle)
    var art := _art(unit)
    art._resolved_model_path = MODEL_PATH
    art._register_with_renderer(art.get_model_root())
    TestHelper.assert_true(not art.get_model_root().visible, "drawn as an instance")
    TestHelper.assert_eq(_node_color(unit), "unset", "hidden tree takes no space")
    (unit.get_node("StatsComponent") as StatsComponent).player_id = 1
    TestHelper.assert_eq(_node_color(unit), "unset", "owner change leaves the hidden tree alone")
    TestHelper.assert_eq(_unit_color(unit), _hex(BLUE), "the instance follows the owner")
    # A map editor or preview unit is never instanced: its tree is what you see.
    var preview := _make_entity(scene, 0, true, vehicle)
    preview.set_meta(EntityFactory.DETACHED_META, true)
    _art(preview)._register_with_renderer(_art(preview).get_model_root())
    TestHelper.assert_true(not _renderer._registry.has(preview), "preview is not instanced")
    TestHelper.assert_eq(_node_color(preview), _hex(RED), "visible tree is tinted")
    _teardown()


func test_unit_entering_a_full_region_shows_its_colour():
    _setup()
    var unit := _make_entity(
        _model_scene(_material(Image.FORMAT_RGBA8)), 0, true, EntityData.EntityType.VEHICLE
    )
    var art := _art(unit)
    art._resolved_model_path = MODEL_PATH
    art._register_with_renderer(art.get_model_root())
    for i in UnitMeshRenderer.MAX_INSTANCES_PER_REGION:
        _make_unit(Vector3(1000, 0, 1000), 1, BLUE)
    unit.global_position = Vector3(1000, 0, 1000)
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(_renderer._registry[unit]["slot"], -1, "no slot in the full region")
    TestHelper.assert_true(art.get_model_root().visible, "falls back to its node tree")
    TestHelper.assert_eq(_node_color(unit), _hex(RED), "tree has the owner colour")
    (unit.get_node("StatsComponent") as StatsComponent).player_id = 1
    TestHelper.assert_eq(_node_color(unit), _hex(BLUE), "tree follows an owner change")
    _teardown()


func test_dropped_socket_leaves_other_units_alone():
    _setup()
    var many: Array = []
    for i in UnitMeshRenderer.MAX_INSTANCES_PER_REGION:
        many.append(_socket(str(i)))
    var holder := _make_unit(Vector3(1000, 0, 1000), 1, BLUE, many)
    var mover := _make_unit(Vector3(2, 0, 2), 0, RED, [_socket("main")])
    mover.global_position = Vector3(1000, 0, 1000)
    _renderer._physics_process(0.0)
    TestHelper.assert_eq(
        _renderer._registry[mover]["sockets"][0]["slot"], -1, "no slot for the mover's socket"
    )
    _renderer.unregister(mover)
    var slots: Dictionary = {}
    for socket: Dictionary in _renderer._registry[holder]["sockets"]:
        slots[socket["slot"]] = true
    TestHelper.assert_eq(
        slots.size(), UnitMeshRenderer.MAX_INSTANCES_PER_REGION, "sockets have distinct slots"
    )
    TestHelper.assert_true(not slots.has(-1), "no socket lost its slot")
    TestHelper.assert_eq(_unit_color(holder), _hex(BLUE), "all sockets keep their colour")
    _teardown()


func test_multimesh_buckets_enable_custom_data():
    _setup()
    var unit := _make_unit(Vector3(2, 0, 2), 0, RED)
    var region: Vector2i = _renderer._registry[unit]["region"]
    var multimesh: MultiMesh = _renderer._buckets[region][MODEL_PATH]["multimesh"]
    TestHelper.assert_true(multimesh.use_custom_data, "bucket has per-instance custom data")
    _teardown()


func test_colour_follows_unit_through_swap_remove():
    _setup()
    var sockets := [_socket("l"), _socket("r")]
    var a := _make_unit(Vector3(2, 0, 2), 0, RED, sockets)
    var b := _make_unit(Vector3(4, 0, 4), 0, GREEN, sockets)
    var c := _make_unit(Vector3(6, 0, 6), 0, BLUE, sockets)
    _renderer.unregister(a)
    TestHelper.assert_eq(_renderer._registry[c]["slot"], 0, "last unit moved into the freed slot")
    TestHelper.assert_eq(_unit_color(b), _hex(GREEN), "untouched unit")
    TestHelper.assert_eq(_unit_color(c), _hex(BLUE), "moved unit keeps its colour")
    # A reused slot must not inherit what its previous occupant left behind.
    var d := _make_unit(Vector3(8, 0, 8), 0, RED, sockets)
    TestHelper.assert_eq(_unit_color(d), _hex(RED), "reused slot takes the new colour")
    _teardown()


func test_colour_follows_unit_across_regions():
    _setup()
    var mover := _make_unit(Vector3(2, 0, 2), 0, RED, [_socket("main")])
    var stays := _make_unit(Vector3(4, 0, 4), 0, BLUE, [_socket("main")])
    var old_region: Vector2i = _renderer._registry[mover]["region"]
    mover.global_position = Vector3(1000, 0, 1000)
    _renderer._physics_process(0.0)
    TestHelper.assert_true(_renderer._registry[mover]["region"] != old_region, "migrated")
    TestHelper.assert_eq(_unit_color(mover), _hex(RED), "migrated unit keeps its colour")
    TestHelper.assert_eq(_unit_color(stays), _hex(BLUE), "unit left behind keeps its colour")
    _teardown()


func test_fog_ghost_keeps_last_known_colour_until_revealed():
    _setup()
    _fog_on()
    var cell := Vector2i(40, 40)
    var enemy := _make_unit(CellUtil.cell_to_world(cell), 1, BLUE, [_socket("main")])
    ShroudSystem.explore_area(0, cell, 1)
    ShroudSystem.resolve_dirty()
    _renderer._physics_process(0.0)
    TestHelper.assert_true(_renderer._registry[enemy]["fogged"], "frozen in fog")
    TestHelper.assert_eq(_unit_color(enemy), _hex(BLUE), "ghost keeps its colour")
    _renderer.set_team_color(enemy, TeamColor.encode(GREEN))
    TestHelper.assert_eq(_unit_color(enemy), _hex(BLUE), "owner change is hidden by fog")
    ShroudSystem.register_revealer(0, cell, 5, 0.0, true)
    _renderer._physics_process(0.0)
    TestHelper.assert_true(not _renderer._registry[enemy]["fogged"], "revealed")
    TestHelper.assert_eq(_unit_color(enemy), _hex(GREEN), "reveal shows the new owner")
    _teardown()


func test_tombstone_keeps_colour_through_swap_remove():
    _setup()
    _fog_on()
    var cell := Vector2i(40, 40)
    var pos := CellUtil.cell_to_world(cell)
    var friendly := _make_unit(pos, 0, RED)
    var enemy := _make_unit(pos, 1, BLUE)
    ShroudSystem.explore_area(0, cell, 1)
    ShroudSystem.resolve_dirty()
    _renderer._physics_process(0.0)
    TestHelper.assert_true(_renderer._registry[enemy]["fogged"], "enemy frozen in fog")
    _renderer.unregister(enemy)
    TestHelper.assert_eq(_renderer._tombstones.size(), 1, "tombstone left behind")
    var freed: int = _renderer._registry[friendly]["slot"]
    TestHelper.assert_true(_renderer._tombstones.values()[0]["slot"] > freed, "tombstone is last")
    _renderer.unregister(friendly)
    var tombstone: Dictionary = _renderer._tombstones.values()[0]
    TestHelper.assert_eq(tombstone["slot"], freed, "tombstone moved into the freed slot")
    TestHelper.assert_eq(
        _slot_color(MODEL_PATH, tombstone["region"], tombstone["slot"]),
        _hex(BLUE),
        "tombstone keeps its colour"
    )
    _teardown()


func test_baked_unit_mesh_uses_the_shared_team_material():
    var masked := _material(Image.FORMAT_RGBA8)
    var root := _model_scene(masked).instantiate() as Node3D
    # A second part with the same material must still merge after the conversion.
    var turret := (root.get_node("Body") as MeshInstance3D).duplicate() as MeshInstance3D
    turret.position = Vector3(0, 2, 0)
    root.add_child(turret)
    var mesh: ArrayMesh = ModelBaker.bake_merged_mesh(root, true)["mesh"]
    root.free()
    TestHelper.assert_eq(mesh.get_surface_count(), 1, "parts that share a material merge")
    TestHelper.assert_eq(mesh.get_aabb().size.y, 3.0, "both parts are in the mesh")
    TestHelper.assert_true(
        mesh.surface_get_material(0) == TeamColor.shared_material(masked), "shared team material"
    )
