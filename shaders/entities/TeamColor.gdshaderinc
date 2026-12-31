// Opaque PBR material with an owner-coloured mask. Used by every model that
// follows docs/model-authoring-contract.md, in MultiMesh buckets and node trees.
// Built from the imported StandardMaterial3D by TeamColor.gd.
//
// Per-instance custom data layout (MultiMesh INSTANCE_CUSTOM). This is the only
// definition; UnitMeshRenderer writes it.
//   x    owner colour, 0 = none, else 1 + 0xRRGGBB (sRGB). An integer up to
//        2^24, which a 32-bit float holds exactly. Forward+/Mobile only: the
//        Compatibility renderer stores custom data as 16-bit floats.
//   yzw  body animation state, 0 for a unit without body clips. Only read when
//        POSE_ANIMATION is defined. Built by UnitClipSet.gd:
//        y  tick at which the current clip started
//        z  clip index + phase (0..1), a share of the loop: where a looping clip
//           starts, and where the move clip stopped, which is how wheels stand
//        w  pose texture row to blend from
//
// A model with moving parts, such as track belts or a load, also has the MultiMesh instance colour,
// see MovingParts.gdshaderinc.
//
// Node-tree instances have no custom data (the engine passes zero) and use the
// `team_color` instance uniform with the same encoding instead.

instance uniform float team_color = 0.0;
// 1 = as authored, 0 = dark. Structures set it to 0 while they have no power.
instance uniform float emission_scale = 1.0;

uniform vec4 base_color : source_color = vec4(1.0);
// rgb = base colour, a = 1 - 0.5 * team mask.
uniform sampler2D base_texture : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap, repeat_enable;
uniform float normal_scale = 1.0;
// r = occlusion, g = roughness, b = metallic.
uniform sampler2D orm_texture : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float occlusion_strength = 0.0;
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform vec4 emission_color : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform sampler2D emission_texture : source_color, hint_default_black, filter_linear_mipmap, repeat_enable;
uniform float emission_energy = 1.0;

varying flat vec3 team_tint;

#ifdef POSE_ANIMATION
#include "UnitPose.gdshaderinc"
#endif
#ifdef MOVING_PARTS
#include "MovingParts.gdshaderinc"
#endif
#ifdef EXIT_CLIP
#include "ExitClip.gdshaderinc"
#endif

vec3 srgb_to_linear(vec3 c) {
    return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

void vertex() {
    uint code = uint(max(team_color, INSTANCE_CUSTOM.x));
    team_tint = vec3(1.0);
    if (code > 0u) {
        uvec3 rgb = (uvec3(code - 1u) >> uvec3(16u, 8u, 0u)) & uvec3(255u);
        team_tint = srgb_to_linear(vec3(rgb) / 255.0);
    }
#ifdef MOVING_PARTS
    UV = moving_part_uv(UV, CUSTOM0, COLOR);
    VERTEX.y -= moving_part_drop(CUSTOM0, COLOR);
#endif
#ifdef POSE_ANIMATION
    mat4 pose = unit_pose(INSTANCE_CUSTOM, BONE_INDICES, BONE_WEIGHTS);
    VERTEX = (pose * vec4(VERTEX, 1.0)).xyz;
    NORMAL = normalize(mat3(pose) * NORMAL);
    TANGENT = normalize(mat3(pose) * TANGENT);
    BINORMAL = normalize(mat3(pose) * BINORMAL);
#endif
}

void fragment() {
#ifdef EXIT_CLIP
    if (exit_clip_hides((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz)) {
        discard;
    }
#endif
    vec4 base = texture(base_texture, UV) * base_color;
    float mask = clamp((1.0 - base.a) * 2.0, 0.0, 1.0);
    // Multiply, so panel seams, grime and other painted shading stay visible.
    ALBEDO = base.rgb * mix(vec3(1.0), team_tint, mask);
    vec3 orm = texture(orm_texture, UV).rgb;
    AO = mix(1.0, orm.r, occlusion_strength);
    ROUGHNESS = orm.g * roughness;
    METALLIC = orm.b * metallic;
    NORMAL_MAP = texture(normal_texture, UV).rgb;
    NORMAL_MAP_DEPTH = normal_scale;
    // Past the instance uniform limit the engine reads another mesh's data here,
    // possibly a colour code in the millions. The clamp keeps that from blowing out.
    float emission_gate = clamp(emission_scale, 0.0, 1.0);
    EMISSION = (emission_color.rgb + texture(emission_texture, UV).rgb) * emission_energy * emission_gate;
#ifdef BUILDUP
    shade_buildup(UV, ALBEDO, AO, NORMAL_MAP_DEPTH, ROUGHNESS, METALLIC, EMISSION);
#endif
}
