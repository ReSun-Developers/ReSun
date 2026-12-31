// Skins a MultiMesh instance from a pose texture. UnitClipSet.gd holds the same
// playback maths for the CPU side; keep the two in step.

// One row per sampled pose; each bone is three texels, the rows of a 3x4 matrix.
// Rows of one clip are consecutive, so linear filtering interpolates poses.
uniform sampler2D pose_texture : filter_linear, repeat_disable;
// Per clip: first row, last row relative to the first (positive loops, otherwise
// the clip holds its last row), rows per tick, blend-in ticks.
uniform vec4 pose_clips[4];
// Row with the parts that turn on through a clip, such as wheels, 0 = the model has
// none. Their turning is not in the poses: a sum of matrices would shrink it. Per bone:
//   texel 0  a point on the axis
//   texel 1  the axis, zero for a bone that does not turn on
//   texel 2  turns from the first to the last row of each clip
uniform int pose_turn_row = 0;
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

// How far a part has turned at a row of a clip, in turns. In a clip that does not turn
// it, it stays as the move clip left it: `phase` is where in its loop that was.
float unit_turned(vec4 turns, int index, float row, float phase) {
    vec4 clip = pose_clips[index];
    return turns[index] == 0.0 ? turns[1] * phase : turns[index] * (row - clip.x) / abs(clip.y);
}

vec3 unit_rotate(vec3 v, vec3 axis, float angle) {
    return v * cos(angle) + cross(axis, v) * sin(angle) + axis * dot(axis, v) * (1.0 - cos(angle));
}

// Turns a part about its axis. If a new clip starts at another angle than the one shown
// before, the part catches up during the blend, in the direction in which it turns.
mat4 unit_turn(vec4 custom, int bone, float amount) {
    vec3 axis = texelFetch(pose_texture, ivec2(bone * 3 + 1, pose_turn_row), 0).xyz;
    if (axis == vec3(0.0)) {
        return mat4(vec4(1.0, 0.0, 0.0, 0.0), vec4(0.0, 1.0, 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
    }
    axis = normalize(axis);
    vec3 pivot = texelFetch(pose_texture, ivec2(bone * 3, pose_turn_row), 0).xyz;
    vec4 turns = texelFetch(pose_texture, ivec2(bone * 3 + 2, pose_turn_row), 0);
    int index = int(custom.z);
    float phase = fract(custom.z);
    float turned = unit_turned(turns, index, unit_pose_row(custom), phase);
    if (amount < 1.0) {
        int old = 0;
        for (int i = 0; i < 4; i++) {
            float half_span = 0.5 * abs(pose_clips[i].y);
            if (abs(custom.w - pose_clips[i].x - half_span) < half_span + 0.5) {
                old = i;
                break;
            }
        }
        float start = pose_clips[index].x + max(pose_clips[index].y, 0.0) * phase;
        float direction = sign(turns[index] == 0.0 ? turns[old] : turns[index]);
        float gap = unit_turned(turns, index, start, phase) - unit_turned(turns, old, custom.w, phase);
        // The margin keeps a rounding error from becoming a whole turn.
        turned -= (1.0 - amount) * direction * (fract(direction * gap + 0.01) - 0.01);
    }
    float angle = TAU * fract(turned);
    vec4 x = vec4(unit_rotate(vec3(1.0, 0.0, 0.0), axis, angle), 0.0);
    vec4 y = vec4(unit_rotate(vec3(0.0, 1.0, 0.0), axis, angle), 0.0);
    vec4 z = vec4(unit_rotate(vec3(0.0, 0.0, 1.0), axis, angle), 0.0);
    return mat4(x, y, z, vec4(pivot - unit_rotate(pivot, axis, angle), 1.0));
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
    if (pose_turn_row > 0) {
        // Every vertex of a turning part belongs to that part alone.
        return transpose(rows) * unit_turn(custom, int(bones.x), amount);
    }
    return transpose(rows);
}
