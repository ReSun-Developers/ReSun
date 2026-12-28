shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Where waves overlap, only one of them counts. All together would hide the units below.
stencil_mode read, write, compare_not_equal, 1;

// One sonic wave of BeamRenderer: a flat rectangle that turns everything behind it to
// blue-green. It multiplies the picture, so the ground and the units below stay visible.
// The instance transform is the rectangle. INSTANCE_CUSTOM = tail and head of the wave as
// parts of the way, and how far the ripples have run.

// Factors of the picture between two ripples and on top of one. The original leaves red as
// it is and adds more of the others, but then snow would only be white here.
uniform vec3 valley = vec3(0.55, 1.2, 1.2);
uniform vec3 crest = vec3(0.45, 1.9, 1.9);
// Distance between two ripples.
uniform float ripple_gap = 1.6;

varying flat vec3 part;
// Place on the rectangle in world units: to the side of the way, and along it.
varying vec2 at;
varying flat float way;

void vertex() {
    part = INSTANCE_CUSTOM.rgb;
    way = length(MODEL_MATRIX[1].xyz);
    at = vec2(VERTEX.x * length(MODEL_MATRIX[0].xyz), (VERTEX.y + 0.5) * way);
}

void fragment() {
    if (at.y < part.x * way || at.y > part.y * way) {
        discard;
    }
    // The ripples are arcs around the muzzle that run to the target.
    ALBEDO = mix(valley, crest, abs(sin(PI * (length(at) - part.z) / ripple_gap)));
}
