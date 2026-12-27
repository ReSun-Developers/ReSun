"""Nod Weed Eater, 2.15 m long, so a good deal smaller than the harvester (2.9 m), as in the original. Front is +Y.

Size, plan, wheels and team areas after the original voxel model (WEED, 0.059 m per voxel): a wide stepped scoop with a
prong at each end, a low pale cab on the left beside dark machinery with pipes, a dark neck, a big tank that sits a little
right of the middle over a chassis in the owner's colour. Two framed bays of the scoop and the rounder tank after the
original's sidebar picture. No Westwood render of it was found."""
import math

NAME = "nod_weed_eater"
FOLDER, ART = "vehicles/nod", "vehicles/nod_weed_eater_art.tres"
SIZE = 1024
PARTS = ["cab", "glass", "team", "steel", "dark", "engine", "pipe", "scoop", "bay", "tank", "lid", "tyre", "rim", "lamp", "tail", "strip"]

TANK_X = 0.090
# name: (y, radius, half width, distance from the middle)
AXLES = {"a": (0.385, 0.1250, 0.062, 0.525), "b": (0.055, 0.1250, 0.062, 0.525), "c": (-0.640, 0.1875, 0.085, 0.475)}
NECK, HINGE = (0.0, -0.080, 0.30), (0, 0.560, 0.260)
SLOPE = [(0.910, 0.060), (0.800, 0.140), (0.690, 0.245), (0.580, 0.385)]  # face of the scoop, (y, z)


def cut_box(x0, x1, y0, y1, z, cut):
    from asset_lib import rect

    return rect((x0 + x1) / 2, (y0 + y1) / 2, z, (x1 - x0) / 2, (y1 - y0) / 2, cut)


def wheel(b, r, w, segs):
    """Around the Z axis, outside up; every other corner of the tread stands out."""
    first = len(b.bm.verts)
    b.lathe((0, 0, 0), [(0, -w * 0.8, "tyre"), (r * 0.90, -w, "tyre"), (r, -w * 0.72, "tyre"), (r, w * 0.72, "tyre"), (r * 0.90, w, "tyre"),
                        (r * 0.62, w * 0.94, "rim"), (r * 0.52, w * 0.60, "rim"), (r * 0.24, w * 0.66, "rim"), (r * 0.20, w * 1.05, "rim"), (0, w * 1.05, "rim")], segs)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(math.hypot(v.co.x, v.co.y) - r) < 1e-4:
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / segs)) % segs
            grow = 1.0 if (i % 2 == 0) == (v.co.z > 0) else 0.955
            v.co.x, v.co.y = v.co.x * grow, v.co.y * grow


def mudguard(b, x0, x1, ys, z, drop, part="team", thick=0.045):
    """Flat plate over the wheels, both ends turned down."""
    y0, y1 = ys
    line = [(y0 - 0.030, z - drop), (y0 + 0.045, z), (y1 - 0.045, z), (y1 + 0.030, z - drop)]
    b.loft([[(x1, y, h), (x0, y, h), (x0, y, h + thick), (x1, y, h + thick)] for y, h in line], part)


def front(b):
    from asset_lib import rect_y

    b.loft([cut_box(-0.440, 0.440, -0.135, 0.545, 0.115, 0.03), cut_box(-0.440, 0.440, -0.135, 0.545, 0.335, 0.03)], "dark")
    for y in (AXLES["a"][0], AXLES["b"][0]):
        b.tube([(-0.47, y, 0.125), (0.47, y, 0.125)], 0.034, 6, "steel")
    mudguard(b, -0.615, -0.365, (-0.130, 0.550), 0.305, 0.075)
    mudguard(b, 0.455, 0.615, (-0.130, 0.550), 0.305, 0.075)
    b.loft([cut_box(-0.370, 0.460, 0.470, 0.575, 0.300, 0.0), cut_box(-0.370, 0.460, 0.470, 0.570, 0.362, 0.0)], "team")
    # Cab: low box with cut corners, dark window band in front, pale roof panel.
    b.loft([cut_box(-0.400, 0.110, 0.060, 0.465, 0.325, 0.030), cut_box(-0.405, 0.115, 0.055, 0.470, 0.445, 0.035), cut_box(-0.375, 0.085, 0.080, 0.425, 0.545, 0.045),
            cut_box(-0.335, 0.045, 0.115, 0.385, 0.570, 0.040)], "cab")
    b.loft([cut_box(-0.300, 0.010, 0.145, 0.355, 0.560, 0.030), cut_box(-0.290, 0.000, 0.155, 0.345, 0.590, 0.030)], "lid", floor=False)
    b.prism([(-0.345, 0.420, 0.452), (0.055, 0.420, 0.452), (0.055, 0.474, 0.452), (-0.345, 0.474, 0.452)],
            [(-0.330, 0.390, 0.530), (0.040, 0.390, 0.530), (0.040, 0.440, 0.530), (-0.330, 0.440, 0.530)], "glass", floor=True)
    b.prism([(-0.412, 0.170, 0.452), (-0.370, 0.170, 0.452), (-0.370, 0.375, 0.452), (-0.412, 0.375, 0.452)],
            [(-0.390, 0.180, 0.525), (-0.350, 0.180, 0.525), (-0.350, 0.350, 0.525), (-0.390, 0.350, 0.525)], "glass", floor=True)
    # Pale locker beside the cab, as in the original, and the headlights.
    b.loft([cut_box(-0.485, -0.400, 0.215, 0.420, 0.345, 0.012), cut_box(-0.480, -0.400, 0.220, 0.415, 0.445, 0.012)], "steel")
    for x in (-0.520, 0.555):
        b.loft([rect_y(x, 0.420, 0.420, 0.042, 0.080, 0.014), rect_y(x, 0.545, 0.420, 0.046, 0.086, 0.014)], "steel")
        b.beam((x, 0.540, 0.462), (x, 0.552, 0.462), 0.070, 0.062, "lamp")
    # Machinery on the right: block with cut corners, a flat air filter on it, two hoses over the scoop.
    b.loft([cut_box(0.140, 0.500, 0.085, 0.520, 0.325, 0.03), cut_box(0.140, 0.500, 0.085, 0.520, 0.500, 0.03), cut_box(0.175, 0.475, 0.115, 0.470, 0.575, 0.04)], "engine")
    b.lathe((0.330, 0.270, 0), [(0.128, 0.560, "dark"), (0.128, 0.612, "dark"), (0.112, 0.636, "steel"), (0.040, 0.636, "steel"), (0.034, 0.652, "steel"), (0.0, 0.652, "steel")], 12)
    for x, top in ((0.225, 0.545), (0.400, 0.520)):
        b.tube([(x, 0.400, top), (x, 0.500, top + 0.022), (x, 0.590, top - 0.045), (x, 0.640, 0.335)], 0.046, 7, "pipe")
    b.tube([(0.468, 0.130, 0.480), (0.468, 0.130, 0.700), (0.468, 0.090, 0.760)], 0.030, 6, "steel", cap=True)
    # Pale rail behind, big duct from the machinery into the tank.
    b.box((0.325, 0.060, 0.455), (0.370, 0.060, 0.250), "steel", taper=0.012)
    b.tube([(0.310, 0.050, 0.470), (0.310, -0.090, 0.478), (0.270, -0.200, 0.520)], [0.105, 0.112, 0.112], 9, "pipe")


def neck(b):
    b.loft([cut_box(-0.200, 0.200, -0.300, 0.060, 0.170, 0.03), cut_box(-0.200, 0.200, -0.300, 0.060, 0.400, 0.03)], "dark")
    b.lathe((0, NECK[1], 0), [(0.125, 0.395, "steel"), (0.125, 0.440, "steel"), (0.095, 0.455, "steel"), (0, 0.455, "steel")], 10)
    for x in (-0.150, 0.110):
        b.tube([(x, 0.100, 0.420), (x, -0.030, 0.490), (x + 0.02, -0.180, 0.480)], 0.020, 5, "steel")


def rear(b):
    x0, x1 = TANK_X - 0.355, TANK_X + 0.355
    b.loft([cut_box(-0.310, 0.330, -0.965, -0.260, 0.150, 0.05), cut_box(-0.340, 0.390, -0.985, -0.215, 0.340, 0.05)], "dark")
    b.tube([(-0.42, AXLES["c"][0], 0.1875), (0.42, AXLES["c"][0], 0.1875)], 0.050, 7, "steel")
    # Chassis frame in the owner's colour, with the guards over the wheels.
    b.loft([cut_box(x0 - 0.025, x1 + 0.025, -0.990, -0.235, 0.335, 0.07), cut_box(x0 - 0.030, x1 + 0.030, -0.995, -0.230, 0.440, 0.07)], "team", floor=True)
    mudguard(b, -0.580, x0 + 0.010, (-0.880, -0.410), 0.405, 0.060, thick=0.055)
    mudguard(b, x1 - 0.010, 0.580, (-0.880, -0.410), 0.405, 0.060, thick=0.055)
    # Tank: barrel-like box, every edge cut, an inset lid.
    b.loft([cut_box(x0 + 0.040, x1 - 0.040, -0.930, -0.180, 0.425, 0.10), cut_box(x0, x1, -0.968, -0.142, 0.520, 0.11), cut_box(x0, x1, -0.968, -0.142, 0.690, 0.11),
            cut_box(x0 + 0.045, x1 - 0.045, -0.920, -0.190, 0.790, 0.11), cut_box(x0 + 0.120, x1 - 0.120, -0.845, -0.265, 0.848, 0.09)], "tank", floor=False)
    b.loft([cut_box(x0 + 0.165, x1 - 0.165, -0.795, -0.315, 0.840, 0.06), cut_box(x0 + 0.180, x1 - 0.180, -0.780, -0.330, 0.875, 0.06)], "lid", floor=False)
    # Two hoops around the tank.
    for y in (-0.385, -0.725):
        ring = []
        for g, w in ((0.0, 0.040), (0.020, 0.032)):
            half = [(0.355 + g, 0.500), (0.355 + g, 0.690 + g * 0.4), (0.310 + g * 0.8, 0.790 + g * 0.8), (0.235, 0.848 + g), (0.165, 0.848 + g)]
            ring.append((w, half))
        for (wa, a), (wb, c) in [ring]:
            for s in (-1, 1):
                for (pa, za), (pb, zb), (qa, ya), (qb, yb) in zip(a, a[1:], c, c[1:]):
                    lo = [(TANK_X + s * pa, y - wa, za), (TANK_X + s * pa, y + wa, za), (TANK_X + s * pb, y + wa, zb), (TANK_X + s * pb, y - wa, zb)]
                    hi = [(TANK_X + s * qa, y - wb, ya), (TANK_X + s * qa, y + wb, ya), (TANK_X + s * qb, y + wb, yb), (TANK_X + s * qb, y - wb, yb)]
                    b.prism(*((lo, hi) if s > 0 else (lo[::-1], hi[::-1])), "tank")
    # Pale strip on the front edge of the tank.
    b.beam((TANK_X - 0.240, -0.172, 0.752), (TANK_X + 0.240, -0.172, 0.752), 0.050, 0.060, "strip")
    # Tow box at the back, tail lights beside it.
    b.loft([cut_box(-0.145, 0.150, -1.085, -0.960, 0.165, 0.015), cut_box(-0.145, 0.150, -1.085, -0.960, 0.320, 0.015)], "steel")
    b.loft([cut_box(-0.155, 0.160, -1.095, -0.960, 0.320, 0.015), cut_box(-0.150, 0.155, -1.085, -0.960, 0.365, 0.015)], "team")
    for x in (-0.205, 0.385):
        b.box((x, -0.998, 0.388), (0.085, 0.026, 0.042), "tail", floor=True)
    b.tube([(0.270, -0.940, 0.250), (0.270, -1.040, 0.250)], 0.038, 7, "steel", cap=True)


def scoop(b):
    b.bone = "scoop"
    line = SLOPE
    # Dark bay plates, pale steps across them.
    b.slab([(0.560, 0.055), (0.890, 0.030)] + line, "x", -0.470, 0.470, "bay")
    for (y, z), h in zip([(0.868, 0.082), (0.770, 0.160), (0.672, 0.256)], (0.050, 0.055, 0.055)):
        b.prism([(-0.468, y - 0.045, z - 0.02), (0.468, y - 0.045, z - 0.02), (0.468, y + 0.035, z - 0.030), (-0.468, y + 0.035, z - 0.030)],
                [(-0.468, y - 0.050, z + h), (0.468, y - 0.050, z + h), (0.468, y + 0.012, z + h * 0.62), (-0.468, y + 0.012, z + h * 0.62)], "scoop")
    # Lip on the ground, top edge, cheeks and the divider between the bays.
    b.prism([(-0.520, 0.850, 0.022), (0.520, 0.850, 0.022), (0.520, 0.955, 0.022), (-0.520, 0.955, 0.022)],
            [(-0.520, 0.850, 0.082), (0.520, 0.850, 0.082), (0.520, 0.950, 0.040), (-0.520, 0.950, 0.040)], "scoop", floor=True)
    b.beam((-0.520, 0.578, 0.385), (0.520, 0.578, 0.385), 0.070, 0.062, "scoop")
    cheek = [(0.530, 0.050), (0.900, 0.022), (0.945, 0.090), (0.820, 0.200), (0.715, 0.305), (0.620, 0.430), (0.530, 0.430)]
    for x0, x1 in ((0.468, 0.525), (-0.525, -0.468), (-0.024, 0.024)):
        k = 0.012 if abs(x0) < 0.1 else 0.0
        b.slab([(y - k, z - k) for y, z in cheek], "x", x0, x1, "scoop")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Prong: out from the cheek, then down to the ground.
            b.beam((0.4965, 0.800, 0.130), (0.4965, 0.985, 0.105), 0.071, 0.060, "scoop")
            b.loft([[(0.528, y, z - h), (0.465, y, z - h), (0.465, y, z + h), (0.528, y, z + h)] for y, z, h in ((0.970, 0.107, 0.030), (1.075, 0.045, 0.026))], "scoop")
            b.beam((0.320, 0.520, 0.190), (0.320, 0.600, 0.160), 0.060, 0.060, "steel")
    # Holders on the top edge.
    for x in (-0.410, -0.110, 0.110):
        b.box((x, 0.560, 0.432), (0.050, 0.075, 0.070), "dark", taper=0.008)


def shape(b, variant):
    b.bone = "front"
    front(b)
    b.bone = "rear"
    neck(b)
    rear(b)
    scoop(b)
    for name, (y, r, w, x) in AXLES.items():
        b.bone = f"axle_{name}"
        for s in (-1, 1):
            with b.at(loc=(x * s, y, r), rot=(0, 90 * s, 0)):
                wheel(b, r, w, 16 if r > 0.15 else 12)


JOINTS = {"front": (None, (0, 0.2, 0.25)), "rear": (None, NECK), "scoop": ("front", HINGE),
          **{f"axle_{n}": ("rear" if n == "c" else None, (0, y, r)) for n, (y, r, _, _) in AXLES.items()}}


def idle(t):
    a = math.tau * t
    return {"front": ((0, 0, 0.0015 * math.sin(9 * a)), (0, 0.10 * math.sin(7 * a), 0)), "scoop": ((0, 0, 0), (0.6 * (1 - math.cos(a)), 0, 0))}


def move(t):
    """3.6 m/s: in 0.6667 s the small wheels turn three times and the big ones twice."""
    a = math.tau * t
    pose = {"front": ((0, 0, 0.004 * math.sin(2 * a)), (0.5 * math.sin(a), 0.5 * math.sin(2 * a + 1), 0)),
            "rear": ((0, 0, 0), (0, 0, 0.9 * math.sin(a))), "scoop": ((0, 0, 0), (4.0 + 0.9 * math.sin(2 * a), 0, 0))}
    for n, turns in (("a", 3), ("b", 3), ("c", 2)):
        pose[f"axle_{n}"] = ((0, 0, 0), (-360 * turns * t, 0, 0))
    return pose


CLIPS = {"idle": (4.0, idle), "move": (0.6667, move)}


def paint(t, variant):
    import numpy as np
    from gdi_harvester import clean
    from nod_tick_tank import darken, rust, sign
    from paint_lib import armour, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    clean(t, t["cab"], rgb(128, 128, 133))
    clean(t, t["lid"], rgb(150, 150, 155))
    clean(t, t["strip"], rgb(172, 172, 176))
    armour(t, t["tank"], rgb(80, 80, 85), 0.7, 0.9)
    rust(t, t["tank"], 0.45, 0.42)
    armour(t, t["engine"], rgb(66, 66, 70), 1.0, 0.5)
    team_paint(t, t["team"], 0.84, 0.68)
    metal(t, t["steel"], rgb(142, 142, 148), 1.0, 0.42, 0.65)
    metal(t, t["dark"], rgb(44, 44, 48), 0.8, 0.6, 0.4)
    metal(t, t["pipe"], rgb(72, 72, 77), 1.0, 0.5, 0.5)
    metal(t, t["scoop"], rgb(182, 182, 185), 1.0, 0.45, 0.4)
    metal(t, t["bay"], rgb(52, 52, 55), 0.7, 0.65, 0.4)

    def outline(u, v, cu, cv, hu, hv, width=0.008):
        d = np.maximum(np.abs(u - cu) - hu, np.abs(v - cv) - hv)
        return step(width, width * 0.5, np.abs(d))

    # The lid of the tank is dark like the tank itself.
    s = t["lid"] & (y < -0.2)
    armour(t, s, rgb(96, 96, 101), 0.4, 0.4)
    up = n[s, 2] > 0.8
    darken(t, s, outline(x[s], y[s], TANK_X, -0.555, 0.115, 0.165) * up, 0.7)
    darken(t, s, line(y[s] + 0.555, 0.045, 0.018) * (np.abs(x[s] - TANK_X) < 0.080) * (np.abs(y[s] + 0.555) < 0.085) * up, 0.8, 0.005)
    # Tank: the sign on both flanks in the owner's colour, a seam under the shoulder.
    s = t["tank"] & (np.abs(n[:, 0]) > 0.8) & (y < -0.2)
    sign(t, s, np.sign(x[s] - TANK_X) * (y[s] + 0.555), z[s] - 0.610, 0.250)
    s = t["tank"]
    hoop = (np.abs(np.abs(y[s] + 0.555) - 0.170) < 0.041) * (np.abs(x[s] - TANK_X) > 0.23)
    t.col[s] *= (1 + 0.28 * hoop)[:, None]
    s = t["tank"] & (np.abs(n[:, 1]) > 0.8)
    darken(t, s, line(x[s] - TANK_X, 0.150, 0.010) * (np.abs(x[s] - TANK_X) < 0.20) * (z[s] < 0.70), 0.65)
    # Cab: roof hatch, door behind the side window, louvres at the back.
    s = t["lid"] & (y > 0)
    darken(t, s, outline(x[s], y[s], -0.145, 0.250, 0.105, 0.070) * (n[s, 2] > 0.8), 0.6)
    s = t["cab"] & (n[:, 0] < -0.8)
    darken(t, s, outline(y[s], z[s], 0.130, 0.390, 0.045, 0.045), 0.6)
    s = t["cab"] & (n[:, 1] < -0.7)
    darken(t, s, line(z[s], 0.034, 0.016) * (np.abs(x[s] + 0.145) < 0.15) * (z[s] > 0.36) * (z[s] < 0.44), 0.85, 0.006)
    s = t["glass"]
    c = mix(rgb(11, 13, 17), rgb(46, 56, 64), step(0.45, 0.535, z[s]))
    t.col[s], t.rough[s] = c * (0.9 + 0.2 * noise(p[s], 20, 2, 51))[:, None], 0.12
    post = np.where(np.abs(n[s, 1]) > 0.5, line(x[s] + 0.145, 9, 0.014), line(y[s] - 0.275, 9, 0.012))
    t.col[s], t.rough[s] = mix(t.col[s], rgb(60, 60, 64), post), mix(t.rough[s], 0.6, post)
    # Machinery: cooling fins, ribbed hoses and duct.
    s = t["engine"] & (np.abs(n[:, 2]) < 0.6)
    fins = line(np.where(np.abs(n[s, 0]) > 0.6, y[s], x[s]), 0.040, 0.018) * (z[s] > 0.36) * (z[s] < 0.49)
    darken(t, s, fins, 0.8, 0.006)
    s = t["pipe"]
    hose = y[s] > 0.35
    along = np.where(hose, y[s] - 0.8 * z[s], y[s])
    ribs = line(along, np.where(hose, 0.034, 0.046), np.where(hose, 0.013, 0.014))
    darken(t, s, ribs, 0.65, 0.006)
    s = t["dark"] & (z > 0.55)
    a = np.degrees(np.arctan2(y[s] - 0.270, x[s] - 0.330))
    darken(t, s, line(a, 15, 6) * (np.abs(n[s, 2]) < 0.5), 0.7, 0.004)
    # Team plates: closed outlines on the guards, bolts along the frame.
    s = t["team"] & (n[:, 2] > 0.8) & (z < 0.37) & (ax > 0.46) & (y > -0.2) & (y < 0.50)
    darken(t, s, outline(ax[s], y[s], 0.552, 0.130, 0.036, 0.165), 0.55)
    s = t["team"] & (n[:, 2] > 0.8) & (z > 0.44) & (y < -0.2) & (x < -0.30)
    darken(t, s, outline(x[s], y[s], -0.430, -0.645, 0.085, 0.140), 0.55)
    s = t["team"] & (n[:, 1] < -0.8) & (y < -0.95)
    darken(t, s, step(0.010, 0.006, np.hypot((x[s] / 0.10 % 1 - 0.5) * 0.10, z[s] - 0.420)), 0.7)
    # Scoop: worn bright edges, earth in the bays.
    s = t["bay"]
    darken(t, s, line(x[s], 0.050, 0.020), 0.6, 0.004)
    s = t["scoop bay"]
    earth = step(0.55, 0.76, noise(p[s], (14, 14, 14), 4, 73)) * step(1.00, 0.70, y[s])
    t.col[s] = mix(t.col[s], rgb(104, 88, 66), 0.38 * earth)
    # Exhausts are open.
    s = t["steel"] & (y < -1.03) & (n[:, 1] < -0.8) & (x > 0.2)
    darken(t, s, step(0.032, 0.026, np.hypot(x[s] - 0.270, z[s] - 0.250)), 0.9)
    for name, colour, glow in (("lamp", (255, 250, 232), (255, 244, 210)), ("tail", (190, 24, 16), (220, 26, 14))):
        s = t[name]
        t.col[s], t.glow[s], t.rough[s] = rgb(*colour), rgb(*glow), 0.22
    # Wheels.
    metal(t, t["rim"], rgb(158, 158, 162), 0.9, 0.45, 0.55)
    s = t["tyre rim"]
    axles = np.array([(cy, r, w, cx) for cy, r, w, cx in AXLES.values()])
    near = axles[np.argmin(np.abs(y[s][:, None] - axles[None, :, 0]), axis=1)]
    v, w = y[s] - near[:, 0], z[s] - near[:, 1]
    a, r, out = np.degrees(np.arctan2(w, v)), np.hypot(v, w) / near[:, 1], ax[s] - near[:, 3]
    tyre = t["tyre"][s]
    t.ao[s] = np.maximum(t.ao[s], 0.6)
    rubber = mix(rgb(44, 43, 42), rgb(74, 70, 65), noise(p[s], 14, 4, 52))
    lug = line(a + 260 * np.abs(out), 22.5, 8) * step(0.86, 0.93, r)
    rubber *= (1 - 0.6 * lug)[:, None]
    rubber = mix(rubber, rgb(108, 92, 68), 0.35 * step(0.45, 0.70, noise(p[s], 9, 4, 53)))
    hole = step(0.115, 0.085, np.hypot(r - 0.38, ((a + 30) % 60 - 30) * np.radians(1) * 0.38)) * (r < 0.52)
    steel = t.col[s] * (1 - 0.8 * hole)[:, None]
    t.col[s] = np.where(tyre[:, None], rubber, steel)
    t.rough[s] = np.where(tyre, 0.92, t.rough[s])
    t.h[s] -= np.where(tyre, 0.006 * lug, 0.004 * hole)
    s = t["cab team steel dark engine tank"]
    dust = step(0.34, 0.06, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.38 * dust * (1 - 0.6 * t.team[s]))
