# Design

**Discard in the shader, not draw order.** Unit and building are opaque and share the depth buffer, so another draw order changes nothing. Hiding the unit with a depth-only copy of the roof would hide the building as well.

**A variant only for units on their way out.** `discard` in the shader of all units would cost every one of them the early depth test. A unit that leaves moves to buckets of its own, with the cutting material. That keeps slots, regions, fog, animation and owner colours as they are. Only a model with several materials needs a copy of its mesh, once per model.

**Two planes.** Inside, everything above the ceiling is cut. Before the ceiling's edge, the cut follows the lower edge of the door as the camera sees it, along the line of sight. This is what drawing the door over the unit does in the original. A level cut would show that the models are hollow.

**The door's edge is a curve over time, not read from the clip.** `(time / length) ^ 1.5` stays close to the clips of both war factories. It may lag, because a part that appears late is not noticed.
