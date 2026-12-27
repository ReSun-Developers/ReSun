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
from gdi_component_tower import dirt, grooves, plaster, prune, solid, torn, wounds
from gdi_construction_yard import bevelled

NAME = "gdi_silo"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_silo_art.tres"
SIZE = {"": 1024, "damaged": 1024, "glass": 512, "glass_damaged": 512, "fill": 512, "fill_damaged": 512}
VARIANTS = tuple(SIZE)
PARTS = ["foot", "drum", "lid", "plate", "team", "cap", "post", "panel", "vent", "edge", "pan", "pipe", "socket", "pit", "lamp", "glass", "shard", "torn", "mass", "top", "crystal", "dark"]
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
            strut(b, at(t0), at(t1), size)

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
    bar(wide[2], high[2], *((0.86, 1),) * burst)
    bar(low[1], low[2])
    bar(wide[1], wide[2], *((0, 0.24),) * burst)
    if not burst:
        bar(high[1], high[2])
    if i in SEEN:
        for ring in (low, wide, high)[: 2 if burst else 3]:
            for u, v in ((0, 1), (3, 2)):
                bar(ring[u], ring[v], *((0, 0.40),) * (burst and ring is wide and u == 3), size=0.044)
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
    strut(b, (1.36, -0.08, 0.40), (1.27, -0.09, 0.80), 0.030)
    strut(b, (1.22, 0.07, 0.45), (1.10, 0.05, 0.73), 0.030)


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
                            (1.070, 1.340, "dark"), (1.065, 1.362, "plate"), (1.045, 1.374, "plate"), (0.845, 1.380, "plate"), (0.825, 1.368, "plate"), (0.820, 1.346, "dark"), (0.790, 1.346, "dark"), (0.780, 1.352, "lid"), (0.0, 1.366, "lid")], 36)
        # Hatch with a grille, as on the roofs of the Radar and the Barracks.
        with b.at(loc=(-0.40, 0.32, 0), rot=(0, 0, 141)):
            bevelled(b, [(-0.17, -0.13), (0.17, -0.13), (0.17, 0.13), (-0.17, 0.13)], "z", 1.34, 1.420, "plate", 0.025, 0.025)
            b.prism([(x, y, 1.41) for x, y in ((-0.115, -0.075), (0.115, -0.075), (0.115, 0.075), (-0.115, 0.075))], [(x, y, 1.424) for x, y in ((-0.115, -0.075), (0.115, -0.075), (0.115, 0.075), (-0.115, 0.075))], "vent")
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


def wreck(b):
    """Lid and ring torn open over the burst tank, two segments of the lid fallen in, rubble and Tiberium on the ground."""
    from mathutils import Vector

    b.bone = "lid"
    # What shows under the lid: a dark drum with beams across, two of them broken.
    b.lathe((0, 0, 0), [(1.0, 1.262, "torn"), (0.92, 1.262, "torn"), (0.92, 0.86, "torn"), (0.0, 0.86, "torn")], 24)
    for a, lo, hi in ((-172, 0.1, 0.94), (-150, 0.1, 0.55), (-128, 0.1, 0.94), (-104, 0.1, 0.94), (-82, 0.55, 0.94), (-60, 0.1, 0.94)):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        strut(b, (lo * c, lo * d, 1.17), (hi * c, hi * d, 1.23), 0.060)
    hole(b, "cap plate team dark lid", (1.07 * math.cos(math.radians(207)), 1.07 * math.sin(math.radians(207)), 1.29), 0.50, (0, 0, -0.045), 5, 0.15)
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
        inner, outer = section(0.40, LESS, DRUM - 0.02), section(0.24, LESS, DRUM - 0.02)
        rim = [inner[0], outer[1], outer[2], inner[3]]
        rows = [[b.bm.verts.new(p) for p in row] for row in (low, rim)]
        for u in range(3):
            b.face((rows[0][u], rows[0][u + 1], rows[1][u + 1], rows[1][u]), "mass")
            for p, q in ((rows[0][u], rows[1][u]), (rows[0][u + 1], rows[1][u + 1]), (rows[0][u], rows[0][u + 1])):
                b._seam(p, q)
        heap(b, rim, 5, 5, rng, 0.07)
        for y, x, z in ((-0.12, 1.10, 0.33), (0.10, 1.22, 0.29), (0.22, 1.05, 0.33), (-0.02, 1.36, 0.23)):
            crystal(b, Vector((x, y, z)), leaning(rng, 10, 45), rng.uniform(0.05, 0.07), rng.uniform(0.13, 0.19))
        before = len(b.bm.verts)
        b.lathe((1.53, 0.12, 0), [(0.37, 0.0, "top"), (0.31, 0.060, "top"), (0.19, 0.150, "top"), (0.08, 0.215, "top"), (0.0, 0.225, "top")], 11)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[before:]:
            far = rng.uniform(0.82, 1.10)
            v.co = Vector((1.53 + (v.co.x - 1.53) * far, 0.12 + (v.co.y - 0.12) * far * 1.1, v.co.z * rng.uniform(0.85, 1.12)))
        for x, y, z in ((1.66, 0.02, 0.09), (1.60, 0.28, 0.09), (1.76, 0.18, 0.03), (1.52, 0.10, 0.17), (1.70, -0.16, 0.02), (1.58, 0.42, 0.02), (1.84, 0.02, -0.01), (1.62, -0.34, -0.01)):
            crystal(b, Vector((x, y, z)), leaning(rng, 10, 50), rng.uniform(0.035, 0.060), rng.uniform(0.09, 0.16))
        # The bar that spanned the widest place.
        strut(b, (1.80, -0.30, 0.03), (1.86, 0.14, 0.05), 0.050)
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
# Until the game sets the level (#439) the clip runs once and stays at its end: full.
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
    from paint_lib import mix, rgb, step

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
            for n in range(9):
                turn, long = 360 / 9 * n + rng.uniform(-14, 14), rng.uniform(0.14, 0.50)
                # Each a straight line that turns once.
                start = np.radians(turn)
                joint = 0.45 * long
                jx, jy, bent = joint * np.cos(start), joint * np.sin(start), start + math.radians(rng.choice((-24, -14, 14, 24)))
                for x0, y0, a0, size in ((0, 0, start, joint), (jx, jy, bent, long - joint)):
                    ahead, aside = (u - x0) * np.cos(a0) + (v - y0) * np.sin(a0), np.abs((v - y0) * np.cos(a0) - (u - x0) * np.sin(a0))
                    crack = np.maximum(crack, step(0.008, 0.003, aside) * (ahead > 0) * (ahead < size) * on)
            crack = np.maximum(crack, step(0.045, 0.030, far) * on)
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
        t.col[:] = mix(t.col, rgb(226, 230, 240), np.maximum(crack, edge))
        dense = np.maximum(dense, np.maximum(0.62 * crack, 0.75 * edge))
    t.team[:] = 1 - np.clip(dense, 0, 1)

    def save(size, **more):
        """The usual files, then the opacity put into the alpha of the base texture."""
        from PIL import Image

        type(t).save(t, size, **more)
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


SAND = ((112, 92, 52), (168, 142, 86))  # GDI's paint on Rewire's buildings: worn mustard-sand, hue about 41 degrees


# Tones of single plates, between those of the Barracks and the War Factory.
PLATES = ((164, 136, 84), (140, 118, 74), (182, 150, 88), (124, 108, 74), (170, 132, 66), (150, 128, 82), (112, 100, 72))


def plated(t, sel, number, near, light=1.0):
    """GDI's worn plates: a tone for each, a dark joint around it, smears of soot, runs from above, chipped edges.
    number: which plate; near: metres to its border."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    c = np.array([rgb(*q) for q in PLATES], np.float32)[number.astype(int) % len(PLATES)] * light
    big, mid, fine = noise(p, 2.4, 4, 21), noise(p, 10, 3, 22), noise(p, 40, 3, 23)
    c = c * (0.80 + 0.36 * big + 0.12 * (fine - 0.5))[:, None]
    dark = rgb(56, 50, 42)
    wall = 1 - np.abs(t.n[sel, 2]) ** 2
    c = mix(c, dark, 0.55 * wall * step(0.54, 0.76, noise(p, (15, 15, 1.7), 4, 24)))
    c = mix(c, dark, 0.45 * step(0.57, 0.70, noise(p, (5, 5, 8), 4, 25)))
    c = mix(c, c * 0.34, 0.75 * step(0.55, 0.15, t.ao[sel]))
    edge = t.edge[sel]
    c = mix(c, np.minimum(c * 1.5 + 0.04, 1), 0.65 * edge * step(0.34, 0.60, mid))
    chip = step(0.78, 0.84, fine * 0.55 + 0.45 * edge) * step(0.40, 0.55, mid)
    c = mix(c, rgb(88, 84, 78), 0.8 * chip)
    joint = step(0.016, 0.007, near)
    t.col[sel] = c * (1 - 0.72 * joint)[:, None]
    t.rough[sel], t.metal[sel] = 0.70 + 0.2 * (big - 0.5), 0.4 * chip
    t.h[sel] += 0.001 * mid - 0.005 * joint - 0.001 * chip


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    if variant.startswith("glass"):
        paint_glass(t, variant)
        return
    if variant.startswith("fill"):
        ore(t)
        return
    p, n = t.p, t.n
    q = local(p)
    x, y, z = q.T
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    # The foot: dark steel with ribs all around.
    s = t["foot"]
    metal(t, s, rgb(30, 30, 34), 0.8, 0.75, 0.2)
    t.ao[s] = np.maximum(t.ao[s], 0.45)
    rib = step(0.42, 0.62, np.abs((a[s] / 4) % 1 - 0.5) * 2) * (r[s] > 1.055) * (z[s] > 0.02) * (z[s] < 0.105)
    grooves(t, s, rib, 0.72, 0.012)
    # Drum: bands of dark steel with deep joints and fine ribs; behind the glass of an empty tank it has to stay dark.
    s = t["drum"]
    metal(t, s, rgb(50, 50, 57), 0.6, 0.65, 0.25)
    t.ao[s] = np.maximum(t.ao[s], 0.35)
    t.col[s] *= (0.86 + 0.26 * step(0.3, 0.5, line(z[s], 0.052, 0.020)) * (z[s] > 0.16))[:, None]
    grooves(t, s, np.max([step(0.018, 0.009, np.abs(z[s] - h)) for h in (0.22, 0.44, 0.67, 0.90)], axis=0), 0.78, 0.010)
    grooves(t, s, step(0.010, 0.004, np.abs((a[s] / 60 + 0.5) % 1 - 0.5) * 60 * math.pi / 180 * r[s]) * (z[s] > 0.16) * (z[s] < 1.10), 0.55, 0.004)
    # Lid: twelve segments, each with a tone of its own, a bright bead along every joint.
    s = t["lid"]
    seg = ((a + 15) / 30) % 12
    tone = np.array((1.04, 0.74, 0.92, 0.68, 1.10, 0.80, 0.98, 0.66, 0.88, 1.08, 0.72, 0.94), np.float32)[np.floor(seg).astype(int) % 12]
    metal(t, s, rgb(168, 167, 174), 0.9, 0.48, 0.25)
    t.col[s] *= tone[s][:, None]
    off = np.minimum(seg % 1, 1 - seg % 1) * math.radians(30) * r
    t.col[s] = mix(t.col[s], rgb(200, 201, 210), 0.85 * step(0.018, 0.008, np.abs(off[s] - 0.022)) * (seg[s] % 1 < 0.5))
    grooves(t, s, step(0.013, 0.005, off[s]), 0.75, 0.006)
    t.col[s] = mix(t.col[s], rgb(88, 74, 50), 0.40 * step(0.54, 0.74, noise(p[s], 5, 4, 14)))
    # Around the lid a ring of sand plates, their joints between those of the segments; the hatch is one plate.
    s = t["plate"]
    ring = r[s] > 0.80
    half = (seg[s] + 0.5) % 12
    gap = np.minimum(half % 1, 1 - half % 1) * math.radians(30) * r[s]
    plated(t, s, np.where(ring, np.floor(half) * 5 + np.floor(half / 3), 2), np.where(ring, gap, 9.0), 1.04)
    bolt = np.hypot((np.minimum(half % 1, 1 - half % 1) * math.radians(30) * r[s] - 0.055), np.minimum(np.abs(r[s] - 1.015), np.abs(r[s] - 0.875)))
    grooves(t, s, ring * step(0.014, 0.008, bolt), 0.6, 0.003)
    team_paint(t, t["team"], 0.84, 0.70)
    s = t["team"]
    grooves(t, s, step(0.012, 0.005, off[s]), 0.6, 0.004)
    metal(t, t["dark"], rgb(46, 46, 52), 0.6, 0.6, 0.5)
    # Caps of the tanks: a wide middle plate and two narrow ones.
    s = t["cap"]
    i, _, side = in_tank(q[s])
    third = (side > 0.20).astype(int) - (side < -0.20)
    plated(t, s, i * 3 + third + 1, np.abs(np.abs(side) - 0.20))
    # Buttresses: two plates above each other on the slope and the sides, a panel in the owner's colour, a vent with ribs.
    s = t["post"]
    k = np.round((a[s] + 60) / 60).astype(int) % 6
    plated(t, s, k * 2 + (z[s] > 0.74), np.minimum(np.abs(z[s] - 0.74), np.abs(z[s] - 0.30)))
    s = t["panel"]
    team_paint(t, s, 0.84, 0.72)
    t.col[s] *= (1 - 0.45 * step(0.52, 0.72, noise(p[s], (11, 11, 2.2), 4, 24)))[:, None]
    s = t["vent"]
    metal(t, s, rgb(66, 66, 68), 0.6, 0.6, 0.5)
    away = np.where(z[s] > 1.40, 0.77 * x[s] - 0.63 * y[s], z[s])
    grooves(t, s, step(0.45, 0.70, np.abs((away / 0.062) % 1 - 0.5) * 2), 0.80, 0.012)
    metal(t, t["edge"], rgb(128, 129, 132), 0.6, 0.45, 0.35)
    t.ao[t["edge"]] = np.maximum(t.ao[t["edge"]], 0.75)
    metal(t, t["pan"], rgb(26, 28, 27), 0.6, 0.7, 0.3)
    s = t["pan"] & (n[:, 2] > 0.9)
    t.col[s] = mix(t.col[s], rgb(20, 32, 16), 0.6 * step(0.40, 0.66, noise(p[s], 7, 3, 21)))
    # Pipe: pale steel, brown runs under its joints.
    s = t["pipe"]
    metal(t, s, rgb(168, 167, 172), 1.0, 0.45, 0.30)
    t.col[s] = mix(t.col[s], rgb(120, 104, 78), 0.40 * step(0.50, 0.76, noise(p[s], (20, 20, 6), 4, 12)))
    # Joint halfway down the straight run.
    along = (x[s] - 1.605) * 0.235 - (z[s] - 1.090) * 0.972
    grooves(t, s, step(0.012, 0.005, np.abs(along - 0.46)) * (x[s] > 1.55) * (z[s] > 0.3), 0.6, 0.004)
    # Socket: sand paint with dark slots all around, warning stripes on its foot, a bare steel rim.
    s = t["socket"]
    plaster(t, s, SAND, 1.0, 1.0)
    sa = np.degrees(np.arctan2(y[s], x[s] - SOCKET))
    h = z[s]
    foot = h < 0.046
    stripes = np.where((((sa + 90 * h) / 15) % 1 < 0.5)[:, None], rgb(180, 142, 52), rgb(34, 32, 30)) * (0.75 + 0.4 * noise(p[s], 18, 3, 8))[:, None]
    t.col[s] = np.where(foot[:, None], stripes, t.col[s])
    slot = step(0.30, 0.36, np.abs((sa / 18) % 1 - 0.5) * 2) < 0.5
    grooves(t, s, (slot & (h > 0.080) & (h < 0.200)).astype(np.float32), 0.82, 0.014)
    rim = h > 0.222
    t.col[s] = np.where(rim[:, None], rgb(150, 151, 160) * (0.8 + 0.3 * noise(p[s], 16, 3, 5))[:, None], t.col[s])
    s = t["pit"]
    t.col[s], t.rough[s] = rgb(20, 20, 23), 0.9
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(206, 208, 226), rgb(110, 112, 150), 0.25
    s = t["shard"]
    t.col[s], t.rough[s] = rgb(168, 176, 196), 0.2
    torn(t, t["torn"])
    dirt(t, t["foot post socket"], 0.42, 0.45)
    if variant == "damaged":
        c = math.sqrt(0.5)
        spots = []
        for u, v, h, size, k in ((-0.95, -0.50, 1.29, 0.70, 0.95), (-1.20, -0.62, 0.60, 0.34, 0.8), (0.02, -0.46, 1.36, 0.46, 0.95), (1.16, 0.0, 1.37, 0.26, 0.9), (1.74, 0.04, 0.60, 0.20, 0.8), (1.60, -1.16, 0.1, 0.20, 0.3),
                                 (-0.66, -1.14, 0.55, 0.34, 0.9), (0.0, -1.30, 1.22, 0.30, 0.7), (1.0, -0.70, 1.22, 0.24, 0.5), (-0.5, -1.05, 1.27, 0.30, 0.8)):
            spots.append((MIDDLE[0] + c * (u - v), MIDDLE[1] + c * (u + v), h, size, k))
        wounds(t, t["lid plate team cap post panel socket pipe edge foot"], spots, 1.0)
        ore(t)
        t.col[t["mass top crystal"]] *= 0.86
