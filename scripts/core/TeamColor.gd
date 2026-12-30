class_name TeamColor

## Owner colour on models: the per-instance encoding, the shared mask material,
## and the node-tree application. Units pass the encoded value through MultiMesh
## custom data, everything else through an instance shader uniform, so one
## material per model serves every owner. The mask format is documented in
## docs/model-authoring-contract.md, the encoding in TeamColor.gdshaderinc.

const SHADER: Shader = preload("res://shaders/entities/TeamColor.gdshader")
const ANIMATED_SHADER: Shader = preload("res://shaders/entities/AnimatedTeamColor.gdshader")
const MOVING_SHADER: Shader = preload("res://shaders/entities/MovingTeamColor.gdshader")
const BUILDUP_SHADER: Shader = preload("res://shaders/entities/Buildup.gdshader")

## Encoded value that leaves a model untinted.
const NONE: float = 0.0
## Shown on masked areas of entities nobody owns.
const UNOWNED := Color(0.4, 0.4, 0.4)

const _PARAMETER := &"team_color"
## Texture formats that can hold alpha. BC7 (BPTC) always does, even for a PNG
## without alpha, so the format alone does not prove that there is a mask.
const _ALPHA_FORMATS: Array[Image.Format] = [
    Image.FORMAT_RGBA8,
    Image.FORMAT_DXT5,
    Image.FORMAT_BPTC_RGBA,
    Image.FORMAT_ETC2_RGBA8,
    Image.FORMAT_ASTC_4x4,
]

## Imported material -> its shared team-colour material.
static var _shared: Dictionary[Material, ShaderMaterial] = {}
## Texture -> has a mask. The check copies the image back, so ask once.
static var _masked_textures: Dictionary[Texture2D, bool] = {}
static var _placeholder: ShaderMaterial = null


static func encode(color: Color) -> float:
    return float(1 + (color.to_rgba32() >> 8))


## Encoded colour of a player; -1 (unowned) gives the neutral grey.
static func for_player(player_id: int) -> float:
    if player_id < 0:
        return encode(UNOWNED)
    return encode(PlayerManager.get_player_data(player_id).color)


## The shared team-colour material for an opaque material whose base colour
## texture has a mask in its alpha. Any other material is returned as is.
static func shared_material(material: Material) -> Material:
    var source := material as BaseMaterial3D
    if source == null or source.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
        return material
    if not _shared.has(source):
        if not _has_mask(source.albedo_texture):
            return material
        _shared[source] = _convert(source)
    return _shared[source]


## A new material that looks like `material` and can also play body clips and move parts.
## Null when the material cannot be converted.
static func animated_material(material: Material) -> ShaderMaterial:
    return _instanced_material(material, ANIMATED_SHADER)


## The same for a model that has moving parts but no clips. A material that cannot be
## converted is returned as is.
static func moving_material(material: Material) -> Material:
    var moving := _instanced_material(material, MOVING_SHADER)
    if moving == null:
        push_warning("TeamColor: '%s' cannot move" % material.resource_name)
        return material
    return moving


## Unlike shared_material() this converts materials without a mask too, because only the
## shaders for instances read poses and moving parts.
static func _instanced_material(material: Material, shader: Shader) -> ShaderMaterial:
    var shared := shared_material(material) as ShaderMaterial
    var animated: ShaderMaterial = null
    if shared != null and shared.shader == SHADER:
        animated = shared.duplicate() as ShaderMaterial
    elif material == null or material is BaseMaterial3D:
        var source := material as BaseMaterial3D
        if source == null:
            source = StandardMaterial3D.new()
        elif source.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
            push_warning("TeamColor: '%s' renders opaque when animated" % source.resource_name)
        animated = _convert(source)
        # Alpha means "team mask" in this shader, and there is none here.
        animated.set_shader_parameter("base_color", Color(source.albedo_color, 1.0))
    if animated != null:
        animated.shader = shader
    return animated


## Team colour has already been applied to masked surfaces. Give the player its
## own material while sharing the original textures. Leave custom shaders and
## transparent surfaces alone.
static func buildup_material(material: Material) -> ShaderMaterial:
    var result: ShaderMaterial
    if material is ShaderMaterial and material.shader == SHADER:
        result = material.duplicate() as ShaderMaterial
    elif material is BaseMaterial3D or material == null:
        var source: BaseMaterial3D = material if material else StandardMaterial3D.new()
        if source.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
            return null
        result = _convert(source)
        result.set_shader_parameter("base_color", Color(source.albedo_color, 1.0))
    else:
        return null
    result.shader = BUILDUP_SHADER
    return result


## Plain white, fully masked: a placeholder box shows the owner colour itself.
static func placeholder_material() -> ShaderMaterial:
    if _placeholder == null:
        _placeholder = ShaderMaterial.new()
        _placeholder.shader = SHADER
        _placeholder.set_shader_parameter("base_color", Color(1.0, 1.0, 1.0, 0.5))
    return _placeholder


## Colours every masked mesh under `node`. Repeat calls only update the value.
static func apply(node: Node, value: float) -> void:
    var instance := node as MeshInstance3D
    if instance != null and instance.mesh != null:
        _apply_to_mesh(instance, value)
    for child in node.get_children():
        apply(child, value)


static func _apply_to_mesh(instance: MeshInstance3D, value: float) -> void:
    var masked := false
    for surface in instance.mesh.get_surface_count():
        # Not get_active_material(): a placement preview's material_override hides
        # the model's own material.
        var current := instance.get_surface_override_material(surface)
        if current == null:
            current = instance.mesh.surface_get_material(surface)
        var shared := shared_material(current) as ShaderMaterial
        if shared == null or shared.shader not in [SHADER, BUILDUP_SHADER]:
            continue
        masked = true
        if shared != current:
            instance.set_surface_override_material(surface, shared)
    if masked:
        instance.set_instance_shader_parameter(_PARAMETER, value)


static func _has_mask(texture: Texture2D) -> bool:
    if texture == null:
        return false
    if not _masked_textures.has(texture):
        _masked_textures[texture] = _has_visible_alpha(texture.get_image())
    return _masked_textures[texture]


static func _has_visible_alpha(image: Image) -> bool:
    if image == null or image.get_format() not in _ALPHA_FORMATS:
        return false
    if image.is_compressed():
        # The engine may hand out its cached image, so decompress a copy.
        image = image.duplicate() as Image
        image.decompress()
    return image.is_compressed() or image.detect_alpha() != Image.ALPHA_NONE


## What an imported material uses and TeamColor.gdshader does not draw.
static func unsupported_features(source: BaseMaterial3D) -> PackedStringArray:
    var features := PackedStringArray()
    if source.cull_mode != BaseMaterial3D.CULL_BACK:
        features.append("double sided")
    if source.vertex_color_use_as_albedo:
        features.append("vertex colours")
    if source.uv1_scale != Vector3.ONE or source.uv1_offset != Vector3.ZERO:
        features.append("UV transform")
    if source.ao_enabled and source.ao_texture != source.roughness_texture:
        features.append("occlusion outside the ORM texture")
    if source.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED:
        features.append("unlit")
    return features


static func _convert(source: BaseMaterial3D) -> ShaderMaterial:
    var unsupported := unsupported_features(source)
    if not unsupported.is_empty():
        push_warning(
            "TeamColor: material '%s' loses: %s" % [source.resource_name, ", ".join(unsupported)]
        )
    var material := ShaderMaterial.new()
    material.resource_name = source.resource_name
    material.shader = SHADER
    material.set_shader_parameter("base_color", source.albedo_color)
    material.set_shader_parameter("base_texture", source.albedo_texture)
    if source.normal_enabled:
        material.set_shader_parameter("normal_texture", source.normal_texture)
        material.set_shader_parameter("normal_scale", source.normal_scale)
    material.set_shader_parameter("orm_texture", source.roughness_texture)
    material.set_shader_parameter("roughness", source.roughness)
    material.set_shader_parameter("metallic", source.metallic)
    if source.ao_enabled and source.ao_texture == source.roughness_texture:
        material.set_shader_parameter("occlusion_strength", 1.0)
    if source.emission_enabled:
        material.set_shader_parameter("emission_color", source.emission)
        material.set_shader_parameter("emission_texture", source.emission_texture)
        material.set_shader_parameter("emission_energy", source.emission_energy_multiplier)
    return material
