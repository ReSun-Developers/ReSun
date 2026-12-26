class_name ModelLights extends RefCounted

## Light output of a structure model: its imported Light3D nodes and its
## emissive surfaces. A node whose name starts with ALWAYS_PREFIX is exempt from
## power gating, together with everything below it.

const ALWAYS_PREFIX := "LIGHT_ALWAYS_"
## Per-instance uniform that shader materials multiply EMISSION with (1 = as
## authored, 0 = dark). Meshes whose shader does not declare it ignore it.
const EMISSION_UNIFORM := &"emission_scale"
## Cap in world units (4 cells). A glTF light without a range imports as 4096,
## which puts it in every cluster on screen.
const MAX_LIGHT_RANGE: float = 8.0

const _LIT_SOURCE_META := &"lit_source"

## Emissive material -> its dark copy, shared by every entity.
static var _dark_materials: Dictionary = {}


static func cap_ranges(root: Node) -> void:
    if root is OmniLight3D:
        root.omni_range = minf(root.omni_range, MAX_LIGHT_RANGE)
    elif root is SpotLight3D:
        root.spot_range = minf(root.spot_range, MAX_LIGHT_RANGE)
    for child in root.get_children():
        cap_ranges(child)


static func set_powered(root: Node, powered: bool) -> void:
    if String(root.name).begins_with(ALWAYS_PREFIX):
        return
    if root is Light3D:
        # Not `visible`: that would also hide objects parented to the light.
        root.layers = 1 if powered else 0
    elif root is MeshInstance3D:
        _set_emission(root, powered)
    for child in root.get_children():
        set_powered(child, powered)


static func _set_emission(mesh: MeshInstance3D, powered: bool) -> void:
    mesh.set_instance_shader_parameter(EMISSION_UNIFORM, 1.0 if powered else 0.0)
    # BaseMaterial3D cannot declare instance uniforms, so it swaps to a dark copy.
    for surface in mesh.get_surface_override_material_count():
        var mat := mesh.get_active_material(surface) as BaseMaterial3D
        if mat == null:
            continue
        if not powered and mat.emission_enabled and not mat.has_meta(_LIT_SOURCE_META):
            mesh.set_surface_override_material(surface, _dark_material(mat))
        elif powered and mat.has_meta(_LIT_SOURCE_META):
            var lit: Material = mat.get_meta(_LIT_SOURCE_META)
            var is_default := mesh.mesh.surface_get_material(surface) == lit
            mesh.set_surface_override_material(surface, null if is_default else lit)


static func _dark_material(lit: BaseMaterial3D) -> BaseMaterial3D:
    if not _dark_materials.has(lit):
        var dark := lit.duplicate() as BaseMaterial3D
        # Not emission_enabled: that would compile a second shader variant.
        dark.emission_energy_multiplier = 0.0
        dark.set_meta(_LIT_SOURCE_META, lit)
        _dark_materials[lit] = dark
    return _dark_materials[lit]
