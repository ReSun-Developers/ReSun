# Design

## Context

Units render through per-region MultiMesh buckets, everything else through its GLB node tree. New models have one opaque PBR material and come from a stock Blender 5.2 glTF export.

## Goals / Non-Goals

**Goals:** one material per model for all owners; a mask that survives default export and import settings; at least three free floats per unit instance; ghosts that keep the last-known colour.

**Non-Goals:** capture gameplay, double-sided or transparent team materials, the Compatibility renderer.

## Decisions

### D1. Mask in base colour alpha, stored as `1 - 0.5 * mask`

glTF has no slot for a custom mask texture, and says alpha is ignored for an `OPAQUE` material [1], so stock viewers show the model correctly. Blender copies an unmodified PNG byte for byte, alpha included [2].

The importer is the hazard. `Image::fix_alpha_edges` replaces the colour of texels with alpha below 20 by a neighbour within 4 texels [3], and `process/fix_alpha_border` defaults to on [4]. Measured on a 256×256 texture exported from Blender 5.2.1 and imported by Redot 26.2, as texels whose colour is off by more than 64/255:

| Encoding | Lossless | BC3 | BC7 | Largest alpha error |
|---|---|---|---|---|
| `1 - 0.5 * mask` | 0 | 8 | 0 | 6 |
| `1 - mask` | 4049 | 4081 | 4049 | 9 |
| `mask` | 4383 | 4387 | 4383 | 9 |
| no alpha (reference) | 0 | 8 | 0 | 0 |

The halved range never reaches the threshold and costs nothing visible. Opaque alpha means "no mask", so a texture without alpha needs no special case.

*Alternatives:* vertex colours tie the mask to topology and get multiplied into base colour by glTF. A separate texture has no glTF slot, so it needs a side file and a naming rule. ORM alpha is not written when the exporter composes ORM from channels. Turning `fix_alpha_border` off per texture works only while nobody forgets it.

### D2. Multiply

`albedo = base * mix(1, owner, mask)`. Painted seams and wear keep their relative contrast, white gives exactly the owner colour, and an unmasked texel is untouched. Luminance replacement needs a reference grey that authors would have to match.

### D3. Colour packed in one float: `0 = none, else 1 + 0xRRGGBB`

Custom data is 32 bits per component in Forward+ and 16 in Compatibility [5]. The largest code is 2^24, the last integer up to which a 32-bit float is exact. Reading it back from a Forward+ MultiMesh gave the exact value in every slot. Zero is "none" because it is what the engine supplies for a non-MultiMesh instance [6] and for an unset uniform, so one shader serves both paths with `max(uniform, INSTANCE_CUSTOM.x)`.

`yzw` are written as 0 and reserved for #542. The layout is documented once, in the shader header.

### D4. Instance uniform for node trees

An instance uniform keeps one material per model. The shader also declares `emission_scale`, the instance uniform that structure power gating (#541) sets to 0 in a blackout. Each instance reserves 16 entries [7] of a buffer of 65,536, so 4,096 tinted node-tree meshes can exist. Hidden meshes count too, so the hidden tree of an instanced unit is not tinted; it gets its colour when it has to be shown. Beyond the limit the engine logs an error and the mesh reads outside its own data: measured on an RTX 3090, no team colour and an `emission_scale` equal to another mesh's colour code, so the shader clamps the scale to 0..1. The buffer size is a project setting.

### D5. Convert by material, tint by instance

`ModelBaker` caches per path and ignores its `is_remappable` argument on a cache hit. It therefore converts every masked material (an alpha channel that is opaque everywhere is not a mask; BC7 always has one), and an entity that is not remappable passes `NONE`, which renders the base colour. Node trees of such entities are not touched at all.

### D6. CPU copy of custom data per bucket

Swap-remove copies the last slot. Each bucket keeps the custom data it wrote in a `PackedColorArray`. The headless renderer drops MultiMesh contents, so this copy is also what tests can observe.

### D7. Ghosts keep the last-known colour

A fogged unit records the new colour and writes it on reveal. A structure's model is reparented to the depot, so a refresh does not reach it; `GhostDepot` refreshes the entity when it returns the model.

### D8. Unowned entities

`player_id = -1` gives a neutral grey on masked areas. It equals the previous placeholder grey, so unowned placeholders look the same.

## Risks / Trade-offs

- The shader supports only what the contract allows. A masked material that uses anything else logs a warning that names what is lost.
- Filtering between light team paint and a darker hull gives a thin light edge. The contract asks for a dark seam there.

## Sources

1. glTF 2.0 specification, Alpha Coverage: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
2. Blender 5.2.1 bundled exporter, `io_scene_gltf2/blender/exp/material/encode_image.py` (`__encode_from_image`), and a byte comparison of the exported image
3. https://github.com/Redot-Engine/redot-engine/blob/redot-26.2-stable/core/io/image.cpp (`fix_alpha_edges`)
4. https://github.com/Redot-Engine/redot-engine/blob/redot-26.2-stable/editor/import/resource_importer_texture.cpp
5. Redot class reference, `MultiMesh.set_instance_custom_data`
6. https://github.com/Redot-Engine/redot-engine/blob/redot-26.2-stable/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl (`instance_custom = vec4(0.0)`)
7. https://github.com/Redot-Engine/redot-engine/blob/redot-26.2-stable/servers/rendering/renderer_rd/storage_rd/material_storage.cpp (`global_shader_parameters_instance_allocate`)
