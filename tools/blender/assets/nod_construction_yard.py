"""Construction Yard of Nod (GACNST in Nod's colours), 3x3 cells, after the original sprite; how things are built after Westwood's renders.

One design for both sides in the original: a long arch hall along Y, open towards -Y, a slope with three fans and a hood, the unfolded MCV with its
crane. What makes this one Nod's, kept from its earlier model: one straight slope of pressed sheet between heavy frames that run over the eave down to the ground as
struts, a girder in front of a black recess at its foot, a hood of dark steel with leaning ends and the sign on it. Outline and places follow the sprite.
The vehicle is built by gdi_mcv.py and painted by livery() below, as nod_mcv.py paints the whole one, which the clips show. Measured on the sprite: px = 72 + 12 (x + y), py = 108 - 6 (y - x) - 14.7 z."""
import math

import gdi_mcv as mcv
import numpy as np
from buildup_poses import GONE, grow, mix, move, ramp, turn
from kit import bevelled, holed, prune, ragged, solid, strip

NAME = "nod_construction_yard"
FOLDER, ART = "structures/nod", "structures/nod/nod_construction_yard_art.tres"
SIZE = {"": 2048, "damaged": 2048, "fans": 256, "fans_damaged": 256, "crane": 1024}
VARIANTS = ("", "damaged", "fans", "fans_damaged", "crane")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
CHASE = {"seconds": 2.0, "steps": 15, "row_delay": 1, "energy": 2.4, "warm": (1.0, 0.45, 0.05), "flash": (1.0, 0.85, 0.35),
         "pale": (1.0, 0.55, 0.10), "flare": (1.0, 0.40, 0.05), "deep": (0.9, 0.25, 0.02)}
SHARP = 22.0
PARTS = ["slope", "rib", "roof", "hood", "lip", "wall", "girder", "kerb", "floor", "dark", "steel", "post", "lamp",
         "stack", "blade", "torn", "crate", "cart", "stores"] + [p for p in mcv.PARTS if p != "steel"]
# The arch from the front, (x, z), from the foot on the left to the ridge.
ARCH = [(-2.90, 0.02), (-2.89, 0.28), (-2.82, 0.46), (-2.68, 0.62), (-2.46, 0.78), (-2.14, 0.96), (-1.70, 1.15), (-1.16, 1.34), (-0.55, 1.51), (0.02, 1.65), (0.48, 1.74)]
RIDGE, EAVE, STRUT = (0.48, 1.74), (2.41, 0.645), (2.80, 0.02)
Y0, Y1 = -1.30, 2.87
FRAME = 0.06  # height of frame and ribs over the roof
WALL = -1.17
LAMPS = [-1.15 + 0.667 * i for i in range(7)]
LAMPS_OUT = (2, 3, 5)  # of the damaged yard, as in the original
FANS = [-0.46, 0.72, 1.90]
FAN_X = 0.93
MIDDLE = 0.78  # of the hood
# The MCV has driven up facing -Y; its cab side stands as it was, the hood half has gone into the building.
MCV = (1.655, -1.74, 0.05)
POD_OUT = 0.05
POD, POD_ROT = (0.55, -1.50, 0.05), (0, 0, -90)  # the inner front track, turned across
JOINT, RISE, TURN, ENDS = (2.05, -2.32, 0.735), 26.5, 6.0, (0.72, 1.40, 2.06)
BOOM_ROT = (RISE, 0, 90 + TURN)
PIVOT = (2.05, -2.24)  # the foot of the crane on the cab
_out = 2.18 * math.cos(math.radians(RISE))
TIP = (JOINT[0] - _out * math.cos(math.radians(TURN)), JOINT[1] - _out * math.sin(math.radians(TURN)), JOINT[2] + 2.18 * math.sin(math.radians(RISE)))
CLAW_Z = 1.20
CRATE, OUT, IN_HALL = (-1.20, -1.55), (-1.20, -2.45), 0.90  # where the crane takes the crate, where it puts it, and y where it comes from
BED = 0.135  # height of the bed of the cart over the floor
SPARE = 0.74  # how far the sections of the beam can slide out, each
BEACON = (0.11, -1.205, 0.69)  # turning light on the free edge of the gable wall
FAN_W = 0.04  # height of the turning part over the slope
PITCH = math.degrees(math.atan2(RIDGE[1] - EAVE[1], EAVE[0] - RIDGE[0]))
SLOPE = math.dist(RIDGE, EAVE)


def lamp_at(i):
    """Socket of a lamp on the ridge; the first one stands on the frame."""
    return (0.49, LAMPS[i], RIDGE[1] + 0.005) if i else (0.485, Y0 + 0.085, RIDGE[1] + FRAME - 0.005)


def slope_z(x):
    return RIDGE[1] + (EAVE[1] - RIDGE[1]) * (x - RIDGE[0]) / (EAVE[0] - RIDGE[0])


def on_slope(x, y, w=0.0):
    a = math.radians(PITCH)
    return x + math.sin(a) * w, y, slope_z(x) + math.cos(a) * w


def offset(line, h):
    """The line moved outwards by h."""
    out = []
    for i, (x, z) in enumerate(line):
        n = []
        for j in (max(i - 1, 0), min(i, len(line) - 2)):
            (ax, az), (bx, bz) = line[j], line[j + 1]
            d = math.hypot(bx - ax, bz - az)
            n.append((-(bz - az) / d, (bx - ax) / d))
        nx, nz = n[0][0] + n[1][0], n[0][1] + n[1][1]
        k = 2 / (nx * nx + nz * nz)
        out.append((x + nx * k * h, z + nz * k * h))
    return out


def bar(b, line, y0, y1, out, inn, part, cut, lean=0.0):
    """Bar bent along the line, its upper edges cut off by `cut`; lean makes it narrower at the top."""
    rows = [offset(line, h) for h in (-inn, out - cut, out)]
    with solid(b):
        b.loft([[(rows[0][i][0], y0, rows[0][i][1]), (rows[0][i][0], y1, rows[0][i][1]), (rows[1][i][0], y1 - lean, rows[1][i][1]), (rows[2][i][0], y1 - lean - cut, rows[2][i][1]),
                 (rows[2][i][0], y0 + lean + cut, rows[2][i][1]), (rows[1][i][0], y0 + lean, rows[1][i][1])] for i in range(len(line))], part)


def on_arch(u, v, w):
    """Place on the flat piece of the arch that is broken in: u up along the arch, v is y, w the height over it."""
    (ax, az), (bx, bz) = ARCH[6], ARCH[9]
    d = math.hypot(bx - ax, bz - az)
    ux, uz = (bx - ax) / d, (bz - az) / d
    return ax + ux * u - uz * w, v, az + uz * u + ux * w


def broken_roof(b):
    """Two bays with a hole through which one looks into the hall; the rib across it has snapped."""
    y0, y1 = LAMPS[2], 1.03
    strip(b, ARCH, LAMPS[0], y0, 0, 0.09, "roof")
    strip(b, ARCH, y1, Y1 - 0.06, 0, 0.09, "roof")
    strip(b, ARCH[:7], y0, y1, 0, 0.09, "roof")
    strip(b, ARCH[9:], y0, y1, 0, 0.09, "roof")
    long = math.dist(ARCH[6], ARCH[9])
    b.ids["inner"] = b.ids["roof"]
    holed(b, on_arch, [(0, y0), (long, y0), (long, y1), (0, y1)], ragged(0.14, long - 0.16, y0 + 0.12, y1 - 0.06, 8, 5, 0.40), "roof", 0.05)
    # Sheet and a piece of the rib that hang in the hole.
    b.beam(on_arch(0.40, 0.86, -0.10), on_arch(1.02, 0.66, -0.34), 0.15, 0.07, "rib")
    b.beam(on_arch(0.12, 0.45, -0.05), on_arch(0.62, 0.52, -0.30), 0.30, 0.02, "torn")
    b.beam(on_arch(1.66, 0.52, -0.04), on_arch(1.22, 0.46, -0.26), 0.24, 0.02, "torn")


def hall(b, damaged):
    b.bone = "roof"
    if damaged:
        broken_roof(b)
    else:
        strip(b, ARCH, LAMPS[0], Y1 - 0.06, 0, 0.09, "roof")
    for i, y in enumerate(LAMPS):
        if damaged and i == 3:
            for line in (ARCH[:7] + [on_arch(0.20, 0, 0)[::2]], [on_arch(1.44, 0, 0)[::2]] + ARCH[9:]):
                bar(b, line, y - 0.085, y + 0.085, FRAME, 0.01, "rib", 0.025, 0.02)
        elif i:
            b.bone = f"rib {i}"
            last = i == len(LAMPS) - 1
            bar(b, ARCH, y - 0.085, y + 0.085 - 0.02 * last, FRAME, 0.01, "rib", 0.025, 0.02)
    # The frames: one band from the left foot over the ridge and the eave down to the ground, where it stands on a steel shoe.
    b.bone = "frame"
    bar(b, [*ARCH, EAVE, STRUT], Y0, Y0 + 0.17, FRAME, 0.09, "rib", 0.025)
    y0, y1 = LAMPS[-1] - 0.085, Y1 + 0.015
    if damaged:
        # The far frame has a piece missing beside the hole in the slope.
        bar(b, [RIDGE, on_sheet(0.42, 0, 0)[::2]], y0, y1, FRAME, 0.09, "rib", 0.025)
        bar(b, [on_sheet(1.22, 0, 0)[::2], EAVE, STRUT], y0, y1, FRAME, 0.09, "rib", 0.025)
        # One ragged end each: the skin of the frame, and a little burnt core in it.
        cut = [(y0, -0.09), (y1, -0.09), (y1, 0.035), (y1 - 0.025, FRAME), (y0 + 0.025, FRAME), (y0, 0.035)]
        for u, way, ends in ((0.42, 1, (0.03, 0.10, 0.17, 0.06, 0.13, 0.09)), (1.22, -1, (0.12, 0.05, 0.08, 0.15, 0.04, 0.10))):
            for part, inn, more in (("rib", 0.0, 0.0), ("torn", 0.018, 0.035)):
                mid = (y0 + y1) / 2
                ring = [(mid + (y - mid) * (1 - inn / 0.09), w * (1 - inn / 0.09)) for y, w in cut]
                with solid(b):
                    b.loft([[on_sheet(u - 0.02 * way, y, w) for y, w in ring], [on_sheet(u + way * (d + more * (1.4 - 8 * abs(d - 0.09))), y, w) for (y, w), d in zip(ring, ends)]], part)
    else:
        bar(b, [RIDGE, EAVE, STRUT], y0, y1, FRAME, 0.09, "rib", 0.025)
    for a, c in ((Y0, Y0 + 0.17), (y0, y1)):
        b.box((2.765, (a + c) / 2, 0.045), (0.21, c - a + 0.06, 0.09), "post", taper=0.02)
    # Back wall; it also closes the hall from the inside.
    b.bone = "back"
    outline = [(x * 0.985, z - 0.05) for x, z in ARCH] + [(EAVE[0] - 0.16, EAVE[1] + 0.02), (EAVE[0] - 0.16, 0.02)]
    with solid(b):
        b.loft([[(x, y, z) for x, z in outline] for y in (Y1 - 0.16, Y1 - 0.08)], "wall")
    b.bone = "stores"
    for x, y, z, size, yaw in ((-1.98, -0.50, 0.05, 0.32, 5), (-1.93, -0.10, 0.05, 0.25, -14)):
        b.box((x, y, z + size / 2), (size, size, size), "stores", yaw=yaw, taper=0.004, floor=True)


def on_sheet(u, v, w):
    """Place on the slope: u down from the ridge, v is y, w the height over it."""
    a = math.radians(PITCH)
    return RIDGE[0] + math.cos(a) * u + math.sin(a) * w, v, RIDGE[1] - math.sin(a) * u + math.cos(a) * w


HOLE = (2.27, Y1)  # the end of the slope that is torn open in the damaged yard, with the frame beside it


def broken_slope(b):
    """The far upper corner is torn away up to the frame: dark inside, a girder and a fan drum hanging in it."""
    y0, y1 = HOLE
    bar(b, [(0.40, 1.695), RIDGE, EAVE], Y0 + 0.12, y0 + 0.02, 0.0, 0.07, "slope", 0.02)
    strip(b, [on_sheet(1.34, 0, 0)[::2], EAVE], y0, y1, 0.0, 0.07, "slope")
    # What is left at the ridge: ragged teeth, the sheet cracks and does not bend.
    edge = [(0, y0), (0, y1), (0.10, y1), (0.22, y1 - 0.14), (0.13, y1 - 0.26), (0.30, y1 - 0.36), (0.20, y1 - 0.47), (0.42, y0 + 0.06), (0.36, y0)]
    plate(b, edge)
    plate(b, [(1.36, y0), (1.36, y1), (1.26, y1), (1.16, y1 - 0.12), (1.28, y1 - 0.24), (1.12, y1 - 0.37), (1.24, y1 - 0.46), (1.02, y0 + 0.05), (0.90, y0)][::-1])
    plate(b, [(0.30, y0 - 0.02), (0.36, y0 + 0.11), (0.52, y0 + 0.05), (0.64, y0 + 0.17), (0.78, y0 + 0.04), (0.92, y0 + 0.13), (1.02, y0 - 0.02)][::-1])
    # The black room below.
    b.face([b.bm.verts.new(on_sheet(u, v, -0.42)) for u, v in ((0.0, y0 - 0.3), (1.5, y0 - 0.3), (1.5, Y1 - 0.12), (0.0, Y1 - 0.12))], "dark")
    b.beam(on_sheet(0.08, y0 + 0.22, -0.12), on_sheet(0.98, y0 + 0.34, -0.17), 0.09, 0.09, "torn")
    b.beam(on_sheet(0.72, y0 - 0.05, -0.15), on_sheet(0.62, y1 - 0.22, -0.19), 0.08, 0.08, "torn")


def plate(b, outline):
    """Flat piece of the slope's sheet with thickness; outline in (u, v) of on_sheet, any shape."""
    import bmesh

    loops = [[b.bm.verts.new(on_sheet(u, v, w)) for u, v in outline] for w in (0.0, -0.07)]
    for ring, up in zip(loops, (True, False)):
        edges = [b.bm.edges.new((ring[i], ring[(i + 1) % len(ring)])) for i in range(len(ring))]
        for f in bmesh.ops.triangle_fill(b.bm, use_beauty=True, edges=edges)["geom"]:
            if isinstance(f, bmesh.types.BMFace):
                f.normal_update()
                if (f.normal.z > 0) != up:
                    f.normal_flip()
                f[b.part] = b.ids["slope" if up else "dark"]
                if b.bone is not None:
                    f[b._bone] = b.bones.index(b.bone)
        for i in range(len(ring)):
            b._seam(ring[i], ring[(i + 1) % len(ring)])
    n = len(outline)
    area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1] for i in range(n))
    for i in range(n):
        j = (i + 1) % n
        quad = (loops[1][i], loops[1][j], loops[0][j], loops[0][i])
        b.face(quad if area > 0 else quad[::-1], "torn")


def drum(b):
    """A cowl of thin sheet: a slight cone with a sharp upper edge."""
    r = 0.300
    b.lathe((0, 0, 0), [(r + 0.030, -0.03, "steel"), (r, 0.125, "steel"), (r - 0.030, 0.125, "dark"), (r - 0.030, 0.02, "dark"), (0, 0.02, "dark")], 20)


def front(b, damaged):
    """Slope with its hood, gable wall, girder and kerb at the foot."""
    b.bone = "slope"
    # The sheet starts inside the frame and ends in a deeper eave.
    if damaged:
        broken_slope(b)
    else:
        bar(b, [(0.40, 1.695), RIDGE, EAVE], Y0 + 0.12, Y1, 0.0, 0.07, "slope", 0.02)
    bevelled(b, [(2.26, 0.37), (2.415, 0.36), (2.425, 0.60), (2.26, 0.685)], "y", Y0 + 0.12, Y1 - 0.12, "slope", 0.02, 0.012)
    for i in range(len(LAMPS)):
        x, y, z = lamp_at(i)
        b.box((x, y, z + 0.005), (0.19, 0.19, 0.07), "post", floor=True, taper=0.02)
        b.lathe((x, y, z + 0.035), [(0.070, 0.0, "lamp"), (0.058, 0.060, "lamp"), (0, 0.088, "lamp")], 8)
    # Gable wall right behind the frame, its free edge leans over the hall; the MCV has backed into a dark opening.
    b.bone = "front"
    y0, y1, x1 = WALL, WALL + 0.10, EAVE[0] - 0.10
    (dx0, dx1), dz, deep = (0.66, 1.80), 0.62, 0.45
    roof = lambda x: slope_z(x) - 0.04  # noqa: E731
    left = lambda z: 0.26 - 0.13 * z  # noqa: E731
    # Straight up to the bar in the owner's colour, from there the free edge bends over to the arch.
    bend = [(0.02, 1.64), (-0.25, 1.565), (-0.16, 1.44), (-0.06, 1.30), (0.03, 1.15), (0.10, 1.00), (left(0.87), 0.87)]
    for outline in ([(left(0.02), 0.02), (dx0, 0.02), (dx0, dz), (dx0, roof(dx0)), (0.50, 1.70), *bend, (left(dz), dz)], [(dx0, dz), (dx1, dz), (dx1, roof(dx1)), (dx0, roof(dx0))],
                    [(dx1, 0.02), (x1, 0.02), (x1, roof(x1)), (dx1, roof(dx1)), (dx1, dz)]):
        with solid(b):
            b.loft([[(x, y, z) for x, z in outline] for y in (y0, y1)], "wall")
    x, y, z = BEACON
    b.box((x + 0.04, y + 0.03, z - 0.02), (0.17, 0.13, 0.04), "steel", floor=True)
    b.lathe(BEACON, [(0.055, 0.0, "lamp"), (0.050, 0.075, "lamp"), (0, 0.105, "lamp")], 8)
    room = [(dx0 - 0.02, y1 - 0.02), (dx0 - 0.02, y0 + deep), (dx1 + 0.02, y0 + deep), (dx1 + 0.02, y1 - 0.02)]
    for (ax, ay), (cx, cy) in zip(room, room[1:]):
        b.face([b.bm.verts.new(p) for p in ((ax, ay, 0.04), (ax, ay, dz + 0.02), (cx, cy, dz + 0.02), (cx, cy, 0.04))][::-1], "dark")
    b.box((x1 - 0.05, (y1 + 2.78) / 2, 0.32), (0.10, 2.78 - y1, 0.60), "wall")
    # Grey corner posts below the eave.
    for y in (Y0 + 0.085, Y1 - 0.075):
        b.box((2.355, y, 0.30), (0.10, 0.13, 0.56), "post")
    b.bone = "drums"
    for y in FANS:
        with b.at(loc=on_slope(FAN_X, y), rot=(0, PITCH, 0)):
            drum(b)
    hood(b, damaged)
    # A girder in front of a black recess: one leaning face below the eave.
    b.bone = "girder"
    a, c = Y0 + 0.20, Y1 - 0.18
    low = [(2.30, 0.02), (2.66, 0.02), (2.66, 0.14), (2.36, 0.42), (2.30, 0.42)]
    for ya, yb in ((a, -0.72), (-0.12, c)) if damaged else ((a, c),):
        with solid(b):
            b.loft([[(x, y, z) for x, z in low] for y in (ya, yb)], "girder")
    if damaged:
        # One bay is gone; bars of different length are left, its plate lies on the kerb.
        b.box((2.36, -0.42, 0.27), (0.12, 0.64, 0.50), "dark", floor=True)
        for ya, h0, h1, x in ((-0.68, 0.12, 0.44, 2.52), (-0.19, 0.12, 0.36, 2.56), (-0.33, 0.12, 0.26, 2.58)):
            b.beam((x, ya, h0), (x - 0.09, ya + 0.05, h1), 0.07, 0.07, "torn")
        b.beam((2.44, -0.75, 0.47), (2.47, -0.47, 0.44), 0.07, 0.07, "torn")
        with b.at(loc=(2.80, -0.36, 0.225), rot=(4, 12, 17)):
            b.box((0, 0, 0), (0.26, 0.44, 0.035), "girder", floor=True)
    b.bone = "kerb"
    kerb = [(2.58, 0.02), (2.95, 0.02), (2.985, 0.055), (2.985, 0.13), (2.955, 0.165), (2.66, 0.225), (2.58, 0.225)]
    bevelled(b, kerb, "y", -1.00, 2.72, "kerb", 0.025, 0.018)


def hood(b, damaged):
    """A long box of dark steel, its front leans over the slot, its ends lean back."""
    b.bone = "hood"
    y0, y1, k = MIDDLE - 1.74, MIDDLE + 1.72, 0.16
    back, low = (1.43, slope_z(1.43) - 0.05), (2.19, slope_z(2.19) - 0.06)
    whole = [back, low, (2.19, 0.905), (2.165, 0.915), (2.15, 1.18), (2.07, 1.245), (1.46, 1.225)]
    notch = [back, low, (2.19, 0.905), (1.86, 0.905), (1.86, 1.175), (2.15, 1.18), (2.07, 1.245), (1.46, 1.225)]

    def body(rows):
        with solid(b):
            b.loft(rows, "hood")

    def end(y, way):  # the outer end is smaller above the slope
        rows = []
        for by, pull in ((0.0, 1.0), (k, 0.0)):
            rows.append([(x - 0.10 * pull * (x > 1.5) * (z > 0.8), y + way * by, z - 0.05 * pull * (z > 1.0)) for x, z in whole])
        return rows

    bite = (0.0, 0.10, 0.02, 0.13, -0.05, 0.08, -0.02, 0.09)  # the break is not straight
    broken = lambda y, way: [(x, y + way * d, z) for (x, z), d in zip(notch, bite)]  # noqa: E731
    lip = [(1.82, 0.89), (2.03, 0.89), (2.03, 1.06), (1.96, 1.145), (1.82, 1.145)]
    body(end(y0, 1))
    if damaged:
        body([[(x, y0 + k, z) for x, z in notch], broken(1.24, 1)])
        bevelled(b, lip, "y", y0 + k, 1.18, "lip", 0.01, 0.01)
        # The far end has broken off and slid down a little; iron and scraps in the gap.
        with b.at(loc=(0.05, 0.05, -0.07), rot=(2.5, 0, -3)):
            body(end(y1, -1))
            body([broken(1.82, -1), [(x, y1 - k, z) for x, z in notch]])
        for x, z, by in ((1.66, 1.10, 0.0), (1.86, 1.10, 0.05), (2.06, 0.88, -0.04)):
            b.beam((x, 1.20, z), (x + 0.03, 1.64 + by, z - 0.10), 0.055, 0.055, "torn")
        b.box((1.80, 1.54, slope_z(1.80) + 0.01), (0.62, 0.46, 0.05), "torn", yaw=6)
        for x, y, size, yaw in ((1.62, 1.48, 0.17, 20), (1.90, 1.62, 0.14, 50), (2.14, 1.52, 0.15, 75)):
            b.box((x, y, slope_z(x) + 0.07), (size, size * 0.75, 0.10), "hood", yaw=yaw, taper=0.02)
    else:
        body(end(y1, -1))
        body([[(x, y, z) for x, z in notch] for y in (y0 + k, y1 - k)])
        bevelled(b, lip, "y", y0 + k, y1 - k, "lip", 0.01, 0.01)


def stacks(b, damaged):
    b.bone = "stacks"
    x, y = -1.30, 1.85
    b.lathe((x, y, 0), [(0.178, 1.20, "stack"), (0.178, 1.90, "stack"), (0.200, 1.92, "stack"), (0.200, 2.07, "stack"), (0.140, 2.07, "dark"), (0.130, 1.86, "dark"), (0, 1.86, "dark")], 18)
    b.tube([(x, y, 1.84), (x, y, 2.31)], 0.027, 5, "steel", cap=True)
    x, y = -1.84, 1.79  # in the same bay as the big one
    if damaged:
        # Snapped off; the upper piece lies on the roof.
        b.tube([(x, y, 0.96), (x, y, 1.42), (x + 0.012, y, 1.46)], [0.065, 0.065, 0.055], 10, "stack")
        b.lathe((x, y, 0), [(0.050, 1.455, "torn"), (0, 1.36, "torn")], 8)
        b.tube([(-1.58, 1.33, 1.265), (-1.02, 1.42, 1.445)], 0.063, 10, "stack", cap=True)
    else:
        b.lathe((x, y, 0), [(0.065, 0.96, "stack"), (0.065, 1.91, "stack"), (0, 1.94, "stack")], 10)


def vehicle(b):
    """The unfolded MCV, made of the parts of the MCV itself."""
    b.bone = "vehicle"
    first = len(b.bm.faces)
    with b.at(loc=MCV, rot=(0, 0, 180)):
        back = MCV[1] - (WALL + 0.22)  # it ends inside the dark opening
        mcv.belly(b, back + 0.04, 0.92, -0.492, -0.17)
        mcv.belly(b, back + 0.06, 0.62, -0.18, 0.30)
        mcv.cab(b, back)
        mcv.belt(b, back + 0.02)
        with b.at(mirror=True):
            mcv.pod(b, *mcv.PODS[1], POD_OUT)
    with b.at(loc=POD, rot=POD_ROT):
        mcv.pod(b, *mcv.PODS[1])
    x, y, z = JOINT
    b.lathe((*PIVOT, 0), [(0.165, 0.64, "keel"), (0.165, 0.73, "keel"), (0.13, 0.78, "keel"), (0, 0.78, "keel")], 12)
    mcv.settle(b, first)


def crane(b):
    """The MCV's beam with what hangs from it: two cables, a winch drum and four jointed legs. And the crate it lifts from a flat cart."""
    x, y, top = TIP
    b.bone = "boom"
    with b.at(loc=JOINT, rot=BOOM_ROT):
        mcv.boom(b, ENDS, spare=SPARE)
    mcv.settle(b)
    b.bone = "cable"
    for dy in (-0.065, 0.065):
        b.tube([(x, y + dy, CLAW_Z), (x, y + dy, top + 0.015)], 0.026, 4, "dark")
    b.bone = "claw"
    with b.at(loc=(x, y, CLAW_Z), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0, -0.145, "steel"), (0.092, -0.145, "steel"), (0.092, 0.145, "steel"), (0, 0.145, "steel")], 10)
    for i in range(4):
        b.bone = f"leg {i}"
        with b.at(loc=(x, y, CLAW_Z), rot=(0, 0, 45 + 90 * i)):
            b.beam((0.04, 0, -0.06), (0.40, 0, -0.12), 0.078, 0.070, "steel")
            b.beam((0.388, 0, -0.085), (0.47, 0, -0.50), 0.070, 0.062, "steel")
            b.beam((0.475, 0, -0.46), (0.36, 0, -0.70), 0.052, 0.046, "dark")


    b.bone = "crate"
    x, y = CRATE
    low, high = 0.055 + BED, 0.315 + BED
    bevelled(b, [(x - 0.14, low), (x + 0.14, low), (x + 0.14, high), (x - 0.14, high)], "y", y - 0.42, y + 0.42, "crate", 0.012, 0.012)
    b.bone = "cart"
    low, high = 0.115, 0.05 + BED
    bevelled(b, [(x - 0.215, low), (x + 0.215, low), (x + 0.215, high), (x - 0.215, high)], "y", y - 0.54, y + 0.54, "cart", 0.012, 0.012)
    for dy in (-0.36, 0.36):
        for dx in (-0.165, 0.165):
            with b.at(loc=(x + dx, y + dy, 0.108), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0, -0.035, "dark"), (0.058, -0.035, "dark"), (0.058, 0.035, "dark"), (0, 0.035, "dark")], 10)


def blades(b, which, start=0):
    """The turning part: a hub and five blades."""
    b.lathe((0, 0, 0), [(0.085, 0.0, "steel"), (0.085, 0.07, "steel"), (0, 0.092, "steel")], 10)
    for k in which:
        with b.at(rot=(0, 0, 72 * k + start)):
            with solid(b):
                b.loft([[(0.06, -0.035, 0.01), (0.06, 0.035, 0.05), (0.06, 0.029, 0.06), (0.06, -0.041, 0.02)],
                        [(0.238, -0.080, 0.002), (0.238, 0.080, 0.056), (0.238, 0.074, 0.066), (0.238, -0.086, 0.012)]], "blade")


def fans(b, damaged):
    """Damaged: the front one still turns, the others have lost blades and stand still."""
    for i, y in enumerate(FANS):
        b.bone = f"fan {i}"
        with b.at(loc=on_slope(FAN_X, y, FAN_W), rot=(0, PITCH, 0)):
            blades(b, ((0, 1, 2, 3, 4), (0, 1, 3), (2,))[i] if damaged else range(5), 25 * i)


def rubble(b):
    b.bone = "floor"
    for x, y, h, size, yaw, part in ((2.66, -1.62, 0.04, 0.10, 62, "torn"), (2.84, -1.75, 0.05, 0.13, 10, "kerb"), (2.30, -2.62, 0.04, 0.10, 75, "kerb"),
                                     (-2.22, -1.72, 0.05, 0.13, 50, "torn"), (-1.92, -1.95, 0.04, 0.09, 15, "roof"), (0.10, -1.62, 0.04, 0.10, 40, "torn"), (-0.55, 0.45, 0.06, 0.20, 30, "torn"),
                                     (-1.05, 0.75, 0.06, 0.24, 70, "roof")):
        b.box((x, y, 0.04 + h * 0.8), (size, size * 0.7, h * 1.6), part, yaw=yaw, taper=0.02)


EDGE = [(-1.83, -3.0), (2.25, -3.0), (2.62, -2.92), (2.92, -2.62), (3.0, -2.25), (3.0, 3.0), (-3.0, 3.0), (-3.0, -1.83)]


def shape(b, variant):
    if variant in ("fans", "fans_damaged"):
        return fans(b, variant == "fans_damaged")
    if variant == "crane":
        return crane(b)
    b.bone = "floor"
    b.loft([[(x, y, 0.0) for x, y in EDGE], [(x * 0.995, y * 0.995, 0.05) for x, y in EDGE]], "floor", floor=False)
    damaged = variant == "damaged"
    for part in (hall, front, stacks):
        part(b, damaged)
    vehicle(b)
    if damaged:
        rubble(b)
    # The ribs stand without a roof in the clips: there their undersides are seen from inside.
    prune(b, ("floor", "keel"), None if damaged else lambda bone, part, normal: part == "rib" and bone.startswith(("rib", "frame")))


def lights(b, damaged):
    for i in range(len(LAMPS)):
        if not damaged or i not in LAMPS_OUT:
            x, y, z = lamp_at(i)
            b.glow((x + 0.12, y - 0.12, z + 0.17), (0.612, -0.612, 0.50), 0.34, 0.34, i)
    b.beams((BEACON[0], BEACON[1] - 0.06, BEACON[2] + 0.05), 1.0)


def turning(direction=1):
    def pose(t):
        a = math.radians(PITCH)
        # The blades turn around the normal of the slope.
        out = {}
        for i in range(3):
            c, s = math.cos(math.tau * t * direction), math.sin(math.tau * t * direction)
            k = np.array((math.sin(a), 0, math.cos(a)))
            m = c * np.eye(3) + s * np.array(((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0))) + (1 - c) * np.outer(k, k)
            out[f"fan {i}"] = ((0, 0, 0), degrees(m))
        return out

    return pose


def degrees(m):
    """Angles around the fixed axes X, Y and Z of a turn, for rig_lib."""
    return tuple(math.degrees(v) for v in (math.atan2(m[2, 1], m[2, 2]), -math.asin(max(-1, min(1, m[2, 0]))), math.atan2(m[1, 0], m[0, 0])))


SECONDS = 4.0  # of the crane's work


def deliver(t):
    """A building has been placed: the beam slides out to the middle of the doorway, lifts the crate off the cart that brings it out of the hall, moves it
    straight forward onto the yard, where a lift takes it away, and draws in again. After the original, whose crane does this in 20 frames."""
    t *= SECONDS

    def ease(a, b):
        return ramp(t, a, b, "smooth")

    def polar(p):
        dx, dy = p[0] - JOINT[0], p[1] - JOINT[1]
        return np.array((math.degrees(math.atan2(-dx, dy)), math.hypot(dx, dy)))

    # The tip goes round in an arc to the crate, straight with it, and in an arc back.
    if t < 1.5:
        yaw, reach = mix(polar(TIP), polar(CRATE), ease(0.0, 0.95))
    elif t < 2.7:
        yaw, reach = polar(mix(np.array(CRATE), np.array(OUT), ease(1.55, 2.40)))
    else:
        yaw, reach = mix(polar(OUT), polar(TIP), ease(3.0, 3.9))
    out_there = ease(0.0, 0.95) - ease(3.0, 3.9)
    pitch = RISE - 8.5 * out_there
    beam = turn("Z", yaw) @ turn("X", pitch)
    longer = reach / math.cos(math.radians(pitch)) - 2.18
    rest = np.linalg.inv(turn("Z", BOOM_ROT[2]) @ turn("X", RISE))
    out = {}
    for name, share in (("boom", 0.0), ("boom 2", 0.5), ("boom 3", 1.0)):
        out[name] = (tuple((beam @ (0, longer * share, 0, 1))[:3]), degrees(beam @ rest))
    tip = np.array(JOINT) + (beam @ (0, 2.18 + longer, 0, 1))[:3]
    low = (0.42 - BED) * ease(0.85, 1.15) - 0.24 * ease(1.28, 1.55) + (0.24 + BED) * ease(2.30, 2.60) - 0.42 * ease(2.78, 3.15)
    shut = ease(1.12, 1.26) - ease(2.60, 2.75)
    sway = 2.0 * math.sin(math.tau * 1.3 * t) * ease(0.2, 0.7) * (1 - ease(2.4, 3.6)) * (1 - 0.7 * shut)
    hub_z = CLAW_Z - low
    off = math.sin(math.radians(sway)) * (tip[2] - hub_z)
    hub = np.array((tip[0] - off, tip[1], hub_z))
    out["cable"] = (tuple(tip - TIP), (0, sway, 0), (1, 1, (tip[2] - hub_z) / (TIP[2] - CLAW_Z)))
    out["claw"] = (tuple(hub - _HUB), (0, 0, 0))
    for i in range(4):
        a = math.radians(45 + 90 * i + 90)
        out[f"leg {i}"] = ((0, 0, 0), (math.cos(a) * 13 * shut, math.sin(a) * 13 * shut, 0))
    # The cart comes from the back of the hall, where nobody sees it, and goes back there; the crate goes below the yard.
    hall = IN_HALL - CRATE[1]
    hidden = t == 0 or t > 2.75
    cart = hall * (1 - ease(0.0, 0.85) + ease(1.50, 2.70))
    out["cart"] = ((0, hall if hidden else cart, -0.45 if hidden else 0), (0, 0, 0))
    if t < 1.27:
        at = (0, cart, 0 if t else -0.60)
    elif t < 2.62:
        at = (hub[0] - CRATE[0], hub[1] - CRATE[1], hub_z - (CLAW_Z - 0.42) - BED)
    else:
        at = (0, OUT[1] - CRATE[1], -BED - 0.40 * ease(2.80, 3.25)) if t < SECONDS else (0, hall, -0.60)
    out["crate"] = (at, (0, 0, 0))
    return out


_HUB = (TIP[0], TIP[1], CLAW_Z)
_FANS = {f"fan {i}": (None, on_slope(FAN_X, y, FAN_W)) for i, y in enumerate(FANS)}
_CRANE = {"boom": (None, JOINT), "boom 2": (None, JOINT), "boom 3": (None, JOINT), "cable": (None, TIP), "claw": (None, _HUB), "crate": (None, (*CRATE, 0.05)), "cart": (None, (*CRATE, 0.05))}
_CRANE.update({f"leg {i}": ("claw", (_HUB[0] + 0.08 * math.cos(math.radians(45 + 90 * i)), _HUB[1] + 0.08 * math.sin(math.radians(45 + 90 * i)), _HUB[2] - 0.08))
               for i in range(4)})
LOOPS = {
    "fans": (_FANS, {"spin": (2.6, turning())}, "ACTIVE", False),
    "fans_damaged": (_FANS, {"spin": (4.2, lambda t: {"fan 0": turning()(t)["fan 0"]})}),
    "crane": (_CRANE, {"deliver": (SECONDS, deliver)}, "PRODUCTION", False),
}
CLIP_DATA = {"crane": {"loop": False}}
# Lights that burn while a clip plays: {name: (role, seconds, place, reach, colour, [(second, energy)], width of the glow that is seen)}.
# It flickers as in the original, like welding: the light on the slab in each of the 20 frames there, above the first. The power
# makes up for the tone curve of the game, which would flatten the dips.
FLICKER = (0, 9, 17, 28, 35, 25, 39, 29, 35, 23, 44, 29, 37, 26, 36, 30, 37, 29, 19, 15, 0)
LAMPS_ON = {"hall": ("PRODUCTION", SECONDS, (-0.95, -0.30, 0.80), 4.6, (1.0, 0.97, 0.88), [(round(SECONDS * i / 20, 3), round(7.2 * (v / 44) ** 2.8, 2)) for i, v in enumerate(FLICKER)], 2.3)}


# --- Buildup, undeploy and sale. All of them move the same parts: those of the yard and the half of the MCV that disappears in it.
# Poses are counted in frames of the original buildup, 1 to 24.

_MCV = move(*MCV) @ turn("Z", 180)  # from the coordinates of the vehicle to those of the yard
_TAIL = MCV[1] - (WALL + 0.22)  # what lies behind this has been left out of the yard's vehicle
BAYS = range(len(LAMPS) - 1)


def _bay(y):
    return min(max(int((y - LAMPS[0]) / 0.667), 0), len(BAYS) - 1)


def _yard_piece(bone, part, c):
    if part in ("lamp", "post") and bone == "slope":
        return f"lamp {min(range(7), key=lambda i: abs(lamp_at(i)[1] - c.y))}"
    if bone in ("roof", "slope"):
        return f"{bone} {_bay(c.y)}"
    if bone == "frame":
        return "frame left" if c.x < RIDGE[0] else "frame right" if c.x < EAVE[0] else "strut"
    if bone == "drums":
        return f"drum {min(range(3), key=lambda i: abs(FANS[i] - c.y))}"
    if bone == "front" and c.y > -0.5 and c.x > 2.0:
        return "frame right" if part == "post" else "side"  # a post alone beside the girder would be a black block
    if bone == "vehicle":
        return "pivot" if part == "keel" else ("pod in" if c.x < 1.55 else "pod out") if part in ("lid", "pod", "track") else "cab"
    return bone


def _mcv_piece(bone, part, c):
    if part == "claw":
        return "hook"
    if part in ("belt", "roller") or part == "steel" and bone != "crane" and c.y < MCV[1] - 0.9:
        return None  # the yard has them too
    if bone == "crane":
        return None
    if part in ("lid", "pod", "track"):
        return None if c.y < MCV[1] + 0.3 else "old pod out" if c.x > MCV[0] else "old pod in"
    if c.x > MCV[0] + 0.115:  # the side of the cab: only what the yard lacks
        return "tail" if c.y > MCV[1] - _TAIL - 0.005 else None
    return "hood half"


_ACROSS = [(lambda bone, part, c: bone in ("roof", "slope") and part not in ("lamp", "post"), (0, y, 0), (0, 1, 0)) for y in LAMPS[1:-1]]
SOURCES = [
    (NAME, "", np.eye(4), _ACROSS + [(lambda bone, part, c: bone == "frame" and part == "rib", (x, 0, 0), (1, 0, 0)) for x in (RIDGE[0], EAVE[0])], _yard_piece),
    (NAME, "fans", np.eye(4), [], lambda bone, part, c: bone),
    (NAME, "crane", np.eye(4), [], lambda bone, part, c: None if bone in ("crate", "cart") else bone),
    ("nod_mcv", "", _MCV, [(lambda bone, part, c: bone != "crane" and part not in ("lid", "pod", "track"), (MCV[0] + 0.115, 0, 0), (1, 0, 0)),
                           (lambda bone, part, c: bone != "crane" and part not in ("lid", "pod", "track") and c.x > MCV[0] + 0.115, (0, MCV[1] - _TAIL, 0), (0, 1, 0))], _mcv_piece),
]
_BEAM = move(*JOINT) @ turn("Z", BOOM_ROT[2]) @ turn("X", RISE)  # where the beam is in the finished yard
_HOOK = _MCV @ move(*mcv.JOINT) @ turn("X", 1.8)  # and on the vehicle
_POD = move(*POD) @ turn("Z", POD_ROT[2])


def _sections(out, beam, last, middle=0.0):
    """The three sections of the beam, slid out (or in, below 0) by so many metres."""
    for name, by in (("boom", 0.0), ("boom 2", middle), ("boom 3", last)):
        out[name] = beam @ move(0, by, 0) @ np.linalg.inv(_BEAM)


def _hang(out, beam, hub, size=1.0, fold=0.0):
    """Cables and claw under the tip of the beam; hub: height of the winch drum, fold: degrees the legs are drawn in."""
    x, y, z = (beam @ (0, 2.18, 0, 1))[:3]
    hub = min(hub, z - 0.12)
    out["cable"] = move(x - TIP[0], y - TIP[1], z - TIP[2]) @ grow(size, size, (z - hub) / (TIP[2] - CLAW_Z), TIP)
    out["claw"] = move(x - TIP[0], y - TIP[1], hub - CLAW_Z) @ grow(size, size, size, _HUB)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        at = np.array(_HUB) + (0.08 * math.cos(a), 0.08 * math.sin(a), -0.08)
        out[f"leg {i}"] = out["claw"] @ turn("Z", 45 + 90 * i, at) @ turn("Y", fold, at) @ turn("Z", -45 - 90 * i, at)


def _ribs(out, f, reach, height, apart, x, y, z=0.0):
    """The seven ribs, packed into one bar (apart 0) or in their places (1); reach and height: share of the arch that stands."""
    for i, at in enumerate(LAMPS):
        foot = (ARCH[0][0], at if i else Y0 + 0.085, 0.03)
        packed = y + (i - 3) * 0.17
        k = (reach(i), height(i))
        out[f"rib {i}" if i else "frame left"] = move(x * (1 - apart), mix(packed, foot[1], apart) - foot[1], z) @ grow(max(k[0], 0.07), 1, max(k[1], 0.20), foot)


def _slope_bay(k):
    return grow(k, 1, k, (EAVE[0] - 0.02, 0, 0.56)) if k > 0.01 else GONE


def _roof_bay(i, k):
    return grow(1, k, 1, (0, LAMPS[i + 1] - 0.02, 0)) if k > 0.01 else GONE


def _sunk(k, way):
    """From k = 0, hidden by the length of `way`, to 1, in place."""
    return move(*(np.asarray(way, float) * (1 - k))) if k > 0 else GONE


def _pop(k, at):
    return grow(k, k, k, at) if k > 0.01 else GONE


_IN = np.array((-math.sin(math.radians(PITCH)), 0, -math.cos(math.radians(PITCH))))  # into the slope


def unfold(f):
    """The MCV drives from the middle to its corner while the floor and a bar with all ribs come out of it; the crane turns round, ribs, slope
    and roof close from the back to the front, fans, struts, hood, kerb and chimneys come last."""
    s = lambda a, b: ramp(f, a, b, "smooth")  # noqa: E731
    out = {}
    # The vehicle.
    go = s(1.3, 5.0)
    drive = move(MCV[0] * go, MCV[1] * go, 0.05 * go) @ turn("Z", 180 + 24 * math.sin(math.pi * go)) @ np.linalg.inv(_MCV)
    out["cab"] = out["pod out"] = out["tail"] = drive
    out["old pod in"] = drive @ move(0, 0.35 * s(5, 8), 0)
    out["old pod out"] = drive @ move(0, 0.35 * s(5, 8), -0.50 * s(5.0, 6.8)) if f < 6.8 else GONE  # makes room for the girder
    out["hood half"] = drive @ move(0, 1.95 * s(4.6, 9.5), 0)
    if f >= 16.5:
        out["tail"] = out["old pod in"] = out["hood half"] = GONE  # by now the hall hides them
    out["pivot"] = drive @ _pop(s(5, 7), (*PIVOT, 0.60))
    k, c = s(4.5, 8.0), (0.70, 0.30, 0.0, 1.0)
    a, b = (_MCV @ c)[:3], (_POD @ c)[:3]
    out["pod in"] = drive @ move(*(a + (b - a) * k)) @ turn("Z", 180 + 90 * k) @ move(-c[0], -c[1]) @ np.linalg.inv(_POD)
    # The crane: its foot moves to the front, it turns to the side, later it rises.
    k = s(4.6, 9.0)
    foot = mix((_MCV @ (*mcv.JOINT, 1))[:3], np.array(JOINT), k) + (0, 0, 0.16 * math.sin(math.pi * k))
    pitch = 1.8 + 6.2 * k + (RISE - 8.0) * s(13.5, 20.0)
    beam = drive @ move(*foot) @ turn("Z", 180 - (180 - BOOM_ROT[2]) * k) @ turn("X", pitch)
    _sections(out, beam, 0.065 * (1 - k))
    k = s(6.6, 8.2)
    out["hook"] = GONE if f >= 8.2 else beam @ move(0, 2.10, 0) @ turn("X", -75 * k) @ grow(1 + 0.4 * k, 1 + 0.4 * k, 1 + 0.4 * k) @ move(0, -2.10, 0) @ np.linalg.inv(_HOOK)
    if f < 7.6:
        out.update({x: GONE for x in ("cable", "claw", "leg 0", "leg 1", "leg 2", "leg 3")})
    else:
        _hang(out, beam, mix(0.75, CLAW_Z, s(14.5, 20.0)), 0.35 + 0.65 * s(7.6, 9.6), 55 * (1 - s(8.2, 10.4)))
    # Floor, ribs, girder.
    out["floor"] = move(0, 0, -0.045 * (1 - s(1.4, 2.2))) @ grow(mix(0.16, 1, s(1.4, 5.2)), mix(0.30, 1, s(1.6, 7.0)), 1, (1.9, -2.3, 0)) if f > 1.35 else GONE
    out["floor"] = move(-MCV[0] * (1 - go) * 0.9, -MCV[1] * (1 - go) * 0.9) @ out["floor"] if f > 1.35 else GONE
    edge = MCV[0] * (go - 1) * 0.9 + 1.9 - 4.9 * mix(0.16, 1, s(1.4, 5.2))  # of the floor: the ribs stand on it, not beside it
    if f < 1.5:
        out.update({x: GONE for x in ("frame left", *(f"rib {i}" for i in range(1, 7)))})
    else:
        _ribs(out, f, lambda i: s(7.6 + (6 - i) * 0.25, 10.4 + (6 - i) * 0.25), lambda i: mix(0.20, 1, s(7.0 + (6 - i) * 0.25, 9.6 + (6 - i) * 0.25)), s(4.6, 7.2),
              max(0.0, edge + 2.98), mix(-0.1, 0.4, s(1.5, 4.8)))
    k = s(5.5, 9.5)
    out["girder"] = grow(1, k, mix(0.6, 1, k), (0, -1.10, 0.02)) if f > 5.5 else GONE
    out["side"] = grow(1, 1, s(8.0, 10.0), (0, 0, 0.02)) if f > 8 else GONE
    out["back"] = grow(1, 1, s(9.0, 11.5), (0, 0, 0.02)) if f > 9 else GONE
    # Slope and roof, bay after bay from the back.
    for i in BAYS:
        start = 9.4 + (5 - i) * 0.75
        out[f"slope {i}"] = _slope_bay(s(start, start + 1.9))
        out[f"roof {i}"] = _roof_bay(i, s(start + 1.0, start + 2.3))
    out["frame right"] = _slope_bay(s(13.4, 15.2))
    for i in range(7):
        start = 11.0 + (6 - i) * 0.72
        out[f"lamp {i}"] = _pop(s(start, start + 0.6), lamp_at(i))
    for i in range(3):
        start = 13.4 + (2 - i) * 1.1
        out[f"drum {i}"] = _sunk(s(start, start + 1.2) if f > start else 0, _IN * 0.22)
        out[f"fan {i}"] = _pop(s(start + 0.9, start + 1.9), on_slope(FAN_X, FANS[i], FAN_W))
    # The struts hang below the eave first, then they swing out onto the ground.
    out["strut"] = turn("Y", 38 * (1 - s(15.6, 18.2)), (EAVE[0], 0, EAVE[1])) @ _slope_bay(s(14.8, 15.6))
    out["stores"] = _pop(s(12.0, 13.5), (-2.05, -0.20, 0.05))
    out["front"] = grow(1, 1, s(14.0, 16.6), (0, 0, 0.02)) if f > 14 else GONE
    out["stacks"] = _sunk(s(16.0, 21.5) if f > 16 else 0, (0, 0, -0.95))
    out["hood"] = _sunk(s(17.0, 21.5) if f > 17 else 0, _IN * 0.46)
    out["kerb"] = grow(s(18.0, 21.5), 1, 1, (2.56, 0, 0.02)) if f > 18 else GONE
    return out


def dismantle(f):
    """A sale: the yard is taken apart from top to bottom, the vehicle as well, and the floor goes last. No MCV is left over."""
    s = lambda a, b: ramp(f, a, b, "smooth")  # noqa: E731
    out = {x: GONE for x in ("tail", "old pod out", "old pod in", "hood half", "hook")}
    gone = lambda k, m: m if k < 0.995 else GONE  # noqa: E731
    out["stacks"] = gone(s(1.0, 5.0), move(0, 0, -0.95 * s(1.0, 5.0)))
    out["hood"] = gone(s(2.0, 6.0), move(*(_IN * 0.46 * s(2.0, 6.0))))
    out["kerb"] = gone(s(2.0, 5.0), grow(1 - s(2.0, 5.0), 1, 1, (2.56, 0, 0.02)))
    # Roof and slope open from the front to the back.
    for i in range(7):
        out[f"lamp {i}"] = _pop(1 - s(3.5 + i * 0.7, 4.1 + i * 0.7), lamp_at(i))
    for i in range(3):
        out[f"fan {i}"] = _pop(1 - s(2.6 + i * 0.9, 3.4 + i * 0.9), on_slope(FAN_X, FANS[i], FAN_W))
        k = s(3.2 + i * 0.9, 4.4 + i * 0.9)
        out[f"drum {i}"] = gone(k, move(*(_IN * 0.22 * k)))
    for i in BAYS:
        start = 4.6 + i * 0.75
        out[f"roof {i}"] = _roof_bay(i, 1 - s(start, start + 1.3))
        out[f"slope {i}"] = _slope_bay(1 - s(start + 0.6, start + 2.3))
    out["frame right"] = _slope_bay(1 - s(4.6, 6.6))
    out["strut"] = turn("Y", 38 * s(2.0, 4.6), (EAVE[0], 0, EAVE[1])) @ _slope_bay(1 - s(4.6, 5.4))
    out["stores"] = _pop(1 - s(6.5, 8.0), (-2.05, -0.20, 0.05))
    out["front"] = gone(s(5.0, 7.6), grow(1, 1, 1 - s(5.0, 7.6), (0, 0, 0.02)))
    out["back"] = gone(s(9.5, 12.0), grow(1, 1, 1 - s(9.5, 12.0), (0, 0, 0.02)))
    out["side"] = gone(s(9.5, 11.0), grow(1, 1, 1 - s(9.5, 11.0), (0, 0, 0.02)))
    k = s(10.5, 14.5)
    out["girder"] = gone(k, grow(1, 1 - k, 1, (0, 2.75, 0.02)))
    if f < 17.4:
        _ribs(out, f, lambda i: 1 - s(9.5 + i * 0.25, 12.5 + i * 0.25), lambda i: 1 - s(10.3 + i * 0.25, 13.3 + i * 0.25), 1 - s(13.0, 15.8), 0.0, 0.6, -0.50 * s(15.4, 17.4))
    else:
        out.update({x: GONE for x in ("frame left", *(f"rib {i}" for i in range(1, 7)))})
    # The crane draws in claw and beam, lies down beside the cab and goes under the floor.
    k = s(7.0, 10.5)
    beam = move(-0.75 * s(9.0, 12.5), 0, -0.62 * s(9.0, 12.5) - 0.35 * s(12.8, 15.0)) @ move(*JOINT) @ turn("Z", BOOM_ROT[2]) @ turn("X", mix(RISE, 1.0, s(3.0, 8.0)))
    _sections(out, beam, -0.92 * k, -0.34 * k)
    if f >= 15.0:
        out["boom"] = out["boom 2"] = out["boom 3"] = GONE
    if f < 7.0:
        _hang(out, beam, mix(CLAW_Z, 0.75, s(2.0, 5.5)), 1 - 0.65 * s(4.8, 7.0), 60 * s(2.5, 5.5))
    else:
        out.update({x: GONE for x in ("cable", "claw", "leg 0", "leg 1", "leg 2", "leg 3")})
    out["pivot"] = _pop(1 - s(9.5, 11.0), (*PIVOT, 0.60))
    for name, start, way in (("pod in", 11.5, (-0.18, -0.10)), ("pod out", 12.5, (0.30, 0.0)), ("cab", 14.5, (0.0, 0.0))):
        k = s(start + 1.0, start + 4.0)
        out[name] = gone(k, move(way[0] * s(start, start + 1.5), way[1] * s(start, start + 1.5), -0.75 * k))
    out["floor"] = gone(s(18.0, 24.0), grow(1 - 0.97 * s(19.5, 24.0), 1 - 0.95 * s(18.0, 23.0), 1, (0.6, -0.6, 0)))
    return out


def buildup():
    return {"buildup": (3.0, 21.5, 0, unfold), "sell": (2.0, 24, 0, dismantle)}


# --- Paint. Tones are steps of L on the neutral paint below the owner's colour; the numbers were set by measuring every part in the game
# picture against the same place in the sprite.

TONE = dict(arch=41, frame=20, slope=8, fascia=8, girder=6, under=2, lip=0, stack=30, bar=16)


def bay(x):
    """Metres along the arch from its left foot, for places on or near it: (x, z)."""
    pts = np.array(ARCH, np.float32)
    best, arc, run_ = np.full(len(x), 9.0), np.zeros(len(x)), 0.0
    for a, c in zip(pts, pts[1:]):
        w = np.linalg.norm(c - a)
        k = np.clip((x - a) @ (c - a) / w**2, 0, 1)
        d = np.linalg.norm(x - a - k[:, None] * (c - a), axis=1)
        arc, best = np.where(d < best, run_ + k * w, arc), np.minimum(d, best)
        run_ += w
    return arc


def paint_roof(t):
    """Old pressed sheet between the ribs, grey with ochre dust; dark red below, as in the sprite."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p.T
    n, roof = t.n, t["roof"]
    outside = roof & (n[:, 2] - 0.6 * n[:, 0] > 0.05) & (np.abs(n[:, 1]) < 0.5)
    m.coat(t, roof, "team", TONE["under"])
    s = outside
    a, i = bay(np.stack([x[s], z[s]], 1)), np.floor((y[s] - LAMPS[0]) / 0.667)
    m.coat(t, s, "steel_dark", -5, 3)
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.45)
    m.retint(t, s, to=(270, 1.5))
    m.darken(t, s, 20 + 5 * ((i * 0.618) % 1 - 0.5))
    # Corrugated from the foot to the ridge; one lap joint in every bay, never at the same height.
    wave = 0.5 + 0.5 * np.cos((y[s] - LAMPS[0]) / 0.0953 * math.tau)
    m.darken(t, s, 8 * (1 - wave))
    t.h[s] += 0.010 * wave
    lap = np.array((2.45, 1.35, 2.95, 1.85, 2.60, 1.55))[np.clip(i, 0, 5).astype(int)]
    m.seam(t, s, a - lap, "roof")
    p = np.stack([y[s], a, a * 0], 1).astype(np.float32)
    side = np.abs((y[s] - LAMPS[0]) / 0.667 % 1 - 0.5) * 2
    m.smudge(t, s, "stain", 0.72 * step(0.49, 0.62, noise(p, (3.4, 1.7, 1), 5, 150)) * step(0.35, 0.6, noise(p, (11, 4, 1), 3, 154)))
    m.smudge(t, s, "gdi_olive", 0.45 * step(0.50, 0.72, noise(p, (9, 1.3, 1), 5, 151) + 0.10 * side))
    m.smudge(t, s, "soot", 0.45 * step(0.50, 0.66, noise(p, (7, 0.8, 1), 4, 152)) * step(0.1, 0.8, side))


def team(t, sel, tone, bites, seed, spots=(), low=None):
    """nod_team, but its scratches and chips stay in a few clusters: spots (x, y, z, radius), or where a broad noise is highest. Large faces are
    calm sheet in between: all of its marks on eighteen square metres would look like marble."""
    import materials as m
    import materials_nod as nod
    from paint_lib import mix, noise, step

    nod.nod_team(t, sel, tone, bites, seed, low)
    worn = t.col[sel].copy(), t.team[sel].copy(), t.rough[sel].copy()
    p = t.p[sel]
    m.coat(t, sel, "team", tone, seed)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.team[sel] = 0, 1
    m.darken(t, sel, 6 * step(0.40, 0.62, noise(p, 1.6, 4, 260 + seed)) + 7 * (noise(p, 16, 3, 264 + seed) - 0.5) + 3)
    fringe = 0.5 * (noise(p, 5, 4, 300 + seed) - 0.5)
    if spots:
        k = np.max([step(1.0, 0.72, np.linalg.norm(p - np.float32(q[:3]), axis=1) / q[3] + fringe) for q in spots], axis=0)
    else:
        k = step(0.60, 0.66, noise(p, 1.5, 2, 310 + seed) + 0.25 * fringe)
    k = np.maximum(k, 0.12)
    t.col[sel], t.team[sel], t.rough[sel] = mix(t.col[sel], worn[0], k), 1 - k * (k > 0.2) * (1 - worn[1]), np.maximum(worn[2], 0.45)


def paint_red(t):
    """Ribs, frames, slope, fascia, stacks in the owner's colour."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p.T
    n = t.n
    rib = t["rib"]
    team(t, rib & (x <= RIDGE[0]), TONE["arch"], 0.35, 1, [(-0.35, LAMPS[4], 1.56, 0.20), (-2.80, LAMPS[2], 0.45, 0.30)])
    feet = [(2.72, y, 0.10, 0.42) for y in (Y0 + 0.085, Y1 - 0.07)]
    team(t, rib & (x > RIDGE[0]), TONE["frame"], 0.8, 2, [*feet, (1.15, Y0, 1.4, 0.34)], z[rib & (x > RIDGE[0])])
    team(t, t["stack"], TONE["stack"], 0.6, 3, [(-1.13, 1.74, 1.45, 0.24)])
    s = t["stack"]
    big = np.hypot(x[s] + 1.30, y[s] - 1.85) < 0.24
    m.smudge(t, s, "soot", 0.9 * step(0.14, 0.0, np.where(big, 2.07, 1.94) - z[s] + 0.10 * (noise(t.p[s], 9, 3, 153) - 0.5)))
    s = t["slope"]
    team(t, s, TONE["slope"], 0.7, 4, [(0.72, 0.18, 1.6, 0.36), (1.25, 2.45, 1.3, 0.40), (2.30, -0.55, 0.7, 0.42)])
    s = t["slope"] & (n[:, 2] > 0.5) & (x > RIDGE[0]) & (z > EAVE[1] - 0.05)
    u, v = y[s], (x[s] - RIDGE[0]) / math.cos(math.radians(PITCH))
    # Weak pressed ribs run down the slope. Only two joints, between the fans and not at equal distances: more of them read as boards.
    crest = 0.5 + 0.5 * np.cos((u - Y0) / 0.232 * math.tau)
    m.darken(t, s, 4.5 * (1 - crest))
    t.h[s] += 0.008 * crest
    joints = np.array((0.19, 1.27))
    m.darken(t, s, 3.0 * (np.array((0.2, -0.5, 0.4))[np.searchsorted(joints, u)]))
    joint = step(0.013, 0.005, np.min(np.abs(u[:, None] - joints), axis=1))
    m.darken(t, s, 13 * joint * step(0.25, 0.45, noise(t.p[s], 2.3, 3, 157)))
    t.h[s] -= 0.006 * joint
    # Broad soft stains of soot and rain, a little of it below the fans.
    fan = np.min([np.hypot(v - (FAN_X - RIDGE[0]) / math.cos(math.radians(PITCH)), u - at) for at in FANS], axis=0)
    m.smudge(t, s, "soot", 0.22 * step(0.44, 0.34, fan + 0.12 * (noise(t.p[s], 7, 3, 155) - 0.5)))
    q = np.stack([u, v, u * 0], 1).astype(np.float32)
    m.darken(t, s, 10 * (step(0.36, 0.66, noise(q, (1.5, 0.8, 1), 3, 156)) - 0.4))
    m.darken(t, s, 6 * step(0.50, 0.70, noise(q, (3.6, 0.9, 1), 3, 158)))
    s = t["slope"] & (z < EAVE[1] - 0.05)
    m.darken(t, s, 9)


def girder_bars(u, v):
    """1 on the members of the girder: two chords, posts and diagonals; u: metres along it, v: metres down its face from the top."""
    from paint_lib import step

    long, pitch = 0.36, 0.42
    k = (u - Y0 - 0.20) / pitch
    q = k % 2
    diagonal = np.abs(v / long - (1 - np.abs(q - 1))) * long * 0.76
    post = np.abs(k - np.round(k)) * pitch
    return np.max([step(0.038, 0.030, diagonal), step(0.036, 0.028, post), step(0.078, 0.066, v - 0.05), step(long - 0.095, long - 0.083, v)], axis=0)


def paint_foot(t):
    """Girder before a black recess, and the kerb."""
    import materials as m
    import materials_nod as nod
    from paint_lib import noise, step

    x, y, z = t.p.T
    s = t["girder"]
    team(t, s, TONE["girder"], 1.0, 5)
    face = s & (t.n[:, 0] > 0.4) & (x < 2.68)
    w = np.zeros(len(t.p), np.float32)
    w[s] = 1
    w[face] = girder_bars(y[face], (0.42 - z[face]) * 1.47)
    loose = s & (z > 0.19) & (x > 2.64)  # the plate that was blown out
    w[loose] = 1
    t.h[s] += 0.012 * w[s]
    s = t["kerb"]
    p = t.p[s]
    nod.nod_slab(t, s, np.full(len(p), 9.0), np.full(len(p), 9.0), warm=True, stains=1.2)
    m.retint(t, s, strong=0.75)
    m.darken(t, s, 21)
    m.seam(t, s, np.min(np.abs(p[:, 1][:, None] - np.array((0.05, 1.32, 2.10))), axis=1), "slab")
    out = s & (t.n[:, 0] > 0.75)
    m.smudge(t, s, "soot", 0.35 * step(0.5, 0.66, noise(p, (6, 2, 6), 4, 157)))
    end = s & (t.n[:, 1] < -0.5)
    m.darken(t, end, -16)
    return w, out


def paint_hood(t):
    """Dark steel with ochre streaks from its rim, a black slot, vents below it, the sign on its top."""
    import materials as m
    from paint_lib import mix, noise, step

    x, y, z = t.p.T
    s = t["hood"]
    m.coat(t, s, "steel_dark", -6)
    m.retint(t, s, to=(270, 1.5))
    m.darken(t, s, 13)
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.45)
    p = np.stack([y[s], x[s] + z[s], z[s] * 0], 1).astype(np.float32)
    m.seam(t, s, np.min(np.abs(y[s][:, None] - np.array((-0.12, 1.62))), axis=1), "wall")
    m.smudge(t, s, "stain", 0.72 * step(0.48, 0.62, noise(p, (4.0, 1.4, 1), 5, 160)) * step(0.35, 0.60, noise(p, (14, 3, 1), 3, 163)))
    m.smudge(t, s, "soot", 0.45 * step(0.50, 0.70, noise(p, (13, 0.8, 1), 4, 161)))
    m.smudge(t, s, "gdi_olive", 0.40 * step(0.52, 0.74, noise(p, (18, 1.8, 1), 4, 162)))
    end = s & (t.n[:, 1] < -0.6)
    m.darken(t, end, -24)
    lower = s & (t.n[:, 0] > 0.8) & (z < 0.905) & (x > 2.1)
    m.darken(t, lower, 2)
    vent = step(0.02, 0.06, np.abs((y[lower] / 0.12) % 1 - 0.5) - 0.18) * step(0.004, -0.004, np.abs(z[lower] - 0.852) - 0.028) * (np.abs(y[lower] - MIDDLE) < 1.60)
    t.col[lower] = mix(t.col[lower], m.P["gap"], vent)
    t.h[lower] -= 0.010 * vent
    # The sign, upright for the player, worn like the steel below it.
    s = s & (t.n[:, 2] > 0.9)
    sign(t, s, y[s] - 0.75, 1.765 - x[s], 0.56, step(0.70, 0.64, noise(t.p[s], 8, 3, 24)))


def sign(t, s, right, up, width, keep):
    """The Brotherhood's sign on the texels s: its frame in the owner's colour on a black shield. right, up: metres from its middle; keep: 0 where it has worn off."""
    import materials as m
    from paint_lib import mix, nod_emblem, nod_shield, stamp

    u, v = right / width + 0.5, up / width + 0.5
    t.col[s] = mix(t.col[s], m.P["gap"], 0.95 * stamp(nod_shield(), u, v) * (0.35 + 0.65 * keep))
    mark = stamp(nod_emblem(), u, v) * keep
    t.col[s], t.team[s] = mix(t.col[s], np.float32((0.80, 0.80, 0.80)), mark), mark


def paint_walls(t):
    """Gable wall of ribbed steel with one bar in the owner's colour; the back wall with containers and lamps, crates in front of it."""
    import materials as m
    import materials_nod as nod
    from paint_lib import mix, noise, step

    x, y, z = t.p.T
    n, s = t.n, t["wall"]
    m.coat(t, s, "steel_dark", 0)
    m.retint(t, s, to=(270, 1.5))
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.45)
    outer = s & (np.abs(n[:, 2]) < 0.5) & ((y < WALL + 0.12) | (y > Y1 - 0.12))
    u = np.where(np.abs(n[outer, 0]) > 0.7, y[outer], x[outer])
    wave = 0.5 + 0.5 * np.cos(u / 0.130 * math.tau)
    m.darken(t, outer, 12 * (1 - wave))
    t.h[outer] += 0.014 * wave
    p = np.stack([u, z[outer] * 0, z[outer]], 1).astype(np.float32)
    m.smudge(t, outer, "soot", 0.40 * step(0.52, 0.70, noise(p, (11, 1, 1.0), 4, 170)))
    m.smudge(t, outer, "stain", 0.25 * step(0.56, 0.74, noise(p, (17, 1, 1.4), 4, 171)))
    g = s & (n[:, 1] < -0.7) & (y < WALL + 0.05)
    u, v = x[g], z[g]
    one = np.zeros(len(g), bool)
    one[np.flatnonzero(g)[np.abs(v - 0.875) < 0.042]] = True
    nod.nod_team(t, one, TONE["bar"], 0.5, 6)
    m.seam(t, g, np.abs(v - 0.875) - 0.047, "vehicle")
    door = m.box(u, v, 0.66, 1.80, 0.0, 0.62)
    edge = step(-0.075, -0.070, door) * (v > 0.02)
    t.col[g] = mix(t.col[g], m.P["machinery"], edge)
    t.h[g] += 0.015 * edge
    # Inside of the back wall.
    s = s & (n[:, 1] < -0.7) & (y > 2.0)
    m.coat(t, s, "nod_dark", -8)
    u, v = x[s], z[s]
    for a, w, low, high, name in ((-1.75, 0.62, 0.05, 0.44, "nod_main"), (-1.10, 0.62, 0.05, 0.44, "gdi_red"), (-1.68, 0.60, 0.45, 0.84, "gdi_red"), (-1.05, 0.62, 0.45, 0.84, "nod_light")):
        m.raised(t, s, u, v, (a, a + w, low, high), 0, 0.03, 0.02, name)
        d = m.box(u, v, a + 0.04, a + w - 0.04, low + 0.04, high - 0.04)
        m.darken(t, s, 8 * step(0.0, 0.05, np.abs((u / 0.075) % 1 - 0.5) - 0.25) * (d > 0))
    m.hole(t, s, u, v, (0.25, 1.05, 0.02, 0.92), "gap", 0, 0.06)
    for a in (-1.55, -0.55, 0.40):
        lit = step(-0.004, 0.004, m.box(u, v, a, a + 0.5, 1.08, 1.13)) * (v < 1.5)
        t.col[s] = mix(t.col[s], np.array((1.0, 0.92, 0.78), np.float32), lit)
        t.glow[s] = mix(t.glow[s], np.array((0.75, 0.52, 0.26), np.float32), lit)
    s = t["stores"]
    m.coat(t, s, "team", -12)
    a, c = m.flat(t, s)
    m.smudge(t, s, "stain", 0.45 * step(0.48, 0.66, noise(t.p[s], 6, 4, 172)))
    m.darken(t, s, 10 * step(0.012, 0.006, np.abs((c / 0.12) % 1 - 0.5) * 0.12))


def paint_steel(t, vehicle):
    import materials as m
    import materials_nod as nod

    x, y, z = t.p.T
    m.coat(t, t["dark"], "gap")
    s = t["steel"] & ~vehicle
    m.coat(t, s, "steel_dark", 2)
    nod.nod_steel(t, t["post"], "nod_panel", 8)
    # The cowls of the fans: dull dark steel, black inside.
    ring = np.min([np.hypot(np.hypot(t.p[s, 0] - FAN_X, t.p[s, 2] - slope_z(FAN_X)), t.p[s, 1] - at) for at in FANS], axis=0)
    rim = np.flatnonzero(s)[ring < 0.40]
    m.coat(t, rim, "steel_dark", -7, 2)
    m.retint(t, rim, to=(270, 1.5))
    t.metal[rim], t.rough[rim] = 0, 0.7
    t.ao[rim] = np.maximum(t.ao[rim], 0.80)
    s = t["lamp"]
    m.coat(t, s, "machinery")
    lens = s & (z > np.where((y < WALL) & (z > 1.2), RIDGE[1] + FRAME + 0.032, np.where(z < 1.2, 0, 1.782)))
    t.col[lens], t.glow[lens], t.rough[lens] = (0.94, 0.55, 0.16), (0.72, 0.32, 0.05), 0.35
    s = lens & (np.hypot(x - BEACON[0], y - BEACON[1]) < 0.10)  # the turning light is pale yellow, not orange like the lamps on the roof
    t.col[s], t.glow[s] = (0.96, 0.91, 0.58), (0.72, 0.66, 0.34)


def paint_floor(t):
    """Grey work floor: threshold of the hall, traces of the MCV that drove up here, ochre stains at the front corner, dirt inside."""
    import materials as m
    import materials_nod as nod
    from paint_lib import noise, step

    s = t["floor"]
    p = t.p[s]
    u, v, _ = p.T
    e = np.array(EDGE, np.float32)
    rim = np.full(len(p), 9.0)
    for a, c in zip(e, np.roll(e, -1, 0)):
        d = (c - a) / np.linalg.norm(c - a)
        rim = np.minimum(rim, np.abs((u - a[0]) * d[1] - (v - a[1]) * d[0]))
    corner = step(0.7, 2.3, u) * step(-0.8, -1.5, v)  # where the sprite has its stains
    nod.nod_slab(t, s, np.where(corner > 0.3, rim, 9.0), np.full(len(p), 9.0), warm=True, stains=1.0)
    # The floor of this yard is grey in the sprite, neither sandy nor lilac.
    m.retint(t, s, strong=0.25)
    m.smudge(t, s, "stain", 0.95 * corner * step(0.75, 0.2, rim + 0.5 * (noise(p, 2.4, 5, 176) - 0.5)) * step(0.40, 0.55, noise(p, 1.9, 3, 177)))
    m.darken(t, s, 19)
    m.darken(t, s & (t.n[:, 2] < 0.9), 8)
    s = s & (t.n[:, 2] > 0.9)
    p = t.p[s]
    u, v, _ = p.T
    band = m.box(u, v, -2.80, 0.24, -1.30, -1.12)  # right under the frame
    m.stripes(t, s, (u - v) * 0.707, step(-0.004, 0.006, band), 0.32, 0.7)
    for i, x0 in enumerate((MCV[0] - 0.67, MCV[0] + 0.67)):  # the MCV came from the south
        m.tracks(t, s, v, u - x0, 0.34 * step(-3.0, -2.75, v), 2 + i, 0.30)
    for i, (x0, k) in enumerate(((-1.95, 0.26), (-1.05, 0.26))):  # traffic of the hall
        m.tracks(t, s, v, u - x0 - 0.10 * np.sin(v * 1.3 + i), k * step(-3.0, -2.6, v), 6 + i, 0.20)
    for a, c, size in ((1.15, -2.72, 0.16), (-0.30, -1.95, 0.13), (-1.70, -0.75, 0.16)):  # oil
        d = np.hypot((u - a) * 0.8, v - c) + 0.42 * (noise(p, 5, 5, 77) - 0.5)
        m.smudge(t, s, "soot", 0.55 * step(size, size * 0.4, d))
    m.darken(t, s, 9 * step(0.55, 0.70, noise(p, (1.1, 1.6, 1), 4, 178)))
    # The floor of the hall is darker than the yard, evenly from the threshold to the back: no shade of parts that come later in the buildup.
    m.darken(t, s, 13 * step(-1.16, -1.02, v + 0.10 * (noise(p, 3.0, 4, 179) - 0.5)) * step(2.45, 2.30, u))


def livery(t, q, n, on):
    """Nod's paint on the MCV: the plates, seams and hatches of gdi_mcv.py on dark steel instead of ochre, the covers of the tracks in the owner's
    colour as well as cab, nose and beam. q, n: places and normals in the vehicle's own coordinates."""
    import materials as m

    mcv.paint_vehicle(t, q, n, on)
    plain = on & (t.team < 0.5) & (t.glow.max(1) < 0.05) & (t.metal < 0.5)
    m.retint(t, plain, to=(270, 1.5))
    m.darken(t, on & t["hull hood pod glasshouse"] & plain, 3)
    lid = on & t["lid"] & (n[:, 2] > 0.2)
    m.darken(t, lid, -14)
    t.team[lid] = 1
    m.darken(t, on & t["cab hood"] & (t.team > 0.5), -20)
    # The cheeks of the tracks: the same colour, dark, above the mud.
    cheek = on & t["pod"] & (t.glow.max(1) < 0.05)
    t.team[cheek] = 1
    m.darken(t, cheek, -4)


def red_beam(t, q, n, on, ends):
    import materials as m

    mcv.paint_boom(t, q, n, on, ends)
    m.darken(t, on & t["boom"] & (t.team > 0.5), -21)


def wear(t, on, ground=0.0):
    """mcv.wear, but the owner's colour is bare in a few places only: red with pale chips along every edge looks like marble."""
    import materials as m
    from paint_lib import mix, noise, step

    red = on & (t.team > 0.5)
    was = t.col[red].copy(), t.team[red].copy()
    mcv.wear(t, on, ground)
    k = 0.10 + 0.85 * step(0.56, 0.62, noise(t.p[red], 1.9, 2, 320))
    t.col[red], t.team[red] = mix(was[0], t.col[red], k), was[1] + (t.team[red] - was[1]) * k
    # Faded and dusty in soft patches, not one even red like plastic.
    p = t.p[red]
    m.darken(t, red, 11 * (step(0.34, 0.68, noise(p, 3.2, 4, 321)) - 0.4) + 6 * (noise(p, 22, 3, 322) - 0.5))
    m.smudge(t, red, "stain", 0.22 * step(0.52, 0.72, noise(p, 5.5, 4, 323)))


def paint_mcv(t):
    """The whole vehicle: nod_mcv.py."""
    import materials as m
    from paint_lib import noise, step

    on = np.ones(len(t.p), bool)
    livery(t, t.p, t.n, on)
    tilt = (1.8, 0, 0)
    red_beam(t, mcv.turned(t.p, mcv.JOINT, tilt), mcv.turned(t.n, 0, tilt), on, (1.15, 1.61, 2.125))
    wear(t, on)
    m.contact(t, on, 0.3)
    m.finish(t, ~t["flood tail"], 0.4)
    # The sign, on a plain plate of the hood without seams or hatches, upright when one looks along the vehicle.
    x, y, _ = t.p.T
    s = t["hood"] & (t.n[:, 2] > 0.95) & (np.abs(x - 0.32) < 0.262) & (np.abs(y - 0.16) < 0.235)
    p = t.p[s]
    m.coat(t, s, "steel_dark", -8)
    m.retint(t, s, to=(270, 1.5))
    m.darken(t, s, 6 * (noise(p, 5, 4, 331) - 0.5) + 4 * step(0.012, 0.0, m.box(p[:, 0], p[:, 1], 0.058, 0.582, -0.075, 0.395)))
    t.metal[s], t.rough[s], t.h[s] = 0, np.maximum(t.rough[s], 0.45), np.median(t.h[s])
    sign(t, s, p[:, 0] - 0.32, p[:, 1] - 0.16, 0.40, step(0.70, 0.64, noise(p, 11, 3, 24)))


def paint_parts(t, variant):
    import materials as m
    from paint_lib import noise, step

    crate, beam = t["crate cart"], t["boom keel"]
    m.coat(t, t["steel"], "steel_dark", 0)
    m.coat(t, t["dark"], "machinery")
    s = t["blade"]
    m.coat(t, s, "steel_dark", -20)
    t.metal[s] = 0
    if variant.startswith("fans"):
        m.darken(t, t["steel"], 17)
        t.metal[:] = 0
        t.ao[:] = np.maximum(t.ao, 0.55)
    if crate.any():
        t.ao[beam] = np.maximum(t.ao[beam], 0.70)  # the sections slide out of each other
        red_beam(t, mcv.turned(t.p, JOINT, BOOM_ROT), mcv.turned(t.n, 0, BOOM_ROT), beam, ENDS)
        wear(t, beam, 0.05)
        m.contact(t, beam, 0.3)
        paint_crate(t, crate)
    rest = ~beam & ~crate
    m.retint(t, rest, to=(270, 1.5))
    m.rubbed(t, rest)
    m.smudge(t, rest, "soot", 0.40 * step(0.52, 0.70, noise(t.p[rest], 14, 4, 190)))
    m.contact(t, rest)
    m.finish(t, np.ones(len(t.p), bool), 0.4)


def paint_crate(t, both):
    """A steel box with three bands on a flat cart of dark steel."""
    import materials as m
    from paint_lib import noise, step

    s = t["crate"]
    x, y, z = t.p[s].T
    m.coat(t, s, "gdi_brown", -4)
    m.retint(t, s, strong=0.7)
    along = y - CRATE[1]
    band = np.min(np.abs(along[:, None] - np.array((-0.30, 0.0, 0.30))), axis=1)
    side = np.where(np.abs(t.n[s, 2]) > 0.5, x - CRATE[0], z - 0.185 - BED)
    m.darken(t, s, 9 * step(0.0, 0.05, np.abs((side / 0.058) % 1 - 0.5) - 0.28) * (band > 0.035))
    m.darken(t, s, 14 * step(0.030, 0.026, band))
    t.h[s] += 0.004 * step(0.030, 0.026, band)
    m.smudge(t, s, "stain", 0.45 * step(0.50, 0.72, noise(t.p[s], (9, 9, 5), 4, 191)))
    s = t["cart"]
    m.coat(t, s, "nod_light", 2)
    t.ao[s] = np.maximum(t.ao[s], 0.75)  # the crate stands on it only for a while
    deck = s & (t.n[:, 2] > 0.8)
    m.seam(t, deck, np.abs(((t.p[deck, 0] - CRATE[0]) / 0.0925) % 1 - 0.5) * 0.0925, "vehicle")
    m.rubbed(t, both)


def paint(t, variant):
    import materials as m
    import materials_nod as nod

    if variant in ("fans", "fans_damaged", "crane"):
        return paint_parts(t, variant)
    x, y, z = t.p.T
    # The hall is open and has lamps of its own: not as black inside as the baked shadow has it.
    inside = t["roof wall floor stores"] & (y > WALL - 0.4) & (y < Y1 - 0.12) & (x < 2.3) & ((z < 0.1) | (t.n[:, 1] < -0.7) | (t.n[:, 2] < 0) | (t.n[:, 0] > 0.3) | t["stores"])
    t.ao[inside] = np.maximum(t.ao[inside], np.where(t["floor"][inside] & ((x[inside] < -1.9) | (y[inside] > 2.2)), 0.70, 0.55))
    s = t["floor"]
    t.ao[s] = np.maximum(t.ao[s], 0.55)  # nor black fields where vehicle and walls will stand
    s = t["roof"] & (t.n[:, 2] < 0) & inside
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    s = t["roof"] & (t.n[:, 2] > 0.3) & (np.hypot(x + 1.5, y - 1.83) < 0.75)
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    # What lies open during the buildup before its cover comes: the slope under fans and hood, the floor under kerb and struts, the roof of the cab.
    if not variant:
        bare = t["slope"] & (t.n[:, 2] > 0.5) & (((np.abs(y - MIDDLE) < 1.85) & (x > 1.30)) | (np.min([np.hypot(x - FAN_X, y - at) for at in FANS], axis=0) < 0.40))
        t.ao[bare] = np.maximum(t.ao[bare], 0.9)
        bare = t["floor"] & (x > 2.35) & (y > -1.45) | t["girder"]
        t.ao[bare] = np.maximum(t.ao[bare], 0.8)
    t.ao[t["lip"]] = np.maximum(t.ao[t["lip"]], 0.65)
    bare = t["cab hull glasshouse glass"] & (t.n[:, 2] > 0.3) & (y > MCV[1] - 0.9)
    t.ao[bare] = np.maximum(t.ao[bare], 0.8)
    # Everything that belongs to the MCV, in its own coordinates.
    q, qn = mcv.turned(t.p, MCV, (0, 0, 180)), mcv.turned(t.n, 0, (0, 0, 180))
    across = t["lid pod track"] & (x < 1.55)
    q[across], qn[across] = mcv.turned(t.p[across], POD, POD_ROT), mcv.turned(t.n[across], 0, POD_ROT)
    vehicle = t["hull cab lid pod track belly belt roller glasshouse glass flood boom keel"]
    for part in (paint_roof, paint_red, paint_hood, paint_walls, paint_floor):
        part(t)
    bars, kerb_out = paint_foot(t)
    nod.nod_team(t, t["lip"], TONE["lip"], 0.3, 7)
    paint_steel(t, vehicle)
    livery(t, q, qn, vehicle)
    m.coat(t, t["keel"], "machinery")
    wear(t, vehicle, 0.05)

    red = t["rib slope stack girder lip"]
    sheet = t["roof hood wall stores"]
    m.rubbed(t, t["steel post"] & ~vehicle)
    m.flakes(t, t["hood"] & (t.n[:, 2] > 0.3), k=0.35)
    m.foot(t, t["wall"], 0.05)
    m.grime(t, sheet)
    m.contact(t, ~vehicle & ~t["lamp"])
    m.contact(t, vehicle, 0.3)
    m.finish(t, sheet | t["steel post dark"] & ~vehicle)
    m.finish(t, vehicle & ~t["flood tail"], 0.4)
    # Black: slot of the hood, outer face of the kerb. Soft shade on the sheet beside the frames.
    s = t["hood"] & (x > 1.80) & (x < 2.155) & (z > 0.89) & (z < 1.182) & ((t.n[:, 0] < 0.9) | (x < 1.9)) & (np.abs(y - MIDDLE) < 1.60)
    nod.nod_black(t, s, 0.9)
    # Behind the girder a plate in the owner's colour, dark, blackest under the upper chord.
    s = t["dark"] & (z > 0.9) & (x > RIDGE[0]) & (np.min([np.abs(y - at) for at in FANS], axis=0) < 0.34)
    nod.nod_black(t, s, 1.0)
    s = t["girder"]
    gap = 1 - bars[s]
    m.darken(t, s, gap * (14 + 6 * m.step(0.24, 0.36, z[s])))
    t.rough[s], t.ao[s] = np.maximum(t.rough[s], 0.9 * gap), np.where(gap > 0.5, np.minimum(t.ao[s], 0.55), t.ao[s])
    nod.nod_black(t, kerb_out, 0.85)
    s = t["slope"] & (t.n[:, 2] > 0.5) & (x > RIDGE[0])
    gap = np.minimum(np.abs(y[s] - (Y0 + 0.17)), np.abs(y[s] - (LAMPS[-1] - 0.085)))
    m.darken(t, s, 9 * m.step(0.11, 0.0, gap))
    # The cut-off edges of frame and ribs face the sun and would shine as a drawn line.
    s = t["rib"] & (np.abs(t.n[:, 1]) > 0.25) & (np.abs(t.n[:, 1]) < 0.9)
    m.darken(t, s, np.where(x[s] > RIDGE[0], 9, 11))
    t.rough[s] = 0.85
    # Light of the lamps in the hall on the containers and the floor in front of them.
    s = inside & (t.n[:, 1] < -0.7) & (y > 2.0) & (t.glow.max(1) < 0.1)
    t.glow[s] = 0.42 * t.col[s] * m.step(1.5, 0.3, z[s])[:, None]
    s = inside & t["floor"]
    t.glow[s] = 0.10 * t.col[s] * m.step(0.0, 2.0, y[s])[:, None]
    if variant == "damaged":
        paint_damage(t, red)


def paint_damage(t, red):
    """Soot and bare steel round the breaks, cracks around them, dead lamps."""
    from scipy.spatial import cKDTree

    import materials as m
    import materials_nod as nod
    from paint_lib import fractures, mix, noise, step

    x, y, z = t.p.T
    s = t["torn"]
    # Burnt dark steel; only in short places bare, and then dull.
    m.coat(t, s, "machinery", -9)
    m.smudge(t, s, "rust", 0.30 * step(0.52, 0.66, noise(t.p[s], 3.5, 4, 9)))
    t.col[s] = mix(t.col[s], np.float32((0.33, 0.315, 0.295)), 0.8 * step(0.58, 0.66, noise(t.p[s], 5.5, 3, 12)))
    t.metal[s], t.rough[s] = 0, 0.8
    # What one sees through the holes is black: the back of the hall, the room below the slope, the edge of the wall in its corner.
    s = t["floor wall roof stores"] & (y < Y1 - 0.12) & (x < 2.3) & (t.glow.max(1) < 0.1) & ((t["roof"] & (t.n[:, 2] < 0)) | ~t["roof"]) & (y > 0.7) & ((z < 0.1) | (t.n[:, 1] < -0.7) | t["roof"])
    k = step(0.7, 1.2, y[s])
    nod.nod_black(t, s, k)
    t.glow[s] *= (1 - k)[:, None]
    nod.nod_black(t, t["dark"] & (z > 0.5) & (x > RIDGE[0]), 1.0)
    s = t["wall"] & (t.n[:, 2] > 0.3) & (y > 2.6) & (x > RIDGE[0])
    m.darken(t, s, 26)
    t.metal[s], t.ao[s] = 0, 0.4
    for i in LAMPS_OUT:
        s = t["lamp"] & (np.abs(y - LAMPS[i]) < 0.12) & (z > 1.5)
        t.glow[s] = 0
        t.col[s] = m.P["machinery"]
    s = t["steel"] & (z > 1.2) & (x > 0.5) & (y > 0.3)  # two fans are burnt out
    m.smudge(t, s, "soot", 0.55 * step(0.36, 0.60, noise(t.p[s], 5, 4, 11)))
    whole = t["roof rib slope hood lip wall stack girder"]
    d, _ = cKDTree(t.p[t["torn"]][::7]).query(t.p[whole], distance_upper_bound=0.7, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d + 0.045)  # without its line of bare steel
    near = np.zeros(len(t.p), np.float32)
    near[whole] = step(0.52, 0.12, d) * t["roof slope"][whole]
    s = t["floor"]
    near[s] = 0.9 * step(1.5, 0.5, np.hypot(x[s] - 2.6, y[s] + 1.0))
    s = t["kerb"]
    near[s] = 0.8 * step(1.2, 0.4, np.abs(y[s] + 0.3))
    mask = fractures(t.p * 0.66) * step(0.42, 0.60, near + 0.42 * (noise(t.p, 1.6, 2, 32) - 0.25))
    m.cracks(t, slice(None), mask * ~t["lamp torn blade glass"])
    # Three breaks of their own run out into the hood: (y, metres across it from its back edge over the top and down the front).
    s = np.flatnonzero(t["hood"] & (y > 0.6) & (y < 2.5))
    p = np.stack([y[s], np.where(t.n[s, 0] > 0.8, 0.72 + 1.24 - z[s], x[s] - 1.43)], 1)
    p += 0.05 * np.stack([noise(t.p[s], 7, 3, 330 + i) - 0.5 for i in range(2)], 1)
    off = np.full(len(s), 9.0)
    for line in (((1.78, 0.30), (1.98, 0.24), (2.10, 0.33), (2.34, 0.27)), ((1.80, 0.66), (1.93, 0.78), (2.02, 0.98)), ((1.28, 0.42), (1.08, 0.50), (0.98, 0.45), (0.80, 0.53))):
        long, gone = sum(math.dist(a, c) for a, c in zip(line, line[1:])), 0.0
        for a, c in zip(np.array(line), np.array(line)[1:]):
            w = np.linalg.norm(c - a)
            k = np.clip((p - a) @ (c - a) / w**2, 0, 1)
            wide = 0.013 * (1 - 0.8 * (gone + k * w) / long)
            off = np.minimum(off, np.linalg.norm(p - a - k[:, None] * (c - a), axis=1) / wide)
            gone += w
    m.cracks(t, s, step(1.3, 0.7, off))
