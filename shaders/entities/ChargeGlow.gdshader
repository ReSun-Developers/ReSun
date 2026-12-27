// The part of a weapon that lights up while it charges, such as the crystal of the Obelisk.
// A shell just outside that part of the body. At `charge` 0 it cannot be seen, so the clip
// starts from the look of the body, and it can be cut off at any moment.
//
// As in the original's frames, every place goes from dark to `hot` in its own time: what the
// sun lights at rest comes first, and the foot in the shade last.
// UV.x is the way round the part, UV.y the height: 1 at the foot and 0 at the tip.
// Faces with UV.x from 2 to 3 are sparks in a hole of a damaged weapon, one unit of UV.y for
// each. They flash in the moments when the part itself drops out.
// An AnimationPlayer drives `charge` from 0 to 1.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, shadows_disabled;

instance uniform float charge : hint_range(0.0, 1.0) = 0.0;
// 1 = as authored, 0 = dark. Structures set it to 0 while they have no power.
instance uniform float emission_scale = 1.0;

uniform float energy = 2.0;
// The share of the full charge that is reached at the end.
uniform float peak : hint_range(0.0, 1.0) = 1.0;
// Depth of the dropouts of a damaged weapon.
uniform float flicker : hint_range(0.0, 1.0) = 0.0;
uniform vec3 dark : source_color = vec3(0.30, 0.02, 0.02);
uniform vec3 warm : source_color = vec3(1.0, 0.10, 0.07);
uniform vec3 hot : source_color = vec3(1.0, 0.62, 0.55);
// Direction of the light that the original's shading shows, in world space.
uniform vec3 sun = vec3(-0.6, 0.5, 0.6);

varying vec3 world_normal;

// Its first 18 values are five short dropouts, then a steady end.
float hash(float n) {
    return fract(sin(n * 5.3) * 523.6);
}

void vertex() {
    world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
    float up = 1.0 - UV.y;
    float lit = dot(normalize(world_normal), normalize(sun)) * 0.5 + 0.5;
    float rest = 0.42 * smoothstep(0.0, 0.8, up) + 0.36 * lit;
    // Dropouts come at fixed moments of the clip, so they pause and stretch with it.
    float beat = charge * 17.0;
    float drop = mix(hash(floor(beat)), hash(floor(beat) + 1.0), smoothstep(0.7, 1.0, fract(beat)));
    drop = smoothstep(0.45, 0.8, drop);
    float now = charge * peak * (1.0 - flicker * drop);
    float level = clamp(rest + 0.85 * now, 0.0, 1.0);

    // Hottest in the middle, red at the outline: it stays a round, solid crystal.
    float facing = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
    float veins = 0.5 + 0.5 * sin(UV.x * TAU * 6.0 + 3.0 * sin(up * 9.0 + UV.x * TAU));
    float core = smoothstep(0.35, 1.0, facing) * (0.75 + 0.25 * veins);
    vec3 light = mix(dark, warm, smoothstep(0.1, 0.75, level));
    light = mix(light, hot, smoothstep(0.7, 1.0, level) * core * now);
    float cover = 0.85 * smoothstep(0.0, 0.45, now);
    ALBEDO = light * energy * cover * mix(0.55, 1.0, level);
    ALPHA = cover;
    if (UV.x > 1.5) {
        float across = abs(UV.x * 2.0 - 5.0);
        // They take turns, so the arc jumps.
        float turn = mod(floor(beat * 3.0) + floor(UV.y), 2.0);
        ALBEDO = mix(warm, hot, smoothstep(0.6, 0.0, across)) * (1.0 - across);
        ALBEDO *= energy * drop * turn * smoothstep(0.1, 0.4, charge);
        ALPHA = 0.0;
    }
    float power = clamp(emission_scale, 0.0, 1.0);
    ALBEDO *= power;
    ALPHA *= power;
}
