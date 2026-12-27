"""Nod Helipad (NAHPAD), 2x2 cells: a round dark landing deck in a ring of the owner's colour, a pale skirt that runs out
towards the player, the control tower at the back with its dish, two round tanks and a footbridge.

Places and lamps come from the sprite, the forms from Rewire's version. The footbridge starts on the ground beside the
tanks with a few steps, runs along the edge of the deck as one plain plate (its grating is painted) and ends on the terrace
of the tower, in front of the door of its upper floor. The base of the tower runs out to the right in a smooth slope.
The deck lies 10 cm above the ground, lower than drawn, so that an aircraft that rests on the ground hardly sinks in."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp
from nod_hand_of_nod import rubble, soot, torn, wound
from nod_missile_silo import concrete, grimy
from nod_war_factory import bar, panel

NAME = "nod_helipad"
FOLDER, ART = "structures/nod", "structures/nod/nod_helipad_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
PARTS = ["deck", "drum", "team", "skirt", "slope", "block", "roof", "glass", "steel", "dark", "dish", "bowl", "walk", "rail", "rust", "band", "pipe", "light", "terrace", "torn"]
BEVEL = 0.010
# 46 frames at 900 / 350 ticks: five rows of lamps run from the ends of the cross to its middle.
CHASE = {"seconds": 7.9, "steps": 46, "row_delay": 8}

RADIUS, OUTER = 1.105, 1.200
DECK, RIM = 0.10, 0.175
LAMPS = (0.90, 0.75, 0.595, 0.44, 0.28)
TANKS = ((-0.90, -1.12), (-0.37, -1.39))
FLOOR = 0.27  # upper floor of the tower, height of the terrace and of the footbridge
TOWER, ANNEX = (-0.58, 1.65), (0.03, 1.53)
TERRACE = [(-1.45, 1.10), (-0.64, 1.10), (-0.34, 1.27), (-0.14, 1.32), (-0.14, 1.95), (-1.45, 1.95)]
# Slope beside the tower: its upper edge at the annex and its foot on the ground.
SLOPE_TOP = [(0.27, 1.33), (0.285, 1.33), (0.30, 1.33), (0.32, 1.34), (0.32, 1.37), (0.32, 1.42), (0.32, 1.50), (0.32, 1.60), (0.32, 1.70), (0.32, 1.80), (0.32, 1.84)]
SLOPE_FOOT = [(0.28, 1.22), (0.50, 1.12), (0.76, 0.97), (0.96, 0.80), (1.15, 0.77), (1.31, 0.86), (1.38, 1.03), (1.33, 1.23), (1.17, 1.44), (0.88, 1.67), (0.52, 1.85)]
BRIDGE = (-1.275, 0.145)  # middle and half width
START, RAMP, END = -1.17, -0.72, 1.10  # foot of the ramp, its upper end, edge of the terrace
WOUNDS = (((-0.24, 1.38, 0.62), 0.21), ((0.26, 1.25, 0.30), 0.20), ((1.52, -0.88, 0.08), 0.22))
SKIRT = ((-74, -63, -50, -37, -21, -10, 5, 20, 31, 38), (1.21, 1.43, 1.73, 1.94, 1.97, 1.87, 1.65, 1.40, 1.24, 1.19))


def skirt_edge(a):
    """How far the skirt reaches at the angle a (degrees)."""
    return float(np.interp(a, *SKIRT))


def landing(b):
    b.bone = "deck"
    b.lathe((0, 0, 0), [(OUTER - 0.027, 0.0, "drum"), (OUTER - 0.037, 0.10, "drum"), (OUTER - 0.017, 0.105, "drum"), (OUTER - 0.017, RIM - 0.015, "drum"), (RADIUS + 0.005, RIM - 0.015, "drum"), (RADIUS, DECK, "deck"), (0.55, DECK, "deck"), (0.0, DECK, "deck")], 48)
    b.bone = "ring"
    b.lathe((0, 0, 0), [(OUTER, RIM - 0.075, "team"), (OUTER, RIM + 0.004, "team"), (OUTER - 0.025, RIM + 0.022, "team"), (RADIUS + 0.024, RIM + 0.022, "team"), (RADIUS + 0.008, RIM, "team"), (RADIUS + 0.008, RIM - 0.05, "team")], 48)
    # Small dark lugs round the drum, where neither skirt nor block hides it.
    b.bone = "deck"
    for a in range(112, 262, 15):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        b.box(((OUTER - 0.007) * c, (OUTER - 0.007) * s, 0.055), (0.07, 0.11, 0.11), "dark", yaw=a, taper=0.012)


def skirt(b):
    b.bone = "skirt"
    angles = np.linspace(-74, 38, 29)
    rows = []
    for share, z in ((1.0, 0.0), (1.0, 0.022), (0.94, 0.045), (0.45, 0.106), (0.0, 0.155)):
        rows.append([b.bm.verts.new((mix(OUTER - 0.03, skirt_edge(a), share) * math.cos(math.radians(a)), mix(OUTER - 0.03, skirt_edge(a), share) * math.sin(math.radians(a)), z)) for a in angles])
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(len(angles) - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), "skirt")
            if k in (0, 1):
                b._seam(hi[i], hi[i + 1])


def plinth(z, grow=0.0):
    """Outline of the terrace; grow pushes it outwards."""
    c = np.array((-0.75, 1.55))
    out = []
    for p in TERRACE:
        d = np.array(p) - c
        out.append((p[0] + grow * np.sign(d[0]), p[1] + grow * np.sign(d[1]) * (abs(d[1]) > 0.2), z))
    return out


def tower(b, damaged):
    from asset_lib import rect

    b.bone = "block"
    # Terrace: the ground floor of the tower, wide enough for the footbridge to land on it.
    b.loft([plinth(0.0, 0.03), plinth(0.05, 0.03), plinth(0.06), plinth(FLOOR - 0.05), plinth(FLOOR - 0.045, 0.025), plinth(FLOOR, 0.025)], ["block", "block", "block", "steel", "steel"], top="terrace", floor=False)
    for x in (-1.20, -0.86):
        panel(b, [(x - 0.13, 1.10, 0.075), (x + 0.13, 1.10, 0.075), (x + 0.13, 1.10, 0.20), (x - 0.13, 1.10, 0.20)], 0.018, "steel" if x < -1 else "dark", 0.012)
    # Upper floor, brow over the band of windows, roof in two steps.
    x, y = TOWER
    h, d = 0.36, 0.28
    b.loft([rect(x, y, FLOOR - 0.01, h, d, 0.06), rect(x, y, 0.52, h - 0.015, d - 0.015, 0.06), rect(x, y - 0.01, 0.565, h + 0.045, d + 0.045, 0.075), rect(x, y - 0.01, 0.745, h + 0.045, d + 0.045, 0.075),
            rect(x, y - 0.01, 0.785, h + 0.005, d + 0.005, 0.075)], "block", top="roof", floor=False)
    b.loft([rect(x - 0.03, y + 0.01, 0.78, 0.29, 0.21, 0.05), rect(x - 0.03, y + 0.01, 0.825, 0.28, 0.20, 0.05), rect(x - 0.03, y + 0.01, 0.84, 0.26, 0.18, 0.05)], "block", top="roof", floor=False)
    f, g = y - 0.01 - d - 0.045, x + h + 0.045
    b.box((x, f - 0.002, 0.665), (0.54, 0.020, 0.075), "glass", floor=True)
    b.box((x, f - 0.016, 0.717), (0.60, 0.06, 0.026), "steel", floor=True)
    b.box((x, f - 0.010, 0.612), (0.58, 0.04, 0.022), "steel", floor=True)
    b.box((g + 0.002, y - 0.01, 0.665), (0.020, 0.38, 0.075), "glass", floor=True)
    b.box((g + 0.016, y - 0.01, 0.717), (0.06, 0.44, 0.026), "steel", floor=True)
    b.box((g + 0.010, y - 0.01, 0.612), (0.04, 0.42, 0.022), "steel", floor=True)
    for u in (-0.09, 0.09):
        b.box((x + u, f - 0.008, 0.665), (0.022, 0.03, 0.09), "block")
    # The door the footbridge leads to: frame, dark leaf, lamp above.
    u, w = -0.76, 0.095
    b.box((u, y - d - 0.004, FLOOR + 0.105), (2 * w + 0.07, 0.07, 0.25), "steel", floor=True, taper=0.008)
    b.box((u, y - d - 0.040, FLOOR + 0.095), (2 * w, 0.012, 0.19), "dark", floor=True)
    b.box((u, y - d - 0.046, FLOOR + 0.207), (0.13, 0.014, 0.022), "light", floor=True)
    b.box((-0.42, y - d - 0.004, FLOOR + 0.12), (0.22, 0.05, 0.12), "dark", floor=True, taper=0.008)
    # Annex with a sloping roof on a foot of its own.
    x, y = ANNEX
    b.prism([(x - 0.33, y - 0.29, 0.0), (x + 0.37, y - 0.29, 0.0), (x + 0.37, y + 0.32, 0.0), (x - 0.33, y + 0.32, 0.0)], [(x - 0.33, y - 0.27, 0.13), (x + 0.35, y - 0.27, 0.13), (x + 0.35, y + 0.32, 0.13), (x - 0.33, y + 0.32, 0.13)], "block")
    b.prism([(x - 0.33, y - 0.25, 0.13), (x + 0.33, y - 0.25, 0.13), (x + 0.33, y + 0.30, 0.13), (x - 0.33, y + 0.30, 0.13)], [(x - 0.33, y - 0.22, 0.37), (x + 0.30, y - 0.22, 0.37), (x + 0.30, y + 0.28, 0.48), (x - 0.33, y + 0.28, 0.48)], "block", top_part="roof")
    panel(b, [(x - 0.22, y - 0.15, 0.385), (x + 0.24, y - 0.15, 0.385), (x + 0.24, y + 0.21, 0.464), (x - 0.22, y + 0.21, 0.464)], 0.035, "steel")
    for k in range(3):
        b.box((x - 0.14 + 0.15 * k, y - 0.245, 0.24), (0.10, 0.05, 0.13), "dark", floor=True, taper=0.006)
    b.box((x + 0.325, y + 0.02, 0.24), (0.05, 0.34, 0.15), "steel", floor=True, taper=0.006)
    # The base runs out to the right in a smooth slope, along the edge of the deck.
    b.bone = "slope"
    rows = []
    for share, z in ((1.0, 0.0), (1.0, 0.025), (0.95, 0.060), (0.74, 0.150), (0.48, 0.245), (0.22, 0.315), (0.0, 0.350)):
        rows.append([b.bm.verts.new((mix(p[0], q[0], share), mix(p[1], q[1], share), z)) for p, q in zip(SLOPE_TOP, SLOPE_FOOT)])
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(len(SLOPE_TOP) - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), "slope")
    for i, column in ((0, rows), (-1, rows[::-1])):
        b.face([b.bm.verts.new((*SLOPE_TOP[i], 0.0))] + [row[i] for row in column], "slope")
    # Masts: a thick lower part, a thin rod.
    b.bone = "masts"
    x, y = -0.29, 1.80
    if damaged:
        b.tube([(x, y, 0.76), (x, y, 0.98)], 0.024, 6, "dark", cap=True)
        b.tube([(x + 0.005, y - 0.01, 0.97), (x + 0.13, y - 0.12, 1.19)], [0.022, 0.012], 6, "dark", cap=True)
    else:
        b.tube([(x, y, 0.76), (x, y, 1.03), (x, y, 1.035), (x, y, 1.53)], [0.032, 0.030, 0.023, 0.021], 6, "dark", cap=True)
        b.box((x, y, 1.30), (0.11, 0.05, 0.05), "steel", floor=True, taper=0.008)
        b.tube([(0.26, 1.43, 0.36), (0.26, 1.43, 0.56), (0.26, 1.43, 0.565), (0.26, 1.43, 0.82)], [0.026, 0.025, 0.018, 0.016], 6, "dark", cap=True)


def dish(b, damaged):
    b.bone = "dish"
    x, y = TOWER[0] + 0.08, TOWER[1] + 0.02
    b.lathe((x, y, 0), [(0.115, 0.82, "steel"), (0.110, 0.870, "steel"), (0.055, 0.88, "steel"), (0.050, 0.945, "steel"), (0.0, 0.95, "steel")], 10)
    # A deep bowl that looks at the player's lower left and up.
    lean, turn = (58, -78) if not damaged else (96, -52)
    with b.at(loc=(x, y, 1.05 if not damaged else 0.96), rot=(0, lean, turn)):
        b.lathe((0, 0, 0), [(0.0, -0.105, "dish"), (0.07, -0.10, "dish"), (0.135, -0.055, "dish"), (0.175, 0.025, "dish"), (0.185, 0.045, "dish"), (0.165, 0.050, "bowl"), (0.120, -0.015, "bowl"), (0.060, -0.045, "bowl"), (0.0, -0.050, "bowl")], 16)
        if not damaged:
            b.tube([(0, 0, -0.05), (0, 0, 0.09)], [0.020, 0.014], 6, "steel", cap=True)
            b.lathe((0, 0, 0.09), [(0.030, 0.0, "steel"), (0.030, 0.03, "steel"), (0.0, 0.04, "steel")], 8)


def gangway(b, damaged):
    """Footbridge: one plate between two stringers with plain handrails, on crooked posts, from the ground to the terrace."""
    b.bone = "walk"
    x, w = BRIDGE
    z, top = FLOOR - 0.012, FLOOR + 0.135
    # What is gone in the damaged one: a piece in the middle sags to the ground.
    gone = (-0.02, 0.50)
    for y0, y1 in ((RAMP, gone[0]), (gone[1], END)) if damaged else ((RAMP, END),):
        far = y1 + (0.03 if y1 == END else 0)
        b.box((x, (y0 + y1) / 2, z), (2 * w + 0.01, y1 - y0, 0.030), "walk", floor=True)
        n = max(1, round((y1 - y0) / 0.45))
        for s in (-1, 1):
            e = x + s * (w + 0.018)
            bar(b, (e, y0, z - 0.012), (e, far, z - 0.012), 0.036, 0.085, "rail")
            bar(b, (e, y0, top), (e, far, top), 0.026, 0.026, "rail")
            for k in range(n + 1):
                y = mix(y0 + 0.02, y1 - 0.02, k / n)
                b.box((e, y, (z + top) / 2), (0.024, 0.024, top - z), "rail")
    if damaged:
        bar(b, (x, gone[0] - 0.03, z - 0.01), (x + 0.03, gone[1] - 0.06, 0.035), 2 * w, 0.028, "walk")
        for s in (-1, 1):
            bar(b, (x + s * (w + 0.018), gone[0] - 0.02, z - 0.012), (x + s * w + 0.03, gone[1] - 0.05, 0.035), 0.036, 0.06, "rail")
        bar(b, (x - w - 0.018, gone[0], top), (x - w - 0.06, gone[0] + 0.24, z + 0.02), 0.026, 0.026, "rust")
    # Ramp with treads.
    for s in (-1, 1):
        e = x + s * (w + 0.018)
        bar(b, (e, START, 0.030), (e, RAMP + 0.01, z - 0.012), 0.036, 0.07, "rail")
        bar(b, (e, START + 0.03, 0.155), (e, RAMP, top), 0.026, 0.026, "rail")
        b.box((e, START + 0.04, 0.085), (0.026, 0.026, 0.16), "rail")
    for k in range(6):
        t = (k + 0.5) / 6
        b.box((x, mix(START, RAMP, t), mix(0.03, z, t)), (2 * w + 0.01, 0.055, 0.022), "walk")
    # Posts under the outer stringer that reach under the middle; the deck's rim leaves no room on the other side.
    for y in (-0.66, -0.16, 0.56, 1.00):
        e = x - w - 0.02
        b.box((e, y, 0.10), (0.05, 0.05, 0.20), "rail")
        bar(b, (e, y, 0.10), (x + w * 0.4, y, z - 0.03), 0.040, 0.045, "rail")
    for y in (-0.70, 1.00):
        b.box((x + w + 0.018, y, 0.12), (0.040, 0.040, 0.24), "rail")
    # The rails go on along the terrace; its open side in front of the door is only one step wide.
    b.bone = "block"
    e = x - w - 0.018
    for y in (1.14, 1.50, 1.90):
        b.box((e, y, FLOOR + 0.065), (0.024, 0.024, 0.14), "rail")
    bar(b, (e, 1.12, top), (e, 1.92, top), 0.026, 0.026, "rail")
    bar(b, (e, 1.12, FLOOR + 0.07), (e, 1.92, FLOOR + 0.07), 0.018, 0.018, "rail")
    line = [(x + w + 0.018, 1.125), (-0.66, 1.125), (-0.36, 1.29)]
    for p in line:
        b.box((*p, FLOOR + 0.065), (0.024, 0.024, 0.14), "rail")
    for p, q in zip(line, line[1:]):
        for h in (top, FLOOR + 0.07):
            bar(b, (*p, h), (*q, h), 0.024, 0.022, "rail")


def tanks(b):
    for i, (x, y) in enumerate(TANKS):
        b.bone = f"tank {i}"
        r = 0.215
        prof = [(0.15, 0.0, "dark"), (0.17, 0.055, "dark")]
        for a in (-58, -36, -12):
            prof.append((r * math.cos(math.radians(a)), 0.24 + r * math.sin(math.radians(a)), "team"))
        prof[-1] = (prof[-1][0], prof[-1][1], "team")
        prof += [(r, 0.222, "band"), (r + 0.014, 0.226, "band"), (r + 0.014, 0.264, "band"), (r, 0.268, "team")]
        for a in (26, 48, 68):
            prof.append((r * math.cos(math.radians(a)), 0.24 + r * math.sin(math.radians(a)), "team" if a < 60 else "band"))
        prof += [(0.050, 0.462, "band"), (0.0, 0.468, "band")]
        b.lathe((x, y, 0), prof, 16)
    b.bone = "ducts"
    # Three ribbed ducts out of the drum.
    for a in (-91, -83.5, -76):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(1.14, 0.13), (1.25, 0.215), (1.35, 0.205), (1.435, 0.12), (1.46, 0.0)]
        b.tube([(q * c, q * s, z) for q, z in pts], 0.058, 10, "pipe")
        for q, z, dr, dz in ((1.25, 0.215, 0.03, 0.01), (1.35, 0.205, 0.025, -0.018), (1.435, 0.12, 0.010, -0.03)):
            b.tube([((q - dr) * c, (q - dr) * s, z - dz), ((q + dr) * c, (q + dr) * s, z + dz)], 0.070, 10, "drum", cap=True)


def shape(b, variant):
    damaged = variant == "damaged"
    landing(b)
    skirt(b)
    tower(b, damaged)
    dish(b, damaged)
    gangway(b, damaged)
    tanks(b)
    if damaged:
        for (at, r), parts, away, bone in zip(WOUNDS, (("block", "steel"), ("block", "steel", "roof"), ("skirt",)), ((-0.6, 0.8, -0.15), (0, 1, -0.35), (-0.3, 0.2, -1)), ("block", "block", "skirt")):
            b.bone = bone
            wound(b, at, r, 0.12 if bone == "block" else 0.05, parts, seed=5, away=away, cuts=2)
        b.bone = "skirt"
        rubble(b, ((1.72, -1.12, 0.13, "skirt"), (1.30, -1.62, 0.09, "steel"), (0.72, 1.30, 0.12, "block"), (0.95, 1.60, 0.09, "steel"), (1.55, 0.92, 0.11, "block"), (0.62, -1.50, 0.10, "skirt"), (-1.02, 0.72, 0.09, "rail")))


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
    x, y = TOWER
    table = {"deck": Bone((0, 0, 0), lambda f: ((0, 0, -0.17 * (1 - ramp(f, 3, 5.5))), 0, (mix(0.15, 1, ramp(f, 0.2, 3)),) * 2 + (1,))),
             "ring": Bone((0, 0, 0), lambda f: ((0, 0, -30.0 if f < 6 else -0.10 * (1 - ramp(f, 15, 18.5))), 0, (mix(0.965, 1, ramp(f, 15, 16)),) * 2 + (1,))),
             "skirt": Bone((0, 0, 0), lambda f: ((0, 0, -30.0 if f < 7 else -0.05 * (1 - ramp(f, 7, 10))), 0, (mix(0.62, 1, ramp(f, 7, 10)),) * 2 + (1,))),
             "block": Bone((x, y, 0), late(0.90, 9.5, 14)), "slope": Bone((0, 0, 0), late(0.38, 9.5, 13)), "masts": Bone((x, y, 0), late(1.50, 11, 15.5)),
             "dish": Bone((x, y, 0.85), lambda f: ((0, 0, -30.0 if f < 14.5 else -0.45 * (1 - ramp(f, 14.5, 18))), 0, (1, 1, 1))),
             "walk": Bone((BRIDGE[0], START, 0), lambda f: ((0, 0, -30.0 if f < 11 else -0.44 * (1 - ramp(f, 11, 14))), 0, (1, mix(0.20, 1, ramp(f, 12, 18)), 1))),
             "ducts": Bone((0.1, -1.4, 0), late(0.32, 11, 13.5))}
    for i, (x, y) in enumerate(TANKS):
        table[f"tank {i}"] = Bone((x, y, 0), lambda f, i=i: ((0, 0, -30.0 if f < 11 else -0.30 * (1 - ramp(f, 11, 15.5 + i * 0.5))), 0, (mix(0.45, 1, ramp(f, 11, 16 + i * 0.5)),) * 3))
    return 20, table


# ---- paint ---------------------------------------------------------------------------------------------------

def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    r = np.hypot(x, y)

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    # Landing deck: dark, wiped by rotor wash, with a white cross and the lamps on it.
    s = t["deck"] & (z < DECK + 0.02)
    q = p[s]
    c = mix(rgb(50, 50, 51), rgb(80, 80, 81), noise(q, 1.7, 5, 41))
    c = mix(c, rgb(66, 64, 40), 0.55 * step(0.58, 0.76, noise(q, 1.9, 4, 42)))
    c = mix(c, rgb(34, 33, 33), 0.50 * step(0.58, 0.74, noise(q, 2.6, 4, 43)))
    t.col[s] = c * (0.88 + 0.24 * noise(q, 34, 3, 44))[:, None]
    t.rough[s], t.ao[s] = 0.85, 1.0
    a, c_ = np.maximum(np.abs(q[:, 0]), np.abs(q[:, 1])), np.minimum(np.abs(q[:, 0]), np.abs(q[:, 1]))
    worn = 0.45 + 0.55 * step(0.34, 0.48, noise(q, 9, 4, 45))
    arm = step(0.024, 0.017, c_) * (a > 0.24) * (a < 0.95)
    t.col[s] = mix(t.col[s], rgb(172, 174, 172), 0.80 * arm * worn)
    groove(s, step(0.012, 0.006, np.abs(r[s] - 1.03)), 0.45)
    for d in LAMPS:
        far = np.hypot(a - d, c_)
        bed, lens = step(0.054, 0.048, far), step(0.036, 0.030, far)
        t.col[s] = mix(mix(t.col[s], rgb(26, 26, 28), bed), rgb(186, 190, 206), lens)
        t.glow[s] = mix(t.glow[s], rgb(64, 66, 84), lens)
        t.h[s] += 0.006 * bed
    s = t["deck"] & (z >= DECK + 0.02)
    metal(t, s, rgb(70, 70, 74), 0.6, 0.6, 0.4)
    metal(t, t["drum"], rgb(84, 84, 87), 0.9, 0.55, 0.45)
    s = t["team"]
    team_paint(t, s, 0.90, 0.76)
    t.col[s] *= (1 - 0.40 * step(0.24, 0.05, z[s]) * (r[s] > 1.22) - 0.22 * step(0.54, 0.70, noise(p[s], (9, 9, 2), 4, 50)))[:, None]
    # Skirt: pale plates with sandy stains, as in the sprite.
    s = t["skirt"]
    concrete(t, s, (112, 111, 106), (166, 164, 154), 0.35)
    sandy = step(0.50, 0.68, noise(p[s], 2.6, 4, 46))
    t.col[s] = mix(t.col[s], rgb(150, 146, 104), 0.55 * sandy)
    turn = np.degrees(np.arctan2(y[s], x[s]))
    t.col[s] *= (0.80 + 0.36 * noise(np.stack([turn * 0.16, r[s] * 0.7, 0 * turn], 1).astype(np.float32), 1.0, 3, 47))[:, None]
    # Slope of the tower's base: the same concrete, darker, dirt running down it.
    s = t["slope"]
    concrete(t, s, (74, 74, 73), (116, 115, 110), 0.35)
    turn = np.degrees(np.arctan2(y[s] - 1.45, x[s] - 0.30))
    t.col[s] *= (0.78 + 0.40 * noise(np.stack([turn * 0.10, z[s] * 1.5, 0 * turn], 1).astype(np.float32), 1.0, 3, 52))[:, None]
    grimy(t, t["block"], rgb(158, 157, 154), 0.8, 0.20)
    s = t["block"] & (np.abs(n[:, 2]) < 0.5)
    t.col[s] *= (1 - 0.30 * step(0.50, 0.68, noise(p[s], (11, 11, 1.4), 4, 51)))[:, None]
    grimy(t, t["terrace"], rgb(104, 102, 98), 0.8, 0.01)
    s = t["terrace"]
    groove(s, np.maximum(step(0.010, 0.005, np.abs(np.abs(x[s] + 1.275) - 0.19)), 0), 0.5)
    s = t["light"]
    t.col[s], t.glow[s], t.rough[s] = rgb(255, 214, 160), rgb(255, 190, 110), 0.3
    grimy(t, t["roof"], rgb(168, 168, 167), 0.5, 0.01)
    metal(t, t["steel"], rgb(172, 173, 178), 0.9, 0.42, 0.5)
    metal(t, t["dark"], rgb(46, 46, 50), 0.8, 0.55, 0.5)
    s = t["glass"]
    t.col[s], t.rough[s] = rgb(18, 19, 24), 0.12
    metal(t, t["dish"], rgb(170, 172, 186), 0.6, 0.35, 0.4)
    s = t["bowl"]
    t.col[s] = rgb(214, 216, 230) * (0.92 + 0.12 * noise(p[s], 12, 3, 48))[:, None]
    t.rough[s], t.metal[s] = 0.3, 0.2
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    metal(t, t["band"], rgb(200, 200, 204), 0.7, 0.4, 0.4)
    metal(t, t["pipe"], rgb(138, 137, 136), 0.9, 0.55, 0.4)
    metal(t, t["rail"], rgb(74, 66, 58), 1.0, 0.65, 0.4)
    metal(t, t["rust"], rgb(134, 74, 46), 1.0, 0.75, 0.25)
    s = t["rail"]
    t.col[s] = mix(t.col[s], rgb(126, 72, 44), 0.7 * step(0.54, 0.66, noise(p[s], 6, 4, 49)))
    metal(t, t["walk"], rgb(128, 120, 108), 1.0, 0.6, 0.4)
    # Fields of fine grating in the plate of the footbridge, between plain borders.
    s = t["walk"] & (n[:, 2] > 0.7) & (y > RAMP)
    v = (y[s] - RAMP) % 0.455
    field = step(0.030, 0.042, v) * step(0.425, 0.413, v) * step(0.118, 0.108, np.abs(x[s] - BRIDGE[0]))
    t.col[s] *= (1 - field * (0.22 + 0.16 * line(v, 0.040, 0.016)))[:, None]
    t.h[s] -= 0.003 * field
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (0.62, 0.62, 0.9)) * t["deck drum team skirt slope block terrace roof"] * step(0.47, 0.56, noise(p, 1.2, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.008 * crack
        for at, radius in WOUNDS:
            soot(t, at, radius * 2.0)
        soot(t, (0.55, 0.45, 0.10), 0.42)
        dead = t["deck"] & (np.hypot(x, y + (LAMPS[1] + LAMPS[2]) / 2) < 0.15)
        t.glow[dead] = 0
