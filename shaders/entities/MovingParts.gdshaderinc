// Moves the parts of a MultiMesh instance that a model marks by name, such as track belts.
// Both layouts are defined here only.
//
// Channel CUSTOM0 of the mesh, written by MovingParts.gd. All 0 where nothing moves, which is
// also what the engine passes for a mesh without the channel:
//   xy   how far the UV of a belt moves for one repeat of its texture
//   z    not used
//   w    -1 on a left belt, 1 on a right one
//
// MultiMesh instance colour, written by UnitMeshRenderer. White without one. The engine multiplies
// it with the vertex colour, which these models must not have. 32-bit floats, so four values:
//   x    way of the left belts, as a share of one repeat (0..1)
//   y    the same for the right belts
//   zw   not used

vec2 moving_part_uv(vec2 uv, vec4 part, vec4 state) {
    float way = (part.w < 0.0 ? state.x : state.y);
    return uv + vec2(part.x, part.y) * way;
}
