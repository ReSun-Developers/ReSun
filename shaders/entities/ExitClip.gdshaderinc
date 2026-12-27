// Cuts a unit off where the factory it is leaving would hide it. ExitClip.gd sets
// both values. Without them nothing is drawn.

// xy = direction in which the unit leaves (world x and z), z = distance of the
// ceiling's edge from the world origin in that direction.
instance uniform vec3 exit_edge = vec3(0.0);
// x = world height of the ceiling, y = how far the door has opened: the world height
// of its lower edge as seen against the plane that hangs down from the ceiling's edge,
// z = how much the view drops per unit of way towards that plane.
instance uniform vec3 exit_heights = vec3(-1.0e9, -1.0e9, 0.0);

bool exit_clip_hides(vec3 world) {
    float outside = dot(world.xz, exit_edge.xy) - exit_edge.z;
    if (outside < 0.0) {
        return world.y > exit_heights.x;
    }
    // Cut along the view, as if the door were in front of the unit. A level cut would
    // show the hollow inside of the model.
    return world.y - outside * exit_heights.z > exit_heights.y;
}
