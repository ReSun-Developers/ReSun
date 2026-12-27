extends Node

# GraphicsSettings unit tests — schema/presets, persistence, AA/shadow/env apply.

const SCRATCH_CONFIG: String = "user://test_graphics_settings_scratch.cfg"
const ENV_SCENE: PackedScene = preload("res://scenes/environment/DefaultWorldEnvironment01.tscn")
const SUN_SCENE: PackedScene = preload("res://scenes/environment/DefaultSunLight01.tscn")


func _get_gs() -> Node:
    var tree := Engine.get_main_loop() as SceneTree
    if not tree:
        return null
    return tree.root.get_node_or_null("GraphicsSettings")


func _remove_scratch() -> void:
    if FileAccess.file_exists(SCRATCH_CONFIG):
        DirAccess.remove_absolute(ProjectSettings.globalize_path(SCRATCH_CONFIG))


func _redirect(gs: Node) -> String:
    _remove_scratch()
    var saved: String = gs._config_path
    gs._config_path = SCRATCH_CONFIG
    return saved


func _restore(gs: Node, saved: String) -> void:
    gs._config_path = saved
    _remove_scratch()
    gs._load()


func test_schema_fields_present_in_every_preset():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    for preset: String in gs.PRESETS:
        for field: String in gs.schema():
            TestHelper.assert_true(
                gs.PRESETS[preset].has(field), "%s preset defines %s" % [preset, field]
            )


func test_display_fields_are_separate_from_presets():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    TestHelper.assert_true(gs.display_schema().has("window_mode"), "display has window mode")
    TestHelper.assert_true(gs.display_schema().has("resolution"), "display has resolution")
    for field: String in gs.schema():
        TestHelper.assert_true(
            not gs.display_schema().has(field), "%s is not a display field" % field
        )
    for preset: String in gs.PRESETS:
        TestHelper.assert_true(
            not gs.PRESETS[preset].has("resolution"), "presets never set resolution"
        )


func test_low_preset_excludes_expensive_features():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var low: Dictionary = gs.PRESETS["low"]
    TestHelper.assert_eq(low["gi"], "off", "Low GI off")
    TestHelper.assert_eq(low["aa"], "off", "Low AA off")
    TestHelper.assert_eq(low["shadow_quality"], "off", "Low shadow quality off")
    TestHelper.assert_eq(low["cloud_shadows"], false, "Low cloud shadows off")


func test_fresh_install_defaults_to_low():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    gs._load()
    TestHelper.assert_eq(gs.current_preset(), "low", "fresh install preset is low")
    TestHelper.assert_eq(gs.get_value("gi"), "off", "fresh install GI off")
    TestHelper.assert_eq(gs.get_value("shadow_quality"), "off", "fresh install shadow off")
    _restore(gs, saved)


func test_field_round_trip_through_config():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    gs._load()
    gs.set_value("aa", "smaa")
    gs.set_value("exposure", 1.5)
    gs.set_value("window_mode", "borderless")
    gs._load()
    TestHelper.assert_eq(gs.get_value("aa"), "smaa", "aa persisted")
    TestHelper.assert_eq(gs.get_value("exposure"), 1.5, "exposure persisted")
    TestHelper.assert_eq(gs.get_value("window_mode"), "borderless", "window mode persisted")
    _restore(gs, saved)


func test_matching_preset_reports_custom_after_edit():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    gs.apply_preset("high")
    TestHelper.assert_eq(gs.matching_preset(), "high", "matching preset identified")
    gs.set_value("aa", "off")
    TestHelper.assert_eq(gs.matching_preset(), "custom", "divergent values report custom")
    _restore(gs, saved)


func test_invalid_values_are_rejected_or_clamped():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    gs._load()
    gs.set_value("aa", "not_a_mode")
    TestHelper.assert_eq(gs.get_value("aa"), "off", "invalid enum ignored")
    gs.set_value("exposure", 99.0)
    TestHelper.assert_eq(gs.get_value("exposure"), 4.0, "exposure clamped to max")
    gs.set_value("window_mode", "nonsense")
    TestHelper.assert_eq(gs.get_value("window_mode"), "windowed", "invalid window mode ignored")
    gs.set_value("resolution", "not-a-size")
    TestHelper.assert_eq(gs.get_value("resolution"), "1920x1080", "invalid resolution ignored")
    _restore(gs, saved)


func test_resolution_options_include_current_value():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    gs._load()
    var current := String(gs.get_value("resolution"))
    TestHelper.assert_true(gs.resolution_options().has(current), "current resolution is selectable")
    _restore(gs, saved)


func test_boot_application_notifies_once():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var count := [0]
    var cb := func(_changed: PackedStringArray) -> void: count[0] += 1
    gs.settings_changed.connect(cb)
    gs._boot_applied = false
    gs._reapply_now()
    gs.settings_changed.disconnect(cb)
    TestHelper.assert_eq(count[0], 1, "boot application fires one notification")
    _restore(gs, saved)


func test_preset_survives_reload():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    gs.apply_preset("ultra")
    gs._load()
    TestHelper.assert_eq(gs.current_preset(), "ultra", "preset name persisted")
    TestHelper.assert_eq(gs.get_value("shadow_quality"), "high", "ultra shadows persisted")
    TestHelper.assert_eq(gs.get_value("aa"), "smaa_msaa", "ultra AA persisted")
    _restore(gs, saved)


func test_preset_notifies_once():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var count := [0]
    var cb := func(_changed: PackedStringArray) -> void: count[0] += 1
    gs.settings_changed.connect(cb)
    gs.apply_preset("high")
    gs.settings_changed.disconnect(cb)
    TestHelper.assert_eq(count[0], 1, "preset application fires one notification")
    TestHelper.assert_eq(gs.get_value("aa"), "smaa", "high preset antialiasing smaa")
    TestHelper.assert_eq(gs.get_value("cloud_shadows"), true, "high preset cloud shadows on")
    _restore(gs, saved)


func test_antialiasing_maps_to_viewport():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var vp := gs.get_viewport()
    gs.set_value("aa", "msaa4x")
    TestHelper.assert_eq(vp.msaa_3d, Viewport.MSAA_4X, "MSAA 4x sets msaa_3d")
    TestHelper.assert_eq(
        vp.screen_space_aa, Viewport.SCREEN_SPACE_AA_DISABLED, "MSAA 4x disables SMAA"
    )
    gs.set_value("aa", "smaa")
    TestHelper.assert_eq(
        vp.screen_space_aa, Viewport.SCREEN_SPACE_AA_SMAA, "SMAA sets screen-space AA"
    )
    gs.set_value("aa", "off")
    TestHelper.assert_eq(vp.msaa_3d, Viewport.MSAA_DISABLED, "Off disables msaa_3d")
    TestHelper.assert_eq(
        vp.screen_space_aa, Viewport.SCREEN_SPACE_AA_DISABLED, "Off disables screen-space AA"
    )
    _restore(gs, saved)


func test_restart_only_classification():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    TestHelper.assert_true(gs.is_restart_only("texture_quality"), "texture quality is restart-only")
    TestHelper.assert_true(not gs.is_restart_only("shadow_quality"), "shadow quality is live")
    TestHelper.assert_true(not gs.is_restart_only("aa"), "aa is live")


func test_shadow_quality_applies_live():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var tree := Engine.get_main_loop() as SceneTree
    var light := DirectionalLight3D.new()
    tree.root.add_child(light)
    gs.set_value("shadow_quality", "high")
    TestHelper.assert_true(light.shadow_enabled, "high enables shadows")
    TestHelper.assert_eq(light.directional_shadow_mode, 0, "high uses orthogonal mode")
    gs.set_value("shadow_quality", "off")
    TestHelper.assert_true(not light.shadow_enabled, "off disables shadows")
    tree.root.remove_child(light)
    light.free()
    _restore(gs, saved)


# The game camera is orthographic and 300 units away. Shadow splits only divide the
# map then, and what a coarse map loses are the shadows of units (#580).
func test_presets_keep_shadows_visible_for_the_game_camera():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var tree := Engine.get_main_loop() as SceneTree
    var light := DirectionalLight3D.new()
    tree.root.add_child(light)
    gs.apply_preset("high")
    # How far the lookup is pushed off a surface: the bias counts in map texels.
    var high_size: int = gs.SHADOW_ATLAS[gs.get_value("shadow_quality")]
    var high_offset := light.shadow_normal_bias / high_size
    TestHelper.assert_eq(high_size, 4096, "High uses the full shadow map")
    TestHelper.assert_eq(light.shadow_normal_bias, 2.0, "High keeps the light's own bias")
    gs.apply_preset("medium")
    var medium_size: int = gs.SHADOW_ATLAS[gs.get_value("shadow_quality")]
    TestHelper.assert_true(light.shadow_enabled, "Medium has shadows")
    TestHelper.assert_eq(
        light.directional_shadow_mode, DirectionalLight3D.SHADOW_ORTHOGONAL, "Medium has no splits"
    )
    TestHelper.assert_true(medium_size >= 2048, "Medium's map is fine enough for units")
    TestHelper.assert_true(
        light.shadow_normal_bias / medium_size <= high_offset + 0.000001,
        "Medium does not push shadows further away than High"
    )
    gs.apply_preset("low")
    TestHelper.assert_true(not light.shadow_enabled, "Low stays without shadows")
    gs.apply_preset("high")
    TestHelper.assert_eq(light.shadow_normal_bias, 2.0, "going back to High restores its bias")
    tree.root.remove_child(light)
    light.free()
    _restore(gs, saved)


func test_every_shadow_quality_is_unsplit_and_finer_than_the_one_below():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var tree := Engine.get_main_loop() as SceneTree
    var light := DirectionalLight3D.new()
    tree.root.add_child(light)
    var below := 0
    for quality: String in ["low", "medium", "high"]:
        gs.set_value("shadow_quality", quality)
        TestHelper.assert_eq(
            light.directional_shadow_mode,
            DirectionalLight3D.SHADOW_ORTHOGONAL,
            "%s has no splits" % quality
        )
        TestHelper.assert_true(
            gs.SHADOW_ATLAS[quality] > below, "%s has a finer map than the one below" % quality
        )
        below = gs.SHADOW_ATLAS[quality]
    tree.root.remove_child(light)
    light.free()
    _restore(gs, saved)


# The settings file as the game wrote it when Medium still had the shadow quality low.
func _write_old_medium(overrides := {}) -> void:
    var cfg := ConfigFile.new()
    var stored := {
        "preset": "medium",
        "aa": "msaa2x",
        "shadow_quality": "low",
        "cloud_shadows": true,
        "gi": "off",
        "tonemap": "filmic",
        "exposure": 1.0,
        "texture_quality": "medium",
    }
    stored.merge(overrides, true)
    for key: String in stored:
        cfg.set_value("graphics", key, stored[key])
    cfg.set_value("audio", "master", 0.3)
    cfg.save(SCRATCH_CONFIG)


func test_stored_medium_gets_the_new_shadows_once():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    _write_old_medium()
    gs._load()
    TestHelper.assert_eq(gs.get_value("shadow_quality"), "medium", "an old Medium is carried over")
    TestHelper.assert_eq(gs.matching_preset(), "medium", "and is still shown as Medium")
    gs._load()
    TestHelper.assert_eq(gs.get_value("shadow_quality"), "medium", "it is stored")
    var cfg := ConfigFile.new()
    cfg.load(SCRATCH_CONFIG)
    TestHelper.assert_eq(cfg.get_value("audio", "master"), 0.3, "other settings are kept")
    gs.set_value("shadow_quality", "low")
    gs._load()
    TestHelper.assert_eq(gs.get_value("shadow_quality"), "low", "Low chosen later is kept")
    _restore(gs, saved)


func test_own_choices_are_not_carried_over():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    _write_old_medium({"aa": "off"})
    gs._load()
    TestHelper.assert_eq(gs.get_value("shadow_quality"), "low", "a changed Medium stays as it is")
    gs.set_value("aa", "msaa2x")
    gs._load()
    TestHelper.assert_eq(gs.get_value("shadow_quality"), "low", "also when it matches later")
    _write_old_medium({"preset": "high"})
    gs._load()
    TestHelper.assert_eq(gs.get_value("shadow_quality"), "low", "values set by hand stay")
    # A new choice of Medium with Low shadows on top of it is a choice too.
    _remove_scratch()
    gs._load()
    TestHelper.assert_true(
        not FileAccess.file_exists(SCRATCH_CONFIG), "a first start writes nothing"
    )
    gs.apply_preset("medium")
    gs.set_value("shadow_quality", "low")
    gs._load()
    TestHelper.assert_eq(
        gs.get_value("shadow_quality"), "low", "Low on top of the new Medium stays"
    )
    _restore(gs, saved)


# The settings file as the game wrote it before #663: every field, for each preset.
func _write_old_preset(preset: String, overrides := {}) -> void:
    var fields: Array = {
        "low": ["off", "off", false, "off", "low"],
        "medium": ["msaa2x", "medium", true, "off", "medium"],
        "high": ["smaa", "high", true, "sdfgi", "high"],
        "ultra": ["smaa_msaa", "high", true, "high", "high"],
    }[preset]
    var stored := {
        "preset": preset,
        "aa": fields[0],
        "shadow_quality": fields[1],
        "cloud_shadows": fields[2],
        "gi": fields[3],
        "tonemap": "filmic",
        "exposure": 1.0,
        "texture_quality": fields[4],
        "medium_shadows_carried_over": true,
    }
    stored.merge(overrides, true)
    var cfg := ConfigFile.new()
    for key: String in stored:
        cfg.set_value("graphics", key, stored[key])
    cfg.save(SCRATCH_CONFIG)


func test_stored_presets_get_the_new_look():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    for preset: String in ["low", "medium", "high", "ultra"]:
        _write_old_preset(preset)
        # The second load reads what the first one stored.
        for start in 2:
            gs._load()
            var at := "%s, start %d: " % [preset, start + 1]
            TestHelper.assert_eq(gs.get_value("tonemap"), "reinhard", at + "new tone curve")
            TestHelper.assert_eq(gs.get_value("gi"), "off", at + "no GI")
            TestHelper.assert_eq(gs.get_value("exposure"), 1.0, at + "neutral exposure")
            TestHelper.assert_eq(gs.matching_preset(), preset, at + "still shown as the preset")
    _restore(gs, saved)


func test_own_look_choices_are_kept():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    _write_old_preset("high", {"tonemap": "aces", "exposure": 1.4, "gi": "high"})
    gs._load()
    TestHelper.assert_eq(gs.get_value("tonemap"), "aces", "a chosen tone curve stays")
    TestHelper.assert_eq(gs.get_value("exposure"), 1.4, "a chosen exposure stays")
    TestHelper.assert_eq(gs.get_value("gi"), "high", "GI other than the preset's stays")
    _write_old_preset("medium", {"gi": "sdfgi"})
    gs._load()
    TestHelper.assert_eq(gs.get_value("gi"), "sdfgi", "GI turned on over Medium stays")
    TestHelper.assert_eq(gs.get_value("tonemap"), "reinhard", "its old default does not")
    _write_old_preset("ultra", {"aa": "off"})
    gs._load()
    TestHelper.assert_eq(gs.get_value("aa"), "off", "a change elsewhere stays")
    TestHelper.assert_eq(gs.get_value("tonemap"), "reinhard", "and does not keep the old curve")
    TestHelper.assert_eq(gs.get_value("gi"), "off", "nor the old GI")
    # The old values chosen now are a choice, with and without a file from before.
    gs.set_value("tonemap", "filmic")
    gs._load()
    TestHelper.assert_eq(gs.get_value("tonemap"), "filmic", "Filmic chosen later is kept")
    _remove_scratch()
    gs._load()
    gs.set_value("tonemap", "filmic")
    gs._load()
    TestHelper.assert_eq(gs.get_value("tonemap"), "filmic", "also as the first setting ever")
    _restore(gs, saved)


# A typo further down in the file: what follows it cannot be read, so writing the file at the
# start would delete it. The keys of the player are there.
func test_unreadable_settings_file_is_not_rewritten_at_start():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    for mark: String in ["", "medium_shadows_carried_over=true\n"]:
        var good := '[graphics]\n\npreset="high"\ngi="sdfgi"\ntonemap="filmic"\n' + mark
        for tail: String in ['\n[input]\n\ncamera_up="W"\n', "\n[input]\n\ncamera_up=KEY W\n"]:
            var file := FileAccess.open(SCRATCH_CONFIG, FileAccess.WRITE)
            file.store_string(good + tail)
            file.close()
            gs._load()
            TestHelper.assert_eq(gs.get_value("tonemap"), "reinhard", "the new look is used")
            TestHelper.assert_eq(gs.get_value("gi"), "off", "also for GI")
            var stored := FileAccess.get_file_as_string(SCRATCH_CONFIG)
            TestHelper.assert_true(stored.contains("camera_up"), "the player's keys stay")
            TestHelper.assert_eq(
                stored.contains("look_carried_over"),
                not tail.contains("KEY W"),
                "only a readable file is written"
            )
    _restore(gs, saved)


# Values of #663. They must not depend on the preset, its order or the map.
func test_every_preset_gives_the_same_look():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var tree := Engine.get_main_loop() as SceneTree
    for map in 2:
        var world_environment := ENV_SCENE.instantiate() as WorldEnvironment
        var sun := SUN_SCENE.instantiate()
        tree.root.add_child(world_environment)
        tree.root.add_child(sun)
        var env := world_environment.environment
        var light := sun.get_node("DirectionalLight3D") as DirectionalLight3D
        for preset: String in ["low", "ultra", "medium", "high", "low"]:
            gs.apply_preset(preset)
            gs.apply_all()
            var at := "map %d, %s: " % [map + 1, preset]
            TestHelper.assert_eq(env.tonemap_mode, Environment.TONE_MAPPER_REINHARDT, at + "curve")
            TestHelper.assert_true(is_equal_approx(env.tonemap_exposure, 1.3), at + "exposure")
            TestHelper.assert_true(is_equal_approx(env.tonemap_white, 1.5), at + "white")
            TestHelper.assert_true(not env.sdfgi_enabled, at + "no SDFGI")
            TestHelper.assert_true(env.adjustment_enabled, at + "colour adjustment")
            TestHelper.assert_true(
                is_equal_approx(env.adjustment_saturation, 1.17), at + "saturation"
            )
            var sky := env.sky.sky_material as PanoramaSkyMaterial
            TestHelper.assert_true(is_equal_approx(sky.energy_multiplier, 0.92), at + "sky energy")
            TestHelper.assert_eq(env.background_energy_multiplier, 1.0, at + "no second factor")
            TestHelper.assert_true(is_equal_approx(light.light_energy, 0.95), at + "sun energy")
            TestHelper.assert_true(
                is_equal_approx(light.shadow_opacity, 0.78), at + "shadow strength"
            )
            TestHelper.assert_eq(light.shadow_enabled, preset != "low", at + "cast shadows")
        tree.root.remove_child(world_environment)
        world_environment.free()
        tree.root.remove_child(sun)
        sun.free()
    _restore(gs, saved)


func test_exposure_setting_multiplies_the_exposure_of_the_scene():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    gs._load()
    var tree := Engine.get_main_loop() as SceneTree
    var world_environment := ENV_SCENE.instantiate() as WorldEnvironment
    tree.root.add_child(world_environment)
    var env := world_environment.environment
    gs.set_value("exposure", 2.0)
    TestHelper.assert_true(is_equal_approx(env.tonemap_exposure, 2.6), "2.0 doubles the 1.3")
    gs.set_value("exposure", 0.5)
    TestHelper.assert_true(is_equal_approx(env.tonemap_exposure, 0.65), "0.5 halves it")
    gs.set_value("exposure", 1.0)
    TestHelper.assert_true(is_equal_approx(env.tonemap_exposure, 1.3), "1.0 is the look again")
    tree.root.remove_child(world_environment)
    world_environment.free()
    _restore(gs, saved)


func test_environment_applies_gi_and_tonemap():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var tree := Engine.get_main_loop() as SceneTree
    var we := WorldEnvironment.new()
    we.environment = Environment.new()
    tree.root.add_child(we)
    gs.set_value("gi", "high")
    gs.set_value("tonemap", "aces")
    TestHelper.assert_true(we.environment.sdfgi_enabled, "high GI enables SDFGI")
    TestHelper.assert_eq(
        we.environment.tonemap_mode, Environment.TONE_MAPPER_ACES, "ACES tonemap applied"
    )
    gs.set_value("gi", "off")
    TestHelper.assert_true(not we.environment.sdfgi_enabled, "off disables SDFGI")
    tree.root.remove_child(we)
    we.free()
    _restore(gs, saved)


func test_preset_reapplies_when_environment_scene_loads():
    var gs := _get_gs()
    if gs == null:
        TestHelper.fail("GraphicsSettings not injected")
        return
    var saved := _redirect(gs)
    var tree := Engine.get_main_loop() as SceneTree
    gs.apply_preset("low")
    gs.set_value("gi", "sdfgi")
    var env_node: Node = ENV_SCENE.instantiate()
    tree.root.add_child(env_node)
    var we := env_node as WorldEnvironment
    TestHelper.assert_true(
        we.environment.sdfgi_enabled, "GI turned on by hand overrides the scene default on load"
    )
    var light_node: Node = SUN_SCENE.instantiate()
    tree.root.add_child(light_node)
    var lights := light_node.find_children("*", "DirectionalLight3D", true, false)
    TestHelper.assert_true(not lights.is_empty(), "light scene has a DirectionalLight3D")
    if not lights.is_empty():
        (
            TestHelper
            . assert_true(
                not (lights[0] as DirectionalLight3D).shadow_enabled,
                "low preset disables the scene default shadow on load",
            )
        )
    tree.root.remove_child(env_node)
    env_node.free()
    tree.root.remove_child(light_node)
    light_node.free()
    _restore(gs, saved)
