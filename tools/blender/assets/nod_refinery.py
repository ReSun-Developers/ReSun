"""Nod Tiberium Refinery (NAREFN), 4x3 cells, after the original sprite and its ground picture (NAREFNBB); there is no render of it by Westwood.

A cone of dark plates between fourteen fins in the owner's colour under a black roof, open towards +X, where the harvester backs in over the
striped sill. Behind it the flare tower in its copper skirt, a few pump pipes and a copper ball tank; on the roof two pale columns in a low
drum of brass lattice. Measured on the sprite: px = 108 + 12 (x + y), py = 126 - 6 (y - x) - 14.7 z."""
import math
import random

import gdi_harvester as harvester
import grabber
import nod_harvester
from buildup_poses import Bone, disc, late, ramp
from kit import holed, prune, solid
from materials_nod import nod_black, nod_grime, nod_plates, nod_slab, nod_steel, nod_team, unround

NAME = "nod_refinery"
FOLDER, ART = "structures/nod", "structures/nod/nod_refinery_art.tres"
SIZE = {"": 2048, "damaged": 2048, "flame": 256, "container": 1024, "container_damaged": 1024}
VARIANTS = ("", "damaged", "flame", "container", "container_damaged")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
PARTS = ["panel", "dark", "team", "roof", "drum", "copper", "steel", "pale", "black", "cap", "duct", "pad", "strip", "bay", "lamp", "inside", "torn", "snap", "inner", "flame", "collar"] + grabber.PARTS
PARTS += [name for name in harvester.PARTS if name not in PARTS]  # for the container
BEVEL = 0.013
SHARP = 32.0
# The two lamps over the bay flash together, white and then red: 17 frames of two ticks.
CHASE = {"seconds": 34 / 15, "steps": 13, "row_delay": 0, "warm": (0.95, 0.16, 0.10), "pale": (1.0, 0.86, 0.80), "flare": (0.80, 0.09, 0.05), "deep": (0.30, 0.03, 0.02)}

CONE = (-1.49, 0.10)
MOUTH, STEP = 34.0, 22.35  # azimuth of the first fin, from one to the next; between the last and the first the bay is open
FINS = [MOUTH + STEP * i for i in range(14)]
HALF = STEP / 2
TOP, FOOT, ROOF, GROUND = 1.42, 2.62, 1.04, 0.04  # radius of the plates above and below, their heights
TIP = 2.78  # radius of the toe of a fin
# Takes the container off the harvester. Parked, it hangs half out of the bay under the front rim.
GRAB = grabber.Grabber(rail=0.885, inner=-1.34, outer=0.0, ceiling=1.055, park=-0.12)  # at full reach the stages still overlap by 0.13 and 0.15 m
TOWER, TANK, BALL = (-3.57, 0.89), (-0.90, 2.12), (0.63, 0.57)  # BALL: height of its middle, radius
COLLAR = {"radius": 0.610, "thick": 0.095, "links": 14, "rot": (0, 20, 58), "up": 0.15}
STACK = 3.50  # top of the flare tower
COLUMNS = ((-1.69, 0.19), (-1.42, 0.67))
DRUM = (-1.60, 0.55)
LAMPS = [(CONE[0] + 1.40 * math.cos(math.radians(a)), CONE[1] + 1.40 * math.sin(math.radians(a)), 1.145) for a in (-31, 14)]
PAD = [(2.55, -2.96), (3.98, -1.34), (3.98, 1.50), (2.00, 2.96), (0.50, 2.96), (-0.10, 2.52), (-0.60, 1.20), (-0.60, -1.00), (-0.30, -2.40), (-0.05, -2.96)]
WORN = ((-2.75, -1.45, 0.45, 0.42), (-0.95, -1.36, 1.10, 0.34), (0.35, 1.30, 0.55, 0.45))  # where the red is scratched: place, radius
SILL = 0.56  # where the stripes end and the dark floor of the bay begins, x
# --- Damaged ---
GAPS = {11: (1.68, 2.20), 10: (1.66, 1.98), 9: (1.78, 1.96), 8: (1.52, 1.72)}  # fin: from where to where it is gone, radii
# Holes in the plates: plate behind which fin; middle and size, in shares of its width there and of its height; seed of the outline
HOLES = {11: (-0.16, 0.60, 0.70, 0.22, 5), 10: (0.20, 0.68, 0.70, 0.19, 8), 8: (0.0, 0.55, 0.52, 0.14, 3)}
ROOF_HOLE = (-0.62, -0.44, 0.42, 0.30, 4)
# Breaks that run out of them, in the same shares: plate, half of the width at the start in metres, line
SPLITS = [(11, 0.012, [(-0.30, 0.42), (-0.12, 0.30), (-0.26, 0.17), (-0.20, 0.06)]), (11, 0.007, [(0.42, 0.50), (0.62, 0.38), (0.55, 0.28)]), (11, 0.008, [(0.30, 0.76), (0.50, 0.86), (0.44, 0.96)]),
          (10, 0.011, [(0.12, 0.54), (0.27, 0.43), (0.14, 0.31), (0.20, 0.20)]), (10, 0.007, [(-0.36, 0.72), (-0.60, 0.64), (-0.76, 0.67)]), (8, 0.010, [(0.10, 0.43), (0.28, 0.32), (0.18, 0.18)]),
          (9, 0.009, [(1.0, 0.80), (0.62, 0.74), (0.48, 0.60), (0.55, 0.48)])]
RING_GAP = (240.0, 252.0)
BREAK = [(1.30, -2.96), (1.42, -2.72), (1.66, -2.76), (1.84, -2.46), (2.16, -2.54), (2.42, -2.28), (2.74, -2.40), (2.94, -2.51)]  # the edge of the pad that broke away


def flank(r):
    """Height of the outside of the plates at the distance r from the middle."""
    return GROUND + (FOOT - r) / (FOOT - TOP) * (ROOF - GROUND)


def polar(radius, azimuth, z, center=CONE):
    a = math.radians(azimuth)
    return (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z)


def smooth(line, steps):
    """Points along a rounded line through the given ones (Catmull-Rom)."""
    import numpy as np

    p = [np.array(q, float) for q in line]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return out + [p[-2]]


def blob(x, y, rx, ry, seed, n=13):
    """Ragged outline of a break, counter-clockwise."""
    rng = random.Random(seed)
    out = []
    for i in range(n):
        a, k = math.tau * (i + rng.uniform(-0.28, 0.28)) / n, rng.uniform(0.92, 1.08) if i % 2 else rng.uniform(0.74, 0.92)
        out.append((x + rx * k * math.cos(a), y + ry * k * math.sin(a)))
    return out


def shrink(line, by):
    """The same outline, moved inwards; also for concave ones."""
    n = len(line)
    area = sum(line[i][0] * line[(i + 1) % n][1] - line[(i + 1) % n][0] * line[i][1] for i in range(n))
    out = []
    for i in range(n):
        (ax, ay), (bx, by_), (cx, cy) = line[i - 1], line[i], line[(i + 1) % n]
        d0, d1 = math.hypot(bx - ax, by_ - ay), math.hypot(cx - bx, cy - by_)
        k = math.copysign(1, area)
        n0, n1 = (-(by_ - ay) / d0 * k, (bx - ax) / d0 * k), (-(cy - by_) / d1 * k, (cx - bx) / d1 * k)
        w = by / max(0.35, 1 + n0[0] * n1[0] + n0[1] * n1[1])
        out.append((bx + (n0[0] + n1[0]) * w, by_ + (n0[1] + n1[1]) * w))
    return out


def ringed(b, center, azimuths, profile, closed=False, ends=None):
    """Like Builder.lathe, but between given azimuths: profile (radius, z, part of the band that starts here); ends: part of the end faces."""
    rows = [[b.bm.verts.new(polar(r, a, z, center)) for r, z, _ in profile] for a in azimuths]
    pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else [])
    for i, (one, two) in enumerate(pairs):
        for k in range(len(profile) - 1):
            b.face((one[k], two[k], two[k + 1], one[k + 1]), profile[k][2])
            if k and profile[k][2] != profile[k - 1][2]:
                b._seam(one[k], two[k])
        if i % 8 == 0:
            for u, v in zip(one, one[1:]):
                b._seam(u, v)
    if ends:
        for row, turned in ((rows[0], False), (rows[-1], True)):
            b.face(row[::-1] if turned else row, ends)
            for u, v in zip(row, row[1:] + row[:1]):
                b._seam(u, v)


def plank(b, line, half, part, cut=0.018):
    """Plate standing on the X axis, bevelled along its edges."""
    small = shrink(line, cut)

    def ring(points, y):
        return [(x, y, z) for x, z in points]

    with solid(b):
        b.loft([ring(small, half), ring(line, half - cut), ring(line, cut - half), ring(small, -half)], part)


def tear(p, q, rng, n=3, size=0.035):
    """Points of an uneven break from p to q, both ends included; the ones between jump to and fro along the first axis."""
    out = [p]
    for i in range(1, n + 1):
        k = (i + rng.uniform(-0.25, 0.25)) / (n + 1)
        out.append((p[0] + (q[0] - p[0]) * k + (-1) ** i * rng.uniform(0.3, 1.0) * size, p[1] + (q[1] - p[1]) * k))
    return out + [q]


def snapped(b, line, breaks, half, way=(1.0, 0.0), part="team", cut=0.014, torn="snap", seed=0, rough=0.034):
    """Plate standing on the X axis like plank(), but torn off: breaks are runs of points of the outline (see tear()) that lie on a break.
    There it has no bevel, runs unevenly through the thickness and gets the part `torn`. way: the direction of the bar in (x, z);
    half: half of its thickness, a number or a function of x."""
    rng, n, small = random.Random(900 + seed), len(line), shrink(line, cut)
    thick = half if callable(half) else (lambda x: half)
    on = {i: run for run in breaks for i in run}
    across = (-way[1], way[0])
    share = (1.0, None, 0.35, -0.35, None, -1.0)  # layers through the thickness; None: where the bevel begins
    jag = {i: [rng.uniform(-rough, rough) for _ in range(4)] for i in on}
    rows = []
    for j, k in enumerate(share):
        row = []
        for i, (x, z) in enumerate(line):
            h = thick(x)
            y = (h - cut) * (1 if j == 1 else -1) if k is None else k * h
            if i in on:
                go = jag[i][min(3, max(0, j - 1))]
                run = list(on[i])
                if j in (0, 5) and i in (run[0], run[-1]):  # follows the bevel of the edge it ends
                    other = line[run[-1] if i == run[0] else run[0]]
                    side = math.copysign(cut, (other[0] - x) * across[0] + (other[1] - z) * across[1])
                    x, z = x + across[0] * side, z + across[1] * side
                x, z = x + way[0] * go, z + way[1] * go
            elif j in (0, 5):
                x, z = small[i]
            row.append(b.bm.verts.new((x, y, z)))
        rows.append(row)
    with solid(b):
        b.face(rows[0], part)
        b.face(rows[5][::-1], part)
        for i in range(n):
            j = (i + 1) % n
            if i in on and on.get(j) is on[i]:
                for one, two in zip(rows, rows[1:]):
                    b.face((one[i], one[j], two[j], two[i]), torn)
                for k in (i, j):
                    for one, two in zip(rows, rows[1:]):
                        if k in (list(on[i])[0], list(on[i])[-1]):
                            b._seam(one[k], two[k])
                continue
            for u in (0, 4):
                b.face((rows[u][i], rows[u][j], rows[u + 1][j], rows[u + 1][i]), part)
            there = [rows[u][j] for u in ((1, 2, 3, 4) if j in on else (1, 4))]
            back = [rows[u][i] for u in ((4, 3, 2, 1) if i in on else (4, 1))]
            b.face([*there, *back], part)
        for row in (rows[0], rows[5]):
            for u, v in zip(row, row[1:] + row[:1]):
                b._seam(u, v)


def length(b, long, high, half, seed):
    """A piece torn out of a fin, along the X axis around the middle: both ends broken at a slant."""
    rng, lean = random.Random(seed), 0.05
    left = tear((-long / 2 + lean, high / 2), (-long / 2 - lean, -high / 2), rng)
    right = tear((long / 2 - 0.6 * lean, -high / 2), (long / 2 + 0.6 * lean, high / 2), rng)
    snapped(b, [*left, *right], [range(len(left)), range(len(left), len(left) + len(right))], half, seed=seed)


def lying(b, radius, azimuth, turn, long, seed):
    """Such a piece flat on the sloping plates, sunk in by two centimetres. turn: degrees in the plane of the plates."""
    slope = math.degrees(math.atan2(ROOF - GROUND, FOOT - TOP))
    lift = 0.038 / math.cos(math.radians(slope))
    with b.at(loc=polar(radius, azimuth, flank(radius / math.cos(math.radians(HALF * 0.6))) + lift), rot=(slope, 0, azimuth + 90)):
        with b.at(rot=(0, 0, turn)):
            length(b, long, 0.125, 0.052, seed)


def fin(b, index, gap=None):
    turn = FINS[index]
    top = lambda r: flank(r) + 0.125  # noqa: E731
    head = [(1.36, 0.93), None, (1.50, top(1.50)), (1.46, 1.12), (1.36, 1.12)]
    toe = [(2.52, 0.0), (TIP, 0.0), (TIP - 0.02, 0.080), (2.60, top(2.60))]
    with b.at(loc=(*CONE, 0), rot=(0, 0, turn)):
        if index in (0, 13):
            # Beside the bay the fin is a wall down to the ground, with the beam on top of it.
            plank(b, [(1.27, 0.02), (2.46, 0.02), (1.42, 0.92), (1.27, 0.96)], 0.045, "bay", 0.012)
            plank(b, [(1.34, 0.93), (2.24, flank(2.24) - 0.06), (2.52, 0.0), (TIP + 0.03, 0.0), (TIP, 0.10), (2.62, top(2.62)), (1.52, top(1.52)), (1.47, 1.125), (1.34, 1.125)], 0.070, "team")
        elif gap:
            r0, r1 = gap
            rng, way = random.Random(60 + index), (0.72, -0.69)
            place = lambda r, up: (r, flank(r) + up)  # noqa: E731
            # Both ends torn off at a slant, one longer above, the other below.
            rough = tear(place(r0 - 0.07, -0.03), place(r0 + 0.05, 0.125), rng)
            snapped(b, [head[0], *rough, *head[2:]], [range(1, 1 + len(rough))], 0.053, way, seed=index)
            rough = tear(place(r1 + 0.09, 0.125), place(r1 - 0.03, -0.03), rng)
            snapped(b, [*rough, *toe], [range(len(rough))], 0.053, way, seed=index + 20)
        else:
            plank(b, [head[0], (2.24, flank(2.24) - 0.05), *toe, *head[2:]], 0.053, "team")
        if index not in (0, 13):
            b.box((TIP - 0.05, 0, 0.030), (0.22, 0.19, 0.06), "steel", taper=0.020)


def plate_frame(index):
    """Frame of the plate behind a fin: (across, share of the height, above) to a place; and half its width at a share."""
    import numpy as np

    a = math.radians(FINS[index] + HALF)
    chord = math.cos(math.radians(HALF))
    out, side = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
    run, rise = (FOOT - TOP) * chord, ROOF - GROUND
    n = (out * rise + np.array((0, 0, run))) / math.hypot(rise, run)
    reach = lambda v: (FOOT + (TOP - FOOT) * v) * chord  # noqa: E731
    return (lambda u, v, w: tuple(np.array((*CONE, GROUND + rise * v)) + out * reach(v) + side * u + n * w)), (lambda v: reach(v) * math.tan(math.radians(HALF)))


GAP = (0.155, 0.075)  # black joint beside the fins, from the middle of the fin: wide where the player looks into it


def panel(b, index, hole=None):
    """One plate of the cone, standing a little off the dark cone behind it; a black joint beside each fin, wide on its right."""
    put, half = plate_frame(index)
    line = lambda low, high, more: [(-half(low) + GAP[0] + more, low), (half(low) - GAP[1] - more, low), (half(high) - GAP[1] - more, high), (-half(high) + GAP[0] + more, high)]  # noqa: E731
    outer = line(0.0, 0.975, 0.0)
    if hole:
        cut = [(u * (half(v) - 0.12), v) for u, v in blob(*hole)]
        holed(b, put, outer, cut, "panel", 0.035)
        with solid(b):
            b.loft([[put(u, v, w) for u, v in outer] for w in (-0.035, 0.0)], "panel", floor=False, cap=False)
        return
    with solid(b):
        b.loft([[put(u, v, -0.035) for u, v in outer], [put(u, v, -0.004) for u, v in outer], [put(u, v, 0.012) for u, v in line(0.010, 0.968, 0.016)]], "panel", floor=False)


def cone(b, damaged):
    b.bone = "fins"
    for i in range(14):
        fin(b, i, GAPS.get(i) if damaged else None)
    b.bone = "panels"
    for i in range(13):
        panel(b, i, HOLES.get(i) if damaged else None)
    behind = [(FOOT - 0.05, 0.02, "dark"), (TOP - 0.06, 1.00, "dark")]
    if not damaged:
        ringed(b, CONE, FINS, behind)
        return
    for i in range(13):
        if i not in HOLES:
            ringed(b, CONE, FINS[i:i + 2], behind)
    # What is seen through the holes: floor, the wall of the bay, burnt rafters.
    ringed(b, CONE, FINS, [(2.58, 0.02, "inside"), (1.70, 0.03, "inside"), (1.22, 0.98, "inside")])
    for a, r0, r1, z0, z1, turned in ((296, 1.25, 2.34, 0.90, 0.12, -9), (284, 1.25, 2.20, 0.82, 0.34, 9), (272, 1.25, 2.10, 0.86, 0.30, -9), (222, 1.27, 2.25, 0.80, 0.16, 5)):
        b.beam(polar(r0, a, z0), polar(r1, a + turned, z1), 0.075, 0.06, "torn")


def roof(b, damaged):
    b.bone = "roof"
    x, y = CONE
    if damaged:
        put = lambda u, v, w: (x + u, y + v, 1.095 - 0.027 * math.hypot(u, v) + w)  # noqa: E731
        rim = [(1.36 * math.cos(math.tau * i / 32), 1.36 * math.sin(math.tau * i / 32)) for i in range(32)]
        holed(b, put, rim, blob(*ROOF_HOLE), "roof", 0.045)
        b.lathe((x, y, 0), [(1.30, 0.70, "inside"), (0.0, 0.72, "inside")], 14)
        b.beam((x - 1.15, y - 0.52, 0.99), (x - 0.05, y - 0.50, 0.95), 0.08, 0.06, "torn")
        b.beam((x - 0.52, y - 0.05, 0.98), (x - 0.60, y - 0.95, 0.84), 0.07, 0.06, "torn")
    else:
        b.lathe((x, y, 0), [(1.36, 1.058, "roof"), (0.62, 1.085, "roof"), (0.0, 1.092, "roof")], 32)
    b.bone = "fins"
    profile = [(1.355, 0.955, "dark"), (1.41, 0.985, "team"), (1.465, 1.025, "team"), (1.465, 1.105, "team"), (1.435, 1.142, "team"), (1.36, 1.142, "team"), (1.325, 1.115, "team"), (1.325, 1.05, "team")]
    every = [360 / 32 * i for i in range(32)]
    if damaged:
        lo, hi = RING_GAP
        ringed(b, CONE, [hi] + [a for a in every if a > hi + 3] + [a + 360 for a in every if a < lo - 3] + [lo + 360], profile, ends="torn")
        # The piece that is gone hangs over the edge.
        lying(b, 1.62, 246, 14, 0.27, 3)
    else:
        ringed(b, CONE, every, profile, closed=True)
    for px, py, pz in LAMPS:
        b.lathe((px, py, pz - 0.02), [(0.100, 0.0, "team"), (0.092, 0.050, "team"), (0.070, 0.055, "lamp"), (0.062, 0.095, "lamp"), (0.035, 0.122, "lamp"), (0.0, 0.130, "lamp")], 12)
    columns(b, damaged)


def hat(z, r=0.14, wide=0.24):
    """A black ring round a pipe with a pale cone above it, from the underside up."""
    return [(r, z - 0.035, "black"), (wide - 0.02, z - 0.035, "black"), (wide, z - 0.015, "black"), (wide, z + 0.020, "black"), (wide - 0.015, z + 0.035, "pale"), (r + 0.004, z + 0.105, "pale")]


def lattice(b):
    """Low round fence of brass at the foot of the columns: two rings, and between them bars that stand like triangles in front of a black wall."""
    n = 18
    b.lathe((*DRUM, 0), [(0.572, 1.04, "black"), (0.545, 1.24, "black")], 2 * n)
    b.lathe((*DRUM, 0), [(0.665, 1.04, "drum"), (0.665, 1.085, "drum"), (0.650, 1.10, "drum"), (0.575, 1.10, "drum")], 2 * n)
    b.lathe((*DRUM, 0), [(0.545, 1.235, "drum"), (0.625, 1.235, "drum"), (0.635, 1.25, "drum"), (0.625, 1.285, "drum"), (0.555, 1.285, "drum"), (0.540, 1.27, "black"), (0.540, 1.11, "roof"), (0.0, 1.12, "roof")], 2 * n)
    at = lambda k, r, z: (DRUM[0] + r * math.cos(math.tau * k / n), DRUM[1] + r * math.sin(math.tau * k / n), z)  # noqa: E731
    for k in range(n):
        for side in (-0.5, 0.5):
            b.beam(at(k + side, 0.632, 1.085), at(k, 0.608, 1.25), 0.040, 0.042, "drum")


def columns(b, damaged):
    """Drum of brass lattice, two pale columns, cross pipes and the black pipe that runs down beside the tall one."""
    b.bone = "columns"
    lattice(b)
    (x0, y0), (x1, y1) = COLUMNS
    low = [(0.14, 1.10, "pale"), *hat(1.50), *hat(2.00), (0.140, 2.24, "pale"), (0.125, 2.36, "pale"), (0.085, 2.42, "black"), (0.075, 2.48, "black"), (0.0, 2.49, "black")]
    tall = [(0.19, 1.10, "black"), (0.19, 1.14, "black"), (0.14, 1.16, "pale"), (0.14, 2.76, "pale"), (0.120, 2.84, "black"), (0.095, 2.90, "black"), (0.0, 2.91, "black")]
    px, py = -1.335, 1.085
    band = lambda z: b.lathe((x1, y1, 0), [(0.14, z - 0.02, "black"), (0.165, z - 0.015, "black"), (0.165, z + 0.015, "black"), (0.14, z + 0.02, "black")], 16)  # noqa: E731
    pipe = 0.050
    if damaged:
        cut = 7  # above the lower hat
        b.lathe((x0, y0, 0), low[:cut] + [(0.142, 1.80, "torn"), (0.11, 1.78, "inside"), (0.10, 1.60, "inside"), (0.0, 1.60, "inside")], 16)
        rng = random.Random(12)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[-49:]:  # the edge of the stump is ragged
            if v.co.z > 1.77:
                v.co.z -= rng.uniform(0.0, 0.085)
        # Its head sits askew on the stump.
        with b.at(loc=(x0 - 0.050, y0 - 0.035, 1.77), rot=(6, -15, 0)):
            b.lathe((0, 0, -1.90), [(0.0, 1.90, "inside"), (0.10, 1.90, "torn"), (0.14, 1.92, "pale"), *low[cut:]], 16)
        b.lathe((x1, y1, 0), [*tall[:3], (0.14, 2.10, "torn"), (0.11, 2.08, "inside"), (0.10, 1.85, "inside"), (0.0, 1.85, "inside")], 16)
        band(1.52)
        b.tube([(px, py, 1.05), (px, py, 1.72), (px + 0.02, py - 0.03, 1.80)], pipe, 8, "black", cap=True)
        return
    b.lathe((x0, y0, 0), low, 16)
    b.lathe((x1, y1, 0), tall, 16)
    b.tube([*smooth([(px, py, 1.05), (px, py, 2.62), (px - 0.012, py - 0.06, 2.77), (px - 0.05, py - 0.22, 2.82), (x1, y1, 2.80)], 2)], pipe, 8, "black")
    b.lathe((px, py, 0), [(pipe, 2.40, "black"), (0.085, 2.44, "black"), (0.085, 2.68, "black"), (pipe, 2.72, "black")], 10)
    for z in (1.52, 2.24):
        band(z)
    b.tube([(x0, y0, 2.24), (x1, y1, 2.24)], 0.04, 8, "black")
    b.tube([(x1, y1, 1.52), (px, py, 1.52)], 0.035, 8, "black")


def tower(b, damaged):
    """Flare tower: copper skirt with a scalloped lip, the pale stack that comes out of it, the black pipe beside it."""
    x, y = TOWER
    b.bone = "skirt"
    first = len(b.bm.verts)
    b.lathe((x, y, 0), [(0.54, 0.0, "steel"), (0.54, 0.14, "steel"), (0.50, 0.17, "copper"), (0.455, 0.72, "copper"), (0.385, 1.36, "copper"), (0.300, 1.98, "copper"), (0.265, 1.98, "copper"), (0.265, 1.40, "copper")], 22)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(v.co.z - 1.98) < 0.01:
            # Two scallops, one towards the player.
            v.co.z -= 0.20 * max(0.0, math.cos(2 * (math.atan2(v.co.y - y, v.co.x - x) + math.pi / 4))) ** 1.5
    # Grey duct from the skirt down to the cone.
    b.tube(smooth([(x + 0.10, y - 0.08, 1.24), (-3.16, 0.60, 1.34), (-2.93, 0.42, 1.24), (-2.79, 0.32, 0.96), (-2.72, 0.26, 0.55)], 3), 0.150, 16, "duct")
    b.bone = "stack"
    top = [(0.162, 3.30, "pale"), (0.145, 3.40, "black"), (0.125, 3.43, "black"), (0.125, STACK, "black"), (0.095, STACK, "inside"), (0.085, STACK - 0.10, "inside"), (0.0, STACK - 0.10, "inside")]
    b.lathe((x, y, 0), [(0.16, 1.45, "pale"), *hat(2.52, 0.16, 0.255), *hat(3.00, 0.16, 0.255), *top], 18)
    px, py = -3.27, 1.19
    b.tube(smooth([(px, py, 0.05), (px, py, 3.10), (px, py, 3.34), (px - 0.05, py - 0.05, 3.46), (px - 0.13, py - 0.13, 3.42), (x + 0.09, y + 0.09, 3.32)], 2), 0.055, 8, "black")
    b.lathe((px, py, 0), [(0.055, 2.84, "black"), (0.100, 2.89, "black"), (0.100, 3.28, "black"), (0.055, 3.33, "black")], 12)
    for z, r in ((2.52, 0.24), (3.00, 0.24), (1.62, 0.33), (0.90, 0.42)):
        b.beam((x + r * 0.62, y + r * 0.62, z), (px + 0.02, py + 0.02, z), 0.10, 0.055, "black")


def pumps(b):
    """The pale pipes behind the cone, on a low drum."""
    b.bone = "pumps"
    b.lathe((-3.62, 0.00, 0), [(0.33, 0.0, "steel"), (0.33, 0.42, "steel"), (0.30, 0.47, "steel"), (0.0, 0.47, "steel")], 16)
    for x, y, body, high in ((-3.76, -0.12, 1.02, 1.52), (-3.58, 0.02, 0.96, 1.36)):
        b.lathe((x, y, 0), [(0.105, 0.45, "steel"), (0.105, 0.52, "cap"), (0.085, 0.54, "cap"), (0.085, body, "cap"), (0.050, body + 0.05, "duct"), (0.050, high, "duct"), (0.030, high, "inside"), (0.0, high - 0.02, "inside")], 12)
    b.tube(smooth([(-3.46, 0.18, 0.40), (-3.46, 0.18, 1.45), (-3.48, 0.28, 1.62), (-3.52, 0.62, 1.66)], 2), 0.045, 8, "duct")


def links(b, which, closed=False):
    """Links of the tank's collar around the origin, each a thick bead between two necks; numbers count around the ring."""
    turn = math.tau / COLLAR["links"]
    rows = []
    for k in which:
        for at, thick in ((0.0, 0.72), (0.10, 1.0), (0.50, 1.02), (0.90, 1.0), *(() if closed else ((1.0, 0.72),))):
            a = (k + at) * turn
            tube = COLLAR["thick"] * thick
            ring = [(COLLAR["radius"] + tube * math.cos(c), tube * math.sin(c)) for c in (math.tau * i / 8 for i in range(8))]
            rows.append([b.bm.verts.new((q * math.cos(a), q * math.sin(a), h)) for q, h in ring])
    with solid(b):
        for lo, hi in zip(rows, rows[1:] + ([rows[0]] if closed else [])):
            for i in range(8):
                j = (i + 1) % 8
                b.face((lo[i], lo[j], hi[j], hi[i]), "collar")
            b._seam(lo[4], hi[4])
        if not closed:
            for row in (rows[0], rows[-1]):
                b.face(row, "snap")
                for i in range(8):
                    b._seam(row[i], row[(i + 1) % 8])


def tank(b, damaged):
    x, y = TANK
    z, r = BALL
    b.bone = "tank"
    # The collar of links leans outwards: high at the building, low outside.
    with b.at(loc=(x, y, z + COLLAR["up"]), rot=COLLAR["rot"]):
        links(b, range(12, 24) if damaged else range(14), closed=not damaged)
    if damaged:
        b.bone = "pad"
        with b.at(loc=(-0.22, 2.42, 0.115), rot=(4, 0, 200)):
            with b.at(loc=(-COLLAR["radius"], 0, 0)):
                links(b, (0,))
        b.bone = "tank"
    b.lathe((x, y, 0), [(0.46, 0.0, "steel"), (0.46, 0.20, "steel"), (0.41, 0.24, "steel")], 18)
    ball = [(r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)), "copper") for a in range(-48, 61, 12)]
    lid = [(0.285, 0.0, "steel"), (0.285, 0.045, "steel"), (0.260, 0.055, "cap"), (0.260, 0.205, "cap"), (0.235, 0.230, "cap"), (0.0, 0.240, "cap")]
    if damaged:
        up = z + r * math.sin(math.radians(60))
        first = len(b.bm.verts)
        b.lathe((x, y, 0), [*ball[:-1], (r * 0.5, up, "torn"), (0.235, up - 0.02, "inside"), (0.30, z + 0.20, "inside"), (0.0, z + 0.15, "inside")], 24)
        rng = random.Random(9)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[first:]:
            if v.co.z > up - 0.03:  # the lip is torn open, deepest towards the player
                k = 0.5 + 0.5 * math.cos(math.atan2(v.co.y - y, v.co.x - x) + math.pi / 4)
                v.co.z -= (0.03 + 0.13 * k) * rng.uniform(0.2, 1.0)
                v.co.x, v.co.y = (c + (q - c) * rng.uniform(0.92, 1.16) for q, c in ((v.co.x, x), (v.co.y, y)))
        b.bone = "pad"
        with b.at(loc=(-0.34, 2.64, 0.06), rot=(10, 11, 30)):
            b.lathe((0, 0, 0), lid[1:], 18)
        return
    b.lathe((x, y, 0), ball + [(0.0, z + r * 0.94, "copper")], 24)
    b.lathe((x, y, z + r * 0.86), lid, 18)


def bay(b):
    """Back wall and buffers between the two walls of the mouth; the floor stays free."""
    b.bone = "panels"
    # A garage under the roof, deep enough to swallow the container.
    b.box((-1.51, 0.04, 0.53), (0.12, 1.62, 1.00), "bay")
    for y in (-0.745, 0.825):
        b.box((-0.935, y, 0.53), (1.15, 0.07, 1.00), "bay")
    b.box((-1.41, 0.04, 0.52), (0.10, 0.86, 0.60), "steel", floor=True)
    for y in (-0.18, 0.26):
        b.tube([(-1.38, y, 0.16), (-1.22, y, 0.16)], 0.09, 12, "black", cap=True)
    GRAB.fixed(b)


def floor(b, damaged):
    b.bone = "pad"
    line = PAD if not damaged else [PAD[-1], *BREAK, *PAD[1:-1]]
    b.loft([[(x, y, z) for x, y in q] for q, z in ((line, 0.0), (line, 0.024), (shrink(line, 0.022), 0.035))], "pad", floor=False)
    if damaged:
        for outline, at, rot in (([(1.36, -2.94), (1.88, -2.95), (1.84, -2.54), (1.67, -2.80), (1.45, -2.76)], 0.014, (-5, 3, 2)),
                                 ([(1.96, -2.95), (2.52, -2.93), (2.80, -2.58), (2.70, -2.46), (2.44, -2.35), (2.18, -2.62), (1.94, -2.58)], 0.020, (-6, -3, -3)),
                                 ([(2.62, -2.94), (2.86, -2.70), (2.78, -2.60), (2.58, -2.78)], 0.012, (4, 7, -8))):
            cx, cy = (sum(q[i] for q in outline) / len(outline) for i in (0, 1))
            here = [(x - cx, y - cy) for x, y in outline]
            with b.at(loc=(cx, cy, at), rot=rot):
                b.loft([[(x, y, z) for x, y in q] for q, z in ((here, 0.0), (here, 0.030), (shrink(here, 0.014), 0.037))], "pad", floor=False)
    b.bone = "strip"
    # The sill of the bay: a plate one centimetre above the pad.
    strip = [(1.50, -1.85), (1.50, 1.82), (0.76, 1.55), (-0.15, 0.95), (-0.36, 0.84), (-1.46, 0.84), (-1.46, -0.76), (-0.36, -0.76), (-0.15, -0.85), (0.72, -1.46)]
    b.loft([[(x, y, 0.02) for x, y in strip], [(x, y, 0.045) for x, y in strip]], "strip", floor=False)


def debris(b):
    b.bone = "pad"
    rng = random.Random(4)
    for x, y, s, part in ((-2.10, -2.72, 0.12, "panel"), (-1.12, -2.74, 0.15, "panel"), (-0.70, -2.66, 0.09, "torn"), (-1.55, -2.84, 0.08, "team"), (-2.72, -2.42, 0.08, "panel"), (3.02, -2.62, 0.09, "pad"), (1.52, -2.80, 0.06, "pad")):
        b.box((x, y, 0.01 + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=rng.uniform(0, 90), taper=s * 0.17)
    # Lengths of the fins that slid down: one on the plates, one on the ground.
    lying(b, 2.40, 270, -13, 0.50, 50)
    for loc, rot, long in ((polar(2.78, 291, 0.055), (0, 4, 32), 0.40),):
        with b.at(loc=loc, rot=rot):
            length(b, long, 0.125, 0.052, round(long * 100))


def body(b, damaged):
    floor(b, damaged)
    cone(b, damaged)
    bay(b)
    roof(b, damaged)
    tower(b, damaged)
    pumps(b)
    tank(b, damaged)
    if damaged:
        debris(b)
    prune(b, ("pad", "strip", "inside", "duct", "roof"))  # the roof lies open before the columns come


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
        b.glow((x + 0.07, y - 0.07, z + 0.08), (0.612, -0.612, 0.5), 0.40, 0.32, 0)


def buildup():
    zero = (*CONE, 0.02)

    def grow(start, end):
        """Unfolds from flat on the ground."""

        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            return (0, 0, 0), 0, (1, 1, max(0.03, ramp(f, start, end, "smooth")))

        return pose

    panels = grow(1.6, 4.2)

    def lid(f):
        """The roof lies on the plates while they unfold, so that nobody looks into them."""
        at, _, (_, _, s) = panels(f)
        return (0, 0, at[2] - 1.04 * (1 - s)), 0, (1, 1, 1)

    return 20, {"fins": Bone(zero, grow(1, 3.4)), "panels": Bone(zero, panels), "strip": Bone((0.4, 0, 0), disc(2.6, 3.6)), "skirt": Bone((0, 0, 0), late(2.05, 1.8, 4.4)), "roof": Bone((*CONE, 0), lid),
                "stack": Bone((0, 0, 0), late(1.75, 5.4, 10.5)), "pumps": Bone((0, 0, 0), late(1.60, 4.5, 9)), "columns": Bone((0, 0, 0), late(1.80, 9.5, 14.5)), "tank": Bone((0, 0, 0), late(1.60, 11.5, 15)),
                "pad": Bone((1.9, 0, 0), disc(13.0, 17.0))}


# --- Paint ---

def nod_copper(t, sel, tone=0.0, dirt=1.0, seed=0):
    """Beaten copper of tanks and skirts: red-brown with a dull shine, lighter where it is rubbed, olive dust in ragged fields, dark runs.
    tone: L up or down. For parts that go through finish()."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    big, fine = noise(p, 2.2, 4, 300 + seed), noise(p, 30, 3, 301 + seed)
    c = mix(rgb(112, 68, 52), rgb(160, 102, 80), step(0.30, 0.70, big))
    c = mix(c, rgb(176, 122, 98), 0.55 * step(0.52, 0.64, noise(p, 5.0, 5, 302 + seed)))
    t.col[sel] = m.shade(c, tone + 9 * (fine - 0.5) + 7 * (noise(p, (16, 16, 3), 3, 303 + seed) - 0.5))
    t.rough[sel], t.metal[sel] = 0.40 + 0.25 * (noise(p, 6, 3, 304 + seed) - 0.5), 0.0
    m.smudge(t, sel, "gdi_olive", 0.55 * dirt * step(0.50, 0.66, noise(p, 3.4, 5, 305 + seed)))
    m.smudge(t, sel, "gap", 0.45 * dirt * step(0.54, 0.70, noise(p * np.array((1, 1, 0.16), np.float32), 8, 4, 306 + seed)))
    t.h[sel] += 0.004 * noise(p, 7, 3, 307 + seed)


def fissures(t, sel, q, lines, core, lit, seed=0):
    """Breaks in concrete or plate, not drawn lines: angular, wide where they start, a hair at the end, closed here and there, dark inside; one
    lip is chipped and catches the light in places, small flakes have come off beside them. sel: indices of the texels; q: their
    places in the plane of the lines, metres; lines: (half of the width at the start, points); core: colour inside; lit: strength of the lip."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    rng = random.Random(seed)
    flat = np.stack([q[:, 0], q[:, 1], q[:, 0] * 0], 1).astype(np.float32)
    dark, lip, flake = (np.zeros(len(q), np.float32) for _ in range(3))
    wild, fine = noise(flat, 13, 3, 330 + seed), noise(flat, 45, 2, 331 + seed)
    for wide, points in lines:
        corners = [points[0]]
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            d, at = math.hypot(bx - ax, by - ay), 0.0
            while at < d:
                at += rng.uniform(0.025, 0.095)
                k, off = min(1.0, at / d), rng.uniform(-0.022, 0.022) * (at < d)
                corners.append((ax + (bx - ax) * k - (by - ay) / d * off, ay + (by - ay) * k + (bx - ax) / d * off))
        size = [math.dist(a, c) for a, c in zip(corners, corners[1:])]
        total, done = sum(size), 0.0
        best, side, share = np.full(len(q), 9.0), np.zeros(len(q)), np.zeros(len(q))
        for a, c, d in zip(corners, corners[1:], size):
            if d < 1e-4:
                continue
            ux, uy = (c[0] - a[0]) / d, (c[1] - a[1]) / d
            along = np.clip((q[:, 0] - a[0]) * ux + (q[:, 1] - a[1]) * uy, 0, d)
            px, py = q[:, 0] - a[0] - along * ux, q[:, 1] - a[1] - along * uy
            far = np.hypot(px, py)
            near = far < best
            best, side, share = np.where(near, far, best), np.where(near, px + py, side), np.where(near, (done + along) / total, share)
            done += d
        share = np.minimum(share, 1)
        w = wide * (1 - share) ** 1.2 * (0.35 + 1.3 * step(0.30, 0.70, wild)) + 0.0016
        w = np.where((share > 0.30) & (wild < 0.40), 0.0008, w)  # closed for a stretch
        dark = np.maximum(dark, step(w + 0.0025, w - 0.0015, best) * np.minimum(1, 0.45 + w / 0.006))
        more = 0.007 + 0.012 * wild
        lip = np.maximum(lip, (side > 0) * step(w + more, w + 0.4 * more, best) * step(0.48, 0.58, wild) * (1 - share))
        flake = np.maximum(flake, step(0.002, -0.002, best - (0.030 * (1 - 0.6 * share) * step(0.58, 0.72, wild) + 0.012 * (fine - 0.5))) * (wild > 0.60))
    m.darken(t, sel, 7 * flake * (1 - lip))
    m.darken(t, sel, -11 * lit * lip * (0.5 + fine))
    t.col[sel] = mix(t.col[sel], rgb(*core), 0.94 * dark)
    t.h[sel] -= 0.007 * dark + 0.002 * flake
    t.rough[sel] = np.maximum(t.rough[sel], 0.85 * dark)


def torn_steel(t, sel, much=1.0):
    """Edges where steel has torn: dull and dark, grey only in spots, some rust; never a pale line. much: how much of it is bare."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    m.coat(t, sel, "gap", 3)
    bare = step(0.46, 0.62, noise(p, 19, 4, 340)) * (0.55 + 0.45 * noise(p, 60, 2, 341))
    t.col[sel] = mix(t.col[sel], rgb(96, 92, 86), 0.85 * much * bare)
    m.smudge(t, sel, "rust", 0.40 * step(0.54, 0.66, noise(p, 7, 4, 9)))
    t.metal[sel], t.rough[sel] = 0.2 * np.float32(much), 0.8


def worn_team(t, sel, tone, spots, seed=0, low=None):
    """nod_team(), but calm: its scratches and chips only in the given clusters, [(x, y, z, radius)], a few per building. Elsewhere the owner's
    colour is only faded, scuffed and streaked by rain. In the game with a red owner: L 38 to 46, C 58 to 66."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    fields = ("col", "team", "rough", "h")
    before = t.h[sel].copy()
    nod_team(t, sel, tone, 0.8, seed, low)
    worn = [getattr(t, name)[sel].copy() for name in fields]
    t.h[sel] = before
    m.coat(t, sel, "team", tone, seed)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.rough[sel] = 0, np.clip(t.rough[sel] + 0.18, 0.45, 0.8)
    p, side = t.p[sel], step(0.8, 0.5, np.abs(t.n[sel, 2]))
    fade = 12 * step(0.44, 0.60, noise(p, 2.6, 5, 320 + seed)) + 24 * (noise(p, 24, 3, 321 + seed) - 0.5) + 18 * (noise(p, 7, 4, 322 + seed) - 0.5)
    fade += side * 18 * step(0.52, 0.66, noise(p, (15, 15, 1.5), 3, 323 + seed)) + 16 * step(0.58, 0.68, noise(p, 11, 5, 324 + seed)) + 14 * (noise(p, 55, 2, 326 + seed) - 0.5)
    m.darken(t, sel, fade)
    if low is not None:
        w = 0.5 * step(0.14, 0.0, low + 0.16 * (noise(p, 9, 4, 287) - 0.5))
        t.col[sel] = mix(t.col[sel], rgb(70, 64, 54), w)
    w = np.zeros(len(p), np.float32)
    for *at, far in spots:
        w = np.maximum(w, step(far, 0.55 * far, np.linalg.norm(p - np.array(at), axis=1) + far * (noise(p, 5, 3, 325 + seed) - 0.5)))
    for name, field in zip(fields, worn):
        now = getattr(t, name)
        now[sel] = mix(now[sel], field, w)


def paint_flame(t):
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, s = t.p, t["flame"]
    z = p[:, 2] - STACK
    k = step(-0.05, 0.75, z + 0.25 * (noise(p, 7, 3, 4) - 0.5))
    c = mix(np.broadcast_to(rgb(255, 214, 120), (len(p), 3)), rgb(232, 96, 22), step(0.0, 0.5, k))
    c = mix(c, rgb(120, 26, 10), step(0.5, 1.0, k))
    t.col[s], t.glow[s], t.rough[s] = (c * 0.35)[s], c[s], 1.0


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if variant == "flame":
        return paint_flame(t)
    damaged = variant.endswith("damaged")
    if variant.startswith("container"):
        grabber.load_paint(t, nod_harvester.livery, (112, 112, 114))
        return grabber.paint(t, (72, 73, 79), (176, 38, 30), worn=damaged)
    p, n = t.p, t.n
    x, y, z = p.T
    dx, dy = x - CONE[0], y - CONE[1]
    r, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx)) % 360
    unround(t)
    # The buildup shows these before the parts stand there whose shade is baked into them.
    for names, least in (("roof", 0.6), ("panel", 0.75), ("copper", 0.7), ("strip", 0.55)):
        t.ao[t[names]] = np.maximum(t.ao[t[names]], least)
    t.ao[t["pad"]] = 1.0

    # Plates of the cone: each its own shade of one dark skin, olive and ochre dust at the foot.
    s = t["panel"]
    index = np.floor(((a - MOUTH) % 360) / STEP)
    local = np.radians((a - MOUTH) % STEP - HALF) * r  # metres from the middle of the plate
    u, v = np.radians(a[s]) * 2.0, (z[s] - GROUND) * math.hypot(1, FOOT - TOP)
    nod_plates(t, s, u, v, (), base=PLATE_TONE, seed=2)
    nod_grime(t, s, u, -v, k=0.8, seed=3, broad=4.0)
    m.darken(t, s, 3.0 * (((index[s] * 0.618) % 1) - 0.5) - 9 * step(1.2, 0.1, z[s]))  # takes back the dark foot of finish()
    climb = z[s] + 0.42 * (noise(p[s], 2.6, 5, 31) - 0.5) + 0.10 * (noise(p[s], 15, 3, 32) - 0.5)
    dust = step(0.34, 0.10, climb) * (0.35 + 0.65 * step(0.36, 0.60, noise(p[s], 1.3, 2, 33)))
    t.col[s] = mix(t.col[s], mix(rgb(106, 99, 66), rgb(142, 122, 74), noise(p[s], 5, 4, 34)), 0.72 * dust)
    t.rough[s] = np.clip(t.rough[s] + 0.22 + 0.2 * dust, 0, 0.95)
    m.darken(t, s, 9 * step(0.16, 0.0, np.abs(local[s] + np.radians(HALF) * r[s] * math.cos(math.radians(HALF))) - GAP[0] + 0.02))  # soft shade out of the wide joint

    # Roof: tar, nearly black, with grit in it.
    s = t["roof"]
    nod_steel(t, s, "machinery", ROOF_TONE, 0.8)
    m.retint(t, s, to=(80, 1.5))
    m.darken(t, s, -13 * step(0.60, 0.74, noise(p[s], 24, 3, 41)) - 5 * step(0.50, 0.66, noise(p[s], 2.1, 5, 42)) + 8 * step(0.60, 0.70, noise(p[s], 17, 3, 43)))
    m.smudge(t, s, "stain", 0.14 * step(0.62, 0.72, noise(p[s], 9, 4, 44)) * step(0.45, 0.62, noise(p[s], 1.6, 3, 45)))
    t.rough[s], t.metal[s] = 0.95, 0
    t.h[s] += 0.006 * noise(p[s], 30, 3, 46)
    d = np.hypot(x[s] - DRUM[0], y[s] - DRUM[1])
    m.darken(t, s, -10 * step(0.56, 0.50, d))  # the floor in the drum is lighter
    roof_vents(t, s & (np.hypot(x - DRUM[0], y - DRUM[1]) > 0.7), dx, dy)

    nod_steel(t, t["steel"], "machinery", 2)
    nod_steel(t, t["duct"], "nod_dark", 0)
    collar(t, t["collar"])
    for name, tone in (("pale", PALE_TONE), ("cap", CAP_TONE)):
        s = t[name]
        nod_steel(t, s, "steel", tone, 1.2, 0.36)
        m.smudge(t, s, "gap", 0.40 * step(0.52, 0.68, noise(p[s] * np.array((1, 1, 0.10), np.float32), 13, 4, 51)))
        m.smudge(t, s, "stain", 0.16 * step(0.56, 0.68, noise(p[s], 7, 4, 52)))
    nod_copper(t, t["copper"] & (x < -2.7), COPPER_TONE[0])
    nod_copper(t, t["copper"] & (x > -2.7), COPPER_TONE[1], 0.8, 5)
    for s, low, high in ((t["copper"] & (x < -2.7), 0.2, 1.8), (t["copper"] & (x > -2.7), 0.1, 0.9)):
        m.smudge(t, s, "gdi_olive", 0.5 * step(0.55, 0.0, (z[s] - low) / (high - low) + 0.5 * (noise(p[s], 3, 4, 53) - 0.5)))

    # Walls of the bay: black above, brown-red primer low down, as in the sprite.
    s = t["bay"]
    nod_steel(t, s, "machinery", -10, 0.6, 0.7)
    prime = step(0.40, 0.36, z[s] + 0.05 * (noise(p[s], 5, 4, 7) - 0.5)) * (x[s] > -0.35)
    t.col[s] = mix(t.col[s], rgb(124, 50, 36) * (0.72 + 0.56 * noise(p[s], 6, 4, 8))[:, None], 0.92 * prime)
    m.smudge(t, s, "gap", 0.55 * step(0.50, 0.68, noise(p[s] * np.array((1, 1, 0.2), np.float32), 8, 4, 9)))

    # Brass of the fence round the columns.
    s = t["drum"]
    t.ao[s] = np.maximum(t.ao[s], 0.5)
    nod_steel(t, s, "gdi_main", 2)
    m.retint(t, s, to=(82, 24))
    m.darken(t, s, 16 * (noise(p[s], 14, 4, 54) - 0.5) + 10 * step(0.5, 0.66, noise(p[s], 5, 3, 55)))

    m.chips(t, t["panel"] & ~(damaged & np.isin(index, list(HOLES))), size=0.8)  # the frayed plates have edges everywhere
    m.finish(t, t["panel roof steel duct pale cap copper bay drum collar"])
    worn_team(t, t["team"], TEAM_TONE, WORN, 1, z[t["team"]])
    # The sides turned away from the light are nearly black in the sprite; the light of the game leaves them grey.
    away = (n[:, 0] + n[:, 1]) * math.sqrt(0.5)  # 1: faces the right edge of the screen
    for s, much, lo, hi in ((t["copper"] & (x < -2.7), 22, -0.05, 0.65), (t["copper"] & (x > -2.7), 17, -0.05, 0.65), (t["collar"], 11, 0.0, 0.8), (t["panel"] & (index == 0), 21, 0.1, 0.4), (t["team"] & (np.abs(n[:, 2]) < 0.6), 26, 0.15, 0.6)):
        w = step(lo, hi, away[s])
        m.darken(t, s, much * w)
        t.ao[s] *= 1 - 0.5 * w  # else the sky lifts them again
    s = t["copper"]
    t.metal[s], t.rough[s] = 0.45, np.clip(0.34 + 0.35 * (noise(p[s], 5, 4, 58) - 0.4), 0.22, 0.75)  # a dull shine, as in the sprite
    t.ao[t["roof"]] *= 0.55  # the sky lifts what is black
    s = t["lamp"]
    t.col[s], t.rough[s], t.metal[s], t.glow[s] = rgb(120, 20, 16), 0.25, 0, rgb(46, 6, 4)
    nod_black(t, t["dark"], 0.95)
    nod_black(t, t["black"], 0.80)
    nod_black(t, t["inside inner"], 0.85)
    s = t["inside"]
    t.col[s] = mix(t.col[s], rgb(64, 44, 34), 0.35 * step(0.55, 0.68, noise(p[s], 6, 4, 56)))
    s = t["bay"]
    nod_black(t, s, 0.95 * step(0.38, 0.55, z[s]))
    t.ao[s] *= 1 - 0.45 * step(0.38, 0.55, z[s])
    # Soot at the mouth of the flare.
    s = t["pale black"] & (np.hypot(x - TOWER[0], y - TOWER[1]) < 0.4) & (z > 3.0)
    m.smudge(t, s, "gap", 0.75 * step(3.14, 3.36, z[s] + 0.12 * (noise(p[s], 9, 3, 57) - 0.5)))
    grabber.paint(t, (72, 73, 79), (176, 38, 30), worn=damaged)
    paint_floor(t, damaged)
    torn_steel(t, t["torn"], 0.45)
    torn_steel(t, t["snap"], 1.0)
    if damaged:
        ruined(t, r)
    emblem(t, t["panel"] & (index == 12) & (n[:, 2] > 0.3), local, z)


PLATE_TONE, ROOF_TONE, PALE_TONE, CAP_TONE, COPPER_TONE, TEAM_TONE, COLLAR_TONE = -11.0, -33.0, -10.0, 9.0, (2.0, -13.0), 33.0, -14.0


def collar(t, sel):
    """Dull steel of the collar round the tank: every link its own shade, dark in the necks, rubbed on top."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    nod_steel(t, sel, "steel", COLLAR_TONE, 1.2, 0.36)
    lean, way = (math.radians(a) for a in COLLAR["rot"][1:])
    turn = np.array([[math.cos(way), -math.sin(way), 0], [math.sin(way), math.cos(way), 0], [0, 0, 1]]) @ np.array([[math.cos(lean), 0, math.sin(lean)], [0, 1, 0], [-math.sin(lean), 0, math.cos(lean)]])
    q = (t.p[sel] - np.array((*TANK, BALL[0] + COLLAR["up"]), np.float32)) @ turn
    k = (np.arctan2(q[:, 1], q[:, 0]) / math.tau * COLLAR["links"]) % COLLAR["links"]
    on = np.hypot(np.hypot(q[:, 0], q[:, 1]) - COLLAR["radius"], q[:, 2]) < 0.15  # not the link on the ground
    neck = step(0.10, 0.045, np.minimum(k % 1, 1 - k % 1)) * on
    m.darken(t, sel, 20 * neck + 7 * (((np.floor(k) * 0.618) % 1) - 0.5) * on)
    m.smudge(t, sel, "gap", 0.35 * step(0.54, 0.70, noise(t.p[sel], 9, 4, 71)))
    m.smudge(t, sel, "rust", 0.22 * step(0.60, 0.70, noise(t.p[sel], 7, 4, 72)))
    t.h[sel] -= 0.006 * neck


def emblem(t, sel, local, z):
    """Nod's sign on the plate beside the bay, which faces the player: frame and tail in the owner's colour on a black shield, whole. Wear
    only makes it paler or darker, for a few flakes out of its thin lines already make another sign of it. After finish()."""
    import numpy as np
    from paint_lib import mix, nod_emblem, nod_shield, noise, stamp

    p, long, size = t.p[sel], math.hypot(1, FOOT - TOP), 0.56
    u, v = (local[sel] - 0.018) / size + 0.5, (z[sel] - 0.50) * long / size + 0.5
    shield, sign = stamp(nod_shield(), u, v), stamp(nod_emblem(), u, v)
    nod_black(t, sel, 0.85 * shield * (1 - sign))
    tone = 0.80 * (0.82 + 0.36 * noise(p, 7, 4, 28))
    t.col[sel] = mix(t.col[sel], np.repeat(tone[:, None], 3, 1).astype(np.float32), sign)
    t.team[sel] = np.maximum(t.team[sel], sign)
    t.metal[sel] *= 1 - sign
    t.rough[sel] = mix(t.rough[sel], np.float32(0.7), sign)
    t.ao[sel] = mix(t.ao[sel], np.float32(1.0), sign)
    t.h[sel] *= 1 - shield


def roof_vents(t, sel, dx, dy):
    """A round intake and a flap with slots, both only painted."""
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    p = t.p[sel]
    q = np.hypot(dx[sel] + 0.72, dy[sel] + 0.30)
    ring = step(0.175, 0.165, q) * step(0.125, 0.135, q)
    slot = step(0.128, 0.120, q) * line(dx[sel] - dy[sel], 0.075, 0.036)
    u, v = (dx[sel] - 0.10) * math.sqrt(0.5) - (dy[sel] + 0.78) * math.sqrt(0.5), (dx[sel] - 0.10) * math.sqrt(0.5) + (dy[sel] + 0.78) * math.sqrt(0.5)
    d = np.minimum(0.24 - np.abs(u), 0.16 - np.abs(v))
    flap = step(-0.006, 0.006, d)
    slot = np.maximum(slot, line(u, 0.085, 0.036) * (np.abs(v) < 0.11) * (np.abs(u) < 0.19))
    t.col[sel] = mix(t.col[sel], rgb(72, 72, 73) * (0.75 + 0.5 * noise(p, 18, 3, 4))[:, None], 0.8 * np.maximum(ring, flap))
    t.col[sel] *= (1 - 0.8 * np.maximum(slot, step(0.022, 0.008, np.abs(d))))[:, None]
    t.h[sel] += 0.010 * np.maximum(ring, flap) - 0.012 * slot


def paint_floor(t, damaged):
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    x, y, z = t.p.T
    s = t["pad"]
    q = t.p[s]
    rim = np.full(len(q), 9.0, np.float32)
    for (ax, ay), (bx, by) in list(zip(PAD, PAD[1:] + PAD[:1]))[:5]:
        rim = np.minimum(rim, ((bx - ax) * (q[:, 1] - ay) - (by - ay) * (q[:, 0] - ax)) / math.hypot(bx - ax, by - ay))
    nod_slab(t, s, np.maximum(rim, 0), np.full(len(q), 9.0, np.float32), None, 1.0, warm=True)
    m.darken(t, s, -PAD_LIFT)
    m.retint(t, s, 10, 0.70)
    # Ochre sand: broad fields along the outer edge.
    sand = step(1.5, 0.1, rim) * 0.55 + 0.75 * (noise(q * np.array((0.7, 1, 1), np.float32), 1.6, 5, 61) - 0.36) + 0.12 * (noise(q, 14, 3, 62) - 0.5)
    t.col[s] = mix(t.col[s], mix(rgb(176, 146, 86), rgb(204, 172, 104), noise(q, 6, 4, 63)), 0.62 * step(0.46, 0.60, sand))
    # Thin arcs of sand that the wheels have left, and a little rubber.
    for lane, k in ((0.44, 1.0), (-0.40, 0.8)):
        off = np.abs(q[:, 1] - lane + 0.16 * np.maximum(q[:, 0] - 1.5, 0) ** 1.7)
        belt = step(0.13, 0.07, off) * step(0.34, 0.60, noise(q, (1.4, 8, 1), 4, 64)) * step(3.9, 2.4, q[:, 0])
        t.col[s] = mix(t.col[s], rgb(120, 104, 76), 0.38 * k * belt)
        edge = step(0.020, 0.008, np.abs(off - 0.15)) * step(0.40, 0.56, noise(q, 3.0, 3, 65))
        t.col[s] = mix(t.col[s], rgb(188, 154, 88), 0.55 * k * edge)
    t.rough[s] = np.maximum(t.rough[s], 0.8)
    # What lies under the building is as dark as the rest inside: it can be seen through the torn plates.
    a = (np.degrees(np.arctan2(q[:, 1] - CONE[1], q[:, 0] - CONE[0])) - MOUTH) % 360
    under = (np.hypot(q[:, 0] - CONE[0], q[:, 1] - CONE[1]) < FOOT * math.cos(math.radians(HALF)) - 0.02) & (a < STEP * 13)
    below = s.copy()
    below[s] = under
    nod_black(t, below, 0.93)
    t.ao[below] = 0.3

    # Sill: broad black and orange stripes, dark floor inside the bay.
    s = t["strip"]
    q = t.p[s]
    band = step(0.235, 0.265, np.abs(((q[:, 1] - 0.48 * q[:, 0]) / 0.74 + 0.30) % 1 - 0.5))
    c = mix(rgb(212, 138, 44), rgb(27, 26, 25), band) * (0.82 + 0.32 * noise(q, 15, 3, 8))[:, None]
    worn = np.maximum(step(0.60, 0.70, noise(q, 4.0, 5, 17)), step(0.62, 0.70, noise(q, (3, 14, 3), 4, 18)))
    c = mix(c, rgb(112, 100, 80), 0.55 * worn)
    dark = mix(rgb(44, 38, 30), rgb(92, 72, 48), step(0.35, 0.65, noise(q, 2.6, 5, 9))) * (0.8 + 0.4 * noise(q, 24, 3, 10))[:, None]
    dark = dark * (0.48 - 0.30 * step(0.30, -0.45, q[:, 0]))[:, None]
    t.col[s] = mix(c, dark, step(SILL + 0.012, SILL - 0.012, q[:, 0]))
    t.rough[s], t.metal[s] = 0.88, 0


# Breaks in the pad, all from its broken edge: half of the width there, points.
CRACKS = [(0.014, [(1.42, -2.72), (1.34, -2.56), (1.37, -2.43), (1.21, -2.29), (1.18, -2.13)]), (0.006, [(1.37, -2.43), (1.49, -2.35), (1.51, -2.24)]), (0.011, [(1.84, -2.46), (1.89, -2.27), (1.80, -2.15), (1.88, -1.97)]),
          (0.015, [(2.42, -2.28), (2.54, -2.13), (2.50, -2.01), (2.70, -1.88), (2.72, -1.76)]), (0.007, [(2.54, -2.13), (2.72, -2.12), (2.83, -2.03)])]


def ruined(t, r):
    """Soot round the holes, breaks that run out of them; the rest stays as it was."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step
    from scipy.spatial import cKDTree

    x, y, z = t.p.T
    whole = t["panel roof pale team drum copper collar"]
    d, _ = cKDTree(t.p[(t["torn"] | t["snap"]) & (z > 0.10)][::5]).query(t.p[whole], distance_upper_bound=0.8, workers=8)
    d = np.minimum(d, 9)
    m.wounds(t, whole, d * 1.3 + 0.045)  # never as near as its bare rim: that draws an outline
    s = t["team"]  # soot on the last ten centimetres of what has snapped
    d, _ = cKDTree(t.p[t["snap"]][::3]).query(t.p[s], distance_upper_bound=0.4, workers=8)
    w = step(0.085, 0.01, np.minimum(d, 9) + 0.09 * (noise(t.p[s], 11, 4, 48) - 0.5))
    t.col[s] = mix(t.col[s], rgb(24, 22, 21), 0.93 * step(0.0, 0.55, w))
    t.team[s] *= 1 - step(0.55, 0.95, w)  # the owner's colour ends where it is dark already, else a pale fringe shows
    t.rough[s] = mix(t.rough[s], np.float32(0.88), w)
    s = t["panel"]
    a = np.degrees(np.arctan2(y[s] - CONE[1], x[s] - CONE[0])) - MOUTH
    index, local = np.floor((a % 360) / STEP), np.radians(a % STEP - HALF) * r[s]
    q = np.stack([local, (z[s] - GROUND) * 1.55], 1)
    half = lambda v: (FOOT + (TOP - FOOT) * v) * math.tan(math.radians(HALF)) - 0.12  # noqa: E731
    for i, wide, one in SPLITS:
        fissures(t, np.flatnonzero(s)[index == i], q[index == i], [(wide, [(u * half(v), v * 1.55) for u, v in one])], (22, 21, 20), 0.35, 90 + i)
    s = np.flatnonzero(t["pad"] & (t.n[:, 2] > 0.5))
    fissures(t, s, t.p[s][:, :2], CRACKS, (36, 32, 27), 0.8, 7)

PAD_LIFT = 6.0
