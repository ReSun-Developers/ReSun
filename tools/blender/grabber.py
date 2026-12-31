"""The grabber of both refineries: two rails beside the lane under the front rim, and a clamp that runs out on them, comes
down over the harvester's container, hooks it, lifts it off the bed and brings it in.

Frame: the dock axis is the X axis of the building, +X is out; the container is built where it hangs in the bay. The rails
telescope: a fixed one, part of the building, and two stages. The clamp is not higher than the ribs of the container it holds:
its two cross beams lie in the gaps between them. Local heights of the harvester are 0.30 more than those written here.

A refinery makes one Grabber, adds PARTS to its own, calls fixed() in its body and moving() in the variant "container", takes loop()
for LOOPS, and paints with paint() and load_paint()."""
import math

import gdi_harvester as harvester

PARTS = ["rail", "clamp", "claw"]
AWAY = 2.30  # way of the container from the harvester's bed into the bay
BED = 0.30  # how much higher it stands there
MIDDLE = -0.037  # x of the clamp when the container is in the bay
LAY = (2.30, 0.75)  # the clamp is modelled this far out and up: textures are baked with everything apart
SILL = 0.21  # underside of the container: the bed of the docked harvester has all that lies lower
OPEN = 88  # degrees the hooks hang down
BEAM = (0.688, 0.772)  # the clamp's cross beams
HOOK = (0.510, 0.462)  # y, z of the hooks' hinges
SECONDS = 2.4

# Height of the load over the way it still has to go: over the bed it has to be clear of the locks (0.38), then it dips under the rim.
LOW = {"carry": ((0.0, 0.0), (0.20, 0.015), (0.54, 0.130), (0.825, 0.232), (0.86, 0.252), (0.93, 0.300), (1.0, 0.338), (1.11, 0.380), (AWAY, 0.380)),
       "reach": ((0.0, 0.0), (0.25, 0.020), (0.60, 0.160), (1.20, 0.430), (AWAY, 0.440))}
# Under a roof that leaves 1.24 free over the lane; the container hangs higher in the bay.
HIGH = {"carry": ((0.0, 0.18), (0.30, 0.19), (0.80, 0.310), (1.11, 0.380), (AWAY, 0.380)),
        "reach": ((0.0, 0.18), (0.30, 0.19), (0.80, 0.360), (1.20, 0.430), (AWAY, 0.440))}


def curve(points, x):
    """Smooth line through the points without overshoot (Fritsch and Carlson)."""
    n = len(points)
    if x <= points[0][0]:
        return points[0][1]
    if x >= points[-1][0]:
        return points[-1][1]
    d = [(points[i + 1][1] - points[i][1]) / (points[i + 1][0] - points[i][0]) for i in range(n - 1)]
    m = [0.0] + [0.0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [0.0]
    i = next(i for i in range(n - 1) if x <= points[i + 1][0])
    (x0, y0), (x1, y1) = points[i], points[i + 1]
    h, k = x1 - x0, (x - x0) / (x1 - x0)
    return (1 + 2 * k) * (1 - k) ** 2 * y0 + k * (1 - k) ** 2 * h * m[i] + k * k * (3 - 2 * k) * y1 + k * k * (k - 1) * h * m[i + 1]


def ease(t, a, b):
    k = max(0.0, min(1.0, (t - a) / (b - a)))
    return k * k * (3 - 2 * k)


class Grabber:
    def __init__(self, rail, inner, outer, ceiling, park, way=None):
        self.rail, self.inner, self.outer, self.ceiling, self.way = rail, inner, outer, ceiling, way or (HIGH if ceiling > 1.25 else LOW)
        self.park = park - MIDDLE
        self.tip = max(outer + 0.05, park + 0.20)  # front end of the stages when nothing is docked
        self.reach = max(0.0, AWAY + MIDDLE + 0.20 - self.tip)  # how far they come out

    # --- Shapes.

    def fixed(self, b):
        """The rails that belong to the building and their hangers."""
        x, long = (self.inner + self.outer) / 2, self.outer - self.inner
        for s in (-1, 1):
            b.box((x, s * 0.6025, self.rail), (long, 0.071, 0.116), "rail", floor=True)
            for k in (0.12, 0.50, 0.80):
                high = self.ceiling - self.rail - 0.055
                b.box((self.inner + long * k, s * 0.6025, self.rail + 0.055 + high / 2), (0.12, 0.060, high), "clamp")

    def moving(self, b):
        rail, frame, hook = PARTS
        for i, (y, wide, high) in enumerate(((0.595, 0.056, 0.100), (0.585, 0.042, 0.084)), 1):
            b.bone = f"stage {i}"
            front = self.tip - (0.0 if i == 2 else 0.055)
            x = (self.inner + 0.02 + front) / 2 + self.reach * i / 2
            for s in (-1, 1):
                b.box((x, s * y, self.rail), (front - self.inner - 0.02, wide, high), rail, floor=True)
                if i == 2:  # end stop
                    b.box((self.tip + self.reach - 0.02, s * 0.590, self.rail), (0.05, 0.066, 0.118), hook, floor=True, taper=0.012)
        x, up = MIDDLE + LAY[0], LAY[1]
        b.bone = "shoes"
        for s in (-1, 1):
            b.box((x, s * 0.5495, self.rail), (0.28, 0.024, 0.112), frame, floor=True)
        b.bone = "clamp"
        z0, z1 = (z + up for z in BEAM)
        for dx in (-0.2395, 0.2395):
            b.box((x + dx, 0, (z0 + z1) / 2), (0.080, 1.00, z1 - z0), frame, taper=0.012, floor=True)
            b.box((x + dx, 0, z1 + 0.001), (0.040, 0.34, 0.006), hook)
        for s in (-1, 1):
            y = s * HOOK[0]
            b.box((x, y, (z0 + z1) / 2 - 0.008), (0.84, 0.052, z1 - z0 + 0.016), frame, taper=0.010, floor=True)
            # The lift plate; the shoe guides it wherever the clamp stands.
            low, high = z0 - 0.36, max(z1, self.rail + 0.02 + up - min(h for _, h in self.way["carry"]))
            b.box((x, y, (low + high) / 2), (0.20, 0.046, high - low), rail, floor=True)
            for dx in (-0.330, 0.355):
                # Arm, wide where it hangs on the frame, with a knuckle at its hinge.
                w, z = 0.062, HOOK[1] + up
                b.prism([(x + dx - w * 0.8, y - 0.025, z - 0.03), (x + dx + w * 0.8, y - 0.025, z - 0.03), (x + dx + w * 0.8, y + 0.025, z - 0.03), (x + dx - w * 0.8, y + 0.025, z - 0.03)],
                        [(x + dx - w, y - 0.027, z0 + 0.02), (x + dx + w, y - 0.027, z0 + 0.02), (x + dx + w, y + 0.027, z0 + 0.02), (x + dx - w, y + 0.027, z0 + 0.02)], frame, floor=True)
        for s in (-1, 1):
            b.bone = "hooks right" if s < 0 else "hooks left"
            for dx in (-0.330, 0.355):
                # Built closed: a claw under the container's side beam.
                y, z = HOOK[0], HOOK[1] + up
                line = [(y + 0.036, z - 0.040), (y + 0.036, z + 0.030), (y - 0.040, z + 0.026), (y - 0.100, z + 0.026), (y - 0.100, z + 0.000), (y - 0.050, z - 0.040)]
                if s < 0:
                    line = [(-u, v) for u, v in line[::-1]]
                b.slab(line, "x", x + dx - 0.045, x + dx + 0.045, hook)
        b.bone = "load"
        self.container(b)

    def container(self, b):
        """The harvester's container without what the docked harvester keeps, standing in the bay."""
        import bmesh

        first = len(b.bm.verts)
        with b.at(loc=(3.0 - AWAY, 0, -BED), rot=(0, 0, -90)):
            harvester.container(b)
        b.bm.verts.ensure_lookup_table()
        mine = set(b.bm.verts[first:])
        gone = [f for f in b.bm.faces if f.verts[0] in mine and all(v.co.z < SILL + 0.001 for v in f.verts)]
        bmesh.ops.delete(b.bm, geom=gone, context="FACES")
        front = 3.0 - AWAY  # where the harvester's y = 0 lies
        for v in mine:
            if v.is_valid:
                v.co.z = max(v.co.z, SILL)
                # Its front frame stands behind the bulkhead of the docked harvester, not in it.
                y = v.co.x - front
                if y > -0.28 and abs(v.co.y) < 0.47:
                    v.co.x = front + (-0.32 if y < -0.27 else -0.30 if y < -0.253 else -0.25 if y < -0.08 else -0.238)
        for s in (-1, 1):  # sills, inside the bed's edge rails while it stands there
            b.box((-0.03, s * 0.41, SILL - 0.001), (0.98, 0.12, 0.040), "frame")

    # --- The clip.

    def state(self, t):
        """Way still to go and height of the clamp, how far the hooks are closed, way and height of the container, lead of the rails."""
        s = t * SECONDS
        park, reach, carry = self.park, self.way["reach"], self.way["carry"]
        run = lambda q: park + (AWAY - park) * ease(q, 0.0, 0.78)  # noqa: E731
        top = curve(carry, AWAY)
        if s < 1.20:
            x = run(s)
            z = curve(reach, x) + (BED - reach[-1][1]) * ease(s, 0.72, 0.96) + (top - BED) * ease(s, 1.08, 1.26)
        else:
            x = AWAY * (1 - ease(s, 1.20, SECONDS))
            z = curve(carry, x) - (top - BED) * (1 - ease(s, 1.08, 1.26))
        held = s >= 1.08
        return x, z, ease(s, 0.94, 1.08), (x, z) if held else (AWAY, BED), max(x, run(s + 0.10)) if s < 1.0 else x

    def dock(self, t):
        """In the very first frame the container has no size: that is how the grabber waits while nobody is docked."""
        x, z, closed, (cx, cz), lead = self.state(t)
        out = max(0.0, MIDDLE + lead + 0.20 - self.tip) - self.reach
        turn = OPEN * (1 - closed)
        clamp = (x - LAY[0], 0, z - LAY[1])
        return {"stage 1": ((out / 2, 0, 0), (0, 0, 0)), "stage 2": ((out, 0, 0), (0, 0, 0)), "shoes": ((x - LAY[0], 0, 0), (0, 0, 0)), "clamp": (clamp, (0, 0, 0)),
                "hooks left": ((0, 0, 0), (turn, 0, 0)), "hooks right": ((0, 0, 0), (-turn, 0, 0)),
                "load": ((cx, 0, cz), (0, 0, 0), (1.0 if t > 0 else 0.001,) * 3)}

    def loop(self):
        x, z = MIDDLE + LAY[0], HOOK[1] + LAY[1]
        joints = {"stage 1": (None, (0, 0, 0)), "stage 2": (None, (0, 0, 0)), "shoes": (None, (x, 0, self.rail)), "clamp": (None, (x, 0, z)),
                  "hooks left": ("clamp", (x, HOOK[0], z)), "hooks right": ("clamp", (x, -HOOK[0], z)), "load": (None, (0, 0, 0.3)),
                  harvester.LOAD_BONE: ("load", (3.0 - AWAY - 0.715, 0, harvester.CARGO[0] - BED))}  # the tiberium in it, full; the engine lets it sink
        return joints, {"dock": (SECONDS, self.dock)}, "SPECIAL"


def paint(t, frame, hook, rail=(142, 143, 150), worn=False):
    """Rails and clamp in the building's colours (0 to 255); call it in the body and in the moving variant."""
    from paint_lib import metal, mix, noise, rgb, step

    p, n = t.p, t.n
    metal(t, t["rail"], rgb(*rail), 1.0, 0.42, 0.45)
    metal(t, t["clamp"], rgb(*frame), 1.0, 0.50, 0.40)
    metal(t, t["claw"], rgb(*hook), 1.0, 0.55, 0.25)
    # A dark slot along the flanks of the rails and down the lift plates, grease where things run.
    s = t["rail"] & (abs(n[:, 1]) > 0.8)
    plate = abs(p[s, 1]) < 0.55
    across = mix(abs(p[s, 2] - p[s, 2].mean()), abs(p[s, 0] - MIDDLE - LAY[0]), plate)
    slot = step(0.026, 0.020, across) * plate
    t.col[s] *= (1 - 0.55 * slot)[:, None]
    t.h[s] -= 0.004 * slot
    s = t["rail clamp claw"]
    grime = step(0.50, 0.72, noise(p[s], (5, 14, 9), 4, 61))
    t.col[s] *= (1 - (0.55 if worn else 0.30) * grime)[:, None]
    if worn:
        rust = step(0.50, 0.64, noise(p[s], 8, 4, 62))
        t.col[s] = mix(t.col[s], rgb(92, 52, 30), 0.65 * rust)
        t.rough[s] = mix(t.rough[s], 0.9, rust)


def load_paint(t, painter=None, ring=None):
    """The container, in the frame of the harvester while its painter works. painter: function of t, GDI's harvester if left out; ring: colour
    (0 to 255) of the two couplings on the front. A Nod refinery that names neither gets Nod's harvester and steel."""
    import numpy as np

    nod = painter is None and "/nod_" in t.folder.replace("\\", "/")
    if nod:
        from nod_harvester import livery as painter
    ring = ring or ((112, 112, 114) if nod else (206, 148, 52))
    p, n = t.p, t.n
    t.p = np.stack([-p[:, 1], p[:, 0] - 3.0 + AWAY, p[:, 2] + BED], 1).astype(np.float32)
    t.n = np.stack([-n[:, 1], n[:, 0], n[:, 2]], 1)
    painter(t) if painter else harvester.paint(t, "")
    t.p, t.n = p, n
    # The front, bare when it hangs: a plate with an outline, and the two couplings that were on the bulkhead.
    from paint_lib import mix, rgb, step

    s = t["frame"] & (n[:, 0] > 0.9) & (p[:, 0] > 0.40)
    y, z = abs(p[s, 1]), p[s, 2]
    q = np.hypot(y - 0.225, z - 0.42)
    edge = np.maximum(np.maximum(y - 0.355, abs(z - 0.42) - 0.155), (y + abs(z - 0.42) - 0.45) * 0.71)
    seam = step(0.011, 0.005, abs(edge))
    t.col[s] *= (1 - 0.6 * seam)[:, None]
    t.col[s] = mix(t.col[s], rgb(*ring), step(0.066, 0.060, q))
    t.col[s] = mix(t.col[s], rgb(26, 26, 28), step(0.040, 0.034, q))
    t.h[s] += -0.004 * seam + 0.006 * step(0.066, 0.060, q) - 0.012 * step(0.040, 0.034, q)
