// Skins a MultiMesh instance from a pose texture. UnitClipSet.gd holds the same
// playback maths for the CPU side; keep the two in step.

// One row per sampled pose; each bone is three texels, the rows of a 3x4 matrix.
// Rows of one clip are consecutive, so linear filtering interpolates poses.
uniform sampler2D pose_texture : filter_linear, repeat_disable;
// Per clip: first row, last row relative to the first (positive loops, otherwise
// the clip holds its last row), rows per tick, blend-in ticks.
uniform vec4 pose_clips[4];
// Animation time in logic ticks, written once per frame by UnitMeshRenderer.
global uniform float unit_anim_ticks;

float unit_pose_row(vec4 custom) {
    vec4 clip = pose_clips[int(custom.z)];
    float span = abs(clip.y);
    float row = max(unit_anim_ticks - custom.y, 0.0) * clip.z;
    if (clip.y > 0.0) {
        row = mod(row + fract(custom.z) * span, span);
    }
    // After hours of play, mod() can round to just below 0: the previous clip.
    return clip.x + clamp(row, 0.0, span);
}

// Adds one pose row, weighted by `amount`. `rows` holds the matrix transposed.
void unit_pose_add(float row, float amount, uvec4 bones, vec4 weights, inout mat4 rows) {
    vec2 texel = 1.0 / vec2(textureSize(pose_texture, 0));
    float v = (row + 0.5) * texel.y;
    for (int i = 0; i < 4 && weights[i] > 0.0; i++) {
        float u = (float(bones[i]) * 3.0 + 0.5) * texel.x;
        float weight = weights[i] * amount;
        rows[0] += weight * textureLod(pose_texture, vec2(u, v), 0.0);
        rows[1] += weight * textureLod(pose_texture, vec2(u + texel.x, v), 0.0);
        rows[2] += weight * textureLod(pose_texture, vec2(u + 2.0 * texel.x, v), 0.0);
    }
}

// Model-space transform of a vertex. For the first ticks of a clip it blends from
// the pose in custom.w; a start tick in the far future therefore holds that pose.
mat4 unit_pose(vec4 custom, uvec4 bones, vec4 weights) {
    float amount = clamp((unit_anim_ticks - custom.y) / pose_clips[int(custom.z)].w, 0.0, 1.0);
    mat4 rows = mat4(vec4(0.0), vec4(0.0), vec4(0.0), vec4(0.0, 0.0, 0.0, 1.0));
    if (amount > 0.0) {
        unit_pose_add(unit_pose_row(custom), amount, bones, weights, rows);
    }
    if (amount < 1.0) {
        unit_pose_add(custom.w, 1.0 - amount, bones, weights, rows);
    }
    return transpose(rows);
}
