"""Tiberium Refinery of GDI, 4x3 cells: an own design for this side. Its layout follows Westwood's concept art, a few
ideas come from the building of the mod Rewire, others from the original sprite.

On a round body lie separate thick roof plates with dark gaps, two pairs of fans and a hatch of four metal panels; below
them runs a ring in the owner's colour. A wing with a level top, curved like a blade, stands on either side of the bay, which is open towards +X between two
leaning legs of rusty steel. Behind the drum two level bands run together in a pointed arch, as in the concept art: a
broad crescent on the left and a narrow one on the right, with a wedge-shaped pit for the tanks between them and the pair of
chimneys at the point. Two ball tanks stand on a ribbed platform outside the right band. The harvester docks where it does at Nod's refinery
(nod_refinery.py): its tail at x = 1.5, on the axis y = 0."""
import math

import gdi_harvester as harvester
import grabber
from buildup_poses import Bone, disc, late, mix, ramp
from gdi_component_tower import arc
from gdi_construction_yard import coat, groove, holed, prune, ragged, solid

SAND = {"sand1": (184, 151, 78), "sand2": (163, 132, 69), "sand3": (140, 112, 59), "sand4": (88, 79, 62), "brown": (76, 60, 40)}
SANDS = ["sand1", "sand2", "sand3", "sand4"]

NAME = "gdi_refinery"
FOLDER, ART = "structures/gdi", "structures/gdi/refinery_art.tres"
SIZE = {"": 2048, "damaged": 2048, "flame": 256, "container": 512, "container_damaged": 512}
VARIANTS = ("", "damaged", "flame", "container", "container_damaged")
PARTS = SANDS + ["brown", "skirt", "joint", "rust", "floor", "team", "frame", "steel", "tank", "copper", "cap", "hatch", "dark", "black", "bay", "pad", "strip", "bowl", "lamp", "inner", "torn", "flame"]
PARTS += [name for name in grabber.PARTS + harvester.PARTS if name not in PARTS]  # for the grabber and the container
BEVEL = 0.012
SHARP = 30.0
# The two lamps beside the bay flash together, 17 frames of two ticks.
CHASE = {"seconds": 34 / 15, "steps": 13, "row_delay": 0, "warm": (1.0, 0.92, 0.75), "pale": (1.0, 0.96, 0.85), "flare": (0.85, 0.80, 0.70), "deep": (0.55, 0.52, 0.45)}

MIDDLE, TOP, UNDER = (-0.65, 0.0), 1.62, 1.30  # the round roof
HATCH = (-1.40, 0.12, 0.72)  # from, to, half its width
FANS = [(x, y) for y in (-1.13, 1.13) for x in (-1.02, -0.26)]
CHIMNEY, SECOND, STACK = (-3.36, 0.50), (-3.26, 0.90), 2.78
TANK, SMALL = (-2.72, 0.27), (-1.92, 0.28)  # both stand upright in the pit
BALLS = ((-1.76, 2.04), (-0.36, 2.44))
BALL = (0.50, 1.24)  # radius, height of the middle
LEG = ((1.54, 1.46, 0.0), (1.08, 0.70, 1.42))  # one leg of the doorway, from foot to top
LAMPS = [(1.48, -0.67, 1.13), (1.48, 0.67, 1.13)]
PAD = [(0.60, -2.86), (1.02, -2.97), (2.35, -2.97), (3.97, -1.28), (3.93, 1.10), (3.64, 1.86), (2.47, 2.70), (1.75, 2.87), (0.70, 2.20), (-0.60, 0.95), (-0.60, -0.95), (0.0, -2.20)]
RAMP = [(2.84, -1.64), (2.84, 1.64), (1.74, 1.64), (1.74, -1.64)]  # the striped field lies in front of the doorway
FLOOR = [(1.70, -0.98), (1.70, 0.98), (-0.90, 1.06), (-0.90, -1.06)]

GRAB = grabber.Grabber(rail=0.90, inner=-0.82, outer=1.06, ceiling=UNDER, park=1.02, way=grabber.HIGH)

# Two wings with a level top. Seen from above each is a blade: "outer" bulges out, "inner" is hollow (start, pull and end of
# either curve), and a short straight edge cuts off the tip. The first joints end at the drum ("root": their directions).
# armour: (side, from joint, to joint, low, high, thickness, part), heights in shares of the wall.
LEVEL = 0.90
NEAR = {"bone": "near", "root": (225, 250, 275), "outer": ((-1.95, -1.20), (-1.40, -2.62), (0.58, -2.90)), "inner": ((0.12, -1.48), (0.00, -2.26), (0.67, -2.65)), "plates": (0, 2, 5, 7),
        "armour": (("outer", 0, 2, 0.17, 0.84, 0.050, "sand2"), ("outer", 2, 4, 0.17, 0.52, 0.060, "sand4"), ("outer", 2, 4, 0.54, 0.84, 0.030, "skirt"), ("outer", 4, 6, 0.17, 0.84, 0.045, "sand1"), ("outer", 6, 7, 0.17, 0.84, 0.030, "sand4"),
                   ("inner", 3, 5, 0.17, 0.84, 0.045, "sand4"), ("inner", 5, 7, 0.17, 0.50, 0.060, "brown"), ("inner", 5, 7, 0.52, 0.84, 0.030, "sand2"))}
FAR = {"bone": "far", "root": (60, 50), "outer": ((0.20, 1.58), (0.60, 2.64), (1.74, 2.84)), "inner": ((0.86, 1.08), (1.10, 2.08), (1.89, 2.62)), "plates": (0, 2, 4, 6),
       "armour": (("outer", 0, 3, 0.17, 0.84, 0.050, "sand2"), ("outer", 3, 6, 0.17, 0.52, 0.060, "sand4"), ("outer", 3, 6, 0.54, 0.84, 0.030, "skirt"),
                  ("inner", 2, 4, 0.17, 0.84, 0.045, "sand4"), ("inner", 4, 6, 0.17, 0.50, 0.060, "brown"), ("inner", 4, 6, 0.52, 0.84, 0.030, "sand2"))}


def curve(a, c, e, n):
    """n + 1 points from a to e on a curve that is pulled towards c."""
    return [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, c, e)) for t in (i / n for i in range(n + 1))]


# The arch behind the drum: two more level plateaus, higher than the wings, given joint by joint. A number stands for a point
# inside the drum in that direction. "seen": first and last joint of either side that is not inside the drum.
BACK = 1.26
LEFT = {"bone": "shell", "level": BACK, "lines": ([256] + curve((-1.65, -1.74), (-3.03, -1.38), (-3.80, -0.02), 7), [240, 222, 206] + curve((-2.26, -0.68), (-2.76, -0.33), (-3.35, 0.14), 4) + [(-3.86, 0.14)]), "root": (0, 0, 0),
        "plates": (0, 3, 6, 8), "armour": (("outer", 1, 3, 0.13, 0.86, 0.045, "sand2"), ("outer", 3, 5, 0.13, 0.48, 0.060, "sand4"), ("outer", 3, 5, 0.50, 0.86, 0.030, "skirt"), ("outer", 5, 8, 0.13, 0.86, 0.045, "sand3"))}
RIGHT = {"bone": "shell", "level": BACK, "lines": ([(-3.62, 0.18), (-3.47, 0.58), (-3.28, 1.235), (-3.00, 1.17), (-2.74, 1.11), (-2.50, 1.13), (-2.17, 1.27), (-1.86, 1.47), 120],
                                                   [(-3.38, 0.18), (-3.28, 0.53), (-3.10, 0.98), (-2.88, 0.90), (-2.64, 0.82), (-2.40, 0.82), 148, 138, 126]), "seen": ((0, 8), (0, 6)),
         "plates": (0, 2, 5, 8), "armour": (("outer", 2, 4, 0.13, 0.86, 0.040, "sand4"), ("outer", 4, 7, 0.13, 0.86, 0.040, "sand2"))}
# The platform of the ball tanks, a third arc from the point to the far wing.
DECK = [(-3.26, 1.10)] + curve((-3.20, 1.42), (-2.50, 2.72), (-0.70, 2.90), 6) + [(0.10, 2.92), (0.85, 2.86), (1.45, 2.78), (0.55, 2.00), (0.10, 1.50), (-1.50, 1.20), (-2.30, 1.00), (-2.80, 1.00)]
PIPE_ENDS, TORN = ((-2.72, -0.76), (-3.36, -0.28)), 2  # of the pipe on the left band; joint of that band at which its wall is broken
EDGE = 0.10  # width of the coloured edge on top
BADGE = (-0.35, -2.16, 0.50, -16)  # emblem on the near wing: place, size and turn


# --- Plates.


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


def spot(degrees, r, z=0.0):
    a = math.radians(degrees)
    return MIDDLE[0] + r * math.cos(a), MIDDLE[1] + r * math.sin(a), z


def clip(poly, other):
    """What two convex outlines (counter-clockwise) have in common."""
    out = list(poly)
    for i, a in enumerate(other):
        c = other[(i + 1) % len(other)]
        far = [(c[0] - a[0]) * (p[1] - a[1]) - (c[1] - a[1]) * (p[0] - a[0]) for p in out]
        new = []
        for j, p in enumerate(out):
            q, sp, sq = out[(j + 1) % len(out)], far[j], far[(j + 1) % len(out)]
            if sp >= 0:
                new.append(p)
            if sp * sq < 0:
                k = sp / (sp - sq)
                new.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
        out = new
    return out


def shrink(line, d):
    """The outline moved inwards by d."""
    out = []
    for i in range(len(line)):
        (x0, y0), (x, y), (x1, y1) = line[i - 1], line[i], line[(i + 1) % len(line)]
        a, c = math.hypot(x - x0, y - y0), math.hypot(x1 - x, y1 - y)
        nx, ny = -(y - y0) / a - (y1 - y) / c, (x - x0) / a + (x1 - x) / c
        k = min(1.6, 2 / max(nx * nx + ny * ny, 1e-6))
        out.append((x + nx * k * d, y + ny * k * d))
    return out


def flat(b, outline, z, up, part, cut=0.014):
    """Plate with a chamfered rim that lies on a level surface."""
    patch(b, [(x, y, z - 0.01) for x, y in outline], [(x, y, z + up) for x, y in shrink(outline, cut)], (0, 0, 1), part)


def block(b, outline, z0, z1, part, cap=True):
    with solid(b):
        b.loft([[(x, y, z) for x, y in outline] for z in (z0, z1)], part, cap=cap)


def blade(wing):
    """The points of a wing at its joints, from the root to the tip: along the outer and along the inner side."""
    if "lines" in wing:
        return tuple([q if isinstance(q, tuple) else spot(q, 1.62)[:2] for q in side] for side in wing["lines"])
    root = [spot(a, 1.60)[:2] for a in wing["root"]]
    outer = curve(*wing["outer"], wing["plates"][-1])
    return outer, root + curve(*wing["inner"], len(outer) - 1 - len(root))


def bank():
    """The two edges of the pit, each with the inner side on the right hand."""
    return blade(LEFT)[1][7:2:-1], blade(RIGHT)[1][:7]


def beads():
    """The small lamps on the slopes of the pit."""
    out = []
    for line in bank():
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            d = math.hypot(x1 - x0, y1 - y0)
            n = max(1, round(d / 0.21))
            for i in range(n):
                k = (i + 0.5) / n
                x, y = mix(x0, x1, k) + 0.10 * (y1 - y0) / d, mix(y0, y1, k) - 0.10 * (x1 - x0) / d
                if math.hypot(x - MIDDLE[0], y - MIDDLE[1]) > 1.92:
                    out.append((x, y, BACK - 0.32))
    return out


def inside(line, x, y):
    """Whether a place lies in an outline of any shape."""
    hit = False
    for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            hit = not hit
    return hit


def round_(line):
    """The same outline, counter-clockwise."""
    return line if sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(line, line[1:] + line[:1])) > 0 else line[::-1]


def follow(b, line, profile, part):
    """Bar along a line of (x, y, z) with sharp corners; profile: closed outline of (outwards, up). Outwards is on the
    right hand when walking along the line."""
    rows = []
    for i, (x, y, z) in enumerate(line):
        ways = []
        for p, q in ([(line[i - 1], line[i])] if i else []) + ([(line[i], line[i + 1])] if i + 1 < len(line) else []):
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            ways.append(((q[1] - p[1]) / d, -(q[0] - p[0]) / d))
        nx, ny = sum(w[0] for w in ways), sum(w[1] for w in ways)
        k = len(ways) / (nx * nx + ny * ny)
        rows.append([(x + nx * k * o, y + ny * k * o, z + u) for o, u in profile])
    with solid(b):
        b.loft(rows, part)


def breach(b, corners):
    """Swaps the wall with these corners for one with a ragged hole."""
    import bmesh
    from mathutils import Vector

    p, q, r, s = (Vector(c) for c in corners)
    mid, way = (p + q + r + s) / 4, (q - p).cross(s - p).normalized()
    b.bm.normal_update()
    bmesh.ops.delete(b.bm, geom=[f for f in b.bm.faces if (f.calc_center_median() - mid).length < 0.01 and f.normal.dot(way) > 0.95], context="FACES")
    holed(b, lambda u, v, w: tuple((p + (q - p) * u) * (1 - v) + (s + (r - s) * u) * v + way * w), [(0, 0), (1, 0), (1, 1), (0, 1)], ragged(0.07, 0.95, 0.30, 0.97, 8, 5, 0.30), "sand3", 0.05, 0.34)


def wing_(b, wing, wound=None):
    """A wing with straight walls and hard edges: a level top of a few plates, a coloured edge along the curve and round the
    cut-off tip. wound: joint at which the broken piece of the outer wall begins, the broken plate on top and the hole in it."""
    broken, hurt, hole = wound or (None, None, None)
    level = wing.get("level", LEVEL)
    b.bone = wing["bone"]
    outer, inner = blade(wing)
    n, first = len(outer) - 1, len(wing.get("root", ()))
    line = outer + inner[::-1]
    turned = round_(line) != line
    way = lambda q: q[::-1] if turned else q  # noqa: E731
    foot = shrink(way(line), -0.05)
    with solid(b):
        b.loft([[(x, y, 0.02) for x, y in foot], [(x, y, level - 0.03) for x, y in way(line)]], "sand3", cap=hole is None)
    side = lambda which, q: q if (which == "outer") != turned else q[::-1]  # noqa: E731
    if "seen" in wing:
        (o0, o1), (i0, i1) = wing["seen"]
        edges = [side("outer", outer[o0:o1 + 1]), side("inner", inner[i0:i1 + 1])]
    else:
        edges = [way(outer + inner[:first - 1:-1])]  # begins and ends in the body
    rails = [[(x, y, level) for x, y in q] for q in edges]
    if wound:
        k = broken if not turned else len(line) - 2 - broken
        top = way(line)
        breach(b, [(*foot[k], 0.02), (*foot[k + 1], 0.02), (*top[k + 1], level - 0.03), (*top[k], level - 0.03)])
        k = broken if not turned else len(rails[0]) - 2 - broken
        p, q = ([mix(c, d, u) for c, d in zip(rails[0][k], rails[0][k + 1])] for u in (0.10, 0.86))
        rails = [rails[0][:k + 1] + [p], [q] + rails[0][k + 1:]]
    for piece in rails:
        follow(b, piece, [(-EDGE, -0.05), (-EDGE, 0.045), (0.022, 0.045), (0.040, 0.025), (0.046, -0.105), (0.0, -0.105)], "team")
    for q in edges:
        follow(b, [(x, y, 0.0) for x, y in q], [(0.02, 0.02), (0.085, 0.02), (0.085, 0.12), (0.05, 0.15), (0.02, 0.15)], "frame")
    # Plates; the joints between them run across the wing. The one at the root is a thick slab.
    rim = way(shrink(way(line), EDGE + 0.012))
    rows = rim[:n + 1], rim[:n:-1]
    for i, (k0, k1) in enumerate(zip(wing["plates"], wing["plates"][1:])):
        sides = [row[k0:k1 + 1] for row in rows]
        for row in sides:
            if k0:
                row[0] = tuple(mix(c, d, 0.03) for c, d in zip(row[0], row[1]))
            if k1 < n:
                row[-1] = tuple(mix(c, d, 0.03) for c, d in zip(row[-1], row[-2]))
        plate, part, up = round_(sides[0] + sides[1][::-1]), ("sand2", "sand1", "sand2")[i], (0.070, 0.025, 0.045)[i]
        if hole and i == hurt:
            holed(b, lambda u, v, h: (u, v, level + 0.025 + h), plate, hole, part, 0.05, 0.42)
        else:
            patch(b, [(x, y, level - 0.04) for x, y in plate], [(x, y, level + up) for x, y in shrink(plate, 0.018)], (0, 0, 1), part)
    # Armour on the walls: plates that follow the curve, of uneven depth.
    lean = lambda z: 0.05 * (1 - z / level)  # noqa: E731
    for which, k0, k1, v0, v1, up, part in wing["armour"]:
        if wound and which == "outer" and k0 <= broken < k1:
            k0 = broken + 1  # what is left of it
            if k0 == k1:
                continue
        q = side(which, (outer if which == "outer" else inner)[k0:k1 + 1])
        z0, z1 = v0 * level, v1 * level
        follow(b, [(x, y, 0) for x, y in q], [(lean(z0) - 0.02, z0), (lean(z1) - 0.02, z1), (lean(z1) + up, z1 - 0.012), (lean(z0) + up, z0 + 0.012)], part)
    if "lines" in wing:
        return
    # The tip is cut off straight: a dark face with three ribs.
    p, q = (outer[-1], inner[-1]) if not turned else (inner[-1], outer[-1])
    at = lambda k: (mix(p[0], q[0], k), mix(p[1], q[1], k), 0)  # noqa: E731
    for k0, k1, up, part in ((0.03, 0.97, 0.020, "dark"), (0.10, 0.28, 0.050, "steel"), (0.41, 0.59, 0.050, "steel"), (0.72, 0.90, 0.050, "steel")):
        follow(b, [at(k0), at(k1)], [(0.0, 0.18), (0.0, 0.76), (lean(0.76) + up, 0.75), (lean(0.18) + up, 0.19)], part)


def slab(b, outline, z0, z1, part, cut=0.022):
    """Thick plate with a chamfered upper rim."""
    with solid(b):
        b.loft([[(x, y, z) for x, y in q] for q, z in ((outline, z0), (outline, z1 - cut), (shrink(outline, cut), z1))], part)


def roof(b, damaged):
    b.bone = "roof"
    x0, x1, w = HATCH
    m = (x0 + x1) / 2
    ring = lambda r, n=30: [spot(360 / n * (i + 0.5), r)[:2] for i in range(n)]  # noqa: E731
    cell = lambda u0, u1, v0=w + 0.014: [(u0, -3), (u1, -3), (u1, -v0), (u0, -v0)]  # noqa: E731
    for s in (-1, 1):
        side = lambda q, s=s: q if s < 0 else [(x, -y) for x, y in q[::-1]]  # noqa: E731
        block(b, side(clip(ring(1.66), cell(-2.2, 1.0, w))), UNDER, TOP - 0.10, "joint")
        # Thick plates of uneven size and height, with gaps between them.
        for i, (u0, u1, r, z0, z1, part) in enumerate(((-2.40, -1.44, 1.78, TOP - 0.22, TOP - 0.02, "sand3"), (-1.42, -0.655, 1.86, TOP - 0.22, TOP + 0.050, "sand1"), (-0.635, 0.13, 1.83, TOP - 0.20, TOP + 0.030, "sand2"),
                                                       (0.15, 0.62, 1.86, TOP - 0.22, TOP + 0.055, "sand1"), (0.64, 1.20, 1.78, TOP - 0.22, TOP - 0.07, "sand3"))):
            q = clip(ring(r), cell(u0, u1))
            if damaged and s < 0 and i == 2:
                holed(b, lambda u, v, h: (u, v, z1 + h), q, ragged(-0.58, 0.06, -1.50, -0.84, 6, 5, 0.26), part, 0.06, 0.26)  # noqa: B023
                with solid(b):
                    b.loft([[(x, y, z) for x, y in q] for z in (z0, z1)], part, cap=False)
                continue
            slab(b, side(q), z0, z1, part)
        # Curbs on the outer edge, a dark rail with hinges beside the hatch.
        with b.at(loc=(*MIDDLE, 0)):
            for a0, a1, r in ((104, 127, 1.86), (69, 86, 1.83)):
                if not (damaged and s < 0 and a0 == 69):
                    arc(b, [(r - 0.13, TOP), (r - 0.03, TOP), (r - 0.03, TOP + 0.075), (r - 0.055, TOP + 0.10), (r - 0.13, TOP + 0.10)], *sorted((a0 * s, a1 * s)), 3, "sand2")
        b.box((m, (w - 0.02) * s, TOP + 0.03), (x1 - x0 + 0.06, 0.07, 0.09), "frame", taper=0.012)
        for x in (-1.10, -0.20):
            b.box((x, (w - 0.02) * s, TOP + 0.07), (0.20, 0.13, 0.08), "steel", taper=0.015)
    # Under the plates a ring in the owner's colour, in the shadow a band of bare steel.
    with b.at(loc=(*MIDDLE, 0)):
        arc(b, [(1.58, 1.13), (1.80, 1.13), (1.84, 1.16), (1.84, 1.29), (1.78, 1.33), (1.58, 1.33)], 27, 333, 26, "team")
        arc(b, [(1.60, 1.00), (1.71, 1.00), (1.71, 1.14), (1.60, 1.14)], 44, 316, 20, "tank")
    for i, (x, y) in enumerate(FANS):
        if damaged and i == 1:
            continue
        with b.at(loc=(x, y, TOP + (0.050 if i % 2 == 0 else 0.030))):
            b.lathe((0, 0, 0), [(0.325, -0.03, "frame"), (0.325, 0.035, "frame"), (0.295, 0.055, "frame"), (0.262, 0.050, "bowl"), (0.240, 0.004, "bowl"), (0, 0.004, "bowl")], 18)
            b.lathe((0, 0, 0), [(0.070, 0.004, "steel"), (0.052, 0.045, "steel"), (0, 0.050, "steel")], 7)
    # The hatch: four panels.
    b.box((m, 0, TOP - 0.18), (x1 - x0, 2 * w - 0.06, 0.26), "joint")
    for i, (u0, u1, v0, v1) in enumerate(((x0, m, -w, 0), (m, x1, -w, 0), (x0, m, 0, w), (m, x1, 0, w))):
        if damaged and i == 1:
            with b.at(loc=((u0 + u1) / 2, (v0 + v1) / 2, TOP - 0.03), rot=(7, 9, 5)):
                b.box((0, 0, 0), (0.66, 0.60, 0.03), "hatch", taper=0.01)
            continue
        flat(b, [(u0 + 0.010, v0 + 0.012), (u1 - 0.010, v0 + 0.012), (u1 - 0.010, v1 - 0.012), (u0 + 0.010, v1 - 0.012)], TOP - 0.06, 0.05 + 0.012 * (i in (1, 2)), "hatch")
    # A coloured bar behind it, over the pit.
    b.box((x0 - 0.06, 0, TOP - 0.08), (0.13, 2 * w - 0.10, 0.26), "team", taper=0.02)
    # In front a thick plate with a vent, and below it the coloured lip.
    front = [(x1 + 0.02, -w + 0.02)] + [spot(a, 1.62)[:2] for a in (-24, -12, 0, 12, 24)] + [(x1 + 0.02, w - 0.02)]
    slab(b, front, UNDER + 0.14, TOP + 0.02, "sand2")
    b.box((0.52, 0, TOP + 0.02), (0.36, 0.86, 0.06), "frame", taper=0.02)
    for i in range(4):
        with b.at(loc=(0.40 + 0.08 * i, 0, TOP + 0.060), rot=(0, 35, 0)):
            b.box((0, 0, 0), (0.065, 0.76, 0.016), "steel")
    with b.at(loc=(*MIDDLE, 0)):
        arc(b, [(1.52, UNDER), (1.68, UNDER), (1.71, UNDER + 0.03), (1.71, UNDER + 0.13), (1.67, UNDER + 0.16), (1.52, UNDER + 0.16)], -26, 26, 6, "team")
    for y in (-0.36, 0.36):
        b.box((0.99, y, UNDER - 0.01), (0.18, 0.16, 0.12), "team", taper=0.015, floor=True)
    # What stands about on it: a cowl with louvres, a cable from the tank, a wheel on the other side, a whip aerial.
    with b.at(loc=(-1.72, -0.97, TOP - 0.02), rot=(0, 0, 38)):
        b.box((0, 0, 0.10), (0.34, 0.26, 0.20), "sand4", taper=0.03)
        b.box((0, -0.125, 0.10), (0.24, 0.04, 0.12), "dark", taper=0.004)
    b.lathe((-1.70, 0.98, TOP - 0.02), [(0.15, 0.0, "frame"), (0.15, 0.07, "frame"), (0.11, 0.10, "steel"), (0, 0.10, "steel")], 10)
    b.tube([(-2.02, -0.86, TOP - 0.05), (-1.60, -0.80, TOP + 0.05), (-1.30, -0.80, TOP + 0.085), (-0.72, -0.80, TOP + 0.085), (-0.64, -0.80, TOP + 0.02)], 0.030, 5, "black")
    b.tube([(0.36, 1.10, TOP + 0.05), (0.36, 1.10, TOP + 0.62)], [0.018, 0.008], 4, "steel")
    b.box((0.36, 1.10, TOP + 0.09), (0.14, 0.14, 0.09), "sand4", taper=0.02)
    # Floor of the pit behind it.
    b.box((-1.83, 0, UNDER - 0.10), (0.84, 1.44, 0.06), "bay")


def drum(b):
    """The body under the roof: a slanted skirt with ribs, as in the sprite, every other panel set back; at the player's side
    a louvred box, a low locker and pipes stand in front of it. The bay takes the side towards +X."""
    b.bone = "drum"
    foot, head = 1.92, 1.66
    with b.at(loc=(*MIDDLE, 0)):
        for i in range(14):
            a0, a1 = 40 + 20 * i, 40 + 20 * (i + 1)
            d = 0.07 * (i % 2)
            q = [((r - d) * math.cos(math.radians(a)), (r - d) * math.sin(math.radians(a)), z) for r, z in ((foot, 0.02), (head, 1.08)) for a in ((a0, a1) if z < 1 else (a1, a0))]
            mid = math.radians((a0 + a1) / 2)
            patch(b, [(x * 0.97, y * 0.97, z) for x, y, z in q], q, (math.cos(mid), math.sin(mid), 0.2), "skirt" if i % 2 else "sand4")
        for i in range(15):
            x, y, _ = spot(40 + 20 * i, head + 0.12)
            if any(inside(outer + inner[::-1], x, y) for outer, inner in (blade(NEAR), blade(FAR), blade(LEFT), blade(RIGHT))):
                continue
            b.ridge((0, 0, 0), 40 + 20 * i, 0.12, [(foot + 0.06, 0.02), (foot + 0.055, 0.12), (head + 0.055, 1.08)], [(foot - 0.10, 0.02), (foot - 0.10, 0.12), (head - 0.10, 1.08)], "sand3")
        for turn in (306,):
            with b.at(rot=(0, 0, turn)):
                b.box((1.78, 0.02, 0.76), (0.30, 0.52, 0.46), "sand3", taper=0.03, floor=True)
                b.box((1.93, 0.02, 0.76), (0.03, 0.42, 0.34), "dark")
                for k in range(4):
                    with b.at(loc=(1.945, 0.02, 0.63 + 0.085 * k), rot=(0, 40, 0)):
                        b.box((0, 0, 0), (0.07, 0.42, 0.014), "sand2")
                b.box((2.02, 0.10, 0.19), (0.34, 0.60, 0.34), "sand4", taper=0.035)
                b.box((2.02, 0.10, 0.385), (0.26, 0.24, 0.05), "steel", taper=0.02)
                b.tube([(1.98, -0.30, 0.02), (1.98, -0.30, 0.44), (1.92, -0.30, 0.54), (1.74, -0.30, 0.56)], 0.050, 7, "rust")
                b.tube([(1.86, -0.42, 0.02), (1.80, -0.42, 1.16)], 0.032, 6, "steel")


def girder(b, p, q, wide, high, part, web):
    """Steel beam with two flanges and a web between them."""
    p, q = Vec(p), Vec(q)
    d = (q - p).normalized()
    side = Vec((0, 0, 1)).cross(d).normalized()
    up = d.cross(side)
    for k, w, h, name in ((-1, 0.045, high, part), (1, 0.045, high, part), (0, wide - 0.08, high * 0.45, web)):
        c = side * (k * (wide / 2 - 0.022))
        with solid(b):
            b.loft([[tuple(e + c + side * (u * w / 2) + up * (v * h / 2)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e in (p, q)], name)


def Vec(p):
    from mathutils import Vector

    return Vector(p)


def bay(b):
    """Room for the container: slanted walls and a grille, and the doorway, two legs of rusty steel that lean towards each
    other. Nothing reaches into the way of the container, |y| < 0.60."""
    b.bone = "bay"
    with solid(b):
        b.loft([[(x, y, z) for y, z in ((-1.12, 0.02), (1.12, 0.02), (0.76, UNDER), (-0.76, UNDER))] for x in (-0.99, -0.89)], "bay")
    b.box((-0.87, 0, 0.55), (0.06, 1.10, 0.66), "steel", floor=True)
    b.box((-0.84, 0, 0.55), (0.03, 0.90, 0.50), "inner", floor=True)
    for s in (-1, 1):
        with solid(b):
            b.loft([[(x, y * s, z) for y, z in ((1.10, 0.02), (1.20, 0.02), (0.84, UNDER), (0.72, UNDER))] for x in (-0.92, 1.00)], "bay")
        for x in (-0.35, 0.86):
            b.beam((x, 1.07 * s, 0.04), (x, 0.735 * s, UNDER - 0.04), 0.09, 0.10, "rust")
        # The leg with its foot, a bracket at the top and a thin ram behind it.
        (x0, y0, z0), (x1, y1, z1) = LEG
        girder(b, (x0, y0 * s, z0 + 0.06), (x1, y1 * s, z1), 0.27, 0.24, "rust", "frame")
        block(b, [(x0 - 0.22, s * (y0 - 0.20)), (x0 + 0.20, s * (y0 - 0.20)), (x0 + 0.20, s * (y0 + 0.22)), (x0 - 0.22, s * (y0 + 0.22))], 0.02, 0.10, "frame")
        b.box((x0, y0 * s, 0.15), (0.28, 0.32, 0.12), "steel", taper=0.03)
        b.box((x1 - 0.02, (y1 + 0.01) * s, z1 - 0.02), (0.28, 0.32, 0.18), "frame", taper=0.03, floor=True)
        b.beam((0.92, 1.24 * s, 0.10), (1.10, 0.90 * s, 1.10), 0.06, 0.06, "steel")
        # Folded arm under the rim, above and beside the way of the container; it carries the lamp.
        b.box((0.98, 0.68 * s, UNDER - 0.06), (0.24, 0.13, 0.18), "team", taper=0.02, floor=True)
        b.beam((0.98, 0.67 * s, UNDER - 0.10), (1.34, 0.67 * s, UNDER - 0.22), 0.10, 0.11, "frame")
        b.beam((1.06, 0.67 * s, UNDER - 0.24), (1.34, 0.67 * s, UNDER - 0.19), 0.05, 0.05, "steel")
        b.box((1.36, 0.67 * s, UNDER - 0.19), (0.13, 0.12, 0.17), "dark", taper=0.02, floor=True)
    for x, y, z in LAMPS:
        with b.at(loc=(x - 0.04, y, z - 0.01), rot=(0, 72, 0)):
            b.lathe((0, 0, 0), [(0.062, -0.05, "steel"), (0.080, 0.0, "steel"), (0.080, 0.03, "steel"), (0.060, 0.03, "lamp"), (0.045, 0.06, "lamp"), (0, 0.072, "lamp")], 9)
    GRAB.fixed(b)


def arch(b, damaged):
    """The two bands behind the drum, the slopes of the pit between them and a bent pipe between two sockets."""
    wing_(b, LEFT, (TORN, None, None) if damaged else None)
    wing_(b, RIGHT)
    b.bone = "shell"
    for line in bank():
        follow(b, [(x, y, 0) for x, y in line], [(-0.02, 0.30), (-0.02, BACK - 0.12), (0.02, BACK - 0.12), (0.18, BACK - 0.52), (0.18, 0.30)], "dark")
    (x0, y0), (x1, y1) = PIPE_ENDS
    z = BACK + 0.02
    for x, y in PIPE_ENDS:
        b.lathe((x, y, z), [(0.19, 0.0, "frame"), (0.19, 0.045, "frame"), (0.155, 0.055, "frame"), (0.135, 0.015, "black"), (0, 0.015, "black")], 14)
    if damaged:
        b.tube([(x1, y1, z), (x1, y1, z + 0.12), (mix(x1, x0, 0.10), mix(y1, y0, 0.10), z + 0.19), (mix(x1, x0, 0.42), mix(y1, y0, 0.42), z + 0.23)], 0.062, 7, "steel", cap=True)
    else:
        b.tube([(x0, y0, z), (x0, y0, z + 0.12)] + [(mix(x0, x1, k), mix(y0, y1, k), z + 0.19) for k in (0.10, 0.90)] + [(x1, y1, z + 0.12), (x1, y1, z)], 0.062, 7, "steel")
    # Collars round the feet of the chimneys, which stand in the band at the point.
    for x, y in (CHIMNEY, SECOND):
        b.lathe((x, y, BACK), [(0.225, -0.06, "frame"), (0.225, 0.085, "frame"), (0.195, 0.11, "frame"), (0.15, 0.11, "frame")], 11)
    # A low step carries on round the drum to the far wing.
    follow(b, [(*spot(a, 2.02)[:2], 0) for a in (62, 77, 92, 107, 124)], [(-0.30, 0.02), (-0.30, 0.62), (-0.03, 0.62), (0.0, 0.59), (0.05, 0.02)], "sand3")


def upright(b, x, y, r, line, part="tank", n=16):
    b.lathe((x, y, 0), [(r * k, z, name) for k, z, name in line], n)


def plant(b, damaged):
    """In the pit a tall banded tank, a small one and the pair of chimneys; behind the roof two ball tanks."""
    b.bone = "tanks"
    x, y = TANK
    block(b, [(-3.40, 0.10), (-2.20, -0.75), (-2.10, 0.86), (-3.14, 0.96)], 0.0, 0.40, "bay")
    band = lambda z: [(1.0, z, "steel"), (1.20, z + 0.02, "steel"), (1.20, z + 0.09, "steel"), (1.0, z + 0.11, "tank")]  # noqa: E731
    low = [(1.10, 0.30, "tank"), (1.10, 0.80, "tank"), (0.86, 0.94, "tank"), (0.86, 1.10, "tank")] + band(1.18) + [(0.90, 1.36, "tank"), (0.90, 1.50, "tank")] + band(1.62) + [(1.0, 1.96, "tank")]
    if damaged:
        upright(b, x, y, 0.33, low + [(0.96, 1.98, "inner"), (0.80, 1.70, "inner"), (0, 1.70, "inner")], n=18)
        for i, high in enumerate((0.26, 0.12, 0.20, 0.06, 0.16, 0.04, 0.10)):
            a0, a1 = math.tau * i / 7 + 1.2, math.tau * (i + 1) / 7 + 1.2
            on = lambda q, k, z: (x + k * math.cos(q), y + k * math.sin(q), z)  # noqa: B023, E731
            with solid(b):
                b.loft([[on(a0, k, 1.95), on(a1, k, 1.95), on((a0 + a1) / 2 + 0.1, k - 0.2 * high, 1.97 + high)] for k in (0.33, 0.30)], "steel")
        b.tube([(x + 0.20, y - 0.42, 0.40), (x + 0.20, y - 0.42, 1.50), (x + 0.24, y - 0.50, 1.72), (x + 0.32, y - 0.64, 1.78)], 0.036, 6, "steel", cap=True)
    else:
        upright(b, x, y, 0.33, low + band(1.98) + [(0.92, 2.14, "steel"), (0.78, 2.30, "steel"), (0.45, 2.42, "steel"), (0, 2.46, "steel")], n=18)
        b.tube([(x, y, 2.42), (x, y, 2.60), (x + 0.03, y - 0.07, 2.70), (x + 0.11, y - 0.24, 2.70), (x + 0.18, y - 0.38, 2.58), (x + 0.20, y - 0.42, 2.40), (x + 0.20, y - 0.42, 0.40)], 0.036, 6, "steel")
    for z in (1.10, 1.58):
        b.beam((x + 0.13, y - 0.27, z), (x + 0.22, y - 0.46, z), 0.07, 0.04, "frame")
    x, y = SMALL
    b.lathe((x, y, 0), [(0.27, 0.30, "tank"), (0.27, 1.40, "tank"), (0.22, 1.50, "tank"), (0.22, 1.62, "tank"), (0.32, 1.66, "steel"), (0.32, 1.76, "steel"), (0.27, 1.79, "steel"), (0.25, 1.74, "tank"), (0, 1.75, "tank")], 14)
    b.tube([(x, y - 0.04, 1.70), (x, y - 0.04, 1.96), (x + 0.03, y + 0.02, 2.05), (x + 0.10, y + 0.20, 2.05), (x + 0.13, y + 0.32, 1.94), (x + 0.13, y + 0.34, 1.20)], 0.060, 7, "steel")
    # Two balls of copper with white caps, equal in size, on legs.
    b.bone = "balls"
    block(b, round_(DECK), 0.0, 0.16, "frame")
    flat(b, round_(shrink(round_(DECK), 0.05)), 0.16, 0.02, "dark")
    r, z = BALL
    for i, (x, y) in enumerate(BALLS):
        for k in range(4):
            a = math.radians(45 + 90 * k)
            b.beam((x + 0.98 * r * math.cos(a), y + 0.98 * r * math.sin(a), 0.16), (x + 0.86 * r * math.cos(a), y + 0.86 * r * math.sin(a), z - 0.10 * r), 0.09, 0.09, "rust")
        b.lathe((x, y, 0), [(0.16, 0.16, "tank"), (0.16, z - 0.85 * r, "tank")], 8)
        torn = damaged and i == 1
        b.lathe((x, y, z), [(0.0, -r, "copper")] + [(q * r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), name) for a, q, name in ((-62, 1, "copper"), (-34, 1, "copper"), (-10, 1, "copper"), (-9, 1.06, "frame"), (3, 1.06, "copper"), (4, 1, "copper"), (30, 1, "copper"), (54, 1, "copper"))]
                + ([(0.44 * r, 0.70 * r, "inner"), (0, 0.4 * r, "inner")] if torn else [(0.54 * r, 0.84 * r, "cap"), (0.54 * r, 1.04 * r, "cap"), (0.44 * r, 1.12 * r, "cap"), (0, 1.12 * r, "cap")]), 18)
    (x0, y0), (x1, y1) = BALLS
    d = math.dist(*BALLS)
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    b.tube([(x0 + 0.95 * r * ux, y0 + 0.95 * r * uy, z + 0.16), (x1 - 0.95 * r * ux, y1 - 0.95 * r * uy, z + 0.16)], 0.050, 7, "steel")
    # Thin pipes: from the rear tank to the band, from the front one to the far wing.
    b.tube([(x0 - 0.40, y0 + 0.04, z - 0.12), (-2.86, y0 + 0.04, z - 0.12), (-2.94, y0 - 0.04, z - 0.12), (-2.94, 1.16, z - 0.12)], 0.034, 5, "cap")
    b.tube([(x0 - 0.36, y0 - 0.20, z - 0.24), (-2.60, y0 - 0.20, z - 0.24), (-2.60, 1.12, z - 0.24)], 0.034, 5, "cap")
    for i in range(3):
        k = 0.13 * i
        b.tube([(x1 + 0.42 - 0.3 * k, y1 - 0.16 + k, z - 0.20), (0.44 + 0.9 * k, y1 - 0.16 + k, z - 0.20), (0.50 + 0.9 * k, y1 - 0.16 + k, z - 0.28), (0.50 + 0.9 * k, y1 - 0.16 + k, 0.18)], 0.034, 5, "cap")
    b.bone = "chimneys"
    for i, (x, y) in enumerate((CHIMNEY, SECOND)):
        foot = [(0.165, 0.0, "rust"), (0.165, 1.02, "rust"), (0.130, 1.10, "rust"), (0.130, 1.72, "frame"), (0.095, 1.78, "steel")]
        if damaged and i:
            b.lathe((x, y, 0), foot[:3] + [(0.130, 1.56, "torn"), (0, 1.50, "torn")], 10)
            with b.at(loc=(x, y + 0.02, 1.56), rot=(-62, 14, 0)):
                b.lathe((0, 0, 0), [(0.10, 0.05, "steel"), (0.10, 0.60, "steel"), (0.125, 0.62, "black"), (0.125, 0.84, "black"), (0.08, 0.84, "inner"), (0, 0.78, "inner")], 9)
        else:
            top = STACK - 0.12 * i
            b.lathe((x, y, 0), foot + [(0.095, top - 0.36, "black"), (0.128, top - 0.34, "black"), (0.128, top - 0.22, "steel"), (0.100, top - 0.20, "steel"), (0.100, top - 0.10, "black"), (0.122, top - 0.09, "black"), (0.122, top, "black"), (0.088, top, "inner"), (0.080, top - 0.08, "inner"), (0, top - 0.08, "inner")], 11)
    for z in (1.30,) if damaged else (1.30, 2.16):
        b.beam((CHIMNEY[0], CHIMNEY[1] - 0.19, z), (SECOND[0], SECOND[1] + 0.19, z), 0.26, 0.05, "frame")
    b.beam((-3.30, 0.52, 1.62), (-2.96, 0.32, 1.62), 0.06, 0.05, "frame")


def yard(b):
    """Beside the doorway: a rusty mast on the far wing, black hoses on the ground and a control box."""
    b.bone = "far"
    x, y = 0.84, 1.80
    z = LEVEL + 0.06
    b.box((x, y, z + 0.09), (0.24, 0.24, 0.14), "frame", taper=0.03)
    b.lathe((x, y, z), [(0.070, 0.12, "rust"), (0.070, 0.72, "frame"), (0.040, 0.76, "steel"), (0.040, 1.10, "black"), (0.068, 1.12, "black"), (0.068, 1.22, "steel"), (0.042, 1.25, "steel"), (0.042, 1.44, "steel"), (0, 1.45, "steel")], 8)
    b.bone = "bay"
    for i in range(3):
        d = 0.13 * i
        b.tube([(0.84 + d, 1.20 - 0.4 * d, 0.46), (0.98 + d, 1.34 - 0.4 * d, 0.44), (1.08 + d, 1.45 - 0.4 * d, 0.22), (1.18 + d, 1.60 - 0.4 * d, 0.09), (1.62 + 0.7 * d, 2.16 - 0.6 * d, 0.085), (1.78 + 0.7 * d, 2.28 - 0.6 * d, 0.03)], 0.050, 6, "black")
    with b.at(loc=(2.14, 2.34, 0.0), rot=(0, 0, 50)):
        b.box((0, 0, 0.20), (0.36, 0.26, 0.36), "sand4", taper=0.03)
        b.box((-0.02, -0.135, 0.22), (0.22, 0.03, 0.18), "dark", taper=0.004)


def ground(b, damaged):
    b.bone = "pad"
    line = PAD
    if damaged:
        # A corner of the pad broke away and tipped.
        line = PAD[:2] + [(1.92, -2.97), (1.98, -2.74), (2.20, -2.66), (2.30, -2.38), (2.62, -2.34), (2.78, -2.10), (3.10, -2.18)] + PAD[3:]
        piece = [(2.02, -2.95), (2.36, -2.95), (3.02, -2.26), (2.82, -2.17), (2.66, -2.42), (2.36, -2.46), (2.24, -2.72)]
        with b.at(loc=(2.52, -2.60, 0.0), rot=(4, -3, 0)):
            b.loft([[(x - 2.52, y + 2.60, z) for x, y in piece] for z in (-0.02, 0.028)], "pad", floor=False)
    b.loft([[(x, y, z) for x, y in q] for q, z in ((line, 0.0), (line, 0.024), (shrink(line, 0.022), 0.036))], "pad", floor=False)
    b.loft([[(x, y, z) for x, y in q] for q, z in ((FLOOR, 0.02), (shrink(FLOOR, 0.012), 0.044))], "floor", floor=False)
    b.bone = "strip"
    b.loft([[(x, y, z) for x, y in q] for q, z in ((RAMP, 0.02), (shrink(RAMP, 0.012), 0.048))], "strip", floor=False)


HOLE = [spot(256 + 29 * u, 1.78 + v)[:2] for u, v in ragged(0, 0.68, 0, 0.40, 5, 5, 0.30)]
BREAK, HURT = 4, 1  # joint of the near wing at which the broken piece of its outer wall begins; the broken plate on top


def ruin(b):
    """Beams in the holes and what fell down."""
    b.bone = "roof"
    for p, q in (((-0.66, -1.02, 1.56), (0.12, -1.24, 1.57)), ((-0.34, -1.56, 1.54), (-0.16, -0.78, 1.56))):
        b.beam(p, q, 0.06, 0.05, "steel")
    b.bone = "near"
    for p, q in (((253, 1.98), (279, 2.04)), ((260, 1.70), (263, 2.24)), ((269, 1.70), (271, 2.28))):
        b.beam(spot(*p, LEVEL - 0.09), spot(*q, LEVEL - 0.07), 0.06, 0.05, "steel")
    # The torn edge hangs down over the breach; the cap of the ball tank rolled away.
    p, q = blade(NEAR)[0][BREAK:BREAK + 2]
    b.beam((p[0], p[1] - 0.05, LEVEL - 0.03), (mix(p[0], q[0], 0.55), mix(p[1], q[1], 0.55) - 0.10, LEVEL - 0.40), 0.04, 0.13, "team")
    with b.at(loc=(2.62, 1.98, 0.16), rot=(24, 12, 0)):
        b.lathe((0, 0, 0), [(0.0, -0.12, "cap"), (0.25, -0.12, "cap"), (0.25, 0.06, "cap"), (0.20, 0.10, "cap"), (0, 0.10, "cap")], 14)
    # A plate that was thrown out leans on the wall.
    with b.at(loc=(1.02, -2.52, 0.12), rot=(14, -32, 28)):
        b.prism([(-0.22, -0.18, 0), (0.20, -0.22, 0), (0.26, 0.10, 0), (-0.05, 0.20, 0)], [(-0.21, -0.17, 0.035), (0.19, -0.21, 0.035), (0.25, 0.09, 0.035), (-0.05, 0.19, 0.035)], "sand1", floor=True)
    b.bone = "pad"
    for x, y, s, yaw, part in ((1.62, -2.62, 0.17, 20, "sand2"), (0.92, -2.05, 0.14, 60, "team"), (1.36, -2.12, 0.12, 35, "sand1"), (1.75, -2.35, 0.09, 75, "sand3"), (0.72, -1.78, 0.10, 15, "sand3"),
                               (1.98, -1.42, 0.10, 50, "steel"), (3.30, 0.80, 0.10, 10, "pad"), (3.12, 1.05, 0.07, 70, "pad"), (1.45, -1.80, 0.08, 45, "steel")):
        b.box((x, y, 0.03 + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)


def body(b, damaged):
    ground(b, damaged)
    drum(b)
    bay(b)
    roof(b, damaged)
    wing_(b, NEAR, (BREAK, HURT, HOLE) if damaged else None)
    wing_(b, FAR)
    arch(b, damaged)
    yard(b)
    plant(b, damaged)
    if damaged:
        ruin(b)
    prune(b, ("pad", "strip", "drum"))  # the drum stands bare in the buildup until the wings come


# --- The flare on the taller chimney: tongues that swell and tear off for 2.7 s, then a small pilot flame.

TONGUES = {"root": (0.0, 0.0, 0.0, 0.115, 0.40), "left": (-0.03, -0.02, 0.10, 0.125, 0.52), "right": (0.03, 0.03, 0.22, 0.135, 0.56), "tip": (0.0, 0.0, 0.46, 0.095, 0.46)}
FLARE, CALM = 40 / 15, 86 / 15


def flame(b):
    x, y = CHIMNEY
    for name, (dx, dy, dz, r, h) in TONGUES.items():
        b.bone = name
        line = [(0.0, 0.0), (0.62, 0.09), (1.0, 0.26), (0.88, 0.45), (0.52, 0.68), (0.20, 0.88), (0.0, 1.0)]
        first = len(b.bm.verts)
        b.lathe((x + dx, y + dy, STACK - 0.03 + dz), [(r * k, h * v, "flame") for k, v in line], 7)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[first:]:
            # Curled, not a turned drop.
            k = (v.co.z - STACK - dz) / h
            v.co.x += 0.30 * r * math.sin(5 * k + 9 * dz)
            v.co.y += 0.30 * r * math.cos(4 * k + 7 * dz) - 0.30 * r


def flare(t):
    now = t * CALM / FLARE  # 0 to 1 while it burns high
    out = {}
    for i, name in enumerate(TONGUES):
        flick = math.sin(math.tau * (t * 43 + i * 0.31))
        if now >= 1 or name == "root" and now < 0.0:
            size, up, wide = (0.55 + 0.10 * flick, 0.0, 0.55) if name == "root" else (0.02, -0.3, 0.02)
        else:
            start = 0.10 * i
            k = max(0.0, min(1.0, (now - start) / (1 - start)))
            swell = math.sin(math.pi * k) ** 0.7
            size, wide = 0.05 + (1.15 + 0.15 * flick) * swell, 0.05 + 1.10 * swell
            up = (0.0, 0.10, 0.24, 0.42)[i] * k
            if name == "root":
                size, wide = max(size, 0.55 + 0.10 * flick), max(wide, 0.55)
            if swell < 0.03:
                up = -0.3
        out[name] = ((0.03 * math.sin(math.tau * (9 * t + 0.2 * i)), 0.03 * math.cos(math.tau * (8 * t + 0.3 * i)), up), (6 * flick, 5 * math.sin(math.tau * (31 * t + i * 0.4)), 0), (wide, wide, size))
    return out


LOOPS = {
    "flame": ({n: (None, (CHIMNEY[0] + dx, CHIMNEY[1] + dy, STACK - 0.05 + dz)) for n, (dx, dy, dz, _, _) in TONGUES.items()}, {"burn": (CALM, flare)}, "ACTIVE", False),
    # The grabber and what it carries: the original's NAREFN_A. The game plays it while a harvester unloads.
    "container": GRAB.loop(),
    "container_damaged": GRAB.loop(),
}
CLIP_DATA = {"container": {"clip_name": "dock", "loop": False}}
NEXT_ROLE = {"container": "PRE_PRODUCTION"}


def shape(b, variant):
    if variant == "flame":
        flame(b)
    elif variant.startswith("container"):
        GRAB.moving(b)
    else:
        body(b, variant == "damaged")


def lights(b, damaged):
    for x, y, z in LAMPS:
        if damaged and y < 0:
            continue
        b.glow((x + 0.09, y - 0.05, z - 0.01), (0.612, -0.612, 0.5), 0.46, 0.36, 0)


def grow(start, end):
    """Unfolds from flat on the ground."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, 1, max(0.03, ramp(f, start, end, "smooth")))

    return pose


def sweep(start, end):
    """A leaf slides out of the round body, low at first, and then rises."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(0.45, 1, ramp(f, start, end - 0.5, "smooth"))
        return (0, 0, 0), 0, (s, s, mix(0.10, 1, ramp(f, start + 0.5, end, "smooth")))

    return pose


def buildup():
    zero = (*MIDDLE, 0)

    drum = grow(4.0, 8.5)

    def cover(f):
        """The roof opens out on the ground and rides up on the drum, which has no inner side."""
        s = mix(0.30, 1, ramp(f, 1.5, 5, "smooth"))
        return (0, 0, -30.0 if f < 1.5 else -UNDER * (1 - max(0.03, ramp(f, 4.0, 8.5, "smooth")))), 0, (s, s, 1)

    return 20, {"pad": Bone((1.9, 0, 0), disc(1, 4.0)), "strip": Bone((0.6, 0, 0), disc(2.8, 4.5)), "drum": Bone(zero, drum), "bay": Bone(zero, drum),
                "tanks": Bone((0, 0, 0), late(2.05, 6.5, 11.0)), "balls": Bone((0, 0, 0), late(2.3, 8.0, 12.0)), "chimneys": Bone((0, 0, 0), late(2.5, 8.5, 13.5)), "roof": Bone(zero, cover),
                "shell": Bone(zero, sweep(8.5, 12.5)), "far": Bone(zero, sweep(10.0, 14.0)), "near": Bone(zero, sweep(11.5, 15.5))}


def sandy(t, sel, colour, dirt=1.0, seed=0, wear=1.0):
    """GDI's worn paint, one tone per plate. Marks have firm outlines: sun-bleached fields on top, brown runs below edges,
    a few stains, spots where the paint is off down to the metal; dark in recesses, pale along edges."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    if not sel.any():
        return
    p, colour, ao, edge = t.p[sel], rgb(*colour), t.ao[sel], t.edge[sel]
    top = np.abs(t.n[sel, 2]) ** 2
    wall = 1 - top
    big, mid, fine = noise(p, 1.9, 4, 21 + seed), noise(p, 9, 3, 22), noise(p, 38, 3, 23)
    c = colour * (0.86 + 0.26 * big + 0.06 * (fine - 0.5))[:, None]
    pale = step(0.47, 0.59, noise(p, 2.2, 4, 27) + 0.10 * (mid - 0.5))
    c = mix(c, np.minimum(c * 1.20 + 0.030, 1), (0.25 + 0.60 * top) * pale)
    stain = step(0.565, 0.635, 0.75 * noise(p, (2.4, 2.4, 4), 4, 25) + 0.25 * mid)
    c = mix(c, colour * np.array((0.46, 0.42, 0.38), np.float32), 0.46 * dirt * stain)
    run = noise(p, (10, 10, 1.3), 4, 24)
    c = mix(c, colour * np.array((0.42, 0.37, 0.31), np.float32), 0.55 * dirt * wall * step(0.55, 0.66, run))
    rust = step(0.585, 0.64, noise(p, (15, 15, 2.0), 4, 28)) * step(0.45, 0.58, noise(p, 2.6, 3, 29))
    c = mix(c, rgb(118, 66, 34), 0.55 * dirt * rust * (0.25 + 0.75 * wall))
    # Recesses, joints and what lies below an edge.
    c = mix(c, c * np.array((0.27, 0.25, 0.25), np.float32), 0.92 * step(0.74, 0.22, ao))
    c = mix(c, np.minimum(c * 1.50 + 0.06, 1), 0.80 * wear * step(0.25, 0.75, edge) * step(0.36, 0.50, mid))
    bare = 0.60 * noise(p, 7.5, 4, 30) + 0.24 * mid + 0.16 * fine + 0.13 * edge - 0.045 / max(wear, 0.1) + 0.045
    rim, bare = step(0.612, 0.626, bare) * wear, step(0.632, 0.646, bare) * wear
    c = mix(c, c * 0.45, rim)
    c = mix(c, rgb(104, 99, 92) * (0.75 + 0.5 * fine)[:, None], 0.92 * bare)
    t.col[sel] = c
    t.rough[sel] = 0.74 + 0.16 * (big - 0.5) - 0.22 * bare
    t.metal[sel] = 0.45 * bare
    t.h[sel] += 0.0010 * mid - 0.0016 * bare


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
    import numpy as np
    from paint_lib import gdi_disc, gdi_emblem, line, metal, mix, noise, rgb, stamp, step

    p, n = t.p, t.n
    if variant == "flame":
        s = t["flame"]
        z = p[:, 2] - STACK
        k = step(-0.05, 0.75, z + 0.25 * (noise(p, 7, 3, 4) - 0.5))
        c = mix(np.broadcast_to(rgb(255, 214, 120), (len(p), 3)), rgb(232, 96, 22), step(0.0, 0.5, k))
        c = mix(c, rgb(120, 26, 10), step(0.5, 1.0, k))
        t.col[s], t.glow[s], t.rough[s] = (c * 0.35)[s], c[s], 1.0
        return
    if variant.startswith("container"):
        grabber.load_paint(t)
        grabber.paint(t, (60, 58, 60), (172, 120, 44), worn=variant.endswith("damaged"))
        return
    x, y, z = p.T
    level = n[:, 2] > 0.7
    # Bare for a while during the buildup.
    under = t["pad"] & level & (x > 0)
    t.ao[under] = np.maximum(t.ao[under], 0.75)
    s = t["joint"] & level
    t.ao[s] = np.maximum(t.ao[s], 0.5)
    for i, name in enumerate(SAND):
        # Light tops, brown walls: the planes of the building stay apart from each other.
        top = (n[:, 2] > 0.5) | (z > UNDER + 0.05)
        sandy(t, t[name] & top, SAND[name], 1.0, i)
        sandy(t, t[name] & ~top, [c * k for c, k in zip(SAND[name], (0.76, 0.73, 0.74))], 1.0, i)
    metal(t, t["skirt"], rgb(70, 69, 70), 1.2, 0.60, 0.40)
    coat(t, t["team"], 0.76)
    s = t["team"]
    q = p[s]
    t.col[s] = mix(t.col[s], rgb(40, 38, 36), 0.55 * step(0.54, 0.70, noise(q, (6, 6, 3), 4, 63)))
    worn = 0.85 * step(0.60, 0.68, 0.6 * noise(q, 13, 4, 64) + 0.4 * t.edge[s] + 0.10)
    t.col[s], t.team[s] = mix(t.col[s], rgb(96, 84, 74), worn), t.team[s] * (1 - worn)
    metal(t, t["rust"], rgb(92, 76, 66), 1.0, 0.8, 0.25)
    s = t["rust"]
    t.col[s] = mix(t.col[s], rgb(136, 68, 34), 0.75 * step(0.50, 0.66, noise(p[s], (9, 9, 4), 4, 65)))
    t.col[s] = mix(t.col[s], rgb(44, 38, 36), 0.55 * step(0.56, 0.70, noise(p[s], (8, 8, 2), 4, 66)))
    metal(t, t["joint"], rgb(46, 38, 28), 0.4, 0.85, 0.0)
    metal(t, t["frame"], rgb(62, 60, 63), 1.3, 0.6, 0.45)
    metal(t, t["steel"], rgb(164, 165, 168), 1.0, 0.42, 0.5)
    metal(t, t["tank"], rgb(66, 67, 75), 1.0, 0.45, 0.5)
    metal(t, t["copper"], rgb(150, 84, 62), 0.9, 0.38, 0.55)
    metal(t, t["cap"], rgb(206, 204, 196), 0.7, 0.5, 0.1)
    metal(t, t["dark"], rgb(32, 32, 35), 0.5, 0.7, 0.3)
    metal(t, t["black"], rgb(44, 44, 48), 1.0, 0.45, 0.5)
    metal(t, t["bay"], rgb(48, 48, 51), 0.6, 0.7, 0.35)
    grabber.paint(t, (60, 58, 60), (172, 120, 44), worn=variant == "damaged")
    # Girders and tanks: rust that runs down.
    s = t["frame tank steel"]
    t.col[s] = mix(t.col[s], rgb(108, 78, 56), 0.36 * step(0.54, 0.74, noise(p[s], (6, 6, 1.6), 4, 14)))
    # The sheet metal of the skirt has flat ribs.
    s = t["skirt"]
    groove(t, s, line(z[s], 0.155, 0.022), 0.55)
    # The emblem on the near wing.
    cx, cy, size, turn = BADGE
    ax, ay = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    u, v = 0.5 + ((x - cx) * ax + (y - cy) * ay) / size, 0.5 + ((y - cy) * ax - (x - cx) * ay) / size
    s = t[" ".join(SANDS)] & (z < 1.10) & (n[:, 2] > 0.8) & (np.abs(u - 0.5) < 0.5) & (np.abs(v - 0.5) < 0.5)
    worn = 1 - 0.55 * step(0.62, 0.76, noise(p[s], 11, 4, 77))
    t.col[s] = mix(t.col[s], rgb(40, 38, 36), 0.90 * stamp(gdi_disc(), u[s], v[s]) * worn)
    t.col[s] = mix(t.col[s], rgb(206, 196, 168), 0.92 * stamp(gdi_emblem(), u[s], v[s]) * worn)
    # The hatch: brushed panels, dull in the middle, bright along the joints.
    s = t["hatch"]
    u, w = (x[s] - (HATCH[0] + HATCH[1]) / 2), y[s]
    metal(t, s, rgb(142, 138, 128), 0.8, 0.42, 0.5)
    cloud = noise(p[s], (2.2, 1.4, 1), 4, 41)
    near = step(0.16, 0.02, np.minimum(np.abs(u), np.abs(w)))
    t.col[s] *= (0.72 + 0.42 * cloud + 0.45 * near)[:, None]
    t.col[s] = mix(t.col[s], rgb(132, 66, 32), 0.70 * step(0.60, 0.68, 0.65 * noise(p[s], 15, 4, 43) + 0.35 * noise(p[s], 2.5, 3, 44) + 0.02))
    # Each fan: eight curved blades in a dark bowl, the lower ones catch the light.
    s = t["bowl"]
    t.col[s] = 0
    for fx, fy in FANS:
        here = s & (np.hypot(x - fx, y - fy) < 0.315)
        dx, dy = x[here] - fx, y[here] - fy
        r, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
        k = ((a + 120 * r) / 45) % 1
        blade = step(0.02, 0.10, k) * step(0.74, 0.62, k) * step(0.252, 0.240, r)
        lit = 0.55 + 0.45 * np.cos(np.radians(a + 45))
        t.col[here] = mix(rgb(26, 26, 30), mix(rgb(74, 74, 82), rgb(176, 176, 180), lit * (0.4 + 0.6 * k)), blade)
        t.h[here] += 0.012 * blade * (1 - k)
    t.rough[s], t.metal[s] = 0.45, 0.4
    s = t["bay"] & (z > UNDER)
    groove(t, s, line(y[s], 0.115, 0.030), 0.6, 0.01)
    s = t["bay"] & (z < UNDER)
    groove(t, s, step(0.014, 0.006, np.abs(z[s] - 0.30)), 0.5)
    s = t["inner"]
    t.col[s], t.rough[s] = mix(rgb(16, 16, 17), rgb(44, 40, 36), noise(p[s], 3, 3, 9)), 0.9
    groove(t, s, line(z[s], 0.085, 0.036), 0.8, 0.01)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(248, 246, 238), rgb(250, 240, 214), 0.3
    if variant == "damaged":
        s = t["lamp"] & (y < 0)
        t.col[s], t.glow[s] = rgb(60, 58, 54), 0
    # The ribbed platform of the ball tanks, and the rows of small lamps along the pit.
    s = t["dark"] & level & (z < 0.25) & (y > 0.9)
    t.col[s] = rgb(58, 57, 58) * (0.80 + 0.40 * noise(p[s], 6, 4, 81))[:, None]
    t.col[s] = mix(t.col[s], rgb(96, 82, 58), 0.45 * step(0.52, 0.68, noise(p[s], 2.4, 4, 82)))
    groove(t, s, line(x[s], 0.115, 0.050), 0.62, 0.012)
    slope = t["dark"] & (z > 0.70) & (z < BACK - 0.08) & (np.hypot(x - MIDDLE[0], y) > 1.85) & (x < -1.9)
    spots = beads()
    for i, at in enumerate(spots):
        if variant == "damaged" and (i % 3 == 0 or i < 4):
            continue
        d = np.linalg.norm(p - np.array(at, np.float32), axis=1)
        s = slope & (d < 0.115)
        t.col[s] = mix(t.col[s], rgb(210, 190, 140), 0.45 * step(0.115, 0.035, d[s]))
        s = slope & (d < 0.036)
        t.col[s], t.glow[s], t.rough[s] = rgb(248, 244, 230), rgb(250, 236, 200), 0.3
    # Pad: ochre dust outside, tracks of the harvester.
    s = t["pad"]
    stained(t, s, 1.10, (1.02, 1.02, 0.97))
    px, py = x[s], y[s]
    out = step(2.4, 4.6, np.hypot(px + 0.4, py)) + 0.9 * (noise(p[s], 1.5, 4, 8) - 0.5)
    t.col[s] = mix(t.col[s], rgb(176, 148, 84), 0.55 * step(0.62, 1.0, out) * step(0.36, 0.60, noise(p[s], 8, 3, 9)))
    for y0 in (-0.42, 0.42):
        tyre = step(0.17, 0.08, np.abs(py - y0 * (1 + 0.10 * (px - 1.5)) - 0.03 * np.sin(px * 2.1)))
        t.col[s] = mix(t.col[s], rgb(66, 62, 54), 0.38 * tyre * step(3.9, 2.4, px) * step(0.30, 0.62, noise(p[s], (2.2, 9, 1), 3, 12)))
    oil = step(0.55, 0.64, noise(p[s], 1.9, 4, 46)) * step(1.5, 0.7, np.abs(py)) * step(3.8, 2.9, px)
    t.col[s] = mix(t.col[s], rgb(42, 39, 36), 0.62 * oil)
    # Ramp: broad black and orange stripes, bare metal inside the bay.
    s = t["strip"]
    px, py = x[s], y[s]
    bar = step(0.44, 0.56, np.abs(((px - py) / 0.70 + 0.02) % 1 - 0.5) * 2)
    c = mix(rgb(38, 33, 31), rgb(208, 146, 44), bar) * (0.80 + 0.34 * noise(p[s], 14, 3, 8))[:, None]
    c = mix(c, rgb(96, 82, 64), 0.60 * step(0.56, 0.68, noise(p[s], 5.0, 4, 17)))
    c = mix(c, rgb(48, 42, 36), 0.45 * step(0.17, 0.08, np.abs(np.abs(py) - 0.42)) * step(0.35, 0.6, noise(p[s], (2, 9, 1), 3, 18)))
    c = mix(c, rgb(140, 132, 114), 0.70 * step(0.58, 0.66, 0.7 * noise(p[s], 7, 4, 19) + 0.3 * noise(p[s], 30, 3, 20)))
    t.col[s], t.rough[s] = c * 0.94, 0.85
    s = t["floor"]
    c = mix(rgb(44, 41, 37), rgb(76, 68, 56), noise(p[s], 3, 4, 9)) * (1 - 0.40 * line(x[s], 0.13, 0.03))[:, None]
    oil = step(0.52, 0.64, noise(p[s], 2.2, 4, 45)) * step(0.95, 0.40, np.abs(y[s]))
    t.col[s], t.rough[s] = mix(c, rgb(22, 21, 22), 0.75 * oil), 0.85 - 0.45 * oil
    # Dirt low down, soot at the mouth of the flare.
    low = t[" ".join(SAND) + " skirt team frame tank steel rust"]
    dust = step(0.42, 0.04, z[low] + 0.25 * (noise(p[low], 5, 4, 42) - 0.5))
    t.col[low] = mix(t.col[low], rgb(92, 78, 52), 0.45 * dust * (1 - 0.6 * t.team[low]))
    s = t["steel black"] & (np.hypot(x - CHIMNEY[0], y - CHIMNEY[1]) < 0.3) & (z > STACK - 0.4)
    t.col[s] *= (1 - 0.6 * step(STACK - 0.35, STACK - 0.05, z[s]))[:, None]
    s = t["torn"]
    t.col[s] = rgb(52, 47, 44) * (0.45 + noise(p[s], 12, 4, 9))[:, None]
    t.rough[s] = 0.95
    if variant == "damaged":
        s = t["pad"] & level
        cracks(t, s, (x[s], y[s]), ((2.35, -2.30, 1.7, 4), (3.20, 0.85, 0.95, 3), (1.1, -2.2, 0.7, 2)), 5, 0.030)
        plates = " ".join(SANDS)
        s = t[plates + " joint hatch"] & level & (z > 1.3)
        cracks(t, s, (x[s], y[s]), ((-0.25, -1.15, 0.9, 5), (-0.2, -0.4, 0.7, 3), (-1.5, 1.2, 0.6, 3)), 3, 0.020)
        s = t[plates + " team"] & (y < -1.7) & (x < 1.3) & (z < 1.10)
        cracks(t, s, (x[s], y[s] + 0.8 * z[s]), ((-0.80, -2.06 + 0.8 * LEVEL, 0.95, 6),), 7, 0.020)
        soot(t, (((-2.22, -1.55, 0.85), 0.20, 0.70), ((-0.20, -1.14, 1.62), 0.36, 0.85), ((-0.82, -2.14, 0.80), 0.30, 0.80), ((SECOND[0], SECOND[1], 1.5), 0.15, 0.40), ((TANK[0], TANK[1], 1.75), 0.20, 0.60),
                 ((-0.27, -0.37, 1.60), 0.18, 0.60), ((BALLS[1][0], BALLS[1][1], 1.55), 0.18, 0.45), ((1.3, -0.95, 0.9), 0.08, 0.35), ((1.7, 2.7, 0.6), 0.12, 0.45)))
