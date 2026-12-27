extends Node

# Lighting controls wiring tests (#298): within a real MapBase01 scene, the
# Debug panel must lazily resolve the LightingControls node (which readies
# after the panel) and wire its sliders so a UI slider change propagates to
# the live scene light / world environment nodes.

const MAP_BASE_SCENE: PackedScene = preload("res://scenes/maps/MapBase01.tscn")
const HUD_SURFACE_SCENE: PackedScene = preload("res://scenes/ui/HudSurface.tscn")


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


func _make_map() -> Node:
    var map := MAP_BASE_SCENE.instantiate()
    _tree().root.add_child(map)
    return map


## The in-game HUD is a separate surface (a peer of the World root), not part of
## the map scene, so the Debug panel is instantiated from the HUD surface.
func _make_hud() -> Node:
    var hud := HUD_SURFACE_SCENE.instantiate()
    _tree().root.add_child(hud)
    return hud


func _cleanup(map: Node, hud: Node = null) -> void:
    # Detached nodes are freed immediately (not queue_free): a deferred DebugMenu
    # would keep its `node_added` connection and mutate global state in later
    # suites, and a deferred map would keep a Camera in the root viewport.
    if is_instance_valid(hud):
        _tree().root.remove_child(hud)
        hud.free()
    if is_instance_valid(map):
        var lc := map.get_node_or_null("LightingControls") as Node
        if lc:
            lc.remove_from_group("lighting_controls")
        _tree().root.remove_child(map)
        map.free()


func _open_lighting(dbg: Node) -> Control:
    # Clicking the Lighting header toggles the section and wires the sliders.
    var lighting_content := dbg.get("lighting_content") as Control
    dbg.call("_toggle_section", lighting_content)
    return lighting_content


func test_group_registered_after_full_ready() -> void:
    var map := _make_map()
    var lc := map.get_node_or_null("LightingControls") as Node
    TestHelper.assert_true(is_instance_valid(lc), "MapBase01 contains LightingControls")
    var grouped := _tree().get_first_node_in_group("lighting_controls")
    TestHelper.assert_true(grouped != null, "LightingControls registers in its group after _ready")
    TestHelper.assert_true(grouped == lc, "group holds the scene's LightingControls")
    var dir_light := map.get_node_or_null("LightPivot/DirectionalLight3D")
    (
        TestHelper
        . assert_true(
            is_instance_valid(dir_light),
            "LightingControls resolved its DirectionalLight3D",
        )
    )
    (
        TestHelper
        . assert_true(
            is_instance_valid(map.get_node_or_null("WorldEnvironment")),
            "LightingControls resolved its WorldEnvironment",
        )
    )
    _cleanup(map)


func test_sun_intensity_slider_drives_scene_light() -> void:
    var map := _make_map()
    var hud := _make_hud()
    var dbg := hud.get_node_or_null("DebugMenu") as Node
    if not is_instance_valid(dbg):
        TestHelper.fail("the match HUD surface contains DebugMenu")
        _cleanup(map, hud)
        return
    var lighting_content := _open_lighting(dbg)
    var slider := lighting_content.get_node_or_null("SunIntensitySlider") as Slider
    if slider == null:
        TestHelper.fail("sun-intensity slider present")
        _cleanup(map, hud)
        return
    slider.emit_signal("value_changed", 2.5)
    var dir_light := map.get_node_or_null("LightPivot/DirectionalLight3D") as DirectionalLight3D
    (
        TestHelper
        . assert_true(
            is_instance_valid(dir_light) and absf(dir_light.light_energy - 2.5) < 0.001,
            "Dragging sun-intensity reaches DirectionalLight3D.light_energy",
        )
    )
    _cleanup(map, hud)


func test_fog_density_slider_drives_environment() -> void:
    var map := _make_map()
    var hud := _make_hud()
    var dbg := hud.get_node_or_null("DebugMenu") as Node
    if not is_instance_valid(dbg):
        TestHelper.fail("the match HUD surface contains DebugMenu")
        _cleanup(map, hud)
        return
    var world_env := map.get_node_or_null("WorldEnvironment") as WorldEnvironment
    if not is_instance_valid(world_env):
        TestHelper.fail("MapBase01 has a WorldEnvironment")
        _cleanup(map, hud)
        return
    world_env.environment.fog_density = 0.0
    var lighting_content := _open_lighting(dbg)
    var slider := lighting_content.get_node_or_null("FogDensitySlider") as Slider
    if slider == null:
        TestHelper.fail("fog-density slider present")
        _cleanup(map, hud)
        return
    slider.emit_signal("value_changed", 0.005)
    (
        TestHelper
        . assert_true(
            absf(world_env.environment.fog_density - 0.005) < 0.0000001,
            "Dragging fog-density moves WorldEnvironment fog density",
        )
    )
    _cleanup(map, hud)


func _slider(hud: Node, slider_name: String) -> Slider:
    var dbg := hud.get_node_or_null("DebugMenu") as Node
    if not is_instance_valid(dbg):
        return null
    return (dbg.get("lighting_content") as Control).get_node_or_null(slider_name) as Slider


## The energy of the light that the sky gives. The engine applies the background energy to it
## when it renders the sky and again in the scene, so a value there would light differently
## as a slider and stored in a scene. It has to stay neutral.
func _sky_energy(map: Node) -> float:
    var env := (map.get_node("WorldEnvironment") as WorldEnvironment).environment
    TestHelper.assert_eq(env.background_energy_multiplier, 1.0, "the background energy is neutral")
    return (env.sky.sky_material as PanoramaSkyMaterial).energy_multiplier


func test_sliders_start_from_the_look_of_the_scene() -> void:
    var map := _make_map()
    var hud := _make_hud()
    var light := map.get_node("LightPivot/DirectionalLight3D") as DirectionalLight3D
    var pivot := map.get_node("LightPivot") as Node3D
    var direction := light.global_basis.z
    _open_lighting(hud.get_node("DebugMenu"))
    # Values of #663. The sun stands 36.5 degrees tilted and 4 degrees left of the axis.
    var expected := {
        "SunElevationSlider": 36.5,
        "SunRotationSlider": 356.0,
        "SunIntensitySlider": 0.95,
        "ShadowStrengthSlider": 0.78,
        "AmbientLightSlider": 0.92,
    }
    for slider_name: String in expected:
        var slider := _slider(hud, slider_name)
        TestHelper.assert_true(
            slider != null and is_equal_approx(slider.value, expected[slider_name]),
            "%s starts at %s" % [slider_name, expected[slider_name]]
        )
    TestHelper.assert_true(is_equal_approx(light.light_energy, 0.95), "the sun keeps its energy")
    TestHelper.assert_true(is_equal_approx(light.shadow_opacity, 0.78), "and its shadow strength")
    TestHelper.assert_true(is_equal_approx(light.shadow_blur, 0.9), "and its shadow blur")
    TestHelper.assert_true(is_equal_approx(_sky_energy(map), 0.92), "the sky keeps its energy")
    TestHelper.assert_true(light.global_basis.z.is_equal_approx(direction), "and its direction")
    # Moved away and back to the value it showed, a slider gives the same sun again.
    var rotation_slider := _slider(hud, "SunRotationSlider")
    var shown := rotation_slider.value
    rotation_slider.value = 90.0
    TestHelper.assert_true(is_equal_approx(pivot.rotation.y, PI / 2.0), "the sun turns")
    rotation_slider.value = shown
    TestHelper.assert_true(light.global_basis.z.is_equal_approx(direction), "and turns back")
    _cleanup(map, hud)


func test_ambient_slider_drives_the_sky_until_the_next_map() -> void:
    var map := _make_map()
    var hud := _make_hud()
    _open_lighting(hud.get_node("DebugMenu"))
    _slider(hud, "AmbientLightSlider").value = 0.5
    TestHelper.assert_true(is_equal_approx(_sky_energy(map), 0.5), "the slider sets the sky")
    # The next map is loaded before the previous one is gone.
    var next_map := _make_map()
    TestHelper.assert_true(is_equal_approx(_sky_energy(next_map), 0.92), "a new map is default")
    TestHelper.assert_true(is_equal_approx(_sky_energy(map), 0.5), "without changing the other")
    _cleanup(map, hud)
    _cleanup(next_map)


func test_shadow_slider_changes_only_the_strength() -> void:
    var map := _make_map()
    var hud := _make_hud()
    var light := map.get_node("LightPivot/DirectionalLight3D") as DirectionalLight3D
    _open_lighting(hud.get_node("DebugMenu"))
    light.shadow_enabled = false
    _slider(hud, "ShadowStrengthSlider").value = 0.4
    TestHelper.assert_true(is_equal_approx(light.shadow_opacity, 0.4), "the strength follows")
    TestHelper.assert_true(is_equal_approx(light.shadow_blur, 0.9), "the blur does not")
    TestHelper.assert_true(not light.shadow_enabled, "shadows that a preset turned off stay off")
    _cleanup(map, hud)
