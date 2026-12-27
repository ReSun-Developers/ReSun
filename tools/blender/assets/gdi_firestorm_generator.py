"""GDI Firestorm Generator (GAFIRE), 3x2 cells: a crater like a bowl turned over, full of plasma, and over it a heavy cap on a jointed arm between two
leaning pillars.

Places, sizes, colours of the team, lamps and plasma after the original sprite; the trestles, the ribbed cap, the slots in the
pillars and the blocks at their feet after Rewire. Everything is built around the middle of the crater, CX to the right of the
middle of the footprint."""
import math
import random

from buildup_poses import Bone, disc, late, mix, ramp
from gdi_component_tower import dirt, grooves, prune, solid, torn, wounds
from gdi_construction_yard import bevelled, holed, ragged
from gdi_war_factory import inset, raised

NAME = "gdi_firestorm_generator"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_firestorm_generator_art.tres"
SIZE = {"": 2048, "damaged": 2048, "plasma": 512}
VARIANTS = ("", "damaged", "plasma")
PARTS = ["gold", "sand", "team", "pad", "steel", "dark", "ring", "pool", "cap", "hood", "cell", "lamp", "glow", "torn", "plasma", "bolt"]
BEVEL = 0.013
SHARP = 30.0
# The lamps on the pillars take turns: 6 pictures of 4 ticks. The rim of the crater lights up with each of them.
CHASE = {"seconds": 1.6, "steps": 6, "row_delay": 3, "energy": 2.2, "warm": (0.6, 0.6, 0.8), "flash": (1.0, 1.0, 1.0), "pale": (0.8, 0.8, 1.0), "flare": (0.42, 0.42, 1.0),
         "deep": (0.3, 0.3, 0.95)}

CX = 0.92
CRATER, RIM, WELL = 1.64, 1.05, 0.70  # radii at the ground and of the pale ring
RING_Z, RING_OUT, FLOOR = 0.59, 0.618, 0.14
STEP, GROUND = 0.045, 0.090  # top of the lower and of the upper level of the pad
BOWL = [(1.615, 0.13), (1.56, 0.28), (1.45, 0.41), (1.30, 0.515), (1.125, 0.585)]  # radius and height of its outside, from the foot to the collar
# Its plates between two azimuths; the one in the owner's colour is not among them.
PLATES = [(-67 + 30 * i, -39 + 30 * i) for i in range(8)] + [(173, 200), (202, 229), (231, 258)]
PILLARS = (-0.76, 0.50)  # their y
FOOT, HEAD = (-1.98, 0.62), (-2.98, 1.86)  # x, z of the ends of a pillar
SHOULDER, ELBOW = (-2.42, 1.52), (-0.98, 2.40)
CAP = (0.0, 0.0, 1.56)
ARM_Y = -0.13
PORTS = (182, 199, 216, 233, 249)
TEAM_AT, TEAM_HALF = -84, 15.0  # azimuth of the plate in the owner's colour
LEAN = math.degrees(math.atan2(FOOT[0] - HEAD[0], HEAD[1] - FOOT[1]))
LAMPS = [(HEAD[0] + 0.13, y - 0.13, HEAD[1] + 0.13) for y in PILLARS]


def bowl(t, up=0.0):
    """Radius and height on the outside of the crater: t from the foot (0) to the collar (1), up above the surface."""
    k = min(max(t, 0.0), 1.0) * (len(BOWL) - 1)
    i = min(int(k), len(BOWL) - 2)

    def slope(j):
        (r0, z0), (r1, z1) = BOWL[max(j - 1, 0)], BOWL[min(j + 1, len(BOWL) - 1)]
        d = math.hypot(r1 - r0, z1 - z0)
        return (z1 - z0) / d, (r0 - r1) / d

    (r0, z0), (r1, z1), a, c = BOWL[i], BOWL[i + 1], slope(i), slope(i + 1)
    f = k - i
    return mix(r0, r1, f) + up * mix(a[0], c[0], f), mix(z0, z1, f) + up * mix(a[1], c[1], f)


def on_bowl(az, t, up=0.0):
    (r, z), a = bowl(t, up), math.radians(az)
    return r * math.cos(a), r * math.sin(a), z


def bowl_plate(b, a0, a1, part, t0=0.0, t1=0.98, up=0.060, sink=-0.03):
    """Thick plate that follows the bowl between two azimuths."""
    steps = [i / 4 for i in range(1, 4) if t0 + 0.04 < i / 4 < t1 - 0.04]
    n = max(1, round((a1 - a0) / 11))
    line = [(t0, sink)] + [(t, up) for t in [t0, *steps, t1]] + [(t1, sink)]
    with solid(b):
        b.loft([[on_bowl(mix(a0, a1, i / n), t, w) for t, w in line] for i in range(n + 1)], part)


def crater(b, damaged):
    b.bone = "crater"
    # A heavy foot, a dark gap under the plates, a high collar around the pale ring, and a deep well with a ledge.
    b.lathe((0, 0, 0), [(CRATER + 0.08, 0.03, "steel"), (CRATER + 0.08, 0.115, "steel"), (CRATER + 0.05, 0.145, "steel"), (1.60, 0.145, "dark"), (1.575, 0.10, "dark"), (bowl(0.5, -0.03)[0], bowl(0.5, -0.03)[1], "dark"),
                        (RIM + 0.05, 0.545, "steel"), (RIM + 0.045, 0.625, "steel"), (RIM + 0.02, 0.650, "steel"), (RIM - 0.015, 0.650, "steel"), (RIM - 0.03, RING_OUT, "ring"),
                        (WELL + 0.03, RING_Z, "ring"), (WELL, RING_Z - 0.02, "pool"), (WELL - 0.02, 0.41, "pool"), (WELL - 0.07, 0.40, "pool"), (WELL - 0.09, FLOOR, "pool"), (0, FLOOR, "pool")], 40)
    for a0, a1 in PLATES:
        bowl_plate(b, a0, a1, "gold")
    # A pale cell between two of them.
    bowl_plate(b, TEAM_AT + 74.9, TEAM_AT + 77.1, "cell", 0.10, 0.86, 0.045)
    # Hatches bolted onto some, louvres in one.
    for a0, a1, t0, t1 in ((-61, -45, 0.24, 0.74), (-1, 15, 0.30, 0.80), (59, 75, 0.24, 0.74), (119, 135, 0.30, 0.80)):
        bowl_plate(b, a0, a1, "sand", t0, t1, 0.088, 0.03)
    for t in (0.36, 0.48, 0.60):
        bowl_plate(b, -31, -18, "dark", t, t + 0.055, 0.082, 0.03)
    # Clamps that hold the plates to the collar, and blocks on the foot, in the gaps between the plates.
    for az in (-101, -68, -38, 22, 52, 82, 112, 172):
        with b.at(rot=(0, 0, az)):
            with solid(b):
                b.loft([[(r, v, z) for r, z in ((1.050, 0.565), (1.060, 0.680), (1.125, 0.680), (1.270, 0.618), (1.255, 0.50))] for v in (-0.055, 0.055)], "steel")
            b.box((1.685, 0, 0.165), (0.13, 0.17, 0.10), "steel", taper=0.018)
    # The plate in the owner's colour, thicker than the others.
    lo, hi = TEAM_AT - TEAM_HALF, TEAM_AT + TEAM_HALF
    if damaged:
        for a0, a1 in ((lo, lo + 1.8), (hi - 1.8, hi)):
            bowl_plate(b, a0, a1, "team", 0.0, 0.98, 0.085)
        half = math.radians(TEAM_HALF - 0.1)
        outer = [(-half, i / 5) for i in range(5, 0, -1)] + [(-half + 2 * half * i / 3, 0.0) for i in range(3)] + [(half, i / 5) for i in range(5)] + [(half - 2 * half * i / 3, 1.0) for i in range(3)]
        holed(b, lambda u, v, w: on_bowl(TEAM_AT + math.degrees(u), v * 0.98, 0.085 + w), outer, ragged(-0.19, 0.17, 0.18, 0.78, 13, 5, 0.42), "team", 0.05, 0.10)
        b.beam(on_bowl(TEAM_AT - 8, 0.20, -0.01), on_bowl(TEAM_AT + 5, 0.72, 0.14), 0.04, 0.04, "steel")
    else:
        bowl_plate(b, lo, hi, "team", 0.0, 0.98, 0.085)
        bowl_plate(b, lo + 4, hi - 4, "team", 0.16, 0.66, 0.110, 0.05)
    # Round ports on the side of the arm.
    for i, az in enumerate(PORTS):
        at, tilt = on_bowl(az, 0.44, 0.055), 40
        if damaged and i in (3, 4):
            with b.at(loc=at, rot=(0, tilt, az)):
                b.lathe((0, 0, 0), [(0.105, 0.0, "torn"), (0.075, 0.035, "torn"), (0, 0.0, "torn")], 7)
            continue
        with b.at(loc=at, rot=(0, tilt, az)):
            b.lathe((0, 0, 0), [(0.115, 0.0, "steel"), (0.115, 0.07, "steel"), (0.085, 0.08, "steel"), (0.085, 0.17, "steel"), (0.058, 0.17, "dark"), (0.050, 0.10, "glow"), (0, 0.10, "glow")], 10)


def trestle(b, i, y, broken):
    """Foot of a pillar: two splayed legs under a thick saddle."""
    b.bone = f"foot {i}"
    line = [(-3.00, 0.13), (-2.54, 0.13), (-2.36, 0.50), (-2.20, 0.50), (-2.02, 0.13), (-1.62, 0.13), (-1.66, 0.70), (-1.82, 0.93), (-2.74, 0.93), (-2.90, 0.70)]
    if broken:
        line = [(-2.66, 0.44), (-2.50, 0.36), (-2.36, 0.50), (-2.20, 0.50), (-2.02, 0.13), (-1.62, 0.13), (-1.66, 0.70), (-1.82, 0.93), (-2.74, 0.93), (-2.86, 0.66), (-2.74, 0.62)]
    hy = 0.37
    with solid(b):
        b.loft([[(x, v, z) for x, z in inset(line, -d)] for v, d in ((y - hy, -0.035), (y - hy + 0.04, 0), (y + hy - 0.04, 0), (y + hy, -0.035))], "team")
    # Raised plate on the saddle, with the steel collar of the pillar.
    with solid(b):
        b.loft([[(x, v, z) for x, z in ((-2.88, 0.74), (-1.65, 0.74), (-1.79, 0.965), (-2.76, 0.965))] for v in (y - hy - 0.04, y - hy + 0.10)], "team")
    b.box((-2.28, y, 0.97), (0.86, 0.60, 0.10), "steel", taper=0.03)
    for x, w in ((-2.77, 0.50), (-1.82, 0.44)):
        if not (broken and x < -2.5):
            b.box((x, y, 0.115), (w, 0.82, 0.13), "steel", taper=0.025)
    b.box((-2.28, y, 0.30), (0.62, 0.42, 0.44), "dark")
    # Thick plates on the legs.
    face = y - hy
    if not broken:
        raised(b, [(-2.94, face, 0.19), (-2.62, face, 0.19), (-2.50, face, 0.44), (-2.50, face, 0.69), (-2.86, face, 0.69)], (0, -1, 0), 0.035, "team", 0.018)
    raised(b, [(-1.95, face, 0.19), (-1.69, face, 0.19), (-1.71, face, 0.69), (-2.10, face, 0.69), (-2.10, face, 0.50)], (0, -1, 0), 0.035, "team", 0.018)
    # Buffer towards the crater and the jack beside the outer leg.
    if i == 0:
        bevelled(b, [(-1.66, 0.13), (-1.42, 0.13), (-1.42, 0.40), (-1.50, 0.62), (-1.66, 0.62)], "y", y - 0.31, y + 0.10, "sand", 0.03, 0.03)
    else:
        bevelled(b, [(-1.66, 0.13), (-1.50, 0.13), (-1.50, 0.56), (-1.56, 0.66), (-1.66, 0.66)], "y", y - 0.30, y + 0.30, "sand", 0.03, 0.03)


def pillar(b, i, y, damaged):
    b.bone = f"pillar {i}"
    d = math.hypot(HEAD[0] - FOOT[0], HEAD[1] - FOOT[1])
    with b.at(loc=(FOOT[0], y, FOOT[1]), rot=(0, -LEAN, 0)):
        # Upright: Z runs along the pillar, +X is the side with the slot.
        bevelled(b, [(-0.27, -0.10), (0.20, -0.10), (0.20, d - 0.02), (0.12, d + 0.10), (-0.12, d + 0.12), (-0.27, d - 0.06)], "y", -0.235, 0.235, "gold", 0.04, 0.035)
        with solid(b):
            b.loft([[(0.19 + dx, u, v) for u, v in ((-0.125 + c, 0.56 + c), (0.125 - c, 0.56 + c), (0.125 - c, 1.34 - c), (-0.125 + c, 1.34 - c))]
                    for dx, c in ((0.0, 0), (0.045, 0), (0.055, 0.012), (0.055, 0.035), (0.020, 0.040))], "steel", "cell" if not damaged or i else "dark")
        for v in (0.80, 1.08):
            b.box((0.235, 0, v), (0.04, 0.20, 0.045), "steel", floor=True)
        # Cheek plates on the outer sides.
        for s in (-1, 1):
            with solid(b):
                b.loft([[(u, s * w, v) for u, v in ((-0.20 + c, 0.40 + c), (0.12 - c, 0.40 + c), (0.12 - c, 0.98 - c), (-0.06, 1.22 - c), (-0.20 + c, 1.22 - c))] for w, c in ((0.22, 0), (0.262, 0), (0.272, 0.012))], "sand")
        b.box((-0.03, 0, d + 0.12), (0.17, 0.20, 0.06), "steel", taper=0.02)
    x, y, z = LAMPS[i]
    b.lathe((x - 0.02, y + 0.02, z - 0.08), [(0.062, -0.05, "steel"), (0.062, 0.045, "steel"), (0.050, 0.05, "lamp"), (0.045, 0.10, "lamp"), (0, 0.13, "lamp")], 8)


def along(p, q, s, up=0.0):
    """Point between two joints of the arm, up above their line."""
    dx, dz = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dz)
    return p[0] + dx * s - dz / d * up, p[1] + dz * s + dx / d * up


def arm(b, damaged):
    y = ARM_Y
    # Shoulder: a thick drum between the pillars with its motor.
    b.bone = "shoulder"
    with b.at(loc=(SHOULDER[0], y, SHOULDER[1]), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0, -0.42, "steel"), (0.17, -0.42, "steel"), (0.17, -0.30, "steel"), (0.29, -0.28, "dark"), (0.29, 0.28, "steel"), (0.17, 0.30, "steel"), (0.17, 0.42, "steel"),
                            (0, 0.42, "steel")], 14)
    b.box((-2.50, y, 1.08), (0.46, 0.62, 0.60), "dark", taper=0.05)
    b.box((-2.76, y, 1.40), (0.30, 0.46, 0.34), "steel", taper=0.03)
    b.bone = "arm"
    # Main beam in two sleeves, thinner towards the elbow, with rams on both sides.
    for s0, s1, w, up, low, part in ((-0.08, 0.62, 0.20, 0.19, 0.17, "steel"), (0.55, 1.02, 0.155, 0.14, 0.13, "dark")):
        pts = [along(SHOULDER, ELBOW, s, u) for s, u in ((s0, -low), (s1, -low * 0.85), (s1, up * 0.85), (s0, up))]
        bevelled(b, pts, "y", y - w, y + w, part, 0.035, 0.03)
    pts = [along(SHOULDER, ELBOW, s, u) for s, u in ((0.10, 0.17), (0.54, 0.155), (0.50, 0.225), (0.14, 0.24))]
    bevelled(b, pts, "y", y - 0.13, y + 0.13, "hood", 0.02, 0.018)
    for s in (0.60,):
        pts = [along(SHOULDER, ELBOW, s + ds, u) for ds, u in ((-0.03, -0.18), (0.03, -0.18), (0.03, 0.18), (-0.03, 0.18))]
        bevelled(b, pts, "y", y - 0.225, y + 0.225, "sand", 0.015, 0.015)
    for s in (-1, 1):
        v = y + s * 0.265
        p, q, m = along(SHOULDER, ELBOW, 0.02, -0.30), along(SHOULDER, ELBOW, 0.84, -0.06), along(SHOULDER, ELBOW, 0.50, -0.16)
        b.tube([(p[0], v, p[1]), (m[0], v, m[1])], 0.060, 8, "dark", cap=True)
        b.tube([(m[0], v, m[1]), (q[0], v, q[1])], 0.032, 6, "steel", cap=True)
    b.bone = "head"
    # Elbow: a block with the owner's plate on both cheeks and its axle.
    ex, ez = ELBOW
    block = [(ex - 0.24, ez - 0.17), (ex + 0.10, ez - 0.25), (ex + 0.30, ez - 0.13), (ex + 0.30, ez + 0.06), (ex + 0.08, ez + 0.22), (ex - 0.18, ez + 0.20)]
    bevelled(b, block, "y", y - 0.26, y + 0.26, "dark", 0.04, 0.03)
    for s in (-1, 1):
        with solid(b):
            b.loft([[(ex + 0.03 + u, y + s * w, ez + v) for u, v in ((-0.145 + c, 0), (0, -0.145 + c), (0.145 - c, 0), (0, 0.145 - c))] for w, c in ((0.25, 0), (0.29, 0), (0.30, 0.012))], "team")
    with solid(b):
        b.loft([[(ex - 0.10 + dx, y + u, ez + 0.20 + dz + h) for u in (0,) for dx, dz, u in ((-0.07, 0.004, -0.13), (0.15, 0.0, -0.13), (0.15, 0.0, 0.13), (-0.07, 0.004, 0.13))] for h in (0.0, 0.035)], "team")
    # Forearm down to the hood.
    hx, hz = -0.36, 2.11
    pts = [along((ex + 0.10, ez), (hx, hz), s, u) for s, u in ((0.1, -0.13), (1.05, -0.12), (1.05, 0.13), (0.1, 0.15))]
    bevelled(b, pts, "y", y - 0.17, y + 0.17, "steel", 0.035, 0.03)
    b.tube([(ex + 0.12, y - 0.20, ez + 0.02), (ex + 0.36, y - 0.24, ez - 0.02), (-0.30, y - 0.24, 2.10)], 0.030, 6, "dark")


def cap(b, damaged):
    from asset_lib import rect

    b.bone = "head"
    x, y, z = CAP
    # Round body with ribs, its underside with the emitter.
    outer = [(0.40, -0.06, "glow"), (0.42, -0.10, "steel"), (0.66, -0.10, "steel"), (0.72, -0.07, "cap"), (0.88, -0.01, "cap"), (0.955, 0.12, "cap"), (0.965, 0.32, "cap"), (0.92, 0.47, "cap"),
             (0.74, 0.58, "cap"), (0.40, 0.60, "cap")]
    b.lathe((x, y, z), [(0, -0.06, "glow")] + outer, 32)
    b.lathe((x, y, z), [(0.985, 0.195, "steel"), (0.985, 0.255, "steel"), (0.94, 0.27, "steel")], 32)
    # Hood: a bent grey plate that grips it from above.
    zt = z + 0.42
    steps = ((zt + 0.02, 0.70, 0.66, 0.10), (zt + 0.09, 0.72, 0.68, 0.10), (zt + 0.30, 0.45, 0.40, 0.05), (zt + 0.33, 0.42, 0.37, 0.05))
    rings = [rect(-0.02, 0, h, hx, hy, c) for h, hx, hy, c in steps]
    if damaged:
        b.loft(rings[:3], "hood", cap=False)
        top = [(p[0], p[1]) for p in rings[2]]
        holed(b, lambda u, v, w: (u, v, zt + 0.30 + w), top, ragged(-0.08, 0.40, -0.32, 0.18, 9, 4, 0.36), "hood", 0.04, 0.24)
        b.beam((0.0, -0.25, zt + 0.16), (0.28, 0.02, zt + 0.40), 0.045, 0.04, "steel")
    else:
        b.loft(rings, "hood", floor=True)
        b.loft([rect(0.10, 0, h, hx, hy, 0.03) for h, hx, hy in ((zt + 0.32, 0.22, 0.24), (zt + 0.375, 0.22, 0.24), (zt + 0.39, 0.20, 0.22))], "steel", floor=False)
    # Claws that hold the cap at the corners of the hood.
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = math.degrees(math.atan2(sy, sx))
            with b.at(rot=(0, 0, a)):
                with solid(b):
                    b.loft([[(r, v, h) for v in (-w, w)] + [(r2, w, h2), (r2, -w, h2)] for r, h, r2, h2, w in
                            ((0.80, zt + 0.07, 0.80, zt + 0.16, 0.10), (0.92, z + 0.42, 1.03, z + 0.45, 0.09), (0.93, z + 0.08, 1.03, z + 0.07, 0.06))], "steel")


def body(b, damaged):
    b.bone = "pad"
    pad = [(0.92, -1.94), (1.93, -0.94), (1.93, 1.0), (0.95, 1.94), (-0.50, 1.94), (-1.35, 1.36), (-3.50, 1.36), (-3.64, 1.22), (-3.64, -1.46), (-3.10, -1.94)]
    # Two levels: a rim all around, and the slab that carries everything a step above it.
    b.loft([[(x, y, z) for x, y in inset(pad, d)] for d, z in ((0, 0), (0, STEP - 0.012), (0.018, STEP), (0.135, STEP), (0.140, GROUND - 0.012), (0.158, GROUND))], "pad", floor=False)
    crater(b, damaged)
    for i, y in enumerate(PILLARS):
        trestle(b, i, y, damaged and i == 0)
        pillar(b, i, y, damaged)
    # Hoses from the machine to the crater, blocks on the pad before it.
    b.bone = "hoses"
    for v, z in ((-0.28, 0.17), (-0.10, 0.17), (0.08, 0.17)):
        b.tube([(-2.10, v, 0.46), (-1.90, v, 0.36), (-1.78, v, z + 0.05), (-1.60, v, z), (-1.42, v, z + 0.05)], 0.058, 6, "dark")
    if damaged:
        b.lathe((-2.60, -1.45, GROUND - 0.005), [(0.20, 0.0, "torn"), (0.13, 0.05, "torn"), (0, 0.01, "torn")], 9)
        with b.at(loc=(-2.86, -1.56, 0.16), rot=(68, 12, 30)):
            b.lathe((0, 0, 0), [(0, -0.12, "steel"), (0.13, -0.12, "steel"), (0.13, 0.06, "steel"), (0.09, 0.10, "dark"), (0, 0.10, "dark")], 8)
    else:
        b.lathe((-2.62, -1.42, 0), [(0.24, 0.06, "steel"), (0.24, 0.135, "steel"), (0.17, 0.155, "dark"), (0.17, 0.27, "steel"), (0.12, 0.33, "steel"), (0, 0.33, "steel")], 10)
        b.beam((-2.62, -1.40, 0.24), (-2.62, -1.05, 0.40), 0.11, 0.11, "steel")
    bevelled(b, [(-2.22, 0.07), (-1.86, 0.07), (-1.86, 0.21), (-1.93, 0.28), (-2.15, 0.28), (-2.22, 0.21)], "y", -1.58, -1.28, "sand", 0.03, 0.03)
    arm(b, damaged)
    cap(b, damaged)
    if damaged:
        b.bone = "pad"
        for x, y, s, yaw, part in ((-0.26, -1.76, 0.12, 25, "team"), (0.16, -1.82, 0.08, 60, "team"), (0.44, -1.78, 0.06, 15, "steel"), (-1.55, -1.42, 0.10, 40, "steel"),
                                   (-3.12, -1.18, 0.13, 20, "team"), (-3.30, -0.92, 0.08, 65, "team"), (-1.05, -1.60, 0.07, 10, "torn")):
            b.box((x, y, (STEP if y < -1.78 else GROUND) + s * 0.28), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.17)


# --- Plasma

SHOTS, TONGUES = 8, 5


def plasma(b):
    rng = random.Random(21)
    b.bone = "swirl"
    # A shallow dish of light that turns in the well.
    b.lathe((0, 0, FLOOR), [(WELL - 0.085, 0.07, "plasma"), (0.42, 0.045, "plasma"), (0.24, 0.085, "plasma"), (0.10, 0.16, "plasma"), (0, 0.19, "plasma")], 28)
    # Tongues that rise from it one after the other.
    for i in range(TONGUES):
        b.bone = f"tongue {i}"
        a = math.tau * (i * 2 % TONGUES) / TONGUES + 0.4
        x, y = 0.30 * math.cos(a), 0.30 * math.sin(a)
        rings = []
        for k, (r, h) in enumerate(((0.10, 0.0), (0.135, 0.13), (0.085, 0.35), (0.055, 0.56), (0.012, 0.79))):
            sx, sy = x * (1 - 0.10 * k) + 0.03 * math.sin(2.2 * k + i), y * (1 - 0.10 * k) + 0.03 * math.cos(1.9 * k + i)
            rings.append([(sx + r * math.cos(c), sy + r * math.sin(c), FLOOR + 0.03 + h) for c in (math.tau * j / 6 + 0.5 * k for j in range(6))])
        with solid(b):
            b.loft(rings, "plasma")
    # Lightning between the well and the cap.
    for i in range(SHOTS):
        b.bone = f"shot {i}"
        for k in range(3):
            a, c = rng.uniform(0, math.tau), rng.uniform(0, math.tau)
            r0, r1 = rng.uniform(0.15, 0.62), rng.uniform(0.10, 0.52)
            p, q = (r0 * math.cos(a), r0 * math.sin(a), FLOOR + 0.02), (r1 * math.cos(c), r1 * math.sin(c), CAP[2] - 0.05)
            if k == 2:  # one runs only half the way
                q = tuple(mix(p[j], q[j], 0.55) for j in range(3))
            n = 6
            line = [[mix(p[j], q[j], s / n) + (rng.uniform(-0.105, 0.105) if 0 < s < n and j < 2 else 0) for j in range(3)] for s in range(n + 1)]
            b.tube(line, [0.034, 0.030, 0.026, 0.028, 0.024, 0.022, 0.010], 4, "bolt")
            at = line[3]
            fork = [at, [at[0] + rng.uniform(-0.2, 0.2), at[1] + rng.uniform(-0.2, 0.2), at[2] + 0.13], [at[0] + rng.uniform(-0.34, 0.34), at[1] + rng.uniform(-0.34, 0.34), at[2] + 0.20]]
            b.tube(fork, [0.020, 0.016, 0.006], 3, "bolt")


def burn(t):
    """One cycle of 3.2 s. The lightning changes about eight times a second, with a short rest after each second flash."""
    out = {"swirl": ((0, 0, 0), (0, 0, -360 * t), (1, 1, 0.85 + 0.25 * math.sin(math.tau * 4 * t)))}
    beat = int(t * 32) % 32
    order = [0, 3, None, 5, 1, None, 6, 2, None, 4, 7, None, 1, 5, None, 3, 0, None, 2, 6, None, 7, 4, None, 5, 3, None, 0, 6, None, 2, None]
    for i in range(SHOTS):
        s = 1 if order[beat] == i else 0.001
        out[f"shot {i}"] = ((0, 0, 0), (0, 0, 0), (s, s, s))
    for i in range(TONGUES):
        s = (2 * t + i / TONGUES) % 1.0
        k = math.sin(math.pi * s) ** 0.8 if 0 < s < 1 else 0.0
        out[f"tongue {i}"] = ((0, 0, 0), (0, 0, 70 * s - 35), (0.4 + 0.75 * k, 0.4 + 0.75 * k, max(0.02, 0.25 + 1.05 * k)))
    return out


_LIVE = {"swirl": (None, (CX, 0, FLOOR))}
_LIVE.update({f"shot {i}": (None, (CX, 0, FLOOR)) for i in range(SHOTS)})
_LIVE.update({f"tongue {i}": (None, (CX, 0, FLOOR)) for i in range(TONGUES)})
LOOPS = {"plasma": (_LIVE, {"burn": (3.2, burn)})}


def shape(b, variant):
    with b.at(loc=(CX, 0, 0)):
        if variant == "plasma":
            plasma(b)
        else:
            body(b, variant == "damaged")
    if variant != "plasma":
        prune(b, ("pad", "pool"))


def lights(b, damaged):
    for row, (x, y, z) in enumerate(LAMPS):
        b.glow((CX + x + 0.03, y - 0.03, z + 0.0), (0.62, -0.60, 0.50), 0.42, 0.42, row)
    # A thin veil over the pale ring that lights up blue with every flash.
    uv = b.bm.loops.layers.uv["UVMap"]
    n = 40
    for row in (0, 1):
        for i in range(n):
            a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
            spots = [(WELL + 0.02, a0, RING_Z), (RIM - 0.035, a0, RING_OUT), (RIM - 0.035, a1, RING_OUT), (WELL + 0.02, a1, RING_Z)]
            face = b.face([b.bm.verts.new((CX + r * math.cos(a), r * math.sin(a), h + 0.010 + 0.004 * row)) for r, a, h in spots], "light")
            for loop, u in zip(face.loops, (0.66, 0.74, 0.74, 0.66)):
                loop[uv].uv = (u, row + 0.5 + 0.24)


# --- Buildup


def buildup():
    def grow(start, end, low=0.04, wide=1.0):
        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            s = ramp(f, start, end, "smooth")
            return (0, 0, 0), 0, (mix(wide, 1, s), mix(wide, 1, s), max(low, s))

        return pose

    def sprout(start, end):
        """Slides up along its own axis out of the foot."""
        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            s = mix(0.10, 1, ramp(f, start, end, "smooth"))
            return (0, 0, 0), 0, (s, s, s)

        return pose

    (sx, sz), (ex, ez) = SHOULDER, ELBOW
    reach, rest = math.hypot(ex - sx, ez - sz), math.degrees(math.atan2(ez - sz, ex - sx))

    def lift(f):
        """Angle of the beam above its place: it stands up first, leans over, dips towards the crater and comes up to where it stays."""
        return 48 * (1 - ramp(f, 11.0, 14.5, "smooth")) - 17 * (ramp(f, 13.0, 15.0, "smooth") - ramp(f, 15.4, 17, "smooth"))

    def beam(f):
        if f < 7:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(0.12, 1, ramp(f, 7, 10.5, "smooth"))
        return (0, 0, 0), math.radians(-lift(f)), (s, 1, s)

    def head(f):
        if f < 7:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s, k = mix(0.12, 1, ramp(f, 7, 10.5, "smooth")), mix(0.30, 1, ramp(f, 7, 10.5, "smooth"))
        a = math.radians(rest + lift(f))
        return (sx + reach * s * math.cos(a) - ex, 0, sz + reach * s * math.sin(a) - ez), math.radians(-14 * (1 - ramp(f, 11.5, 14.5, "smooth"))), (k, k, k)

    def spread(f):
        if f < 4.4:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = mix(0.16, 1, ramp(f, 4.4, 9.4, "smooth"))
        return (0, 0, 0), 0, (s, s, s)

    table = {"pad": Bone((CX * 0.6, 0, 0), disc(0.6, 5.0)), "crater": Bone((CX, 0, 0.02), spread), "hoses": Bone((0, 0, 0), late(0.6, 10, 12)),
             "shoulder": Bone((CX + sx, ARM_Y, 0.03), grow(6, 8.5)), "arm": Bone((CX + sx, ARM_Y, sz), beam), "head": Bone((CX + ex, ARM_Y, ez), head)}
    for i, y in enumerate(PILLARS):
        table[f"foot {i}"] = Bone((CX - 2.28, y, 0.04), grow(4.4 + 0.3 * i, 6.4 + 0.3 * i, 0.04, 0.8))
        table[f"pillar {i}"] = Bone((CX + FOOT[0], y, FOOT[1]), sprout(5.8 + 0.3 * i, 8.4 + 0.3 * i))
    return 17, table


# --- Paint

SAND = ((168, 141, 94), (150, 126, 84), (182, 152, 100), (136, 116, 80))
GOLD = ((146, 110, 56), (128, 98, 54), (160, 121, 60), (114, 90, 56))
BASE = ((158, 128, 78), (140, 112, 68), (170, 138, 86), (128, 104, 66), (150, 118, 66))
TEAM = (0.90, 0.78, 0.84, 0.70, 0.94)


def paint(t, variant):
    from types import SimpleNamespace

    import numpy as np
    from gdi_war_factory import worn, yard
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, text_mask

    p, n = t.p, t.n
    x, y, z = p.T
    x = x - CX
    r, az = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    if variant == "plasma":
        s = t["bolt"]
        t.col[s], t.glow[s], t.rough[s] = rgb(220, 224, 255), rgb(196, 204, 255), 0.4
        s = t["plasma"]
        a = np.radians(az[s])
        flat = np.stack([np.cos(a - 4.2 * r[s]) * 1.6, np.sin(a - 4.2 * r[s]) * 1.6, r[s] * 5], 1).astype(np.float32)
        arms = 0.5 + 0.5 * np.cos(3 * a - 12 * r[s])
        hot = 0.55 * arms + 0.75 * (noise(flat, 1.6, 4, 5) - 0.25) + 0.9 * step(0.34, 0.0, r[s])
        tall = z[s] > FLOOR + 0.20
        hot = np.where(tall, 0.62 + 0.5 * step(0.62, 0.1, z[s] - FLOOR), hot)
        c = mix(rgb(20, 16, 92), rgb(86, 84, 255), step(0.15, 0.55, hot))
        c = mix(c, rgb(226, 222, 255), step(0.60, 1.05, hot))
        t.col[s], t.glow[s], t.rough[s] = c * 0.6, c, 0.4
        return
    # Bare during the buildup.
    s = t["pad"] & (z > 0.03)
    t.ao[s] = np.maximum(t.ao[s], 0.82)
    s = t["ring pool"]
    t.ao[s] = np.maximum(t.ao[s], 0.6)

    # The surfaces of the War Factory: every plate has a tone of its own, under runs of dirt and smears.
    worn(t, t["sand"] & (r > 1.75), SAND, 0.50, 3, 1.0)
    worn(t, t["gold"] & (r > 1.75), GOLD, 0.46, 5, 1.1)
    worn(t, t["team"], TEAM, 0.55, 11, 0.85, True)
    # Crater and cap are painted as if rolled out flat, so that the dirt runs down their slopes.
    roll = SimpleNamespace(**vars(t))
    roll.p = np.stack([1.35 * np.radians(az), np.zeros(len(r)), np.where(z > 1.0, z, 0.8 * z - 0.7 * r)], 1).astype(np.float32)
    roll.n = np.tile(np.array((0, -1, 0), np.float32), (len(r), 1))
    on_it = (r < 1.75) & (z < 0.8)
    for i, (a0, a1) in enumerate(PLATES):
        s = on_it & (np.abs((az - (a0 + a1) / 2 + 180) % 360 - 180) < 15.5)
        worn(roll, s & t["gold"], (BASE[(i * 3 + 1) % len(BASE)],), 9.0, 30 + i, 1.3)
        worn(roll, s & t["sand"], (SAND[(i * 3 + 2) % len(SAND)],), 9.0, 50 + i, 1.2)
    s = on_it & t["gold"]
    t.col[s] *= (1 - 0.38 * step(0.36, 0.13, z[s]))[:, None]
    worn(roll, t["cap"], (GOLD[0],), 9.0, 41, 1.1)
    metal(t, t["steel"], rgb(108, 109, 114), 1.1, 0.55, 0.5)
    metal(t, t["hood"], rgb(116, 117, 121), 1.1, 0.6, 0.35)
    metal(t, t["dark"], rgb(48, 47, 50), 0.9, 0.65, 0.4)
    metal(t, t["ring"], rgb(138, 138, 164), 0.6, 0.45, 0.4)
    torn(t, t["torn"])
    # Grime and rust on the bare metal.
    s = t["steel hood dark ring"]
    q = np.where((r[s] < 1.75)[:, None], roll.p[s], p[s])
    ports = (r[s] > 1.40) & (r[s] < 1.70) & (z[s] > 0.30) & (np.abs((az[s] - 215 + 180) % 360 - 180) < 42)  # stay bright, as in the sprite
    grime = np.where(ports, 0.35, 1.0) * (0.60 * step(0.50, 0.70, noise(q, (13, 13, 2.2), 4, 61)) + 0.50 * step(0.55, 0.70, noise(p[s], 4.5, 4, 62)))
    t.col[s] = mix(t.col[s], rgb(52, 44, 36), np.clip(grime, 0, 0.75) * np.where(t["ring"][s], 0.60, 1.0))
    t.col[s] *= np.where(ports & t["steel"][s], 1.45, 1.0)[:, None]
    rust = step(0.60, 0.74, noise(p[s], 7, 4, 63)) * np.where(t["ring"][s] | ports, 0.45, 0.75)
    t.col[s] = mix(t.col[s], rgb(112, 72, 40), 0.62 * rust)
    t.rough[s] = np.maximum(t.rough[s], 0.55 + 0.35 * np.clip(grime, 0, 1))
    # Pad: stained concrete, brown with rust and dust as in the sprite, scraped along its length.
    s = t["pad"]
    yard(t, s, 0.88)
    u, v = x[s], y[s]
    flow = noise(p[s], (1.1, 7.0, 1.0), 4, 64)
    brown = np.maximum(step(0.52, 0.72, noise(p[s], 1.5, 5, 65)), 0.85 * step(0.55, 0.70, flow))
    brown = np.maximum(brown, 0.8 * step(-2.3, -3.8, u + 1.3 * (noise(p[s], 2.0, 4, 66) - 0.5)))
    t.col[s] = mix(t.col[s], rgb(146, 106, 56) * (0.70 + 0.60 * noise(p[s], 9, 3, 67))[:, None], 0.66 * brown)
    t.col[s] = mix(t.col[s], rgb(58, 50, 42), 0.55 * step(0.56, 0.70, noise(p[s], (2.4, 5.5, 1), 5, 68)))
    # Soot around the crater, oil under the machine and before it, dust on the lower rim.
    around_ = step(2.05, 1.70, r[s] + 0.55 * (noise(p[s], 4, 4, 69) - 0.5))
    t.col[s] = mix(t.col[s], rgb(46, 41, 36), 0.60 * around_)
    for cx, cy, size, k in ((-2.30, -0.10, 1.05, 0.55), (-1.75, -1.15, 0.42, 0.75), (-2.62, -1.42, 0.46, 0.60), (-1.05, -1.55, 0.24, 0.6)):
        spot = step(size, size * 0.55, np.hypot(u - cx, v - cy) + 0.9 * size * (noise(p[s], 5, 4, 70) - 0.5))
        t.col[s] = mix(t.col[s], rgb(36, 32, 29), k * spot)
        t.rough[s] -= 0.25 * k * spot
    t.col[s] = mix(t.col[s], rgb(112, 88, 54), 0.42 * step(GROUND - 0.02, STEP, z[s]))
    s = t["pad"] & (n[:, 2] > 0.9)
    joint = step(0.016, 0.007, np.abs(x[s] + 1.42))
    t.col[s] *= 1 - 0.55 * joint[:, None]
    t.h[s] -= 0.006 * joint
    # Ring: fine radial joints; it glows softly by itself.
    s = t["ring"]
    joint = line(az[s] + 6, 30, 1.1)
    grooves(t, s, joint, 0.55, 0.004)
    edge_ = step(0.030, 0.015, np.abs(r[s] - (WELL + 0.055)))
    t.glow[s] = rgb(44, 44, 92) * (0.55 * (1 - joint))[:, None] + rgb(110, 110, 230) * (edge_ * (1 - joint))[:, None]
    # Well: dark machinery with light in its joints.
    s = t["pool"]
    metal(t, s, rgb(62, 62, 74), 0.5, 0.5, 0.5)
    slots = line(az[s], 18, 3.0) * (z[s] > FLOOR + 0.09)
    t.glow[s] = rgb(84, 80, 220) * np.maximum(0.9 * slots, 0.16 * (z[s] < RING_Z - 0.03))[:, None]
    # Cap: ribs all around, lit from below.
    s = t["cap"]
    rib = 0.5 + 0.5 * np.cos(np.radians(az[s]) * 44)
    low = step(0.05, 0.30, z[s] - CAP[2]) * 0.35 + 0.65
    t.col[s] *= (0.70 + 0.36 * rib)[:, None]
    t.h[s] += 0.016 * rib * low
    s = t["cap steel"] & (r < 1.02) & (z > CAP[2] - 0.12) & (z < CAP[2] + 0.12) & (np.abs(x) < 1.02)
    lit = step(0.14, -0.05, z[s] - CAP[2])
    t.glow[s] = rgb(60, 58, 170) * (0.75 * lit)[:, None]
    # Hood: an outline on every slope, the number on its top.
    s = t["hood"] & (n[:, 2] > 0.5) & (r < 1.05) & (z > CAP[2] + 0.50) & (n[:, 2] < 0.95)
    u = np.where(np.abs(n[s, 0]) > np.abs(n[s, 1]), y[s], x[s] + 0.02)
    d = np.maximum(np.abs(u) - 0.40, np.abs(z[s] - CAP[2] - 0.615) - 0.065)
    grooves(t, s, step(0.010, 0.004, np.abs(d)), 0.5, 0.003)
    s = t["hood"] & (r > 1.2)
    grooves(t, s, line(x[s], 0.11, 0.030) * (n[s, 2] > 0.6), 0.6, 0.004)
    # Pillars: the number on the side the player sees, a line across below the head.
    s = t["sand"] & (n[:, 1] < -0.9) & (np.abs(y - (PILLARS[0] - 0.272)) < 0.02) & (z > 0.8)
    a = math.radians(LEAN)
    up = -(x[s] - FOOT[0]) * math.sin(a) + (z[s] - FOOT[1]) * math.cos(a)
    side = (x[s] - FOOT[0]) * math.cos(a) + (z[s] - FOOT[1]) * math.sin(a)
    mark = stamp(text_mask("03"), 0.5 + (side + 0.045) / 0.25, 0.5 + (up - 0.72) / 0.22)
    t.col[s] = mix(t.col[s], rgb(30, 26, 22), 0.95 * mark * (0.7 + 0.3 * step(0.25, 0.45, noise(p[s], 16, 3, 16))))
    # Lights.
    s = t["cell"]
    bars = line(z[s] + 0.6 * r[s], 0.085, 0.022)
    t.col[s], t.rough[s] = rgb(150, 152, 200), 0.25
    t.glow[s] = rgb(92, 92, 190) * (1 - 0.8 * bars)[:, None]
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(208, 210, 230), rgb(96, 98, 140), 0.25
    s = t["glow"]
    t.col[s], t.glow[s], t.rough[s] = rgb(170, 170, 230), rgb(120, 118, 235), 0.3
    dirt(t, t["gold sand team steel dark"] & (r > 0.8), 0.34, 0.60)
    if variant == "damaged":
        a = math.radians(TEAM_AT)
        wounds(t, t["gold sand team pad hood cap"], ((CX + 1.40 * math.cos(a), 1.45 * math.sin(a), 0.40, 0.42, 0.9), (CX - 2.70, -1.25, 0.20, 0.62, 0.9), (CX + 0.18, -0.10, 2.30, 0.42, 0.85),
                                                     (CX - 0.95, -1.05, 0.30, 0.30, 0.8)), 0.8)
