"""Nod Helipad (NAHPAD), 2x2 cells: a round dark landing deck in a ring of the owner's colour, a pale skirt that runs out
towards the player, the control tower at the back with its dish, two round tanks and a footbridge.

Places, sizes and lamps come from the sprite (its last buildup frame: the finished sprite lacks the pad). The player's word: the footbridge
is one plain plate with painted grating between two girders, only the way up to it has steps; nothing stands on the pale slope; the dark
mound on the right is the base of the tower running out, not a tank. The deck lies 10 cm above the ground, lower than drawn, so that an
aircraft that rests on the ground hardly sinks in; its middle and height must stay."""
import math
import random

import numpy as np

from buildup_poses import Bone, late, mix, ramp

NAME = "nod_helipad"
FOLDER, ART = "structures/nod", "structures/nod/nod_helipad_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
PARTS = ["deck", "drum", "team", "skirt", "slope", "wall", "roof", "glass", "steel", "dark", "dish", "bowl", "walk", "truss", "rail", "mast", "band", "pipe", "light", "terrace", "inside", "torn"]
BEVEL = 0.010
AO_IN_COLOUR = 0.0
# 46 frames at 900 / 350 ticks: five rows of lamps run from the ends of the cross to its middle.
CHASE = {"seconds": 7.9, "steps": 46, "row_delay": 8}

RADIUS, OUTER = 1.085, 1.170
DECK, RIM = 0.10, 0.175
LAMPS = (0.90, 0.75, 0.595, 0.44, 0.28)
TANKS = ((-0.90, -1.05), (-0.39, -1.31))
FLOOR = 0.27  # height of the terrace and of the footbridge
# x0, x1, y0, y1, top of the wall's front edge
TOWER = (-0.73, -0.15, 1.32, 1.985, 0.755)
ANNEX = (-0.32, 0.36, 1.235, 1.80, 0.47)
TERRACE = [(-1.45, 1.10), (-0.72, 1.10), (-0.40, 1.215), (-0.18, 1.29), (-0.18, 1.95), (-1.45, 1.95)]
# Mound beside the tower: its upper edge at the annex and its foot on the ground.
SLOPE_TOP = [(0.27, 1.28), (0.30, 1.28), (0.33, 1.29), (0.335, 1.32), (0.335, 1.37), (0.335, 1.44), (0.335, 1.52), (0.335, 1.60), (0.335, 1.68), (0.335, 1.75), (0.32, 1.79)]
SLOPE_FOOT = [(0.42, 1.14), (0.58, 1.05), (0.76, 0.93), (0.93, 0.87), (1.07, 0.91), (1.15, 1.04), (1.15, 1.21), (1.08, 1.39), (0.95, 1.56), (0.76, 1.71), (0.48, 1.83)]
BRIDGE = (-1.285, 0.145)  # middle and half width
START, RAMP, END = -1.17, -0.72, 1.10  # foot of the steps, their upper end, edge of the terrace
GIRDER = 0.11  # height of the two girders along the bridge
RAIL, POST = 0.032, 0.030  # the player found 4.2 and 4.6 cm too thick; seen at an angle these are 3 pixels at the normal zoom on 1440 lines
SKIRT = ((-74, -67, -58, -49, -41, -28, -20, -7, 8, 27, 38), (1.19, 1.30, 1.49, 1.66, 1.83, 1.95, 1.94, 1.83, 1.68, 1.41, 1.20))


DISH = (-0.35, 1.67, 0.965)
SKIRT_HOLE = ((1.40, -0.98, 0.05), 0.20)


def to_ground(p):
    """The broken edge of the skirt goes down to the ground, leaning a little under the slab."""
    x, y = p.x - SKIRT_HOLE[0][0], p.y - SKIRT_HOLE[0][1]
    return 0.06 * x, 0.06 * y, 0.003 - p.z


# Parts, middle, radius, where the thickness of the shell goes, seed, stretch.
HOLES = (("wall glass roof", (-0.17, 1.36, 0.67), 0.165, (-0.035, 0.045, -0.03), 5, (1, 1, 1)),
         ("wall roof", (0.345, 1.50, 0.42), 0.180, (-0.045, 0.0, -0.035), 8, (0.8, 1.15, 0.8)),
         ("skirt", SKIRT_HOLE[0], SKIRT_HOLE[1], to_ground, 3, (1.15, 1, 1)))


CRACKS = [[(1.30, -0.90), (1.16, -0.74), (1.18, -0.58), (1.05, -0.52)], [(1.46, -0.84), (1.58, -0.66), (1.54, -0.50), (1.66, -0.32)], [(1.24, -1.08), (1.08, -1.16), (1.00, -1.08), (0.86, -1.12)]]
WALL_CRACKS = [[(-0.34, 1.40), (-0.44, 1.50), (-0.42, 1.62), (-0.56, 1.70)], [(1.02, 5.44), (0.92, 5.38), (0.94, 5.32), (0.86, 5.28)]]


def skirt_edge(a):
    """How far the skirt reaches at the angle a (degrees)."""
    return float(np.interp(a, *SKIRT))


def landing(b):
    b.bone = "deck"
    b.lathe((0, 0, 0), [(OUTER - 0.030, 0.0, "drum"), (OUTER - 0.030, RIM - 0.015, "drum"), (RADIUS + 0.005, RIM - 0.015, "drum"), (RADIUS, DECK, "deck"), (0.55, DECK, "deck"), (0.0, DECK, "deck")], 48)
    b.bone = "ring"
    b.lathe((0, 0, 0), [(OUTER, RIM - 0.085, "team"), (OUTER, RIM + 0.002, "team"), (OUTER - 0.022, RIM + 0.022, "team"), (RADIUS + 0.020, RIM + 0.022, "team"), (RADIUS + 0.004, RIM + 0.004, "team"), (RADIUS + 0.004, RIM - 0.05, "team")], 48)


def skirt(b, damaged):
    b.bone = "skirt"
    angles = np.linspace(-74, 38, 29)
    rows = []
    for share, z in ((1.0, 0.0), (1.0, 0.020), (0.955, 0.040), (0.45, 0.108), (0.0, 0.158)):
        rows.append([b.bm.verts.new((mix(OUTER - 0.03, skirt_edge(a), share) * math.cos(math.radians(a)), mix(OUTER - 0.03, skirt_edge(a), share) * math.sin(math.radians(a)), z)) for a in angles])
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(len(angles) - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), "skirt")
            if k in (0, 1):
                b._seam(hi[i], hi[i + 1])
    if damaged:
        # Dark ground under the hole, up to the broken outline of the skirt and well under its slab; two bars out of its edge.
        rng = random.Random(6)
        (x, y, _), r = SKIRT_HOLE
        far, turn = math.hypot(x, y), math.degrees(math.atan2(y, x))
        rows = [[], [], []]
        for a in np.linspace(turn - 12, turn + 12, 13):
            edge = skirt_edge(a) - rng.uniform(0.02, 0.07)
            for row, q in zip(rows, (far - 0.36, (far - 0.36 + edge) / 2, edge)):
                row.append(b.bm.verts.new((q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), 0.005)))
        for lo, hi in zip(rows, rows[1:]):
            for i in range(12):
                b.face((lo[i], hi[i], hi[i + 1], lo[i + 1]), "inside")
        on = lambda q, a, z: (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), z)  # noqa: E731
        b.beam(on(far - 0.30, turn + 2, 0.070), on(far + 0.03, turn - 1, 0.022), 0.042, 0.040, "steel")
        b.beam(on(far - 0.02, turn - 10, 0.055), on(far + 0.05, turn - 2.5, 0.018), 0.040, 0.036, "steel")


def offset(line, by):
    """Convex outline pushed outwards."""
    out = []
    n = len(line)
    for i in range(n):
        (ax, ay), (bx, by_), (cx, cy) = line[i - 1], line[i], line[(i + 1) % n]
        n1, n2 = (np.array((q[1] - p[1], p[0] - q[0])) / math.dist(p, q) for p, q in (((ax, ay), (bx, by_)), ((bx, by_), (cx, cy))))
        k = (n1 + n2) / (1 + n1 @ n2)
        out.append((bx + k[0] * by, by_ + k[1] * by))
    return out


def block(b, box, rows, part, top=None, cut=0.025):
    """Upright block from rows of (height, how far it stands out, part of the band above)."""
    from asset_lib import rect

    x0, x1, y0, y1 = box
    rings = [rect((x0 + x1) / 2, (y0 + y1) / 2, z, (x1 - x0) / 2 + out, (y1 - y0) / 2 + out, cut + 0.5 * max(out, 0)) for z, out, *_ in rows]
    b.loft(rings, [r[2] for r in rows[:-1]], top=top or part, floor=False)


def slit(b, lo, hi, deep):
    """Recess with dark glass in the upright wall face that holds the corners lo and hi, cut in without new seams around it."""
    from mathutils import Vector

    lo, hi, deep = Vector(lo), Vector(hi), Vector(deep)
    b.bm.normal_update()
    wall = min((f for f in b.bm.faces if len(f.verts) == 4 and f.normal.dot(deep) < -0.9 * deep.length), key=lambda f: (f.calc_center_median() - (lo + hi) / 2).length)
    outer = [loop.vert for loop in wall.loops]
    inner, floor = [], []
    middle = wall.calc_center_median()
    for v in outer:
        p = Vector([(hi if v.co[k] > middle[k] else lo)[k] for k in range(3)])
        inner.append(b.bm.verts.new(p))
        floor.append(b.bm.verts.new(p + deep))
    b.bm.faces.remove(wall)
    for i in range(4):
        j = (i + 1) % 4
        b.face((outer[i], outer[j], inner[j], inner[i]), "wall")
        b.face((inner[i], inner[j], floor[j], floor[i]), "wall")
    b.face(floor, "glass")
    for i in range(4):
        b._seam(inner[i], inner[(i + 1) % 4])


def tower(b, damaged):
    x0, x1, y0, y1, high = TOWER
    b.bone = "block"
    # Terrace: the ground floor, wide enough for the footbridge to land on it.
    b.loft([[(*q, z) for q in offset(TERRACE, out)] for z, out in ((0.0, 0.02), (FLOOR - 0.055, 0.0), (FLOOR - 0.050, 0.030), (FLOOR, 0.030))], "wall", top="terrace", floor=False)
    # Upper floor: a heavy block, its walls flush with the brow; one short slit in the middle of the front, a longer one on the right.
    block(b, (x0, x1, y0, y1), ((FLOOR - 0.02, 0.012, "wall"), (0.480, 0.0, "wall"), (0.486, 0.020, "wall"), (high - 0.055, 0.020, "wall"), (high, -0.035, "wall")), "wall", "roof")
    middle = (x0 + x1) / 2 + 0.02
    slit(b, (middle - 0.15, y0 - 0.020, 0.512), (middle + 0.15, y0 - 0.020, 0.582), (0, 0.055, 0))
    slit(b, (x1 + 0.020, 1.52, 0.512), (x1 + 0.020, 1.86, 0.582), (-0.055, 0, 0))
    lean = 0.055
    # The door the footbridge leads to.
    b.box((x0 + 0.17, y0 - 0.004, FLOOR + 0.100), (0.21, lean, 0.21), "wall", taper=0.010)
    b.box((x0 + 0.17, y0 - 0.030, FLOOR + 0.088), (0.125, 0.012, 0.170), "dark")
    # Annex with a slightly sloping roof on a foot of its own.
    ax0, ax1, ay0, ay1, h = ANNEX
    b.prism([(ax0, ay0 - 0.02, 0.0), (ax1 + 0.02, ay0 - 0.02, 0.0), (ax1 + 0.02, ay1, 0.0), (ax0, ay1, 0.0)], [(ax0, ay0 - 0.02, 0.10), (ax1 + 0.02, ay0 - 0.02, 0.10), (ax1 + 0.02, ay1, 0.10), (ax0, ay1, 0.10)], "wall")
    b.loft([[(ax0, ay0, 0.09), (ax1, ay0, 0.09), (ax1, ay1, 0.09), (ax0, ay1, 0.09)], [(ax0, ay0 + 0.012, h - 0.045), (ax1 - 0.012, ay0 + 0.012, h - 0.045), (ax1 - 0.012, ay1, h - 0.010), (ax0, ay1, h - 0.010)],
            [(ax0, ay0 + 0.062, h), (ax1 - 0.062, ay0 + 0.062, h), (ax1 - 0.062, ay1 - 0.03, h + 0.030), (ax0, ay1 - 0.03, h + 0.030)]], "wall", top="roof", floor=False)
    # The base runs out to the right in a rounded mound, along the edge of the deck.
    b.bone = "slope"
    rows = []
    for share, z in ((1.0, 0.0), (0.985, 0.045), (0.90, 0.120), (0.70, 0.215), (0.45, 0.292), (0.20, 0.340), (0.0, 0.355)):
        rows.append([b.bm.verts.new((mix(p[0], q[0], share), mix(p[1], q[1], share), z)) for p, q in zip(SLOPE_TOP, SLOPE_FOOT)])
    for lo, hi in zip(rows, rows[1:]):
        for i in range(len(SLOPE_TOP) - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), "slope")
    for i, column in ((0, rows), (-1, rows[::-1])):
        b.face([b.bm.verts.new((*SLOPE_TOP[i], 0.0))] + [row[i] for row in column], "slope")
    # Masts: a thick lower part, a rod, a cross piece on the higher one.
    b.bone = "masts"
    x, y = -0.255, 1.83
    if damaged:
        first, rng = len(b.bm.verts), random.Random(3)
        b.tube([(x, y, high - 0.02), (x, y, 0.985)], [0.034, 0.032], 6, "mast", cap=True)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[first:]:
            v.co.z += rng.uniform(-0.035, 0.045) * (v.co.z > 0.9)
        # The upper piece has snapped off: it stands on the roof beside the stump and leans on it.
        foot, tip = np.array((x - 0.035, y - 0.095, high - 0.01)), np.array((x + 0.150, y + 0.020, 1.265))
        b.tube([foot, tip], [0.026, 0.023], 6, "mast", cap=True)
        b.box(mix(foot, tip, 0.80), (0.12, 0.05, 0.05), "mast", floor=True, taper=0.008)
    else:
        b.tube([(x, y, high - 0.02), (x, y, 1.05), (x, y, 1.055), (x, y, 1.53)], [0.034, 0.032, 0.026, 0.024], 6, "mast", cap=True)
        b.box((x, y, 1.29), (0.13, 0.055, 0.055), "mast", floor=True, taper=0.008)
    x, y = 0.055, 1.70
    if damaged:
        b.tube([(x, y, h - 0.02), (x, y, h + 0.14)], [0.028, 0.014], 6, "mast", cap=True)
    else:
        b.tube([(x, y, h - 0.02), (x, y, h + 0.17), (x, y, h + 0.175), (x, y, h + 0.40)], [0.030, 0.028, 0.024, 0.022], 6, "mast", cap=True)
    if damaged:
        broken_blocks(b)


def broken_blocks(b):
    """What lies behind the holes in tower and annex: a black room one step behind the shell, burnt beams, pieces of the roof."""
    b.bone = "block"
    x0, x1, y0, y1, high = TOWER
    k = 0.115
    b.prism([(x0 + k, y0 + k, FLOOR + 0.02), (x1 - k, y0 + k, FLOOR + 0.02), (x1 - k, y1 - k, FLOOR + 0.02), (x0 + k, y1 - k, FLOOR + 0.02)], [(x0 + k, y0 + k, high - 0.10), (x1 - k, y0 + k, high - 0.10), (x1 - k, y1 - k, high - 0.10), (x0 + k, y1 - k, high - 0.10)], "inside")
    b.beam((x1 - 0.36, y0 + 0.02, 0.665), (x1 - 0.045, y0 + 0.10, 0.625), 0.050, 0.055, "steel")
    b.beam((x1 - 0.10, y0 + 0.30, 0.690), (x1 - 0.075, y0 + 0.045, 0.500), 0.045, 0.045, "steel")
    ax0, ax1, ay0, ay1, h = ANNEX
    b.prism([(0.0, ay0 + 0.10, 0.05), (ax1 - 0.09, ay0 + 0.10, 0.05), (ax1 - 0.09, ay1 - 0.03, 0.05), (0.0, ay1 - 0.03, 0.05)], [(0.0, ay0 + 0.10, h - 0.095), (ax1 - 0.09, ay0 + 0.10, h - 0.095), (ax1 - 0.09, ay1 - 0.03, h - 0.075), (0.0, ay1 - 0.03, h - 0.075)], "inside")
    b.beam((ax1 - 0.30, ay0 + 0.27, h - 0.030), (ax1 - 0.030, ay0 + 0.30, h - 0.060), 0.050, 0.050, "steel")
    b.beam((ax1 - 0.035, ay0 + 0.13, h - 0.17), (ax1 - 0.025, ay0 + 0.42, h - 0.060), 0.040, 0.040, "steel")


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


def dish(b, damaged):
    """A deep bowl on a round foot that looks at the player's lower left and up."""
    b.bone = "dish"
    x, y, high = DISH[0], DISH[1], TOWER[4]
    b.lathe((x, y, 0), [(0.105, high - 0.02, "steel"), (0.100, high + 0.040, "steel"), (0.045, high + 0.050, "steel"), (0.042, high + 0.075, "steel"), (0.0, high + 0.080, "steel")], 12)
    with b.at(loc=DISH, rot=(0, 58, -78)):
        first = len(b.bm.faces)
        b.lathe((0, 0, 0), [(0.0, -0.100, "dish"), (0.075, -0.092, "dish"), (0.140, -0.050, "dish"), (0.182, 0.030, "dish"), (0.190, 0.048, "dish"), (0.168, 0.050, "bowl"), (0.122, -0.015, "bowl"), (0.060, -0.045, "bowl"), (0.0, -0.052, "bowl")], 20)
        if damaged:
            bite(b, first)
        if not damaged:
            b.tube([(0, 0, -0.06), (0, 0, 0.085)], [0.024, 0.020], 6, "dark", cap=True)
            b.lathe((0, 0, 0.080), [(0.034, 0.0, "dark"), (0.034, 0.03, "dark"), (0.0, 0.036, "dark")], 8)
        else:
            b.tube([(0, 0, -0.06), (0.012, 0, 0.02)], [0.024, 0.012], 6, "dark", cap=True)


def bite(b, first):
    """Breaks a jagged piece out of the rim of the dish, through both of its skins; the edge between them is closed with torn sheet."""
    import bmesh

    b.bm.faces.ensure_lookup_table()
    limit = {8: 0.15, 9: 0.09, 10: 0.10, 11: 0.05, 12: 0.09, 13: 0.10, 14: 0.15}
    gone = []
    for f in b.bm.faces[first:]:
        c = f.calc_center_median()
        k = int((math.degrees(math.atan2(c.y, c.x)) % 360) // 18)
        if k in limit and math.hypot(c.x, c.y) > limit[k]:
            gone.append(f)
    lost = set(gone)
    edges = [e for e in {e for f in gone for e in f.edges} if any(g not in lost for g in e.link_faces)]
    sides = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in edges if next(g for g in e.link_faces if g not in lost)[b.part] == b.ids["bowl"]]
    bmesh.ops.delete(b.bm, geom=gone, context="FACES")
    for p, q in sides:
        for one, two in ((p, q), (q, p)):
            b.face([b.bm.verts.new(v) for v in (one, two, (two.x, two.y, two.z - 0.035), (one.x, one.y, one.z - 0.035))], "torn")


def gangway(b, damaged):
    """Footbridge: one plate between two girders (the lattice is painted) with a plain rail on stout posts, on crooked legs."""
    b.bone = "walk"
    x, w = BRIDGE
    z, top = FLOOR - 0.012, FLOOR + 0.160
    e = w + 0.022
    # What is gone in the damaged one: a piece in the middle has come down.
    gone = (-0.06, 0.46)
    for y0, y1 in ((RAMP, gone[0]), (gone[1], END)) if damaged else ((RAMP, END),):
        far = y1 + (0.03 if y1 == END else 0)
        b.box((x, (y0 + y1) / 2, z), (2 * w + 0.02, y1 - y0, 0.032), "walk", floor=True)
        n = max(1, round((y1 - y0) / 0.85))
        for s in (-1, 1):
            b.beam((x + s * e, y0, z - 0.025), (x + s * e, far, z - 0.025), 0.040, GIRDER, "truss")
            b.beam((x + s * e, y0, top), (x + s * e, far, top), RAIL, RAIL, "rail")
            for k in range(n + (y1 < END)):  # the post at the terrace is the terrace's own
                b.box((x + s * e, mix(y0 + 0.025, y1 - 0.025, k / n), (z + top) / 2), (POST, POST, top - z), "rail")
    if damaged:
        # The fallen piece hangs with one end on what is left and lies on the ground with the other.
        a, c = (x, gone[0] - 0.05, z - 0.03), (x + 0.035, gone[1] - 0.11, 0.045)
        b.beam(a, c, 2 * w, 0.032, "walk")
        for s in (-1, 1):
            b.beam((a[0] + s * w, a[1], a[2] - 0.005), (c[0] + s * w, c[1] - 0.06 * (s > 0), c[2] + 0.005), 0.040, 0.070, "truss")
        b.beam((x - e, gone[0] - 0.01, top), (x - e - 0.05, gone[0] + 0.21, z - 0.06), RAIL, RAIL, "rail")
        b.beam((x + e, gone[1] + 0.01, top), (x + e + 0.015, gone[1] - 0.13, top - 0.05), RAIL, RAIL, "rail")
    # Steps from the ground.
    for s in (-1, 1):
        b.beam((x + s * e, START, 0.035), (x + s * e, RAMP + 0.02, z - 0.012), 0.040, 0.070, "truss")
        b.beam((x + s * e, START + 0.03, 0.185), (x + s * e, RAMP + 0.01, top), RAIL, RAIL, "rail")
        b.box((x + s * e, START + 0.045, 0.095), (POST, POST, 0.19), "rail")
    for k in range(6):
        t = (k + 0.5) / 6
        b.box((x, mix(START, RAMP, t), mix(0.03, z, t)), (2 * w + 0.02, 0.062, 0.026), "walk")
    # Legs under the outer girder that reach under the middle; the ring of the deck leaves no room on the other side.
    for y in (-0.62, -0.14, 0.56):
        b.box((x - e, y, 0.09), (0.055, 0.055, 0.18), "truss")
    for y in (-0.70, 0.98):
        b.box((x + e, y, 0.09), (0.050, 0.055, 0.18), "truss")
    # The rail goes on along the terrace; its open side in front of the door is only one step wide.
    b.bone = "block"
    for y in (1.14, 1.88):
        b.box((x - e, y, FLOOR + 0.075), (POST, POST, 0.17), "rail")
    b.beam((x - e, 1.10, top), (x - e, 1.90, top), RAIL, RAIL, "rail")
    line = [(x + e, 1.13), (-0.76, 1.13)]
    for q in line:
        b.box((*q, FLOOR + 0.075), (POST, POST, 0.17), "rail")
    for p, q in zip(line, line[1:]):
        b.beam((*p, top), (*q, top), RAIL, RAIL, "rail")


def tanks(b):
    for i, (x, y) in enumerate(TANKS):
        b.bone = f"tank {i}"
        r, h = 0.200, 0.54 + 0.03 * i
        waist = h - r - 0.11
        prof = [(0.175, 0.0, "dark"), (0.180, 0.030, "team"), (r + 0.005, 0.050, "team"), (r + 0.005, waist - 0.035, "team"), (r - 0.010, waist - 0.015, "band"), (r - 0.010, waist + 0.025, "band")]
        prof += [(r * math.cos(math.radians(a)), h - r + r * math.sin(math.radians(a)), "team") for a in (-31, -12, 10, 32, 53)]
        prof += [(0.075, h - 0.012, "team"), (0.075, h + 0.012, "team"), (0.055, h + 0.022, "team"), (0.0, h + 0.022, "team")]
        b.lathe((x, y, 0), prof, 24)
    b.bone = "ducts"
    # Three elbows out of the drum into the ground, with a collar at both ends.
    for a in (-92, -84, -76):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        b.tube([(q * c, q * s, z) for q, z in ((1.10, 0.115), (1.25, 0.165), (1.335, 0.155), (1.395, 0.105), (1.415, 0.0))], 0.052, 10, "pipe")
        b.tube([(q * c, q * s, z) for q, z in ((1.150, 0.132), (1.205, 0.150))], 0.068, 10, "band", cap=True)
        b.lathe((1.414 * c, 1.414 * s, 0), [(0.074, 0.0, "band"), (0.070, 0.045, "band"), (0.045, 0.050, "band")], 10)


def debris(b):
    """Broken pieces on the ground, below the places they came from."""
    rng = random.Random(4)
    for x, y, s, part in ((1.74, -1.10, 0.13, "skirt"), (1.60, -1.26, 0.07, "skirt"), (0.62, 0.99, 0.10, "wall"), (1.27, 1.12, 0.11, "wall"), (1.36, 1.30, 0.06, "roof"), (-1.02, 0.55, 0.08, "rail"), (-1.10, 0.36, 0.05, "rail")):
        base = [(s * 0.5 * k * math.cos(a), s * 0.5 * k * math.sin(a)) for a, k in ((math.tau * (i + 0.5 * rng.random()) / 5, 0.75 + 0.4 * rng.random()) for i in range(5))]
        z = 0.0
        b.prism([(x + u, y + v, z) for u, v in base], [(x + 0.6 * u, y + 0.6 * v, z + s * rng.uniform(0.3, 0.55)) for u, v in base], part)


def shape(b, variant):
    from kit import prune

    damaged = variant == "damaged"
    landing(b)
    skirt(b, damaged)
    tower(b, damaged)
    dish(b, damaged)
    gangway(b, damaged)
    tanks(b)
    if damaged:
        debris(b)
        x0, x1, y0, y1, high = TOWER
        for parts, at, r, way, seed, stretch in HOLES:
            hole(b, parts, at, r, way, seed, stretch=stretch)
        # Slivers of the skirt's low front edge that stick out into its gap.
        (x, y, _), r = SKIRT_HOLE
        for f in [f for f in b.bm.faces if f[b.part] in (b.ids["skirt"], b.ids["torn"]) and all(v.co.z < 0.022 and math.hypot(v.co.x - x, v.co.y - y) < 1.5 * r for v in f.verts)]:
            b.bm.faces.remove(f)
    b.bm.verts.ensure_lookup_table()
    prune(b, spare=lambda bone, part, n: part in ("deck", "team", "inside", "drum", "terrace"))


def arms():
    return ((1, 0), (0, 1), (-1, 0), (0, -1))


def lights(b, damaged):
    for row, r in enumerate(LAMPS):
        for k, (c, s) in enumerate(arms()):
            if damaged and k == 3 and row in (1, 2):
                continue
            b.glow((r * c, r * s, DECK + 0.004), (0, 0, 1), 0.23, 0.21, row, up=(0, 1, 0))


def buildup():
    """The deck grows out of the ground, the skirt slides out, tower and tanks follow, the bridge grows from the ground to
    the terrace, the ring closes last."""
    x, y = (TOWER[0] + TOWER[1]) / 2, (TOWER[2] + TOWER[3]) / 2
    table = {"deck": Bone((0, 0, 0), lambda f: ((0, 0, -0.17 * (1 - ramp(f, 3, 5.5))), 0, (mix(0.15, 1, ramp(f, 0.2, 3)),) * 2 + (1,))),
             "ring": Bone((0, 0, 0), lambda f: ((0, 0, -30.0 if f < 6 else -0.10 * (1 - ramp(f, 15, 18.5))), 0, (mix(0.965, 1, ramp(f, 15, 16)),) * 2 + (1,))),
             "skirt": Bone((0, 0, 0), lambda f: ((0, 0, -30.0 if f < 7 else 0.0), 0, (mix(0.62, 1, ramp(f, 7, 10)),) * 2 + (mix(0.30, 1, ramp(f, 9.6, 11)),))),  # flat, or it cuts through the deck
             "block": Bone((x, y, 0), late(0.90, 9.5, 14)), "slope": Bone((0, 0, 0), late(0.38, 12.5, 16)), "masts": Bone((x, y, 0), late(1.50, 11, 15.5)),
             "dish": Bone((*DISH[:2], 0.85), lambda f: ((0, 0, -30.0 if f < 14.5 else -0.45 * (1 - ramp(f, 14.5, 18))), 0, (1, 1, 1))),
             "walk": Bone((BRIDGE[0], START, 0), lambda f: ((0, 0, -30.0 if f < 11 else -0.44 * (1 - ramp(f, 11, 14))), 0, (1, mix(0.20, 1, ramp(f, 12, 18)), 1))),
             "ducts": Bone((0.1, -1.4, 0), late(0.32, 11, 13.5))}
    for i, (x, y) in enumerate(TANKS):
        table[f"tank {i}"] = Bone((x, y, 0), lambda f, i=i: ((0, 0, -30.0 if f < 11 else -0.30 * (1 - ramp(f, 11, 15.5 + i * 0.5))), 0, (mix(0.45, 1, ramp(f, 11, 16 + i * 0.5)),) * 3))
    return 20, table


# ---- paint ---------------------------------------------------------------------------------------------------

def lattice(along, up, high, pitch=0.13, bar=0.022, rim=0.018):
    """Crossed bars between two rims: 1 on the bars, 0 on the black behind them. along, up: metres; high: height of the band."""
    from paint_lib import step

    k = pitch / high
    slope = math.hypot(1, k)
    off = lambda q: np.abs((q / pitch + 0.5) % 1 - 0.5) * pitch / slope  # noqa: E731
    d = np.minimum(off(along + up * k * 0.5), off(along - up * k * 0.5))
    return np.maximum(step(bar / 2 + 0.005, bar / 2 - 0.005, d), np.maximum(step(rim + 0.005, rim - 0.005, up), step(high - rim - 0.005, high - rim + 0.005, up)))


def nod_wall(t, sel, tone=0.0, ground=0.0, seed=0, spots=1.0):
    """Pale cast walls of Nod's towers, neutral grey as in the sprites: clouds, rain that has run down from the edges, ochre dust at the foot,
    fine pores. tone: L up or down; spots: how much of the round stains. Before finish(). In the game with tone 0: lit L 66, roofs L 62, shaded L 38, C 2 to 4."""
    import materials as m
    from materials_nod import nod_slab
    from paint_lib import noise, step

    p, up = t.p[sel], np.abs(t.n[sel, 2])
    far = np.full(int(sel.sum()), 9.0)
    nod_slab(t, sel, far, far, stains=0.0)
    m.retint(t, sel, to=(90, 1.6))
    side = step(0.7, 0.4, up)
    m.darken(t, sel, -tone + 9 * (noise(p, 1.5, 4, 401 + seed) - 0.5) + 10 * (noise(p, 26, 3, 402 + seed) - 0.5))
    lane = noise(p, (13, 13, 1.1), 3, 403 + seed)
    m.darken(t, sel, side * (9 * step(0.52, 0.70, lane) - 5 * step(0.44, 0.34, lane)))
    m.smudge(t, sel, "stain", 0.24 * spots * step(0.54, 0.70, noise(p, (4.2, 4.2, 1.6), 4, 404 + seed)))
    m.smudge(t, sel, "soot", 0.28 * spots * step(0.55, 0.70, noise(p, (6.5, 6.5, 1.8), 4, 405 + seed)))
    low = p[:, 2] - ground + 0.10 * (noise(p, 9, 3, 406 + seed) - 0.5)
    m.smudge(t, sel, "mud", 0.45 * side * step(0.12, 0.0, low))
    m.darken(t, sel, 9 * step(0.62, 0.70, noise(p, 34, 2, 407 + seed)) * step(0.50, 0.62, noise(p, 3.0, 2, 408 + seed)))
    t.metal[sel], t.rough[sel] = 0.0, 0.74 + 0.16 * (noise(p, 4, 3, 409 + seed) - 0.5)


def paint_deck(t):
    """Landing deck: dark sheet, wiped by the rotor wash in broad soft streaks, oil where the machines stand, a thin worn cross with its lamps."""
    import materials as m
    from materials_nod import nod_black, nod_steel
    from paint_lib import mix as blend
    from paint_lib import noise, rgb, step

    x, y, z = t.p.T
    floor = t["deck"] & (z < DECK + 0.02)
    p, r = t.p[floor], np.hypot(x[floor], y[floor])
    m.coat(t, floor, "machinery", -1.0, 3)
    m.retint(t, floor, to=(80, 0.8))
    # Streaks across the deck, and a fan towards the player.
    sweep = noise(np.stack([x[floor] * 2.6 + 0.25 * noise(p, 1.5, 2, 420), y[floor] * 0.55, z[floor] * 0], 1).astype(np.float32), 1.0, 4, 421)
    turn = np.degrees(np.arctan2(y[floor], x[floor]))
    fan = noise(np.stack([turn * 0.055, r * 0.35, r * 0], 1).astype(np.float32), 1.0, 3, 422) * step(0.35, 0.75, r)
    m.darken(t, floor, -7 * step(0.44, 0.68, sweep) + 6 * step(0.52, 0.32, sweep) - 9 * step(0.40, 0.66, fan) + 7 * (noise(p, 30, 3, 423) - 0.5))
    m.smudge(t, floor, "gdi_olive", 0.26 * step(0.60, 0.72, noise(p, (2.6, 1.1, 1), 4, 424)))
    m.smudge(t, floor, "gap", 0.55 * step(0.62, 0.72, noise(p, 2.9, 4, 425)) * step(0.85, 0.5, r))
    m.darken(t, floor, 6 * step(RADIUS - 0.10, RADIUS - 0.01, r + 0.05 * (noise(p, 7, 3, 426) - 0.5)))
    t.rough[floor], t.metal[floor], t.ao[floor] = 0.78 + 0.16 * (noise(p, 3, 3, 427) - 0.5), 0.0, 0.80
    a, c = np.maximum(np.abs(p[:, 0]), np.abs(p[:, 1])), np.minimum(np.abs(p[:, 0]), np.abs(p[:, 1]))
    worn = 0.45 + 0.55 * step(0.36, 0.52, noise(p, 9, 4, 45))
    arm = step(0.026, 0.018, c) * step(0.235, 0.245, a) * step(0.985, 0.975, a)
    t.col[floor] = blend(t.col[floor], rgb(168, 168, 164), 0.80 * arm * worn)
    for d in LAMPS:
        far = np.hypot(a - d, c)
        bed, lens = step(0.050, 0.044, far), step(0.034, 0.029, far)
        t.col[floor] = blend(blend(t.col[floor], rgb(20, 20, 22), bed), rgb(120, 122, 134), lens)
        t.glow[floor] = blend(t.glow[floor], rgb(26, 27, 36), lens)
        t.rough[floor] = blend(t.rough[floor], np.float32(0.3), lens)
        t.h[floor] += 0.006 * bed
    s = (t["deck"] & (z >= DECK + 0.02)) | t["drum"]
    nod_steel(t, s, "machinery", -4)
    nod_black(t, t["deck"] & (z >= DECK + 0.02), 0.5)


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, nod_black, nod_grille, nod_slab, nod_steel, unround
    from paint_lib import mix as blend
    from paint_lib import noise, rgb, step

    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p.T
    r = np.hypot(x, y)
    unround(t)
    x0, x1, y0, y1, high = TOWER
    ax0, ax1, ay0, ay1, h = ANNEX
    # ---- skirt: the pale slope, neutral, with olive and ochre stains; nothing on it
    s = t["skirt"]
    turn = np.degrees(np.arctan2(y[s], x[s]))
    rim = np.interp(turn, *SKIRT) - r[s]
    t.edge[s] = 0
    nod_slab(t, s, rim, np.maximum(r[s] - OUTER, 0) + 0.10, stains=0.0)
    m.retint(t, s, to=(92, 3.5))
    along = np.stack([turn * 0.075, r[s] * 0.8, turn * 0], 1).astype(np.float32)
    m.darken(t, s, 3 + 9 * (noise(along, 1.0, 4, 47) - 0.5) + 7 * (noise(p[s], 2.4, 4, 48) - 0.5))
    m.smudge(t, s, "gdi_olive", 0.30 * step(0.54, 0.68, noise(along, 1.7, 4, 49)))
    m.smudge(t, s, "stain", 0.60 * step(0.15, 0.02, rim + 0.16 * (noise(p[s], 5, 4, 50) - 0.5)))
    # ---- mound: the same cast stone, old and nearly black with soot
    s = t["slope"]
    nod_wall(t, s, -36, seed=20, spots=0.35)
    turn = np.degrees(np.arctan2(y[s] - 1.50, x[s] - 0.30))
    m.darken(t, s, 9 * (noise(np.stack([turn * 0.085, z[s] * 1.2, turn * 0], 1).astype(np.float32), 1.0, 3, 52) - 0.5))
    # ---- tower
    s = t["roof"]  # no black print of the dish and the masts on the roof: the buildup shows it before they stand there
    t.ao[s] = np.maximum(t.ao[s], 0.80)
    s = t["wall roof"]
    nod_wall(t, s, 3)
    s = t["terrace"]
    nod_wall(t, s, -20, FLOOR - 1, seed=9)
    # Sunny fronts as pale as the original draws them, the shaded sides darker: measured in the game.
    s = t["wall"]
    front, right = step(0.55, 0.85, -n[s, 1]), step(0.55, 0.85, n[s, 0])
    m.darken(t, s, -(43 - 2 * (x[s] > -0.05)) * front + 8 * right)
    t.ao[s] = np.maximum(t.ao[s], 0.90 * front)
    up = t["roof"]
    joint = np.where(x[up] < x1, np.abs(x[up] - (x0 + 0.20)), np.abs(y[up] - 1.56))
    m.seam(t, up, np.where(z[up] > 0.6, joint, 9), "flap")
    s = t["roof"] & (z > 0.6)
    nod_grille(t, s, x[s] - (x0 + 0.10), y[s] - 1.55, long=0.055, wide=0.15)
    # Louvre in the shaded side of the annex.
    s = t["wall"] & (n[:, 0] > 0.8) & (x > 0.2) & (z > 0.14)
    m.vent(t, s, y[s], z[s], (1.36, 1.64, 0.20, 0.35))
    nod_steel(t, t["steel"], "steel_dark", -8)
    nod_steel(t, t["dark"], "machinery", -8)
    m.coat(t, t["glass"], "glass", -4)
    # ---- masts and dish: pale lilac metal, the only cool colour here
    s = t["mast"]
    m.coat(t, s, "steel", -8)
    m.retint(t, s, to=(290, 7))
    t.metal[s], t.rough[s] = 0.2, 0.5
    for name, tone in (("dish", -6), ("bowl", 6)):
        s = t[name]
        m.coat(t, s, "steel_light", tone)
        m.retint(t, s, to=(288, 6))
        t.metal[s], t.rough[s] = 0.1, 0.45
        m.smudge(t, s, "soot", 0.35 * step(0.52, 0.70, noise(p[s], 9, 4, 48)))
        t.ao[s] = np.maximum(t.ao[s], 0.7)
    # ---- footbridge: dark steel with rust, the lattice and the grating are paint
    nod_steel(t, t["truss"], "nod_dark", -4)
    nod_steel(t, t["rail"], "nod_dark", 3)
    nod_steel(t, t["walk"], "nod_dark", 0)
    s = t["truss rail walk"]
    m.smudge(t, s, "rust", 0.85 * step(0.52, 0.62, 0.7 * noise(p[s], 5.5, 4, 49) + 0.3 * noise(p[s], 26, 2, 53)))
    nod_steel(t, t["band"], "nod_panel", 6)
    nod_steel(t, t["pipe"], "nod_panel", -6)
    m.finish(t, ~t["deck skirt team glass inside torn light dish bowl mast"])
    t.metal[t["steel dark band pipe rail truss walk"]] = 0.25
    s = t["truss"] & (np.abs(n[:, 0]) > 0.8) & (z > 0.10) & (y > RAMP + 0.02)
    low = FLOOR - 0.037 - GIRDER / 2
    gap = 1 - lattice(y[s], z[s] - low, GIRDER)
    nod_black(t, s, 0.95 * gap * step(low + 0.01, low + 0.02, z[s]))
    # Fine grating between plain borders, darker in the middle where boots pass.
    s = t["walk"] & (n[:, 2] > 0.7) & (y > RAMP)
    v = (y[s] - RAMP) % 0.455
    field = step(0.026, 0.036, v) * step(0.429, 0.419, v) * step(0.122, 0.112, np.abs(x[s] - BRIDGE[0]))
    slit = step(0.30, 0.42, np.abs((v / 0.044) % 1 - 0.5) * 2 - 0.12)
    nod_black(t, s, 0.62 * field * slit)
    paint_deck(t)
    # ---- the owner's colour: ring and tanks
    s = t["team"]
    ring = s & (r > 1.0) & (r < 1.20) & (z > 0.05)
    ball = s & ~ring
    calm_red(t, ring, 18, ((0.80, -0.86, 0.19, 0.16),), seed=3)
    calm_red(t, ball, 19, (), seed=5, low=z[ball], cloud=5)
    m.darken(t, ball, 10 * step(0.24, 0.10, z[ball]) - 9 * step(0.40, 0.56, z[ball]))
    k = np.argmin([np.hypot(x[ball] - a, y[ball] - c) for a, c in TANKS], axis=0)
    turn = np.arctan2(y[ball] - np.array(TANKS)[k, 1], x[ball] - np.array(TANKS)[k, 0])
    run = np.stack([np.cos(turn) * 1.6, np.sin(turn) * 1.6, z[ball] * 0.8 + 3 * k], 1).astype(np.float32)
    m.darken(t, ball, 13 * step(0.50, 0.66, noise(run, 1.6, 3, 430)) * step(0.52, 0.40, z[ball]))
    nod_black(t, t["glass"], 0.25)
    s = t["inside"]
    m.coat(t, s, "machinery", -17)
    m.darken(t, s, 16 * (noise(p[s], 10, 4, 336) - 0.5) + 6 * step(0.35, 0.6, z[s]))
    t.metal[s], t.rough[s], t.ao[s] = 0, 0.95, 0.35
    if damaged:
        ruined(t)


def ruined(t):
    """Soot round the holes, breaks that run out of them; the rest stays as it was."""
    import materials as m
    from materials_nod import crack_lines
    from paint_lib import mix as blend
    from paint_lib import noise, rgb, step
    from scipy.spatial import cKDTree

    p = t.p
    x, y, z = p.T
    s = t["inside"] & (z < 0.03)  # earth and ash under the skirt
    m.coat(t, s, "mud", -26)
    m.darken(t, s, 14 * (noise(p[s], 14, 4, 339) - 0.5))
    t.metal[s], t.rough[s], t.ao[s] = 0, 0.95, 0.6
    s = t["steel"]
    m.darken(t, s, -14)
    m.smudge(t, s, "rust", 0.5 * step(0.48, 0.60, noise(p[s], 9, 3, 338)))
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    s = t["torn"]
    m.coat(t, s, "machinery", 12)
    stone = s & (np.linalg.norm(p - np.array(DISH), axis=1) > 0.25)
    m.coat(t, stone, "concrete", -22)
    m.darken(t, s, 16 * (noise(p[s], 19, 4, 340) - 0.5))
    m.smudge(t, s, "rust", 0.25 * step(0.52, 0.64, noise(p[s], 7, 4, 9)))
    t.metal[s], t.rough[s] = 0.1, 0.85
    whole = t["wall roof skirt dish bowl slope glass"]
    d, _ = cKDTree(p[s & (z > 0.05)][::4]).query(p[whole], distance_upper_bound=0.6, workers=8)
    m.wounds(t, whole, np.minimum(d, 9) * 3.2 + 0.045)  # soot only within 10 cm
    s = t["skirt"]
    rough = 0.05 * np.stack([noise(p[s], 9, 3, 36 + i) - 0.5 for i in range(2)], 1)
    mask = np.zeros(len(z), np.float32)
    mask[s] = crack_lines(p[s][:, :2] + rough, CRACKS, 0.028)
    s = t["wall roof"] & (z > 0.3)
    q = np.where(np.abs(t.n[s, 2:3]) > 0.7, p[s][:, :2], np.stack([x[s] + y[s], z[s] + 5], 1)) + 0.04 * np.stack([noise(p[s], 11, 3, 38 + i) - 0.5 for i in range(2)], 1)
    mask[s] = crack_lines(q, WALL_CRACKS, 0.020)
    m.cracks(t, slice(None), mask)
    dead = t["deck"] & (np.hypot(x, y + (LAMPS[1] + LAMPS[2]) / 2) < 0.15)
    t.glow[dead] = 0
    # The two lamps that are out are smashed.
    spot = step(0.17, 0.05, np.hypot(x, y + 0.67) + 0.10 * (noise(p, 9, 3, 60) - 0.5)) * t["deck"]
    t.col[:] = blend(t.col, rgb(16, 15, 15), 0.75 * spot)
