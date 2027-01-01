"""Tiberium Refinery of GDI, 4x3 cells: an own design for this side. Its layout follows Westwood's concept art, a few
ideas come from the building of the mod Rewire, others from the original sprite.

On a round body lie separate thick roof plates with dark gaps, two pairs of fans and a hatch of four metal panels; below
them runs a ring in the owner's colour. A wing with a level top, curved like a blade, stands on either side of the bay, which is open towards +X between two
leaning legs of rusty steel. Behind the drum two level bands run together in a pointed arch, as in the concept art: a
broad crescent on the left and a narrow one on the right, with a wedge-shaped pit for the tanks between them and the pair of
chimneys at the point. Two ball tanks stand on a ribbed platform outside the right band. The harvester docks where it does at Nod's refinery
(nod_refinery.py): its tail at x = 1.5, on the axis y = 0."""
import math
import random

import gdi_harvester as harvester
import grabber
from buildup_poses import Bone, disc, late, mix, ramp
from kit import prune, solid

NAME = "gdi_refinery"
FOLDER, ART = "structures/gdi", "structures/gdi/refinery_art.tres"
SIZE = {"": 2048, "damaged": 2048, "flame": 256, "container": 1024, "container_damaged": 1024}
VARIANTS = ("", "damaged", "flame", "container", "container_damaged")
PARTS = ["skirt", "rib", "ring", "team", "roof", "hatch", "deck", "wall", "claw", "joint", "leg", "floor", "frame", "steel", "tank", "copper", "collar", "cap", "dark", "black", "bay", "pad", "strip", "bowl", "grille", "lamp", "inner", "torn", "beam", "flame"]
PARTS += [name for name in grabber.PARTS + harvester.PARTS if name not in PARTS]  # for the grabber and the container
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
SHARP = 30.0
# The two lamps beside the bay flash together, 17 frames of two ticks.
CHASE = {"seconds": 34 / 15, "steps": 13, "row_delay": 0, "warm": (1.0, 0.92, 0.75), "pale": (1.0, 0.96, 0.85), "flare": (0.85, 0.80, 0.70), "deep": (0.55, 0.52, 0.45)}

MIDDLE, TOP, UNDER = (-0.65, 0.0), 1.64, 1.30  # the round roof: height of its ring, underside over the bay
RING = (1.80, 1.52)  # outside and inside
SUNK = 1.50  # the roof inside the ring
HATCH = (-1.44, 0.12, 0.76)  # from, to, half its width
FANS = [(x, y) for y in (-1.10, 1.10) for x in (-1.04, -0.28)]
CHIMNEY, SECOND, STACK = (-3.36, 0.46), (-3.24, 0.94), 3.42
TANK, SMALL = (-2.72, 0.27), (-1.92, 0.28)  # both stand upright in the pit
BALLS = ((-2.00, 1.98), (-0.74, 2.40))
BALL = (0.50, 1.32)  # radius, height of the middle
LEG = ((1.54, 1.46, 0.0), (1.08, 0.70, 1.42))  # one leg of the doorway, from foot to top
LAMPS = [(1.48, -0.67, 1.13), (1.48, 0.67, 1.13)]
PAD = [(0.60, -2.86), (1.02, -2.97), (2.35, -2.97), (3.97, -1.28), (3.93, 1.10), (3.64, 1.86), (2.47, 2.70), (1.75, 2.87), (0.70, 2.20), (-0.60, 0.95), (-0.60, -0.95), (0.0, -2.20)]
RAMP = [(2.84, -1.64), (2.84, 1.64), (1.74, 1.64), (1.74, -1.64)]  # the striped field lies in front of the doorway
FLOOR = [(1.70, -0.98), (1.70, 0.98), (-0.90, 1.06), (-0.90, -1.06)]

GRAB = grabber.Grabber(rail=0.90, inner=-0.82, outer=1.06, ceiling=UNDER, park=1.02, way=grabber.HIGH)


def curve(a, c, e, n):
    """n + 1 points from a to e on a curve that is pulled towards c."""
    return [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, c, e)) for t in (i / n for i in range(n + 1))]


# The wings, seen from above: "outer" bulges out, "inner" is hollow. Two low ones beside the bay end in claws of bare steel;
# two higher bands behind the drum run together at the chimneys, with the pit between them.
LEVEL, BACK = 0.92, 1.26
# joints: where the plates of the deck meet; branch: (between which two joints, how far across) a joint that runs lengthwise.
# deck: paint of the plates. ribs: (side, metres from the root to the first, how many), RIB apart.
RIB = 0.43
NEAR = {"bone": "near", "level": LEVEL, "claw": True, "ribs": (("outer", 0.62, 6),), "joints": (3, 6, 8), "branch": (1, 0.52), "deck": (("gdi_main", 7), ("gdi_sand", 14), ("gdi_main", 10), ("gdi_light", 9)),
        "lines": (curve((-2.02, -1.08), (-1.46, -2.60), (0.40, -2.86), 10), curve((0.16, -1.30), (-0.06, -2.24), (0.50, -2.52), 10))}
FAR = {"bone": "far", "level": LEVEL, "claw": True, "ribs": (("inner", 0.98, 2),), "joints": (4, 7), "branch": (1, 0.5), "deck": (("gdi_main", 6), ("gdi_sand", 13), ("gdi_main", 9)),
       "lines": (curve((-0.70, 1.50), (0.02, 2.66), (1.56, 2.80), 10), curve((0.86, 1.00), (0.96, 2.06), (1.70, 2.48), 10))}
LEFT = {"bone": "shell", "level": BACK, "claw": False, "ribs": (("outer", 0.60, 6),), "joints": (3, 6), "branch": None, "deck": (("gdi_sand", 13), ("gdi_main", 7), ("gdi_main", 12)),
        "lines": (curve((-1.40, -1.66), (-3.06, -1.40), (-3.86, 0.02), 10), curve((-1.70, -0.92), (-2.76, -0.50), (-3.40, 0.16), 10))}
RIGHT = {"bone": "shell", "level": BACK, "claw": False, "ribs": (), "joints": (2, 6), "branch": None, "deck": (("gdi_main", 9), ("gdi_sand", 12), ("gdi_main", 6)),
         "lines": ([(-3.62, 0.18), (-3.48, 0.58), (-3.30, 1.24)] + curve((-3.02, 1.16), (-2.46, 1.00), (-1.70, 1.62), 6), [(-3.38, 0.18), (-3.28, 0.53), (-3.12, 0.96)] + curve((-2.90, 0.88), (-2.48, 0.68), (-1.60, 0.98), 6))}
# The platform of the ball tanks, a third arc from the point to the far wing.
DECK = [(-3.26, 1.10)] + curve((-3.20, 1.42), (-2.50, 2.72), (-0.70, 2.90), 8) + [(0.10, 2.92), (0.85, 2.86), (1.45, 2.78), (0.55, 2.00), (0.10, 1.50), (-1.50, 1.20), (-2.30, 1.00), (-2.80, 1.00)]
PIPE_ENDS = ((-2.72, -0.76), (-3.36, -0.28))  # of the pipe on the left band
BADGE = (-0.62, -2.02, 0.56, -20)  # emblem on the near wing: place, size and turn
# Wounds: place, radius, stretch along x, y, z. In the near wing, in the left band, in the ring and the roof beside it.
BITES = (((-0.62, -2.62, 0.66), 0.46, (1.25, 0.80, 1.0)), ((-3.02, -1.22, 1.06), 0.40, (1.0, 0.85, 0.95)), ((-1.22, -1.42, 1.50), 0.44, (1.0, 1.05, 1.0)))


def arc(b, line, start, end, segs, part):
    """Part of a ring around the Z axis; line is its closed outline of (radius, z)."""
    rows = []
    with solid(b):
        for i in range(segs + 1):
            a = math.radians(start + (end - start) * i / segs)
            rows.append([b.bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in line])
        n = len(line)
        for lo, hi in zip(rows, rows[1:]):
            for i in range(n):
                b.face((lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]), part)
            for i in (0, n - 1):
                b._seam(lo[i], hi[i])
        for row in (rows[0], rows[-1]):
            b.face(row, part)
            for i in range(n):
                b._seam(row[i], row[(i + 1) % n])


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


def spot(degrees, r, z=0.0):
    a = math.radians(degrees)
    return MIDDLE[0] + r * math.cos(a), MIDDLE[1] + r * math.sin(a), z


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
    outer = curve(*wing["outer"], wing["count"])
    return outer, root + curve(*wing["inner"], len(outer) - 1 - len(root))


def bank():
    """The two edges of the pit, each with the inner side on the right hand."""
    return blade(LEFT)[1][7:2:-1], blade(RIGHT)[1][:7]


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


def slab(b, outline, z0, z1, part, cut=0.022):
    """Thick plate with a chamfered upper rim."""
    with solid(b):
        b.loft([[(x, y, z) for x, y in q] for q, z in ((outline, z0), (outline, z1 - cut), (shrink(outline, cut), z1))], part)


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


def toward(b, points, way, part):
    """Face whose front looks towards `way`."""
    import numpy as np

    q = np.array(points, float)
    if np.dot(sum(np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1)), way) < 0:
        points = points[::-1]
    f = b.face([b.bm.verts.new(p) for p in points], part)
    for e in f.edges:
        e.seam = True


def turned(a, r, z=0.0):
    a = math.radians(a)
    return r * math.cos(a), r * math.sin(a), z


def drum(b):
    """The body under the roof: a leaning wall in plain plates between ribs, as in the sprite. The bay takes the side towards +X."""
    b.bone = "drum"
    with b.at(loc=(*MIDDLE, 0)):
        for i in range(14):
            a0, a1 = 40 + 20 * i, 60 + 20 * i
            q = [turned(a0, 2.08, 0.02), turned(a1, 2.08, 0.02), turned(a1, 1.62, 1.14), turned(a0, 1.62, 1.14)]
            f = b.face([b.bm.verts.new(p) for p in q], "skirt")
            for e in f.edges:
                e.seam = True
        for a in (80, 100, 120, 280, 300, 320):  # the others would stand in the wings or the pit
            b.ridge((0, 0, 0), a, 0.13, [(2.17, 0.02), (2.16, 0.12), (1.70, 1.14)], [(2.00, 0.02), (1.98, 0.12), (1.52, 1.14)], "rib")
        # Beside the bay a pump: a lying motor with a flange on a plate, its round housing, and the pipe from there into the wall.
        with b.at(rot=(0, 0, 290)):
            b.box((2.20, 0.02, 0.06), (0.44, 0.80, 0.08), "frame", taper=0.012)
            with b.at(loc=(2.22, -0.30, 0.29), rot=(-90, 0, 0)):  # its axis runs along the wall
                b.lathe((0, 0, 0), [(0.0, -0.03, "steel"), (0.13, -0.03, "steel"), (0.155, 0.0, "steel"), (0.155, 0.36, "steel"), (0.20, 0.36, "frame"), (0.20, 0.43, "frame"), (0.11, 0.43, "steel"), (0.11, 0.47, "steel"), (0.20, 0.47, "tank"), (0.225, 0.50, "tank"), (0.225, 0.62, "tank"), (0.18, 0.66, "tank"), (0.0, 0.66, "tank")], 16)
            b.tube([(2.22, 0.26, 0.40), (2.22, 0.26, 0.62), (2.18, 0.26, 0.74), (2.08, 0.26, 0.82), (1.94, 0.26, 0.83), (1.72, 0.26, 0.83)], 0.085, 12, "steel")
            b.tube([(2.22, 0.26, 0.50), (2.22, 0.26, 0.56)], 0.125, 12, "frame", cap=True)


def roof(b, damaged):
    """A round collar, unbroken all the way, and sunk into it the roof: four pale plates in the middle, two fans on either
    side, a fan of ribs in front and a dark recess behind, as in the concept drawing."""
    b.bone = "roof"
    out, inn = RING
    with b.at(loc=(*MIDDLE, 0)):
        segs = 36
        b.lathe((0, 0, 0), [(1.50, UNDER, "joint"), (1.73, UNDER, "team"), (out, UNDER + 0.05, "team"), (out, 1.46, "ring"), (out - 0.03, 1.49, "ring"), (out - 0.03, TOP - 0.05, "ring"), (out - 0.08, TOP, "ring"), (inn + 0.05, TOP, "ring"), (inn, TOP - 0.05, "ring"), (inn, SUNK - 0.02, "ring")], segs)
        arc(b, [(1.54, 1.10), (1.69, 1.10), (1.69, UNDER + 0.01), (1.54, UNDER + 0.01)], 30, 330, 30, "joint")  # a gap in the shade under it, open over the doorway
        # The roof covers everything but the recess behind the hatch.
        x0, w, r = HATCH[0] - MIDDLE[0], HATCH[2], inn + 0.02
        end = 180 - math.degrees(math.asin(w / r))
        block(b, [turned(-end + 2 * end * k / 32, r)[:2] for k in range(33)] + [(x0, w), (x0, -w)], UNDER, SUNK, "roof")
        block(b, [(x0 + 0.02, w + 0.02)] + [turned(end + (360 - 2 * end) * k / 6, r)[:2] for k in range(7)] + [(x0 + 0.02, -w - 0.02)], 1.12, 1.18, "dark")
    x0, x1, w = HATCH
    m = (x0 + x1) / 2
    for i, (u0, u1, v0, v1) in enumerate(((x0, m, -w, 0), (m, x1, -w, 0), (x0, m, 0, w), (m, x1, 0, w))):
        slab(b, [(u0 + 0.018, v0 + 0.018), (u1 - 0.018, v0 + 0.018), (u1 - 0.018, v1 - 0.018), (u0 + 0.018, v1 - 0.018)], SUNK - 0.03, TOP - 0.02, "hatch", 0.035)
    for i, (x, y) in enumerate(FANS):
        if damaged and i == 0:
            continue
        b.lathe((x, y, SUNK), [(0.350, -0.02, "frame"), (0.350, 0.10, "frame"), (0.315, 0.125, "frame"), (0.285, 0.11, "bowl"), (0.265, 0.01, "bowl"), (0, 0.01, "bowl")], 20)
        b.lathe((x, y, SUNK), [(0.085, 0.01, "steel"), (0.065, 0.075, "steel"), (0, 0.085, "steel")], 8)
    # In front of the hatch ribs that open like a fan and fall towards the ring.
    far = MIDDLE[0] + inn - 0.12
    b.prism([(x1 + 0.03, -0.62, SUNK - 0.01), (far, -0.62, SUNK - 0.01), (far, 0.62, SUNK - 0.01), (x1 + 0.03, 0.62, SUNK - 0.01)], [(x1 + 0.03, -0.60, TOP - 0.03), (far, -0.60, SUNK + 0.02), (far, 0.60, SUNK + 0.02), (x1 + 0.03, 0.60, TOP - 0.03)], "dark", floor=True)
    for i in range(7):
        k = (i - 3) / 3
        b.beam((x1 + 0.05, 0.34 * k, TOP - 0.025), (far - 0.02, 0.54 * k, SUNK + 0.03), 0.085, 0.06, "grille")
    # A bar in the owner's colour carries the ring over the doorway.
    for y in (-0.36, 0.36):
        b.box((0.99, y, UNDER - 0.01), (0.18, 0.16, 0.12), "frame", taper=0.015, floor=True)


def claw(b, wing):
    """The end of a wing: a blunt piece of bare steel with three ribs, lower than the deck."""
    outer, inner = blade(wing)
    (x0, y0), (x1, y1) = outer[-1], inner[-1]
    d = math.hypot(x1 - x0, y1 - y0)
    ax, ay = (x1 - x0) / d, (y1 - y0) / d
    nx, ny = (ay, -ax) if ay * (outer[-1][0] - outer[-2][0]) - ax * (outer[-1][1] - outer[-2][1]) > 0 else (-ay, ax)
    m = ((x0 + x1) / 2, (y0 + y1) / 2)
    at = lambda u, s, z: (m[0] + ax * u * d / 2 + nx * s, m[1] + ay * u * d / 2 + ny * s, z)  # noqa: E731
    z = wing["level"]
    with solid(b):
        b.loft([[at(-0.84, s, 0.02), at(0.84, s, 0.02), at(0.84 * w, s, h), at(-0.84 * w, s, h)] if low is None else [at(-0.84 * w, s, 0.02), at(0.84 * w, s, 0.02), at(0.80 * w, s - low, h), at(-0.80 * w, s - low, h)] for s, w, h, low in ((-0.12, 1.0, z - 0.09, 0), (0.14, 0.94, z - 0.12, 0.0), (0.30, 0.80, z - 0.34, 0.06))], "claw")
    for u in (-0.50, 0.0, 0.50):
        b.beam(at(u, -0.05, z - 0.09), at(u * 0.96, 0.15, z - 0.115), 0.075, 0.09, "steel")


def rib_places(wing):
    """Where the ribs of a wing stand: (x, y, direction outwards), evenly along its line."""
    out = []
    for side, first, many in wing["ribs"]:
        line = blade(wing)[side == "inner"]
        for k in range(many):
            d = first + RIB * k
            for (x0, y0), (x1, y1) in zip(line, line[1:]):
                w = math.hypot(x1 - x0, y1 - y0)
                if d <= w:
                    turn = math.degrees(math.atan2(y1 - y0, x1 - x0))
                    x, y = x0 + (x1 - x0) * d / w, y0 + (y1 - y0) * d / w
                    body = round_(blade(wing)[0] + blade(wing)[1][::-1])
                    a = math.radians(turn + 90)
                    out.append((x, y, turn - 90 if inside(body, x + 0.05 * math.cos(a), y + 0.05 * math.sin(a)) else turn + 90))
                    break
                d -= w
    return out


def wing_(b, wing, wound=False):
    """A thick level deck with a chamfered rim on a wall that leans in below it, so that a shadow separates the two. The rim and the
    straight ribs below it are in the owner's colour."""
    z = wing["level"]
    b.bone = wing["bone"]
    outer, inner = blade(wing)
    line = round_(outer + inner[::-1])
    under = shrink(line, 0.09)
    with solid(b):
        b.loft([[(x, y, h) for x, y in q] for q, h in ((line, 0.02), (under, z - 0.20))], "wall", cap=False)
    with solid(b):
        b.loft([[(x, y, h) for x, y in q] for q, h in ((under, z - 0.21), (line, z - 0.19))], "joint", cap=False)
        b.loft([[(x, y, h) for x, y in q] for q, h in ((line, z - 0.19), (line, z - 0.045))], "team", cap=False)
        b.loft([[(x, y, h) for x, y in q] for q, h in ((line, z - 0.045), (shrink(line, 0.045), z))], "deck", top="deck")
    if wound:  # what shows through the holes: a floor and the far walls, seen from inside
        low = shrink(line, 0.13)
        toward(b, [(x, y, 0.36 * z) for x, y in low], (0, 0, 1), "inner")
        for (x0, y0), (x1, y1) in zip(low, low[1:] + low[:1]):
            toward(b, [(x0, y0, 0.02), (x1, y1, 0.02), (x1, y1, z - 0.06), (x0, y0, z - 0.06)], (y0 - y1, x1 - x0, 0), "inner")
    for i, (x, y, turn) in enumerate(rib_places(wing)):
        if wound and any(math.hypot((x - c[0]) / q[0], (y - c[1]) / q[1]) < 0.62 * size for c, size, q in BITES[:2]):
            b.ridge((x, y, 0), turn, 0.13, [(0.090, 0.02), (0.078, 0.24 + 0.09 * (i % 2))], [(-0.10, 0.02), (-0.10, 0.20 + 0.05 * (i % 3))], "rib")  # a stump
            continue
        b.ridge((x, y, 0), turn, 0.13, [(0.090, 0.02), (-0.015, z - 0.19)], [(-0.10, 0.02), (-0.20, z - 0.19)], "rib")
    if wing["claw"]:
        claw(b, wing)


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
        b.beam((0.86, 1.07 * s, 0.04), (0.86, 0.735 * s, UNDER - 0.04), 0.09, 0.10, "leg")
        (x0, y0, z0), (x1, y1, z1) = LEG
        girder(b, (x0, y0 * s, z0 + 0.06), (x1, y1 * s, z1), 0.27, 0.24, "leg", "frame")
        block(b, [(x0 - 0.22, s * (y0 - 0.20)), (x0 + 0.20, s * (y0 - 0.20)), (x0 + 0.20, s * (y0 + 0.22)), (x0 - 0.22, s * (y0 + 0.22))], 0.02, 0.14, "frame")
        b.box((x1 - 0.02, (y1 + 0.01) * s, z1 - 0.02), (0.30, 0.34, 0.20), "frame", taper=0.03, floor=True)
        # Folded arm under the rim, above and beside the way of the container; it carries the lamp.
        b.box((0.98, 0.68 * s, UNDER - 0.06), (0.24, 0.14, 0.20), "frame", taper=0.02, floor=True)
        b.beam((0.98, 0.67 * s, UNDER - 0.12), (1.34, 0.67 * s, UNDER - 0.21), 0.11, 0.13, "frame")
        b.box((1.36, 0.67 * s, UNDER - 0.19), (0.13, 0.13, 0.18), "dark", taper=0.02, floor=True)
    for x, y, z in LAMPS:
        with b.at(loc=(x - 0.04, y, z - 0.01), rot=(0, 72, 0)):
            b.lathe((0, 0, 0), [(0.062, -0.05, "steel"), (0.080, 0.0, "steel"), (0.080, 0.03, "steel"), (0.060, 0.03, "lamp"), (0.045, 0.06, "lamp"), (0, 0.072, "lamp")], 9)
    GRAB.fixed(b)


def arch(b, damaged):
    """The two bands behind the drum, the slopes of the pit between them and a bent pipe between two sockets."""
    wing_(b, LEFT, damaged)
    wing_(b, RIGHT)
    b.bone = "shell"
    (x0, y0), (x1, y1) = PIPE_ENDS
    z = BACK
    for x, y in PIPE_ENDS:
        b.lathe((x, y, z), [(0.21, -0.02, "frame"), (0.21, 0.045, "frame"), (0.17, 0.07, "frame"), (0.145, 0.02, "black"), (0, 0.02, "black")], 14)
    b.tube([(x0, y0, z), (x0, y0, z + 0.12)] + [(mix(x0, x1, k), mix(y0, y1, k), z + 0.21) for k in (0.12, 0.88)] + [(x1, y1, z + 0.12), (x1, y1, z)], 0.075, 9, "steel")
    for x, y in (CHIMNEY, SECOND):  # collars round the feet of the chimneys, which stand in the band at the point
        b.lathe((x, y, BACK), [(0.31, -0.06, "frame"), (0.31, 0.085, "frame"), (0.275, 0.115, "frame"), (0.20, 0.115, "frame")], 18)


def upright(b, x, y, r, line, part="tank", n=16):
    b.lathe((x, y, 0), [(r * k, z, name) for k, z, name in line], n)


def plant(b, damaged):
    """In the pit a tall banded tank, a small one and the pair of chimneys; behind the roof two ball tanks."""
    b.bone = "tanks"
    x, y = TANK
    block(b, [(-3.40, 0.10), (-2.20, -0.75), (-2.10, 0.86), (-3.14, 0.96)], 0.0, 0.40, "bay")
    band = lambda z: [(1.0, z, "steel"), (1.18, z + 0.03, "steel"), (1.18, z + 0.11, "steel"), (1.0, z + 0.14, "tank")]  # noqa: E731
    upright(b, x, y, 0.35, [(1.0, 0.30, "tank")] + band(1.24) + band(1.72) + [(1.0, 2.08, "cap"), (0.92, 2.22, "cap"), (0.72, 2.35, "cap"), (0.40, 2.43, "cap"), (0, 2.46, "cap")], n=18)
    b.tube([(x, y, 2.42), (x, y, 2.60), (x + 0.04, y - 0.09, 2.70), (x + 0.12, y - 0.27, 2.70), (x + 0.18, y - 0.40, 2.60), (x + 0.20, y - 0.45, 2.42), (x + 0.20, y - 0.45, 0.40)], 0.055, 8, "steel")
    b.beam((x + 0.13, y - 0.27, 1.58), (x + 0.21, y - 0.48, 1.58), 0.09, 0.06, "frame")
    x, y = SMALL
    b.lathe((x, y, 0), [(0.28, 0.30, "tank"), (0.28, 1.56, "tank"), (0.34, 1.60, "steel"), (0.34, 1.72, "steel"), (0.28, 1.76, "steel"), (0.25, 1.72, "tank"), (0, 1.73, "tank")], 16)
    b.tube([(x, y - 0.04, 1.68), (x, y - 0.04, 1.92), (x + 0.03, y + 0.03, 2.03), (x + 0.10, y + 0.22, 2.03), (x + 0.13, y + 0.34, 1.92), (x + 0.13, y + 0.36, 1.14)], 0.070, 9, "steel")
    # Two balls of copper with white caps, equal in size, each with a collar that leans outwards.
    b.bone = "balls"
    block(b, round_(DECK), 0.0, 0.14, "frame")
    slab(b, round_(shrink(round_(DECK), 0.07)), 0.12, 0.19, "dark")
    r, z = BALL
    for i, (x, y) in enumerate(BALLS):
        b.lathe((x, y, 0), [(0.40, 0.18, "frame"), (0.40, 0.30, "frame"), (0.33, 0.36, "tank"), (0.33, z - 0.70 * r, "tank")], 16)
        ball = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), "copper") for a in range(-56, 49, 13)]
        if damaged and i:
            first = len(b.bm.verts)
            b.lathe((x, y, z), [*ball, (0.52 * r, 0.80 * r, "torn"), (0.47 * r, 0.76 * r, "inner"), (0.60 * r, 0.20 * r, "inner"), (0, 0.10 * r, "inner")], 20)
            rng = random.Random(9)
            b.bm.verts.ensure_lookup_table()
            for v in b.bm.verts[first:]:
                if v.co.z > z + 0.70 * r:  # the lip is torn open, deepest towards the player
                    k = 0.5 + 0.5 * math.cos(math.atan2(v.co.y - y, v.co.x - x) + math.pi / 4)
                    v.co.z -= (0.03 + 0.14 * k) * rng.uniform(0.2, 1.0)
                    v.co.x, v.co.y = (c + (q - c) * rng.uniform(0.94, 1.16) for q, c in ((v.co.x, x), (v.co.y, y)))
        else:
            b.lathe((x, y, z), [*ball, (0.52 * r, 0.82 * r, "cap"), (0.52 * r, 1.04 * r, "cap"), (0.44 * r, 1.12 * r, "cap"), (0, 1.12 * r, "cap")], 20)
        with b.at(loc=(x, y, z + 0.05), rot=(0, 17, 55)):
            ring = [(1.07 * r + 0.075 * math.cos(math.tau * k / 8), 0.075 * math.sin(math.tau * k / 8), "collar") for k in range(9)]
            b.lathe((0, 0, 0), ring, 24)
    (x0, y0), (x1, y1) = BALLS
    # Thick pipes: between the balls, from the rear one to the band, from the front one down to the platform.
    b.tube([(x0 + 0.2, y0 + 0.05, z - 0.42), (x1 - 0.2, y1 - 0.05, z - 0.42)], 0.070, 9, "cap")
    b.tube([(x0 - 0.20, y0 - 0.10, z - 0.40), (-2.66, y0 - 0.10, z - 0.40), (-2.76, y0 - 0.20, z - 0.40), (-2.76, 1.02, z - 0.40)], 0.070, 9, "cap")
    b.bone = "chimneys"
    for i, (x, y) in enumerate((CHIMNEY, SECOND)):
        top = STACK - 0.26 * i
        foot = [(0.255, 1.0, "copper"), (0.245, 1.40, "copper"), (0.190, 2.02, "copper"), (0.160, 2.02, "cap")]
        flange = lambda z: [(0.160, z, "cap"), (0.205, z + 0.10, "cap"), (0.215, z + 0.105, "black"), (0.215, z + 0.165, "black"), (0.160, z + 0.170, "cap")]  # noqa: E731
        head = [(0.160, top - 0.24, "black"), (0.185, top - 0.22, "black"), (0.185, top - 0.03, "black"), (0.170, top, "black"), (0.125, top, "inner"), (0.115, top - 0.22, "inner"), (0, top - 0.22, "inner")]
        if damaged and i:
            first = len(b.bm.verts)
            b.lathe((x, y, 0), foot + flange(2.24) + [(0.160, 2.62, "torn"), (0.120, 2.60, "inner"), (0.110, 2.30, "inner"), (0, 2.30, "inner")], 16)
            rng = random.Random(4)
            b.bm.verts.ensure_lookup_table()
            for v in b.bm.verts[first:]:
                if v.co.z > 2.55:
                    v.co.z -= 0.16 * rng.random()
            with b.at(loc=(x + 0.01, y - 0.02, 2.55), rot=(27, 4, 0)):  # the broken end leans on the other chimney
                b.lathe((0, 0, 0), [(0.0, 0.05, "inner"), (0.12, 0.0, "torn"), (0.160, 0.02, "cap"), (0.160, 0.14, "cap"), (0.165, 0.38, "black"), (0.185, 0.40, "black"), (0.185, 0.58, "black"), (0.125, 0.60, "inner"), (0, 0.45, "inner")], 16)
        else:
            b.lathe((x, y, 0), foot + flange(2.24) + flange(2.72) + head, 16)
    b.beam((CHIMNEY[0] + 0.02, CHIMNEY[1] + 0.08, 2.14), (SECOND[0] - 0.02, SECOND[1] - 0.08, 2.14), 0.13, 0.09, "frame")


def yard(b):
    """In the hollow of the far wing two pipes with flanges and a valve wheel come out of the wall and go into the ground; on the wing a mast."""
    b.bone = "far"
    x, y = 0.80, 1.86
    b.lathe((x, y, LEVEL), [(0.13, -0.02, "frame"), (0.13, 0.08, "frame"), (0.075, 0.11, "leg"), (0.075, 0.62, "steel"), (0.055, 0.66, "steel"), (0.055, 1.02, "black"), (0.080, 1.04, "black"), (0.080, 1.20, "steel"), (0, 1.22, "steel")], 10)
    for k in (0, 1):
        x, y = 1.42 + 0.30 * k, 1.78 + 0.22 * k
        d = 0.34 - 0.10 * k  # back to the wall
        b.tube([(x - 0.62 * d - 0.10, y + d + 0.16, 0.56), (x - 0.30 * d, y + 0.5 * d, 0.56), (x - 0.02, y + 0.03, 0.53), (x, y, 0.44), (x, y, 0.02)], 0.090, 12, "cap")
        b.lathe((x, y, 0), [(0.17, 0.02, "frame"), (0.17, 0.09, "frame"), (0.10, 0.09, "frame")], 14)
        b.lathe((x, y, 0), [(0.09, 0.20, "tank"), (0.145, 0.20, "tank"), (0.145, 0.34, "tank"), (0.09, 0.34, "tank")], 14)
        with b.at(loc=(x + 0.13, y - 0.13, 0.27), rot=(0, 90, -45)):  # the wheel, towards the player
            b.lathe((0, 0, 0), [(0.030, -0.09, "steel"), (0.030, 0.06, "steel"), (0.115, 0.06, "claw"), (0.125, 0.075, "claw"), (0.115, 0.09, "claw"), (0, 0.10, "claw")], 12)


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


def ruin(b):
    """Three holes with something dark and broken beams in them, and what fell down."""
    from gdi_silo import hole, tidy

    b.bone = "roof"
    # Beside the bay the roof is open down into the drum.
    hold = [spot(a, 1.50)[:2] for a in range(216, 326, 12)]
    toward(b, [(x, y, 0.86) for x, y in hold], (0, 0, 1), "inner")
    toward(b, [(*hold[0], 0.86), (*hold[-1], 0.86), (*hold[-1], 1.46), (*hold[0], 1.46)], (0, -1, 0), "inner")
    for part, (at, size, wide), down, seed in (("deck team joint wall", BITES[0], (0, 0.03, -0.045), 5), ("deck team joint wall", BITES[1], (0.02, 0.03, -0.045), 8), ("ring team roof joint", BITES[2], (0, 0.02, -0.050), 12)):
        hole(b, part, at, size, down, seed, 0.13, stretch=wide)
    tidy(b, ("deck", "team", "joint", "wall", "ring", "roof", "torn"), 0.30)
    for bone, p, q, w in (("near", (-1.05, -1.86, 0.74), (-0.85, -2.60, 0.70), 0.085), ("near", (-0.30, -1.90, 0.76), (-0.42, -2.42, 0.58), 0.075), ("near", (-1.02, -2.12, 0.71), (-0.10, -2.22, 0.73), 0.07),
                          ("shell", (-2.70, -0.80, 1.06), (-2.96, -1.12, 1.00), 0.08),
                          ("roof", (-1.56, -0.72, 1.42), (-1.32, -1.50, 1.28), 0.085), ("roof", (-0.95, -0.86, 1.40), (-1.02, -1.36, 1.22), 0.075)):
        b.bone = bone
        b.beam(p, q, w, w, "beam")
    b.bone = "roof"
    with b.at(loc=(FANS[0][0] - 0.10, FANS[0][1] - 0.04, 1.02), rot=(24, 18, 0)):  # the fan fell in
        b.lathe((0, 0, 0), [(0.31, -0.05, "frame"), (0.31, 0.06, "frame"), (0.27, 0.07, "frame"), (0.25, 0.0, "bowl"), (0, 0.0, "bowl")], 16)
    # The cap of the ball tank rolled down onto the wing.
    b.bone = "far"
    with b.at(loc=(0.30, 2.16, LEVEL + 0.10), rot=(14, 8, 0)):
        b.lathe((0, 0, 0), [(0.0, -0.10, "cap"), (0.25, -0.10, "cap"), (0.25, 0.04, "cap"), (0.20, 0.08, "cap"), (0, 0.08, "cap")], 16)
    b.bone = "pad"
    # A piece of the deck and the broken ribs on the ground below the near wing.
    with b.at(loc=(-0.95, -2.92, 0.02), rot=(6, -5, 20)):
        b.prism([(-0.22, -0.14, 0), (0.18, -0.18, 0), (0.25, 0.06, 0), (-0.05, 0.16, 0)], [(-0.21, -0.13, 0.045), (0.17, -0.17, 0.045), (0.24, 0.05, 0.045), (-0.05, 0.15, 0.045)], "deck", floor=True)
    b.box((-0.36, -3.06, 0.06), (0.50, 0.12, 0.11), "rib", yaw=-14, taper=0.012)
    b.box((-1.36, -2.70, 0.05), (0.30, 0.12, 0.10), "rib", yaw=48, taper=0.012)
    for x, y, s, yaw, part in ((0.10, -3.02, 0.10, 20, "deck"), (-1.62, -2.66, 0.08, 70, "wall"), (-3.20, -1.62, 0.12, 30, "deck"), (-2.92, -1.78, 0.08, 60, "wall"), (3.30, 0.80, 0.10, 10, "pad"), (3.12, 1.05, 0.07, 70, "pad")):
        b.box((x, y, 0.02 + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)


def body(b, damaged):
    ground(b, damaged)
    drum(b)
    bay(b)
    roof(b, damaged)
    wing_(b, NEAR, damaged)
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
                "tanks": Bone((0, 0, 0), late(2.75, 6.5, 11.5)), "balls": Bone((0, 0, 0), late(2.3, 8.0, 12.0)), "chimneys": Bone((0, 0, 0), late(3.5, 8.5, 14.0)), "roof": Bone(zero, cover),
                "shell": Bone(zero, sweep(8.5, 12.5)), "far": Bone(zero, sweep(10.0, 14.0)), "near": Bone(zero, sweep(11.5, 15.5))}



# --- Paint. Colours and wear come from materials.py and materials_gdi.py; here is only what lies where.

def one_of(sel, inside):
    """Selection within a selection."""
    import numpy as np

    out = np.zeros(len(sel), bool)
    out[np.flatnonzero(sel)[inside]] = True
    return out


def rusty(t, sel, w):
    """Rust on bare steel: brown, not the pink that thin red over grey gives in the game."""
    import materials as m
    import numpy as np
    from paint_lib import mix

    c = m.shade(np.broadcast_to(m.P["rust"], (int(sel.sum()), 3)), -3)
    t.col[sel] = mix(t.col[sel], c * np.array((0.92, 1.0, 0.72), np.float32), np.clip(w * 1.15, 0, 0.92))
    t.rough[sel] = mix(t.rough[sel], np.float32(0.88), w)
    t.metal[sel] *= 1 - np.clip(w * 1.3, 0, 1)


def paint_walls(t):
    """Drum and wings below their decks: grey steel sheets between the ribs, one joint half way up, washed by rain and dusty at the foot."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import mix, noise, step

    p = t.p
    s = t["wall skirt"]
    m.coat(t, s, "steel_dark", 7)
    z = p[s, 2]
    high = np.where(t["skirt"][s], 1.14, np.where(p[s, 0] < -1.95, BACK - 0.20, LEVEL - 0.20))
    g.bare_steel(t, s, 21, down=high - z, streak=0.45, dark=0.55)
    m.darken(t, s, 15 * (noise(p[s], (1.5, 1.5, 2.2), 4, 17) - 0.5))
    m.seam(t, s, z - 0.52 * high)
    m.runs(t, s, p[s, 0] + 0.7 * p[s, 1], z, high - z, 0.55)
    m.runs(t, s, p[s, 0] + 0.7 * p[s, 1], z, np.where(z < 0.52 * high, 0.52 * high - z, 9), 0.30)
    rusty(t, s, 0.40 * step(0.60, 0.70, noise(p[s], (9, 9, 2.4), 4, 18)))
    # Olive dust, as on the walls of the sprite.
    w = step(0.36, 0.02, z + 0.34 * (noise(p[s], 3.6, 5, 19) - 0.5))
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["gdi_olive"], (len(z), 3)), -7 + 12 * (noise(p[s], 9, 3, 20) - 0.5)), 0.72 * w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)


def paint_team(t):
    """The owner's colour: ribs, the rims of the wings and the band below the ring. Worn in soft fields, muddy at the foot of the ribs."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    s = t["rib team"]
    m.coat(t, s, "team", 15)
    m.weathered(t, s, 0.08)
    p = t.p[s]
    m.darken(t, s, 13 * (noise(p, 2.2, 4, 171) - 0.5) + 6 * (noise(p, (14, 14, 3), 4, 172) - 0.5))
    s = t["team"]
    p = t.p[s]
    a = np.degrees(np.arctan2(p[:, 1] - MIDDLE[1], p[:, 0] - MIDDLE[0]))
    off = np.abs((a / 40) % 1 - 0.5) * math.radians(40) * RING[0]
    m.seam(t, s, np.where(p[:, 2] > UNDER - 0.02, off, 9))
    s = t["rib"]
    p = t.p[s]
    lying = np.min([np.hypot(p[:, 0] - a, p[:, 1] - c) for a, c in ((-0.36, -3.06), (-1.36, -2.70))], axis=0) < 0.30  # broken off
    w = step(0.30, 0.02, p[:, 2] + 0.32 * (noise(p, 4.5, 5, 173) - 0.5) + 0.22 * lying)
    t.col[s] = mix(t.col[s], rgb(66, 54, 38), 0.90 * step(0.05, 0.75, w))
    t.team[s] *= 1 - step(0.45, 0.90, w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)


def paint_decks(t):
    """The level tops of the wings: few wide plates whose joints run across, in the widest a joint along it, and the emblem on the near one."""
    import materials as m
    import numpy as np

    s = t["deck"]
    m.coat(t, s, "gdi_main", 6)
    s = s & (t.n[:, 2] > 0.8)
    p = t.p[s]
    done = np.zeros(len(p), bool)
    for wing in (RIGHT, LEFT, FAR, NEAR):
        outer, inner = blade(wing)
        here = np.flatnonzero(~done & (np.abs(p[:, 2] - wing["level"]) < 0.05) & within(round_(outer + inner[::-1]), p))
        done[here] = True
        near, plate = np.full(len(here), 9.0, np.float32), np.zeros(len(here), int)
        for k in wing["joints"]:
            a, c = np.array(outer[k]), np.array(inner[k])
            d = (c - a) / np.linalg.norm(c - a)
            q = p[here, :2] - a
            off = q[:, 0] * d[1] - q[:, 1] * d[0]
            ahead = np.array(outer[k + 1]) - a if k + 1 < len(outer) else a - np.array(outer[k - 1])
            off = off * np.sign(ahead[0] * d[1] - ahead[1] * d[0])
            plate += off > 0
            near = np.minimum(near, np.abs(off))
        if wing["branch"]:  # from one joint to the next
            index, w = wing["branch"]
            k0, k1 = wing["joints"][index - 1], wing["joints"][index]
            line = [np.array(outer[k]) * (1 - w) + np.array(inner[k]) * w for k in range(k0, k1 + 1)]
            q, along = p[here, :2], np.full(len(here), 9.0, np.float32)
            for a, c in zip(line, line[1:]):
                k = np.clip((q - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
                along = np.minimum(along, np.linalg.norm(q - a - k[:, None] * (c - a), axis=1))
            near = np.minimum(near, np.where(plate == index, along, 9))
        sel = np.zeros(len(s), bool)
        sel[np.flatnonzero(s)[here]] = True
        for i, (name, tone) in enumerate(wing["deck"]):
            m.coat(t, one_of(sel, plate == i), name, tone, 30 + 7 * i + len(outer))
        m.settled(t, sel, near)
        m.seam(t, sel, near, "roof")


def paint_badge(t):
    """The emblem on the near wing, inside one plate: dark disc and dark eagle, the fields round it pale and without the yellow of the plate.
    Goes over the wear of the plate and has half as much of its own."""
    import materials as m
    import numpy as np
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    s = t["deck"] & (t.n[:, 2] > 0.8) & (t.p[:, 2] < 1.0) & (t.p[:, 1] < -1.2)
    p = t.p[s]
    cx, cy, size, turn = BADGE
    ax, ay = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    a, c = 0.5 + ((p[:, 0] - cx) * ax + (p[:, 1] - cy) * ay) / size, 0.5 + ((p[:, 1] - cy) * ax - (p[:, 0] - cx) * ay) / size
    worn = 1 - 0.55 * step(0.64, 0.70, noise(p, 11, 4, 77))
    t.col[s] = mix(t.col[s], m.P["gap"], 0.94 * stamp(gdi_disc(), a, c) * worn)
    pale = m.shade(np.broadcast_to(m.P["steel"], (len(p), 3)), 7 + 10 * (noise(p, 6, 4, 78) - 0.5))
    t.col[s] = mix(t.col[s], pale, 0.94 * stamp(gdi_emblem(), a, c) * worn)


def within(line, p):
    """Whether texels lie in an outline of any shape, seen from above."""
    import numpy as np

    hit = np.zeros(len(p), bool)
    for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
        cross = (y0 > p[:, 1]) != (y1 > p[:, 1])
        if y0 != y1:
            hit ^= cross & (p[:, 0] < x0 + (p[:, 1] - y0) / (y1 - y0) * (x1 - x0))
    return hit


def paint_roof(t):
    """The round collar in eight long plates with a dark slot in every other one, and the sunken roof with one joint between the fans."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    level = t.n[:, 2] > 0.8
    s = t["ring"]
    m.coat(t, s, "gdi_light", 4)
    a, r = np.degrees(np.arctan2(y[s] - MIDDLE[1], x[s] - MIDDLE[0])) % 360, np.hypot(x[s] - MIDDLE[0], y[s] - MIDDLE[1])
    k = (a + 20) / 45
    for i, (name, tone) in enumerate((("gdi_light", 4), ("gdi_sand", 7), ("gdi_main", 7), ("gdi_light", 1), ("gdi_sand", 10), ("gdi_light", 5), ("gdi_main", 9), ("gdi_sand", 5))):
        m.coat(t, one_of(s, np.floor(k).astype(int) % 8 == i), name, tone, 60 + i)
    off = np.abs((k + 0.5) % 1 - 0.5) * math.radians(45) * r
    m.settled(t, s, off, 0.40)
    m.seam(t, s, off, "roof")
    slot = np.where(np.floor(k).astype(int) % 2 == 0, np.abs(k % 1 - 0.5) * math.radians(45) * r, 9)
    m.darken(t, s, 38 * step(0.170, 0.158, slot) * step(0.030, 0.022, np.abs(r - (RING[0] + RING[1]) / 2 + 0.01)) * level[s])
    s = t["roof"]
    m.coat(t, s, "gdi_main", 3)
    s = s & level
    u, v = x[s], y[s]
    m.plates(t, s, u, v, [(-9, -0.66, -9, 0, "gdi_main", 5), (-0.66, 9, -9, 0, "gdi_dark", 12), (-9, -0.66, 0, 9, "gdi_sand", 3), (-0.66, 9, 0, 9, "gdi_main", 3)], "roof")
    off = np.min([np.hypot(u - a, v - c) for a, c in FANS], axis=0) - 0.35
    m.smudge(t, s, "soot", 0.50 * step(0.17, 0.0, off + 0.08 * (noise(t.p[s], 7, 3, 71) - 0.5)))
    m.smudge(t, s, "mud", 0.40 * step(0.22, 0.02, RING[1] - np.hypot(u - MIDDLE[0], v) + 0.2 * (noise(t.p[s], 5, 4, 72) - 0.5)))


def copper(t):
    """The balls and the feet of the chimneys: copper-red primer, darker below the belt, washed down from the caps."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    s = t["copper"]
    m.coat(t, s, "gdi_red", 2)
    q = t.p[s]
    m.retint(t, s, to=(47, 26))
    m.darken(t, s, 14 * (noise(q, 2.2, 4, 51) - 0.5) + 7 * step(0.52, 0.66, noise(q, (12, 12, 2), 4, 52)) - 9 * step(0.56, 0.68, noise(q, (7, 7, 3), 4, 53)))
    ball = np.min([np.hypot(x[s] - a, y[s] - c) for a, c in BALLS], axis=0) < 0.6
    m.smudge(t, s, "soot", 0.45 * ball * step(BALL[1] + 0.12, BALL[1] - 0.28, z[s] + 0.25 * (noise(q, 6, 3, 54) - 0.5)))


def claws(t):
    """The blunt ends of the wings, bare steel, and the red wheels of the valves. After grabber.paint(), whose hook has the same name."""
    import materials as m
    import materials_gdi as g
    from paint_lib import noise, step

    s = t["claw"]
    q = t.p[s]
    m.coat(t, s, "steel_dark", -3)
    g.bare_steel(t, s, 53, streak=0.5, dark=0.5)
    m.darken(t, s, 12 * step(0.40, 0.05, q[:, 2] + 0.3 * (noise(q, 5, 4, 55) - 0.5)))
    s = one_of(s, (q[:, 1] > 0) & (q[:, 1] < 2.15))
    m.coat(t, s, "gdi_red", 8)
    m.foot(t, t["claw leg"], 0.0, 0.30, k=0.6)


def paint_steel(t, damaged):
    """Everything that is no paint: legs, frames, pipes, tanks, chimneys, fans, hatch, grille, claws."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import line, mix, noise, step

    x, y, z = t.p.T
    m.coat(t, t["joint dark"], "gap", 5)
    m.coat(t, t["frame"], "machinery", 11)
    m.coat(t, t["black"], "machinery", -3)
    m.coat(t, t["bay"], "steel_dark", -24)
    s = t["leg"]
    m.coat(t, s, "steel_dark", -8)
    q = t.p[s]
    rusty(t, s, 0.80 * step(0.50, 0.60, 0.7 * noise(q, (9, 9, 2.6), 4, 65) + 0.3 * noise(q, 26, 3, 64)))
    m.smudge(t, s, "soot", 0.60 * step(0.54, 0.68, noise(q, (8, 8, 2), 4, 66)))
    for part, name, tone, seed, streak, dark in (("steel", "steel", 2, 31, 0.7, 0.7), ("tank", "steel_dark", 1, 41, 0.7, 0.6), ("collar", "steel_dark", 6, 43, 0.4, 0.4), ("cap", "steel_light", 6, 47, 0.45, 0.4), ("grille", "steel_dark", 6, 49, 0.3, 0.4)):
        s = t[part]
        m.coat(t, s, name, tone)
        g.bare_steel(t, s, seed, streak=streak, dark=dark)
    copper(t)
    # Fans: eight curved blades in a dark bowl.
    s = t["bowl"]
    m.coat(t, s, "gap")
    for fx, fy in FANS:
        here = s & (np.hypot(x - fx, y - fy) < 0.315)
        dx, dy = x[here] - fx, y[here] - fy
        r, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
        k = ((a + 120 * r) / 45) % 1
        one = step(0.04, 0.12, k) * step(0.72, 0.60, k) * step(0.262, 0.250, r)
        c = m.shade(np.broadcast_to(m.P["steel_dark"], (len(k), 3)), -18 + 24 * k + 6 * np.cos(np.radians(a + 45)))
        t.col[here] = mix(t.col[here], c, one)
        t.h[here] += 0.014 * one * k
        t.rough[here] = 0.9 - 0.45 * one
        t.ao[here] = np.maximum(t.ao[here], 0.75)
    # The hatch: four sheets of bare steel, brushed lengthwise, a little rust from the rims.
    s = t["hatch"]
    u, w = x[s] - (HATCH[0] + HATCH[1]) / 2, y[s]
    q = t.p[s]
    m.coat(t, s, "steel", 0)
    m.darken(t, s, 22 * (noise(q, (2.4, 1.5, 1), 4, 41) - 0.5) + 11 * (noise(q, (5, 48, 5), 3, 42) - 0.5) - 4 * (u * w > 0))
    rusty(t, s, 0.60 * step(0.605, 0.665, 0.6 * noise(q, 13, 4, 43) + 0.4 * noise(q, 2.6, 3, 44)))
    m.smudge(t, s, "soot", 0.38 * step(0.55, 0.67, noise(q, (3.2, 7, 1), 4, 45)))
    s = t["inner"]
    m.coat(t, s, "gap")
    m.darken(t, s, -14 * step(0.3, 0.6, noise(t.p[s], 3, 3, 9)) + 14 * line(z[s], 0.085, 0.036))
    m.rubbed(t, t["frame black leg"])
    s = t["frame tank leg collar"]
    m.smudge(t, s, "stain", 0.30 * step(0.54, 0.70, noise(t.p[s], (6, 6, 1.6), 4, 14)))
    # Smoke has blackened the mouths of the chimneys.
    s = t["cap black"] & (x < -3.0) & (z > 2.0)
    m.smudge(t, s, "soot", 0.70 * step(STACK - 0.75, STACK - 0.25, z[s] + 0.4 * (noise(t.p[s], (8, 8, 3), 4, 73) - 0.5)))
    # The platform of the ball tanks, ribbed.
    s = t["dark"] & (t.n[:, 2] > 0.7) & (z < 0.25) & (y > 0.9)
    m.coat(t, s, "machinery", 9)
    m.smudge(t, s, "stain", 0.45 * step(0.50, 0.66, noise(t.p[s], 2.4, 4, 82)))
    m.darken(t, s, 14 * line(x[s], 0.115, 0.050))
    t.h[s] -= 0.012 * line(x[s], 0.115, 0.050)


def tyres(t, s, k):
    """Where the wheels of the harvester run: two narrow, faded lines from the bay straight to the rim, two more pairs turn off."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    p = t.p[s]
    u, v = p[:, 0], p[:, 1]
    dark = np.zeros(len(u))
    for i, (turn, much) in enumerate(((0.0, 1.0), (0.17, 0.62), (-0.21, 0.50))):
        away = np.maximum(u - 1.75, 0)
        middle, slope = turn * away**1.7, turn * 1.7 * away**0.7
        for side in (-0.42, 0.42):
            off = np.abs(v - middle - side) / np.sqrt(1 + slope**2)
            q = np.stack([u, v - middle, 0 * u + i + side], 1).astype(np.float32)
            faded = 0.45 + 0.55 * step(0.36, 0.60, noise(q, (1.3, 5, 1), 3, 83 + i))
            dark = np.maximum(dark, much * faded * (0.85 * step(0.062, 0.040, off) * (0.75 + 0.5 * noise(q, (9, 60, 1), 2, 84)) + 0.22 * step(0.15, 0.05, off)))
    m.smudge(t, s, "soot", np.clip(k * dark, 0, 1).astype(np.float32))


def paint_ground(t, damaged):
    """The slab with the traffic of the harvester, the striped field, the floor of the room."""
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, step

    s = t["pad"]
    m.concrete(t, s)
    m.darken(t, s & (t.n[:, 2] < 0.8), 16)
    s = s & (t.n[:, 2] > 0.8)
    p = t.p[s]
    u, v, _ = p.T
    e, rim = np.array(PAD, np.float32), np.full(len(p), 9.0)
    for a, c in zip(e, np.roll(e, -1, 0)):
        d = (c - a) / np.linalg.norm(c - a)
        rim = np.minimum(rim, np.abs((u - a[0]) * d[1] - (v - a[1]) * d[0]))
    m.concrete(t, s, rim)
    m.retint(t, s, -4, 0.95)
    m.darken(t, s, -4)
    tyres(t, s, 0.50)
    for a, c, size in ((3.10, 0.12, 0.17), (2.95, -0.75, 0.10), (1.50, -2.30, 0.13)):
        d = np.hypot((u - a) * 0.8, v - c) + 0.42 * (noise(p, 5, 5, 77) - 0.5)
        m.smudge(t, s, "soot", 0.60 * step(size, size * 0.4, d))
    # Dust of Tiberium, where the load was shaken: traces only, dull.
    d = np.hypot(u - 2.95, np.abs(v) - 0.95) + 0.9 * (noise(p, 3.6, 4, 78) - 0.5)
    t.col[s] = mix(t.col[s], np.array((0.33, 0.40, 0.20), np.float32), 0.30 * step(0.42, 0.10, d) * step(0.45, 0.60, noise(p, 16, 3, 79)))
    # Lies open for a while in the buildup.
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    s = t["strip"]
    m.concrete(t, s)
    m.retint(t, s, -8, 0.70)
    m.darken(t, s, 6)
    u, v = t.p[s, 0], t.p[s, 1]
    # Worn down to the concrete, most where the wheels pass, drawn out the way they run.
    wheel = step(0.26, 0.05, np.abs(np.abs(v) - 0.42))
    q = np.stack([u, v, 0 * u], 1).astype(np.float32)
    gone = step(0.565, 0.605, 0.7 * noise(q, (3.2, 13, 1), 5, 15) + 0.3 * noise(q, (22, 40, 1), 3, 16) + 0.075 * wheel - 0.02)
    m.stripes(t, s, (u - v) * 0.707 - 0.158, (1 - 0.92 * gone).astype(np.float32), 0.50, 0.0)
    m.smudge(t, s, "mud", 0.30 * wheel * step(0.44, 0.62, noise(q, (1.6, 9, 1), 4, 17)))
    tyres(t, s, 0.62)
    s = t["floor"]
    m.coat(t, s, "machinery", 2)
    m.darken(t, s, 10 * line(t.p[s, 0], 0.13, 0.03))
    m.smudge(t, s, "mud", 0.55 * step(0.46, 0.62, noise(t.p[s], 2.6, 4, 45)))


def paint(t, variant):
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if variant == "flame":
        return paint_flame(t)
    if variant.startswith("container"):
        grabber.load_paint(t)
        grabber.paint(t, (60, 58, 60), (172, 120, 44), worn=variant.endswith("damaged"))
        return
    damaged = variant == "damaged"
    y, n = t.p[:, 1], t.n
    paint_steel(t, damaged)
    paint_walls(t)
    paint_decks(t)
    paint_roof(t)
    team, paint_ = t["team rib"], t["roof ring deck"]
    top = paint_ & (n[:, 2] > 0.8)
    g.hull_light(t, paint_, 1.0)
    # The specks and streaks of the wear gather in corners and in a few fields; elsewhere the paint is calmer.
    calm = t.col[paint_].copy()
    g.hull_wear(t, paint_, 131, (0.4 * step(0.8, 0.4, t.ao[paint_])).astype(np.float32), 0.9)
    where = np.clip(0.16 + 0.45 * step(0.75, 0.45, t.ao[paint_]) + 0.75 * step(0.53, 0.64, noise(t.p[paint_], 1.5, 3, 137)), 0, 1)
    t.col[paint_] = mix(calm, t.col[paint_], where.astype(np.float32))
    # Fields where the sun has eaten the paint, chalky or dull.
    p = t.p[top]
    m.darken(t, top, -6 * step(0.53, 0.63, noise(p, (1.6, 2.4, 1), 5, 141)) + 9 * step(0.54, 0.64, noise(p, (2.6, 1.5, 1), 5, 142)))
    m.smudge(t, top, "gdi_brown", 0.25 * step(0.55, 0.68, noise(p, 3.3, 5, 143)))
    m.flakes(t, paint_, "heavy", size=0.7)
    paint_team(t)
    some = team.copy()  # the owner's colour is chipped only in a few places, never in a row along an edge
    some[team] = noise(t.p[team], 1.7, 3, 139) > 0.58
    m.flakes(t, some, k=0.4, size=0.5)
    m.chips(t, paint_ | some, size=0.6)
    g.nicks(t, paint_ | some, 151)
    m.grime(t, paint_ | t["hatch"], 0.40)
    grabber.paint(t, (60, 58, 60), (172, 120, 44), worn=damaged)
    claws(t)
    paint_badge(t)
    m.contact(t, ~t["lamp pad strip floor"], 0.32)
    m.finish(t, ~t["pad strip floor lamp torn inner bowl beam wall skirt"], 0.8)
    m.finish(t, t["wall skirt"], 0.45)  # less ink: the ribs stand close, and nothing but black would be left between them
    steel = t["steel tank hatch frame black skirt wall cap leg grille claw collar"]
    m.retint(t, steel, strong=0.75)
    t.col[steel] *= np.array((1.015, 1.0, 0.955), np.float32)  # the light of the game is bluish: neutral there
    t.metal[steel] = np.minimum(t.metal[steel], 0.3)
    t.metal[paint_ | team] = np.minimum(t.metal[paint_ | team], 0.3)
    s = t["hatch"]
    t.rough[s] = np.clip(t.rough[s], 0.36, 0.9)
    s = t["copper"]  # matt: a shine turns this red into pink
    t.rough[s], t.metal[s] = np.maximum(t.rough[s], 0.74), 0
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(248, 246, 238), rgb(250, 240, 214), 0.3, 0
    if damaged:
        s = t["lamp"] & (y < 0)
        t.col[s], t.glow[s] = rgb(60, 58, 54), 0
    paint_ground(t, damaged)
    s = t["torn"]
    q = t.p[s]
    m.coat(t, s, "steel_dark", -13)
    m.darken(t, s, 14 * (noise(q, 9, 4, 8) - 0.5))
    rusty(t, s, 0.60 * step(0.49, 0.62, noise(q, 6, 4, 9)))
    t.col[s] = mix(t.col[s], m.P["steel_dark"], 0.60 * step(0.60, 0.66, noise(q, 10, 4, 10)))
    t.rough[s], t.metal[s] = 0.8, 0
    s = t["beam"]
    q = t.p[s]
    m.coat(t, s, "steel_dark", -18)
    m.darken(t, s, 22 * (noise(q, 8, 4, 61) - 0.5))
    rusty(t, s, 0.75 * step(0.45, 0.58, noise(q, 6, 4, 62)))
    m.smudge(t, s, "soot", 0.70 * step(0.52, 0.66, noise(q, 4.5, 4, 63)))
    t.rough[s], t.metal[s] = 0.8, 0
    if damaged:
        paint_damage(t)


def paint_damage(t):
    """Burnt round the wounds, with a few cracks that start there; everything else stays as in the whole building."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step
    from scipy.spatial import cKDTree

    x, y, z = t.p.T
    level = t.n[:, 2] > 0.7
    s = t["pad"] & level
    cracks(t, s, (x[s], y[s]), ((2.35, -2.30, 1.5, 3), (3.20, 0.85, 0.8, 3)), 5, 0.030)
    s = t["deck"] & level & (y < 0)
    cracks(t, s, (x[s], y[s]), ((-0.75, -2.42, 0.62, 5), (-2.98, -1.02, 0.55, 5)), 7, 0.020)
    s = t["ring roof"] & level
    cracks(t, s, (x[s], y[s]), ((-1.20, -1.36, 0.85, 5),), 3, 0.020)
    wound = t["torn"] & (z > 0.2)
    d = np.minimum(cKDTree(t.p[wound][::5]).query(t.p, distance_upper_bound=0.7, workers=8)[0], 9)
    s = t["deck roof ring wall skirt hatch frame copper cap black"]
    m.smudge(t, s, "soot", 0.80 * step(0.26, 0.01, d[s] + 0.30 * (noise(t.p[s], 5, 5, 34) - 0.5)))
    # A soft veil of smoke keeps the owner's colour; only the burnt edge itself loses it, dark first and then the mask.
    s = t["team rib"]
    m.darken(t, s, 20 * step(0.36, 0.02, d[s] + 0.22 * (noise(t.p[s], 4, 4, 36) - 0.5)) * (0.55 + 0.9 * noise(t.p[s], 16, 3, 37)))
    w = step(0.085, 0.005, d[s] + 0.10 * (noise(t.p[s], 13, 4, 38) - 0.5))
    t.col[s] = mix(t.col[s], rgb(24, 22, 20), 0.92 * step(0.0, 0.55, w))
    t.team[s] *= 1 - step(0.55, 0.95, w)
    s = t["torn"] & (z > 0.05)
    m.smudge(t, s, "soot", 0.60 * step(0.56, 0.70, noise(t.p[s], 5, 3, 35)))
    # Floor and walls of the holes: black, with a little rust and dust where something fell.
    s = t["inner"] & ~((np.abs(y) < 0.5) & (x > -1.0) & (z < 0.9))
    q = t.p[s]
    m.coat(t, s, "gap", -4)
    rusty(t, s, 0.40 * step(0.57, 0.66, noise(q, 7, 4, 36)))
    m.smudge(t, s, "mud", 0.35 * step(0.58, 0.68, noise(q, 11, 4, 37)))


def paint_flame(t):
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, s = t.p, t["flame"]
    z = p[:, 2] - STACK
    k = step(-0.05, 0.75, z + 0.25 * (noise(p, 7, 3, 4) - 0.5))
    c = mix(np.broadcast_to(rgb(255, 214, 120), (len(p), 3)), rgb(232, 96, 22), step(0.0, 0.5, k))
    c = mix(c, rgb(120, 26, 10), step(0.5, 1.0, k))
    t.col[s], t.glow[s], t.rough[s] = (c * 0.35)[s], c[s], 1.0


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


# --- Not used here any more: gdi_radar.py paints with it.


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
