"""Nod Attack Cycle, 1.72 m long. Front is +Y.

Shapes after Westwood's render: a long bubble of glass between a steel nose and a tail fairing, the front wheel on a
short arm, the back wheel on a heavy curved one with a round pivot, a rounded launcher on each side of the tail. Size,
wheels and team areas (the launchers) after the original voxel model (BIKE, 0.059 m per voxel). No socket."""
import math

NAME = "nod_attack_cycle"
FOLDER, ART = "vehicles/nod", "vehicles/bike_art.tres"
SIZE = 1024
SHARP = 47  # keeps the bubble and the launchers round
PARTS = ["hull", "glass", "hoop", "team", "arm", "steel", "dark", "tyre", "rim", "lamp", "tail", "rocket", "mouth"]

FRONT, REAR = (0.610, 0.240, 0.105), (-0.585, 0.255, 0.130)  # axle y, radius, half width
POD_X, POD_Z = 0.335, 0.700


def arch(y, side):
    """Ring for a loft that grows towards +Y, from the points (x, z) of the right half, bottom to top."""
    return [(-x, y, z) for x, z in side] + [(x, y, z) for x, z in side[::-1]]


def wheel(b, r, w, segs):
    """Around the Z axis, round tread, outside up and down."""
    first = len(b.bm.verts)
    b.lathe((0, 0, 0), [(0.0, -w * 0.62, "rim"), (r * 0.40, -w * 0.72, "rim"), (r * 0.62, -w * 0.62, "rim"), (r * 0.66, -w * 0.88, "tyre"), (r * 0.86, -w, "tyre"),
                        (r, -w * 0.52, "tyre"), (r, w * 0.52, "tyre"), (r * 0.86, w, "tyre"), (r * 0.66, w * 0.88, "tyre"), (r * 0.62, w * 0.62, "rim"),
                        (r * 0.40, w * 0.72, "rim"), (0.0, w * 0.62, "rim")], segs)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(math.hypot(v.co.x, v.co.y) - r) < 1e-4:
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / segs)) % segs
            k = 1.0 if (i % 2 == 0) == (v.co.z > 0) else 0.972
            v.co.x, v.co.y = v.co.x * k, v.co.y * k


def shape(b, variant):
    from asset_lib import rect_y

    b.bone = "body"
    # Lower shell from the tail to the nose; the glass stands on it.
    b.loft([arch(-0.830, [(0.040, 0.600), (0.085, 0.650), (0.060, 0.735)]), arch(-0.680, [(0.080, 0.545), (0.155, 0.640), (0.105, 0.820)]),
            arch(-0.430, [(0.110, 0.500), (0.205, 0.610), (0.135, 0.865)])], "hull")
    b.loft([arch(-0.430, [(0.110, 0.440), (0.205, 0.600), (0.195, 0.640)]), arch(-0.300, [(0.120, 0.235), (0.220, 0.460), (0.205, 0.600)]),
            arch(0.050, [(0.120, 0.185), (0.225, 0.400), (0.205, 0.530)]), arch(0.300, [(0.110, 0.290), (0.205, 0.430), (0.190, 0.520)]),
            arch(0.440, [(0.100, 0.420), (0.185, 0.475), (0.170, 0.560)])], "hull")
    # Nose over the front wheel.
    b.loft([arch(0.400, [(0.120, 0.485), (0.195, 0.500), (0.170, 0.600), (0.090, 0.675)]), arch(0.560, [(0.125, 0.500), (0.172, 0.515), (0.150, 0.590), (0.085, 0.645)]),
            arch(0.760, [(0.100, 0.490), (0.130, 0.505), (0.115, 0.560), (0.065, 0.595)]), arch(0.865, [(0.050, 0.500), (0.070, 0.510), (0.060, 0.535), (0.035, 0.550)])], "hull")
    # Bubble: metal hoop two thirds back.
    b.loft([arch(-0.460, [(0.190, 0.600), (0.165, 0.750), (0.100, 0.848)]), arch(-0.215, [(0.206, 0.560), (0.186, 0.735), (0.110, 0.850)]),
            arch(0.050, [(0.206, 0.520), (0.180, 0.700), (0.105, 0.805)]), arch(0.270, [(0.195, 0.505), (0.162, 0.640), (0.095, 0.733)]),
            arch(0.455, [(0.175, 0.545), (0.140, 0.605), (0.080, 0.655)])], "glass", floor=False)
    b.loft([arch(-0.245, [(0.214, 0.560), (0.196, 0.740), (0.115, 0.862)]), arch(-0.195, [(0.214, 0.553), (0.194, 0.735), (0.114, 0.860)])], "hoop")
    # Engine under the shell.
    b.loft([rect_y(0, -0.300, 0.290, 0.095, 0.100, 0.03), rect_y(0, -0.240, 0.265, 0.135, 0.140, 0.04), rect_y(0, 0.180, 0.250, 0.135, 0.130, 0.04),
            rect_y(0, 0.300, 0.290, 0.090, 0.080, 0.03)], "dark")
    b.box((0, -0.836, 0.665), (0.070, 0.022, 0.050), "tail", floor=True)
    b.tube([(0, -0.74, 0.76), (0, -0.76, 0.84), (0, -0.90, 1.16)], [0.018, 0.009, 0.005], 4, "dark", cap=True)
    fy, fr, _ = FRONT
    ry, rr, _ = REAR
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Headlamp in the flank of the nose.
            b.tube([(0.088, 0.640, 0.585), (0.088, 0.765, 0.578), (0.088, 0.800, 0.576)], [0.030, 0.042, 0.043], 8, "hull", cap=True)
            b.tube([(0.088, 0.797, 0.576), (0.088, 0.812, 0.576)], [0.036, 0.030], 8, "lamp", cap=True)
            # Front arm: from the shell down to the axle.
            b.slab([(fy - 0.055, fr - 0.045), (fy, fr - 0.068), (fy + 0.055, fr - 0.040), (fy + 0.068, fr + 0.015), (fy + 0.035, fr + 0.062),
                    (0.415, 0.475), (0.300, 0.480), (0.285, 0.410)], "x", 0.118, 0.158, "arm")
            with b.at(loc=(0.158, fy, fr), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.050, 0.0, "steel"), (0.044, 0.014, "steel"), (0.0, 0.014, "steel")], 10)
            # Back arm in two parts: from the axle down to the bend, and on to the big pivot.
            b.slab([(ry - 0.072, rr + 0.010), (ry - 0.045, rr - 0.058), (ry + 0.015, rr - 0.075), (-0.270, 0.128), (-0.270, 0.245), (ry + 0.110, rr + 0.045),
                    (ry + 0.060, rr + 0.088), (ry - 0.030, rr + 0.078)], "x", 0.158, 0.212, "arm")
            b.slab([(-0.270, 0.128), (0.000, 0.140), (0.060, 0.170), (0.060, 0.300), (-0.040, 0.290), (-0.270, 0.245)], "x", 0.158, 0.212, "arm")
            with b.at(loc=(0.150, 0.045, 0.240), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.050, 0.0, "arm"), (0.108, 0.0, "arm"), (0.108, 0.066, "arm"), (0.096, 0.076, "arm"), (0.058, 0.076, "steel"), (0.050, 0.092, "steel"), (0.0, 0.092, "steel")], 14)
            with b.at(loc=(0.212, ry, rr), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.046, 0.0, "steel"), (0.040, 0.012, "steel"), (0.0, 0.012, "steel")], 8)
            # Launcher: rounded shell, steel mouth with two rockets behind a cut-back edge, carried by a short pylon.
            def pod(y, hx, hz, lean=0.0):
                ring = rect_y(POD_X, y, POD_Z, hx, hz, min(hx, hz) * 0.55)
                return [(x, y + lean * (z - POD_Z), z) for x, y, z in ring]

            b.loft([pod(-0.870, 0.050, 0.065), pod(-0.835, 0.088, 0.105), pod(-0.740, 0.106, 0.124), pod(-0.420, 0.108, 0.126, -0.25)], "team", cap=False)
            b.loft([pod(-0.420, 0.108, 0.126, -0.25), pod(-0.375, 0.112, 0.130, -0.25), pod(-0.372, 0.086, 0.104, -0.25)], "steel", floor=False, cap=False)
            b.loft([pod(-0.372, 0.086, 0.104, -0.25), pod(-0.440, 0.082, 0.100, -0.25)], "mouth", floor=False)
            for dz in (-0.048, 0.048):
                b.tube([(POD_X, -0.445 - 0.25 * dz, POD_Z + dz), (POD_X, -0.395 - 0.25 * dz, POD_Z + dz), (POD_X, -0.335 - 0.25 * dz, POD_Z + dz)], [0.036, 0.036, 0.004], 7, "rocket", cap=True)
            b.prism([(0.130, -0.72, 0.590), (0.300, -0.70, 0.600), (0.300, -0.48, 0.600), (0.130, -0.46, 0.590)],
                    [(0.110, -0.71, 0.690), (0.300, -0.69, 0.690), (0.300, -0.49, 0.690), (0.110, -0.47, 0.690)], "dark", floor=True)
    for name, (y, r, w) in (("front", FRONT), ("rear", REAR)):
        b.bone = f"wheel_{name}"
        with b.at(loc=(0, y, r), rot=(0, 90, 0)):
            wheel(b, r, w, 20)


JOINTS = {"root": (None, (0, 0, 0)), "body": ("root", (0, -0.1, 0.30)),
          "wheel_front": ("root", (0, FRONT[0], FRONT[1])), "wheel_rear": ("root", (0, REAR[0], REAR[1]))}


def idle(t):
    return {"body": ((0, 0, 0.0025 * math.sin(math.tau * 8 * t)), (0, 0.25 * math.sin(math.tau * 5 * t), 0)), "root": ((0, 0, 0), (0, 0.8 * math.sin(math.tau * t), 0))}


def move(t):
    # Eight turns in 1.7 s are 7.2 metres per second; the bike sways from side to side meanwhile.
    a = math.tau * t
    return {"root": ((0, 0, 0), (0, 5.0 * math.sin(a), 1.2 * math.cos(a))), "body": ((0, 0, 0.008 * math.sin(4 * a)), (0.9 * math.sin(6 * a), 0, 0)),
            "wheel_front": ((0, 0, 0.005 * max(0, math.sin(6 * a))), (-360 * 8 * t, 0, 0)), "wheel_rear": ((0, 0, 0), (-360 * 8 * t, 0, 0))}


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 8)
    return {"body": ((0, -0.030 * kick, -0.008 * kick), (3.5 * kick, 0, 0))}


CLIPS = {"idle": (2.4, idle), "move": (1.7, move), "fire": (0.4, fire)}


def paint(t, variant):
    import numpy as np
    from nod_tick_tank import sign
    from paint_lib import armour, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)

    def darken(sel, mask, amount=0.65, depth=0.003):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    armour(t, t["hull"], rgb(112, 112, 118), 1.0, 0.6)
    t.metal[t["hull"]] = np.maximum(t.metal[t["hull"]], 0.35)
    metal(t, t["hoop"], rgb(74, 74, 80), 1.0, 0.45, 0.6)
    metal(t, t["arm"], rgb(126, 126, 133), 1.1, 0.40, 0.7)
    metal(t, t["steel"], rgb(152, 152, 160), 1.0, 0.38, 0.75)
    metal(t, t["dark"], rgb(46, 46, 50), 0.8, 0.6, 0.4)
    metal(t, t["rocket"], rgb(176, 176, 180), 0.6, 0.45, 0.3)
    team_paint(t, t["team"], 0.80, 0.68)
    s = t["mouth"]
    t.col[s], t.rough[s] = rgb(24, 24, 27), 0.8
    # Bubble: dark green-blue glass, a dark sill, one long reflection along the shoulder.
    s = t["glass"]
    top = np.interp(y[s], (-0.46, -0.215, 0.05, 0.27, 0.455), (0.848, 0.850, 0.805, 0.733, 0.655))
    sill = np.interp(y[s], (-0.46, -0.215, 0.05, 0.27, 0.455), (0.640, 0.600, 0.560, 0.545, 0.575))
    up = np.clip((z[s] - sill) / (top - sill), 0, 1)
    c = mix(rgb(12, 20, 22), rgb(46, 72, 74), up) * (0.88 + 0.24 * noise(p[s], 14, 3, 51))[:, None]
    shine = step(0.10, 0.03, np.abs(up - 0.62)) * step(-0.17, -0.12, y[s]) * step(0.38, 0.25, y[s])
    c = mix(c, rgb(110, 142, 144), 0.45 * shine)
    t.col[s], t.rough[s], t.metal[s] = c, 0.10, 0.0
    edge = np.maximum(step(0.003, -0.006, z[s] - sill), step(0.425, 0.435, y[s]))
    t.col[s], t.rough[s] = mix(t.col[s], rgb(48, 48, 52), edge), mix(t.rough[s], 0.6, edge)
    # Rivets on the hoop.
    s = t["hoop"]
    dots = step(0.007, 0.004, np.hypot((x[s] / 0.036 % 1 - 0.5) * 0.036, y[s] + 0.22)) * (n[s, 2] > 0.7)
    t.col[s] = mix(t.col[s], rgb(170, 170, 176), dots)
    # Shell: joints of the nose, cooling slits low on the flank, a hatch on the tail.
    s = t["hull"] & (y > 0.38)
    darken(s, np.maximum(line(y[s] - 0.470, 9, 0.009), line(ax[s], 9, 0.008) * (n[s, 2] > 0.6) * (y[s] > 0.48)), 0.7)
    # Small amber lamp low on each side of the nose.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.35) & (y > 0.70)
    d = np.maximum(np.abs(y[s] - 0.785 + 0.5 * (z[s] - 0.52)) - 0.038, np.abs(z[s] - 0.519) - 0.011)
    amber = step(0.002, -0.002, d)
    t.col[s] = mix(t.col[s] * (1 - 0.7 * step(0.008, 0.003, d))[:, None], rgb(250, 190, 70), amber)
    t.glow[s] = rgb(150, 96, 20) * amber[:, None]
    s = t["hull"] & (np.abs(n[:, 0]) > 0.4) & (y > 0.12) & (y < 0.37) & (z < 0.47) & (z > 0.30)
    darken(s, line(z[s] + 0.35 * y[s], 0.036, 0.013), 0.8, 0.005)
    s = t["hull"] & (y < -0.43)
    darken(s, line(y[s] + 0.640, 9, 0.009), 0.7)
    s = t["hull"] & (y < 0.05) & (y > -0.44) & (np.abs(n[:, 0]) > 0.5) & (z > 0.33)
    darken(s, line(z[s] + 0.22 * y[s] - 0.475, 9, 0.009), 0.7)
    # Arms: a long groove as in the render.
    s = t["arm"] & (ax > 0.205) & (y < 0.0)
    mid = np.interp(y[s], (-0.585, -0.42, -0.27, -0.05), (0.262, 0.215, 0.186, 0.205))
    groove = step(0.020, 0.014, np.abs(z[s] - mid)) * step(-0.52, -0.505, y[s]) * step(-0.065, -0.08, y[s])
    darken(s, groove, 0.45, 0.008)
    s = t["arm"] & (y > 0.28)
    u = (y[s] - 0.35) * 0.76 + (z[s] - 0.445) * -0.65
    v = (y[s] - 0.35) * 0.65 + (z[s] - 0.445) * 0.76
    darken(s, step(0.014, 0.009, np.abs(v)) * step(0.0, 0.01, u) * step(0.23, 0.22, u) * (ax[s] > 0.15), 0.5, 0.006)
    # Launchers: seam behind the mouth, the sign on the outside.
    s = t["team"]
    lean = y[s] + 0.25 * (z[s] - POD_Z)
    darken(s, np.maximum(line(lean + 0.455, 9, 0.008), line(y[s] + 0.755, 9, 0.008)), 0.6)
    outside = (n[s, 0] * np.sign(x[s]) > 0.30) * (ax[s] > POD_X)
    sign(t, s, np.sign(x[s]) * (y[s] + 0.605), z[s] - POD_Z - 0.020, 0.215, outside)
    # Rockets: dark ring under the tip.
    s = t["rocket"]
    darken(s, line(y[s] + 0.392 + 0.25 * (z[s] - POD_Z), 9, 0.012), 0.8, 0)
    # Wheels, around their axles.
    s = t["tyre rim"]
    t.ao[s] = np.maximum(t.ao[s], 0.75)  # they turn, so no side of them stays in the shade
    back = y[s] < 0
    ay, r0, w0 = (np.where(back, REAR[i], FRONT[i]) for i in range(3))
    a, r = np.degrees(np.arctan2(z[s] - r0, y[s] - ay)), np.hypot(y[s] - ay, z[s] - r0) / r0
    tyre = t["tyre"][s]
    rubber = mix(rgb(38, 37, 36), rgb(64, 60, 56), noise(p[s], 16, 4, 52))
    tread = step(0.88, 0.93, r)
    groove = np.maximum(line(a + np.sign(x[s]) * 9 + 130 * ax[s], 18, 5.0) * tread, line(ax[s], 9, 0.014) * tread)
    rubber *= (1 - 0.65 * np.maximum(groove, 0.6 * line(r - 0.80, 9, 0.030)))[:, None]
    mud = step(0.48, 0.70, noise(p[s], 8, 4, 53)) * step(0.70, 1.0, r)
    rubber = mix(rubber, rgb(112, 86, 58), 0.45 * mud)
    metal(t, t["rim"], rgb(140, 140, 147), 0.8, 0.42, 0.7)
    steel = t.col[s] * (1 - 0.55 * line(r - 0.50, 9, 0.045))[:, None]
    t.col[s] = np.where(tyre[:, None], rubber, steel)
    t.rough[s] = np.where(tyre, 0.92, t.rough[s])
    t.h[s] -= np.where(tyre, 0.007 * groove, 0)
    for name, colour, glow in (("lamp", (255, 250, 232), (255, 244, 210)), ("tail", (190, 24, 16), (220, 26, 14))):
        s = t[name]
        t.col[s], t.glow[s], t.rough[s] = rgb(*colour), rgb(*glow), 0.22
    s = t["hull arm dark steel"]
    dust = step(0.36, 0.10, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.38 * dust)
