"""Nod War Factory, 4x3 cells: a low bunker of dark plates with windows painted on its wall, a paved yard in front. Units leave towards +X.

After Westwood's drawing (CONCEPTB: girders over an open pit, an oblong head with three oval vents over a band of
windows, pairs of props at the corners, a slit round the walls) with the places and heights of the sprite NAWEAP.
The walls are only 1.16 m high, so there is no ceiling: one looks through the girders into the hall. The door is seven
slats that slide up into the head, behind a visor with the windows that swings up. Clear height 1.40 m.

bar() and panel() are also used by other Nod buildings."""
import math

import numpy as np

from buildup_poses import GONE, Bone, late, mix, move, ramp, rise, turn
from nod_hand_of_nod import rubble, soot, torn, unit, wound

NAME = "nod_war_factory"
FOLDER, ART = "structures/nod", "structures/nod/nod_war_factory_art.tres"
AO_IN_COLOUR = 0.0
DOUBLE = True
SIZE = {"": 2048, "damaged": 2048, "door": 1024, "door_damaged": 1024, "vents": 256}
VARIANTS = ("", "damaged", "door", "door_damaged", "vents")
PARTS = ["wall", "slot", "frame", "glass", "roof", "pit", "beam", "team", "leg", "steel", "pipe", "rust", "drum", "hall", "floor", "light", "pad", "door",
         "glow", "torn", "visor", "post"]
BEVEL = 0.015

ROOF, SHOULDER, HEAD, BROW, RIDGE = 1.16, 0.96, 1.40, 1.48, 1.66
# Outline of the walls from the front block round the -Y side to the middle of the back, on the ground and at the roof.
FOOT = [(0.54, -1.90), (0.42, -2.30), (0.15, -2.60), (-0.45, -2.82), (-1.30, -2.86), (-2.20, -2.79), (-2.98, -2.58), (-3.46, -2.24), (-3.72, -1.70), (-3.82, -0.90), (-3.84, 0.0)]
EDGE = [(-0.30, -1.40), (-0.36, -1.50), (-0.62, -1.52), (-1.02, -1.56), (-1.40, -1.88), (-2.00, -1.90), (-2.50, -1.82), (-2.88, -1.62), (-3.10, -1.25), (-3.20, -0.60), (-3.22, 0.0)]
CENTRE = (-1.45, 0.0)
DOOR = (1.36, 1.25)  # half width of the opening at the ground and at the lintel
BACK = -0.95  # where the head ends and the open hall begins
SLATS = 7
PLATE_SHARE = 0.74  # of the height of a slat; the rest is the black gap over it
VENTS = [(-0.42, y) for y in (-1.03, 0.0, 1.03)]
CHIMNEY, STACK, DRUM, COWL = (-1.97, 0.88), (-2.08, -0.35), (-2.42, -1.10), (-1.50, 1.14)
HOLE = (-1.62, -2.36, 0.62)
HINGE = 1.46


def front(z):
    """x of the sloped front at the height z."""
    return 0.87 - 0.60 * z


def round_wall(z, grow=0.0):
    t = z / ROOF
    half = [(mix(a[0], e[0], t), mix(a[1], e[1], t)) for a, e in zip(FOOT, EDGE)]
    line = half + [(x, -y) for x, y in half[-2::-1]]
    out = []
    for x, y in line:
        n = np.array((x - CENTRE[0], y * 0.85))
        n = n / np.linalg.norm(n) * grow
        out.append((x + n[0], y + n[1], z))
    return out


def on_wall(i, u, z, out=0.0):
    """Point on the piece of wall between the outline's points i and i + 1."""
    ring = round_wall(z, out)
    return np.array(ring[i]) * (1 - u) + np.array(ring[i + 1]) * u


def shell(b, rows, parts, skip=()):
    """Skin over open lines of points, bottom up; the lines run clockwise seen from above."""
    grid = [[b.bm.verts.new(p) for p in row] for row in rows]
    for k, (lo, hi) in enumerate(zip(grid, grid[1:])):
        for i in range(len(lo) - 1):
            if (k, i) not in skip:
                b.face((lo[i + 1], lo[i], hi[i], hi[i + 1]), parts[k])
        for i in range(len(lo)):
            if i % 3 == 1:
                b._seam(lo[i], hi[i])
        if k and parts[k] != parts[k - 1]:
            for i in range(len(lo) - 1):
                b._seam(lo[i], lo[i + 1])
    return grid


def bar(b, a, z, width, height, part):
    """Builder.beam, but unfolded in one piece."""
    a, z = np.array(a, float), np.array(z, float)
    d = unit(z - a)
    side = unit(np.cross((0, 0, 1.0), d)) * width / 2
    up = unit(np.cross(d, side)) * height / 2
    ring = [side - up, side + up, -side + up, -side - up]
    b.loft([[tuple(a + r) for r in ring], [tuple(z + r) for r in ring]], part)


def girder(b, a, z, width, height, part):
    """A bar without underside and ends, for the many that lie in the roof."""
    a, z = np.array(a, float), np.array(z, float)
    d = unit(z - a)
    side = unit(np.cross((0, 0, 1.0), d)) * width / 2
    up = np.array((0, 0, height / 2))
    lo, hi = ([b.bm.verts.new(e + r) for r in (side - up, side + up, -side + up, -side - up)] for e in (a, z))
    for i in range(3):
        b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), part)


def panel(b, corners, height, part, inset=0.02):
    """Raised plate on four corners, counter-clockwise from outside."""
    c = [np.array(p, float) for p in corners]
    n = unit(np.cross(c[2] - c[0], c[3] - c[1]))
    mid = sum(c) / 4
    top = [p + n * height + unit(mid - p) * inset for p in c]
    lo, hi = [b.bm.verts.new(p - n * 0.02) for p in c], [b.bm.verts.new(p) for p in top]
    for i in range(4):
        b.face((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]), part)
        b._seam(lo[i], hi[i])
    b.face(hi, part)


def walls(b, damaged):
    b.bone = "hull"
    lines = [round_wall(z, g) for z, g in ((0.0, 0.05), (0.07, 0.05), (0.09, 0.0), (ROOF - 0.10, 0.0), (ROOF - 0.08, 0.05), (ROOF, 0.045),
                                           (ROOF + 0.001, -0.13), (ROOF - 0.12, -0.14))]
    shell(b, lines, ["frame", "frame", "wall", "frame", "frame", "frame", "pit"])
    # Its plates and windows are painted.


def head_ring(z, xf, w, w2, cut, xb, extra=None):
    e = extra if extra else w * 0.8
    return [(xf, -w, z), (xf, -e, z), (xf, e, z), (xf, w, z), (xf - cut, w2, z), (xb, w2, z), (xb, -w2, z), (xf - cut, -w2, z)]


def head(b, damaged):
    """The head of the building: doorway, side windows, vents on top."""
    b.bone = "hull"
    at = DOOR[0] + (DOOR[1] - DOOR[0]) * SHOULDER / HEAD
    rings = [head_ring(0.0, front(0), 1.64, 2.03, 0.42, -1.05, DOOR[0]), head_ring(SHOULDER, front(SHOULDER), 1.445, 1.78, 0.36, -0.99, at),
             head_ring(HEAD, front(HEAD), 1.375, 1.62, 0.34, -0.95, DOOR[1]), head_ring(HEAD + 0.02, front(HEAD) + 0.05, 1.42, 1.66, 0.34, -0.97),
             head_ring(BROW + 0.03, front(BROW) + 0.04, 1.40, 1.63, 0.34, -0.97), head_ring(RIDGE - 0.02, front(BROW) - 0.05, 1.31, 1.50, 0.32, -0.88),
             head_ring(RIDGE, front(BROW) - 0.10, 1.26, 1.44, 0.30, -0.84)]
    rows = [[b.bm.verts.new(p) for p in ring] for ring in rings]
    parts = ["wall", "glass", "frame", "frame", "roof", "frame"]
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(8):
            j = (i + 1) % 8
            # The doorway, and the back, where the hall runs on.
            if k < 2 and i in (1, 5):
                continue
            b.face((lo[i], lo[j], hi[j], hi[i]), "wall" if k == 1 and i in (0, 2) else parts[k])
        for i in (0, 3, 4, 5, 6, 7):
            b._seam(lo[i], hi[i])
        for i in range(8):
            b._seam(hi[i], hi[(i + 1) % 8])
    b.face(rows[-1], "roof")
    for s in (-1, 1):
        # Jambs of the door, sills and mullions of the side windows.
        bar(b, (front(0) + 0.02, s * 1.45, 0.0), (front(HEAD) + 0.02, s * 1.335, HEAD + 0.02), 0.17, 0.12, "frame")
        c = [np.array(p) * (1, s, 1) for p in (rings[1][3], rings[1][4], rings[1][5])]
        d = [np.array(p) * (1, s, 1) for p in (rings[2][3], rings[2][4], rings[2][5])]
        bar(b, c[0] + (0.02, 0, 0), c[1] + (0.01, s * 0.01, 0), 0.10, 0.09, "frame")
        bar(b, c[1] + (0.01, s * 0.01, 0), c[2] + (0, s * 0.01, 0), 0.10, 0.09, "frame")
        # Two broad black panes at the side with one post between them, a third one round the corner.
        for lo, hi, u in ((c[0:2], d[0:2], 0.05), (c[0:2], d[0:2], 0.97), (c[1:3], d[1:3], 0.48), (c[1:3], d[1:3], 0.95)):
            bar(b, mix(lo[0], lo[1], u), mix(hi[0], hi[1], u), 0.080, 0.075, "post")


def hall(b, damaged):
    """The dark inside: a tunnel under the head, behind it the open pit. Its walls look inwards."""
    b.bone = "hull"
    w, v = DOOR
    p = {k: b.bm.verts.new(c) for k, c in {
        "a": (front(0), -w, 0.012), "b": (front(0), w, 0.012), "c": (BACK, w, 0.012), "d": (BACK, -w, 0.012),
        "e": (front(HEAD), -v, HEAD), "f": (front(HEAD), v, HEAD), "i": (BACK, v, HEAD), "j": (BACK, -v, HEAD)}.items()}
    b.face([p[k] for k in "bfic"], "hall")
    b.face([p[k] for k in "adje"], "hall")
    b.face([p[k] for k in "ejif"], "hall")
    for a, z in ("bf", "ae", "bc", "ad", "ef", "ij"):
        b._seam(p[a], p[z])
    low = round_wall(0.012, -0.30)
    ring = [q for q in low if q[0] < BACK + 0.2]
    b.face([b.bm.verts.new(q) for q in [(front(0), -w, 0.012), (front(0), w, 0.012), (BACK, w, 0.012)] + ring[::-1] + [(BACK, -w, 0.012)]], "floor")
    shell(b, [round_wall(z, g) for z, g in ((ROOF - 0.12, -0.14), (0.95, -0.17), (0.90, -0.30), (0.012, -0.30))], ["pit", "beam", "pit"])
    for s in (-1, 1):
        b.box((0.0, s * (w - 0.05), HEAD / 2), (0.12, 0.12, HEAD), "beam")
        b.box((-0.42, s * 1.29, 0.95), (0.70, 0.05, 0.05), "light", floor=True)
        for x in (-0.86, -0.02):
            bar(b, (x, s * 1.25, 0.24), (x + 0.32, s * 1.24, 0.62), 0.11, 0.10, "rust")
            bar(b, (x + 0.32, s * 1.24, 0.62), (x + 0.02, s * 1.23, 0.88), 0.08, 0.08, "beam")
        # Machines along the walls of the pit; the lane in the middle stays free.
        b.box((-1.55, s * 1.62, 0.42), (0.95, 0.42, 0.80), "drum", taper=0.05)
        b.box((-1.55, s * 1.39, 0.52), (0.60, 0.06, 0.10), "light", floor=True)
        bar(b, (BACK, s * 1.18, 0.98), (-2.95, s * 1.18, 0.98), 0.10, 0.12, "beam")
    b.box((-3.05, 0.0, 0.36), (0.34, 1.70, 0.70), "drum", taper=0.05)
    b.box((-2.87, 0.0, 0.48), (0.05, 1.10, 0.12), "light", floor=True)
    for y in (-0.62, -0.2, 0.22, 0.64):
        b.box((-2.88, y, 0.44), (0.10, 0.09, 0.62), "beam")
    b.box((-2.45, 1.30, 0.30), (0.5, 0.5, 0.60), "steel", taper=0.06)


def lattice(b, damaged):
    """The roof: few broad girders with one diagonal in every bay, over a black pit. Bars under 7 cm run into each other at the normal zoom."""
    b.bone = "hull"
    z = ROOF - 0.06
    xs, ys = np.linspace(-3.00, -1.06, 5), np.linspace(-1.60, 1.60, 6)

    def width(x):
        return float(np.interp(x, (-3.10, -2.88, -2.50, -2.0), (1.10, 1.46, 1.68, 1.76)))

    gone = {(1, 3), (2, 3), (3, 3), (2, 2)} if damaged else set()
    for i, x in enumerate(xs):
        w = width(x)
        for y0, y1 in ([(-w, 0.02 + 0.12 * (i - 2)), (1.02 - 0.12 * (i - 2), w)] if damaged and i in (2, 3) else [(-w, w)]):
            girder(b, (x, y0, z), (x, y1, z), 0.110, 0.10, "beam")
    for j, y in enumerate(ys):
        x0 = -2.62 if j in (0, 5) else -3.06
        for x1, x2 in ([(x0, -2.26), (-1.25, BACK)] if damaged and j == 3 else [(x0, BACK)]):
            girder(b, (x1, y, z - 0.004), (x2, y, z - 0.004), 0.105, 0.10, "beam")
        if j == len(ys) - 1:
            continue
        for i in range(len(xs) - 1):
            if (i, j) in gone or (i == 0 and j in (0, 4)):
                continue
            a, c = (xs[i], y), (xs[i + 1], ys[j + 1])
            if (i + j) % 2:
                a, c = (xs[i], ys[j + 1]), (xs[i + 1], y)
            girder(b, (*a, z - 0.012), (*c, z - 0.022), 0.062, 0.08, "beam")
    if damaged:  # girders that hang down into the hole
        bar(b, (-2.03, 0.10, z), (-1.86, 0.52, z - 0.52), 0.085, 0.11, "beam")
        bar(b, (-1.30, 0.40, z), (-1.62, 0.66, z - 0.44), 0.07, 0.10, "rust")


def fittings(b, damaged):
    """Ducts between the head and the hall."""
    b.bone = "hull"
    b.tube([(-0.80, -1.30, RIDGE - 0.06), (-0.84, -1.30, RIDGE + 0.03), (-0.84, 1.30, RIDGE + 0.03), (-0.80, 1.30, RIDGE - 0.06)], 0.042, 6, "pipe")
    b.tube([(-0.95, -1.05, RIDGE - 0.10), (-1.12, -1.05, RIDGE - 0.14), (-1.18, -1.05, ROOF - 0.05)], 0.065, 7, "pipe")
    b.tube([(-0.95, 0.62, RIDGE - 0.10), (-1.12, 0.62, RIDGE - 0.14), (-1.18, 0.62, ROOF - 0.05)], 0.065, 7, "pipe")


def machines(b, damaged):
    b.bone = "chimney"
    x, y = CHIMNEY
    top = 3.90
    b.lathe((x, y, 0), [(0.21, 0.90, "pipe"), (0.21, 1.22, "pipe"), (0.190, 1.27, "pipe"), (0.140, 1.86, "pipe"), (0.122, 1.87, "pipe"), (0.112, 3.17, "pipe"),
                        (0.195, 3.17, "steel"), (0.215, 3.20, "steel"), (0.195, 3.25, "steel"), (0.115, 3.26, "pipe"), (0.105, top, "pipe"), (0.075, top, "slot"), (0.07, top - 0.3, "slot"), (0, top - 0.3, "slot")], 14)
    for a in range(0, 360, 60):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        bar(b, (x + c * 0.190, y + s * 0.190, 3.23), (x + c * 0.110, y + s * 0.110, 3.78), 0.030, 0.034, "steel")
        bar(b, (x + c * 0.235, y + s * 0.235, 1.08), (x + c * 0.158, y + s * 0.158, 1.62), 0.045, 0.045, "pipe")
    b.bone = "stack"
    x, y = STACK
    top = 2.68 if damaged else 3.10
    b.lathe((x, y, 0), [(0.175, 1.02, "pipe"), (0.175, 1.30, "pipe"), (0.120, 1.38, "pipe"), (0.112, 2.09, "pipe"), (0.122, 2.09, "pipe"), (0.122, 2.14, "pipe"), (0.108, 2.15, "pipe")]
            + ([(0.105, top, "pipe"), (0.08, top - 0.02, "torn"), (0.0, top - 0.2, "torn")] if damaged else
               [(0.104, top - 0.10, "pipe"), (0.120, top - 0.10, "pipe"), (0.120, top, "pipe"), (0.075, top, "slot"), (0.07, top - 0.3, "slot"), (0, top - 0.3, "slot")]), 12)
    b.bone = "drum"
    x, y = DRUM
    with b.at(loc=(x, y, 0), scale=(0.84, 0.84, 1.0)):
        # Furnace: a drum with a groove, a dome of six segments, claws of rusty iron over it.
        b.lathe((0, 0, 0), [(0.44, 0.0, "drum"), (0.44, 1.18, "drum"), (0.49, 1.20, "steel"), (0.49, 1.29, "steel"), (0.455, 1.30, "slot"), (0.455, 1.34, "slot"), (0.475, 1.35, "steel"), (0.45, 1.44, "torn" if damaged else "steel")]
                + ([(0.30, 1.30, "torn"), (0.0, 1.10, "torn")] if damaged else [(0.355, 1.545, "steel"), (0.20, 1.61, "steel"), (0.17, 1.605, "slot"), (0.15, 1.605, "steel"), (0.13, 1.67, "steel"), (0, 1.69, "steel")]), 18)
        for a in range(20, 380, 60):
            if damaged and a in (260, 320):
                continue
            b.ridge((0, 0, 0), a, 0.13, [(0.57, 1.12), (0.575, 1.36), (0.50, 1.50)] + ([(0.42, 1.44)] if damaged else [(0.33, 1.615), (0.27, 1.585)]), [(0.44, 1.12), (0.45, 1.36), (0.42, 1.45)] + ([(0.415, 1.435)] if damaged else [(0.32, 1.56), (0.275, 1.575)]), "rust")
    b.tube([(DRUM[0] + 0.34, DRUM[1] + 0.02, 1.22), (DRUM[0] + 0.62, DRUM[1] + 0.10, 1.26), (STACK[0] + 0.12, STACK[1] - 0.30, 1.26), (STACK[0] + 0.02, STACK[1] - 0.05, 1.26)], 0.050, 7, "pipe")
    # The small cowl beside the chimney.
    x, y = COWL
    b.lathe((x, y, 0), [(0.19, 1.0, "steel"), (0.19, 1.30, "steel"), (0.15, 1.34, "steel"), (0.13, 1.30, "slot"), (0.05, 1.30, "steel"), (0.04, 1.37, "steel"), (0, 1.38, "steel")], 12)
    for a in range(45, 405, 90):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        bar(b, (x + c * 0.27, y + s * 0.27, 1.22), (x + c * 0.10, y + s * 0.10, 1.37), 0.09, 0.06, "steel")
    # Vents: oval collars, dark inside, with slats in the owner's colour.
    for i, (x, y) in enumerate(VENTS):
        b.bone = f"vent{i}"
        with b.at(loc=(x, y, RIDGE), scale=(0.66, 1.0, 1.0)):
            b.lathe((0, 0, 0), [(0.495, -0.05, "steel"), (0.480, 0.055, "steel"), (0.425, 0.115, "steel"), (0.380, 0.115, "steel"), (0.365, 0.015, "slot"), (0, 0.015, "slot")], 22)
            for u in np.linspace(-0.265, 0.265, 5):
                w = math.sqrt(0.375**2 - u * u)
                c = [(-w, u - 0.040, 0.050), (w, u - 0.040, 0.050), (w, u + 0.034, 0.108), (-w, u + 0.034, 0.108)]
                b.face([b.bm.verts.new(q) for q in c], "team")
                b.face([b.bm.verts.new(q) for q in ((w, u + 0.034, 0.108), (w, u + 0.034, 0.030), (-w, u + 0.034, 0.030), (-w, u + 0.034, 0.108))], "team")


# Upper end and foot of the props at -Y; the other side is the same.
LEGS = [((-0.07, -1.33, 1.52), (0.80, -1.98, 0.0)), ((-0.17, -1.44, 1.52), (0.52, -2.42, 0.0)), ((-3.00, -1.67, 1.14), (-3.54, -2.46, 0.0)), ((-3.10, -1.57, 1.14), (-3.79, -2.12, 0.0))]


def legs(b, damaged):
    for k, (apex, foot) in enumerate(LEGS):
        for s in (1, -1):
            b.bone = f"legs{k // 2}{'ab'[s < 0]}"
            top, low = np.array(apex) * (1, s, 1), np.array(foot) * (1, s, 1)
            along = unit(low - top)
            out = unit(np.cross(np.cross(along, (0, 0, 1)), along))
            b.box((low[0], low[1], 0.04), (0.27, 0.27, 0.10), "leg", yaw=math.degrees(math.atan2(low[1], low[0] + 1.4)), taper=0.05)
            pieces = [(-0.02, 0.985)]
            if damaged and s > 0 and k == 1:
                pieces = [(-0.02, 0.24), (0.68, 0.985)]
            for u, v in pieces:
                p, q = mix(top, low, u) + out * 0.05, mix(top, low, v) + out * 0.05
                bar(b, p, q, 0.135, 0.20, "team")
    for k in (0, 2):
        for s in (1, -1):
            b.bone = f"legs{k // 2}{'ab'[s < 0]}"
            tops, feet = [(np.array(LEGS[k][e]) + np.array(LEGS[k + 1][e])) / 2 * (1, s, 1) for e in (0, 1)]
            out = unit((feet - tops) * (1, 1, 0))
            side = np.array((-out[1], out[0], 0))
            # Knuckle: a block of the owner's colour on a steel pin.
            c = tops + out * 0.02 + (0, 0, 0.03)
            b.loft([[tuple(c + out * u * f + side * w * f + (0, 0, h)) for u, w in ((0.13, -0.13), (0.13, 0.13), (-0.12, 0.13), (-0.12, -0.13))] for f, h in ((1.0, -0.12), (1.0, 0.05), (0.7, 0.10))], "team")
            b.tube([c + side * 0.175 + (0, 0, -0.03), c - side * 0.175 + (0, 0, -0.03)], 0.055, 8, "leg", cap=True)
            # Web of dark plate between the two props.
            j = 0 if s > 0 else 1
            if damaged and k == 0 and s > 0:
                continue
            p, q, r = (np.array(LEGS[k][1]) * (1, s, 1), np.array(LEGS[k + 1][1]) * (1, s, 1), tops)
            p1, q1 = mix(r, p, 0.94), mix(r, q, 0.94)
            m = mix((p1 + q1) / 2, r, 0.30)
            tri = [r - (0, 0, 0.10), p1, m, q1]
            tri = tri if (np.cross(tri[1] - tri[0], tri[3] - tri[0])[2] > 0) else tri[::-1]
            b.face([b.bm.verts.new(v) for v in tri], "leg")


def yard(b):
    b.bone = "pad"
    line = [(-0.30, -2.72), (0.70, -2.98), (1.75, -2.98)] + [(1.80 + 2.18 * math.cos(a), 2.98 * math.sin(a) - 0.02) for a in np.linspace(math.radians(-80), math.radians(80), 25)]
    line += [(1.75, 2.90), (0.70, 2.86), (-0.30, 2.66)]
    centre = np.array((1.0, 0.0))
    inner = [tuple(np.array(p) + unit(centre - p) * 0.05) for p in line]
    b.loft([[(x, y, -0.02) for x, y in line], [(x, y, 0.025) for x, y in line], [(x, y, 0.045) for x, y in inner]], "pad", floor=False)


def slat(k):
    """Lower and upper height of a door slat."""
    return HEAD * k / SLATS, HEAD * (k + 1) / SLATS


NORMAL, UP = unit((1, 0, 0.6)), unit((-0.6, 0, 1))


def door(b, damaged):
    """Damaged, it moves and covers the same: all that is gone is a corner of the visor, with a plate behind it."""
    n = NORMAL
    for k in range(SLATS):
        b.bone = f"d{k}"
        lo, hi = slat(k)
        w0, w1 = (mix(*DOOR, z / HEAD) - 0.012 for z in (lo, hi))
        # A flat plate that ends sharply above and below, over a set-back strip that stays black: louvres, not logs.
        ins = 0.075
        a, c = np.array((front(lo), 0, lo)) - n * ins, np.array((front(hi), 0, hi)) - n * ins
        e = a + (c - a) * PLATE_SHARE
        prof = [a - n * 0.035, a + n * 0.052, e + n * 0.052, e - n * 0.022, c - n * 0.022, c - n * 0.045]
        prof[0][2], prof[1][2] = max(prof[0][2], 0.015), max(prof[1][2], 0.015)
        s = [mix(w0, w1, np.clip((p[2] - lo) / (hi - lo), 0, 1)) for p in prof]
        # The outline runs counter-clockwise seen from -Y.
        near, far = [b.bm.verts.new((p[0], -w, p[2])) for p, w in zip(prof, s)], [b.bm.verts.new((p[0], w, p[2])) for p, w in zip(prof, s)]
        m = len(prof)
        for i in range(m):
            j = (i + 1) % m
            b.face((far[i], far[j], near[j], near[i]), "door")
            b._seam(near[i], near[j])
            b._seam(far[i], far[j])
        b.face(near, "door")
        b.face(far[::-1], "door")
        b._seam(near[0], far[0])
        b._seam(near[5], far[5])
    # Visor: a bent plate that hangs in front of the lintel, its band of windows above a thick lower lip.
    b.bone = "visor"

    def at(y, z, out):
        return np.array((front(z), y, z)) + n * out

    edge = [(-1.40, 1.23), (-1.02, 1.19), (-0.72, 1.00), (0.72, 1.00), (1.02, 1.19), (1.40, 1.23)]
    top = [(-1.40, HINGE), (-1.02, HINGE), (-0.72, HINGE), (0.72, HINGE), (1.02, HINGE), (1.40, HINGE)]
    rows = [[at(y, z, 0.035) for y, z in edge], [at(y, z, 0.13) for y, z in edge], [at(y, z + 0.035, 0.145) for y, z in edge], [at(y * 0.985, z + 0.11, 0.125) for y, z in edge], [at(y * 0.985, z + 0.115, 0.075) for y, z in edge],
            [at(y, z - 0.035, 0.075) for y, z in top], [at(y, z - 0.03, 0.12) for y, z in top], [at(y, z + 0.03, 0.10) for y, z in top], [at(y, z + 0.03, 0.03) for y, z in top]]
    grid = [[b.bm.verts.new(p) for p in row] for row in rows]
    parts = ("visor", "visor", "visor", "visor", "glass", "frame", "frame", "frame")
    band = grid[5:]
    if damaged:
        # Lip and window end at a jagged break; the strip at the hinge runs on.
        ends = [at(1.12, 1.202, 0.035), at(1.17, 1.208, 0.13), at(1.10, 1.235, 0.145), at(1.145, 1.32, 0.125), at(1.13, 1.32, 0.075), at(1.22, HINGE - 0.035, 0.075)]
        for row, p in zip(grid, ends):
            row[5].co = p
        band = [grid[5] + [b.bm.verts.new(rows[5][5])]] + [row[:5] + [b.bm.verts.new((row[5].co - row[4].co) * 0.53 + row[4].co), row[5]] for row in grid[6:]]
    for k, (lo, hi) in enumerate([*zip(grid[:5], grid[1:6]), *zip(band, band[1:])]):
        for i in range(len(lo) - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), parts[k])
            if k in (3, 4, 5):
                b._seam(lo[i], lo[i + 1])
    b.face([grid[0][i] for i in range(5, -1, -1)] + [band[-1][0], band[-1][-1]], "slot")
    b.face([r[0] for r in grid][::-1], "visor")
    b.face([r[-1] for r in (band if damaged else grid)], "visor")
    if damaged:
        b.face([r[-1] for r in grid[:6]], "torn")
        line = [(1.02, 1.21), (1.13, 1.245), (1.20, 1.232), (1.26, 1.275), (1.31, 1.262), (1.355, 1.315), (1.395, 1.30), (1.385, 1.44), (1.02, 1.44)]
        b.loft([[tuple(at(y, z, out)) for y, z in line] for out in (0.036, 0.084)], "torn")
    for y in (-1.36, -1.02, -0.72, -0.24, 0.24, 0.72, 1.02, 1.36):
        z = float(np.interp(abs(y), (0.72, 1.02, 1.40), (1.00, 1.19, 1.23)))
        z = 1.31 if damaged and y > 1.3 else z  # a stump
        bar(b, at(y, z + 0.08, 0.090), at(y, HINGE - 0.01, 0.085), 0.06, 0.075, "visor")
    for s in (-1, 1):
        b.tube([at(s * 1.10, HINGE + 0.02, 0.07), at(s * 1.32, HINGE + 0.02, 0.07)], 0.055, 8, "steel", cap=True)


# Room in the texture: what the player sees of the walls, the head and the roof gets the most, the hidden pit and the backs the least.
ROOM = {"pit": 0.45, "floor": 0.35, "hall": 0.45, "drum": 0.45, "light": 0.5, "pad": 0.80, "team": 0.80, "leg": 0.6, "rust": 0.8, "torn": 0.8}


def roomy(obj, size, gap=6):
    """asset_lib.unwrap() with a share of the texture for every island: ROOM by part, and a third for what looks away from the game's camera,
    which never turns. The whole model has 118 texels per metre when all share alike, the walls and the roof 160 or more this way."""
    import bmesh
    import bpy
    from asset_lib import activate
    from mathutils import Vector

    activate(obj)
    obj.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bm = bmesh.from_edit_mesh(obj.data)
    uv, part, view = bm.loops.layers.uv.active, bm.faces.layers.int["part"], Vector((0.612372, -0.612372, 0.5))
    left = set(bm.faces)
    while left:
        island, todo = [], [left.pop()]
        while todo:
            f = todo.pop()
            island.append(f)
            for loop in f.loops:
                for other in loop.edge.link_faces:
                    if other in left and any((k[uv].uv - loop[uv].uv).length < 1e-6 for k in other.loops if k.vert == loop.vert):
                        left.discard(other)
                        todo.append(other)
        seen = sum(f.calc_area() * max(0.0, f.normal.dot(view)) for f in island) / max(1e-9, sum(f.calc_area() for f in island))
        k = ROOM.get(PARTS[island[0][part] - 1], 1.0) * (0.35 if seen < 0.03 else 1.0)
        middle = sum((loop[uv].uv for f in island for loop in f.loops), Vector((0, 0))) / sum(len(f.loops) for f in island)
        for f in island:
            for loop in f.loops:
                loop[uv].uv = middle + (loop[uv].uv - middle) * k
    bmesh.update_edit_mesh(obj.data)
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="ANY", shape_method="CONCAVE", margin_method="FRACTION", margin=gap / size)
    bpy.ops.object.mode_set(mode="OBJECT")


def shape(b, variant):
    if variant in ("", "damaged"):
        import asset_lib

        asset_lib.unwrap = roomy
    if variant.startswith("door"):
        door(b, variant == "door_damaged")
        return
    if variant == "vents":
        for i, (x, y) in enumerate(VENTS):
            b.bone = f"v{i}"
            with b.at(loc=(x, y, RIDGE), scale=(0.66, 1.0, 1.0)):
                b.lathe((0, 0, 0), [(0.372, 0.060, "glow"), (0.20, 0.092, "glow"), (0, 0.100, "glow")], 20)
                for u in np.linspace(-0.265, 0.265, 5):
                    w = math.sqrt(0.372**2 - u * u)
                    b.face([b.bm.verts.new(q) for q in ((-w, u - 0.041, 0.056), (w, u - 0.041, 0.056), (w, u + 0.033, 0.114), (-w, u + 0.033, 0.114))], "glow")
        return
    damaged = variant == "damaged"
    walls(b, damaged)
    head(b, damaged)
    if damaged:
        b.bone = "hull"
        wound(b, HOLE, 0.47, 0.20, ("wall", "slot", "frame", "glass"), seed=5, away=(0, 0.9, -0.3), squash=(1.35, 0.8, 0.85), cuts=3)
        wound(b, (-0.30, 1.42, 1.56), 0.32, 0.16, ("frame", "glass", "roof"), seed=6, away=(-0.6, -0.4, -0.5), squash=(1.0, 1.2, 1.0), cuts=3)
        # What is left of its frame: broken off at different lengths, none reaches across.
        for a, z, wide in (((-1.98, -2.02, 1.10), (-1.93, -2.24, 0.74), 0.07), ((-1.58, -2.58, 0.20), (-1.62, -2.35, 0.56), 0.07), ((-1.24, -2.04, 1.08), (-1.29, -2.16, 0.90), 0.06),
                           ((-2.22, -2.36, 0.50), (-1.86, -2.36, 0.55), 0.05)):
            bar(b, a, z, wide, wide, "rust" if wide > 0.06 else "beam")
    hall(b, damaged)
    lattice(b, damaged)
    fittings(b, damaged)
    machines(b, damaged)
    legs(b, damaged)
    yard(b)
    if damaged:
        b.bone = "pad"
        rubble(b, ((-1.75, -2.92, 0.16, "wall"), (-1.25, -2.94, 0.13, "wall"), (-2.15, -2.90, 0.15, "frame"), (0.62, -2.62, 0.17, "team"), (0.95, -2.42, 0.12, "leg"),
                   (1.45, 1.75, 0.18, "frame"), (1.80, 1.30, 0.11, "wall"), (1.30, -2.05, 0.12, "steel"), (1.15, -2.55, 0.20, "team")))
        # The piece of the stack that came down, across the girders.
        with b.at(loc=(-1.62, 0.10, 1.28), rot=(0, 86, 40)):
            b.tube([(0, 0, -0.25), (0, 0, 0.25)], 0.100, 10, "pipe", cap=True)


LIFTED = 0.22  # share of the time in which only the visor moves


def opening(t):
    """The visor swings up, then the slats go up, each behind the one above it. 1.2 s."""
    v = min(1.0, t / (LIFTED + 0.16))
    t = max(0.0, (t - LIFTED) / (1 - LIFTED))
    length = HEAD * math.hypot(1, 0.6) / SLATS
    pose = {"visor": ((0, 0, 0), (0, -62 * v * v * (3 - 2 * v), 0))}
    for k in range(SLATS):
        steps = SLATS - k  # how many slat lengths this one has to go
        done = min(steps, t * SLATS * 1.02)
        back = min(1.0, done * 3) * 0.066 * (SLATS - 1 - k) + 0.05 * min(1.0, done)
        pose[f"d{k}"] = (tuple(UP * length * done - (back, 0, 0)), (0, 0, 0))
    return pose


def flashing(t):
    """1, 2, 3, 2: one vent after the other lights up while a unit is made."""
    now = (0, 1, 2, 1)[int(t * 4) % 4]
    on = 0.18 < (t * 4) % 1 < 0.82
    return {f"v{i}": ((0, 0, 0) if on and i == now else (0, 0, -0.13), (0, 0, 0)) for i in range(3)}


HINGE_AT = tuple(np.array((front(HINGE + 0.02), 0, HINGE + 0.02)) + NORMAL * 0.07)
LIFT = ({**{f"d{k}": (None, (0, 0, 0)) for k in range(SLATS)}, "visor": (None, HINGE_AT)}, {"open": (1.2, opening)})
# It opens without power as well, or a blackout would stop it with a unit in it.
LOOPS = {"door": (*LIFT, "DOOR", False), "door_damaged": LIFT,
         "vents": ({f"v{i}": (None, (*VENTS[i], RIDGE)) for i in range(3)}, {"flash": (4.16, flashing)}, "PRODUCTION")}


def risen():
    """The parts of the building: the roof lifts the walls out of the ground, the props fold out, vents and machines come up, then the yard."""
    table = {"hull": Bone((-1.4, 0, 0), rise(1.45, 1, 12, 0.92, ease="smooth"))}
    for name, (x, y) in (("legs0a", (0, 1.5)), ("legs0b", (0, -1.5)), ("legs1a", (-3.0, 1.6)), ("legs1b", (-3.0, -1.6))):
        # They come up at their final place, at the outer corners, together with the head they lean on.
        table[name] = Bone((x, y, 0.0), lambda f: ((0, 0, -1.50 * (1 - ramp(f, 1, 12, "smooth"))), 0, (1, 1, 1)))
    for i in range(3):
        table[f"vent{i}"] = Bone((*VENTS[i], RIDGE), lambda f, i=i: ((0, 0, -2.6 if f < 7 else -0.20 * (1 - ramp(f, 8 + i * 0.6, 9.5 + i * 0.6)) - 1.45 * (1 - ramp(f, 1, 12, "smooth"))), 0, (1, 1, 1)))
    table["drum"] = Bone((*DRUM, 1.16), lambda f: ((0, 0, -3.0 if f < 7 else -0.55 * (1 - ramp(f, 8.5, 12)) - 1.45 * (1 - ramp(f, 1, 12, "smooth"))), 0, (1, 1, 1)))
    table["chimney"] = Bone((*CHIMNEY, 0), late(2.75, 12.5, 19))
    table["stack"] = Bone((*STACK, 0), late(1.95, 13.5, 18))

    def pave(f):
        s = mix(0.45, 1, ramp(f, 15, 20))
        return (0, 0, -30.0 if f < 14.5 else -0.09 * (1 - ramp(f, 14.5, 15.5))), 0, (s, mix(0.8, 1, ramp(f, 15, 18)), 1)

    table["pad"] = Bone((0.3, 0, 0), pave)
    return table


def matrix(bone, f):
    at, _, scale = bone.pose(f)  # none of the parts turns
    return move(*np.add(bone.pivot, at)) @ np.diag([*scale, 1.0]) @ move(*np.negative(bone.pivot))


def inside(z):
    """Where the ground cuts the inside of the hull, z above its foot: back and half width of the pit, front and half width of the lane."""
    ring = np.array(round_wall(z, float(np.interp(z, (0.012, 0.6, 1.0), (-0.27, -0.24, -0.08)))))
    return ring[:, 0].min(), np.abs(ring[:, 1]).max(), front(z), mix(*DOOR, min(1.0, z / HEAD)) + 0.03


SHUT = (15.6, 21.8)  # the door comes down last, as in the sprite's buildup
FLOORS, SPLIT = ("lane", "bed"), -0.74  # where the lane under the head ends and the bed of the pit begins


def in_clip(bone, part, c):
    """Bone of a face of the building in the buildup. The clamp and the post right behind the door stay away: the slats pass through them, and the
    shut door hides them when the real building takes over."""
    if part == "floor":
        return FLOORS[c.x < SPLIT]
    return None if part in ("rust", "beam") and c.x > -0.10 and 1.1 < abs(c.y) < 1.42 and c.z < HEAD + 0.02 else bone


# The game hides the door, a model of its own, until the building stands. So the clip is made of both models and ends with the closed door in the
# very place where the real one takes over. The floor under the lane and the bed of the pit lie apart from the hull: they are there from the start.
SOURCES = [(NAME, "", np.eye(4), [(lambda bone, part, c: part == "floor", (SPLIT, 0, 0), (1, 0, 0))], in_clip),
           (NAME, "door", np.eye(4), [], lambda bone, part, c: bone)]


def unfold(f, table=risen()):
    out = {name: matrix(bone, f) for name, bone in table.items()}
    hull = out["hull"]
    # The door stands open while the hull comes up, then its own clip runs backwards.
    for name, (at, (_, angle, _)) in opening(1 - ramp(f, *SHUT, "smooth")).items():
        pivot = HINGE_AT if name == "visor" else (0, 0, 0)
        out[name] = hull @ move(*np.add(pivot, at)) @ turn("Y", angle) @ move(*np.negative(pivot))
    # The floor stays level with the ground and is as large as the inside of the hull at that height.
    deep = -hull[2, 3]
    if deep > ROOF:
        out["lane"] = out["bed"] = GONE
    else:
        (x0, y0, f0, w0), (x1, y1, f1, w1) = inside(0.012), inside(0.012 + deep)
        for name, end0, end1, wide in (("bed", x0, x1, y1 / y0), ("lane", f0, f1, w1 / w0)):
            out[name] = move(0, 0, deep) @ hull @ move(SPLIT, 0, 0) @ np.diag([(end1 - SPLIT) / (end0 - SPLIT), wide, 1, 1]) @ move(-SPLIT, 0, 0)
    return out


def buildup():
    return {"buildup": (2.0, 22, 4, unfold)}


WALL, BEAM, DOOR_TONE = -8.0, 24, 7  # L up: skin of the long wall, girders, slats


# ---- paint ---------------------------------------------------------------------------------------------------

def battered(t):
    """The damaged door, in the style of the damaged building: paint torn off, scratches, bullet dents, cracks, soot.
    All of it only darkens or bares the paint; under cracks and soot the owner's colour stays."""
    from paint_lib import fractures, mix, noise, rgb, step

    p, front_side = t.p, t.n[:, 0] > 0.3
    y, z = p[:, 1], p[:, 2] * math.hypot(1, 0.6)  # z along the slope
    skin = t["door visor frame"] & front_side

    def bare(mask, colour):
        t.col[:] = mix(t.col, colour, mask)
        t.team[:] *= 1 - mask
        t.rough[:] += (0.45 - t.rough) * mask
        t.metal[:] += (0.7 - t.metal) * mask

    # Torn paint at the lips of the slats and round the strikes: a rim of rust, bare metal inside.
    lip = step(0.055, 0.02, p[:, 2] % (HEAD / SLATS)) * t["door"]
    q = noise(p, (15, 9, 15), 4, 61) + 0.12 * lip + 0.09 * step(0.50, 0.10, np.hypot(y - 0.42, z - 0.70)) + 0.07 * step(0.45, 0.10, np.hypot(y + 0.75, z - 0.95))
    bare(0.80 * skin * step(0.700, 0.715, q), rgb(92, 64, 46))
    bare(0.80 * skin * step(0.722, 0.737, q), rgb(140, 136, 130))
    t.h -= 0.002 * skin * step(0.700, 0.715, q)
    # Scratches: straight, thin, in a few bundles.
    rng = np.random.default_rng(12)
    for cy, cz, slant in ((-0.55, 0.55, 24), (0.95, 0.95, -32), (-0.95, 1.25, 12)):
        for _ in range(4):
            a = math.radians(slant + rng.uniform(-6, 6))
            u0, v0, half = cy + rng.uniform(-0.18, 0.18), cz + rng.uniform(-0.14, 0.14), rng.uniform(0.12, 0.34)
            u, v = (y - u0) * math.cos(a) + (z - v0) * math.sin(a), (z - v0) * math.cos(a) - (y - u0) * math.sin(a)
            cut = skin * step(1.0, 0.7, np.abs(u) / half) * step(0.006, 0.003, np.abs(v)) * step(0.30, 0.45, noise(p, 14, 2, 62))
            bare(0.8 * cut, rgb(168, 165, 160))
            t.h -= 0.002 * cut
    # Blotches of ochre and soot, as on the sprite's door: most on its upper middle and right.
    for u0, v0, r, colour in ((0.55, 1.12, 0.24, (112, 84, 44)), (0.95, 0.80, 0.20, (104, 78, 42)), (0.10, 1.30, 0.15, (112, 84, 44)), (-0.70, 0.45, 0.16, (100, 76, 42)), (0.80, 1.10, 0.24, (22, 21, 22)), (0.25, 0.95, 0.20, (22, 21, 22)), (0.85, 1.52, 0.24, (24, 23, 24)), (-0.35, 1.55, 0.20, (100, 76, 42))):
        d = np.hypot(y - u0, z - v0) / r + 0.9 * (noise(p, 8, 4, 66) - 0.5)
        k = 0.62 * skin * step(1.0, 0.70, d)
        t.col[:] = mix(t.col, rgb(*colour), k)
        t.team[:] *= 1 - 0.5 * k
    # Bullet dents: a dark pit, a bright rim.
    for u0, v0, r in ((-0.98, 0.98, 0.030), (-0.83, 1.05, 0.026), (-0.72, 0.90, 0.032), (-0.55, 0.99, 0.024), (-0.42, 0.86, 0.028), (0.98, 0.28, 0.028), (0.84, 0.76, 0.026), (-0.30, 1.225, 0.024), (0.42, 1.24, 0.026)):
        d = np.hypot(y - u0, z - v0) / r
        bare(0.85 * skin * step(1.55, 1.15, d + 0.5 * (noise(p, 40, 2, 63) - 0.5)), rgb(160, 156, 150))
        pit = skin * step(1.0, 0.75, d)
        t.col[:] = mix(t.col, rgb(18, 17, 17), 0.9 * pit)
        t.h -= 0.010 * skin * step(1.1, 0.2, d)
    # The same cracks as in the building.
    reach = np.hypot(y - 0.07, z - 0.72) + 0.7 * (noise(p, 2.2, 3, 64) - 0.5)
    crack = fractures(p * (0.6, 0.6, 0.8) + (-0.7, 0.5, 0.9)) * skin * np.maximum(step(0.95, 0.70, reach), step(0.45, 0.30, np.abs(y - 1.05)) * step(1.15, 1.25, z))
    t.col *= 1 - 0.85 * crack[:, None]
    t.h -= 0.008 * crack
    torn(t, t["torn"])
    for centre, r in (((0.66, 0.82, 0.45), 0.52), ((0.30, 1.36, 1.30), 0.55), ((0.45, -1.15, 0.95), 0.38)):
        soot(t, centre, r)


# Cracks in the yard: x, y.
SPLITS = [[(0.95, -2.95), (1.35, -2.50), (1.30, -2.05), (1.85, -1.75), (2.40, -1.80), (2.85, -1.35), (3.40, -1.25)], [(1.35, -2.50), (1.95, -2.45), (2.30, -2.70)],
          [(1.85, -1.75), (1.80, -1.30), (2.15, -0.95)], [(2.40, -1.80), (2.75, -2.10)], [(2.60, 1.90), (2.25, 1.45), (2.30, 0.95)], [(2.25, 1.45), (1.80, 1.50)]]


JOINTS_HIGH, JOINTS_LOW, SLIT = (205, 222, 240, 279), (214, 233, 252, 270.5, 278.5, 289), 0.47  # degrees round the building; height of the slit
TONES_HIGH, TONES_LOW = (-3, 3, -4, 2, 5), (-2, 4, -5, 2, 6, 0, 4)


def sharp(at, x, wide=0.012):
    """1 where x is above `at`; the border is one or two texels wide."""
    from paint_lib import step

    return step(at - wide / 2, at + wide / 2, x)


def used(t, sel, u, v, k=1.0, seed=0, run=0.0, stain=1.0):
    """Wear with clear borders instead of haze: rubbed and dirty patches with torn edges, short runs, few in all; two thirds stay plain. u, v: metres
    across and along; run: how much the patches are drawn out along v, 0 to 1."""
    import materials as m
    from paint_lib import noise, step

    def field(fx, fy, octaves, i):
        return noise(np.stack([u * fx, v * fy * (1 - 0.7 * run), u * 0 + 1.7 * i], 1).astype(np.float32), 1.0, octaves, 500 + seed + i)

    rag = 0.12 * (field(26, 26, 3, 1) - 0.5)
    m.darken(t, sel, k * (-6 * sharp(0.585, field(3.4, 3.4, 3, 2) + rag, 0.02) + 7 * sharp(0.590, field(3.9, 3.0, 3, 3) + rag, 0.02)))
    m.darken(t, sel, k * 8 * sharp(0.640, field(15, 2.6, 3, 4) + rag, 0.02))
    m.smudge(t, sel, "stain", 0.30 * k * stain * sharp(0.625, field(6.5, 4.5, 4, 5) + rag, 0.02) * step(0.45, 0.55, field(1.4, 1.4, 2, 6)))


def flank(t, s, near, z, reach):
    """The long wall as plates with sharp joints, a slit with a worn metal lip and a dark foot; all of it paint. near: degrees round the building,
    the same on both sides. Returns the weight of what has to be black after finish()."""
    import materials as m
    from paint_lib import mix, noise, step

    arc = np.radians(near) * 2.7  # the same from top to bottom, so that marks run down the slope
    above = z > SLIT
    by, off = np.zeros(len(z), np.float32), np.full(len(z), 9.0, np.float32)
    for part, joints, tones in ((above, JOINTS_HIGH, TONES_HIGH), (~above, JOINTS_LOW, TONES_LOW)):
        index = np.searchsorted(joints, near)
        by = np.where(part, np.array(tones, np.float32)[index], by)
        for at in joints:
            off = np.where(part, np.minimum(off, np.abs(np.radians(near - at) * reach)), off)
    m.darken(t, s, -by)
    used(t, s, arc, -z * 1.3, 0.75, seed=1, run=0.6, stain=0.35)
    # Below the slit a lip of bare metal, in pieces, as in Westwood's drawing; a worn edge beside some of the joints.
    q = np.stack([arc, z, z * 0], 1).astype(np.float32)
    lip = sharp(0.0, 0.024 - np.abs(z - (SLIT - 0.062))) * sharp(0.47, noise(q, (3.1, 1, 1), 2, 81)) * sharp(0.40, noise(q, (17, 30, 1), 3, 82), 0.04)
    edge = sharp(0.0, 0.007 - np.abs(off - 0.026)) * sharp(0.52, noise(q, (2.0, 5.0, 1), 3, 83), 0.03)
    w = np.maximum(0.9 * lip, 0.35 * edge)
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["steel"], (len(z), 3)), -14), w)
    # Earth at the foot, in patches of different height.
    foot = 0.30 * step(0.42, 0.62, noise(q, (1.5, 0.01, 1), 2, 84)) * (0.5 + noise(q, (9, 9, 1), 3, 85))
    m.smudge(t, s, "mud", 0.50 * sharp(0.0, foot - z, 0.02))
    return sharp(0.0, 0.017 - off, 0.010)


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, crack_lines, nod_bare, nod_black, nod_slab, nod_slot, nod_steel, unround
    from paint_lib import fractures, metal, mix, nod_emblem, nod_shield, noise, rgb, stamp, step

    if variant == "vents":
        t.col[:], t.rough[:] = rgb(230, 60, 40), 0.4
        t.glow[:] = rgb(255, 74, 40)
        return
    p, n = t.p, t.n
    x, y, z = p.T
    door_ = variant.startswith("door")
    unround(t)

    # The long wall: one dark skin of a few broad panels along the round form, paint dust in long streaks.
    turn = np.degrees(np.arctan2(y, x + 1.45)) % 360
    reach = np.hypot(x + 1.45, y)
    outer = (reach > 1.75) & (np.abs(n[:, 2]) < 0.95)
    slots = []
    lines = np.zeros(len(z), np.float32)
    if t["wall"].any():
        m.coat(t, t["wall"], "nod_main", -14)
        m.retint(t, t["wall"], to=(100, 0.8))
        s = t["wall"] & outer & (x < 0.75)
        m.darken(t, s, -WALL)
        lines[s] = flank(t, s, np.where(turn[s] > 180, turn[s], 360 - turn[s]), z[s], reach[s])
        used(t, t["wall"] & ~s, y[t["wall"] & ~s], z[t["wall"] & ~s], 0.8, seed=5, run=0.5)
        # A slot runs round the wall, in long pieces; it is a line of paint, as wide as in the drawing.
        s = t["wall"] & outer & (x < 0.6)
        for first, last in ((206, 226), (229, 247), (251, 279), (282, 293), (67, 78), (81, 109), (113, 131), (134, 154), (160, 200)):
            along = np.minimum(turn[s] - first, last - turn[s]) * np.radians(1) * reach[s]
            slots.append((s, z[s] - SLIT, along))
    nod_steel(t, t["frame"], "nod_dark", -14, 0.4)
    # The coping is the light border between the dark wall and the roof.
    s = t["frame"] & (z > 1.02) & (z < 1.18) & (x < -0.25)
    nod_steel(t, s, "nod_panel", 2, 0.4)
    used(t, s, np.radians(turn[s]) * 2.0, reach[s], 0.9, seed=6)
    nod_steel(t, t["leg"], "machinery", 0)
    if t["post"].any():
        nod_steel(t, t["post"], "nod_panel", -8, 0.4)
    s = t["roof"]
    if s.any():
        # Under the vents, which come up after the roof in the buildup: no shadow of them on it before that.
        k = s & (z > RIDGE - 0.04) & (np.min([np.hypot((x - a) / 0.66, y - c) for a, c in VENTS], axis=0) < 0.66)
        t.ao[k], t.bend[k], t.edge[k] = np.maximum(t.ao[k], 0.92), 0, 0
        m.coat(t, s, "nod_main", -4)
        m.retint(t, s, to=(100, 0.8))
        used(t, s, y[s], x[s], 1.0, seed=8)
    s = t["visor"]
    if s.any():
        nod_steel(t, s, "nod_panel", 8, 0.4)
        used(t, s, y[s], z[s], 1.1, seed=9)
    # Girders of the roof: pale worn steel above, dark at the sides, so that they stand sharply over the black pit.
    s = t["beam"]
    if s.any():
        nod_steel(t, s, "nod_panel", BEAM, 0.3)
        used(t, s, x[s], y[s], 1.1, seed=21)
        m.darken(t, s, 13 * (z[s] < ROOF - 0.02))  # the diagonals lie a little lower: the square bays are seen first
    nod_steel(t, t["drum"], "nod_dark", -12)
    nod_steel(t, t["pipe"], "nod_panel", 22, 0.5, 0.55)
    s = t["pipe"] & (z > 1.35)
    if s.any():  # smoke stains under the mouth of both chimneys, streaks of water below the ring
        top = np.where(y[s] > 0.3, 3.90, 3.10)
        a = np.degrees(np.arctan2(y[s] - np.where(y[s] > 0.3, CHIMNEY[1], STACK[1]), x[s] - np.where(y[s] > 0.3, CHIMNEY[0], STACK[0])))
        run = noise(np.stack([a * 0.06, z[s] * 0.8, a * 0], 1).astype(np.float32), 1.0, 4, 11)
        m.darken(t, s, 11 * sharp(0.60, run, 0.03) + 24 * step(0.36, 0.10, top - z[s] + 0.5 * (run - 0.5)))
    metal(t, t["rust"], rgb(116, 60, 38), 0.8, 0.75, 0.2)
    s = t["glass"]
    if s.any():
        m.coat(t, s, "glass", -10)
        t.rough[s], t.metal[s] = 0.45, 0.0
    # The pit: black, with a red glow round the furnaces.
    nod_steel(t, t["pit"], "machinery", 0)
    nod_steel(t, t["hall"], "machinery", -4)
    s = t["floor"]
    if s.any():
        nod_steel(t, s, "machinery", -4)
        # Not in front of the rear furnace: that is seen only through the roof, as a red scrap in the corner of the lattice.
        warm = 0.7 * np.exp(-((x[s] + 1.55) / 0.4) ** 2 - ((np.abs(y[s]) - 1.38) / 0.35) ** 2)
        t.glow[s] = rgb(90, 15, 6) * np.clip(warm, 0, 1)[:, None]
    s = t["light"]
    t.col[s], t.glow[s], t.rough[s] = rgb(210, 60, 36), rgb(255, 60, 28), 0.3
    s = t["light"] & (x < -2.5)  # its lamps neither
    t.col[s], t.glow[s] = rgb(20, 16, 15), 0
    if door_:
        s = t["door"]
        length = HEAD / SLATS
        deep = (x[s] - front(z[s])) / math.hypot(1, 0.6)  # metres in front of the plane of the opening: plates -0.02, gaps -0.10
        gap, high = deep < -0.040, z[s] - NORMAL[2] * (deep + 0.075)
        k = np.floor(high / length)
        nod_steel(t, s, "nod_panel", DOOR_TONE, 0.3)
        # The sprite's door has pale upright strips between darker fields: here two rails and the two ends of every slat, with sharp joints that
        # stand over each other. Shifted joints read as a brick wall.
        side = np.abs(y[s])
        rail = sharp(0.0, 0.055 - np.abs(side - 0.72))
        tones = np.random.default_rng(21).permutation(np.linspace(-4, 4, SLATS)).astype(np.float32)[np.clip(k, 0, SLATS - 1).astype(int)]
        m.darken(t, s, -tones - 12 * rail - 3 * (side > 0.72) - 5 * sharp(0.8, high))
        used(t, s, y[s], high * 1.166, 1.0, seed=12, run=0.3)
        edge = np.abs(np.abs(side - 0.72) - 0.055)
        lines[s] = np.maximum(sharp(0.0, 0.009 - edge, 0.008), gap | (n[s, 2] > 0.7))
        # The lower lip of a slat is worn bright, in pieces.
        q = np.stack([y[s], k * 3.7, k * 0], 1).astype(np.float32)
        lip = (z[s] - NORMAL[2] * 0.052) % length
        m.darken(t, s, -10 * sharp(0.0, 0.020 - lip, 0.008) * sharp(0.46, noise(q, (3.4, 1, 1), 3, 13), 0.03))
    m.retint(t, t["frame leg visor door pipe post"], to=(272, 3.0), w=0.55)  # the sun of the game makes grey olive
    m.finish(t, t["wall roof pipe pit"])
    m.finish(t, t["frame leg visor drum hall door post"], 0.35)  # on small parts the wide ink of walls is a haze over everything
    # Dark paint of L 25 gives back 4 % of the light, and the sky on its gloss as much again: half metal takes that veil off.
    for names, rough_, metal_ in (("wall", 0.80, 0.5), ("roof frame leg post", 0.74, 0.45), ("beam visor door", 0.66, 0.35)):
        s = t[names]
        t.rough[s], t.metal[s] = np.clip(rough_ + 0.12 * (noise(p[s], 4.0, 3, 421) - 0.5), 0.5, 0.95), metal_
    nod_black(t, t["pit floor drum hall"], 0.75)
    nod_black(t, t["beam"] & ((n[:, 2] < 0.7) | (z < 0.95)), 0.85)

    # Bare metal: the furnace, the collars of the vents, the knuckles of the props. The lightest of the building, cool against the dark skin.
    s = t["steel"]
    nod_bare(t, s, 1.22)
    # The collar high on the chimney and the hinge boxes of the visor are plain dark steel; the foot of the chimney is its lightest part.
    s = t["steel"] & ((np.hypot(x - CHIMNEY[0], y - CHIMNEY[1]) < 0.4) | (door_ & (z > 1.3)))
    nod_steel(t, s, "nod_panel", -20, 0.6)
    s = t["pipe"] & (np.hypot(x - CHIMNEY[0], y - CHIMNEY[1]) < 0.33) & (z < 1.95)
    if s.any():
        near = step(1.95, 1.75, z[s])
        gap = step(0.65, 0.35, t.ao[s])
        m.coat(t, s, "nod_panel", 44)
        m.retint(t, s, to=(275, 1.5))
        m.darken(t, s, 10 * (1 - near) + 12 * gap + 8 * step(0.52, 0.66, noise(p[s], (9, 9, 1.5), 4, 14)))
        t.ao[s], t.metal[s], t.rough[s] = np.maximum(t.ao[s], 0.75 * (1 - gap) + 0.3 * gap), 0, 0.6
    s = t["steel"] & (np.hypot(x - DRUM[0], y - DRUM[1]) < 0.55)
    m.darken(t, s, 7 * step(0.50, 0.64, noise(p[s], (7, 7, 3), 4, 12)))
    m.smudge(t, s, "rust", 0.5 * step(0.62, 0.72, noise(p[s], (8, 8, 2.5), 4, 13)))
    nod_black(t, t["slot"])
    nod_black(t, t["wall door"], 0.94 * lines[t["wall door"]])
    t.h[t["wall door"]] -= 0.006 * lines[t["wall door"]]
    for s, off, along in slots:
        nod_slot(t, s, off, along, half=0.036)

    def pane(sel, u, v, half, high, slant=0.0):
        """Window painted on the wall: a black pane in a frame of bare steel, lighter below. u, v: metres from its middle."""
        d = np.minimum(half - np.abs(u - slant * v), high - np.abs(v) * 1.3)
        rim = sharp(-0.034, d, 0.008) * sharp(-0.002, -d, 0.008)
        t.col[sel] = mix(t.col[sel], m.shade(np.broadcast_to(m.P["steel_dark"], (len(u), 3)), -10 + 12 * sharp(0.0, -v)), rim)
        nod_black(t, sel, 0.96 * sharp(0.0, d, 0.008))
        t.h[sel] += 0.010 * rim - 0.012 * sharp(0.0, d, 0.012)

    s = t["wall"] & outer & (z > 0.58) & (z < 1.08)
    for middle in (250.6, 258.0, 265.4, 94.6, 102.0, 109.4):
        k = s & (np.abs(turn - middle) < 5.0)
        if k.any():
            pane(k, np.radians(turn[k] - middle) * reach[k], z[k] - 0.80, 0.098, 0.215)
    nod_black(t, t["glass"], 0.85)

    # Props and fan slats: the owner's colour.
    s = t["team"]
    low = np.where(z[s] < 0.9, z[s], 9.0)
    ends = [(*(np.array(e) * (1, side, 1)), r_) for apex, foot in LEGS for side in (-1, 1) for e, r_ in ((apex, 0.17), (foot, 0.24))]
    calm_red(t, s, 33, ends, seed=2, low=low)
    fans = s & (z > RIDGE + 0.02) & (np.abs(x + 0.42) < 0.27)
    t.col[fans] *= 0.55
    if door_:
        s = t["door"]
        length = HEAD / SLATS
        # The sign of the Brotherhood: frame and tail in the owner's colour on a black shield.
        # It is thrown onto the slats from the game's camera, so that the steps between plates and gaps do not cut it into strips.
        view = np.array((0.612372, -0.612372, 0.5))
        way = (-0.023 - (x[s] - front(z[s])) / math.hypot(1, 0.6)) / (NORMAL @ view)
        u, v = (y[s] + way * view[1] + 0.56) / 1.12, ((z[s] + way * view[2] - 0.55) * math.hypot(1, 0.6) + 0.56) / 1.12
        out = (n[s, 0] > 0.3) | (n[s, 2] > 0.5)
        worn = step(0.24, 0.36, noise(p[s], 9, 4, 17))
        shield, sign = stamp(nod_shield(), u, v) * out, stamp(nod_emblem(), u, v) * out * worn
        nod_black(t, s, 0.85 * shield * (1 - sign))
        tone = 0.72 * (0.82 + 0.3 * noise(p[s], 6, 3, 28)) * (1 - 0.35 * (way > 0.02))
        t.col[s] = mix(t.col[s], np.repeat(tone[:, None], 3, 1).astype(np.float32), sign)
        t.team[s] = np.maximum(t.team[s], sign)
        t.metal[s] *= 1 - sign
        t.rough[s] = mix(t.rough[s], np.float32(0.7), sign)
        t.ao[s] = mix(t.ao[s], np.float32(1.0), sign)
        if variant == "door_damaged":
            battered(t)
        return
    # Yard: Nod's concrete, faded tracks, a striped mark in the owner's colour in front of the door.
    s = t["pad"]
    q = p[s]
    far = np.where(q[:, 0] > 1.8, np.hypot((q[:, 0] - 1.8) / 2.18, q[:, 1] / 2.98), np.abs(q[:, 1]) / 2.95)
    lee = np.hypot(np.maximum(q[:, 0] - 0.87, 0), np.maximum(np.abs(q[:, 1]) - 1.55, 0))
    t.edge[s] = 0  # no pale rim
    nod_slab(t, s, np.maximum(np.maximum(1 - far, 0) * 2.4, 0.08), lee, stains=0.75, warm=True)
    # Faded tracks of the wheels, two broad bands of tread marks.
    bend = q[:, 1] - 0.05 * np.maximum(q[:, 0] - 1.5, 0) ** 2
    off = np.abs(np.abs(bend) - 0.60)
    tread = 0.55 + 0.45 * step(0.35, 0.65, np.abs((q[:, 0] + 0.6 * off) / 0.09 % 1 - 0.5) * 2)
    lanes = step(0.19, 0.14, off) * step(3.9, 2.2, q[:, 0]) * step(0.32, 0.55, noise(q, (1.0, 5, 1), 3, 18)) * tread
    m.darken(t, s, 4 + 13 * lanes)
    m.retint(t, s, strong=0.62)
    half = 1.12 + 0.10 * np.clip((q[:, 0] - 1.0) / 1.2, 0, 1)
    end = 1.72 + 0.48 * (np.abs(q[:, 1]) / 1.22) ** 2
    zone = step(half, half - 0.015, np.abs(q[:, 1])) * (q[:, 0] > 0.98) * step(end, end - 0.015, q[:, 0]) * (n[s, 2] > 0.8)
    u = (q[:, 0] - q[:, 1]) * 0.7071
    worn = step(0.30, 0.42, 0.6 * noise(q, 8, 4, 19) + 0.4 * noise(q, 26, 3, 20))
    stripe = step(0.0885, 0.0795, np.abs((u / 0.336 % 1) - 0.5) * 0.336)  # as wide as the dark between them
    t.col[s] = mix(t.col[s], rgb(30, 28, 28), 0.88 * zone * worn)
    tone = 0.78 * (0.80 + 0.30 * noise(q, 6, 3, 20))
    t.col[s] = mix(t.col[s], np.repeat(tone[:, None], 3, 1).astype(np.float32), 0.95 * zone * stripe * worn)
    t.team[s] = np.maximum(t.team[s], zone * stripe * worn)
    torn(t, t["torn"])
    if variant == "damaged":
        from scipy.spatial import cKDTree

        whole = t["wall frame roof leg pipe steel beam"]
        d, _ = cKDTree(p[t["torn"]][::5]).query(p[whole], distance_upper_bound=0.8, workers=8)
        m.wounds(t, whole, np.minimum(d, 9) * 1.3 + 0.035)
        mask = fractures(p * (0.42, 0.6, 1.0) + (0.4, 0, 0.6)) * t["wall frame roof leg team"] * step(0.50, 0.58, noise(p, 0.8, 2, 32))
        mask = mask.astype(np.float32)
        s = t["pad"]
        rough = 0.06 * np.stack([noise(p[s], 7, 3, 36 + i) - 0.5 for i in range(2)], 1)
        mask[s] = crack_lines(p[s][:, :2] + rough, SPLITS, 0.040)
        m.cracks(t, slice(None), mask)
        for centre, r in ((HOLE, 0.95), ((-0.30, 1.42, 1.56), 0.60), ((*DRUM, 1.40), 0.60), ((*STACK, 2.68), 0.35), ((0.20, -2.00, 0.75), 0.45), ((-1.8, 0.6, 1.2), 0.6)):
            soot(t, centre, r)
        # The hole in the long side is shallow: its lining is dark, so that it looks deep.
        k = t["torn"] & (np.linalg.norm((p - np.array(HOLE, np.float32)) / (1.35, 1.0, 1.0), axis=1) < 0.75)
        nod_black(t, k)
