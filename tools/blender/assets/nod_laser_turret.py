"""Nod Laser Turret, 1x1 cell. The gun looks along +Y.

After Westwood's large render of two turrets firing: triangular plate, truncated cone, a black block that leans back, with a wavy belt
in the owner's colour. The gun sits on two drums with fan-like faces, a toothed arc between them: barrel under a long, angular shell
with a red lamp, two side cylinders, rods that carry the emitter ring, a heavy drooping tail and two loose cables. The sprite shows only the foot,
as a leaning red and black block, and the gun as a voxel model; from there come the pale drums and the share of red.
The player ruled: everything above the grey ring turns, so the block belongs to the turret; the plate fills the cell.
The origin of the turret lies over the middle of the ring, but on the axis of the barrel, so that the muzzle of the game is the
emitter ring. The game hides a turret during the buildup, so the clip is made of both models (SOURCES): block and gun come up through the
ring together, the gun upright and both at CORE of their size so that they fit; then they grow to full size and the gun leans into its rest."""
import math

import numpy as np
from buildup_poses import GONE, grow, mix, move, ramp, turn
from kit import prune, solid

NAME = "nod_laser_turret"
FOLDER, ART = "structures/nod", "structures/nod/nod_laser_turret_art.tres"
SIZE = {"": 512, "damaged": 512, "turret": 512}
VARIANTS = ("", "damaged", "turret")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
PARTS = ["black", "team", "stone", "steel", "gun", "spout", "dark", "glow", "hose", "torn", "fins", "ball", "barrel", "rib", "rim", "hot"]
AXIS = 1.24  # height of the barrel
RING = (0.0, 0.0, AXIS)
SOCKETS = [("main", "turret", RING, 1.42)]
LOW, HIGH = (0.0, 0.93), (-0.22, 1.35)  # y and z of the two joints
R_LOW, R_HIGH = 0.185, 0.160
RING_TOP = 0.262
TILTS = {"turret": ((0.0, LOW[0], LOW[1] - AXIS), ("arm", "gun", "hose"))}  # what tilts, and the joint it turns in; -15 to 50 degrees
CORE = 0.74
SOURCES = [(NAME, "", np.eye(4), [], lambda bone, part, c: bone), (NAME, "turret", move(*RING), [], lambda bone, part, c: bone)]
ROUND = 24  # sides of cone and belt
CONE = (0.446, 0.045), (0.382, 0.205)  # radius, height
# Plate: its middle and the distance of its corners. It fills the cell; the turret stands in the middle of the cell.
PLATE, REACH, TOP = (-0.055, -0.055), 1.13, 0.05
# Bite out of the edge towards the player: share of the edge, depth.
BITE = [(0.33, 0.0), (0.355, 0.12), (0.42, 0.08), (0.465, 0.23), (0.52, 0.13), (0.575, 0.19), (0.61, 0.05), (0.63, 0.0)]
# What is left of the cone: (azimuth, height).
BREAK = [(-92, 0.205), (-86, 0.125), (-74, 0.150), (-66, 0.085), (-52, 0.075), (-43, 0.120), (-32, 0.090), (-24, 0.165), (-18, 0.205)]


def belt(a):
    """Lower and upper edge of the belt at the angle a (radians): highest on both sides, it drops towards the back."""
    low = 0.350 + 0.055 * math.sin(a)
    return low, low + 0.135 + 0.055 * math.cos(a) ** 2 - 0.020 * math.sin(a)


# Slices of the block: middle in y, height, half width, half depth, cut corner. Upright in front with a small ledge, sloping behind.
BLOCK = [(-0.010, 0.266, 0.335, 0.335, 0.130), (0.000, 0.520, 0.345, 0.345, 0.130), (-0.020, 0.550, 0.325, 0.315, 0.120), (0.030, 0.745, 0.255, 0.205, 0.090), (0.140, 0.895, 0.150, 0.065, 0.030)]


def block(b, n):
    """Leaning block with cut corners and the belt around it."""
    from asset_lib import rect

    rows = [rect(0, y, z, wide, deep, cut) for y, z, wide, deep, cut in BLOCK]
    for i, (low, high) in enumerate(zip(rows, rows[1:])):  # each on its own: hard edges, as on the render
        b.loft([low, high], "black", floor=False, cap=i == len(rows) - 2)
    ring = []
    for i in range(n):
        a = math.tau * i / n
        (low, top), c, s = belt(a), math.cos(a), math.sin(a)
        ring.append([b.bm.verts.new((r * c, r * s, z)) for r, z in ((0.330, low + 0.02), (0.420, low), (0.435, top - 0.035), (0.415, top), (0.310, top + 0.020))])
    for i in range(n):
        j = (i + 1) % n
        for k, part in enumerate(("black", "team", "steel", "steel")):
            b.face((ring[i][k], ring[j][k], ring[j][k + 1], ring[i][k + 1]), part)
        for k in (1, 2):
            b._seam(ring[i][k], ring[j][k])
    for u, v in zip(ring[0], ring[0][1:]):
        b._seam(u, v)


def cone(b, damaged):
    (r0, z0), (r1, z1) = CONE
    b.lathe((0, 0, 0), [(0.331 if damaged else r1, z1 - (0.012 if damaged else 0), "steel"), (0.331, z1 + 0.003, "steel"), (0.331, RING_TOP, "steel"), (0, RING_TOP, "steel")][0 if not damaged else 1:], ROUND)
    if not damaged:
        b.lathe((0, 0, 0), [(r0, z0, "black"), (r1, z1, "black")], ROUND)
        return
    given = dict(BREAK)
    angles = sorted({*given, *(a for a in (360 / ROUND * i - 180 for i in range(ROUND)) if not -98 < a < -12)})
    rows = []
    for a in angles:
        top = given.get(a, z1)
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        r = r0 + (r1 - r0) * (top - z0) / (z1 - z0)
        rows.append([b.bm.verts.new((q * c, q * s, h)) for q, h in ((r0, z0), (r, top), (r - 0.055, top - 0.004), (0.325, z0))])
    for i, row in enumerate(rows):
        other = rows[(i + 1) % len(rows)]
        whole = angles[i] not in given and angles[(i + 1) % len(rows)] not in given
        for k, part in enumerate(("black", "black" if whole else "torn", "dark")):
            if k < 2 or not whole:
                b.face((row[k], other[k], other[k + 1], row[k + 1]), part)
            b._seam(row[k + 1], other[k + 1])
    # The bare drum behind the hole.
    b.lathe((0, 0, 0), [(0.318, z0, "dark"), (0.318, z1 + 0.003, "dark"), (0.331, z1 + 0.003, "dark")], ROUND)


def shard(b, x, y, size, turned, part, thick=0.05):
    """A flat ragged piece that lies on the ground."""
    outline = [(-0.70, -0.30), (-0.25, -0.42), (0.10, -0.28), (0.62, -0.50), (0.72, 0.05), (0.30, 0.22), (0.12, 0.55), (-0.30, 0.30)]
    with b.at(loc=(x, y, 0.62 * thick), rot=(7, -8, turned)), solid(b):
        b.loft([[(size * u, size * v, z) for u, v in outline] for z in (-thick / 2, thick / 2)], "torn", top=part)


def pedestal(b, damaged):
    b.bone = "plate"
    corners = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (-135, -15, 105)]
    # Thin plate with blunt corners and a worn slope around it.
    out, whole = [], []
    for i, (x, y) in enumerate(corners):
        for other in (corners[i - 1], corners[(i + 1) % 3]):
            out.append((REACH * (x * 0.96 + other[0] * 0.04), REACH * (y * 0.96 + other[1] * 0.04)))
            whole.append(True)
    if damaged:
        (x0, y0), (x1, y1) = out[1:3]
        d = math.hypot(x1 - x0, y1 - y0)
        out[2:2] = [(x0 + (x1 - x0) * t - (y1 - y0) / d * deep, y0 + (y1 - y0) * t + (x1 - x0) / d * deep) for t, deep in BITE]
        whole[2:2] = [False] * len(BITE)
    n = len(out)
    with b.at(loc=(*PLATE, 0)):
        rows = [[b.bm.verts.new((x * k, y * k, z)) for (x, y), k in zip(out, ks)] for z, ks in ((0, [1.0] * n), (TOP, [0.965 if w else 0.995 for w in whole]))]
        for i in range(n):
            j = (i + 1) % n
            b.face((rows[0][i], rows[0][j], rows[1][j], rows[1][i]), "stone" if whole[i] or whole[j] else "torn")
            for row in rows:
                b._seam(row[i], row[j])
            b._seam(rows[0][i], rows[1][i])
        b.face(rows[1], "stone")
    b.bone = "base"
    cone(b, damaged)
    if not damaged:
        return
    b.bone = "plate"
    for x, y, size, turned, part in ((0.34, -0.66, 0.20, 20, "stone"), (0.10, -0.82, 0.12, 75, "team"), (0.56, -0.56, 0.12, 140, "black"), (0.44, -0.82, 0.08, 40, "team")):
        shard(b, x, y, size, turned, part)


def drum(b, y, z, r, half):
    """Joint: one drum through the gun, on both ends a dished face with painted fins and a bright ball."""
    with b.at(loc=(0, y, z), rot=(0, 90, 0)):
        end = [(r, half, "rim"), (0.86 * r, half + 0.014, "fins"), (0.44 * r, half - 0.012, "ball"), (0.33 * r, half + 0.040, "ball"), (0, half + 0.056, "ball")]
        b.lathe((0, 0, 0), [(q, -h, end[i - 1][2] if i else "dark") for i, (q, h, _) in enumerate(end)][::-1] + end, 16)


def smooth(line, steps):
    """Points along a rounded line through the given ones (Catmull-Rom)."""
    p = [tuple(2 * u - v for u, v in zip(line[0], line[1])), *line, tuple(2 * u - v for u, v in zip(line[-1], line[-2]))]
    out = []
    for q in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3) for a, b, c, d in zip(*q)))
    return [*out, line[-1]]


def along(b, x, z, profile, segs, tilt=0.0, y=0.0):
    """Turned part along +Y: profile [(radius, y, part)], from the back to the front."""
    with b.at(loc=(x, y, z), rot=(tilt, 0, 0)), b.at(rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), profile, segs)


def swivel(b):
    """What only turns: the block and the lower drum, the joint of the gun."""
    b.bone = "block"
    block(b, ROUND)
    b.bone = "joint"
    drum(b, *LOW, R_LOW, 0.190)


def polar(r, angle):
    """Point at the distance r from the joint LOW, angle from the front over the top, as (y, z)."""
    return LOW[0] + r * math.cos(math.radians(angle)), LOW[1] + r * math.sin(math.radians(angle))


def tilting(b):
    """What also goes up and down, by -15 to +50 degrees round LOW."""
    from asset_lib import rect, rect_y

    b.bone = "arm"
    # The toothed arc that lifts the gun, the arm to the upper drum.
    drum(b, *HIGH, R_HIGH, 0.205)
    teeth, count = [], 4
    for i in range(count):
        for a, r in ((0, 0.285), (0.30, 0.285), (0.5, 0.335), (0.80, 0.335)):
            t = math.radians(6 + 57 * (i + a) / count)
            teeth.append((LOW[0] + r * math.cos(t), LOW[1] + r * math.sin(t)))
    b.slab([(0.0, 0.92)] + teeth + [(0.0, 1.22)], "x", -0.045, 0.045, "steel")
    b.beam((0, LOW[0] - 0.02, LOW[1]), (0, HIGH[0] + 0.02, HIGH[1] - 0.12), 0.150, 0.170, "gun")
    b.bone = "gun"
    # Barrel: spring at the back, sleeve with grooves, two rings in the owner's colour, hot muzzle.
    along(b, 0, AXIS, [(0.092, -0.020, "rib"), (0.092, 0.165, "barrel"), (0.104, 0.170, "barrel"), (0.104, 0.780, "team"), (0.124, 0.790, "team"), (0.124, 0.840, "barrel"),
                       (0.096, 0.850, "barrel"), (0.096, 1.010, "team"), (0.118, 1.020, "team"), (0.112, 1.070, "team"), (0.066, 1.078, "glow"), (0, 1.030, "glow")], 12)
    # Side cylinders of steel with collars; their front third is hot. And the rods to the emitter ring.
    for s in (-1, 1):
        along(b, 0.140 * s, 1.118, [(0, -0.150, "rim"), (0.062, -0.150, "rim"), (0.062, -0.118, "barrel"), (0.053, -0.116, "barrel"), (0.053, 0.078, "hot"),
                                    (0.053, 0.232, "dark"), (0.061, 0.238, "dark"), (0.058, 0.266, "hot"), (0, 0.308, "hot")], 12)
        b.beam((0.128 * s, 0.230, 1.112), (0.085 * s, 1.345, 1.160), 0.050, 0.050, "dark")
    b.beam((0, 0.740, 1.385), (0, 1.345, 1.355), 0.050, 0.050, "dark")
    along(b, 0, AXIS, [(0.080, 1.430, "dark"), (0.076, 1.315, "steel"), (0.122, 1.310, "team"), (0.158, 1.370, "team"), (0.150, 1.420, "steel"), (0.080, 1.430, "steel")], 16)
    # Shell over the barrel: peak over the upper drum, long flat back, hooped spout in front.
    b.loft([rect_y(0, -0.500, 1.290, 0.090, 0.060, 0.03), rect_y(0, -0.440, 1.335, 0.115, 0.125, 0.04), rect_y(0, -0.215, 1.420, 0.130, 0.190, 0.05), rect_y(0, -0.040, 1.390, 0.130, 0.135, 0.05),
            rect_y(0, 0.330, 1.380, 0.122, 0.120, 0.05), rect_y(0, 0.400, 1.360, 0.110, 0.085, 0.04)], "gun")
    b.loft([rect_y(0, 0.390, 1.335, 0.112, 0.080, 0.035), rect_y(0, 0.690, 1.335, 0.108, 0.072, 0.035), rect_y(0, 0.840, 1.365, 0.080, 0.030, 0.02)], "spout")
    along(b, 0, 1.530, [(0, -0.120, "barrel"), (0.050, -0.110, "barrel"), (0.050, 0.120, "steel"), (0.056, 0.165, "glow"), (0.040, 0.215, "glow"), (0, 0.235, "glow")], 8)
    for s in (-1, 1):  # two small red bulbs at the back
        along(b, 0.034 * s, 1.300, [(0, -0.531, "glow"), (0.024, -0.518, "glow"), (0.027, -0.480, "glow")], 6)
    # Heavy tail that hangs down behind, a ribbed ridge in the owner's colour on its back.
    along(b, 0, 1.160, [(0, -0.670, "steel"), (0.078, -0.660, "team"), (0.101, -0.636, "team"), (0.106, -0.590, "gun"), (0.128, -0.580, "gun"), (0.140, -0.180, "gun"), (0.120, 0.060, "gun")], 12, tilt=11, y=-0.16)
    with b.at(loc=(0, -0.16, 1.160), rot=(13, 0, 0)):
        b.box((0, -0.370, 0.133), (0.110, 0.380, 0.050), "team", taper=0.014)
    b.bone = "hose"
    # Cables: nearly circles round the joint, so that they slide into the block when the tail goes down and out of it when it rises.
    for path in ([(0.06, 0.52, 162), (0.08, 0.56, 185), (0.05, 0.58, 205), (-0.01, 0.56, 225), (-0.05, 0.50, 242), (-0.05, 0.43, 253)],
                 [(-0.05, 0.67, 168), (-0.09, 0.68, 184), (-0.07, 0.64, 202), (0.00, 0.58, 220), (0.05, 0.51, 236), (0.06, 0.45, 249)]):
        path = [(x, *polar(q, a)) for x, q, a in path]
        b.tube(smooth(path, 3), 0.024, 6, "hose")


def shape(b, variant):
    if variant == "turret":
        with b.at(loc=(0, 0, -AXIS)):
            swivel(b)
            tilting(b)
        prune(b, keep=("joint", "arm", "hose"), turns=20, ups=(0, 12, 32, 60))  # what lies hidden with the gun level shows when it tilts
    else:
        pedestal(b, variant == "damaged")


def unfold(f):
    """Plate, cone, then the turret out of its ring. Matrices from the finished building."""
    s = lambda a, c: ramp(f, a, c, "smooth")  # noqa: E731
    k = max(0.05, ramp(f, 1, 4.5))
    k1 = mix(CORE, 1, s(12.5, 16.5))
    out = {"plate": grow(k, k, k, (*PLATE, 0)), "base": move(0, 0, -0.30 * (1 - s(4, 8)))}
    lift = move(0, 0, -2.75 * (1 - s(7.5, 13))) @ grow(k1, k1, k1, (0, 0, 0.266)) if f > 7.5 else GONE
    out["block"] = out["joint"] = out["arm"] = lift
    upright = 1 - s(12.5, 18.5)
    out["gun"] = lift @ move(0, 0.09 * upright, 0.40 * upright) @ turn("X", 90 * upright, (0, *HIGH))
    k = ramp(f, 17, 19.5)
    out["hose"] = lift @ grow(k, k, k, (0, -0.32, 0.60)) if k > 0 else GONE
    return out


def buildup():
    return {"buildup": (2.0, 20, 4, unfold)}


def worn_team(t, sel, tone, seed=0):
    """The owner's colour without scratches: faded fields, rain on the sides, short ragged chips at the edges."""
    import materials as m
    from paint_lib import mix, noise, step

    m.coat(t, sel, "team", tone, seed)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.rough[sel], t.ao[sel] = 0, np.clip(t.rough[sel] + 0.16, 0.42, 0.8), np.maximum(t.ao[sel], 0.85)
    p, d, side = t.p[sel], m.edge_distance(t)[sel], step(0.8, 0.5, np.abs(t.n[sel, 2]))
    fade = 9 * step(0.47, 0.55, noise(p, 3.1, 5, 260 + seed)) + 8 * step(0.53, 0.60, noise(p, 5.5, 5, 263 + seed)) + (20 + 10 * side) * (noise(p, 22, 3, 264 + seed) - 0.5)
    fade += 14 * (noise(p, 52, 2, 268 + seed) - 0.5) + side * 13 * step(0.54, 0.64, noise(p, (17, 17, 1.6), 3, 266 + seed)) * step(0.42, 0.58, noise(p, 2.4, 2, 267 + seed))
    m.darken(t, sel, fade * (0.72 + 0.5 * side))
    chip = 0.55 * noise(p, 17, 5, 284 + seed) + 0.45 * noise(p, 46, 2, 285 + seed) + 0.18 * step(0.030, 0.0, d) * step(0.46, 0.58, noise(p, 2.9, 3, 283 + seed)) - 0.02
    bare = step(0.640, 0.675, chip) * step(0.034, 0.022, d)
    t.col[sel] = mix(t.col[sel], m.shade(np.broadcast_to(m.P["primer"], (len(p), 3)), -15 + 14 * (noise(p, 26, 3, 286) - 0.5)), bare)
    t.team[sel] = 1 - bare
    t.rough[sel] = mix(t.rough[sel], np.float32(0.8), bare)
    t.h[sel] -= 0.002 * bare


def paint(t, variant):
    import materials as m
    from materials_nod import crack_lines, nod_black, nod_grime, nod_plates, nod_steel, unround
    from paint_lib import line, mix, noise, rgb, step
    from scipy.spatial import cKDTree

    turning, damaged = variant == "turret", variant == "damaged"
    if turning:
        t.p[:, 2] += AXIS
    p, n = t.p, t.n
    x, y, z = p.T
    unround(t)
    gun = z > 0.86
    # The floor of the ring lies open while the buildup runs.
    floor = t["steel"] & (z < CONE[1][1] + 0.08) & (np.hypot(x, y) < 0.345)
    if not turning:
        t.ao[floor], t.bend[floor] = 1, 0
    else:  # so do the sides of the shell where the upper drum covers them later: no round black print of it there
        print_ = t["gun"] & (np.abs(x) > 0.085) & (np.hypot(y - HIGH[0], z - HIGH[1]) < R_HIGH * 1.01)
        t.ao[print_] = np.maximum(t.ao[print_], 0.75)
        # Base and gun move against each other: no deep shade that would stay behind as a print when the gun tilts.
        near = np.hypot(y - LOW[0], z - LOW[1]) < 0.42
        t.ao[near] = np.maximum(t.ao[near], 0.65)
        t.ao[t["hose"]] = np.maximum(t.ao[t["hose"]], 0.8)

    # Leaning block: near black. Cone: a little lighter. Broad streaks run down on both, as on the render.
    s = t["black"]
    around = np.arctan2(y[s], x[s]) * 0.38
    nod_plates(t, s, around, z[s], (), base=-40.0 if turning else -38.0, seed=2)
    nod_grime(t, s, around, -z[s], 0.25, broad=5.5)
    m.retint(t, s, to=(60, 2.0), w=0.6)
    t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.62)  # paint, not metal: else its flat faces mirror the sky
    # Shell and tail: streaks across, plates in two tones.
    s = t["gun"]
    nod_steel(t, s, "nod_dark", -26, 0.7, gloss=0.62)
    q = np.stack([y[s] * 24 + 2 * noise(p[s], 3, 3, 401), z[s] * 1.5, x[s] * 1.5], 1).astype(np.float32)
    m.darken(t, s, 15 * (noise(q, 1.0, 3, 402) - 0.5) - 4 * step(0.5, 0.9, n[s, 2]))
    nod_steel(t, t["spout"], "nod_dark", -25, 0.6, gloss=0.6)
    nod_steel(t, t["dark"], "machinery", -9)
    nod_steel(t, t["barrel"], "steel_dark", -20, 0.8, gloss=0.42)
    m.coat(t, t["rib"], "steel_dark", -4)
    m.coat(t, t["steel"], "steel_dark", -8)
    m.coat(t, t["rim"], "steel_dark", -2)
    m.coat(t, t["ball"], "steel", -2)
    m.coat(t, t["fins"], "steel", -4)
    m.coat(t, t["torn"], "machinery", -6)
    s = t["stone"]
    t.ao[s] = np.maximum(t.ao[s], 0.8)  # lies bare first during the buildup
    paint_plate(t, s)
    if turning:
        # The flap of the shell, the hoops of its spout, the slits of the sleeve, the spring, the ribs of the tail.
        s = t["gun"] & (z > 1.27) & (np.abs(n[:, 0]) > 0.7)
        m.seam(t, s, np.where((y[s] > -0.04) & (y[s] < 0.33), z[s] - 1.350 + 0.16 * y[s], 9), "flap")
        s = t["gun"] & (z < 1.33) & (y < -0.12)
        rib = line((y[s] + 0.16) * 0.974 + (z[s] - 1.16) * 0.225, 0.062, 0.018)
        m.darken(t, s, 16 * rib - 9)
        t.h[s] -= 0.010 * rib
        s = t["spout"] & (y < 0.72)
        hoop = line(y[s] - 0.43, 0.075, 0.036)
        m.darken(t, s, 18 * hoop - 4)
        t.h[s] -= 0.010 * hoop
        s = t["barrel"] & (np.hypot(x, z - AXIS) < 0.12) & (np.hypot(x, z - AXIS) > 0.099) & (y > 0.2) & (y < 0.77)
        a = np.degrees(np.arctan2(z[s] - AXIS, x[s]))
        slot = line(a + 15, 45, 14) * np.maximum(np.abs(y[s] - 0.68) < 0.07, np.abs(y[s] - 0.50) < 0.07)
        m.darken(t, s, 24 * slot)
        t.h[s] -= 0.006 * slot
        s = t["rib"]
        coil = line(y[s] + 0.010 * np.cos(np.arctan2(z[s] - AXIS, x[s])), 0.034, 0.017)
        m.darken(t, s, 46 * coil)
        t.h[s] -= 0.010 * coil
        blades = []
        for (cy, cz), r in ((LOW, R_LOW), (HIGH, R_HIGH)):
            s = t["fins"] & (np.hypot(y - cy, z - cz) < r * 0.96)
            way = np.hypot(y[s] - cy, z[s] - cz) / r
            fan = line(np.degrees(np.arctan2(z[s] - cz, y[s] - cy)) + 26 * way, 30, 15) * step(0.84, 0.80, way)
            blades.append((s, 0.95 * fan))
            t.h[s] -= 0.010 * fan
    m.rubbed(t, t["black gun"] & (m.edge_distance(t) < 0.02))
    keep = t["team glow hot hose torn stone ball rim"] | floor
    m.finish(t, ~keep, 0.45)
    t.metal[t["rim barrel steel ball fins rib"]] = 0.3  # painted steel: bare metal mirrors the ground
    if turning:
        for s, w in blades:  # black between the blades
            nod_black(t, s, w)
    dim = t["black"]
    t.ao[dim] = np.minimum(t.ao[dim], 0.34 if turning else 0.55)  # the sky lifts black paint: takes most of it away
    t.rough[dim] = np.maximum(t.rough[dim], 0.86)
    s = t["gun spout"]
    t.ao[s] = np.minimum(t.ao[s], 0.72)
    s = t["hose"]
    m.coat(t, s, "rubber", -4)
    nod_black(t, s, 0.35)
    m.rubbed(t, t["dark barrel"])
    s = t["team"]
    if s.any():
        worn_team(t, s, 44, seed=4)
    if turning:
        s = t["team"] & gun & (y < -0.25) & (y > -0.70) & (n[:, 2] > 0.3)
        gap = line((y[s] + 0.16) * 0.974 + (z[s] - 1.16) * 0.225, 0.064, 0.026)
        nod_black(t, s, 0.8 * gap)
        t.h[s] -= 0.010 * gap
        # Heat: the sleeve in front of the spring, its muzzle, and the front third of the side cylinders. Dark steel that glows by itself;
        # pale paint under the glow looks like milky glass.
        s = t["barrel"] & (np.hypot(x, z - AXIS) < 0.13)
        hot(t, s, 0.72 * np.exp(-(((y[s] - 0.30) / 0.10) ** 2)) + 0.45 * step(0.94, 1.01, y[s]))
        s = t["barrel"] & (np.abs(x) > 0.08) & (z < 1.19)
        hot(t, s, 0.5 * step(-0.02, 0.09, y[s]))
        for at in (0.020, 0.062):  # two collars
            s = t["barrel hot"] & (np.abs(x) > 0.08) & (z < 1.19)
            collar = step(0.017, 0.012, np.abs(y[s] - at))
            m.darken(t, s, 22 * step(0.026, 0.018, np.abs(y[s] - at)) * (1 - collar) - 10 * collar)
            t.h[s] += 0.006 * collar
        s = t["hot"]
        m.coat(t, s, "steel_dark", -20)
        hot(t, s, 0.22 + 0.55 * step(0.07, 0.21, y[s]) + 0.25 * step(0.262, 0.28, y[s]))
        s = t["glow"]
        t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(120, 16, 10), rgb(190, 22, 10), 0.35, 0
        # What looks down lies in the shade of the gun.
        nod_black(t, t["black"] & (n[:, 2] < -0.5), 0.6)
        return
    if not damaged:
        return
    s = t["stone black steel team"]
    d, _ = cKDTree(p[t["torn"] & (np.hypot(x, y) < 0.47)][::2]).query(p[s], distance_upper_bound=0.5, workers=8)
    d2, _ = cKDTree(p[t["torn"]][::3]).query(p[s], distance_upper_bound=0.5, workers=8)
    m.wounds(t, s, np.minimum(np.minimum(d, 9) * 1.7, np.minimum(d2, 9) * 2.8) + 0.045)
    # Burnt out behind the hole: dark red-brown, blackened towards the ground.
    s = (t["torn"] & (np.hypot(x, y) < 0.47)) | (t["dark"] & (z > 0.05))
    cloud = noise(p[s], 9, 4, 61)
    t.col[s] = mix(rgb(24, 12, 9), rgb(104, 30, 14), step(0.36, 0.62, cloud) * step(0.05, 0.12, z[s]))
    t.rough[s], t.metal[s], t.ao[s] = 0.9, 0, np.maximum(t.ao[s], 0.5)
    t.glow[s] = rgb(70, 12, 4) * step(0.52, 0.70, cloud)[:, None]
    s = t["black"]
    d, _ = cKDTree(p[t["torn"] & (np.hypot(x, y) < 0.47)][::2]).query(p[s], distance_upper_bound=0.3, workers=8)
    t.col[s] = mix(t.col[s], rgb(70, 24, 13), 0.75 * step(0.10, 0.0, np.minimum(d, 9) + 0.08 * (noise(p[s], 12, 4, 62) - 0.5)))
    mask = np.zeros(len(z), np.float32)
    s = t["stone"] & (n[:, 2] > 0.5)
    rag = 0.03 * np.stack([noise(p[s], 14, 3, 35 + i) - 0.5 for i in range(2)], 1)
    mask[s] = crack_lines(p[s][:, :2] + rag, CRACKS, 0.024)
    m.cracks(t, slice(None), mask)


def hot(t, sel, k):
    """Steel that glows with heat; k: 0 to about 1.5."""
    from paint_lib import mix, rgb

    k = np.asarray(k, np.float32)
    t.col[sel] = mix(t.col[sel], rgb(70, 20, 8), 0.9 * np.clip(1.4 * k, 0, 1))
    t.glow[sel] = np.clip(rgb(150, 44, 14) * k[:, None], 0, 1)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), np.clip(k, 0, 1))
    t.metal[sel] *= 1 - np.clip(k, 0, 1)


CRACKS = [[(0.02, -0.50), (-0.14, -0.62), (-0.26, -0.52), (-0.44, -0.66)], [(-0.26, -0.52), (-0.34, -0.36), (-0.52, -0.30)], [(0.52, -0.30), (0.66, -0.16), (0.60, -0.04), (0.74, 0.06)], [(0.30, -0.58), (0.44, -0.46), (0.40, -0.36)]]


def paint_plate(t, s):
    """Dark worn metal with ochre stains and a pale rubbed rim, the look of the first model."""
    import materials as m
    from paint_lib import noise, step

    p, d = t.p[s], m.edge_distance(t)[s]
    lee = np.hypot(p[:, 0], p[:, 1]) - 0.446
    m.coat(t, s, "nod_panel", -11)
    m.retint(t, s, to=(80, 2.0))
    m.darken(t, s, 12 * (noise(p, 3, 5, 405) - 0.5) * 1.6 + 9 * step(0.56, 0.68, noise(p, 9, 4, 406)))
    m.smudge(t, s, "stain", 0.62 * step(0.50, 0.66, noise(p, 4.2, 5, 407)) * (0.45 + 0.55 * np.maximum(step(0.10, 0.02, d), step(0.30, 0.05, lee))))
    m.smudge(t, s, "soot", 0.40 * step(0.12, 0.0, lee + 0.12 * (noise(p, 8, 4, 408) - 0.5)))
    m.darken(t, s, -9 * step(0.035, 0.008, d + 0.04 * (noise(p, 14, 4, 409) - 0.5)) * step(0.52, 0.66, noise(p, 3.4, 3, 410)))
    m.flakes(t, s, k=0.25, size=0.7)
