"""Pyramid of Nod, 4x4 cells: storeys of dark plates with glowing joints between them, a triangular plate in the owner's colour with the sign of
the Brotherhood on every side and a crystal on top. Traced from the sprite NTPYRA (not the pyramid with girders from the films), which stands
half a metre behind the middle of its cells; the original has no buildup. The foot runs into the ground with a wavy edge.

The skin is paint: courses of plates with joints that meet as a T, rust and olive under the joints and along the corners.
grimy() at the end is used by the Montauk."""
import math

import numpy as np

NAME = "nod_pyramid"
FOLDER, ART = "structures/nod", "structures/nod/nod_pyramid_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
AO_IN_COLOUR, DOUBLE = 0.0, True
PARTS = ["stone", "lip", "slot", "team", "crystal", "shard", "inner", "beam", "torn", "field"]
BEVEL = 0.018

AT = (-0.46, 0.46)  # where its axis stands; everything below is built round (0, 0) and moved last
HALF, TOP = 3.50, 5.00  # half the side on the ground, and where the slopes would meet
SLOPE = TOP / HALF
JOINTS_Z = (0.585, 2.145, 3.69)  # lower edges of the three glowing joints
GAP, DEEP = 0.13, 0.15
SIGN = (2.92, 0.0088)  # height of the middle of the sign, metres per unit of its outline
CAP = (3.82, 0.75, 5.02)
# Wounds of the damaged one: point, radius.
FACE, CORNER, RIBS = (0.0, -1.46, 2.92), (-2.70, -2.70, 1.10), (2.53, 1.05, 1.38)
LOW = (-0.85, -2.72, 1.12)


FALLEN, TURN = np.array((-0.50, -3.47, 0.36)), (-6, 6, 11)  # the sign that came down


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def rubble(b, spots, seed=3):
    """Broken pieces on the ground: (x, y, size, part)."""
    rng = np.random.default_rng(seed)
    for x, y, s, part in spots:
        h = s * (0.35 + 0.3 * rng.random())
        base = [(x + s * 0.5 * math.cos(a) * r, y + s * 0.5 * math.sin(a) * r) for a, r in
                ((math.tau * (i + 0.5 * rng.random()) / 5, 0.75 + 0.4 * rng.random()) for i in range(5))]
        dx, dy = (rng.random(2) - 0.5) * s * 0.3
        b.prism([(u, v, 0.0) for u, v in base], [(x + (u - x) * 0.6 + dx, y + (v - y) * 0.6 + dy, h * (0.7 + 0.6 * rng.random())) for u, v in base], part)


def wound(b, center, radius, depth, parts, seed=1, away=None, squash=(1, 1, 1), cuts=2, lining=True, over=0.0):
    """Tears a hole into the faces (of these parts) around center. Below it lies a dark, crumpled lining, `depth`
    deep against the mean normal or along `away`; the edge is jagged, in one piece and without needles. Without lining only the thickness of the plate; over: faces
    below this height stay whole."""
    import bmesh
    from mathutils import Vector

    rng = np.random.default_rng(seed)
    wanted = {b.ids[p] for p in parts}
    c, k = np.array(center, float), np.array(squash, float)

    spikes = rng.uniform(0.78, 1.18, 9)

    def dist(co):
        d = (np.array(co) - c) / k
        way = math.atan2(d[2], d[0] + d[1] * (1 if c[0] * c[1] < 0 or abs(c[1]) > abs(c[0]) * 1.5 or abs(c[0]) > abs(c[1]) * 1.5 else -1)) / math.tau * 9
        a = spikes[int(way // 1) % 9]
        return float(np.linalg.norm(d)) / radius / (a + (spikes[int(way // 1 + 1) % 9] - a) * (way % 1))

    def near(limit):
        return [f for f in b.bm.faces if f[b.part] in wanted and f.calc_center_median().z > over and min(dist(f.calc_center_median()), min(dist(v.co) for v in f.verts)) < limit]

    for _ in range(cuts):
        faces = [f for f in near(1.25) if f.calc_area() > (radius * 0.28) ** 2]
        edges = {e for f in faces for e in f.edges if e.calc_length() > radius * 0.3}
        if edges:
            bmesh.ops.subdivide_edges(b.bm, edges=list(edges), cuts=1, use_grid_fill=True)
        big = [f for f in near(1.25) if len(f.verts) > 3]
        bmesh.ops.triangulate(b.bm, faces=big)
    hole = [f for f in near(1.3) if dist(f.calc_center_median()) < 0.95]
    # No single teeth: a triangle with two sides on the hole goes as well.
    for _ in range(3):
        inside = set(hole)
        teeth = {f for h in hole for e in h.edges for f in e.link_faces if f not in inside and f[b.part] in wanted and sum(any(g in inside for g in e2.link_faces) for e2 in f.edges) > 1}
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
        reach = min(e.calc_length() for e in v.link_edges) * 0.22
        shift = Vector((rng.random(3) - 0.5) * 2 * reach)
        v.co += shift - n * shift.dot(n)
    for _ in range(3):  # blunts what sticks out as a needle
        new = {}
        for v in rim:
            ends = [e.other_vert(v).co for e in border if v in e.verts]
            if len(ends) == 2 and (ends[0] - v.co).length > 1e-6 and (ends[1] - v.co).length > 1e-6 and (ends[0] - v.co).angle(ends[1] - v.co) < 1.75:
                new[v] = v.co * 0.55 + (ends[0] + ends[1]) * 0.225
        for v, co in new.items():
            v.co = co
    deep = {}
    for v in dict.fromkeys(v for f in hole for v in f.verts):
        d = min(1.0, dist(v.co))
        spread = Vector((v.co - Vector(center)))
        sag = 1.0 if v not in rim else 0.45
        deep[v] = b.bm.verts.new(v.co + n * depth * sag * (0.75 + 0.5 * rng.random()) - spread * (0.05 if v in rim else 0.0) * d)
    for f in hole if lining else ():
        b.face([deep[v] for v in f.verts], "torn")
    for e in border:
        inner = next(f for f in e.link_faces if f in inside)
        loop = next(l for l in inner.loops if l.edge is e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((p, q, deep[q], deep[p]), "torn")
        e.seam = True
        b._seam(deep[p], deep[q])
    bmesh.ops.delete(b.bm, geom=hole, context="FACES_ONLY")


def turned():
    x, y, z = (math.radians(a) for a in TURN)
    rx = np.array(((1, 0, 0), (0, math.cos(x), -math.sin(x)), (0, math.sin(x), math.cos(x))))
    ry = np.array(((math.cos(y), 0, math.sin(y)), (0, 1, 0), (-math.sin(y), 0, math.cos(y))))
    rz = np.array(((math.cos(z), -math.sin(z), 0), (math.sin(z), math.cos(z), 0), (0, 0, 1)))
    return rz @ ry @ rx


def half(z):
    return HALF * (1 - z / TOP)


def on_face(side, u, z, out=0.0):
    """Point on a slope: 0 looks to -Y, 1 to +X, 2 to +Y, 3 to -X; u runs to the right as seen from outside."""
    n = unit((0, -SLOPE, 1))
    p = np.array((u, -half(z), z)) + n * out
    c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
    return np.array((c * p[0] - s * p[1], s * p[0] + c * p[1], p[2]))


def ring(z, inset=0.0, cut=0.07):
    from asset_lib import rect

    h = half(z) - inset
    return rect(0, 0, z, h, h, cut)


def bite(b):
    """What stands behind the open corner on the left: a broken inner wall, set back so far that the outline has a step, and the ledge under it."""
    rng = np.random.default_rng(6)
    rows, low = [], JOINTS_Z[0] + GAP
    for z in (low + 0.002, 1.02, 1.38, 1.74, 2.06):
        h = half(z)
        line = [(2.1, 0.10), (1.6, 0.26), (1.15, 0.60), (0.85, 0.85), (0.72, 1.25), (0.42, 1.70), (0.10, 2.3)]
        rows.append([(-h + u + (rng.uniform(-0.07, 0.07) if 0 < i < 6 else 0), -h + v + (rng.uniform(-0.07, 0.07) if 0 < i < 6 else 0), z) for i, (u, v) in enumerate(line)])
    vs = [[b.bm.verts.new(p) for p in row] for row in rows]
    for lo, hi in zip(vs, vs[1:]):
        for i in range(6):
            b.face((lo[i + 1], lo[i], hi[i], hi[i + 1]), "torn")
    h = half(low) - 0.05
    b.face([b.bm.verts.new((x, y, low + 0.004)) for x, y in [(-h, -h), (-h + 2.1, -h)] + [p[:2] for p in rows[0]] + [(-h, -h + 2.1)]], "torn")


def foot(b):
    """The lowest storey. Where the ground reaches higher its lower edge is drawn in, so that it stands in the ground with a wavy line."""
    n, rows = 24, ([], [], [], [])
    z1 = JOINTS_Z[0]
    for side in range(4):
        for i in range(n):
            t = 2 * i / n - 1
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            high = buried(side, t)
            for row, h, z in zip(rows, (half(high), half(high), half(z1 - 0.05), half(z1) - 0.045), (-0.02, high, z1 - 0.05, z1)):
                x, y = t * h, -h
                row.append((c * x - s * y, s * x + c * y, z))
    b.loft(list(rows), ["stone", "stone", "lip"], cap=False, floor=False)


def buried(side, t):
    """How high the ground reaches at a wall; t from -1 to 1 along it. The corner in front of the camera stands clear."""
    lee = 1 - abs(t) ** 7
    return max(0.012, lee * (0.21 + 0.09 * math.sin(3.1 * t + side * 2.1) + 0.05 * math.sin(7.3 * t + side)))


def joint(b, z, last=False):
    """Dark groove all round, with a tube at its back."""
    b.loft([ring(z, 0.02), ring(z + 0.001, DEEP), ring(z + 0.045, DEEP + 0.01), ring(z + 0.055, DEEP - 0.03), ring(z + 0.105, DEEP - 0.01), ring(z + 0.115, DEEP + 0.03), ring(z + GAP, DEEP + 0.02)] + ([] if last else [ring(z + GAP + 0.001, 0.05)]),
           "slot", cap=False, floor=False)


def storey(b, z0, z1):
    b.loft([ring(z0, 0.05), ring(z0 + 0.05), ring(z1 - 0.05), ring(z1, 0.045)], ["lip", "stone", "lip"], top="slot", cap=False, floor=False)


def emblem():
    """The outlines of the official sign out of paint_lib.py, which cannot be imported in Blender (it needs Pillow)."""
    import ast
    import os

    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "paint_lib.py")) as f:
        found = {n.targets[0].id: n.value for n in ast.parse(f.read()).body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    return [ast.literal_eval(found[name]) for name in ("NOD_FRAME", "NOD_INNER", "NOD_TAIL")]


# The plate of the sign: the triangle in which the shield of the emblem fits, its corners cut a little.
PLATE = ((46.0, -20.0), (54.0, -20.0), (121.6, 92.5), (117.6, 99.0), (-17.6, 99.0), (-21.6, 92.5))


def sign(b, side, loose=False):
    """Triangular plate of the owner's colour; sunk in it the exact emblem: black shield, raised frame, raised tail."""
    NOD_FRAME, NOD_INNER, NOD_TAIL = emblem()
    mid, k = SIGN
    up = 1 / math.hypot(1, 1 / SLOPE)

    def place(points, out, grow=1.0, centre=50.0):
        pts = [((x - 50) * k * grow, (50 - centre + (centre - y) * grow) * k) for x, y in points]
        area = sum(a[0] * c[1] - a[1] * c[0] for a, c in zip(pts, pts[1:] + pts[:1]))
        pts = pts if area > 0 else pts[::-1]
        return [tuple(on_face(side, u, mid + v * up, out)) for u, v in pts]

    b.loft([place(PLATE, -0.03), place(PLATE, 0.060), place(PLATE, 0.080, 0.965, 60.0), place(NOD_FRAME, 0.080, 1.07), place(NOD_FRAME, 0.035, 1.06)], "team", top="field", floor=loose)
    b.loft([place(NOD_FRAME, 0.033), place(NOD_FRAME, 0.085), place(NOD_FRAME, 0.095, 0.985), place(NOD_INNER, 0.095, 1.01), place(NOD_INNER, 0.034)], "team", cap=False, floor=False)
    lo, hi = ([b.bm.verts.new(p) for p in place(NOD_TAIL, h)] for h in (0.033, 0.090))
    n = len(lo)
    for i in range(n):
        j = (i + 1) % n
        b.face((lo[i], lo[j], hi[j], hi[i]), "team")
        b._seam(hi[i], hi[j])
        if i % 12 == 0:
            b._seam(lo[i], hi[i])
    b.face(hi, "team")


def crystal(b, damaged):
    z0, w, tip = CAP
    from asset_lib import rect

    b.loft([rect(0, 0, z0 - 0.07, w - 0.10, w - 0.10), rect(0, 0, z0, w - 0.10, w - 0.10)], "slot", cap=False, floor=False)
    base = [rect(0, 0, z0, w - 0.10, w - 0.10), rect(0, 0, z0 + 0.001, w, w), rect(0, 0, z0 + 0.05, w, w)]
    if not damaged:
        b.loft(base + [rect(0, 0, tip, 0.012, 0.012)], "crystal", floor=False)
        return
    # Broken off: two humps with a dip between them, as seen from the player's side.
    n, rows = 6, ([], [], [], [])
    high = {0: (0.60, 0.54, 0.40, 0.32, 0.35, 0.47), 1: (0.50, 0.57, 0.52, 0.60, 0.65, 0.58), 2: (0.62, 0.50, 0.44, 0.36, 0.32, 0.38), 3: (0.34, 0.41, 0.34, 0.46, 0.53, 0.62)}
    for side in range(4):
        for i in range(n):
            t, k = 2 * i / n - 1, high[side][i]
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            for row, (h, z) in zip(rows, ((w, z0 + 0.001), (w, z0 + 0.05), (w * (1 - k) + 0.012, z0 + 0.05 + (tip - z0 - 0.05) * k), (w * (1 - k) * 0.55, z0 + 0.10 + (tip - z0) * k * 0.42))):
                x, y = t * h, -h
                row.append((c * x - s * y, s * x + c * y, z))
    b.loft(list(rows), ["crystal", "crystal", "shard"], top="shard", floor=False)


def shape(b, variant):
    import bmesh

    damaged = variant == "damaged"
    walls(b, damaged)
    # Every slope is a piece of its own in the texture, and so is every ledge of a joint: long straight strips, which pack well.
    def side(f):
        c = f.calc_center_median()
        long = abs(c.x) + 1e-4 * c.x * c.y > abs(c.y)  # the little rest decides at the cut corners
        return long, (c.x if long else c.y) > 0

    slot = b.ids["slot"]
    for e in b.bm.edges:
        if len(e.link_faces) != 2:
            continue
        f, g = e.link_faces
        if max(abs(v.co.x) + abs(v.co.y) for v in e.verts) < 0.3 or {f[b.part], g[b.part]} & {b.ids["team"], b.ids["field"], b.ids["crystal"], b.ids["shard"]}:
            continue
        if side(f) != side(g) or (f[b.part] == slot) != (g[b.part] == slot) or (f[b.part] == g[b.part] == slot and e.calc_face_angle(0) > 0.9):
            e.seam = True
    bmesh.ops.translate(b.bm, vec=(*AT, 0), verts=b.bm.verts[:])


def walls(b, damaged):
    foot(b)
    for k, z in enumerate(JOINTS_Z):
        joint(b, z, last=k == 2)
        if k < 2:
            storey(b, z + GAP, JOINTS_Z[k + 1])
    crystal(b, damaged)
    if damaged:
        # The sign on the left fell off; its place is a crater.
        wound(b, FACE, 0.60, 0.13, ("stone",), seed=11, away=(0, 0.82, -0.45), squash=(1.0, 1.0, 1.0), cuts=4)
        wound(b, CORNER, 1.08, 0.12, ("stone", "lip"), seed=12, away=(0.7, 0.7, 0.0), squash=(1.0, 1.0, 1.12), cuts=4, lining=False, over=JOINTS_Z[0] + GAP)
        from mathutils import Vector
        # The thickness of the far wall would stand alone beside the step in the outline.
        b.bm.faces.ensure_lookup_table()
        for f in [f for f in b.bm.faces if f[b.part] == b.ids["torn"] and f.calc_center_median().y > f.calc_center_median().x + 0.35 and (f.calc_center_median() - Vector(CORNER)).length < 3.2]:
            b.bm.faces.remove(f)
        bite(b)
        wound(b, LOW, 0.46, 0.10, ("stone",), seed=13, away=(0, 0.8, -0.5), cuts=4)
        wound(b, RIBS, 0.86, 0.36, ("stone",), seed=14, away=(-0.8, 0, -0.5), squash=(1, 1.15, 0.85), cuts=4)
        # Steel ribs behind the broken plates.
        for u in (0.62, 1.02, 1.42):
            b.beam(on_face(1, u, 0.78, -0.15), on_face(1, u * 0.93, 1.98, -0.13), 0.07, 0.09, "beam")
        for z in (1.10, 1.52):
            b.beam(on_face(1, 0.30, z, -0.17), on_face(1, 1.95, z, -0.17), 0.06, 0.08, "beam")
    for side in range(4):
        if not (damaged and side == 0):
            sign(b, side)
    if damaged:
        # What broke off lies in front, inside the footprint.
        with b.at(loc=FALLEN - turned() @ on_face(0, 0, SIGN[0]), rot=TURN):
            sign(b, 0, loose=True)
        rubble(b, ((-1.72, -3.66, 0.20, "team"), (0.72, -3.74, 0.13, "team"), (-2.30, -3.62, 0.28, "stone"), (-2.75, -3.72, 0.18, "stone"), (-3.20, -3.35, 0.26, "stone"),
                   (-1.20, -3.80, 0.16, "stone"), (0.85, -3.62, 0.22, "stone"), (3.62, 1.35, 0.30, "stone"), (3.70, 0.55, 0.17, "stone"), (3.66, 2.10, 0.20, "stone"),
                   (3.75, -0.80, 0.14, "stone"), (-0.55, -3.45, 0.14, "crystal"), (1.40, -3.70, 0.12, "crystal")), seed=4)


CHASE = {"seconds": 2.74, "steps": 16, "row_delay": 0, "energy": 1.4, "warm": (0.55, 0.05, 0.02), "flash": (1.0, 0.16, 0.08), "pale": (1.0, 0.12, 0.06), "flare": (0.14, 0.012, 0.005), "deep": (0.55, 0.03, 0.01)}
# What still shines of the damaged one, per wall (left, right) and joint: shares of the way along the wall, from the left as seen from outside.
LIT = {(0, 0): ((0.17, 0.34), (0.42, 0.47), (0.55, 0.71), (0.78, 0.88)), (1, 0): ((0.05, 0.10), (0.16, 0.36), (0.48, 0.60), (0.68, 0.72), (0.84, 1.0)),
       (0, 1): ((0.06, 0.28), (0.66, 0.79), (0.90, 1.0)), (1, 1): ((0.0, 0.08), (0.18, 0.32), (0.48, 0.74)), (0, 2): ((0.08, 0.36), (0.66, 0.84)), (1, 2): ((0.12, 0.40), (0.62, 0.90))}


def lights(b, damaged):
    """The joints glow up together and fade. The lamp is the middle of a strip, so the strips overlap."""
    n = unit((0, -SLOPE, 1))
    for k, z in enumerate(JOINTS_Z):
        z += GAP / 2
        long = 2 * half(z) - 0.10
        count = max(3, round(long / (0.22 if damaged else 0.62)))
        for side in range(4):
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            for i in range(count):
                t = (i + 0.5) / count
                if damaged and not any(lo <= t <= hi for lo, hi in LIT[side % 2, k]):
                    continue
                p = on_face(side, (t - 0.5) * long, z, 0.01) + (*AT, 0)
                b.glow(p, (c * n[0] - s * n[1], s * n[0] + c * n[1], n[2]), long / count / 0.35, 0.29, 0)


# ---- paint ---------------------------------------------------------------------------------------------------

def cracks(t, side, start, seed, count=4, long=1.0, turn=None):
    """Branching cracks that run out from a wound on one wall, as weights. start: (u, height, radius)."""
    from scipy.spatial import cKDTree

    from paint_lib import step

    rng = np.random.default_rng(seed)
    spots, wide = [], []

    def run(u, v, a, reach, w):
        n = max(3, int(reach / 0.09))
        for i in range(n):
            a += rng.uniform(-0.55, 0.55)
            q = np.linspace(0, 1, 12)[:, None]
            to = np.array((u + 0.09 * math.cos(a), v + 0.09 * math.sin(a)))
            spots.append(np.array((u, v)) * (1 - q) + to * q)
            wide.append(np.full(12, w * (1 - 0.85 * i / n)))
            u, v = to
            if w > 0.008 and i == n // 3:
                run(u, v, a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.0), reach * 0.45, w * 0.6)

    u0, z0, r0 = start
    for i in range(count):
        a = math.tau * (i + rng.uniform(-0.28, 0.28)) / count + seed if turn is None else turn[i]
        run(u0 + 0.8 * r0 * math.cos(a), z0 / 0.82 + 0.8 * r0 * math.sin(a), a, long * rng.uniform(0.8, 1.2), 0.016)
    c, k = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
    u, v = c * (t.p[:, 0] - AT[0]) + k * (t.p[:, 1] - AT[1]), t.p[:, 2] / 0.82  # up the slope
    d, i = cKDTree(np.concatenate(spots)).query(np.stack([u, v], 1), distance_upper_bound=0.05, workers=8)
    w = np.append(np.concatenate(wide), 0.001)[i]
    return step(w + 0.004, w - 0.004, np.minimum(d, 1)).astype(np.float32)


# Courses of plates on each side, for the foot and the two storeys: heights of the joints between courses, in metres up the slope from the lower
# edge of the storey, and for every course the joints across it, in metres from the middle. Widths from 0.7 to 2.6 m; no two courses are alike.
COURSES = (
    (((0.0, 9.0), ((-2.35, 0.55, 1.95),)), ((0.0, 0.62, 9.0), ((-1.70, 0.10, 2.05), (-2.05, -0.75, 1.30))), ((0.0, 1.18, 9.0), ((-1.05, 1.15), (0.0,)))),
    (((0.0, 9.0), ((-1.55, 2.30),)), ((0.0, 0.98, 9.0), ((-2.20, -0.45, 1.55), (-1.30, 0.85))), ((0.0, 1.18, 9.0), ((-1.15, 1.05), (0.0,)))),
    (((0.0, 9.0), ((-1.9, 0.2, 2.2),)), ((0.0, 0.80, 9.0), ((-1.2, 1.7), (-2.0, 0.3))), ((0.0, 1.18, 9.0), ((-1.1, 1.1), (0.0,)))),
    (((0.0, 9.0), ((-0.9, 1.6),)), ((0.0, 0.70, 9.0), ((-2.0, 0.4), (-0.7, 1.2))), ((0.0, 1.18, 9.0), ((-1.1, 1.1), (0.0,)))),
)
TONES = (0.0, 3.5, -3.0, 1.5, -1.5, 4.5, -4.0, 2.0)


def skin(t, side, upright):
    """Paint of one slope: plates, dirt under the joints, rust along the corners."""
    import materials as m
    from materials_nod import nod_grime
    from paint_lib import noise, step

    x, y, z = t.p[:, 0] - AT[0], t.p[:, 1] - AT[1], t.p[:, 2]
    here = t["stone"] & (upright == side)
    c, k = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
    rise = math.hypot(1, 1 / SLOPE)
    floors = (0.0, JOINTS_Z[0] + GAP, JOINTS_Z[1] + GAP, 9.0)
    for level, (heights, across) in enumerate(COURSES[side]):
        s = here & (z >= floors[level] - (0.2 if level == 0 else 0)) & (z < floors[level + 1])
        u, v = c * x[s] + k * y[s], (z[s] - floors[level]) * rise
        layout = []
        for row, joints in enumerate(across):
            ends = (-9.0, *joints, 9.0)
            v0 = -9.0 if row == 0 else heights[row]
            for i, (u0, u1) in enumerate(zip(ends, ends[1:])):
                layout.append((u0, u1, v0, heights[row + 1], "nod_main", -24 + TONES[(3 * side + 5 * level + 2 * row + 3 * i) % 8]))
        m.plates(t, s, u, v, layout)
        t.h[s] *= 0.4  # else the seams catch the light as pale lines
        nod_grime(t, s, u, -v, 0.6, seed=3 * side + level, broad=1.5)
        # Rust runs down from the upper edge in tongues of very different length; olive spreads round it.
        top = (JOINTS_Z[level] - z[s]) * rise
        q = np.stack([u, u * 0 + 7.7 * side + level, top * 0.45], 1).astype(np.float32)
        lane = 0.65 * noise(q, (0.95, 1, 1.1), 4, 45) + 0.35 * noise(q, (3.6, 1, 2.2), 4, 47)
        tongue = step(1.45, 0.05, top + 1.9 * (0.60 - lane) * 3) * step(0.47, 0.56, lane)
        speck = step(0.36, 0.60, noise(q, (22, 1, 9), 3, 46))
        m.smudge(t, s, "gdi_olive", 0.34 * step(0.44, 0.62, 0.7 * lane + 0.3 * noise(q, (3, 1, 3), 3, 48)) * step(1.9, 0.2, top))
        t.col[s] = tint(t.col[s], (92, 54, 14), 0.68 * tongue * (0.25 + 0.75 * speck))
        # The corners are rubbed bare and rusty.
        beside = half(z[s]) - np.abs(u)
        corner = step(0.52, 0.03, beside + 0.75 * (noise(np.stack([u, u * 0 + 5.3 * side + 0.9 * level, z[s] * 0.35], 1).astype(np.float32), (2.6, 1, 1.7), 4, 41) - (0.46 if side % 2 else 0.36)))
        t.col[s] = tint(t.col[s], (92, 58, 18), 0.66 * corner * (0.25 + 0.75 * speck))
        m.darken(t, s, -9 * step(0.05, 0.015, beside + 0.05 * (noise(t.p[s], 8, 3, 50) - 0.5)) * step(0.42, 0.58, noise(t.p[s], 3.2, 3, 51)))


def tint(c, to, w):
    from paint_lib import mix, rgb

    return mix(c, rgb(*to), np.asarray(w, np.float32))


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, nod_black, nod_steel, unround
    from paint_lib import fractures, mix, noise, rgb, step
    from scipy.spatial import cKDTree

    unround(t)
    p, n = t.p, t.n
    x, y, z = p[:, 0] - AT[0], p[:, 1] - AT[1], p[:, 2]
    upright = np.where(np.abs(y) > np.abs(x), np.where(y < 0, 0, 2), np.where(x > 0, 1, 3))
    for side in range(4):
        skin(t, side, upright)
    s = t["lip"]
    nod_steel(t, s, "nod_panel", -26, 0.8)
    m.darken(t, s, 14 + 10 * (upright[s] == 1) - 4 * step(0.45, 0.60, noise(p[s], (2.5, 2.5, 2.5), 3, 53)))
    nod_steel(t, t["beam"], "machinery", 4)
    nod_steel(t, t["torn"], "machinery", -10)
    m.finish(t, t["stone lip beam"])
    s = t["stone"]  # matt: bare metal on so large a slope mirrors the whole sky
    t.metal[s], t.rough[s] = 0, np.clip(0.86 + 0.14 * (noise(p[s], 3.0, 3, 54) - 0.5), 0.78, 0.95)
    m.darken(t, s, 9 + 5 * (upright[s] == 1))  # the side in the shade is the darker one in the sprite
    foot_ = s & (z < 0.62)  # rusty dirt where it stands in the ground, ragged upwards
    a = np.where(upright[foot_] % 2 == 0, x[foot_], y[foot_]) / np.maximum(np.abs(np.where(upright[foot_] % 2 == 0, y[foot_], x[foot_])), 1e-3)
    ground = np.zeros(int(foot_.sum()))
    for side in range(4):
        one = upright[foot_] == side
        ground[one] = np.vectorize(lambda v: buried(side, v), otypes=[float])(np.clip(a[one] * (1, 1, -1, -1)[side], -1, 1))  # noqa: B023
    q = p[foot_]
    over = z[foot_] - ground + 0.34 * (noise(q, (5.0, 5.0, 2.2), 4, 42) - 0.5)
    t.col[foot_] = tint(t.col[foot_], (64, 46, 22), 0.85 * step(0.16, 0.03, over) * (0.65 + 0.35 * noise(q, 24, 3, 43)))
    s = t["slot"]
    nod_steel(t, s, "machinery", -16)
    nod_black(t, s, 1.0)
    for zj in JOINTS_Z:  # a dull tube at its back; the light of the flashes is a model of its own
        w = step(0.030, 0.014, np.abs(z[s] - zj - 0.080)) * (np.maximum(np.abs(x[s]), np.abs(y[s])) < half(z[s]) - 0.05)
        t.col[s] = mix(t.col[s], rgb(34, 13, 12), w)
    s = t["team"]
    calm_red(t, s, 2, ((AT[0] + 0.45, AT[1] - 1.5, 2.65, 0.28), (AT[0] + 1.6, AT[1] - 0.45, 2.7, 0.22)), 3)
    low = (z < 1.5) & s  # the one that fell off lies towards the sky, which would make it pink
    m.darken(t, low, 8)
    t.rough[low], t.ao[low] = 0.95, 0.45
    nod_steel(t, t["field"], "machinery", -16)
    nod_black(t, t["field"], 0.6)
    # Crystal: dark blue glass; the lower part mirrors the ground.
    s = t["crystal"]
    k = (z[s] - CAP[0]) / (CAP[2] - CAP[0])
    side_u = np.minimum(np.abs(x[s]), np.abs(y[s])) / np.maximum(np.maximum(np.abs(x[s]), np.abs(y[s])), 1e-3)
    lead = np.where(np.abs(n[s, 1]) > np.abs(n[s, 0]), x[s], -y[s]) / np.maximum(np.maximum(np.abs(x[s]), np.abs(y[s])), 1e-3)
    horizon = step(0.02, -0.02, k - 0.30 - 0.20 * lead)
    c = mix(rgb(46, 46, 108), rgb(92, 92, 160), step(0.3, 1.0, k))
    c = mix(c, rgb(84, 84, 112), 0.9 * horizon)
    rim = np.maximum(step(0.93, 0.985, side_u) * (k > 0.04), step(0.075, 0.05, k) * (k > 0.0))
    c = mix(c, rgb(150, 150, 235), 0.75 * rim)
    t.col[s] = c * ((0.92 + 0.16 * noise(p[s], 3, 3, 43)) * np.where(upright[s] == 1, 0.52 - 0.18 * horizon, 1.0))[:, None]
    t.glow[s] = mix(rgb(8, 8, 26), rgb(5, 5, 10), horizon) * ((1 + 1.2 * rim) * np.where(upright[s] == 1, 0.5, 1.0))[:, None]
    t.rough[s], t.metal[s] = np.where(upright[s] == 1, 0.30, 0.10), 0.0
    s = t["shard"]
    t.col[s] = mix(rgb(30, 30, 72), rgb(74, 74, 140), noise(p[s], 9, 3, 44))
    t.rough[s] = 0.35
    if variant != "damaged":
        return
    s = t["torn"]
    # Bent plate round a small black middle; only the field with the ribs, and the deep of the bite, are black all over.
    q = np.stack([x[s], y[s], z[s]], 1)
    far = lambda at, r_: np.linalg.norm(q - np.array(at), axis=1) / r_  # noqa: E731
    rough = 0.22 * (noise(p[s], 7, 3, 62) - 0.5)
    black = np.maximum(step(0.46, 0.26, far(FACE, 0.60) + rough), step(0.42, 0.22, far(LOW, 0.46) + rough))
    black = np.maximum(black, np.maximum(step(1.30, 1.20, far(RIBS, 0.86)), 0.9 * step(1.5, 0.9, far((-2.0, -2.0, 1.4), 1.0) + rough)))
    m.coat(t, s, "nod_main", -34, 5)
    m.retint(t, s, to=(80, 2.0))
    m.darken(t, s, 8 * (noise(p[s], 4, 3, 63) - 0.5))
    t.metal[s], t.rough[s], t.ao[s] = 0, 0.96, np.maximum(t.ao[s], 0.4)
    nod_black(t, s, 0.95 * black)
    t.metal[s] = 0
    whole = t["stone lip team field"]
    d, _ = cKDTree(p[s][::5]).query(p[whole], distance_upper_bound=1.2, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d + 0.05)
    crack = np.maximum.reduce([cracks(t, 0, (0.0, FACE[2], 0.60), 4, 5, 0.95), cracks(t, 0, (LOW[0], LOW[2], 0.46), 7, 4, 1.0), cracks(t, 1, (RIBS[1], RIBS[2], 0.86), 9, 4, 0.8),
                               cracks(t, 0, (-2.70, 1.12, 0.60), 3, 3, 0.9, (0.75, 0.15, -0.35))])
    m.cracks(t, slice(None), (crack * (t["stone"] & (upright < 2))).astype(np.float32))
    vein = fractures(p * (0.62, 0.62, 0.62) - (0, 0, 2.2)) * t["crystal"]
    t.col[:] = mix(t.col, rgb(20, 20, 62), 0.75 * vein)


# ---- used by the Montauk ------------------------------------------------------------------------------------

def grimy(t, sel, colour, rust=1.0, wear=1.0, scale=1.0):
    """Dark plate or stone of the large Nod buildings: olive and brown runs from above, worn edges, dust low down."""
    from paint_lib import mix, noise, rgb, step

    q = t.p[sel]
    k = scale
    fine, big = noise(q, 21 * k, 3, 2), noise(q, 1.2 * k, 4, 1)
    runs = noise(q, (3.6 * k, 3.6 * k, 0.55 * k), 4, 3)
    c = mix(colour * 0.84, colour * 1.18, big)
    c = mix(c, rgb(74, 66, 34), 0.62 * rust * step(0.50, 0.70, noise(q, (2.0 * k, 2.0 * k, 0.8 * k), 4, 4)))
    c = mix(c, rgb(112, 72, 34), 0.62 * rust * step(0.58, 0.76, runs))
    c = mix(c, colour * 0.45, 0.6 * step(0.55, 0.15, t.ao[sel]))
    c = mix(c, np.minimum(colour * 1.9, 1), 0.60 * wear * t.edge[sel] * step(0.35, 0.6, fine))
    t.col[sel] = c * (0.88 + 0.24 * fine)[:, None]
    t.rough[sel] = 0.68 + 0.24 * (runs - 0.5)
    t.metal[sel] = 0.25
    t.h[sel] += 0.0018 * fine
