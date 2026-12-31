extends Node

# ArtComponent unit tests — BatchLoader integration, animation clip engine,
# power gating, damaged swap, theater resolution, and one-shot clips.

const ART_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/ArtComponent.gd")

var _signal_fired := false


## Counts the errors that mention a text.
class MessageCounter:
    extends Logger
    var errors: int = 0
    var _text: String = ""

    func _init(text: String) -> void:
        _text = text

    func _log_error(
        _function: String,
        _file: String,
        _line: int,
        code: String,
        rationale: String,
        _editor_notify: bool,
        error_type: int,
        _backtraces: Array[ScriptBacktrace]
    ) -> void:
        if error_type == Logger.ERROR_TYPE_ERROR and _text in code + rationale:
            errors += 1


func _write_broken(path: String) -> void:
    FileAccess.open(path, FileAccess.WRITE).store_string("[gd_scene format=3]\n[node name=")


## Size of the placeholder box on display, or zero.
func _placeholder_size(comp: ArtComponent) -> Vector3:
    var box := comp.get_model_root() as MeshInstance3D
    return (box.mesh as BoxMesh).size if box else Vector3.ZERO


func _make_component(entity: Node3D) -> ArtComponent:
    var comp := Node3D.new()
    comp.name = "ArtComponent"
    comp.set_script(ART_COMPONENT_SCRIPT)
    entity.add_child(comp)
    return comp as ArtComponent


func _make_data(path: String) -> EntityData:
    var data := EntityData.new()
    data.id = "TEST_ART"
    var art := ArtData.new()
    art.id = "TEST_ART"
    art.model_path = path
    data.art_data = art
    data.foundation = Vector2i(1, 1)
    return data


func _make_scene() -> PackedScene:
    var root := Node3D.new()
    root.name = "TestModel"
    var ps := PackedScene.new()
    ps.pack(root)
    root.free()
    return ps


func _make_animated_scene(
    anim_name: String, length: float = 1.0, material: Material = null
) -> PackedScene:
    var root := Node3D.new()
    root.name = "ClipModel"
    var ap := AnimationPlayer.new()
    ap.name = "AnimationPlayer"
    var lib := AnimationLibrary.new()
    var anim := Animation.new()
    anim.length = length
    lib.add_animation(anim_name, anim)
    ap.add_animation_library("", lib)
    root.add_child(ap)
    ap.owner = root
    if material:
        var surface: MeshInstance3D = MeshInstance3D.new()
        surface.name = "Surface"
        var box: BoxMesh = BoxMesh.new()
        box.material = material
        surface.mesh = box
        root.add_child(surface)
        surface.owner = root
    var ps := PackedScene.new()
    ps.pack(root)
    root.free()
    return ps


func _make_clip(
    role: AnimClipData.Role, model_path: String, clip_name: String = ""
) -> AnimClipData:
    var clip := AnimClipData.new()
    clip.role = role
    clip.model_path = model_path
    clip.clip_name = clip_name
    return clip


## Builds an entity (optional Power/Health siblings) with a configured
## ArtComponent. Returns [entity, art, power, health].
func _configured_art(
    model_path: String, animations: Array[AnimClipData], with_health := false, with_power := false
) -> Array:
    var entity := Node3D.new()
    var power: PowerComponent = null
    if with_power:
        power = PowerComponent.new()
        power.name = "PowerComponent"
        entity.add_child(power)
    var health: HealthComponent = null
    if with_health:
        health = HealthComponent.new()
        health.name = "HealthComponent"
        health.max_health = 100
        health.current_health = 100
        entity.add_child(health)
    var comp := _make_component(entity)
    var data := _make_data(model_path)
    data.art_data.animations = animations
    comp.configure(data)
    return [entity, comp, power, health]


func _on_model_loaded() -> void:
    _signal_fired = true


func test_batch_loader_cache_hit_instantiates_synchronously():
    var path := "res://__test_batch_cache_hit__.tscn"
    BatchLoader._cache[path] = _make_scene()

    var entity := Node3D.new()
    var comp := _make_component(entity)
    _signal_fired = false
    comp.model_loaded.connect(_on_model_loaded)
    comp.configure(_make_data(path))

    var has_child: bool = comp.get_child_count() > 0
    TestHelper.assert_true(has_child, "BatchLoader cache hit adds model as child synchronously")
    TestHelper.assert_true(
        not _signal_fired, "cache hit defers model_loaded until after configure() returns"
    )

    BatchLoader._cache.erase(path)
    entity.free()


func test_uncached_model_loads_in_the_background():
    var path := "res://games/ts/assets/models/gdi_conyard01.glb"
    BatchLoader._cache.erase(path)
    TestHelper.assert_true(ResourceLoader.exists(path), "test model resource exists")

    var entity := Node3D.new()
    var comp := _make_component(entity)
    comp.configure(_make_data(path))

    TestHelper.assert_true(comp._waiting_for == [path], "the component waits for the model path")

    BatchLoader._cache.erase(path)
    entity.free()


func test_missing_model_shows_the_placeholder():
    var entity := Node3D.new()
    var comp := _make_component(entity)
    var data := _make_data("res://does_not_exist_model.glb")
    data.art_data.placeholder_size = Vector3(3, 1, 2)
    comp.configure(data)

    TestHelper.assert_eq(_placeholder_size(comp), Vector3(3, 1, 2), "the placeholder is shown")
    TestHelper.assert_true(comp._waiting_for.is_empty(), "missing model does not start a load")

    entity.free()


func test_missing_model_writes_one_error():
    var path := "res://missing_for_two.glb"
    var messages := MessageCounter.new(path)
    OS.add_logger(messages)
    for i in 2:
        var entity := Node3D.new()
        var comp := _make_component(entity)
        comp.configure(_make_data(path))
        TestHelper.assert_true(comp.get_model_root() != null, "entity %d has a placeholder" % i)
        entity.free()
    OS.remove_logger(messages)
    TestHelper.assert_eq(messages.errors, 1, "one error with the path for both entities")


func test_waiting_component_loads_directly_after_a_failed_batch():
    var path := "user://art_fails_once.tscn"
    _write_broken(path)
    var entity := Node3D.new()
    var comp := _make_component(entity)
    comp.configure(_make_data(path))
    TestHelper.assert_true(comp.get_model_root() == null, "setup: the model is loading")
    while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
        OS.delay_msec(1)
    ResourceSaver.save(_make_scene(), path)
    TestHelper.finish_model_loads()
    var body := comp.get_model_root()
    TestHelper.assert_true(body != null and body.name == "TestModel", "the direct load shows it")
    entity.free()
    DirAccess.remove_absolute(path)


func test_waiting_component_shows_the_placeholder_when_every_load_fails():
    var path := "user://art_always_fails.tscn"
    _write_broken(path)
    var entity := Node3D.new()
    var comp := _make_component(entity)
    var data := _make_data(path)
    data.art_data.placeholder_size = Vector3(3, 1, 2)
    var messages := MessageCounter.new("BatchLoader: model cannot be loaded: " + path)
    OS.add_logger(messages)
    comp.configure(data)
    TestHelper.assert_true(comp.get_model_root() == null, "setup: the model is loading")
    TestHelper.finish_model_loads()
    OS.remove_logger(messages)
    TestHelper.assert_eq(_placeholder_size(comp), Vector3(3, 1, 2), "the placeholder is shown")
    TestHelper.assert_eq(messages.errors, 1, "one error with the path")

    # A later entity asks again, and by now the file is fine.
    ResourceSaver.save(_make_scene(), path)
    var second := Node3D.new()
    var second_comp := _make_component(second)
    second_comp.configure(data)
    TestHelper.finish_model_loads()
    var body := second_comp.get_model_root()
    TestHelper.assert_true(
        body != null and body.name == "TestModel", "the second request shows the model"
    )
    entity.free()
    second.free()
    BatchLoader._cache.erase(path)
    DirAccess.remove_absolute(path)


func test_many_components_try_a_broken_model_once():
    var path := "user://art_broken_for_many.tscn"
    _write_broken(path)
    # The engine writes this for every load that fails.
    var messages := MessageCounter.new("Failed loading resource: " + path)
    OS.add_logger(messages)
    var entities: Array[Node3D] = []
    var comps: Array[ArtComponent] = []
    for i in 5:
        entities.append(Node3D.new())
        comps.append(_make_component(entities[i]))
        comps[i].configure(_make_data(path))
        TestHelper.assert_true(comps[i].get_model_root() == null, "setup: %d is waiting" % i)
    TestHelper.finish_model_loads()
    OS.remove_logger(messages)
    for i in 5:
        TestHelper.assert_true(comps[i].get_model_root() != null, "entity %d has a placeholder" % i)
        entities[i].free()
    TestHelper.assert_eq(messages.errors, 2, "one load in the background and one direct load")
    DirAccess.remove_absolute(path)


func test_unit_with_a_missing_model_draws_its_placeholder():
    var entity := Node3D.new()
    var comp := _make_component(entity)
    var data := _make_data("res://missing_unit_model.glb")
    data.entity_type = EntityData.EntityType.VEHICLE
    comp.configure(data)
    (Engine.get_main_loop() as SceneTree).root.add_child(entity)
    comp._register_with_renderer(comp.get_model_root())
    TestHelper.assert_true(UnitMeshRenderer._registry.has(entity), "the unit is registered")
    TestHelper.assert_true(comp.get_model_root().visible, "its placeholder is drawn")
    entity.free()


func test_model_that_loads_while_the_entity_is_away_shows_on_return():
    var path := "user://art_comes_back.tscn"
    ResourceSaver.save(_make_scene(), path)
    var root := (Engine.get_main_loop() as SceneTree).root
    var entity := Node3D.new()
    var comp := _make_component(entity)
    comp.configure(_make_data(path))
    root.add_child(entity)
    TestHelper.assert_true(comp.get_model_root() == null, "setup: the model is loading")
    root.remove_child(entity)
    TestHelper.finish_model_loads()
    TestHelper.assert_true(BatchLoader.is_loaded(path), "setup: the model is there")
    root.add_child(entity)
    TestHelper.assert_true(comp.get_model_root() != null, "the entity shows its model")
    entity.free()
    BatchLoader._cache.erase(path)
    DirAccess.remove_absolute(path)


func test_cache_shared_across_components():
    var path := "res://__test_shared_batch_cache__.tscn"
    BatchLoader._cache[path] = _make_scene()

    var entity_a := Node3D.new()
    var comp_a := _make_component(entity_a)
    comp_a.configure(_make_data(path))

    var entity_b := Node3D.new()
    var comp_b := _make_component(entity_b)
    comp_b.configure(_make_data(path))

    var both_have_model: bool = comp_a.get_child_count() > 0 and comp_b.get_child_count() > 0
    var neither_waiting: bool = comp_a._waiting_for.is_empty() and comp_b._waiting_for.is_empty()
    TestHelper.assert_true(
        both_have_model, "both components instantiate from the shared BatchLoader cache"
    )
    TestHelper.assert_true(neither_waiting, "cached path triggers no threaded load in either")

    BatchLoader._cache.erase(path)
    entity_a.free()
    entity_b.free()


# --- Animation clip engine ---------------------------------------------------


func test_clip_instantiated_at_offset():
    var base := "res://__art_base_offset__.tscn"
    var clip_path := "res://__art_clip_offset__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[clip_path] = _make_animated_scene("spin")

    var entry := _make_clip(AnimClipData.Role.ACTIVE, clip_path, "spin")
    entry.offset = Vector3(0, 1.5, 0)
    var ctx := _configured_art(base, [entry])
    var comp: ArtComponent = ctx[1]
    var node: Node3D = comp._clips[0]["node"]
    TestHelper.assert_true(is_instance_valid(node), "clip node instantiated")
    TestHelper.assert_true(node.position.is_equal_approx(entry.offset), "clip sits at its offset")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(clip_path)
    ctx[0].free()


func test_empty_path_skipped():
    var base := "res://__art_base_empty__.tscn"
    BatchLoader._cache[base] = _make_scene()
    var ctx := _configured_art(base, [_make_clip(AnimClipData.Role.ACTIVE, "")])
    var comp: ArtComponent = ctx[1]
    TestHelper.assert_eq(comp._clips.size(), 0, "empty model_path yields no clip")

    BatchLoader._cache.erase(base)
    ctx[0].free()


func test_missing_clip_does_not_block_base():
    var base := "res://__art_base_missing_clip__.tscn"
    var good := "res://__art_good_clip__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[good] = _make_animated_scene("spin")

    var ctx := _configured_art(
        base,
        [
            _make_clip(AnimClipData.Role.ACTIVE, "res://__art_absent_clip__.tscn", "spin"),
            _make_clip(AnimClipData.Role.ACTIVE, good, "spin"),
        ],
    )
    var comp: ArtComponent = ctx[1]
    TestHelper.assert_true(is_instance_valid(comp._model_root), "base model still loads")
    TestHelper.assert_eq(comp._clips.size(), 1, "only the loadable clip is instantiated")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(good)
    ctx[0].free()


func test_clip_animation_plays_with_speed_and_loop():
    var base := "res://__art_base_play__.tscn"
    var clip_path := "res://__art_clip_play__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[clip_path] = _make_animated_scene("spin")

    var entry := _make_clip(AnimClipData.Role.ACTIVE, clip_path, "spin")
    entry.speed_scale = 0.5
    entry.loop = true
    var ctx := _configured_art(base, [entry])
    var comp: ArtComponent = ctx[1]
    var player: AnimationPlayer = comp._clips[0]["player"]
    TestHelper.assert_true(player.is_playing(), "clip animation is playing")
    TestHelper.assert_eq(
        String(player.current_animation), "spin", "clip_name selects the animation"
    )
    TestHelper.assert_true(absf(player.speed_scale - 0.5) < 0.0001, "speed_scale is applied")
    TestHelper.assert_eq(
        player.get_animation("spin").loop_mode, Animation.LOOP_LINEAR, "loop sets LOOP_LINEAR"
    )

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(clip_path)
    ctx[0].free()


func test_clip_without_animation_player_is_inert():
    var base := "res://__art_base_inert__.tscn"
    var clip_path := "res://__art_clip_inert__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[clip_path] = _make_scene()

    var ctx := _configured_art(base, [_make_clip(AnimClipData.Role.ACTIVE, clip_path)])
    var comp: ArtComponent = ctx[1]
    TestHelper.assert_eq(comp._clips.size(), 1, "clip node still instantiated")
    TestHelper.assert_true(comp._clips[0]["player"] == null, "no player resolved")
    TestHelper.assert_eq(comp._clips[0]["anim_name"], "", "no animation name resolved")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(clip_path)
    ctx[0].free()


# --- Power gating ------------------------------------------------------------


func test_power_gate_pauses_only_power_required_clips():
    var base := "res://__art_base_power__.tscn"
    var clip_path := "res://__art_clip_power__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[clip_path] = _make_animated_scene("spin")

    var gated := _make_clip(AnimClipData.Role.ACTIVE, clip_path, "spin")
    gated.requires_power = true
    var free := _make_clip(AnimClipData.Role.ACTIVE, clip_path, "spin")
    free.requires_power = false

    var ctx := _configured_art(base, [gated, free], false, true)
    var comp: ArtComponent = ctx[1]
    var power: PowerComponent = ctx[2]
    var gated_player: AnimationPlayer = comp._clips[0]["player"]
    var free_player: AnimationPlayer = comp._clips[1]["player"]
    TestHelper.assert_true(gated_player.is_playing(), "gated clip plays while online")
    TestHelper.assert_true(free_player.is_playing(), "free clip plays while online")

    power.set_online(false)
    TestHelper.assert_true(not gated_player.is_playing(), "power-required clip pauses")
    TestHelper.assert_true(free_player.is_playing(), "non-power clip keeps playing")

    power.set_online(true)
    TestHelper.assert_true(gated_player.is_playing(), "power-required clip resumes")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(clip_path)
    ctx[0].free()


# --- Damaged swap ------------------------------------------------------------


func test_damaged_swap_at_threshold_and_revert():
    var base := "res://__art_base_damage__.tscn"
    var normal_path := "res://__art_clip_normal__.tscn"
    var damaged_path := "res://__art_clip_damaged__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[normal_path] = _make_animated_scene("idle")
    BatchLoader._cache[damaged_path] = _make_animated_scene("idle_damaged")

    var entry := _make_clip(AnimClipData.Role.ACTIVE, normal_path, "idle")
    entry.damaged_model_path = damaged_path
    var ctx := _configured_art(base, [entry], true)
    var comp: ArtComponent = ctx[1]
    var health: HealthComponent = ctx[3]
    var normal: Node3D = comp._clips[0]["node"]
    var damaged: Node3D = comp._clips[0]["damaged_node"]
    TestHelper.assert_true(normal.visible, "normal clip visible at full health")
    TestHelper.assert_true(not damaged.visible, "damaged clip hidden at full health")

    health.current_health = 50
    TestHelper.assert_true(not normal.visible, "normal clip hidden at exactly 50%")
    TestHelper.assert_true(damaged.visible, "damaged clip shown at exactly 50%")
    TestHelper.assert_true(
        (comp._clips[0]["damaged_player"] as AnimationPlayer).is_playing(), "damaged clip plays"
    )

    health.current_health = 60
    TestHelper.assert_true(normal.visible, "normal clip restored above 50%")
    TestHelper.assert_true(not damaged.visible, "damaged clip hidden above 50%")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(normal_path)
    BatchLoader._cache.erase(damaged_path)
    ctx[0].free()


func test_no_damaged_variant_is_unaffected():
    var base := "res://__art_base_nodamage__.tscn"
    var normal_path := "res://__art_clip_nodamage__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[normal_path] = _make_animated_scene("idle")

    var entry := _make_clip(AnimClipData.Role.ACTIVE, normal_path, "idle")
    var ctx := _configured_art(base, [entry], true)
    var comp: ArtComponent = ctx[1]
    var health: HealthComponent = ctx[3]
    var normal: Node3D = comp._clips[0]["node"]

    health.current_health = 40
    TestHelper.assert_true(normal.visible, "normal clip continues without a damaged variant")
    TestHelper.assert_true(comp._clips[0].get("damaged_node") == null, "no damaged node exists")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(normal_path)
    ctx[0].free()


# --- Theater resolution ------------------------------------------------------


func test_theater_suffix_resolution():
    var generic := "res://__theater_res_generic.tres"
    var snow := "res://__theater_res_generic_snow.tres"
    var a := ArtData.new()
    a.id = "GENERIC"
    var b := ArtData.new()
    b.id = "SNOW"
    TestHelper.assert_eq(ResourceSaver.save(a, generic), OK, "generic test resource saved")
    TestHelper.assert_eq(ResourceSaver.save(b, snow), OK, "snow test resource saved")

    var art := ArtData.new()
    art.id = "T"

    art.new_theater = true
    TestHelper.assert_eq(art.resolve_art_path(generic, "snow"), snow, "theater variant selected")
    TestHelper.assert_eq(
        art.resolve_art_path(generic, "desert"), generic, "missing variant falls back to generic"
    )

    art.new_theater = false
    TestHelper.assert_eq(art.resolve_art_path(generic, "snow"), generic, "disabled uses generic")

    art.new_theater = true
    TestHelper.assert_eq(art.resolve_art_path(generic, ""), generic, "no theater uses generic")

    DirAccess.remove_absolute(generic)
    DirAccess.remove_absolute(snow)


# --- One-shot lifecycle clips ------------------------------------------------


func test_door_forward_and_reverse():
    var base := "res://__art_base_door__.tscn"
    var door_path := "res://__art_clip_door__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[door_path] = _make_animated_scene("open")

    var entry := _make_clip(AnimClipData.Role.DOOR, door_path, "open")
    var ctx := _configured_art(base, [entry])
    var comp: ArtComponent = ctx[1]
    var player: AnimationPlayer = comp._clips[0]["player"]
    TestHelper.assert_eq(
        player.get_animation("open").loop_mode, Animation.LOOP_NONE, "door is forced non-looping"
    )
    TestHelper.assert_true(not player.is_playing(), "idle door is not playing")
    TestHelper.assert_true(
        absf(player.current_animation_position) < 0.0001, "idle door rests on frame 0"
    )

    comp._on_exit_in_progress()
    TestHelper.assert_true(player.get_playing_speed() > 0.0, "door plays forward to open")

    comp._on_exit_completed()
    TestHelper.assert_true(player.get_playing_speed() < 0.0, "door plays backward to close")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(door_path)
    ctx[0].free()


func test_production_clip_starts_and_stops():
    var base := "res://__art_base_prod__.tscn"
    var prod_path := "res://__art_clip_prod__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[prod_path] = _make_animated_scene("produce")

    var entry := _make_clip(AnimClipData.Role.PRODUCTION, prod_path, "produce")
    var ctx := _configured_art(base, [entry])
    var comp: ArtComponent = ctx[1]
    var node: Node3D = comp._clips[0]["node"]
    var player: AnimationPlayer = comp._clips[0]["player"]
    TestHelper.assert_eq(
        player.get_animation("produce").loop_mode,
        Animation.LOOP_NONE,
        "production is forced non-looping"
    )
    TestHelper.assert_true(not node.visible, "production clip hidden while idle")

    comp._on_exit_in_progress()
    TestHelper.assert_true(node.visible, "production clip shown while factory busy")
    TestHelper.assert_true(player.is_playing(), "production clip plays while factory busy")

    comp._on_exit_completed()
    TestHelper.assert_true(not node.visible, "production clip hidden when idle again")
    TestHelper.assert_true(not player.is_playing(), "production clip stops when idle again")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(prod_path)
    ctx[0].free()


func test_active_clip_can_wait_for_buildup_to_reveal_its_first_pose() -> void:
    var base: String = "res://__art_wait_base__.tscn"
    var cover: String = "res://__art_wait_cover__.tscn"
    var spin: String = "res://__art_wait_spin__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[cover] = _make_animated_scene("build", 2.0)
    BatchLoader._cache[spin] = _make_animated_scene("spin", 8.0)
    var dish: AnimClipData = _make_clip(AnimClipData.Role.ACTIVE, spin)
    dish.start_after_buildup = true
    dish.damaged_model_path = spin
    var lamps: AnimClipData = _make_clip(AnimClipData.Role.ACTIVE, spin)
    var build: AnimClipData = _make_clip(AnimClipData.Role.BUILDUP, cover)
    var ctx: Array = _configured_art(base, [dish, lamps, build], true, true)
    var power: PowerComponent = ctx[2]
    var health: HealthComponent = ctx[3]
    var art: ArtComponent = ctx[1]
    var active: AnimationPlayer = art._clips[0]["player"]
    var other: AnimationPlayer = art._clips[1]["player"]
    var assembly: AnimationPlayer = art._clips[2]["player"]
    TestHelper.assert_true(active.is_playing(), "a preplaced dish spins immediately")
    active.advance(0.25)
    art.play_buildup()
    TestHelper.assert_true(assembly.is_playing(), "the buildup started")
    TestHelper.assert_true(not active.is_playing(), "the hidden dish waits at its first pose")
    TestHelper.assert_true(other.is_playing(), "ordinary loops still run under the buildup")
    health.current_health = 40
    var broken: AnimationPlayer = art._clips[0]["damaged_player"]
    TestHelper.assert_true(not broken.is_playing(), "the damaged dish also waits")
    power.set_online(false)
    health.current_health = 80
    power.set_online(true)
    TestHelper.assert_true(not active.is_playing(), "power returning cannot start a hidden dish")
    assembly.advance(2.1)
    TestHelper.assert_true(not art.is_building_up(), "the buildup finished")
    TestHelper.assert_true(active.is_playing(), "revealing the dish starts the loop")
    TestHelper.assert_eq(active.current_animation_position, 0.0, "starts at the authored angle")
    active.advance(0.25)
    TestHelper.assert_true(active.current_animation_position > 0.0, "the dish turns after reveal")
    ctx[0].free()
    for path: String in [base, cover, spin]:
        BatchLoader._cache.erase(path)


func test_buildup_hides_and_reveals():
    var base := "res://__art_base_buildup__.tscn"
    var buildup_path := "res://__art_clip_buildup__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[buildup_path] = _make_animated_scene("assemble")

    var entry := _make_clip(AnimClipData.Role.BUILDUP, buildup_path, "assemble")
    var ctx := _configured_art(base, [entry])
    var comp: ArtComponent = ctx[1]
    var node: Node3D = comp._clips[0]["node"]
    var player: AnimationPlayer = comp._clips[0]["player"]
    TestHelper.assert_eq(
        player.get_animation("assemble").loop_mode,
        Animation.LOOP_NONE,
        "buildup is forced non-looping despite the default loop flag"
    )
    TestHelper.assert_true(not node.visible, "buildup clip hidden before placement")

    comp.play_buildup()
    TestHelper.assert_true(comp._model_root.visible == false, "base model hidden during buildup")
    TestHelper.assert_true(node.visible, "buildup clip shown while playing")
    TestHelper.assert_true(player.is_playing(), "buildup clip plays")

    comp._on_buildup_finished("assemble")
    TestHelper.assert_true(comp._model_root.visible, "base model revealed when buildup finishes")
    TestHelper.assert_true(not node.visible, "buildup clip hidden when done")

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(buildup_path)
    ctx[0].free()


func _running_clip(entry: AnimClipData, remappable: bool = false) -> ArtComponent:
    var base: String = "res://__art_shading_base__.tscn"
    BatchLoader._cache[base] = _make_scene()
    var entity: Node3D = Node3D.new()
    if remappable:
        var stats: StatsComponent = StatsComponent.new()
        stats.name = "StatsComponent"
        stats.player_id = -1
        entity.add_child(stats)
    var comp: ArtComponent = _make_component(entity)
    var data: EntityData = _make_data(base)
    data.art_data.animations = [entry]
    data.art_data.is_remappable = remappable
    comp.configure(data)
    BatchLoader._cache.erase(base)
    (Engine.get_main_loop() as SceneTree).root.add_child(entity)
    if entry.role == AnimClipData.Role.BUILDUP:
        comp.play_buildup()
    return comp


func test_buildup_shading_is_opt_in_per_clip() -> void:
    var path: String = "res://__art_shading__.tscn"
    var source: StandardMaterial3D = StandardMaterial3D.new()
    BatchLoader._cache[path] = _make_animated_scene("assemble", 2.0, source)
    var shaded: AnimClipData = _make_clip(AnimClipData.Role.BUILDUP, path)
    shaded.buildup_shading = BuildupShading.new()
    shaded.buildup_shading.grain_size = 3.0
    shaded.buildup_shading.noise_strength = 0.125
    shaded.buildup_shading.color_start = 0.25
    shaded.buildup_shading.color_end = 0.75
    var comp: ArtComponent = _running_clip(shaded)
    var mesh: MeshInstance3D = comp.get_node("ClipModel/Surface")
    var material: ShaderMaterial = mesh.get_active_material(0) as ShaderMaterial
    TestHelper.assert_true(material != null, "an opted-in buildup renders with the shader")
    if material:
        TestHelper.assert_eq(material.get_shader_parameter("grain_size"), 3.0)
        TestHelper.assert_eq(material.get_shader_parameter("noise_strength"), 0.125)
        TestHelper.assert_eq(material.get_shader_parameter("color_start"), 0.25)
        TestHelper.assert_eq(material.get_shader_parameter("color_end"), 0.75)

    var plain: AnimClipData = _make_clip(AnimClipData.Role.BUILDUP, path)
    var active: AnimClipData = _make_clip(AnimClipData.Role.ACTIVE, path)
    active.buildup_shading = shaded.buildup_shading
    var messages: MessageCounter = MessageCounter.new("AnimationPlayer has no current animation")
    OS.add_logger(messages)
    for entry: AnimClipData in [plain, active]:
        var other: ArtComponent = _running_clip(entry)
        var surface: MeshInstance3D = other.get_node("ClipModel/Surface")
        TestHelper.assert_true(surface.is_visible_in_tree(), "the other clip is on display")
        TestHelper.assert_eq(surface.get_active_material(0), source, "original material retained")
        other.get_parent().free()
    OS.remove_logger(messages)
    TestHelper.assert_eq(messages.errors, 0, "starting the active clip needs no previous pose")
    comp.get_parent().free()
    BatchLoader._cache.erase(path)


func test_buildup_shading_keeps_the_team_mask_on_owner_change() -> void:
    var path: String = "res://__art_shading_mask__.tscn"
    var mask: Image = Image.create(4, 4, false, Image.FORMAT_RGBA8)
    mask.fill(Color(1.0, 1.0, 1.0, 0.5))
    var source: StandardMaterial3D = StandardMaterial3D.new()
    source.albedo_texture = ImageTexture.create_from_image(mask)
    BatchLoader._cache[path] = _make_animated_scene("assemble", 2.0, source)
    var entry: AnimClipData = _make_clip(AnimClipData.Role.BUILDUP, path)
    entry.buildup_shading = BuildupShading.new()
    var comp: ArtComponent = _running_clip(entry, true)
    var mesh: MeshInstance3D = comp.get_node("ClipModel/Surface")
    var player: AnimationPlayer = comp.get_node("ClipModel/AnimationPlayer")
    var stats: StatsComponent = comp.get_parent().get_node("StatsComponent")
    player.seek(1.5, true)
    var neutral: float = TeamColor.for_player(-1)
    TestHelper.assert_true(
        neutral != TeamColor.for_player(0), "the new owner has a distinct colour"
    )
    TestHelper.assert_eq(mesh.get_instance_shader_parameter("team_color"), neutral)
    stats.player_id = 0
    TestHelper.assert_eq(mesh.get_instance_shader_parameter("team_color"), TeamColor.for_player(0))
    var material: ShaderMaterial = mesh.get_active_material(0) as ShaderMaterial
    TestHelper.assert_eq(material.get_shader_parameter("base_texture"), source.albedo_texture)
    TestHelper.assert_eq(material.get_shader_parameter("buildup_progress"), 0.75)
    comp.get_parent().free()
    BatchLoader._cache.erase(path)


func test_buildup_shading_follows_each_player_in_both_directions() -> void:
    var path: String = "res://__art_shading_progress__.tscn"
    BatchLoader._cache[path] = _make_animated_scene("assemble", 2.0, StandardMaterial3D.new())
    var entry: AnimClipData = _make_clip(AnimClipData.Role.BUILDUP, path)
    entry.buildup_shading = BuildupShading.new()
    entry.speed_scale = 2.0
    var a: ArtComponent = _running_clip(entry)
    var b: ArtComponent = _running_clip(entry)
    var first: AnimationPlayer = a.get_node("ClipModel/AnimationPlayer")
    var second: AnimationPlayer = b.get_node("ClipModel/AnimationPlayer")
    var left: ShaderMaterial = (
        a.get_node("ClipModel/Surface").get_active_material(0) as ShaderMaterial
    )
    var right: ShaderMaterial = (
        b.get_node("ClipModel/Surface").get_active_material(0) as ShaderMaterial
    )
    TestHelper.assert_true(left != null and right != null, "both buildings use buildup shading")
    if left and right:
        first.seek(0.5, true)
        second.seek(1.5, true)
        TestHelper.assert_eq(left.get_shader_parameter("buildup_progress"), 0.25)
        TestHelper.assert_eq(right.get_shader_parameter("buildup_progress"), 0.75)
        first.advance(0.25)
        TestHelper.assert_eq(left.get_shader_parameter("buildup_progress"), 0.5)
        first.play_backwards("assemble")
        first.seek(2.0, true)
        TestHelper.assert_eq(left.get_shader_parameter("buildup_progress"), 1.0)
        first.advance(0.125)
        TestHelper.assert_eq(left.get_shader_parameter("buildup_progress"), 0.875)
        first.seek(0.0, true)
        TestHelper.assert_eq(left.get_shader_parameter("buildup_progress"), 0.0)
        TestHelper.assert_eq(right.get_shader_parameter("buildup_progress"), 0.75)
    a.get_parent().free()
    b.get_parent().free()
    BatchLoader._cache.erase(path)


## Art files store the number of a role, so a known one must never get another.
func test_role_numbers_in_art_files_keep_their_meaning() -> void:
    var numbers := {"ACTIVE": 0, "PRODUCTION": 3, "BUILDUP": 5, "GATE": 10, "FILL": 15, "SELL": 16}
    for role: String in numbers:
        TestHelper.assert_eq(AnimClipData.Role.get(role), numbers[role], role)


## A SELL clip takes the structure apart, so it starts with the full colours.
func test_buildup_shading_runs_backward_on_a_sell_clip() -> void:
    var path: String = "res://__art_shading_sell__.tscn"
    BatchLoader._cache[path] = _make_animated_scene("demolish", 2.0, StandardMaterial3D.new())
    var entry: AnimClipData = _make_clip(AnimClipData.Role.SELL, path)
    entry.buildup_shading = BuildupShading.new()
    var comp: ArtComponent = _running_clip(entry)
    var player: AnimationPlayer = comp.get_node("ClipModel/AnimationPlayer")
    var surface: MeshInstance3D = comp.get_node("ClipModel/Surface")
    var material: ShaderMaterial = surface.get_active_material(0) as ShaderMaterial
    TestHelper.assert_true(material != null, "an opted-in SELL clip renders with the shader")
    if material:
        player.play("demolish")
        for pose: Array in [[0.0, 1.0], [0.5, 0.75], [1.5, 0.25], [2.0, 0.0]]:
            player.seek(pose[0], true)
            TestHelper.assert_eq(
                material.get_shader_parameter("buildup_progress"), pose[1], "at %s s" % pose[0]
            )
    comp.get_parent().free()
    BatchLoader._cache.erase(path)


# --- Review-fix regressions --------------------------------------------------


func test_spawn_damaged_applies_on_cache_hit():
    var base := "res://__art_base_spawndmg__.tscn"
    var normal_path := "res://__art_clip_spawnnormal__.tscn"
    var damaged_path := "res://__art_clip_spawndamaged__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[normal_path] = _make_animated_scene("idle")
    BatchLoader._cache[damaged_path] = _make_animated_scene("idle_damaged")

    var entity := Node3D.new()
    var health := HealthComponent.new()
    health.name = "HealthComponent"
    health.max_health = 100
    health.current_health = 30
    entity.add_child(health)
    var comp := _make_component(entity)

    var data := _make_data(base)
    var entry := _make_clip(AnimClipData.Role.ACTIVE, normal_path, "idle")
    entry.damaged_model_path = damaged_path
    data.art_data.animations.append(entry)
    comp.configure(data)

    var normal: Node3D = comp._clips[0]["node"]
    var damaged: Node3D = comp._clips[0]["damaged_node"]
    TestHelper.assert_true(
        not normal.visible, "spawn-damaged entity hides the normal clip on the cache-hit path"
    )
    TestHelper.assert_true(
        damaged.visible, "spawn-damaged entity shows the damaged clip immediately"
    )

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(normal_path)
    BatchLoader._cache.erase(damaged_path)
    entity.free()


func test_power_gate_pauses_one_shot_clip():
    var base := "res://__art_base_powone__.tscn"
    var door_path := "res://__art_clip_powone__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[door_path] = _make_animated_scene("open")

    var entry := _make_clip(AnimClipData.Role.DOOR, door_path, "open")
    entry.requires_power = true
    var ctx := _configured_art(base, [entry], false, true)
    var comp: ArtComponent = ctx[1]
    var power: PowerComponent = ctx[2]
    var player: AnimationPlayer = comp._clips[0]["player"]

    comp._on_exit_in_progress()
    TestHelper.assert_true(player.is_playing(), "one-shot clip plays while online")

    power.set_online(false)
    TestHelper.assert_true(
        not player.is_playing(), "blackout pauses a power-required one-shot clip"
    )

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(door_path)
    ctx[0].free()


func test_shared_clip_loops_are_isolated_per_instance():
    var base := "res://__art_base_isolate__.tscn"
    var clip_path := "res://__art_clip_isolate__.tscn"
    BatchLoader._cache[base] = _make_scene()
    BatchLoader._cache[clip_path] = _make_animated_scene("anim")

    var active_entry := _make_clip(AnimClipData.Role.ACTIVE, clip_path, "anim")
    active_entry.loop = true
    var ctx_a := _configured_art(base, [active_entry])
    var a_player: AnimationPlayer = (ctx_a[1] as ArtComponent)._clips[0]["player"]

    var door_entry := _make_clip(AnimClipData.Role.DOOR, clip_path, "anim")
    var ctx_b := _configured_art(base, [door_entry])
    var b_player: AnimationPlayer = (ctx_b[1] as ArtComponent)._clips[0]["player"]

    TestHelper.assert_eq(
        a_player.get_animation("anim").loop_mode,
        Animation.LOOP_LINEAR,
        "ACTIVE instance keeps looping after another instance uses the same cached clip"
    )
    TestHelper.assert_eq(
        b_player.get_animation("anim").loop_mode,
        Animation.LOOP_NONE,
        "DOOR instance is non-looping without mutating the ACTIVE instance's animation"
    )

    BatchLoader._cache.erase(base)
    BatchLoader._cache.erase(clip_path)
    ctx_a[0].free()
    ctx_b[0].free()
