"""Nod Tiberium Refinery (NAREFN), 4x3 cells: a dark cone of steel panels between fourteen fins in the owner's colour,
open towards +X, where the harvester backs in over the striped sill; behind it the flare tower, a pump house and a
spherical tank, and two columns on the dark roof.

Places and proportions were measured in the original sprite with its ground picture (NAREFNBB); shapes that the sprite
only hints at (cone, collar, pump house) and the colours follow Rewire's Nod refinery. The pad is the column of cells x = 3: 3.5 cm high at most."""
import math
import random

import gdi_harvester as harvester
import grabber
from buildup_poses import Bone, disc, late, ramp
from gdi_component_tower import concrete, dirt, grooves, plaster, prune, solid, torn, wounds
from nod_silo import hole, shrink

NAME = "nod_refinery"
FOLDER, ART = "structures/nod", "structures/nod/nod_refinery_art.tres"
SIZE = {"": 2048, "damaged": 2048, "flame": 256, "container": 512, "container_damaged": 512}
VARIANTS = ("", "damaged", "flame", "container", "container_damaged")
PARTS = ["panel", "team", "wall", "roof", "ring", "copper", "steel", "pipe", "dark", "black", "cap", "slab", "pad", "strip", "bay", "lattice", "lamp", "inside",
         "torn", "flame", "grille", "soil"] + grabber.PARTS
PARTS += [name for name in harvester.PARTS if name not in PARTS]  # for the container
BEVEL = 0.015
# The two lamps over the bay flash together, 17 frames of two ticks.
CHASE = {"seconds": 34 / 15, "steps": 13, "row_delay": 0, "warm": (1.0, 0.85, 0.4), "pale": (1.0, 0.9, 0.55), "flare": (0.9, 0.7, 0.3), "deep": (0.7, 0.5, 0.2)}

CONE = (-1.21, 0.10)
MOUTH = 33.75  # degrees to either side of +X that stay open
STEP = 22.5
# Takes the container off the harvester. Parked, it hangs half out of the bay under the front rim.
GRAB = grabber.Grabber(rail=0.885, inner=-1.14, outer=0.20, ceiling=1.055, park=0.16)
FINS = [MOUTH + STEP * i for i in range(14)]
TOP, FOOT, ROOF = 1.36, 2.52, 1.05  # radius of the roof and of the foot, height of the roof
TOWER, PUMPS, TANK = (-3.32, 1.12), (-3.52, 0.12), (-0.66, 2.25)
STACK = 3.46  # top of the flare tower
COLUMNS = ((CONE[0] - 0.29, CONE[1] + 0.21), (CONE[0] + 0.03, CONE[1] + 0.64))
COLLAR = (CONE[0] - 0.12, CONE[1] + 0.42)
LAMPS = [(CONE[0] + 1.36 * math.cos(math.radians(a)), CONE[1] + 1.36 * math.sin(math.radians(a)), 1.135) for a in (-20, 20)]
PAD = [(2.45, -2.93), (3.92, -1.35), (3.95, 1.70), (2.10, 2.94), (0.35, 2.88), (-0.55, 1.10), (-0.55, -0.90), (-0.20, -2.45), (0.55, -2.90)]
# Damaged pad: the edge that broke away towards the player, and the crater beside the ramp.
BREAK = [(1.22, -2.915), (1.40, -2.62), (1.66, -2.68), (1.86, -2.36), (2.16, -2.44), (2.40, -2.20), (2.86, -2.489)]
CRATER = (3.18, 0.98)


def flank(r):
    """Height of the outside of the panels at the distance r from the middle."""
    return 0.10 + (FOOT - r) / (FOOT - TOP) * (ROOF - 0.10)


def spot(degrees, r, z=None):
    a = math.radians(degrees)
    return (CONE[0] + r * math.cos(a), CONE[1] + r * math.sin(a), flank(r) if z is None else z)


def plank(b, line, half, part, cut=0.018):
    """Plate standing on the X axis, bevelled along its edges."""
    small = shrink(line, cut)

    def ring(points, y):
        return [(x, y, z) for x, z in points]

    with solid(b):
        b.loft([ring(small, half), ring(line, half - cut), ring(line, cut - half), ring(small, -half)], part)


def fin(b, turn, state=""):
    with b.at(loc=(*CONE, 0), rot=(0, 0, turn)):
        top = lambda r: flank(r) + 0.125  # noqa: E731
        whole = [(1.32, 0.93), (2.20, flank(2.20) - 0.05), (2.52, 0.0), (2.76, 0.0), (2.74, 0.085), (2.56, top(2.56)), (1.52, top(1.52)), (1.44, 1.120), (1.32, 1.120)]
        if state == "mouth":
            # Beside the bay the fin is a wall down to the ground, with the beam on top of it.
            near = turn > 180  # this one leaves room for the rails of the grabber
            plank(b, [(1.50, 0.02), (2.46, 0.02), (1.50, 0.86)] if near else [(1.27, 0.02), (2.46, 0.02), (1.42, 0.92), (1.27, 0.96)], 0.045, "bay", 0.012)
            plank(b, [(1.30, 0.975), (1.50, 0.955)] * near + [(1.30, 0.93)] * (not near) + [(2.20, flank(2.20) - 0.06), (2.50, 0.0), (2.80, 0.0), (2.78, 0.10), (2.60, top(2.60)), (1.54, top(1.54) + 0.02), (1.45, 1.125), (1.30, 1.125)], 0.075, "team")
        elif state == "gap":
            plank(b, [(1.30, 0.93), (1.50, flank(1.5) - 0.03), (1.62, flank(1.62) + 0.02), (1.55, flank(1.55) + 0.07), (1.60, top(1.60)), (1.52, top(1.52)), (1.44, 1.120), (1.32, 1.120)], 0.052, "team")
            plank(b, [(2.24, flank(2.24) - 0.05), (2.52, 0.0), (2.76, 0.0), (2.74, 0.085), (2.56, top(2.56)), (2.22, top(2.22)), (2.27, flank(2.27) + 0.05), (2.17, flank(2.17) + 0.03)], 0.052, "team")
        elif state == "short":
            plank(b, [(1.92, flank(1.92) - 0.05), (2.20, flank(2.20) - 0.05), (2.52, 0.0), (2.76, 0.0), (2.74, 0.085), (2.56, top(2.56)), (1.98, top(1.98)), (2.02, flank(2.02) + 0.05), (1.86, flank(1.86) + 0.03)], 0.052, "team")
        else:
            plank(b, whole, 0.052, "team")
        if state != "mouth":
            b.box((2.69, 0, 0.035), (0.26, 0.19, 0.07), "steel", taper=0.022)


def panel(b, a0, a1):
    """One plate of the cone, standing a little off the dark cone behind it."""
    import numpy as np

    rim = lambda a, r, z: np.array(((r * math.cos(math.radians(a))), r * math.sin(math.radians(a)), z))  # noqa: E731
    chord = math.cos(math.radians((a1 - a0) / 2))
    r0, r1 = FOOT * chord, TOP * chord
    slope = (FOOT - TOP) * chord / (ROOF - 0.10)
    n = rim((a0 + a1) / 2, 1, slope)
    n /= np.linalg.norm(n)

    def quad(gap, lift, low, high):
        out = []
        for a, k in ((a0, 0), (a1, 0), (a1, 1), (a0, 1)):
            v = high if k else low
            r, z = r0 + (r1 - r0) * v, 0.10 + (ROOF - 0.10) * v
            side = 1 if a == a0 else -1
            t = rim((a0 + a1) / 2 + 90, 1, 0)
            out.append(rim(a, r / chord, z) + t * side * gap + n * lift)
        return out

    with b.at(loc=(*CONE, 0)), solid(b):
        b.loft([quad(0.045, -0.035, 0.0, 0.995), quad(0.045, 0.0, 0.0, 0.995), quad(0.065, 0.022, 0.018, 0.985)], "panel")


def ring_pipe(b, center, z, radius, thick, part, segs=20, sides=6):
    x, y = center
    pts = [(x + radius * math.cos(math.tau * i / segs), y + radius * math.sin(math.tau * i / segs), z) for i in range(segs + 1)]
    b.tube(pts, thick, sides, part)


def roof(b, damaged):
    x, y = CONE
    b.bone = "roof"
    b.lathe((x, y, 0), [(1.27, 1.06, "roof"), (0.62, 1.085, "roof"), (0.0, 1.095, "roof")], 28)
    b.bone = "fins"
    # The owner's ring around the roof, over a dark joint.
    b.lathe((x, y, 0), [(1.30, 0.95, "dark"), (1.36, 1.02, "dark"), (1.415, 1.035, "team"), (1.415, 1.115, "team"), (1.385, 1.145, "team"), (1.30, 1.145, "team"), (1.275, 1.12, "team"), (1.27, 1.05, "team")], 28)
    for px, py, pz in LAMPS:
        b.lathe((px, py, pz - 0.02), [(0.095, 0.0, "steel"), (0.095, 0.045, "steel"), (0.070, 0.050, "lamp"), (0.062, 0.095, "lamp"), (0.035, 0.125, "lamp"), (0.0, 0.135, "lamp")], 10)
    b.bone = "roof"
    # Hatches towards the player.
    with b.at(loc=(x + 0.10, y - 0.62, 1.07), rot=(0, 0, -45)):
        b.box((0, 0, 0.05), (0.52, 0.36, 0.10), "ring", taper=0.025)
    with b.at(loc=(x + 0.86, y + 0.10, 1.06), rot=(0, 0, 0)):
        b.box((0, 0, 0.04), (0.26, 0.44, 0.08), "ring", taper=0.02)
    # Lattice collar.
    b.bone = "columns"
    cx, cy = COLLAR
    ring_pipe(b, COLLAR, 1.115, 0.585, 0.032, "team", 20, 4)
    ring_pipe(b, COLLAR, 1.300, 0.520, 0.032, "lattice", 20, 4)
    for i in range(10):
        a0, a1, a2 = (math.tau * k / 20 for k in (2 * i, 2 * i + 1, 2 * i + 2))
        low = lambda a: (cx + 0.58 * math.cos(a), cy + 0.58 * math.sin(a), 1.12)  # noqa: E731
        up = (cx + 0.52 * math.cos(a1), cy + 0.52 * math.sin(a1), 1.30)
        b.beam(low(a0), up, 0.030, 0.030, "lattice")
        b.beam(low(a2), up, 0.030, 0.030, "lattice")
    # Two columns, cross pipes and the black downpipe.
    (x0, y0), (x1, y1) = COLUMNS
    left = [(0.225, 1.06, "black"), (0.225, 1.10, "black"), (0.165, 1.12, "steel"), (0.165, 1.42, "black"), (0.225, 1.42, "black"), (0.225, 1.465, "steel"), (0.165, 1.51, "steel"), (0.165, 1.86, "black"),
            (0.225, 1.86, "black"), (0.225, 1.905, "steel"), (0.168, 1.95, "steel"), (0.155, 2.08, "steel"), (0.10, 2.18, "black"), (0.07, 2.19, "black"), (0.055, 2.27, "black"), (0.0, 2.27, "black")]
    right = [(0.205, 1.06, "black"), (0.205, 1.11, "black"), (0.150, 1.13, "steel"), (0.150, 2.58, "steel"), (0.12, 2.68, "steel"), (0.095, 2.71, "black"), (0.095, 2.76, "black"), (0.0, 2.78, "black")]
    pipe = [(x1 + 0.20, y1 + 0.25, 1.05), (x1 + 0.20, y1 + 0.25, 2.62), (x1 + 0.16, y1 + 0.20, 2.76), (x1 + 0.08, y1 + 0.10, 2.80), (x1, y1, 2.74)]
    if damaged:
        with b.at(loc=(x0, y0, 1.06), rot=(-5, -13, 0)):
            b.lathe((0, 0, -1.06), left, 12)
        # The right one lost its head.
        b.lathe((x1, y1, 0), right[:3] + [(0.150, 2.12, "torn"), (0.12, 2.12, "torn"), (0.12, 1.95, "inside"), (0.0, 1.95, "inside")], 12)
        b.tube([pipe[0], (x1 + 0.20, y1 + 0.25, 1.70), (x1 + 0.23, y1 + 0.21, 1.86), (x1 + 0.33, y1 + 0.12, 1.93)], 0.036, 6, "black", cap=True)
        b.tube([(x1 - 0.02, y1 - 0.10, 1.46), (x1 - 0.10, y1 - 0.20, 1.44), (x1 - 0.14, y1 - 0.26, 1.33)], 0.030, 6, "black", cap=True)
    else:
        b.lathe((x0, y0, 0), left, 12)
        b.lathe((x1, y1, 0), right, 12)
        b.tube(pipe, 0.040, 6, "black")
        for z in (1.66, 2.10):
            b.tube([(x0, y0, z), (x1, y1, z)], 0.030, 6, "black")
        for z in (1.40, 2.40):
            b.lathe((x1, y1, 0), [(0.150, z, "black"), (0.178, z, "black"), (0.178, z + 0.05, "black"), (0.150, z + 0.05, "black")], 12)
            b.beam((x1 + 0.10, y1 + 0.125, z + 0.025), (x1 + 0.20, y1 + 0.25, z + 0.025), 0.05, 0.035, "black")


def tower(b, damaged):
    """Flare tower: copper skirt with a scalloped lip, and the column that comes out of it."""
    x, y = TOWER
    b.bone = "skirt"
    b.lathe((x, y, 0), [(0.62, 0.0, "slab"), (0.62, 0.07, "slab"), (0.56, 0.09, "slab"), (0.50, 0.09, "slab")], 16)
    first = len(b.bm.verts)
    b.lathe((x, y, 0), [(0.52, 0.08, "steel"), (0.52, 0.16, "steel"), (0.485, 0.18, "copper"), (0.455, 0.72, "copper"), (0.40, 1.30, "copper"), (0.335, 2.02, "copper"), (0.30, 2.02, "copper"), (0.30, 1.42, "copper")], 20)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(v.co.z - 2.02) < 0.01:
            # Two scallops, one towards the player.
            v.co.z -= 0.34 * max(0.0, math.cos(2 * (math.atan2(v.co.y - y, v.co.x - x) + math.pi / 4))) ** 1.5
    # Gussets at the foot.
    for a in (-100, -45, 10, 170):
        with b.at(loc=(x, y, 0), rot=(0, 0, a)):
            plank(b, [(0.40, 0.08), (0.66, 0.08), (0.66, 0.14), (0.47, 0.62), (0.40, 0.62)], 0.035, "steel", 0.010)
    b.bone = "stack"
    b.lathe((x, y, 0), [(0.215, 1.30, "steel"), (0.215, 2.42, "black"), (0.315, 2.42, "black"), (0.315, 2.475, "steel"), (0.215, 2.56, "steel"), (0.215, 2.86, "black"), (0.315, 2.86, "black"),
                        (0.315, 2.915, "steel"), (0.215, 3.00, "steel"), (0.205, 3.28, "steel"), (0.15, 3.40, "black"), (0.115, 3.40, "black"), (0.115, STACK, "black"), (0.085, STACK, "inside"), (0.075, STACK - 0.08, "inside"), (0.0, STACK - 0.08, "inside")], 16)
    # Downpipe with its thick head, held by two clamps.
    px, py = x + 0.36, y + 0.30
    if damaged:
        b.tube([(px, py, 0.05), (px, py, 1.70), (px + 0.03, py - 0.04, 1.86), (px + 0.12, py - 0.12, 1.98)], 0.048, 7, "black", cap=True)
        b.tube([(x + 0.10, y + 0.08, 3.27), (x + 0.20, y + 0.15, 3.33), (x + 0.29, y + 0.23, 3.26), (x + 0.30, y + 0.24, 3.10)], 0.048, 7, "black", cap=True)
    else:
        b.tube([(px, py, 0.05), (px, py, 3.22), (px - 0.06, py - 0.05, 3.36), (px - 0.16, py - 0.13, 3.38), (x + 0.06, y + 0.05, 3.28)], 0.048, 7, "black")
        b.lathe((px, py, 0), [(0.048, 2.80, "black"), (0.088, 2.84, "black"), (0.088, 3.16, "black"), (0.048, 3.20, "black")], 8)
    for z in (2.455, 2.895):
        b.beam((x + 0.2, y + 0.165, z), (px + 0.03, py + 0.02, z), 0.12, 0.05, "black")
    for z in (0.85, 1.55):
        b.beam((x + 0.28, y + 0.24, z), (px + 0.03, py + 0.02, z), 0.10, 0.05, "black")


def pumps(b):
    """Round pump house with its silver pipes."""
    x, y = PUMPS
    b.bone = "pumps"
    b.lathe((x, y, 0), [(0.44, 0.0, "slab"), (0.44, 0.06, "slab"), (0.40, 0.07, "slab")], 14)
    b.lathe((x, y, 0), [(0.37, 0.05, "wall"), (0.37, 0.56, "steel"), (0.40, 0.57, "steel"), (0.40, 0.65, "steel"), (0.34, 0.68, "steel"), (0.32, 0.60, "dark"), (0.0, 0.60, "dark")], 16)
    for dx, dy, high in ((-0.17, -0.15, 1.62), (0.02, -0.03, 1.46)):
        b.lathe((x + dx, y + dy, 0), [(0.095, 0.60, "cap"), (0.095, 1.02, "cap"), (0.052, 1.08, "steel"), (0.052, high, "steel"), (0.034, high, "inside"), (0.0, high - 0.02, "inside")], 9)
    b.tube([(x + 0.19, y - 0.17, 0.60), (x + 0.19, y - 0.17, 0.92)], 0.05, 7, "cap", cap=True)
    # Elbow into the tower, and one thin pipe over it.
    b.tube([(x + 0.06, y + 0.19, 0.58), (x + 0.06, y + 0.19, 0.80), (x + 0.09, y + 0.27, 0.97), (x + 0.14, y + 0.42, 1.04), (x + 0.20, y + 0.75, 1.04)], 0.105, 8, "wall")
    b.tube([(x - 0.12, y + 0.18, 0.6), (x - 0.12, y + 0.18, 1.60), (x - 0.09, y + 0.27, 1.74), (x, y + 0.52, 1.76), (x + 0.1, y + 0.80, 1.70)], 0.036, 6, "steel")


def tank(b, damaged):
    x, y = TANK
    b.bone = "tank"
    z, r = 0.78, 0.565
    b.lathe((x, y, 0), [(0.60, 0.0, "slab"), (0.60, 0.05, "slab"), (0.56, 0.06, "slab"), (0.30, 0.06, "slab")], 16)
    ball = [(r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)), "copper") for a in range(-60, 73, 12)]
    b.lathe((x, y, 0), ball + [(0.0, z + r * 0.97, "copper")], 22)
    ring_pipe(b, TANK, 0.62, r * 0.985, 0.045, "steel", 22, 6)
    b.lathe((x, y, 0), [(0.565, 0.40, "steel"), (0.565, 0.47, "steel"), (0.50, 0.49, "steel")], 16)
    for i in range(6):
        a = math.tau * (i + 0.2) / 6
        b.beam((x + 0.55 * math.cos(a), y + 0.55 * math.sin(a), 0.04), (x + 0.53 * math.cos(a), y + 0.53 * math.sin(a), 0.60), 0.075, 0.075, "steel")
        a1 = math.tau * (i + 1.2) / 6
        b.beam((x + 0.545 * math.cos(a), y + 0.545 * math.sin(a), 0.06), (x + 0.545 * math.cos(a1), y + 0.545 * math.sin(a1), 0.42), 0.04, 0.04, "steel")
    b.tube([(x + 0.05, y - 0.30, 0.42), (x - 0.02, y - 0.62, 0.42), (x - 0.10, y - 0.9, 0.40)], 0.07, 7, "pipe")
    lid = [(0.275, 0.0, "steel"), (0.275, 0.05, "steel"), (0.235, 0.06, "cap"), (0.235, 0.21, "cap"), (0.21, 0.235, "cap"), (0.0, 0.245, "cap")]
    if damaged:
        with solid(b):
            b.lathe((x, y, 0), [(0.0, 0.95, "inside"), (0.40, 1.02, "inside")], 12)
        hole(b, "copper", (x + 0.02, y - 0.12, z + r * 0.93), 0.24, (0, 0, -0.05), 5, 0.10)
        b.bone = "slab"
        with b.at(loc=(0.98, 1.93, 0.045), rot=(0, 9, 30)):
            b.lathe((0, 0, 0), lid[1:], 14)
    else:
        b.lathe((x, y, z + r * 0.86), lid, 14)


def bay(b):
    """Back wall and buffers between the two walls of the mouth; the floor stays free."""
    b.bone = "panels"
    with b.at(loc=(*CONE, 0)):
        # A garage under the roof, deep enough to swallow the container.
        b.box((-0.06, -0.05, 0.53), (0.12, 1.62, 1.00), "bay")
        for y in (-0.835, 0.735):
            b.box((0.62, y, 0.53), (1.36, 0.07, 1.00), "bay")
        b.box((0.03, 0, 0.52), (0.08, 0.86, 0.60), "steel", floor=True)
        b.box((0.075, 0, 0.52), (0.03, 0.70, 0.46), "grille", floor=True)
        for y in (-0.22, 0.22):
            b.tube([(0.05, y, 0.16), (0.20, y, 0.16)], 0.09, 8, "black", cap=True)
    GRAB.fixed(b)


def body(b, damaged):
    b.bone = "pad"
    line = PAD if not damaged else [PAD[-1]] + BREAK + PAD[1:-1]
    b.loft([[(x, y, z) for x, y in line] for line, z in ((line, 0.0), (line, 0.022), (shrink(line, 0.03), 0.035))], "pad", floor=False)
    if damaged:
        broken_pad(b)
    b.bone = "strip"
    # The sill of the bay: a plate one centimetre above the pad.
    strip = [(1.42, -1.74), (1.42, 1.94), (0.98, 1.62), (0.40, 1.10), (0.06, 0.88), (-1.22, 0.88), (-1.22, -0.68), (0.06, -0.68), (0.40, -0.90), (0.98, -1.42)]
    b.loft([[(x, y, 0.02) for x, y in strip], [(x, y, 0.045) for x, y in strip]], "strip", floor=False)
    b.bone = "slab"
    from gdi_component_tower import arc

    with b.at(loc=(*CONE, 0)):
        arc(b, [(2.30, 0.0), (2.66, 0.0), (2.66, 0.05), (2.63, 0.065), (2.30, 0.065)], MOUTH + 2, 360 - MOUTH - 2, 26, "slab")
        b.bone = "panels"
        # Dark cone behind the panels, its foot stands back.
        arc(b, [(2.38, 0.05), (2.38, 0.16), (1.30, 1.03), (1.24, 1.03), (2.30, 0.05)], MOUTH, 360 - MOUTH, 26, "inside" if damaged else "dark", caps=False)
    if damaged:
        with b.at(loc=(*CONE, 0)):
            arc(b, [(0.05, 0.08), (2.20, 0.08), (2.20, 0.10), (0.05, 0.10)], MOUTH + 6, 354 - MOUTH, 18, "inside")
    for a0, a1 in zip(FINS, FINS[1:]):
        panel(b, a0, a1)
    states = {FINS[0]: "mouth", FINS[-1]: "mouth"}
    if damaged:
        states |= {FINS[-3]: "gap", FINS[-4]: "short", FINS[-5]: "gap"}
    b.bone = "fins"
    for a in FINS:
        fin(b, a, states.get(a, ""))
    bay(b)
    details(b, damaged)
    roof(b, damaged)
    tower(b, damaged)
    pumps(b)
    tank(b, damaged)
    if damaged:
        ruin(b)
    prune(b, ("pad", "strip", "slab", "inside"))


def details(b, damaged):
    """What sits on the panels towards the player: a hatch with a hood, a vent and a pipe along the foot."""
    b.bone = "panels"
    tilt = math.degrees(math.atan2(FOOT - TOP, ROOF - 0.10))
    for a, r, kind in ((FINS[-3] + STEP / 2, 2.05, "door"), (FINS[-7] + STEP / 2, 1.90, "vent"), (FINS[4] + STEP / 2, 1.95, "vent")):
        # Local frame: x along the slope downwards, y sideways, z out of the panel.
        with b.at(loc=spot(a, r * math.cos(math.radians(STEP / 2)), flank(r)), rot=(0, 0, a)):
            with b.at(rot=(0, 90 - tilt, 0)):
                if kind == "door":
                    b.prism([(-0.26, -0.20, 0.0), (0.26, -0.20, 0.0), (0.26, 0.20, 0.0), (-0.26, 0.20, 0.0)], [(-0.22, -0.17, 0.085), (0.24, -0.17, 0.060), (0.24, 0.17, 0.060), (-0.22, 0.17, 0.085)], "ring")
                else:
                    # One low plate; its louvres are painted.
                    b.prism([(-0.27, -0.20, 0.0), (0.27, -0.20, 0.0), (0.27, 0.20, 0.0), (-0.27, 0.20, 0.0)], [(-0.24, -0.18, 0.045), (0.25, -0.18, 0.045), (0.25, 0.18, 0.045), (-0.24, 0.18, 0.045)], "ring")


def broken_pad(b):
    """Two slabs that broke off the edge and tipped, and slabs heaved up around the crater."""
    def slab(outline, tilt, lift):
        cx, cy = (sum(q[i] for q in outline) / len(outline) for i in (0, 1))
        with b.at(loc=(cx, cy, lift), rot=tilt):
            here = [(x - cx, y - cy) for x, y in outline]
            b.loft([[(x, y, z) for x, y in q] for q, z in ((here, 0.0), (here, 0.030), (shrink(here, 0.015), 0.036))], "pad", floor=False)

    slab([(1.27, -2.93), (1.80, -2.95), (1.84, -2.43), (1.67, -2.74), (1.43, -2.68)], (-3.5, 2.0, 1.5), 0.012)
    slab([(1.86, -2.95), (2.42, -2.95), (2.83, -2.55), (2.42, -2.27), (2.17, -2.51), (1.90, -2.43)], (-4.5, -2.0, -2.0), 0.018)
    x, y = CRATER
    hole(b, "pad", (x, y, 0.035), 0.44, (0, 0, -0.030), 12, 0.17, stretch=(1.0, 1.2, 1))
    b.bone = "pad"
    b.lathe((x, y, 0), [(0.66, 0.005, "soil"), (0.30, 0.009, "soil"), (0.0, 0.006, "soil")], 14)
    for a, r, wide, long, tip in ((25, 0.40, 0.36, 0.24, 17), (95, 0.47, 0.30, 0.22, 14), (160, 0.38, 0.38, 0.22, 19), (232, 0.43, 0.32, 0.25, 15), (300, 0.42, 0.30, 0.20, 21)):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        with b.at(loc=(x + r * c, y + 1.15 * r * q, 0.052), rot=(0, tip, a)):
            half, w = long / 2, wide / 2
            b.prism([(-half, -w * 0.55, -0.02), (half, -w, -0.02), (half * 0.9, w * 0.9, -0.02), (-half * 0.8, w * 0.7, -0.02)],
                    [(-half, -w * 0.5, 0.016), (half * 0.95, -w * 0.95, 0.016), (half * 0.86, w * 0.86, 0.016), (-half * 0.75, w * 0.66, 0.016)], "pad", floor=True)


def ruin(b):
    """The wound in the front panels and in the roof, and what fell out of them."""
    b.bone = "panels"
    a = (FINS[-4] + FINS[-3]) / 2
    n = (0.62 * math.cos(math.radians(a)), 0.62 * math.sin(math.radians(a)), 0.78)
    inward = tuple(-0.05 * v for v in n)
    hole(b, "panel dark inside", spot(FINS[-4] + 1, 1.86), 0.52, inward, 4, 0.15, stretch=(1.25, 0.95, 0.9))
    hole(b, "panel dark inside", spot(FINS[-5] - 7, 2.02), 0.24, inward, 9, 0.13)
    x, y = CONE
    b.bone = "roof"
    hole(b, "roof", (x - 0.52, y - 0.55, 1.08), 0.40, (0, 0, -0.06), 6, 0.14, stretch=(1.25, 0.85, 1))
    b.bone = "panels"
    # Bent rafters inside.
    for p, q in (((-1.75, -1.55, 0.95), (-0.9, -2.05, 0.18)), ((-1.2, -1.45, 0.98), (-1.6, -2.15, 0.22)), ((-2.2, -0.9, 0.92), (-1.3, -0.35, 0.80)), ((-1.95, -0.2, 0.90), (-1.55, -0.95, 0.84))):
        b.beam(p, q, 0.07, 0.06, "steel")
    b.bone = "slab"
    rng = random.Random(4)
    for px, py, s, part in ((-1.62, -2.72, 0.17, "panel"), (-0.72, -2.80, 0.14, "panel"), (-1.15, -2.88, 0.09, "steel"), (-2.42, -2.66, 0.12, "panel"), (-0.35, -2.72, 0.08, "team"), (-2.05, -2.86, 0.08, "team"),
                            (0.72, 1.62, 0.09, "copper"), (3.34, 0.88, 0.10, "pad"), (3.06, 1.16, 0.08, "pad"), (3.62, 0.40, 0.07, "pad"), (2.10, -2.16, 0.07, "pad")):
        b.box((px, py, 0.02 + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=rng.uniform(0, 90), taper=s * 0.17)
    # A length of fin that slid down.
    with b.at(loc=(-0.98, -2.62, 0.13), rot=(0, 7, 14)):
        b.beam((-0.42, 0, 0), (0.40, 0, 0), 0.10, 0.12, "team")


# --- The flare on the tower: tongues that swell and tear off for 2.7 s, then a small pilot flame.

TONGUES = {"root": (0.0, 0.0, 0.0, 0.115, 0.40), "left": (-0.03, -0.02, 0.10, 0.125, 0.52), "right": (0.03, 0.03, 0.22, 0.135, 0.56), "tip": (0.0, 0.0, 0.46, 0.095, 0.46)}
FLARE, CALM = 40 / 15, 86 / 15


def flame(b):
    x, y = TOWER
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
    "flame": ({n: (None, (TOWER[0] + dx, TOWER[1] + dy, STACK - 0.05 + dz)) for n, (dx, dy, dz, _, _) in TONGUES.items()}, {"burn": (CALM, flare)}, "ACTIVE", False),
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
        b.glow((x + 0.07, y - 0.07, z + 0.09), (0.612, -0.612, 0.5), 0.46, 0.36, 0)


def grow(start, end):
    """Unfolds from flat on the ground."""

    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, 1, max(0.03, ramp(f, start, end, "smooth")))

    return pose


def buildup():
    zero = (*CONE, 0.02)
    panels = grow(1.6, 4.2)

    def lid(f):
        """The roof lies on the panels while they unfold, so that nobody looks into them."""
        at, _, (_, _, s) = panels(f)
        return (0, 0, at[2] - 1.04 * (1 - s)), 0, (1, 1, 1)

    return 20, {"fins": Bone(zero, grow(1, 3.4)), "panels": Bone(zero, panels), "strip": Bone((0.4, 0, 0), disc(2.6, 3.6)), "slab": Bone((*CONE, 0), disc(1.6, 3.0)), "skirt": Bone((0, 0, 0), late(2.05, 2.8, 5.0)),
                "roof": Bone((*CONE, 0), lid), "stack": Bone((0, 0, 0), late(1.75, 5.4, 10.5)), "pumps": Bone((0, 0, 0), late(1.80, 7.5, 11)),
                "columns": Bone((0, 0, 0), late(1.80, 9.5, 14.5)), "tank": Bone((0, 0, 0), late(1.60, 11.5, 15)), "pad": Bone((1.9, 0, 0), disc(13.0, 17.0))}


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, nod_emblem, nod_shield, noise, rgb, stamp, step, team_paint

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
        grabber.paint(t, (72, 73, 79), (176, 38, 30), worn=variant.endswith("damaged"))
        return
    x, y, z = p[:, 0] - CONE[0], p[:, 1] - CONE[1], p[:, 2]
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x)) % 360
    # Bare for a while during the buildup.
    under = (t["pad"] & (r < 2.9)) | (t["slab"] & (r > 2.0))
    t.ao[under] = np.maximum(t.ao[under], 0.62)
    s = t["roof"]
    t.ao[s] = np.maximum(t.ao[s], 0.5)

    concrete(t, t["slab"], 0.7)
    t.col[t["slab"]] *= rgb(178, 178, 184)
    s = t["pad"]
    c = mix(rgb(132, 130, 116), rgb(172, 169, 151), noise(p[s], 1.1, 5, 5))
    # Ochre dust along the outer edge, and arcs left by the wheels.
    out = step(2.6, 4.9, np.hypot(p[s, 0] + 0.6, p[s, 1])) + 0.6 * (noise(p[s], 1.5, 4, 8) - 0.5)
    c = mix(c, rgb(158, 128, 78), 0.70 * step(0.55, 0.95, out))
    c = mix(c, rgb(158, 130, 82), 0.55 * step(0.60, 0.74, noise(p[s], 1.7, 4, 15)))
    c = mix(c, rgb(66, 62, 54), 0.4 * step(0.4, 0.15, t.ao[s]))
    for y0 in (-0.42, 0.42):
        tyre = step(0.17, 0.08, np.abs(p[s, 1] - y0 * (1 + 0.10 * (p[s, 0] - 1.5)) - 0.03 * np.sin(p[s, 0] * 2.1)))
        c = mix(c, rgb(74, 70, 60), 0.32 * tyre * step(3.9, 2.4, p[s, 0]) * step(0.30, 0.62, noise(p[s], (2.2, 9, 1), 3, 12)))
    t.col[s] = c * (0.90 + 0.20 * noise(p[s], 26, 3, 6))[:, None]
    t.rough[s] = 0.92
    t.h[s] += 0.003 * noise(p[s], 26, 3, 6)
    # A few long cracks, as in the ground picture.
    warp = 0.10 * (noise(p[s], 2.3, 3, 21) - 0.5)
    crack = np.zeros(int(s.sum()))
    for x0, y0, x1, y1 in ((1.35, -1.1, 2.35, -2.75), (1.4, 0.2, 3.7, -1.0), (2.3, 2.8, 3.1, 0.9), (0.6, -2.0, 1.5, -2.7)):
        d = np.array((x1 - x0, y1 - y0)) / math.hypot(x1 - x0, y1 - y0)
        u, v = (p[s, 0] - x0) * d[0] + (p[s, 1] - y0) * d[1], (p[s, 1] - y0) * d[0] - (p[s, 0] - x0) * d[1]
        long = math.hypot(x1 - x0, y1 - y0)
        crack = np.maximum(crack, step(0.014, 0.004, np.abs(v + warp + 0.12 * np.sin(u * 1.7))) * step(0, 0.1, u) * step(long, long - 0.3, u))
    grooves(t, s, crack, 0.45, 0.004)

    # Sill: broad black and orange stripes, dark floor inside the bay.
    s = t["strip"]
    px, py = p[s, 0], p[s, 1]
    # Evenly wide, at the angle of the sprite; five orange ones along the outer edge.
    band = step(0.235, 0.265, np.abs(((py - 0.48 * px) / 0.74 + 0.30) % 1 - 0.5))
    c = mix(rgb(222, 136, 34), rgb(24, 23, 22), band) * (0.84 + 0.28 * noise(p[s], 14, 3, 8))[:, None]
    c = mix(c, rgb(104, 96, 82), 0.45 * step(0.64, 0.76, noise(p[s], 4.0, 4, 17)))
    inside = step(1.62, 1.54, x[s])
    floor = mix(rgb(52, 44, 34), rgb(84, 68, 48), noise(p[s], 3, 4, 9)) * (1 - 0.35 * line(px, 0.12, 0.03))[:, None]
    t.col[s] = mix(c, floor, inside)
    t.rough[s] = 0.85

    plaster(t, t["panel"], ((48, 49, 51), (77, 77, 78)), 0.9, 1.0, 0.55)
    s = t["panel"] & (z < 1.03)
    # Each plate its own shade; rust and moss at the foot, one outline and a row of bolts at the top.
    index = np.floor((a - MOUTH) / STEP)
    shade = 0.94 + 0.12 * ((index * 0.618) % 1)
    t.col[s] *= shade[s][:, None]
    low = step(0.55, 0.08, z[s] + 0.35 * (noise(p[s], 3.2, 4, 31) - 0.5))
    t.col[s] = mix(t.col[s], mix(rgb(76, 70, 46), rgb(90, 64, 38), noise(p[s], 2.0, 3, 33)), 0.55 * low)
    local = (a - MOUTH) % STEP - STEP / 2
    side = STEP / 2 - np.abs(local)
    across = side * np.pi / 180 * r
    seam = np.minimum(np.abs(across - 0.115), 9)
    frame = np.maximum(step(0.010, 0.004, seam) * (z > 0.21) * (z < 0.945), step(0.010, 0.004, np.minimum(np.abs(z - 0.21), np.abs(z - 0.945))) * (across > 0.115))
    outside = s & (n[:, 2] > 0.3)
    grooves(t, outside, frame[outside], 0.5, 0.004)
    bolts = step(0.018, 0.012, np.hypot(((across + 0.06) % 0.16) - 0.08, z - 0.985)) * (across > 0.05)
    grooves(t, outside, bolts[outside], 0.45, -0.004)
    # Nod's sign on the plate beside the bay, which faces the player.
    here = outside & (index == 12)
    long = math.hypot(1, (FOOT - TOP) / (ROOF - 0.10))
    u, v = np.radians(local[here]) * r[here] / 0.62 + 0.5, (z[here] - 0.57) * long / 0.62 + 0.5
    t.col[here] = mix(t.col[here], rgb(15, 15, 17), 0.96 * stamp(nod_shield(), u, v))
    mark = stamp(nod_emblem(), u, v) * step(0.70, 0.62, noise(p[here], 11, 3, 16))
    t.col[here] = mix(t.col[here], rgb(214, 214, 214), mark)
    t.team[here] = mark
    # Louvres on the two low vent plates.
    s = t["ring"] & (z < 1.0) & (n[:, 2] > 0.5) & (index != 11)
    grooves(t, s, line(z[s], 0.068, 0.034) * (np.radians(np.abs(local[s])) * r[s] < 0.155), 0.8, 0.012)

    team_paint(t, t["team"], 0.86, 0.68)
    # Fins: a groove down each flank.
    s = t["team"] & (r > 1.5) & (np.abs(n[:, 2]) < 0.25)
    line_z = 0.10 + (FOOT - r[s]) / (FOOT - TOP) * (ROOF - 0.10) + 0.045
    grooves(t, s, step(0.012, 0.005, np.abs(z[s] - line_z)) * (r[s] < 2.5), 0.4, 0.003)

    plaster(t, t["wall"], ((50, 51, 55), (78, 78, 82)), 0.9, 1.0)
    metal(t, t["ring"], rgb(50, 51, 56), 1.0, 0.55, 0.5)
    metal(t, t["steel"], rgb(92, 93, 100), 1.0, 0.45, 0.45)
    metal(t, t["cap"], rgb(122, 123, 130), 0.8, 0.45, 0.4)
    metal(t, t["pipe"], rgb(74, 75, 80), 0.8, 0.5, 0.5)
    metal(t, t["dark"], rgb(28, 28, 30), 0.6, 0.7, 0.4)
    metal(t, t["black"], rgb(30, 30, 34), 1.0, 0.45, 0.5)
    metal(t, t["bay"], rgb(50, 50, 53), 0.8, 0.65, 0.4)
    metal(t, t["grille"], rgb(46, 47, 52), 0.6, 0.6, 0.5)
    grabber.paint(t, (72, 73, 79), (176, 38, 30), worn=variant == "damaged")
    plaster(t, t["lattice"], ((66, 56, 46), (100, 82, 64)), 0.8, 0.0)
    # Copper of the skirt and the tank: brown-red, darker runs, a dull shine.
    s = t["copper"]
    plaster(t, s, ((92, 48, 32), (134, 72, 48)), 0.7, 0.9, 1.0)
    t.rough[s], t.metal[s] = 0.42 + 0.15 * (noise(p[s], 5, 3, 3) - 0.5), 0.35
    # The skirt of the flare tower is dark steel with a breath of rust, as on Rewire's.
    s = t["copper"] & (p[:, 0] < -2.7)
    plaster(t, s, ((52, 46, 45), (84, 72, 68)), 0.8, 0.9, 1.0)
    grooves(t, s, step(0.012, 0.005, np.abs(z[s] - 1.30)) + step(0.012, 0.005, np.abs(z[s] - 0.72)), 0.45, 0.004)
    # Roof: tar, nearly black, one patch of plates and a few slots.
    s = t["roof"]
    tar = mix(rgb(38, 38, 40), rgb(62, 62, 62), noise(p[s], 2.2, 4, 5)) * (0.75 + 0.5 * noise(p[s], 34, 2, 6))[:, None]
    tar = mix(tar, rgb(98, 88, 62), 0.35 * step(0.55, 0.75, noise(p[s], 1.7, 4, 11)) * step(0.7, 1.2, r[s]))
    t.col[s], t.rough[s] = tar, 0.9
    t.h[s] += 0.004 * noise(p[s], 34, 2, 6)
    grooves(t, s, step(0.012, 0.005, np.abs(r[s] - 0.98)), 0.5)
    # Side walls of the bay: brown-red primer low down, as in the sprite.
    s = t["bay"]
    inner = np.abs(y[s]) < 1.36
    prime = step(0.62, 0.56, z[s]) * inner * (x[s] > 0.4)
    t.col[s] = mix(t.col[s], rgb(104, 42, 30) * (0.75 + 0.5 * noise(p[s], 5, 3, 7))[:, None], 0.85 * prime)
    grooves(t, s, step(0.014, 0.006, np.abs(z[s] - 0.59)), 0.5)
    s = t["grille"]
    grooves(t, s, line(z[s], 0.075, 0.034), 0.85, 0.01)
    # A round air intake with its grille, painted.
    s = t["roof"]
    q, w = np.hypot(x[s] + 0.66, y[s] + 0.42), x[s] - y[s]
    ring = step(0.20, 0.19, q) * step(0.145, 0.155, q)
    t.col[s] = mix(t.col[s], rgb(84, 85, 92) * (0.8 + 0.4 * noise(p[s], 20, 3, 4))[:, None], ring)
    t.h[s] += 0.010 * ring
    grooves(t, s, step(0.150, 0.142, q) * (0.35 + 0.65 * line(w, 0.075, 0.034)), 0.85, 0.01)
    # Hatches: outline, slots; hoods stay plain.
    s = t["ring"] & (n[:, 2] > 0.95) & (z > 1.1)
    u, v = ((x[s] - 0.10) - (y[s] + 0.62)) * math.sqrt(0.5), ((x[s] - 0.10) + (y[s] + 0.62)) * math.sqrt(0.5)
    grooves(t, s, line(u, 0.085, 0.036) * (np.abs(v) < 0.12) * (np.abs(u) < 0.20), 0.8, 0.01)
    u, v = x[s] - 0.86, y[s] - 0.10
    grooves(t, s, step(0.012, 0.006, np.abs(np.maximum(np.abs(u) - 0.07, np.abs(v) - 0.15))), 0.6)
    s = t["wall"] & (z < 0.56)
    grooves(t, s, step(0.012, 0.005, np.abs(z[s] - 0.30)), 0.5)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(226, 190, 96), rgb(120, 88, 26), 0.3
    s = t["inside"]
    t.col[s], t.rough[s] = mix(rgb(14, 14, 15), rgb(40, 34, 28), noise(p[s], 3, 3, 9)), 0.95
    torn(t, t["torn"])
    dirt(t, t["wall steel pipe copper bay team"], 0.30, 0.45)
    # Soot at the mouth of the flare.
    s = t["steel black"] & (np.hypot(p[:, 0] - TOWER[0], p[:, 1] - TOWER[1]) < 0.4) & (z > 3.1)
    t.col[s] *= (1 - 0.6 * step(3.15, 3.42, z[s]))[:, None]
    if variant == "damaged":
        w = [(*spot(FINS[-4] + 1, 1.86), 0.80, 0.8), (*spot(FINS[-5] - 7, 2.02), 0.45, 0.7), (CONE[0] - 0.52, CONE[1] - 0.55, 1.08, 0.68, 0.8), (TANK[0], TANK[1] - 0.10, 1.34, 0.42, 0.8),
             (*COLUMNS[1], 2.12, 0.40, 0.8), (TOWER[0] + 0.15, TOWER[1] - 0.15, 1.95, 0.40, 0.7), (*CRATER, 0.0, 0.42, 0.45), (2.1, -2.45, 0.0, 0.30, 0.35)]
        broken_floor(t)
        wounds(t, t["panel wall team slab"], w, 0.62)


def breaks():
    """The cracks of the pad as lists of (x, y, half width): a few long ones between the crater, the broken edge and the
    rim, each with one or two short branches. They run in straight pieces with small turns, as concrete breaks."""
    rng = random.Random(21)
    out = []

    def run(x0, y0, x1, y1, w0, w1, branches=0):
        d = math.hypot(x1 - x0, y1 - y0)
        n = max(2, round(d / 0.21))
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        line, off = [], 0.0
        for i in range(n + 1):
            k = i / n
            off = 0.0 if i in (0, n) else 0.55 * off + rng.uniform(-0.085, 0.085)
            line.append((x0 + (x1 - x0) * k - uy * off, y0 + (y1 - y0) * k + ux * off, w0 + (w1 - w0) * k))
        out.append(line)
        for j in range(branches):
            x, y, w = line[round(n * (j + 1) / (branches + 1))]
            turn = math.atan2(uy, ux) + rng.choice((-1, 1)) * math.radians(rng.uniform(38, 62))
            long = rng.uniform(0.30, 0.62)
            run(x, y, x + long * math.cos(turn), y + long * math.sin(turn), w * 0.65, 0.0)

    x, y = CRATER
    run(x - 0.30, y - 0.35, 2.40, -2.20, 0.013, 0.012, 3)  # crater to the broken edge
    run(x + 0.10, y + 0.45, 2.55, 2.64, 0.012, 0.006, 1)
    run(x + 0.35, y - 0.20, 3.92, -0.35, 0.012, 0.006, 1)
    run(x - 0.40, y + 0.10, 1.42, 1.50, 0.010, 0.004, 2)
    run(1.86, -2.36, 1.42, -1.30, 0.012, 0.005, 1)
    run(1.40, -2.62, 0.10, -2.10, 0.011, 0.004, 1)
    return out


def broken_floor(t):
    """Dark, tapering breaks with chipped, pale lips."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    sel = t["pad"] & (t.n[:, 2] > 0.7)
    q = t.p[sel]
    q2 = q[:, :2] + 0.030 * np.stack([noise(q, 9, 3, 51 + i) - 0.5 for i in range(2)], 1)
    core, lip = np.zeros(len(q)), np.zeros(len(q))
    chips = noise(q, 13, 3, 53)
    for line in breaks():
        for (x0, y0, w0), (x1, y1, w1) in zip(line, line[1:]):
            d = np.array((x1 - x0, y1 - y0))
            k = np.clip(((q2 - (x0, y0)) @ d) / (d @ d), 0, 1)
            off = np.hypot(q2[:, 0] - x0 - k * d[0], q2[:, 1] - y0 - k * d[1])
            w = (w0 + (w1 - w0) * k) * (0.6 + 0.9 * chips) + 0.0015
            core = np.maximum(core, step(w * 1.25, w * 0.6, off))
            lip = np.maximum(lip, step(w * 4.2, w * 1.5, off) * step(0.50, 0.62, chips))
    t.col[sel] = mix(t.col[sel], rgb(196, 192, 176), 0.42 * lip)
    # Bare, pale concrete around the crater.
    far = np.hypot(q[:, 0] - CRATER[0], (q[:, 1] - CRATER[1]) / 1.15)
    t.col[sel] = mix(t.col[sel], rgb(190, 186, 170), 0.5 * step(0.72, 0.50, far + 0.5 * (chips - 0.5)))
    t.col[sel] = mix(t.col[sel], rgb(28, 26, 24), 0.90 * core)
    t.h[sel] -= 0.010 * core + 0.002 * lip
    s = t["soil"]
    c = mix(rgb(44, 38, 31), rgb(86, 74, 58), noise(t.p[s], 9, 4, 55))
    t.col[s], t.rough[s] = c * (0.8 + 0.4 * noise(t.p[s], 34, 2, 56))[:, None], 1.0
