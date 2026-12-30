"""Construction Yard of GDI (GACNST), 3x3 cells, after the original sprite and Westwood's renders (consta001, constb, fly-around).

A long hall along Y, open towards -Y: a thin arch with ribs in the owner's colour on the left, a slope with three fans, a concrete
hood and a lean-to on the right. In front of the gable wall stands the unfolded MCV: its cab side, built and painted by gdi_mcv.py
at the same size. Its hood half has gone into the building, the conveyor leads in after it, the inner front track has turned across, and the
crane has turned round and reaches over the yard.
Measured on the sprite: px = 72 + 12 (x + y), py = 108 - 6 (y - x) - 14.7 z. Nod's yard is nod_construction_yard.py."""
import math

import gdi_mcv as mcv
import numpy as np
from buildup_poses import GONE, grow, mix, move, ramp, turn
from kit import bevelled, holed, prune, ragged, solid, strip

NAME = "gdi_construction_yard"
FOLDER, ART = "structures/gdi", "structures/gdi/gacnst_art.tres"
SIZE = {"": 2048, "damaged": 2048, "fans": 256, "fans_damaged": 256, "crane": 1024, "ribs": 512}
VARIANTS = ("", "damaged", "fans", "fans_damaged", "crane", "ribs")
NO_CLIP = ("ribs",)  # inner sides of ribs and frames, which only the clips of the buildup file show
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
BEVEL = 0.012
CHASE = {"seconds": 2.0, "steps": 15, "row_delay": 1, "energy": 2.4, "warm": (1.0, 0.45, 0.05), "flash": (1.0, 0.85, 0.35),
         "pale": (1.0, 0.55, 0.10), "flare": (1.0, 0.40, 0.05), "deep": (0.9, 0.25, 0.02)}
SHARP = 22.0
PARTS = ["slope", "rib", "roof", "ridge", "stone", "slot", "lip", "wall", "skirt", "floor", "dark", "steel", "frame", "lamp",
         "stack", "blade", "torn", "crate", "cart"] + [p for p in mcv.PARTS if p != "steel"]
# The arch from the front, (x, z), from the foot on the left to the ridge.
ARCH = [(-2.90, 0.02), (-2.89, 0.28), (-2.82, 0.46), (-2.68, 0.62), (-2.46, 0.78), (-2.14, 0.96), (-1.70, 1.15), (-1.16, 1.34), (-0.55, 1.51), (0.02, 1.65), (0.48, 1.74)]
RIDGE, KNEE, EAVE = (0.48, 1.74), (1.42, 1.17), (2.44, 0.66)
Y0, Y1 = -1.30, 2.92
FRAME = 0.06  # height of frame, ribs and ridge over the roof
WALL = -1.17
LAMPS = [-1.15 + 0.667 * i for i in range(7)]
LAMPS_OUT = (2, 3, 5)  # of the damaged yard, as in the original
MIDDLE = (Y0 + 0.17 + Y1) / 2  # of the slope that is seen, between the frame and the back
FANS = [MIDDLE - 1.25, MIDDLE, MIDDLE + 1.25]
FAN_X = 0.93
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
PITCH = math.degrees(math.atan2(RIDGE[1] - KNEE[1], KNEE[0] - RIDGE[0]))


def lamp_at(i):
    """Foot of a lamp on the ridge; the first one stands on the frame."""
    return (0.49, LAMPS[i], RIDGE[1] + 0.005) if i else (0.485, Y0 + 0.085, RIDGE[1] + FRAME - 0.005)


def slope_z(x):
    (ax, az), (bx, bz) = (RIDGE, KNEE) if x < KNEE[0] else (KNEE, EAVE)
    return az + (bz - az) * (x - ax) / (bx - ax)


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
    # Frame of the front: one thin band of the same height from the left foot over the top point to the right foot.
    b.bone = "frame"
    bar(b, ARCH + [KNEE, EAVE, (EAVE[0] + 0.02, 0.02)], Y0, Y0 + 0.17, FRAME, 0.08, "rib", 0.025)
    # The far end of the slope stands on a wall too: from the corner of the eaves straight down to the floor.
    bar(b, [RIDGE, KNEE, EAVE, (EAVE[0] + 0.02, 0.02)], LAMPS[-1] - 0.085, Y1 + 0.01, FRAME, 0.08, "rib", 0.025)
    # Back wall; it also closes the hall from the inside.
    b.bone = "back"
    outline = [(x * 0.985, z - 0.05) for x, z in ARCH] + [(KNEE[0], KNEE[1] - 0.06), (EAVE[0] - 0.16, EAVE[1] - 0.02), (EAVE[0] - 0.16, 0.02)]
    with solid(b):
        b.loft([[(x, y, z) for x, z in outline] for y in (Y1 - 0.16, Y1 - 0.08)], "wall")


def on_sheet(u, v, w):
    """Place on the upper part of the slope: u down from the ridge, v is y, w the height over it."""
    a = math.radians(PITCH)
    return RIDGE[0] + math.cos(a) * u + math.sin(a) * w, v, RIDGE[1] - math.sin(a) * u + math.cos(a) * w


def broken_slope(b):
    """The fan in the middle is torn out of the sheet and hangs tilted in the hole."""
    y0, y1, long = MIDDLE - 0.60, MIDDLE + 0.60, math.dist(RIDGE, KNEE)
    whole = [(0.40, 1.695), RIDGE, KNEE, EAVE]
    bar(b, whole, Y0 + 0.12, y0, 0.0, 0.07, "slope", 0.02)
    bar(b, whole, y1, Y1, 0.0, 0.07, "slope", 0.02)
    ya, yb = y0 - 0.02, y1 + 0.02  # the bars beside it have chamfered ends
    strip(b, [KNEE, EAVE], ya, yb, 0.0, 0.07, "slope")
    holed(b, on_sheet, [(0, ya), (long, ya), (long, yb), (0, yb)], ragged(0.07, long - 0.05, y0 + 0.07, y1 - 0.05, 5, 5, 0.22), "slope", 0.05, 0.36)
    with b.at(loc=on_sheet(0.60, MIDDLE - 0.06, -0.13), rot=(-13, PITCH + 15, 0)):
        drum(b)
        with b.at(loc=(0, 0, FAN_W)):
            blades(b, (0, 2, 3), 35)
    b.beam(on_sheet(0.05, MIDDLE + 0.40, -0.10), on_sheet(1.02, MIDDLE + 0.30, -0.16), 0.05, 0.05, "steel")
    b.beam(on_sheet(0.05, MIDDLE - 0.44, -0.16), on_sheet(1.02, MIDDLE - 0.47, -0.10), 0.05, 0.05, "steel")


def drum(b):
    """A cowl of thin sheet: a slight cone with a sharp upper edge."""
    r = 0.270
    b.lathe((0, 0, 0), [(r + 0.062, -0.03, "steel"), (r, 0.125, "steel"), (r - 0.022, 0.125, "dark"), (r - 0.022, 0.02, "dark"), (0, 0.02, "dark")], 20)


def front(b, damaged):
    """Slope with its hood, gable wall, stepped base."""
    b.bone = "slope"
    # The sheet starts inside the frame and ends in a deeper eave.
    if damaged:
        broken_slope(b)
    else:
        bar(b, [(0.40, 1.695), RIDGE, KNEE, EAVE], Y0 + 0.12, Y1, 0.0, 0.07, "slope", 0.02)
    bevelled(b, [(2.28, 0.50), (2.415, 0.49), (2.425, 0.612), (2.28, 0.685)], "y", Y0 + 0.12, Y1 - 0.12, "slope", 0.02, 0.012)
    for i in range(len(LAMPS)):
        b.lathe(lamp_at(i), [(0.075, 0.0, "lamp"), (0.062, 0.075, "lamp"), (0, 0.105, "lamp")], 8)
    # Gable wall right behind the frame, its free edge leans over the hall; the MCV has backed into a dark opening.
    b.bone = "front"
    y0, y1, x1 = WALL, WALL + 0.10, EAVE[0] - 0.10
    (dx0, dx1), dz, deep = (0.66, 1.80), 0.62, 0.45
    roof = lambda x: slope_z(x) - 0.04  # noqa: E731
    left = lambda z: 0.26 - 0.13 * z  # noqa: E731
    # Straight up to the bar in the owner's colour, from there the free edge bends over to the arch.
    bend = [(0.02, 1.64), (-0.25, 1.565), (-0.16, 1.44), (-0.06, 1.30), (0.03, 1.15), (0.10, 1.00), (left(0.87), 0.87)]
    for outline in ([(left(0.02), 0.02), (dx0, 0.02), (dx0, dz), (dx0, roof(dx0)), (0.50, 1.70), *bend, (left(dz), dz)], [(dx0, dz), (dx1, dz), (dx1, roof(dx1)), (KNEE[0], roof(KNEE[0])), (dx0, roof(dx0))],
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
    # Fan drums; their blades turn, see fans().
    b.bone = "drums"
    for y in FANS[::2] if damaged else FANS:
        with b.at(loc=on_slope(FAN_X, y), rot=(0, PITCH, 0)):
            drum(b)
    b.bone = "hood"
    # Hood: a concrete box on the slope, its front and ends upright, with one long slot.
    y0, y1, k = MIDDLE - 1.80, MIDDLE + 1.65, 0.17
    back, low, top = (1.46, 1.08), (2.18, slope_z(2.18) - 0.06), [(2.06, 1.23), (2.02, 1.27), (1.46, 1.275)]
    whole = [back, low, (2.18, 0.91), (2.06, 0.91), *top]  # the band under the slot stands out a little
    notch = [back, low, (2.18, 0.91), (1.84, 0.91), (1.84, 1.185), (2.06, 1.185), *top]

    def body(rows):
        with solid(b):
            b.loft(rows, "stone")

    bite = (0.0, 0.10, 0.02, 0.13, -0.05, 0.08, -0.02, 0.09, 0.02)  # the break is not straight
    broken = lambda y, way: [(x, y + way * d, z) for (x, z), d in zip(notch, bite)]  # noqa: E731
    lip = [(1.80, 0.90), (2.00, 0.90), (2.00, 1.06), (1.93, 1.145), (1.80, 1.145)]
    body([[(x, y, z) for x, z in whole] for y in (y0, y0 + k)])
    if damaged:
        body([[(x, y0 + k, z) for x, z in notch], broken(1.42, 1)])
        bevelled(b, lip, "y", y0 + k, 1.36, "lip", 0.01, 0.01)
        # The far end has come off and slid down a little; iron and rubble in the gap.
        with b.at(loc=(0.05, 0.05, -0.07), rot=(2.5, 0, -3)):
            body([[(x, y, z) for x, z in whole] for y in (y1 - k, y1)])
            body([broken(1.98, -1), [(x, y1 - k, z) for x, z in notch]])
        for x, z, by in ((1.70, 1.07, 0.0), (1.86, 1.08, 0.05), (2.00, 0.86, -0.04)):
            b.beam((x, 1.38, z), (x + 0.03, 1.80 + by, z - 0.10), 0.028, 0.028, "steel")
        b.box((1.80, 1.72, slope_z(1.80) + 0.01), (0.62, 0.46, 0.05), "torn", yaw=6)
        for x, y, size, yaw in ((1.62, 1.66, 0.17, 20), (1.90, 1.80, 0.14, 50), (2.14, 1.70, 0.15, 75)):
            b.box((x, y, slope_z(x) + 0.07), (size, size * 0.75, 0.13), "stone", yaw=yaw, taper=0.02)
    else:
        body([[(x, y, z) for x, z in whole] for y in (y1 - k, y1)])
        body([[(x, y, z) for x, z in notch] for y in (y0 + k, y1 - k)])
        bevelled(b, lip, "y", y0 + k, y1 - k, "lip", 0.01, 0.01)
    b.bone = "foot"
    # A lean-to in the owner's colour at the foot; a ramp of concrete with a dull edge comes out from under it over the whole length.
    low = [(2.27, 0.02), (2.66, 0.02), (2.66, 0.38), (2.62, 0.43), (2.27, 0.56)]
    for ya, yb in ((-1.06, -0.72), (-0.10, Y1 - 0.12)) if damaged else ((-1.06, Y1 - 0.12),):
        bevelled(b, low, "y", ya, yb, "skirt", 0.03, 0.02)
    if damaged:
        # Blown open near the front; its plate lies on the ramp.
        b.box((2.45, -0.41, 0.13), (0.34, 0.66, 0.22), "torn")
        for y, h in ((-0.69, 0.18), (-0.13, 0.24), (-0.36, 0.09)):
            b.box((2.50, y, 0.23 + h / 2), (0.22, 0.07, h), "torn", yaw=8, taper=0.02)
        with b.at(loc=(2.82, -0.30, 0.245), rot=(0, 26, 17)):
            b.box((0, 0, 0), (0.30, 0.50, 0.03), "skirt", floor=True)
    bevelled(b, [(2.58, 0.02), (2.985, 0.02), (2.985, 0.135), (2.965, 0.155), (2.58, 0.34)], "y", -1.05, 2.96, "stone", 0.02, 0.01)


def stacks(b, damaged):
    b.bone = "stacks"
    x, y = -1.30, 1.85
    b.lathe((x, y, 0), [(0.178, 1.20, "stack"), (0.178, 1.96, "stack"), (0.195, 1.97, "stack"), (0.195, 2.07, "stack"), (0.135, 2.07, "dark"), (0.125, 1.86, "dark"), (0, 1.86, "dark")], 18)
    b.tube([(x, y, 1.84), (x, y, 2.31)], 0.027, 5, "steel", cap=True)
    x, y = -1.84, 1.79  # in the same bay as the big one
    if damaged:
        # Snapped off; the upper piece lies on the roof.
        b.tube([(x, y, 0.96), (x, y, 1.42), (x + 0.012, y, 1.46)], [0.065, 0.065, 0.055], 8, "stack")
        b.lathe((x, y, 0), [(0.050, 1.455, "torn"), (0, 1.36, "torn")], 8)
        b.tube([(-1.58, 1.33, 1.265), (-1.02, 1.42, 1.445)], 0.063, 8, "stack", cap=True)
    else:
        b.lathe((x, y, 0), [(0.065, 0.96, "stack"), (0.065, 1.91, "stack"), (0, 1.94, "stack")], 8)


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
    """The turning part: a hub and four broad blades."""
    b.lathe((0, 0, 0), [(0.09, 0.0, "steel"), (0.09, 0.07, "steel"), (0, 0.092, "steel")], 8)
    for k in which:
        with b.at(rot=(0, 0, 90 * k + start)):
            with solid(b):
                b.loft([[(0.06, -0.04, 0.01), (0.06, 0.04, 0.05), (0.06, 0.034, 0.06), (0.06, -0.046, 0.02)],
                        [(0.210, -0.100, 0.002), (0.210, 0.100, 0.056), (0.210, 0.094, 0.066), (0.210, -0.106, 0.012)]], "blade")


def fans(b, damaged):
    """Damaged: the front one still turns, the one in the middle has come out (see broken_slope), the last one stands still."""
    for i, y in enumerate(FANS):
        if damaged and i == 1:
            continue
        b.bone = f"fan {i}"
        with b.at(loc=on_slope(FAN_X, y, FAN_W), rot=(0, PITCH, 0)):
            blades(b, (0, 1) if damaged and i == 2 else range(4), 20 * i)


def rubble(b):
    b.bone = "floor"
    for x, y, h, size, yaw, part in ((2.74, -1.28, 0.05, 0.15, 25, "stone"), (2.62, -1.62, 0.04, 0.10, 62, "torn"), (2.86, -0.98, 0.05, 0.11, 10, "stone"), (2.30, -2.62, 0.04, 0.10, 75, "stone"),
                                     (-2.22, -1.72, 0.05, 0.13, 50, "torn"), (-1.92, -1.95, 0.04, 0.09, 15, "stone"), (0.10, -1.62, 0.04, 0.10, 40, "torn"), (-0.55, 0.45, 0.06, 0.20, 30, "torn"),
                                     (-1.05, 0.75, 0.06, 0.24, 70, "roof")):
        b.box((x, y, 0.04 + h * 0.8), (size, size * 0.7, h * 1.6), part, yaw=yaw, taper=0.02)


EDGE = [(-1.75, -3.0), (2.25, -3.0), (2.62, -2.92), (2.92, -2.62), (3.0, -2.25), (3.0, 3.0), (-3.0, 3.0), (-3.0, -1.75)]


def shape(b, variant):
    if variant in ("fans", "fans_damaged"):
        return fans(b, variant == "fans_damaged")
    if variant == "crane":
        return crane(b)
    if variant == "ribs":
        return inner_sides(b)
    b.bone = "floor"
    b.loft([[(x, y, 0.0) for x, y in EDGE], [(x * 0.995, y * 0.995, 0.05) for x, y in EDGE]], "floor", floor=False)
    damaged = variant == "damaged"
    for part in (hall, front, stacks):
        part(b, damaged)
    vehicle(b)
    if damaged:
        rubble(b)
    prune(b, ("floor", "keel"))


def inner_sides(b):
    """Those faces of ribs and frames that prune() has taken from the finished yard, because roof and slope hide them there."""
    import bmesh

    def faces(c):
        part, bone = c.ids["rib"], [i for i, x in enumerate(c.bones) if x.startswith(("rib", "frame"))]
        return {tuple(round(v, 3) for v in (*f.calc_center_median(), *f.normal)): f for f in c.bm.faces if f[c.part] == part and f[c._bone] in bone}

    yard = type(b)(PARTS)
    shape(yard, "")
    shown = faces(yard)
    yard.bm.free()
    hall(b, False)
    b.bm.normal_update()
    keep = {f for key, f in faces(b).items() if key not in shown}
    bmesh.ops.delete(b.bm, geom=[f for f in b.bm.faces if f not in keep], context="FACES")


def lights(b, damaged):
    for i in range(len(LAMPS)):
        if not damaged or i not in LAMPS_OUT:
            x, y, z = lamp_at(i)
            b.glow((x + 0.12, y - 0.12, z + 0.155), (0.612, -0.612, 0.50), 0.34, 0.34, i)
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
    "fans_damaged": ({k: v for k, v in _FANS.items() if k != "fan 1"}, {"spin": (4.2, lambda t: {"fan 0": turning()(t)["fan 0"]})}),
    "crane": (_CRANE, {"deliver": (SECONDS, deliver)}, "PRODUCTION", False),
}
CLIP_DATA = {"crane": {"loop": False}}
# Lights that burn while a clip plays: {name: (role, seconds, place, reach, colour, [(second, energy)], width of the glow that is seen)}.
# It flickers as in the original, like welding: the light on the slab in each of the 20 frames there, above the first. The power
# makes up for the tone curve of the game, which would flatten the dips.
FLICKER = (0, 9, 17, 28, 35, 25, 39, 29, 35, 23, 44, 29, 37, 26, 36, 30, 37, 29, 19, 15, 0)
LAMPS_ON = {"hall": ("PRODUCTION", SECONDS, (-0.95, -0.30, 0.80), 4.6, (1.0, 0.97, 0.88), [(round(SECONDS * i / 20, 3), round(14.0 * (v / 44) ** 2.8, 2)) for i, v in enumerate(FLICKER)], 2.3)}


# --- Buildup, undeploy and sale. All of them move the same parts: those of the yard and the half of the MCV that disappears in it.
# Poses are counted in frames of the original buildup, 1 to 24.

_MCV = move(*MCV) @ turn("Z", 180)  # from the coordinates of the vehicle to those of the yard
_TAIL = MCV[1] - (WALL + 0.22)  # what lies behind this has been left out of the yard's vehicle
BAYS = range(len(LAMPS) - 1)


def _bay(y):
    return min(max(int((y - LAMPS[0]) / 0.667), 0), len(BAYS) - 1)


def _yard_piece(bone, part, c):
    if part == "lamp" and bone == "slope":
        return f"lamp {min(range(7), key=lambda i: abs(lamp_at(i)[1] - c.y))}"
    if bone in ("roof", "slope"):
        return f"{bone} {_bay(c.y)}"
    if bone == "frame":
        return "frame left" if c.x < RIDGE[0] else "frame right"
    if bone == "drums":
        return f"drum {min(range(3), key=lambda i: abs(FANS[i] - c.y))}"
    if bone == "foot":
        return "skirt" if part == "skirt" else "ramp"
    if bone == "front" and c.y > -0.5 and c.x > 2.0:
        return "side"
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


_ACROSS = [(lambda bone, part, c: bone in ("roof", "slope") and part != "lamp", (0, y, 0), (0, 1, 0)) for y in LAMPS[1:-1]]
SOURCES = [
    (NAME, "", np.eye(4), _ACROSS + [(lambda bone, part, c: bone == "frame", (RIDGE[0], 0, 0), (1, 0, 0))], _yard_piece),
    (NAME, "ribs", np.eye(4), [(lambda bone, part, c: bone == "frame", (RIDGE[0], 0, 0), (1, 0, 0))], _yard_piece),
    (NAME, "fans", np.eye(4), [], lambda bone, part, c: bone),
    (NAME, "crane", np.eye(4), [], lambda bone, part, c: None if bone in ("crate", "cart") else bone),
    ("gdi_mcv", "", _MCV, [(lambda bone, part, c: bone != "crane" and part not in ("lid", "pod", "track"), (MCV[0] + 0.115, 0, 0), (1, 0, 0)),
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
    and roof close from the back to the front, fans, hood, ramp and chimneys come last."""
    s = lambda a, b: ramp(f, a, b, "smooth")  # noqa: E731
    out = {}
    # The vehicle.
    go = s(1.3, 5.0)
    drive = move(MCV[0] * go, MCV[1] * go, 0.05 * go) @ turn("Z", 180 + 24 * math.sin(math.pi * go)) @ np.linalg.inv(_MCV)
    out["cab"] = out["pod out"] = out["tail"] = drive
    out["old pod out"] = out["old pod in"] = drive @ move(0, 0.35 * s(5, 8), 0)
    out["hood half"] = drive @ move(0, 1.95 * s(4.6, 9.5), 0)
    if f >= 16.5:
        out["tail"] = out["old pod out"] = out["old pod in"] = out["hood half"] = GONE  # by now the hall hides them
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
    # Floor, ribs, lean-to.
    out["floor"] = move(0, 0, -0.045 * (1 - s(1.4, 2.2))) @ grow(mix(0.16, 1, s(1.4, 5.2)), mix(0.30, 1, s(1.6, 7.0)), 1, (1.9, -2.3, 0)) if f > 1.35 else GONE
    out["floor"] = move(-MCV[0] * (1 - go) * 0.9, -MCV[1] * (1 - go) * 0.9) @ out["floor"] if f > 1.35 else GONE
    edge = MCV[0] * (go - 1) * 0.9 + 1.9 - 4.9 * mix(0.16, 1, s(1.4, 5.2))  # of the floor: the ribs stand on it, not beside it
    if f < 1.5:
        out.update({x: GONE for x in ("frame left", *(f"rib {i}" for i in range(1, 7)))})
    else:
        _ribs(out, f, lambda i: s(7.6 + (6 - i) * 0.25, 10.4 + (6 - i) * 0.25), lambda i: mix(0.20, 1, s(7.0 + (6 - i) * 0.25, 9.6 + (6 - i) * 0.25)), s(4.6, 7.2),
              max(0.0, edge + 2.98), mix(-0.1, 0.4, s(1.5, 4.8)))
    k = s(5.5, 9.5)
    out["skirt"] = grow(1, k, mix(0.6, 1, k), (0, -1.05, 0.02)) if f > 5.5 else GONE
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
    out["front"] = grow(1, 1, s(14.0, 16.6), (0, 0, 0.02)) if f > 14 else GONE
    out["stacks"] = _sunk(s(16.0, 21.5) if f > 16 else 0, (0, 0, -0.95))
    out["hood"] = _sunk(s(17.0, 21.5) if f > 17 else 0, _IN * 0.46)
    out["ramp"] = grow(s(18.0, 21.5), 1, 1, (2.56, 0, 0.02)) if f > 18 else GONE
    return out


def dismantle(f):
    """A sale: the yard is taken apart from top to bottom, the vehicle as well, and the floor goes last. No MCV is left over."""
    s = lambda a, b: ramp(f, a, b, "smooth")  # noqa: E731
    out = {x: GONE for x in ("tail", "old pod out", "old pod in", "hood half", "hook")}
    gone = lambda k, m: m if k < 0.995 else GONE  # noqa: E731
    out["stacks"] = gone(s(1.0, 5.0), move(0, 0, -0.95 * s(1.0, 5.0)))
    out["hood"] = gone(s(2.0, 6.0), move(*(_IN * 0.46 * s(2.0, 6.0))))
    out["ramp"] = gone(s(2.0, 5.0), grow(1 - s(2.0, 5.0), 1, 1, (2.56, 0, 0.02)))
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
    out["front"] = gone(s(5.0, 7.6), grow(1, 1, 1 - s(5.0, 7.6), (0, 0, 0.02)))
    out["back"] = gone(s(9.5, 12.0), grow(1, 1, 1 - s(9.5, 12.0), (0, 0, 0.02)))
    out["side"] = gone(s(9.5, 11.0), grow(1, 1, 1 - s(9.5, 11.0), (0, 0, 0.02)))
    k = s(10.5, 14.5)
    out["skirt"] = gone(k, grow(1, 1 - k, 1, (0, 2.75, 0.02)))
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


# --- Paint

def paint_roof(t):
    """Weathered sheet metal between the ribs; the inner side, the ribs and the chimneys carry the owner's colour."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p.T
    n, roof = t.n, t["roof"]
    outside = roof & (n[:, 2] - 0.6 * n[:, 0] > 0.05) & (np.abs(n[:, 1]) < 0.5)
    m.coat(t, roof, "team", -9)
    # Distance along the arch, from its left foot.
    pts = np.array(ARCH, np.float32)
    q = np.stack([x[roof], z[roof]], 1)
    best, arc, run = np.full(len(q), 9.0), np.zeros(len(q)), 0.0
    for a, c in zip(pts, pts[1:]):
        w = np.linalg.norm(c - a)
        k = np.clip((q - a) @ (c - a) / w**2, 0, 1)
        d = np.linalg.norm(q - a - k[:, None] * (c - a), axis=1)
        arc, best = np.where(d < best, run + k * w, arc), np.minimum(d, best)
        run += w
    whole = np.zeros(len(t.p), np.float32)
    whole[roof] = arc
    s = outside
    a, bay = whole[s], np.floor((y[s] - LAMPS[0]) / 0.667)
    m.coat(t, s, "steel_dark", -13, 3)
    # Old zinc sheet: dull, and no metal. Dust on bare metal turns into blocks when the game compresses the texture.
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.45)
    m.darken(t, s, 5 * ((bay * 0.618) % 1 - 0.5))
    cut = np.array([(0.62, 1.95, 3.10), (1.25, 2.55, 3.40), (0.85, 1.70, 2.90), (1.45, 2.20, 3.25), (0.55, 1.90, 2.75), (1.10, 2.45, 3.30)])[np.clip(bay, 0, 5).astype(int)]
    near = np.min(np.abs(a[:, None] - cut), axis=1)
    m.settled(t, s, near, 0.4)
    m.seam(t, s, near, "roof")
    # Rust and ochre dust wash down the arch and gather beside the ribs.
    p = np.stack([y[s], a, a * 0], 1).astype(np.float32)
    side = np.abs((y[s] - LAMPS[0]) / 0.667 % 1 - 0.5) * 2
    wash = step(0.50, 0.74, noise(p, (9, 1.3, 1), 5, 150) + 0.12 * side)
    m.smudge(t, s, "gdi_olive", 0.60 * wash)
    m.smudge(t, s, "stain", 0.40 * step(0.50, 0.72, noise(p, (16, 2.0, 1), 4, 151) + 0.10 * side - 0.03))
    m.smudge(t, s, "soot", 0.40 * step(0.48, 0.66, noise(p, (7, 0.8, 1), 4, 152)) * step(0.1, 0.8, side))
    # Inside: frames across, lit from below by nothing, so quiet.
    s = roof & ~outside & (np.abs(n[:, 1]) < 0.5)
    m.seam(t, s, np.min(np.abs(whole[s][:, None] - np.array((0.9, 1.9, 2.8))), axis=1), "roof")

    m.coat(t, t["rib ridge"], "team")
    m.coat(t, t["stack"], "team", 7)
    s = t["stack"]
    big = (np.hypot(x[s] + 1.30, y[s] - 1.85) < 0.24)
    m.seam(t, s, np.where(big, z[s] - 1.62, z[s] - 1.95), "vehicle")
    m.smudge(t, s, "soot", 0.60 * step(0.12, 0.0, np.where(big, 2.07, 2.33) - z[s] + 0.10 * (noise(t.p[s], 9, 3, 153) - 0.5)))
    s = t["lamp"]
    m.coat(t, s, "machinery")
    s = s & (z > np.where(y < WALL, np.where(z < 1.2, 0, RIDGE[1] + FRAME + 0.015), 1.765))
    t.col[s], t.glow[s], t.rough[s] = (0.94, 0.55, 0.16), (0.72, 0.32, 0.05), 0.35
    s = s & (np.hypot(x - BEACON[0], y - BEACON[1]) < 0.10)  # the turning light is pale yellow, not orange like the lamps on the roof
    t.col[s], t.glow[s] = (0.96, 0.91, 0.58), (0.72, 0.66, 0.34)


def paint_slope(t):
    """The owner's big slope: few plates, streaks that start below fans and hood, a lean-to with slots at its foot."""
    import materials as m
    from paint_lib import step

    x, y, z = t.p.T
    n = t.n
    m.coat(t, t["slope lip"], "team", -6)
    m.coat(t, t["skirt"], "team", -11)
    c = math.cos(math.radians(PITCH))
    s = t["slope"] & (n[:, 2] > 0.5) & (x > RIDGE[0])
    u, v = y[s], (x[s] - RIDGE[0]) / c
    knee = (KNEE[0] - RIDGE[0]) / c
    m.runs(t, s, u, -v, np.where(v < knee, v - 0.02, v - knee), 0.42)
    fan = np.min([np.hypot(v - (FAN_X - RIDGE[0]) / c, u - at) for at in FANS], axis=0)
    m.seam(t, s, fan - 0.352, "roof")
    # Plates: joints half way between the fans, and one along the knee.
    m.seam(t, s, np.where(fan > 0.352, np.abs(np.abs(u - MIDDLE) - 0.625), 9), "roof")
    m.seam(t, s, v - knee, "roof")
    m.smudge(t, s, "soot", 0.34 * step(0.16, 0.0, np.abs(fan - 0.325)))

    s = t["skirt"] & (n[:, 0] + n[:, 2] > 0.5) & (np.abs(n[:, 1]) < 0.4)
    u, v = y[s], np.where(z[s] > 0.405, 0.5 + (2.62 - x[s]) * 1.07, z[s])
    at = np.array((-0.78, -0.30, 0.31, 0.62, 1.16, 1.70, 1.98, 2.46))
    i = np.searchsorted(at, u)
    m.darken(t, s, 7.0 * ((i * 0.618) % 1 - 0.5))
    m.seam(t, s, np.min(np.abs(u[:, None] - at), axis=1))
    for a in (-0.55, 0.02, 0.89, 1.42, 2.22):
        m.hole(t, s, u, v, (a - 0.10, a + 0.10, 0.565, 0.615), frame=0)


def paint_hood(t):
    """Weathered concrete with streaks from its rim; dark slot. The ramp at the foot is of the same stuff."""
    import materials as m
    from paint_lib import mix, noise, step

    x, y, z = t.p.T
    s = t["stone"]
    m.concrete(t, s)
    hood = s & (z > 0.52)
    m.darken(t, hood, 23)
    p = np.stack([y[hood], x[hood] + z[hood], z[hood] * 0], 1).astype(np.float32)
    m.retint(t, s, strong=0.55)
    m.smudge(t, hood, "gdi_brown", 0.50 * step(0.48, 0.68, noise(p, (6, 1.1, 1), 4, 160)))
    m.smudge(t, hood, "soot", 0.45 * step(0.50, 0.72, noise(p, (13, 0.8, 1), 4, 161)))
    m.smudge(t, hood, "stain", 0.40 * step(0.58, 0.74, noise(p, (18, 1.8, 1), 4, 162)))
    slot = hood & (x > 1.78) & (x < 2.05) & (z > 0.89) & (z < 1.20) & (np.abs(y - MIDDLE) < 1.64) & ((t.n[:, 0] < 0.9) | (x < 1.9))
    m.coat(t, slot, "gap")
    # The front below and beside the slot lies in the shade and has a row of vents, as in the original.
    lower = hood & (t.n[:, 0] > 0.9) & (x > 2.04)
    m.darken(t, lower, 9)
    vent = step(0.02, 0.06, np.abs((y[lower] / 0.13) % 1 - 0.5) - 0.18) * step(0.003, -0.003, np.abs(z[lower] - 0.855) - 0.022) * (np.abs(y[lower] - MIDDLE) < 1.62)
    t.col[lower] = mix(t.col[lower], m.P["gap"], vent)
    t.h[lower] -= 0.010 * vent
    s = s & (z < 0.40)
    m.darken(t, s, 14 + 16 * (np.abs(t.n[s, 2]) < 0.5))
    m.smudge(t, s, "stain", 0.45 * step(0.50, 0.66, noise(t.p[s], (3, 1.6, 1), 4, 163)))
    m.seam(t, s, np.min(np.abs(y[s][:, None] - np.array((-0.10, 0.85, 1.80))), axis=1), "slab")
    s = t["lip"]
    m.darken(t, s, 6)


def paint_walls(t):
    """Gable wall of ribbed steel with one bar in the owner's colour; the back wall with containers in front of it."""
    import materials as m
    from paint_lib import mix, noise, step

    x, y, z = t.p.T
    n, s = t.n, t["wall"]
    m.coat(t, s, "steel_dark", -8)
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.45)
    outer = s & (np.abs(n[:, 2]) < 0.5) & ((y < WALL + 0.12) | (y > Y1 - 0.12))
    u = np.where(np.abs(n[outer, 0]) > 0.7, y[outer], x[outer])
    wave = 0.5 + 0.5 * np.cos(u / 0.105 * math.tau)
    m.darken(t, outer, 9 * (1 - wave))
    t.h[outer] += 0.012 * wave
    p = np.stack([u, z[outer] * 0, z[outer]], 1).astype(np.float32)
    m.smudge(t, outer, "gdi_brown", 0.45 * step(0.52, 0.70, noise(p, (11, 1, 1.0), 4, 170)))
    m.smudge(t, outer, "stain", 0.30 * step(0.56, 0.74, noise(p, (17, 1, 1.4), 4, 171)))
    g = s & (n[:, 1] < -0.7) & (y < WALL + 0.05)
    u, v = x[g], z[g]
    bar_ = step(0.004, -0.004, np.abs(v - 0.85) - 0.04)  # level, above door and light
    one = np.zeros(len(g), bool)
    one[np.flatnonzero(g)[bar_ > 0.5]] = True
    m.coat(t, one, "team")
    m.seam(t, g, np.abs(v - 0.85) - 0.045, "vehicle")
    door = m.box(u, v, 0.66, 1.80, 0.0, 0.62)
    edge = step(-0.075, -0.070, door) * (v > 0.02)
    t.col[g] = mix(t.col[g], m.P["machinery"], edge)
    t.metal[g] *= 1 - edge
    t.h[g] += 0.015 * edge
    # Inside of the back wall: containers stacked two high, as in the render, and a dark gate.
    s = s & (n[:, 1] < -0.7) & (y > 2.0)
    m.coat(t, s, "gdi_shade", -3)
    u, v = x[s], z[s]
    for i, (a, w, low, high, name) in enumerate(((-1.75, 0.62, 0.05, 0.44, "gdi_main"), (-1.10, 0.62, 0.05, 0.44, "gdi_light"), (-1.68, 0.60, 0.45, 0.84, "gdi_dark"), (-1.05, 0.62, 0.45, 0.84, "gdi_main"),
                                                 (-0.45, 0.62, 0.05, 0.44, "gdi_dark"))):
        m.raised(t, s, u, v, (a, a + w, low, high), 0, 0.03, 0.02, name)
        d = m.box(u, v, a + 0.04, a + w - 0.04, low + 0.04, high - 0.04)
        m.darken(t, s, 8 * step(0.0, 0.05, np.abs((u / 0.075) % 1 - 0.5) - 0.25) * (d > 0))
    m.hole(t, s, u, v, (0.25, 1.05, 0.02, 0.92), "gap", 0, 0.06)
    for a in (-1.55, -0.55, 0.40):
        lit = step(-0.004, 0.004, m.box(u, v, a, a + 0.5, 1.08, 1.13)) * (v < 1.5)
        t.col[s] = mix(t.col[s], np.array((1.0, 0.92, 0.78), np.float32), lit)
        t.glow[s] = mix(t.glow[s], np.array((0.75, 0.52, 0.26), np.float32), lit)


def paint_steel(t, vehicle):
    import materials as m
    from paint_lib import step

    m.coat(t, t["dark"], "gap")
    s = t["steel"] & ~vehicle
    m.coat(t, s, "steel_dark", 2)
    m.coat(t, t["frame"], "machinery")
    # The thin rims of the fans are lighter than other steel, and not lost in the shadow at their foot.
    ring = np.min([np.hypot(np.hypot(t.p[s, 0] - FAN_X, t.p[s, 2] - slope_z(FAN_X)), t.p[s, 1] - at) for at in FANS], axis=0)
    rim = np.flatnonzero(s)[ring < 0.340]
    m.coat(t, rim, "steel", 4, 2)
    t.metal[rim] *= 0.55
    t.ao[rim] = np.maximum(t.ao[rim], 0.80)


def paint_floor(t):
    """The slab: threshold of the hall, traces of the MCV that drove up here, oil below it and dirt inside the hall."""
    import materials as m
    from paint_lib import noise, step

    s = t["floor"]
    m.concrete(t, s)
    m.darken(t, s & (t.n[:, 2] < 0.9), 22)
    s = s & (t.n[:, 2] > 0.9)
    p = t.p[s]
    u, v, _ = p.T
    e = np.array(EDGE, np.float32)
    rim = np.full(len(p), 9.0)
    for a, c in zip(e, np.roll(e, -1, 0)):
        d = (c - a) / np.linalg.norm(c - a)
        rim = np.minimum(rim, np.abs((u - a[0]) * d[1] - (v - a[1]) * d[0]))
    m.concrete(t, s, rim)
    # The floor of this yard is much darker and greyer in the original than other slabs: it is a work floor.
    m.retint(t, s, strong=0.65)
    m.darken(t, s, 20)
    band = m.box(u, v, -2.80, 0.24, -1.30, -1.12)  # right under the frame
    m.stripes(t, s, (u - v) * 0.707, step(-0.004, 0.006, band), 0.32, 0.75)
    for i, x0 in enumerate((MCV[0] - 0.67, MCV[0] + 0.67)):  # the MCV came from the south
        m.tracks(t, s, v, u - x0, 0.34 * step(-3.0, -2.75, v), 2 + i, 0.30)
    for i, (x0, k) in enumerate(((-1.95, 0.26), (-1.05, 0.26))):  # traffic of the hall
        m.tracks(t, s, v, u - x0 - 0.10 * np.sin(v * 1.3 + i), k * step(-3.0, -2.6, v), 6 + i, 0.20)
    for a, c, size in ((1.15, -2.72, 0.16), (-0.30, -1.95, 0.13), (-1.70, -0.75, 0.16)):  # oil
        d = np.hypot((u - a) * 0.8, v - c) + 0.42 * (noise(p, 5, 5, 77) - 0.5)
        m.smudge(t, s, "soot", 0.55 * step(size, size * 0.4, d))
    m.smudge(t, s, "mud", 0.55 * step(-1.25, -0.5, v + 0.5 * (noise(p, 2.4, 4, 180) - 0.5)) * (u < 2.3))
    m.darken(t, s, 10 * step(-1.10, -0.1, v) * (u < 2.3))


def paint_parts(t, variant):
    """Fans, or the crane with its claw and the crate."""
    import materials as m
    from paint_lib import noise, step

    m.coat(t, t["steel"], "steel_dark", 2)
    m.coat(t, t["blade"], "steel_dark", 8)
    m.coat(t, t["dark"], "machinery")
    s = t["steel"] & (np.hypot(t.p[:, 0] - TIP[0], t.p[:, 2] - CLAW_Z) < 0.096) & (np.abs(t.p[:, 1] - TIP[1]) < 0.15)
    m.darken(t, s, 16 * step(0.0, 0.05, np.abs((t.p[s, 1] / 0.055) % 1 - 0.5) - 0.25))
    beam, crate = t["boom keel"], t["crate"]
    if crate.any():
        t.ao[beam] = np.maximum(t.ao[beam], 0.70)  # the sections slide out of each other
        mcv.paint_boom(t, mcv.turned(t.p, JOINT, BOOM_ROT), mcv.turned(t.n, 0, BOOM_ROT), beam, ENDS)
        mcv.wear(t, beam, 0.05)
        m.contact(t, beam, 0.3)
        paint_crate(t, crate)
        paint_cart(t, t["cart"])
    rest = ~beam & ~crate
    m.rubbed(t, rest)
    m.smudge(t, rest, "gdi_brown", 0.40 * step(0.52, 0.70, noise(t.p[rest], 14, 4, 190)))
    m.contact(t, rest)
    m.finish(t, np.ones(len(t.p), bool), 0.4)


def paint_cart(t, s):
    """Flat cart: a deck of worn steel planks, its rim in the works' yellow with warning stripes on both ends."""
    import materials as m
    from paint_lib import noise, step

    m.coat(t, s, "gdi_main", -4)
    t.ao[s] = np.maximum(t.ao[s], 0.75)  # the crate stands on it only for a while
    x, y, z = t.p.T
    deck = s & (t.n[:, 2] > 0.8) & (np.abs(x - CRATE[0]) < 0.185) & (np.abs(y - CRATE[1]) < 0.50)
    m.coat(t, deck, "steel_dark", 2)
    m.seam(t, deck, np.abs(((x[deck] - CRATE[0]) / 0.0925) % 1 - 0.5) * 0.0925, "vehicle")
    m.smudge(t, deck, "rust", 0.40 * step(0.52, 0.70, noise(t.p[deck], (12, 3, 1), 4, 193)))
    end = s & (np.abs(t.n[:, 1]) > 0.7)
    m.stripes(t, end, x[end] + 0.8 * z[end], np.ones(end.sum(), np.float32), 0.10, 0.35)
    m.rubbed(t, s)


def paint_crate(t, s):
    """A steel box with three bands, for whatever has been ordered."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p[s].T
    m.coat(t, s, "gdi_brown", -4)
    along = y - CRATE[1]
    band = np.min(np.abs(along[:, None] - np.array((-0.30, 0.0, 0.30))), axis=1)
    side = np.where(np.abs(t.n[s, 2]) > 0.5, x - CRATE[0], z - 0.185 - BED)
    m.darken(t, s, 9 * step(0.0, 0.05, np.abs((side / 0.058) % 1 - 0.5) - 0.28) * (band > 0.035))
    m.darken(t, s, 14 * step(0.030, 0.026, band))
    t.h[s] += 0.004 * step(0.030, 0.026, band)
    m.smudge(t, s, "stain", 0.45 * step(0.50, 0.72, noise(t.p[s], (9, 9, 5), 4, 191)))
    m.rubbed(t, s)


def paint(t, variant):
    import materials as m

    if variant in ("fans", "fans_damaged", "crane"):
        return paint_parts(t, variant)
    if variant == "ribs":  # in the shade, dull
        m.coat(t, t["rib"], "team", -9)
        m.grime(t, t["rib"])
        t.rough[:] = np.maximum(t.rough, 0.65)
        return
    # The hall is open and has lamps of its own: not as black inside as the baked shadow has it.
    inside = t["roof wall floor"] & (t.p[:, 1] > WALL - 0.4) & (t.p[:, 1] < Y1 - 0.12) & (t.p[:, 0] < 2.3) & ((t.p[:, 2] < 0.1) | (t.n[:, 1] < -0.7) | (t.n[:, 2] < 0) | (t.n[:, 0] > 0.3))
    t.ao[inside] = np.maximum(t.ao[inside], 0.55)
    # What lies open during the buildup before its cover comes: the slope under fans and hood, the roof of the cab under the crane.
    x, y, z = t.p.T
    bare = t["slope"] & (t.n[:, 2] > 0.5) & (z < np.interp(x, *zip(RIDGE, KNEE, EAVE)) + 0.03)
    bare = bare & ((np.abs(y - MIDDLE) < 1.85) & (x > 1.30) | (np.min([np.hypot(x - FAN_X, y - at) for at in FANS], axis=0) < 0.385))
    if not variant:
        t.ao[bare] = np.maximum(t.ao[bare], 0.9)
        bare = (t["floor"] & (x > 2.4) | t["skirt"] & (z < 0.40)) & (y > -1.1)  # and the foot of the lean-to and the floor under the ramp
        t.ao[bare] = np.maximum(t.ao[bare], 0.8)
    t.ao[t["lip"]] = np.maximum(t.ao[t["lip"]], 0.65)
    bare = t["cab hull glasshouse glass"] & (t.n[:, 2] > 0.3) & (y > MCV[1] - 0.9)
    t.ao[bare] = np.maximum(t.ao[bare], 0.8)
    # Everything that belongs to the MCV, in its own coordinates.
    q, qn = mcv.turned(t.p, MCV, (0, 0, 180)), mcv.turned(t.n, 0, (0, 0, 180))
    across = t["lid pod track"] & (t.p[:, 0] < 1.55)
    q[across], qn[across] = mcv.turned(t.p[across], POD, POD_ROT), mcv.turned(t.n[across], 0, POD_ROT)
    vehicle = t["hull cab lid pod track belly belt roller glasshouse glass flood boom keel"]
    for part in (paint_roof, paint_slope, paint_hood, paint_walls, paint_floor):
        part(t)
    paint_steel(t, vehicle)
    mcv.paint_vehicle(t, q, qn, vehicle)
    m.coat(t, t["keel"], "machinery")
    mcv.wear(t, vehicle, 0.05)

    team = t["roof rib ridge slope skirt lip stack"] & (t.team > 0.5)
    m.flakes(t, team, k=0.55)
    m.weathered(t, team)
    m.rubbed(t, t["steel frame"] & ~vehicle)
    m.chips(t, team)
    m.foot(t, t["roof rib wall"], 0.05)
    m.foot(t, t["skirt"], 0.30, 0.10, k=0.5)  # above the ramp
    m.grime(t, t["roof rib slope skirt wall stone"])
    m.contact(t, ~vehicle & ~t["lamp"])
    m.contact(t, vehicle, 0.3)
    m.finish(t, ~t["floor lamp stone flood tail"] & ~vehicle)
    m.finish(t, vehicle & ~t["flood tail"], 0.4)
    # The cut-off edges of frame and ribs face the sun and would shine as a drawn line.
    s = t["rib"] & (np.abs(t.n[:, 1]) > 0.25) & (np.abs(t.n[:, 1]) < 0.9)
    m.darken(t, s, 11)
    t.rough[s] = np.maximum(t.rough[s], 0.65)
    # Light of the lamps in the hall on the containers and the floor in front of them.
    s = inside & (t.n[:, 1] < -0.7) & (t.p[:, 1] > 2.0) & (t.glow.max(1) < 0.1)
    t.glow[s] = 0.42 * t.col[s] * m.step(1.5, 0.3, t.p[s, 2])[:, None]
    s = inside & t["floor"]
    t.glow[s] = 0.16 * t.col[s] * m.step(0.0, 2.0, t.p[s, 1])[:, None]
    if variant == "damaged":
        paint_damage(t, vehicle)


def paint_damage(t, vehicle):
    """Soot and bare steel round the breaks, cracks around them, dead lamps."""
    from scipy.spatial import cKDTree

    import materials as m
    from paint_lib import fractures, noise, step

    s = t["blade"]
    m.coat(t, s, "steel_dark", 4)
    m.smudge(t, s, "soot", 0.5)
    s = t["steel"] & (np.abs(t.p[:, 1] - MIDDLE) < 0.55) & (t.p[:, 0] > 0.4) & (t.p[:, 0] < 1.5) & (t.p[:, 2] > 0.8)
    m.darken(t, s, 10)
    m.smudge(t, s, "soot", 0.55 * step(0.40, 0.66, noise(t.p[s], 4, 4, 11)))
    t.metal[s], t.rough[s] = 0.25 * t.metal[s], np.maximum(t.rough[s], 0.6)
    s = t["torn"]
    m.coat(t, s, "machinery")
    m.smudge(t, s, "rust", 0.45 * step(0.52, 0.66, noise(t.p[s], 3.5, 4, 9)))
    for i in LAMPS_OUT:
        s = t["lamp"] & (np.abs(t.p[:, 1] - LAMPS[i]) < 0.12) & (t.p[:, 2] > 1.5)
        t.glow[s] = 0
        t.col[s] = m.P["machinery"]
    whole = t["roof rib slope stone skirt lip wall stack"]
    d, _ = cKDTree(t.p[t["torn"]][::7]).query(t.p[whole], distance_upper_bound=0.7, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d)
    near = np.zeros(len(t.p), np.float32)
    near[whole] = step(0.70, 0.25, d)
    s = t["floor"]
    near[s] = 0.9 * step(1.5, 0.5, np.hypot(t.p[s, 0] - 2.6, t.p[s, 1] + 1.0))
    mask = fractures(t.p * 0.66) * step(0.42, 0.60, near + 0.42 * (noise(t.p, 1.6, 2, 32) - 0.25))
    m.cracks(t, slice(None), mask * ~t["lamp torn blade glass"])
