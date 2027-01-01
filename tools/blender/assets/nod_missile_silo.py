"""Nod Missile Silo (NAMISL), 2x2 cells: a low three-sided ring with cut corners round three closed doors. One long side
looks along +X, one to the lower left; at every corner stands a horn that leans in over the doors.

Places and sizes are traced from the sprite, the parts come from Westwood's two renders of the closed and the open silo. The three doors are a
part of their own with the clip "open" (role DOOR: shut at rest, opens forwards, closes backwards); under each lies its own shaft with a
missile. The buildup clip can only show parts of the body, so the body holds flat copies of the doors under the bottom of the shaft."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp

NAME = "nod_missile_silo"
FOLDER, ART = "structures/nod", "structures/nod/nod_missile_silo_art.tres"
SIZE = {"": 1024, "damaged": 1024, "doors": 512, "doors_damaged": 512}
VARIANTS = ("", "damaged", "doors", "doors_damaged")
PARTS = ["band", "wall", "rim", "corner", "team", "rib", "horn", "tip", "door", "edge", "under", "frame", "hall", "pit", "vent", "dark", "pipe", "pad", "missile", "lamp", "torn", "gap"]
AO_IN_COLOUR = 0.0
BEVEL = 0.010
# Ten frames of the original at 900 / 350 ticks; the two lamps of a corner take turns.
CHASE = {"seconds": 1.71, "steps": 10, "row_delay": 5}

CENTRE = (0.42, -0.185)
S = 0.89  # all distances from the middle in ring, sides and doors are given for 1.0
SIDES = {"front": 0.0, "back": 120.0, "left": 240.0}  # where each long side looks
CORNERS = {"c": 60.0, "b": 180.0, "a": 300.0}  # a is the one nearest to the player
HORNS = {"c": (61.0, 1.78, 1.04, 0.80), "b": (183.0, 1.78, 1.08, 0.72), "a": (295.0, 1.51, 0.92, 0.70)}  # traced: direction, distance of the foot from the middle, height, lean
# Section of the ring from the ground up and into the shaft: distance of the long sides, of the corners, height.
RING = [(1.36, 1.80, 0.0, "wall"), (1.36, 1.80, 0.20, "wall"), (1.29, 1.74, 0.235, "band"), (1.02, 1.48, 0.56, "rim"), (1.00, 1.46, 0.59, "rim"),
        (0.955, 1.415, 0.59, "hall"), (0.94, 1.40, 0.04, "hall")]
SLOPE = math.degrees(math.atan2(0.325, 0.27))
FLOOR = 0.04
FRAME = 0.30  # height of the frame between the shafts
HINGE = (1.39, 0.625)  # distance from the middle, and height
FLAT = 0.25  # the copies of the doors in the body are this much thinner


def in_frame(b, turn, size=S):
    """Builds with x pointing outwards at the angle `turn` from the middle of the building."""
    return b.at(loc=(*CENTRE, 0), rot=(0, 0, turn), scale=(size, size, 1))


def world(turn, x, y, z, size=S):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return np.array((CENTRE[0] + size * (x * c - y * s), CENTRE[1] + size * (x * s + y * c), z))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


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


def long_side(b, name):
    """The strip in the owner's colour with ribs above it; on the front also three pipes and a fan-shaped outlet in a cage."""
    b.bone = name
    (x, z), (x1, z1), (x2, z2) = on_slope(0.23), on_slope(0.50), on_slope(0.99)
    c, n = math.cos(math.radians(SLOPE)), math.sin(math.radians(SLOPE))

    def out(share, up):
        (u, v), a = on_slope(share), 1.0
        return u + n * up * a, v + c * up * a

    line = [out(0.02, -0.02), out(0.07, 0.040), out(0.40, 0.040), out(0.45, -0.02)]
    b.loft([[(u, y, v) for u, v in line] for y in (0.98, -0.98)], "team")
    for y in np.linspace(-0.86, 0.86, 7):
        b.beam((x1, y, z1), (x2, y, z2), 0.065, 0.085, "rib")
    if name != "front":
        return
    b.bone = f"{name} trim"
    for i, (out_, z) in enumerate(((1.42, 0.235), (1.475, 0.145), (1.51, 0.052))):
        a, e = -0.98 + 0.05 * i, 0.10 - 0.03 * i
        b.tube([(1.30, a, z), (out_ - 0.03, a, z), (out_, a + 0.06, z), (out_, e - 0.06, z), (out_ - 0.03, e, z), (1.30, e, z)], 0.045, 8, "pipe")
    u, steps = 0.56, 9
    angles = [math.pi * (i / (steps - 1) - 0.5) for i in range(steps)]

    def bow(rx, ry, z):
        return [(1.34 + rx * math.cos(a), u + ry * math.sin(a), z) for a in angles]

    rows = [bow(0.21, 0.36, 0.0), bow(0.25, 0.42, 0.13), bow(0.23, 0.40, 0.155), bow(0.18, 0.35, 0.15), bow(0.13, 0.28, 0.05)]
    grid = [[b.bm.verts.new(p) for p in row] for row in rows]
    for lo, hi, part in zip(grid, grid[1:], ("dark", "vent", "vent", "gap")):
        for i in range(steps - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), part)
        for i in (0, steps - 1):
            b._seam(lo[i], hi[i])
        for i in range(steps - 1):
            b._seam(lo[i], lo[i + 1])
    b.face([b.bm.verts.new(v.co) for v in grid[-1]], "gap")

    def bar(a, t):
        """Place on the cage: t from the rim to the wall."""
        s, c = math.sin(a), math.cos(a)
        foot = np.array((1.34 + 0.205 * c, u + 0.375 * s, 0.145))
        head = np.array((1.325, u + 0.225 * s, 0.350 - 0.07 * s * s))
        return mix(foot, head, t) + np.array((0.05 * c + 0.01, 0.05 * s, 0.06)) * 4 * t * (1 - t)

    for a in np.linspace(-1.36, 1.36, 7):
        b.tube([bar(a, t) for t in (0.0, 0.5, 1.0)], 0.021, 6, "vent")
    b.tube([bar(a, 0.5) for a in np.linspace(-1.40, 1.40, 9)], 0.019, 6, "vent")


# (inwards from the foot, height, half width across, half depth, part)
HORN = [(0.00, 0.34, 0.082, 0.105, "horn"), (-0.020, 0.48, 0.073, 0.088, "horn"), (-0.020, 0.64, 0.063, 0.073, "horn"), (0.015, 0.80, 0.054, 0.060, "horn"), (0.090, 0.95, 0.045, 0.049, "horn"),
        (0.200, 1.075, 0.037, 0.040, "horn"), (0.325, 1.145, 0.033, 0.034, "tip"), (0.425, 1.155, 0.037, 0.029, "tip"), (0.495, 1.135, 0.018, 0.016, "tip")]


def corner(b, name, damaged):
    turn, far, size, lean = HORNS[name]
    b.bone = f"corner {name}"
    with in_frame(b, turn, 1.0):  # arm from the ring to the horn
        b.prism([(1.28, -0.20, 0.0), (far, -0.13, 0.0), (far, 0.13, 0.0), (1.28, 0.20, 0.0)], [(1.28, -0.16, 0.44), (far, -0.09, 0.30), (far, 0.09, 0.30), (1.28, 0.16, 0.44)], "corner")
    with in_frame(b, CORNERS[name]):
        for y in (-0.19, 0.19):
            with b.at(loc=(1.560, y, 0.465), rot=(0, SLOPE, 0)):
                b.lathe((0, 0, 0), [(0.085, -0.02, "dark"), (0.078, 0.025, "dark"), (0.056, 0.030, "lamp"), (0.036, 0.050, "lamp"), (0.0, 0.058, "lamp")], 10)
    b.bone = f"horn {name}"
    with in_frame(b, turn, 1.0):
        b.prism([(far - 0.165, -0.155, 0.0), (far + 0.165, -0.155, 0.0), (far + 0.165, 0.155, 0.0), (far - 0.165, 0.155, 0.0)],
                [(far - 0.115, -0.10, 0.37), (far + 0.11, -0.10, 0.37), (far + 0.11, 0.10, 0.37), (far - 0.115, 0.10, 0.37)], "horn", floor=True)
        line = {"c": HORN[:4], "b": HORN[:7]}.get(name, HORN) if damaged else HORN
        rings = []
        for i, (r, z, w, d, _) in enumerate(line):
            a, e = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
            t = unit((a[0] - e[0], e[1] - a[1]))
            # The outline lies across the way of the horn; it is flat, with a keel outside.
            rings.append([(far - r * lean + t[1] * d * p, w * q, 0.30 + (z - 0.30) * size - t[0] * d * p) for p, q in ((-0.8, -0.75), (0.2, -1.0), (1.0, -0.35), (1.0, 0.35), (0.2, 1.0), (-0.8, 0.75))])
        if len(line) < len(HORN):  # broken off slantwise, with a splinter that stands on
            rings.append([(x + 0.012 * k, y * 0.8, z + 0.045 + 0.055 * k) for k, (x, y, z) in zip((1.4, -0.4, 0.3, -0.8, 1.2, 0.2), rings[-1])])
        b.loft(rings, [p[4] for p in line[:-1]] + ["torn"] * (len(rings) - len(line)), top="torn" if len(line) < len(HORN) else None, floor=False)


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
    lines = {z: outline(d, r, z) for d, r, z in ((0.935, 1.395, 0.50), (0.935, 1.395, 0.610), (0.915, 1.375, 0.640))}
    for k, name in enumerate(CORNERS):
        b.bone = f"door {name}"
        if damaged and name == "b":
            continue
        rows = [leaf(k, lines[0.50]), leaf(k, lines[0.610]), leaf(k, lines[0.640], 0.014)]
        if flat:
            rows = [[(x, y, 0.004 + (z - 0.50) * FLAT) for x, y, z in row] for row in rows]
        turn = math.radians(CORNERS[name])
        if damaged and name == "c":  # its hinge has given way: the leaf has sunk in the middle
            hinge = HINGE[0] * np.array((math.cos(turn), math.sin(turn)))
            rows = [[(x, y, z - 0.20 * float((hinge - (x, y)) @ (math.cos(turn), math.sin(turn))) / HINGE[0]) for x, y, z in row] for row in rows]
        b.loft(rows, "edge", top="door", floor=False)
        if not flat:
            b.face([b.bm.verts.new(q) for q in rows[0][::-1]], "under")


def missile(b):
    """Stands under its hatch: a dark body with a collar in the owner's colour and a bright nose."""
    b.lathe((0.76, 0, 0), [(0.150, FLOOR, "missile"), (0.150, 0.235, "team"), (0.150, 0.300, "missile"), (0.142, 0.345, "missile"), (0.108, 0.415, "missile"), (0.062, 0.462, "tip"), (0.030, 0.484, "tip"), (0.0, 0.490, "tip")], 12)


def shaft(b, damaged):
    """What shows when the doors are open: the frame with its three arms, a dark shaft in each field, and the missiles."""
    b.bone = "shaft"
    walls = outline(0.945, 1.405, FRAME)
    for k, (name, turn) in enumerate(CORNERS.items()):
        whole = leaf(k, walls, gap=0.0)
        fields = [[(x, y, z) for x, y in offset([(q[0], q[1]) for q in whole], by)] for by, z in ((0.085, FRAME), (0.103, FRAME - 0.020), (0.103, FLOOR + 0.002))]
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
            missile(b)
            # Two bent arms that carry the hinge of the door.
            for y in (-0.21, 0.21):
                line = [(1.06, 0.285), (1.10, 0.390), (1.19, 0.455), (1.40, 0.478)]
                b.loft([[(x + u * 0.5, y + v, h - u * 0.9) for u, v in ((0.034, -0.032), (0.034, 0.032), (-0.034, 0.032), (-0.034, -0.032))] for x, h in line], "dark", floor=False, cap=False)
    b.bone = "cone"
    if not damaged:  # the cone of the buildup, flat under the bottom
        b.prism([(-0.42, -0.42, 0.001), (0.42, -0.42, 0.001), (0.42, 0.42, 0.001), (-0.42, 0.42, 0.001)], [(-0.02, -0.02, 0.0361), (0.02, -0.02, 0.0361), (0.02, 0.02, 0.0361), (-0.02, 0.02, 0.0361)], "wall")
        return
    # Of the leaf over shaft b two pieces are left on the frame; bars of its frame stick out.
    b.bone = "shaft"
    slab(b, ((-0.42, -0.30), (0.02, -0.36), (0.26, -0.10), (0.16, 0.16), (-0.08, 0.10), (-0.30, 0.24)), (-0.56, -0.36, 0.385), (13, 9, 12))
    slab(b, ((-0.17, -0.12), (0.10, -0.18), (0.19, 0.08), (-0.06, 0.15)), (-0.66, 0.42, 0.345), (-10, 6, 70))
    for a, z in (((-1.02, 0.18, 0.50), (-0.52, 0.02, 0.66)), ((-0.98, -0.05, 0.52), (-0.70, 0.16, 0.70)), ((-0.95, 0.55, 0.46), (-0.50, 0.28, 0.36))):
        b.beam(a, z, 0.055, 0.055, "torn")


def slab(b, line, at, turned, thick=0.11):
    """A broken piece of a door."""
    with b.at(loc=at, rot=turned):
        b.loft([[(x, y, -thick / 2) for x, y in line], [(x * 0.97, y * 0.97, thick / 2) for x, y in line]], "torn", top="door")


def offset(line, d):
    """Outline drawn in by d."""
    out, n = [], len(line)
    for i in range(n):
        p, q, r = (np.array(line[k % n], float) for k in (i - 1, i, i + 1))
        a, c = unit(q - p), unit(r - q)
        na, nc = np.array((-a[1], a[0])), np.array((-c[1], c[0]))
        out.append(tuple(q + (na + nc) * d / (1 + na @ nc)))
    return out


# Floor: a triangle with heavily rounded corners, fitted to the outline traced from the sprite. Distance of each side from the middle, and
# radius of the corner that follows it (counter-clockwise), in metres.
PAD = {"front": (1.46, 1.13), "back": (1.80, 1.06), "left": (1.55, 1.30)}
STRIPES = {"front": (-0.62, 0.86), "left": (-0.86, 0.50)}  # metres along the side


def pad_line(steps=9):
    """Outline of the floor, counter-clockwise."""
    out, names = [], list(PAD)
    for k, name in enumerate(names):
        a, (d, r), e = SIDES[name], PAD[name], PAD[names[(k + 1) % 3]][0]
        u, v = (np.array((math.cos(math.radians(w)), math.sin(math.radians(w)))) for w in (a, a + 120))
        middle = np.linalg.solve(np.array((u, v)), (d - r, e - r)) + CENTRE
        out += [(middle[0] + r * math.cos(w), middle[1] + r * math.sin(w)) for w in np.radians(np.linspace(a, a + 120, steps))]
    return out


def ground(b):
    b.bone = "pad"
    line = pad_line()
    n = len(line)
    small = offset(line, 0.022)
    rows = [[b.bm.verts.new((x, y, z)) for x, y in ring_] for ring_, z in ((line, 0.0), (line, 0.028), (small, TOP), ([(mix(x, CENTRE[0], 0.42), mix(y, CENTRE[1], 0.42)) for x, y in line], TOP))]
    for lo, hi in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.face((lo[i], lo[j], hi[j], hi[i]), "pad")
            if hi is rows[2]:
                b._seam(lo[i], lo[j])
            if hi is rows[3] and i % 16 == 0:
                b._seam(lo[i], hi[i])


TOP = 0.050


def rubble(b, spots, seed=3):
    """Broken pieces on the ground: (x, y, size, part)."""
    rng = np.random.default_rng(seed)
    for x, y, s, part in spots:
        turned, h = math.tau * rng.random(), s * rng.uniform(0.28, 0.5)
        line = [(math.cos(turned + math.tau * i / 5) * s * 0.55 * k, math.sin(turned + math.tau * i / 5) * s * 0.36 * k) for i, k in enumerate(rng.uniform(0.7, 1.2, 5))]
        lean = rng.uniform(-0.5, 0.5, 2)
        b.prism([(x + u, y + v, 0.0) for u, v in line], [(x + u * 0.86, y + v * 0.86, h + lean[0] * u + lean[1] * v) for u, v in line], part)


def shape(b, variant):
    damaged = "damaged" in variant
    if "doors" in variant:
        with in_frame(b, 0):
            doors(b, damaged)
        return
    with in_frame(b, 0):
        ring(b)
        if not damaged:
            doors(b, False, flat=True)
        shaft(b, damaged)
    ground(b)
    for name, turn in SIDES.items():
        with in_frame(b, turn):
            long_side(b, name)
    for name in CORNERS:
        corner(b, name, damaged)
    if damaged:
        b.bone = "pad"
        rubble(b, ((1.78, 1.24, 0.15, "horn"), (1.50, 1.62, 0.12, "horn"), (0.10, -1.66, 0.16, "edge"), (0.32, -1.72, 0.10, "band"), (1.72, -1.02, 0.13, "band"), (-1.40, -0.72, 0.14, "edge"), (-1.10, -0.94, 0.10, "wall")))
        # The upper half of horn c lies beside its stump.
        with b.at(loc=(1.76, 0.98, 0.095), rot=(0, 86, 100)):
            b.tube([(0, 0, -0.24), (0.03, 0, 0.0), (0.12, 0, 0.21)], [0.058, 0.044, 0.024], 7, "horn", cap=True)


def lights(b, damaged):
    n = math.radians(SLOPE)
    for name, turn in CORNERS.items():
        if damaged and name != "a":
            continue
        for row, y in enumerate((-0.19, 0.19)):
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            b.glow(world(turn, 1.560 + math.sin(n) * 0.07, y, 0.465 + math.cos(n) * 0.07), (math.sin(n) * c, math.sin(n) * s, math.cos(n)), 0.32, 0.30, row)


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
        way, far, *_ = HORNS[name]
        at = world(way, far, 0, 0.10, 1.0)
        across = (-math.sin(math.radians(way)), math.cos(math.radians(way)), 0)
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

def sides(x, y):
    """For points round the middle: distance of the long side they belong to, and metres along it."""
    out = np.stack([x * math.cos(math.radians(a)) + y * math.sin(math.radians(a)) for a in SIDES.values()])
    along = np.stack([-x * math.sin(math.radians(a)) + y * math.cos(math.radians(a)) for a in SIDES.values()])
    k = np.argmax(out, axis=0)
    return np.take_along_axis(out, k[None], 0)[0], np.take_along_axis(along, k[None], 0)[0]


def slabs(p, gap=0.030):
    """Broken floor: 1 in the cracks between its pieces, and a number per piece."""
    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    q = p[:, :2] + 0.05 * np.stack([noise(p, 5, 3, 61) - 0.5, noise(p, 5, 3, 62) - 0.5], 1) + 0.03 * np.stack([noise(p, 17, 3, 63) - 0.5, noise(p, 17, 3, 64) - 0.5], 1)
    seeds = np.random.default_rng(8).uniform(-2.2, 2.2, (62, 2))
    d, near = cKDTree(seeds).query(q, k=2, workers=4)
    wide = gap * (0.3 + 2.6 * step(0.42, 0.74, noise(p, 1.9, 3, 65)))
    return step(wide, wide * 0.5, d[:, 1] - d[:, 0]), near[:, 0]


def concrete(t, sel, tone=0.0, stains=0.8, grey=0.7, rim=None):
    """The pebbly stone of doors and frame: grey, with ochre clouds as in the sprite, and fine grain as in the render."""
    import materials as m
    from materials_nod import nod_slab
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    far = np.full(len(p), 9.0) if rim is None else rim
    nod_slab(t, sel, far, np.full(len(p), 9.0), stains=0.0, warm=True)
    cloud = step(0.47, 0.64, noise(p, (2.3, 2.3, 1), 5, 7))
    m.retint(t, sel, to=(270, 1.0), w=grey)  # the sun of the game adds the yellow
    t.col[sel] = mix(t.col[sel], rgb(126, 108, 64), stains * cloud * (0.6 + 0.4 * step(0.4, 0.6, noise(p, 9, 3, 9))))
    m.darken(t, sel, -tone + 9 * step(0.52, 0.70, noise(p, 3.1, 4, 15)) + 11 * (0.5 - noise(p, 34, 2, 16)))
    t.metal[sel], t.rough[sel] = 0, 0.85


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, nod_bare, nod_black, nod_grime, nod_plates, nod_slab, nod_steel, unround
    from paint_lib import fractures, line, metal, mix, noise, rgb, step
    from scipy.spatial import cKDTree

    damaged = "damaged" in variant
    if not variant:  # the flat copies of the doors get the paint of the doors: same place, same light
        flat = t["door edge"]
        t.p[flat, 2] = 0.50 + (t.p[flat, 2] - 0.004) / FLAT
        t.ao[flat] = 1
        t.ao[t["wall"] & (t.p[:, 2] < 0.045)] = 1
    p, n = t.p, t.n
    x, y, z = p[:, 0] - CENTRE[0], p[:, 1] - CENTRE[1], p[:, 2]
    out, along = sides(x, y)
    inside = np.hypot(x, y) < 1.30 * S
    unround(t)

    # The ring: near black, a little lighter towards the light, its upper rim worn.
    s = t["band corner wall rim"]
    way = np.arctan2(y, x)[s] * 1.3
    nod_plates(t, s, along[s], z[s] * 1.4, (), base=-25.0, seed=3)
    m.darken(t, s, 13 * (noise(p[s], (4.5, 4.5, 7), 4, 51) - 0.5) * 2 + 10 * step(0.54, 0.70, noise(p[s], 7, 4, 52)))
    nod_grime(t, s, way, -z[s], 0.9, seed=5)
    m.darken(t, t["wall"], 10)
    m.darken(t, t["rim"], -9)
    m.darken(t, t["corner"], -4)
    nod_steel(t, t["rib"], "nod_panel", -2, 0.8)
    nod_steel(t, t["horn"], "steel_dark", -12, 0.7, 0.34)
    s = t["horn"]
    m.darken(t, s, 10 * step(0.36, 0.80, z[s]) + 9 * (noise(p[s], (14, 14, 1.8), 3, 53) - 0.5) * 2)
    nod_steel(t, t["tip"], "steel", 2, 0.3, 0.30)
    nod_steel(t, t["dark"], "machinery", -8)
    nod_steel(t, t["missile"], "nod_panel", -8, 0.6, 0.34)
    s = t["missile"]
    m.seam(t, s, np.abs(z[s] - 0.345), "vehicle")
    s = t["hall"]
    nod_steel(t, s, "machinery", -8, 0.6)
    fold = line(along[s], 0.15, 0.05)
    m.darken(t, s, 9 * fold)
    t.h[s] -= 0.010 * fold
    keep = t["band corner wall rim rib horn dark hall"]
    m.chips(t, t["band rim corner"], size=0.45)
    m.rubbed(t, t["rib horn dark"])
    m.finish(t, keep, 0.5)
    t.metal[t["rib horn dark tip missile"]] = 0.3
    s = t["band corner wall rim"]
    t.metal[s], t.rough[s] = 0.10, np.maximum(t.rough[s], 0.62)  # else the rounded corner throws the sun back as a white spot
    s = t["wall"] & (np.hypot(x, y) > 0.7)  # not the cone of the buildup
    m.foot(t, s, TOP, high=0.12, name="stain", k=0.45)
    nod_bare(t, t["pipe"], 0.92, name="pipe")
    # The cage is bare worn metal that catches the light, grimy in its corners.
    s = t["vent"]
    metal(t, s, rgb(196, 198, 206), 0.9, 0.32, 0.60)
    m.darken(t, s, 16 * step(0.46, 0.64, noise(p[s], 11, 4, 74)) + 14 * step(0.16, 0.07, z[s]))
    t.metal[s] = 0.60

    # Doors: poured stone, a worn edge.
    s = t["door"]
    concrete(t, s, -18.0, 0.95, 0.85)
    s = t["edge"]
    concrete(t, s, 5.0, 0.20, 0.8)  # rubbed pale, as in the sprite and on the old model
    m.darken(t, s, 9 * step(0.50, 0.66, noise(p[s], 6, 4, 54)))
    t.ao[t["door edge"]] = np.maximum(t.ao[t["door edge"]], 0.75)
    joint = t["edge"] & (out < 0.80 * S) & (np.hypot(x, y) < 1.02 * S)
    m.darken(t, joint, 5)  # shut doors nearly touch: a soft line with worn rims, not a black slit
    s = t["under"]
    concrete(t, s, -14.0, 0.4, 0.8)
    t.ao[s] = np.maximum(t.ao[s], 0.8)
    lane = np.full(int(s.sum()), 9.0)  # the deep groove along the rim of the underside, as on the open silo
    for turn in CORNERS.values():
        a = math.radians(turn)
        across, far = np.abs(-x[s] * math.sin(a) + y[s] * math.cos(a)) / S, (x[s] * math.cos(a) + y[s] * math.sin(a)) / S
        wing = np.minimum.reduce([0.935 - (x[s] * math.cos(a + k) + y[s] * math.sin(a + k)) / S for k in (-math.pi / 3, math.pi / 3)])
        seam = far * math.sin(math.radians(60)) - across * math.cos(math.radians(60))
        lane = np.where(seam > 0, np.minimum.reduce([wing, seam, 1.395 - far]), lane)
    cut = step(0.030, 0.020, np.abs(lane - 0.15))
    m.darken(t, s, 26 * cut)
    t.h[s] -= 0.010 * cut
    s = t["frame"]
    concrete(t, s, -12.0, 0.4, 0.8)
    t.ao[s] = np.maximum(t.ao[s], 0.6)

    # The floor: broken pieces, ochre earth between and over them, warning stripes beside the three sides.
    s = t["pad"]
    q = p[s]
    edge = np.array(pad_line(), np.float32)
    edge = np.concatenate([mix(a, c, np.linspace(0, 1, 24, endpoint=False)) for a, c in zip(edge, np.roll(edge, -1, 0))])
    rim = cKDTree(edge).query(q[:, :2], workers=8)[0].astype(np.float32)
    t.edge[s] = 0
    nod_slab(t, s, np.maximum(rim, 0.075), np.maximum(0, out[s] - 1.36 * S), stains=0.6, warm=True)
    crack, piece = slabs(q)
    tone = np.random.default_rng(6).uniform(-6, 7, 62)[piece]
    m.darken(t, s, 1 + tone + 9 * step(0.50, 0.66, noise(q, 5, 5, 71)))
    strip = np.zeros(int(s.sum()), np.float32)
    for name, (lo, hi) in STRIPES.items():
        a, d = math.radians(SIDES[name]), PAD[name][0]
        off, far = x[s] * math.cos(a) + y[s] * math.sin(a), y[s] * math.cos(a) - x[s] * math.sin(a)
        strip = np.maximum(strip, step(d - 0.190, d - 0.182, off) * step(d - 0.035, d - 0.043, off) * step(lo, lo + 0.008, far) * step(hi, hi - 0.008, far))
    m.stripes(t, s, along[s] + out[s], strip.astype(np.float32), 0.27, 0.35)
    m.darken(t, s, 6 * strip)
    crack = crack * (1 - 0.85 * strip) * step(0.02, 0.10, rim)  # the stripes stay whole, and the edge clean
    earth = np.maximum(crack, 0.30 * step(0.50, 0.64, noise(q, 2.4, 4, 72)) * (1 - strip))
    soil = mix(rgb(62, 50, 34), rgb(122, 100, 66), noise(q, 13, 4, 66))
    t.col[s] = mix(t.col[s], soil, 0.80 * earth)
    t.h[s] += 0.009 * (1 - crack)
    t.rough[s], t.metal[s] = 0.93, 0
    t.ao[s] = np.maximum(t.ao[s], 0.55)

    # Black: shafts, the mouth in the cage, the joint under the rim of the doors.
    s = t["pit"]
    nod_steel(t, s, "machinery", -14)
    t.ao[s] = 1
    nod_black(t, s, 0.55 + 0.42 * step(0.24, 0.06, z[s]))
    nod_black(t, t["gap"], 0.9)
    s = t["hall"]
    t.ao[s] = np.maximum(t.ao[s], 0.4)
    s = t["team"] & ~inside
    calm_red(t, s, 0, (tuple(world(0, 1.24, -0.55, 0.3)) + (0.22,), tuple(world(240, 1.24, 0.35, 0.3)) + (0.20,)), 5)
    m.darken(t, s, 8 * step(0.50, 0.66, noise(p[s], (5, 5, 9), 4, 73)))
    s = t["team"] & inside
    calm_red(t, s, 6, (), 6)
    t.ao[s] = 1
    s = t["lamp"]
    t.col[s], t.rough[s], t.metal[s] = rgb(120, 122, 146), 0.22, 0
    t.glow[s] = rgb(20, 22, 44)
    if not damaged:
        return
    nod_black(t, t["hall frame"], 0.45)
    s = t["torn"]
    nod_steel(t, s, "machinery", -10)
    m.smudge(t, s, "rust", 0.35 * step(0.50, 0.64, noise(p[s], 8, 4, 9)))
    hole = tuple(world(180, 0.62, 0.05, 0.55))
    far = np.linalg.norm((p - np.float32(hole)) / (1, 1.15, 1), axis=1)
    s = ~t["torn pit gap missile"]
    m.smudge(t, s, "soot", 0.85 * step(1.05, 0.50, far[s] + 0.45 * (noise(p[s], 5, 4, 33) - 0.5)))
    foot = tuple(world(HORNS["c"][0], HORNS["c"][1], 0, 0.6, 1.0))
    near = np.linalg.norm(p - np.float32(foot), axis=1)
    m.smudge(t, s, "soot", 0.7 * step(0.55, 0.20, near[s] + 0.25 * (noise(p[s], 6, 4, 34) - 0.5)))
    s = t["door edge band corner rim"]
    mask = np.zeros(len(z), np.float32)
    mask[s] = fractures(p[s] * 0.75 + (0.3, 0.1, 0)) * step(1.75, 1.05, np.minimum(far, near + 0.7)[s] + 0.5 * (noise(p[s], 2, 3, 35) - 0.5))
    m.cracks(t, slice(None), mask)
