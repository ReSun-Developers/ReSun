"""Nod Attack Buggy, 1.95 m long. Front is +Y.

Size, wheels and team areas after the original voxel model (BGGY, 0.059 m per voxel); shapes after Westwood's
film still: a wedge with a framed canopy and intakes behind the doors. The gun stands in a low tray: two cheeks
on a round base with two short barrels above each other, as in Tiberian Sun: Reborn."""
import math

NAME = "nod_attack_buggy"
FOLDER, ART = "vehicles/nod", "vehicles/bggy_attack_buggy_art.tres"
SIZE = 1024
PARTS = ["hull", "glass", "team", "steel", "gun", "tyre", "rim", "lamp", "dark", "tail", "mesh"]

WHEEL_R, WHEEL_X, AXLE_Y = 0.265, 0.515, 0.66
WHEELS = {"fr": (1, 1), "fl": (-1, 1), "rr": (1, -1), "rl": (-1, -1)}
GUN = (0, -0.56, 0.660)
LUGS = 24


def wheel(b):
    """Around the Z axis, outside up. Every other corner of the tread stands out, changing sides."""
    w = 0.165
    first = len(b.bm.verts)
    b.lathe((0, 0, 0), [(0.10, -w * 0.8, "tyre"), (0.215, -w, "tyre"), (WHEEL_R, -w * 0.80, "tyre"), (WHEEL_R, w * 0.80, "tyre"),
                        (0.215, w, "tyre"), (0.150, w * 0.92, "rim"), (0.132, w * 0.50, "rim"), (0.0, w * 0.62, "rim")], LUGS)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(math.hypot(v.co.x, v.co.y) - WHEEL_R) < 1e-4:
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / LUGS)) % LUGS
            grow = 1.018 if (i % 2 == 0) == (v.co.z > 0) else 0.985
            v.co.x, v.co.y = v.co.x * grow, v.co.y * grow
    b.lathe((0, 0, 0), [(0.034, w * 0.60, "team"), (0.028, w * 0.86, "team"), (0, w * 0.86, "team")], 6)


def shape(b, variant):
    from asset_lib import rect_y

    b.bone = "body"

    def section(y, low, half_low, waist, half_waist, high, half_high):
        return [(half_low, y, low), (-half_low, y, low), (-half_waist, y, waist), (-half_high, y, high), (half_high, y, high), (half_waist, y, waist)]

    # Body from tail to nose.
    b.loft([section(-0.96, 0.24, 0.17, 0.33, 0.20, 0.42, 0.17), section(-0.90, 0.17, 0.19, 0.36, 0.225, 0.50, 0.185),
            section(-0.74, 0.15, 0.20, 0.38, 0.245, 0.600, 0.180), section(-0.26, 0.15, 0.20, 0.38, 0.255, 0.640, 0.170),
            section(0.14, 0.15, 0.20, 0.35, 0.245, 0.455, 0.215), section(0.56, 0.16, 0.17, 0.31, 0.215, 0.405, 0.185),
            section(0.88, 0.19, 0.15, 0.26, 0.185, 0.330, 0.160), section(0.93, 0.21, 0.13, 0.26, 0.170, 0.300, 0.145)], "hull")

    def cabin(y, low, half, high, top):
        return [(half, y, low), (-half, y, low), (-top, y, high), (top, y, high)]

    b.loft([cabin(-0.30, 0.42, 0.215, 0.655, 0.135), cabin(-0.15, 0.40, 0.232, 0.672, 0.132), cabin(0.16, 0.38, 0.225, 0.600, 0.130),
            cabin(0.60, 0.36, 0.190, 0.418, 0.150)], "glass")
    # Tray for the gun behind the cabin.
    b.box((0, -0.60, 0.605), (0.38, 0.46, 0.07), "team", taper=0.015)
    b.box((0, -0.80, 0.665), (0.37, 0.06, 0.08), "team", taper=0.01)
    for s in (-1, 1):
        b.box((0.168 * s, -0.60, 0.665), (0.045, 0.42, 0.08), "team", taper=0.01)
    # Bumper with a bar.
    b.loft([rect_y(0, 0.90, 0.255, 0.232, 0.076, 0.02), rect_y(0, 0.965, 0.255, 0.212, 0.056, 0.02)], "team")
    b.box((0, -0.955, 0.345), (0.28, 0.02, 0.12), "mesh", floor=True)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Flank over the rear axle with an open intake in front.
            b.loft([[(0.36, -0.90, 0.25), (0.20, -0.90, 0.22), (0.20, -0.90, 0.46), (0.31, -0.90, 0.44)],
                    [(0.375, -0.72, 0.20), (0.20, -0.72, 0.17), (0.20, -0.72, 0.55), (0.32, -0.72, 0.51)],
                    [(0.350, -0.36, 0.18), (0.20, -0.36, 0.16), (0.20, -0.36, 0.50), (0.31, -0.36, 0.42)]], "hull", cap=False)
            b.loft([[(0.350, -0.36, 0.18), (0.20, -0.36, 0.16), (0.20, -0.36, 0.50), (0.31, -0.36, 0.42)],
                    [(0.320, -0.385, 0.205), (0.20, -0.385, 0.19), (0.20, -0.385, 0.46), (0.29, -0.385, 0.39)]], ["hull"], top="mesh", floor=False)
            b.prism([(0.245, -0.912, 0.335), (0.330, -0.912, 0.335), (0.330, -0.89, 0.335), (0.245, -0.89, 0.335)],
                    [(0.245, -0.912, 0.375), (0.325, -0.912, 0.375), (0.325, -0.89, 0.375), (0.245, -0.89, 0.375)], "tail")
            # Wedge between the wheels.
            b.prism([(0.20, -0.33, 0.155), (0.40, -0.31, 0.165), (0.47, 0.10, 0.165), (0.44, 0.26, 0.17), (0.20, 0.34, 0.16)],
                    [(0.20, -0.33, 0.335), (0.37, -0.29, 0.275), (0.45, 0.08, 0.235), (0.42, 0.22, 0.230), (0.20, 0.30, 0.300)], "team", floor=True)
            b.beam((0.170, 0.80, 0.405), (0.285, 0.50, 0.455), 0.050, 0.028, "steel")
            # Wishbones, dampers, mudguard and headlight.
            for y in (AXLE_Y, -AXLE_Y):
                if y > 0:
                    b.beam((0.14, y + 0.09, 0.22), (0.38, y + 0.01, 0.265), 0.045, 0.030, "steel")
                    b.beam((0.14, y - 0.12, 0.22), (0.38, y - 0.01, 0.265), 0.045, 0.030, "steel")
                    b.tube([(0.17, y - 0.02, 0.36), (0.36, y, 0.285)], 0.024, 5, "steel")
                else:
                    b.tube([(0.30, y, 0.265), (0.40, y, 0.265)], 0.055, 7, "steel")
            b.box((0.118, 0.735, 0.392), (0.085, 0.120, 0.055), "hull", taper=0.012)
            b.beam((0.118, 0.790, 0.392), (0.118, 0.800, 0.391), 0.070, 0.042, "lamp")
            b.tube([(0.095, -0.93, 0.215), (0.095, -1.0, 0.220)], 0.030, 6, "steel", cap=True)
    b.tube([(0.10, -0.80, 0.69), (0.10, -0.80, 0.76), (0.10, -0.84, 1.30)], [0.016, 0.009, 0.005], 4, "dark", cap=True)
    b.bone = "gun"
    _, y, z = GUN
    b.lathe(GUN, [(0.142, -0.030, "dark"), (0.142, 0.022, "dark"), (0.122, 0.036, "dark"), (0, 0.036, "dark")], 12)
    # Cheeks with round tops, leaning in.
    cheek = [(-0.105, 0.030), (0.115, 0.030), (0.072, 0.175), (0.045, 0.220), (0.0, 0.236), (-0.045, 0.220), (-0.078, 0.175)]
    for s in (-1, 1):
        lo, hi = ([(s * (x - 0.10 * v), y + u, z + v) for u, v in cheek] for x in (0.080, 0.112))
        b.prism(*((lo, hi) if s > 0 else (lo[::-1], hi[::-1])), "steel", floor=True)
        b.tube([(0.080 * s, y, z + 0.165), (0.108 * s, y, z + 0.165)], 0.030, 6, "dark", cap=True)
    # Housing between them, higher at the back, with an ammunition box behind it.
    b.loft([rect_y(0, y - 0.095, z + 0.185, 0.050, 0.095, 0.012), rect_y(0, y - 0.080, z + 0.185, 0.056, 0.110, 0.012),
            rect_y(0, y + 0.085, z + 0.180, 0.056, 0.105, 0.012), rect_y(0, y + 0.100, z + 0.180, 0.048, 0.094, 0.012)], "gun")
    b.box((0, y - 0.125, z + 0.105), (0.100, 0.070, 0.110), "dark", floor=True, taper=0.006)
    for dz in (0.130, 0.232):
        b.tube([(0, y + 0.095, z + dz), (0, y + 0.128, z + dz), (0, y + 0.129, z + dz), (0, y + 0.265, z + dz), (0, y + 0.266, z + dz), (0, y + 0.315, z + dz)],
               [0.030, 0.030, 0.018, 0.018, 0.024, 0.024], 7, "steel", cap=True)
    for name, (sx, sy) in WHEELS.items():
        b.bone = f"wheel_{name}"
        with b.at(loc=(WHEEL_X * sx, AXLE_Y * sy, WHEEL_R), rot=(0, 90 * sx, 0)):
            wheel(b)


JOINTS = {"body": (None, (0, 0, 0.27)), "gun": ("body", GUN),
          **{f"wheel_{n}": (None, (WHEEL_X * x, AXLE_Y * y, WHEEL_R)) for n, (x, y) in WHEELS.items()}}


def idle(t):
    hum = math.sin(math.tau * 6 * t)
    return {"body": ((0, 0, 0.0025 * hum), (0, 0.35 * math.sin(math.tau * 5 * t), 0))}


def move(t):
    a = math.tau * t
    pose = {"body": ((0, 0, 0.012 * math.sin(2 * a)), (1.3 * math.sin(3 * a), 1.0 * math.sin(2 * a + 1), 0)),
            "gun": ((0, 0, 0), (0.8 * math.sin(4 * a), 0, 0))}
    for i, n in enumerate(WHEELS):
        pose[f"wheel_{n}"] = ((0, 0, 0.010 * max(0, math.sin(2 * a + 1.7 * i))), (-360 * 3 * t, 0, 0))
    return pose


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 8)
    return {"body": ((0, -0.012 * kick, 0), (1.8 * kick, 0, 0)), "gun": ((0, -0.05 * kick, 0), (2 * kick, 0, 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.9, move), "fire": (0.35, fire)}


def paint(t, variant):
    from nod_tick_tank import sign
    from paint_lib import armour, line, metal, mix, noise, rgb, step, team_paint

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T

    def darken(sel, mask, amount=0.65, depth=0.003):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    armour(t, t["hull"], rgb(78, 78, 83))
    s = t["hull"]
    # Brushed steel under thin paint.
    t.col[s] *= (0.80 + 0.40 * noise(p[s], (70, 7, 70), 3, 54))[:, None]
    t.metal[s] = np.maximum(t.metal[s], 0.3)
    darken(s, np.maximum.reduce([line(y[s] - v, 9, 0.010) for v in (0.70,)]))
    s = t["hull"] & (n[:, 2] > 0.4) & (np.abs(x) < 0.10) & (y > 0.62) & (y < 0.67)
    darken(s, line(y[s], 0.018, 0.009), 0.8)
    # Emblem on the flank behind the seat, in the owner's colour.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.6) & (z > 0.32) & (y < 0.0) & (y > -0.40)
    sign(t, s, np.sign(x[s]) * (y[s] + 0.215), z[s] - 0.450, 0.205)
    # Canopy: smoked glass in a frame of the owner's colour.
    s = t["glass"]
    u, v, w = x[s], y[s], z[s]
    glass = mix(rgb(12, 15, 19), rgb(42, 54, 64), step(0.42, 0.70, w)) * (0.85 + 0.3 * noise(p[s], 24, 2, 51))[:, None]
    t.col[s], t.rough[s], t.metal[s] = glass, 0.12, 0.0
    lower = np.interp(v, (-0.17, 0.16, 0.60), (0.455, 0.445, 0.405))
    upper = np.interp(v, (-0.30, -0.15, 0.16, 0.60), (0.655, 0.672, 0.600, 0.418))
    side = np.abs(n[s, 0]) > 0.55
    frame = np.where(side, np.maximum(step(0.018, 0.009, np.abs(w - lower)), step(0.016, 0.008, upper - w)),
                     step(0.014, 0.007, np.interp(v, (-0.30, 0.16, 0.60), (0.135, 0.130, 0.150)) - np.abs(u)))
    frame = np.maximum.reduce([frame, step(0.026, 0.014, np.abs(v - 0.585)) * ~side])
    # Dark hoops over the canopy.
    hoop = np.maximum.reduce([line(v - c, 9, 0.026) for c in (-0.15, 0.16)] + [step(0.030, 0.018, np.abs(v + 0.28))]) * (1 - frame) * (w > lower)
    t.col[s], t.rough[s] = mix(t.col[s], rgb(44, 44, 48), hoop), mix(t.rough[s], 0.6, hoop)
    t.h[s] += 0.003 * hoop
    paintwork = np.zeros(len(p), bool)
    paintwork[np.flatnonzero(s)[frame > 0.5]] = True
    team_paint(t, paintwork, 0.80, 0.70)
    below = np.zeros(len(p), bool)
    below[np.flatnonzero(s)[side & (w < lower - 0.012)]] = True
    armour(t, below, rgb(86, 86, 90))
    t.h[s] += 0.004 * frame
    team_paint(t, t["team"], 0.86, 0.66)
    s = t["team"] & (np.abs(x) < 0.13) & (n[:, 1] < -0.7) & (y < -0.80)
    darken(s, line(x[s], 0.045, 0.016), 0.8, 0.005)
    metal(t, t["steel"], rgb(140, 140, 146), 1.0, 0.40, 0.75)
    metal(t, t["gun"], rgb(96, 96, 102), 1.3, 0.4, 0.7)
    s = t["gun"]
    darken(s, line(y[s], 0.055, 0.010))
    metal(t, t["dark"], rgb(44, 44, 48), 0.8, 0.6, 0.4)
    s = t["mesh"]
    t.col[s], t.rough[s], t.metal[s] = rgb(120, 120, 124), 0.5, 0.6
    rear = y[s] < -0.9
    holes = np.where(rear, line(z[s], 0.024, 0.014), np.maximum(line(x[s] + z[s], 0.022, 0.012), line(x[s] - z[s], 0.022, 0.012)))
    t.col[s] *= np.where(rear, 1 - 0.92 * holes, 0.12 + 0.8 * holes)[:, None]
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(255, 250, 232), rgb(255, 244, 210), 0.2
    s = t["tail"]
    t.col[s], t.glow[s], t.rough[s] = rgb(190, 24, 16), rgb(220, 26, 14), 0.25
    # Wheels: coordinates around the axle.
    s = t["tyre rim"]
    q = np.stack([np.abs(x[s]) - WHEEL_X, y[s] - np.sign(y[s]) * AXLE_Y, z[s] - WHEEL_R], 1)
    a, r = np.degrees(np.arctan2(q[:, 2], q[:, 1])), np.hypot(q[:, 1], q[:, 2])
    tyre = t["tyre"][s]
    rubber = mix(rgb(40, 38, 37), rgb(66, 61, 56), noise(p[s], 16, 4, 52))
    groove = line(a + np.sign(q[:, 0]) * 9 + 60 * np.abs(q[:, 0]), 18, 5.0) * step(0.222, 0.232, r)
    groove = np.maximum(groove, line(q[:, 0], 9, 0.012) * step(0.24, 0.25, r))
    ring = line(r - 0.195, 9, 0.008)
    rubber *= (1 - 0.65 * np.maximum(groove, 0.5 * ring))[:, None]
    mud = step(0.45, 0.70, noise(p[s], 8, 4, 53)) * step(0.17, 0.25, r)
    rubber = mix(rubber, rgb(112, 86, 58), 0.5 * mud)
    metal(t, t["rim"], rgb(150, 150, 156), 0.9, 0.5, 0.6)
    # Eight holes in the rim.
    hole = np.hypot(r - 0.090, ((a + 22.5) % 45 - 22.5) * np.radians(1) * 0.090) < 0.018
    steel = t.col[s] * (1 - 0.85 * hole - 0.4 * line(r - 0.125, 9, 0.010))[:, None]
    t.col[s] = np.where(tyre[:, None], rubber, steel)
    t.rough[s] = np.where(tyre, 0.92, t.rough[s])
    t.h[s] -= np.where(tyre, 0.008 * groove, 0.006 * hole)
    s = t["hull steel team"]
    dust = step(0.36, 0.08, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.35 * dust * (1 - 0.6 * t.team[s]))
