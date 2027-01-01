"""EMP cannon (NAPULS), 2x2 cells. GDI uses the same design with a different badge.

After Westwood's two renders and their sketch: a steel cone, open towards the front, with four separate thick leaves laid over it
at the sides and the back, deep gaps between them; a stepped drum stands in its collar; between the two front corners a sloping
plate with the emblem and a small vaulted hatch. The turret follows the original's voxel model (PULSCAN), wide, heavy
and right on the drum: two thick plates, quarter discs that hang down beside the drum, and between them the cannon, almost level; its cowl, pods
and muzzle come from the renders. Size on the ground, height and the owner's colour on the drum come from the sprite.
The front with emblem and hatch looks along -Y, to the player's lower left. The origin of the turret lies at the height of the
muzzle, so that the shot leaves the barrel."""
import math

import numpy as np

from buildup_poses import GONE, Bone, grow, mix, move, ramp, rise, turn

NAME = "nod_emp_cannon"
FOLDER, ART = "structures/nod", "structures/nod/nod_emp_cannon_art.tres"
SIZE = {"": 1024, "damaged": 1024, "turret": 1024}
VARIANTS = ("", "damaged", "turret")
PARTS = ["leaf", "leaf2", "edge", "rim", "inner", "team", "front", "hood", "hatch", "sign", "steel", "gun", "cowl", "muzzle", "bore", "hose", "dark", "lens", "torn", "burnt", "cheek", "cheek2", "axle", "core"]
AO_IN_COLOUR = 0.0
BEVEL = 0.010
SHARP = 26.0
TOP = 1.08  # upper side of the drum
TILT = 3.0  # how far the barrel looks up
GUN = 1.20  # size of the cannon; all its measures below are for 1.0
JOINT = (-0.06, 0.45)  # y and z of the axle of the cannon, above the drum
MUZZLE = 1.05  # from the axle along the barrel
REACH = JOINT[0] + GUN * (MUZZLE * math.cos(math.radians(TILT)) + 0.03 * math.sin(math.radians(TILT)))
RING = (0.0, 0.0, round(TOP + JOINT[1] + GUN * (MUZZLE * math.sin(math.radians(TILT)) - 0.03 * math.cos(math.radians(TILT))), 3))
# Side plate, y and z above the drum, from the lower front corner up, back and round below.
CHEEK = [(0.60, -0.03), (0.605, 0.05), (0.14, 0.53), (0.05, 0.565), (-0.82, 0.565), (-0.86, 0.50), (-0.83, 0.33), (-0.71, 0.15), (-0.51, 0.01), (-0.24, -0.08), (0.06, -0.110), (0.34, -0.100), (0.53, -0.070)]
SOCKETS = [("main", "turret", RING, round(REACH, 2))]
# The game hides a turret during the buildup, so the clip is made of both models.
SOURCES = [(NAME, "", np.eye(4), [], lambda bone, part, c: bone), (NAME, "turret", move(*RING), [], lambda bone, part, c: bone)]
SIGN = 0.42  # width of the emblem
SIGN_AT = 0.735
PLATE = 1.13  # where the plate between the front corners meets the ground
# Outline of paint_lib.nod_shield(), which can't be imported in Blender.
NOD_FRAME = ((34.7, 8.1), (65.2, 8.1), (99.9, 65.6), (83, 91.9), (17.1, 91.9), (0.1, 65.6))

OPEN = 25  # half the opening of the cone at the front, degrees
FOOT = [(OPEN, 1.76), (36, 1.70), (50, 1.60), (62, 1.48), (76, 1.36), (92, 1.38), (110, 1.42), (130, 1.34), (150, 1.24), (165, 1.28), (180, 1.30)]
# Per leaf: from, to (degrees), how far it reaches at either side, how far from the middle it starts. Traced; the pair at the back starts right at the collar.
LEAVES = {f"leaf{s * k}": (s * a0, s * a1, r0 - 0.07 * (s < 0), r1, top, part) for k, a0, a1, r0, r1, top, part in ((1, 60, 94, 1.82, 1.62, 0.90, "leaf2"), (2, 130, 161, 1.66, 1.78, 0.74, "leaf")) for s in (1, -1)}
# Holes of the damaged version: bone, part, middle, radius along x, y, z, a point under the skin, how deep one looks into it.
HOLES = (("cone", "leaf", (0.78, -0.92, 0.42), (0.21, 0.24, 0.24), (0.30, -0.35, 0.0), 0.30), ("cone", "leaf", (-0.86, -0.90, 0.38), (0.24, 0.26, 0.26), (-0.30, -0.35, 0.0), 0.30),
         ("leaf1", "leaf2", (1.20, -0.30, 0.36), (0.26, 0.30, 0.24), (0.50, -0.12, -0.1), 0.24), ("leaf2", "leaf", (0.72, 1.02, 0.42), (0.20, 0.22, 0.20), (0.3, 0.4, 0.0), 0.20))


def lip(angle):
    """Height of the collar; angle from the front."""
    return float(np.interp(abs(angle), (0, 22, OPEN, 45, 90, 134, 160, 180), (0.52, 0.52, 0.84, 0.90, 0.94, 0.95, 0.92, 0.88)))


def polar(angle, r, z):
    a = math.radians(angle - 90)
    return (r * math.cos(a), r * math.sin(a), z)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def foot(angle):
    return float(np.interp(abs(angle), *zip(*FOOT)))


def slope(angle, r):
    """Height of the cone at the distance r."""
    return (lip(angle) - 0.02) * max(0.0, (foot(angle) - r) / (foot(angle) - 0.645))


def cone(b):
    """The cone from the collar to the ground, its pale rim, the inside, and the cheeks beside the front plate."""
    b.bone = "cone"
    half = [a for a, _ in FOOT]
    angles = half + [360 - a for a in half[-2::-1]]
    last = len(angles) - 1
    rows = []
    for s in (1.0, 0.72, 0.40, 0.0):
        row = []
        for a in angles:
            q = a if a <= 180 else a - 360
            r = mix(0.645, foot(q), s)
            row.append(b.bm.verts.new(polar(q, r, slope(q, r))))
        rows.append(row)
    for dr, dz in ((0.640, 0.0), (0.565, 0.0), (0.555, -0.03), (0.550, -0.55)):
        rows.append([b.bm.verts.new(polar(a, dr, lip(a if a <= 180 else 360 - a) + dz)) for a in angles])
    parts = ["leaf", "leaf", "leaf", "rim", "rim", "inner", "inner"]
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(last):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), parts[k])
            if k in (2, 4):
                b._seam(hi[i], hi[i + 1])
        for i in (5, 10, 15):
            b._seam(lo[i], hi[i])
    for s in (1, -1):
        i = 0 if s > 0 else last
        edge = [rows[k][i] for k in range(5)]
        low = [b.bm.verts.new((s * mix(0.27, 0.42, t), -mix(0.60, PLATE, t), mix(0.50, -0.01, t))) for t in (1.0, 0.70, 0.38, 0.0, -0.06)]
        for k in range(4):
            quad = (low[k], edge[k], edge[k + 1], low[k + 1])
            b.face(quad if s > 0 else quad[::-1], "edge")
            b._seam(edge[k], edge[k + 1])
        cap = (low[4], edge[4], rows[5][i])
        b.face(cap if s > 0 else cap[::-1], "rim")


def leaf(b, a0, a1, r0, r1, top_r, part):
    """Thick plate over the cone: starts halfway up with a pale step, its corners reach much further than the cone."""
    s = 1 if a1 > a0 else -1
    us = (0.0, 0.33, 0.67, 1.0)
    top_z = max(slope(mix(a0, a1, u), top_r) for u in us) + 0.065
    rows = []
    for t in (1.0, 0.66, 0.33, 0.0):
        rows.append([b.bm.verts.new(polar(mix(a0, a1, u), mix(top_r, mix(r0, r1, u) - 0.10 * math.sin(math.pi * u), t), mix(top_z, 0.012, t))) for u in us])
    rows.append([b.bm.verts.new(polar(mix(a0, a1, u), top_r - 0.055, top_z - 0.004)) for u in us])
    rows.append([b.bm.verts.new(polar(mix(a0, a1, u), top_r - 0.075, slope(mix(a0, a1, u), top_r - 0.075) - 0.02)) for u in us])

    def face(v, p):
        b.face(v if s > 0 else v[::-1], p)

    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(3):
            face((lo[i], lo[i + 1], hi[i + 1], hi[i]), part if k < 3 else "rim")
            if k == 3:
                b._seam(lo[i], lo[i + 1])
    for side, a in ((0, a0), (-1, a1)):
        line = [row[side] for row in rows[:5]]
        base = [b.bm.verts.new(polar(a, r, slope(a, r) - 0.03)) for r in (math.hypot(v.co.x, v.co.y) for v in line)]
        for k in range(4):
            quad = (line[k], line[k + 1], base[k + 1], base[k])
            face(quad[::-1] if side else quad, "edge")
            b._seam(line[k], line[k + 1])


def drum(b):
    b.bone = "drum"
    b.lathe((0, 0, 0), [(0.490, 0.18, "team"), (0.500, 0.56, "team"), (0.530, 0.585, "team"), (0.530, 0.700, "team"), (0.505, 0.720, "team"), (0.505, 0.800, "team"), (0.530, 0.820, "team"), (0.530, 0.955, "team"),
                        (0.520, TOP - 0.060, "team"), (0.470, TOP - 0.004, "team"), (0.0, TOP - 0.004, "team")], 24)


SLANT = math.atan2(0.555, PLATE - 0.61)
SIN, COS = math.sin(SLANT), math.cos(SLANT)


def front(b, badge):
    """Plate between the front corners, with emblem and hatch."""
    b.bone = "front"

    def at(r, x, up=0.0):
        z = np.interp(r, (0.58, PLATE - 0.03), (0.575, 0.02))
        return np.array((x, -r, z)) + np.array((0, -SIN, COS)) * up

    b.prism([(-0.44, -PLATE, -0.01), (0.44, -PLATE, -0.01), (0.31, -0.5, 0.0), (-0.31, -0.5, 0.0)], [(-0.43, 0.02 - PLATE, 0.01), (0.43, 0.02 - PLATE, 0.01), (0.29, -0.58, 0.575), (-0.29, -0.58, 0.575)], "front")
    # A dark shelf from the plate to the drum: no ground shows in the gap beside the drum.
    b.face([b.bm.verts.new(q) for q in ((-0.30, -0.585, 0.571), (0.30, -0.585, 0.571), (0.30, -0.34, 0.545), (-0.30, -0.34, 0.545))], "dark")
    b.bone = "sign"
    low, high = [[tuple(at(SIGN_AT + (y - 50) / 100 * SIGN * k * COS, (x - 50) / 100 * SIGN * k, up)) for x, y in badge[::-1]] for k, up in ((1.0, -0.01), (0.97, 0.026))]
    b.loft([low, high], "sign", floor=False)
    # Hatch: a short vault with the door set back in it.
    b.bone = "front"
    arch = [(0.16 * math.cos(a), 0.10 + 0.13 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]
    outer = [(0.17, 0.0)] + arch + [(-0.17, 0.0)]
    inner = [(x * 0.80, max(0.0, z - (0.030 if z > 0.0 else 0))) for x, z in outer]
    y0, y1, y2 = -1.215, -0.84, -1.12
    for rows, part in ((((outer, y1), (outer, y0)), "hood"), (((outer, y0), (inner, y0)), "rim"), (((inner, y0), (inner, y2)), "dark")):
        lo, hi = ([b.bm.verts.new((x, y, z)) for x, z in line] for line, y in rows)
        for i in range(len(outer) - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), part)
            b._seam(lo[i], lo[i + 1])
            b._seam(hi[i], hi[i + 1])
    b.face([b.bm.verts.new((x, y2, z)) for x, z in inner[::-1]][::-1], "hatch")


def along(b, x, z, profile, segs):
    """Turned part along +Y: profile [(radius, y, part)], from the back to the front."""
    with b.at(loc=(x, 0, z)), b.at(rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), profile, segs)


def turret(b):
    from asset_lib import rect_y

    b.bone = "seat"
    b.lathe((0, 0, 0), [(0.445, -0.02, "steel"), (0.445, 0.035, "steel"), (0.425, 0.050, "gun"), (0.0, 0.050, "gun")], 20)
    jy, jz = JOINT
    # Cradle across the turntable, right under the cannon.
    b.prism([(-0.47, -0.42, 0.04), (0.47, -0.42, 0.04), (0.47, 0.30, 0.04), (-0.47, 0.30, 0.04)], [(-0.47, -0.36, 0.11), (0.47, -0.36, 0.11), (0.47, 0.22, 0.11), (-0.47, 0.22, 0.11)], "gun")
    my, mz = -0.16, 0.25  # middle of the plate
    for mirror in (False, True):
        with b.at(mirror=mirror):
            b.bone = "plates"
            # The plate: thick, its field set back behind a broad border.
            b.loft([[(x, my + (y - my) * k, mz + (z - mz) * k) for y, z in CHEEK] for x, k in ((0.450, 0.97), (0.465, 1.0), (0.635, 1.0), (0.650, 0.975), (0.650, 0.84), (0.622, 0.81))],
                   ["cheek", "cheek", "cheek", "cheek", "dark"], top="cheek2")
            b.box((0.632, -0.50, 0.35), (0.060, 0.230, 0.130), "steel", taper=0.010)
            # Axle block in the notch between plate and cannon.
            with b.at(loc=(0, jy, jz), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.150, 0.28, "axle"), (0.150, 0.655, "axle"), (0.125, 0.690, "axle"), (0.065, 0.690, "dark"), (0.050, 0.672, "dark"), (0.0, 0.672, "dark")], 14)
            b.bone = "hoses"
            # Piston that lifts the barrel, thick hoses round the back.
            b.tube([(0.20, 0.25, 0.06), (0.17, 0.44, 0.19)], 0.045, 8, "gun")
            b.tube([(0.17, 0.42, 0.175), (0.14, 0.58, 0.30)], 0.032, 8, "muzzle")
            b.tube([(0.15, -0.36, 0.70), (0.16, -0.56, 0.70), (0.165, -0.67, 0.63), (0.17, -0.73, 0.50), (0.17, -0.72, 0.34), (0.165, -0.64, 0.20), (0.16, -0.52, 0.11), (0.15, -0.34, 0.07)], 0.050, 8, "hose")
    b.bone = "gun"
    # The cannon: round body with bands below, pale cowl on top, two pods, bright muzzle.
    with b.at(loc=(0, jy, jz), rot=(TILT, 0, 0), scale=GUN):
        along(b, 0, -0.030, [(0.0, -0.360, "dark"), (0.130, -0.355, "dark"), (0.150, -0.290, "gun"), (0.235, -0.240, "gun"), (0.280, -0.110, "gun"), (0.290, 0.040, "steel"), (0.304, 0.046, "steel"), (0.304, 0.086, "steel"),
                             (0.290, 0.092, "gun"), (0.290, 0.270, "steel"), (0.302, 0.276, "steel"), (0.300, 0.320, "steel"), (0.284, 0.326, "gun"), (0.264, 0.500, "steel"), (0.274, 0.506, "steel"), (0.268, 0.546, "steel"),
                             (0.250, 0.552, "gun"), (0.212, 0.780, "dark"), (0.180, 0.790, "dark"), (0.180, 0.820, "muzzle"), (0.212, 0.826, "muzzle"), (0.212, 0.900, "muzzle"), (0.165, MUZZLE - 0.03, "muzzle"), (0.150, MUZZLE, "muzzle"),
                             (0.095, MUZZLE, "bore"), (0.075, 0.900, "bore"), (0.0, 0.900, "bore")], 18)
        cowl = [(-0.300, 0.150, 0.030, 0.170), (-0.180, 0.250, 0.000, 0.285), (0.060, 0.306, -0.020, 0.322), (0.300, 0.298, -0.020, 0.304), (0.560, 0.244, 0.000, 0.242), (0.770, 0.200, 0.020, 0.180)]
        b.loft([rect_y(0, y, (lo + hi) / 2, hx, (hi - lo) / 2, min(hx, hi - lo) * 0.30) for y, hx, lo, hi in cowl], "cowl")
        b.loft([rect_y(0, y, z, hx, 0.020, 0.008) for y, z, hx in ((-0.12, 0.316, 0.090), (0.06, 0.334, 0.105), (0.30, 0.316, 0.100), (0.52, 0.263, 0.075))], "gun")
        for s in (-1, 1):
            along(b, 0.262 * s, 0.150, [(0.0, -0.100, "gun"), (0.070, -0.095, "gun"), (0.102, 0.000, "gun"), (0.106, 0.200, "gun"), (0.112, 0.206, "steel"), (0.112, 0.300, "steel"), (0.086, 0.330, "muzzle"), (0.066, 0.400, "muzzle"),
                                        (0.044, 0.404, "lens"), (0.0, 0.420, "lens")], 12)
            b.box((0.255 * s, 0.330, -0.150), (0.090, 0.300, 0.110), "steel", floor=True, taper=0.012)


def shape(b, variant, *, badge=NOD_FRAME):
    if variant == "turret":
        with b.at(loc=(0, 0, TOP - RING[2])):
            turret(b)
        return
    damaged = variant == "damaged"
    first = len(b.bm.faces)
    cone(b)
    if damaged:
        holes(b, "cone", first)
    drum(b)
    front(b, badge)
    for name, (a0, a1, r0, r1, top, part) in LEAVES.items():
        b.bone = name
        first = len(b.bm.faces)
        leaf(b, a0, a1, r0, r1, top, part)
        if damaged:
            holes(b, name, first)
    if damaged:
        b.bone = "cone"
        for k, line in enumerate((((0.64, -1.00, 0.36), (0.74, -0.90, 0.35), (0.80, -0.80, 0.28)), ((0.96, -0.70, 0.38), (0.90, -0.74, 0.39)), ((-0.70, -0.76, 0.52), (-0.80, -0.80, 0.44), (-0.84, -0.80, 0.33)), ((-1.02, -0.92, 0.22), (-0.96, -0.88, 0.30)),
                                  ((1.00, -0.12, 0.47), (1.08, -0.22, 0.40), (1.12, -0.30, 0.28)), ((1.36, -0.50, 0.17), (1.27, -0.42, 0.23)))):
            stump(b, line, 0.050, 0.055, seed=k)
        rubble(b, ((-1.10, -1.52, 0.22, "rim"), (-0.72, -1.62, 0.13, "rim"), (-1.42, -1.26, 0.17, "rim"), (0.52, -1.78, 0.15, "rim"), (0.86, -1.70, 0.09, "torn"), (1.50, -1.18, 0.15, "leaf2"), (1.36, -1.34, 0.10, "edge"),
                   (1.74, 0.12, 0.16, "rim"), (1.62, 0.36, 0.08, "torn"), (-0.30, -1.32, 0.09, "leaf")))


def holes(b, bone, first):
    for k, (where, part, at, size, middle, deep) in enumerate(HOLES):
        if where == bone:
            tear(b, first, part, at, size, 5 + k, middle)
            pocket(b, np.array(middle), deep)


def tear(b, first, part, centre, size, seed, middle, thick=0.06, cuts=2):
    """Breaks a hole through the thin skin made since face number `first`: straight, sharp corners, and the thickness of the plate all round.
    centre, size: metres (size: radius along x, y, z); middle: a point under the skin."""
    import bmesh
    from mathutils import Vector

    bm, rng = b.bm, np.random.default_rng(seed)
    c, r = np.array(centre, float), np.array(size, float)
    spikes = rng.uniform(0.72, 1.22, 11)

    def dist(co):
        d = (np.array(co) - c) / r
        way = math.atan2(d[2] + 0.4 * d[1], d[0]) / math.tau * 11
        return float(np.linalg.norm(d)) / mix(spikes[int(way // 1) % 11], spikes[int(way // 1 + 1) % 11], way % 1)

    def mine():
        bm.faces.ensure_lookup_table()
        return [f for f in bm.faces[first:] if f[b.part] == b.ids[part] and min(dist(f.calc_center_median()), *(dist(v.co) for v in f.verts)) < 1.35]

    for _ in range(cuts):
        edges = {e for f in mine() for e in f.edges if e.calc_length() > 0.16}
        bmesh.ops.subdivide_edges(bm, edges=list(edges), cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in mine() if len(f.verts) > 3])
    inside = {f for f in mine() if dist(f.calc_center_median()) < 1}
    for _ in range(2):  # no single teeth
        inside |= {f for g in inside for e in g.edges for f in e.link_faces if f not in inside and f[b.part] == b.ids[part] and sum(any(h in inside for h in x.link_faces) for x in f.edges) > 1}
    border = [e for e in dict.fromkeys(e for f in inside for e in f.edges) if sum(f in inside for f in e.link_faces) == 1 and len(e.link_faces) == 2]
    down = {}
    for v in dict.fromkeys(v for e in border for v in e.verts):
        v.normal_update()
        way = (Vector(middle) - v.co).normalized()
        d = -v.normal if v.normal.dot(way) < 0 else v.normal
        out = v.co - Vector(c)
        out = (out - d * out.dot(d)).normalized()
        v.co += out * float(rng.uniform(-0.04, 0.03))
        down[v] = bm.verts.new(v.co + d * thick * float(rng.uniform(0.8, 1.5)) + out * -0.02)
    for e in border:
        f = next(f for f in e.link_faces if f not in inside)
        loop = next(x for x in f.loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, down[p], down[q]), "torn")
        b._seam(p, q)
    bmesh.ops.delete(bm, geom=list(inside), context="FACES")


def pocket(b, middle, deep):
    """A black hollow behind a hole made by tear(), so that no back of a sheet shows in there."""
    rims = [e for f in b.bm.faces if f[b.part] == b.ids["torn"] for e in f.edges if len(e.link_faces) == 1]
    verts = {v for e in rims for v in e.verts}
    hollow = sum((np.array(v.co) for v in verts), np.zeros(3)) / len(verts)
    way = unit(middle - hollow)
    floor = {v: b.bm.verts.new(tuple(mix(np.array(v.co), hollow, 0.10) + way * deep)) for v in verts}
    tip = b.bm.verts.new(tuple(hollow + way * (deep + 0.02)))
    for e in rims:
        loop = next(x for x in e.link_faces[0].loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, floor[p], floor[q]), "core")
        b.face((floor[q], floor[p], tip), "core")
        b._seam(p, q)


def stump(b, points, width, height, part="burnt", seed=0):
    """What is left of a broken bar: bent along the points, thinner towards its end, which is torn off slanting."""
    rng = np.random.default_rng(seed)
    points = [np.array(q, float) for q in points]
    rows = []
    for i, q in enumerate(points):
        d = unit(points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)])
        side = unit(np.cross((0, 0, 1.0), d))
        up = np.cross(d, side)
        k, last = mix(1.0, 0.55, i / (len(points) - 1)), i == len(points) - 1
        rows.append([tuple(q + side * u * width / 2 * k * rng.uniform(0.8, 1.2) + up * v * height / 2 * k * rng.uniform(0.8, 1.2) + d * last * rng.uniform(-0.07, 0.05)) for u, v in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    b.loft(rows, part)


def rubble(b, spots, seed=3):
    """Broken plates on the ground: (x, y, size, part)."""
    rng = np.random.default_rng(seed)
    for x, y, s, part in spots:
        turned, h = math.tau * rng.random(), s * rng.uniform(0.25, 0.45)
        line = [(math.cos(turned + math.tau * i / 5) * s * 0.55 * k, math.sin(turned + math.tau * i / 5) * s * 0.36 * k) for i, k in enumerate(rng.uniform(0.7, 1.2, 5))]
        lean = rng.uniform(-0.5, 0.5, 2)
        b.prism([(x + u, y + v, 0.0) for u, v in line], [(x + u * 0.86, y + v * 0.86, h + lean[0] * u + lean[1] * v) for u, v in line], part)


def skirt():
    """As in the original: the open cone comes up, the drum rises in it, the leaves lay themselves over it, then plate, hatch, emblem."""
    table = {"cone": Bone((0, 0, 0), rise(1.25, 0.6, 7.0)), "drum": Bone((0, 0, 0), lambda f: ((0, 0, -30.0 if f < 3 else mix(-1.05, 0.12, ramp(f, 4, 8, "smooth")) - 0.12 * ramp(f, 8, 9.5)), 0, (1, 1, 1))),
             "front": Bone((0, 0, 0), lambda f: ((0, 0.45 * (1 - ramp(f, 9, 12)), -30.0 if f < 8 else -0.60 * (1 - ramp(f, 8.5, 12))), 0, (1, 1, 1))),
             "sign": Bone((0, -SIGN_AT, 0.44), lambda f: ((0, 0, -30.0 if f < 17 else 0), 0, (max(0.05, ramp(f, 17, 19.5)),) * 3))}
    for name, (a0, *_) in LEAVES.items():
        a, e = (7.0, 10.5) if a0 > 0 else (8.5, 12.0)

        def pose(f, a=a, e=e):
            s = mix(0.60, 1, ramp(f, a, e, "smooth"))
            return (0, 0, -30.0 if f < a else -0.62 * (1 - ramp(f, a, e, "smooth"))), 0, (s, s, 1)

        table[name] = Bone((0, 0, 0), pose)
    return table


def unfold(f, table=skirt()):
    """The skirt as in the sprite; then the cannon, which the original has not in its pictures: turntable, plates that fold up, and the barrel, which
    grows between them upright and leans forward."""
    out = {}
    for name, bone in table.items():
        at, _, size = bone.pose(f)
        out[name] = move(*at) @ grow(*size, at=bone.pivot)
    s = lambda a, c: ramp(f, a, c, "smooth")  # noqa: E731
    k = s(10.5, 12.0)
    out["seat"] = grow(k, k, 1, (0, 0, TOP)) if k > 0 else GONE
    k = s(11.5, 14.0)
    out["plates"] = grow(mix(0.6, 1, k), mix(0.4, 1, k), k, (0, 0, TOP + 0.03)) if k > 0 else GONE
    axle = (0, JOINT[0], TOP + JOINT[1])
    k, lean = s(13.0, 16.0), s(14.5, 18.0)
    out["gun"] = turn("X", 80 * (1 - lean), axle) @ grow(*(mix(0.15, 1, k),) * 3, at=axle) if k > 0 else GONE
    k = s(17.0, 19.0)
    out["hoses"] = grow(1, mix(0.3, 1, k), k, (0, -0.30, TOP + 0.06)) if k > 0 else GONE
    return out


def buildup():
    return {"buildup": (2.0, 20, 4, unfold)}


# ---- paint ---------------------------------------------------------------------------------------------------

def olive(t, sel, around, down, base, k=1.0, hue=106, strong=12.0, seed=0, faded=1.0):
    """Olive steel of the cannon's skirt: dark, brushed along the slope as on Westwood's renders, washed pale in broad runs, dirt in long tongues.
    around, down: metres across the slope and along it."""
    import materials as m
    from materials_nod import nod_grime, nod_plates
    from paint_lib import noise, step

    p = t.p[sel]
    nod_plates(t, sel, around, down, (), base=base, seed=seed)
    q = np.stack([around, down * 0.09, np.zeros_like(around)], 1).astype(np.float32)
    broad, fine = noise(q + 3.1 * seed, 5.0, 4, 61), noise(q, 26.0, 3, 66)
    m.darken(t, sel, k * (18 * (0.5 - broad) + 17 * (0.5 - fine)) + 10 * k * step(0.53, 0.70, noise(p, (2.6, 2.6, 1.6), 4, 67)))
    m.darken(t, sel, -9 * faded * step(0.56, 0.72, noise(p + 9, (1.7, 1.7, 1.1), 4, 68)))
    nod_grime(t, sel, around, down, 0.7, seed=seed)
    m.retint(t, sel, to=(hue, strong), w=0.85)
    t.metal[sel], t.rough[sel] = 0.10, np.maximum(t.rough[sel], 0.60)  # flat plates of metal mirror the sun


def nod_badge(t, s, u, v):
    from materials_nod import calm_red
    from paint_lib import mix, nod_emblem, rgb, stamp

    sign = stamp(nod_emblem(1024), u, v)
    calm_red(t, s, 9, (), 6)
    t.ao[s] = 1
    t.col[s] = mix(t.col[s], rgb(20, 20, 22), 0.95 * sign)
    t.team[s] *= 1 - sign


def paint(t, variant, *, badge=nod_badge):
    import materials as m
    from materials_nod import calm_red, nod_black, nod_hose, nod_steel, unround
    from paint_lib import fractures, line, mix, noise, rgb, step
    from scipy.spatial import cKDTree

    p, n = t.p, t.n
    x, y, z = p.T
    r = np.hypot(x, y)
    a = np.degrees(np.arctan2(y, x)) + 90
    unround(t)
    nod_steel(t, t["steel"], "steel", -14, 0.8, 0.36)
    nod_steel(t, t["dark"], "machinery", -10)
    if variant == "turret":
        # Coordinates along the barrel: f from the axle, up from the middle of the body.
        e = math.radians(TILT)
        yy, zz = y - JOINT[0], z - (TOP - RING[2]) - JOINT[1]
        f, up, side = (yy * math.cos(e) + zz * math.sin(e)) / GUN, (zz * math.cos(e) - yy * math.sin(e)) / GUN + 0.030, x / GUN
        nod_steel(t, t["gun"], "machinery", 6, 0.8)
        for part, tone in (("cheek", 2), ("cheek2", -6)):
            s = t[part]
            nod_steel(t, s, "machinery", tone, 0.9)
            m.darken(t, s, 10 * (0.5 - noise(p[s], (5, 5, 1.6), 4, 41)) + 7 * step(0.54, 0.70, noise(p[s], 4, 4, 42)))
        s = t["cowl"]
        nod_steel(t, s, "steel", -6, 0.7, 0.40)
        m.darken(t, s, 12 * (0.5 - noise(p[s], (12, 2.2, 12), 4, 65)) + 8 * step(-0.05, -0.25, f[s]) - 5 * step(0.30, 0.60, f[s]))
        s = t["axle"]
        nod_steel(t, s, "steel", 0, 0.6)
        m.retint(t, s, to=(100, 13))
        m.darken(t, s, 8 * step(0.48, 0.66, noise(p[s], 9, 4, 43)))
        nod_steel(t, t["muzzle"], "steel", 6, 0.35, 0.30)
        nod_steel(t, t["bore"], "machinery", -14)
        s = t["cowl"] & (f > 0.30) & (f < 0.52) & (np.abs(side) > 0.10) & (np.abs(side) < 0.20)
        gap = line(f[s] - 0.41, 0.055, 0.020)
        m.darken(t, s, 26 * gap)
        t.h[s] -= 0.006 * gap
        s = t["muzzle"] & (np.hypot(side, up) < 0.225) & (f > 0.82)
        slot = line(np.degrees(np.arctan2(up[s], side[s])), 30, 9) * (f[s] > 0.905)
        m.darken(t, s, 40 * slot)
        t.h[s] -= 0.006 * slot
        s = t["cheek2"]  # a groove along the round edge, as on the voxels
        rim = np.hypot((y[s] + 0.12) / 0.62, (z[s] - (TOP - RING[2]) - 0.50) / 0.52)
        cut = step(0.018, 0.010, np.abs(rim - 0.86)) * (z[s] - (TOP - RING[2]) < 0.40)
        m.darken(t, s, 13 * cut)
        t.h[s] -= 0.008 * cut
        m.rubbed(t, t["gun steel"])
        m.chips(t, t["cowl axle"], size=0.4)
        m.finish(t, ~t["bore lens hose muzzle"], 0.4)
        t.metal[t["gun cowl cheek cheek2 axle steel muzzle"]] = 0.3
        s = t["gun steel cowl"]
        t.rough[s] = np.maximum(t.rough[s], 0.52)  # no white mirror on the flank when the cannon looks to the left
        # The yellow band of the original round the body, worn, and warning stripes on the flanks as on the render.
        s = t["cowl gun steel"] & (np.abs(f - 0.115) < 0.055) & (up > -0.10)
        w = step(0.055, 0.050, np.abs(f[s] - 0.115)) * step(0.76, 0.62, noise(p[s], 18, 4, 45))
        t.col[s] = mix(t.col[s], rgb(196, 150, 40) * (0.62 + 0.55 * noise(p[s], (5, 14, 5), 4, 44))[:, None], 0.92 * w)
        t.metal[s] *= 1 - w
        s = t["steel"] & (np.abs(side) > 0.20) & (up < -0.04) & (f > 0.15) & (f < 0.51) & (np.abs(n[:, 0]) > 0.7)
        m.stripes(t, s, (f[s] + up[s]) * GUN, ((np.abs(f[s] - 0.33) < 0.125) & (np.abs(up[s] + 0.12) < 0.038)).astype(np.float32), 0.10, 0.6)
        s = t["hose"]
        nod_hose(t, s, z[s] * 0.8 + y[s] * 0.8, 0.07)
        nod_black(t, t["bore"], 0.85)
        s = t["lens"]
        t.col[s], t.rough[s], t.metal[s] = rgb(38, 42, 50), 0.12, 0.2
        nod_black(t, t["cheek gun"] & (n[:, 2] < -0.6), 0.5)
        t.ao[:] = np.maximum(t.ao, 0.30)
        return

    # Skirt: metres round the middle at half its width, and down the slope.
    around = np.radians(a) * 0.95
    skirt = t["leaf leaf2 rim edge front hood"]
    olive(t, t["leaf"], around[t["leaf"]], r[t["leaf"]], -13, seed=1)
    olive(t, t["leaf2"], around[t["leaf2"]], r[t["leaf2"]], -25, seed=2, faded=0.5)
    s = t["edge"]
    olive(t, s, y[s], -z[s], -24, 0.6, seed=3)
    s = t["rim"]
    olive(t, s, around[s], r[s], -4, 0.6, 118, 6.0, seed=4)
    s = t["front"]
    olive(t, s, x[s], -y[s], -16, 0.9, seed=5)
    t.ao[s] = np.maximum(t.ao[s], 0.6)
    # The bare cone under the leaves shows first in the buildup: no baked shade there, and no ink below.
    way = (a + 180) % 360 - 180
    skin = t["leaf leaf2"] & (np.abs(z - (np.interp(np.abs(way), *zip(*((q, lip(q)) for q in range(181)))) - 0.02) * np.clip((np.interp(np.abs(way), *zip(*FOOT)) - r) / (np.interp(np.abs(way), *zip(*FOOT)) - 0.645), 0, 1)) < 0.055) & (r < np.interp(np.abs(way), *zip(*FOOT)) + 0.02)
    under, near = np.zeros(len(z), bool), np.zeros(len(z), bool)
    for a0, a1, _, _, top, _ in LEAVES.values():
        out = np.maximum(np.maximum(min(a0, a1) - way, way - max(a0, a1)) * np.pi / 180 * r, top - 0.075 - r)
        under |= skin & (out < 0)
        near |= skin & (out < 0.10)
    t.ao[near] = np.maximum(t.ao[near], 0.75)
    t.ao[under] = 1
    s = t["hood"]
    olive(t, s, x[s], -y[s], -11, 0.6, seed=6)
    nod_steel(t, t["inner"], "machinery", -12)
    s = t["hatch"]
    nod_steel(t, s, "machinery", -6)
    gap = np.maximum(step(0.012, 0.006, np.abs(x[s])), step(0.012, 0.006, np.abs(z[s] - 0.115)))
    m.darken(t, s, 22 * gap)
    t.h[s] -= 0.008 * gap
    # Three broad plates per leaf, welded: one cross joint, no two at the same height.
    s = skin & (np.abs(way) < 128)
    joint = np.abs(r[s] - 1.22 - 0.05 * np.sign(way[s]))
    m.darken(t, s, 7 * step(0.012, 0.006, joint) + 3 * step(0.045, 0.010, joint) - 3 * step(0.030, 0.018, np.abs(joint - 0.030)))
    t.h[s] -= 0.003 * step(0.016, 0.006, joint)
    m.chips(t, t["leaf leaf2 rim edge hood"] | (t["front"] & (y < -0.66)), size=0.6)
    m.finish(t, (skirt & ~near) | t["inner hatch dark steel"], 0.6)
    shade, t.ao = t.ao, np.ones_like(t.ao)
    m.finish(t, near, 0.6)
    t.ao = shade
    # Torn rusty seam where the plates stand in the ground.
    s = t["leaf leaf2"]
    low = step(0.110, 0.015, z[s] + 0.10 * (noise(p[s], 9, 4, 69) - 0.5)) * step(0.34, 0.58, noise(p[s], 14, 4, 62))
    t.col[s] = mix(t.col[s], mix(rgb(70, 42, 26), rgb(132, 92, 62), noise(p[s], 30, 3, 67)), 0.75 * low)
    t.metal[s] *= 1 - low
    # The drum: the owner's colour, dark, as the whole height of it is in the sprite; dirt in its steps.
    s = t["team"]
    t.ao[s & (z > TOP - 0.02)] = 1
    calm_red(t, s, -11, ((0.30, -0.42, 0.90, 0.13), (-0.40, -0.32, 0.76, 0.12), (0.10, -0.52, 0.66, 0.10)), 5)
    aa = np.radians(a[s])
    drip = noise(np.stack([np.cos(aa) * 7, np.sin(aa) * 7, z[s] * 1.0], 1).astype(np.float32), 1.0, 4, 63)
    m.darken(t, s, 14 * (0.5 - drip) + 9 * step(0.55, 0.70, noise(p[s], (6, 6, 3), 4, 70)))
    s = t["team"] & (np.abs(n[:, 2]) < 0.6)
    m.darken(t, s, 14 * np.maximum(step(0.012, 0.005, np.abs(z[s] - 0.905)), 0.7 * step(0.03, 0.0, np.abs(z[s] - 0.76))))
    s = t["team"] & (z > TOP - 0.03)
    m.darken(t, s, 14 * np.maximum(step(0.010, 0.005, np.abs(r[s] - 0.40)), step(0.010, 0.005, np.abs(r[s] - 0.20))))
    s = t["sign"]
    badge(t, s, x[s] / SIGN + 0.5, (SIGN_AT + y[s] + 0.026 * SIN) / (SIGN * COS) + 0.5)
    if variant != "damaged":
        return
    s = t["torn"]
    nod_steel(t, s, "machinery", -4)
    t.metal[s], t.rough[s] = 0, 0.8
    m.smudge(t, s, "rust", 0.5 * step(0.48, 0.62, noise(p[s], 7, 4, 9)))
    nod_black(t, t["core"], 0.9)
    s = t["leaf leaf2 rim front hood edge team"]
    d, _ = cKDTree(p[t["torn"] & (z > 0.14)][::3]).query(p[s], distance_upper_bound=0.8, workers=8)
    m.wounds(t, s, np.minimum(d, 9) * 1.5 + 0.045)
    mask = np.zeros(len(z), np.float32)
    s = t["leaf leaf2 rim front"]
    d, _ = cKDTree(p[t["torn"] & (z > 0.14)][::3]).query(p[s], distance_upper_bound=0.8, workers=8)
    mask[s] = fractures(p[s] * (0.55, 0.55, 0.7)) * step(0.34, 0.20, np.minimum(d, 9) + 0.7 * (noise(p[s], 2.4, 3, 35) - 0.5))
    m.cracks(t, slice(None), mask)
    s = t["leaf leaf2 front"]
    m.smudge(t, s, "soot", 0.40 * step(0.58, 0.74, noise(p[s], (2.2, 2.2, 1.6), 4, 36)))
    dent = step(0.64, 0.72, noise(p[s], (8.5, 8.5, 6.5), 3, 39)) * step(0.42, 0.58, noise(p[s], 1.7, 3, 40))  # small punched holes all over the skirt, as on the sprite
    m.darken(t, s, 17 * dent)
    t.h[s] -= 0.012 * dent
    # Bars burnt black, a little rust; the cone right behind the holes of the leaves is black, so that they are deep.
    s = t["burnt"]
    nod_steel(t, s, "machinery", -16)
    t.metal[s], t.rough[s] = 0, 0.9
    m.smudge(t, s, "rust", 0.35 * step(0.56, 0.66, noise(p[s], 9, 4, 9)))
    m.darken(t, s, 13)
    t.ao[s] = np.minimum(t.ao[s], 0.45)
    for bone, _, at, size, *_ in HOLES:
        if bone != "cone":
            s = under & (np.linalg.norm((p - np.array(at, np.float32)) / (np.array(size, np.float32) + 0.28), axis=1) < 1)
            nod_black(t, s, 1.0)
            t.ao[s], t.h[s], t.metal[s] = 0.02, 0, 0.9
