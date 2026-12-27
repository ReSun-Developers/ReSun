shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;

// One beam of BeamRenderer: a camera-facing strip with a thin hot core in a soft glow.
// The instance transform holds the beam: origin = start, z axis = start to end.
// COLOR = core colour, a = strength. INSTANCE_CUSTOM = glow colour, a = half width.

// Half width of the core, as a part of the half width of the beam.
uniform float core_part = 0.10;
// How far the core turns white.
uniform float core_heat = 0.55;
uniform float core_energy = 2.2;
uniform float glow_energy = 1.25;
// How much of the ground the glow covers. Pure adding would turn red into yellow on grass.
uniform float glow_cover = 0.95;
// The core is never thinner than this, however far the camera is away.
uniform float min_core_pixels = 1.1;

varying flat vec3 core_color;
varying flat vec4 glow_color;
varying flat float half_width;
varying flat float core_width;
varying flat float beam_length;
varying vec2 at;

void vertex() {
    vec3 from = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
    vec3 to = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz + MODEL_MATRIX[2].xyz, 1.0)).xyz;
    bool ortho = PROJECTION_MATRIX[3][3] > 0.5;
    vec3 middle = (from + to) * 0.5;
    vec3 to_eye = ortho ? vec3(0.0, 0.0, 1.0) : normalize(-middle);
    float pixel = 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y) * (ortho ? 1.0 : -middle.z);

    beam_length = max(distance(from, to), 0.0001);
    vec3 along = (to - from) / beam_length;
    vec3 side = cross(along, to_eye);
    side = length(side) > 0.001 ? normalize(side) : vec3(1.0, 0.0, 0.0);

    core_color = COLOR.rgb;
    glow_color = vec4(INSTANCE_CUSTOM.rgb, COLOR.a);
    core_width = max(INSTANCE_CUSTOM.a * core_part, pixel * min_core_pixels);
    half_width = max(INSTANCE_CUSTOM.a, core_width * 2.0);

    // The mesh is 2 wide and 1 long. Half a width more at both ends makes room for round caps.
    at = vec2(VERTEX.x * half_width, mix(-half_width, beam_length + half_width, VERTEX.y + 0.5));
    VERTEX = from + along * at.y + side * at.x;
    NORMAL = to_eye;
}

void fragment() {
    float d = length(vec2(at.x, at.y - clamp(at.y, 0.0, beam_length)));
    float soft = max(fwidth(d), core_width * 0.5);
    float core = 1.0 - smoothstep(core_width - soft, core_width + soft, d);
    float glow = clamp(1.0 - d / half_width, 0.0, 1.0);
    glow *= glow;
    float fade = glow_color.a;
    // The glow goes first, the core thins out after it.
    float core_strength = core * sqrt(fade);
    float glow_strength = glow * fade;
    vec3 hot = mix(core_color, vec3(1.0), core_heat * fade * fade);
    ALBEDO = mix(glow_color.rgb * glow_energy * glow_strength, hot * core_energy, core_strength);
    ALPHA = max(glow_strength * glow_cover, core_strength);
}
