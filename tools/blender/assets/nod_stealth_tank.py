"""Nod Stealth Tank, 2.07 m long and as wide. Front is +Y.

Shapes after Westwood's render: a low cab with a big slanted window in a thick frame, four launching tubes in the front
of the roof, and four limbs that meet at toothed joints beside the body, each with a rounded hood over a broad roller.
Size, plan and team areas after the original voxel model (STNK, 0.059 m per voxel). No separate turret in the original."""
import math

NAME = "nod_stealth_tank"
FOLDER, ART = "vehicles/nod", "vehicles/nod_stealth_tank_art.tres"
SIZE = 1024
SHARP = 47  # keeps the eight-sided limbs and hoods round
PARTS = ["hull", "roof", "glass", "frame", "team", "steel", "dark", "roller", "cyan", "lamp", "tail", "tube"]

ROLL_R, ROLL_X, ROLL_Y, ROLL_W = 0.170, 0.765, 0.765, 0.205
JOINT = (0.52, 0.10, 0.345)
# name: (left side, back end). The back right limb is the front left one turned round, and so on.
LIMBS = {"fr": (False, 0), "fl": (True, 0), "rl": (False, 180), "rr": (True, 180)}
CUT = 16


def sides(name):
    mirror, turn = LIMBS[name]
    s = 1 if turn == 0 else -1
    return s * (-1 if mirror else 1), s


def arch(y, side):
    """Ring for a loft that grows towards +Y, from the points (x, z) of the right half, bottom to top."""
    return [(-x, y, z) for x, z in side] + [(x, y, z) for x, z in side[::-1]]


def limb(b, name, turn):
    """Front right one."""
    from asset_lib import rect_y

    # Hood: rounded towards the front, ends drawn in.
    outline = [(0.505, 0.195), (1.020, 0.195), (1.035, 0.270), (1.005, 0.350), (0.930, 0.410), (0.800, 0.438), (0.640, 0.430), (0.510, 0.375)]

    def ring(x, k):
        return [(x, 0.77 + (y - 0.77) * k, 0.31 + (z - 0.31) * k if z > 0.2 else z) for y, z in outline]

    b.loft([ring(0.500, 0.86), ring(0.535, 1.0), ring(0.985, 1.0), ring(1.020, 0.90)], "hull")
    # Raised cover on its top.
    small = turn != 0
    x0, x1 = (0.66, 0.93) if small else (0.57, 0.945)
    b.loft([[(x1, y, z), (x0, y, z), (x0 + 0.012, y, z + 0.034), (x1 - 0.012, y, z + 0.034)] for y, z in
            ((0.655, 0.418), (0.800, 0.425), (0.880 if small else 0.905, 0.408))], "team")
    # Lamp in the hub at the outer end.
    with b.at(loc=(1.014, 0.765, 0.300), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.094, -0.01, "steel"), (0.094, 0.016, "steel"), (0.076, 0.020, "cyan"), (0.046, 0.038, "cyan"), (0.0, 0.043, "cyan")], 12)
    # Arm from the hood to the joint, thicker there.
    b.loft([rect_y(0.500, -0.005, 0.345, 0.070, 0.080, 0.035), rect_y(0.505, 0.035, 0.345, 0.110, 0.120, 0.050), rect_y(0.515, 0.170, 0.355, 0.118, 0.130, 0.055),
            rect_y(0.565, 0.380, 0.365, 0.122, 0.112, 0.050), rect_y(0.650, 0.590, 0.350, 0.130, 0.085, 0.040)], "hull")
    with b.at(loc=(0.612, 0.105, 0.345), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.050, -0.004, "dark"), (0.098, 0.0, "steel"), (0.098, 0.034, "steel"), (0.066, 0.040, "dark"), (0.058, 0.012, "dark"), (0.0, 0.012, "dark")], 12)
    b.bone = f"roller_{name}"
    first = len(b.bm.verts)
    with b.at(loc=(ROLL_X, ROLL_Y, ROLL_R), rot=(0, 90, 0)):
        r, w = ROLL_R, ROLL_W
        b.lathe((0, 0, 0), [(0.0, -w * 0.94, "dark"), (r * 0.62, -w * 0.94, "roller"), (r * 0.92, -w, "roller"), (r, -w * 0.93, "roller"), (r, w * 0.93, "roller"),
                            (r * 0.92, w, "roller"), (r * 0.62, w * 0.94, "dark"), (0.0, w * 0.94, "dark")], CUT)
        # Every other edge stands out: bars across the roller.
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[first:]:
            if abs(math.hypot(v.co.x, v.co.y) - r) < 1e-4:
                i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / CUT)) % CUT
                k = 1.0 if i % 2 == 0 else 0.955
                v.co.x, v.co.y = v.co.x * k, v.co.y * k


def shape(b, variant):
    from asset_lib import rect_y

    b.bone = "hull"
    b.loft([arch(-0.830, [(0.19, 0.25), (0.240, 0.36), (0.165, 0.455)]), arch(-0.700, [(0.25, 0.19), (0.310, 0.36), (0.225, 0.525)]),
            arch(-0.350, [(0.27, 0.17), (0.335, 0.37), (0.255, 0.580)]), arch(0.250, [(0.27, 0.17), (0.335, 0.37), (0.262, 0.572)]),
            arch(0.530, [(0.27, 0.19), (0.320, 0.35), (0.262, 0.525)])], "hull")
    # Window: a wedge of glass in a frame, over a lip.
    b.loft([arch(0.515, [(0.245, 0.27), (0.235, 0.512)]), arch(0.570, [(0.240, 0.27), (0.228, 0.490)]), arch(0.755, [(0.212, 0.27), (0.205, 0.296)])], "glass", floor=False)
    b.loft([rect_y(0, 0.480, 0.235, 0.292, 0.052, 0.025), rect_y(0, 0.700, 0.235, 0.268, 0.052, 0.025), rect_y(0, 0.800, 0.242, 0.215, 0.038, 0.020)], "frame")
    b.beam((-0.265, 0.548, 0.520), (0.265, 0.548, 0.520), 0.075, 0.046, "frame")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.beam((0.222, 0.768, 0.275), (0.247, 0.545, 0.515), 0.048, 0.050, "frame")
            # Band of the owner's colour over the shoulder, from beside the window to the back.
            def cut(y, ox, oz, ix, iz):
                return [(ox, y, oz), (ix, y, iz), (ix + 0.018, y, iz + 0.020), (ox + 0.022, y, oz + 0.014)]

            b.loft([cut(-0.560, 0.312, 0.390, 0.278, 0.455), cut(-0.370, 0.300, 0.468, 0.256, 0.578), cut(0.240, 0.300, 0.462, 0.262, 0.570),
                    cut(0.545, 0.322, 0.330, 0.292, 0.430)], "team")
            # Trunnion between the body and the limbs.
            b.prism([(0.26, -0.30, 0.20), (0.44, -0.20, 0.23), (0.44, 0.20, 0.23), (0.26, 0.30, 0.20)],
                    [(0.26, -0.27, 0.41), (0.44, -0.17, 0.41), (0.44, 0.17, 0.41), (0.26, 0.27, 0.41)], "dark", floor=True)
            # Hatch with two windows under the band.
            b.prism([(0.300, -0.27, 0.35), (0.365, -0.27, 0.35), (0.365, 0.17, 0.35), (0.300, 0.17, 0.35)],
                    [(0.270, -0.25, 0.480), (0.326, -0.25, 0.465), (0.326, 0.15, 0.465), (0.270, 0.15, 0.480)], "steel")
            b.box((0.165, 0.800, 0.245), (0.072, 0.026, 0.034), "lamp", floor=True)
            b.box((0.150, -0.838, 0.375), (0.075, 0.024, 0.032), "tail", floor=True)
    # Roof block, four tubes in its front slope, two covers behind them.
    b.loft([arch(-0.690, [(0.175, 0.470), (0.150, 0.520)]), arch(-0.480, [(0.215, 0.540), (0.180, 0.632)]), arch(0.115, [(0.224, 0.550), (0.200, 0.668)]),
            arch(0.340, [(0.224, 0.535), (0.215, 0.553)])], "roof", floor=False)
    tilt = math.degrees(math.atan2(0.668 - 0.553, 0.340 - 0.115))
    for x in (-0.156, -0.052, 0.052, 0.156):
        with b.at(loc=(x * 0.97, 0.212, 0.615), rot=(-tilt, 0, 0)):
            b.lathe((0, 0, 0), [(0.053, -0.01, "tube"), (0.050, 0.026, "tube"), (0.041, 0.026, "dark"), (0.038, 0.008, "dark"), (0.0, 0.008, "dark")], 10)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.prism([(0.034, -0.42, 0.632), (0.176, -0.42, 0.625), (0.178, 0.075, 0.652), (0.034, 0.075, 0.657)],
                    [(0.042, -0.40, 0.655), (0.166, -0.40, 0.655), (0.168, 0.060, 0.685), (0.042, 0.060, 0.685)], "team")
    # Engine at the back: grille and two pipes.
    b.box((0, -0.836, 0.320), (0.17, 0.028, 0.11), "dark", floor=True)
    for x, y, top in ((0.105, -0.50, 0.98), (0.140, -0.56, 0.86)):
        b.tube([(x, y, 0.60), (x, y, 0.66), (x, y - 0.010, top)], [0.013, 0.007, 0.004], 4, "dark", cap=True)
    for name, (mirror, turn) in LIMBS.items():
        b.bone = f"limb_{name}"
        with b.at(rot=(0, 0, turn), mirror=mirror):
            limb(b, name, turn)


JOINTS = {"hull": (None, (0, 0, 0.35))}
for _n in LIMBS:
    _x, _y = sides(_n)
    JOINTS[f"limb_{_n}"] = (None, (JOINT[0] * _x, JOINT[1] * _y, JOINT[2]))
    JOINTS[f"roller_{_n}"] = (f"limb_{_n}", (ROLL_X * _x, ROLL_Y * _y, ROLL_R))


def idle(t):
    return {"hull": ((0, 0, 0.004 * math.sin(math.tau * t)), (0.25 * math.sin(math.tau * t + 1), 0, 0))}


def move(t):
    # Four turns of the rollers in 0.9 s are 4.8 metres per second.
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.010 * math.sin(2 * a)), (0.9 * math.sin(2 * a + 1), 0.8 * math.sin(a), 0))}
    for i, n in enumerate(LIMBS):
        lift = 1.5 * max(0.0, math.sin(2 * a + 1.8 * i)) ** 2
        pose[f"limb_{n}"] = ((0, 0, 0), (lift * sides(n)[1], 0, 0))
        pose[f"roller_{n}"] = ((0, 0, 0), (-360 * 4 * t, 0, 0))
    return pose


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 8)
    return {"hull": ((0, -0.025 * kick, -0.010 * kick), (3.0 * kick, 0, 0))}


CLIPS = {"idle": (2.4, idle), "move": (0.9, move), "fire": (0.45, fire)}


def paint(t, variant):
    import numpy as np
    from nod_tick_tank import sign
    from paint_lib import armour, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    ax, ay = np.abs(x), np.abs(y)

    def darken(sel, mask, amount=0.65, depth=0.003):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    armour(t, t["hull"], rgb(80, 80, 86), 1.0, 0.7)
    armour(t, t["roof"], rgb(72, 72, 78), 1.0, 0.5)
    armour(t, t["frame"], rgb(88, 88, 94), 1.0, 0.4)
    team_paint(t, t["team"], 0.80, 0.68)
    metal(t, t["steel"], rgb(136, 136, 144), 1.0, 0.42, 0.7)
    metal(t, t["dark"], rgb(40, 40, 44), 0.7, 0.6, 0.4)
    metal(t, t["tube"], rgb(98, 98, 104), 1.0, 0.45, 0.6)
    # Window: dark teal, lighter towards the top, one broad reflection.
    s = t["glass"]
    c = mix(rgb(14, 24, 27), rgb(44, 74, 78), step(0.27, 0.52, z[s]))
    shine = step(0.035, 0.015, np.abs(x[s] + 0.55 * (z[s] - 0.40) - 0.06)) + 0.6 * step(0.012, 0.004, np.abs(x[s] + 0.55 * (z[s] - 0.40) - 0.115))
    c = mix(c, rgb(92, 126, 130), 0.45 * shine)
    t.col[s], t.rough[s], t.metal[s] = c * (0.9 + 0.2 * noise(p[s], 20, 2, 51))[:, None], 0.10, 0.0
    # Hoods: broad ribs over the curved front, a seam where the arm starts, a rolled lower edge.
    s = t["hull"] & (ax > 0.50) & (ay > 0.60)
    front = step(0.86, 0.90, ay[s]) * (np.abs(n[s, 0]) < 0.6)
    rib = step(0.020, 0.026, np.abs((ax[s] / 0.115) % 1 - 0.5) * 0.115)
    t.col[s] *= (1 + 0.30 * front * (rib - 0.5))[:, None]
    t.h[s] += 0.004 * front * rib
    darken(s, np.maximum(line(ay[s] - 0.885, 9, 0.010) * (z[s] > 0.30), line(z[s] - 0.222, 9, 0.008)), 0.7)
    darken(s, (n[s, 2] < -0.7) * 1.0, 0.75, 0)
    # Arms: one curved seam and a cover.
    s = t["hull"] & (ax > 0.36) & (ay < 0.62)
    darken(s, np.maximum(line(ay[s] - 0.265 - 0.6 * np.abs(ax[s] - 0.54), 9, 0.010), line(ay[s] - 0.485, 9, 0.010)), 0.75)
    # Body: access hatches under the band, the sign on the slope at the back.
    s = t["hull"] & (ax < 0.36) & (np.abs(n[:, 0]) > 0.5) & (z > 0.36)
    darken(s, line(y[s] - 0.31, 9, 0.010), 0.7)
    s = t["roof"] & (y < -0.44) & (n[:, 2] > 0.5)
    sign(t, s, x[s], (y[s] + 0.585) / 0.882, 0.245)
    s = t["roof"]
    darken(s, line(y[s] + 0.455, 9, 0.010), 0.7)
    darken(s, line(y[s], 0.034, 0.014) * (ax[s] < 0.026) * (y[s] < 0.10) * (y[s] > -0.40) * (n[s, 2] > 0.7), 0.7, 0.004)
    darken(s, (ax[s] < 0.10) * (y[s] > 0.115) * 1.0, 0.30, 0)
    # Covers in the owner's colour: a closed outline and bolts.
    s = t["team"] & (n[:, 2] > 0.6)
    hood = ax[s] > 0.5
    rear = y[s] < 0
    cx = np.where(hood, np.where(rear, 0.795, 0.7575), 0.105)
    hx = np.where(hood, np.where(rear, 0.105, 0.158), 0.046)
    cy = np.where(hood, np.where(rear, 0.767, 0.780), 0.170)
    hy = np.where(hood, np.where(rear, 0.082, 0.095), 0.203)
    v = np.where(hood, ay[s], -y[s])
    d = np.maximum(np.abs(ax[s] - cx) - hx, np.abs(v - cy) - hy)
    band = (ax[s] > 0.25) & ~hood
    darken(s, step(0.007, 0.003, np.abs(d)) * ~band, 0.6)
    # Rollers: rubber between bright bars.
    s = t["roller"]
    t.ao[s] = np.maximum(t.ao[s], 0.70)  # they turn, so no side of them stays in the shade
    cy, sx = np.sign(y[s]) * ROLL_Y, np.abs(ax[s] - ROLL_X)
    r = np.hypot(y[s] - cy, z[s] - ROLL_R)
    a = np.degrees(np.arctan2(z[s] - ROLL_R, y[s] - cy))
    rubber = mix(rgb(42, 40, 39), rgb(70, 65, 60), noise(p[s], 16, 4, 52))
    bar = line(a - 135, 45, 13) * step(0.145, 0.155, r)
    t.col[s] = mix(rubber * 0.8, rgb(134, 130, 126), bar)
    t.rough[s], t.metal[s] = 0.85 - 0.35 * bar, 0.5 * bar
    t.h[s] += 0.006 * bar
    darken(s, line(sx - 0.10, 9, 0.012) * step(0.15, 0.16, r), 0.7, 0.006)
    t.col[s] = mix(t.col[s], rgb(108, 86, 60), 0.45 * step(0.45, 0.70, noise(p[s], 8, 4, 53)))
    # Joints: teeth around the dark hole.
    s = t["steel"] & (ay < 0.25) & (ax > 0.55)
    a = np.degrees(np.arctan2(z[s] - JOINT[2], ay[s] - 0.105))
    darken(s, line(a, 30, 12) * (np.hypot(z[s] - JOINT[2], ay[s] - 0.105) < 0.080), 0.8, 0.005)
    # Hatch: a small and a big window.
    s = t["steel"] & (ax < 0.40) & (n[:, 0] * x > 0)
    t.col[s] *= 0.78
    for c, h in ((-0.13, 0.085), (0.085, 0.040)):
        d = np.maximum(np.abs(y[s] - c) - h, np.abs(z[s] - 0.408) - 0.030)
        darken(s, step(0.004, -0.002, d), 0.85, 0.005)
    for name, colour, glow in (("cyan", (120, 236, 236), (40, 160, 168)), ("lamp", (255, 250, 232), (255, 244, 210)), ("tail", (190, 24, 16), (220, 26, 14))):
        s = t[name]
        t.col[s], t.glow[s], t.rough[s] = rgb(*colour), rgb(*glow), 0.22
    s = t["dark"] & (y < -0.83)
    t.col[s] = rgb(104, 104, 110) * (1 - 0.88 * line(z[s], 0.024, 0.013))[:, None]
    s = t["hull frame team steel"]
    dust = step(0.36, 0.14, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.38 * dust * (1 - 0.6 * t.team[s]))
