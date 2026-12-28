shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// One sonic wave of BeamRenderer: a flat rectangle that shows the picture behind it again,
// bent by ripples and with more green and blue, as in the original. So black stays black, and
// the ground and the units below stay visible. It replaces the picture instead of adding to
// it, so waves that overlap are no brighter than one.
// The picture holds only what is opaque. Everything transparent must be drawn after the
// waves, or it is lost below them: see the priority in BeamRenderer.
// The instance transform is the rectangle. INSTANCE_CUSTOM = tail and head of the wave as
// parts of the way, and how far the ripples have run.

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D depth : hint_depth_texture, repeat_disable, filter_nearest;

// What is added to green and blue between two ripples and on top of one, as parts of them:
// 110/256 and 206/256. This counts for colours as they are shown, so it is raised to
// GAMMA for those of the picture here.
uniform vec2 boost = vec2(0.43, 0.8);
// Distance between two ripples.
uniform float ripple_gap = 1.6;
// How far a ripple moves the picture to each side of the way: 3 pixels of the original.
uniform float shift = 0.18;

const float GAMMA = 2.2;

varying flat vec3 part;
// Place on the rectangle in world units: to the side of the way, and along it.
varying vec2 at;
// The first as a part of half the width.
varying float across;
varying flat float way;
// To the side of the way, in view space.
varying flat vec3 side;

void vertex() {
    part = INSTANCE_CUSTOM.rgb;
    way = length(MODEL_MATRIX[1].xyz);
    at = vec2(VERTEX.x * length(MODEL_MATRIX[0].xyz), (VERTEX.y + 0.5) * way);
    across = VERTEX.x;
    side = mat3(VIEW_MATRIX) * normalize(MODEL_MATRIX[0].xyz);
}

void fragment() {
    if (at.y < part.x * way || at.y > part.y * way) {
        discard;
    }
    // The ripples are arcs around the muzzle that run to the target.
    float ripple = PI * (length(at) - part.z) / ripple_gap;

    // Nothing at the edges, so that a unit below the edge of the wave stays in one piece.
    float inside = (1.0 - across * across) * min(1.0, (part.y * way - at.y) / shift);
    float sway = shift * inside * sin(2.0 * ripple);
    vec4 clip = PROJECTION_MATRIX * vec4(VERTEX + side * sway, 1.0);
    vec3 there = clip.xyz / clip.w;
    vec2 uv = there.xy * 0.5 + 0.5;
    // Not from outside the screen, and not from something that stands before the wave.
    if (uv != clamp(uv, 0.0, 1.0) || textureLod(depth, uv, 0.0).r > there.z) {
        uv = SCREEN_UV;
    }

    vec3 color = textureLod(screen, uv, 0.0).rgb;
    color.gb *= pow(1.0 + mix(boost.x, boost.y, abs(sin(ripple))), GAMMA);
    // The original stops at white. Where both do, red gives way a little, or a wave could not
    // be seen on snow.
    vec2 over = max(color.gb, 1.0);
    ALBEDO = vec3(color.r / sqrt(min(over.x, over.y)), color.gb / over);
}
