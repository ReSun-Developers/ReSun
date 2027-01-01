"""Nod Stealth Generator (NASTLH), 3x2 cells: a glossy black ball full of circuits in a cone of stained cast stone, and three fat
hoops of the owner's colour over a duct that curves away along +X.

After the original sprite and Westwood's plan. The player's word: the collar round the ball stays low, the duct is curved, the ball is polished
metal and gets black towards its outline (a dark Fresnel, painted for the game's one camera), its circuits are dark red like embers."""
import math
import random

import numpy as np

from buildup_poses import Bone, mix, ramp, rise
from kit import prune, solid

NAME = "nod_stealth_generator"
FOLDER, ART = "structures/nod", "structures/nod/nod_stealth_generator_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
# The ball is glossy metal: the normal compression makes its reflections blotchy.
HIGH_QUALITY = VARIANTS
PARTS = ["ball", "inner", "core", "socket", "collar", "well", "nozzle", "pipe", "steel", "team", "duct", "hole", "cap", "inside", "torn"]
BEVEL = 0.014
AO_IN_COLOUR = 0.0
# The circuits swell and fade: 4 frames there and back, 2 ticks each.
CHASE = {"seconds": 0.8, "steps": 6, "row_delay": 1, "energy": 0.7, "warm": (0.8, 0.05, 0.02), "flash": (0.9, 0.09, 0.04), "pale": (0.8, 0.06, 0.03),
         "flare": (0.6, 0.03, 0.01), "deep": (0.45, 0.02, 0.01)}

AT, R, HEIGHT = (-2.10, 0.26), 0.90, 0.95
CENTER = (*AT, HEIGHT)
# Towards the camera; the front half of the ball closes from behind, over the top.
VIEW = math.radians(-45)
TAIL_Y = 0.56
# Pose, spacing and form of the hoops are fitted to the red area of the sprite.
HOOPS = (-0.0745, 1.0215, 2.1395)
# Pipe, duct and hoops are built straight along TAIL_Y and then laid on an arc: it leaves the socket at START with this
# heading and swings back to the camera's side, as in Westwood's plan.
START, HEADING, ARC = (-1.0325, 0.482), 0.2405, 9.35
MIDDLE = (START[0] + ARC * math.sin(HEADING), START[1] - ARC * math.cos(HEADING))
# Pattern on the ball, in degrees: it repeats four times around, one panel towards the camera.
TRACK, OUTER = 29.0, 37.0


def on_ball(turn, down, r=R):
    """Point on the ball: degrees around from the middle of the front panel, degrees down from the top."""
    a, d = VIEW + math.radians(turn), math.radians(down)
    n = (math.cos(a) * math.sin(d), math.sin(a) * math.sin(d), math.cos(d))
    return tuple(c + r * k for c, k in zip(CENTER, n)), n


def heading(x):
    return HEADING - (x - START[0]) / ARC


def bend(x, y=TAIL_Y):
    a, r = heading(x), ARC + y - TAIL_Y
    return MIDDLE[0] - r * math.sin(a), MIDDLE[1] + r * math.cos(a)


def half(b, sign, r, part, inside=False, rings=7, segs=28):
    """Half of the ball; its pole looks towards the camera or away from it."""
    with b.at(loc=CENTER, rot=(90 * sign, 0, 45)):
        line = [(r * math.cos(math.pi / 2 * k / rings), r * math.sin(math.pi / 2 * k / rings), part) for k in range(rings + 1)]
        line[-1] = (0.0, r, part)
        b.lathe((0, 0, 0), line[::-1] if inside else line, segs)


def arch(x, wide, high, y=TAIL_Y, n=12, square=2.5, foot=0.0):
    out = []
    for i in range(n + 1):
        a = math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((x, y - math.copysign(abs(c) ** (2 / square), c) * wide, foot + s ** (2 / square) * high))
    return out


def hole(b, parts, center, radius, inward, seed=1, fine=0.09, edge="torn", stretch=(1, 1, 1), teeth=None):
    """Breaks an opening with a ragged, thick edge into every face of these parts around `center`.
    inward: where the thickness of the shell goes, a vector or a function of the point. Something dark has to be behind it.
    teeth: puts the points of the rim, sorted around the hole, on an outline of its own."""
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
        near = set(touched())  # without this the cuts leave slivers, and slivers leave slits and flakes
        flat = [e for e in {e for f in near for e in f.edges} if len(e.link_faces) == 2 and all(g in near for g in e.link_faces) and e.calc_face_angle(1) < 0.03]
        bmesh.ops.beautify_fill(bm, faces=list(near), edges=flat, method="ANGLE")
    wild = {}

    def ragged(p):
        d = p - c
        key = round(math.atan2(d.x + d.z * 0.7, d.y) * 3)
        return 0.78 + 0.34 * wild.setdefault(key, rng.random())

    lost = {f for f in bm.faces if f[b.part] in ids and far(f.calc_center_median()) < ragged(f.calc_center_median())}

    def pieces(faces):
        faces, out = set(faces), []
        while faces:
            todo = [faces.pop()]
            out.append([])
            while todo:
                f = todo.pop()
                out[-1].append(f)
                todo += (more := {g for e in f.edges for g in e.link_faces if g in faces})
                faces -= more
        return out

    # One clean opening: no single teeth, no small holes beside it, nothing left hanging in it.
    for _ in range(3):
        lost |= {f for f in bm.faces if f[b.part] in ids and f not in lost and far(f.calc_center_median()) < 1.35 and sum(any(g in lost for g in e.link_faces) for e in f.edges) > 1}
    parted = pieces(lost)
    size = [sum(f.calc_area() for f in part) for part in parted]
    lost = {f for part, a in zip(parted, size) if a > 0.15 * max(size) or min(far(f.calc_center_median()) for f in part) < 0.8 for f in part}
    rest = {f for f in bm.faces if f not in lost and far(f.calc_center_median()) < 1.6}
    for part in pieces(rest):
        beside = {g for f in part for e in f.edges for g in e.link_faces}
        if beside & lost and not beside - lost - rest:
            lost |= set(part)
    gone = list(lost)
    rim = [e for f in gone for e in f.edges if any(g not in lost for g in e.link_faces)]
    pairs = []
    for e in rim:
        g = next(g for g in e.link_faces if g not in lost)
        loop = next(x for x in g.loops if x.edge == e)
        pairs.append((loop.vert, loop.link_loop_next.vert, g))
        e.seam = True
    bone = {g: g[b._bone] for _, _, g in pairs} if b.bones else {}
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    down, low = inward if callable(inward) else lambda p: Vector(inward) * rng.uniform(0.85, 1.15), {}
    if teeth:
        teeth(sorted({v for p in pairs for v in p[:2]}, key=lambda v: math.atan2(v.co.y - c.y, v.co.x - c.x)), c, radius, rng)
    beside = {}  # half of the way to the middle of the neighbours: broken stone and sheet, not a row of teeth
    for v0, v1, _ in pairs:
        beside.setdefault(v0, []).append(v1.co.copy())
        beside.setdefault(v1, []).append(v0.co.copy())
    for v, near in beside.items():
        if len(near) == 2:
            v.co = v.co.lerp((near[0] + near[1]) / 2, 0.55)
    for v in {v for p in pairs for v in p[:2]}:
        v.co += Vector([rng.uniform(-0.16, 0.16) * fine for _ in range(3)])
        low[v] = bm.verts.new(v.co + Vector(down(v.co)))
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


def rock(b, at, size, turn, seed, part):
    """Broken lump of stone: the hull of a box with pushed corners. turn: degrees around X, Y, Z."""
    import bmesh

    rng, bm = random.Random(seed), bmesh.new()
    for i in range(8):
        for _ in range(2):
            bm.verts.new([(0.5 if i >> k & 1 else -0.5) * size[k] * rng.uniform(0.55, 1.0) for k in range(3)])
    bmesh.ops.convex_hull(bm, input=bm.verts)
    with b.at(loc=at, rot=turn), solid(b):
        new = {v: b.bm.verts.new(v.co) for v in bm.verts if v.link_faces}
        for f in bm.faces:
            b.face([new[v] for v in f.verts], part)
    bm.free()


def lip(b, sign):
    """Closes the gap between shell and inner side at the open edge of a half; seen while the ball closes."""
    with b.at(loc=CENTER, rot=(90 * sign, 0, 45)):
        b.lathe((0, 0, 0), [(R * 0.935, 0.0, "inner"), (R * 0.970, 0.0, "core"), (R, 0.0, "core")], 32)


def ball(b, damaged):
    b.bone = "ball rear"
    half(b, -1, R, "ball", rings=8, segs=32)
    half(b, -1, R * 0.95, "inner", True, 5, 20)
    lip(b, -1)
    b.bone = "core"
    b.lathe(CENTER, [(0.24 * math.cos(math.radians(a)), 0.24 * math.sin(math.radians(a)), "core") for a in range(-90, 91, 30)], 14)
    b.bone = "ball front"
    half(b, 1, R, "ball", rings=8, segs=32)
    if damaged:  # what the hole in the ball shows: a burnt inner shell with cells
        half(b, 1, R * 0.84, "inside", rings=5, segs=20)
    else:  # its inner side, while it closes
        half(b, 1, R * 0.95, "inner", True, 4, 20)
        lip(b, 1)


# Outline of the socket: (distance from its middle, height), from the ground to the lip. The flank bulges outwards a little.
FLANK = ((1.31, 0.0), (1.31, 0.050), (1.290, 0.120), (1.235, 0.215), (1.150, 0.325), (1.050, 0.415), (0.965, 0.472))
# Seen from above the socket is slightly oval, longer from the front to the back: half axes of its foot, fitted to the sprite's outline
# (circle: 70 pixels of the outline are wrong, this oval: 28); Westwood's plan shows the same. The lip stays nearly round, close to the ball.
OVAL = (1.18, 1.42)
RIBS = (-52, -112, 194, 134, 78)


def oval(x, y, back=False):
    """From the round socket to the oval one, or back; x, y: from its middle."""
    u, v = x, y
    for _ in range(6 if back else 1):
        k = np.clip((np.hypot(u, v) - 0.90) / 0.41, 0, 1) * 0.85 + 0.15
        sx, sy = 1 + k * (OVAL[0] / 1.31 - 1), 1 + k * (OVAL[1] / 1.31 - 1)
        u, v = (x / sx, y / sy) if back else (x * sx, y * sy)
    return u, v


SPOUT = 15  # direction of the nozzle


def flank(r):
    """Height of the cone at the distance r."""
    far, high = zip(*FLANK[::-1])
    return float(np.interp(r, far, high))


def socket(b, damaged):
    x, y = AT
    b.bone = "socket"
    first = len(b.bm.verts)
    # Flanks that bulge a little, a thick lip, then down into the dark around the ball.
    b.lathe((x, y, 0), [(r, z, "socket") for r, z in FLANK] + [(0.940, 0.495, "collar"), (0.900, 0.495, "collar"), (0.875, 0.455, "well"), (0.45, 0.14, "well")], 40)
    # Flat ribs down the flanks: the sprite shows one at the front.
    for a in RIBS:
        with b.at(loc=(x, y, 0), rot=(0, 0, a)), solid(b):
            rows = []
            for r, wide in ((1.309, 0.112), (1.285, 0.108), (1.225, 0.100), (1.140, 0.092), (1.050, 0.082), (0.985, 0.074)):
                z, slope = flank(r), math.atan2(flank(r - 0.02) - flank(r + 0.002), 0.022)
                nx, nz = math.sin(slope), math.cos(slope)
                rows.append([(r - 0.03 * nx, -wide, z - 0.03 * nz), (r + 0.045 * nx, 0.040 - wide, z + 0.045 * nz), (r + 0.045 * nx, wide - 0.040, z + 0.045 * nz), (r - 0.03 * nx, wide, z - 0.03 * nz)])
            rows.insert(0, [(x, y, 0.0) for x, y, _ in rows[0]])
            b.loft(rows, "socket")
    if damaged:  # dark hollow behind the broken flanks, closed down to the ground; in two gaps a bar sticks out of the stone
        count, rng = len(b.bm.verts), random.Random(2)
        b.lathe((x, y, 0), [(1.25, 0.006, "inside"), (1.10, 0.010, "inside"), (1.115, 0.09, "inside"), (1.06, 0.185, "inside"), (0.975, 0.295, "inside"), (0.89, 0.385, "inside"), (0.81, 0.44, "inside")], 24)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[count:]:
            if math.hypot(v.co.x - x, v.co.y - y) > 1.2:
                k = rng.uniform(0.94, 1.03)
                v.co.x, v.co.y = x + (v.co.x - x) * k, y + (v.co.y - y) * k
        for (a, r, z), (c, q, h) in (((-107, 1.12, 0.27), (-91, 1.21, 0.10)), ((-11, 1.13, 0.06), (-22, 1.20, 0.25))):
            a, c = math.radians(a), math.radians(c)
            b.beam((x + r * math.cos(a), y + r * math.sin(a), z), (x + q * math.cos(c), y + q * math.sin(c), h), 0.045, 0.045, "steel")
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        u, w = oval(v.co.x - x, v.co.y - y)
        v.co.x, v.co.y = x + float(u), y + float(w)
    # The housing of the pipe: grows out of the flank, with a thick collar round a black mouth.
    with b.at(loc=(x, y, 0), rot=(0, 0, SPOUT)):
        with solid(b):
            b.loft([arch(r, wide, high, 0.0, 10) for r, wide, high in ((0.86, 0.40, 0.50), (1.02, 0.375, 0.545), (1.17, 0.345, 0.530))], "nozzle")
        with solid(b):
            b.loft([arch(r, wide, high, 0.0, 10) for r, wide, high in ((1.12, 0.375, 0.560), (1.14, 0.400, 0.585), (1.22, 0.400, 0.585), (1.25, 0.370, 0.555))], "nozzle")
        with b.at(loc=(1.252, 0, 0.285), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.245, -0.01, "steel"), (0.235, 0.030, "steel"), (0.200, 0.030, "steel"), (0.190, 0.004, "hole"), (0.0, 0.004, "hole")], 16)


def tail(b, damaged):
    count = len(b.bm.verts)
    straight(b, damaged)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[count:]:
        v.co.x, v.co.y = bend(v.co.x, v.co.y)


def strip(b, points, ups, width, high, part):
    """Ridge along points; ups: which way is out."""
    from mathutils import Vector

    rows = []
    for i, (p, up) in enumerate(zip(points, ups)):
        p, up = Vector(p), Vector(up).normalized()
        along = Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(i - 1, 0)])
        side = along.cross(up).normalized()
        rows.append([p + side * width / 2 - up * 0.012, p - side * width / 2 - up * 0.012, p - side * width * 0.28 + up * high, p + side * width * 0.28 + up * high])
    with solid(b):
        b.loft(rows, part)


# Hoop from edge to edge: (share of its half depth, of its half width, of its height), first and last are the inner edges.
SHELL = ((-0.95, 0.74, 0.76), (-1.0, 0.88, 0.89), (-0.80, 0.97, 0.97), (0.0, 1.0, 1.0), (0.78, 0.95, 0.965), (1.0, 0.82, 0.88), (0.94, 0.72, 0.76))
# Half depth and half width at the foot on the player's side and at the far one, height, how far the top leans to the front.
DEEP, WIDE, HIGH, LEAN = (0.375, 0.273), (0.499, 0.459), 0.665, 0.194
RIDGE = 0.55  # place of the two ridges, as a share of the half depth


def hoop(x, u, kw=1.0, kz=1.0, n=16, more=0.0):
    """Outline of a hoop around the duct; it swells towards the foot on the player's side."""
    out = []
    for i in range(n + 1):
        a = math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        z = s ** 0.8 * (HIGH * kz + more)
        out.append((x + u * mix(DEEP[1], DEEP[0], (1 + c) / 2) + LEAN * z / 0.58, TAIL_Y - math.copysign(abs(c) ** 0.8, c) * (WIDE[c < 0] * kw + more), z))
    return out


def straight(b, damaged):
    b.bone = "pipe"
    x = HOOPS[0]
    # It runs well into the first duct: the buildup shows its end until the hoop stands there.
    b.tube([(q, TAIL_Y, z) for q, z in ((-0.96, 0.285), (-0.60, 0.292), (x - 0.06, 0.285))], [0.170, 0.170, 0.160], 14, "pipe")
    for px in (-0.75, -0.61, -0.47):
        with b.at(loc=(px, TAIL_Y, 0.289), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.168, -0.042, "pipe"), (0.205, -0.022, "pipe"), (0.205, 0.022, "pipe"), (0.168, 0.042, "pipe")], 14)
    for k, x in enumerate(HOOPS):
        hurt = damaged and k == 1
        b.bone = f"duct {k}"
        end = x + 0.92 if k < 2 else x + 0.20
        with solid(b):
            b.loft([arch(a, 0.285, 0.40) for a in (x - 0.18, end)], "duct", floor=True)
        if k < 2:
            # Segments, and the black arch into the duct.
            for a in (0.40, 0.78):
                with solid(b):
                    b.loft([arch(x + a + d, w, h) for d, w, h in ((-0.045, 0.30, 0.415), (-0.028, 0.330, 0.445), (0.028, 0.330, 0.445), (0.045, 0.30, 0.415))], "duct")
            line = [(x + 0.55 + 0.10 * c, z) for c, z in ((-1, 0.0), (1, 0.0), (1, 0.17), (0.6, 0.245), (0, 0.275), (-0.6, 0.245), (-1, 0.17))]
            b.slab([(pz, px) for px, pz in line[::-1]], "y", TAIL_Y - 0.325, TAIL_Y - 0.20, "duct")
            b.face([b.bm.verts.new((px, TAIL_Y - 0.328, pz)) for px, pz in line], "hole")
            strip(b, [(px, TAIL_Y - 0.325, z) for px, z in (line[1:] + line[:1])], [(0, -1, 0)] * 7, 0.050, 0.030, "steel")
        else:
            b.bone = "cap"
            with solid(b):
                b.loft([arch(x + 0.12 + 0.64 * math.sin(a), 0.36 * math.cos(a) + 0.004, 0.46 * math.cos(a) + 0.004) for a in (0.0, 0.5, 0.85, 1.1, 1.32, 1.5)], "cap")
        # Hoop: a thick swelling shell that leans, two soft ridges and a flat saddle on it; red down to the ground.
        b.bone = f"hoop {k}"
        with solid(b):
            b.loft([hoop(x, *q) for q in SHELL], "team", cap=False)
        # Dark body between hoop and duct: the game does not draw the inner side of the shell, one would look through it to the ground.
        with solid(b):
            b.loft([hoop(x, u, 0.90, 0.80, n=14) for u in (-0.85, 0.85)], "inside" if hurt else "hole")
        for u in (-RIDGE, RIDGE):
            pts, outer = hoop(x, u, 0.985, 0.985)[1:-1], hoop(x, u, 0.985, 0.985, more=0.1)[1:-1]
            ups = [np.subtract(q, p) for p, q in zip(pts, outer)]
            if hurt:  # both ridges are broken off with the shell
                at = np.array(WOUND)
                runs = [range(next(i for i, p in enumerate(pts) if np.linalg.norm(np.array(p) - at) < 0.36))]
            else:
                runs = [range(len(pts))]
            for run in runs:
                if len(run) > 3:
                    strip(b, [pts[i] for i in run], [ups[i] for i in run], 0.105, 0.030, "team")
        if not hurt:
            b.box((x + LEAN * HIGH / 0.58, TAIL_Y, HIGH + 0.004), (0.20, 0.30, 0.050), "team", taper=0.035)


WOUND = (HOOPS[1] + 0.20, TAIL_Y - 0.05, HIGH - 0.01)  # in the middle hoop, before it is bent


# Parts, middle, radius, where the thickness of the shell goes, seed, stretch.
def breaks():
    out = [("ball",) + (on_ball(-6, 103)[0], 0.27, tuple(-0.045 * k for k in on_ball(-6, 103)[1]), 5, (0.9, 0.9, 1.35))]
    for a, z, r, seed in ((-88, 0.10, 0.31, 3), (-24, 0.12, 0.30, 8), (-139, 0.12, 0.25, 6)):
        a = math.radians(a)
        far = float(np.interp(z, [q[1] for q in FLANK], [q[0] for q in FLANK]))
        u, v = oval(far * math.cos(a), far * math.sin(a))
        out.append(("socket", (AT[0] + float(u), AT[1] + float(v), z), r, (-0.125 * math.cos(a), -0.125 * math.sin(a), 0.0), seed, (1.1, 1.1, 1.0)))
    out.append(("team", (*bend(*WOUND[:2]), WOUND[2]), 0.265, (0, 0.012, -0.075), 7, (0.70, 1.10, 1)))
    return out


# Splits in the shell of the ball: degrees from the middle of the front panel, degrees down from the top.
SPLITS = [[(-8, 88), (-12, 78), (-6, 70), (-11, 62), (-8, 55)], [(2, 92), (9, 84), (8, 77), (15, 71)], [(-16, 98), (-24, 92), (-25, 84)]]


def lumps(b):
    """What has broken out of the socket leans in the gaps. Degrees, distance from the middle, height; depth, width, height; seed."""
    b.bone = "socket"
    for a, r, z, size, tilt, seed in ((-99, 1.19, 0.10, (0.20, 0.27, 0.36), 20, 1), (-84, 1.27, 0.06, (0.22, 0.25, 0.24), -14, 2), (-75, 1.17, 0.10, (0.16, 0.19, 0.30), 24, 3),
                                      (-34, 1.18, 0.10, (0.20, 0.25, 0.36), 18, 4), (-19, 1.27, 0.06, (0.21, 0.24, 0.24), -16, 5),
                                      (-145, 1.19, 0.09, (0.18, 0.25, 0.31), 20, 6), (-132, 1.27, 0.05, (0.18, 0.18, 0.18), -12, 7)):
        u, v = oval(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
        rock(b, (AT[0] + float(u), AT[1] + float(v), z), size, (seed * 5 - 18, tilt, a), seed, "socket")


def liner(b):
    """Far inner side of the open hoop: the game does not draw the shell from inside, the ground would show through the hole."""
    from mathutils import Vector

    b.bone = "hoop 1"
    x = HOOPS[1]
    rows = [[(*bend(*q[:2]), q[2]) for q in hoop(x, u, k, k)[8:]] for u, k in ((-0.93, 0.84), (-0.72, 0.93), (0.0, 0.96), (0.70, 0.92), (0.90, 0.82))]
    grid = [[b.bm.verts.new([float(c) for c in q]) for q in row] for row in rows]
    middle = Vector((*(float(c) for c in bend(x, TAIL_Y)), 0.1))
    for lo, hi in zip(grid, grid[1:]):
        for i in range(len(lo) - 1):
            f = b.face([lo[i], lo[i + 1], hi[i + 1], hi[i]], "inside")
            f.normal_update()
            if f.normal.dot(middle - f.calc_center_median()) < 0:
                f.normal_flip()


def debris(b):
    b.bone = "socket"
    rng = random.Random(9)
    for x, y, s, part in ((-2.78, -1.02, 0.21, "socket"), (-2.58, -1.27, 0.10, "socket"), (-1.72, -1.38, 0.14, "socket"), (-1.44, -1.50, 0.07, "socket"), (-0.70, -0.66, 0.12, "socket"), (-0.66, 1.20, 0.11, "socket"),
                          (0.98, -0.18, 0.13, "duct"), (1.24, -0.06, 0.09, "team"), (1.47, -0.22, 0.06, "team"), (-3.05, -0.72, 0.08, "socket")):
        base = [(s * 0.5 * k * math.cos(a), s * 0.5 * k * math.sin(a)) for a, k in ((math.tau * (i + 0.5 * rng.random()) / 5, 0.75 + 0.4 * rng.random()) for i in range(5))]
        b.prism([(x + u, y + v, 0.0) for u, v in base], [(x + 0.6 * u, y + 0.6 * v, s * rng.uniform(0.35, 0.65)) for u, v in base], part)


def shape(b, variant):
    damaged = variant == "damaged"
    ball(b, damaged)
    socket(b, damaged)
    tail(b, damaged)
    if damaged:
        debris(b)
        for parts, at, r, way, seed, stretch in breaks():
            hole(b, parts, at, r, way, seed, stretch=stretch)
        lumps(b)
        b.bm.verts.ensure_lookup_table()
    # The ball opens during the buildup; what hides in it has to stay, and the ducts stand there before the hoops.
    prune(b, ("inner", "core", "ball", "pipe") + (() if damaged else ("duct", "cap")))
    if damaged:
        liner(b)
    # So does the socket's floor: without it the ground shows through until the ball has grown.
    b.bone = "socket"
    turns = [2 * math.pi * k / 16 for k in range(16)]
    b.face([b.bm.verts.new((AT[0] + 0.62 * math.cos(a), AT[1] + 0.62 * math.sin(a), 0.07)) for a in turns], "well")


def lights(b, damaged):
    # Along the thick circuit lines right and left of each panel; all swell together, the ends a little later.
    for quarter in (0, 90, -90, 180):
        for turn in (TRACK, -TRACK):
            for k, down in enumerate((70, 84, 98, 112)):
                if damaged and quarter == 0 and turn < 0 and k > 1:
                    continue
                c, n = on_ball(quarter + turn, down, R + 0.004)
                up = on_ball(quarter + turn, down - 5)[0]
                # Thinner near the outline, where the ball gets dark.
                b.glow(c, n, 0.17 if quarter == 0 else 0.085, 0.44, (0, 1, 1, 0)[k], tuple(p - q for p, q in zip(up, c)))
    if damaged:
        for turn, down in ((-11, 98), (2, 108)):
            c, n = on_ball(turn, down, R * 0.84 + 0.01)
            b.glow(c, n, 0.34, 0.50, 1)


def buildup():
    zero = (0, 0, 0)

    def rear(f):
        """Swells in the socket. It must not come out of the ground: the terrain would fill the open half."""
        s = mix(0.48, 1, ramp(f, 2.4, 5.5, "smooth"))
        return (0, 0, -30.0 if f < 2.4 else -(HEIGHT - 0.12) * (1 - s)), 0, (s, s, s)

    def front(f):
        """The front half turns out of the rear one, over the top, and closes."""
        k = ramp(f, 4.5, 10, "smooth")
        at, _, (s, _, _) = rear(f)
        s *= 1.0 if k >= 1 else 0.982
        return at, -math.pi * (1 - k), (s, s, s)

    def core(f):
        s = max(0.05, ramp(f, 4, 7))
        return rear(f)[0], 0, (s, s, s)

    def slide(x, start, end, step=1.08):
        """Pushed out of the piece before it."""
        a = heading(x - step / 2)

        def pose(f):
            k = ramp(f, start, end, "smooth")
            s = mix(0.62, 1, k)
            return (-step * (1 - k) * math.cos(a), -step * (1 - k) * math.sin(a), 0 if f >= start else -30.0), 0, (1, s, s)

        return pose

    def wrap(start, end):
        """The hoop rises around the duct."""

        def pose(f):
            k = ramp(f, start, end, "smooth")
            return (0, 0, -0.72 * (1 - k)), 0, (1, 1, 1)

        return pose

    bones = {"socket": Bone(zero, rise(0.72, 1, 3.6)), "ball rear": Bone(CENTER, rear), "core": Bone(CENTER, core),
             "ball front": Bone(CENTER, front, axis=(math.sqrt(0.5), math.sqrt(0.5), 0.0)), "pipe": Bone((*START, 0), slide(-0.55, 5, 8.5, 0.5)),  # as the first duct, which hides its open end
             "cap": Bone((*bend(HOOPS[2]), 0), slide(HOOPS[2], 14, 17.5))}
    for k, x in enumerate(HOOPS):
        bones[f"duct {k}"] = Bone((*bend(x), 0), slide(x, 5 + 4.5 * k, 8.5 + 4.5 * k))
        bones[f"hoop {k}"] = Bone((*bend(x), 0), wrap(12 + 2 * k, 15 + 2 * k))
    return 19, bones


def paint_ball(t):
    """Polished gunmetal; the circuits are cut into it and glow dimly from their depth."""
    from paint_lib import metal, mix, noise, rgb, step, team_paint

    p = t.p
    s = t["ball"]
    metal(t, s, rgb(56, 55, 57), 0.6, 0.26, 0.75)
    q = p[s] - np.array(CENTER, np.float32)
    turn = np.degrees(np.arctan2(q[:, 1], q[:, 0])) - math.degrees(VIEW)
    u = np.mod(turn + 45, 90) - 45
    side = np.abs(u)
    down = np.degrees(np.arccos(np.clip(q[:, 2] / np.linalg.norm(q, axis=1), -1, 1)))
    across = np.maximum(np.sin(np.radians(down)), 0.05)

    # Everything is a distance from a line in degrees, so that the light can fade out around it.
    def ring(at, wide, inner=-1.0):
        return np.maximum(np.abs(down - at) - wide, (inner - side) * across)

    def track(at, wide, lo, hi):
        return np.maximum(np.abs(side - at) * across - wide, np.maximum(lo - down, down - hi))

    # Rings, steps from the lowest ring into the lines beside each panel, and a few links as on a circuit board.
    link = np.abs(np.mod(turn + 15, 60) - 30) * across - 1.0
    far = np.min([ring(at, wide) for at, wide in ((8, 0.9), (16, 0.9), (24.5, 0.9), (33, 0.9), (42, 1.0), (54, 1.6))] +
                 [track(TRACK, 1.7, 61, 125), track(OUTER, 0.9, 66, 125), track(43.6, 0.9, 73, 125), ring(61, 0.9, TRACK - 1.9), ring(66.5, 0.8, OUTER - 1.0),
                  np.maximum(link, np.abs(down - 20.2) - 4.2), np.maximum(link, np.abs(down - 48) - 6)], axis=0)
    dots = np.hypot((np.mod(u + 4.5, 9) - 4.5) * across, np.mod(down - 67 + 4.0, 8) - 4.0) - 1.35
    dots = np.where((side < 23) & (down > 64) & (down < 112), dots, 9.0)
    lines, dots = step(0.25, -0.25, far), step(0.25, -0.25, dots)
    marks = np.maximum(lines, dots)
    # What the polish mirrors towards the game camera: dark ground below, a bright band over the horizon, a darker sky above,
    # and the sun overhead. Painted, as the game has little around the ball to mirror.
    # Towards the outline it gets black: a dark Fresnel, painted for the game's one camera, since a material does the opposite and
    # lights up there. Black and fully metallic mirrors nothing in the game; black without metal would still shine grey.
    eye = np.array((0.612372, -0.612372, 0.5), np.float32)
    out = q / np.linalg.norm(q, axis=1)[:, None]
    facing = out @ eye
    # Less behind the outline: that side shows only while the ball closes.
    rim = step(0.90, 0.30, facing) * (1 - 0.6 * step(-0.04, -0.40, facing))
    seen = 2 * (out @ eye)[:, None] * out - eye
    up = seen[:, 2]
    c = mix(rgb(26, 25, 25), rgb(56, 53, 50), step(-1.0, -0.2, up))
    c = mix(c, rgb(118, 117, 119), step(-0.42, 0.12, up))
    c = mix(c, rgb(52, 52, 56), step(0.12, 0.70, up))
    sun = np.array((-0.10, -0.42, 0.90), np.float32)
    shine = np.clip(seen @ (sun / np.linalg.norm(sun)), 0, 1)
    c = mix(c, rgb(192, 191, 194), 0.80 * shine ** 26 + 0.25 * shine ** 5)
    base = 0.92 * mix(t.col[s], c, 0.80)
    # A bright bevel along the cuts.
    base = mix(base, base * 1.3, step(1.1, 0.3, far) * (1 - marks))
    base = mix(base, rgb(3, 3, 4), rim)
    team_paint(t, s, 0.34, 5.0)
    t.col[s] *= (1 - 0.75 * rim)[:, None]
    t.col[s] = mix(base, t.col[s], marks)
    t.team[s] = marks
    t.metal[s] = mix(0.75 * (1 - marks), 1.0, rim)
    t.rough[s] = mix(mix(0.30 + 0.05 * (noise(p[s], 5, 3, 12) - 0.5), 0.95, rim), 0.8, marks)
    t.h[s] = -0.011 * marks
    ember = (0.75 + 0.35 * step(0.30, 0.70, noise(p[s], 2.5, 3, 16))) * (1 - 0.72 * rim)
    haze = np.exp(-np.maximum(far, 0) / 1.1) * (1 - lines)
    t.glow[s] = rgb(56, 2, 1) * ((lines + 0.6 * dots) * ember)[:, None] + rgb(18, 1, 0) * (haze * ember)[:, None]


def cast(t, sel, tone, u, v, seed=0):
    """Cast stone of the socket and the duct: Nod's warm slab, old and stained as in the sprite, with streaks of rain. u: metres round the form, v: down it.
    In the game with tone 0: L 42, C 13, hue 88."""
    import materials as m
    from materials_nod import nod_slab
    from paint_lib import noise, step

    p, far = t.p[sel], np.full(int(sel.sum()), 9.0)
    t.edge[sel] = 0
    nod_slab(t, sel, far, far, stains=0.0, warm=True)
    q = np.stack([u, v, u * 0], 1).astype(np.float32)
    m.darken(t, sel, 17 - tone + 9 * (noise(p, 2.1, 3, 430 + seed) - 0.5) + 14 * (noise(p, 13, 3, 431 + seed) - 0.5) + 10 * (noise(p, 40, 2, 432 + seed) - 0.5))
    lane = noise(q, (9, 1.0, 1), 3, 433 + seed)
    m.darken(t, sel, 11 * step(0.52, 0.68, lane) - 6 * step(0.42, 0.32, lane))
    m.smudge(t, sel, "stain", 0.60 * step(0.50, 0.66, noise(q, (3.4, 1.9, 1), 4, 434 + seed) + 0.14 * step(0.22, 0.04, p[:, 2])))
    m.smudge(t, sel, "soot", 0.40 * step(0.56, 0.70, noise(q, (5.0, 1.5, 1), 4, 435 + seed)))
    t.metal[sel], t.rough[sel] = 0.0, 0.80 + 0.14 * (noise(p, 4, 3, 436 + seed) - 0.5)
    t.h[sel] += 0.006 * (noise(p, 9, 3, 437 + seed) - 0.5)


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, nod_black, nod_hose, nod_steel, unround
    from paint_lib import metal, mix as blend, noise, rgb, step

    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p.T
    unround(t)
    # Shadow beside the ribs of the socket: broken, not an even dark band.
    s = t["socket"]
    k = step(0.40, 0.62, noise(p[s], 5.5, 3, 450))
    t.bend[s] *= k > 0.75
    t.ao[s] = np.maximum(t.ao[s], 0.80 - 0.35 * k)
    # The hoops cover the duct only at the end of the buildup: no shadow of theirs on it.
    t.ao[t["duct pipe"]] = np.where(t.ao[t["duct pipe"]] < 0.30, 0.70, t.ao[t["duct pipe"]])
    t.ao[t["duct"]] = np.maximum(t.ao[t["duct"]], 0.70)
    paint_ball(t)
    s = t["inner"]
    t.col[s], t.glow[s], t.rough[s] = rgb(214, 128, 30), rgb(110, 48, 8), 0.6
    t.ao[s], t.bend[s] = 1, 0  # no dark line where its edge meets the shell
    metal(t, t["core"], rgb(150, 128, 120), 0.5, 0.4, 0.5)
    # ---- socket: along its flank; joints of the cast segments run down beside the ribs
    u, v = oval(x - AT[0], y - AT[1], back=True)
    turn, far = np.degrees(np.arctan2(v, u)), np.hypot(u, v)
    s = t["socket collar nozzle"]
    cast(t, s, -9, np.radians(turn[s]) * 1.1, 1.4 * (1.3 - far[s]))
    ribs = np.min([np.abs((turn[s] - a + 180) % 360 - 180) for a in RIBS], axis=0)
    joint = np.min([np.abs((turn[s] - a + 180) % 360 - 180) for a in (-37, -131, 150)], axis=0)
    joint = np.where((far[s] < 1.32) & (z[s] < 0.50) & t["socket"][s], joint * np.radians(1) * far[s], 9)
    m.seam(t, s, joint, "slab")
    rib = np.zeros(len(s), bool)
    rib[np.flatnonzero(s)[(ribs < 5.5) & t["socket"][s]]] = True
    m.darken(t, rib, -6)
    m.retint(t, rib, strong=0.6)
    s = t["collar"]
    m.darken(t, s, 9)
    along = START[0] + (HEADING - np.arctan2(MIDDLE[0] - x, y - MIDDLE[1])) * ARC
    s = t["duct"]
    cast(t, s, -5, along[s], 0.6 - z[s], seed=5)
    m.retint(t, s, strong=0.55)
    s = t["cap"]
    cast(t, s, -2, along[s], 0.6 - z[s], seed=8)
    # ---- pipe, frames
    nod_hose(t, t["pipe"], along[t["pipe"]], 0.045)
    m.darken(t, t["pipe"], 32)
    nod_steel(t, t["steel"], "steel_dark", -10)
    m.finish(t, t["socket collar nozzle duct cap steel"])
    t.metal[t["steel"]] = 0.25
    # ---- hoops: folds between the ridges hold soot
    s = t["team"]
    calm_red(t, s, 6, (), seed=4, low=z[s], cloud=7)
    lean = along[s] - LEAN * z[s] / 0.58
    # As a share of the half depth, which grows towards the player's side.
    across = np.clip(0.5 - (np.hypot(x[s] - MIDDLE[0], y[s] - MIDDLE[1]) - ARC) / (WIDE[0] + WIDE[1]), 0, 1)
    off = np.min([np.abs(lean - k) for k in HOOPS], axis=0) / (DEEP[1] + (DEEP[0] - DEEP[1]) * across)
    fold = np.maximum(step(0.12, 0.0, np.abs(off - RIDGE + 0.19)), step(0.12, 0.0, np.abs(off - RIDGE - 0.19)))
    m.darken(t, s, 13 * fold + 10 * step(0.55, 0.68, noise(np.stack([lean * 12, z[s] * 1.5, y[s] * 1.5], 1).astype(np.float32), 1.0, 3, 41)))
    nod_black(t, t["well"], 0.92)
    nod_black(t, t["hole inside"], 1.0)
    if damaged:
        ruined(t)


def ruined(t):
    """Soot round the holes; embers in the ball."""
    import materials as m
    from materials_nod import crack_lines
    from paint_lib import mix as blend, noise, rgb, step
    from scipy.spatial import cKDTree

    p, s = t.p, t["torn"]
    z = p[:, 2]
    middle = np.array(CENTER, np.float32)
    inball, red = np.linalg.norm(p - middle, axis=1) < R + 0.02, t.p[:, 0] > 0.3
    m.coat(t, s, "machinery", 9)
    m.darken(t, s, 16 * (noise(p[s], 19, 4, 340) - 0.5))
    edge = s & inball  # a little lighter than the hole, uneven and partly gone
    m.darken(t, edge, 20 + 22 * step(0.40, 0.60, noise(p[edge], 7, 3, 347)))
    stone = s & ~inball & ~red
    m.coat(t, stone, "concrete", -26)
    m.darken(t, stone, 18 * (noise(p[stone], 17, 4, 341) - 0.5))
    hoop = s & red  # the edge of the hoop keeps the owner's colour, burnt dark
    m.coat(t, hoop, "team", 24)
    m.retint(t, hoop, to=(0, 0.0))
    m.darken(t, hoop, 22 * (noise(p[hoop], 19, 4, 342) - 0.4))
    t.metal[s], t.rough[s] = 0.1, 0.85
    for one, reach in (("socket collar nozzle", 1.5), ("team", 1.9), ("ball", 1.7)):
        w = t[one]
        d, _ = cKDTree(p[s & (z > 0.03)][::4]).query(p[w], distance_upper_bound=0.6, workers=8)
        d = np.minimum(d, 9) * reach + 0.045
        m.wounds(t, w, d)
        if one == "ball":
            dead = step(0.42, 0.16, d + 0.10 * (noise(p[w], 7, 3, 61) - 0.5))
            t.glow[w] *= (1 - dead)[:, None]
            t.rough[w] = blend(t.rough[w], np.float32(0.85), dead)
    # Rubble and dust in the hollow socket, the burnt red lining under the open hoop.
    w = t["inside"] & ~inball & ~red
    m.coat(t, w, "mud", -36)
    m.darken(t, w, 18 * (noise(p[w], 12, 4, 343) - 0.5) + 10 * step(0.10, 0.34, z[w]))
    t.metal[w], t.rough[w], t.ao[w] = 0, 0.95, 0.35
    w = t["inside"] & red
    # As a dark metal: anything else mirrors 4 % of the sun and does not get below L 16.
    t.col[w] = np.float32(rgb(52, 40, 36)) * (0.4 + 1.2 * noise(p[w], 11, 4, 344))[:, None]
    t.metal[w], t.rough[w], t.ao[w] = 1, 1.0, 0.25
    # Burnt out: the inner side, which glows while the ball closes, is dead; the bars in the stone are rusty.
    w = t["inner core"]
    t.col[w], t.glow[w], t.metal[w], t.rough[w] = rgb(12, 11, 10), 0, 0, 0.95
    w = t["steel"] & (p[:, 0] < AT[0] + 1.2) & (np.hypot(p[:, 0] - AT[0], p[:, 1] - AT[1]) < 1.27)
    m.coat(t, w, "machinery", 2)
    m.smudge(t, w, "rust", 0.65)
    m.darken(t, w, 20 * (noise(p[w], 14, 3, 346) - 0.5))
    t.metal[w], t.rough[w] = 0, 0.9
    # The shell of the ball has split upwards from the hole.
    w = t["ball"]
    q = p[w] - middle
    turn = np.degrees(np.arctan2(q[:, 1], q[:, 0])) - math.degrees(VIEW)
    down = np.degrees(np.arccos(np.clip(q[:, 2] / np.linalg.norm(q, axis=1), -1, 1)))
    split = crack_lines(np.stack([turn, down], 1) + 5 * np.stack([noise(p[w], 9, 3, 345 + i) - 0.5 for i in range(2)], 1), SPLITS, 1.7)
    t.col[w] = blend(t.col[w], rgb(8, 7, 7), split)
    t.team[w] *= 1 - split
    t.glow[w] *= (1 - split)[:, None]
    t.rough[w] = blend(t.rough[w], np.float32(0.95), split)
    t.h[w] -= 0.010 * split
    # Embers on the burnt inner shell.
    w = t["inside"] & inball
    at = np.array(on_ball(-6, 103, R * 0.84)[0], np.float32)
    d = np.linalg.norm(p[w] - at, axis=1)
    t.glow[w] = rgb(112, 9, 3) * (step(0.34, 0.0, d) ** 1.6 * step(0.38, 0.66, noise(p[w], 9, 4, 61)))[:, None] * 1.25
