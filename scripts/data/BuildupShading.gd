class_name BuildupShading extends Resource

## Optional surface treatment for one BUILDUP or SELL clip. The same settings can be
## shared by many clips. Each player drives only its own materials.

## Strength of the grey grain. Zero gives a smooth surface.
@export_range(0.0, 1.0) var noise_strength: float = 0.28
## Grain width in texture space. Doubling this doubles the width of each fleck.
@export_range(0.1, 16.0, 0.1) var grain_size: float = 2.0
## Fraction of the clip where colour starts to appear. A SELL clip runs the effect
## backward, so there both fractions count from its end.
@export_range(0.0, 1.0) var color_start: float = 0.5
## Fraction where the original material is fully visible.
@export_range(0.0, 1.0) var color_end: float = 0.9


## Update only when the mixer applies a pose, including a seek after a late load.
## With `reversed` the clip starts in full colour and ends grey.
func apply(root: Node3D, player: AnimationPlayer, reversed: bool = false) -> void:
    var materials: Dictionary[Material, ShaderMaterial] = {}
    _apply_to_tree(root, materials)
    if not materials.is_empty():
        player.mixer_applied.connect(_sync_progress.bind(player, materials.values(), reversed))


func _apply_to_tree(root: Node, materials: Dictionary[Material, ShaderMaterial]) -> void:
    if root is MeshInstance3D and root.mesh != null and root.material_override == null:
        for surface: int in root.mesh.get_surface_count():
            var source: Material = root.get_active_material(surface)
            if not materials.has(source):
                var shaded: ShaderMaterial = TeamColor.buildup_material(source)
                if shaded == null:
                    continue
                shaded.set_shader_parameter("noise_strength", clampf(noise_strength, 0.0, 1.0))
                shaded.set_shader_parameter("grain_size", maxf(grain_size, 0.1))
                shaded.set_shader_parameter("color_start", clampf(color_start, 0.0, 1.0))
                shaded.set_shader_parameter("color_end", clampf(color_end, 0.0, 1.0))
                materials[source] = shaded
            root.set_surface_override_material(surface, materials[source])
    for child: Node in root.get_children():
        _apply_to_tree(child, materials)


func _sync_progress(
    player: AnimationPlayer, materials: Array[ShaderMaterial], reversed: bool
) -> void:
    if player.assigned_animation.is_empty() or player.current_animation_length <= 0.0:
        return
    var progress: float = player.current_animation_position / player.current_animation_length
    if reversed:
        progress = 1.0 - progress
    for material: ShaderMaterial in materials:
        material.set_shader_parameter("buildup_progress", clampf(progress, 0.0, 1.0))
