"""Nod War Factory, 4x3 cells: a low bunker of dark plates, a paved yard in front. Units leave towards +X.

After Westwood's drawing (CONCEPTB: girders over an open pit, an oblong head with three oval vents over a band of
windows, pairs of props at the corners, a slit round the walls) with the places and heights of the sprite NAWEAP.
The walls are only 1.25 m high, so there is no ceiling: one looks through the girders into the hall. The door is seven
slats that slide up into the head, behind a visor with the windows that swings up. Clear height 1.40 m.

bar() and panel() are also used by other Nod buildings."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp, rise
from nod_hand_of_nod import rubble, soot, torn, unit, wound

NAME = "nod_war_factory"
FOLDER, ART = "structures/nod", "structures/nod/nod_war_factory_art.tres"
SIZE = {"": 2048, "damaged": 2048, "door": 1024, "door_damaged": 1024, "vents": 256}
VARIANTS = ("", "damaged", "door", "door_damaged", "vents")
PARTS = ["wall", "plate", "slot", "frame", "glass", "roof", "pit", "beam", "team", "leg", "steel", "pipe", "rust", "drum", "hall", "floor", "light", "pad", "door",
         "glow", "torn", "plate2", "plate3", "visor"]
BEVEL = 0.015

ROOF, SHOULDER, HEAD, BROW, RIDGE = 1.24, 1.06, 1.40, 1.48, 1.66
# Outline of the walls from the front block round the -Y side to the middle of the back, on the ground and at the roof.
FOOT = [(0.64, -1.90), (0.52, -2.30), (0.25, -2.56), (-0.40, -2.76), (-1.30, -2.84), (-2.20, -2.79), (-2.88, -2.60), (-3.32, -2.28), (-3.56, -1.75), (-3.67, -0.90), (-3.70, 0.0)]
EDGE = [(-0.26, -1.48), (-0.32, -1.63), (-0.50, -1.72), (-0.90, -1.78), (-1.40, -1.81), (-2.00, -1.79), (-2.44, -1.70), (-2.67, -1.50), (-2.80, -1.18), (-2.87, -0.60), (-2.89, 0.0)]
CENTRE = (-1.45, 0.0)
DOOR = (1.36, 1.25)  # half width of the opening at the ground and at the lintel
BACK = -0.95  # where the head ends and the open hall begins
SLATS = 7
VENTS = [(-0.42, y) for y in (-1.03, 0.0, 1.03)]
CHIMNEY, STACK, DRUM, COWL = (-1.93, 0.93), (-1.95, -0.36), (-2.32, -1.02), (-1.46, 1.32)
HOLE = (-1.62, -2.36, 0.62)
HINGE = 1.46


def front(z):
    """x of the sloped front at the height z."""
    return 0.97 - 0.60 * z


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
    conduit(b, damaged)


def conduit(b, damaged):
    """One thick pipe: over the edge of the roof, down the wall beside the windows, then along its foot to the rear prop."""
    top = [(-1.20, -1.55, 1.16), (-1.20, -1.66, 1.35), (-1.20, -1.86, 1.37), on_wall(3, 0.80, 1.13, 0.13)]
    foot = [on_wall(4, 1.0, 0.17, 0.125), on_wall(5, 1.0, 0.17, 0.125), on_wall(6, 0.55, 0.17, 0.125), on_wall(6, 0.80, 0.23, 0.10), on_wall(6, 0.95, 0.36, -0.03)]
    if damaged:  # torn away by the hit; the rest of it lies on the ground
        b.tube(top + [on_wall(3, 0.81, 0.86, 0.12)], 0.068, 8, "pipe", cap=True)
        b.tube([on_wall(5, 0.35, 0.18, 0.13)] + foot[1:], 0.068, 8, "pipe", cap=True)
        b.tube([(-0.62, -3.02, 0.06), (-0.98, -2.96, 0.07), (-1.10, -2.97, 0.12)], 0.066, 8, "pipe", cap=True)
    else:
        b.tube(top + [on_wall(3, 0.83, 0.30, 0.125), on_wall(3, 0.93, 0.185, 0.13), on_wall(4, 0.12, 0.17, 0.13)] + foot, 0.068, 8, "pipe")
    clamps = [(3, 0.72, 0.90, 1.00), (3, 0.74, 0.92, 0.66)][: 1 if damaged else 2]
    for i, u0, u1, z in clamps:
        bar(b, on_wall(i, u0, z, 0.115), on_wall(i, u1, z, 0.115), 0.060, 0.17, "steel")
    for i, u in ((4, 0.55), (5, 0.45), (6, 0.15))[1 if damaged else 0:]:
        p = on_wall(i, u, 0.17, 0.115)
        b.box(tuple(p), (0.06, 0.19, 0.19), "steel", yaw=math.degrees(math.atan2(p[1], p[0] - CENTRE[0])) + 90, floor=True)


def head_ring(z, xf, w, w2, cut, xb, extra=None):
    e = extra if extra else w * 0.8
    return [(xf, -w, z), (xf, -e, z), (xf, e, z), (xf, w, z), (xf - cut, w2, z), (xb, w2, z), (xb, -w2, z), (xf - cut, -w2, z)]


def head(b, damaged):
    """The head of the building: doorway, side windows, vents on top."""
    b.bone = "hull"
    at = DOOR[0] + (DOOR[1] - DOOR[0]) * SHOULDER / HEAD
    rings = [head_ring(0.0, front(0), 1.64, 2.03, 0.42, -1.05, DOOR[0]), head_ring(SHOULDER, front(SHOULDER), 1.445, 1.78, 0.36, -0.99, at),
             head_ring(HEAD, front(HEAD), 1.375, 1.66, 0.34, -0.95, DOOR[1]), head_ring(HEAD + 0.02, front(HEAD) + 0.05, 1.42, 1.71, 0.34, -0.97),
             head_ring(BROW + 0.03, front(BROW) + 0.04, 1.40, 1.69, 0.34, -0.97), head_ring(RIDGE - 0.02, front(BROW) - 0.05, 1.31, 1.56, 0.32, -0.88),
             head_ring(RIDGE, front(BROW) - 0.10, 1.26, 1.50, 0.30, -0.84)]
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
        bar(b, c[0] + (0.02, 0, 0), c[1] + (0.01, s * 0.01, 0), 0.10, 0.09, "steel")
        bar(b, c[1] + (0.01, s * 0.01, 0), c[2] + (0, s * 0.01, 0), 0.10, 0.09, "steel")
        for u in (0.05, 0.50, 0.95):
            bar(b, mix(c[0], c[1], u), mix(d[0], d[1], u), 0.065, 0.075, "frame")
        for u in (0.22, 0.46, 0.70, 0.94):
            bar(b, mix(c[1], c[2], u), mix(d[1], d[2], u), 0.060, 0.075, "frame")
        # Broad cheeks beside the door with a raised plate each, and one on the long side.
        q = [(front(0.08) - 0.05, 1.68, 0.08), (front(0.08) - 0.36, 1.97, 0.08), (front(0.98) - 0.32, 1.77, 0.98), (front(0.98) - 0.05, 1.51, 0.98)]
        q = [(x, y * s, z) for x, y, z in q]
        panel(b, q if s > 0 else q[::-1], 0.035, "plate2")
        for x in (0.10, -0.45):
            bar(b, (x, s * 1.40, RIDGE - 0.005), (x - 0.0, s * 1.66, BROW + 0.05), 0.07, 0.05, "frame")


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
    """The roof: girders with diagonals in every bay, some trusses deeper down."""
    b.bone = "hull"
    z = ROOF - 0.03
    xs, ys = np.linspace(-2.72, -1.02, 6), np.linspace(-1.56, 1.56, 8)

    def width(x):
        return float(np.interp(x, (-2.80, -2.67, -2.44, -2.0), (1.02, 1.36, 1.56, 1.66)))

    gone = {(1, 4), (2, 4), (2, 5), (3, 4), (3, 5), (2, 3)} if damaged else set()
    for i, x in enumerate(xs):
        w = width(x)
        pieces = [(-w, w)] if not (damaged and i in (2, 3)) else [(-w, 0.05 + 0.15 * (i - 2)), (0.98 - 0.2 * (i - 2), w)]
        for y0, y1 in pieces:
            girder(b, (x, y0, z), (x, y1, z), 0.062, 0.12, "beam")
    for j, y in enumerate(ys):
        x0 = -2.56 if j in (0, 7) else -2.76
        if damaged and j in (4, 5):
            girder(b, (x0, y, z - 0.004), (-2.30, y, z - 0.004), 0.055, 0.11, "beam")
            girder(b, (-1.22, y, z - 0.004), (BACK, y, z - 0.004), 0.055, 0.11, "beam")
        else:
            girder(b, (x0, y, z - 0.004), (BACK, y, z - 0.004), 0.055, 0.11, "beam")
        if j == len(ys) - 1:
            continue
        for i in range(len(xs) - 1):
            if (i, j) in gone or (i == 0 and j in (0, 6)):
                continue
            a, c = (xs[i], y), (xs[i + 1], ys[j + 1])
            if (i + j) % 2:
                a, c = (xs[i], ys[j + 1]), (xs[i + 1], y)
            girder(b, (*a, z + 0.004), (*c, z + 0.004), 0.040, 0.07, "rust" if (i * 3 + j * 5) % 11 == 0 else "beam")
    for x in (xs[1], xs[4]):
        girder(b, (x, -1.60, z - 0.24), (x, 1.60, z - 0.24), 0.05, 0.07, "rust")
        for y in ys[1:-1:2]:
            girder(b, (x, y, z - 0.24), (x, y + 0.446, z - 0.02), 0.035, 0.05, "rust")
    if damaged:  # girders that hang down into the hole
        bar(b, (-2.02, 0.10, z), (-1.86, 0.52, z - 0.52), 0.055, 0.09, "beam")
        bar(b, (-1.24, 0.55, z), (-1.62, 0.66, z - 0.44), 0.05, 0.08, "rust")


def fittings(b, damaged):
    """Small things that break the edges: clips on the coping, boxes on the rear wall, ducts and hatches on the head."""
    b.bone = "hull"
    for i in range(2, 18):
        p, q = on_wall(i, 0.42, ROOF - 0.02, 0.03), on_wall(i, 0.58, ROOF - 0.02, 0.03)
        bar(b, p, q, 0.13, 0.10, "steel" if i % 3 else "rust")
    for i, u in ((10, 0.5), (13, 0.5), (16, 0.4)):
        panel(b, [on_wall(i, u + 0.28, 0.60), on_wall(i, u - 0.28, 0.60), on_wall(i, u - 0.28, 0.98), on_wall(i, u + 0.28, 0.98)], 0.10, "frame", 0.03)
    for y in (-0.515, 0.515):
        b.box((-0.42, y, RIDGE + 0.02), (0.34, 0.09, 0.07), "steel", taper=0.015)
    b.tube([(-0.80, -1.30, RIDGE - 0.06), (-0.84, -1.30, RIDGE + 0.03), (-0.84, 1.30, RIDGE + 0.03), (-0.80, 1.30, RIDGE - 0.06)], 0.042, 6, "pipe")
    for y in (-0.9, 0.0, 0.9):
        b.box((-0.84, y, RIDGE + 0.01), (0.12, 0.08, 0.12), "steel")
    b.tube([(-0.95, -1.05, RIDGE - 0.10), (-1.12, -1.05, RIDGE - 0.14), (-1.18, -1.05, ROOF - 0.05)], 0.065, 7, "pipe")
    b.tube([(-0.95, 0.62, RIDGE - 0.10), (-1.12, 0.62, RIDGE - 0.14), (-1.18, 0.62, ROOF - 0.05)], 0.065, 7, "pipe")
    # A grated catwalk between furnace and chimney.
    if not damaged:
        for y in np.arange(-0.62, 0.60, 0.085):
            b.box((-2.36, y, ROOF + 0.045), (0.24, 0.045, 0.025), "steel")
        for x in (-2.49, -2.23):
            girder(b, (x, -0.68, ROOF + 0.05), (x, 0.66, ROOF + 0.05), 0.03, 0.06, "beam")


def machines(b, damaged):
    b.bone = "chimney"
    x, y = CHIMNEY
    top = 3.76
    b.lathe((x, y, 0), [(0.27, 0.90, "pipe"), (0.27, 1.27, "pipe"), (0.235, 1.33, "pipe"), (0.150, 1.92, "steel"), (0.160, 1.93, "steel"), (0.160, 1.98, "steel"), (0.128, 1.99, "pipe"), (0.112, 3.04, "steel"),
                        (0.235, 3.04, "steel"), (0.255, 3.07, "steel"), (0.235, 3.12, "steel"), (0.125, 3.13, "pipe"), (0.105, top, "pipe"), (0.075, top, "slot"), (0.07, top - 0.3, "slot"), (0, top - 0.3, "slot")], 14)
    for a in range(0, 360, 60):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        bar(b, (x + c * 0.225, y + s * 0.225, 3.10), (x + c * 0.112, y + s * 0.112, 3.67), 0.032, 0.036, "steel")
        bar(b, (x + c * 0.29, y + s * 0.29, 1.14), (x + c * 0.175, y + s * 0.175, 1.70), 0.050, 0.05, "steel")
    b.bone = "stack"
    x, y = STACK
    top = 2.18 if damaged else 2.98
    b.lathe((x, y, 0), [(0.175, 1.02, "pipe"), (0.175, 1.30, "pipe"), (0.120, 1.38, "pipe"), (0.112, 2.09, "pipe"), (0.130, 2.09, "steel"), (0.130, 2.16, "steel")]
            + ([(0.09, 2.18, "torn"), (0.0, 1.98, "torn")] if damaged else
               [(0.108, 2.17, "pipe"), (0.102, 2.88, "steel"), (0.120, 2.88, "steel"), (0.120, top, "steel"), (0.075, top, "slot"), (0.07, top - 0.3, "slot"), (0, top - 0.3, "slot")]), 12)
    b.tube([(x - 0.02, y - 0.24, 1.0), (x - 0.02, y - 0.24, 1.86), (x - 0.02, y - 0.20, 1.94), (x - 0.02, y - 0.08, 1.96)], 0.036, 6, "rust")
    b.bone = "drum"
    x, y = DRUM
    # Furnace: a drum with a groove, a dome of six segments, claws of rusty iron over it.
    b.lathe((x, y, 0), [(0.44, 0.0, "drum"), (0.44, 1.18, "drum"), (0.49, 1.20, "steel"), (0.49, 1.29, "steel"), (0.455, 1.30, "slot"), (0.455, 1.34, "slot"), (0.475, 1.35, "steel"), (0.45, 1.44, "torn" if damaged else "steel")]
            + ([(0.30, 1.30, "torn"), (0.0, 1.10, "torn")] if damaged else [(0.355, 1.545, "steel"), (0.20, 1.61, "steel"), (0.17, 1.605, "slot"), (0.15, 1.605, "steel"), (0.13, 1.67, "steel"), (0, 1.69, "steel")]), 18)
    for a in range(20, 380, 60):
        if damaged and a in (260, 320):
            continue
        b.ridge((x, y, 0), a, 0.13, [(0.57, 1.12), (0.575, 1.36), (0.50, 1.50)] + ([(0.42, 1.44)] if damaged else [(0.33, 1.615), (0.27, 1.585)]), [(0.44, 1.12), (0.45, 1.36), (0.42, 1.45)] + ([(0.415, 1.435)] if damaged else [(0.32, 1.56), (0.275, 1.575)]), "rust")
    b.tube([(x + 0.42, y + 0.18, 1.0), (x + 0.56, y + 0.22, 1.30), (x + 0.46, y + 0.42, 1.38), (x + 0.16, y + 0.58, 1.36), (x + 0.04, y + 0.66, 1.0)], 0.05, 7, "pipe")
    b.tube([(DRUM[0] + 0.40, DRUM[1] + 0.02, 1.26), (DRUM[0] + 0.70, DRUM[1] + 0.10, 1.30), (STACK[0] + 0.12, STACK[1] - 0.30, 1.30), (STACK[0] + 0.02, STACK[1] - 0.05, 1.30)], 0.055, 7, "steel")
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
LEGS = [((-0.02, -1.36, 1.50), (0.86, -2.02, 0.0)), ((-0.12, -1.48, 1.50), (0.52, -2.42, 0.0)), ((-2.78, -1.69, 1.20), (-3.36, -2.50, 0.0)), ((-2.88, -1.59, 1.20), (-3.68, -2.12, 0.0))]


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
                pieces = [(-0.02, 0.30), (0.72, 0.985)]
            for u, v in pieces:
                p, q = mix(top, low, u) + out * 0.05, mix(top, low, v) + out * 0.05
                bar(b, p, q, 0.135, 0.20, "team")
                for e in (0.10, 0.90) if v - u > 0.9 else (0.5,):
                    m = mix(p, q, e)
                    bar(b, m - along * 0.035, m + along * 0.035, 0.165, 0.235, "steel")
    for k in (0, 2):
        for s in (1, -1):
            b.bone = f"legs{k // 2}{'ab'[s < 0]}"
            tops, feet = [(np.array(LEGS[k][e]) + np.array(LEGS[k + 1][e])) / 2 * (1, s, 1) for e in (0, 1)]
            out = unit((feet - tops) * (1, 1, 0))
            side = np.array((-out[1], out[0], 0))
            # Knuckle: a block of the owner's colour on a steel pin.
            c = tops + out * 0.02 + (0, 0, 0.03)
            b.loft([[tuple(c + out * u * f + side * w * f + (0, 0, h)) for u, w in ((0.17, -0.15), (0.17, 0.15), (-0.13, 0.15), (-0.13, -0.15))] for f, h in ((1.0, -0.14), (1.0, 0.06), (0.7, 0.11))], "team")
            b.tube([c + side * 0.21 + (0, 0, -0.03), c - side * 0.21 + (0, 0, -0.03)], 0.065, 8, "steel", cap=True)
            if not (damaged and k == 0 and s > 0):
                for u in (0.42, 0.66):
                    ends = [mix(np.array(LEGS[k + e][0]), np.array(LEGS[k + e][1]), u) * (1, s, 1) + out * 0.03 for e in (0, 1)]
                    b.tube([ends[0], ends[1]], 0.030, 6, "steel")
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
        # Like clapboard: the lower edge stands out over the slat below.
        ins = 0.075
        a, c = np.array((front(lo), 0, lo)) - n * ins, np.array((front(hi), 0, hi)) - n * ins
        up = unit(c - a)
        prof = [a - n * 0.035, a + n * 0.045, a + up * 0.04 + n * 0.055, c - up * 0.04 + n * 0.018, c + n * 0.0, c - n * 0.045]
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


def shape(b, variant):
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
        wound(b, HOLE, 0.55, 0.20, ("wall", "slot", "frame", "glass"), seed=5, away=(0, 0.9, -0.3), squash=(1.35, 0.8, 0.85), cuts=3)
        wound(b, (-0.30, 1.42, 1.56), 0.32, 0.16, ("frame", "glass", "roof"), seed=6, away=(-0.6, -0.4, -0.5), squash=(1.0, 1.2, 1.0), cuts=3)
        for x in (-1.98, -1.58, -1.22):
            bar(b, (x, -2.58, 0.20), (x + 0.04, -2.00, 1.12), 0.06, 0.07, "rust")
        bar(b, (-2.2, -2.30, 0.62), (-1.0, -2.34, 0.60), 0.05, 0.06, "beam")
    hall(b, damaged)
    lattice(b, damaged)
    fittings(b, damaged)
    machines(b, damaged)
    legs(b, damaged)
    yard(b)
    if damaged:
        b.bone = "pad"
        rubble(b, ((-1.75, -2.92, 0.16, "wall"), (-1.25, -2.94, 0.13, "plate"), (-2.15, -2.90, 0.15, "frame"), (0.35, 2.62, 0.17, "team"), (0.10, 2.78, 0.12, "leg"),
                   (1.45, 1.75, 0.18, "frame"), (1.80, 1.30, 0.11, "wall"), (1.30, -2.05, 0.12, "steel"), (1.05, 2.30, 0.20, "team")))
        # The piece of the stack that came down, across the girders.
        with b.at(loc=(-1.50, -0.86, 1.32), rot=(0, 86, 62)):
            b.tube([(0, 0, -0.46), (0, 0, 0.46)], 0.105, 10, "pipe", cap=True)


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


def buildup():
    """The roof lifts the walls out of the ground, the props fold out, vents and machines come up, then the yard."""
    table = {"hull": Bone((-1.4, 0, 0), rise(1.45, 1, 12, 0.92, ease="smooth"))}
    for name, (x, y) in (("legs0a", (0, 1.5)), ("legs0b", (0, -1.5)), ("legs1a", (-2.7, 1.6)), ("legs1b", (-2.7, -1.6))):
        table[name] = Bone((x, y, 0.0), lambda f: ((0, 0, -1.62 * (1 - ramp(f, 2, 12.5, "smooth"))), 0, (mix(0.5, 1, ramp(f, 2, 9)),) * 2 + (1,)))
    for i in range(3):
        table[f"vent{i}"] = Bone((*VENTS[i], RIDGE), lambda f, i=i: ((0, 0, -2.6 if f < 7 else -0.20 * (1 - ramp(f, 8 + i * 0.6, 9.5 + i * 0.6)) - 1.45 * (1 - ramp(f, 1, 12, "smooth"))), 0, (1, 1, 1)))
    table["drum"] = Bone((*DRUM, 1.20), lambda f: ((0, 0, -3.0 if f < 7 else -0.55 * (1 - ramp(f, 8.5, 12)) - 1.45 * (1 - ramp(f, 1, 12, "smooth"))), 0, (1, 1, 1)))
    table["chimney"] = Bone((*CHIMNEY, 0), late(2.75, 12.5, 19))
    table["stack"] = Bone((*STACK, 0), late(1.95, 13.5, 18))

    def pave(f):
        s = mix(0.45, 1, ramp(f, 15, 20))
        return (0, 0, -30.0 if f < 14.5 else -0.09 * (1 - ramp(f, 14.5, 15.5))), 0, (s, mix(0.8, 1, ramp(f, 15, 18)), 1)

    table["pad"] = Bone((0.3, 0, 0), pave)
    return 22, table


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


def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, nod_emblem, nod_shield, noise, rgb, stamp, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    def hull(sel, colour, grime=1.0, streaks=1.0):
        """Dark plate with fine upright streaks and olive-brown runs."""
        if not sel.any():
            return
        q = p[sel]
        a = np.degrees(np.arctan2(q[:, 1], q[:, 0] + 1.45))
        fine, runs = noise(q, 24, 3, 2), noise(q, (6, 6, 0.9), 4, 3)
        planks = noise(np.stack([a * 0.55, q[:, 2] * 0.8, 0 * a], 1).astype(np.float32), 1.0, 3, 27)
        c = mix(colour * 0.80, colour * 1.22, noise(q, 1.7, 5, 1))
        c = c * (1 + 0.55 * streaks * (planks - 0.5))[:, None]
        c = mix(c, rgb(88, 74, 46), 0.50 * grime * step(0.52, 0.72, noise(q, (3.0, 3.0, 1.0), 4, 4)))
        c = mix(c, colour * 0.45, 0.55 * step(0.56, 0.74, runs))
        c = mix(c, rgb(98, 72, 46), 0.55 * grime * step(0.26, 0.02, q[:, 2] + 0.30 * (runs - 0.5)))
        c = mix(c, colour * 0.45, 0.55 * step(0.55, 0.15, t.ao[sel]))
        c = mix(c, np.minimum(colour * 2.1, 1), 0.60 * t.edge[sel] * step(0.38, 0.6, fine))
        t.col[sel] = c * (0.88 + 0.24 * fine)[:, None]
        t.rough[sel] = 0.62 + 0.25 * (runs - 0.5)
        t.metal[sel] = 0.3
        t.h[sel] += 0.0015 * fine + 0.002 * streaks * planks

    if variant == "vents":
        t.col[:], t.rough[:] = rgb(230, 60, 40), 0.4
        t.glow[:] = rgb(255, 74, 40)
        return
    hull(t["wall"], rgb(59, 58, 60), 0.8)
    # Plates of the outer wall: each its own tone, a joint between them, worn bright beside it. Above and below the slit they
    # are staggered, so that no joint runs through.
    s = t["wall"] & ((np.abs(y) > 1.75) | (x < -1.2)) & (np.abs(n[:, 2]) < 0.8)
    a = np.degrees(np.arctan2(y[s], x[s] + 1.45)) + 360
    wide = 12.5
    a = a / wide + np.where(z[s] > 0.47, 0.0, 0.5)
    index = np.floor(a).astype(int)
    tone = np.array((0.80, 1.28, 1.00, 1.55, 0.90, 1.34, 1.12))[(index * 3 + (z[s] > 0.47)) % 7]
    off = (a - index - 0.5) * math.radians(wide) * np.hypot(x[s] + 1.45, y[s])
    side = np.radians(wide) * np.hypot(x[s] + 1.45, y[s]) / 2 - np.abs(off)
    t.col[s] *= tone[:, None]
    wear = step(0.40, 0.62, noise(p[s], (9, 9, 2.0), 4, 51))
    t.col[s] = mix(t.col[s], rgb(150, 146, 138), 0.55 * wear * step(0.040, 0.022, side) * step(0.012, 0.020, side))
    t.col[s] = mix(t.col[s], rgb(112, 74, 40), 0.55 * step(0.30, 0.06, z[s] + 0.25 * (noise(p[s], (6, 6, 1.5), 4, 52) - 0.5)))
    groove(s, step(0.019, 0.011, side), 0.85, 0.010)
    t.rough[s] = np.maximum(t.rough[s], 0.82)
    t.metal[s] = 0.12
    # Two groups of three windows and a slit of narrow ones, painted on the plain wall: sunken dark panes that mirror a
    # little sky, a shadow under the upper edge of the frame, a worn lower one.
    turn = np.degrees(np.arctan2(y, x + 1.45)) + 360

    def windows(sel, share, column, inner, top, bottom, frame, colour):
        """share: height in the opening from 0 to 1; column: place in the pane from -0.5 to 0.5; inner: half width of the glass."""
        k, u, v = sel, column, share
        rim = step(-frame, -frame + 0.03, v) * step(1 + frame, 1 + frame - 0.03, v)
        pane = step(inner, inner - 0.03, np.abs(u)) * step(0.0, 0.04, v) * step(1.0, 0.96, v)
        c = mix(t.col[k], colour, rim)
        c = mix(c, colour * 1.9, 0.6 * rim * step(0.02, -0.02, v))
        glass = mix(bottom, top, step(0.35, 0.95, v - 0.25 * u)) * (1 - 0.75 * step(0.90, 0.98, v))[:, None]
        t.col[k] = mix(c, glass, pane)
        t.rough[k], t.metal[k] = mix(t.rough[k], 0.90, pane), t.metal[k] * (1 - pane)
        t.h[k] += 0.004 * rim - 0.009 * pane

    for first, pitch, low, high in ((251.0, 5.3, 0.70, 1.00), (291.0, 4.6, 0.695, 0.985)):
        k = t["wall"] & (y < 0) & (np.abs(n[:, 2]) < 0.8) & (turn > first - 0.4) & (turn < first + 3 * pitch + 0.4) & (z > low - 0.06) & (z < high + 0.06)
        cell = np.clip((turn[k] - first) / pitch, 0.0, 2.999)
        windows(k, (z[k] - low) / (high - low), cell - np.floor(cell) - 0.5, 0.42, rgb(46, 53, 65), rgb(7, 8, 10), 0.13, rgb(66, 65, 67))
    k = t["wall"] & ((np.abs(y) > 1.75) | (x < -1.2)) & (np.abs(n[:, 2]) < 0.8) & (z > 0.38) & (z < 0.55)
    windows(k, (z[k] - 0.405) / 0.115, (turn[k] / 4.2) % 1 - 0.5, np.where(np.floor(turn[k] / 4.2) % 4 == 0, 0.36, 0.46), rgb(16, 18, 22), rgb(6, 7, 8), 0.14, rgb(46, 45, 47))
    hull(t["plate"], rgb(77, 76, 76), 0.8)
    hull(t["plate2"], rgb(62, 61, 61), 1.0)
    hull(t["plate3"], rgb(90, 86, 80), 1.0)
    hull(t["frame"], rgb(54, 54, 58), 0.6, 0.3)
    hull(t["roof"], rgb(92, 91, 90), 0.8, 0.0)
    hull(t["leg"], rgb(56, 55, 58), 0.8, 0.2)
    hull(t["visor"], rgb(138, 136, 132), 0.8, 0.2)
    metal(t, t["slot"], rgb(17, 17, 19), 0.3, 0.7, 0.2)
    metal(t, t["beam"], rgb(150, 147, 142), 1.0, 0.55, 0.4)
    s = t["beam"]
    t.col[s] = mix(t.col[s], rgb(104, 74, 50), 0.55 * step(0.56, 0.70, noise(p[s], 3.2, 4, 21)))
    t.col[s] *= (0.35 + 0.65 * step(0.75, 1.12, z[s]))[:, None]
    metal(t, t["drum"], rgb(112, 112, 118), 0.9, 0.48, 0.5)
    s = t["drum"] & (z < 1.1)
    t.col[s] *= 0.55
    metal(t, t["steel"], rgb(172, 173, 184), 1.0, 0.40, 0.55)
    metal(t, t["pipe"], rgb(150, 148, 146), 1.0, 0.48, 0.4)
    s = t["pipe"] & (z > 1.3)
    c = step(0.52, 0.70, noise(p[s], (5, 5, 1.2), 4, 11))
    t.col[s] = mix(t.col[s], rgb(92, 74, 56), 0.6 * c)
    t.col[s] = mix(t.col[s], rgb(40, 36, 34), 0.65 * step(3.15, 3.95, z[s]))
    groove(s, line(z[s], 0.42, 0.016) * (np.abs(n[s, 2]) < 0.3), 0.45)
    metal(t, t["rust"], rgb(122, 62, 38), 0.9, 0.75, 0.25)
    s = t["glass"]
    t.col[s] = rgb(17, 18, 22) * (0.7 + 0.6 * noise(p[s], 3, 3, 14))[:, None]
    t.rough[s], t.metal[s] = 0.14, 0.0
    # The pit: dark, with a red glow round the furnaces.
    s = t["pit"]
    t.col[s] = rgb(38, 36, 36) * (0.5 + 0.8 * noise(p[s], 5, 4, 15))[:, None] * (0.45 + 0.55 * step(0.2, 1.1, z[s]))[:, None]
    t.rough[s] = 0.9
    s = t["hall"]
    metal(t, s, rgb(52, 52, 56), 0.4, 0.75, 0.3)
    groove(s, line(z[s], 0.23, 0.014) * (np.abs(n[s, 2]) < 0.5), 0.5)
    s = t["floor"]
    metal(t, s, rgb(66, 64, 61), 0.3, 0.75, 0.2)
    lane = step(0.035, 0.022, np.abs(np.abs(y[s]) - 0.98))
    t.col[s] = mix(t.col[s], rgb(150, 142, 120), 0.6 * lane * step(0.35, 0.5, noise(p[s], 9, 3, 16)))
    t.ao[s] = np.maximum(t.ao[s], 0.30)
    warm = np.exp(-((y[s] / 0.75) ** 2) - ((x[s] + 2.85) / 0.45) ** 2) + 0.7 * np.exp(-((x[s] + 1.55) / 0.4) ** 2 - ((np.abs(y[s]) - 1.38) / 0.35) ** 2)
    t.glow[s] = rgb(120, 22, 8) * np.clip(warm, 0, 1)[:, None]
    s = t["light"]
    t.col[s], t.glow[s], t.rough[s] = rgb(210, 60, 36), rgb(255, 60, 28), 0.3
    # Props and fan slats: the owner's colour, worn at the edges, dirty near the ground.
    s = t["team"]
    team_paint(t, s, 0.90, 0.74)
    low = step(0.42, 0.04, z[s] + 0.25 * (noise(p[s], (9, 9, 2), 3, 23) - 0.5))
    t.col[s] *= (1 - 0.38 * low - 0.22 * step(0.56, 0.72, noise(p[s], (10, 10, 1.5), 3, 24)))[:, None]
    fans = s & (z > RIDGE + 0.02) & (np.abs(x + 0.42) < 0.27)
    t.col[fans] *= 0.72
    if variant.startswith("door"):
        s = t["door"]
        hull(s, rgb(116, 114, 111), 0.9, 0.0)
        each = noise(np.stack([np.floor(z[s] / (HEAD / SLATS)) * 3.7, 0 * z[s], 0 * z[s]], 1).astype(np.float32), 1.0, 1, 26)
        streak = noise(p[s], (3, 11, 0.8), 3, 25)
        t.col[s] *= ((0.82 + 0.36 * each) * (0.86 + 0.28 * streak) * (0.66 + 0.34 * step(0.0, 0.05, z[s] % (HEAD / SLATS))))[:, None]
        for e in (-0.92, 0.92):
            groove(s, step(0.014, 0.007, np.abs(y[s] - e)), 0.55)
        # The sign of the Brotherhood: frame and tail in the owner's colour on a black shield.
        u, v = (y[s] + 0.56) / 1.12, ((z[s] - 0.52) * math.hypot(1, 0.6) + 0.56) / 1.12
        out = n[s, 0] > 0.3
        worn = step(0.24, 0.36, noise(p[s], 9, 4, 17))
        shield, sign = stamp(nod_shield(), u, v) * out, stamp(nod_emblem(), u, v) * out * worn
        t.col[s] = mix(t.col[s], rgb(20, 19, 21), 0.95 * shield)
        shade = 0.92 * (0.82 + 0.3 * noise(p[s], 6, 3, 28)) * (0.75 + 0.25 * step(0.0, 0.04, z[s] % (HEAD / SLATS)))
        t.col[s] = mix(t.col[s], np.repeat(shade[:, None], 3, 1).astype(np.float32), sign)
        t.team[s] = np.maximum(t.team[s], sign)
        t.metal[s] *= 1 - shield
        if variant == "door_damaged":
            battered(t)
        return
    # Yard: stained, cracked concrete with a striped mark in front of the door.
    s = t["pad"]
    q = p[s]
    c = mix(rgb(112, 110, 104), rgb(160, 157, 147), noise(q, 1.5, 5, 5))
    c = mix(c, rgb(140, 114, 58), 0.55 * step(0.48, 0.76, noise(q, 1.7, 5, 7)))
    c = mix(c, rgb(66, 62, 58), 0.45 * step(0.52, 0.80, noise(q, 1.3, 4, 8)))
    far = np.hypot((q[:, 0] - 1.75) / 2.22, q[:, 1] / 2.98) * (q[:, 0] > 1.75) + np.abs(q[:, 1]) / 2.98 * (q[:, 0] <= 1.75)
    c = mix(c, rgb(120, 92, 48), 0.5 * step(0.84, 1.0, far + 0.14 * (noise(q, 3, 3, 29) - 0.5)))
    c = c * (0.86 + 0.28 * noise(q, 30, 3, 6))[:, None]
    joints = fractures((q * (0.24, 0.24, 0.0) + (0.3, 0.2, 0.9)).astype(np.float32)) * step(0.50, 0.62, noise(q, 0.9, 2, 30))
    c = mix(c, rgb(86, 72, 46), 0.60 * joints)
    tracks = step(0.17, 0.08, np.abs(np.abs(q[:, 1]) - 0.55)) * step(3.6, 1.2, q[:, 0]) * step(0.30, 0.62, noise(q, (1.2, 9, 1), 4, 18))
    c = mix(c, rgb(52, 48, 46), 0.45 * tracks)
    t.col[s], t.rough[s] = c, 0.9
    half = 1.12 + 0.10 * np.clip((q[:, 0] - 1.0) / 1.2, 0, 1)
    end = 1.72 + 0.48 * (np.abs(q[:, 1]) / 1.22) ** 2
    zone = step(half, half - 0.015, np.abs(q[:, 1])) * (q[:, 0] > 1.02) * step(end, end - 0.015, q[:, 0]) * (n[s, 2] > 0.8)
    u = (q[:, 0] - q[:, 1]) * 0.7071
    worn = 0.45 + 0.55 * step(0.24, 0.40, noise(q, 8, 4, 19))
    stripe = step(0.0885, 0.0795, np.abs((u / 0.336 % 1) - 0.5) * 0.336)  # as wide as the dark between them
    t.col[s] = mix(t.col[s], rgb(30, 28, 28), 0.92 * zone * worn)
    v = 0.86 * (0.80 + 0.30 * noise(q, 6, 3, 20))
    t.col[s] = mix(t.col[s], np.repeat(v[:, None], 3, 1).astype(np.float32), 0.95 * zone * stripe * worn)
    t.team[s] = np.maximum(t.team[s], zone * stripe * worn)
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (0.42, 0.6, 1.0) + (0.4, 0, 0.6)) * t["wall plate plate2 plate3 frame roof pad leg team"] * step(0.50, 0.58, noise(p, 0.8, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.008 * crack
        for centre, r in ((HOLE, 1.0), ((-0.30, 1.42, 1.56), 0.60), ((*DRUM, 1.40), 0.70), ((*STACK, 2.15), 0.5), ((0.18, 2.05, 0.75), 0.45), ((-1.8, 0.6, 1.2), 0.6)):
            soot(t, centre, r)
        # The hole in the long side is shallow: its lining is dark, so that it looks deep.
        k = t["torn"] & (np.linalg.norm((p - np.array(HOLE, np.float32)) / (1.35, 1.0, 1.0), axis=1) < 0.75)
        t.col[k] *= 0.30
        t.rough[k], t.metal[k] = 0.95, 0.0
