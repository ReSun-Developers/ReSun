# Design

## Context

The fog ghost of a structure is its own body node, reparented from `ArtComponent` into `GhostDepot`; the entity node, with its clips, is hidden. Instanced units draw from a baked mesh and their node tree stays hidden, so nothing here applies to them.

The team colour change (#539) adds a shared shader for models with a colour mask, at the same time as this change. Darkening must work for both material kinds.

## Goals / Non-Goals

**Goals:** one visible body in every combination of damage, buildup, power and fog; no material copy per entity; light cost that fits a GTX 1060.

**Non-Goals:** light flicker, a lights quality setting, more than one damage stage.

## What was measured

Blender 5.2.1 export, Redot 26.2 import:

| Blender | Redot |
|---|---|
| Point / Spot / Sun | `OmniLight3D` / `SpotLight3D` / `DirectionalLight3D` |
| Area | plain `Node3D`, no light |
| object `LIGHT_door` | node `LIGHT_door`, no extra orientation node |
| object `LIGHT_door.001` | node `LIGHT_door_001` |
| 10 W, lighting mode Standard / Unitless / Raw | `light_energy` 543.5 / 0.796 / 10 |
| Custom Distance 5 m | range 5 |
| no Custom Distance | range 4096 |
| any | `shadow_enabled = false`, attenuation 2, specular 0.5 |
| Emission Strength 3 | `emission_energy_multiplier` 3 |

`light_energy` is the glTF intensity, copied 1:1. The exporter omits lights unless Punctual Lights is on.

GPU time of a 1920×1080 orthographic view (camera size 50, the widest zoom), 40 boxes, RTX 3090, second pass of two:

| Lights | GPU ms | Over no lights |
|---|---|---|
| none | 0.184 | |
| 40 omni, range 6 | 0.221 | 0.037 |
| 80 omni, range 6 | 0.246 | 0.062 |
| 160 omni, range 6 | 0.293 | 0.109 |
| 80 omni, range 12 | 0.332 | 0.148 |
| 80 omni, range 4096 | 1.375 | 1.191 |
| 80 spot, range 6 | 0.230 | 0.046 |
| 80 omni, range 6, shadows, static scene | 0.260 | 0.076 |

No GTX 1060 was available. The ratios carry over better than the milliseconds: a light without a range costs about 19 times a short one. The shadow row is a best case, because a shadow map is redrawn when a caster moves inside the light and units move all the time.

## Decisions

### D1 — Two bodies side by side, no wrapper node

`get_model_root()` returns the body on display. Fog freezing, which already asks for it, then takes the right one. A wrapper holding both bodies would change the node that `UnitMeshRenderer`, `EntityPlacer` and the depot receive for every entity.

The damaged body is instantiated on the first swap. Most structures never need it. Its GLB is queued in `BatchLoader` when the structure is configured, so the swap does not read from disk; if the load is still running, `load()` waits for it (checked with `gdi_conyard01.glb`).

### D2 — One function derives the look

`refresh_visual()` sets the body from `_is_damaged`, `_buildup_running` and `_power_online`. Health, power, buildup and ghost release all call it. While the body's parent is not `ArtComponent` it is a ghost, and only the end of a buildup is applied, as before. `GhostDepot` calls `refresh_visual()` on release, as it already does for tiberium.

A model that finishes loading when its structure is already fogged goes to the depot first and stays intact and lit. This can only hide damage, never reveal it.

### D3 — `ArtData.damaged_model_path`, and the unused fields stay unused

The name matches `AnimClipData.damaged_model_path`. `damage_levels` counts stages, `silo_damage` concerns the silo and `extra_damage_stage` is the 25 % stage of #436. None of them names a model, so none is reused.

### D4 — `LIGHT_ALWAYS_` is the only special prefix

Every light is gated unless its node name starts with `LIGHT_ALWAYS_`. `LIGHT_*` is the documented name for the rest, but a misspelled name fails safe. The exemption covers the node's children and lamp meshes too, so a beacon can keep its glow. For clips, `requires_power` decides for the whole clip. This answers the `powered_light` question from #38: no extra field.

### D5 — Emission: an instance uniform plus one shared dark copy

`GeometryInstance3D.set_instance_shader_parameter()` needs a shader that declares the uniform. `StandardMaterial3D` cannot declare one. So:

- every mesh gets the instance uniform `emission_scale` (1 or 0). A shader that declares it multiplies `EMISSION` with it; a material without it renders the same (checked on screen);
- a `BaseMaterial3D` with emission is swapped for a dark copy through the surface override. There is one copy per material, shared by all entities.

The copy sets the emission energy to 0 instead of disabling emission, because the feature flag would compile another shader variant in the middle of a match.

**Integration with #539:** the team colour shader adds `instance uniform float emission_scale = 1.0;` and multiplies `EMISSION` with it. Its material must be applied in `_add_body()`, before the first `set_powered()`, so the dark copy never becomes a source for the conversion. An owner change must cover both bodies.

Alternatives: `material_overlay` cannot remove light; a material per entity breaks batching; editing the shared material darkens every player's structures.

### D6 — Cap the range, leave shadows off, no distance fade

8 units is 4 cells. Distance fade compares the camera position with the light position. Zoom changes the size of our orthographic camera, not its distance, so fade would not react to zoom. The default limit of 512 clustered elements in view is far above two lights on every visible structure.

### D7 — BUILDUP ignores blackouts

One-shots do not resume after a blackout by design. For BUILDUP this left the structure invisible.

## Risks / Trade-offs

- Dark copies stay in a static cache, like the `BatchLoader` scenes they come from.
- A Sun in a structure GLB would light the whole map. The authoring contract forbids it; the code does not check.

## Sources

- [KHR_lights_punctual](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_lights_punctual/README.md): candela, undefined range is infinite, no shadows.
- [gltf_light.cpp](https://github.com/Redot-Engine/redot-engine/blob/master/modules/gltf/extensions/gltf_light.cpp): energy equals intensity, range clamped to 4096.
- [Redot, 3D lights and shadows](https://github.com/redot-engine/redot-docs/blob/master/tutorials/3d/lights_and_shadows.rst): clustering, the 512 limit, distance fade.
- [Godot, Lights and shadows](https://docs.godotengine.org/en/stable/tutorials/3d/lights_and_shadows.html): shadow atlas and when shadows are redrawn.
- [light_storage.cpp](https://github.com/godotengine/godot/blob/4.5/servers/rendering/renderer_rd/storage_rd/light_storage.cpp): distance fade uses the camera position.
- [Redot, per-instance uniforms](https://github.com/redot-engine/redot-docs/blob/master/tutorials/shaders/shader_reference/shading_language.rst).
- Blender 5.2.1 `io_scene_gltf2/blender/exp/lights.py`: watt conversion, Custom Distance. The Blender manual page refused the automated request.
