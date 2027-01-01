"""GDI Upgrade Center (GAPLUG), 2x3 cells: a grey steel deck on two jacks with two round mounts, and behind it a hall whose thick roof
juts out over a slope of five plates.

Places, sizes, pipes, lamps and the owner's colour after the original sprite; the pitted yellow paint, the rounded roof block and the dark
panes after Westwood's render of the same family. The mounts are empty: MOUNTS gives the middle of their lids for the plug-ins (ion cannon uplink, seeker control,
drop pod node); cameos.py has the first of them too. The deck is a little wider than in the sprite, so that a strip of it shows beside
the right mount."""
import math

from buildup_poses import Bone, late, mix, ramp
from kit import bitten, holed, prune, solid

NAME = "gdi_upgrade_center"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_upgrade_center_art.tres"
SIZE = {"": 2048, "damaged": 2048, "dish": 256, "tube": 256}
VARIANTS = ("", "damaged", "dish", "tube")
PARTS = ["wall", "roof", "sand", "team", "ring", "deck", "steel", "pipe", "dark", "window", "lid", "mast", "lamp", "red", "flame", "bowl", "torn", "inner", "base", "beam"]
AO_IN_COLOUR, DOUBLE = 0.0, True
BEVEL = 0.013
SHARP = 28.0
# Two lamps on the big mast flash together, then fade to blue: 10 pictures of 4 ticks.
CHASE = {"seconds": 2.67, "steps": 10, "row_delay": 0, "energy": 2.6, "warm": (0.8, 0.8, 0.9), "flash": (1.0, 1.0, 1.0), "pale": (0.85, 0.85, 1.0), "flare": (0.6, 0.6, 1.0),
         "deep": (0.35, 0.35, 0.95)}

DECK = 0.44
EDGE = (-1.97, 1.70, -2.59, -0.40)  # the deck: x and y
MOUNTS = [(0.86, -1.62, 0.62), (-1.14, -1.62, 0.62)]
LID_R, RIM_R, FOOT_R = 0.555, 0.648, 0.728  # lid, upper edge and foot of the rings
SIDES = (-1.70, 1.51)  # the hall along X
# Side view of the hall as (y, z).
HALL = [(-0.55, 0.0), (2.49, 0.0), (2.47, 0.10), (1.28, 1.44), (1.20, 1.48), (0.78, 1.45), (0.78, 1.02), (0.42, 0.96), (-0.55, 0.40)]
SLOPE = ((-0.55, 0.40), (0.42, 0.96))
CHEEK = 0.17  # thick edge of the gable beside the slope
BLOCK = (-1.92, 1.22, -0.09, 1.16)  # the roof block: x and y
LOW, TOP0, TOP1 = 1.20, 1.40, 1.50  # its lower edge, its upper side in front and at the back
PIPES = [(0.88, 1.20), (1.16, 1.17), (1.44, 1.03)]  # y and upper end
PIPE_X = 1.66
TUBE = (1.555, 0.625, 0.43, 0.96)  # x, y and the ends of the light tube
BIG, CORNER = (-1.80, 0.42), (1.06, 0.20)
SUNK = 0.92  # how deep the second dish lies in the hall, see shape()
MAST_LAMPS = (3.07, 3.93)
HEAD = (-0.94, 0.88, 1.74)  # the small dish turns around this


def slope_at(x, s, w=0.0):
    """Point on the slope: s from 0 at the foot to 1 below the roof, w above its surface."""
    (y0, z0), (y1, z1) = SLOPE
    d = math.hypot(y1 - y0, z1 - z0)
    return x, mix(y0, y1, s) - (z1 - z0) / d * w, mix(z0, z1, s) + (y1 - y0) / d * w


PANELS = [mix(SIDES[0] + 0.05, SIDES[1] - CHEEK - 0.02, i / 5) for i in range(6)]


def roof_z(y):
    return mix(TOP0, TOP1, (y - BLOCK[2]) / (BLOCK[3] - BLOCK[2]))


def arc(b, line, start, end, segs, part, caps=True):
    """Part of a ring around the Z axis; line is its closed outline of (radius, z)."""
    with solid(b):
        rows = []
        for i in range(segs + 1):
            a = math.radians(mix(start, end, i / segs))
            rows.append([b.bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in line])
        n = len(line)
        for lo, hi in zip(rows, rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                b.face((lo[i], hi[i], hi[j], lo[j]), part)
            for i in (0, n - 1):
                b._seam(lo[i], hi[i])
        for row in rows[:: len(rows) - 1]:
            for i in range(n):
                b._seam(row[i], row[(i + 1) % n])
        if caps:
            b.face(rows[0], part)
            b.face(rows[-1][::-1], part)


def rings(b, x0, x1, y0, y1, levels, part, **how):
    """Block with a rectangular plan from levels of (z in front, z at the back, inset)."""
    b.loft([[(x0 + d, y0 + d, za), (x1 - d, y0 + d, za), (x1 - d, y1 - d, zb), (x0 + d, y1 - d, zb)] for za, zb, d in levels], part, **how)


def deck(b):
    b.bone = "deck"
    x0, x1, y0, y1 = EDGE
    rings(b, x0, x1, y0, y1, [(0.0, 0.0, 0.22), (0.13, 0.13, 0.22)], "dark", floor=False, cap=False)
    rings(b, x0, x1, y0, y1, [(0.13, 0.13, 0.22), (0.13, 0.13, 0.0), (DECK - 0.05, DECK - 0.05, 0.0), (DECK, DECK, 0.05)], "deck", floor=False)
    for x in (x0 + 0.21, x1 - 0.03):  # round jacks under the front corners
        b.lathe((x, y0 + 0.02, 0), [(0.21, 0.0, "wall"), (0.21, 0.25, "wall"), (0.16, 0.31, "wall"), (0, 0.32, "wall")], 16)
    # The foundation of the hall: in the finished building it lies inside the walls, during the buildup it is there first.
    b.bone = "base"
    b.loft([[(x, y, z) for x, y in ((SIDES[0] + 0.01, -0.44), (SIDES[1] - 0.01, -0.44), (SIDES[1] - 0.01, 2.45), (SIDES[0] + 0.01, 2.45))] for z in (0.0, 0.10)], "base", floor=False)
    b.loft([[(x, y, z) for x, y in ((SIDES[1] - 0.05, 0.53), (1.88, 0.55), (1.88, 1.74), (SIDES[1] - 0.05, 1.74))] for z in (0.0, 0.07)], "base", floor=False)


def mounts(b, damaged):
    for i, (x, y, z) in enumerate(MOUNTS):
        # A low, slim cone: a little wider at its foot, one straight flank, a narrow flat rim round the lid.
        line = [(LID_R, z - 0.12), (FOOT_R - 0.004, DECK - 0.01), (FOOT_R, DECK + 0.028), (RIM_R, z + 0.028), (RIM_R - 0.022, z + 0.040), (LID_R + 0.026, z + 0.036), (LID_R, z + 0.005)]
        for k in range(4):
            b.bone = f"rim {i}{k}"
            a = -90 + 90 * k
            with b.at(loc=(x, y, 0)):
                if damaged and i == 1 and k == 0:
                    arc(b, line, a, a + 24, 2, "ring")
                    arc(b, line, a + 46, a + 90, 4, "ring")
                    b.lathe((0, 0, 0), [(FOOT_R - 0.09, DECK, "torn"), (LID_R, z - 0.03, "torn"), (LID_R - 0.03, z - 0.01, "torn")], 20)
                else:
                    arc(b, line, a, a + 90, 8, "ring", caps=False)
        b.bone = f"lid {i}"
        b.lathe((x, y, z), [(LID_R + 0.01, 0.0, "lid"), (0, 0.0, "lid")], 32)


def hall(b, damaged):
    b.bone = "hall"
    if damaged:  # hollow below the hole of the roof
        hollow = [*HALL[:4], (1.20, 1.46), (1.13, 1.42), (1.13, FLOOR), (0.42, FLOOR), *HALL[7:]]
        for x0, x1, line in ((SIDES[0], ROOM[0], HALL), (ROOM[0], ROOM[1], hollow), (ROOM[1], SIDES[1], HALL)):
            with solid(b):
                b.loft([[(x, y, z) for y, z in line] for x in (x0, x1)], "wall")
    else:
        with solid(b):
            b.loft([[(x, y, z) for y, z in HALL] for x in SIDES], "wall")
    # Thick edges of the gables beside the slope: the owner's colour, as in the original.
    for x0, x1 in ((SIDES[0] - 0.01, SIDES[0] + 0.05), (SIDES[1] - CHEEK, SIDES[1] + 0.02)):
        with solid(b):
            b.loft([[(x, *slope_at(0, t, w)[1:]) for t, w in ((-0.03, -0.10), (-0.03, 0.045), (0.0, 0.065), (1.0, 0.065), (1.0, -0.10))] for x in (x0, x1)], "team")
    # The light tube stands in a dark slot of the gable.
    x, y, z0, z1 = TUBE
    b.box((SIDES[1] + 0.012, y, (z0 + z1) / 2), (0.03, 0.15, z1 - z0 + 0.12), "dark", floor=True)
    b.bone = "tube"
    b.tube([(x, y, z0), (x, y, z1)], 0.030, 8, "red", cap=True)


def plates(b, damaged):
    """The slope: one surface in the owner's colour, divided by light ribs, over a lip."""
    b.bone = "plates"
    x0, x1 = SIDES[0] + 0.05, SIDES[1] - CHEEK
    if damaged:
        c = mix(PANELS[3], PANELS[4], 0.45)
        holed(b, lambda u, v, w: slope_at(u, v, 0.030 + w), [(x0, 0.08), (x1, 0.08), (x1, 0.99), (x0, 0.99)], [(c - 0.20, 0.42), (c - 0.06, 0.36), (c + 0.10, 0.46), (c + 0.24, 0.42), (c + 0.18, 0.62), (c + 0.26, 0.80),
              (c + 0.06, 0.74), (c - 0.08, 0.86), (c - 0.15, 0.68)], "team", 0.035, 0.20)
    else:
        with solid(b):
            b.loft([[slope_at(x, v, w) for v, w in ((0.08, -0.02), (0.08, 0.030), (0.99, 0.030), (0.99, -0.02))] for x in (x0, x1)], "team")
    for x in PANELS[1:-1]:
        with solid(b):
            b.loft([[slope_at(x + dx, v, w) for dx, w in ((-0.027, 0.02), (0.027, 0.02), (0.020, 0.046), (-0.020, 0.046))] for v in (0.09, 0.99)], "team")
    with solid(b):
        b.loft([[slope_at(x, v, w) for v, w in ((-0.04, -0.05), (-0.04, 0.040), (0.0, 0.070), (0.07, 0.070), (0.11, -0.02))] for x in (x0, x1)], "team")


# The hole of the damaged roof as it runs from the front edge to the right end, and the room that shows in it: x, and the height of its floor.
HOLE = [(-0.60, 0.0), (-0.70, 0.10), (-0.52, 0.17), (-0.60, 0.34), (-0.42, 0.42), (-0.48, 0.60), (-0.30, 0.66), (-0.36, 0.84), (-0.12, 0.80), (0.04, 0.93), (0.20, 0.84), (0.36, 0.97), (0.54, 0.86), (0.70, 0.94), (0.82, 0.74),
        (0.96, 0.78), (1.00, 0.60), (1.13, 0.56)]
ROOM, FLOOR = (-0.72, 1.16), 1.034


def roof(b, damaged):
    b.bone = "roof"
    x0, x1, y0, y1 = BLOCK
    # The ledge below the panes, the panes around front and ends, the block on them.
    rings(b, x0 - 0.10, x1 + 0.13, y0 - 0.19, 0.80, [(0.92, 0.92, 0.02), (0.92, 0.92, 0.0), (1.00, 1.00, 0.0), (1.03, 1.03, 0.04)], "roof")
    z = lambda d, dz: (roof_z(y0 + d) + dz, roof_z(y1 - d) + dz, d)  # noqa: E731
    if damaged:
        broken_roof(b)
    else:
        rings(b, x0 + 0.03, x1 - 0.03, y0 + 0.05, 0.80, [(1.02, 1.02, 0), (LOW + 0.02, LOW + 0.02, 0)], "window", floor=False, cap=False)
        rings(b, x0, x1, y0, y1, [(LOW, LOW, 0.06), (LOW, LOW, 0.0), z(0.0, -0.07), z(0.03, -0.015), z(0.09, 0.0)], "roof", cap=False)
        b.face([b.bm.verts.new((u, v, roof_z(v))) for u, v in ((x0 + 0.09, y0 + 0.09), (x1 - 0.09, y0 + 0.09), (x1 - 0.09, y1 - 0.09), (x0 + 0.09, y1 - 0.09))], "roof")
    # Foot of the small dish.
    x, y, z = HEAD
    b.box((x, y, (roof_z(y) + z) / 2 - 0.07), (0.24, 0.24, z - roof_z(y)), "steel", taper=0.03)


def broken_roof(b):
    """The right half of the block is gone, with its front edge, its corner and the panes below; a burnt room shows, and its lining
    hangs ragged over the ledge."""
    x0, x1, y0, y1 = BLOCK
    ax, by = HOLE[0][0], HOLE[-1][1]
    edge = [(0.06, LOW, 0), (0.0, LOW, 0), (0.0, None, -0.07), (0.03, None, -0.015), (0.09, None, 0.0)]
    rows = []
    for d, low, dz in edge:
        put = lambda x, y: (x, y, low if low else roof_z(y) + dz)  # noqa: E731, B023
        rows.append([b.bm.verts.new(p) for p in (put(ax, y0 + d), put(x0 + d, y0 + d), put(x0 + d, y1 - d), put(x1 - d, y1 - d), put(x1 - d, by))])
    for lo, hi in zip(rows, rows[1:]):
        for i in range(4):
            b.face((lo[i + 1], lo[i], hi[i], hi[i + 1]), "roof")
            b._seam(lo[i], hi[i])
    for row in rows:
        for i in range(4):
            b._seam(row[i], row[i + 1])
    outline = [(x0 + 0.09, y0 + 0.09), *HOLE, (x1 - 0.09, y1 - 0.09), (x0 + 0.09, y1 - 0.09)]
    b.face([b.bm.verts.new((u, v, roof_z(v))) for u, v in outline], "roof")
    bitten(b, lambda q, w: (*q, roof_z(q[1]) - w), HOLE, 0.07)
    # Cut ends of the edge.
    for i, inner, way in ((0, (ax, y0 + 0.16, LOW), 1), (4, (x1 - 0.16, by, LOW), 1)):
        loop = [r[i].co[:] for r in rows]
        top = (inner[0], inner[1], roof_z(inner[1]) - 0.02)
        with solid(b):
            b.loft([[tuple(c + o for c, o in zip(p, off)) for p in [*loop, top, inner]] for off in ((0, 0, 0), (-0.02, 0, 0) if i == 0 else (0, 0.02, 0))], "torn")
    # What is left of the panes: a ragged end in front, the rear part at the side.
    y, x = y0 + 0.05, x1 - 0.03
    low, high = 1.02, LOW + 0.02
    for quad in ([(x0 + 0.03, 0.80, low), (x0 + 0.03, y, low), (x0 + 0.03, y, high), (x0 + 0.03, 0.80, high)], [(x0 + 0.03, y, low), (ax - 0.16, y, low), (ax - 0.05, y, 1.10), (ax - 0.12, y, 1.15), (ax - 0.02, y, high), (x0 + 0.03, y, high)],
                 [(x, by + 0.10, low), (x, 0.80, low), (x, 0.80, high), (x, by + 0.02, high)]):
        b.face([b.bm.verts.new(p) for p in quad], "window")
    # The room.
    (r0, r1), back = ROOM, 1.12
    for quad in ([(r0, -0.05, FLOOR), (r1, -0.05, FLOOR), (r1, back, FLOOR), (r0, back, FLOOR)], [(r0, back, FLOOR), (r1, back, FLOOR), (r1, back, 1.45), (r0, back, 1.45)], [(r0, -0.05, FLOOR), (r0, back, FLOOR), (r0, back, 1.45), (r0, -0.05, 1.38)],
                 [(r1, back, FLOOR), (r1, by, FLOOR), (r1, by, 1.42), (r1, back, 1.45)]):
        b.face([b.bm.verts.new(p) for p in quad], "torn")
    # Torn sheets over the ledge.
    front, end = y0 - 0.19 - 0.012, x1 + 0.13 + 0.012
    line = [(-0.62, 0.99), (-0.44, 0.93), (-0.30, 0.97), (-0.12, 0.84), (0.08, 0.90), (0.22, 0.80), (0.44, 0.88), (0.62, 0.78), (0.80, 0.87), (0.96, 0.82), (1.14, 0.91), (end, 0.88)]
    for (a, za), (c, zc) in zip(line, line[1:]):
        b.face([b.bm.verts.new(p) for p in ((a, front, za), (c, front, zc), (c, front + 0.03, FLOOR + 0.012), (a, front + 0.03, FLOOR + 0.012))], "torn")
    side = [(front, 0.88), (-0.12, 0.94), (0.06, 0.86), (0.24, 0.95), (0.36, 1.0)]
    for (a, za), (c, zc) in zip(side, side[1:]):
        b.face([b.bm.verts.new(p) for p in ((end, a, za), (end, c, zc), (end - 0.03, c, FLOOR + 0.012), (end - 0.03, a, FLOOR + 0.012))], "torn")
    b.face([b.bm.verts.new((*p, FLOOR + 0.012)) for p in ((-0.62, front + 0.03), (end - 0.03, front + 0.03), (end - 0.03, 0.36), (1.02, 0.30), (0.80, 0.12), (0.40, 0.18), (0.10, 0.06), (-0.24, 0.12), (-0.42, 0.0))], "torn")
    # One light beam lies across, two dark ones have sagged.
    b.beam((-0.46, 0.18, 1.37), (1.16, 0.66, 1.50), 0.085, 0.07, "beam")
    for p, q in (((-0.10, 0.96, 1.42), (0.14, 0.02, 1.10)), ((0.66, 0.92, 1.42), (0.52, -0.02, 1.12))):
        b.beam(p, q, 0.055, 0.055, "steel")


def pipes(b, damaged):
    b.bone = "pipes"
    # Their foot: a ramp that falls from the gable outwards and to both sides.
    b.loft([[(SIDES[1] - 0.05, 0.48 + e, z), (x, 0.48 + e, z), (x, 1.81 - e, z), (SIDES[1] - 0.05, 1.81 - e, z)] for z, x, e in ((0.0, 1.99, 0.0), (0.075, 1.99, 0.0), (0.36, 1.62, 0.13), (0.37, 1.57, 0.15))], "wall", floor=False)
    x, r = PIPE_X, 0.080
    for i, (y, z) in enumerate(PIPES):
        whole = [(x, y, 0.22), (x, y, z - 0.17), (x - 0.03, y, z - 0.06), (x - 0.10, y, z), (SIDES[1] - 0.05, y, z + 0.02)]
        if damaged and i == 0:
            b.tube([(x, y, 0.22), (x, y, 0.60), (x + 0.03, y + 0.03, 0.68)], r, 12, "pipe", cap=True)
            b.tube([(x + 0.01, y - 0.03, z - 0.24)] + whole[2:], r, 12, "pipe", cap=True)
        elif damaged and i == 2:
            b.tube([(x, y, 0.22), (x + 0.02, y + 0.06, 0.50), (x + 0.03, y + 0.24, 0.74)], r, 12, "pipe", cap=True)
        else:
            b.tube(whole, r, 12, "pipe")


def masts(b, damaged):
    """Four of the ten thin ones of the original, thick enough to be seen: the big one with two lamps, one with three bars, two plain."""

    def pole(x, y, top, r=0.036, lean=(0.0, 0.0), broken=False):
        z = roof_z(y) - 0.02
        b.lathe((x, y, z), [(0.085, 0.0, "steel"), (0.075, 0.11, "steel"), (0, 0.12, "steel")], 8)
        b.tube([(x, y, z), (x + lean[0], y + lean[1], top)], [r, r if broken else r * 0.55], 6, "mast", cap=True)

    b.bone = "mast 0"
    x, y = BIG
    z = roof_z(y)
    b.lathe((x, y, z - 0.02), [(0.10, 0.0, "steel"), (0.09, 0.14, "steel"), (0.062, 0.18, "mast"), (0.056, 0.95, "mast"), (0.034, 1.02, "mast"), (0.026, MAST_LAMPS[1] - z, "mast"), (0, MAST_LAMPS[1] - z + 0.02, "mast")], 8)
    for h in MAST_LAMPS:
        b.lathe((x, y, h), [(0.0, -0.085, "lamp"), (0.048, -0.055, "lamp"), (0.048, 0.055, "lamp"), (0.0, 0.085, "lamp")], 8)
    b.bone = "mast 1"
    x, y = -1.74, 1.04
    pole(x, y, 3.04)
    for i, h in enumerate((2.92, 2.76, 2.60)):
        w = 0.13 - 0.02 * (i == 1)
        b.beam((x - w, y, h), (x + w, y, h), 0.034, 0.034, "mast")
    b.bone = "mast 2"
    if damaged:
        pole(-0.18, 1.02, 2.02, 0.036, (0.03, -0.02), True)
    else:
        pole(-0.18, 1.02, 3.10)
        b.box((-0.18, 1.02, 2.30), (0.13, 0.13, 0.16), "mast", floor=True, taper=0.02)
    b.bone = "mast 3"
    pole(1.11, 1.00, 3.30, lean=(0.05, 0.0) if damaged else (0.0, 0.0))
    if not damaged:  # on the front right corner of the roof, which the damaged one has lost
        b.bone = "mast 4"
        pole(*CORNER, 3.05)


def rubble(b):
    b.bone = "deck"
    for x, y, z, s, yaw, part in ((0.41, -0.74, DECK, 0.13, 20, "team"), (-0.02, -0.70, DECK, 0.10, 35, "roof"), (-0.54, -2.36, DECK, 0.10, 15, "ring"), (0.20, -0.82, DECK, 0.07, 60, "steel"),
                                  (1.80, 0.34, 0, 0.12, 25, "wall"), (1.90, 1.90, 0, 0.13, 60, "pipe"), (1.76, -0.05, 0, 0.08, 10, "roof")):
        b.box((x, y, z + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)


def head(b):
    """Small dark dish that swings on its box."""
    x, y, z = HEAD
    b.box((x, y, z - 0.03), (0.14, 0.14, 0.16), "steel", floor=True, taper=0.015)
    with b.at(loc=(x, y, z + 0.03), rot=(62, 0, 0)):
        b.lathe((0, 0, 0), [(0.0, 0.045, "steel"), (0.07, 0.05, "steel"), (0.19, 0.09, "bowl"), (0.262, 0.165, "bowl"), (0.268, 0.190, "steel"), (0.240, 0.190, "bowl"), (0.175, 0.118, "bowl"),
                            (0.05, 0.082, "bowl"), (0, 0.08, "bowl")], 16)
        b.tube([(0, 0, 0.08), (0, 0, 0.24)], [0.030, 0.026], 6, "steel", cap=True)


def flames(b):
    """Two bright tongues that run down the red tube, one after the other."""
    x, y, z0, z1 = TUBE
    for i in range(2):
        b.bone = f"flame {i}"
        with solid(b):
            b.loft([[(x + 0.004 + r * math.cos(a), y + r * math.sin(a), z) for a in (math.tau * k / 6 for k in range(6))]
                    for z, r in ((z0, 0.036), (z0 + 0.17, 0.040), (z0 + 0.24, 0.036))], "flame")


def shape(b, variant):
    if variant == "dish":
        b.bone = "head"
        head(b)
        return
    if variant == "tube":
        flames(b)
        return
    damaged = variant == "damaged"
    deck(b)
    mounts(b, damaged)
    hall(b, damaged)
    plates(b, damaged)
    roof(b, damaged)
    pipes(b, damaged)
    masts(b, damaged)
    if damaged:
        rubble(b)
    else:
        # The small dish is a model of its own that the game shows on the finished building only. For the buildup the body has one more,
        # which lies out of sight in the hall.
        b.bone = "dish"
        with b.at(loc=(0, 0, -SUNK)):
            head(b)
    prune(b, ("inner", "dish", "base"), None if damaged else lambda bone, part, normal: bone == "deck" and part == "deck")


def lights(b, damaged):
    for h in MAST_LAMPS:
        b.glow((BIG[0] + 0.05, BIG[1] - 0.05, h), (0.62, -0.60, 0.50), 0.34, 0.46, 0)


def swing(t):
    """From the player's left to the right and back; it waits a moment at both ends."""
    s = ramp(t, 0.04, 0.46, "smooth") - ramp(t, 0.54, 0.96, "smooth")
    return {"head": ((0, 0, 0), (0, 0, mix(-28, 62, s)))}


def run(t):
    x, y, z0, z1 = TUBE
    pose, tall, way = {}, 0.24, z1 - z0
    for i in range(2):
        s = (t + 0.5 * i) % 1.0
        # The upper end leaves the top, the lower end stops at the bottom.
        low, high = max(0.0, way - s * (way + tall)), min(way, way - s * (way + tall) + tall)
        k = max(0.001, (high - low) / tall)
        pose[f"flame {i}"] = ((0, 0, low), (0, 0, 0), (1, 1, k))
    return pose


LOOPS = {"dish": ({"head": (None, HEAD)}, {"swing": (5.33, swing)}),
         "tube": ({f"flame {i}": (None, (TUBE[0], TUBE[1], TUBE[2])) for i in range(2)}, {"run": (2.13, run)})}


def buildup():
    def grow(start, end, low=0.04):
        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            return (0, 0, 0), 0, (1, 1, max(low, ramp(f, start, end, "smooth")))

        return pose

    def plates_(f):
        if f < 5.6:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, mix(0.1, 1, ramp(f, 5.6, 7.6, "smooth")), mix(0.1, 1, ramp(f, 5.6, 7.6, "smooth")))

    def dish(f):
        s = mix(0.15, 1, ramp(f, 11, 14.5, "smooth"))
        return (0, 0, SUNK if f >= 11 else -30.0), -math.radians(swing(0.0)["head"][1][2]), (s, s, s)

    def tube(f):
        """Until the end its slot is black."""
        return (0, 0, 0 if f >= 16 else -30.0), 0, (1, 1, mix(0.1, 1, ramp(f, 16, 17)))

    def cover(f):
        """The roof lies on the hall while that unfolds."""
        at, _, (_, _, s) = grow(3.6, 7.6, 0.06)(f)
        return (0, 0, at[2] - 1.46 * (1 - s)), 0, (1, 1, 1)

    # The grey foundation has its full plan from the first picture on and rises as a whole.
    ground = (0, 0, 0.0)
    table = {"deck": Bone(ground, grow(0, 4.2, 0.10)), "base": Bone(ground, grow(0, 3.0, 0.40)), "hall": Bone(ground, grow(3.6, 7.6, 0.06)), "roof": Bone((0, 0, 0), cover),
             "plates": Bone((0, SLOPE[1][0], SLOPE[1][1]), plates_), "pipes": Bone((0, 0, 0), late(1.3, 14.0, 16.2)), "tube": Bone((TUBE[0], TUBE[1], TUBE[2]), tube),
             "dish": Bone((HEAD[0], HEAD[1], HEAD[2] - SUNK - 0.1), dish, "Z"),
             "mast 0": Bone((0, 0, 0), late(2.35, 10.5, 15.5)), "mast 1": Bone((0, 0, 0), late(1.6, 10.8, 14.5)), "mast 2": Bone((0, 0, 0), late(1.5, 12, 15.5)),
             "mast 3": Bone((0, 0, 0), late(1.4, 11, 14.5)), "mast 4": Bone((0, 0, 0), late(1.4, 12.5, 15.8))}
    for i in range(2):
        # The quarters grow on the deck: from below they would come through its side.
        for k, start in ((0, 6.6), (1, 9.0), (3, 9.0), (2, 10.8)):
            table[f"rim {i}{k}"] = Bone((0, 0, DECK - 0.005), grow(start, start + 2.0, 0.08))
        table[f"lid {i}"] = Bone((0, 0, 0), late(0.22, 12.2, 13.6))
    return 17, table


def paint_hall(t):
    """Brown gable and back, ochre roof block with a pale front edge, blue panes."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    s = t["wall"]
    m.coat(t, s, "gdi_dark", 6)
    m.retint(t, s, to=(80, 20))
    back = s & (t.n[:, 1] > 0.4) & (y > 1.0)
    m.plates(t, back, x[back], z[back], [(-9, -0.69, -9, 9, "gdi_dark", 9), (-0.69, 0.48, -9, 9, "gdi_dark", 5), (0.48, 9, -9, 9, "gdi_main", 0)], "roof")
    m.smudge(t, s, "gdi_olive", 0.35 * step(0.50, 0.66, noise(t.p[s], 3.0, 4, 401)))
    m.smudge(t, s, "gdi_main", 0.35 * step(0.54, 0.66, noise(t.p[s], 4.1, 4, 402)))

    s = t["roof"]
    m.coat(t, s, "gdi_main", 5)
    top = s & (t.n[:, 2] > 0.7) & (z > 1.3)
    # Soft lighter and darker bands along the roof; no joints, or it would be planks.
    q = np.stack([0.35 * x[top], y[top], 0 * y[top]], 1).astype(np.float32)
    m.darken(t, top, 9 * (step(0.40, 0.60, noise(q, 4.2, 2, 409)) - 0.5))
    g.pitted(t, s, 411, 0.85)
    ledge = s & (z < 1.05)
    m.coat(t, ledge, "gdi_dark", 9)
    g.pitted(t, ledge, 414, 0.35)

    s = t["window"]
    m.coat(t, s, "glass")
    front = np.abs(t.n[s, 1]) > 0.6
    along = np.where(front, (x[s] + 0.14) / 0.392, y[s] / 0.42)
    pane = np.random.default_rng(6).uniform(0.80, 1.0, 64)[np.floor(along).astype(int) % 64]
    post = 0.7 * step(0.040, 0.025, np.abs(along - np.round(along)))
    tint = np.where(front[:, None], np.array((0.270, 0.285, 0.640), np.float32), np.array((0.560, 0.570, 0.720), np.float32))
    t.col[s] = m.mix(tint * pane[:, None], m.P["gdi_shade"], post)
    t.glow[s] = np.where(front, 0.55, 0.50)[:, None] * t.col[s] * (1 - post)[:, None]
    t.rough[s], t.metal[s] = m.mix(np.full(s.sum(), 0.20, np.float32), np.float32(0.7), post), 0


def roof_edge(t):
    """After all dirt: the lightest line of the hall, a pale band along the front of the roof block, ragged only at its upper border; and a
    worn number on the left part of the roof."""
    import materials as m
    import numpy as np
    from paint_lib import noise, stamp, step, text_mask

    x, y, z = t.p.T
    s = t["roof"] & (z > LOW - 0.02) & (y < BLOCK[2] + 0.22) & (t.n[:, 2] > -0.3)
    p = t.p[s]
    w = step(0.115, 0.095, y[s] - BLOCK[2] + 0.07 * (noise(p, 9, 4, 412) - 0.5))
    band = m.shade(np.broadcast_to(m.P["gdi_sand"], (len(p), 3)), 14 + 7 * (noise(p, 2.3, 3, 415) - 0.5) + 6 * (noise(p, 26, 3, 416) - 0.5))
    spot = step(0.64, 0.68, noise(p, 11, 3, 417))
    band = m.mix(band, m.P["stain"], 0.75 * spot)
    t.col[s] = m.mix(t.col[s], band, 0.92 * w)
    s = t["roof"] & (t.n[:, 2] > 0.8) & (z > 1.3)
    mark = stamp(text_mask("02"), 0.5 + (x[s] + 1.40) / 0.50, 0.5 + (y[s] - 0.46) / 0.42)
    t.col[s] = m.mix(t.col[s], m.shade(np.broadcast_to(m.P["gdi_main"], (int(s.sum()), 3)), 2), 0.55 * step(0.62, 0.45, np.hypot((x[s] + 1.40) * 1.0, (y[s] - 0.46) * 1.2) / 0.62))
    m.smudge(t, s, "gdi_shade", 0.92 * mark * (0.60 + 0.40 * step(0.40, 0.54, noise(t.p[s], 13, 4, 418))))


def paint_deck(t):
    """Grey steel deck, mottled without any direction, with nested grooves round a small grating between the mounts; dull lids with four bolt holes."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import line, noise, step

    x, y, z = t.p.T
    s = t["deck"]
    m.coat(t, s, "steel_dark", 1)
    top = s & (t.n[:, 2] > 0.8)
    g.bare_steel(t, top, 421, down=0 * y[top], streak=0.0, dark=0.0)
    g.bare_steel(t, s & ~top, 422, streak=0.12, dark=0.15)
    m.darken(t, s, 9 * (noise(t.p[s], 3.1, 5, 423) - 0.5) + 10 * step(0.55, 0.66, noise(t.p[s], 5.5, 4, 424)) - 7 * step(0.60, 0.70, noise(t.p[s], 9, 4, 425)))
    m.retint(t, s, strong=0.35)
    u, v = x[top], y[top]
    rag = noise(t.p[top], 9, 4, 426)
    mid = (MOUNTS[0][0] + MOUNTS[1][0]) / 2
    grate = m.box(u, v, mid - 0.13, mid + 0.13, -1.90, -1.34)
    for off in (0.055, 0.125, 0.205, 0.295):
        w = step(0.014, 0.006, np.abs(grate + off)) * step(0.30, 0.46, rag)
        m.darken(t, top, 9 * w)
        t.h[top] -= 0.004 * w
    inside = step(-0.004, 0.004, grate)
    m.darken(t, top, 6 * step(0.62, 0.40, np.abs(u - mid)) + inside * (9 + 14 * line(v, 0.070, 0.036)))
    t.h[top] -= 0.006 * inside * line(v, 0.070, 0.036)
    m.darken(t, top, 8 * step(EDGE[2] + 0.34, EDGE[2] + 0.20, v + 0.14 * (rag - 0.5)))
    m.smudge(t, top, "mud", 0.45 * step(0.20, 0.0, SLOPE[0][0] - v + 0.24 * (rag - 0.5)))

    m.coat(t, t["base"], "steel_dark", -8)
    s = t["lid"]
    m.coat(t, s, "steel_dark", -4)
    g.bare_steel(t, s, 431, down=0 * x[s], streak=0.0, dark=0.0)
    m.darken(t, s, 10 * (noise(t.p[s], 4.2, 5, 433) - 0.5) + 8 * step(0.56, 0.66, noise(t.p[s], 7, 4, 434)))
    which = np.where(x[s] > mid, 0, 1)
    dx, dy = x[s] - np.array([a for a, _, _ in MOUNTS])[which], y[s] - MOUNTS[0][1]
    r = np.hypot(dx, dy)
    m.seam(t, s, np.abs(r - 0.43), "flap")
    hole = np.min([np.hypot(dx - a, dy - c) for a, c in ((0.29, 0), (-0.29, 0), (0, 0.29), (0, -0.29))], axis=0)
    m.darken(t, s, -10 * step(0.082, 0.076, hole))
    pit = step(0.055, 0.050, hole)
    t.col[s], t.metal[s] = m.mix(t.col[s], 0.1 * m.P["gap"], pit), t.metal[s] * (1 - pit)
    t.rough[s], t.ao[s] = np.maximum(t.rough[s], pit), t.ao[s] * (1 - 0.95 * pit)
    t.h[s] -= 0.02 * pit
    m.retint(t, s, strong=0.35)


STRIPE = (-1.81, 1.59, -2.530, -2.374)  # x and y: the free border of the deck between its slanting edge and the rings
STRIPE_PAIR, STRIPE_LEAN = 0.31, 0.6  # length of one black and one yellow; how far a stripe runs along X per metre across


def warning_stripe(t):
    """After all dirt: slanted black and yellow, equally wide, along the front of the deck. It lies on the flat top only: over the slanting
    edge every stripe would get a kink. Both ends are cut along a stripe, so there is no part of one. Worn at the front border and in a few
    clusters of scratches."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    s = t["deck"] & (y < EDGE[2] + 0.24) & (z > DECK - 0.01)
    p, v = t.p[s], y[s]
    x0, x1, v0, v1 = STRIPE
    along = x[s] - STRIPE_LEAN * (v - v0) - x0
    count = math.floor((x1 - x0 - STRIPE_LEAN * (v1 - v0)) / STRIPE_PAIR * 2) / 2  # starts and ends with a whole stripe
    slim = 1 / math.hypot(1, STRIPE_LEAN)
    inside = np.minimum(np.minimum(along, count * STRIPE_PAIR - along) * slim, np.minimum(v - v0, v1 - v))
    w = step(-0.002, 0.003, inside)
    yellow = step(-0.0025, 0.0025, (STRIPE_PAIR / 4 - np.abs((along / STRIPE_PAIR) % 1 - 0.25) * STRIPE_PAIR) * slim)
    c = m.mix(m.shade(np.broadcast_to(m.P["gap"], (len(p), 3)), 5), m.shade(np.broadcast_to(m.P["warning"], (len(p), 3)), 3), yellow)
    c = m.shade(c, 7 * (noise(p, 2.1, 3, 482) - 0.5) + 6 * (noise(p, 30, 3, 483) - 0.5))
    # Paint is gone in small bites: along the front, at the borders, and thinly where boots and hoses scrape.
    bites, where = noise(p, 26, 4, 484), step(0.50, 0.64, noise(p, 2.4, 3, 485))
    near = np.maximum(step(0.030, 0.0, v - v0), 0.8 * step(0.014, 0.0, inside))
    gone = np.maximum(step(0.55, 0.59, bites) * near * where, 0.75 * step(0.66, 0.70, bites) * step(0.56, 0.66, noise(p, 3.1, 3, 486)))
    t.col[s] = m.mix(t.col[s], c, w * (1 - gone))
    t.metal[s], t.rough[s] = m.mix(t.metal[s], np.float32(0.1), w * (1 - gone)), m.mix(t.rough[s], np.float32(0.62), w * (1 - gone))
    m.darken(t, s, -14 * g.scratches(t, s, 26, 487) * w * yellow)
    m.smudge(t, s, "mud", 0.32 * w * step(0.50, 0.68, noise(p, 4.6, 4, 488)))


def contrast(t, powers):
    """Spreads light and dark of each part around its mean, so that wear, plates and joints read one step stronger from the game's height."""
    import numpy as np

    for name, power in powers.items():
        s = t[name]
        if s.any():
            light = t.col[s] @ np.array((0.30, 0.59, 0.11), np.float32) + 0.02
            wider = (light / light.mean()) ** power
            t.col[s] = np.clip(t.col[s] * (wider * light.mean() / (light * wider).mean())[:, None], 0, 1)


def paint_metal(t):
    import materials as m
    import materials_gdi as g
    from paint_lib import noise, step

    m.coat(t, t["dark"], "gap", 4)
    m.coat(t, t["steel"], "steel_dark", -6)
    m.coat(t, t["beam"], "steel", 4)
    m.coat(t, t["mast"], "machinery", 17)
    m.retint(t, t["mast"], to=(285, 6))  # cool grey, as the masts of the original
    s = t["pipe"]
    if s.any():
        m.coat(t, s, "steel", 0)
        g.bare_steel(t, s, 441, streak=0.35, dark=0.4)
    m.coat(t, t["bowl"], "machinery", 4)
    m.smudge(t, t["bowl"], "soot", 0.4 * step(0.45, 0.65, noise(t.p[t["bowl"]], 9, 3, 442)))


def paint(t, variant):
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import mix as blend
    from paint_lib import noise, rgb, step

    x, y, z = t.p.T
    if variant == "tube":
        v = step(0.0, 1.0, (z - TUBE[2]) / 0.24)
        t.col[:] = blend(rgb(255, 170, 20), rgb(255, 250, 215), v)
        t.glow[:] = blend(rgb(255, 120, 0), rgb(255, 235, 170), v)
        return
    if variant == "dish":
        paint_metal(t)
        t.metal[:] = 0.2
        return
    # Bare during the buildup: the deck before the mounts, the roof before the masts, the gable before the pipes.
    g.quiet(t, t["deck lid"] & (z > 0.09) | t["base"])
    g.quiet(t, t["ring"], 0.95)
    poles = np.min([np.hypot(x - a, y - c) for a, c in (BIG, CORNER, (-1.74, 1.04), (-0.18, 1.02), (1.11, 1.00))], axis=0)
    g.quiet(t, t["roof"] & (poles < 0.30))
    g.quiet(t, t["wall roof"] & (x > SIDES[1] - 0.02) & (y < 1.95))
    t.bend[t["pipe"] | t["steel mast"] & (z < 1.80)] = 0
    t.bend[t["wall"] & (y > 0.5) & (y < 1.35) & (z > 1.30) & (x < BLOCK[1] + 0.02)] = 0  # edges just below the roof would show on it as lines
    g.quiet(t, t["pipe"], 0.6)
    g.quiet(t, t["team"] & (z > 0.36), 0.8)
    hidden = t["steel bowl"] & (z < 1.30) & (np.hypot(x - HEAD[0], y - HEAD[1]) < 0.45)
    g.quiet(t, hidden)

    paint_hall(t)
    paint_deck(t)
    paint_metal(t)
    m.coat(t, t["ring"], "team", 12)
    m.smudge(t, t["ring"], "stain", 0.20 * step(0.54, 0.68, noise(t.p[t["ring"]], 5, 4, 451)))
    s = t["team"]
    m.coat(t, s, "team", -12)
    m.darken(t, s, 3 * np.array((0.6, -0.8, 0.2, -0.4, 0.9, 0))[np.clip(np.searchsorted(PANELS, x[s]) - 1, 0, 5)])
    share = slope_share(t.p)
    ribs = np.min([np.abs(x - a) for a in PANELS[1:-1]], axis=0) < 0.029
    light = s & ((share < 0.115) | (x > SIDES[1] - CHEEK - 0.01) | (x < SIDES[0] + 0.052) | ribs)
    m.darken(t, light, -14)

    ochre, team, steel = t["wall roof"], t["team ring"], t["deck lid steel pipe mast base beam"]
    g.hull_light(t, ochre, 0.7)
    g.hull_light(t, team, 0.4, 461)
    g.hull_wear(t, ochre, 462, np.full(ochre.sum(), 0.5, np.float32), 0.6)
    g.hull_wear(t, team, 463, (z[team] < 0.6).astype(np.float32), 0.4)
    m.weathered(t, team, 0.07)
    m.chips(t, t["roof"])
    m.chips(t, t["team"] & (noise(t.p, 1.9, 3, 465) > 0.58))
    g.nicks(t, ochre | team, 464)
    m.foot(t, t["wall"], 0.0, 0.35, k=0.5)
    m.grime(t, t["wall roof"])
    m.contact(t, ~t["window lid lamp red"])
    m.finish(t, ~t["window lamp red torn inner"])
    m.darken(t, t["roof"], 7)
    m.retint(t, t["roof"], turn=-4)
    m.darken(t, t["wall"], -3)
    m.darken(t, t["wall"] & (x > SIDES[1] - 0.02) & (x < SIDES[1] + 0.02), -11)  # the gable lies in the shade
    m.darken(t, t["ring"] & (t.n[:, 2] < 0.75), -17)
    m.darken(t, t["deck"] & (t.n[:, 0] > 0.7), -5)
    contrast(t, {"wall": 0.20, "roof": 0.22, "team": 0.35, "ring": 0.30, "deck": 0.35, "lid": 0.35, "pipe": 0.35})
    s = t["wall"] & (x > SIDES[1] + 0.03) & (y > 0.4) & (t.n[:, 2] > 0.3)  # the ramp below the pipes faces the sun
    m.darken(t, s, 13)
    roof_edge(t)
    warning_stripe(t)
    t.metal[steel] = np.minimum(np.maximum(t.metal[steel], 0.0), 0.3)
    t.metal[ochre | team] = np.minimum(t.metal[ochre | team], 0.3)
    t.rough[t["wall"]] = np.maximum(t.rough[t["wall"]], 0.6)
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(200, 24, 12), rgb(205, 14, 4), 0.35
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(206, 210, 224), rgb(74, 76, 96), 0.25
    if variant == "damaged":
        paint_damage(t)


def slope_share(p):
    """Share of the way up the slope."""
    (y0, z0), (y1, z1) = SLOPE
    return ((p[:, 1] - y0) * (y1 - y0) + (p[:, 2] - z0) * (z1 - z0)) / ((y1 - y0) ** 2 + (z1 - z0) ** 2)


def paint_damage(t):
    """Dark red and nearly black inside the hole as in the original, soot round the breaks, dead panes, cracks close to them."""
    from scipy.spatial import cKDTree

    import materials as m
    import numpy as np
    from paint_lib import fractures, noise, step

    x, y, z = t.p.T
    s = t["torn"]
    (y0, z0), (y1, z1) = SLOPE
    room = (s | t["inner"]) & (y > -0.5) & ((z > z0 + (y - y0) * (z1 - z0) / (y1 - y0) + 0.10) | (y > y1) & (z > FLOOR - 0.02)) & (x < SIDES[1] - 0.1)
    m.coat(t, s, "gap", -2)
    m.coat(t, t["inner"], "gap")
    p = t.p[room]
    c = np.broadcast_to(np.array((0.285, 0.004, 0.000), np.float32), (len(p), 3)) * (0.70 + 0.60 * noise(p, 9, 3, 471))[:, None]
    t.col[room] = m.mix(t.col[room], c, step(0.355, 0.385, 0.45 * noise(p, 6.0, 3, 472) + 0.55 * noise(p, 21, 4, 473)))
    t.ao[room] = np.maximum(t.ao[room], 0.75)
    t.rough[s], t.metal[s] = 0.95, 0
    whole = t["wall roof team pipe beam"]
    d, _ = cKDTree(t.p[s & (y > -0.5)][::7]).query(t.p[whole], distance_upper_bound=0.7, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d + 0.045)
    near = np.zeros(len(t.p), np.float32)
    near[whole] = step(0.36, 0.10, d)
    m.cracks(t, slice(None), fractures(t.p * 0.66) * step(0.30, 0.55, near) * t["wall roof team"])
    # Bare metal only at three tips of the break.
    tips = np.min([np.hypot(x - a, y - c) for a, c in (HOLE[2], HOLE[8], HOLE[13])], axis=0)
    s = t["roof"] & (z > 1.3)
    m.bared(t, s, 0.8 * step(0.055, 0.030, tips[s] + 0.05 * (noise(t.p[s], 14, 3, 474) - 0.5)))
    s = t["window"]
    dead = step(-1.1, -0.75, x[s] + 0.3 * (noise(t.p[s], 5, 3, 7) - 0.5))
    t.glow[s] *= (1 - dead)[:, None]
    t.col[s] *= (1 - 0.5 * dead)[:, None]
