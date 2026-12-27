// Lamps that flash one row after the other, like the ActiveAnim lights of the original
// buildings. A glowing strip in front of each lamp; the lamp at rest is part of the body.
//
// UV.x runs across the lamp and its flare. Counted from the bottom of the UV map, UV.y is
// the row number plus the height within the strip.
// Faces with UV.x from 2 to 3 are a shell that darkens what is behind it once per cycle,
// not at all at 2 and by `dim` at 3.
// An AnimationPlayer drives `cycle` from 0 to 1, so the lights pause like any other clip.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, shadows_disabled;

instance uniform float cycle : hint_range(0.0, 1.0) = 0.0;
// 1 = as authored, 0 = dark. Structures set it to 0 while they have no power.
instance uniform float emission_scale = 1.0;

// One cycle has this many steps; each row flashes `row_delay` steps after the one below.
uniform float steps = 12.0;
uniform float row_delay = 3.0;
uniform float energy = 3.0;
uniform float dim : hint_range(0.0, 1.0) = 0.45;
uniform vec3 warm : source_color = vec3(1.0, 0.906, 0.529);
uniform vec3 flash : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 pale : source_color = vec3(0.812, 0.812, 1.0);
uniform vec3 flare : source_color = vec3(0.604, 0.604, 1.0);
uniform vec3 deep : source_color = vec3(0.396, 0.396, 1.0);

void fragment() {
    float power = clamp(emission_scale, 0.0, 1.0);
    float row = -floor(UV.y);
    vec2 at = vec2(UV.x, fract(UV.y)) * 2.0 - 1.0;
    // Steps since this row flashed, from -2 (still at rest) to 10.
    float t = mod(cycle * steps - row * row_delay + 2.0, steps) - 2.0;

    vec3 light = warm * 0.25 * smoothstep(-2.0, -1.0, t);
    light = mix(light, flash, smoothstep(-1.0, 0.0, t));
    light = mix(light, pale * 0.55, smoothstep(0.0, 1.0, t));
    light = mix(light, flare * 0.4, smoothstep(1.0, 2.0, t));
    light = mix(light, deep * 0.3, smoothstep(2.0, 3.0, t));
    light *= 1.0 - smoothstep(3.0, 4.0, t);

    float lamp = smoothstep(0.42, 0.28, abs(at.x)) * smoothstep(0.5, 0.2, abs(at.y));
    float halo = max(0.0, 1.0 - length(at * vec2(1.0, 1.1)));
    float burst = smoothstep(-1.0, 0.0, t) * smoothstep(1.0, 0.0, t);
    ALBEDO = (light * (lamp + 0.25 * halo * halo) + flare * burst * halo) * energy * power;
    ALPHA = 0.0;
    if (UV.x > 1.5) {
        ALBEDO = vec3(0.0);
        ALPHA = (UV.x - 2.0) * dim * (0.5 - 0.5 * cos(cycle * TAU)) * power;
    }
}
