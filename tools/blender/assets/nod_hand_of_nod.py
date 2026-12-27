"""Hand of Nod, 3x2 cells: a bony black hand on the tips of its four fingers and its thumb. The wrist comes out of a
flared cuff at -X, the fingers stand at +X, the thumb at -Y.

After Westwood's fly-around (cuff, forearm, drum with its ribbed cap, armour of broken slats, square fingers with a trimmed
edge at every joint, red lamp on every knuckle, light under the palm, bundle of rods) and the sprite NAHAND (size, places
of the fingers, team colour). unit(), limb(), wound(), strip() and others are used by many other buildings as well."""
import math

import numpy as np

from buildup_poses import Bone, mix, ramp

NAME = "nod_hand_of_nod"
FOLDER, ART = "structures/nod", "structures/nod/nod_hand_of_nod_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
PARTS = ["skin", "slat", "gap", "bone", "black", "palm", "team", "rim", "steel", "drum", "band", "dark", "pad", "mast", "red", "lamp", "light", "torn"]
BEVEL = 0.012
SHARP = 26.0

# Sections of forearm and hand from the cuff to the knuckles: x, half width, top, bottom, lean of the section
# (its top moves this far back), and how square it is.
HAND = [(-2.05, 1.02, 0.30, -0.10, 0.10, 2.0), (-1.80, 1.00, 0.52, -0.10, 0.22, 2.0), (-1.45, 0.94, 0.76, -0.10, 0.30, 2.0),
        (-1.10, 0.85, 0.95, -0.05, 0.32, 2.0), (-0.75, 0.75, 1.09, 0.05, 0.28, 2.1), (-0.40, 0.67, 1.18, 0.24, 0.18, 2.3),
        (-0.05, 0.64, 1.21, 0.42, 0.06, 2.6), (0.30, 0.68, 1.20, 0.54, 0.0, 2.9), (0.65, 0.77, 1.19, 0.62, 0.0, 3.2),
        (1.00, 0.88, 1.18, 0.67, 0.0, 3.4), (1.30, 0.96, 1.15, 0.70, 0.0, 3.4), (1.55, 1.02, 1.09, 0.72, 0.0, 3.2), (1.80, 1.04, 1.01, 0.74, 0.0, 3.0)]
SIDES = 28
WRIST = 4  # the forearm ends with this section, the slats begin
# y of the tendon at the wrist, then the joints of the finger: knuckle, bend, last joint, tip; and its half width.
FINGERS = [(-0.40, (1.84, -0.82, 0.86), (2.36, -0.95, 0.80), (2.50, -0.99, 0.38), (2.52, -1.00, 0.0), 0.150),
           (-0.14, (1.95, -0.28, 0.97), (2.52, -0.31, 0.89), (2.68, -0.32, 0.43), (2.70, -0.32, 0.0), 0.155),
           (0.14, (1.95, 0.30, 0.95), (2.54, 0.38, 0.88), (2.70, 0.41, 0.44), (2.72, 0.42, 0.0), 0.155),
           (0.40, (1.86, 0.82, 0.87), (2.42, 0.98, 0.80), (2.57, 1.04, 0.41), (2.59, 1.05, 0.0), 0.140)]
THUMB = ((0.97, -0.78, 0.76), (1.05, -1.30, 0.44), (0.92, -1.84, 0.0))
MAST = (-0.64, 1.54)
DOME = (-0.42, 0.0)
SLAB = (0.80, 1.96, 2.97)  # concrete under the hand: x of its corners, half width, x of the front edge
WOUND = (1.22, 0.02, 1.16)


# ---- helpers -------------------------------------------------------------------------------------------------

def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def strip(b, points, normals, widths, height, part, sink=0.03, inset=0.3):
    """Raised bar with sloped sides that follows a surface through the points; widths one per point."""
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


SIDE = [(-2.62, -1.95), (-2.42, -1.82), (-2.08, -1.72), (-1.64, -1.64), (-1.18, -1.52), (-0.76, -1.35), (-0.36, -1.08), (0.00, -0.66), (0.24, -0.20)]
CUFF = SIDE + [(x, -y) for x, y in SIDE[::-1]] + [(-2.80, 1.42), (-2.93, 0.72), (-2.98, 0.0), (-2.93, -0.72), (-2.80, -1.42)]


def lift(x, y):
    """The cuff flares up towards its back edge."""
    s = min(1.0, max(0.0, (0.2 - x) / 3.0))
    return 0.17 + 0.16 * s ** 2 + 0.10 * s * (abs(y) / 1.9) ** 2


def cuff(b):
    xs, ws = [x for x, _ in SIDE], [-y for _, y in SIDE]

    def ring(d, back, z):
        # The outline moves in by d at the sides and by `back` behind.
        def place(x):
            return 0.24 - d + (x - 0.24) * (3.22 - back - d) / 3.22

        corner = float(np.interp(place(xs[0]), xs, ws)) - d
        out = []
        for i, (x, y) in enumerate(CUFF):
            x1 = place(x)
            y1 = max(0.10, float(np.interp(x1, xs, ws)) - d) if i < 2 * len(SIDE) else abs(y) / ws[0] * corner
            y1 = math.copysign(y1, y) if y else 0.0
            out.append((x1, y1, z(x1, y1)))
        return out

    # Two shells, one inside the other, each black with a thick lip in the owner's colour round its edge.
    b.loft([ring(0.05, 0.05, lambda x, y: 0.0), ring(0.02, 0.02, lambda x, y: lift(x, y) * 0.52), ring(0.0, 0.0, lambda x, y: lift(x, y) * 0.56), ring(0.02, 0.03, lift),
            ring(0.115, 0.235, lambda x, y: lift(x, y) + 0.035), ring(0.14, 0.27, lambda x, y: lift(x, y) - 0.06),
            ring(0.30, 0.46, lambda x, y: lift(x, y) - 0.06)], ["black", "rim", "rim", "rim", "black", "black"], cap=False, floor=False)
    b.loft([ring(0.225, 0.36, lambda x, y: lift(x, y) - 0.08), ring(0.225, 0.36, lambda x, y: lift(x, y) + 0.09), ring(0.205, 0.34, lambda x, y: lift(x, y) + 0.105),
            ring(0.225, 0.37, lambda x, y: lift(x, y) + 0.20), ring(0.325, 0.60, lambda x, y: lift(x, y) + 0.225), ring(0.35, 0.64, lambda x, y: lift(x, y) + 0.12),
            ring(0.62, 0.98, lambda x, y: lift(x, y) + 0.05)], ["black", "rim", "rim", "rim", "black", "black"], top="black", floor=False)


def block(center, along, side, wide, up, down, cut=0.25):
    """Square outline with cut corners across a limb that runs `along`; counter-clockwise seen from its far end."""
    along, side = unit(along), np.array(side, float)
    side = unit(side - along * np.dot(side, along))
    top = np.cross(along, side)
    c = min(wide, up, down) * cut
    line = ((-wide + c, -down), (wide - c, -down), (wide, -down + c), (wide, up - c), (wide - c, up), (-wide + c, up), (-wide, up - c), (-wide, -down + c))
    return [tuple(np.array(center) + side * u + top * v) for u, v in line]


def bone(b, a, z, bands, side, cut=0.25):
    """Angular piece of a finger. bands: (share of the way, half width, height above and below the line, part)."""
    a, z = np.array(a, float), np.array(z, float)
    b.loft([block(a + (z - a) * t, z - a, side, w, u, d, cut) for t, w, u, d, _ in bands], [p for *_, p in bands[:-1]], top="dark")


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
    bone(b, p1 - d * 0.02 - (0.05, 0, 0), p2, [(0.0, w * 0.96, 0.10, 0.13, "bone"), (0.18, w * 1.08, 0.125, 0.145, "bone"), (0.80, w * 0.90, 0.10, 0.10, "bone" if stump else "team")] +
         ([(0.94, w * 0.7, 0.06, 0.08, "torn"), (1.0, w * 0.3, 0.03, 0.04, "torn")] if stump else
          [(0.80, w * 1.00, 0.12, 0.115, "team"), (0.98, w * 0.97, 0.115, 0.11, "team"), (0.98, w * 0.55, 0.05, 0.05, "dark")]), side)
    if stump:
        with b.at(loc=(2.42, -1.50, 0.075), rot=(0, 86, -62)):
            fingertip(b, (0, 0, 0.05), (0, 0, -0.40), (0, 1, 0), w)
        return
    b.bone = f"f{i}c"
    fingertip(b, p2, p3, side, w)


def fingertip(b, p2, p3, side, w):
    """Narrow last piece that stands on its cut tip."""
    bone(b, p2 + (np.array(p2) - p3) * 0.08, p3, [(0, w * 0.70, 0.075, 0.075, "bone"), (0.30, w * 0.78, 0.085, 0.080, "bone"), (0.70, w * 0.66, 0.065, 0.065, "bone"), (1.0, w * 0.42, 0.015, 0.050, "bone")], side)


def thumb(b, damaged):
    p0, p1, p2 = (np.array(p) for p in THUMB)
    side = unit((1, 0.38, 0.36))
    # A broad plate runs out of the side of the hand and ends in a trimmed edge; the thumb itself comes from under it.
    web = (((0.98, -0.40, 0.92), 0.52, 0.10, 0.16), (p0, 0.48, 0.10, 0.14), (mix(p0, p1, 0.80), 0.40, 0.085, 0.09))
    along = p1 - p0
    rings = [block(c, along, side, w, u, d, 0.4) for c, w, u, d in web]
    b.loft(rings, "skin", top="dark")
    rings = [block(p0 + along * t, along, side, w, u, d, 0.4) for t, w, u, d in ((0.80, 0.33, 0.05, 0.05), (0.80, 0.425, 0.11, 0.10), (0.98, 0.40, 0.10, 0.09), (0.98, 0.30, 0.05, 0.05))]
    b.loft(rings, "team", top="dark")
    # Ridge from the wrist along the outer edge down to the tip.
    n = np.cross(along, side)
    n = unit(n if n[2] > 0 else -n)
    edge = [np.array(p) - side * w * 0.80 + n * u for p, w, u in ((p0, 0.48, 0.10), (mix(p0, p1, 0.45), 0.44, 0.10), (mix(p0, p1, 0.92), 0.41, 0.11))]
    start = [skin(0.16, math.pi * 0.80), skin(0.36, math.pi * 0.70)]
    strip(b, start + edge, [(-0.35, -0.45, 0.8)] * 5, [0.085, 0.10, 0.105, 0.10, 0.09], 0.05, "team", sink=0.08)
    if damaged:
        bone(b, p1, p2, [(0.0, 0.20, 0.07, 0.08, "dark"), (0.22, 0.17, 0.06, 0.07, "torn"), (0.40, 0.06, 0.03, 0.03, "torn")], side)
        with b.at(loc=(1.72, -1.72, 0.09), rot=(0, 82, 25)):
            bone(b, (0, 0, 0.0), (0, 0, -0.42), [(0.0, 0.13, 0.05, 0.06, "torn"), (0.05, 0.17, 0.08, 0.08, "bone"), (0.7, 0.14, 0.07, 0.07, "bone"), (1, 0.08, 0.03, 0.03, "bone")], (0, 1, 0))
        return
    down = p2 - p1
    bone(b, p1 - down * 0.06, p2, [(0, 0.24, 0.075, 0.08, "bone"), (0.35, 0.225, 0.08, 0.085, "bone"), (0.84, 0.15, 0.06, 0.07, "team"), (0.84, 0.165, 0.072, 0.082, "team"), (1.0, 0.125, 0.03, 0.06, "team")], side)
    k = unit(np.cross(down, side))
    k = k if k[2] > 0 else -k
    strip(b, [mix(p1, p2, t) - side * w + k * 0.07 for t, w in ((0.10, 0.185), (0.45, 0.165), (0.82, 0.115))], [k] * 3, [0.075, 0.07, 0.06], 0.035, "team", sink=0.05)


def armour_slats(b):
    """Back of the hand: long, broken lamellae of steel that lie at different heights, each its own piece."""
    rng = np.random.default_rng(12)
    xs = [s[0] for s in HAND[WRIST:]]
    xs = sorted(xs + [(p + q) / 2 for p, q in zip(xs[1:], xs[2:])])
    turns = np.linspace(0.205, 0.795, 30) * math.tau
    m, k = len(turns) - 1, len(xs) - 1
    e = 0.02

    def normal(x, a):
        n = unit(np.cross(skin(x, a + 0.05) - skin(x, a - 0.05), skin(x + e, a) - skin(x - e, a)))
        return n if np.dot(n, skin(x, a) - np.array((x, 0, 0.75))) > 0 else -n

    base = [[(skin(x, a), normal(x, a)) for x in xs] for a in turns]
    runs, tops = [], {}
    for i in range(m):
        row, j = [], 0
        while j < k:
            n = min(k - j, int(rng.integers(2, 7)))
            low = rng.random() < 0.34 and not (i and runs[i - 1][j][1] == "gap")
            h, part = (0.004, "gap") if low else (0.016 + 0.040 * rng.random(), "skin" if rng.random() < 0.55 else "slat")
            verts = {(side, q): b.bm.verts.new(base[i + side][q][0] + base[i + side][q][1] * h) for side in (0, 1) for q in range(j, j + n + 1)}
            row += [(h, part, verts)] * n
            j += n
        runs.append(row)
    for i in range(m):
        for j in range(k):
            h, part, v = runs[i][j]
            b.face((v[0, j], v[0, j + 1], v[1, j + 1], v[1, j]), part)
            if i + 1 < m:
                h2, part2, w = runs[i + 1][j]
                b.face((v[1, j], v[1, j + 1], w[0, j + 1], w[0, j]), "gap")
            if j + 1 < k and runs[i][j + 1][2] is not v:
                w = runs[i][j + 1][2]
                b.face((v[0, j + 1], w[0, j + 1], w[1, j + 1], v[1, j + 1]), "gap")
    for i in (6, 14, 22):
        for j in range(k):
            v = runs[i][j][2]
            b._seam(v[0, j], v[0, j + 1])
    # The palm looks down; one sees it while the hand stands upright in the buildup.
    low = np.linspace(-0.212, 0.212, 9) * math.tau
    rows = [[b.bm.verts.new(skin(x, a)) for a in low] for x, *_ in HAND[WRIST:]]
    for r, q in zip(rows, rows[1:]):
        for c in range(8):
            b.face((r[c], q[c], q[c + 1], r[c + 1]), "palm")
    b.face([b.bm.verts.new(skin(xs[-1], -math.tau * i / 16)) for i in range(16)], "dark")


def hand(b, damaged):
    b.bone = "hand"
    # The angle runs clockwise seen from the fingers, the loft wants it the other way.
    rings = [[tuple(skin(x, -math.tau * i / SIDES)) for i in range(SIDES)] for x, *_ in HAND[:WRIST + 1]]
    b.loft(rings, ["steel"] + ["band"] * 3, top="dark", floor=False)
    armour_slats(b)
    # Hoops around the forearm.
    for x, w in ((-1.42, 0.13), (-0.80, 0.11)):
        angles = [math.pi * (0.40 + 1.20 * i / 14) for i in range(15)]
        pts = [skin(x, a) for a in angles]
        nor = [np.cross(skin(x, a + 0.05) - p, skin(x + 0.05, a) - p) for a, p in zip(angles, pts)]
        nor = [n if np.dot(n, (0, p[1], p[2] - 0.4)) > 0 else -n for n, p in zip(nor, pts)]
        strip(b, pts, nor, w, 0.045, "team")
    # Tendons from the wrist to the knuckles, joined at the wrist; they swell to a red lamp on each knuckle.
    for i, (from_y, knuckle, bend, *_r) in enumerate(FINGERS):
        knuckle, bend = np.array(knuckle), np.array(bend)
        up = unit(np.cross(bend - knuckle, np.cross((0, 0, 1), bend - knuckle)))
        last = 1.62
        xs = np.linspace(0.06, last, 10)
        if damaged and i in (1, 2):
            xs = np.linspace(0.06, 0.78 if i == 1 else 0.66, 5)
        spots = [on_top(x, float(np.interp(x, (0, 0.5, knuckle[0]), (from_y, mix(from_y, knuckle[1], 0.12), knuckle[1])))) for x in xs]
        spots = [(p + n * 0.02, n) for p, n in spots]
        width = [float(np.interp(x, (0, 1.0, 1.5), (0.085, 0.095, 0.15))) for x in xs]
        head = [(knuckle + up * 0.135, up), (mix(knuckle, bend, 0.22) + up * 0.13, up), (mix(knuckle, bend, 0.46) + up * 0.115, up)]
        if damaged and i in (1, 2):
            strip(b, [p for p, _ in spots], [n for _, n in spots], width, 0.05, "team")
            spots, width = [(mix(knuckle, bend, -0.22) + up * 0.13, up)], [0.14]
        strip(b, [p for p, _ in spots + head], [n for _, n in spots + head], width + [0.205, 0.18, 0.07], 0.055, "team")
        with b.at(loc=knuckle + up * 0.175, rot=(0, math.degrees(math.asin(up[0])), 0)):
            b.lathe((0, 0, 0), [(0.080, -0.02, "dark"), (0.074, 0.025, "dark"), (0.058, 0.028, "red"), (0.040, 0.060, "red"), (0, 0.070, "red")], 8)
    ys = np.linspace(-0.44, 0.44, 9)
    spots = [on_top(0.05, y) for y in ys]
    strip(b, [p + n * 0.02 for p, n in spots], [n for _, n in spots], 0.10, 0.052, "team")
    thumb(b, damaged)
    # Drum on the wrist with its ribbed cap, and the light in front.
    x, y = DOME
    b.lathe((x, y, 0), [(0.37, 1.00, "drum"), (0.355, 1.20, "drum"), (0.335, 1.29, "drum"), (0.300, 1.29, "steel"), (0.28, 1.37, "steel"), (0.215, 1.45, "steel"), (0.12, 1.50, "steel"), (0, 1.51, "steel")], 20)
    for a in range(0, 360, 30):
        b.ridge((x, y, 0), a, 0.035, [(0.320, 1.29), (0.300, 1.375), (0.23, 1.465), (0.12, 1.52), (0.09, 1.49)], [(0.295, 1.28), (0.275, 1.36), (0.21, 1.44), (0.12, 1.49), (0.095, 1.49)], "steel")
    with b.at(loc=(x + 0.355 * 0.707, y - 0.355 * 0.707, 1.195), rot=(0, 78, -45)):
        b.lathe((0, 0, 0), [(0.085, -0.03, "drum"), (0.080, 0.03, "drum"), (0.055, 0.035, "lamp"), (0.03, 0.05, "lamp"), (0, 0.055, "lamp")], 10)
    # Floodlight under the palm.
    b.prism([(1.18, -0.30, 0.655), (1.18, 0.30, 0.655), (1.62, 0.30, 0.68), (1.62, -0.30, 0.68)][::-1], [(1.12, -0.34, 0.76), (1.12, 0.34, 0.76), (1.68, 0.34, 0.78), (1.68, -0.34, 0.78)][::-1], "dark", floor=False)
    plate = [(1.18, -0.30, 0.655), (1.18, 0.30, 0.655), (1.62, 0.30, 0.68), (1.62, -0.30, 0.68)]
    b.face([b.bm.verts.new((x, y, z + 0.006)) for x, y, z in plate], "dark")
    b.bone = "palm light"  # comes on when the hand is down
    b.face([b.bm.verts.new(p) for p in plate], "light")
    b.bone = "hand"
    if damaged:
        wound(b, WOUND, 0.44, 0.17, ("skin", "slat", "gap"), seed=4, away=(-0.1, 0.05, -1), squash=(1.35, 0.95, 1.6), cuts=1, facing=True)
        # Burnt floor below the hole, so that nobody looks through the hand.
        b.face([b.bm.verts.new(p) for p in ((0.45, -0.60, 0.90), (1.78, -0.78, 0.86), (1.78, 0.78, 0.86), (0.45, 0.60, 0.90))], "torn")
        # Bones of the hand cross the hole.
        for (x0, y0, z0), (x1, y1, z1) in (((0.62, -0.18, 1.08), (1.92, -0.28, 1.02)), ((0.62, 0.16, 1.08), (1.88, 0.28, 1.02))):
            b.beam((x0, y0, z0), (x1, y1, z1), 0.055, 0.075, "mast")
    for i in range(4):
        finger(b, i, damaged)


def mast(b, damaged):
    """Bundle of rods of different lengths; every tip is a red lamp."""
    b.bone = "mast"
    x, y = MAST
    b.lathe((x, y, 0), [(0.145, 0.0, "mast"), (0.145, 0.72, "mast"), (0.12, 0.80, "mast"), (0.12, 0.86, "mast"), (0.085, 0.90, "mast"), (0.085, 1.18 if damaged else 1.62, "mast"), (0.0, 1.14 if damaged else 1.63, "torn" if damaged else "mast")], 10)
    rods = [(-0.10, -0.075, 0.042, 0.98 if damaged else 1.86), (0.10, 0.09, 0.034, 0.80 if damaged else 1.62), (0.115, -0.085, 0.026, 1.36), (-0.06, 0.15, 0.030, 1.20)]
    if not damaged:
        rods.append((0.0, 0.0, 0.052, 2.25))
    for k, (dx, dy, r, top) in enumerate(rods):
        whole = not damaged or k in (2, 3)
        b.tube([(x + dx, y + dy, 1.5 if k == 4 else 0), (x + dx, y + dy, top - 0.05), (x + dx, y + dy, top - (0.0 if whole else 0.03))], [r, r, r * 0.7], 7, "mast", cap=True)
        if whole:
            b.lathe((x + dx, y + dy, 0), [(r * 0.95, top - 0.055, "red"), (r * 0.95, top - 0.005, "red"), (0, top + 0.02, "red")], 7)
        for z in (0.45, 0.87):
            if z < top and k < 4:
                b.beam((x, y, z), (x + dx, y + dy, z + 0.001), 0.04, 0.05, "dark")
    if damaged:
        with b.at(loc=(x + 0.42, y + 0.22, 0.09), rot=(0, 88, 8)):
            b.tube([(0, 0, 0), (0, 0, 0.45), (0, 0, 0.46), (0, 0, 1.15)], [0.085, 0.080, 0.05, 0.045], 8, "mast", cap=True)
        return
    # Bracket that leads a pipe back into the foot.
    b.tube([(x + 0.05, y - 0.05, 1.02), (x + 0.19, y - 0.10, 1.00), (x + 0.21, y - 0.11, 0.90), (x + 0.21, y - 0.11, 0.0)], 0.026, 6, "mast")
    for z in (1.78, 1.44):
        lamp_box(b, x, y, z)


def lamp_box(b, x, y, z):
    r = 0.056 if z > 1.7 else 0.088
    with b.at(loc=(x + r * 0.707, y - r * 0.707, z), rot=(0, 0, -45)):
        b.box((0, 0, 0), (0.05, 0.075, 0.15), "dark", floor=True)
        b.box((0.028, 0, 0), (0.02, 0.05, 0.11), "lamp", floor=True)


def slab(x, y):
    """Position on the concrete slab: 0 at its curved front edge and at both corners, growing inwards."""
    return 1 - np.abs(y / SLAB[1]) ** 2.9 - (np.maximum(x - SLAB[0], 0) / (SLAB[2] - SLAB[0])) ** 2.3


def pad(b):
    """Concrete slab as on Westwood's renders and in Rewire: straight behind, from the thumb round before the fingers in one
    curve to the corner beside the little finger. It stays inside the 3x2 cells."""
    b.bone = "pad"
    x0, half, x1 = SLAB
    front = []
    for a in np.linspace(-math.pi / 2, math.pi / 2, 29):
        c, d = math.cos(a), math.sin(a)
        front.append((x0 + (x1 - x0) * c ** (2 / 2.3) if c > 1e-6 else x0, half * math.copysign(abs(d) ** (2 / 2.9), d)))
    line = front + [(x0 - 0.10, half - 0.06), (x0 - 0.16, half - 0.20), (x0 - 0.34, 0.0), (x0 - 0.16, 0.20 - half), (x0 - 0.10, 0.06 - half)]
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
        wound(b, (-1.30, -1.05, 0.25), 0.30, 0.16, ("rim", "black"), seed=8, away=(0.15, 0.55, -0.75))
        rubble(b, ((2.10, -1.62, 0.14, "black"), (0.72, -1.62, 0.17, "black"), (1.35, -1.55, 0.10, "team"), (2.86, -1.10, 0.09, "team"), (-0.98, -1.62, 0.15, "rim"),
                   (-1.55, -1.72, 0.10, "black"), (0.45, 1.78, 0.12, "mast")))


def lights(b, damaged):
    x, y = DOME
    d = unit((0.707 * math.sin(math.radians(78)), -0.707 * math.sin(math.radians(78)), math.cos(math.radians(78))))
    b.glow(np.array((x + 0.355 * 0.707, y - 0.355 * 0.707, 1.195)) + d * 0.06, d, 0.30, 0.30, 2)
    if not damaged:
        x, y = MAST
        for z in (1.78, 1.44):
            r = (0.056 if z > 1.7 else 0.088) + 0.045
            for row in range(4):
                b.glow((x + r * 0.707, y - r * 0.707, z), (0.707, -0.707, 0), 0.24, 0.26, row)


# Twelve frames of the original at 900 / 350 ticks; the mast flashes every third one.
CHASE = {"seconds": 2.06, "steps": 12, "row_delay": 3}


def buildup():
    """The hand comes out of the ground fingers first, folds down and sets its fingertips on the ground."""
    pivot = np.array((-0.9, 0.0, 0.35))

    def spin(a, v):
        # Around Y; a negative angle lifts the fingers.
        c, s = math.cos(a), math.sin(a)
        return np.array((c * v[0] + s * v[2], v[1], -s * v[0] + c * v[2]))

    def base(f):
        return -math.radians(88) * (1 - ramp(f, 5, 8.6, "smooth")), np.array((mix(0.9, 0, ramp(f, 5, 8.6, "smooth")), 0, -4.3 * (1 - ramp(f, 0.4, 5.4))))

    def whole(f):
        a, move = base(f)
        return tuple(move), a, (1, 1, 1)

    def joint(chain):
        # chain: (pivot, how far it is stretched out) of the joints up to this one, from the knuckle on.
        def pose(f):
            a, move = base(f)
            open_ = 1 - ramp(f, 7.8, 11.5, "smooth")
            at, angle = np.array(chain[0][0]), a
            at = spin(a, at - pivot) + pivot + move
            for i, (p, turn) in enumerate(chain):
                if i:
                    at = at + spin(angle, np.array(p) - np.array(chain[i - 1][0]))
                angle -= math.radians(turn) * open_
            return tuple(at - np.array(chain[-1][0])), angle, (1, 1, 1)
        return pose

    def unfold(f):
        s = mix(0.12, 1, ramp(f, 6.0, 8.6))
        return (0.9 * (1 - ramp(f, 6.0, 8.6)), 0, -30.0 if f < 5.6 else -0.45 * (1 - ramp(f, 5.6, 8.0))), 0, (s, mix(0.5, 1, ramp(f, 6.0, 8.6)), 1)

    lamp = np.array((1.40, 0.0, 0.6675))

    def shine(f):
        """Hidden behind the dark plate of its housing until the fingertips stand on the ground."""
        a, move = base(f)
        s = max(0.001, ramp(f, 11.5, 12.3))
        return tuple(spin(a, lamp + (0, 0, 0.012 * (f < 11.5)) - pivot) + pivot + move - lamp), a, (s, s, 1)

    table = {"cuff": Bone((-0.9, 0, 0), unfold), "hand": Bone(tuple(pivot), whole), "palm light": Bone(tuple(lamp), shine)}
    for i, (_y, p0, p1, p2, _p3, _w) in enumerate(FINGERS):
        chain = ((p0, 8), (p1, 58), (p2, 12))
        for k, letter in enumerate("abc"):
            table[f"f{i}{letter}"] = Bone(chain[k][0], joint(chain[:k + 1]))
    table["mast"] = Bone((MAST[0], MAST[1], 0), lambda f: ((0, 0, -30.0 if f < 5.6 else -2.5 * (1 - ramp(f, 5.6, 8.6))), 0, (1, 1, 1)))
    table["pad"] = Bone((1.6, 0, 0), lambda f: ((0, 0, -30.0 if f < 8.6 else -0.09 * (1 - ramp(f, 8.6, 10.5))), 0, (1, 1, 1)))
    return 15, table


# ---- paint ---------------------------------------------------------------------------------------------------

def nod_rim(t, sel):
    """The owner's colour with the slightly pitted surface of the original's broad rims."""
    from paint_lib import noise, team_paint

    team_paint(t, sel, 0.62, 0.72)
    t.col[sel] *= (0.74 + 0.50 * noise(t.p[sel], 14, 4, 12))[:, None]


def paint(t, variant):
    from paint_lib import armour, around, fractures, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    # Armour: black and grey lamellae with black gaps, streaked along the hand.
    round_ = np.arctan2(y, z - 0.45)
    lane = np.stack([x * 1.1, round_ * 9.0, 0 * x], 1).astype(np.float32)
    streak = noise(lane, 1.0, 4, 51)
    for name, colour in (("skin", rgb(62, 60, 60)), ("slat", rgb(88, 83, 77)), ("gap", rgb(20, 20, 22))):
        s = t[name]
        metal(t, s, colour, 1.3, 0.60, 0.20)
        t.col[s] *= (0.45 + 1.10 * streak[s])[:, None]
        t.col[s] = mix(t.col[s], rgb(104, 84, 60), 0.38 * step(0.58, 0.74, noise(p[s], (2.2, 5, 5), 4, 53)))
    # The thumb's plate has painted slats only.
    s = t["skin"] & (y < -0.86)
    groove(s, step(0.10, 0.02, np.abs((round_[s] * 9.5 + 0.8 * streak[s]) % 1 - 0.5)), 0.7, 0.010)
    # Fingers: the same slats, running down each piece.
    s = t["bone"]
    metal(t, s, rgb(60, 58, 59), 1.8, 0.58, 0.20)
    across = np.where(np.abs(n[s, 1]) > 0.7, x[s] + 0.45 * z[s], y[s])
    q = np.stack([across * 17, np.where(z[s] > 0.72, x[s], z[s]) * 2.5, 0 * across], 1).astype(np.float32)
    bark = noise(q, 1.0, 3, 54)
    t.col[s] *= (0.55 + 0.9 * bark)[:, None]
    groove(s, step(0.42, 0.34, bark), 0.62, 0.008)
    metal(t, t["black"], rgb(44, 43, 46), 1.1, 0.48, 0.35)
    s = t["palm"]
    metal(t, s, rgb(46, 45, 47), 0.8, 0.55, 0.3)
    groove(s, line(y[s], 0.14, 0.02), 0.5, 0.006)
    team_paint(t, t["team"], 0.72, 0.70)
    t.col[t["team"]] *= (0.80 + 0.30 * step(0.25, 0.65, noise(p[t["team"]], 5, 4, 56)))[:, None]
    nod_rim(t, t["rim"])
    metal(t, t["steel"], rgb(112, 108, 104), 1.0, 0.42, 0.65)
    t.col[t["steel"]] *= (0.55 + 0.8 * noise(p[t["steel"]], 6, 4, 57))[:, None]
    metal(t, t["drum"], rgb(76, 74, 72), 1.0, 0.5, 0.5)
    s = t["drum"] & (np.abs(n[:, 2]) < 0.6) & (z < 1.30)
    a, _, _ = around(p[s], *DOME)
    groove(s, line(a, 9, 2.6), 0.55, 0.006)
    # Forearm: bare metal cone in the cuff, dark panels above.
    s = t["band"]
    metal(t, s, rgb(52, 50, 50), 0.8, 0.5, 0.5)
    a = np.degrees(np.arctan2(y[s], z[s] - 0.3))
    groove(s, step(9, 7, np.abs((a + 180) % 45 - 22.5)), 0.62, 0.006)
    metal(t, t["dark"], rgb(34, 34, 38), 0.8, 0.55, 0.5)
    metal(t, t["mast"], rgb(48, 46, 46), 1.4, 0.45, 0.5)
    s = t["mast"] & (np.hypot(x - MAST[0], y - MAST[1]) < 0.18)
    groove(s, line(z[s], 0.27, 0.014), 0.5)
    # Worn, pale concrete under the hand, lit by the lamp in the palm.
    s = t["pad"]
    c = mix(rgb(112, 105, 90), rgb(158, 150, 130), noise(p[s], 1.7, 5, 5))
    c = mix(c, rgb(78, 71, 60), 0.60 * step(0.52, 0.72, noise(p[s], 1.9, 4, 8)))
    c = mix(c, rgb(140, 116, 72), 0.40 * step(0.52, 0.74, noise(p[s], 2.6, 5, 7)))
    # Small striped field beside the thumb, worn off in places.
    inside = slab(x[s], y[s])
    field = step(0.085, 0.100, inside) * step(1.18, 1.20, x[s]) * step(2.16, 2.14, x[s]) * step(-1.24, -1.26, y[s])
    stripe = np.where((((x[s] - 0.55 * y[s]) / 0.32) % 1 < 0.5)[:, None], rgb(166, 58, 38), rgb(206, 200, 186))
    c = mix(c, stripe * (0.80 + 0.30 * noise(p[s], 7, 4, 11))[:, None], 0.88 * field * step(0.66, 0.52, noise(p[s], 8, 4, 13)))
    # Pale, chipped border, dirt inside it.
    c = mix(c, rgb(182, 174, 150), 0.55 * step(0.050, 0.020, inside) * step(0.36, 0.56, noise(p[s], 9, 3, 14)))
    t.col[s] = c * (0.82 + 0.32 * noise(p[s], 34, 3, 6))[:, None]
    t.rough[s] = 0.92
    beam = step(1.0, 0.05, np.hypot((x - 1.42) / 1.25, y / 1.20))
    t.glow[s] = rgb(255, 214, 150) * (0.48 * beam[s] * (0.75 + 0.5 * noise(p[s], 18, 3, 9)))[:, None]
    s = t["palm bone dark"] & (z < 0.9) & (x > 0.5) & (x < 2.75)
    to = np.stack([1.42 - x[s], -y[s], 0.10 - z[s]], 1)
    to /= np.maximum(np.linalg.norm(to, axis=1, keepdims=True), 1e-6)
    t.glow[s] = rgb(255, 214, 150) * (0.13 * step(0.25, 0.9, np.sum(to * n[s], 1)) * step(1.6, 0.6, np.hypot(x[s] - 1.42, y[s])))[:, None]
    s = t["light"]
    t.col[s], t.glow[s], t.rough[s] = rgb(200, 180, 150), rgb(255, 214, 150) * 0.45, 0.4
    # Shine of the knuckle lamps on the plates around them.
    s = t["team bone skin slat dark"]
    for _, k, *_r in FINGERS:
        d = np.linalg.norm(p[s] - (np.array(k, np.float32) + (0.01, 0, 0.21)), axis=1)
        t.glow[s] = np.maximum(t.glow[s], rgb(255, 34, 18) * (0.55 * step(0.25, 0.06, d))[:, None])
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(205, 40, 28), rgb(255, 52, 34), 0.3
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(170, 175, 205), rgb(70, 72, 110), 0.3
    low = t["black skin slat bone team rim steel mast"]
    dust = step(0.26, 0.0, z[low] + 0.16 * (noise(p[low], 5, 4, 42) - 0.5))
    t.col[low] = mix(t.col[low], rgb(112, 98, 76), 0.40 * dust * (1 - 0.7 * np.clip(t.team[low], 0, 1)))
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (0.55, 0.8, 0.8) + (0, 0, 1.0)) * t["team black rim skin slat bone pad"] * step(0.50, 0.58, noise(p, 1.0, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.008 * crack
        for (cx, cy, cz), r in ((WOUND, 0.80), ((-1.30, -1.05, 0.25), 0.50), (FINGERS[0][3], 0.30), (THUMB[1], 0.36), ((*MAST, 1.15), 0.35)):
            soot(t, (cx, cy, cz), r)
        t.glow[t["lamp"] & (z > 1.3)] = 0
        t.glow[(np.hypot(x - 2.0, y) < 0.62) & (z > 0.9)] = 0  # the two lamps beside the hole are dead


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
