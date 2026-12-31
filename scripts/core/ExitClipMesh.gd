class_name ExitClipMesh

## Meshes and materials that can be cut off by ExitClip.gdshaderinc, for units
## on their way out of a factory.

const _SHADERS: Dictionary[Shader, Shader] = {
    TeamColor.SHADER: preload("res://shaders/entities/ExitClipTeamColor.gdshader"),
    TeamColor.ANIMATED_SHADER: preload("res://shaders/entities/ExitClipAnimatedTeamColor.gdshader"),
    TeamColor.MOVING_SHADER: preload("res://shaders/entities/ExitClipMovingTeamColor.gdshader"),
}
const _MESH_META := &"exit_clip_mesh"
const _MATERIAL_META := &"exit_clip_material"


## The mesh to draw a cut unit with. A mesh with one surface is drawn as it is, with
## override_for(): a copy means to read the whole mesh back from the graphics card.
static func of(mesh: ArrayMesh) -> ArrayMesh:
    if mesh.get_surface_count() == 1:
        return mesh
    if not mesh.has_meta(_MESH_META):
        var copy := mesh.duplicate() as ArrayMesh
        for surface in copy.get_surface_count():
            copy.surface_set_material(surface, material_for(mesh.surface_get_material(surface)))
        mesh.set_meta(_MESH_META, copy)
    return mesh.get_meta(_MESH_META)


## The material that has to replace the one of of(mesh), or null.
static func override_for(mesh: ArrayMesh) -> Material:
    if mesh.get_surface_count() != 1:
        return null
    if not mesh.has_meta(_MATERIAL_META):
        mesh.set_meta(_MATERIAL_META, material_for(mesh.surface_get_material(0)))
    return mesh.get_meta(_MATERIAL_META)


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
