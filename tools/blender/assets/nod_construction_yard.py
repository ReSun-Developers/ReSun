"""Nod Construction Yard (GACNST), 3x3 cells.

A half-round hall along Y, open towards -Y. Its ribs end at the ridge; from there a steep slope with three fans and a
hooded vent falls towards +X. The unfolded MCV stands in front of the opening and reaches over the yard with its crane.
Shapes and places after the original sprite, plates and crane after Westwood's renders; dark steel, red ribs, the struts at
the ends of the slope and the lattice at its foot after Rewire's Nod yard."""
import contextlib
import math

from buildup_poses import Bone, late, mix, ramp, rise

NAME = "nod_construction_yard"
FOLDER = "structures/nod"
ART = "structures/nod/nod_construction_yard_art.tres"
SIZE = {"": 2048, "damaged": 2048, "fans": 256, "fans_damaged": 256, "claw": 512}
VARIANTS = ("", "damaged", "fans", "fans_damaged", "claw")
PARTS = ["team", "trim", "roof", "floor", "wall", "steel", "dark", "inner", "lamp", "flood", "glass", "crate", "track", "torn", "blade", "plate", "hull"]
BEVEL = 0.014
SHARP = 28.0
CHASE = {"seconds": 2.0, "steps": 15, "row_delay": 1, "energy": 2.4, "warm": (1.0, 0.45, 0.05), "flash": (1.0, 0.85, 0.35),
         "pale": (1.0, 0.55, 0.10), "flare": (1.0, 0.40, 0.05), "deep": (0.9, 0.25, 0.02)}

# Outline of the hall seen from the front (-Y): x, z from the foot on the left to the ridge.
ARCH = [(-2.95, 0.05), (-2.93, 0.36), (-2.74, 0.70), (-2.32, 1.03), (-1.70, 1.31), (-0.95, 1.53), (-0.20, 1.69), (0.50, 1.79)]


def smooth(line):
    """Twice as many points along a curve; every second one is an old one."""
    out = [line[0]]
    for i in range(len(line) - 1):
        a, b, c, d = line[max(i - 1, 0)], line[i], line[i + 1], line[min(i + 2, len(line) - 1)]
        out += [tuple((9 * (b[k] + c[k]) - a[k] - d[k]) / 16 for k in range(2)), c]
    return out


ARCH = smooth(ARCH)
RIDGE, EAVE = (0.50, 1.79), (2.42, 0.77)
PITCH = math.degrees(math.atan2(RIDGE[1] - EAVE[1], EAVE[0] - RIDGE[0]))
RIBS = [-1.15 + 0.67 * i for i in range(7)]
FANS = [-0.42, 0.78, 1.98]
FAN_X = 0.90
CRANE_Y = -2.15
BOOM = ((2.05, 0.80), (-0.48, 1.93))  # root and tip, x and z
CLAW_Z = 0.98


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


def on_slope(x, y, w=0.0):
    a = math.radians(PITCH)
    return x + math.sin(a) * w, y, slope_z(x) + math.cos(a) * w


def hall(b, damaged):
    # Roof plates between the ribs.
    for i, (y0, y1) in enumerate(zip(RIBS, RIBS[1:])):
        b.bone = f"roof {i}"
        if damaged and i in (2, 3):
            strip(b, ARCH[:9], y0, y1, 0.0, 0.07, "roof")
            (ax, az), (bx, bz) = ARCH[8], ARCH[12]
            d = math.hypot(bx - ax, bz - az)
            ux, uz = (bx - ax) / d, (bz - az) / d

            def frame(u, v, w, ax=ax, az=az, ux=ux, uz=uz):
                return ax + ux * u - uz * w, v, az + uz * u + ux * w

            size = ((0.12, 1.32, y0 + 0.10, y1 + 0.02), (0.42, 1.12, y0 - 0.02, y1 - 0.14))[i - 2]
            holed(b, frame, [(0, y0), (d, y0), (d, y1), (0, y1)], ragged(size[0], size[1], max(size[2], y0 + 0.02), min(size[3], y1 - 0.02), 5 + i, 4, 0.30), "roof", 0.07)
            strip(b, ARCH[12:], y0, y1, 0.0, 0.07, "roof")
        else:
            strip(b, ARCH, y0, y1, 0.0, 0.07, "roof")
    for i, y in enumerate(RIBS):
        b.bone = f"rib {i}"
        if i in (0, 6):
            s = -1 if i == 0 else 1
            strip(b, ARCH, *sorted((y - 0.17 * s * -1, y - 0.10 * s)), 0.11, 0.15, "team")
        elif damaged and i == 3:
            strip(b, ARCH[:7] + [(-1.86, 1.24)], y - 0.075, y + 0.075, 0.06, 0.01, "team")
            strip(b, [(-0.52, 1.622)] + ARCH[12:], y - 0.075, y + 0.075, 0.06, 0.01, "team")
        else:
            strip(b, ARCH, y - 0.075, y + 0.075, 0.06, 0.01, "team")
    # Ridge with the lamps.
    b.bone = "slope"
    bevelled(b, [(0.36, 1.72), (0.64, 1.66), (0.66, 1.79), (0.56, 1.90), (0.42, 1.90)], "y", RIBS[0] - 0.19, RIBS[-1] + 0.12, "team", 0.03, 0.02)
    for i, y in enumerate(RIBS):
        b.box((0.54, y, 1.93), (0.17, 0.17, 0.10), "steel", taper=0.025)
        if not (damaged and i in (2, 3, 5)):
            with b.at(loc=(0.60, y, 1.95), rot=(0, 40, 0)):
                b.lathe((0, 0, 0), [(0.052, 0.0, "lamp"), (0.045, 0.05, "lamp"), (0, 0.065, "lamp")], 8)
    b.box((0.50, -1.245, 1.60), (0.24, 0.20, 0.26), "trim", floor=True)
    # Low vents on the roof.
    for i, k in ((0, 11), (4, 10)):
        b.bone = f"roof {i}"
        (ax, az), (cx, cz) = ARCH[k], ARCH[k + 1]
        with b.at(loc=((ax + cx) / 2, (RIBS[i] + RIBS[i + 1]) / 2, (az + cz) / 2), rot=(0, -math.degrees(math.atan2(cz - az, cx - ax)), 0)):
            b.box((0, 0, 0.03), (0.42, 0.26, 0.09), "steel", taper=0.03)
    # Back wall; from the inside it closes the hall.
    b.bone = "back"
    outline = [(x, z - 0.05) for x, z in ARCH] + [(EAVE[0] - 0.05, EAVE[1] - 0.06), (EAVE[0] - 0.05, 0.05)]
    with solid(b):
        b.loft([[(x, y, z) for x, z in outline] for y in (2.78, 2.86)], "wall")
    # Wall between the hall and the rooms under the slope.
    b.bone = "inside"
    b.box((0.47, 0.82, 0.88), (0.06, 3.92, 1.66), "inner")
    # Stores in the hall.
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
        b.box((x, y0 - 0.02, 0.05 + z1 / 2), (0.08, 0.12, z1), "trim", taper=0.012)
    b.box(((x0 + x1) / 2, y0 - 0.02, z1 + 0.06), (x1 - x0 + 0.20, 0.14, 0.10), "trim", taper=0.012, floor=True)
    # Trims of Westwood's wall: the edge at the opening and a band at half height.
    b.box((0.46, -1.19, 0.88), (0.13, 0.22, 1.66), "team")
    with solid(b):
        b.loft([[(0.52, y, 0.98), (2.02, y, 0.98), (1.88, y, 1.06), (0.52, y, 1.06)] for y in (y0 - 0.05, y0)], "team")
    # Floodlight over the yard.
    b.box((0.40, -1.33, 1.20), (0.20, 0.12, 0.16), "steel", taper=0.02, floor=True)
    with b.at(loc=(0.40, -1.39, 1.19), rot=(75, 0, 0)):
        b.lathe((0, 0, 0), [(0.066, -0.02, "steel"), (0.066, 0.03, "steel"), (0.050, 0.03, "flood"), (0, 0.045, "flood")], 8)


def slope(b, damaged):
    b.bone = "slope"
    y0, y1 = -1.20, 2.86
    if damaged:
        bevelled(b, [(RIDGE[0], RIDGE[1] - 0.13), (EAVE[0], EAVE[1] - 0.13), EAVE, RIDGE], "y", y0, 1.62, "plate", 0.001, 0.0005)
        holed(b, lambda u, v, w: on_slope(u, v, w), [(RIDGE[0], 1.62), (EAVE[0], 1.62), (EAVE[0], y1), (RIDGE[0], y1)],
              ragged(1.22, 2.30, 1.88, 2.62, 8, 5, 0.30), "plate", 0.1, 0.42)
    else:
        bevelled(b, [(RIDGE[0], RIDGE[1] - 0.13), (EAVE[0], EAVE[1] - 0.13), EAVE, RIDGE], "y", y0, y1, "plate", 0.001, 0.0005)
    # Battens between the fans.
    for y in (0.18, 1.38):
        strip(b, [(0.62, slope_z(0.62)), (1.42, slope_z(1.42))], y - 0.05, y + 0.05, 0.035, 0.0, "team")
    # Heavy frames along both ends, the eave and the posts below.
    line = [(RIDGE[0] - 0.07, slope_z(RIDGE[0] - 0.07)), (EAVE[0] + 0.05, slope_z(EAVE[0] + 0.05))]
    strip(b, line, y0 - 0.14, y0 + 0.09, 0.06, 0.15, "team")
    if damaged:
        strip(b, [line[0], (1.52, slope_z(1.52))], y1 - 0.09, y1 + 0.12, 0.06, 0.15, "team")
        strip(b, [(2.02, slope_z(2.02)), line[1]], y1 - 0.09, y1 + 0.12, 0.06, 0.15, "team")
    else:
        strip(b, line, y1 - 0.09, y1 + 0.12, 0.06, 0.15, "team")
    # The frames run on over the eave and down to the ground as struts.
    b.bone = "strut"
    for lo, hi in ((y0 - 0.14, y0 + 0.09), (y1 - 0.09, y1 + 0.12)):
        with solid(b):
            b.loft([[(x, y, z) for x, z in ((2.36, 0.66), (2.44, 0.88), (2.995, 0.11), (2.97, 0.0), (2.80, 0.0))] for y in (lo, hi)], "team")
    b.bone = "foot"
    bevelled(b, [(2.30, 0.60), (2.50, 0.58), (2.52, 0.68), (2.42, 0.785), (2.30, 0.80)], "y", y0 + 0.05, y1 - 0.05, "plate", 0.03, 0.02)
    b.box((2.34, (y0 + y1) / 2, 0.33), (0.10, y1 - y0 - 0.1, 0.60), "wall")
    for y in (y0 - 0.02, y1):
        b.box((2.40, y, 0.36), (0.18, 0.22, 0.66), "wall", taper=0.015)
    # Stepped foot: plates in the owner's colour, then a grey kerb.
    for i in range(7):
        a = -0.92 + 0.513 * i
        if damaged and i == 4:
            bevelled(b, [(2.37, 0.05), (2.66, 0.05), (2.62, 0.20), (2.52, 0.30), (2.37, 0.24)], "y", a + 0.10, a + 0.505, "torn", 0.02, 0.012)
            continue
        bevelled(b, [(2.36, 0.05), (2.77, 0.05), (2.76, 0.22), (2.70, 0.30), (2.36, 0.52)], "y", a, a + 0.505, "plate", 0.02, 0.015)
    b.bone = "kerb"
    bevelled(b, [(2.70, 0.03), (2.99, 0.03), (2.98, 0.11), (2.94, 0.15), (2.70, 0.24)], "y", -0.72, 2.50 if not damaged else 1.0, "steel", 0.03, 0.02)
    if damaged:
        bevelled(b, [(2.70, 0.03), (2.99, 0.03), (2.98, 0.11), (2.94, 0.15), (2.70, 0.24)], "y", 1.52, 2.50, "steel", 0.03, 0.02)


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
        b.loft([cut(y0, 0.13, 0.10), cut(y0 + 0.17, 0, 0)], "roof")
    if not damaged:
        with solid(b):
            b.loft([cut(end, 0, 0), cut(y1, 0.13, 0.10)], "roof")
    notch = [whole[0], back[0], back[1], (2.21, 1.05), (1.98, 1.03), (1.96, 1.26), (2.135, 1.275), front[0], front[1], front[2]]
    with solid(b):
        b.loft([[(x, y, h) for x, h in notch] for y in (y0 + 0.17, end)], "roof")
    bevelled(b, [(1.95, 1.06), (2.09, 1.06), (2.09, 1.17), (2.05, 1.20), (1.95, 1.20)], "y", y0 + 0.20, end - (0.03 if not damaged else 0.25), "team", 0.02, 0.012)
    for y in (0.22, 1.42):
        b.box((1.80, y, 1.415), (0.34, 0.50, 0.05), "steel", taper=0.02)


def fan_rings(b, damaged):
    b.bone = "fans"
    for i, y in enumerate(FANS):
        with b.at(loc=on_slope(FAN_X, y), rot=(0, PITCH, 0)):
            r = 0.345
            b.lathe((0, 0, 0), [(r, -0.03, "steel"), (r, 0.07, "steel"), (r - 0.03, 0.105, "steel"), (r - 0.075, 0.105, "dark"), (r - 0.085, 0.008, "dark"),
                                (0, 0.008, "dark")], 20)
            for a in range(4):
                c, s = math.cos(math.radians(45 + 90 * a)), math.sin(math.radians(45 + 90 * a))
                b.box((c * r, s * r, 0.05), (0.09, 0.09, 0.13), "steel", yaw=45 + 90 * a, taper=0.015)


def stacks(b, damaged):
    b.bone = "stacks"
    x, y = -1.15, 1.70
    b.lathe((x, y, 0), [(0.235, 1.38, "steel"), (0.235, 1.53, "steel"), (0.18, 1.56, "hull"), (0.17, 2.10, "hull"), (0.20, 2.12, "hull"), (0.20, 2.24, "hull"),
                        (0.17, 2.27, "hull"), (0.125, 2.27, "dark"), (0.115, 2.05, "dark"), (0, 2.05, "dark")], 14)
    b.tube([(x + 0.05, y + 0.02, 2.04), (x + 0.05, y + 0.02, 2.74)], [0.022, 0.012], 5, "steel", cap=True)
    x, y = -1.46, 1.32
    b.lathe((x, y, 0), [(0.10, 1.32, "steel"), (0.10, 1.45, "steel"), (0.066, 1.47, "hull")] + ([(0.062, 1.78, "hull"), (0, 1.78, "torn")] if damaged else [
        (0.060, 2.10, "hull"), (0.078, 2.12, "hull"), (0.078, 2.20, "hull"), (0, 2.22, "hull")]), 10)
    if damaged:
        with b.at(loc=(x, y, 1.76), rot=(14, -20, 0)):
            b.lathe((0, 0, 0), [(0.056, 0.0, "hull"), (0.060, 0.34, "hull"), (0.078, 0.36, "hull"), (0.078, 0.44, "hull"), (0, 0.46, "hull")], 8)
    else:
        b.tube([(x, y, 2.18), (x, y, 2.56)], [0.018, 0.010], 5, "steel", cap=True)


def crane(b):
    x0, y = 1.95, CRANE_Y
    b.bone = "vehicle"
    # Hull and cab; the driver looks towards -Y.
    bevelled(b, [(-2.93, 0.26), (-2.80, 0.17), (-1.36, 0.17), (-1.36, 0.52), (-2.44, 0.52), (-2.86, 0.42)], "x", x0 - 0.29, x0 + 0.29, "hull", 0.04, 0.03)
    bevelled(b, [(-2.86, 0.42), (-2.36, 0.42), (-2.36, 0.72), (-2.56, 0.74), (-2.66, 0.71)], "x", x0 - 0.235, x0 + 0.235, "hull", 0.05, 0.02)
    with b.at(loc=(x0, -2.765, 0.575), rot=(-37, 0, 0)):
        b.box((0, -0.004, 0.0), (0.34, 0.05, 0.22), "glass", taper=0.0, floor=True)
    b.box((x0, -1.62, 0.56), (0.44, 0.44, 0.12), "steel", taper=0.03)
    for dx in (-0.14, 0.14):
        b.tube([(x0 + dx, -1.36, 0.46), (x0 + dx, -1.24, 0.40)], 0.045, 6, "dark", cap=True)
    for dx in (-0.17, 0.17):
        b.box((x0 + dx, -2.925, 0.335), (0.09, 0.05, 0.05), "flood", floor=True)
        b.box((x0 + dx, -2.52, 0.75), (0.05, 0.10, 0.05), "steel")
    b.box((x0 - 0.29, -2.05, 0.42), (0.10, 0.50, 0.14), "steel", taper=0.02, floor=True)
    b.box((x0 + 0.29, -1.75, 0.42), (0.10, 0.40, 0.14), "steel", taper=0.02, floor=True)
    # Track pods on short arms.
    for px, py, w in ((1.26, -2.30, 0.21), (2.62, -2.22, 0.20)):
        profile = [(-0.55, 0.28), (-0.40, 0.03), (0.40, 0.03), (0.55, 0.28), (0.50, 0.34), (-0.50, 0.34)]
        bevelled(b, [(py + v, z) for v, z in profile], "x", px - w * 0.82, px + w * 0.82, "track", 0.02, 0.02)
        bevelled(b, [(py - 0.60, 0.25), (py + 0.60, 0.25), (py + 0.50, 0.42), (py + 0.30, 0.47), (py - 0.36, 0.47), (py - 0.52, 0.40)], "x", px - w - 0.02, px + w + 0.02,
                 "hull", 0.05, 0.035)
        for dy in (-0.18, 0.22):
            b.beam((px, py + dy, 0.31), (x0, py + dy, 0.33), 0.13, 0.12, "steel")
    # Turntable, yoke and boom in three telescoping boxes.
    b.lathe((x0, y, 0), [(0.27, 0.50, "steel"), (0.27, 0.58, "steel"), (0.23, 0.60, "dark"), (0.23, 0.64, "dark")], 14)
    b.bone = "boom"
    (ax, az), (cx, cz) = BOOM
    for dy in (-0.20, 0.20):
        bevelled(b, [(1.72, 0.60), (2.26, 0.60), (2.20, 0.90), (2.05, 0.98), (1.88, 0.90)], "y", y + dy - 0.045, y + dy + 0.045, "steel", 0.015, 0.015)
    a = math.degrees(math.atan2(cz - az, ax - cx))
    length = math.hypot(cx - ax, cz - az)
    with b.at(loc=(ax, y, az), rot=(0, a - 180, 0)):
        # Along local +X towards the tip; local -Z is up after the turn.
        for x1, x2, w, up, low in ((-0.28, 1.10, 0.155, -0.17, 0.16), (1.02, 1.98, 0.130, -0.15, 0.11), (1.90, length, 0.105, -0.13, 0.06)):
            bevelled(b, [(x1, up), (x2, up), (x2, low - 0.04), (x2 - 0.05, low), (x1 + 0.05, low), (x1, low - 0.05)], "y", -w, w, "hull", 0.035, 0.03)
        for x1, w, h in ((1.06, 0.180, 0.36), (1.94, 0.155, 0.31)):
            b.box((x1, 0, -0.015), (0.09, 2 * w, h), "steel", floor=True)
        b.box((-0.20, 0, 0.0), (0.26, 0.40, 0.30), "steel", floor=True, taper=0.0)
        bevelled(b, [(length - 0.10, -0.10), (length + 0.10, -0.06), (length + 0.12, 0.10), (length - 0.06, 0.10)], "y", -0.135, 0.135, "steel", 0.02, 0.015)
    for dy in (-0.10, 0.10):
        b.tube([(1.72, y + dy, 0.62), (1.42, y + dy, 0.83)], 0.050, 6, "dark", cap=True)
        b.tube([(1.42, y + dy, 0.83), (1.20, y + dy, 1.00)], 0.030, 6, "blade", cap=True)


def rubble(b):
    b.bone = "floor"
    pieces = [(2.80, 1.22, 0.10, 0.20, 25, "plate"), (2.62, 1.30, 0.08, 0.15, 60, "steel"), (2.86, 1.52, 0.06, 0.11, 10, "plate"),
              (-0.95, 0.10, 0.10, 0.26, 35, "roof"), (-1.35, -0.35, 0.07, 0.17, 70, "roof"), (-0.70, -0.62, 0.06, 0.13, 15, "team"), (-1.75, 0.20, 0.06, 0.15, 50, "torn")]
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
        b.lathe((0, 0, 0), [(0, -0.19, "steel"), (0.085, -0.19, "steel"), (0.085, -0.13, "dark"), (0.070, -0.13, "dark"), (0.070, 0.13, "steel"), (0.085, 0.13, "steel"),
                            (0.085, 0.19, "steel"), (0, 0.19, "steel")], 10)
    b.lathe((x, y, CLAW_Z), [(0, -0.17, "steel"), (0.07, -0.17, "steel"), (0.11, -0.12, "steel"), (0.11, -0.06, "steel"), (0, -0.04, "steel")], 8)
    for i in range(4):
        b.bone = f"leg {i}"
        with b.at(loc=(x, y, CLAW_Z), rot=(0, 0, 45 + 90 * i)):
            b.beam((0.08, 0, -0.08), (0.34, 0, -0.17), 0.075, 0.075, "steel")
            b.box((0.345, 0, -0.18), (0.085, 0.095, 0.085), "dark", floor=True)
            b.beam((0.345, 0, -0.17), (0.40, 0, -0.50), 0.060, 0.060, "dark")
            b.beam((0.40, 0, -0.49), (0.31, 0, -0.68), 0.045, 0.045, "steel")


def fans(b, damaged):
    for i, y in enumerate(FANS):
        b.bone = f"fan {i}"
        blades = range(5) if not damaged or i == 0 else (0, 1, 3) if i == 1 else (2,)
        with b.at(loc=on_slope(FAN_X, y, 0.045), rot=(0, PITCH, 0)):
            b.lathe((0, 0, 0), [(0.075, -0.03, "steel"), (0.075, 0.025, "steel"), (0.045, 0.045, "steel"), (0, 0.045, "steel")], 10)
            for k in blades:
                with b.at(rot=(0, 0, 72 * k + 20 * i)):
                    with solid(b):
                        b.loft([[(0.05, -0.030, -0.012), (0.05, 0.030, 0.012), (0.05, 0.026, 0.020), (0.05, -0.034, -0.004)],
                                [(0.248, -0.085, -0.022), (0.248, 0.085, 0.022), (0.248, 0.082, 0.030), (0.248, -0.088, -0.014)]], "blade")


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
        b.bone = "roof 3"
        for p, q in (((-1.60, 0.42, 1.25), (-0.30, 0.55, 1.50)), ((-1.45, 0.95, 1.27), (-0.95, 0.72, 1.12))):
            b.beam(p, q, 0.05, 0.05, "steel")
        b.bone = "hood"
        for y, x in ((2.05, 1.75), (2.42, 1.62)):
            b.beam((x, y, slope_z(x) - 0.30), (x + 0.16, y - 0.10, slope_z(x) + 0.16), 0.045, 0.045, "steel")
        b.beam((1.35, 1.72, 1.30), (1.45, 2.22, 1.36), 0.07, 0.05, "steel")
    # The ribs swing over the yard before the roof covers them: the player sees the inner side of their steep half.
    ribs = ("rib 1", "rib 2", "rib 3", "rib 4", "rib 5")
    prune(b, ("floor",), None if damaged else lambda bone, part, n: bone in ribs and part == "team" and n.x > 0.2 and n.z < 0.1)


def lights(b, damaged):
    toward = (0.62, -0.60, 0.50)
    for i, y in enumerate(RIBS):
        if damaged and i in (2, 3, 5):
            continue
        b.glow((0.68, y - 0.03, 2.01), toward, 0.34, 0.34, i)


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

    foot = (-2.95, 0, 0.05)
    table = {"floor": Bone((2.2, -2.6, 0), floor), "vehicle": Bone((0, 0, 0), rise(0.12, 1, 3)), "boom": Bone((BOOM[0][0], CRANE_Y, BOOM[0][1]), boom)}
    for i in range(7):
        table[f"rib {i}"] = Bone(foot, swing(6 + (6 - i) * 0.25, 11.5 + (6 - i) * 0.25))
        if i < 6:
            table[f"roof {i}"] = Bone((0, RIBS[i + 1], 1.5), unroll(11.5 + (5 - i), 13.0 + (5 - i), 1))
    table["foot"] = Bone((0, 2.86, 0), unroll(5, 10, 1, 0.05))
    table["strut"] = Bone((0, 0, 0), late(0.95, 14, 17.5))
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

    down = 0.27 * (ease(0.06, 0.22) - ease(0.32, 0.50))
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
_FANS = {f"fan {i}": (None, on_slope(FAN_X, y, 0.045)) for i, y in enumerate(FANS)}
_CLAW = {"cable": (None, _TIP), "claw": (None, _HUB)}
_CLAW.update({f"leg {i}": ("claw", (_HUB[0] + 0.08 * math.cos(math.radians(45 + 90 * i)), _HUB[1] + 0.08 * math.sin(math.radians(45 + 90 * i)), _HUB[2] - 0.08))
              for i in range(4)})
LOOPS = {
    "fans": (_FANS, {"spin": (2.6, turning())}, "ACTIVE", False),
    "fans_damaged": (_FANS, {"spin": (4.2, lambda t: {"fan 0": turning()(t)["fan 0"]})}),
    # Nothing tells the yard to play a PRODUCTION clip (only leaving units do), so the crane works quietly all the time.
    "claw": (_CLAW, {"grab": (12.0, grab)}, "ACTIVE", False),
}


def concrete(t, sel, light=1.0, seams=()):
    """Worn slab: pale patches, rust-brown stains and hairline joints given as (axis, places)."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    p = t.p[sel]
    big, fine = noise(p, 1.3, 4, 9), noise(p, 30, 3, 10)
    c = mix(rgb(112, 112, 108), rgb(152, 150, 142), big) * light
    c = mix(c, rgb(120, 98, 70), 0.38 * step(0.55, 0.74, noise(p, 2.1, 4, 11)))
    c = c * (0.86 + 0.28 * fine[:, None])
    joint = np.zeros(len(p))
    for axis, places in seams:
        for at in places:
            joint = np.maximum(joint, step(0.016, 0.007, np.abs(p[:, axis] - at)))
    t.col[sel] = c * (1 - 0.5 * joint[:, None])
    t.rough[sel] = 0.92
    t.h[sel] += 0.003 * fine - 0.008 * joint


def coat(t, sel, shade):
    """The owner's colour on big plates: calm, a few chips on the edges only."""
    from paint_lib import mix, noise, step, team_paint

    team_paint(t, sel, shade, 0.70)
    p = t.p[sel]
    run = noise(p, (7, 7, 0.9), 4, 61)
    t.col[sel] = mix(t.col[sel], t.col[sel] * 0.62, 0.22 * step(0.54, 0.80, run))


def steel(t, sel, colour, grime=1.0):
    """Nod's worn dark steel, as on the War Factory: soft tones, brown runs, paler edges."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    q = t.p[sel]
    fine, runs = noise(q, 24, 3, 2), noise(q, (6, 6, 0.9), 4, 3)
    c = mix(colour * 0.80, colour * 1.22, noise(q, 1.7, 5, 1))
    c = mix(c, rgb(88, 74, 46), 0.45 * grime * step(0.52, 0.72, noise(q, (3.0, 3.0, 1.0), 4, 4)))
    c = mix(c, colour * 0.45, 0.45 * step(0.56, 0.74, runs))
    c = mix(c, colour * 0.45, 0.55 * step(0.55, 0.15, t.ao[sel]))
    c = mix(c, np.minimum(colour * 2.1, 1), 0.60 * t.edge[sel] * step(0.38, 0.6, fine))
    t.col[sel] = c * (0.88 + 0.24 * fine)[:, None]
    t.rough[sel] = 0.62 + 0.25 * (runs - 0.5)
    t.metal[sel] = 0.3
    t.h[sel] += 0.0015 * fine


def groove(t, sel, mask, amount=0.6, depth=0.005):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def outline_mask(u, v, w, h, cut, width):
    """Closed outline of a rectangle with cut corners around (0, 0): 1 on the line."""
    from paint_lib import step

    import numpy as np

    d = np.maximum(np.maximum(np.abs(u) - w, np.abs(v) - h), (np.abs(u) + np.abs(v) - (w + h - cut)) * 0.7071)
    return step(width, width * 0.4, np.abs(d)), d


def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, nod_emblem, nod_shield, noise, rgb, stamp, step

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    body = variant in ("", "damaged")
    if body:
        # Bare for a while during the buildup: without the shadow of the hood.
        t.ao[t["plate"] & (n[:, 2] > 0.8) & (n[:, 0] > 0.3) & (x > 1.22) & (x < 2.24) & (np.abs(y - 0.82) < 1.82)] = 0.95
        # The floor lies open first of all; only the ground under the crane keeps its shadow.
        t.ao[t["floor"] & (n[:, 2] > 0.9) & (y > -1.50)] = 1.0
    coat(t, t["team"], 0.86)
    steel(t, t["trim"], rgb(54, 54, 59), 0.6)
    steel(t, t["plate"], rgb(94, 94, 97), 0.9)
    steel(t, t["hull"], rgb(92, 90, 84), 0.9)
    metal(t, t["steel"], rgb(92, 93, 100), 0.8, 0.5, 0.55)
    metal(t, t["blade"], rgb(150, 150, 156), 0.7, 0.42, 0.6)
    metal(t, t["dark"], rgb(24, 24, 27), 0.5, 0.7, 0.3)
    metal(t, t["track"], rgb(34, 33, 32), 1.0, 0.75, 0.3)
    metal(t, t["glass"], rgb(26, 32, 42), 0.0, 0.15, 0.1)
    if body:
        # Roof plates: sheet metal with dull brown streaks that run down.
        s = t["roof"]
        steel(t, s, rgb(70, 72, 78), 0.6)
        streak = noise(p[s], (1.0, 9.0, 1.0), 4, 14)
        t.col[s] = mix(t.col[s], rgb(66, 54, 42), 0.42 * step(0.52, 0.76, streak))
        s = t["roof"] & (x > 2.13) & (z < 1.06) & (np.abs(n[:, 1]) < 0.5)
        groove(t, s, line(y[s], 0.105, 0.05), 0.85, 0.02)
        s = t["roof"] & (x > 1.94) & (z > 1.02) & (z < 1.28) & (y > -0.80) & (y < 2.44) & (n[:, 0] < 0.98)
        t.col[s] *= 0.35
        # Slope: one closed frame around every fan.
        s = t["plate"] & (x > RIDGE[0]) & (x < 1.30) & (n[:, 2] > 0.8) & (n[:, 0] > 0.3)
        for fy in FANS:
            m, d = outline_mask((x[s] - FAN_X) / math.cos(math.radians(PITCH)), y[s] - fy, 0.40, 0.50, 0.22, 0.013)
            groove(t, s, m, 0.62, 0.007)
            t.col[s] *= 1 - 0.10 * (d < 0)[:, None]
        # Slope below the hood and beside it: broad soft bands like the pressed plates of the original.
        s = t["plate"] & (n[:, 2] > 0.8) & (n[:, 0] > 0.3) & (x < EAVE[0])
        t.col[s] *= (0.93 + 0.07 * np.cos(p[s, 1] / 0.335 * math.tau))[:, None]
        # Pressed plates of different age, one per third of a rib field.
        tone = np.array((1.0, 0.86, 1.10, 0.93, 1.05, 0.82, 1.12))[np.floor((p[s, 1] + 1.2) / 0.67).astype(int) % 7]
        t.col[s] *= tone[:, None]
        # Louvres between the fans, as on Rewire's.
        for fy in (0.18, 1.38):
            here = t["plate"] & (n[:, 0] > 0.3) & (n[:, 2] > 0.8) & (np.abs(y - fy) < 0.17) & (x > 0.68) & (x < 1.24)
            across = np.abs(y[here] - fy)
            groove(t, here, line(x[here], 0.092, 0.040) * step(0.045, 0.055, across) * step(0.165, 0.150, across), 0.8, 0.012)
        # Foot of the slope: a rusty girder with diagonals in front of a black recess.
        s = t["plate"] & (x > 2.52) & (z < 0.50)
        up = np.where(z[s] > 0.30, 0.25 + (2.70 - x[s]) * 1.19, np.maximum(z[s] - 0.05, 0))  # length up the bent face
        bay = 0.5135
        q = ((y[s] + 0.92) / bay) % 2
        rise = up / 0.46
        diagonal = np.abs(rise - (1 - np.abs(q - 1))) * 0.46 * 0.74
        bars = np.max([step(0.036, 0.028, diagonal), step(0.045, 0.034, up), step(0.415, 0.430, up), step(0.030, 0.022, np.abs((q % 1) - np.round(q % 1)) * bay)], axis=0)
        rust = mix(rgb(104, 76, 60), rgb(152, 108, 80), noise(p[s], 6, 3, 18))
        t.col[s] = mix(rgb(17, 17, 19) * (0.7 + 0.6 * noise(p[s], 8, 3, 19))[:, None], rust, bars)
        t.h[s] += 0.014 * bars
        # Nod's sign lies on the hood, upright for the player.
        s = t["roof"] & (n[:, 2] > 0.9) & (x > 1.40) & (x < 2.10) & (z > 1.25) & (np.abs(y - 0.82) < 0.4)
        u, v = (y[s] - 0.82) / 0.60 + 0.5, (1.745 - x[s]) / 0.60 + 0.5
        t.col[s] = mix(t.col[s], rgb(15, 15, 17), 0.96 * stamp(nod_shield(), u, v))
        mark = stamp(nod_emblem(), u, v) * step(0.72, 0.64, noise(p[s], 11, 3, 20))
        t.col[s], t.team[s] = mix(t.col[s], rgb(214, 214, 214), mark), mark
        # Boom and vehicle: plate joints across.
        s = t["hull"] & (y < -1.9) & (y > CRANE_Y - 0.17) & (y < CRANE_Y + 0.17) & (z > 0.76)
        along = (BOOM[0][0] - x[s]) * math.cos(math.radians(24)) + (z[s] - BOOM[0][1]) * math.sin(math.radians(24))
        groove(t, s, line(along + 0.06, 0.29, 0.014), 0.55)
        s = t["track"]
        cleat = line(y[s] + 0.8 * z[s] * np.sign(y[s] + 2.25), 0.085, 0.035)
        groove(t, s, cleat, 0.6, 0.012)
        s = t["wall"]
        concrete(t, s, 0.86)
        front = s & (np.abs(n[:, 1]) > 0.7)
        t.col[s] *= rgb(118, 119, 126)
        rib_ = 0.5 + 0.5 * np.cos(x[front] / 0.115 * math.tau)
        t.col[front] *= (0.72 + 0.32 * rib_)[:, None]
        t.h[front] += 0.012 * rib_
        # Floor: joints of the slabs, the striped threshold and oil under the vehicle.
        s = t["floor"]
        concrete(t, s, 0.94, ((0, (-1.05, 0.95)),))
        band = s & (x > -2.85) & (x < 0.40) & (np.abs(y + 1.33) < 0.115) & (n[:, 2] > 0.9)
        bar = step(0.48, 0.52, np.abs(((x[band] - y[band]) / 0.36) % 1 - 0.5) * 2)
        worn = step(0.30, 0.44, noise(p[band], 9, 3, 71))
        t.col[band] = mix(t.col[band], mix(rgb(178, 172, 160), rgb(190, 190, 190), bar), 0.45 + 0.5 * worn)
        t.team[band] = bar * (0.45 + 0.5 * worn)
        oil = step(0.75, 0.15, np.hypot((x[s] - 1.6) / 1.3, (y[s] + 2.2) / 0.8) + 0.5 * (noise(p[s], 3, 4, 72) - 0.5))
        t.col[s] *= 1 - 0.45 * oil[:, None]
        s = t["inner"]
        c = mix(rgb(28, 27, 27), rgb(50, 48, 46), noise(p[s], 2.5, 3, 73))
        t.col[s] = c
        t.rough[s] = 0.9
        s = t["crate"]
        metal(t, s, rgb(84, 62, 44), 0.8, 0.85, 0.0)
        plank = np.maximum(line(z[s] - 0.05, 0.125, 0.016), 0)
        groove(t, s, plank, 0.55)
        s = t["lamp"]
        t.col[s], t.glow[s], t.rough[s] = rgb(240, 140, 40), rgb(190, 84, 12), 0.35
        s = t["flood"]
        t.col[s], t.glow[s], t.rough[s] = rgb(250, 236, 200), rgb(255, 232, 180), 0.3
        # Dirt low down.
        low = t["team trim wall steel hull"]
        dust = step(0.42, 0.04, z[low] + 0.25 * (noise(p[low], 5, 4, 42) - 0.5))
        t.col[low] = mix(t.col[low], rgb(104, 92, 74), 0.40 * dust * (1 - 0.55 * t.team[low]))
    s = t["torn"]
    t.col[s] = rgb(52, 47, 44) * (0.45 + noise(p[s], 12, 4, 9))[:, None]
    t.rough[s] = 0.95
    if variant == "damaged":
        crack = fractures(p * 0.75) * t["team trim roof wall floor plate hull"] * step(0.52, 0.60, noise(p, 1.1, 2, 32))
        t.col *= 1 - 0.75 * crack[:, None]
        t.h -= 0.006 * crack
        soot = np.zeros(len(p))
        for (cx, cy, cz), near, far in (((-0.95, 0.60, 1.5), 0.50, 1.20), ((1.76, 2.25, 1.1), 0.42, 1.15), ((2.6, 1.35, 0.2), 0.28, 0.75)):
            d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
            soot = np.maximum(soot, step(far, near, d + 0.45 * (noise(p, 4, 4, 33) - 0.5)))
        t.col[:] = mix(t.col, rgb(26, 25, 27), 0.82 * soot)
        t.team *= 1 - 0.5 * soot
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
