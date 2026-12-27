"""Nod Laser Turret, 1x1 cell. The gun looks along +Y.

After Westwood's large render of two turrets firing: thin triangular plate, truncated cone, grey ring, black dome with a wavy
belt in the owner's colour. Everything above the ring turns: the dome belongs to the turret. The gun sits on two pairs of fan-like joint discs with a toothed arc between them: barrel under a long,
angular shell with a red lamp, two side cylinders, rods that carry the emitter ring, a heavy drooping tail and two loose cables.
The origin of the turret lies over the middle of the ring, but on the axis of the barrel, so that the muzzle of the game is the
emitter ring. The buildup clip can only show parts of the body, so the body holds a dome of its own: CORE of the full size, out of
sight inside the turning one. The clip draws it at full size."""
import math

from buildup_poses import Bone, disc as spread, late, rise

NAME = "nod_laser_turret"
FOLDER, ART = "structures/nod", "structures/nod/nod_laser_turret_art.tres"
SIZE = {"": 1024, "damaged": 1024, "turret": 1024}
VARIANTS = ("", "damaged", "turret")
PARTS = ["black", "team", "stone", "steel", "gun", "dark", "glow", "hose", "torn", "fins", "barrel"]
AXIS = 1.24  # height of the barrel
RING = (0.0, 0.0, AXIS)
SOCKETS = [("main", "turret", RING, 1.42)]
LOW, HIGH = (0.0, 0.93), (-0.22, 1.35)  # y and z of the two joints

# Dome: radius and height of its rings, and which part starts there.
DOME = [(0.372, 0.266), (0.364, 0.460), (0.327, 0.600), (0.267, 0.735), (0.200, 0.835), (0.172, 0.855)]
RING_TOP = 0.262
CORE = 0.78
# Plate: its middle and the distance of its corners. It fills the cell; the turret stands in the middle of the cell.
PLATE, REACH = (-0.055, -0.055), 1.13
# Bite out of the edge towards the player: share of the edge, depth.
BITE = [(0.36, 0.0), (0.385, 0.085), (0.44, 0.060), (0.475, 0.155), (0.53, 0.075), (0.575, 0.110), (0.60, 0.0)]


def belt(a):
    """Height of the lower edge of the belt at the angle a (radians)."""
    return 0.332 + 0.046 * math.cos(2 * a + 0.6) + 0.030 * math.cos(a + 2.4)


def dome(b, segs, n):
    """Dome with the belt in the owner's colour and its pale upper rim."""
    b.lathe((0, 0, 0), [(0.300, DOME[0][1], "black")] + [(r, z, "black" if k < 4 else "steel") for k, (r, z) in enumerate(DOME)] + [(0, DOME[-1][1], "steel")], segs)
    ring = []
    for i in range(n):
        a = math.tau * i / n
        z, c, s = belt(a), math.cos(a), math.sin(a)
        ring.append([b.bm.verts.new((r * c, r * s, z + h)) for r, h in ((0.360, 0.005), (0.414, 0.0), (0.425, 0.030), (0.416, 0.140), (0.408, 0.165), (0.350, 0.180))])
    for i in range(n):
        j = (i + 1) % n
        for k, part in enumerate(("black", "team", "team", "steel", "steel")):
            b.face((ring[i][k], ring[j][k], ring[j][k + 1], ring[i][k + 1]), part)
        for k in (1, 3):
            b._seam(ring[i][k], ring[j][k])


def pedestal(b, damaged):
    b.bone = "plate"
    corners = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (-135, -15, 105)]
    # Thin plate with blunt corners.
    out = []
    for i, (x, y) in enumerate(corners):
        for other in (corners[i - 1], corners[(i + 1) % 3]):
            out.append((REACH * (x * 0.96 + other[0] * 0.04), REACH * (y * 0.96 + other[1] * 0.04)))
    if damaged:
        (x0, y0), (x1, y1) = out[1:3]
        d = math.hypot(x1 - x0, y1 - y0)
        out[2:2] = [(x0 + (x1 - x0) * t - (y1 - y0) / d * deep, y0 + (y1 - y0) * t + (x1 - x0) / d * deep) for t, deep in BITE]
    with b.at(loc=(*PLATE, 0)):
        b.prism([(x, y, 0) for x, y in out], [(x, y, 0.030) for x, y in out], "stone")
        b.prism([(x * 0.94, y * 0.94, 0.030) for x, y in out], [(x * 0.93, y * 0.93, 0.048) for x, y in out], "stone")
        for a in range(3):
            with b.at(rot=(0, 0, -135 + 120 * a)):
                b.box((0.80, 0, 0.062), (0.12, 0.09, 0.05), "steel", taper=0.012)
    b.bone = "base"
    b.lathe((0, 0, 0), [(0.446, 0.045, "black"), (0.382, 0.205, "black"), (0.331, 0.208, "steel"), (0.331, RING_TOP, "steel"), (0, RING_TOP, "steel")], 20)
    if not damaged:
        b.bone = "dome"
        with b.at(loc=(0, 0, DOME[0][1] * (1 - CORE)), scale=CORE):
            dome(b, 10, 14)
        return
    from nod_hand_of_nod import wound

    wound(b, (0.245, -0.325, 0.135), 0.175, 0.085, ("black",), seed=4, away=(-0.55, 0.75, -0.2), squash=(1.15, 1.0, 0.8), cuts=2)
    b.bone = "plate"
    for x, y, s, yaw, part in ((0.395, -0.500, 0.130, 20, "black"), (0.300, -0.800, 0.110, 65, "team"), (0.640, -0.300, 0.070, 10, "steel"), (0.020, -0.690, 0.060, 40, "black"), (0.520, -0.700, 0.055, 15, "team")):
        b.box((x, y, (0.048 if s > 0.12 or part == "steel" else 0.0) + s * 0.22), (s, s * 0.75, s * 0.45), part, yaw=yaw, taper=s * 0.16)
    # Sheet of the cone, bent out of the hole.
    b.prism([(0.330, -0.470, 0.045), (0.215, -0.500, 0.045), (0.235, -0.530, 0.050), (0.335, -0.500, 0.050)], [(0.350, -0.560, 0.150), (0.255, -0.590, 0.125), (0.260, -0.600, 0.130), (0.352, -0.572, 0.156)], "black")


def disc(b, y, z, r, x0, x1):
    """Joint disc on both sides, between x0 and x1 from the middle: rim, flat face, ball. The fins are paint."""
    for side in (-1, 1):
        with b.at(loc=(0, y, z), rot=(0, 90 * side, 0)):
            b.lathe((0, 0, 0), [(r, x0, "dark"), (r, x1 - 0.030, "steel"), (r * 0.93, x1, "fins"), (r * 0.36, x1 - 0.010, "steel"), (r * 0.26, x1 + 0.032, "steel"), (0, x1 + 0.042, "steel")], 14)


def along(b, x, z, profile, segs, tilt=0.0, y=0.0):
    """Turned part along +Y: profile [(radius, y, part)], from the back to the front."""
    with b.at(loc=(x, y, z), rot=(tilt, 0, 0)), b.at(rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), profile, segs)


def cable(b, points, radius=0.021):
    """Hose through the points, rounded between them."""
    q = [points[0], *points, points[-1]]
    path = []
    for i in range(1, len(q) - 2):
        for t in (0.0, 0.5):
            path.append(tuple(0.5 * (2 * q[i][k] + (q[i + 1][k] - q[i - 1][k]) * t + (2 * q[i - 1][k] - 5 * q[i][k] + 4 * q[i + 1][k] - q[i + 2][k]) * t**2
                                     + (3 * q[i][k] - q[i - 1][k] - 3 * q[i + 1][k] + q[i + 2][k]) * t**3) for k in range(3)))
    b.tube(path + [points[-1]], radius, 5, "hose")


def turret(b):
    from asset_lib import rect, rect_y

    dome(b, 14, 24)
    b.box((0.0, -0.365, 0.560), (0.150, 0.060, 0.080), "steel", taper=0.012)
    # Swivel and lower joint, the toothed arc that lifts the gun, the arm to the upper joint.
    b.loft([rect(0, 0, 0.850, 0.150, 0.150, 0.05), rect(0, 0, 0.880, 0.150, 0.150, 0.05), rect(0, -0.005, 0.950, 0.075, 0.115, 0.03), rect(0, -0.020, 1.060, 0.070, 0.090, 0.02)], "dark")
    disc(b, *LOW, 0.180, 0.066, 0.205)
    disc(b, *HIGH, 0.152, 0.100, 0.215)
    teeth = []
    count = 6
    for i in range(count):
        for a, r in ((0, 0.292), (0.28, 0.292), (0.5, 0.325), (0.78, 0.325)):
            t = math.radians(-2 + 66 * (i + a) / count)
            teeth.append((LOW[0] + r * math.cos(t), LOW[1] + r * math.sin(t)))
    b.slab([(0.0, 0.90)] + teeth + [(0.0, 1.22)], "x", -0.030, 0.030, "steel")
    b.beam((0, LOW[0] - 0.02, LOW[1]), (0, HIGH[0] + 0.02, HIGH[1] - 0.12), 0.120, 0.150, "gun")
    # Barrel: coil at the back, sleeve with grooves, two rings in the owner's colour, hot muzzle.
    along(b, 0, AXIS, [(0.070, -0.260, "dark"), (0.070, -0.010, "barrel"), (0.092, 0.000, "barrel"), (0.092, 0.080, "barrel"), (0.100, 0.090, "barrel"), (0.100, 0.810, "team"), (0.116, 0.812, "team"),
                       (0.116, 0.850, "barrel"), (0.090, 0.856, "barrel"), (0.090, 1.020, "team"), (0.106, 1.026, "team"), (0.104, 1.064, "team"), (0.060, 1.072, "glow"), (0, 1.050, "glow")], 14)
    # Side cylinders with a hot front, and the rods to the emitter ring.
    for s in (-1, 1):
        along(b, 0.128 * s, 1.128, [(0, -0.130, "barrel"), (0.050, -0.128, "barrel"), (0.050, 0.060, "dark"), (0.043, 0.064, "dark"), (0.043, 0.080, "barrel"), (0.053, 0.084, "barrel"), (0.053, 0.200, "team"),
                                    (0.050, 0.250, "glow"), (0.034, 0.262, "glow"), (0.020, 0.300, "steel"), (0, 0.330, "steel")], 10)
        b.beam((0.120 * s, 0.240, 1.120), (0.066 * s, 1.345, 1.150), 0.024, 0.034, "dark")
    b.beam((0, 0.760, 1.372), (0, 1.345, 1.352), 0.034, 0.030, "dark")
    along(b, 0, AXIS, [(0.076, 1.420, "dark"), (0.072, 1.330, "dark"), (0.092, 1.302, "steel"), (0.118, 1.312, "team"), (0.146, 1.372, "team"), (0.142, 1.420, "steel"), (0.112, 1.436, "steel"), (0.076, 1.420, "steel")], 16)
    # Shell over the barrel: high hump over the upper joint, long flat front with four hoops.
    b.loft([rect_y(0, -0.560, 1.330, 0.085, 0.050, 0.02), rect_y(0, -0.500, 1.345, 0.108, 0.105, 0.03), rect_y(0, -0.260, 1.420, 0.122, 0.190, 0.045), rect_y(0, -0.060, 1.395, 0.122, 0.150, 0.045),
            rect_y(0, 0.300, 1.385, 0.112, 0.125, 0.045), rect_y(0, 0.400, 1.365, 0.108, 0.090, 0.04)], "gun")
    b.loft([rect_y(0, 0.395, 1.340, 0.098, 0.062, 0.03), rect_y(0, 0.640, 1.342, 0.096, 0.050, 0.03), rect_y(0, 0.830, 1.360, 0.074, 0.028, 0.02)], "dark")
    for k in range(4):
        b.loft([rect_y(0, 0.432 + 0.056 * k, 1.342, 0.106, 0.075, 0.035), rect_y(0, 0.460 + 0.056 * k, 1.342, 0.106, 0.073, 0.035)], "gun")
    for s in (-1, 1):  # flanks that reach down beside the barrel
        b.prism([(0.106 * s, y, z) for y, z in ((-0.10, 1.250), (0.62, 1.300), (0.62, 1.345), (-0.10, 1.350))][::s],
                [(0.134 * s, y, z) for y, z in ((-0.08, 1.262), (0.56, 1.306), (0.56, 1.338), (-0.08, 1.342))][::s], "gun")
    along(b, 0, 1.545, [(0, -0.140, "barrel"), (0.040, -0.130, "barrel"), (0.044, 0.140, "steel"), (0.052, 0.144, "steel"), (0.052, 0.176, "glow"), (0.044, 0.180, "glow"), (0.034, 0.222, "glow"), (0, 0.240, "glow")], 10)
    for s in (-1, 1):
        b.box((0.050 * s, -0.565, 1.330), (0.034, 0.030, 0.040), "glow")
    # Heavy tail that hangs down behind, ribs in the owner's colour on its back.
    along(b, 0, 1.160, [(0, -0.660, "steel"), (0.080, -0.655, "team"), (0.112, -0.640, "team"), (0.116, -0.600, "gun"), (0.130, -0.592, "gun"), (0.130, -0.530, "gun"), (0.122, -0.520, "gun"), (0.132, -0.200, "gun"),
                        (0.128, 0.020, "gun"), (0.080, 0.080, "gun")], 14, tilt=13, y=-0.16)
    with b.at(loc=(0, -0.16, 1.160), rot=(13, 0, 0)):
        for k in range(6):
            b.box((0, -0.470 + 0.052 * k, 0.126), (0.092, 0.034, 0.030), "team", taper=0.008)
    along(b, 0, 1.262, [(0, -0.660, "steel"), (0.052, -0.640, "barrel"), (0.056, -0.500, "barrel")], 10)
    cable(b, [(0.05, -0.42, 1.02), (0.07, -0.44, 0.82), (0.05, -0.56, 0.68), (-0.02, -0.56, 0.60), (-0.05, -0.43, 0.575), (-0.05, -0.33, 0.58)])
    cable(b, [(-0.04, -0.60, 0.98), (-0.07, -0.72, 0.84), (-0.06, -0.77, 0.72), (0.00, -0.68, 0.655), (0.05, -0.49, 0.62), (0.05, -0.33, 0.59)])


def shape(b, variant):
    if variant == "turret":
        with b.at(loc=(0, 0, -AXIS)):
            turret(b)
    else:
        pedestal(b, variant == "damaged")


def buildup():
    up = late(1.0, 9, 20)

    def full(f):
        return *up(f)[:2], (1 / CORE,) * 3

    return 20, {"plate": Bone((0, 0, 0), spread(1, 6)), "base": Bone((0, 0, 0), rise(0.30, 5, 10)), "dome": Bone((0, 0, DOME[0][1]), full)}


def paint(t, variant):
    from paint_lib import armour, fractures, line, metal, mix, noise, rgb, step, team_paint

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    turning = variant == "turret"

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    armour(t, t["black"], rgb(56, 54, 54), 1.1, 0.6)
    armour(t, t["gun"], rgb(92, 85, 76), 1.0, 0.8)
    team_paint(t, t["team"], 0.84, 0.72)
    metal(t, t["steel"], rgb(150, 148, 146), 1.0, 0.40, 0.7)
    metal(t, t["barrel"], rgb(118, 110, 98), 1.0, 0.36, 0.75)
    metal(t, t["dark"], rgb(58, 57, 58), 1.0, 0.5, 0.6)
    metal(t, t["fins"], rgb(112, 108, 102), 0.6, 0.5, 0.6)
    metal(t, t["hose"], rgb(34, 34, 38), 0.4, 0.6, 0.1)
    # Brushed streaks as on the render: down the dome, across the gun.
    s = t["black"]
    a = np.arctan2(y[s], x[s])
    run = noise(np.stack([np.cos(a) * 9, np.sin(a) * 9, z[s] * 0.8], 1).astype(np.float32), 1.6, 4, 51)
    t.col[s] = t.col[s] * (0.70 + 0.65 * run)[:, None]
    if turning:
        height = z + AXIS
        s = t["gun"]
        t.col[s] *= (0.72 + 0.56 * noise(p[s], (3, 42, 3), 3, 52))[:, None]
        tail = s & (height < 1.29) & (y < -0.16)
        groove(tail, line(y[tail] * 0.974 + (height[tail] - 1.16) * 0.225, 0.050, 0.010) * (np.abs(n[tail, 1]) < 0.7), 0.45)
        shell = s & (height > 1.29) & (np.abs(n[:, 0]) > 0.7)
        groove(shell, line(height[shell] - 1.352 + 0.16 * y[shell], 9, 0.010) * (y[shell] < 0.30) * (y[shell] > -0.02), 0.65)
        # Fins of the joint discs.
        for cy, cz in (LOW, HIGH):
            s = t["fins"] & (np.hypot(y - cy, height - cz) < 0.17)
            fan = line(np.degrees(np.arctan2(height[s] - cz, y[s] - cy)) + 40 * np.hypot(y[s] - cy, height[s] - cz) / 0.17, 22.5, 11)
            groove(s, fan, 0.88, 0.010)
        # Grooves of the sleeve, coil behind it.
        s = t["barrel"] & (np.hypot(x, height - AXIS) < 0.106) & (y > 0.10) & (y < 0.80)
        a = np.degrees(np.arctan2(height[s] - AXIS, x[s]))
        slot = line(a + 15, 45, 13) * np.maximum((np.abs(y[s] - 0.66) < 0.085), (np.abs(y[s] - 0.44) < 0.075))
        groove(s, slot, 0.75, 0.006)
        s = t["barrel dark"] & (np.hypot(x, height - AXIS) < 0.094) & (y < 0.0) & (y > -0.26)
        t.col[s] = rgb(158, 152, 142) * (1 - 0.85 * line(y[s], 0.028, 0.013))[:, None]
        t.h[s] -= 0.006 * line(y[s], 0.028, 0.013)
        # The barrel glows with heat near the joints and at its muzzle.
        s = t["barrel"] & (height < 1.36)
        heat = np.exp(-((y[s] - 0.17) / 0.13) ** 2) + 0.7 * step(0.94, 1.02, y[s])
        t.glow[s] = rgb(170, 34, 14) * (0.55 * heat)[:, None]
        t.col[s] = mix(t.col[s], rgb(190, 80, 54), 0.45 * np.clip(heat, 0, 1))
    # Plate under the turret: dark metal with worn, stained edges.
    s = t["stone"]
    c = mix(rgb(82, 80, 78), rgb(116, 112, 104), noise(p[s], 3, 5, 5))
    c = mix(c, rgb(120, 92, 54), 0.50 * step(0.54, 0.72, noise(p[s], 4.5, 5, 7)))
    c = mix(c, rgb(150, 146, 138), 0.6 * t.edge[s])
    t.col[s] = c * (0.82 + 0.34 * noise(p[s], 32, 3, 6))[:, None]
    t.rough[s], t.metal[s] = 0.75, 0.25
    s = t["glow"]
    t.col[s], t.glow[s], t.rough[s] = rgb(214, 36, 22), rgb(255, 40, 18), 0.25
    s = t["torn"]
    t.col[s] = rgb(58, 50, 46) * (0.4 + noise(p[s], 14, 4, 9))[:, None]
    t.rough[s] = 0.95
    low = t["black steel team"]
    dust = step(0.32, 0.05, z[low] + AXIS * turning + 0.25 * (noise(p[low], 7, 4, 42) - 0.5))
    t.col[low] = mix(t.col[low], rgb(112, 98, 76), 0.40 * dust * (1 - 0.8 * t.team[low]))
    if variant == "damaged":
        crack = fractures(p * 1.6) * t["team black stone"] * step(0.46, 0.56, noise(p, 1.8, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.006 * crack
        hole = np.sqrt((x - 0.28) ** 2 + (y + 0.40) ** 2 + (z - 0.12) ** 2)
        soot = step(0.42, 0.16, hole + 0.22 * (noise(p, 9, 4, 33) - 0.5))
        t.col[:] = mix(t.col, rgb(24, 23, 25), 0.85 * soot)
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
