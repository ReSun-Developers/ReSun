"""Hand of Nod, 3x2 cells: a bony black hand on the tips of its four fingers and its thumb. The wrist comes out of a
flared cuff at -X, the fingers stand at +X, the thumb at -Y.

After Westwood's fly-around (cuff, forearm, drum with its ribbed cap, armour of broken slats, square fingers with a trimmed
edge at every joint, red lamp on every knuckle, light under the palm, bundle of rods) and the sprite NAHAND (size, places
of the fingers, team colour). unit(), limb(), wound(), strip() and others are used by many other buildings as well."""
import math

import numpy as np

from buildup_poses import GONE, grow, mix, move, ramp, turn

NAME = "nod_hand_of_nod"
FOLDER, ART = "structures/nod", "structures/nod/nod_hand_of_nod_art.tres"
SIZE = 1536  # 140 texels per metre
VARIANTS = ("", "damaged")
PARTS = ["skin", "web", "bone", "black", "palm", "team", "rim", "steel", "dome", "drum", "band", "dark", "pad", "mast", "red", "lamp", "light", "torn", "groove"]
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
SHARP = 26.0

# Sections of forearm and hand from the cuff to the knuckles: x, half width, top, bottom, lean of the section
# (its top moves this far back), and how square it is.
HAND = [(-2.05, 0.98, 0.26, -0.10, 0.10, 2.0), (-1.80, 0.97, 0.48, -0.10, 0.22, 2.0), (-1.45, 0.92, 0.73, -0.10, 0.30, 2.0),
        (-1.10, 0.84, 0.93, -0.05, 0.32, 2.0), (-0.75, 0.75, 1.07, 0.05, 0.28, 2.1), (-0.40, 0.67, 1.15, 0.24, 0.18, 2.3),
        (-0.05, 0.64, 1.18, 0.40, 0.06, 2.6), (0.33, 0.68, 1.15, 0.52, 0.0, 2.9), (0.72, 0.77, 1.11, 0.60, 0.0, 3.0),
        (1.10, 0.88, 1.06, 0.64, 0.0, 2.9), (1.44, 0.97, 1.02, 0.66, 0.0, 2.8), (1.72, 1.03, 0.97, 0.67, 0.0, 2.7), (2.00, 1.06, 0.90, 0.68, 0.0, 2.6)]
SIDES = 28
WRIST = 4  # the forearm ends with this section, the armour begins
# y of the tendon at the wrist, then the joints of the finger: knuckle, bend, last joint, tip; and its half width.
FINGERS = [(-0.50, (2.02, -0.80, 0.85), (2.53, -0.93, 0.74), (2.67, -0.96, 0.38), (2.70, -0.97, 0.0), 0.162),
           (-0.12, (2.10, -0.27, 0.91), (2.66, -0.31, 0.81), (2.82, -0.31, 0.41), (2.85, -0.31, 0.0), 0.165),
           (0.18, (2.12, 0.33, 0.88), (2.71, 0.42, 0.80), (2.85, 0.45, 0.42), (2.87, 0.46, 0.0), 0.165),
           (0.47, (2.04, 0.86, 0.77), (2.62, 1.03, 0.72), (2.77, 1.10, 0.40), (2.80, 1.11, 0.0), 0.150)]
# Thumb: root in the side of the hand, knuckle, last joint, tip; and the direction across it.
THUMB = ((1.16, -0.82, 0.745), (1.29, -1.56, 0.52), (1.27, -1.675, 0.27), (1.23, -1.775, 0.0))
ACROSS = (1, 0.30, 0.12)
# Its ball, a thick muscle with the web to the first finger: middle, half width, height above and below, from inside the hand to the knuckle.
BALL = [((1.10, -0.36, 0.90), 0.74, 0.11, 0.20), (THUMB[0], 0.60, 0.13, 0.20), ((1.21, -1.15, 0.640), 0.43, 0.150, 0.205), ((1.26, -1.40, 0.565), 0.315, 0.150, 0.185), (THUMB[1], 0.265, 0.130, 0.155)]
MAST = (0.12, 0.90)
DOME = (-0.50, 0.0)
SLAB = (0.98, 2.00, 2.985)  # concrete under the hand: x of its corner behind the little finger, half width, x of the front edge
REACH = 0.44  # so much further back lies the corner behind the thumb
# Rings round the forearm, read from the sprite: half turns over its surface and the x there; both begin under the drum. At their lower end
# they leave the arm and run together into the right end of the inner lip of the cuff.
HOOPS = (((0.46, -1.08), (0.60, -1.09), (0.70, -1.01), (0.82, -0.81), (0.95, -0.56), (1.0, -0.47)),
         ((0.38, -0.56), (0.58, -0.54), (0.71, -0.54), (0.83, -0.49), (0.94, -0.38), (1.0, -0.33)))
HOOP_ENDS = (((-0.92, 0.88, 0.285), (-0.74, 0.91, 0.28), (-0.54, 0.90, 0.31), (-0.36, 0.82, 0.335), (-0.20, 0.68, 0.28)), ((-0.42, 0.74, 0.35), (-0.33, 0.78, 0.285)))
WOUND = (1.47, 0.08, 1.10)


# ---- helpers -------------------------------------------------------------------------------------------------

def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def strip(b, points, normals, widths, height, part, sink=0.03, inset=0.3, closed=False):
    """Raised bar with sloped sides that follows a surface through the points; widths one per point. closed: with an underside, where it leaves the surface."""
    points = [np.array(p, float) for p in points]
    rows = []
    for i, p in enumerate(points):
        along = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        n = unit(normals[i])
        side = unit(np.cross(n, along))
        w = (widths[i] if hasattr(widths, "__len__") else widths) / 2
        rows.append([b.bm.verts.new(q) for q in (p - side * w - n * sink, p - side * w * (1 - inset * 0.35) + n * height * 0.6,
                                                 p - side * w * (1 - inset) + n * height, p + side * w * (1 - inset) + n * height,
                                                 p + side * w * (1 - inset * 0.35) + n * height * 0.6, p + side * w - n * sink)])
    for lo, hi in zip(rows, rows[1:]):
        for k in range(5):
            b.face((lo[k + 1], lo[k], hi[k], hi[k + 1]), part)
        if closed:
            b.face((lo[0], lo[5], hi[5], hi[0]), part)
    b.face(rows[0], part)
    b.face(rows[-1][::-1], part)
    for end in (rows[0], rows[-1]):
        for k in range(5):
            b._seam(end[k], end[k + 1])


def oval(center, along, side, wide, deep, sides=10, flat=3.0):
    """Outline across a limb that runs `along`; counter-clockwise seen from its far end."""
    along, side = unit(along), np.array(side, float)
    side = unit(side - along * np.dot(side, along))
    up = np.cross(along, side)
    out = []
    for i in range(sides):
        a = math.tau * (i + 0.5) / sides - math.pi / 2
        c, s = math.cos(a), math.sin(a)
        r = (abs(c) ** flat + abs(s) ** flat) ** (-1 / flat)
        out.append(tuple(np.array(center) + side * wide * r * c + up * deep * r * s))
    return out


def limb(b, a, z, bands, side=(0, 1, 0), sides=10, flat=3.0, cap=True):
    """Segment from a to z. bands: (share of the way, half width, half depth, part of the layer that starts here)."""
    a, z = np.array(a, float), np.array(z, float)
    rings = [oval(a + (z - a) * t, z - a, side, w, d, sides, flat) for t, w, d, _ in bands]
    b.loft(rings, [p for *_, p in bands[:-1]], cap=cap)


def ball(b, center, r, part, segs=10):
    b.lathe(center, [(0, -r, part), (r * 0.7, -r * 0.7, part), (r, 0, part), (r * 0.7, r * 0.7, part), (0, r, part)], segs)


def wound(b, center, radius, depth, parts, seed=1, away=None, squash=(1, 1, 1), cuts=2, facing=False):
    """Tears a hole into the faces (of these parts) around center. Below it lies a dark, crumpled lining, `depth`
    deep against the mean normal or along `away`; the edge is jagged. With facing, only faces that look
    against `away` tear, so that a thin body keeps its other side."""
    import bmesh
    from mathutils import Vector

    rng = np.random.default_rng(seed)
    wanted = {b.ids[p] for p in parts}
    c, k = np.array(center, float), np.array(squash, float)

    def dist(co):
        return float(np.linalg.norm((np.array(co) - c) / k)) / radius

    def near(limit):
        return [f for f in b.bm.faces if f[b.part] in wanted and min(dist(f.calc_center_median()), min(dist(v.co) for v in f.verts)) < limit]

    for _ in range(cuts):
        faces = [f for f in near(1.25) if f.calc_area() > (radius * 0.28) ** 2]
        edges = {e for f in faces for e in f.edges if e.calc_length() > radius * 0.3}
        if edges:
            bmesh.ops.subdivide_edges(b.bm, edges=list(edges), cuts=1, use_grid_fill=True)
        big = [f for f in near(1.25) if len(f.verts) > 3]
        bmesh.ops.triangulate(b.bm, faces=big)
    hole = []
    for f in near(1.3):
        f.normal_update()
        if facing and f.normal.dot(Vector(away)) > -0.05:
            continue
        if dist(f.calc_center_median()) < 0.72 + 0.5 * rng.random():
            hole.append(f)
    # No single teeth: a triangle with two sides on the hole goes as well.
    for _ in range(3):
        inside = set(hole)
        teeth = {f for h in hole for e in h.edges for f in e.link_faces if f not in inside and f[b.part] in wanted and not (facing and f.normal.dot(Vector(away)) > -0.05)
                 and sum(any(g in inside for g in e2.link_faces) for e2 in f.edges) > 1}
        hole += sorted(teeth, key=lambda f: tuple(f.calc_center_median()))
    if not hole:
        raise ValueError("wound() hit nothing")
    for f in hole:
        f.normal_update()
    n = Vector(away) if away else -sum((f.normal for f in hole), Vector())
    n.normalize()
    inside = set(hole)
    border = [e for e in dict.fromkeys(e for f in hole for e in f.edges) if sum(f in inside for f in e.link_faces) == 1]
    rim = {v for e in border for v in e.verts}
    for v in sorted(rim, key=lambda v: tuple(v.co)):
        reach = min(e.calc_length() for e in v.link_edges) * 0.45
        shift = Vector((rng.random(3) - 0.5) * 2 * reach)
        v.co += shift - n * shift.dot(n)
    deep = {}
    for v in dict.fromkeys(v for f in hole for v in f.verts):
        d = min(1.0, dist(v.co))
        spread = Vector((v.co - Vector(center)))
        sag = 1.0 if v not in rim else 0.45
        deep[v] = b.bm.verts.new(v.co + n * depth * sag * (0.75 + 0.5 * rng.random()) - spread * (0.05 if v in rim else 0.0) * d)
    # The torn skin has a back as well: the game doesn't draw faces seen from behind.
    under = {v: b.bm.verts.new(deep[v].co + n * 0.006) for v in deep}
    for f in hole:
        b.face([deep[v] for v in f.verts], "torn")
        b.face([under[v] for v in reversed(f.verts)], "torn")
    for e in border:
        inner = next(f for f in e.link_faces if f in inside)
        loop = next(l for l in inner.loops if l.edge is e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((p, q, deep[q], deep[p]), "torn")
        out = (q.co - p.co).cross(deep[q].co - q.co)
        out = out.normalized() * 0.006 if out.length > 1e-9 else out
        b.face([b.bm.verts.new(c) for c in (deep[p].co - out, deep[q].co - out, q.co - out, p.co - out)], "torn")
        e.seam = True
        b._seam(deep[p], deep[q])
    bmesh.ops.delete(b.bm, geom=hole, context="FACES_ONLY")


def rubble(b, spots, seed=3):
    """Broken pieces on the ground: (x, y, size, part)."""
    rng = np.random.default_rng(seed)
    for x, y, s, part in spots:
        h = s * (0.35 + 0.3 * rng.random())
        base = [(x + s * 0.5 * math.cos(a) * r, y + s * 0.5 * math.sin(a) * r) for a, r in
                ((math.tau * (i + 0.5 * rng.random()) / 5, 0.75 + 0.4 * rng.random()) for i in range(5))]
        dx, dy = (rng.random(2) - 0.5) * s * 0.3
        b.prism([(u, v, 0.0) for u, v in base], [(x + (u - x) * 0.6 + dx, y + (v - y) * 0.6 + dy, h * (0.7 + 0.6 * rng.random())) for u, v in base], part)


# ---- hand ----------------------------------------------------------------------------------------------------

def section(x):
    return [float(np.interp(x, [s[0] for s in HAND], [s[k] for s in HAND])) for k in range(1, 6)]


def bump(x, y):
    """The knuckles and the tendons swell the back of the hand."""
    ridge = sum(math.exp(-(((y - np.interp(x, (0, f[1][0]), (f[0], f[1][1]))) / 0.17) ** 2)) for f in FINGERS)
    return (0.015 + 0.055 * max(0.0, min(1.0, (x - 0.9) / 0.9))) * ridge * max(0.0, min(1.0, (x + 0.1) / 0.5))


def skin(x, angle):
    """Point of the hand's surface; angle 0 at the bottom, half a turn at the top, over -Y first."""
    hw, top, low, lean, n = section(x)
    s, c = -math.sin(angle), -math.cos(angle)
    r = (abs(s) ** n + abs(c) ** n) ** (-1 / n)
    y, v = hw * r * s, r * c
    mid = low + (top - low) * 0.45
    z = mid + (v * (top - mid) if v > 0 else v * (mid - low))
    if v > 0:
        z += bump(x, y) * min(1.0, v * 1.5)
    return np.array((x - lean * v, y, z))


def on_top(x, y):
    """The same surface above (x, y), and its normal."""
    def point(u, w):
        lo, hi = math.pi * 0.5, math.pi * 1.5
        for _ in range(30):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if skin(u, m)[1] < w else (lo, m)
        return skin(u, lo)

    p, e = point(x, y), 0.03
    return p, unit(np.cross(point(x + e, y) - p, point(x, y + e) - p))


def offset(line, d):
    """Moves a closed outline inwards; d one per point."""
    out, n = [], len(line)
    for i, p in enumerate(line):
        a, c = unit(np.subtract(p, line[i - 1])), unit(np.subtract(line[(i + 1) % n], p))
        m = unit(a + c)
        k = d[i] / max(0.6, float(np.dot(m, a)))
        out.append((p[0] - m[1] * k, p[1] + m[0] * k))
    return out


# Outer edge of the cuff on the ground, from the corner to the wrist; the far corner is cut back, as in the sprite.
NEAR = [(-2.60, 1.97), (-2.42, 1.90), (-2.08, 1.81), (-1.68, 1.73), (-1.14, 1.61), (-0.72, 1.45), (-0.32, 1.13), (0.00, 0.67), (0.24, 0.20)]
FAR = [(-2.26, 1.97), (-2.15, 1.86), (-1.95, 1.74), (-1.62, 1.66), (-1.14, 1.54), (-0.72, 1.38), (-0.32, 1.09), (0.00, 0.67), (0.24, 0.20)]
BACK = [(-2.47, 1.42), (-2.57, 0.80), (-2.62, 0.15), (-2.635, -0.45), (-2.635, -1.05), (-2.625, -1.55)]


def lift(x, y):
    """The cuff flares up towards its back edge."""
    s = min(1.0, max(0.0, (0.2 - x) / 2.8))
    return 0.13 + 0.17 * s ** 2


def cuff(b):
    front = NEAR[-1][0]

    def ring(d, back, z):
        # The outline moves in by d at the sides and by `back` behind.
        out, corner = [], {}
        for line, sign in ((NEAR, -1), (FAR, 1)):
            xs, ws = [x for x, _ in line], [w for _, w in line]
            long, row = front - xs[0], []
            for x, w in line:
                x1 = front - d + (x - front) * (long - back - d) / long
                row.append((x1, sign * max(0.10, float(np.interp(x1, xs, ws)) - d)))
            corner[sign] = abs(row[0][1]) / ws[0]
            out += row if sign < 0 else row[::-1]
        out += [(x + back, y * corner[1 if y > 0 else -1]) for x, y in BACK]
        return [(x, y, z(x, y)) for x, y in out]

    # Two shells, one inside the other, each with a broad lip in the owner's colour round its edge and a black groove between them.
    # The camera of the game looks over the outer lip at the outer side of the inner one: that is black as well, or the groove does not show.
    b.loft([ring(0.02, 0.02, lambda x, y: 0.0), ring(0.0, 0.0, lambda x, y: min(0.08, lift(x, y) * 0.5)), ring(0.012, 0.012, lambda x, y: min(0.08, lift(x, y) * 0.5) + 0.012), ring(0.03, 0.04, lift),
            ring(0.130, 0.27, lambda x, y: lift(x, y) + 0.040), ring(0.145, 0.30, lambda x, y: lift(x, y) - 0.05), ring(0.32, 0.46, lambda x, y: lift(x, y) - 0.06)],
           ["groove", "rim", "rim", "rim", "groove", "groove"], cap=False, floor=False)
    b.bone = "cuff inside"
    b.loft([ring(0.245, 0.345, lambda x, y: lift(x, y) - 0.08), ring(0.235, 0.33, lambda x, y: lift(x, y) + 0.105), ring(0.225, 0.325, lambda x, y: lift(x, y) + 0.115), ring(0.245, 0.37, lambda x, y: lift(x, y) + 0.150),
            ring(0.385, 0.66, lambda x, y: lift(x, y) + 0.190), ring(0.41, 0.70, lambda x, y: lift(x, y) + 0.07), ring(0.64, 0.98, lambda x, y: lift(x, y) + 0.03)],
           ["groove", "rim", "rim", "rim", "black", "black"], top="black", floor=False)


def block(center, along, side, wide, up, down, cut=0.25):
    """Square outline with cut corners across a limb that runs `along`; counter-clockwise seen from its far end."""
    along, side = unit(along), np.array(side, float)
    side = unit(side - along * np.dot(side, along))
    top = np.cross(along, side)
    c = min(wide, up, down) * cut
    line = ((-wide + c, -down), (wide - c, -down), (wide, -down + c), (wide, up - c), (wide - c, up), (-wide + c, up), (-wide, up - c), (-wide, -down + c))
    return [tuple(np.array(center) + side * u + top * v) for u, v in line]


def broken(ring, along, seed, reach=0.10):
    """Rings that go on where a limb is torn off: a ragged edge, and behind it a dark hollow."""
    rng, along, mid = np.random.default_rng(seed), unit(along), np.mean(ring, axis=0)
    teeth = reach * rng.permutation(np.linspace(0, 1, len(ring)))
    edge = [np.array(p) + along * k for p, k in zip(ring, teeth)]
    inner = [mid + (p - mid - along * k) * 0.72 + along * k * 0.8 for p, k in zip(edge, teeth)]
    hollow = [mid + (np.array(p) - mid) * 0.60 - along * 0.10 for p in ring]
    return [[tuple(p) for p in line] for line in (edge, inner, hollow)]


def bone(b, a, z, bands, side, cut=0.25, torn_=None):
    """Angular piece of a finger. bands: (share of the way, half width, height above and below the line, part). torn_: seed of a torn end."""
    a, z = np.array(a, float), np.array(z, float)
    rings, parts = [block(a + (z - a) * t, z - a, side, w, u, d, cut) for t, w, u, d, _ in bands], [p for *_, p in bands[:-1]]
    if torn_ is None:
        b.loft(rings, parts, top="dark")
    else:
        b.loft(rings + broken(rings[-1], z - a, torn_), parts + [bands[-1][-1], "torn", "torn"], top="torn")


def finger(b, i, damaged):
    _, p0, p1, p2, p3, w = FINGERS[i]
    p0, p1, p2, p3 = (np.array(p) for p in (p0, p1, p2, p3))
    side = unit(np.cross((0, 0, 1), p3 - p0))
    # Plate from the knuckle to the bend, its edge trimmed in the owner's colour.
    b.bone = f"f{i}a"
    bone(b, p0 - (p1 - p0) * 0.75, p1, [(0, w * 1.36, 0.10, 0.12, "bone"), (0.42, w * 1.42, 0.135, 0.13, "bone"), (0.70, w * 1.36, 0.125, 0.11, "bone"),
                                        (0.90, w * 1.22, 0.095, 0.085, "team"), (0.90, w * 1.36, 0.125, 0.10, "team"), (1.0, w * 1.36, 0.115, 0.09, "team"), (1.0, w, 0.06, 0.05, "dark")], side, 0.35)
    # Shin of the finger: bends sharply and goes down.
    b.bone = f"f{i}b"
    with b.at(loc=p1 - (0.06, 0, 0.05), rot=(90, 0, math.degrees(math.atan2(side[1], side[0])) - 90)):
        b.lathe((0, 0, 0), [(0.085, -w * 1.08, "dark"), (0.085, w * 1.08, "dark"), (0, w * 1.08, "dark")], 8)
    stump = damaged and i == 0
    d = p2 - p1
    if stump:
        bone(b, p1 - d * 0.02 - (0.05, 0, 0), p2, [(0.0, w * 0.96, 0.10, 0.13, "bone"), (0.18, w * 1.08, 0.125, 0.145, "bone"), (0.70, w * 0.95, 0.105, 0.11, "bone")], side, torn_=3)
        with b.at(loc=(2.30, -1.50, 0.095), rot=(0, 88, -62)):  # lies on the slab, its torn end towards the stump
            bone(b, (0, 0, -0.40), (0, 0, 0.05), [(0, w * 0.62, 0.066, 0.070, "bone"), (0.10, w * 0.72, 0.080, 0.088, "bone"), (0.70, w * 0.82, 0.092, 0.100, "team"), (0.70, w * 0.92, 0.105, 0.110, "team"),
                                                  (0.86, w * 0.90, 0.100, 0.105, "bone"), (0.86, w * 0.78, 0.085, 0.090, "bone"), (1.0, w * 0.76, 0.085, 0.085, "bone")], (0, 1, 0), torn_=4)
        return
    bone(b, p1 - d * 0.02 - (0.05, 0, 0), p2, [(0.0, w * 0.96, 0.10, 0.13, "bone"), (0.18, w * 1.08, 0.125, 0.145, "bone"), (0.80, w * 0.90, 0.10, 0.10, "team"),
                                               (0.80, w * 1.00, 0.12, 0.115, "team"), (0.98, w * 0.97, 0.115, 0.11, "team"), (0.98, w * 0.55, 0.05, 0.05, "dark")], side)
    b.bone = f"f{i}c"
    fingertip(b, p2, p3, side, w)


def fingertip(b, p2, p3, side, w):
    """Square last piece, stands on its blunt end."""
    bone(b, p2 + (np.array(p2) - p3) * 0.08, p3, [(0, w * 0.72, 0.085, 0.085, "bone"), (0.30, w * 0.82, 0.100, 0.092, "bone"), (0.90, w * 0.72, 0.088, 0.080, "bone"), (1.0, w * 0.62, 0.070, 0.066, "bone")], side)


def thumb(b, damaged):
    """Built like a real one: a thick ball out of the side of the hand with the web to the first finger, the knuckle in a red collar, two short
    square bones that go down under it, the last one with a red hem on its blunt end. A red ridge runs from the first tendon along its outer side to the
    ground, a red hem along the web, as in the sprite and the render."""
    p0, p1, p2, p3 = (np.array(p) for p in THUMB)
    side, along = unit(ACROSS), unit(p1 - p0)
    out = np.cross(along, side)
    out = unit(out if out[2] > 0 else -out)
    b.bone = "ta"
    rings = [block(c, along, side, w, u, d, 0.55) for c, w, u, d in BALL]
    c, w, u, d = (np.array(BALL[-1][0]), *BALL[-1][1:])
    collar = [block(c + along * k, along, side, w + e, u + e, d + e, 0.45) for k, e in ((-0.075, 0.0), (-0.075, 0.030), (0.045, 0.026), (0.045, -0.07))]
    b.loft(rings[:-1] + collar, ["web"] * 4 + ["team", "team", "dark"], top="dark")
    # Hem of the web, from the collar to the palm.
    hem = [np.array(c) + side * w - out * d * 0.45 for c, w, u, d in BALL[::-1][:4]]
    strip(b, [hem[0] - along * 0.05, *hem[1:]], [unit(side - out * 0.5)] * 4, [0.10, 0.11, 0.11, 0.08], 0.045, "team", sink=0.06)
    # Ridge along the outer side.
    ridge = [np.array(c) - side * w * 0.90 + out * u * 0.80 for c, w, u, d in BALL[1:]]
    lean = unit(out - side * 0.75)
    strip(b, [ridge[0] - (ridge[1] - ridge[0]) * 0.55, *ridge], [lean] * 5, [0.13, 0.14, 0.14, 0.13, 0.12], 0.05, "team", sink=0.08)
    b.bone = "hand"
    strip(b, [on_top(0.50, -0.50)[0], skin(0.50, math.pi * 0.70), ridge[0] - (ridge[1] - ridge[0]) * 0.40], [(-0.25, -0.35, 0.8)] * 3, [0.10, 0.13, 0.13], 0.045, "team", sink=0.08)

    def drum(at, r, w):
        x, y, z = side
        with b.at(loc=at, rot=(0, math.degrees(math.acos(z)), math.degrees(math.atan2(y, x)))):
            b.lathe((0, 0, 0), [(0, -w, "dark"), (r, -w, "dark"), (r, w, "dark"), (0, w, "dark")], 10)

    b.bone = "tb"
    first, last = p2 - p1, p3 - p2
    if damaged:
        bone(b, p1 - first * 0.10, mix(p1, p2, 0.62), [(0.0, 0.245, 0.118, 0.125, "bone"), (0.5, 0.242, 0.122, 0.128, "bone"), (1.0, 0.230, 0.118, 0.123, "bone")], side, torn_=6)
        with b.at(loc=(1.88, -1.66, 0.13), rot=(0, 84, 25)):
            bone(b, (0, 0, -0.40), (0, 0, 0.0), [(0, 0.160, 0.085, 0.085, "team"), (0.18, 0.180, 0.102, 0.102, "team"), (0.18, 0.168, 0.092, 0.092, "bone"), (1.0, 0.205, 0.112, 0.108, "bone")], (0, 1, 0), torn_=7)
        return
    # Wide out of the collar, tapering to the ground without a step; the joint is a dark gap.
    bone(b, p1 - first * 0.10, p2, [(0.0, 0.250, 0.118, 0.125, "bone"), (0.96, 0.222, 0.114, 0.118, "bone"), (0.96, 0.16, 0.06, 0.06, "dark"), (1.0, 0.15, 0.05, 0.05, "dark")], side)
    drum(p2, 0.080, 0.195)
    b.bone = "tc"
    bone(b, p2, p3, [(0.05, 0.219, 0.112, 0.116, "bone"), (0.78, 0.182, 0.100, 0.102, "team"), (0.78, 0.196, 0.113, 0.115, "team"), (1.0, 0.180, 0.103, 0.105, "team")], side)
    for name, a, z, (w0, u0), (w1, u1) in (("tb", p1, p1 + first * 0.955, (0.247, 0.118), (0.222, 0.114)), ("tc", p2 + last * 0.05, p2 + last * 0.80, (0.219, 0.112), (0.182, 0.100))):
        b.bone = name
        up = np.cross(z - a, side)
        up = unit(up if up[1] < 0 else -up)
        lean = unit(up * 0.8 - side)
        strip(b, [a - side * (w0 - 0.018) + up * (u0 - 0.018), z - side * (w1 - 0.018) + up * (u1 - 0.018)], [lean] * 2, 0.095, 0.032, "team", sink=0.05)


def armour(b):
    """Back and palm of the hand: one smooth skin; its lamellae are paint."""
    xs = [s[0] for s in HAND[WRIST:]]
    turns = np.linspace(0.205, 0.795, 23) * math.tau
    rows = [[b.bm.verts.new(skin(x, a)) for a in turns] for x in xs]
    for r, q in zip(rows, rows[1:]):
        for c in range(len(turns) - 1):
            b.face((r[c], q[c], q[c + 1], r[c + 1]), "skin")
    for c in (5, 17):
        for r, q in zip(rows, rows[1:]):
            b._seam(r[c], q[c])
    # The palm looks down; one sees it while the hand stands upright in the buildup.
    low = np.linspace(-0.205, 0.205, 9) * math.tau
    rows = [[b.bm.verts.new(skin(x, a)) for a in low] for x in xs]
    for r, q in zip(rows, rows[1:]):
        for c in range(8):
            b.face((r[c], q[c], q[c + 1], r[c + 1]), "palm")
    b.face([b.bm.verts.new(skin(xs[-1], -math.tau * i / 16)) for i in range(16)], "dark")


EYE = -45  # azimuth of the light on the drum


def eye():
    a = math.radians(EYE)
    return DOME[0] + 0.355 * math.cos(a), DOME[1] + 0.355 * math.sin(a), 1.235


def hoop(points, ends, sign):
    """One side of a ring: from under the drum down over the forearm, then through the air to the lip of the cuff. sign: -1 for the side of the thumb."""
    turns = np.linspace(1.0, points[0][0], 9)
    pts, nor = [], []
    for a in turns:
        x = float(np.interp(a, [k for k, _ in points], [v for _, v in points]))
        a = a * math.pi if sign < 0 else (2 - a) * math.pi
        q = skin(x, a)
        k = np.cross(skin(x, a + 0.05) - q, skin(x + 0.05, a) - q)
        pts.append(q)
        nor.append(unit(k if np.dot(k, (0, q[1], q[2] - 0.4)) > 0 else -k))
    for i, (x, y, z) in enumerate(ends):
        pts.append(np.array((x, sign * y, z)))
        nor.append(unit(mix(nor[8], np.array((0.15, sign * 0.55, 0.80)), min(1, 0.6 + 0.4 * i))))
    return pts, nor


def hand(b, damaged):
    b.bone = "hand"
    # The angle runs clockwise seen from the fingers, the loft wants it the other way.
    rings = [[tuple(skin(x, -math.tau * i / SIDES)) for i in range(SIDES)] for x, *_ in HAND[:WRIST + 1]]
    b.loft(rings, ["steel"] + ["band"] * 3, top="dark", floor=False)
    armour(b)
    # Hoops around the forearm; see HOOPS. Their ends hold on to the cuff.
    b.bone = "hoops"
    for points, ends in zip(HOOPS, HOOP_ENDS):
        for sign in (-1, 1):
            pts, nor = hoop(points, ends, sign)
            strip(b, pts, nor, 0.15, 0.05, "team", closed=True)
    b.bone = "hand"
    # Tendons from the wrist to the knuckles, joined at the wrist; they swell to a red lamp on each knuckle.
    for i, (from_y, knuckle, bend, *_r) in enumerate(FINGERS):
        knuckle, bend = np.array(knuckle), np.array(bend)
        up = unit(np.cross(bend - knuckle, np.cross((0, 0, 1), bend - knuckle)))
        last = 1.80
        xs = np.linspace(0.06, last, 9)
        if damaged and i in (1, 2):
            xs = np.linspace(0.06, 1.02 if i == 1 else 0.88, 5)
        spots = [on_top(x, float(np.interp(x, (0, 0.5, knuckle[0]), (from_y, mix(from_y, knuckle[1], 0.12), knuckle[1])))) for x in xs]
        spots = [(p + n * 0.02, n) for p, n in spots]
        width = [float(np.interp(x, (0, 1.1, 1.8), (0.13, 0.145, 0.24))) for x in xs]
        head = [(knuckle + up * 0.135, up), (mix(knuckle, bend, 0.22) + up * 0.13, up), (mix(knuckle, bend, 0.46) + up * 0.115, up)]
        if damaged and i in (1, 2):
            strip(b, [p for p, _ in spots], [n for _, n in spots], width, 0.05, "team")
            spots, width = [(mix(knuckle, bend, -0.22) + up * 0.13, up)], [0.17]
        strip(b, [p for p, _ in spots + head], [n for _, n in spots + head], width + [0.29, 0.25, 0.10], 0.065, "team")
        with b.at(loc=knuckle + up * 0.175, rot=(0, math.degrees(math.asin(up[0])), 0)):
            b.lathe((0, 0, 0), [(0.080, -0.02, "dark"), (0.074, 0.025, "dark"), (0.058, 0.028, "dark"), (0, 0.028, "dark")], 8)
            b.bone = f"lamp {i}"
            b.lathe((0, 0, 0), [(0.058, 0.026, "red"), (0.040, 0.060, "red"), (0, 0.070, "red")], 8)
            b.bone = "hand"
    ys = np.linspace(-0.53, 0.50, 9)
    spots = [on_top(0.05, y) for y in ys]
    strip(b, [p + n * 0.02 for p, n in spots], [n for _, n in spots], 0.13, 0.055, "team")
    thumb(b, damaged)
    # Drum on the wrist with its ribbed cap, and the light in front.
    b.bone = "dome"
    x, y = DOME
    b.lathe((x, y, 0), [(0.385, 0.95, "drum"), (0.370, 1.14, "drum"), (0.345, 1.285, "drum"), (0.315, 1.285, "dome"), (0.29, 1.345, "dome"), (0.225, 1.410, "dome"), (0.125, 1.450, "dome"), (0, 1.458, "dome")], 20)
    for a in range(0, 360, 30):
        b.ridge((x, y, 0), a, 0.040, [(0.335, 1.285), (0.313, 1.360), (0.243, 1.430), (0.130, 1.470), (0.09, 1.45)], [(0.305, 1.275), (0.285, 1.335), (0.22, 1.400), (0.12, 1.440), (0.095, 1.440)], "dome")
    with b.at(loc=eye(), rot=(0, 78, EYE)):
        b.lathe((0, 0, 0), [(0.085, -0.03, "drum"), (0.080, 0.03, "drum"), (0.055, 0.035, "lamp"), (0.03, 0.05, "lamp"), (0, 0.055, "lamp")], 10)
    b.bone = "hand"
    # Floodlight under the palm.
    b.prism([(1.28, -0.30, 0.605), (1.28, 0.30, 0.605), (1.72, 0.30, 0.630), (1.72, -0.30, 0.630)][::-1], [(1.22, -0.34, 0.75), (1.22, 0.34, 0.75), (1.78, 0.34, 0.77), (1.78, -0.34, 0.77)][::-1], "dark", floor=False)
    plate = [(1.28, -0.30, 0.605), (1.28, 0.30, 0.605), (1.72, 0.30, 0.630), (1.72, -0.30, 0.630)]
    b.face([b.bm.verts.new((x, y, z + 0.006)) for x, y, z in plate], "dark")
    b.bone = "palm light"  # comes on when the hand is down
    b.face([b.bm.verts.new(p) for p in plate], "light")
    b.bone = "hand"
    if damaged:
        wound(b, WOUND, 0.56, 0.20, ("skin",), seed=4, away=(-0.1, 0.05, -1), squash=(1.15, 0.95, 1.6), cuts=1, facing=True)
        # Burnt floor below the hole, so that nobody looks through the hand.
        b.face([b.bm.verts.new(p) for p in ((0.45, -0.60, 0.88), (1.98, -0.85, 0.84), (1.98, 0.85, 0.84), (0.45, 0.60, 0.88))], "torn")
        # Bones of the hand cross the hole.
        for (x0, y0, z0), (x1, y1, z1) in (((0.72, -0.16, 1.05), (2.10, -0.28, 0.99)), ((0.72, 0.20, 1.05), (2.10, 0.32, 0.98))):
            b.beam((x0, y0, z0), (x1, y1, z1), 0.075, 0.10, "mast")
    for i in range(4):
        finger(b, i, damaged)


def mast(b, damaged):
    """Bundle of rods of different lengths; every tip is a red lamp."""
    b.bone = "mast"
    x, y = MAST
    top = 1.30 if damaged else 1.95
    b.lathe((x, y, 0), [(0.140, 0.0, "mast"), (0.140, 0.98, "mast"), (0.115, 1.05, "mast"), (0.115, 1.14, "mast"), (0.080, 1.20, "mast"), (0.075, top, "mast"), (0.0, top - 0.30 if damaged else top + 0.02, "torn" if damaged else "mast")], 10)
    rods = [(-0.055, -0.055, 0.036, 1.24 if damaged else 2.22), (0.060, 0.060, 0.034, 1.27 if damaged else 2.03), (0.085, -0.075, 0.032, 1.16 if damaged else 1.52)]
    if not damaged:
        rods.append((0.0, 0.0, 0.050, 2.68))
    b.bone = "rods"
    for k, (dx, dy, r, up) in enumerate(rods):
        whole = not damaged
        b.tube([(x + dx, y + dy, 1.85 if k == 3 else 0), (x + dx, y + dy, mix(up, 1.85, 0.5) if k == 3 else up * 0.6), (x + dx, y + dy, up)], [r, r, r * 0.75], 7, "mast", cap=True)
        if whole:
            b.lathe((x + dx, y + dy, 0), [(r * 0.95, up - 0.055, "red"), (r * 0.95, up - 0.005, "red"), (0, up + 0.02, "red")], 7)
    if damaged:  # the upper piece has fallen across the hand, a step away from its stump; both ends are torn
        ring = lambda c, r, along: oval(c, along, (0, 1, 0), r, r, 10, 2.0)  # noqa: E731
        foot = ring((x, y, 1.28), 0.079, (0, 0, 1))
        b.loft([foot] + broken(foot, (0, 0, 1), 5, 0.17), ["mast", "torn", "torn"], top="torn")
        a, z = np.array((0.40, 0.95, 1.29)), np.array((2.24, 0.97, 0.99))
        rings = [ring(mix(z, a, t), r, a - z) for t, r in ((0, 0.040), (0.37, 0.047), (0.70, 0.050), (0.71, 0.080), (1.0, 0.085))]
        b.loft(rings + broken(rings[-1], a - z, 8, 0.13), ["mast"] * 5 + ["torn", "torn"], top="torn")
        return
    b.bone = "mast"
    # Bracket that leads a pipe back into the foot.
    b.tube([(x + 0.05, y - 0.05, 1.18), (x + 0.19, y - 0.10, 1.16), (x + 0.22, y - 0.11, 1.05), (x + 0.22, y - 0.11, 0.0)], 0.038, 6, "mast")
    for z in LAMPS:
        b.bone = "rods" if z > 1.95 else "mast"
        lamp_box(b, x, y, z)


LAMPS = (2.10, 1.70)


def lamp_box(b, x, y, z):
    """Six-sided lamp on the mast in a dark holder; it is off until the light in front of it flashes."""
    r = 0.050 if z > 1.95 else 0.078
    with b.at(loc=(x + r * 0.707, y - r * 0.707, z), rot=(0, 90, -45)):
        b.lathe((0, 0, 0), [(0.052, -0.03, "dark"), (0.052, 0.032, "dark"), (0.034, 0.036, "dark"), (0.032, 0.026, "lamp"), (0.018, 0.034, "lamp"), (0, 0.036, "lamp")], 6)


def slab(x, y):
    """Position on the concrete slab: 0 at its curved front edge and at both corners, growing inwards."""
    back = np.where(y < 0, SLAB[0] - REACH, SLAB[0])
    return 1 - np.abs(y / SLAB[1]) ** 3.2 - (np.maximum(x - back, 0) / (SLAB[2] - back)) ** 3.0


def pad(b):
    """Concrete slab as on Westwood's renders and in Rewire: straight behind, from the thumb round before the fingers in one
    curve to the corner beside the little finger. Behind the thumb it reaches further back, so that the tip stands well on it. It stays
    inside the 3x2 cells."""
    b.bone = "pad"
    x0, half, x1 = SLAB
    front = []
    for a in np.linspace(-math.pi / 2, math.pi / 2, 29):
        c, d = math.cos(a), math.sin(a)
        x0 = SLAB[0] - REACH * (a < 0)
        front.append((x0 + (x1 - x0) * c ** (2 / 3.0) if c > 1e-6 else x0, half * math.copysign(abs(d) ** (2 / 3.2), d)))
    near = x0 - REACH
    line = front + [(x0 - 0.10, half - 0.06), (x0 - 0.16, half - 0.20), (x0 - 0.42, 0.0), (near - 0.16, 0.22 - half), (near - 0.10, 0.06 - half)]
    c = np.array((1.6, 0.0))
    inner = [tuple(q + (c - q) / np.linalg.norm(c - q) * 0.030) for q in map(np.array, line)]
    b.loft([[(x, y, -0.02) for x, y in line], [(x, y, 0.035) for x, y in line], [(x, y, 0.050) for x, y in inner]], "pad", floor=False)


def shape(b, variant):
    damaged = variant == "damaged"
    b.bone = "cuff"
    cuff(b)
    hand(b, damaged)
    mast(b, damaged)
    pad(b)
    if damaged:
        b.bone = "cuff"
        wound(b, CUFF_WOUND, 0.30, 0.13, ("rim", "black"), seed=8, away=(0.10, 0.50, -0.85))
        rubble(b, ((2.16, -1.62, 0.16, "black"), (0.98, -1.72, 0.18, "black"), (1.46, -1.72, 0.12, "team"), (2.86, -0.72, 0.10, "team"), (-0.86, -1.62, 0.16, "rim"),
                   (-1.55, -1.80, 0.11, "black"), (0.62, 1.55, 0.13, "mast")))


CUFF_WOUND = (-1.10, -1.30, 0.20)


def lights(b, damaged):
    a, k = math.radians(EYE), math.radians(78)
    d = unit((math.sin(k) * math.cos(a), math.sin(k) * math.sin(a), math.cos(k)))
    b.glow(np.array(eye()) + d * 0.06, d, 0.21, 0.21, 2)
    if not damaged:
        x, y = MAST
        for z in LAMPS:
            r = (0.050 if z > 1.95 else 0.078) + 0.045
            for row in range(4):
                b.glow((x + r * 0.707, y - r * 0.707, z), (0.707, -0.707, 0), 0.13, 0.13, row)


# Twelve frames of the original at 900 / 350 ticks; the mast flashes every third one.
CHASE = {"seconds": 2.06, "steps": 12, "row_delay": 3}


SOURCES = [(NAME, "", np.eye(4), [], lambda bone, part, c: bone)]


def hinge(axis, degrees, at):
    """Turn around any axis through a point."""
    x, y, z = unit(axis)
    k, a = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]), math.radians(degrees)
    m = np.eye(4)
    m[:3, :3] += math.sin(a) * k + (1 - math.cos(a)) * k @ k
    return move(*at) @ m @ move(*-np.asarray(at, float))


def swing(f, start, end, power=2.0):
    """0 to 1, slow at first and fast at the end: something heavy that falls or snaps shut."""
    return min(1.0, max(0.0, (f - start) / (end - start))) ** power


SPLAY = (-9, -3, 3, 9)  # degrees between the outstretched fingers
SHUT = (11.0, 10.25, 9.5, 8.75)  # sprite frame in which each finger begins to close: the little one first, the thumb last
THUMB_SHUT = 11.8


def unfold(f):
    """The order of NAHANDMK: the hand breaks out of the ground fingers first, stands upright, falls forwards; then cuff and mast. Around it a floor
    that is there first, fingers that open and at the end close on it one by one, and lamps that light up last."""
    s = lambda a, c: ramp(f, a, c, "smooth")  # noqa: E731
    out = {}
    k = ramp(f, 1.0, 3.2)
    out["pad"] = grow(k, k, k, (0.75, 0, 0)) @ move(0, 0, -0.04 * (1 - k)) if k > 0 else GONE
    # Up out of the ground with a turn of the wrist; then it falls, hits and settles.
    fallen = swing(f, 6.6, 9.0, 1.8)
    slide = 0.9 * (1 - s(5.8, 8.8))
    rebound = 3.0 * math.sin(math.pi * min(1, max(0, f - 9.0) / 0.9))
    root = np.array((-0.9, 0.0, 0.35))
    hand = move(slide, 0, -4.35 * (1 - ramp(f, 1.6, 5.8))) @ turn("Z", 38 * (1 - s(2.0, 6.2)), root) @ turn("Y", -88 * (1 - fallen) - rebound, root)
    out["hand"] = hand
    # Fingers: half closed on the way up, opened wide at the top, shut at the end. 1 is stretched out.
    for i, (_y, p0, p1, p2, p3, _w) in enumerate(FINGERS):
        wake = 3.6 + 0.35 * i
        stretch = mix(0.30, 1.0, s(wake, wake + 2.2)) + 0.10 * math.sin(math.pi * min(1, max(0, f - 6.6) / 2.6))
        shut = swing(f, SHUT[i], SHUT[i] + 1.5)
        stretch *= 1 - shut
        axis = np.cross((0, 0, 1), np.subtract(p3, p0))
        a = hand @ turn("Z", SPLAY[i] * s(wake, wake + 2.2) * (1 - shut), p0) @ hinge(axis, -14 * stretch, p0)
        b = a @ hinge(axis, -56 * stretch, p1)
        out[f"f{i}a"], out[f"f{i}b"], out[f"f{i}c"] = a, b, b @ hinge(axis, -14 * stretch, p2)
        k = ramp(f, 12.7 + 0.35 * i, 13.2 + 0.35 * i)
        up = unit(np.cross(np.subtract(p1, p0), np.cross((0, 0, 1), np.subtract(p1, p0))))
        out[f"lamp {i}"] = hand @ grow(k, k, k, np.array(p0) + up * 0.17)
    stretch = mix(0.25, 1.0, s(3.8, 6.0)) * (1 - swing(f, THUMB_SHUT, THUMB_SHUT + 1.4))
    out["ta"] = hand @ hinge((1, 0.1, 0), -30 * stretch, BALL[0][0])
    out["tb"] = out["ta"] @ hinge(ACROSS, -26 * stretch, THUMB[1])
    out["tc"] = out["tb"] @ hinge(ACROSS, -34 * stretch, THUMB[2])
    # The cuff opens round the wrist, one shell after the other; then its hoops, and the drum comes up out of the wrist.
    for name, start, low, small in (("cuff", 5.6, 0.50, 0.25), ("cuff inside", 6.7, 0.42, 0.45)):
        k = mix(small, 1, ramp(f, start, start + 2.4))
        out[name] = move(slide, 0, -low * (1 - ramp(f, start, start + 2.0))) @ grow(k, k, k, (-0.9, 0, 0)) if f > start else GONE
    k = mix(0.72, 1, s(8.8, 10.0))
    out["hoops"] = grow(k, k, k, (-0.65, 0, 0.32)) if f > 8.8 else GONE
    out["dome"] = hand @ move(0, 0, -0.52 * (1 - ramp(f, 9.4, 10.8)))
    # The mast in two pulls.
    out["mast"] = move(0, 0, -2.05 * (1 - ramp(f, 8.6, 10.6))) if f > 8.6 else GONE
    out["rods"] = move(0, 0, -2.75 * (1 - ramp(f, 9.4, 12.4))) if f > 9.4 else GONE
    # The light in the palm waits behind the dark plate of its housing.
    lamp = np.array((1.50, 0.0, 0.6575))
    k = ramp(f, 13.4, 14.2)
    out["palm light"] = hand @ move(0, 0, 0.012 * (f < 13.4)) @ grow(k, k, k, lamp)
    return out


def buildup():
    return {"buildup": (2.0, 15, 4, unfold)}


# ---- paint ---------------------------------------------------------------------------------------------------

def forearm(p):
    """For points on hand and forearm: x of the section they belong to, and half turns from the bottom (0) to the top (1), both sides alike."""
    x = p[:, 0].copy()
    for _ in range(4):
        hw, top, low, lean = (np.interp(x, [s[0] for s in HAND], [s[k] for s in HAND]) for k in range(1, 5))
        mid = low + (top - low) * 0.45
        v = np.where(p[:, 2] > mid, (p[:, 2] - mid) / (top - mid), (p[:, 2] - mid) / (mid - low))
        x = p[:, 0] + lean * np.clip(v, -1, 1)
    return x, np.arctan2(np.abs(p[:, 1]) / hw, -v) / math.pi


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, crack_lines, nod_black, nod_lamellae, nod_slab, nod_steel, unround
    from paint_lib import around, fractures, line, metal, noise, rgb, step
    from scipy.spatial import cKDTree

    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p.T
    unround(t)
    # Lies open while the hand still stands upright in the buildup, or before the fingers are down.
    t.ao[t["pad"]] = np.maximum(t.ao[t["pad"]], 0.92)
    t.ao[t["palm"]] = np.maximum(t.ao[t["palm"]], 0.5)

    # Sleeve: smooth and black, from the cuff to the second hoop, with one long dark field that follows the hoops.
    s = t["band steel skin"]
    at, turn = forearm(p[s])
    first, second = (at - np.interp(turn, [k for k, _ in h], [v for _, v in h]) for h in HOOPS)
    field = step(0.10, 0.115, first) * step(-0.095, -0.11, second) * step(0.40, 0.42, turn)
    k = second < 0
    sleeve = s.copy()
    sleeve[s] = k
    nod_steel(t, sleeve, "machinery", -26, 0.4, 0.32)
    field = field[k]
    # Armour of the hand: the plates run from the wrist to the fingers and spread with them; they are narrow on the forearm, up to the frame of
    # the tendons and the ridge of the thumb. On web, thumb and fingers they run across, at a slant.
    s = t["skin"] & ~sleeve
    round_ = np.arctan2(y[s], z[s] - 0.45) * np.interp(x[s], [k[0] for k in HAND], [0.62 * k[1] + 0.28 for k in HAND])
    behind = x[s] < np.where(y[s] < -0.50, 0.52, 0.05)
    gaps = []
    for part, pitch, wide, k in ((behind, 0.050, 0.017, 2), (~behind, 0.080, 0.024, 0)):
        one = s.copy()
        one[s] = part
        gaps.append((one, nod_lamellae(t, one, round_[part], x[one], pitch, wide, -23, seed=k, lit=-1)))
    s = t["skin"]
    m.darken(t, s, 22 * step(0.016, 0.009, np.abs(x[s] - 0.98 - 0.10 * np.sin(3 * y[s]))) * (z[s] > 0.7))  # the one joint across, as on the render
    down, side = unit(np.subtract(THUMB[1], THUMB[0])).astype(np.float32), unit(ACROSS).astype(np.float32)
    s = t["web"]
    gaps.append((s, nod_lamellae(t, s, p[s] @ down, p[s] @ side, 0.082, 0.025, -23, seed=5)))
    s = t["bone"] & (y < -1.25) & (x < 2.2)  # the thumb
    down = unit(np.subtract(THUMB[3], THUMB[1])).astype(np.float32)
    gaps.append((s, nod_lamellae(t, s, p[s] @ down + 0.35 * p[s] @ side, p[s] @ side, 0.072, 0.022, -17, seed=6, wave=0.8)))
    s = t["bone"] & ~s
    bend = np.interp(y[s], [f[2][1] for f in FINGERS], [f[2][0] for f in FINGERS]) - 0.02
    over = (x[s] < bend) & (z[s] > 0.58)
    lies = z[s] < 0.02 + 0.19 * (np.hypot(x[s] - 2.45, y[s] + 1.40) < 0.42) * damaged  # the lost fingertip
    across = np.where(over, x[s] + 0.65 * y[s] - 0.35 * z[s], np.where(lies, 0.8 * x[s] - 0.5 * y[s] + 0.4 * z[s], z[s] + 0.55 * y[s] - 0.35 * x[s]))
    gaps.append((s, nod_lamellae(t, s, across, np.where(over, y[s] + 0.8 * z[s], y[s] + 0.8 * x[s]), 0.070, 0.022, -15, seed=9, wave=0.8)))
    s = t["palm"]
    gaps.append((s, nod_lamellae(t, s, y[s] * (1 + 0.25 * (1.5 - x[s])), x[s], 0.105, 0.020, -14, seed=12, wave=0.6)))
    m.darken(t, s, 16 * step(0.018, 0.010, np.abs(x[s] - 1.02 - 0.08 * np.sin(3 * y[s]))))
    # The dust that lies between the knuckles and in the corner of the cuff.
    s = t["skin black"]
    spots = np.zeros(len(z), np.float32)
    for cx, cy, r in ((1.52, -0.50, 0.34), (1.72, 0.05, 0.26), (1.62, 0.62, 0.26), (-1.80, -1.22, 0.42)):
        spots[s] = np.maximum(spots[s], step(1.0, 0.35, np.hypot(x[s] - cx, y[s] - cy) / r + 0.9 * (noise(p[s], 5, 4, 48) - 0.5)))

    s = t["black"]
    nod_steel(t, s, "machinery", -12, 0.8)
    s = t["dome"]
    metal(t, s, rgb(104, 104, 107), 0.3, 0.36, 0.45)
    a, r, _ = around(p[s], *DOME)
    slit = step(0.013, 0.009, np.abs((a % 30 - 15) * np.pi / 180 * r)) * (r > 0.10)
    m.darken(t, s, 8 * step(0.50, 0.66, noise(p[s], (9, 9, 5), 4, 59)) - 14 * step(0.30, 0.6, t.edge[s]) * step(-0.1, 0.5, n[s] @ np.array((-0.6, -0.6, 0.5), np.float32)))
    s = t["drum"]
    nod_steel(t, s, "nod_panel", -27, 0.8)
    nod_steel(t, t["dark groove"], "machinery", -8)
    nod_steel(t, t["mast"], "machinery", -8, 0.6)
    s = t["mast"] & (np.hypot(x - MAST[0], y - MAST[1]) < 0.145)
    m.darken(t, s, 9 * line(z[s], 0.27, 0.02))
    m.smudge(t, t["skin black"], "stain", 0.45 * spots[t["skin black"]] * (0.55 + 0.45 * step(0.4, 0.6, noise(p[t["skin black"]], 16, 3, 49))))
    m.finish(t, t["skin web bone black palm band steel drum dark mast groove"])
    s = t["palm"]
    nod_black(t, s, 0.45 * step(0.45, 0.10, x[s]))  # the underside of the wrist lies in the shadow of the cuff
    for s, gap in gaps:
        nod_black(t, s, 0.95 * gap)
    nod_black(t, sleeve, 0.85 * field)
    t.rough[sleeve] = np.minimum(t.rough[sleeve], 0.45)
    nod_black(t, t["dome"], 0.95 * slit)
    nod_black(t, t["groove"])
    s = t["black"]
    nod_black(t, s, 0.85 * step(0.75, 0.55, noise(p[s], 2.2, 4, 61)) * (1 - spots[s]))

    tip = (1.05, -1.60, 0.55, 0.26)
    calm_red(t, t["team"], 8, (tip, (2.05, -0.82, 1.0, 0.24), (2.13, 0.30, 1.05, 0.20), (0.10, -0.50, 1.2, 0.16)))
    calm_red(t, t["rim"], -5, ((-2.50, -1.75, 0.35, 0.36), (-0.75, -1.35, 0.30, 0.22)), seed=4, low=z[t["rim"]])

    # Worn concrete under the hand, lit by the lamp in the palm.
    s = t["pad"]
    inside = slab(x[s], y[s])
    feet = np.array([f[4][:2] for f in FINGERS[damaged:]] + [THUMB[3][:2]] * (not damaged), np.float32)
    lee = np.min(np.linalg.norm(p[s][:, None, :2] - feet[None], axis=2), axis=1) - 0.13
    t.edge[s] = 0  # no pale rim
    nod_slab(t, s, np.maximum(inside * 0.75, 0.10), lee + 0.08, stains=0.35, warm=True)
    # Lightest under the palm, and behind every foot the lamp up there casts a soft wedge of shadow.
    from_lamp = np.hypot((x[s] - 1.50) / 1.35, y[s] / 1.75)
    way = np.arctan2(y[s], x[s] - 1.50)
    shade = np.zeros(len(way), np.float32)
    for fx, fy in feet:
        off = np.abs((way - math.atan2(fy, fx - 1.50) + math.pi) % math.tau - math.pi)
        beyond = np.hypot(x[s] - 1.50, y[s]) - math.hypot(fx - 1.50, fy)
        shade = np.maximum(shade, step(0.14, 0.05, off) * step(-0.05, 0.06, beyond) * step(0.75, 0.15, beyond))
    m.darken(t, s, 30 * step(0.34, 1.08, from_lamp) - 20 + 7 * shade)
    beam = step(1.05, 0.05, np.hypot((x - 1.50) / 1.25, y / 1.25))
    t.glow[s] = rgb(255, 214, 150) * (0.30 * beam[s] * (0.85 + 0.3 * noise(p[s], 18, 3, 9)) * (1 - 0.6 * shade))[:, None]
    s = t["palm bone dark web"] & (z < 0.85) & (x > 0.6) & (x < 2.85)
    to = np.stack([1.50 - x[s], -y[s], 0.10 - z[s]], 1)
    to /= np.maximum(np.linalg.norm(to, axis=1, keepdims=True), 1e-6)
    t.glow[s] = rgb(255, 214, 150) * (0.12 * step(0.25, 0.9, np.sum(to * n[s], 1)) * step(1.6, 0.6, np.hypot(x[s] - 1.50, y[s])))[:, None]
    s = t["dark"] & (np.abs(x - 1.50) < 0.26) & (np.abs(y) < 0.33) & (z < 0.70)  # glass of the lamp, off until the hand is down
    t.glow[s] = 0
    nod_black(t, s)
    s = t["light"]
    t.col[s], t.glow[s], t.rough[s] = rgb(200, 180, 150), rgb(255, 214, 150) * 0.45, 0.4
    # Shine of the knuckle lamps on the plates around them.
    s = t["team bone skin dark"]
    for _, k, *_r in FINGERS:
        d = np.linalg.norm(p[s] - (np.array(k, np.float32) + (0.01, 0, 0.21)), axis=1)
        t.glow[s] = np.maximum(t.glow[s], rgb(255, 34, 18) * (0.50 * step(0.24, 0.06, d))[:, None])
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(205, 40, 28), rgb(255, 52, 34), 0.3
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(90, 95, 125), rgb(70, 72, 110) * 0.4, 0.3
    s = t["lamp"] & (np.hypot(x - MAST[0], y - MAST[1]) < 0.3)  # those on the mast are off between two flashes
    t.col[s], t.glow[s] = rgb(66, 68, 80), 0
    s = t["torn"]
    torn(t, s)
    nod_black(t, s, 0.97 - 0.5 * step(0.60, 0.68, noise(p[s], 11, 3, 62)))  # black inside, a few glints of metal
    if not damaged:
        return
    whole = t["skin web bone black palm band team rim dark mast drum"]
    d, _ = cKDTree(p[t["torn"]][::5]).query(p[whole], distance_upper_bound=0.8, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d * 1.3 + 0.035)  # else a pale line all round the hole
    near = np.zeros(len(z), np.float32)
    near[whole] = step(0.75, 0.15, d)
    mask = fractures(p * (0.55, 0.8, 0.8) + (0, 0, 1.0)) * step(0.36, 0.56, near + 0.42 * (noise(p, 1.6, 2, 32) - 0.25)) * t["team black rim skin web bone"]
    mask = mask.astype(np.float32)
    s = t["pad"]
    rough = 0.05 * np.stack([noise(p[s], 9, 3, 36 + i) - 0.5 for i in range(2)], 1)
    mask[s] = np.maximum(mask[s], crack_lines(p[s][:, :2] + rough, SPLITS, 0.030))
    m.cracks(t, slice(None), mask)
    t.glow[(np.hypot(x - 2.1, y - 0.03) < 0.62) & (z > 0.75)] = 0  # the two lamps beside the hole are dead


SPLITS = [[(1.30, -1.97), (1.55, -1.60), (1.48, -1.30), (1.80, -1.05), (1.90, -0.70)], [(1.55, -1.60), (1.95, -1.52), (2.20, -1.25), (2.42, -1.30)], [(1.95, -1.52), (2.02, -1.80)],
          [(1.48, -1.30), (1.20, -1.12)]]  # in the slab: x, y


def torn(t, s):
    """Inside of a wound: dark, burnt structure with a few glints of bare metal."""
    from paint_lib import mix, noise, rgb, step

    p = t.p[s]
    c = mix(rgb(30, 28, 28), rgb(86, 76, 68), noise(p, 9, 4, 9))
    t.col[s] = mix(c, rgb(132, 126, 120), 0.6 * step(0.62, 0.72, noise(p, 16, 3, 10)))
    t.rough[s], t.metal[s] = 0.85, 0.3


def soot(t, center, r):
    from paint_lib import mix, noise, rgb, step

    d = np.linalg.norm(t.p - np.array(center, np.float32), axis=1) / r
    k = 0.85 * step(1.0, 0.42, d + 0.55 * (noise(t.p, 5, 4, 33) - 0.5)) * ~t["torn"]
    t.col[:] = mix(t.col, rgb(24, 23, 25), k)
    t.rough[:] = np.maximum(t.rough, 0.9 * k)
