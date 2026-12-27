class_name ExitClipMesh

## Copies of meshes and materials that can be cut off by ExitClip.gdshaderinc, for units
## on their way out of a factory.

const _SHADERS: Dictionary[Shader, Shader] = {
    TeamColor.SHADER: preload("res://shaders/entities/ExitClipTeamColor.gdshader"),
    TeamColor.ANIMATED_SHADER: preload("res://shaders/entities/ExitClipAnimatedTeamColor.gdshader"),
}
## The copy and its original know each other, so a copy lives as long as its original.
const _COPY_META := &"exit_clip_copy"
const _SOURCE_META := &"exit_clip_source"


static func of(mesh: ArrayMesh) -> ArrayMesh:
    if not mesh.has_meta(_COPY_META):
        var copy := mesh.duplicate() as ArrayMesh
        for surface in copy.get_surface_count():
            copy.surface_set_material(surface, material_for(mesh.surface_get_material(surface)))
        # Weak, or neither of them would ever be freed.
        copy.set_meta(_SOURCE_META, weakref(mesh))
        mesh.set_meta(_COPY_META, copy)
    return mesh.get_meta(_COPY_META)


## Null for a mesh that is no copy.
static func source_of(copy: ArrayMesh) -> ArrayMesh:
    return copy.get_meta(_SOURCE_META).get_ref() if copy.has_meta(_SOURCE_META) else null


## A new material that looks like `material`. One with a foreign shader is returned as
## is and stays whole.
static func material_for(material: Material) -> Material:
    var copy: ShaderMaterial = null
    if material == null or material is BaseMaterial3D:
        copy = TeamColor.animated_material(material)
        copy.shader = TeamColor.SHADER
    elif material is ShaderMaterial and _SHADERS.has(material.shader):
        copy = material.duplicate() as ShaderMaterial
    if copy == null:
        return material
    copy.shader = _SHADERS[copy.shader]
    return copy


static func set_cut(instance: GeometryInstance3D, edge: Vector3, heights: Vector3) -> void:
    instance.set_instance_shader_parameter(&"exit_edge", edge)
    instance.set_instance_shader_parameter(&"exit_heights", heights)
