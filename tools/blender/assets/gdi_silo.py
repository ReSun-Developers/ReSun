"""GDI Tiberium Silo (GASILO), 2x2 cells: six faceted glass tanks around a banded steel drum, a round lid of radial
segments, and one thick pipe from the lid straight down to a ribbed socket at the foot of the body. Between the tanks stand
buttresses in GDI's worn sand paint. Everything stands on the bare ground.

After Westwood's concept art (JAM '97). The game camera looks along the drawing's own view: one tank straight ahead, one on
either side, the pipe to the right. The old shape, after the sprite, is nod_silo.

As with nod_silo the glass and what is in it are models of their own: "glass" has a transparent material, "fill" is moved by
a clip "fill" of one second that is not played but set: its position in seconds is the level, 0 empty, 1 full. The clip scales
the contents of each tank evenly about the point where its lower walls meet, up to the widest place, and then lets the surface
climb along the upper walls. So they are always just behind the glass and never leave it. See levels(). When damaged, one
tank has run out; fill_damaged leaves it away.

hole() and shrink() are also used by other buildings of this set."""
import math
import random
import sys

from buildup_poses import Bone, late, mix, ramp
from kit import bevelled, prune, solid

NAME = "gdi_silo"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_silo_art.tres"
SIZE = {"": 1536, "damaged": 1536, "glass": 512, "glass_damaged": 512, "fill": 512, "fill_damaged": 512}
VARIANTS = tuple(SIZE)
PARTS = ["foot", "drum", "lid", "plate", "team", "cap", "post", "panel", "vent", "edge", "pan", "pipe", "socket", "pit", "lamp", "glass", "shard", "torn", "mass", "top", "crystal", "dark", "beam"]
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
# All lamps flash together: white, blue, gone. 16 frames of two ticks.
CHASE = {"seconds": 32 / 15, "steps": 12, "row_delay": 0, "warm": (0.8, 0.8, 0.8), "pale": (0.75, 0.75, 1.0), "flare": (0.55, 0.55, 1.0), "deep": (0.3, 0.3, 1.0)}

# Everything is laid out around the drum, turned so that +X points to the right of the screen and -Y to the player.
MIDDLE, TURN = (-0.17, -0.17, 0.0), 45
TANKS = (-90, -30, 30, 90, 150, 210)  # the first is the one in front
SEEN = (0, 1, 5)  # these three face the player
POSTS = (-60, 0, 60, 120, 180, 240)  # the buttresses between them
# A tank from its floor to the top edge of the glass: height, distance of the outer pane, half its width.
RINGS = ((0.05, 1.36, 0.28), (0.60, 1.62, 0.50), (1.20, 1.30, 0.401))  # the last two in proportion, see levels()
LEAN = 0.24  # the side panes come closer together towards the drum, metres per metre
DRUM = 0.93
RIM = 1.17  # radius of the lid
SOCKET = 1.86  # distance of the socket from the middle
LAMPS = ((-120, 1.155, 1.300), (-60, 1.155, 1.300), (-14, 1.155, 1.300), (180, 1.155, 1.300))
DARK = (0, 3)  # those that are lost when damaged
BURST = 5  # the tank that is torn open then


def section(z, less=0.0, inner=DRUM - 0.02):
    """The walls of a tank at height z, for a tank along +X: inner and outer corners, counter-clockwise from above."""
    for (z0, r0, w0), (z1, r1, w1) in zip(RINGS, RINGS[1:]):
        if z <= z1:
            break
    t = (z - z0) / (z1 - z0)
    r, w = r0 + (r1 - r0) * t - less, w0 + (w1 - w0) * t - less
    v = w - LEAN * (r - inner)
    return [(inner, -v, z), (r, -w, z), (r, w, z), (inner, v, z)]


def shrink(line, d):
    """The outline moved inwards by d."""
    out = []
    n = len(line)
    for i in range(n):
        (x0, y0), (x, y), (x1, y1) = line[i - 1], line[i], line[(i + 1) % n]
        a, c = math.hypot(x - x0, y - y0), math.hypot(x1 - x, y1 - y)
        nx, ny = -(y - y0) / a - (y1 - y) / c, (x - x0) / a + (x1 - x) / c
        k = min(1.6, 2 / max(nx * nx + ny * ny, 1e-6))
        out.append((x + nx * k * d, y + ny * k * d))
    return out


def hole(b, parts, center, radius, inward, seed=1, fine=0.09, edge="torn", stretch=(1, 1, 1)):
    """Breaks an opening with a ragged, thick edge into every face of these parts around `center`.
    inward: where the thickness of the shell goes. Something dark has to be behind it."""
    import bmesh
    from mathutils import Vector

    bm, rng, c = b.bm, random.Random(seed), Vector(center)
    ids = {b.ids[p] for p in parts.split()}
    far = lambda p: Vector((q / s for q, s in zip(p - c, stretch))).length / radius  # noqa: E731

    def touched():
        def near(f):
            if f[b.part] not in ids:
                return False
            tri = [v.co for v in f.verts]
            from mathutils.geometry import closest_point_on_tri

            return any(far(closest_point_on_tri(c, tri[0], tri[i], tri[i + 1])) < 1.3 for i in range(1, len(tri) - 1))

        return [f for f in bm.faces if near(f)]

    bm.normal_update()
    bmesh.ops.triangulate(bm, faces=touched())
    for _ in range(7):
        long = [e for e in {e for f in touched() for e in f.edges} if e.calc_length() > fine * 1.5]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3 and f[b.part] in ids and far(f.calc_center_median()) < 3])
    wild = {}

    def ragged(p):
        d = p - c
        key = round(math.atan2(d.x + d.z * 0.7, d.y) * 3)
        return 0.78 + 0.34 * wild.setdefault(key, rng.random())

    gone = [f for f in bm.faces if f[b.part] in ids and far(f.calc_center_median()) < ragged(f.calc_center_median())]
    lost = set(gone)
    rim = [e for f in gone for e in f.edges if any(g not in lost for g in e.link_faces)]
    pairs = []
    for e in rim:
        g = next(g for g in e.link_faces if g not in lost)
        loop = next(x for x in g.loops if x.edge == e)
        pairs.append((loop.vert, loop.link_loop_next.vert, g))
        e.seam = True
    bone = {g: g[b._bone] for _, _, g in pairs} if b.bones else {}
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    down, low = Vector(inward), {}
    for v in {v for p in pairs for v in p[:2]}:
        v.co += Vector([rng.uniform(-0.16, 0.16) * fine for _ in range(3)])
        low[v] = bm.verts.new(v.co + down * rng.uniform(0.8, 1.2))
    for v0, v1, g in pairs:
        f = b.face((v1, v0, low[v0], low[v1]), edge)
        if bone:
            f[b._bone] = bone[g]
    # A fresh copy without gaps: new parts must land behind the old ones, at() and solid() count on it.
    b.bm = bm.copy()
    bm.free()
    b.part = b.bm.faces.layers.int["part"]
    if b.bones:
        b._bone = b.bm.faces.layers.int["bone"]


def strut(b, p, q, wide=0.058, part="edge"):
    """Square bar without ends."""
    import numpy as np

    p, q = np.array(p, float), np.array(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    side = np.cross((0, 0, 1.0), d)
    side = side / np.linalg.norm(side) * wide / 2
    up = np.cross(d, side)
    ring = [-side - up, side - up, side + up, -side + up]
    p, q = p - d * wide * 0.4, q + d * wide * 0.4
    lo, hi = ([b.bm.verts.new(e + r) for r in ring] for e in (p, q))
    for i in range(4):
        j = (i + 1) % 4
        b.face((lo[i], lo[j], hi[j], hi[i]), part)
        b._seam(lo[i], hi[i])


def tank(b, i, damaged):
    """Metal parts of a tank: floor, bright edges, the sloping cap under the lid."""
    low, wide, high = (section(z) for z, _, _ in RINGS)
    b.prism([(x, y, 0) for x, y, _ in low], low, "pan")
    burst = damaged and i == BURST

    def bar(p, q, *pieces, size=0.058):
        at = lambda t: [u + (v - u) * t for u, v in zip(p, q)]  # noqa: E731
        for t0, t1 in pieces or ((0, 1),):
            strut(b, at(t0), at(t1), size, "beam" if pieces else "edge")

    if not burst:
        # Dark lining on the inner sides of the side panes, seen from inside only: an empty tank is dark, and through the
        # near pane one looks at the lining of the far one.
        lining = [section(z, 0.012) for z, _, _ in RINGS]
        for lo, hi in zip(lining, lining[1:]):
            for f in ((lo[0], hi[0], hi[1], lo[1]), (lo[2], hi[2], hi[3], lo[3])):
                b.face([b.bm.verts.new(p) for p in f], "pan")
    # Of the burst tank stumps are left.
    bar(low[1], wide[1])
    bar(low[2], wide[2], *((0, 0.46),) * burst)
    bar(wide[1], high[1], *((0, 0.34),) * burst)
    if not burst:
        bar(wide[2], high[2])
    bar(low[1], low[2])
    bar(wide[1], wide[2], *((0, 0.24),) * burst)
    if not burst:
        bar(high[1], high[2])
    if i in SEEN:
        for ring in (low, wide, high)[: 2 if burst else 3]:
            for u, v in ((0, 1), (3, 2)):
                bar(ring[u], ring[v], *((0, 0.40),) * (burst and ring is wide and u == 3), size=0.044)
        # Fittings at the corners of the outer pane, where the bars meet.
        for ring, size in ((low, 0.074), (wide, 0.088)):
            for k in (1, 2):
                if burst:
                    continue
                x, y, z = ring[k]
                b.box((x - 0.006, y, z), (size, size, size), "edge", floor=True, taper=0.010)
    # Cap: from the edge of the glass up under the lid.
    z, r, w = RINGS[2]
    g, back = 0.040, DRUM - 0.03
    rows = ((r + g, w + g, z - 0.012, 0), (r + g, w + g, z + 0.030, 0), (r + g - 0.022, w + g - 0.022, z + 0.048, 0), (RIM - 0.08, w - 0.02, z + 0.105, 0))
    b.loft([[(back, -v, h), (u, -v, h), (u, v, h), (back, v, h)] for u, v, h, _ in rows], "cap")


FACE = ((1.56, 0.32), (1.15, 1.25))  # the sloping front of a buttress: distance from the middle and height, below and above
HALF = 0.150


def plates(b, at, lo, hi, part, high):
    with solid(b):
        b.loft([[at(lo + c, -w, h), at(lo + c, w, h), at(hi - c, w, h), at(hi - c, -w, h)] for w, c, h in ((0.108, 0, -0.01), (0.108, 0, high - 0.010), (0.096, 0.012, high))], part)


def post(b, broken=False):
    """Buttress for +X: a bevelled wedge from the ground up to the lid, on its slope a plate in the owner's colour over a dark
    vent with ribs."""
    (r0, z0), (r1, z1) = FACE
    d = math.hypot(r1 - r0, z1 - z0)
    ur, uz = (r1 - r0) / d, (z1 - z0) / d
    at = lambda s, y, h: (r0 + ur * s + uz * h, y, z0 + uz * s - ur * h)  # noqa: E731
    if not broken:
        bevelled(b, [(DRUM - 0.04, 0), (r0, 0), (r0, z0), (r1, z1), (DRUM - 0.04, z1)], "y", -HALF, HALF, "post", 0.030, 0.030)
        plates(b, at, 0.08, 0.50, "vent", 0.018)
        plates(b, at, 0.57, 0.92, "panel", 0.026)
        return
    # Snapped off: a stump with a jagged top, its inside dark, bars of the frame sticking out.
    tops = ((-HALF, (0.44, 0.60, 0.50, 0.70)), (-0.05, (0.56, 0.47, 0.63, 0.58)), (0.05, (0.40, 0.54, 0.43, 0.66)), (HALF, (0.50, 0.41, 0.55, 0.52)))
    rows = []
    for y, (a, c, e, g) in tops:
        slope = lambda z: r0 + ur * (z - z0) / uz  # noqa: E731
        rows.append([(DRUM - 0.04, y, 0), (r0, y, 0), (r0, y, z0), (slope(a), y, a), (1.34, y, c), (1.18, y, e), (DRUM - 0.04, y, g)])
    rows = [[b.bm.verts.new(p) for p in row] for row in rows]
    with solid(b):
        for p, q in zip(rows, rows[1:]):
            for k in range(6):
                b.face((p[k], q[k], q[k + 1], p[k + 1]), "post" if k < 3 else "torn")
                b._seam(p[k], q[k])
        for row in (rows[0], rows[-1]):
            b.face(row, "post")
            for p, q in zip(row, row[1:]):
                b._seam(p, q)
    plates(b, at, 0.03, 0.10, "vent", 0.018)
    strut(b, (1.36, -0.08, 0.40), (1.27, -0.09, 0.80), 0.030, "beam")
    strut(b, (1.22, 0.07, 0.45), (1.10, 0.05, 0.73), 0.030, "beam")


def fallen(b):
    """The upper half of that buttress, on the ground."""
    bevelled(b, [(-0.25, -HALF), (0.20, -HALF), (0.27, -0.03), (0.21, 0.04), (0.25, HALF), (-0.25, HALF)], "z", 0.0, 0.17, "post", 0.030, 0.030)
    plates(b, lambda s, y, h: (s - 0.21, y, 0.17 + h), 0.0, 0.33, "panel", 0.026)


# What is left of the panes, as (across, up) from 0 to 1, seen from outside: (tank, row, side) -> jagged pieces.
SHARDS = {
    (0, 1, 1): (((0, 0), (0.40, 0), (0.27, 0.20), (0.17, 0.13), (0.12, 0.50), (0, 0.34)), ((0.52, 0), (1, 0), (1, 0.50), (0.86, 0.30), (0.76, 0.08), (0.64, 0.17)),
                ((1, 0.66), (1, 1), (0.52, 1), (0.66, 0.80), (0.84, 0.88)), ((0, 1), (0, 0.74), (0.09, 0.82), (0.15, 1))),
    (BURST, 0, 1): (((0, 0), (0.34, 0), (0.25, 0.30), (0.16, 0.24), (0.09, 0.78), (0, 0.92)), ((0.86, 0), (1, 0), (1, 0.32))),
    (BURST, 1, 1): (),
    (BURST, 1, 0): (((0.45, 0), (1, 0), (1, 0.32), (0.80, 0.16)),),
    (BURST, 1, 2): (),
    (BURST, 0, 2): (((0, 0), (1, 0), (0.86, 0.35), (0.62, 0.22), (0.30, 0.60), (0, 0.48)),),
}
CRACKS = ((1, 0.08, 0.92), (0, 0.12, 0.34))  # tank, how far to the side on the outer pane, height


def glass(b, damaged):
    with b.at(loc=MIDDLE, rot=(0, 0, TURN)):
        for i, a in enumerate(TANKS):
            with b.at(rot=(0, 0, a)):
                rows = [section(z) for z, _, _ in RINGS]
                for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
                    for u in range(3):
                        whole = (((0, 0), (1, 0), (1, 1), (0, 1)),)
                        for line in SHARDS.get((i, k, u), whole) if damaged else whole:
                            f = []
                            for s, t in line:
                                p, q = ([v0 + (v1 - v0) * s for v0, v1 in zip(e[u], e[u + 1])] for e in (lo, hi))
                                f.append(b.bm.verts.new([v0 + (v1 - v0) * t for v0, v1 in zip(p, q)]))
                            b.face(f, "glass")
                            for p, q in zip(f, f[1:] + f[:1]):
                                b._seam(p, q)


def crystal(b, base, d, thick, long):
    side = d.orthogonal().normalized()
    other = d.cross(side)
    corner = [side * math.cos(math.tau * n / 5) + other * math.sin(math.tau * n / 5) for n in range(5)]
    low, high = [b.bm.verts.new(base + c * thick) for c in corner], [b.bm.verts.new(base + d * long * 0.55 + c * thick * 0.9) for c in corner]
    tip = b.bm.verts.new(base + d * long)
    for n in range(5):
        j = (n + 1) % 5
        b.face((low[n], low[j], high[j], high[n]), "crystal")
        b.face((high[n], high[j], tip), "crystal")
    b._seam(low[0], high[0])


def leaning(rng, least, most):
    from mathutils import Vector

    way, tilt = rng.uniform(0, math.tau), math.radians(rng.uniform(least, most))
    return Vector((math.cos(way) * math.sin(tilt), math.sin(way) * math.sin(tilt), math.cos(tilt)))


def heap(b, corners, nx, ny, rng, rough=0.03):
    """Lumpy surface over four corners: inner left, outer left, outer right, inner right."""
    grid = []
    for k in range(nx + 1):
        row = []
        for m in range(ny + 1):
            u, v = k / nx, m / ny
            w = ((1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v)
            rim = k in (0, nx) or m in (0, ny)
            p = [sum(f * c[j] for f, c in zip(w, corners)) for j in range(3)]
            row.append(b.bm.verts.new([q + (0 if rim else rng.uniform(*e)) for q, e in zip(p, ((-0.02, 0.02), (-0.03, 0.03), (-0.3 * rough, rough)))]))
        grid.append(row)
    for lo, hi in zip(grid, grid[1:]):
        for m in range(ny):
            b.face((lo[m], hi[m], hi[m + 1], lo[m + 1]), "top")
        b._seam(lo[0], hi[0])
        b._seam(lo[-1], hi[-1])
    for row in (grid[0], grid[-1]):
        for p, q in zip(row, row[1:]):
            b._seam(p, q)


LESS = 0.026  # gap between the glass and the contents


def contents(inner=0.60):
    """Outline of the contents at the floor, at the widest place and at the top, for a tank along +X. The top is the widest
    place shrunk towards the drum's axis."""
    shrunk = RINGS[2][1] / RINGS[1][1]
    low, wide = (section(z, LESS, inner) for z in (RINGS[0][0], RINGS[1][0]))
    return low, wide, [(x * shrunk, y * shrunk, RINGS[2][0]) for x, y, _ in wide]


def fill(b, damaged):
    """Tiberium in each tank, full, close behind the glass; grains and a few crystals break the surface."""
    from mathutils import Vector

    for i, a in enumerate(TANKS):
        if damaged and i == BURST:
            continue
        rng = random.Random(40 + i)
        with b.at(loc=MIDDLE, rot=(0, 0, TURN)):
            with b.at(rot=(0, 0, a)):
                b.bone = f"mass{i}"
                # In the ruin one can look into the drum: there the tanks at the back must not reach into it.
                lines = contents(1.18 if damaged and i not in SEEN else 0.60)
                rows = [[b.bm.verts.new(p) for p in row] for row in lines]
                for lo, hi in zip(rows, rows[1:]):
                    for u in range(3):
                        b.face((lo[u], lo[u + 1], hi[u + 1], hi[u]), "mass")
                        b._seam(lo[u], hi[u])
                        b._seam(lo[u + 1], hi[u + 1])
                b.bone = f"top{i}"
                heap(b, lines[2], *((5, 5) if i in SEEN else (2, 2)), rng, 0.018)
                if i in SEEN:
                    for k in range(7):
                        base = Vector((0.96 + 0.22 * rng.random(), 0.26 * (2 * (k + rng.random()) / 7 - 1), RINGS[2][0] - 0.020))
                        crystal(b, base, leaning(rng, 15, 40), rng.uniform(0.032, 0.048), rng.uniform(0.050, 0.078))


def levels():
    """Joints and clip of the contents. A level is a height: 0 the floor of the tanks, 1 their caps. At 0 all of it is below the
    floor. "mass" i scales about the point where the walls of tank i meet, "top" i holds the surface: up to the widest place it
    is folded down onto it, from there on it climbs and shrinks towards the drum's axis as the tank gets narrower."""
    (_, (x0, w0, z0), _, _), (_, (x1, w1, z1), _, _), (_, (x2, _, z2), _, _) = contents()
    w0, w1 = -w0, -w1
    down = w1 * (z1 - z0) / (w1 - w0)
    far, deep = x1 - (x1 - x0) / (z1 - z0) * down, z1 - down
    joints = {}
    for i, a in enumerate(TANKS):
        a = math.radians(a + TURN)
        joints[f"mass{i}"] = (None, (MIDDLE[0] + far * math.cos(a), MIDDLE[1] + far * math.sin(a), deep))
        joints[f"top{i}"] = (f"mass{i}", (MIDDLE[0], MIDDLE[1], z1))

    def pose(t):
        h = z0 + (z2 - z0) * t if t > 0 else z0 - 0.20
        up = max(0.0, (h - z1) / (z2 - z1))
        k = min(1.0, (h - deep) / (z1 - deep))
        s, tall = (x1 + (x2 - x1) * up) / x2, 2.0 - up
        top = ((0, 0, (z2 - z1) * (up - tall)), (0, 0, 0), (s, s, tall))
        return {n: ((0, 0, 0), (0, 0, 0), (k, k, k)) if n.startswith("mass") else top for n in joints}

    return joints, {"fill": (1.0, pose)}


def pipe(b, damaged):
    """Sleeve on the lid that grows out of its middle, the pipe, its bend and the straight run down into the socket."""
    b.tube([(0.02, 0, 1.340), (0.30, 0, 1.352), (0.64, 0, 1.364), (0.88, 0, 1.368), (0.905, 0, 1.368)], [0.02, 0.080, 0.126, 0.130, 0.106], 12, "pipe")
    line = [(0.86, 0, 1.368), (1.24, 0, 1.368), (1.37, 0, 1.346), (1.48, 0, 1.288), (1.56, 0, 1.200), (1.605, 0, 1.090), (SOCKET - 0.02, 0, 0.11)]
    size = 0.110
    if not damaged:
        b.tube([(1.13, 0, 1.368), (1.21, 0, 1.367)], size + 0.018, 12, "pipe", cap=True)
        b.tube(line, size, 12, "pipe")
        return
    # The bend is gone: one ragged end beside the lid, another on what still stands in the socket. The bend lies on the ground.
    piece(b, [(0.86, 0, 1.368), (1.16, 0, 1.368)], size, 8, (False, True))
    piece(b, [(SOCKET - 0.02, 0, 0.11), (1.735, 0.045, 0.60)], size, 9, (False, True))
    with b.at(loc=(1.60, -1.16, 0.105), rot=(0, 0, 8)):
        piece(b, [(-0.20, 0.03, 0), (-0.06, 0, 0), (0.07, 0.03, 0), (0.17, 0.11, 0)], size, 10, (True, True))


def piece(b, line, size, seed, ends):
    """Tube with torn ends, dark inside."""
    from mathutils import Vector

    rng, segs = random.Random(seed), 12
    before = len(b.bm.verts)
    b.tube(line, size, segs, "pipe")
    for end, first, (p, q) in ((0, before, line[:2][::-1]), (1, before + segs * (len(line) - 1), line[-2:])):
        if not ends[end]:
            continue
        b.bm.verts.ensure_lookup_table()
        ring, d = [b.bm.verts[first + k] for k in range(segs)], (Vector(q) - Vector(p)).normalized()
        for v in ring:
            v.co -= d * rng.choice((0, 0.02, 0.06, 0.11))
        middle = sum((v.co for v in ring), Vector()) / segs
        deep = [b.bm.verts.new(middle + (v.co - middle) * 0.80 - d * 0.16) for v in ring]
        for k in range(segs):
            j = (k + 1) % segs
            b.face((ring[k], ring[j], deep[j], deep[k]) if end else (ring[j], ring[k], deep[k], deep[j]), "torn")
        b.face(deep if end else deep[::-1], "torn")


def shape(b, variant):
    damaged = variant == "damaged"
    if variant.startswith("glass"):
        glass(b, variant == "glass_damaged")
        return
    if variant.startswith("fill"):
        fill(b, variant == "fill_damaged")
        return
    with b.at(loc=MIDDLE, rot=(0, 0, TURN)):
        b.bone = "drum"
        b.lathe((0, 0, 0), [(1.07, 0.0, "foot"), (1.07, 0.110, "foot"), (1.045, 0.135, "foot"), (DRUM, 0.135, "foot"), (DRUM, 1.10, "drum"), (1.00, 1.12, "drum"), (1.00, 1.27, "drum")], 36)
        for k, a in enumerate(POSTS):
            with b.at(rot=(0, 0, a)):
                post(b, damaged and k == 5)
        b.bone = "lid"
        b.lathe((0, 0, 0), [(1.00, 1.262, "dark"), (RIM - 0.03, 1.262, "team"), (RIM, 1.285, "team"), (RIM, 1.325, "team"), (RIM - 0.035, 1.350, "team"), (1.095, 1.352, "team"), (1.090, 1.340, "dark"),
                            (1.070, 1.340, "dark"), (1.065, 1.362, "plate"), (1.045, 1.374, "plate"), (0.845, 1.380, "plate"), (0.825, 1.368, "plate"), (0.820, 1.346, "dark"), (0.790, 1.346, "dark"), (0.780, 1.352, "lid"), (0.0, 1.366, "lid")], 24)
        for n, (a, r, z) in enumerate(LAMPS):
            if damaged and n in DARK:
                continue
            with b.at(rot=(0, 0, a)):
                with b.at(loc=(r + 0.005, 0, z - 0.003), rot=(0, 75, 0)):
                    b.lathe((0, 0, 0), [(0.042, 0.0, "dark"), (0.042, 0.020, "lamp"), (0.026, 0.044, "lamp"), (0.0, 0.050, "lamp")], 6)
        for i, a in enumerate(TANKS):
            b.bone = f"tank {i}"
            with b.at(rot=(0, 0, a)):
                tank(b, i, damaged)
        b.bone = "socket"
        b.lathe((SOCKET, 0, 0), [(0.420, 0.0, "socket"), (0.420, 0.040, "socket"), (0.390, 0.052, "socket"), (0.325, 0.225, "socket"), (0.300, 0.250, "socket"),
                                    (0.240, 0.250, "pit"), (0.215, 0.06, "pit"), (0.0, 0.06, "pit")], 24)
        b.bone = "pipe"
        pipe(b, damaged)
        if damaged:
            wreck(b)
    prune(b, ("lid",))


def scraps(b):
    """Takes away what is left of the cap of the burst tank and hangs in the air: pieces that do not reach the lid any more."""
    import bmesh

    bm, names = b.bm, {b.ids[p] for p in ("cap", "torn", "beam", "edge")}
    left, gone = set(bm.verts), []
    while left:
        todo = [left.pop()]
        island = set(todo)
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v in left:
                        left.remove(v)
                        island.add(v)
                        todo.append(v)
        near = [math.hypot(v.co.x, v.co.y) for v in island]
        turn = math.degrees(math.atan2(sum(v.co.y for v in island), sum(v.co.x for v in island))) % 360
        if min(v.co.z for v in island) > 1.0 and min(near) > 1.13 and abs(turn - TANKS[BURST]) < 32 and all(f[b.part] in names for v in island for f in v.link_faces):
            print("scrap", len(island), round(min(near), 2), round(turn))
            gone += island
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    b.bm = bm.copy()
    bm.free()
    b.part = b.bm.faces.layers.int["part"]
    if b.bones:
        b._bone = b.bm.faces.layers.int["bone"]


def wreck(b):
    """Lid and ring torn open over the burst tank, two segments of the lid fallen in, rubble and Tiberium on the ground."""
    from mathutils import Vector

    b.bone = "lid"
    # What shows under the lid: a dark drum with beams across, two of them broken.
    b.lathe((0, 0, 0), [(1.0, 1.262, "torn"), (0.92, 1.262, "torn"), (0.92, 0.86, "torn"), (0.0, 0.86, "torn")], 24)
    # Direction, from, to, thickness, and how far the middle of it has been bent down and aside.
    for a, lo, hi, wide, sag, aside in ((-172, 0.1, 0.94, 0.070, 0, 0), (-149, 0.1, 0.55, 0.050, 0, 0), (-126, 0.1, 0.94, 0.078, 0.10, 0.07), (-106, 0.1, 0.94, 0.048, 0, 0), (-80, 0.55, 0.94, 0.066, 0, 0), (-60, 0.1, 0.94, 0.056, 0.07, -0.05)):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        p, q, mid = (lo * c, lo * d, 1.17), (hi * c, hi * d, 1.23), 0.45 * lo + 0.55 * hi
        if sag:
            bent = (mid * c - aside * d, mid * d + aside * c, 1.20 - sag)
            strut(b, p, bent, wide, "beam")
            strut(b, bent, q, wide, "beam")
        else:
            strut(b, p, q, wide, "beam")
    hole(b, "cap plate team dark lid", (1.07 * math.cos(math.radians(207)), 1.07 * math.sin(math.radians(207)), 1.29), 0.50, (0, 0, -0.045), 5, 0.15)
    scraps(b)
    hole(b, "lid", (0.02, -0.46, 1.36), 0.29, (0, 0, -0.035), 11, 0.12, stretch=(1.15, 0.95, 1))
    for at, turn, line in (((-0.10, -0.50, 1.20), (-34, 14, 20), ((-0.17, -0.13), (0.10, -0.16), (0.16, 0.13), (0.02, 0.19), (-0.12, 0.10))),
                           ((0.20, -0.42, 1.16), (22, 40, -30), ((-0.12, -0.15), (0.13, -0.10), (0.09, 0.16), (-0.10, 0.12)))):
        with b.at(loc=at, rot=turn):
            b.prism([(x, y, 0) for x, y in line], [(x, y, 0.030) for x, y in line], "lid")
    b.bone = "drum"
    with b.at(rot=(0, 0, TANKS[BURST])):
        rng = random.Random(4)
        # What is left in the burst tank, and what ran out of it.
        low = section(RINGS[0][0], LESS, DRUM - 0.02)
        inner, outer = section(0.44, LESS, DRUM - 0.02), section(0.10, LESS, DRUM - 0.02)
        rim = [inner[0], outer[1], outer[2], inner[3]]
        rows = [[b.bm.verts.new(p) for p in row] for row in (low, rim)]
        for u in range(3):
            b.face((rows[0][u], rows[0][u + 1], rows[1][u + 1], rows[1][u]), "mass")
            for p, q in ((rows[0][u], rows[1][u]), (rows[0][u + 1], rows[1][u + 1]), (rows[0][u], rows[0][u + 1])):
                b._seam(p, q)
        heap(b, rim, 5, 5, rng, 0.07)
        for y, x, z in ((-0.12, 1.08, 0.30), (0.10, 1.20, 0.20), (0.22, 1.05, 0.30), (-0.02, 1.32, 0.10)):
            crystal(b, Vector((x, y, z)), leaning(rng, 15, 60), rng.uniform(0.030, 0.045), rng.uniform(0.055, 0.095))
        before = len(b.bm.verts)
        b.lathe((1.53, 0.12, 0), [(0.37, 0.0, "top"), (0.31, 0.060, "top"), (0.19, 0.150, "top"), (0.08, 0.215, "top"), (0.0, 0.225, "top")], 11)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[before:]:
            far = rng.uniform(0.82, 1.10)
            v.co = Vector((1.53 + (v.co.x - 1.53) * far, 0.12 + (v.co.y - 0.12) * far * 1.1, v.co.z * rng.uniform(0.85, 1.12)))
        for x, y, z in ((1.66, 0.02, 0.09), (1.60, 0.28, 0.09), (1.76, 0.18, 0.03), (1.52, 0.10, 0.20), (1.70, -0.16, 0.02), (1.58, 0.42, 0.02), (1.84, 0.02, -0.01), (1.62, -0.34, -0.01)):
            crystal(b, Vector((x, y, z)), leaning(rng, 20, 65), rng.uniform(0.026, 0.042), rng.uniform(0.045, 0.085))
        # The bar that spanned the widest place.
        strut(b, (1.80, -0.30, 0.03), (1.86, 0.14, 0.05), 0.050, "beam")
    with b.at(loc=(1.74 * math.cos(math.radians(247)), 1.74 * math.sin(math.radians(247)), 0.0), rot=(0, -9, 292)):
        fallen(b)
    # Pieces of the ring and of the glass.
    at = lambda a, r: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))  # noqa: E731
    for a, r, turn, part, size in ((191, 1.74, (10, -14, 30), "plate", 0.13), (228, 1.66, (-16, 10, 75), "team", 0.10), (262, 1.93, (8, 12, 10), "cap", 0.09), (-52, 1.84, (12, -8, 50), "plate", 0.08)):
        with b.at(loc=(*at(a, r), 0.025), rot=turn):
            line = ((-1, -0.6), (0.7, -0.75), (1.1, 0.1), (0.3, 0.8), (-0.8, 0.6))
            b.prism([(x * size, y * size, 0) for x, y in line], [(x * size, y * size, 0.045) for x, y in line], part)
    for a, r, size, yaw in ((203, 1.80, 0.08, 20), (232, 1.72, 0.07, 70), (268, 1.62, 0.09, 40), (278, 1.70, 0.07, 10), (287, 1.60, 0.06, 55), (256, 1.72, 0.05, 90)):
        x0, y0 = at(a, r)
        line = [(x0 + size * math.cos(math.radians(yaw + k)), y0 + size * math.sin(math.radians(yaw + k))) for k in (0, 130, 225)]
        b.prism([(x, y, 0) for x, y in line], [(x, y, 0.014) for x, y in line], "shard")


def lights(b, damaged):
    c = math.sqrt(0.5)
    for n, (a, r, z) in enumerate(LAMPS):
        if damaged and n in DARK:
            continue
        u, v = (r + 0.03) * math.cos(math.radians(a)), (r + 0.03) * math.sin(math.radians(a))
        b.glow((MIDDLE[0] + c * (u - v) + 0.045, MIDDLE[1] + c * (u + v) - 0.045, z + 0.035), (0.612, -0.612, 0.5), 0.26, 0.22, 0)


def buildup():
    """The drum rises with its lid, the tanks come up around it one by one, last socket and pipe."""
    x, y, _ = MIDDLE
    c = math.sqrt(0.5)
    table = {"drum": Bone((x, y, 0), late(1.46, 1.0, 5.6)), "lid": Bone((x, y, 0), late(1.46, 1.0, 5.6)),
             "socket": Bone((x + SOCKET * c, y + SOCKET * c, 0), late(0.50, 11.8, 13.6))}
    for n, i in enumerate((3, 4, 2, 5, 1, 0)):
        table[f"tank {i}"] = Bone((x, y, 0), late(1.34, 5.0 + 1.3 * n, 7.8 + 1.3 * n))

    def grow(f):
        if f < 13.4:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(0.12, 1, ramp(f, 13.4, 17.0, "smooth"))
        return (0, 0, 0), 0, (s, s, s)

    table["pipe"] = Bone((x, y, 1.34), grow)
    return 19, table


# --- Materials of the see-through parts, as in nod_silo.

CLEAREST, DENSEST = 0.02, 0.95  # opacity of the glass where t.team is 1 and 0


def own_exports():
    """Only inside Blender: "glass" gets a blended material whose opacity is the alpha of its base texture, and in "fill" the
    upper walls hang between two bones."""
    import asset_lib
    import rig_lib

    opaque, plain = asset_lib.final_material, rig_lib.rig

    def final_material(name, folder, strength):
        mat = opaque(name, folder, strength)
        if name.startswith(f"{NAME}_glass"):
            nt = mat.node_tree
            base = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image.name.startswith("base"))
            base.image.name = "glass_colour"  # else the previews would tint it as team colour
            base.image.alpha_mode = "STRAIGHT"
            nt.links.new(base.outputs["Alpha"], nt.nodes["Principled BSDF"].inputs["Alpha"])
            mat.surface_render_method = "BLENDED"
        return mat

    def rig(obj, order, joints, clips):
        arm = plain(obj, order, joints, clips)
        if obj.name.startswith(f"{NAME}_fill"):
            groups = obj.vertex_groups
            for v in obj.data.vertices:
                name = groups[v.groups[0].group].name
                if name.startswith("mass") and v.co.z > RINGS[1][0] + 0.01:
                    groups[name].remove([v.index])
                    groups[name.replace("mass", "top")].add([v.index], 1.0, "REPLACE")
        return arm

    asset_lib.final_material, rig_lib.rig = final_material, rig


if "bpy" in sys.modules:
    own_exports()
# They stand in the art file beside the lamps and need no power.
LOOPS = {"glass": (None, None, "ACTIVE", False), "glass_damaged": (None, None), "fill": (*levels(), "ACTIVE", False), "fill_damaged": levels()}
# The game sets the level: from empty at the first frame to full at the last one.
CLIP_DATA = {"fill": {"clip_name": "fill", "loop": False}}
NEXT_ROLE = {"fill": "FILL"}


def local(p):
    """Around the drum: to the right, away from the player, up."""
    import numpy as np

    c, x, y = math.sqrt(0.5), p[:, 0] - MIDDLE[0], p[:, 1] - MIDDLE[1]
    return np.stack([c * (x + y), c * (y - x), p[:, 2]], 1).astype(np.float32)


def in_tank(q):
    """For points around the drum: number of the tank, distance from the middle along it, and how far to its side."""
    import numpy as np

    i = np.round((np.degrees(np.arctan2(q[:, 1], q[:, 0])) - TANKS[0]) / 60).astype(int) % 6
    a = np.radians(np.array(TANKS)[i])
    return i, q[:, 0] * np.cos(a) + q[:, 1] * np.sin(a), q[:, 1] * np.cos(a) - q[:, 0] * np.sin(a)


def paint_glass(t, variant):
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    q = local(t.p)
    i, r, side = in_tank(q)
    z = q[:, 2]
    heights, _, widths = zip(*RINGS)
    outer = np.abs(side) < 0.98 * np.interp(z, heights, widths) - LEAN * 0.03
    outer = outer & (r > np.interp(z, heights, [x[1] for x in RINGS]) - 0.03)
    across = side / np.interp(z, heights, widths)
    bottom, belt, top = heights
    t.ao[:] = 1
    t.col[:] = rgb(176, 178, 204)
    dense = np.zeros(len(z))
    # On the upper outer pane two narrow curved reflections, below a short glint; else the glass is as good as invisible.
    bend = 0.16 * np.sin((z - belt) * 5.6)
    shine = np.maximum(0.62 * step(0.050, 0.030, np.abs(across + 0.56 - bend)), 0.42 * step(0.022, 0.010, np.abs(across + 0.42 - bend)))
    shine = shine * outer * step(belt + 0.06, belt + 0.18, z) * step(top - 0.02, top - 0.16, z)
    low = outer * 0.40 * step(0.040, 0.020, np.abs(across + 0.70 + 0.25 * (z - 0.40))) * step(bottom + 0.14, bottom + 0.22, z) * step(belt - 0.10, belt - 0.18, z)
    shine = np.maximum(shine, low)
    t.col[:] = mix(t.col, rgb(232, 234, 248), np.clip(shine * 1.6, 0, 1))
    dense = np.maximum(dense, shine)
    t.rough[:], t.metal[:] = 0.12, 0.0
    if variant == "glass_damaged":
        rng = random.Random(6)
        crack, edge = np.zeros(len(z)), np.zeros(len(z))
        for k, h, zz in CRACKS:
            on = (i == k) & outer & ((z > belt) == (zz > belt))
            u, v = side - h, z - zz
            far = np.hypot(u, v)
            turn = rng.uniform(0, 360)
            for n in range(6):
                # Uneven rays, each with its own strength, that fade towards their ends; some fork where they turn.
                turn, long, strong = turn + rng.uniform(32, 88), rng.choice((0.10, 0.16, 0.24, 0.38, 0.55)) * rng.uniform(0.8, 1.2), rng.uniform(0.35, 1.0)
                # Each a straight line that turns once.
                start = np.radians(turn)
                joint = 0.45 * long
                jx, jy, bent = joint * np.cos(start), joint * np.sin(start), start + math.radians(rng.choice((-24, -14, 14, 24)))
                arms = [(0, 0, start, joint), (jx, jy, bent, long - joint)]
                if n % 2:
                    arms.append((jx, jy, start + math.radians(rng.choice((-52, -38, 42, 55))), 0.5 * long))
                for x0, y0, a0, size in arms:
                    ahead, aside = (u - x0) * np.cos(a0) + (v - y0) * np.sin(a0), np.abs((v - y0) * np.cos(a0) - (u - x0) * np.sin(a0))
                    crack = np.maximum(crack, step(0.007, 0.002, aside) * (ahead > 0) * (ahead < size) * strong * step(1.05 * long, 0.25 * long, far) * on)
            crack = np.maximum(crack, 0.8 * step(0.036, 0.018, far + 0.03 * (noise(q, 40, 2, 7) - 0.5)) * on)
        # Bright rims along the breaks.
        for (k, row, u), pieces in SHARDS.items():
            lo, hi = section(RINGS[row][0]), section(RINGS[row + 1][0])
            high = np.clip((z - lo[0][2]) / (hi[0][2] - lo[0][2]), 0, 1)
            w = np.interp(z, heights, widths)
            face = outer if u == 1 else ~outer & ((side < 0) == (u == 0))
            near = np.interp(z, heights, [x[1] for x in RINGS])
            inn = section(RINGS[row][0])[0][0]
            place = side / (2 * w) + 0.5 if u == 1 else ((r - inn) / (near - inn) if u == 0 else (near - r) / (near - inn))
            wide, tall = (0.9 if u == 1 else 0.55), math.dist(lo[1], hi[1])
            on = (i == k) & face & ((z > belt) == (row == 1))
            for line in pieces:
                for (s0, t0), (s1, t1) in zip(line, line[1:] + line[:1]):
                    if (s0 == s1 and s0 in (0, 1)) or (t0 == t1 and t0 in (0, 1)):
                        continue
                    ex, ey, px, py = (s1 - s0) * wide, (t1 - t0) * tall, (place - s0) * wide, (high - t0) * tall
                    f = np.clip((px * ex + py * ey) / (ex * ex + ey * ey), 0, 1)
                    edge = np.maximum(edge, on * step(0.018, 0.007, np.hypot(px - f * ex, py - f * ey)))
        # Only here and there an edge catches the light.
        edge = edge * (0.10 + 0.26 * step(0.52, 0.64, noise(q, 6, 3, 8)))
        # Smoke and dust on the panes, thickest at the bottom of each and round the breaks.
        up = np.where(z > belt, (z - belt) / (top - belt), (z - bottom) / (belt - bottom))
        dirt = step(0.46, 0.66, 0.65 * noise(q, 4.5, 4, 9) + 0.35 * noise(q, 17, 3, 10) + 0.12 * step(0.5, 0.0, up))
        dirt = dirt * np.where(np.isin(i, (0, BURST)), 0.34, 0.20)
        t.rough[:] = mix(t.rough, np.float32(0.7), np.clip(2 * dirt, 0, 1))
        t.col[:] = mix(t.col, rgb(74, 66, 54), np.clip(1.0 * step(0.02, 0.08, dirt - dense), 0, 1))
        t.col[:] = mix(t.col, rgb(168, 172, 178), np.clip(step(0.05, 0.25, np.maximum(crack, edge)), 0, 1))
        dense = np.maximum(np.maximum(dense, dirt), np.maximum(0.42 * crack, edge))
    t.team[:] = 1 - np.clip(dense, 0, 1)

    def save(size, *more, **named):
        """The usual files, then the opacity put into the alpha of the base texture."""
        from PIL import Image

        type(t).save(t, size, *more, **named)
        path = f"{t.folder}/base.png"
        im = np.asarray(Image.open(path)).astype(np.float32)
        im[..., 3] = 255 * (CLEAREST + (DENSEST - CLEAREST) * np.clip(im[..., 3] / 127.5 - 1, 0, 1))
        Image.fromarray(np.rint(im).astype(np.uint8)).save(path, optimize=True)

    t.save = save


def tiberium(t, s):
    """Tiberium crystals: a calm dark green of one kind; light and shade come from the lamps of the scene, not from the paint."""
    from paint_lib import mix, noise, rgb

    t.col[s] = mix(rgb(52, 104, 42), rgb(92, 148, 64), noise(t.p[s], 7, 3, 9)) * (0.86 + 0.28 * noise(t.p[s], 34, 3, 10))[:, None]
    t.glow[s] = 0
    t.rough[s], t.metal[s] = 0.34, 0.0


def ore(t):
    """Tiberium, in the tanks and spilt."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p
    s = t["mass top crystal"]
    t.ao[s] = np.maximum(t.ao[s], 0.45)
    t.glow[s], t.rough[s], t.metal[s] = 0, 0.50, 0.0
    # Side: packed crystals in dark green, darker towards the floor.
    s = t["mass"]
    z = p[s, 2]
    cloud, grain, fine = noise(p[s], 4.0, 4, 3), noise(p[s], 22, 2, 4), noise(p[s], 60, 2, 5)
    c = mix(rgb(44, 90, 35), rgb(74, 128, 52), step(0.30, 0.70, cloud + 0.25 * (z - RINGS[1][0])))
    c = mix(c, rgb(28, 60, 26), 0.4 * step(0.26, 0.04, z))
    c = mix(c, rgb(104, 156, 72), 0.55 * step(0.56, 0.74, 0.6 * grain + 0.4 * fine))
    c = mix(c, rgb(20, 42, 20), 0.55 * step(0.42, 0.28, 0.6 * grain + 0.4 * fine))
    # The lower walls hang over and get little light in the game: brighter paint.
    c = c * (1 + 0.75 * step(-0.10, -0.30, t.n[s, 2]))[:, None]
    t.col[s] = c * (0.80 + 0.40 * fine)[:, None]
    # Surface: a little lighter, with dark gaps between the grains.
    s = t["top"]
    grain, fine = noise(p[s], 26, 2, 6), noise(p[s], 70, 2, 7)
    c = mix(rgb(62, 114, 46), rgb(100, 152, 66), step(0.30, 0.70, grain))
    c = mix(c, rgb(28, 58, 26), 0.75 * step(0.42, 0.26, 0.6 * grain + 0.4 * fine))
    t.col[s] = c * (0.82 + 0.34 * fine)[:, None]
    tiberium(t, t["crystal"])
    t.h[:] += 0.008 * noise(p, 26, 2, 4) * t["mass top"]


def spilt(t):
    """Tiberium in the open, on the ground and in the burst tank: loose grains with dark gaps, dirt where they meet the ground. Matt, or the
    sky lies on it as white patches."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step
    from scipy.spatial import cKDTree

    s = t["top"]
    p, z = t.p[s], t.p[s, 2]
    low, high = p.min(0) - 0.05, p.max(0) + 0.05
    seeds = np.random.default_rng(12).uniform(low, high, (int(np.prod(high - low) * 34000), 3))
    d, i = cKDTree(seeds).query(p + 0.012 * np.stack([noise(p, 40, 2, 21 + k) - 0.5 for k in range(3)], 1), k=2, workers=8)
    tone = np.random.default_rng(13).random(len(seeds)).astype(np.float32)[i[:, 0]]
    grain = step(0.001, 0.010, d[:, 1] - d[:, 0])
    c = mix(rgb(38, 76, 31), rgb(94, 142, 60), tone**1.4)
    c = mix(rgb(17, 33, 16), c, grain * step(0.30, 0.46, noise(p, 9, 3, 24) + 0.10 * tone))
    t.col[s] = c * (0.72 + 0.40 * noise(p, 5, 3, 25))[:, None]
    m.smudge(t, s, "mud", 0.80 * step(0.075, 0.010, z + 0.08 * (noise(p, 12, 4, 26) - 0.5)))
    t.h[s] = 0.012 * grain * (0.5 + tone)
    s = t["crystal"]
    n, z = t.n[s], t.p[s, 2]
    face = step(-0.7, 0.9, n @ np.array((0.45, -0.60, 0.66), np.float32))
    t.col[s] = mix(rgb(24, 52, 22), rgb(78, 120, 52), face) * (0.85 + 0.30 * noise(t.p[s], 30, 3, 27))[:, None]
    m.smudge(t, s, "mud", 0.55 * step(0.06, 0.01, z))
    s = t["mass"]
    t.col[s] *= 0.72
    s = t["mass top crystal"]
    m.retint(t, s, strong=0.92)
    t.rough[s], t.metal[s] = 0.88, 0.0


# Paint of the plates: round the lid, on the caps of the tanks, on the buttresses (below, above).
RING = (("gdi_main", 1), ("gdi_dark", 4), ("gdi_sand", 8), ("gdi_main", -2), ("gdi_light", 5), ("gdi_dark", 1), ("gdi_main", 3), ("gdi_sand", 5), ("gdi_dark", 5), ("gdi_main", 0), ("gdi_dark", 2))
STARTS = (4, 31, 62, 88, 124, 171, 199, 232, 259, 292, 331)  # where these plates begin, degrees; none is as long as the next
SEAMS = ("roof", "flap", "roof", "vehicle", "roof", "vehicle", "flap", "roof", "vehicle", "roof", "flap")
CAPS = (("gdi_light", 9), ("gdi_dark", 6), ("gdi_main", 7), ("gdi_main", 2), ("gdi_sand", 8), ("gdi_main", 7))
WEDGE = (("gdi_dark", 7), ("gdi_sand", 6))


def paint_lid(t, r, a):
    """Twelve sheets of bare steel that differ from each other; round them the ring of plates and the owner's rim."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import mix, noise, step

    p = t.p
    s = t["lid"]
    seg = ((a + 15) / 30) % 12
    m.coat(t, s, "steel", 4)
    t.metal[s] = 0.3
    g.bare_steel(t, s, 21, down=r[s], streak=0.30, dark=0.22)
    # Some sheets have a pressed rib or two, worn flat in places; the others are plain.
    which = np.floor(seg[s]).astype(int) % 12
    at = np.array((0, 0.47, 0, 0, 0.36, 0, 0.58, 0, 0, 0.42, 0, 0.55), np.float32)[which]
    rib = np.maximum(step(0.016, 0.006, np.abs(r[s] - at)), step(0.016, 0.006, np.abs(r[s] - at - 0.10))) * (at > 0) * step(0.40, 0.55, noise(p[s], 4, 3, 16))
    m.darken(t, s, 9 * rib)
    t.h[s] -= 0.004 * rib
    # Stains and scrapes in patches of their own, in place of even streaks.
    m.darken(t, s, 26 * (noise(p[s], 3.2, 5, 17) - 0.5))
    m.darken(t, s, 11 * step(0.56, 0.62, noise(p[s], 6, 4, 18)))
    tone = np.array((17, -9, 6, -19, 18, -5, 9, -23, 2, 16, -15, 7), np.float32)[np.floor(seg[s]).astype(int) % 12]
    m.darken(t, s, -tone)
    off = np.minimum(seg % 1, 1 - seg % 1) * math.radians(30) * r
    m.seam(t, s, off[s], "roof")
    t.col[s] = mix(t.col[s], m.P["steel_light"], 0.55 * step(0.016, 0.006, np.abs(off[s] - 0.032)) * (seg[s] % 1 < 0.5) * step(0.40, 0.55, noise(p[s], 6, 3, 13)))
    m.smudge(t, s, "stain", 0.20 * step(0.57, 0.70, noise(p[s], 5.0, 5, 14)))
    m.smudge(t, s, "soot", 0.45 * step(0.25, 0.08, r[s] + 0.10 * (noise(p[s], 7, 3, 15) - 0.5)))
    s = t["plate"]
    m.coat(t, s, "gdi_main", -2)
    ring = s & (r > 0.80)
    turn, joints = a % 360, np.array(STARTS, np.float32)
    k = (np.searchsorted(joints, turn) - 1) % len(joints)
    for i, (name, by) in enumerate(RING):
        m.coat(t, ring & (k == i), name, by, 3 * i)
    away = np.abs((turn[:, None] - joints[None] + 180) % 360 - 180) * math.radians(1) * r[:, None]
    strong = np.array([kind == "roof" for kind in SEAMS])
    m.settled(t, ring, away[:, strong].min(1)[ring], 0.6)
    for kind in set(SEAMS):
        m.seam(t, ring, away[:, [x == kind for x in SEAMS]].min(1)[ring], kind)
    # A few plates have a flap, two of them a vent.
    middle = joints + 0.5 * ((np.roll(joints, -1) - joints) % 360)
    along, across = ((turn - middle[k] + 180) % 360 - 180) * math.radians(1) * r, r
    for i in (2, 5, 8):
        one = ring & (k == i)
        m.hatch(t, one, along[one], across[one], (-0.12, 0.12, 0.885, 1.010), 5, 0.03, "vehicle")
    for i in (4, 9):
        one = ring & (k == i)
        m.vent(t, one, along[one], across[one], (-0.13, 0.13, 0.885, 1.010), 0.028, 0.022)
    s = t["team"]
    m.coat(t, s, "team", 17)
    m.weathered(t, s, 0.04)
    m.seam(t, s, off[s], "vehicle")


def drum(t):
    """The upright wall behind the tanks. lathe() names a face after the ring where it starts, so most of this wall is part "foot"."""
    import numpy as np

    q = local(t.p)
    return t["drum"] | (t["foot"] & (np.hypot(q[:, 0], q[:, 1]) < DRUM + 0.015) & (q[:, 2] > 0.14))


def paint_metal(t, variant):
    """Foot, drum, frames of the tanks, pipe and socket."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import mix, noise, step

    x, y, z = local(t.p).T
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    s = t["foot"]
    m.coat(t, s, "machinery", -2)
    t.ao[s] = np.maximum(t.ao[s], 0.45)
    rib = step(0.42, 0.62, np.abs((a[s] / 4) % 1 - 0.5) * 2) * (r[s] > 1.055) * (z[s] > 0.02) * (z[s] < 0.105)
    m.darken(t, s, 16 * rib)
    # Behind the glass of an empty tank the drum has to stay dark.
    s = drum(t)
    m.coat(t, s, "machinery", 2)
    t.ao[s] = np.maximum(t.ao[s], 0.42)
    # Few things, but large enough to be read through the glass: a wide upright rib, one belt with bolts, a run of rust.
    i, _, side = in_tank(local(t.p[s]))
    rib = step(0.075, 0.062, np.abs(side + 0.10))
    belt = step(0.050, 0.040, np.abs(z[s] - 0.66))
    m.darken(t, s, -21 * np.maximum(rib, belt))
    t.ao[s] = np.maximum(t.ao[s], 0.65 * np.maximum(rib, belt))  # else the glass outshines them
    t.h[s] += 0.014 * np.maximum(rib, belt)
    m.darken(t, s, 12 * np.maximum(step(0.10, 0.075, np.abs(side + 0.10)) * (1 - rib), step(0.075, 0.050, np.abs(z[s] - 0.65)) * (1 - belt)) * (1 - np.maximum(rib, belt)))
    m.darken(t, s, 19 * belt * step(0.022, 0.012, np.hypot((side / 0.13 % 1 - 0.5) * 0.13, z[s] - 0.66)))
    where = np.array((0.16, 0.22, 0.05, 0.18, 0.12, 0.20), np.float32)[i]
    run = step(0.085, 0.030, np.abs(side - where) + 0.05 * (noise(t.p[s], (9, 9, 3), 3, 58) - 0.5)) * step(1.05, 0.95, z[s]) * step(0.20, 0.62, z[s])
    rusty(t, s, 0.80 * run * (0.45 + 0.8 * noise(t.p[s], (16, 16, 4), 3, 59)))
    m.darken(t, s, 8 * step(0.45, 0.12, z[s]))
    s = t["dark"]
    m.coat(t, s, "gap", 4)
    # The grooves of the lid are caked with dirt in places, so that they do not run round as even black rings.
    m.smudge(t, s, "mud", 0.85 * step(0.42, 0.58, noise(t.p[s], 3.4, 4, 54)))
    t.h[s] += 0.006 * step(0.42, 0.58, noise(t.p[s], 3.4, 4, 54))
    m.coat(t, t["pit"], "gap")
    s = t["edge"]
    m.coat(t, s, "steel", -2)
    t.ao[s] = np.maximum(t.ao[s], 0.60)
    s = t["pan"]
    m.coat(t, s, "gap", 3)
    s = s & (t.n[:, 2] > 0.9)
    t.col[s] = mix(t.col[s], np.array((0.08, 0.125, 0.063), np.float32), 0.6 * step(0.40, 0.66, noise(t.p[s], 7, 3, 21)))
    s = t["pipe"]
    m.coat(t, s, "steel", 3)
    down = np.where(x[s] > 1.45, 2.6 - z[s], x[s])
    g.bare_steel(t, s, 61, down=down, streak=0.35, dark=0.45)
    m.smudge(t, s, "stain", 0.40 * step(0.55, 0.68, noise(t.p[s], (9, 9, 3), 4, 12)))
    along = (x[s] - 1.605) * 0.235 - (z[s] - 1.090) * 0.972
    for at in (0.02, 0.46):  # couplings of the straight run
        ring = step(0.045, 0.038, np.abs(along - at)) * (x[s] > 1.50) * (z[s] > 0.3)
        m.darken(t, s, 17 * ring)
        t.h[s] += 0.012 * ring
    ring = step(0.052, 0.046, np.abs(x[s] - 1.17)) * (z[s] > 1.2)
    m.darken(t, s, 17 * ring)
    # Socket: slots all round, warning stripes on the foot, a rim of bare steel.
    s = t["socket"]
    m.coat(t, s, "gdi_main", 2)
    q, h = np.degrees(np.arctan2(y[s], x[s] - SOCKET)), z[s]
    m.stripes(t, s, (q + 90 * h) / 30, step(0.047, 0.045, h), 1.0, 0.45)
    slot = step(0.52, 0.44, np.abs((q / 18) % 1 - 0.5) * 2) * step(0.078, 0.084, h) * step(0.202, 0.196, h)
    t.col[s] = mix(t.col[s], m.P["gap"], slot)
    t.h[s] -= 0.014 * slot
    rim = np.zeros(len(t.p), bool)
    rim[np.flatnonzero(s)[h > 0.222]] = True
    m.coat(t, rim, "steel_dark", 6)


def rusty(t, sel, w):
    """Rust on bare steel, as in gdi_refinery: brown, not the pink that thin red over grey gives in the game."""
    import materials as m
    import numpy as np
    from paint_lib import mix

    c = m.shade(np.broadcast_to(m.P["rust"], (int(sel.sum()), 3)), -3)
    t.col[sel] = mix(t.col[sel], c * np.array((0.92, 1.0, 0.72), np.float32), np.clip(w * 1.15, 0, 0.92))
    t.rough[sel] = mix(t.rough[sel], np.float32(0.88), w)
    t.metal[sel] *= 1 - np.clip(w * 1.3, 0, 1)


def paint_frames(t):
    """The white frames of the drawing, here steel that has stood outside for years: pale where it is rubbed, brown and dark at the nodes and
    towards the ground. After finish(), which would even it out."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    s = t["edge"]
    p, q = t.p[s], local(t.p[s])
    i, _, side = in_tank(q)
    z = q[:, 2]
    heights, _, widths = zip(*RINGS)
    # The nodes: corners of the outer pane, at the floor, the belt and the cap.
    corner = np.abs(np.abs(side) - np.interp(z, heights, widths))
    node = np.min([np.hypot(corner, z - h) for h in heights], axis=0)
    m.darken(t, s, -7 + 26 * (noise(p, (7, 7, 5), 4, 51) - 0.5) + 12 * (noise(p, 30, 3, 52) - 0.5))
    m.darken(t, s, 17 * step(0.62, 0.06, z))
    m.darken(t, s, 7 * step(0.54, 0.62, noise(p, (12, 12, 7), 4, 55)))
    m.smudge(t, s, "mud", 0.62 * step(0.17, 0.03, node + 0.16 * (noise(p, 11, 4, 53) - 0.5)))
    rusty(t, s, 0.62 * step(0.605, 0.655, noise(p, (11, 11, 8), 4, 56) + 0.065 * step(0.16, 0.03, node)))
    bare = step(0.55, 0.61, noise(p, (13, 13, 9), 4, 57)) * step(0.45, 0.62, z) * step(0.05, 0.10, node)
    t.col[s] = mix(t.col[s], m.P["steel_light"] * np.array((1.0, 0.985, 0.93), np.float32), 0.75 * bare)
    t.rough[s] = mix(t.rough[s] + 0.12, np.float32(0.38), bare)
    s = t["beam"]
    p = t.p[s]
    m.coat(t, s, "steel_dark", -20)
    m.darken(t, s, 22 * (noise(p, 8, 4, 61) - 0.5))
    rusty(t, s, 0.85 * step(0.45, 0.58, noise(p, 6, 4, 62)))
    m.smudge(t, s, "soot", 0.75 * step(0.52, 0.66, noise(p, 4.5, 4, 63)))
    t.col[s] = mix(t.col[s], m.P["steel_dark"], 0.7 * step(0.63, 0.68, noise(p, 12, 3, 64)))
    t.rough[s], t.metal[s] = 0.8, 0


def paint_wedges(t):
    """Buttresses and caps of the tanks in GDI's paint; on every buttress a field in the owner's colour over a dark vent."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    x, y, z = local(t.p).T
    a = np.degrees(np.arctan2(y, x))
    s = t["post"]
    for i in range(6):
        one = s & (np.round((a + 60) / 60).astype(int) % 6 == i)
        for low, (name, by) in zip((True, False), WEDGE if i % 2 else (("gdi_main", 2), ("gdi_main", 7))):
            m.coat(t, one & ((z < 0.74) == low), name, by, 5 * i + low)
    near = np.minimum(np.abs(z[s] - 0.74), np.abs(z[s] - 0.30))
    m.settled(t, s, near)
    m.seam(t, s, near)
    m.runs(t, s, x[s] + y[s], z[s], np.where(z[s] < 0.74, 0.74 - z[s], 1.24 - z[s]), 0.55)
    s = t["cap"]
    i, _, side = in_tank(local(t.p[s]))
    k = np.zeros(len(t.p), int) - 1
    k[s] = i
    for n, (name, by) in enumerate(CAPS):
        m.coat(t, k == n, name, by, 40 + n)
    m.seam(t, s, np.abs(side) - 0.20)
    s = t["panel"]
    m.coat(t, s, "team", 3)
    m.weathered(t, s, 0.12)
    s = t["vent"]
    m.coat(t, s, "machinery", 8)
    slot = step(0.40, 0.62, np.abs((z[s] / 0.075) % 1 - 0.5) * 2)
    t.col[s] = mix(t.col[s], 0.6 * m.P["gap"], slot)
    t.h[s] -= 0.014 * slot


def paint(t, variant):
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import noise, rgb, step

    if variant.startswith("glass"):
        return paint_glass(t, variant)
    if variant.startswith("fill"):
        return ore(t)
    q = local(t.p)
    x, y, z = q.T
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    # The strip below the pipe lies open for a while in the buildup: no black shadow baked into it.
    s = t["lid plate team"] & (np.abs(y) < 0.30) & (x > 0)
    t.ao[s] = np.maximum(t.ao[s], 0.85)
    paint_metal(t, variant)
    paint_lid(t, r, a)
    paint_wedges(t)
    paint_, team = t["plate post cap socket"], t["team panel"]
    top = paint_ & (t.n[:, 2] > 0.8)
    g.hull_light(t, paint_, 1.1)
    g.hull_wear(t, paint_, 131, (0.4 + 0.6 * step(0.7, 0.1, z[paint_])).astype(np.float32), 0.9)
    p = t.p[top]
    m.darken(t, top, -4 * step(0.53, 0.63, noise(p, (2.2, 2.8, 1), 5, 141)) + 8 * step(0.54, 0.64, noise(p, (3.0, 2.0, 1), 5, 142)))
    m.smudge(t, top, "gdi_brown", 0.28 * step(0.57, 0.68, noise(p, 3.6, 5, 143)))
    m.darken(t, paint_, -10)
    m.flakes(t, paint_, "heavy", size=0.6)
    some = team.copy()  # the owner's colour is chipped only in a few places, never along a whole edge
    some[team] = noise(t.p[team], 1.7, 3, 139) > 0.56
    m.flakes(t, some, k=0.4, size=0.5)
    m.chips(t, paint_ | some, size=0.55)
    g.nicks(t, paint_ | some, 151)
    m.foot(t, t["post socket foot"], 0.0, 0.30, k=0.6)
    # Dust of Tiberium where the tanks stand and where the pipe goes down: dull, and little of it.
    s = t["post socket foot"]
    w = step(0.30, 0.02, z[s] + 0.30 * (noise(t.p[s], 5, 4, 78) - 0.5)) * step(0.45, 0.60, noise(t.p[s], 14, 3, 79))
    t.col[s] = t.col[s] * (1 - 0.45 * w[:, None]) + np.array((0.24, 0.31, 0.13), np.float32) * 0.45 * w[:, None]
    m.grime(t, paint_ | t["lid"], 0.40)
    m.rubbed(t, t["foot vent"])
    m.contact(t, ~(t["lamp pan"] | drum(t)), 0.40)
    m.finish(t, ~t["lamp pan pit drum torn shard mass top crystal beam"], 0.6)
    steel = t["edge pipe lid"]
    m.retint(t, steel, strong=0.70)
    t.col[steel] *= np.array((1.015, 1.0, 0.955), np.float32)  # the light of the game is bluish: neutral there
    t.metal[steel] = 0.3
    paint_frames(t)
    t.metal[paint_ | team] = np.minimum(t.metal[paint_ | team], 0.3)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(206, 208, 226), rgb(110, 112, 150), 0.25, 0
    s = t["shard"]
    t.col[s], t.rough[s], t.metal[s] = rgb(150, 158, 176), 0.2, 0
    s = t["torn"]
    m.coat(t, s, "machinery", 0)
    rusty(t, s, 0.45 * step(0.50, 0.64, noise(t.p[s], 5, 4, 9)))
    if variant == "damaged":
        s = drum(t)  # bare where the burst tank stood: rust and runs
        m.darken(t, s, -7)
        rusty(t, s, 0.50 * step(0.52, 0.66, noise(t.p[s], (7, 7, 2.2), 4, 56)))
        m.darken(t, s, -9 * step(0.54, 0.66, noise(t.p[s], (12, 12, 2.5), 4, 57)))
        paint_damage(t, q)
        # Soot and the open tank take light away; the ruin as a whole is to be no darker than the old one.
        m.darken(t, t["lid plate cap post socket pipe edge foot drum torn"], -5)
        ore(t)
        spilt(t)


def paint_damage(t, q):
    """Burnt and cracked round what is torn, the rest as in the whole building."""
    import materials as m
    import numpy as np
    from paint_lib import fractures, noise, step
    from scipy.spatial import cKDTree

    wound = t["torn"] & (q[:, 2] > 0.25)
    d = np.minimum(cKDTree(t.p[wound][::5]).query(t.p, distance_upper_bound=0.7, workers=8)[0], 9)
    s = t["lid plate team cap post panel socket pipe edge foot vent"]
    m.smudge(t, s, "soot", 0.60 * step(0.11, 0.01, d[s] + 0.26 * (noise(t.p[s], 5, 4, 34) - 0.5)))
    s = t["lid plate team cap post panel"]
    m.cracks(t, s, fractures(t.p[s]) * step(0.30, 0.06, d[s] + 0.36 * (noise(t.p[s], 3, 3, 35) - 0.5)))
