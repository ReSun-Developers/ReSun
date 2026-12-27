"""Construction Yard of GDI (GACNST), 3x3 cells: the hall of the original sprite in heavier, angular armour.

A hall along Y, open towards -Y. Its roof bends in four flats; four broad ribs in the owner's colour reach over it, with steel
knuckles at the bends and pairs of plates between them. From the ridge with its seven lamps a steep slope in worn sand paint
falls towards +X: three fans on eight-sided plates, a concrete hood, and a long skirt in the owner's colour at its foot. The
unfolded MCV stands in front of the opening and reaches over the yard with its crane. The angular roof, the sand paint, the
concrete and the long skirt follow the building of the mod Rewire, the rest is ours. Nod: nod_construction_yard.py.

Other buildings import helpers from here: solid, prune, strip, bevelled, holed, ragged, coat, groove, unroll, patch, tile,
sands, sandy, stained, cracks, soot, SAND, SANDS."""
import contextlib
import math

from buildup_poses import Bone, late, mix, ramp, rise

NAME = "gdi_construction_yard"
FOLDER, ART = "structures/gdi", "structures/gdi/gacnst_art.tres"
SIZE = {"": 2048, "damaged": 2048, "fans": 256, "fans_damaged": 256, "claw": 512}
VARIANTS = ("", "damaged", "fans", "fans_damaged", "claw")
SANDS = ["sand1", "sand2", "sand3", "sand4"]
PARTS = SANDS + ["brown", "joint", "team", "roof", "frame", "steel", "wall", "stone", "floor", "inner", "dark", "lamp", "flood", "glass", "crate", "track", "torn",
                 "blade"]
BEVEL = 0.013
SHARP = 28.0
CHASE = {"seconds": 2.0, "steps": 15, "row_delay": 1, "energy": 2.4, "warm": (1.0, 0.45, 0.05), "flash": (1.0, 0.85, 0.35),
         "pale": (1.0, 0.55, 0.10), "flare": (1.0, 0.40, 0.05), "deep": (0.9, 0.25, 0.02)}

# Outline of the hall seen from the front (-Y), as (x, z): from the foot on the left over three bends to the ridge.
ARCH = [(-2.85, 0.05), (-2.82, 0.52), (-2.20, 1.11), (-0.90, 1.57), (0.50, 1.79)]
RIDGE, EAVE = (0.50, 1.79), (2.42, 0.77)
PITCH = math.degrees(math.atan2(RIDGE[1] - EAVE[1], EAVE[0] - RIDGE[0]))
Y0, Y1 = -1.20, 2.86
LAMPS = [-1.15 + 0.67 * i for i in range(7)]
RIBS = [LAMPS[0] - 0.03, LAMPS[2], LAMPS[4], LAMPS[6] - 0.04]
RIB = 0.15  # half the width
FANS = [-0.42, 0.78, 1.98]
FAN_X = 0.90
CRANE_Y = -2.12
BOOM = ((2.08, 0.80), (-0.10, 1.95))  # root and tip, x and z
CLAW_Z = 1.40


def slope_z(x):
    return RIDGE[1] + (EAVE[1] - RIDGE[1]) * (x - RIDGE[0]) / (EAVE[0] - RIDGE[0])


@contextlib.contextmanager
def solid(b):
    """Turns the faces built inside outwards; for closed bodies whose winding would be a nuisance to work out."""
    import bmesh

    count = len(b.bm.faces)
    yield
    b.bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces[count:])


def prune(b, keep=(), spare=None):
    """Removes the faces that cannot be seen from any side above the ground. keep: parts or bones to leave alone;
    spare(bone, part, normal): True for single faces to leave alone."""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    bm = b.bm
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    names = {i: n for n, i in b.ids.items()}
    ways = [Vector((0, 0, 1))]
    for up in (10, 32, 60):
        for i in range(12):
            a, e = math.tau * (i + 0.5) / 12, math.radians(up)
            ways.append(Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))))
    spots = {}
    for tri in bm.calc_loop_triangles():
        p, q, r = (loop.vert.co for loop in tri)
        size = max((p - q).length, (q - r).length, (r - p).length)
        n = min(10, max(2, int(size / 0.12)))
        spots.setdefault(tri[0].face, []).extend(
            p * ((i + 0.2) / (n + 0.4)) + q * ((j + 0.2) / (n + 0.4)) + r * (1 - (i + j + 0.4) / (n + 0.4)) for i in range(n + 1) for j in range(n + 1 - i))
    gone = []
    for f, points in spots.items():
        if names[f[b.part]] in keep or (b.bones and b.bones[f[b._bone]] in keep):
            continue
        if spare and spare(b.bones[f[b._bone]], names[f[b.part]], f.normal):
            continue
        views = [w for w in ways if w.dot(f.normal) > 0.02]
        if not any(tree.ray_cast(p + f.normal * 0.002, w)[0] is None for p in points for w in views):
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")


def strip(b, line, y0, y1, out, inn, part):
    """Bar bent along a line of (x, z): from y0 to y1, `out` above the line and `inn` below it."""
    rings = []
    for i, (x, z) in enumerate(line):
        a, c = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        d = math.hypot(c[0] - a[0], c[1] - a[1])
        nx, nz = -(c[1] - a[1]) / d, (c[0] - a[0]) / d
        rings.append([(x + nx * h, y, z + nz * h) for h, y in ((-inn, y0), (-inn, y1), (out, y1), (out, y0))])
    with solid(b):
        b.loft(rings, part)


def bevelled(b, outline, axis, lo, hi, part, cut=0.03, inset=0.03):
    """Plate like Builder.slab with chamfered rims on both faces; the outline must be convex."""
    n = len(outline)

    def smaller(by):
        lines = []
        for i in range(n):
            (ax, ay), (bx, by_) = outline[i], outline[(i + 1) % n]
            d = math.hypot(bx - ax, by_ - ay)
            nx, ny = -(by_ - ay) / d, (bx - ax) / d
            lines.append((nx, ny, nx * ax + ny * ay + by))
        pts = []
        for i in range(n):
            (a, c, e), (f, g, h) = lines[i - 1], lines[i]
            det = a * g - c * f
            pts.append(((e * g - c * h) / det, (a * h - e * f) / det))
        return pts

    put = {"x": lambda u, v, w: (w, u, v), "y": lambda u, v, w: (u, w, v), "z": lambda u, v, w: (u, v, w)}[axis]
    small = smaller(inset)
    with solid(b):
        b.loft([[put(u, v, w) for u, v in pts] for pts, w in ((small, lo), (outline, lo + cut), (outline, hi - cut), (small, hi))], part)


def holed(b, frame, outer, hole, part, thick, deep=None):
    """Flat plate with a ragged hole. frame(u, v, w) gives the place, w is the height over the plate; outer and hole are
    outlines of (u, v). The break is as deep as the plate is thick; deep adds a pit with a closed bottom below it."""
    import bmesh

    def fill(w, faces_up):
        loops = [[b.bm.verts.new(frame(u, v, w)) for u, v in line] for line in (outer, hole)]
        edges = [b.bm.edges.new((ring[i], ring[(i + 1) % len(ring)])) for ring in loops for i in range(len(ring))]
        faces = [g for g in bmesh.ops.triangle_fill(b.bm, use_beauty=True, edges=edges)["geom"] if isinstance(g, bmesh.types.BMFace)]
        up = [frame(0, 0, 1)[i] - frame(0, 0, 0)[i] for i in range(3)]
        for f in faces:
            f.normal_update()
            if (sum(f.normal[i] * up[i] for i in range(3)) > 0) != faces_up:
                f.normal_flip()
            f[b.part] = b.ids[part if faces_up else "inner"]
            if b.bone is not None:
                f[b._bone] = b.bones.index(b.bone)
            f.smooth = True
        for ring in loops:
            for i in range(len(ring)):
                b._seam(ring[i], ring[(i + 1) % len(ring)])
        return loops[1]

    top = fill(0, True)
    mid = [sum(u for u, _ in hole) / len(hole), sum(v for _, v in hole) / len(hole)]
    low = fill(-thick, False) if deep is None else [b.bm.verts.new(frame(mix(u, mid[0], -0.12), mix(v, mid[1], -0.12), -deep)) for u, v in hole]
    n = len(hole)
    area = sum(hole[i][0] * hole[(i + 1) % n][1] - hole[(i + 1) % n][0] * hole[i][1] for i in range(n))
    for i in range(n):
        j = (i + 1) % n
        quad = (top[i], top[j], low[j], low[i])
        b.face(quad if area > 0 else quad[::-1], "torn")
    if deep is not None:
        b.face(low if area > 0 else low[::-1], "torn")


def ragged(u0, u1, v0, v1, seed=3, teeth=3, bite=0.35):
    """Outline of a hole inside a rectangle, counter-clockwise."""
    import random

    r = random.Random(seed)
    out, w, h = [], u1 - u0, v1 - v0
    for (ax, ay), (bx, by) in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))):
        for i in range(teeth):
            s = (i + 0.5 * r.random()) / teeth
            inward = (r.random() * bite if i % 2 else r.random() * 0.08) * min(w, h)
            d = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / d, (bx - ax) / d
            out.append((mix(ax, bx, s) + nx * inward, mix(ay, by, s) + ny * inward))
    return out


def patch(b, low, high, toward, part):
    """Armour plate without a back: the outline `high` over the outline `low`, looking along `toward`."""
    import numpy as np

    low, high = [np.array(p, float) for p in low], [np.array(p, float) for p in high]
    if sum(np.dot(np.cross(low[i] - low[0], low[i + 1] - low[0]), toward) for i in range(1, len(low) - 1)) < 0:
        low, high = low[::-1], high[::-1]
    lo, hi = [b.bm.verts.new(p) for p in low], [b.bm.verts.new(p) for p in high]
    for i in range(len(lo)):
        j = (i + 1) % len(lo)
        b.face((lo[i], lo[j], hi[j], hi[i]), part)
        b._seam(lo[i], hi[i])
    b.face(hi, part)


def tile(b, at, u0, u1, v0, v1, up, part, gap=0.008, cut=0.012, sink=0.01):
    """Rectangular plate on a surface at(u, v, height), with a chamfered rim. The gap to its neighbours shows what lies below."""
    u0, u1, v0, v1 = u0 + gap, u1 - gap, v0 + gap, v1 - gap
    base, tip = at(0, 0, 0), at(0, 0, 1)
    patch(b, [at(u, v, -sink) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))],
          [at(u, v, up) for u, v in ((u0 + cut, v0 + cut), (u1 - cut, v0 + cut), (u1 - cut, v1 - cut), (u0 + cut, v1 - cut))], [tip[i] - base[i] for i in range(3)], part)


def sands(seed):
    """Gives the tone of one plate after the other."""
    import random

    rng, last = random.Random(seed), [None]

    def pick(*of):
        last[0] = rng.choice([p for p in (of or SANDS) if p != last[0]])
        return last[0]

    return pick


def on_slope(x, y, w=0.0):
    a = math.radians(PITCH)
    return x + math.sin(a) * w, y, slope_z(x) + math.cos(a) * w


def on_flat(k):
    """Surface of one flat of the roof: u up along it, v along Y. Gives the function and the length."""
    (ax, az), (bx, bz) = ARCH[k], ARCH[k + 1]
    d = math.hypot(bx - ax, bz - az)
    c, s = (bx - ax) / d, (bz - az) / d
    return lambda u, v, w: (ax + c * u - s * w, v, az + s * u + c * w), d


def rib(b, line, y0, y1, out, inn, part, cut=0.045):
    """Heavy bar bent along the roof, its upper edges cut off."""
    rings = []
    for i, (x, z) in enumerate(line):
        sides = []
        for (ax, az), (bx, bz) in ((line[max(i - 1, 0)], line[max(i, 1)]), (line[min(i, len(line) - 2)], line[min(i + 1, len(line) - 1)])):
            d = math.hypot(bx - ax, bz - az)
            sides.append((-(bz - az) / d, (bx - ax) / d))
        nx, nz = sides[0][0] + sides[1][0], sides[0][1] + sides[1][1]
        k = 2 / (nx * nx + nz * nz)
        rings.append([(x + nx * k * h, y, z + nz * k * h) for h, y in ((-inn, y0), (-inn, y1), (out - cut, y1), (out, y1 - cut), (out, y0 + cut), (out - cut, y0))])
    with solid(b):
        b.loft(rings, part)


def knuckle(b, k, y, half, up):
    """Steel shoe over a rib where the roof bends."""
    x, z = ARCH[k]
    (ax, az), (bx, bz) = ARCH[k - 1], ARCH[k + 1]
    lines = []
    for px, pz, s in ((ax, az, 0.19), (x, z, 0), (bx, bz, 0.19)):
        d = max(math.hypot(px - x, pz - z), 1e-6)
        lines.append((x + (px - x) / d * s, z + (pz - z) / d * s))
    rib(b, lines, y - half, y + half, up, 0.0, "steel", 0.04)


def hall(b, damaged):
    pick = sands(6)
    ends = [RIBS[0] - RIB, *RIBS[1:3], Y1]
    for i in range(3):
        b.bone = f"roof {i}"
        y0, y1 = ends[i], ends[i + 1]
        if damaged and i == 1:
            strip(b, ARCH[:3], y0, y1, 0, 0.08, "joint")
            strip(b, ARCH[3:], y0, y1, 0, 0.08, "joint")
            at, d = on_flat(2)
            holed(b, at, [(0, y0), (d, y0), (d, y1), (0, y1)], ragged(0.16, 1.34, y0 + 0.10, y1 - 0.20, 5, 5, 0.26), "roof", 0.08)
        else:
            strip(b, ARCH, y0, y1, 0, 0.08, "joint")
        # Two plates side by side on every flat; the seam between them stands under a lamp.
        v0, v1 = RIBS[i] + RIB, RIBS[i + 1] - RIB
        half = (v0 + v1) / 2
        for k in range(4):
            if damaged and i == 1 and k == 2:
                continue
            at, d = on_flat(k)
            for j, (a, c) in enumerate(((v0, half), (half, v1))):
                sandy_one = (i, k, j) in ((0, 2, 0), (1, 3, 1), (2, 2, 1), (0, 1, 1), (2, 3, 0), (1, 1, 0))
                tile(b, at, 0.02 + (0.05 if k else 0), d - (0.05 if k < 3 else 0.12), a, c, 0.034 if j == i % 2 else 0.022, pick("sand2", "sand3") if sandy_one else "roof",
                     0.012, 0.016)
    for i, y in enumerate(RIBS):
        b.bone = f"rib {i}"
        first, last = i == 0, i == 3
        y0, y1 = y - RIB - (0.05 if first else 0), y + RIB - (0.02 if last else 0)
        out, inn = (0.13, 0.17) if first else (0.10, 0.01)
        if damaged and i == 1:
            rib(b, ARCH[:3] + [(-1.86, 1.233)], y0, y1, out, inn, "team")
            rib(b, [(-0.62, 1.614), ARCH[4]], y0, y1, out, inn, "team")
        else:
            rib(b, ARCH, y0, y1, out, inn, "team")
        for k in (2, 3):
            if not (damaged and i == 1 and k == 3):
                knuckle(b, k, (y0 + y1) / 2, (y1 - y0) / 2 + 0.022, out + 0.030)
    # Shoe of the front rib on the yard.
    b.bone = "rib 0"
    b.box((-2.84, RIBS[0] - 0.03, 0.15), (0.30, 0.40, 0.24), "steel", taper=0.02)
    # Ridge with the lamps.
    b.bone = "slope"
    bevelled(b, [(0.36, 1.72), (0.66, 1.64), (0.68, 1.79), (0.57, 1.91), (0.42, 1.91)], "y", LAMPS[0] - 0.20, LAMPS[-1] + 0.10, "sand3", 0.03, 0.02)
    for i, y in enumerate(LAMPS):
        b.box((0.54, y, 1.94), (0.18, 0.18, 0.10), "steel", taper=0.025)
        if not (damaged and i in (2, 3, 5)):
            with b.at(loc=(0.60, y, 1.96), rot=(0, 40, 0)):
                b.lathe((0, 0, 0), [(0.054, 0.0, "lamp"), (0.047, 0.05, "lamp"), (0, 0.067, "lamp")], 8)
    b.box((0.50, -1.265, 1.60), (0.26, 0.20, 0.26), "steel", floor=True)
    # Low vents on the roof.
    for i, y in ((0, -0.48), (2, 2.20)):
        b.bone = f"roof {i}"
        at, _ = on_flat(3)
        (ax, az), (cx, cz) = ARCH[3:]
        with b.at(loc=at(0.86, y, 0), rot=(0, -math.degrees(math.atan2(cz - az, cx - ax)), 0)):
            b.box((0, 0, 0.06), (0.44, 0.30, 0.10), "frame", taper=0.03)
    # Back wall; from the inside it closes the hall.
    b.bone = "back"
    outline = [(x, z - 0.05) for x, z in ARCH] + [(EAVE[0] - 0.05, EAVE[1] - 0.06), (EAVE[0] - 0.05, 0.05)]
    with solid(b):
        b.loft([[(x, y, z) for x, z in outline] for y in (2.78, 2.86)], "wall")
    # Wall between the hall and the rooms under the slope, stores in the hall.
    b.bone = "inside"
    b.box((0.47, 0.82, 0.88), (0.06, 3.92, 1.66), "inner")
    for x, y, z, s, yaw in ((-0.05, 0.35, 0.05, 0.50, 4), (-0.04, 0.34, 0.55, 0.44, -9), (-0.62, 0.62, 0.05, 0.50, -6), (-0.10, -0.32, 0.05, 0.40, 12),
                            (-1.35, 1.05, 0.05, 0.52, 8)):
        b.box((x, y, z + s / 2), (s, s, s), "crate", yaw=yaw, taper=0.02)


def front_wall(b):
    b.bone = "front"
    y0, y1 = -1.22, -1.12
    door = (0.74, 1.44, 0.74)

    def piece(x0, x1, z0):
        with solid(b):
            b.loft([[(x0, y, z0), (x1, y, z0), (x1, y, slope_z(x1) - 0.05), (x0, y, slope_z(x0) - 0.05)] for y in (y0, y1)], "wall")

    piece(0.44 + 0.07, door[0], 0.05)
    piece(door[0], door[1], door[2])
    piece(door[1], EAVE[0] - 0.05, 0.05)
    # Dark room behind the door.
    x0, x1, z1 = door
    room = [(x0, y1), (x0, -0.72), (x1, -0.72), (x1, y1)]
    for (ax, ay), (bx, by) in zip(room, room[1:]):
        b.face([b.bm.verts.new(p) for p in ((ax, ay, 0.05), (ax, ay, z1), (bx, by, z1), (bx, by, 0.05))][::-1], "inner")
    for x in (x0 - 0.04, x1 + 0.04):
        b.box((x, y0 - 0.02, 0.05 + z1 / 2), (0.08, 0.12, z1), "steel", taper=0.012)
    b.box(((x0 + x1) / 2, y0 - 0.02, z1 + 0.06), (x1 - x0 + 0.20, 0.14, 0.10), "steel", taper=0.012, floor=True)
    # The post at the opening and a band at half height.
    b.box((0.46, -1.19, 0.88), (0.14, 0.22, 1.66), "sand3")
    with solid(b):
        b.loft([[(0.52, y, 0.98), (2.02, y, 0.98), (1.88, y, 1.06), (0.52, y, 1.06)] for y in (y0 - 0.05, y0)], "sand2")
    # Floodlight over the yard.
    b.box((0.40, -1.33, 1.20), (0.20, 0.12, 0.16), "steel", taper=0.02, floor=True)
    with b.at(loc=(0.40, -1.39, 1.19), rot=(75, 0, 0)):
        b.lathe((0, 0, 0), [(0.066, -0.02, "steel"), (0.066, 0.03, "steel"), (0.050, 0.03, "flood"), (0, 0.045, "flood")], 8)


def slope(b, damaged):
    b.bone = "slope"
    whole = [(RIDGE[0], RIDGE[1] - 0.13), (EAVE[0], EAVE[1] - 0.13), EAVE, RIDGE]
    if damaged:
        bevelled(b, whole, "y", Y0, 1.62, "joint", 0.001, 0.0005)
        holed(b, on_slope, [(RIDGE[0], 1.62), (EAVE[0], 1.62), (EAVE[0], Y1), (RIDGE[0], Y1)], ragged(1.30, 2.30, 1.88, 2.66, 8, 5, 0.26), "sand4", 0.1, 0.42)
    else:
        bevelled(b, whole, "y", Y0, Y1, "joint", 0.001, 0.0005)
    # An eight-sided plate under every fan, battens between them.
    up = [math.sin(math.radians(PITCH)), 0, math.cos(math.radians(PITCH))]
    for y, part in zip(FANS, ("sand1", "sand2", "sand1")):
        def ring(half, x0, x1, cut, w, y=y):
            return [on_slope(x, y + v, w) for x, v in ((x0, cut - half), (x0 + cut * 0.8, -half), (x1, -half), (x1, half), (x0 + cut * 0.8, half), (x0, half - cut))]
        patch(b, ring(0.515, 0.64, 1.42, 0.20, -0.01), ring(0.49, 0.665, 1.40, 0.19, 0.036), up, part)
    for y in (0.18, 1.38):
        strip(b, [(0.62, slope_z(0.62)), (1.42, slope_z(1.42))], y - 0.045, y + 0.045, 0.030, 0.0, "frame")
    # Three broad plates below, most of them under the hood.
    for y0, y1, part in ((-1.06, 0.26, "sand3"), (0.26, 1.44, "sand2"), (1.44, 2.72, "sand3"))[:2 if damaged else 3]:
        tile(b, on_slope, 1.44, 2.34, y0, y1, 0.026, part, 0.012, 0.014)
    # Heavy frames along both ends.
    line = [(RIDGE[0] - 0.07, slope_z(RIDGE[0] - 0.07)), (EAVE[0] + 0.05, slope_z(EAVE[0] + 0.05))]
    strip(b, line, Y0 - 0.14, Y0 + 0.13, 0.07, 0.15, "sand3")
    if damaged:
        strip(b, [line[0], (1.52, slope_z(1.52))], Y1 - 0.13, Y1 + 0.10, 0.07, 0.15, "sand3")
        strip(b, [(2.02, slope_z(2.02)), line[1]], Y1 - 0.13, Y1 + 0.10, 0.07, 0.15, "sand3")
    else:
        strip(b, line, Y1 - 0.13, Y1 + 0.10, 0.07, 0.15, "sand3")
    b.bone = "foot"
    bevelled(b, [(2.30, 0.60), (2.50, 0.58), (2.52, 0.68), (2.42, 0.785), (2.30, 0.80)], "y", Y0 + 0.05, Y1 - 0.05, "sand2", 0.03, 0.02)
    b.box((2.34, (Y0 + Y1) / 2, 0.33), (0.10, Y1 - Y0 - 0.1, 0.60), "wall")
    for y in (Y0 - 0.02, Y1):
        b.box((2.40, y, 0.36), (0.18, 0.22, 0.66), "sand4", taper=0.015)
    # Skirt in the owner's colour: three long plates between buttresses, then a kerb.
    skirt = [(2.36, 0.05), (2.77, 0.05), (2.76, 0.20), (2.70, 0.28), (2.36, 0.52)]
    stops = [-0.92, 0.26, 1.44, 2.62]
    for i, (y0, y1) in enumerate(zip(stops, stops[1:])):
        if damaged and i == 1:
            bevelled(b, skirt, "y", y0 + 0.05, 0.98, "team", 0.02, 0.015)
            bevelled(b, [(2.37, 0.05), (2.66, 0.05), (2.62, 0.20), (2.52, 0.30), (2.37, 0.24)], "y", 0.99, y1 + 0.02, "torn", 0.02, 0.012)
        elif damaged and i == 2:
            bevelled(b, skirt, "y", y0 + 0.22, y1 - 0.05, "team", 0.02, 0.015)
        else:
            bevelled(b, skirt, "y", y0 + 0.05, y1 - 0.05, "team", 0.02, 0.015)
    for i, y in enumerate(stops):
        if not (damaged and i == 2):
            bevelled(b, [(2.36, 0.05), (2.82, 0.05), (2.80, 0.26), (2.72, 0.34), (2.36, 0.58)], "y", y - 0.06, y + 0.06, "sand4", 0.02, 0.015)
    b.bone = "kerb"
    kerb = [(2.70, 0.03), (2.99, 0.03), (2.98, 0.10), (2.94, 0.14), (2.70, 0.20)]
    for y0, y1 in ((-0.72, 2.50),) if not damaged else ((-0.72, 1.0), (1.52, 2.50)):
        bevelled(b, kerb, "y", y0, y1, "stone", 0.03, 0.02)


def hood(b, damaged):
    b.bone = "hood"
    z = slope_z
    back = [(2.18, z(2.18) - 0.03), (2.26, z(2.26) + 0.05)]
    front = [(2.13, 1.30), (2.04, 1.38), (1.44, 1.43)]
    whole = [(1.27, z(1.27) - 0.03), back[0], back[1], front[0], front[1], front[2]]
    y0, y1 = -0.98, 2.62
    end = 1.86 if damaged else y1 - 0.17

    def cut(y, pull, drop):
        """Outline at y; the ends lean back."""
        return [(x - pull * max(0.0, (x - 1.27)), y, h - drop * (h > z(x) + 0.06)) for x, h in whole]

    with solid(b):
        b.loft([cut(y0, 0.13, 0.10), cut(y0 + 0.17, 0, 0)], "stone")
    if not damaged:
        with solid(b):
            b.loft([cut(end, 0, 0), cut(y1, 0.13, 0.10)], "stone")
    notch = [whole[0], back[0], back[1], (2.21, 1.05), (1.98, 1.03), (1.96, 1.26), (2.135, 1.275), front[0], front[1], front[2]]
    with solid(b):
        b.loft([[(x, y, h) for x, h in notch] for y in (y0 + 0.17, end)], "stone")
    bevelled(b, [(1.95, 1.06), (2.09, 1.06), (2.09, 1.17), (2.05, 1.20), (1.95, 1.20)], "y", y0 + 0.20, end - (0.03 if not damaged else 0.25), "team", 0.02, 0.012)
    for y in (0.22, 1.42):
        b.box((1.80, y, 1.415), (0.34, 0.50, 0.05), "steel", taper=0.02)


def fan_rings(b, damaged):
    b.bone = "fans"
    for i, y in enumerate(FANS):
        with b.at(loc=on_slope(FAN_X, y), rot=(0, PITCH, 0)):
            r = 0.345
            b.lathe((0, 0, 0), [(r, 0.02, "steel"), (r, 0.100, "steel"), (r - 0.03, 0.130, "steel"), (r - 0.075, 0.130, "dark"), (r - 0.085, 0.044, "dark"),
                                (0, 0.044, "dark")], 20)
            for a in range(4):
                c, s = math.cos(math.radians(45 + 90 * a)), math.sin(math.radians(45 + 90 * a))
                b.box((c * r, s * r, 0.07), (0.09, 0.09, 0.14), "steel", yaw=45 + 90 * a, taper=0.015)


def stacks(b, damaged):
    b.bone = "stacks"
    x, y = -1.15, 1.96
    b.lathe((x, y, 0), [(0.235, 1.38, "frame"), (0.235, 1.56, "frame"), (0.18, 1.59, "team"), (0.17, 2.10, "team"), (0.20, 2.12, "steel"), (0.20, 2.24, "steel"),
                        (0.17, 2.27, "steel"), (0.125, 2.27, "dark"), (0.115, 2.05, "dark"), (0, 2.05, "dark")], 14)
    b.tube([(x + 0.05, y + 0.02, 2.04), (x + 0.05, y + 0.02, 2.74)], [0.022, 0.012], 5, "steel", cap=True)
    x, y = -1.46, 1.24
    b.lathe((x, y, 0), [(0.10, 1.30, "frame"), (0.10, 1.47, "frame"), (0.066, 1.49, "team")] + ([(0.062, 1.78, "team"), (0, 1.78, "torn")] if damaged else [
        (0.060, 2.10, "team"), (0.078, 2.12, "steel"), (0.078, 2.20, "steel"), (0, 2.22, "steel")]), 10)
    if damaged:
        with b.at(loc=(x, y, 1.76), rot=(14, -20, 0)):
            b.lathe((0, 0, 0), [(0.056, 0.0, "team"), (0.060, 0.34, "team"), (0.078, 0.36, "steel"), (0.078, 0.44, "steel"), (0, 0.46, "steel")], 8)
    else:
        b.tube([(x, y, 2.18), (x, y, 2.56)], [0.018, 0.010], 5, "steel", cap=True)


def crane(b):
    x0, y = 1.95, CRANE_Y
    b.bone = "vehicle"
    # Hull and cab; the driver looks towards -Y.
    bevelled(b, [(-2.93, 0.26), (-2.80, 0.17), (-1.36, 0.17), (-1.36, 0.52), (-2.44, 0.52), (-2.86, 0.42)], "x", x0 - 0.29, x0 + 0.29, "sand3", 0.04, 0.03)
    bevelled(b, [(-2.86, 0.42), (-2.36, 0.42), (-2.36, 0.72), (-2.56, 0.74), (-2.66, 0.71)], "x", x0 - 0.235, x0 + 0.235, "sand1", 0.05, 0.02)
    with b.at(loc=(x0, -2.765, 0.575), rot=(-37, 0, 0)):
        b.box((0, -0.004, 0.0), (0.34, 0.05, 0.22), "glass", taper=0.0, floor=True)
    b.box((x0, -1.62, 0.56), (0.44, 0.44, 0.12), "frame", taper=0.03)
    for dx in (-0.14, 0.14):
        b.tube([(x0 + dx, -1.36, 0.46), (x0 + dx, -1.24, 0.40)], 0.045, 6, "dark", cap=True)
    for dx in (-0.17, 0.17):
        b.box((x0 + dx, -2.925, 0.335), (0.09, 0.05, 0.05), "flood", floor=True)
        b.box((x0 + dx, -2.52, 0.75), (0.05, 0.10, 0.05), "steel")
    b.box((x0 - 0.29, -2.05, 0.42), (0.10, 0.50, 0.14), "frame", taper=0.02, floor=True)
    b.box((x0 + 0.29, -1.75, 0.42), (0.10, 0.40, 0.14), "frame", taper=0.02, floor=True)
    # Track pods on short arms.
    for px, py, w in ((1.26, -2.30, 0.21), (2.62, -2.22, 0.20)):
        profile = [(-0.55, 0.28), (-0.40, 0.03), (0.40, 0.03), (0.55, 0.28), (0.50, 0.34), (-0.50, 0.34)]
        bevelled(b, [(py + v, z) for v, z in profile], "x", px - w * 0.82, px + w * 0.82, "track", 0.02, 0.02)
        bevelled(b, [(py - 0.60, 0.25), (py + 0.60, 0.25), (py + 0.50, 0.42), (py + 0.30, 0.47), (py - 0.36, 0.47), (py - 0.52, 0.40)], "x", px - w - 0.02, px + w + 0.02,
                 "sand2", 0.05, 0.035)
        for dy in (-0.18, 0.22):
            b.beam((px, py + dy, 0.31), (x0, py + dy, 0.33), 0.13, 0.12, "frame")
    # Turntable, yoke and boom in three telescoping boxes.
    b.lathe((x0, y, 0), [(0.27, 0.50, "frame"), (0.27, 0.58, "frame"), (0.23, 0.60, "dark"), (0.23, 0.64, "dark")], 14)
    b.bone = "boom"
    (ax, az), (cx, cz) = BOOM
    for dy in (-0.20, 0.20):
        bevelled(b, [(1.72, 0.60), (2.26, 0.60), (2.20, 0.90), (2.05, 0.98), (1.88, 0.90)], "y", y + dy - 0.045, y + dy + 0.045, "steel", 0.015, 0.015)
    a = math.degrees(math.atan2(cz - az, ax - cx))
    length = math.hypot(cx - ax, cz - az)
    with b.at(loc=(ax, y, az), rot=(0, a - 180, 0)):
        # Along local +X towards the tip; local -Z is up after the turn.
        for x1, x2, w, up, low in ((-0.28, 0.98, 0.155, -0.17, 0.16), (0.90, 1.78, 0.130, -0.15, 0.11), (1.70, length, 0.105, -0.13, 0.06)):
            bevelled(b, [(x1, up), (x2, up), (x2, low - 0.04), (x2 - 0.05, low), (x1 + 0.05, low), (x1, low - 0.05)], "y", -w, w, "team", 0.035, 0.03)
        for x1, w, h in ((0.94, 0.180, 0.36), (1.74, 0.155, 0.31)):
            b.box((x1, 0, -0.015), (0.10, 2 * w, h), "steel", floor=True)
        b.box((-0.20, 0, 0.0), (0.26, 0.40, 0.30), "frame", floor=True, taper=0.0)
        bevelled(b, [(length - 0.10, -0.10), (length + 0.10, -0.06), (length + 0.12, 0.10), (length - 0.06, 0.10)], "y", -0.135, 0.135, "steel", 0.02, 0.015)
    for dy in (-0.10, 0.10):
        b.tube([(1.72, y + dy, 0.62), (1.44, y + dy, 0.84)], 0.050, 6, "dark", cap=True)
        b.tube([(1.44, y + dy, 0.84), (1.24, y + dy, 1.02)], 0.030, 6, "blade", cap=True)


def rubble(b):
    b.bone = "floor"
    pieces = [(2.80, 1.22, 0.10, 0.20, 25, "team"), (2.62, 1.30, 0.08, 0.15, 60, "stone"), (2.86, 1.52, 0.06, 0.11, 10, "sand3"),
              (-0.95, 0.10, 0.10, 0.26, 35, "roof"), (-1.35, -0.35, 0.07, 0.17, 70, "sand4"), (-0.70, -0.62, 0.06, 0.13, 15, "team"), (-1.75, 0.20, 0.06, 0.15, 50, "torn")]
    for x, y, z, s, yaw, part in pieces:
        b.box((x, y, 0.04 + z * 0.8), (s, s * 0.7, z * 1.6), part, yaw=yaw, taper=0.02)


def claw(b):
    """What hangs from the crane: two cables, a winch drum and four jointed legs."""
    (_, _), (x, top) = BOOM
    y = CRANE_Y
    b.bone = "cable"
    for dy in (-0.07, 0.07):
        b.tube([(x, y + dy, CLAW_Z + 0.02), (x, y + dy, top - 0.02)], 0.013, 4, "dark")
    b.bone = "claw"
    with b.at(loc=(x, y, CLAW_Z), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0, -0.19, "steel"), (0.095, -0.19, "steel"), (0.095, -0.13, "dark"), (0.080, -0.13, "dark"), (0.080, 0.13, "steel"), (0.095, 0.13, "steel"),
                            (0.095, 0.19, "steel"), (0, 0.19, "steel")], 10)
    b.lathe((x, y, CLAW_Z), [(0, -0.17, "steel"), (0.08, -0.17, "steel"), (0.13, -0.12, "steel"), (0.13, -0.05, "steel"), (0, -0.03, "steel")], 8)
    for i in range(4):
        b.bone = f"leg {i}"
        with b.at(loc=(x, y, CLAW_Z), rot=(0, 0, 45 + 90 * i)):
            b.beam((0.08, 0, -0.08), (0.36, 0, -0.16), 0.105, 0.095, "steel")
            b.box((0.370, 0, -0.18), (0.105, 0.125, 0.105), "dark", floor=True)
            b.beam((0.370, 0, -0.17), (0.42, 0, -0.50), 0.085, 0.075, "steel")
            b.beam((0.42, 0, -0.49), (0.33, 0, -0.68), 0.055, 0.050, "dark")


def fans(b, damaged):
    """The turning part: a pale hub and five broad blades."""
    for i, y in enumerate(FANS):
        b.bone = f"fan {i}"
        blades = range(5) if not damaged or i == 0 else (0, 1, 3) if i == 1 else (2,)
        with b.at(loc=on_slope(FAN_X, y, 0.076), rot=(0, PITCH, 0)):
            b.lathe((0, 0, 0), [(0, -0.012, "steel"), (0.120, -0.012, "steel"), (0.120, 0.022, "steel"), (0.080, 0.056, "steel"), (0, 0.068, "steel")], 10)
            for k in blades:
                with b.at(rot=(0, 0, 72 * k + 20 * i)):
                    with solid(b):
                        b.loft([[(0.06, -0.034, -0.012), (0.06, 0.034, 0.012), (0.06, 0.030, 0.018), (0.06, -0.038, -0.006)],
                                [(0.245, -0.088, -0.014), (0.245, 0.088, 0.022), (0.245, 0.084, 0.028), (0.245, -0.092, -0.008)]], "blade")


def shape(b, variant):
    if variant.startswith("fans"):
        fans(b, variant == "fans_damaged")
        return
    if variant == "claw":
        claw(b)
        return
    damaged = variant == "damaged"
    b.bone = "floor"
    edge = [(-1.75, -3.0), (2.25, -3.0), (2.62, -2.92), (2.92, -2.62), (3.0, -2.25), (3.0, 2.75), (2.75, 3.0), (-3.0, 3.0), (-3.0, -1.75)]
    b.loft([[(x, y, 0.0) for x, y in edge], [(x, y, 0.03) for x, y in edge], [(x * 0.99, y * 0.99, 0.05) for x, y in edge]], "floor", floor=False)
    hall(b, damaged)
    front_wall(b)
    slope(b, damaged)
    hood(b, damaged)
    fan_rings(b, damaged)
    stacks(b, damaged)
    crane(b)
    if damaged:
        rubble(b)
        b.bone = "roof 1"
        for p, q in (((-1.95, 0.55, 1.12), (-0.98, 0.72, 1.46)), ((-1.45, 0.40, 1.28), (-1.20, 1.25, 1.22))):
            b.beam(p, q, 0.05, 0.05, "steel")
        b.bone = "hood"
        for y, x in ((2.05, 1.75), (2.42, 1.62)):
            b.beam((x, y, slope_z(x) - 0.30), (x + 0.16, y - 0.10, slope_z(x) + 0.16), 0.045, 0.045, "steel")
        b.beam((1.35, 1.72, 1.30), (1.45, 2.22, 1.36), 0.07, 0.05, "steel")
    # The ribs swing over the yard before the roof covers them: the player sees the inner side of their steep half.
    ribs = ("rib 1", "rib 2")
    prune(b, ("floor",), None if damaged else lambda bone, part, n: bone in ribs and part == "team" and n.x > 0.2 and n.z < 0.1)


def lights(b, damaged):
    toward = (0.62, -0.60, 0.50)
    for i, y in enumerate(LAMPS):
        if damaged and i in (2, 3, 5):
            continue
        b.glow((0.68, y - 0.03, 2.02), toward, 0.34, 0.34, i)


def still(*_):
    return (0, 0, 0), 0, (1, 1, 1)


def unroll(start, end, axis, small=0.03, lift=0.0):
    """Grows along one axis out of the pivot."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(small, 1, ramp(f, start, end, "smooth"))
        return (0, 0, -lift * (1 - ramp(f, start, end))), 0, tuple(s if i == axis else 1 for i in range(3))

    return pose


def swing(start, end):
    """The ribs reach over from the left, low at first."""

    def pose(f):
        if f < start - 2:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = ramp(f, start, end, "smooth")
        return (0, 0, 0), 0, (mix(0.10, 1, s), 1, mix(0.55, 1, min(1, s * 1.6)))

    return pose


def buildup():
    def floor(f):
        s = mix(0.45, 1, ramp(f, 1, 6))
        return (0, 0, -0.03 * (1 - ramp(f, 1, 3))), 0, (s, mix(0.5, 1, ramp(f, 1, 7)), 1)

    def boom(f):
        return (0, 0, 0), math.radians(-21 * (1 - ramp(f, 12, 22, "smooth"))), (1, 1, 1)

    foot = (ARCH[0][0], 0, 0.05)
    table = {"floor": Bone((2.2, -2.6, 0), floor), "vehicle": Bone((0, 0, 0), rise(0.12, 1, 3)), "boom": Bone((BOOM[0][0], CRANE_Y, BOOM[0][1]), boom)}
    for i in range(4):
        table[f"rib {i}"] = Bone(foot, swing(6 + (3 - i) * 0.5, 11.5 + (3 - i) * 0.5))
    for i, y in enumerate((RIBS[1], RIBS[2], Y1)):
        table[f"roof {i}"] = Bone((0, y, 1.5), unroll(11.5 + (2 - i) * 2, 14.0 + (2 - i) * 2, 1))
    table["foot"] = Bone((0, Y1, 0), unroll(5, 10, 1, 0.05))
    table["slope"] = Bone((0, 2.9, 0.7), unroll(9, 16.5, 1, 0.08))
    table["back"] = Bone((0, 0, 0), late(1.7, 9, 13))
    table["inside"] = Bone((0, 2.8, 0), unroll(15, 18.5, 1))
    table["front"] = Bone((0, 0, 0), late(1.75, 15.5, 18.5))
    table["fans"] = Bone(on_slope(FAN_X, 0.78), late(0.18, 16, 19))
    table["stacks"] = Bone((0, 0, 0), late(1.35, 16.5, 21))
    table["hood"] = Bone((0, 0, 0), lambda f: (still() if f >= 22.5 else ((-0.42 * (1 - ramp(f, 18, 22.5)), 0, -0.36 * (1 - ramp(f, 18, 22.5))), 0, (1, 1, 1))) if f >= 18
                         else ((0, 0, -30.0), 0, (1, 1, 1)))
    table["kerb"] = Bone((0, 2.5, 0), unroll(17, 22, 1, 0.05))
    return 24, table


def turning(direction=1):
    def pose(t):
        a = math.radians(PITCH)
        import numpy as np

        # The blades turn around the normal of the slope.
        out = {}
        for i in range(3):
            c, s = math.cos(math.tau * t * direction), math.sin(math.tau * t * direction)
            k = np.array((math.sin(a), 0, math.cos(a)))
            m = c * np.eye(3) + s * np.array(((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0))) + (1 - c) * np.outer(k, k)
            out[f"fan {i}"] = ((0, 0, 0), tuple(math.degrees(v) for v in (math.atan2(m[2, 1], m[2, 2]), -math.asin(max(-1, min(1, m[2, 0]))), math.atan2(m[1, 0], m[0, 0]))))
        return out

    return pose


def grab(t):
    """The claw goes down, closes, comes up, turns a little and opens again; then it rests."""
    def ease(a, b):
        return ramp(t, a, b, "smooth")

    down = 0.62 * (ease(0.06, 0.22) - ease(0.32, 0.50))
    shut = ease(0.22, 0.30) - ease(0.66, 0.74)
    yaw = 35 * (ease(0.48, 0.64) - ease(0.78, 0.96))
    sway = 1.6 * math.sin(math.tau * 3 * t) * (1 - abs(2 * t - 1))
    length = BOOM[1][1] - CLAW_Z
    out = {"cable": ((0, 0, 0), (0, sway, 0), (1, 1, 1 + down / length)), "claw": ((-math.sin(math.radians(sway)) * length, 0, -down), (0, 0, yaw))}
    for i in range(4):
        a = math.radians(45 + 90 * i + 90)
        turn = 24 * shut - 6
        out[f"leg {i}"] = ((0, 0, 0), (math.cos(a) * turn, math.sin(a) * turn, 0))
    return out


_TIP = (BOOM[1][0], CRANE_Y, BOOM[1][1])
_HUB = (BOOM[1][0], CRANE_Y, CLAW_Z)
_FANS = {f"fan {i}": (None, on_slope(FAN_X, y, 0.076)) for i, y in enumerate(FANS)}
_CLAW = {"cable": (None, _TIP), "claw": (None, _HUB)}
_CLAW.update({f"leg {i}": ("claw", (_HUB[0] + 0.08 * math.cos(math.radians(45 + 90 * i)), _HUB[1] + 0.08 * math.sin(math.radians(45 + 90 * i)), _HUB[2] - 0.08))
              for i in range(4)})
LOOPS = {
    "fans": (_FANS, {"spin": (2.6, turning())}, "ACTIVE", False),
    "fans_damaged": (_FANS, {"spin": (4.2, lambda t: {"fan 0": turning()(t)["fan 0"]})}),
    # Nothing tells the yard to play a PRODUCTION clip (only leaving units do), so the crane works quietly all the time.
    "claw": (_CLAW, {"grab": (12.0, grab)}, "ACTIVE", False),
}


def coat(t, sel, shade):
    """The owner's colour on big plates: calm, a few chips on the edges only."""
    from paint_lib import mix, noise, step, team_paint

    team_paint(t, sel, shade, 0.70)
    p = t.p[sel]
    run = noise(p, (7, 7, 0.9), 4, 61)
    t.col[sel] = mix(t.col[sel], t.col[sel] * 0.62, 0.22 * step(0.54, 0.80, run))


def groove(t, sel, mask, amount=0.6, depth=0.005):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


SAND = {"sand1": (186, 156, 90), "sand2": (170, 141, 78), "sand3": (153, 127, 71), "sand4": (136, 112, 63), "brown": (100, 80, 47)}


def sandy(t, sel, colour, dirt=1.0, seed=0):
    """GDI's worn paint, one tone per plate: soft clouds, runs from above, grime in the corners, pale chipped edges."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    if not sel.any():
        return
    p, colour = t.p[sel], rgb(*colour)
    wall = 1 - np.abs(t.n[sel, 2]) ** 2
    big, mid, fine = noise(p, 1.9, 4, 21 + seed), noise(p, 9, 3, 22), noise(p, 38, 3, 23)
    c = colour * (0.82 + 0.34 * big + 0.12 * (fine - 0.5))[:, None]
    run = noise(p, (13, 13, 1.7), 4, 24)
    c = mix(c, colour * np.array((0.54, 0.50, 0.44), np.float32), 0.42 * dirt * (0.35 + 0.65 * wall) * step(0.53, 0.75, run))
    smear = noise(p, (5, 5, 9), 4, 25)
    c = mix(c, rgb(84, 70, 46), 0.26 * dirt * step(0.585, 0.70, smear))
    c = mix(c, c * 0.30, 0.80 * step(0.62, 0.15, t.ao[sel]))
    edge = t.edge[sel]
    c = mix(c, np.minimum(c * 1.45 + 0.04, 1), 0.60 * edge * step(0.36, 0.60, mid))
    chip = step(0.76, 0.82, fine * 0.55 + 0.45 * edge) * step(0.42, 0.56, mid)
    c = mix(c, rgb(88, 82, 72), 0.8 * chip)
    t.col[sel] = c
    t.rough[sel] = 0.72 + 0.2 * (big - 0.5)
    t.metal[sel] = 0.4 * chip
    t.h[sel] += 0.0010 * mid - 0.0012 * chip


def stained(t, sel, light=1.0, tint=(1.0, 1.0, 1.0)):
    """Dirty concrete: pale and dark clouds, ochre dust, a few brown stains."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    p = t.p[sel]
    big, fine = noise(p, 1.0, 5, 9), noise(p, 24, 3, 10)
    c = mix(rgb(124, 119, 104), rgb(172, 166, 148), step(0.25, 0.75, big)) * light * np.array(tint, np.float32)
    c = mix(c, rgb(158, 134, 74), 0.50 * step(0.57, 0.70, noise(p, 2.3, 5, 11)) * step(0.40, 0.62, noise(p, 9, 3, 13)))
    c = mix(c, rgb(118, 92, 66), 0.38 * step(0.60, 0.76, noise(p, 1.4, 4, 14)))
    c = mix(c, rgb(88, 84, 74), 0.22 * step(0.58, 0.72, noise(p, 4.5, 4, 12)))
    c = mix(c, rgb(50, 47, 42), 0.65 * step(0.55, 0.15, t.ao[sel]))
    t.col[sel] = c * (0.84 + 0.32 * fine[:, None])
    t.rough[sel] = 0.93
    t.h[sel] += 0.003 * fine


def cracks(t, sel, uv, roots, seed=1, width=0.020, dark=0.80, deep=0.010):
    """Breaks that run out from where something hit: every arm wanders, forks and gets thinner until it ends; near the
    middle a few pieces have sunk. uv: two coordinates in metres for the chosen texels; roots: (u, v, length, arms)."""
    import random

    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    import numpy as np

    rng = random.Random(seed)
    pts, wide = [], []

    def walk(u, v, a, length, w):
        gone = 0.0
        while gone < length:
            d = rng.uniform(0.05, 0.15)
            a += rng.gauss(0, 0.20) + (rng.choice((-1, 1)) * rng.uniform(0.4, 0.8) if rng.random() < 0.22 else 0)
            for i in range(24):
                k = i / 24
                left_ = 1 - (gone + d * k) / length
                pts.append((u + math.cos(a) * d * k, v + math.sin(a) * d * k))
                wide.append(w * (0.22 + 0.78 * max(left_, 0)) * (0.75 + 0.5 * rng.random()))
            u, v, gone = u + math.cos(a) * d, v + math.sin(a) * d, gone + d
            if rng.random() < 0.30 and length - gone > 0.12 and w > 0.006:
                walk(u, v, a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.1), (length - gone) * rng.uniform(0.35, 0.8), w * 0.62)

    for u, v, length, arms in roots:
        turn = rng.uniform(0, math.tau)
        for i in range(arms):
            walk(u, v, turn + math.tau * i / arms + rng.uniform(-0.35, 0.35), length * rng.uniform(0.55, 1.1), width)
    q = np.stack(uv, 1)
    d, i = cKDTree(np.array(pts)).query(q, workers=8, distance_upper_bound=0.12)
    w = np.append(np.array(wide), 0.001)[np.minimum(i, len(wide))]
    d = np.where(np.isfinite(d), d, 9.0) + 0.004 * (noise(t.p[sel], 45, 2, 91) - 0.5)
    core = step(w * 0.5, w * 0.22, d)
    lip = step(w * 0.5 + 0.020, w * 0.5 + 0.004, d) * (1 - core) * step(0.42, 0.60, noise(t.p[sel], 17, 3, 92))
    t.col[sel] *= (1 - dark * core)[:, None] * (1 + 0.20 * lip)[:, None]
    t.h[sel] -= deep * core
    t.team[sel] *= 1 - 0.8 * core
    return core


def soot(t, places, strength=0.82):
    """Burnt patches: (centre, radius all black, radius where it ends)."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    out = np.zeros(len(t.p))
    for c, near, far in places:
        d = np.linalg.norm(t.p - np.array(c, np.float32), axis=1)
        out = np.maximum(out, step(far, near, d + 0.45 * (noise(t.p, 4, 4, 33) - 0.5)))
    t.col[:] = mix(t.col, rgb(26, 25, 27), strength * out)
    t.team *= 1 - 0.5 * out
    t.rough[:] = np.maximum(t.rough, 0.9 * out)


def paint(t, variant):
    from paint_lib import gdi_disc, gdi_emblem, line, metal, mix, noise, rgb, stamp, step

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    body = variant in ("", "damaged")
    if body:
        # Bare for a while during the buildup: without the shadow of the hood.
        t.ao[t["joint sand2 sand3 sand4"] & (n[:, 2] > 0.8) & (n[:, 0] > 0.3) & (z < slope_z(x) + 0.05) & (x > 1.22) & (x < 2.24) & (np.abs(y - 0.82) < 1.82)] = 0.95
        # The plates wait for their fans: no shadow of the rings on them.
        for fy in FANS:
            t.ao[t["sand1 sand2"] & (n[:, 2] > 0.8) & (z < slope_z(x) + 0.05) & (np.hypot((x - FAN_X) / math.cos(math.radians(PITCH)), y - fy) < 0.36)] = 0.95
        # The floor lies open first of all; only the ground under the crane keeps its shadow.
        t.ao[t["floor"] & (n[:, 2] > 0.9) & (y > -1.50)] = 1.0
    for i, name in enumerate(SAND):
        sandy(t, t[name], SAND[name], 0.9, i)
    coat(t, t["team"], 0.84)
    metal(t, t["joint"], rgb(66, 58, 42), 0.4, 0.85, 0.05)
    metal(t, t["frame"], rgb(78, 78, 80), 1.0, 0.6, 0.45)
    metal(t, t["steel"], rgb(126, 127, 130), 0.9, 0.5, 0.5)
    metal(t, t["blade"], rgb(150, 151, 154), 0.7, 0.42, 0.6)
    metal(t, t["dark"], rgb(36, 36, 39), 0.5, 0.7, 0.3)
    metal(t, t["track"], rgb(48, 46, 43), 1.0, 0.75, 0.3)
    metal(t, t["glass"], rgb(26, 32, 42), 0.0, 0.15, 0.1)
    if body:
        # Roof plates: grey sheet metal with ochre dust that runs down.
        s = t["roof"]
        metal(t, s, rgb(124, 122, 116), 0.7, 0.66, 0.3)
        t.col[s] = mix(t.col[s], rgb(126, 104, 64), 0.42 * step(0.48, 0.76, noise(p[s], (1.0, 9.0, 1.0), 4, 14)))
        t.col[s] = mix(t.col[s], rgb(62, 57, 48), 0.35 * step(0.56, 0.74, noise(p[s], (2.2, 6.0, 2.2), 4, 17)))
        # Hood and kerb: concrete, stained where the water runs over the edge; teeth under the slot.
        s = t["stone"]
        stained(t, s, 0.96, (1.0, 1.0, 0.97))
        s = t["stone"] & (x < 2.3)
        t.col[s] = mix(t.col[s], rgb(92, 84, 62), 0.40 * step(0.52, 0.74, noise(p[s], (1.0, 8, 1.0), 4, 16)))
        s = t["stone"] & (x > 2.13) & (x < 2.3) & (z < 1.06) & (np.abs(n[:, 1]) < 0.5)
        groove(t, s, line(y[s], 0.105, 0.05), 0.80, 0.02)
        s = t["stone"] & (x > 1.94) & (x < 2.3) & (z > 1.02) & (z < 1.28) & (y > -0.80) & (y < 2.44) & (n[:, 0] < 0.98)
        t.col[s] *= 0.32
        # Boom and vehicle: plate joints across.
        s = t["team"] & (y < -1.9) & (np.abs(y - CRANE_Y) < 0.17) & (z > 0.76)
        a = math.atan2(BOOM[1][1] - BOOM[0][1], BOOM[0][0] - BOOM[1][0])
        along = (BOOM[0][0] - x[s]) * math.cos(a) + (z[s] - BOOM[0][1]) * math.sin(a)
        groove(t, s, line(along + 0.06, 0.29, 0.014), 0.55)
        s = t["track"]
        groove(t, s, line(y[s] + 0.8 * z[s] * np.sign(y[s] + 2.25), 0.085, 0.035), 0.6, 0.012)
        # Ribbed walls.
        s = t["wall"]
        stained(t, s, 0.84)
        front = s & (np.abs(n[:, 1]) > 0.7)
        rib_ = 0.5 + 0.5 * np.cos(x[front] / 0.115 * math.tau)
        t.col[front] *= (0.70 + 0.34 * rib_)[:, None]
        t.h[front] += 0.012 * rib_
        # Floor: worn yard, the striped threshold, a worn sign under the claw and oil under the vehicle.
        s = t["floor"]
        stained(t, s, 0.98)
        band = s & (x > -2.85) & (x < 0.40) & (np.abs(y + 1.42) < 0.10) & (n[:, 2] > 0.9)
        bar = step(0.48, 0.52, np.abs(((x[band] - y[band]) / 0.36) % 1 - 0.5) * 2)
        worn = step(0.30, 0.44, noise(p[band], 9, 3, 71))
        t.col[band] = mix(t.col[band], mix(rgb(38, 35, 32), rgb(200, 148, 46), bar), 0.45 + 0.5 * worn)
        u, v = 0.5 + (x[s] + 1.05) / 0.96, 0.5 + (y[s] + 2.15) / 0.96
        kept = step(0.34, 0.50, noise(p[s], 7, 4, 74)) * (n[s, 2] > 0.9)
        t.col[s] = mix(t.col[s], t.col[s] * 0.42, 0.75 * kept * stamp(gdi_disc(), u, v))
        t.col[s] = mix(t.col[s], rgb(206, 176, 104), 0.80 * kept * stamp(gdi_emblem(), u, v))
        oil = step(0.75, 0.15, np.hypot((x[s] - 1.6) / 1.3, (y[s] + 2.2) / 0.8) + 0.5 * (noise(p[s], 3, 4, 72) - 0.5))
        t.col[s] *= 1 - 0.45 * oil[:, None]
        # Further into the hall the floor is dark and oily.
        t.col[s] = mix(t.col[s], t.col[s] * np.array((0.50, 0.48, 0.44), np.float32), step(-1.35, -0.60, y[s]) * step(2.36, 2.26, x[s]))
        s = t["inner"]
        t.col[s], t.rough[s] = mix(rgb(36, 33, 29), rgb(60, 55, 47), noise(p[s], 2.5, 3, 73)), 0.9
        s = t["crate"]
        metal(t, s, rgb(118, 92, 54), 0.8, 0.85, 0.0)
        groove(t, s, line(z[s] - 0.05, 0.125, 0.016), 0.55)
        s = t["lamp"]
        t.col[s], t.glow[s], t.rough[s] = rgb(240, 140, 40), rgb(190, 84, 12), 0.35
        s = t["flood"]
        t.col[s], t.glow[s], t.rough[s] = rgb(250, 240, 214), rgb(255, 236, 196), 0.3
        # Dirt low down.
        low = t[" ".join(SAND) + " team frame wall steel"]
        dust = step(0.42, 0.04, z[low] + 0.25 * (noise(p[low], 5, 4, 42) - 0.5))
        t.col[low] = mix(t.col[low], rgb(96, 82, 56), 0.42 * dust * (1 - 0.6 * t.team[low]))
    s = t["torn"]
    t.col[s] = rgb(52, 47, 44) * (0.45 + noise(p[s], 12, 4, 9))[:, None]
    t.rough[s] = 0.95
    if variant == "damaged":
        plates = " ".join(SANDS)
        s = t["floor"] & (n[:, 2] > 0.9)
        cracks(t, s, (x[s], y[s]), ((-1.2, -2.15, 1.5, 4), (2.55, -0.95, 0.8, 3), (0.2, -2.75, 0.7, 2)), 5, 0.030)
        s = t[plates + " joint stone"] & (n[:, 0] > 0.3) & (n[:, 2] > 0.4) & (x > 0.6)
        cracks(t, s, (x[s] / math.cos(math.radians(PITCH)), y[s]), ((2.05, 1.9, 1.5, 5), (1.0, 0.30, 0.7, 3), (2.0, 0.2, 0.7, 3)), 11, 0.024)
        s = t["roof team joint " + plates] & (n[:, 2] > 0.7) & (n[:, 0] < 0.1) & (x < 0.5) & (y > -1.4)
        cracks(t, s, (x[s], y[s]), ((-1.45, 0.80, 1.4, 5), (0.0, 0.75, 0.8, 3), (-1.0, -0.65, 0.8, 3), (-0.4, 2.3, 0.7, 3)), 3, 0.024)
        s = t["stone team"] & (x > 2.3)
        cracks(t, s, (x[s] + z[s], y[s]), ((2.95, 0.95, 0.7, 4), (2.95, 1.70, 0.6, 3)), 7, 0.024)
        soot(t, (((-1.45, 0.72, 1.4), 0.48, 1.10), ((1.76, 2.25, 1.1), 0.42, 1.15), ((2.65, 1.25, 0.2), 0.28, 0.75)))
