"""Nod Missile Silo (NAMISL), 2x2 cells: a low three-sided ring with cut corners round three closed doors. One long side
looks along +X, one to the lower left; at every corner stands a curved horn.

After Westwood's two renders of the closed and the open silo; places and sizes come from the sprite. The three doors are a part of
their own with the clip "open" (role DOOR: shut at rest, opens forwards, closes backwards); under them lies the frame with its
three shafts and a missile in each. The buildup clip can only show parts of the body, so the body holds flat copies of the doors
under the bottom of the shaft. in_frame(), grimy() and concrete() serve my other Nod buildings as well."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp, rise
from nod_hand_of_nod import offset, rubble, soot, strip, torn, wound
from nod_war_factory import bar

NAME = "nod_missile_silo"
FOLDER, ART = "structures/nod", "structures/nod/nod_missile_silo_art.tres"
SIZE = {"": 1024, "damaged": 1024, "doors": 512, "doors_damaged": 512}
VARIANTS = ("", "damaged", "doors", "doors_damaged")
PARTS = ["band", "wall", "rim", "corner", "team", "rib", "horn", "tip", "door", "edge", "under", "frame", "hall", "pit", "vent", "dark", "pipe", "pad", "hazard", "lamp", "torn"]
BEVEL = 0.010
# Ten frames of the original at 900 / 350 ticks; the two lamps of a corner take turns.
CHASE = {"seconds": 1.71, "steps": 10, "row_delay": 5}

CENTRE = (0.36, -0.12)
SIDES = {"front": 0.0, "back": 120.0, "left": 240.0}  # where each long side looks
CORNERS = {"c": 60.0, "b": 180.0, "a": 300.0}  # a is the one nearest to the player
# Section of the ring from the ground up and into the shaft: distance of the long sides, of the corners, height.
RING = [(1.36, 1.80, 0.0, "wall"), (1.36, 1.80, 0.20, "wall"), (1.29, 1.74, 0.235, "band"), (1.02, 1.48, 0.56, "rim"), (1.00, 1.46, 0.59, "rim"),
        (0.955, 1.415, 0.59, "hall"), (0.94, 1.40, 0.04, "hall")]
SLOPE = math.degrees(math.atan2(0.325, 0.27))
FLOOR = 0.04
FRAME = 0.30  # height of the frame between the shafts
HINGE = (1.39, 0.625)  # distance from the middle, and height
FLAT = 0.25  # the copies of the doors in the body are this much thinner


def in_frame(b, turn, center=CENTRE):
    """Builds with x pointing outwards at the angle `turn` from the middle of the building."""
    return b.at(loc=(*center, 0), rot=(0, 0, turn))


def world(turn, x, y, z, center=CENTRE):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return np.array((center[0] + x * c - y * s, center[1] + x * s + y * c, z))


def outline(d, r, z, cut=0.13):
    """Triangle with cut corners, counter-clockwise: four points per corner c, b, a. Not moved to CENTRE."""
    out = []
    for turn in CORNERS.values():
        w = (2 * d - r) * math.tan(math.radians(30))  # half the width of the cut
        e, t = np.array((math.cos(math.radians(turn)), math.sin(math.radians(turn)))), np.array((-math.sin(math.radians(turn)), math.cos(math.radians(turn))))
        k = min(cut, w * 0.6)
        near, far, back, side = e * r - t * w, e * r + t * w, e * math.cos(math.radians(30)), t * 0.5
        out += [near - (back + side) * k, near + t * k, far - t * k, far - (back - side) * k]
    return [(float(x), float(y), z) for x, y in out]


def ring(b):
    rows = [[b.bm.verts.new(p) for p in outline(d, r, z)] for d, r, z, _ in RING]
    names = ["corner c", "back", "corner b", "left", "corner a", "front"]
    for (lo, hi), (*_, part) in zip(zip(rows, rows[1:]), RING):
        for i in range(12):
            j = (i + 1) % 12
            corner = i % 4 != 3
            b.bone = names[i // 4 * 2 + (0 if corner else 1)]
            b.face((lo[i], lo[j], hi[j], hi[i]), "corner" if corner and part == "band" else part)
        for i in range(12):
            b._seam(lo[i], lo[(i + 1) % 12])
            if i % 4 in (0, 3):
                b._seam(lo[i], hi[i])
    for i in range(12):
        b._seam(rows[-1][i], rows[-1][(i + 1) % 12])
    b.bone = "shaft"
    b.face([b.bm.verts.new(v.co) for v in rows[-1]], "pit")


def on_slope(share, up=0.0):
    """Point (outwards, height) on the slanting band of a long side; 0 is its lower edge."""
    n = math.radians(90 - SLOPE)
    return 1.29 - 0.27 * share + math.cos(n) * up, 0.235 + 0.325 * share + math.sin(n) * up


def long_side(b, name, damaged):
    b.bone = name
    n = (math.sin(math.radians(SLOPE)), 0, math.cos(math.radians(SLOPE)))
    (x, z), (x1, z1), (x2, z2) = on_slope(0.23), on_slope(0.50), on_slope(0.99)
    # The strip in the owner's colour, and ribs above it.
    broken = damaged and name == "front"
    for y0, y1 in (((-0.98, 0.98),) if not broken else ((-0.98, -0.62), (0.10, 0.98))):
        strip(b, [(x, y0, z), (x, (y0 + y1) / 2, z), (x, y1, z)], [n] * 3, 0.165, 0.035, "team", sink=0.02, inset=0.22)
    for y in np.linspace(-0.88, 0.88, 7):
        if broken and -0.62 < y < 0.0:
            continue
        bar(b, (x1, y, z1), (x2, y, z2), 0.055, 0.075, "rib")
    if name != "front":
        return
    b.bone = f"{name} trim"
    # Three pipes on the left, a fan-shaped outlet on the right.
    for i, (out, z) in enumerate(((1.42, 0.245), (1.49, 0.160), (1.56, 0.065))):
        a, e = -0.98 + 0.05 * i, 0.10 - 0.03 * i
        b.tube([(1.33, a, z), (out - 0.02, a, z), (out, a + 0.05, z), (out, e - 0.05, z), (out - 0.02, e, z), (1.33, e, z)], 0.040, 6, "pipe")
    for y in (-0.72, -0.18):
        b.beam((1.35, y, 0.30), (1.60, y, 0.045), 0.05, 0.03, "dark")
    u, steps = 0.56, 9
    angles = [math.pi * (i / (steps - 1) - 0.5) for i in range(steps)]

    def bow(rx, ry, z):
        return [(1.34 + rx * math.cos(a), u + ry * math.sin(a), z) for a in angles]

    rows = [bow(0.27, 0.36, 0.0), bow(0.31, 0.42, 0.13), bow(0.29, 0.40, 0.155), bow(0.24, 0.35, 0.15), bow(0.18, 0.28, 0.05)]
    grid = [[b.bm.verts.new(p) for p in row] for row in rows]
    for lo, hi, part in zip(grid, grid[1:], ("dark", "vent", "vent", "pit")):
        for i in range(steps - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), part)
        for i in (0, steps - 1):
            b._seam(lo[i], hi[i])
        for i in range(steps - 1):
            b._seam(lo[i], lo[i + 1])
    b.face([b.bm.verts.new(v.co) for v in grid[-1]], "pit")
    for a in np.linspace(-1.42, 1.42, 8):
        s, c = math.sin(a), math.cos(a)
        foot = np.array((1.34 + 0.265 * c, u + 0.375 * s, 0.145))
        head = np.array((1.335, u + 0.30 * s * 0.75, 0.345 - 0.07 * s * s))
        mid = (foot + head) / 2 + (0.05 * c + 0.01, 0.05 * s, 0.06)
        b.tube([foot, mid, head], 0.019, 4, "vent")
    for h, out in ((0.5, 0.0),):
        line = []
        for a in np.linspace(-1.42, 1.42, 9):
            s, c = math.sin(a), math.cos(a)
            foot, head = np.array((1.34 + 0.265 * c, u + 0.375 * s, 0.145)), np.array((1.335, u + 0.225 * s, 0.345 - 0.07 * s * s))
            line.append((foot + head) / 2 + (0.05 * c + 0.015, 0.05 * s, 0.065))
        b.tube(line, 0.017, 4, "vent")


# (distance from the middle, height, half width across, half depth, part)
HORN = [(1.86, 0.36, 0.085, 0.115, "horn"), (1.900, 0.46, 0.080, 0.100, "horn"), (1.930, 0.62, 0.070, 0.084, "horn"), (1.935, 0.80, 0.059, 0.070, "horn"), (1.900, 0.96, 0.048, 0.056, "horn"),
        (1.820, 1.09, 0.038, 0.044, "tip"), (1.710, 1.165, 0.028, 0.031, "tip"), (1.610, 1.180, 0.014, 0.015, "tip")]


def corner(b, name, damaged):
    b.bone = f"corner {name}"
    # Arm to the horn, and the two lamps.
    b.prism([(1.60, -0.21, 0.0), (1.80, -0.15, 0.0), (1.80, 0.15, 0.0), (1.60, 0.21, 0.0)], [(1.58, -0.17, 0.40), (1.82, -0.10, 0.31), (1.82, 0.10, 0.31), (1.58, 0.17, 0.40)], "corner")
    for y in (-0.17, 0.17):
        with b.at(loc=(1.560, y, 0.465), rot=(0, SLOPE, 0)):
            b.lathe((0, 0, 0), [(0.075, -0.02, "dark"), (0.070, 0.025, "dark"), (0.050, 0.030, "lamp"), (0.032, 0.050, "lamp"), (0.0, 0.056, "lamp")], 10)
    b.bone = f"horn {name}"
    b.prism([(1.70, -0.155, 0.0), (2.04, -0.155, 0.0), (2.04, 0.155, 0.0), (1.70, 0.155, 0.0)], [(1.755, -0.10, 0.36), (1.975, -0.10, 0.36), (1.975, 0.10, 0.36), (1.755, 0.10, 0.36)], "horn", floor=True)
    line = HORN[:4] if damaged and name == "c" else HORN
    rings = []
    for i, (r, z, w, d, _) in enumerate(line):
        a, e = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        t = np.array((e[0] - a[0], e[1] - a[1]))
        t = t / np.linalg.norm(t)
        # The outline lies across the way of the horn; it is flat, with a keel outside.
        rings.append([(r + t[1] * d * p, w * q, z - t[0] * d * p) for p, q in ((-0.8, -0.75), (0.2, -1.0), (1.0, -0.35), (1.0, 0.35), (0.2, 1.0), (-0.8, 0.75))])
    b.loft(rings, [p[4] for p in line[:-1]], top="torn" if len(line) < len(HORN) else None, floor=False)


def leaf(k, line, inset=0.0, gap=0.012):
    """Outline of the door at corner k: the middle, the joint, four points of the corner, the other joint."""
    turn = math.radians(list(CORNERS.values())[k])
    z = line[0][2]
    pts = [np.array(p) for p in line[4 * k:4 * k + 4]]
    before, after = (np.array(line[(4 * k + i) % 12]) for i in (-1, 4))
    out = [np.array((0, 0, z)), (before + pts[0]) / 2, *pts, (pts[3] + after) / 2]
    for i, way in ((1, 1), (6, -1)):
        out[i] = out[i] + np.array((math.cos(turn + way * 0.52), math.sin(turn + way * 0.52), 0)) * (gap + inset)
    out[0] = out[0] + 2 * (gap + inset) * np.array((math.cos(turn), math.sin(turn), 0))
    return out


def doors(b, damaged, flat=False):
    """Three stone leaves; the joints run from the middle to the middles of the long sides. flat: the copies in the body."""
    lines = {z: outline(d, r, z) for d, r, z in ((0.935, 1.395, 0.50), (0.935, 1.395, 0.615), (0.915, 1.375, 0.635))}
    for k, name in enumerate(CORNERS):
        b.bone = f"door {name}"
        if damaged and name == "b":
            # What is left of the leaf: a tooth at the hinge and one along the joint.
            m, a, p0, p1, p2, p3, e = leaf(k, lines[0.615])
            for pts in ([p0 * 0.72 + a * 0.28, p0, p1, p2, p3 * 0.8 + p2 * 0.2, p2 * 0.86 + m * 0.14 + (0, 0.03, 0), p1 * 0.80 + m * 0.2, p0 * 0.82 + m * 0.18 + (0.02, 0, 0)],
                        [m, a, a * 0.62 + p0 * 0.38, a * 0.60 + p0 * 0.24 + m * 0.16, a * 0.55 + m * 0.42 + p0 * 0.03]):
                q = [(x, y, 0) for x, y, _ in pts]
                b.loft([[(x, y, 0.50) for x, y, _ in q], [(x, y, 0.615) for x, y, _ in q]], "torn", top="door")
            continue
        rows = [leaf(k, lines[0.50]), leaf(k, lines[0.615]), leaf(k, lines[0.635], 0.012)]
        if flat:
            rows = [[(x, y, 0.004 + (z - 0.50) * FLAT) for x, y, z in row] for row in rows]
        b.loft(rows, "edge", top="door", floor=False)
        if not flat:
            b.face([b.bm.verts.new(q) for q in rows[0][::-1]], "under")


def shaft(b, damaged):
    """What shows when the doors are open: the frame with its three arms, a dark shaft in each field, and the missiles."""
    b.bone = "shaft"
    walls = outline(0.945, 1.405, FRAME)
    for k, (name, turn) in enumerate(CORNERS.items()):
        whole = leaf(k, walls, gap=0.0)
        fields = [[(x, y, z) for x, y in offset([(q[0], q[1]) for q in whole], [by] * 7)] for by, z in ((0.085, FRAME), (0.103, FRAME - 0.020), (0.103, FLOOR + 0.002))]
        rows = [[b.bm.verts.new(q) for q in line] for line in (whole, *fields)]
        for (lo, hi), part in zip(zip(rows, rows[1:]), ("frame", "team", "pit")):
            for i in range(7):
                j = (i + 1) % 7
                b.face((lo[i], lo[j], hi[j], hi[i]), part)
                b._seam(lo[i], lo[j])
                b._seam(hi[i], hi[j])
        for i in range(7):
            b._seam(rows[2][i], rows[3][i])
        with b.at(rot=(0, 0, turn)):
            if not (damaged and name == "b"):
                b.lathe((0.74, 0, 0), [(0.105, FLOOR, "horn"), (0.105, 0.290, "horn"), (0.096, 0.345, "horn"), (0.070, 0.385, "horn"), (0.052, 0.395, "tip"), (0.056, 0.425, "tip"), (0.036, 0.456, "tip"), (0.0, 0.466, "tip")], 10)
            # Two bent arms that carry the hinge of the door.
            for y in (-0.13, 0.13):
                line = [(1.06, 0.285), (1.10, 0.390), (1.19, 0.455), (1.40, 0.478)]
                b.loft([[(x + u * 0.5, y + v, h - u * 0.9) for u, v in ((0.030, -0.026), (0.030, 0.026), (-0.030, 0.026), (-0.030, -0.026))] for x, h in line], "dark", floor=False, cap=False)
    b.bone = "cone"
    if not damaged:  # the cone of the buildup, flat under the bottom
        b.prism([(-0.42, -0.42, 0.001), (0.42, -0.42, 0.001), (0.42, 0.42, 0.001), (-0.42, 0.42, 0.001)], [(-0.02, -0.02, 0.0361), (0.02, -0.02, 0.0361), (0.02, 0.02, 0.0361), (-0.02, 0.02, 0.0361)], "wall")
        return
    # The leaf has fallen in; beams of the frame hang over the hole.
    with b.at(loc=(-0.60, 0.04, 0.33), rot=(20, -13, 20)):
        b.loft([[(x, y, z) for x, y in ((-0.38, -0.30), (0.10, -0.36), (0.34, -0.02), (0.12, 0.33), (-0.24, 0.27))] for z in (-0.05, 0.05)], "torn", top="door")
    bar(b, (-0.98, -0.42, 0.52), (-0.36, -0.10, 0.40), 0.06, 0.06, "rib")
    bar(b, (-0.60, 0.62, 0.52), (-0.24, 0.20, 0.36), 0.055, 0.055, "pipe")
    bar(b, (-0.98, 0.20, 0.54), (-0.60, 0.16, 0.42), 0.05, 0.05, "rib")


def ground(b):
    """Floor of broken concrete all round, and strips with warning paint on it."""
    b.bone = "pad"
    rng = np.random.default_rng(12)
    line, n = [], 56
    for i in range(n):
        a = 360 * i / n
        far = min(out / max(0.2, math.cos(math.radians(a - turn))) for out, turn in ((1.68, 0), (1.76, 120), (1.86, 240), (2.03, 60), (2.02, 180), (2.06, 300)))
        reach = far + (0.045 if i % 2 else -0.045) * (0.3 + rng.random()) - (0.11 if rng.random() > 0.86 else 0)
        line.append((reach * math.cos(math.radians(a)), reach * math.sin(math.radians(a))))
    line = [(min(1.995 - CENTRE[0], max(-1.99 - CENTRE[0], x)), min(1.99 - CENTRE[1], max(-1.99 - CENTRE[1], y))) for x, y in line]
    b.loft([[(x, y, -0.02) for x, y in line], [(x, y, 0.030) for x, y in line], [(x * 0.982, y * 0.982, 0.050) for x, y in line]], "pad", floor=False, cap=False)
    top = [b.bm.verts.new((x * 0.982, y * 0.982, 0.050)) for x, y in line]
    inner = [b.bm.verts.new((x * 0.66, y * 0.66, 0.050)) for x, y in line]
    for i in range(n):
        j = (i + 1) % n
        b.face((top[i], top[j], inner[j], inner[i]), "pad")
        b._seam(top[i], top[j])
        if i % 14 == 0:
            b._seam(top[i], inner[i])
    for name, out in (("front", 1.545), ("back", 1.63), ("left", 1.72)):
        with b.at(rot=(0, 0, SIDES[name])):
            b.box((out, 0.0, 0.050), (0.17, 1.80, 0.022), "hazard")


def shape(b, variant):
    damaged = "damaged" in variant
    if "doors" in variant:
        with b.at(loc=(*CENTRE, 0)):
            doors(b, damaged)
        return
    with b.at(loc=(*CENTRE, 0)):
        ring(b)
        if not damaged:
            doors(b, False, flat=True)
        shaft(b, damaged)
        ground(b)
    for name, turn in SIDES.items():
        with in_frame(b, turn):
            long_side(b, name, damaged)
    for name, turn in CORNERS.items():
        with in_frame(b, turn):
            corner(b, name, damaged)
    if damaged:
        b.bone = "front"
        wound(b, WOUND, 0.30, 0.16, ("band", "wall"), seed=5, away=(-1, 0.1, -0.35), squash=(1, 1.2, 0.9), cuts=3)
        b.bone = "pad"
        rubble(b, ((1.78, -0.62, 0.17, "wall"), (1.84, -0.28, 0.10, "team"), (1.66, 1.62, 0.13, "horn"), (-0.62, -1.32, 0.12, "edge"), (0.72, -1.76, 0.11, "wall")))
        with b.at(loc=(1.45, 1.80, 0.06), rot=(0, 82, 160)):
            b.tube([(0, 0, -0.26), (0.03, 0, 0.0), (0.11, 0, 0.22)], [0.052, 0.038, 0.014], 6, "horn", cap=True)


WOUND = (1.58, -0.37, 0.30)


def lights(b, damaged):
    n = SLOPE
    for name, turn in CORNERS.items():
        if damaged and name != "a":
            continue
        for row, y in enumerate((-0.17, 0.17)):
            out = np.array((math.sin(math.radians(n)), 0, math.cos(math.radians(n))))
            at = world(turn, 1.560 + out[0] * 0.07, y, 0.465 + out[2] * 0.07)
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            b.glow(at, (out[0] * c, out[0] * s, out[2]), 0.30, 0.28, row)


def opening(t):
    """One door after the other swings up and outwards round its hinge, until it leans back a little behind the horns."""
    from mathutils import Quaternion

    out = {}
    for i, name in enumerate(("a", "c", "b")):
        turn = math.radians(CORNERS[name])
        swing = 106 * ramp(t, 0.16 * i, 0.68 + 0.16 * i, "smooth")
        turned = Quaternion((-math.sin(turn), math.cos(turn), 0), math.radians(swing)).to_euler("XYZ")
        out[f"door {name}"] = ((0, 0, 0), tuple(math.degrees(v) for v in turned))
    return out


def opening_damaged(t):
    return {k: v for k, v in opening(t).items() if k != "door b"}


_HINGES = {f"door {name}": (None, tuple(world(turn, HINGE[0], 0, HINGE[1]))) for name, turn in CORNERS.items()}
LOOPS = {"doors": (_HINGES, {"open": (2.4, opening)}, "DOOR", False), "doors_damaged": (_HINGES, {"open": (2.4, opening_damaged)}, "DOOR", False)}


def buildup():
    """A cone and the lying horns come out of the ground, the horns stand up, corners and sides follow, the concrete
    spreads, and the doors close last."""
    middle = (*CENTRE, 0)
    # Corners, sides and shaft hide each other's open backs, so they come up as one.
    body = late(0.70, 7.8, 11.2)
    table = {"shaft": Bone(middle, body),
             "cone": Bone(middle, lambda f: ((0, 0, 0.02 - 0.55 * (1 - ramp(f, 0.5, 3.5)) - 0.75 * ramp(f, 14.5, 16.0)), 0, (1, 1, 12.5)))}
    for name, turn in CORNERS.items():
        at = world(turn, 1.86, 0, 0.10)
        across = (-math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0)
        delay = 1.0 if name == "a" else 0.0
        table[f"horn {name}"] = Bone(tuple(at), lambda f, d=delay: ((0, 0, -0.42 * (1 - ramp(f, 0.8 + d, 4 + d))), -math.radians(86) * (1 - ramp(f, 4.0, 9.0 + d, "smooth")), (1, 1, 1)), axis=across)
        table[f"corner {name}"] = Bone(tuple(world(turn, 1.6, 0, 0)), body)
        spot = world(turn, 0.9, 0, 0)
        table[f"door {name}"] = Bone(tuple(spot), lambda f, s=spot: ((*(np.array((CENTRE[0] - s[0], CENTRE[1] - s[1])) * 0.35 * (1 - ramp(f, 14, 17.2))), -30.0 if f < 13.8 else 0.484 - 0.20 * (1 - ramp(f, 13.8, 17.2, "smooth"))), 0, (mix(0.6, 1, ramp(f, 14, 17.2)),) * 2 + (1 / FLAT,)))
    for name, turn in SIDES.items():
        table[name] = Bone(tuple(world(turn, 1.2, 0, 0)), body)
        if name == "front":
            table[f"{name} trim"] = Bone(tuple(world(turn, 1.35, 0, 0)), late(0.42, 10.5, 12.5))
    table["pad"] = Bone(middle, lambda f: ((0, 0, -30.0 if f < 10.5 else -0.08 * (1 - ramp(f, 10.5, 12))), 0, (mix(0.8, 1, ramp(f, 10.5, 13)),) * 2 + (1,)))
    return 18, table


# ---- paint ---------------------------------------------------------------------------------------------------

def grimy(t, sel, colour, grime=1.0, low=0.30):
    """Dark plate with olive-brown grime in runs, as on the other large Nod buildings. low: height of the dust."""
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    fine, runs = noise(p, 24, 3, 2), noise(p, (6, 6, 0.9), 4, 3)
    c = mix(colour * 0.82, colour * 1.20, noise(p, 1.7, 5, 1))
    c = mix(c, rgb(98, 82, 48), 0.45 * grime * step(0.52, 0.72, noise(p, (3.0, 3.0, 1.3), 4, 4)))
    c = mix(c, colour * 0.5, 0.45 * step(0.56, 0.74, runs))
    c = mix(c, rgb(112, 80, 48), 0.50 * grime * step(low, low * 0.1, p[:, 2] + 0.30 * (runs - 0.5)))
    c = mix(c, colour * 0.5, 0.5 * step(0.55, 0.15, t.ao[sel]))
    c = mix(c, np.minimum(colour * 1.9, 1), 0.55 * t.edge[sel] * step(0.38, 0.6, fine))
    t.col[sel] = c * (0.88 + 0.24 * fine)[:, None]
    t.rough[sel] = 0.66 + 0.25 * (runs - 0.5)
    t.metal[sel] = 0.3
    t.h[sel] += 0.0015 * fine


def concrete(t, sel, dark=(108, 105, 96), light=(154, 148, 134), stain=0.45):
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    c = mix(rgb(*dark), rgb(*light), noise(p, 2.0, 5, 5))
    c = mix(c, rgb(136, 110, 64), stain * step(0.48, 0.74, noise(p, 2.4, 5, 7)))
    c = mix(c, rgb(64, 60, 56), 0.45 * step(0.54, 0.76, noise(p, 1.6, 4, 8)))
    t.col[sel] = c * (0.85 + 0.30 * noise(p, 32, 3, 6))[:, None]
    t.rough[sel] = 0.9


def slabs(t, sel):
    """Old floor that has broken into slabs: pale concrete, earth in the wide cracks and along the outer edge."""
    from paint_lib import mix, noise, rgb, step
    from scipy.spatial import cKDTree

    concrete(t, sel, (100, 97, 88), (142, 136, 122), 0.30)
    p = t.p[sel]
    q = p[:, :2] + 0.07 * np.stack([noise(p, 5, 4, 61) - 0.5, noise(p, 5, 4, 62) - 0.5], 1) + 0.03 * np.stack([noise(p, 19, 3, 63) - 0.5, noise(p, 19, 3, 64) - 0.5], 1)
    seeds = np.random.default_rng(5).uniform(-2.2, 2.2, (75, 2))
    d, near = cKDTree(seeds).query(q, k=2, workers=4)
    wide = 0.006 + 0.075 * step(0.50, 0.80, noise(p, 2.6, 3, 65))
    gap = step(wide, wide * 0.45, d[:, 1] - d[:, 0])
    tone = np.random.default_rng(6).uniform(0.86, 1.10, 75)[near[:, 0]]
    c = t.col[sel] * tone[:, None]
    c = mix(c, c * 0.62, 0.6 * step(wide + 0.05, wide, d[:, 1] - d[:, 0]))
    earth = mix(rgb(58, 44, 30), rgb(104, 78, 48), noise(p, 13, 4, 66))
    t.col[sel] = mix(c, earth, gap)
    t.h[sel] += 0.010 * (1 - gap) + 0.002 * noise(p, 22, 3, 67)
    t.rough[sel] = 0.93


def lamp_glass(t, sel):
    """The blue-white lamps of the original at rest."""
    from paint_lib import rgb

    t.col[sel], t.glow[sel], t.rough[sel] = rgb(168, 176, 214), rgb(60, 66, 118), 0.25


def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p[:, 0] - CENTRE[0], p[:, 1] - CENTRE[1], p[:, 2]

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    grimy(t, t["band"], rgb(72, 72, 76), 0.6)
    grimy(t, t["wall"], rgb(62, 61, 62), 1.0)
    grimy(t, t["rim"], rgb(96, 96, 100), 0.5)
    grimy(t, t["corner"], rgb(80, 79, 80), 0.7)
    metal(t, t["rib"], rgb(136, 136, 142), 1.0, 0.48, 0.5)
    metal(t, t["horn"], rgb(92, 94, 100), 1.0, 0.40, 0.6)
    metal(t, t["tip"], rgb(188, 190, 204), 0.6, 0.28, 0.6)
    metal(t, t["dark"], rgb(44, 44, 48), 0.8, 0.55, 0.5)
    metal(t, t["vent"], rgb(196, 198, 206), 0.7, 0.35, 0.55)
    metal(t, t["pipe"], rgb(128, 88, 54), 0.9, 0.62, 0.35)
    metal(t, t["hall"], rgb(58, 58, 62), 0.4, 0.75, 0.3)
    s = t["hall"]
    a = np.degrees(np.arctan2(y[s], x[s]))
    groove(s, line(a, 7.5, 2.2), 0.6, 0.006)
    s = t["pit"]
    t.col[s] = rgb(30, 29, 30) * (0.6 + 0.8 * noise(p[s], 5, 4, 15))[:, None]
    t.rough[s] = 0.9
    # The shafts go down into the dark; frame and undersides of the doors are worn concrete.
    s = t["pit"] & (np.hypot(x, y) < 1.4)
    t.col[s] *= 0.16 + 0.55 * step(0.10, FRAME, z[s])[:, None]
    concrete(t, t["frame"], (92, 90, 84), (128, 124, 114), 0.30)
    s = t["under"]
    concrete(t, s, (84, 83, 79), (120, 117, 108), 0.25)
    team_paint(t, t["team"], 0.90, 0.72)
    # Doors: poured stone with a pale edge, as in both renders.
    s = t["door"]
    concrete(t, s, (118, 118, 112), (158, 157, 146), 0.38)
    t.h[s] += 0.004 * noise(p[s], 9, 4, 11)
    s = t["edge"]
    concrete(t, s, (150, 150, 146), (186, 185, 176), 0.15)
    # One closed outline on every leaf, above and below.
    t.ao[t["door edge"]] = np.maximum(t.ao[t["door edge"]], 0.8)
    t.ao[t["under frame"]] = np.maximum(t.ao[t["under frame"]], 0.75)
    s = t["door under"]
    lane = np.full(s.sum(), 9.0)
    for turn in CORNERS.values():
        a = math.radians(turn)
        across = np.abs(-x[s] * math.sin(a) + y[s] * math.cos(a))
        along = x[s] * math.cos(a) + y[s] * math.sin(a)
        sides = np.minimum.reduce([0.915 - (x[s] * math.cos(a + k) + y[s] * math.sin(a + k)) for k in (-math.pi / 3, math.pi / 3)])
        joint = along * math.sin(math.radians(60)) - across * math.cos(math.radians(60))
        mine = joint > 0
        d = np.minimum.reduce([sides, joint, 1.375 - along])
        lane = np.where(mine, d, lane)
    groove(s, step(0.014, 0.007, np.abs(lane - 0.13)), 0.40, 0.005)
    slabs(t, t["pad"])
    t.ao[t["pad"]] = np.maximum(t.ao[t["pad"]], 0.55)
    t.ao[t["pit"] & (np.hypot(x, y) < 1.4)] = 1
    s = t["hazard"]
    concrete(t, s)
    stripe = np.zeros(s.sum())
    for turn in SIDES.values():
        a = math.radians(turn)
        out, side = x[s] * math.cos(a) + y[s] * math.sin(a), -x[s] * math.sin(a) + y[s] * math.cos(a)
        stripe = np.where(out > 1.40, (((side + out) / 0.24) % 1 < 0.5), stripe)
    worn = step(0.30, 0.44, noise(p[s], 9, 4, 19))
    t.col[s] = mix(t.col[s], np.where(stripe[:, None] > 0.5, rgb(206, 158, 28), rgb(26, 25, 25)) * (0.8 + 0.3 * noise(p[s], 14, 3, 20))[:, None], 0.92 * worn)
    lamp_glass(t, t["lamp"])
    torn(t, t["torn"])
    if "damaged" in variant:
        crack = fractures(p * (0.62, 0.62, 0.9)) * t["wall band rim corner door pad team"] * step(0.47, 0.56, noise(p, 1.2, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.008 * crack
        for centre, r in ((WOUND, 0.62), (tuple(world(180, 0.55, 0, 0.55)), 0.85), (tuple(world(60, 1.88, 0, 0.75)), 0.35)):
            soot(t, centre, r)
