"""SAM Site (NASAM), 1x1 cell: a flat three-cornered plate with hazard stripes, its red apron towards the camera.

The plate and its turntable follow the original sprite, which has no picture of a raised launcher. The launcher is a wide
six-sided pod with five missiles behind three-cornered mouths; they fly along +Y and upwards. Each mouth has one lid of its
own shape, hinged on its broad side: three hang below, two stand above. LIDS = 0 shuts them."""
import math

from buildup_poses import Bone, late, ramp, rise
from gdi_component_tower import grooves, prune, torn

NAME = "nod_sam"
FOLDER, ART = "structures/nod", "structures/nod/nod_sam_art.tres"
SIZE = 512
VARIANTS = ("", "damaged", "turret")
PARTS = ["plate", "hazard", "team", "table", "steel", "dark", "pod", "frame", "hole", "red", "lens", "torn"]
BEVEL = 0.01
# Middle of the turntable, and the height the launcher stands on.
AT, RING = (-0.14, 0.03), 0.36
SOCKETS = [("main", "turret", (*AT, RING), 0.48, True, (-0.284, 0, 0.54))]
TILT, AXLE = 24.0, (0.0, -0.04, 0.40)
# Mouths: distance between their middles, half their height, half the gap between them, place of the front; angle of the lids.
PITCH, HALF, GAP, FACE, LIDS = 0.142, 0.140, 0.022, 0.545, 145.0

LEFT, RIGHT, REAR = (-0.84, -0.99), (1.02, 0.08), (-0.58, 0.86)
THICK = 0.17
# The bite out of the front edge of the damaged plate, from left to right.
BITE = [(-0.17, -0.605), (-0.20, -0.50), (-0.09, -0.47), (-0.12, -0.36), (0.02, -0.31), (0.06, -0.38), (0.19, -0.33), (0.17, -0.41)]
NICK = [(0.60, -0.162), (0.56, -0.09), (0.63, -0.04), (0.70, -0.105)]


def plate(b, damaged):
    from nod_hand_of_nod import offset

    b.bone = "plate"
    line = [LEFT, *(BITE + NICK if damaged else []), RIGHT, REAR]
    # Blunt corners.
    blunt = []
    for i, q in enumerate(line):
        if q in (LEFT, RIGHT, REAR):
            for other in (line[i - 1], line[(i + 1) % len(line)]):
                d = math.dist(q, other)
                blunt.append(tuple(a + (c - a) * 0.12 / d for a, c in zip(q, other)))
        else:
            blunt.append(q)
    n = len(blunt)
    broken = set(BITE + NICK)
    # Broken edges stand upright; the others lean in.
    lean = [0.012 if q in broken else 0.055 for q in blunt]
    low = [b.bm.verts.new((x, y, 0.0)) for x, y in blunt]
    lip = [b.bm.verts.new((x, y, 0.035)) for x, y in blunt]
    top = [b.bm.verts.new((x, y, THICK)) for x, y in offset(blunt, lean)]

    def on_front(p, q):
        """Edge of the apron: between the two front corners."""
        d = [abs((c[0] - LEFT[0]) * (RIGHT[1] - LEFT[1]) - (c[1] - LEFT[1]) * (RIGHT[0] - LEFT[0])) for c in (p, q)]
        return max(d) < 0.06

    for i in range(n):
        j = (i + 1) % n
        p, q = blunt[i], blunt[j]
        part = "torn" if p in broken and q in broken and not (p == BITE[-1] and q == NICK[0]) else "team" if on_front(p, q) else "plate"
        b.face((low[i], low[j], lip[j], lip[i]), "dark" if part != "torn" else part)
        b.face((lip[i], lip[j], top[j], top[i]), part)
        for v, w in ((low, lip), (lip, top)):
            b._seam(v[i], w[i])
        b._seam(top[i], top[j])
    b.face(top, "hazard")


def table(b, damaged):
    b.bone = "table"
    x, y = AT
    b.lathe((x, y, 0), [(0.44, THICK - 0.03, "dark"), (0.44, THICK + 0.025, "dark"), (0.39, THICK + 0.04, "table"), (0.375, THICK + 0.09, "table"), (0.31, RING - 0.03, "table"),
                        (0.27, RING, "table"), (0.24, RING, "steel"), (0.23, RING - 0.02, "steel"), (0.0, RING - 0.02, "steel")], 20)
    # Hatches with bolts around the turntable.
    for k in range(4):
        with b.at(loc=(x, y, 0), rot=(0, 0, 45 + 90 * k)):
            if damaged and k == 3:
                continue
            b.box((0.395, 0, THICK + 0.055), (0.13, 0.15, 0.09), "steel", floor=False, taper=0.022)


def debris(b):
    for x, y, s, yaw, part in ((0.13, -0.79, 0.17, 20, "team"), (0.30, -0.66, 0.08, 60, "plate"), (-0.10, -0.95, 0.07, 10, "plate"), (0.62, -0.50, 0.08, 35, "team"),
                               (0.43, -0.83, 0.05, 70, "dark")):
        with b.at(loc=(x, y, s * 0.24), rot=(8, -6, yaw)):
            b.prism([(-s * 0.6, -s * 0.4, -s * 0.22), (s * 0.5, -s * 0.55, -s * 0.22), (s * 0.65, s * 0.3, -s * 0.22), (-s * 0.2, s * 0.6, -s * 0.22)],
                    [(-s * 0.45, -s * 0.3, s * 0.22), (s * 0.4, -s * 0.4, s * 0.22), (s * 0.45, s * 0.2, s * 0.22), (-s * 0.15, s * 0.45, s * 0.22)], part, floor=True)


def hexa(y, k=1.0, dz=0.0, m=None):
    """Six-sided section of the pod; m pulls it in by a fixed distance."""
    line = [(0.42, 0.205), (-0.42, 0.205), (-0.565, 0.02), (-0.40, -0.205), (0.40, -0.205), (0.565, 0.02)]
    m = m or 0.0
    return [(x * k - math.copysign(m * (1.25 if abs(x) > 0.5 else 0.75), x), y, z * k + dz - (math.copysign(m, z) if abs(z) > 0.1 else 0.0)) for x, z in line[::-1]]


def mouth(i, inset=0.0):
    """Corners (x, z) of mouth i: the broad side at the hinge first, then the point. Counter-clockwise from the front."""
    x, down = (i - 2) * PITCH, 1 if i % 2 == 0 else -1  # 1: broad side below
    wide = PITCH - GAP - inset * 1.35
    return [(x + wide * down, down * (inset - HALF)), (x - wide * down, down * (inset - HALF)), (x, down * (HALF - inset * 2.6))]


def front(b):
    """Front plate with its five mouths, a missile in each, and the lids."""
    import numpy as np

    rim = [b.bm.verts.new(q) for q in hexa(FACE, 1.0, 0, 0.004)]
    right, low_right, low_left, left, top_left, top_right = rim
    holes = [[b.bm.verts.new((x, FACE, z)) for x, z in mouth(i)] for i in range(5)]
    below = [v for i in range(4, -1, -1) for v in ((holes[i][0], holes[i][1]) if i % 2 == 0 else (holes[i][2],))]
    above = [v for i in range(5) for v in ((holes[i][2],) if i % 2 == 0 else (holes[i][0], holes[i][1]))]
    b.face([low_right, low_left, *below[::-1]], "frame")
    b.face([top_left, top_right, *above[::-1]], "frame")
    b.face([right, low_right, below[0], above[-1], top_right], "frame")
    b.face([left, top_left, above[0], below[-1], low_left], "frame")
    for i in range(4):
        p, q = holes[i], holes[i + 1]
        b.face((p[0], p[2], q[0], q[2]) if i % 2 == 0 else (q[1], p[2], p[1], q[2]), "frame")
    for i, hole in enumerate(holes):
        back = [b.bm.verts.new((v.co.x, 0.40, v.co.z)) for v in hole]
        for k in range(3):
            j = (k + 1) % 3
            b.face((hole[k], hole[j], back[j], back[k]), "hole")
            b._seam(hole[k], hole[j])
            b._seam(hole[k], back[k])
            b._seam(back[k], back[j])
        b.face(back, "hole")
        x, down = (i - 2) * PITCH, 1 if i % 2 == 0 else -1
        with b.at(loc=(x, 0.41, -0.043 * down), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.060, 0.0, "steel"), (0.060, 0.050, "steel"), (0.055, 0.050, "red"), (0.040, 0.095, "red"), (0.0, 0.140, "red")], 12)
        # The lid is the mouth itself, a little smaller, turned out round its hinge.
        line = np.array(mouth(i, 0.004))
        hinge = line[0, 1]
        with b.at(loc=(0, FACE + 0.004, hinge), rot=(-LIDS * down, 0, 0)):
            b.prism([(u, 0.0, v - hinge) for u, v in line], [(u + (x - u) * 0.10, 0.022, (v - hinge) * 0.92 + 0.008 * down) for u, v in line], "team", floor=True)
        for u in (-0.065, 0.065):
            b.box((x + u, FACE + 0.010, hinge - 0.006 * down), (0.026, 0.030, 0.030), "steel", floor=True, taper=0.005)


def turret(b):
    b.lathe((0, 0, 0), [(0.25, 0.0, "dark"), (0.25, 0.05, "dark"), (0.21, 0.075, "table"), (0.0, 0.075, "table")], 18)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Arm behind, hydraulic ram in front.
            b.slab([(-0.17, 0.05), (0.04, 0.05), (0.02, 0.30), (-0.10, 0.30)], "x", 0.10, 0.165, "steel")
            b.tube([(0.13, 0.13, 0.07), (0.13, 0.20, 0.22)], 0.042, 8, "dark", cap=True)
            b.tube([(0.13, 0.19, 0.20), (0.13, 0.245, 0.33)], 0.024, 6, "steel")
    with b.at(loc=AXLE, rot=(TILT, 0, 0)):
        # Tail, body, and the frame around the mouths.
        b.loft([hexa(-0.55, 0.80, 0.0, 0.03), hexa(-0.51, 0.84), hexa(-0.36, 1.0), hexa(0.34, 1.0)], "pod")
        b.loft([hexa(0.31, 1.0, 0, -0.022), hexa(0.52, 1.0, 0, -0.022), hexa(FACE, 1.0, 0, 0.004)], "frame", cap=False)
        front(b)
        # Armour over the back, with the tracking box in the middle.
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                b.box((0.215, 0.02, 0.215), (0.34, 0.52, 0.045), "pod", taper=0.022)
                b.beam((0.545, -0.30, 0.03), (0.545, 0.24, 0.03), 0.055, 0.17, "team")
                # Whip aerials on their fins.
                b.slab([(-0.50, 0.03), (-0.30, 0.03), (-0.37, 0.30), (-0.43, 0.30)], "x", 0.545, 0.585, "frame")
                with b.at(loc=(0.565, -0.40, 0.28), rot=(-TILT, 0, 0)):
                    b.tube([(0, 0, 0), (0, 0, 0.42 if s > 0 else 0.30)], [0.015, 0.007], 5, "steel", cap=True)
        b.box((0.0, -0.34, 0.27), (0.25, 0.17, 0.15), "frame", taper=0.025)
        b.box((0.0, -0.250, 0.275), (0.15, 0.02, 0.07), "lens", taper=0.004)
        b.tube([(-0.36, -0.36, 0.235), (0.36, -0.36, 0.235)], 0.022, 6, "steel", cap=True)
        # Exhausts.
        for x in (-0.22, 0.0, 0.22):
            with b.at(loc=(x, -0.545, 0.0), rot=(90, 0, 0)):
                b.lathe((0, 0, 0), [(0.085, 0.0, "steel"), (0.075, 0.05, "steel"), (0.058, 0.05, "hole"), (0.045, 0.012, "hole"), (0.0, 0.012, "hole")], 10)
    prune(b)


def shape(b, variant):
    if variant == "turret":
        turret(b)
        return
    damaged = variant == "damaged"
    plate(b, damaged)
    table(b, damaged)
    if damaged:
        b.bone = "plate"
        debris(b)
    prune(b)


def buildup():
    def turn(f):
        return (0, 0, -0.42 * (1 - ramp(f, 3.5, 8, "smooth"))), math.radians(-150) * (1 - ramp(f, 3.5, 8, "smooth")), (1, 1, 1)

    return 8, {"plate": Bone((0, 0, 0), rise(0.20, 1, 5)), "table": Bone((*AT, 0), turn, axis="Z")}


def paint(t, variant):
    import numpy as np
    from nod_tick_tank import sign
    from paint_lib import armour, fractures, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    armour(t, t["pod"], rgb(62, 62, 68), 0.9, 0.7)
    armour(t, t["frame"], rgb(40, 40, 45), 0.8, 0.5)
    metal(t, t["plate"], rgb(74, 73, 76), 1.0, 0.55, 0.5)
    metal(t, t["table"], rgb(112, 112, 120), 1.1, 0.45, 0.65)
    metal(t, t["steel"], rgb(138, 138, 146), 1.0, 0.42, 0.7)
    metal(t, t["dark"], rgb(48, 48, 53), 1.0, 0.5, 0.6)
    metal(t, t["hole"], rgb(20, 20, 23), 0.3, 0.7, 0.3)
    metal(t, t["red"], rgb(176, 34, 24), 0.4, 0.4, 0.2)
    team_paint(t, t["team"], 0.86, 0.68)
    s = t["lens"]
    t.col[s], t.glow[s], t.rough[s] = rgb(120, 14, 10), rgb(170, 16, 8), 0.2
    torn(t, t["torn"])
    if variant == "turret":
        a = math.radians(-TILT)
        dy, dz = y - AXLE[1], z - AXLE[2]
        v, w = dy * math.cos(a) - dz * math.sin(a), dy * math.sin(a) + dz * math.cos(a)
        s = t["pod"] & (np.abs(x) > 0.40)
        grooves(t, s, line(v[s] + 0.03, 0.30, 0.012) * (v[s] > -0.42), 0.5)
        s = t["pod"] & (w > 0.19) & (np.abs(x) < 0.40)
        grooves(t, s, step(0.010, 0.005, np.abs(np.abs(v[s] - 0.02) - 0.13)) * (np.abs(x[s]) > 0.07) * (np.abs(x[s]) < 0.36), 0.5)
        # The Brotherhood's sign fills the left lid.
        s = t["pod"] & (w > 0.225) & (x < 0)
        sign(t, s, x[s] + 0.215, v[s] - 0.02, 0.290)
        return
    # The plate lies open first during the buildup: hardly any shadow of the turntable.
    up = t["hazard"] & (n[:, 2] > 0.9)
    t.ao[up] = np.maximum(t.ao[up], 0.82)
    # Hazard stripes run level across the screen: along X + Y.
    s = t["hazard"]
    fine, blot = noise(p[s], 30, 3, 5), noise(p[s], 5, 5, 6)
    phase = np.mod((x[s] - y[s]) / 0.40 + 0.08, 1.0)
    band = step(0.0, 0.03, phase) * step(0.53, 0.50, phase)
    c = mix(rgb(38, 37, 38), rgb(204, 150, 48), band)
    worn = step(0.62, 0.72, blot + 0.25 * (fine - 0.5) + 0.35 * t.edge[s])
    c = mix(c, rgb(104, 100, 94), 0.75 * worn)
    c = mix(c, c * 0.55, step(0.50, 0.70, noise(p[s], 3, 5, 9)) * 0.7)
    r = np.hypot(x[s] - AT[0], y[s] - AT[1])
    c = mix(c, c * 0.35, step(0.62, 0.44, r + 0.10 * (blot - 0.5)) * 0.35)
    t.col[s] = c * (0.82 + 0.34 * fine)[:, None]
    t.rough[s], t.metal[s] = 0.72, 0.15
    t.h[s] += 0.0012 * fine - 0.002 * worn
    # Turntable: ribs on the slope and a joint in its cover.
    s = t["table"]
    turn = np.degrees(np.arctan2(y[s] - AT[1], x[s] - AT[0]))
    grooves(t, s, line(turn, 30, 2.2) * step(THICK + 0.10, THICK + 0.11, z[s]) * step(RING - 0.03, RING - 0.04, z[s]), 0.55)
    s = t["plate team dark table hazard"]
    dust = step(0.16, 0.0, z[s] + 0.12 * (noise(p[s], 7, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 94, 68), 0.45 * dust * (1 - 0.6 * t.team[s]))
    if variant == "damaged":
        crack = fractures(p * 1.7) * t["plate team table hazard"] * step(0.44, 0.54, noise(p, 1.9, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.006 * crack
        cloud = noise(p, 8, 4, 33) - 0.5
        near = np.minimum(np.hypot(x - 0.02, y + 0.45), np.hypot(x - 0.63, y + 0.10) + 0.12) + 0.22 * cloud
        soot = step(0.40, 0.14, near)
        t.col[:] = mix(t.col, rgb(24, 23, 25), 0.85 * soot)
        t.rough[:] = np.maximum(t.rough, 0.9 * soot)
        t.metal *= 1 - 0.7 * soot
        s = t["torn"]
        ember = step(0.30, 0.10, near[s]) * step(0.54, 0.68, noise(p[s], 10, 3, 61))
        t.glow[s] = rgb(150, 34, 8) * ember[:, None]
