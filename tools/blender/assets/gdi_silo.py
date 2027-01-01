"""GDI Tiberium Silo (GASILO), 2x2 cells: six faceted glass tanks around a banded steel drum, a plain round lid of steel sheets,
and one thick pipe from the lid straight down to a ribbed socket at the foot of the body. Everything stands on the bare ground.

After Westwood's concept art (JAM '97), and from the original sprite the ribs in the owner's colour that run over the lid and
down between the tanks, with a lamp on their shoulders. The game camera looks along the drawing's own view: one tank straight
ahead, one on either side, the pipe to the right. The old shape, after the sprite, is nod_silo.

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
from kit import prune, solid

NAME = "gdi_silo"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_silo_art.tres"
SIZE = {"": 1536, "damaged": 1536, "glass": 512, "glass_damaged": 512, "fill": 512, "fill_damaged": 512}
VARIANTS = tuple(SIZE)
PARTS = ["drum", "lid", "rim", "rib", "collar", "hub", "edge", "pan", "pipe", "socket", "pit", "lamp", "glass", "shard", "torn", "mass", "top", "crystal", "dark", "beam"]
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
# All lamps flash together: white, blue, gone. 16 frames of two ticks.
CHASE = {"seconds": 32 / 15, "steps": 12, "row_delay": 0, "warm": (0.8, 0.8, 0.8), "pale": (0.75, 0.75, 1.0), "flare": (0.55, 0.55, 1.0), "deep": (0.3, 0.3, 1.0)}

# Everything is laid out around the drum, turned so that +X points to the right of the screen and -Y to the player.
MIDDLE, TURN = (-0.17, -0.17, 0.0), 45
TANKS = (-90, -30, 30, 90, 150, 210)  # the first is the one in front
SEEN = (0, 1, 5)  # these three face the player
POSTS = (-60, 0, 60, 120, 180, 240)  # the ribes between them
# A tank from its floor to the top edge of the glass: height, distance of the outer pane, half its width.
RINGS = ((0.12, 1.33, 0.32), (0.66, 1.62, 0.52), (1.33, 1.240, 0.398))  # the last two in proportion, see levels()
LEAN = 0.24  # the side panes come closer together towards the drum, metres per metre
DRUM = 0.93
RIM = 1.35  # radius of the lid
SOCKET = 1.92  # distance of the socket from the middle
LAMPS = ((-120, 1.470, 1.480), (-60, 1.470, 1.480), (60, 1.470, 1.480), (180, 1.470, 1.480))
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
    """Square bar, closed at both ends."""
    b.beam(tuple(p), tuple(q), wide, wide, part)


def frame(b, points, wide=0.078, part="edge"):
    """Square bar round a corner in one piece, mitred there and closed at both ends; one side of it faces along +X."""
    import numpy as np

    pts = [np.array(p, float) for p in points]
    rows = []
    for i, p in enumerate(pts):
        ways = [(c - a) / np.linalg.norm(c - a) for a, c in zip(pts, pts[1:])][max(0, i - 1) : i + 1]
        d = sum(ways) / np.linalg.norm(sum(ways))
        side = np.cross(d, (1.0, 0, 0))
        side /= np.linalg.norm(side)
        out = np.cross(side, d) / float(d @ ways[0])
        rows.append([b.bm.verts.new(p + wide / 2 * (u * side + v * out)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    with solid(b):
        for lo, hi in zip(rows, rows[1:]):
            for i in range(4):
                b.face((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]), part)
                b._seam(lo[i], hi[i])
        for row in (rows[0][::-1], rows[-1]):
            b.face(row, part)
            for i in range(4):
                b._seam(row[i], row[(i + 1) % 4])


def tank(b, i, damaged):
    """Metal parts of a tank: its foot and the bars along the edges of the glass."""
    low, wide, high = (section(z) for z, _, _ in RINGS)
    foot = section(RINGS[0][0], -0.050)
    b.prism([(x, y, 0) for x, y, _ in foot], [(x, y, RINGS[0][0] + 0.02) for x, y, _ in foot], "pan")
    burst = damaged and i == BURST

    if not burst:
        # Dark lining on the inner sides of the side panes, seen from inside only: an empty tank is dark, and through the
        # near pane one looks at the lining of the far one.
        lining = [section(z, 0.012) for z, _, _ in RINGS]
        for lo, hi in zip(lining, lining[1:]):
            for f in ((lo[0], hi[0], hi[1], lo[1]), (lo[2], hi[2], hi[3], lo[3])):
                b.face([b.bm.verts.new(p) for p in f], "pan")
    if not burst:
        for k in (1, 2):
            frame(b, [low[k], wide[k], high[k]])
        strut(b, wide[1], wide[2], 0.068)
    else:  # stumps
        mid = lambda p, q, t: [u + (v - u) * t for u, v in zip(p, q)]  # noqa: E731
        frame(b, [low[1], wide[1], mid(wide[1], high[1], 0.34)], part="beam")
        strut(b, low[2], mid(low[2], wide[2], 0.46), 0.075, "beam")
        strut(b, wide[1], mid(wide[1], wide[2], 0.24), 0.070, "beam")


FIN = ((0.88, 0.0), (1.74, 0.0), (1.74, 0.13), (1.53, 1.40), (1.42, 1.56), (0.34, 1.68), (0.34, 1.50), (1.22, 1.40), (0.88, 1.32))  # distance from the middle, height
HALF = 0.115


def post(b, broken=False, short=False):
    """Rib for +X in the owner's colour, as on the sprite: from the ground between two tanks up to the lid and over it towards the
    middle. The short one ends under the lid, below the pipe."""
    line = [(0.88, 0.0), (1.66, 0.0), (1.66, 0.13), (1.46, 1.33), (0.88, 1.33)] if short else FIN
    cut = 0.030
    if not broken:
        inner = shrink(line, cut)
        with solid(b):
            b.loft([[(r, y, max(z, 0.0)) for r, z in q] for y, q in ((-HALF, inner), (-HALF + cut, line), (HALF - cut, line), (HALF, inner))], "rib")
        return
    # Snapped in two places: a stump on the ground and a short end on the lid, both ragged and dark inside.
    front = lambda z: 1.74 + (1.53 - 1.74) * (z - 0.13) / 1.27  # noqa: E731
    torn(b, [[(0.88, y, 0), (1.74, y, 0), (1.74, y, 0.13), (front(e), y, e), (1.44, y, c), (1.18, y, a), (0.88, y, a - 0.04)]
             for y, (a, c, e) in ((-HALF, (0.62, 0.50, 0.66)), (-0.04, (0.52, 0.64, 0.55)), (0.04, (0.60, 0.46, 0.70)), (HALF, (0.48, 0.58, 0.52)))], 3)
    top = lambda r: 1.68 - (r - 0.34) / 1.08 * 0.12  # noqa: E731
    torn(b, [[(0.34, y, 1.50), (0.34, y, 1.68), (e, y, top(e)), (c, y, 1.56), (c - 0.05, y, 1.47)] for y, (c, e) in ((-HALF, (0.60, 0.66)), (-0.04, (0.55, 0.58)), (0.04, (0.63, 0.70)), (HALF, (0.54, 0.62)))], 2)


def torn(b, rows, whole):
    """Body of cross-sections side by side; the first `whole` faces of each are paint, the others torn metal."""
    rows = [[b.bm.verts.new(p) for p in row] for row in rows]
    n = len(rows[0])
    with solid(b):
        for p, q in zip(rows, rows[1:]):
            for k in range(n):
                j = (k + 1) % n
                if k == n - 1:
                    continue
                b.face((p[k], q[k], q[j], p[j]), "rib" if k < whole else "torn")
                b._seam(p[k], q[k])
        for row in (rows[0], rows[-1]):
            b.face(row, "rib")
            for p, q in zip(row, row[1:]):
                b._seam(p, q)


def fallen(b):
    """The piece out of the middle of that rib, on the ground, with its bend."""
    line = [(-0.40, 0.0), (0.10, 0.0), (0.34, -0.17), (0.42, -0.10), (0.38, 0.02), (0.20, 0.17), (0.12, 0.21), (-0.36, 0.23), (-0.31, 0.10)]
    with solid(b):
        b.loft([[(x, y, h) for x, y in q] for q, h in ((line, 0.0), (line, 2 * HALF - 0.03), (shrink(line, 0.03), 2 * HALF))], "rib")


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
                # In the ruin one can look into the drum: there the contents must not reach into it.
                lines = contents(1.18 if damaged and i not in SEEN else DRUM + 0.03 if damaged else 0.60)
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
    """A housing on the lid from which the pipe comes, its bend, and the run down into the socket."""
    b.tube([(0.0, 0, 1.545), (0.34, 0, 1.590), (0.80, 0, 1.620), (0.96, 0, 1.620)], [0.05, 0.13, 0.175, 0.175], 14, "pipe", cap=True)
    line = [(0.90, 0, 1.620), (1.34, 0, 1.620), (1.47, 0, 1.595), (1.585, 0, 1.525), (1.665, 0, 1.425), (1.705, 0, 1.31), (SOCKET - 0.02, 0, 0.05)]
    size = 0.128
    if not damaged:
        b.tube(line, size, 14, "pipe")
        b.tube([(1.20, 0, 1.620), (1.31, 0, 1.620)], size + 0.030, 14, "collar", cap=True)
        return
    # The bend is gone: one ragged end beside the lid, another on what still stands in the socket. The bend lies on the ground.
    piece(b, [(0.90, 0, 1.620), (1.27, 0, 1.620)], size, 8, (False, True))
    piece(b, [(SOCKET - 0.02, 0, 0.05), (1.800, 0.045, 0.66)], size, 9, (False, True))
    with b.at(loc=(1.72, -1.18, 0.12), rot=(0, 0, 8)):
        piece(b, [(-0.20, 0.03, 0), (-0.06, 0, 0), (0.07, 0.03, 0), (0.17, 0.11, 0)], size, 10, (True, True))


def piece(b, line, size, seed, ends):
    """Tube with torn ends, dark inside."""
    from mathutils import Vector

    rng, segs = random.Random(seed), 14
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
        b.lathe((0, 0, 0), [(DRUM, 0.0, "drum"), (DRUM, 0.40, "drum"), (0.98, 0.42, "drum"), (0.98, 0.54, "drum"), (DRUM, 0.56, "drum"), (DRUM, 0.94, "drum"), (0.98, 0.96, "drum"), (0.98, 1.08, "drum"), (DRUM, 1.10, "drum"), (DRUM, 1.35, "drum")], 32)
        for k, a in enumerate(POSTS):
            with b.at(rot=(0, 0, a)):
                post(b, damaged and k == 5, a == 0)
        b.bone = "lid"
        b.lathe((0, 0, 0), [(0.90, 1.335, "dark"), (RIM - 0.03, 1.335, "rim"), (RIM, 1.355, "rim"), (RIM, 1.445, "rim"), (RIM - 0.04, 1.475, "lid"), (0.30, 1.545, "lid")], 36)
        b.lathe((0, 0, 0), [(0.44, 1.50, "hub"), (0.44, 1.625, "hub"), (0.40, 1.665, "hub"), (0, 1.675, "hub")], 18)
        for n, (a, r, z) in enumerate(LAMPS):
            if damaged and n in DARK:
                continue
            with b.at(rot=(0, 0, a)):
                with b.at(loc=(r, 0, z), rot=(0, 55, 0)):
                    b.lathe((0, 0, 0), [(0.070, -0.03, "dark"), (0.070, 0.025, "dark"), (0.055, 0.025, "lamp"), (0.040, 0.055, "lamp"), (0.0, 0.065, "lamp")], 10)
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


def tidy(b, parts=("rim", "lid", "dark", "torn"), above=1.2):
    """Takes away small pieces of these parts that hole() left hanging in the air."""
    import bmesh

    bm, names = b.bm, {b.ids[p] for p in parts}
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
        if len(island) < 24 and min(v.co.z for v in island) > above and all(f[b.part] in names for v in island for f in v.link_faces):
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
    b.lathe((0, 0, 0), [(DRUM + 0.03, 1.335, "torn"), (0.90, 1.335, "torn"), (0.90, 0.90, "torn"), (0.0, 0.90, "torn")], 24)
    # Direction, from, to, thickness, and how far the middle of it has been bent down and aside.
    for a, lo, hi, wide, sag, aside in ((-172, 0.1, 0.92, 0.075, 0, 0), (-147, 0.1, 0.55, 0.060, 0, 0), (-126, 0.1, 0.92, 0.080, 0.10, 0.07), (-90, 0.1, 0.92, 0.065, 0, 0)):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        p, q, mid = (lo * c, lo * d, 1.27), (hi * c, hi * d, 1.31), 0.45 * lo + 0.55 * hi
        if sag:
            bent = (mid * c - aside * d, mid * d + aside * c, 1.28 - sag)
            strut(b, p, bent, wide, "beam")
            strut(b, bent, q, wide, "beam")
        else:
            strut(b, p, q, wide, "beam")
    hole(b, "rim dark lid", (1.10 * math.cos(math.radians(207)), 1.10 * math.sin(math.radians(207)), 1.43), 0.50, (0, 0, -0.050), 5, 0.13, stretch=(0.85, 1.32, 1))
    hole(b, "lid", (0.02, -0.84, 1.50), 0.25, (0, 0, -0.040), 11, 0.12, stretch=(1.15, 0.95, 1))
    tidy(b)
    for at, turn, line in (((-0.08, -0.80, 1.36), (-34, 14, 20), ((-0.15, -0.11), (0.09, -0.13), (0.13, 0.11), (0.02, 0.16), (-0.10, 0.09))),):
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
    with b.at(loc=(2.02 * math.cos(math.radians(243)), 2.02 * math.sin(math.radians(243)), 0.0), rot=(0, 0, 306)):
        fallen(b)
    # Pieces of the ring and of the glass.
    at = lambda a, r: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))  # noqa: E731
    for a, r, turn, part, size in ((191, 1.86, (10, -14, 30), "lid", 0.13), (228, 1.92, (-16, 10, 75), "rim", 0.10), (262, 1.93, (8, 12, 10), "rim", 0.09), (-50, 1.90, (12, -8, 50), "lid", 0.08)):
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
    table = {"drum": Bone((x, y, 0), late(1.76, 1.0, 5.6)), "lid": Bone((x, y, 0), late(1.76, 1.0, 5.6)),
             "socket": Bone((x + SOCKET * c, y + SOCKET * c, 0), late(0.50, 11.8, 13.6))}
    for n, i in enumerate((3, 4, 2, 5, 1, 0)):
        table[f"tank {i}"] = Bone((x, y, 0), late(1.46, 5.0 + 1.3 * n, 7.8 + 1.3 * n))

    def grow(f):
        if f < 13.4:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(0.12, 1, ramp(f, 13.4, 17.0, "smooth"))
        return (0, 0, 0), 0, (s, s, s)

    table["pipe"] = Bone((x, y, 1.56), grow)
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
    under = step(-0.10, -0.30, t.n[s, 2])
    t.ao[s] = np.maximum(t.ao[s], 0.95 * under)
    c = c * (1 + 0.70 * under)[:, None]
    t.glow[s] = (0.13 * under)[:, None] * c  # a little light of its own, else a full tank looks empty below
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


def paint_lid(t, r, a):
    """Twelve wide sheets of bare steel, close to each other in tone; every other joint lies under a rib. Round them the rim in GDI's paint."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import noise, step

    p = t.p
    s = t["lid"]
    seg = (a / 30) % 12
    m.coat(t, s, "steel", 5)
    g.bare_steel(t, s, 21, down=r[s], streak=0.30, dark=0.25)
    m.darken(t, s, 13 * (noise(p[s], 2.4, 4, 17) - 0.5))
    tone = np.array((4, -5, 2, -3, 6, -4, 3, -6, 5, -2, 1, -5), np.float32)[np.floor(seg[s]).astype(int) % 12]
    m.darken(t, s, -tone)
    off = np.abs((seg + 0.5) % 1 - 0.5) * math.radians(30) * r
    wide = step(0.024, 0.016, off[s])
    m.darken(t, s, 15 * wide + 12 * step(0.012, 0.007, off[s]))
    t.h[s] -= 0.008 * wide
    m.smudge(t, s, "mud", 0.30 * step(0.16, 0.0, RIM - r[s] + 0.14 * (noise(p[s], 5, 4, 14) - 0.5)))
    m.smudge(t, s, "soot", 0.35 * step(0.60, 0.44, r[s] + 0.16 * (noise(p[s], 6, 3, 15) - 0.5)))
    s = t["rim"]
    m.coat(t, s, "gdi_main", 4)
    s = t["hub collar"]
    m.coat(t, s, "steel_dark", 3)
    g.bare_steel(t, s, 23, streak=0.3, dark=0.3)


def drum(t):
    """The upright wall behind the tanks."""
    return t["drum"]


def paint_metal(t, variant):
    """Drum, tank feet, pipe and socket."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import mix, noise, step

    x, y, z = local(t.p).T
    # Behind the glass of an empty tank the drum has to stay dark; its two belts are lighter, to be read through the glass.
    s = t["drum"]
    m.coat(t, s, "machinery", 1)
    t.ao[s] = np.maximum(t.ao[s], 0.42)
    belt = np.maximum(step(0.075, 0.062, np.abs(z[s] - 0.48)), step(0.075, 0.062, np.abs(z[s] - 1.02)))
    m.darken(t, s, 7 * (1 - belt) - 17 * belt)
    t.ao[s] = np.maximum(t.ao[s], 0.62 * belt)
    rusty(t, s, 0.55 * step(0.56, 0.68, noise(t.p[s], (8, 8, 2.4), 4, 58)))
    m.darken(t, s, 8 * step(0.45, 0.12, z[s]))
    s = t["dark"]
    m.coat(t, s, "gap", 4)
    m.coat(t, t["pit"], "gap")
    s = t["edge"]
    m.coat(t, s, "steel", 0)
    t.ao[s] = np.maximum(t.ao[s], 0.60)
    s = t["pan"]
    m.coat(t, s, "machinery", -6)
    s = s & (t.n[:, 2] > 0.9)
    m.coat(t, s, "gap", 3)
    t.col[s] = mix(t.col[s], np.array((0.08, 0.125, 0.063), np.float32), 0.6 * step(0.40, 0.66, noise(t.p[s], 7, 3, 21)))
    s = t["pipe"]
    m.coat(t, s, "steel", 5)
    down = np.where(x[s] > 1.5, 2.8 - z[s], x[s])
    g.bare_steel(t, s, 61, down=down, streak=0.30, dark=0.35)
    m.smudge(t, s, "stain", 0.30 * step(0.56, 0.70, noise(t.p[s], (6, 6, 2.4), 4, 12)))
    m.smudge(t, s, "mud", 0.55 * step(0.62, 0.20, z[s] + 0.35 * (noise(t.p[s], 6, 4, 13) - 0.5)) * (x[s] > 1.5))
    # Socket: slots all round and a rim of bare steel, as in the drawing.
    s = t["socket"]
    m.coat(t, s, "gdi_main", 3)
    q, h = np.degrees(np.arctan2(y[s], x[s] - SOCKET)), z[s]
    slot = step(0.52, 0.44, np.abs((q / 22.5) % 1 - 0.5) * 2) * step(0.078, 0.084, h) * step(0.202, 0.196, h)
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
    m.darken(t, s, -8 + 15 * (noise(p, (5, 5, 4), 4, 51) - 0.5) + 7 * (noise(p, 30, 3, 52) - 0.5))
    m.darken(t, s, 12 * step(0.62, 0.10, z))
    m.smudge(t, s, "mud", 0.45 * step(0.17, 0.03, node + 0.16 * (noise(p, 11, 4, 53) - 0.5)))
    rusty(t, s, 0.45 * step(0.635, 0.685, noise(p, (8, 8, 6), 4, 56) + 0.065 * step(0.16, 0.03, node)))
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


def paint_ribs(t):
    """The ribs in the owner's colour: worn, with one joint at the shoulder and one half way down, dirty at the foot."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    q = local(t.p)
    s = t["rib"]
    z, r = q[s, 2], np.hypot(q[s, 0], q[s, 1])
    m.coat(t, s, "team", 15)
    m.weathered(t, s, 0.08)
    outside = r > 1.30
    m.seam(t, s, np.where(outside, z - 0.72, 9), "roof")
    m.seam(t, s, np.where(z > 1.45, r - 1.16, 9), "roof")
    # Sun-bleached and dull fields, wide and soft; runs below the shoulder.
    m.darken(t, s, 13 * (noise(t.p[s], 2.2, 4, 171) - 0.5) + 6 * (noise(t.p[s], (14, 14, 3), 4, 172) - 0.5))
    m.runs(t, s, q[s, 0] * 1.0 + q[s, 1], z, np.where(outside, 1.42 - z, 9), 0.35)
    # Mud at the foot: the paint is darkened first and then the mask ends, else a pale fringe shows.
    w = step(0.42, 0.03, z + 0.42 * (noise(t.p[s], 4.5, 5, 173) - 0.5)) * outside
    t.col[s] = mix(t.col[s], rgb(66, 54, 38), 0.90 * step(0.05, 0.75, w))
    t.team[s] *= 1 - step(0.45, 0.90, w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)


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
    g.quiet(t, t["lid rim hub collar"] & (np.abs(y) < 0.34) & (x > 0), 0.85)
    paint_metal(t, variant)
    paint_lid(t, r, a)
    paint_, team = t["rim socket"], t["rib"]
    g.hull_light(t, paint_, 0.8)
    g.hull_wear(t, paint_, 131, (0.4 + 0.6 * step(0.7, 0.1, z[paint_])).astype(np.float32), 0.7)
    m.darken(t, paint_, -8)
    m.flakes(t, paint_, "heavy", size=0.6)
    some = team.copy()  # the owner's colour is chipped only in a few places, never along a whole edge
    paint_ribs(t)
    some[team] = noise(t.p[team], 1.7, 3, 139) > 0.58
    m.flakes(t, some, k=0.4, size=0.5)
    m.chips(t, paint_ | some, size=0.55)
    g.nicks(t, paint_ | some, 151)
    m.foot(t, t["socket"], 0.0, 0.26, k=0.6)
    m.grime(t, paint_ | t["lid"], 0.30)
    m.contact(t, ~(t["lamp pan drum"]), 0.35)
    m.finish(t, ~t["lamp pan pit drum torn shard mass top crystal beam"], 0.6)
    steel = t["edge pipe lid hub collar"]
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
        rusty(t, s, 0.22 * step(0.58, 0.72, noise(t.p[s], (7, 7, 2.2), 4, 56)))
        m.darken(t, s, -9 * step(0.54, 0.66, noise(t.p[s], (12, 12, 2.5), 4, 57)))
        paint_damage(t, q)
        # Soot and the open tank take light away; the ruin as a whole is to be no darker than the old one.
        m.darken(t, t["lid rim socket pipe edge drum torn"], -4)
        ore(t)
        spilt(t)


def paint_damage(t, q):
    """Burnt and cracked round what is torn, the rest as in the whole building."""
    import materials as m
    import numpy as np
    from paint_lib import fractures, mix, noise, rgb, step
    from scipy.spatial import cKDTree

    wound = t["torn"] & (q[:, 2] > 0.25)
    d = np.minimum(cKDTree(t.p[wound][::5]).query(t.p, distance_upper_bound=0.7, workers=8)[0], 9)
    s = t["lid rim hub collar socket pipe edge"]
    m.smudge(t, s, "soot", 0.60 * step(0.11, 0.01, d[s] + 0.26 * (noise(t.p[s], 5, 4, 34) - 0.5)))
    s = t["rib"]
    # A soft veil of smoke further out keeps the owner's colour; only the burnt edge itself loses it.
    smoke = step(0.36, 0.02, d[s] + 0.22 * (noise(t.p[s], 4, 4, 36) - 0.5))
    m.darken(t, s, 20 * smoke * (0.55 + 0.9 * noise(t.p[s], 16, 3, 37)))
    w = step(0.085, 0.005, d[s] + 0.10 * (noise(t.p[s], 13, 4, 38) - 0.5))
    t.col[s] = mix(t.col[s], rgb(24, 22, 20), 0.92 * step(0.0, 0.55, w))
    t.team[s] *= 1 - step(0.55, 0.95, w)
    s = t["lid rim"]
    m.cracks(t, s, fractures(t.p[s]) * step(0.26, 0.06, d[s] + 0.36 * (noise(t.p[s], 3, 3, 35) - 0.5)))
