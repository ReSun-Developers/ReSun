"""EMP cannon (NAPULS, the same for Nod and GDI), 2x2 cells.

After Westwood's two renders and their sketch: a steel cone, open towards the front, with four separate thick leaves laid over it
at the sides and the back, deep gaps between them; a stepped drum stands in its collar; between the two front corners a sloping
plate with the emblem and a small vaulted hatch. The turret follows the original's voxel model (PULSCAN), wide, heavy
and right on the drum: two thick plates, quarter discs that hang down beside the drum, and between them the cannon, almost level; its cowl, pods
and muzzle come from the renders. Size on the ground, height and the owner's colour on the drum come from the sprite.
The front with emblem and hatch looks along -Y, to the player's lower left. The origin of the turret lies at the height of the
muzzle, so that the shot leaves the barrel."""
import math

import numpy as np

from buildup_poses import Bone, mix, ramp, rise
from nod_hand_of_nod import rubble, soot, torn, unit, wound

NAME = "nod_emp_cannon"
FOLDER, ART = "structures/nod", "structures/nod/nod_emp_cannon_art.tres"
SIZE = {"": 1024, "damaged": 1024, "turret": 1024}
VARIANTS = ("", "damaged", "turret")
PARTS = ["leaf", "leaf2", "edge", "rim", "inner", "team", "front", "hood", "hatch", "sign", "steel", "gun", "cowl", "muzzle", "bore", "hose", "dark", "lens", "torn", "cheek", "cheek2", "axle"]
BEVEL = 0.010
SHARP = 26.0
TOP = 1.08  # upper side of the drum
TILT = 3.0  # how far the barrel looks up
GUN = 1.20  # size of the cannon; all its measures below are for 1.0
JOINT = (-0.06, 0.53)  # y and z of the axle of the cannon, above the drum
MUZZLE = 1.05  # from the axle along the barrel
REACH = JOINT[0] + GUN * (MUZZLE * math.cos(math.radians(TILT)) + 0.03 * math.sin(math.radians(TILT)))
RING = (0.0, 0.0, round(TOP + JOINT[1] + GUN * (MUZZLE * math.sin(math.radians(TILT)) - 0.03 * math.cos(math.radians(TILT))), 3))
# Side plate, y and z above the drum, from the lower front corner up, back and round below.
CHEEK = [(0.60, -0.02), (0.605, 0.07), (0.12, 0.60), (0.04, 0.635), (-0.80, 0.635), (-0.84, 0.57), (-0.81, 0.39), (-0.69, 0.20), (-0.50, 0.05), (-0.24, -0.06), (0.06, -0.095), (0.34, -0.085), (0.53, -0.055)]
SOCKETS = [("main", "turret", RING, round(REACH, 2))]
SIGN = 0.46  # width of the emblem
# Outline of paint_lib.nod_shield(), which can't be imported in Blender.
NOD_FRAME = ((34.7, 8.1), (65.2, 8.1), (99.9, 65.6), (83, 91.9), (17.1, 91.9), (0.1, 65.6))

OPEN = 25  # half the opening of the cone at the front, degrees
FOOT = [(OPEN, 1.76), (36, 1.70), (50, 1.58), (62, 1.42), (76, 1.26), (92, 1.22), (110, 1.22), (130, 1.22), (150, 1.24), (165, 1.28), (180, 1.30)]
LEAVES = {f"leaf{s * k}": (s * a0, s * a1, r0, r1, part) for k, a0, a1, r0, r1, part in ((1, 64, 101, 1.76, 1.74, "leaf2"), (2, 119, 159, 1.74, 1.72, "leaf")) for s in (1, -1)}
WOUNDS = (("cone", (-0.66, -1.00, 0.45), 0.30, ("leaf", "edge")), ("leaf1", (1.16, -0.26, 0.42), 0.32, ("leaf2",)))


def lip(angle):
    """Height of the collar; angle from the front."""
    return float(np.interp(abs(angle), (0, 22, OPEN, 45, 90, 134, 180), (0.52, 0.52, 0.84, 0.90, 0.94, 0.95, 0.95)))


def polar(angle, r, z):
    a = math.radians(angle - 90)
    return (r * math.cos(a), r * math.sin(a), z)


def bar(b, a, z, width, height, part):
    """Builder.beam, but unfolded in one piece."""
    a, z = np.array(a, float), np.array(z, float)
    d = unit(z - a)
    side = unit(np.cross((0, 0, 1.0), d)) * width / 2
    up = unit(np.cross(d, side)) * height / 2
    ring = [side - up, side + up, -side + up, -side - up]
    b.loft([[tuple(a + r) for r in ring], [tuple(z + r) for r in ring]], part)


def foot(angle):
    return float(np.interp(abs(angle), *zip(*FOOT)))


def slope(angle, r):
    """Height of the cone at the distance r."""
    return (lip(angle) - 0.02) * max(0.0, (foot(angle) - r) / (foot(angle) - 0.645))


def cone(b):
    """The cone from the collar to the ground, its pale rim, the inside, and the cheeks beside the front plate."""
    b.bone = "cone"
    half = [a for a, _ in FOOT]
    angles = half + [360 - a for a in half[-2::-1]]
    last = len(angles) - 1
    rows = []
    for s in (1.0, 0.72, 0.40, 0.0):
        row = []
        for a in angles:
            q = a if a <= 180 else a - 360
            r = mix(0.645, foot(q), s)
            row.append(b.bm.verts.new(polar(q, r, slope(q, r))))
        rows.append(row)
    for dr, dz in ((0.640, 0.0), (0.565, 0.0), (0.555, -0.03), (0.550, -0.55)):
        rows.append([b.bm.verts.new(polar(a, dr, lip(a if a <= 180 else 360 - a) + dz)) for a in angles])
    parts = ["leaf", "leaf", "leaf", "rim", "rim", "inner", "inner"]
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(last):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), parts[k])
            if k in (2, 4):
                b._seam(hi[i], hi[i + 1])
        for i in (5, 10, 15):
            b._seam(lo[i], hi[i])
    for s in (1, -1):
        i = 0 if s > 0 else last
        edge = [rows[k][i] for k in range(5)]
        low = [b.bm.verts.new((s * mix(0.27, 0.45, t), -mix(0.60, 1.30, t), mix(0.50, -0.01, t))) for t in (1.0, 0.70, 0.38, 0.0, -0.06)]
        for k in range(4):
            quad = (low[k], edge[k], edge[k + 1], low[k + 1])
            b.face(quad if s > 0 else quad[::-1], "edge")
            b._seam(edge[k], edge[k + 1])
        cap = (low[4], edge[4], rows[5][i])
        b.face(cap if s > 0 else cap[::-1], "rim")


def leaf(b, a0, a1, r0, r1, part):
    """Thick plate over the cone: starts halfway up with a pale step, its corners reach much further than the cone."""
    s = 1 if a1 > a0 else -1
    us = (0.0, 0.33, 0.67, 1.0)
    top_r = 0.90
    top_z = max(slope(mix(a0, a1, u), top_r) for u in us) + 0.065
    rows = []
    for t in (1.0, 0.66, 0.33, 0.0):
        rows.append([b.bm.verts.new(polar(mix(a0, a1, u), mix(top_r, mix(r0, r1, u) - 0.10 * math.sin(math.pi * u), t), mix(top_z, 0.012, t))) for u in us])
    rows.append([b.bm.verts.new(polar(mix(a0, a1, u), top_r - 0.055, top_z - 0.004)) for u in us])
    rows.append([b.bm.verts.new(polar(mix(a0, a1, u), top_r - 0.075, slope(mix(a0, a1, u), top_r - 0.075) - 0.02)) for u in us])

    def face(v, p):
        b.face(v if s > 0 else v[::-1], p)

    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(3):
            face((lo[i], lo[i + 1], hi[i + 1], hi[i]), part if k < 3 else "rim")
            if k == 3:
                b._seam(lo[i], lo[i + 1])
    for side, a in ((0, a0), (-1, a1)):
        line = [row[side] for row in rows[:5]]
        base = [b.bm.verts.new(polar(a, r, slope(a, r) - 0.03)) for r in (math.hypot(v.co.x, v.co.y) for v in line)]
        for k in range(4):
            quad = (line[k], line[k + 1], base[k + 1], base[k])
            face(quad[::-1] if side else quad, "edge")
            b._seam(line[k], line[k + 1])


def drum(b):
    b.bone = "drum"
    b.lathe((0, 0, 0), [(0.490, 0.18, "team"), (0.500, 0.56, "team"), (0.530, 0.585, "team"), (0.530, 0.700, "team"), (0.505, 0.720, "team"), (0.505, 0.800, "team"), (0.530, 0.820, "team"), (0.530, 0.955, "team"),
                        (0.505, TOP - 0.060, "team"), (0.455, TOP - 0.004, "team"), (0.0, TOP - 0.004, "team")], 24)


def front(b):
    """Plate between the front corners, with emblem and hatch."""
    b.bone = "front"

    def at(r, x, up=0.0):
        z = np.interp(r, (0.58, 1.26), (0.575, 0.02))
        return np.array((x, -r, z)) + np.array((0, -0.63, 0.777)) * up

    b.prism([(-0.47, -1.30, -0.01), (0.47, -1.30, -0.01), (0.31, -0.5, 0.0), (-0.31, -0.5, 0.0)], [(-0.46, -1.28, 0.01), (0.46, -1.28, 0.01), (0.29, -0.58, 0.575), (-0.29, -0.58, 0.575)], "front")
    b.bone = "sign"
    low, high = [[tuple(at(0.775 + (y - 50) / 100 * SIGN * k * 0.777, (x - 50) / 100 * SIGN * k, up)) for x, y in NOD_FRAME[::-1]] for k, up in ((1.0, -0.01), (0.97, 0.026))]
    b.loft([low, high], "sign", floor=False)
    # Hatch: a short vault with the door set back in it.
    b.bone = "front"
    arch = [(0.18 * math.cos(a), 0.13 + 0.14 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]
    outer = [(0.19, 0.0)] + arch + [(-0.19, 0.0)]
    inner = [(x * 0.80, max(0.0, z - (0.030 if z > 0.0 else 0))) for x, z in outer]
    y0, y1, y2 = -1.42, -0.90, -1.31
    for rows, part in ((((outer, y1), (outer, y0)), "hood"), (((outer, y0), (inner, y0)), "rim"), (((inner, y0), (inner, y2)), "dark")):
        lo, hi = ([b.bm.verts.new((x, y, z)) for x, z in line] for line, y in rows)
        for i in range(len(outer) - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), part)
            b._seam(lo[i], lo[i + 1])
            b._seam(hi[i], hi[i + 1])
    b.face([b.bm.verts.new((x, y2, z)) for x, z in inner[::-1]][::-1], "hatch")


def along(b, x, z, profile, segs):
    """Turned part along +Y: profile [(radius, y, part)], from the back to the front."""
    with b.at(loc=(x, 0, z)), b.at(rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), profile, segs)


def turret(b):
    from asset_lib import rect_y

    b.lathe((0, 0, 0), [(0.445, -0.02, "steel"), (0.445, 0.035, "steel"), (0.425, 0.050, "gun"), (0.0, 0.050, "gun")], 20)
    jy, jz = JOINT
    # Cradle across the turntable and the post under the cannon.
    b.prism([(-0.47, -0.42, 0.04), (0.47, -0.42, 0.04), (0.47, 0.30, 0.04), (-0.47, 0.30, 0.04)], [(-0.47, -0.36, 0.14), (0.47, -0.36, 0.14), (0.47, 0.22, 0.14), (-0.47, 0.22, 0.14)], "gun")
    b.prism([(-0.17, -0.30, 0.13), (0.17, -0.30, 0.13), (0.17, 0.16, 0.13), (-0.17, 0.16, 0.13)], [(-0.13, -0.22, 0.26), (0.13, -0.22, 0.26), (0.13, 0.08, 0.26), (-0.13, 0.08, 0.26)], "dark")
    my, mz = -0.16, 0.31  # middle of the plate
    for mirror in (False, True):
        with b.at(mirror=mirror):
            # The plate: thick, its field set back behind a broad border.
            b.loft([[(x, my + (y - my) * k, mz + (z - mz) * k) for y, z in CHEEK] for x, k in ((0.450, 0.97), (0.465, 1.0), (0.635, 1.0), (0.650, 0.975), (0.650, 0.84), (0.622, 0.81))],
                   ["cheek", "cheek", "cheek", "cheek", "dark"], top="cheek2")
            b.box((0.632, -0.50, 0.42), (0.060, 0.230, 0.130), "steel", taper=0.010)
            # Axle block in the notch between plate and cannon.
            with b.at(loc=(0, jy, jz), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.150, 0.28, "axle"), (0.150, 0.655, "axle"), (0.125, 0.690, "axle"), (0.065, 0.690, "dark"), (0.050, 0.672, "dark"), (0.0, 0.672, "dark")], 14)
            # Piston that lifts the barrel, thick hoses round the back.
            b.tube([(0.20, 0.25, 0.08), (0.17, 0.44, 0.25)], 0.045, 8, "gun")
            b.tube([(0.17, 0.42, 0.23), (0.14, 0.58, 0.37)], 0.032, 8, "muzzle")
            b.tube([(0.15, -0.36, 0.78), (0.16, -0.58, 0.77), (0.17, -0.72, 0.61), (0.17, -0.72, 0.37), (0.16, -0.58, 0.18), (0.15, -0.34, 0.09)], 0.050, 8, "hose")
    # The cannon: round body with bands below, pale cowl on top, two pods, bright muzzle.
    with b.at(loc=(0, jy, jz), rot=(TILT, 0, 0), scale=GUN):
        along(b, 0, -0.030, [(0.0, -0.360, "dark"), (0.130, -0.355, "dark"), (0.150, -0.290, "gun"), (0.235, -0.240, "gun"), (0.280, -0.110, "gun"), (0.290, 0.040, "steel"), (0.304, 0.046, "steel"), (0.304, 0.086, "steel"),
                             (0.290, 0.092, "gun"), (0.290, 0.270, "steel"), (0.302, 0.276, "steel"), (0.300, 0.320, "steel"), (0.284, 0.326, "gun"), (0.264, 0.500, "steel"), (0.274, 0.506, "steel"), (0.268, 0.546, "steel"),
                             (0.250, 0.552, "gun"), (0.212, 0.780, "dark"), (0.180, 0.790, "dark"), (0.180, 0.820, "muzzle"), (0.212, 0.826, "muzzle"), (0.212, 0.900, "muzzle"), (0.165, MUZZLE - 0.03, "muzzle"), (0.150, MUZZLE, "muzzle"),
                             (0.095, MUZZLE, "bore"), (0.075, 0.900, "bore"), (0.0, 0.900, "bore")], 18)
        cowl = [(-0.300, 0.150, 0.030, 0.170), (-0.180, 0.250, 0.000, 0.285), (0.060, 0.306, -0.020, 0.322), (0.300, 0.298, -0.020, 0.304), (0.560, 0.244, 0.000, 0.242), (0.770, 0.200, 0.020, 0.180)]
        b.loft([rect_y(0, y, (lo + hi) / 2, hx, (hi - lo) / 2, min(hx, hi - lo) * 0.30) for y, hx, lo, hi in cowl], "cowl")
        b.loft([rect_y(0, y, z, hx, 0.020, 0.008) for y, z, hx in ((-0.12, 0.316, 0.090), (0.06, 0.334, 0.105), (0.30, 0.316, 0.100), (0.52, 0.263, 0.075))], "gun")
        for s in (-1, 1):
            along(b, 0.262 * s, 0.150, [(0.0, -0.100, "gun"), (0.070, -0.095, "gun"), (0.102, 0.000, "gun"), (0.106, 0.200, "gun"), (0.112, 0.206, "steel"), (0.112, 0.300, "steel"), (0.086, 0.330, "muzzle"), (0.066, 0.400, "muzzle"),
                                        (0.044, 0.404, "lens"), (0.0, 0.420, "lens")], 12)
            b.box((0.255 * s, 0.330, -0.150), (0.090, 0.300, 0.110), "steel", floor=True, taper=0.012)


def shape(b, variant):
    if variant == "turret":
        with b.at(loc=(0, 0, TOP - RING[2])):
            turret(b)
        return
    damaged = variant == "damaged"
    cone(b)
    drum(b)
    front(b)
    for name, (a0, a1, r0, r1, part) in LEAVES.items():
        b.bone = name
        leaf(b, a0, a1, r0, r1, part)
    if damaged:
        for k, (bone, at, r, parts) in enumerate(WOUNDS):
            b.bone = bone
            wound(b, at, r, 0.16, parts, seed=5 + k, away=(0.3 - 0.9 * k, 0.45 - 0.3 * k, -0.8), squash=(1.0, 1.0, 1.0), cuts=3)
        b.bone = "cone"
        rubble(b, ((-1.10, -1.62, 0.17, "leaf"), (-0.62, -1.72, 0.11, "steel"), (-0.86, -1.50, 0.13, "leaf"), (1.72, -0.72, 0.15, "leaf2"), (1.40, -1.32, 0.12, "edge"), (-1.72, -0.98, 0.12, "steel"),
                   (1.76, 0.10, 0.10, "leaf2")))
        bar(b, (-1.02, -1.20, 0.05), (-0.50, -0.72, 0.62), 0.05, 0.06, "steel")
        bar(b, (1.56, -0.42, 0.05), (1.00, -0.18, 0.55), 0.05, 0.06, "steel")


def buildup():
    """As in the original: the open cone comes up, the drum rises in it, the leaves lay themselves over it, then plate, hatch, emblem."""
    table = {"cone": Bone((0, 0, 0), rise(1.25, 0.6, 7.0)), "drum": Bone((0, 0, 0), lambda f: ((0, 0, -30.0 if f < 3 else mix(-1.05, 0.12, ramp(f, 4, 8, "smooth")) - 0.12 * ramp(f, 8, 9.5)), 0, (1, 1, 1))),
             "front": Bone((0, 0, 0), lambda f: ((0, 0.45 * (1 - ramp(f, 9, 12)), -30.0 if f < 8 else -0.60 * (1 - ramp(f, 8.5, 12))), 0, (1, 1, 1))),
             "sign": Bone((0, -0.775, 0.42), lambda f: ((0, 0, -30.0 if f < 17 else 0), 0, (max(0.05, ramp(f, 17, 19.5)),) * 3))}
    for name, (a0, *_) in LEAVES.items():
        a, e = (7.0, 10.5) if a0 > 0 else (8.5, 12.0)

        def pose(f, a=a, e=e):
            s = mix(0.60, 1, ramp(f, a, e, "smooth"))
            return (0, 0, -30.0 if f < a else -0.62 * (1 - ramp(f, a, e, "smooth"))), 0, (s, s, 1)

        table[name] = Bone((0, 0, 0), pose)
    return 20, table


# ---- paint ---------------------------------------------------------------------------------------------------

def grimy(t, sel, colour, grime=1.0, low=0.30):
    """Dark plate with olive-brown grime in runs. low: height of the dust."""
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


def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, nod_emblem, noise, rgb, stamp, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    r = np.hypot(x, y)
    a = np.degrees(np.arctan2(y, x)) + 90

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    metal(t, t["steel"], rgb(142, 143, 146), 1.0, 0.42, 0.55)
    metal(t, t["dark"], rgb(50, 50, 53), 0.8, 0.55, 0.5)
    if variant == "turret":
        grimy(t, t["gun"], rgb(84, 86, 88), 0.30, -9.0)
        grimy(t, t["cheek"], rgb(92, 94, 98), 0.20, -9.0)
        grimy(t, t["cheek2"], rgb(70, 72, 75), 0.20, -9.0)
        grimy(t, t["axle"], rgb(176, 172, 146), 0.45, -9.0)
        grimy(t, t["cowl"], rgb(158, 160, 160), 0.35, -9.0)
        s = t["cowl"]
        t.col[s] *= (0.78 + 0.44 * noise(p[s], (14, 3, 14), 4, 65))[:, None]
        t.metal[t["gun cowl cheek cheek2 axle"]] = 0.40
        metal(t, t["muzzle"], rgb(206, 207, 210), 0.9, 0.34, 0.55)
        metal(t, t["bore"], rgb(26, 26, 28), 0.3, 0.6, 0.4)
        metal(t, t["hose"], rgb(40, 40, 44), 0.4, 0.75, 0.1)
        s = t["lens"]
        t.col[s], t.rough[s], t.metal[s] = rgb(38, 42, 50), 0.12, 0.2
        # Coordinates along the barrel: slots round the muzzle, warning stripes on the flanks, vents of the cowl.
        e = math.radians(TILT)
        yy, zz = y - JOINT[0], z - (TOP - RING[2]) - JOINT[1]
        f, up, x = (yy * math.cos(e) + zz * math.sin(e)) / GUN, (zz * math.cos(e) - yy * math.sin(e)) / GUN + 0.030, x / GUN
        s = t["muzzle"] & (np.hypot(x, up) < 0.225) & (f > 0.82)
        groove(s, line(np.degrees(np.arctan2(up[s], x[s])), 30, 9) * (f[s] > 0.905), 0.7, 0.006)
        s = t["steel"] & (np.abs(x) > 0.20) & (up < -0.04) & (f > 0.15) & (f < 0.51) & (np.abs(n[:, 0]) > 0.7)
        worn = noise(p[s], 26, 3, 43) < 0.72
        c = np.where((((f[s] + up[s]) / 0.075) % 1 < 0.5)[:, None], rgb(214, 176, 40), rgb(26, 25, 24))
        t.col[s] = np.where((worn & (np.abs(f[s] - 0.33) < 0.125) & (np.abs(up[s] + 0.12) < 0.036))[:, None], c, t.col[s])
        s = t["cowl"] & (f > 0.30) & (f < 0.52)
        groove(s, line(f[s] - 0.41, 0.055, 0.020) * (np.abs(x[s]) > 0.10) * (np.abs(x[s]) < 0.20), 0.75, 0.006)
        # The original's yellow band round the body, worn, in front of the axle.
        s = t["cowl"] & (np.abs(f - 0.13) < 0.045)
        t.col[s] = mix(t.col[s], rgb(188, 148, 44) * (0.75 + 0.5 * noise(p[s], 12, 3, 44))[:, None], 0.9 * step(0.74, 0.62, noise(p[s], 22, 3, 45)))
        t.ao[:] = np.maximum(t.ao, 0.35)
        return

    grimy(t, t["leaf"], rgb(112, 110, 90), 0.8, 0.16)
    grimy(t, t["leaf2"], rgb(76, 77, 63), 0.8, 0.16)
    # Brushed and washed out from the collar down to the ground, as on the renders.
    s = t["leaf leaf2"]
    ar = np.radians(a[s])
    q = np.stack([np.cos(ar) * 30, np.sin(ar) * 30, r[s] * 1.1], 1).astype(np.float32)
    run, fine = noise(q, 1.0, 4, 61), noise(q * np.array((2.6, 2.6, 1), np.float32), 1.0, 3, 66)
    t.col[s] *= (0.66 + 0.40 * run + 0.30 * fine)[:, None]
    t.col[s] = mix(t.col[s], rgb(158, 144, 100), 0.30 * step(0.56, 0.72, fine) * step(0.35, 0.6, run))
    # Torn, rusty seam where the plates stand in the ground.
    low = step(0.120, 0.015, z[s]) * step(0.30, 0.62, noise(p[s], 16, 4, 62))
    t.col[s] = mix(t.col[s], mix(rgb(120, 72, 44), rgb(172, 128, 92), noise(p[s], 40, 2, 67)), 0.65 * low)
    grimy(t, t["edge"], rgb(62, 61, 52), 0.6, 0.12)
    grimy(t, t["rim"], rgb(150, 145, 116), 0.4, 0.1)
    metal(t, t["inner"], rgb(48, 49, 48), 0.4, 0.75, 0.3)
    grimy(t, t["front"], rgb(100, 99, 84), 0.7, 0.15)
    s = t["front"] & (z > 0.25)
    t.ao[s] = np.maximum(t.ao[s], 0.85)
    grimy(t, t["hood"], rgb(108, 106, 88), 0.6, 0.12)
    metal(t, t["hatch"], rgb(58, 58, 56), 0.6, 0.6, 0.3)
    s = t["hatch"]
    groove(s, np.maximum(step(0.014, 0.007, np.abs(x[s])), step(0.014, 0.007, np.abs(z[s] - 0.14))), 0.75, 0.008)
    # The drum: the owner's colour, dark and grimy, dirt in its steps.
    t.ao[t["team"] & (z > TOP - 0.02)] = 1
    team_paint(t, t["team"], 0.70, 0.76)
    s = t["team"]
    aa = np.radians(a[s])
    drip = noise(np.stack([np.cos(aa) * 8, np.sin(aa) * 8, z[s] * 1.2], 1).astype(np.float32), 1.0, 4, 63)
    t.col[s] *= (0.72 + 0.50 * drip)[:, None]
    s = t["team"] & (np.abs(n[:, 2]) < 0.6)
    groove(s, np.maximum(step(0.012, 0.005, np.abs(z[s] - 0.905)), 0.7 * step(0.03, 0.0, np.abs(z[s] - 0.76))), 0.5)
    s = t["team"] & (z > TOP - 0.03)
    groove(s, np.maximum(step(0.010, 0.005, np.abs(r[s] - 0.40)), step(0.010, 0.005, np.abs(r[s] - 0.20))), 0.45)
    # Emblem as on the render: dark frame and tail on a field of the owner's colour.
    s = t["sign"]
    sign = stamp(nod_emblem(1024), x[s] / SIGN + 0.5, (0.775 + y[s] + 0.016) / (SIGN * 0.777) + 0.5)
    team_paint(t, s, 0.86, 0.76)
    t.col[s] = mix(t.col[s], rgb(22, 22, 24), 0.94 * sign)
    t.team[s] *= 1 - sign
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (0.6, 0.6, 0.9)) * t["leaf leaf2 rim team front hood edge"] * step(0.47, 0.56, noise(p, 1.2, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.008 * crack
        for _, centre_, r_, _ in WOUNDS:
            soot(t, centre_, r_ * 2.0)
