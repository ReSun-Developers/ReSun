"""Nod Tiberium Silo (GASILO), 2x2 cells, after the original sprite; there is no render of it by Westwood: five Z-shaped claws in the
owner's colour hold a see-through dome in a black rim on a dark foot, with an outlet box, its hoses and three riser pipes on the player's
side. Under the dome lies a basin. Measured on the sprite: px = 48 + 12 (x + y), py = 72 - 6 (y - x) - 14.7 z.

The dome ("glass") and what is in it ("fill") are models of their own: "glass" has a transparent material, "fill" is moved by a clip "fill"
of one second that is not played but set, as in gdi_silo: its position in seconds is the level, 0 empty, 1 full. A heap grows until it
fills the dome. See own_exports()."""
import math
import random
import sys

from buildup_poses import Bone, late, ramp
from kit import prune, solid
from materials_nod import nod_black, nod_grime, nod_hose, nod_plates, nod_steel, nod_team, unround

NAME = "nod_silo"
FOLDER, ART = "structures/nod", "structures/nod/nod_silo_art.tres"
SIZE = {"": 1024, "damaged": 1024, "glass": 512, "glass_damaged": 512, "fill": 512}
VARIANTS = ("", "damaged", "glass", "glass_damaged", "fill")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
PARTS = ["foot", "neck", "rim", "steel", "dark", "glass", "team", "hub", "box", "rib", "pipe", "hose", "lamp", "basin", "shard", "torn", "mass", "crystal"]
BEVEL = 0.012
SHARP = 32.0
# All five lamps flash together: white, blue, gone. 16 frames of two ticks.
CHASE = {"seconds": 32 / 15, "steps": 12, "row_delay": 0, "warm": (0.8, 0.8, 0.8), "pale": (0.75, 0.75, 1.0), "flare": (0.55, 0.55, 1.0), "deep": (0.3, 0.3, 1.0)}

MIDDLE = (-0.165, -0.015, 0.0)
CLAWS = {"right": (2, 1.0), "back right": (66, 0.95), "back": (147, 0.86), "left": (227, 1.0), "front": (290, 1.0)}  # azimuth, length
# Side view of a claw as (distance from the middle, height), counter-clockwise: a plain, solid Z. The arm runs straight from the hub to the
# horn, the middle stroke comes back through the rim of the dome, the blade stands on the ground with its whole length.
CLAW = [(0.12, 0.845), (0.55, 0.790), (0.95, 0.670), (1.23, 0.500), (1.17, 0.36), (1.22, 0.0), (2.10, 0.0), (2.10, 0.035), (1.45, 0.42), (1.67, 0.775), (0.12, 0.965)]
WIDTH = [(0.0, 0.055), (0.9, 0.066), (1.25, 0.098), (1.6, 0.090), (2.1, 0.030)]
LAMP = (1.60, 0.785)
DOME = [(1.235, 0.495, "glass"), (1.13, 0.600, "glass"), (0.90, 0.710, "glass"), (0.58, 0.805, "glass"), (0.20, 0.860, "glass")]
FLOOR = 0.420  # bottom of the contents: the floor of the basin
OUTLET = -48  # azimuth of the outlet box
WORN = ((0.42, -1.62, 0.25, 0.42), (1.35, 0.03, 0.62, 0.36), (-1.10, -1.00, 0.70, 0.32))  # where the claws are scratched: place, radius
RISERS = (-21.5, -15.5, -9.5)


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


def blade(b, line, part="team", cut=0.022):
    """Plate standing on the X axis with bevelled edges; WIDTH says how thick it is along the way."""
    import numpy as np

    far, wide = zip(*WIDTH)
    small = shrink(line, cut)

    def ring(points, side, less):
        return [(x, side * (float(np.interp(x, far, wide)) - less), z) for x, z in points]

    with solid(b):
        b.loft([ring(small, 1, 0), ring(line, 1, cut), ring(line, -1, cut), ring(small, -1, 0)], part)


def tear(p, q, rng, n=3, size=0.035):
    """Points of an uneven break from p to q, both ends included; the ones between jump to and fro along the first axis."""
    out = [p]
    for i in range(1, n + 1):
        k = (i + rng.uniform(-0.25, 0.25)) / (n + 1)
        out.append((p[0] + (q[0] - p[0]) * k + (-1) ** i * rng.uniform(0.3, 1.0) * size, p[1] + (q[1] - p[1]) * k))
    return out + [q]


def snapped(b, line, breaks, half, way=(1.0, 0.0), part="team", cut=0.022, torn="torn", seed=0, rough=0.034):
    """Plate standing on the X axis like blade(), but torn off: breaks are runs of points of the outline (see tear()) that lie on a break.
    There it has no bevel, runs unevenly through the thickness and gets the part `torn`. way: the direction of the bar in (x, z);
    half: half of its thickness, a number or a function of x."""
    rng, n, small = random.Random(900 + seed), len(line), shrink(line, cut)
    thick = half if callable(half) else (lambda x: half)
    on = {i: run for run in breaks for i in run}
    across = (-way[1], way[0])
    share = (1.0, None, 0.35, -0.35, None, -1.0)  # layers through the thickness; None: where the bevel begins
    jag = {i: [rng.uniform(-rough, rough) for _ in range(4)] for i in on}
    rows = []
    for j, k in enumerate(share):
        row = []
        for i, (x, z) in enumerate(line):
            h = thick(x)
            y = (h - cut) * (1 if j == 1 else -1) if k is None else k * h
            if i in on:
                go = jag[i][min(3, max(0, j - 1))]
                run = list(on[i])
                if j in (0, 5) and i in (run[0], run[-1]):  # follows the bevel of the edge it ends
                    other = line[run[-1] if i == run[0] else run[0]]
                    side = math.copysign(cut, (other[0] - x) * across[0] + (other[1] - z) * across[1])
                    x, z = x + across[0] * side, z + across[1] * side
                x, z = x + way[0] * go, z + way[1] * go
            elif j in (0, 5):
                x, z = small[i]
            row.append(b.bm.verts.new((x, y, z)))
        rows.append(row)
    with solid(b):
        b.face(rows[0], part)
        b.face(rows[5][::-1], part)
        for i in range(n):
            j = (i + 1) % n
            if i in on and on.get(j) is on[i]:
                for one, two in zip(rows, rows[1:]):
                    b.face((one[i], one[j], two[j], two[i]), torn)
                for k in (i, j):
                    for one, two in zip(rows, rows[1:]):
                        if k in (list(on[i])[0], list(on[i])[-1]):
                            b._seam(one[k], two[k])
                continue
            for u in (0, 4):
                b.face((rows[u][i], rows[u][j], rows[u + 1][j], rows[u + 1][i]), part)
            there = [rows[u][j] for u in ((1, 2, 3, 4) if j in on else (1, 4))]
            back = [rows[u][i] for u in ((4, 3, 2, 1) if i in on else (4, 1))]
            b.face([*there, *back], part)
        for row in (rows[0], rows[5]):
            for u, v in zip(row, row[1:] + row[:1]):
                b._seam(u, v)


def thickness(x):
    """Half of the thickness of a claw at the distance x from the middle."""
    import numpy as np

    far, wide = zip(*WIDTH)
    return float(np.interp(x, far, wide))


def hole(b, parts, center, radius, inward, seed=1, fine=0.09, edge="torn", stretch=(1, 1, 1), teeth=None):
    """Breaks an opening with a ragged, thick edge into every face of these parts around `center`.
    inward: where the thickness of the shell goes. Something dark has to be behind it.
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
    if teeth:
        teeth(sorted({v for p in pairs for v in p[:2]}, key=lambda v: math.atan2(v.co.y - c.y, v.co.x - c.x)), c, radius, rng)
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


def outlet(b, damaged):
    """Box at the foot towards the player, its bars and the hoses that go into the ground."""
    b.bone = "box"
    with b.at(rot=(0, 0, OUTLET)):
        b.loft([[(1.10, -0.35, 0.0), (1.90, -0.35, 0.0), (1.90, 0.35, 0.0), (1.10, 0.35, 0.0)], [(1.10, -0.35, 0.10), (1.90, -0.35, 0.10), (1.90, 0.35, 0.10), (1.10, 0.35, 0.10)],
                [(1.10, -0.32, 0.36), (1.72, -0.32, 0.36), (1.72, 0.32, 0.36), (1.10, 0.32, 0.36)], [(1.10, -0.29, 0.39), (1.69, -0.29, 0.39), (1.69, 0.29, 0.39), (1.10, 0.29, 0.39)]], "box", floor=False)
        for y in (-0.29, -0.145, 0, 0.145, 0.29):
            b.beam((1.915, y, 0.06), (1.725, y, 0.375), 0.062, 0.060, "rib")
        b.box((2.42, 0, 0.055), (0.26, 0.56, 0.11), "steel", taper=0.03)
        for y in (-0.18, 0, 0.18):
            if damaged and y > 0:
                b.tube([(1.82, y, 0.19), (1.94, y, 0.21), (2.03, y + 0.02, 0.21), (2.10, y + 0.05, 0.16)], 0.062, 10, "hose", cap=True)
                b.tube([(2.42, y, 0.08), (2.33, y, 0.16), (2.27, y + 0.03, 0.17)], 0.062, 10, "hose", cap=True)
                continue
            b.tube([(1.82, y, 0.19), (1.94, y, 0.225), (2.08, y, 0.235), (2.22, y, 0.205), (2.34, y, 0.13), (2.40, y, 0.06)], 0.062, 10, "hose")


def place(a, r, z):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z


HOLES = ((-46, 0.98, 0.672, 0.25), (-113, 1.04, 0.645, 0.20))  # in the damaged dome: angle, distance, height, size


def dome(r):
    """Height of the glass at the distance r from the middle."""
    r = min(r, max(q for q, _, _ in DOME))
    for (r0, z0, _), (r1, z1, _) in zip(DOME, DOME[1:]):
        if r1 <= r <= r0 and r1 < r0:
            return z0 + (z1 - z0) * (r0 - r) / (r0 - r1)
    return DOME[-1][1]


def splinters(rim, c, radius, rng):
    """Glass breaks in points: every other place of the rim goes in or out, all on the dome."""
    for i, v in enumerate(rim):
        x, y = v.co.x - c.x, v.co.y - c.y
        r = math.hypot(x, y)
        want = radius * (rng.uniform(1.00, 1.22) if i % 2 else rng.uniform(0.70, 0.92))
        k = 1 + (max(-0.055, min(0.055, want - r)) if r > 0.72 * radius else 0.80 * radius - r) / r  # no needle that stands alone in the hole
        if math.hypot(v.co.x, v.co.y) > DOME[0][0] - 0.03:
            continue  # stands in the rim of the basin
        v.co.x, v.co.y = c.x + x * k, c.y + y * k
        v.co.z = dome(math.hypot(v.co.x, v.co.y))


def glass(b, damaged):
    with b.at(loc=MIDDLE):
        b.lathe((0, 0, 0), DOME, 36)
        if damaged:
            for (a, r, z, size), seed in zip(HOLES, (3, 8)):
                hole(b, "glass", place(a, r, z), size, (0, 0, -0.03), seed, 0.09, "glass", teeth=splinters)


def heap(r):
    """Height of the contents over FLOOR when the silo is full: a little below the glass."""
    line = [(z - FLOOR, q) for q, z, _ in DOME]
    for (z0, r0), (z1, r1) in zip(line, line[1:]):
        if r1 <= r <= r0:
            return z0 + (z1 - z0) * (r0 - r) / (r0 - r1)
    return line[-1][0]


def fill(b):
    """Raw Tiberium: a rough heap with big crystals lying and standing in it."""
    from mathutils import Vector

    rng = random.Random(11)
    n = 22
    b.bone = "heap"
    with b.at(loc=(MIDDLE[0], MIDDLE[1], FLOOR)):
        rings = []
        for r, full in ((1.150, 0.0), (1.06, 0.56), (0.86, 0.74), (0.58, 0.84), (0.30, 0.88)):
            row = []
            for i in range(n):
                a = math.tau * (i + rng.uniform(-0.22, 0.22) * (full > 0)) / n
                q = r * (rng.uniform(0.96, 1.03) if full else 1)
                row.append(b.bm.verts.new((q * math.cos(a), q * math.sin(a), heap(q) * full * rng.uniform(0.80, 1.0))))
            rings.append(row)
        for lo, hi in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                b.face((lo[i], lo[j], hi[j]), "mass")
                b.face((lo[i], hi[j], hi[i]), "mass")
        top = b.bm.verts.new((0, 0, heap(0.2) * 0.86))
        for i in range(n):
            b.face((rings[-1][i], rings[-1][(i + 1) % n], top), "mass")
        b._seam(rings[0][0], rings[1][0])
        for r, count in ((0.99, 9), (0.74, 6), (0.44, 3)):
            for i in range(count):
                q, a = r * rng.uniform(0.93, 1.06), 360 * (i + rng.uniform(-0.25, 0.25)) / count + 40 * r
                base = Vector(place(a, q, heap(q) * 0.62))
                thick, long = rng.uniform(0.050, 0.092), rng.uniform(0.26, 0.42)
                way, tilt = math.radians(a + rng.uniform(-100, 100)), math.radians(rng.uniform(38, 68))
                d = Vector((math.cos(way) * math.sin(tilt), math.sin(way) * math.sin(tilt), math.cos(tilt)))
                side = d.orthogonal().normalized()
                other = d.cross(side)
                turn = rng.uniform(0, math.tau)

                def crystal(long):
                    ring = lambda c, w: [c + (side * math.cos(turn + math.tau * k / 6) + other * math.sin(turn + math.tau * k / 6)) * w for k in range(6)]  # noqa: B023, E731
                    return ring(base, thick), ring(base + d * long * 0.66, thick * 0.88), base + d * long  # noqa: B023

                # Shorter until all of it stays below the glass.
                while long > 0.08 and any(math.hypot(v.x, v.y) > 1.12 or v.z > heap(math.hypot(v.x, v.y)) - 0.018 for v in (*crystal(long)[1], crystal(long)[2])):
                    long *= 0.92
                if long < 0.12:
                    continue
                low, high, tip = crystal(long)
                low, high, tip = [b.bm.verts.new(v) for v in low], [b.bm.verts.new(v) for v in high], b.bm.verts.new(tip)
                for k in range(6):
                    j = (k + 1) % 6
                    b.face((low[k], low[j], high[j], high[k]), "crystal")
                    b.face((high[k], high[j], tip), "crystal")
                b._seam(low[0], high[0])
        prune(b, ("mass",))


def shape(b, variant):
    damaged = variant == "damaged"
    if variant.startswith("glass"):
        glass(b, variant == "glass_damaged")
        return
    if variant == "fill":
        fill(b)
        return
    with b.at(loc=MIDDLE):
        b.bone = "foot"
        b.lathe((0, 0, 0), [(1.53, 0.0, "foot"), (1.50, 0.07, "foot"), (1.12, 0.33, "foot"), (1.08, 0.35, "neck"), (1.08, 0.42, "neck")], 40)
        b.bone = "pan"
        b.lathe((0, 0, 0), [(1.02, 0.38, "rim"), (1.21, 0.375, "rim"), (1.290, 0.405, "rim"), (1.300, 0.480, "rim"), (1.260, 0.508, "rim"), (1.210, 0.505, "rim")], 40)
        # The basin under the glass, a funnel to the outlet.
        b.lathe((0, 0, 0), [(1.222, 0.503, "basin"), (1.150, 0.420, "basin"), (0.30, 0.420, "basin"), (0.26, 0.33, "basin"), (0.0, 0.33, "basin")], 24)
        b.lathe((0, 0, 0), [(0.215, 0.845, "hub"), (0.215, 0.965, "hub"), (0.185, 0.990, "hub"), (0.10, 0.990, "hub"), (0.085, 0.970, "dark"), (0.0, 0.970, "dark")], 18)
        # Riser pipes up the foot.
        b.bone = "box"
        for i, a in enumerate(RISERS):
            with b.at(rot=(0, 0, a)):
                if damaged and i == 2:
                    b.tube([(1.56, 0, 0.0), (1.55, 0, 0.09), (1.51, 0, 0.13)], 0.045, 10, "pipe", cap=True)
                    continue
                b.tube([(1.56, 0, 0.0), (1.55, 0, 0.085), (1.50, 0, 0.125), (1.18, 0, 0.395), (1.10, 0, 0.395)], 0.045, 10, "pipe")
        with b.at(rot=(0, 0, RISERS[1])):
            b.beam((1.37, -0.22, 0.225), (1.37, 0.22 if not damaged else 0.06, 0.225), 0.06, 0.05, "dark")
        outlet(b, damaged)
        for name, (turn, long) in CLAWS.items():
            b.bone = f"claw {name}"
            with b.at(rot=(0, 0, turn), scale=(long, 1, 1)):
                claw(b, name if damaged else "")
        if damaged:
            debris(b)
    prune(b, ("foot", "basin"))
    quarter(b, "foot neck rim basin")


def quarter(b, parts):
    """More seams on wide round parts, every quarter turn: their pieces pack much better into the texture."""
    ids = {b.ids[p] for p in parts.split()}
    for e in b.bm.edges:
        u, v = ((q.co.x - MIDDLE[0], q.co.y - MIDDLE[1]) for q in e.verts)
        if min(math.hypot(*u), math.hypot(*v)) < 0.05 or not e.link_faces or e.link_faces[0][b.part] not in ids:
            continue
        a, c = (math.degrees(math.atan2(w[1], w[0])) for w in (u, v))
        if abs((a - 45 + 45) % 90 - 45) < 0.5 and abs((c - 45 + 45) % 90 - 45) < 0.5:
            e.seam = True


def claw(b, broken):
    if broken == "right":
        # The arm snapped: a stump at the hub, and the blade still stands.
        rng = random.Random(21)
        rough = tear((0.38, 0.815), (0.55, 0.915), rng)
        snapped(b, [(0.12, 0.865), *rough, (0.12, 0.965)], [range(1, 1 + len(rough))], thickness, seed=1)
        rough = tear((1.53, 0.375), (1.19, 0.47), rng, 4, 0.0)
        rough = [(x, z + 0.045 * (-1) ** i * (0 < i < 5)) for i, (x, z) in enumerate(rough)]
        snapped(b, [(1.17, 0.36), (1.22, 0.0), (2.10, 0.0), (2.10, 0.035), *rough], [range(4, 4 + len(rough))], thickness, (0.0, 1.0), seed=2)
        return
    if broken == "left":
        # The blade broke in two: its toe lies a hand's breadth away.
        rng = random.Random(23)
        rough = tear((1.48, 0.0), (1.64, 0.307), rng, 4, 0.045)
        snapped(b, [*CLAW[:6], *rough, *CLAW[8:]], [range(6, 6 + len(rough))], thickness, seed=3)
        with b.at(loc=(0.10, -0.04, 0.0), rot=(0, 0, -7)):
            rough = tear((1.75, 0.242), (1.59, 0.0), rng, 3, 0.040)
            snapped(b, [*rough, (2.10, 0.0), (2.10, 0.035)], [range(len(rough))], thickness, seed=4)
    else:
        blade(b, CLAW)
    b.lathe((LAMP[0], 0, LAMP[1] - 0.02), [(0.044, 0.0, "lamp"), (0.040, 0.040, "lamp"), (0.0, 0.058, "lamp")], 10)


def snapped_pipe(b, start, end, radius, segs, seed):
    """Straight piece of pipe, both ends torn and hollow."""
    from mathutils import Vector

    rng, a, c = random.Random(seed), Vector(start), Vector(end)
    way = (c - a).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    ends = [[rng.uniform(-0.035, 0.035) for _ in range(segs)] for _ in range(2)]

    def ring(at, r, out, k):
        return [b.bm.verts.new(at + (side * math.cos(math.tau * i / segs) + other * math.sin(math.tau * i / segs)) * r + way * (k * out[i])) for i in range(segs)]

    rows = [ring(a + way * 0.08, radius * 0.6, ends[0], 0), ring(a, radius * 0.72, ends[0], 1), ring(a, radius, ends[0], 1), ring(c, radius, ends[1], 1), ring(c, radius * 0.72, ends[1], 1), ring(c - way * 0.08, radius * 0.6, ends[1], 0)]
    for lo, hi, part in zip(rows, rows[1:], ("dark", "torn", "pipe", "torn", "dark")):
        for i in range(segs):
            b.face((lo[i], lo[(i + 1) % segs], hi[(i + 1) % segs], hi[i]), part)
            if part != "pipe":
                b._seam(lo[i], lo[(i + 1) % segs])
                b._seam(hi[i], hi[(i + 1) % segs])
        b._seam(lo[0], hi[0])
    b.face(rows[0][::-1], "dark")
    b.face(rows[-1], "dark")


def debris(b):
    b.bone = "box"
    # The rest of the arm lies in front of the foot, one riser pipe beside it.
    with b.at(loc=(1.74, -0.86, 0.075), rot=(90, 0, -36)):
        with b.at(loc=(-0.95, 0, -0.76)):
            rng = random.Random(25)
            left, right = tear((0.69, 0.862), (0.56, 0.738), rng), tear((1.20, 0.668), (1.32, 0.782), rng)
            snapped(b, [*left, (0.95, 0.700), *right, (0.95, 0.830)], [range(len(left)), range(len(left) + 1, len(left) + 1 + len(right))], thickness, seed=5)
    snapped_pipe(b, (1.62, -0.48, 0.045), (1.97, -0.67, 0.045), 0.045, 10, 6)
    for x, y, s, yaw, part in ((-1.62, -1.00, 0.09, 20, "team"), (-1.30, -1.36, 0.07, 65, "team"), (0.40, -1.62, 0.09, 40, "shard"), (0.20, -1.70, 0.06, 15, "shard"), (-0.52, -1.55, 0.07, 70, "shard")):
        b.box((x, y, 0.01 + s * 0.25), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.16)


def lights(b, damaged):
    for name, (turn, long) in CLAWS.items():
        if damaged and name == "right":
            continue
        a = math.radians(turn)
        x, y, z = MIDDLE[0] + long * LAMP[0] * math.cos(a), MIDDLE[1] + long * LAMP[0] * math.sin(a), LAMP[1] + 0.02
        b.glow((x + 0.045, y - 0.045, z + 0.035), (0.612, -0.612, 0.5), 0.30, 0.26, 0)


def buildup():
    """The dome comes first, then the foot lifts it; the claws swing around from the first one, last the pipes."""
    x, y, _ = MIDDLE
    low = 0.37

    def dome(f):
        s = max(0.05, ramp(f, 1, 4.0, "smooth"))
        return (0, 0, -low * (1 - ramp(f, 4.0, 6.5, "smooth"))), 0, (s, s, 1)

    def swing(start, turn):
        first = CLAWS["back right"][0]
        way = (turn - first) % 360

        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            up = 0 if start > 5 else -low * (1 - ramp(f, 4.0, 6.5, "smooth"))
            grown = ramp(f, start, start + 1.6)
            return (0, 0, up), -math.radians(way * (1 - ramp(f, start, start + 2.4, "smooth"))) if start > 5 else 0, (max(0.1, grown),) * 3 if start < 5 else (1, 1, 1)

        return pose

    table = {"foot": Bone((x, y, 0), late(0.45, 4.0, 6.5)), "pan": Bone((x, y, 0), dome), "box": Bone((x, y, 0), late(0.46, 13.2, 16.5))}
    for name, start in (("back right", 1.6), ("back", 6.8), ("left", 8.2), ("front", 9.8), ("right", 11.4)):
        table[f"claw {name}"] = Bone((x, y, 0), swing(start, CLAWS[name][0]), axis="Z")
    return 19, table


# --- Materials of the two see-through parts. The painter and the exporter know only opaque ones.

CLEAREST, DENSEST = 0.13, 0.95  # opacity of the glass where t.team is 1 and 0


def own_exports():
    """Only inside Blender: "glass" gets a blended material whose opacity is the alpha of its base texture."""
    import asset_lib

    opaque = asset_lib.final_material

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

    asset_lib.final_material = final_material


if "bpy" in sys.modules:
    own_exports()
# They stand in the art file beside the lamps and need no power. "fill" grows from the bottom of the basin.
LEVELS = {"heap": (None, (MIDDLE[0], MIDDLE[1], FLOOR))}, {"fill": (1.0, lambda t: {"heap": ((0, 0, 0), (0, 0, 0), (max(t, 0.001),) * 3)})}
LOOPS = {"glass": (None, None, "ACTIVE", False), "glass_damaged": (None, None), "fill": (*LEVELS, "ACTIVE", False)}
# The game sets the level: from empty at the first frame to full at the last one.
CLIP_DATA = {"fill": {"clip_name": "fill", "loop": False}}
NEXT_ROLE = {"fill": "FILL"}


def paint_glass(t, variant):
    """Cool lilac glass, denser towards the rim, with a few short, angular reflections of the sky as in the sprite."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p
    x, y = p[:, 0] - MIDDLE[0], p[:, 1] - MIDDLE[1]
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    t.ao[:] = 1
    t.col[:] = mix(rgb(142, 142, 176), rgb(104, 104, 138), step(0.90, 1.24, r))
    streaks = noise(np.stack([x * 0.7 + y * 0.7, x * 0.7 - y * 0.7, x * 0], 1).astype(np.float32), (2.2, 7, 1), 4, 5)
    t.col[:] = t.col * (0.86 + 0.28 * streaks)[:, None]
    dense = 0.01 + 0.30 * step(0.98, 1.24, r) + 0.06 * step(0.34, 0.22, r) + 0.07 * step(0.50, 0.64, streaks)
    # Glints: broken streaks along the slope, in the fields between the claws.
    for at, wide, r0, r1 in ((-108, 3.6, 0.74, 1.10), (-99, 1.8, 0.86, 1.06), (-62, 5.0, 0.34, 0.50), (-20, 4.0, 0.50, 0.78), (-13, 2.2, 0.62, 0.84), (32, 2.6, 0.80, 1.02), (-168, 3.0, 0.84, 1.04)):
        off = np.abs(a - at - 26 * (r - r0) - 7.0 * (noise(p, 7, 3, 15) - 0.5)) / wide
        shine = step(1.0, 0.50, off) * step(r0, r0 + 0.06, r) * step(r1, r1 - 0.06, r) * step(0.34, 0.42, noise(p, 13, 3, 16))
        t.col[:] = mix(t.col, rgb(226, 228, 250), 0.95 * shine)
        dense = np.maximum(dense, 0.85 * shine)
    t.rough[:], t.metal[:] = 0.16, 0.0
    if variant == "glass_damaged":
        # Black breaks run out from each hole and thin away, as in the sprite.
        crack = np.zeros(len(p))
        rng = random.Random(6)
        for c, q, _, size in HOLES:
            u, v = x - q * math.cos(math.radians(c)), y - q * math.sin(math.radians(c))
            far, way = np.hypot(u, v), np.degrees(np.arctan2(v, u))
            for i in range(6):
                turn, long = 60 * i + rng.uniform(-20, 20), size + rng.uniform(0.15, 0.55)
                bend = 15 * (np.abs((far * 3.0 + 0.37 * i) % 1 - 0.5) - 0.25)
                off = np.abs((way - turn - bend + 180) % 360 - 180) * math.pi / 180 * far
                w = 0.016 * np.clip((long - far) / (long - size), 0, 1)
                crack = np.maximum(crack, step(w + 0.004, w * 0.5, off) * (far < long))
        t.col[:] = mix(t.col, rgb(24, 24, 34), 0.9 * crack)
        dense = np.maximum(dense, 0.9 * crack)
        lip = np.abs(t.n[:, 2]) < 0.6  # the thickness of the glass, seen in the break: a little lighter, never white
        t.col[:] = mix(t.col, rgb(150, 152, 178) * (0.65 + 0.5 * noise(p, 16, 3, 5))[:, None], lip * 1.0)
        dense = np.maximum(dense, 0.72 * lip)
    t.team[:] = 1 - np.clip(dense, 0, 1)

    def save(size, *args, **more):
        """The usual files, then the opacity put into the alpha of the base texture."""
        from PIL import Image

        type(t).save(t, size, *args, **more)
        path = f"{t.folder}/base.png"
        im = np.asarray(Image.open(path)).astype(np.float32)
        im[..., 3] = 255 * (CLEAREST + (DENSEST - CLEAREST) * np.clip(im[..., 3] / 127.5 - 1, 0, 1))
        Image.fromarray(np.rint(im).astype(np.uint8)).save(path, optimize=True)

    t.save = save


def paint_fill(t):
    """Raw Tiberium in one calm green, dull enough to be seen bare where the dome is broken. Light and shade come
    from the scene; nothing glows."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p
    t.ao[:] = np.maximum(t.ao, 0.40)
    s = t["mass"]
    lumps, fine = noise(p[s], 9, 3, 3), noise(p[s], 30, 3, 4)
    t.col[s] = mix(rgb(57, 82, 49), rgb(91, 124, 75), step(0.32, 0.74, lumps)) * (0.66 + 0.66 * fine)[:, None]
    t.col[s] = mix(t.col[s], rgb(26, 60, 24), 0.6 * step(0.95, 0.55, t.ao[s]))
    s = t["crystal"]
    t.col[s] = mix(rgb(82, 118, 66), rgb(108, 148, 88), noise(p[s], 7, 3, 9)) * (0.86 + 0.28 * noise(p[s], 34, 3, 10))[:, None]
    t.col[s] *= (0.72 + 0.28 * step(0.45, 0.90, t.ao[s]))[:, None]
    t.glow[:] = 0
    t.rough[:], t.metal[:] = 0.50, 0.0
    t.rough[s] = 0.34
    t.h[:] += 0.004 * noise(p, 30, 3, 6)


def torn_steel(t, sel, much=1.0):
    """Edges where steel has torn: dull and dark, grey only in spots, some rust; never a pale line. much: how much of it is bare."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    m.coat(t, sel, "gap", 3)
    bare = step(0.46, 0.62, noise(p, 19, 4, 340)) * (0.55 + 0.45 * noise(p, 60, 2, 341))
    t.col[sel] = mix(t.col[sel], rgb(96, 92, 86), 0.85 * much * bare)
    m.smudge(t, sel, "rust", 0.40 * step(0.54, 0.66, noise(p, 7, 4, 9)))
    t.metal[sel], t.rough[sel] = 0.2 * np.float32(much), 0.8


def worn_team(t, sel, tone, spots, seed=0, low=None):
    """nod_team(), but calm: its scratches and chips only in the given clusters, [(x, y, z, radius)], a few per building. Elsewhere the owner's
    colour is only faded, scuffed and streaked by rain. In the game with a red owner: L 38 to 46, C 58 to 66."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    fields = ("col", "team", "rough", "h")
    before = t.h[sel].copy()
    nod_team(t, sel, tone, 0.8, seed, low)
    worn = [getattr(t, name)[sel].copy() for name in fields]
    t.h[sel] = before
    m.coat(t, sel, "team", tone, seed)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.rough[sel] = 0, np.clip(t.rough[sel] + 0.18, 0.45, 0.8)
    p, side = t.p[sel], step(0.8, 0.5, np.abs(t.n[sel, 2]))
    fade = 12 * step(0.44, 0.60, noise(p, 2.6, 5, 320 + seed)) + 24 * (noise(p, 24, 3, 321 + seed) - 0.5) + 18 * (noise(p, 7, 4, 322 + seed) - 0.5)
    fade += side * 15 * step(0.55, 0.70, noise(p, (8, 8, 1.3), 4, 323 + seed)) * step(0.44, 0.60, noise(p, 2.7, 3, 327 + seed)) + 16 * step(0.58, 0.68, noise(p, 11, 5, 324 + seed)) + 14 * (noise(p, 55, 2, 326 + seed) - 0.5)
    m.darken(t, sel, fade)
    if low is not None:
        w = 0.5 * step(0.14, 0.0, low + 0.16 * (noise(p, 9, 4, 287) - 0.5))
        t.col[sel] = mix(t.col[sel], rgb(70, 64, 54), w)
    w = np.zeros(len(p), np.float32)
    for *at, far in spots:
        w = np.maximum(w, step(far, 0.55 * far, np.linalg.norm(p - np.array(at), axis=1) + far * (noise(p, 5, 3, 325 + seed) - 0.5)))
    for name, field in zip(fields, worn):
        now = getattr(t, name)
        now[sel] = mix(now[sel], field, w)


FOOT_TONE, TEAM_TONE, BASIN = -19.0, 42.0, (100, 100, 128)


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    if variant.startswith("glass"):
        return paint_glass(t, variant)
    if variant == "fill":
        return paint_fill(t)
    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p[:, 0] - MIDDLE[0], p[:, 1] - MIDDLE[1], p[:, 2]
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    unround(t)
    t.ao[t["foot"]] = np.maximum(t.ao[t["foot"]], 0.62)  # the foot is seen bare in the buildup

    s = t["foot"]
    u, down = np.radians(a[s]) * 1.3, -(z[s] * 1.55)
    nod_plates(t, s, u, -down, (), base=FOOT_TONE, seed=4)
    nod_grime(t, s, u, down, seed=2, broad=3.0)
    m.darken(t, s, -9 * step(1.2, 0.1, z[s]))  # takes back the dark foot of finish()
    # Olive dust that climbs from the ground with a ragged border.
    dust = step(0.19, 0.05, z[s] + 0.24 * (noise(p[s], 2.8, 5, 31) - 0.5) + 0.06 * (noise(p[s], 15, 3, 32) - 0.5))
    t.col[s] = mix(t.col[s], mix(rgb(100, 94, 62), rgb(138, 122, 76), noise(p[s], 5, 4, 34)), 0.75 * dust)
    t.rough[s] = np.clip(t.rough[s] + 0.22 + 0.2 * dust, 0, 0.95)
    nod_steel(t, t["hub"], "nod_dark", 6)
    nod_steel(t, t["box"], "nod_dark", 12)
    nod_steel(t, t["rib"], "nod_panel", 22)
    nod_steel(t, t["steel"], "nod_panel", 0)
    nod_steel(t, t["pipe"], "steel", -14, 1.0, 0.36)
    m.chips(t, t["foot box"], size=0.7)
    m.finish(t, t["foot hub box rib steel pipe"])
    s = t["box"]
    out = x[s] * math.cos(math.radians(OUTLET)) + y[s] * math.sin(math.radians(OUTLET))
    nod_black(t, s, 0.85 * (out > 1.735 - (z[s] - 0.36) * 0.70 - 0.03) * (z[s] < 0.35) * (np.abs(n[s, 2]) < 0.9))  # behind the bars
    s = t["hose"]
    nod_hose(t, s, x[s] * math.cos(math.radians(OUTLET)) + y[s] * math.sin(math.radians(OUTLET)) - 0.7 * z[s], 0.062)
    t.col[s] *= 1.25
    worn_team(t, t["team"], TEAM_TONE, WORN, 2, z[t["team"]])
    nod_black(t, t["rim neck dark"], 0.92)
    # Basin: dull lilac steel, ribs that run down to the outlet, a green tide line. The glass lies over it, so it is painted light.
    s = t["basin"]
    c = rgb(*BASIN) * (0.80 + 0.40 * noise(p[s], 2.6, 5, 9))[:, None] * (0.92 + 0.16 * noise(p[s], 22, 3, 10))[:, None]
    t.col[s] = c * (1 - 0.45 * line(a[s], 30, 2.2) * (r[s] > 0.34))[:, None]
    t.col[s] = mix(t.col[s], rgb(52, 74, 44), 0.45 * step(0.52, 0.70, noise(p[s], 4, 5, 12)) * step(0.55, 1.0, r[s]))
    t.col[s] *= (1 - 0.80 * step(0.31, 0.28, r[s]))[:, None]
    t.rough[s], t.metal[s] = 0.75, 0.0
    torn_steel(t, t["torn"], 1.0)
    s = t["shard"]
    t.col[s], t.rough[s] = rgb(112, 114, 146), 0.2
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(206, 208, 226), rgb(110, 112, 150), 0.25
    if damaged:
        ruined(t, x, y, z)


SPLITS = [[(-128, 0.34), (-124, 0.24), (-129, 0.16), (-122, 0.06), (-126, 0.0)], [(-124, 0.24), (-117, 0.18), (-116, 0.08)], [(-74, 0.34), (-71, 0.22), (-76, 0.12), (-73, 0.0)], [(-2, 0.34), (4, 0.20), (-3, 0.10)]]  # azimuth, height


def r_of(x, y):
    import numpy as np

    return np.hypot(x, y)


def ruined(t, x, y, z):
    """Breaks in the foot under the holes of the dome, soot where the arm and the blade have snapped."""
    import materials as m
    import numpy as np
    from materials_nod import crack_lines
    from paint_lib import mix, noise, rgb, step
    from scipy.spatial import cKDTree

    # What one sees through a hole lies behind it, away from the player: there the floor is bare, burnt steel with ribs that stand out.
    s = t["basin"]
    here = np.full(int(s.sum()), 9.0)
    for c, q, h, size in HOLES:
        hx, hy, back = q * math.cos(math.radians(c)), q * math.sin(math.radians(c)), (h - FLOOR) / math.tan(math.radians(30)) * math.sqrt(0.5)
        k = np.clip(((x[s] - hx) * -back + (y[s] - hy) * back) / (2 * back * back), 0, 1.25)
        here = np.minimum(here, np.hypot(x[s] - hx + k * back, y[s] - hy - k * back) - 1.15 * size)
    w = step(0.13, 0.03, here + 0.07 * (noise(t.p[s], 7, 4, 41) - 0.5))
    a = np.degrees(np.arctan2(y[s], x[s]))
    rib = step(2.6, 1.9, np.abs((a + 7.5) % 15 - 7.5)) * (r_of(x[s], y[s]) > 0.34)
    groove = step(1.4, 0.5, np.abs((a + 5.0) % 15 - 7.5 + 4.2)) * (r_of(x[s], y[s]) > 0.34)
    floor = rgb(37, 36, 35) * (0.75 + 0.5 * noise(t.p[s], 8, 4, 42))[:, None]
    floor = mix(floor, rgb(78, 74, 70), 0.85 * rib * (0.6 + 0.4 * noise(t.p[s], 20, 3, 43))) * (1 - 0.55 * groove * (1 - rib))[:, None]
    floor *= (1 - 0.55 * step(0.31, 0.28, r_of(x[s], y[s])))[:, None]
    t.col[s] = mix(t.col[s], floor, w)
    t.h[s] += 0.012 * rib * w
    s = t["foot"]
    rough = 0.05 * np.stack([noise(t.p[s], 9, 3, 36 + i) - 0.5 for i in range(2)], 1)
    q = np.stack([np.arctan2(y[s], x[s]) * 1.28, z[s] * 1.5], 1) + rough
    mask = np.zeros(len(z), np.float32)
    mask[s] = crack_lines(q, [[(math.radians(c) * 1.28, h * 1.5) for c, h in one] for one in SPLITS], 0.034)
    m.cracks(t, slice(None), 1.2 * mask)
    s = t["foot"]  # soot where the arm came down
    near = np.sqrt((x[s] - 1.36) ** 2 + (y[s] - 0.05) ** 2 + (z[s] - 0.30) ** 2)
    m.smudge(t, s, "soot", 0.6 * step(0.24, 0.05, near + 0.12 * (noise(t.p[s], 8, 3, 40) - 0.5)))
    s = t["team pipe"]
    d, _ = cKDTree(t.p[t["torn"]][::3]).query(t.p[s], distance_upper_bound=0.4, workers=8)
    w = step(0.10, 0.01, np.minimum(d, 9) + 0.10 * (noise(t.p[s], 11, 4, 48) - 0.5))
    t.col[s] = mix(t.col[s], rgb(24, 22, 21), 0.93 * step(0.0, 0.55, w))
    t.team[s] *= 1 - step(0.55, 0.95, w)  # the owner's colour ends where it is dark already, else a pale fringe shows
    t.rough[s] = mix(t.rough[s], np.float32(0.88), w)
