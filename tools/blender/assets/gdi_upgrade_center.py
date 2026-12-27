"""GDI Upgrade Center (GAPLUG), 2x3 cells: a steel deck with two round mounts, and behind it a hall whose roof juts out over a
slope of five plates.

Places, sizes, masts, pipes, lamps and the owner's colour after the original sprite; the visor with its row of panes, the rails and
the box on the roof after Rewire. The mounts are empty: MOUNTS gives the middle of their lids for the plug-ins (ion cannon uplink,
seeker control)."""
import math
import random

from buildup_poses import Bone, disc, late, mix, ramp
from gdi_component_tower import arc, concrete, dirt, grooves, lid, plaster, prune, solid, torn, wounds
from gdi_construction_yard import bevelled, coat, holed, ragged

NAME = "gdi_upgrade_center"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_upgrade_center_art.tres"
SIZE = {"": 2048, "damaged": 2048, "dish": 256, "tube": 256}
VARIANTS = ("", "damaged", "dish", "tube")
PARTS = ["wall", "roof", "sand", "team", "deck", "steel", "dark", "pad", "window", "lid", "mast", "lamp", "red", "flame", "bowl", "torn"]
BEVEL = 0.013
SHARP = 28.0
# Two lamps on the big mast flash together, then fade to blue: 10 pictures of 4 ticks.
CHASE = {"seconds": 2.67, "steps": 10, "row_delay": 0, "energy": 2.6, "warm": (0.8, 0.8, 0.9), "flash": (1.0, 1.0, 1.0), "pale": (0.85, 0.85, 1.0), "flare": (0.6, 0.6, 1.0),
         "deep": (0.35, 0.35, 0.95)}

HALF = 1.72  # the hall reaches from -HALF to HALF along X
DECK = 0.44
MOUNTS = [(1.0, -1.62, 0.62), (-1.0, -1.62, 0.62)]
LID_R, RIM_R = 0.555, 0.735
# Side view of the hall as (y, z).
HALL = [(-0.64, 0.06), (2.62, 0.06), (2.56, 0.22), (1.26, 1.58), (0.36, 1.58), (0.36, 1.00), (-0.64, 0.46)]
SLOPE = ((-0.62, 0.455), (0.38, 1.055))
TOP0, TOP1 = (-0.12, 1.56), (1.24, 1.665)  # upper side of the roof
PANELS = [(-1.64 + 0.656 * i, -1.64 + 0.656 * (i + 1)) for i in range(5)]
PIPES = [0.96, 1.19, 1.42]
TUBE = (1.795, 0.62, 0.52, 0.98)  # x, y and the ends of the light tube
BIG = (-1.52, 0.34)
MAST_LAMPS = (3.12, 3.98)
HEAD = (-0.30, 0.34, 1.86)  # the small dish turns around this


def slope_at(x, s, w=0.0):
    """Point on the slope: s from 0 at the foot to 1 below the roof, w above its surface."""
    (y0, z0), (y1, z1) = SLOPE
    d = math.hypot(y1 - y0, z1 - z0)
    return x, mix(y0, y1, s) - (z1 - z0) / d * w, mix(z0, z1, s) + (y1 - y0) / d * w


def roof_z(y):
    return mix(TOP0[1], TOP1[1], (y - TOP0[0]) / (TOP1[0] - TOP0[0]))


def back_z(y):
    """Height of the slope at the back."""
    return mix(HALL[3][1], HALL[2][1], (y - HALL[3][0]) / (HALL[2][0] - HALL[3][0]))


def deck(b, damaged):
    from asset_lib import rect

    b.bone = "deck"
    y0, y1 = -2.56, -0.40
    cy, hy = (y0 + y1) / 2, (y1 - y0) / 2
    b.loft([rect(0, cy, z, hx, h, c) for z, hx, h, c in ((0.03, 1.70, hy - 0.06, 0.14), (0.17, 1.70, hy - 0.06, 0.14), (0.20, 1.79, hy, 0.16), (DECK - 0.04, 1.79, hy, 0.16),
                                                        (DECK, 1.75, hy - 0.04, 0.15))], "deck", floor=False)
    # Lower sides: a long opening at the front, ribs along the right.
    b.box((0, y0 + 0.055, 0.11), (1.90, 0.05, 0.12), "wall", taper=0.012)
    for x in (-1.10, 1.10):
        b.box((x, y0 + 0.02, 0.20), (0.16, 0.10, 0.34), "steel", taper=0.02)
    for y in (-2.02, -1.52, -1.02):
        b.box((1.775, y, 0.20), (0.10, 0.13, 0.34), "steel", taper=0.02)
    # Round jacks under the front corners.
    for x in (-1.70, 1.70):
        b.lathe((x, y0 + 0.10, 0), [(0.21, 0.03, "wall"), (0.21, 0.24, "wall"), (0.17, 0.30, "wall"), (0.17, 0.34, "steel"), (0.12, 0.40, "steel"), (0, 0.41, "steel")], 10)
        b.lathe((x, y0 + 0.10, 0), [(0.25, 0.02, "steel"), (0.25, 0.08, "steel"), (0.21, 0.10, "steel")], 10)
    # Hatch between the mounts and raised strips around them.
    b.loft([rect(0, -1.62, z, hx, h, 0.04) for z, hx, h in ((DECK - 0.01, 0.19, 0.42), (DECK + 0.045, 0.19, 0.42), (DECK + 0.06, 0.175, 0.405))], "steel", floor=False)
    for y in (-2.40, -0.80):
        b.loft([rect(0, y, z, hx, h) for z, hx, h in ((DECK - 0.01, 1.02, 0.045), (DECK + 0.025, 1.02, 0.045), (DECK + 0.035, 1.00, 0.030))], "steel", floor=False)
    # Low rails around the corners.
    for s in (-1, 1):
        z = DECK + 0.13
        path = [(s * 1.70, -0.95, DECK), (s * 1.70, -0.95, z), (s * 1.70, -2.18, z), (s * 1.46, -2.49, z), (s * 0.30, -2.49, z), (s * 0.30, -2.49, DECK)]
        if damaged and s > 0:
            path = path[:4] + [(1.10, -2.50, z + 0.02), (0.98, -2.56, z + 0.10)]
        b.tube(path if s > 0 else path[::-1], 0.026, 5, "steel", cap=True)
        for x, y in ((1.70, -1.55), (0.90, -2.49)):
            b.box((s * x, y, DECK + 0.06), (0.045, 0.045, 0.12), "steel")


def mounts(b, damaged):
    for i, (x, y, z) in enumerate(MOUNTS):
        line = [(LID_R, z - 0.12), (RIM_R - 0.05, DECK - 0.01), (RIM_R - 0.02, DECK + 0.03), (RIM_R, DECK + 0.08), (RIM_R, z - 0.015), (RIM_R - 0.045, z + 0.040), (LID_R + 0.03, z + 0.040),
                (LID_R, z + 0.010)]
        for k in range(4):
            b.bone = f"rim {i}{k}"
            a = -135 + 90 * k + 45
            with b.at(loc=(x, y, 0)):
                if damaged and i == 1 and k == 0:
                    arc(b, line, a, a + 24, 3, "team")
                    arc(b, line, a + 46, a + 90, 5, "team")
                    b.lathe((0, 0, 0), [(RIM_R - 0.10, DECK, "torn"), (LID_R, z - 0.03, "torn"), (LID_R - 0.03, z - 0.01, "torn")], 20)
                else:
                    arc(b, line, a, a + 90, 9, "team", caps=False)
        b.bone = f"lid {i}"
        b.lathe((x, y, z), [(LID_R + 0.01, 0.0, "lid"), (0, 0.0, "lid")], 32)
        b.bone = "deck"
        b.lathe((x, y, DECK), [(RIM_R + 0.07, -0.01, "dark"), (RIM_R + 0.06, 0.03, "dark"), (RIM_R - 0.03, 0.035, "dark")], 28)


def hall(b, damaged):
    b.bone = "hall"
    with solid(b):
        b.loft([[(x, y, z) for y, z in HALL] for x in (-HALF, HALF)], "wall")
    # Sill all around, frames along the edges of the gable.
    for s in (-1, 1):
        b.box((s * (HALF + 0.03), 1.06, 0.13), (0.14, 3.10, 0.20), "steel", taper=0.02)
        (y0, z0), (y1, z1) = HALL[2], HALL[3]
        with solid(b):
            b.loft([[(s * (HALF - 0.05), y0 + 0.04, z0 + 0.06), (s * (HALF + 0.07), y0 + 0.04, z0 + 0.06), (s * (HALF + 0.07), y0 - 0.16, z0 + 0.02), (s * (HALF - 0.05), y0 - 0.16, z0 + 0.02)],
                    [(s * (HALF - 0.05), y1 + 0.04, z1 + 0.06), (s * (HALF + 0.07), y1 + 0.04, z1 + 0.06), (s * (HALF + 0.07), y1 - 0.06, z1 - 0.10), (s * (HALF - 0.05), y1 - 0.06, z1 - 0.10)]], "wall")
    b.box((0, 2.56, 0.14), (3.5, 0.14, 0.22), "steel", taper=0.02)
    # Pillar with the slot of the light tube, and the thick cheek beside the slope.
    x, y, z0, z1 = TUBE
    bevelled(b, [(y - 0.13, 0.20), (y + 0.13, 0.20), (y + 0.13, 1.10), (y - 0.13, 1.10)], "x", HALF - 0.05, x - 0.02, "sand", 0.03, 0.025)
    b.box((x - 0.012, y, (z0 + z1) / 2), (0.02, 0.120, z1 - z0 + 0.07), "dark", floor=True)
    b.tube([(x + 0.004, y, z0), (x + 0.004, y, z1)], 0.026, 6, "red", cap=True)
    for z in (z0 - 0.03, z1 + 0.03):
        b.box((x + 0.005, y, z), (0.07, 0.13, 0.05), "steel", floor=True, taper=0.008)
    for s in (-1, 1):
        with solid(b):
            b.loft([[(s * (HALF + dx), *slope_at(0, t, w)[1:]) for t, w in ((-0.02, -0.12), (-0.02, 0.055), (1.02, 0.055), (1.02, -0.12))] for dx in (-0.07, 0.055)], "sand")
    # Wall plates and a grille on the gable.
    b.box((HALF + 0.01, 0.98, 0.78), (0.05, 0.36, 0.06), "sand", floor=True)
    bevelled(b, [(1.66, 0.34), (2.12, 0.34), (1.88, 0.76), (1.66, 0.98)], "x", HALF - 0.04, HALF + 0.045, "sand", 0.02, 0.018)
    b.box((HALF + 0.02, 0.24, 0.42), (0.06, 0.44, 0.26), "dark", floor=True)
    for z in (0.34, 0.42, 0.50):
        b.box((HALF + 0.045, 0.24, z), (0.05, 0.44, 0.03), "sand", floor=True)


def plates(b, damaged):
    """The slope: five plates in the owner's colour over a lip."""
    b.bone = "plates"
    for i, (x0, x1) in enumerate(PANELS):
        c0, c1 = x0 + 0.020, x1 - 0.020
        if damaged and i == 3:
            holed(b, lambda u, v, w: slope_at(u, v, 0.035 + w), [(c0, 0.17), (c1, 0.17), (c1, 0.99), (c0, 0.99)], [(c0 + 0.10, 0.34), (c0 + 0.24, 0.27), (c0 + 0.36, 0.36), (c1 - 0.10, 0.44),
                  (c1 - 0.17, 0.58), (c1 - 0.08, 0.76), (c0 + 0.38, 0.84), (c0 + 0.27, 0.72), (c0 + 0.13, 0.80), (c0 + 0.16, 0.56)], "team", 0.035, 0.24)
            continue
        with solid(b):
            b.loft([[slope_at(u, v, w) for u, v in ((c0 + d, 0.17 + d), (c1 - d, 0.17 + d), (c1 - d, 0.99), (c0 + d, 0.99))] for w, d in ((-0.02, 0), (0.022, 0), (0.040, 0.018))], "team")
        # A flat field with a rim, like a shutter.
        with solid(b):
            b.loft([[slope_at(u, v, w) for u, v in ((c0 + d, 0.34 + d), (c1 - d, 0.34 + d), (c1 - d, 0.80 - d), (c0 + d, 0.80 - d))] for w, d in ((0.03, 0.10), (0.052, 0.10), (0.060, 0.112))], "team")
    with solid(b):
        b.loft([[slope_at(x, v, w) for v, w in ((-0.03, -0.05), (-0.03, 0.050), (0.02, 0.065), (0.07, 0.055), (0.10, -0.02))] for x in (-1.665, 1.665)], "team")


def roof(b, damaged):
    b.bone = "roof"
    # Lip below the panes, the panes around the front and both ends, the roof plate on them.
    front = -0.35
    bevelled(b, [(front - 0.07, 1.035), (0.62, 1.035), (0.62, 1.115), (front - 0.03, 1.115)], "x", -1.86, 1.86, "sand", 0.02, 0.02)
    y1 = 0.52
    with solid(b):
        b.loft([[(-1.76 + d, front + 0.05 + d, z), (1.76 - d, front + 0.05 + d, z), (1.76 - d, y1, z), (-1.76 + d, y1, z)] for z, d in ((1.10, 0.0), (1.36, 0.05))], "window", "torn")
    b.box((0, front + 0.06, 1.23), (0.08, 0.10, 0.25), "sand")
    section = [(front, 1.345), (1.36, 1.46), (1.33, 1.58), TOP1, TOP0, (front + 0.03, 1.44)]
    if damaged:
        a = -0.10
        bevelled(b, section, "x", -1.84, a, "roof", 0.03, 0.03)
        # The right half: its end, the back edge and the front edge still stand around the hole.
        bevelled(b, section, "x", 1.70, 1.84, "roof", 0.03, 0.03)
        with solid(b):
            b.loft([[(x, y, z) for y, z in ((1.10, 1.46), (1.36, 1.46), (1.33, 1.58), TOP1, (1.10, roof_z(1.10)))] for x in (a, 1.72)], "roof")
        rng = random.Random(4)
        for x0, x1 in ((a, 0.34), (1.18, 1.72)):
            with solid(b):
                b.loft([[(x, y, z) for y, z in ((front, 1.345), (0.06, 1.38), (0.10, roof_z(0.10)), TOP0, (front + 0.03, 1.44))] for x in (x0, x1)], ["roof"], "torn")
        # The front edge between them is crushed.
        rows = []
        for i in range(8):
            u, sag = mix(0.33, 1.19, i / 7), rng.uniform(0.05, 0.15) * (0 < i < 7)
            rows.append([(u, front + 0.03, 1.345), (u, 0.0, 1.345), (u, -0.03, roof_z(-0.06) - 0.012), (u, -0.12, roof_z(-0.12) - 0.4 * sag), (u, front + 0.06 + sag, 1.42 - sag * 0.5)])
        with solid(b):
            b.loft(rows, "torn")
        hole = [(0.06, 0.28), (0.30, 0.10), (0.34, -0.06), (0.62, 0.10), (0.86, 0.0), (1.20, -0.06), (1.26, 0.14), (1.52, 0.18), (1.44, 0.34), (1.60, 0.62), (1.38, 0.74), (1.42, 0.96),
                (1.06, 0.88), (0.80, 1.02), (0.58, 0.84), (0.24, 0.94), (0.30, 0.62), (0.12, 0.52)]
        holed(b, lambda u, v, w: (u, v, roof_z(v) + w), [(a, TOP0[0]), (1.72, TOP0[0]), (1.72, 1.12), (a, 1.12)], hole, "roof", 0.06, 0.40)
        for p, q, w in (((0.05, 0.30, 1.42), (1.62, 0.44, 1.60), 0.065), ((0.52, 0.98, 1.60), (0.86, 0.02, 1.38), 0.055), ((1.05, 0.95, 1.62), (1.35, 0.10, 1.40), 0.05),
                        ((0.40, 0.10, 1.30), (0.74, 0.30, 1.86), 0.04)):
            b.beam(p, q, w, w, "steel")
        with b.at(loc=(0.95, 0.42, 1.44), rot=(14, -18, 24)):
            b.box((0, 0, 0), (0.44, 0.30, 0.04), "roof", floor=True)
    else:
        bevelled(b, section, "x", -1.84, 1.84, "roof", 0.03, 0.03)
    # Raised plates on the roof.
    from asset_lib import rect

    def raised(x, y, hx, hy, h, part, cut=0.0):
        k = (TOP1[1] - TOP0[1]) / (TOP1[0] - TOP0[0])
        rings = [[(px, py, roof_z(y) + (py - y) * k + dz) for px, py, _ in rect(x, y, 0, hx - d, hy - d, cut)] for dz, d in ((-0.01, 0), (h - 0.015, 0), (h, 0.015))]
        b.loft(rings, part, floor=False)

    raised(-1.36, 0.50, 0.36, 0.56, 0.05, "sand", 0.05)
    raised(-0.34, 0.42, 0.36, 0.34, 0.06, "steel", 0.05)
    raised(-0.42, 1.02, 0.30, 0.13, 0.05, "sand")
    if not damaged:
        raised(0.62, 0.62, 0.44, 0.46, 0.035, "roof")
        raised(1.44, 0.72, 0.26, 0.40, 0.05, "sand", 0.05)
        raised(0.62, 0.62, 0.16, 0.20, 0.085, "steel")
    # Box of the small dish, with its counterpart beside it.
    x, y, z = HEAD
    b.box((x + 0.24, y + 0.08, roof_z(y) + 0.20), (0.19, 0.24, 0.38), "sand", taper=0.025)
    b.box((x + 0.24, y + 0.08, roof_z(y) + 0.41), (0.12, 0.15, 0.06), "steel", taper=0.02)
    b.lathe((x, y, roof_z(y)), [(0.12, 0.03, "steel"), (0.10, 0.12, "steel"), (0.055, 0.14, "dark"), (0.055, z - roof_z(y) - 0.06, "dark"), (0, z - roof_z(y) - 0.06, "dark")], 10)


def pipes(b, damaged):
    b.bone = "pipes"
    b.loft([[(HALF - 0.05, y0, z), (1.95 - d, y0, z), (1.95 - d, y1, z), (HALF - 0.05, y1, z)] for z, y0, y1, d in ((0.0, 0.74, 2.02, 0.0), (0.20, 0.74, 2.02, 0.0), (0.27, 0.79, 1.94, 0.05))],
           "wall", floor=False)
    x, r = 1.845, 0.068
    for i, y in enumerate(PIPES):
        z = 1.34 - 0.06 * i
        whole = [(x, y, 0.24), (x, y, z - 0.16), (x - 0.02, y, z - 0.06), (x - 0.08, y, z), (HALF - 0.06, y, z + 0.015)]
        if damaged and i == 0:
            b.tube([(x, y, 0.24), (x, y, 0.62), (x + 0.03, y + 0.03, 0.70)], r, 8, "steel", cap=True)
            b.tube([(x + 0.01, y - 0.03, z - 0.24)] + whole[2:], r, 8, "steel", cap=True)
        elif damaged and i == 2:
            b.tube([(x, y, 0.24), (x + 0.02, y + 0.06, 0.52), (x + 0.03, y + 0.30, 0.80)], r, 8, "steel", cap=True)
            b.tube([(x + 0.05, 2.10, 0.08), (x + 0.04, 1.86, 0.36)], r, 8, "steel", cap=True)
        else:
            b.tube(whole, r, 8, "steel")
        b.lathe((x, y, 0.26), [(r + 0.035, 0.0, "dark"), (r + 0.030, 0.06, "dark"), (r, 0.065, "dark")], 8)


def masts(b, damaged):
    def pole(x, y, top, r=0.019, z=None, foot=True, lean=(0, 0)):
        z = (roof_z(y) if y < 1.25 else back_z(y)) - 0.02 if z is None else z
        dx, dy = lean
        b.tube([(x, y, z), (x + dx, y + dy, top)], [r, r * 0.6], 5, "mast", cap=True)
        if foot:
            b.lathe((x, y, z), [(0.050, 0.0, "steel"), (0.044, 0.09, "steel"), (0, 0.10, "steel")], 6)

    # The big one: thick below, two lamps.
    b.bone = "mast 0"
    x, y = BIG
    z = roof_z(y)
    b.lathe((x, y, z), [(0.085, 0.0, "steel"), (0.075, 0.10, "steel"), (0.042, 0.13, "mast"), (0.036, 0.92, "mast"), (0.046, 0.93, "steel"), (0.046, 0.97, "steel"), (0.020, 0.98, "mast"),
                        (0.014, 2.36, "mast"), (0, 2.37, "mast")], 6)
    for h, d in zip(MAST_LAMPS, (0.034, 0.030)):
        b.lathe((x, y, h), [(0.0, -0.075, "lamp"), (d, -0.055, "lamp"), (d, 0.055, "lamp"), (0.0, 0.080, "lamp")], 6)
    for k in range(3):
        a = math.radians(120 * k + 20)
        b.tube([(x + 0.22 * math.cos(a), y + 0.22 * math.sin(a), z), (x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), z + 0.62)], 0.009, 3, "mast")
    b.bone = "mast 1"
    pole(-1.50, 0.88, 2.72, lean=(0.16, 0.02) if damaged else (0, 0))
    pole(-1.18, 1.05, 3.18)
    for i, h in enumerate((3.10, 2.97, 2.84)):
        w = 0.10 + 0.02 * (i % 2)
        b.beam((-1.18 - w, 1.05, h), (-1.18 + w, 1.05, h), 0.016, 0.016, "mast")
    b.bone = "mast 2"
    pole(0.10, 1.12, 3.05)
    pole(0.26, 1.22, 2.95)
    b.beam((0.10, 1.12, 2.20), (0.40, 1.30, 2.20), 0.022, 0.022, "mast")
    b.box((0.26, 1.21, 2.18), (0.13, 0.13, 0.12), "wall", floor=True, taper=0.015)
    b.tube([(0.40, 1.30, 2.18), (0.40, 1.30, 2.62)], 0.012, 4, "mast", cap=True)
    b.bone = "mast 3"
    if damaged:
        pole(1.58, 1.18, 2.84)
        b.tube([(1.44, 0.98, roof_z(0.98) - 0.02), (1.45, 0.97, 1.92), (1.60, 0.78, 2.02)], [0.019, 0.016, 0.010], 5, "mast", cap=True)
    else:
        pole(1.44, 0.98, 2.98)
        pole(1.58, 1.18, 2.84)
        pole(1.50, 0.06, 2.62)


def rubble(b):
    b.bone = "deck"
    for x, y, z, s, yaw, part in ((0.55, -0.74, DECK, 0.13, 20, "team"), (0.84, -0.62, DECK, 0.09, 60, "roof"), (0.10, -0.62, DECK, 0.08, 35, "torn"), (-0.40, -2.28, DECK, 0.09, 15, "team"),
                                  (-0.58, -2.36, DECK, 0.06, 70, "team")):
        b.box((x, y, z + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)
    b.bone = "pad"
    for x, y, s, yaw, part in ((1.92, 0.42, 0.11, 25, "wall"), (1.90, 2.30, 0.12, 60, "steel"), (1.86, 0.10, 0.07, 10, "roof"), (-0.55, -2.72, 0.09, 40, "team"), (1.93, -0.25, 0.08, 75, "wall")):
        b.box((x, y, 0.045 + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)


def head(b):
    """Small dish that swings on its box."""
    x, y, z = HEAD
    b.bone = "head"
    b.box((x, y, z - 0.02), (0.13, 0.13, 0.15), "steel", floor=True, taper=0.015)
    with b.at(loc=(x, y, z + 0.03), rot=(62, 0, 0)):
        b.lathe((0, 0, 0), [(0.0, 0.045, "steel"), (0.07, 0.05, "steel"), (0.19, 0.09, "bowl"), (0.262, 0.165, "bowl"), (0.268, 0.185, "steel"), (0.245, 0.185, "bowl"), (0.175, 0.118, "bowl"),
                            (0.05, 0.082, "bowl"), (0, 0.08, "bowl")], 16)
        b.tube([(0, 0, 0.08), (0, 0, 0.23)], [0.014, 0.010], 5, "dark")
        b.lathe((0, 0, 0.23), [(0.0, -0.02, "dark"), (0.034, 0.0, "dark"), (0.0, 0.035, "dark")], 6)


def flames(b):
    """Two bright tongues that run down the red tube, one after the other."""
    x, y, z0, z1 = TUBE
    for i in range(2):
        b.bone = f"flame {i}"
        with solid(b):
            b.loft([[(x + 0.006 + r * math.cos(a), y + r * math.sin(a), z) for a in (math.tau * k / 6 for k in range(6))]
                    for z, r in ((z0, 0.031), (z0 + 0.17, 0.034), (z0 + 0.24, 0.031))], "flame")


def shape(b, variant):
    if variant == "dish":
        head(b)
        return
    if variant == "tube":
        flames(b)
        return
    damaged = variant == "damaged"
    b.bone = "pad"
    pad = [(-1.72, -2.88), (1.72, -2.88), (1.98, -2.62), (1.98, 2.55), (1.72, 2.84), (-1.72, 2.84), (-1.92, 2.64), (-1.98, -2.62)]
    b.loft([[(x * k, y * k, z) for x, y in pad] for k, z in ((1.0, 0.0), (1.0, 0.030), (0.988, 0.045))], "pad", floor=False)
    deck(b, damaged)
    mounts(b, damaged)
    hall(b, damaged)
    plates(b, damaged)
    roof(b, damaged)
    pipes(b, damaged)
    masts(b, damaged)
    if damaged:
        rubble(b)
    prune(b, ("pad",))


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

    def spread(f):
        s = mix(0.35, 1, ramp(f, 1, 4.2))
        return (0, 0, 0), 0, (s, s, 1)

    def plates_(f):
        if f < 7:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, mix(0.1, 1, ramp(f, 7, 9, "smooth")), mix(0.1, 1, ramp(f, 7, 9, "smooth")))

    ground = (0, 0, 0.03)
    table = {"pad": Bone((0, 0, 0), disc(0.6, 3.6)), "deck": Bone((0, 0, 0), spread), "hall": Bone(ground, grow(4.6, 8)), "roof": Bone((0, 0, 0), late(1.12, 4.4, 8)),
             "plates": Bone((0, SLOPE[1][0], SLOPE[1][1]), plates_), "pipes": Bone((0, 0, 0), late(1.3, 14.5, 16.6)),
             "mast 0": Bone((0, 0, 0), late(2.35, 10.5, 15.5)), "mast 1": Bone((0, 0, 0), late(1.6, 10.8, 14.5)), "mast 2": Bone((0, 0, 0), late(1.5, 12, 15.5)),
             "mast 3": Bone((0, 0, 0), late(1.4, 11, 14.5))}
    for i in range(2):
        for k, start in ((0, 6.6), (1, 9.0), (3, 9.0), (2, 10.8)):
            table[f"rim {i}{k}"] = Bone((0, 0, 0), late(0.26, start, start + 2.0))
        table[f"lid {i}"] = Bone((0, 0, 0), late(0.22, 12.2, 13.6))
    return 17, table


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, text_mask

    p, n = t.p, t.n
    x, y, z = p.T
    if variant == "tube":
        s = t["flame"]
        v = step(0.0, 1.0, (z - TUBE[2]) / 0.24)
        t.col[:] = mix(rgb(255, 170, 20), rgb(255, 250, 215), v)
        t.glow[:] = mix(rgb(255, 120, 0), rgb(255, 235, 170), v)
        return
    metal(t, t["steel"], rgb(122, 125, 134), 1.0, 0.48, 0.6)
    metal(t, t["dark"], rgb(48, 48, 52), 0.8, 0.6, 0.5)
    if variant == "dish":
        metal(t, t["bowl"], rgb(120, 124, 132), 0.8, 0.5, 0.4)
        return
    # Bare during the buildup.
    s = t["pad"] & (z > 0.03)
    t.ao[s] = np.maximum(t.ao[s], 0.85)
    near = np.min([np.hypot(x - a, y - c) for a, c, _ in MOUNTS], axis=0)
    s = t["deck"] & (z > DECK - 0.02) & (near < RIM_R + 0.1)
    t.ao[s] = np.maximum(t.ao[s], 0.8)

    plaster(t, t["wall"], ((112, 84, 40), (156, 120, 60)), 1.0, 0.9, 0.8)
    plaster(t, t["roof"], ((134, 102, 48), (178, 140, 74)), 1.0, 0.3, 0.7)
    plaster(t, t["sand"], ((156, 128, 76), (196, 166, 106)), 1.1, 0.6, 0.8)
    concrete(t, t["pad"], 0.8)
    metal(t, t["deck"], rgb(112, 113, 117), 0.8, 0.65, 0.35)
    metal(t, t["mast"], rgb(74, 76, 92), 0.6, 0.5, 0.6)
    # The pipes are the lightest metal of the building, their side lies in the shade.
    s = t["steel"] & (x > 1.72) & (z > 0.31) & (z < 1.45) & (y > 0.74) & (y < 2.2)
    metal(t, s, rgb(196, 198, 204), 0.8, 0.45, 0.25)
    t.ao[s] = 0.35 + 0.65 * t.ao[s]
    coat(t, t["team"], 0.88)
    torn(t, t["torn"])
    # Lids of the mounts.
    s = t["lid"]
    keep = t.p
    for cx, cy, _ in MOUNTS:
        t.p = keep - np.array((cx, cy, 0), np.float32)
        lid(t, s & (np.hypot(x - cx, y - cy) < 0.7), 0.27, 0.050)
        r = np.hypot(t.p[s, 0], t.p[s, 1])
        grooves(t, s, step(0.012, 0.005, np.abs(r - 0.40)), 0.45, 0.004)
        grooves(t, s, step(0.012, 0.005, np.abs(r - 0.10)), 0.40, 0.004)
    t.p = keep
    # Deck: pressed lines around the mounts, one plate outline each, the striped edge at the front.
    s = t["deck"] & (n[:, 2] > 0.9)
    for w, h in ((0.34, 0.60), (0.44, 0.70)):
        d = np.maximum(np.maximum(np.abs(x[s]) - w, np.abs(y[s] + 1.62) - h), (np.abs(x[s]) + np.abs(y[s] + 1.62) - (w + h - 0.22)) * 0.7071)
        grooves(t, s, step(0.013, 0.006, np.abs(d)) * (near[s] > RIM_R + 0.07), 0.45, 0.004)
    t.col[s] = mix(t.col[s], rgb(128, 104, 66), 0.30 * step(0.52, 0.74, noise(p[s], 2.2, 4, 51)))
    front = t["deck"] & (n[:, 1] < -0.8) & (z > 0.20) & (np.abs(x) < 1.00)
    bar_ = step(0.44, 0.56, np.abs(((x[front] + z[front]) / 0.21) % 1 - 0.5) * 2)
    worn = step(0.26, 0.42, noise(p[front], 9, 3, 71))
    t.col[front] = mix(t.col[front], mix(rgb(34, 32, 30), rgb(204, 152, 44), bar_), 0.35 + 0.58 * worn)
    t.metal[front] = 0.1
    s = t["steel"] & (np.abs(x) < 0.17) & (np.abs(y + 1.62) < 0.39) & (z > DECK + 0.05)
    grooves(t, s, line(y[s], 0.075, 0.030), 0.72, 0.006)
    # Panes of the visor.
    s = t["window"]
    t.col[s], t.rough[s], t.metal[s] = rgb(62, 82, 148), 0.18, 0.2
    along = np.where(np.abs(n[s, 1]) > 0.6, x[s], y[s] + 0.45 + 0.29)
    post = np.maximum(line(along, 0.29, 0.034), np.maximum(step(1.150, 1.140, z[s]), step(1.318, 1.328, z[s])))
    sheen = 0.75 + 0.5 * noise(p[s], (2.4, 2.4, 9), 3, 6)
    lit = np.random.default_rng(6).uniform(0.55, 1.0, 64)[np.floor(along / 0.29 + 0.5).astype(int) % 64] * sheen
    t.glow[s] = rgb(34, 52, 128) * (lit * (1 - post))[:, None]
    t.col[s] = mix(t.col[s] * lit[:, None], rgb(74, 62, 40), post)
    t.rough[s] = mix(t.rough[s], 0.7, post)
    # Roof: long plates of their own shade; one carries the number.
    s = t["roof"] & (n[:, 2] > 0.9)
    for cx, cy, hx, hy, k in ((0.38, 0.03, 0.26, 0.11, 0.90), (0.98, 0.04, 0.28, 0.12, 1.10), (0.10, 0.86, 0.10, 0.20, 1.12),
                              (-0.82, 0.72, 0.13, 0.32, 0.90), (1.45, 0.14, 0.14, 0.12, 0.92)):
        d = np.maximum(np.abs(x[s] - cx) - hx, np.abs(y[s] - cy) - hy)
        t.col[s] *= np.where(d < 0, k, 1)[:, None]
        grooves(t, s, step(0.012, 0.005, np.abs(d)), 0.5, 0.003)
    s = t["sand"] & (n[:, 2] > 0.9) & (np.abs(x + 1.36) < 0.4) & (z > 1.6)
    u, v = (x[s] + 1.36), (y[s] - 0.42)
    mark = stamp(text_mask("02"), 0.5 + u / 0.46, 0.5 + v / 0.40)
    t.col[s] = mix(t.col[s], rgb(44, 38, 28), 0.82 * mark * (0.55 + 0.45 * step(0.25, 0.45, noise(p[s], 16, 3, 16))))
    # Gable: closed plates of their own shade beside the pillar and the pipes.
    s = t["wall"] & (n[:, 0] > 0.95) & (np.abs(x - HALF) < 0.02)
    for cy, cz, hy, hz, k in ((0.24, 0.80, 0.19, 0.20, 1.14), (0.98, 1.14, 0.17, 0.24, 1.12), (0.98, 0.50, 0.17, 0.20, 0.88), (1.42, 0.66, 0.16, 0.30, 1.10), (1.40, 1.16, 0.12, 0.13, 0.9)):
        d = np.maximum(np.abs(y[s] - cy) - hy, np.abs(z[s] - cz) - hz)
        t.col[s] *= np.where(d < 0, k, 1)[:, None]
        grooves(t, s, step(0.012, 0.005, np.abs(d)), 0.5, 0.003)
    # Slope at the back: broad plates.
    s = t["wall"] & (n[:, 1] > 0.5)
    grooves(t, s, line(x[s] + 0.43, 0.86, 0.016), 0.5, 0.003)
    # Light tube, lamps on the mast.
    s = t["red"]
    t.col[s], t.glow[s], t.rough[s] = rgb(200, 24, 12), rgb(205, 14, 4), 0.35
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(206, 210, 224), rgb(74, 76, 96), 0.25
    dirt(t, t["wall deck steel team sand"], 0.24, 0.45)
    if variant == "damaged":
        wounds(t, t["wall roof deck pad team sand lid"], ((0.85, 0.42, 1.55, 0.80), (0.66, -0.15, 0.80, 0.34, 0.85), (1.75, 1.20, 0.80, 0.45, 0.7), (-0.80, -2.30, 0.58, 0.32, 0.7),
                                                               (1.60, -1.90, 0.55, 0.26, 0.5)), 0.8)
        s = t["window"]
        dead = step(0.0, 0.35, x[s] + 0.3 * (noise(p[s], 5, 3, 7) - 0.5))
        t.glow[s] *= (1 - dead)[:, None]
        t.col[s] *= (1 - 0.6 * dead)[:, None]
