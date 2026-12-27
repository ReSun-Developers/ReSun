extends Node3D
class_name LightingControls

## The look itself is authored in the environment and sun scenes: every value below is
## read from them at start, and a change is written back to the live nodes.

## Sun settings — controls LightPivot rotation and DirectionalLight3D properties.
@export_group("Sun")
@export_range(0, 90) var sun_elevation: float = 36.0:
    set(value):
        sun_elevation = value
        _apply_sun()
@export_range(0, 360) var sun_rotation: float = 0.0:
    set(value):
        sun_rotation = value
        _apply_sun()
@export_range(0, 5) var sun_intensity: float = 1.0:
    set(value):
        sun_intensity = value
        _apply_sun()
@export var sun_color: Color = Color.WHITE:
    set(value):
        sun_color = value
        _apply_sun()
@export_range(0, 1) var shadow_strength: float = 0.9:
    set(value):
        shadow_strength = value
        _apply_shadow()

## Environment settings — controls WorldEnvironment properties.
@export_group("Environment")
@export_range(0, 2) var ambient_light: float = 1.0:
    set(value):
        ambient_light = value
        _apply_environment()
@export_range(0, 0.01) var fog_density: float = 0.001:
    set(value):
        fog_density = value
        _apply_environment()
@export_range(-1, 1) var sky_rotation: float = -0.18:
    set(value):
        sky_rotation = value
        _apply_environment()
@export_range(0, 2) var glow_intensity: float = 0.1:
    set(value):
        glow_intensity = value
        _apply_environment()

var _light_pivot: Node3D
var _directional_light: DirectionalLight3D
var _world_environment: WorldEnvironment
var _scene_defaults: Dictionary = {}


func _ready() -> void:
    var light_pivot := _find_node("LightPivot") as Node3D
    if light_pivot:
        sun_elevation = light_pivot.rotation_degrees.x
        sun_rotation = fposmod(light_pivot.rotation_degrees.y, 360.0)
        _light_pivot = light_pivot
        _read_light(light_pivot.get_node_or_null("DirectionalLight3D") as DirectionalLight3D)
    var env_node := _find_node("WorldEnvironment")
    if env_node:
        _read_environment(env_node as WorldEnvironment)
    add_to_group("lighting_controls")
    _capture_scene_defaults()


func _find_node(node_name: String) -> Node:
    # Look in parent (MapBase01) for sibling nodes
    if get_parent():
        var node := get_parent().get_node_or_null(node_name)
        if node:
            return node
    # Fallback: search the scene tree
    return get_tree().get_first_node_in_group(node_name)


## The node is stored last: each setter writes all values of its group back.
func _read_light(light: DirectionalLight3D) -> void:
    if not light:
        return
    sun_intensity = light.light_energy
    sun_color = light.light_color
    shadow_strength = light.shadow_opacity
    _directional_light = light


func _read_environment(world_environment: WorldEnvironment) -> void:
    if not world_environment or not world_environment.environment:
        return
    var env := world_environment.environment
    var sky := _sky_material(env)
    if sky:
        ambient_light = sky.energy_multiplier
    fog_density = env.fog_density
    sky_rotation = env.sky_rotation.y
    glow_intensity = env.glow_intensity
    _world_environment = world_environment


func _apply_sun() -> void:
    if not _light_pivot:
        return
    var elev_rad := deg_to_rad(sun_elevation)
    var rot_rad := deg_to_rad(sun_rotation)
    var z_rot := _light_pivot.rotation.z
    _light_pivot.rotation = Vector3(elev_rad, rot_rad, z_rot)
    if _directional_light:
        _directional_light.light_energy = sun_intensity
        _directional_light.light_color = sun_color


func _apply_shadow() -> void:
    if not _directional_light:
        return
    _directional_light.shadow_opacity = shadow_strength


func _apply_environment() -> void:
    if not _world_environment or not _world_environment.environment:
        return
    var env := _world_environment.environment
    var sky := _sky_material(env)
    if sky:
        sky.energy_multiplier = ambient_light
    env.fog_density = fog_density
    env.sky_rotation = Vector3(0.0, sky_rotation, 0.0)
    env.glow_intensity = glow_intensity


## The ambient light comes from the sky, so `ambient_light_energy` has no effect. The engine
## applies `background_energy_multiplier` when it renders the sky and again in the scene, but
## does not render the sky again when it changes: a value would light differently once a map
## starts with it.
func _sky_material(env: Environment) -> PanoramaSkyMaterial:
    return env.sky.sky_material as PanoramaSkyMaterial if env.sky else null


func _capture_scene_defaults() -> void:
    _scene_defaults = {
        "sun_elevation": sun_elevation,
        "sun_rotation": sun_rotation,
        "sun_intensity": sun_intensity,
        "sun_color": sun_color,
        "shadow_strength": shadow_strength,
        "ambient_light": ambient_light,
        "fog_density": fog_density,
        "sky_rotation": sky_rotation,
        "glow_intensity": glow_intensity,
    }


func get_defaults() -> Dictionary:
    return _scene_defaults.duplicate()
