shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;

// One beam of BeamRenderer: a camera-facing strip with a thin hot core in a soft glow.
// The instance transform holds the beam: origin = start, z axis = start to end.
// COLOR = core colour, a = strength. INSTANCE_CUSTOM = glow colour, a = half width.
// The x axis holds the style. The y axis holds the radius, turn and first angle of a spiral.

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

// Spiral of a railgun: half width of its line, and how far it spreads until it is gone
// (BeamRenderer.SPIRAL_SPREAD).
uniform float spiral_line = 0.032;
uniform float spiral_spread = 0.21875;
uniform float spiral_energy = 2.6;
// Never narrower than this many pixels, so that a small one is still a spiral.
uniform float min_spiral_pixels = 4.0;
// Length of one grain along the beam.
uniform float grain = 0.07;

varying flat int style;
varying flat vec3 spiral;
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

    style = int(MODEL_MATRIX[0].x + 0.5);
    spiral = MODEL_MATRIX[1].xyz;
    if (style == 1) {
        spiral.x = max(spiral.x, pixel * min_spiral_pixels) + spiral_spread * (1.0 - COLOR.a);
    }
    core_color = COLOR.rgb;
    glow_color = vec4(INSTANCE_CUSTOM.rgb, COLOR.a);
    core_width = max(INSTANCE_CUSTOM.a * core_part, pixel * min_core_pixels);
    half_width = max(INSTANCE_CUSTOM.a, core_width * 2.0);
    if (style == 1) {
        core_width = max(spiral_line, pixel * 0.9);
        half_width = spiral.x * 1.5 + core_width * 2.0;
    }

    // The mesh is 2 wide and 1 long. Half a width more at both ends makes room for round caps.
    at = vec2(VERTEX.x * half_width, mix(-half_width, beam_length + half_width, VERTEX.y + 0.5));
    VERTEX = from + along * at.y + side * at.x;
    NORMAL = to_eye;
}

float hash(float n) {
    return fract(sin(n * 91.3458) * 47453.5453);
}

// One of the two strands of a spiral, seen from the side. It loses grain after grain.
// Returns how much of the pixel it covers, and how near to the eye it is.
vec2 strand(float x, float y, float age, float first_angle) {
    float id = floor(y / grain);
    float luck = hash(id + first_angle * 17.0);
    float radius = spiral.x * (1.0 + (hash(id * 1.7 + first_angle) - 0.5) * age);
    float angle = y * spiral.y + first_angle;
    float slope = radius * spiral.y * sin(angle);
    float d = abs(x - radius * cos(angle)) / sqrt(1.0 + slope * slope);
    float line = 1.0 - smoothstep(core_width * 0.5, core_width * 1.5, d);
    float alive = smoothstep(age - 0.12, age + 0.12, luck * 1.24 - 0.12);
    return vec2(line * alive, 0.5 + 0.5 * sin(angle));
}

vec4 spiral_at(float x, float y, float fade) {
    vec2 one = strand(x, y, 1.0 - fade, spiral.z);
    vec2 two = strand(x, y, 1.0 - fade, spiral.z + PI);
    vec2 front = one.x * one.y > two.x * two.y ? one : two;
    // The far side of a turn is darker.
    float cover = front.x * mix(0.35, 1.0, front.y) * step(0.0, y) * step(y, beam_length);
    vec3 color = mix(glow_color.rgb, core_color * spiral_energy, fade);
    return vec4(mix(color, vec3(1.0), 0.15 * fade * front.y), cover);
}

void fragment() {
    if (style == 1) {
        vec4 line = spiral_at(at.x, at.y, glow_color.a);
        ALBEDO = line.rgb * line.a;
        ALPHA = line.a;
    } else {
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
}
