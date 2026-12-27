"""Nod Subterranean APC, 2.5 m long. Front is +Y.

Size, plan, side view and team areas after the original voxel model (SAPC, 0.059 m per voxel), roundness of the hull after
the original's sidebar picture: a drill in dark and pale rings, a collar in the owner's colour with a periscope block on its
left, a beetle's back of overlapping plates with a triangle of steps running down its end, and on each side a black track
under a leaf-shaped shell with upright bars over it. No Westwood render of it was found."""
import math

NAME = "nod_subterranean_apc"
FOLDER, ART = "vehicles/nod", "vehicles/nod_subterranean_apc_art.tres"
SIZE = 1024
SHARP = 32
PARTS = ["hull", "shell", "team", "steel", "dark", "track", "well", "bar", "drill", "pale", "scute", "glass", "lamp", "tail", "belly", "back"]

DRILL = (0, 0.62, 0.430)
FLUTES = 12
# Places along the drill and the radius there.
RINGS = [(0.000, 0.300), (0.055, 0.285), (0.060, 0.240), (0.135, 0.222), (0.140, 0.262), (0.200, 0.238), (0.205, 0.194), (0.290, 0.168), (0.295, 0.202),
         (0.360, 0.176), (0.365, 0.130), (0.445, 0.104), (0.450, 0.124), (0.520, 0.090), (0.645, 0.010)]
BANDS = ["pale", "steel", "pale", "drill", "drill", "steel", "pale", "drill", "drill", "steel", "pale", "drill", "drill", "drill"]
BARS = (-0.215, -0.500, -0.785)
TRACK = [(-1.090, 0.0), (0.060, 0.0), (0.150, 0.085), (0.215, 0.250), (0.190, 0.390), (0.100, 0.440), (-1.080, 0.440), (-1.190, 0.380), (-1.215, 0.240), (-1.170, 0.085)]


def arch(y, side):
    """Ring for a loft that grows towards +Y, from the points (x, z) of the right half, bottom to top."""
    return [(-x, y, z) for x, z in side] + [(x, y, z) for x, z in side[::-1]]


def dome(y, half, low, high, square=2.8, n=6):
    """Half of a rounded section: upright at the bottom, flat on top."""
    side = [(half * 0.985, low)]
    for i in range(n):
        a = math.radians(6 + 78 * i / (n - 1))
        side.append((half * math.cos(a) ** (2 / square), low + (high - low) * (0.30 + 0.70 * math.sin(a) ** (2 / square))))
    return arch(y, side)


def drill(b):
    """Around +Y. The dark rings are toothed: every other corner stands out, and each ring is turned a little further."""
    b.bone = "drill"
    first = len(b.bm.verts)
    n = FLUTES
    with b.at(loc=DRILL, rot=(-90, 0, 0)):
        profile = [(r, h, part) for (h, r), part in zip(RINGS, BANDS + ["drill"])]
        b.lathe((0, 0, 0), profile, n)
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[first:]:
            r = math.hypot(v.co.x, v.co.y)
            if r < 0.02:
                continue
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / n)) % n
            wide = any(abs(v.co.z - h) < 1e-4 and abs(r - q) < 1e-3 and h in (0.140, 0.200, 0.295, 0.360, 0.450, 0.520) for h, q in RINGS)
            k = (1.08 if i % 2 == 0 else 0.93) if wide else 1.0
            a = math.atan2(v.co.y, v.co.x) + v.co.z * 1.5
            v.co.x, v.co.y = r * k * math.cos(a), r * k * math.sin(a)
    b.bone = "hull"


def side(b):
    """Right side: track, shell and bars."""
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    b.loft([put(TRACK, 0.215), put(TRACK, 0.490)], "track", floor=True)

    # Leaf-shaped shell over the track, in two layers, pointed at the front.
    def leaf(k, x, lift=0.0):
        cy, cz = -0.52, 0.380
        pts = [(-1.060, 0.185), (-0.050, 0.185), (0.130, 0.300), (0.175, 0.395), (0.050, 0.500), (-0.300, 0.590), (-0.800, 0.600), (-1.130, 0.520), (-1.205, 0.350)]
        return [(x - 0.30 * max(0, z - 0.40) * (1 if lift else 0.6), cy + (y - cy) * k, cz + (z - cz) * k) for y, z in pts]

    b.loft([leaf(1.0, 0.380), leaf(1.0, 0.510), leaf(0.93, 0.542, 1)], "shell", floor=False)
    b.loft([leaf(0.80, 0.530, 1), leaf(0.80, 0.558, 1), leaf(0.74, 0.570, 1)], "shell", floor=False)
    # Bars that grip the ground, over the shell and around the edge of the track.
    for y in BARS:
        w = 0.050
        line = [(0.505, 0.008), (0.575, 0.050), (0.600, 0.440), (0.545, 0.560)]
        inner = [(0.480, 0.008), (0.480, 0.050), (0.480, 0.440), (0.440, 0.530)]
        rings = [[(xo, y + w, z), (xi, y + w, zi), (xi, y - w, zi), (xo, y - w, z)] for (xo, z), (xi, zi) in zip(line, inner)]
        b.loft(rings, "bar")
    # Side of the collar: plate that reaches down between drill and track.
    b.prism([(0.260, 0.215, 0.235), (0.425, 0.215, 0.235), (0.405, 0.560, 0.270), (0.260, 0.590, 0.270)],
            [(0.260, 0.175, 0.560), (0.445, 0.175, 0.560), (0.420, 0.590, 0.560), (0.260, 0.610, 0.560)], "team", floor=True)
    b.loft([[(0.372 + h, y, 0.440 - v), (0.372 - h, y, 0.440 - v), (0.372 - h, y, 0.440 + v), (0.372 + h, y, 0.440 + v)] for y, h, v in
            ((0.560, 0.048, 0.046), (0.640, 0.044, 0.042), (0.641, 0.034, 0.032))], "steel", top="lamp", floor=False)
    # Tail light and exhaust.
    b.box((0.290, -1.262, 0.520), (0.075, 0.030, 0.040), "tail", floor=True)
    b.tube([(0.150, -1.16, 0.200), (0.150, -1.265, 0.205)], 0.040, 8, "steel", cap=True)


def shape(b, variant):
    b.bone = "hull"
    # Belly between the tracks and the seat of the drill.
    b.loft([[(0.235, y, z0), (-0.235, y, z0), (-0.235, y, 0.50), (0.235, y, 0.50)] for y, z0 in ((-1.180, 0.215), (-1.05, 0.130), (0.20, 0.130), (0.52, 0.175))],
           "belly")
    with b.at(loc=(0, 0.500, DRILL[2]), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.330, 0.0, "steel"), (0.330, 0.115, "steel"), (0.306, 0.135, "dark"), (0.0, 0.135, "dark")], 16)
    # Back in five overlapping plates, each one tucked under the one in front.
    plates = [(-1.250, 0.355, 0.625, 0.440, 0.790), (-0.930, 0.425, 0.765, 0.462, 0.862), (-0.620, 0.452, 0.838, 0.470, 0.890), (-0.330, 0.460, 0.866, 0.468, 0.890),
              (-0.060, 0.458, 0.868, 0.425, 0.815)]
    ends = [-0.895, -0.585, -0.295, -0.025, 0.215]
    square = [3.8, 3.4, 3.0, 2.8, 2.8]
    for i, ((y0, w0, h0, w1, h1), y1) in enumerate(zip(plates, ends)):
        sq = square[i]
        rings = [dome(y0, w0 - 0.028, 0.36, h0 - 0.026, sq), dome(y0 + 0.022, w0, 0.36, h0, sq), dome(y1 - 0.020, w1, 0.36, h1, sq), dome(y1, w1 - 0.022, 0.36, h1 - 0.022, sq)]
        b.loft(rings, "hull", floor=i == 0, cap=i == 4)

    def skin(i, y, a, lift):
        """Point over plate i at the angle a, on the right half."""
        y0, w0, h0, w1, h1 = plates[i]
        k = (y - y0 - 0.022) / (ends[i] - 0.020 - y0 - 0.022)
        half, high, e = w0 + (w1 - w0) * k + lift, h0 + (h1 - h0) * k + lift, 2 / square[i]
        a = math.radians(a)
        return half * math.cos(a) ** e, y, 0.36 + (high - 0.36) * (0.30 + 0.70 * math.sin(a) ** e)

    # Loose armour on the shoulders: two staggered rows of plates of different length.
    rows = [(1, 40, 66, -0.900, -0.640), (2, 42, 70, -0.590, -0.350), (3, 40, 68, -0.300, -0.085), (4, 42, 70, -0.030, 0.150),
            (0, 8, 32, -1.170, -0.960), (1, 6, 30, -0.850, -0.660), (2, 8, 34, -0.560, -0.330), (4, 10, 34, -0.010, 0.170)]
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            for i, a0, a1, y0, y1 in rows:
                def quad(d, lift, i=i, a0=a0, a1=a1, y0=y0, y1=y1):
                    da = d * 90
                    return [skin(i, y0 + d, a0 + da, lift), skin(i, y1 - d, a0 + da, lift), skin(i, y1 - d, a1 - da, lift), skin(i, y0 + d, a1 - da, lift)]

                b.prism(quad(0.0, -0.014), quad(0.014, 0.024), "scute")
    # Flat back wall with the ramp.
    b.prism([(-0.335, -1.262, 0.270), (0.335, -1.262, 0.270), (0.335, -1.15, 0.270), (-0.335, -1.15, 0.270)],
            [(-0.335, -1.275, 0.560), (0.335, -1.275, 0.560), (0.335, -1.15, 0.560), (-0.335, -1.15, 0.560)], "back", floor=True)
    # Steps in the owner's colour: a triangle, narrow in front, wide at the back.
    steps = 7

    def top(y):
        """Height of the back along its middle."""
        return max((h0 + (h1 - h0) * (y - y0) / (ye - y0) for (y0, _, h0, _, h1), ye in zip(plates, ends) if y0 <= y <= ye), default=0.625)

    for i in range(steps):
        y1 = -0.470 - 0.1125 * i
        y0 = y1 - 0.135 if i < steps - 1 else -1.278
        w1, w0 = 0.045 + 0.037 * i, 0.045 + 0.037 * (i + 1)
        z1, z0 = max(top(y1), top(y1 - 0.01)) + 0.020, max(top(y0 + 0.03), top(y0)) + 0.036
        b.prism([(-w0, y0, z0 - 0.09), (w0, y0, z0 - 0.09), (w1, y1, z1 - 0.09), (-w1, y1, z1 - 0.09)],
                [(-w0 + 0.008, y0 + 0.010, z0), (w0 - 0.008, y0 + 0.010, z0), (w1 - 0.006, y1, z1 - 0.012), (-w1 + 0.006, y1, z1 - 0.012)], "team")
    # Collar: roof with cut corners that slopes to the drill.
    b.loft([dome(0.175, 0.430, 0.40, 0.775, 3.6), dome(0.420, 0.420, 0.40, 0.755, 3.6), dome(0.585, 0.375, 0.40, 0.690, 3.6), dome(0.612, 0.345, 0.40, 0.655, 3.6)],
           "team", floor=False)
    # Periscope block on its left.
    b.loft([[(-0.195 - h, y0, z), (-0.195 + h, y0, z), (-0.195 + h, y1, z), (-0.195 - h, y1, z)] for z, h, y0, y1 in
            ((0.690, 0.105, 0.285, 0.515), (0.815, 0.098, 0.290, 0.500), (0.862, 0.070, 0.315, 0.455))], "hull", floor=False)
    b.prism([(-0.268, 0.480, 0.750), (-0.122, 0.480, 0.750), (-0.122, 0.518, 0.748), (-0.268, 0.518, 0.748)][::1],
            [(-0.262, 0.470, 0.806), (-0.128, 0.470, 0.806), (-0.128, 0.508, 0.802), (-0.262, 0.508, 0.802)], "glass", floor=True)
    # Hatch on its right.
    with b.at(loc=(0.165, 0.335, 0.745), rot=(-3, 0, 0)):
        b.lathe((0, 0, 0), [(0.082, 0.0, "steel"), (0.082, 0.030, "steel"), (0.066, 0.042, "steel"), (0, 0.042, "steel")], 10)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            side(b)
    drill(b)


JOINTS = {"hull": (None, (0, 0, 0.30)), "drill": ("hull", DRILL)}


def idle(t):
    return {"hull": ((0, 0, 0.0015 * math.sin(math.tau * 9 * t)), (0, 0.08 * math.sin(math.tau * 7 * t), 0))}


def move(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.005 * math.sin(3 * a)), (0.45 * math.sin(2 * a), 0.35 * math.sin(3 * a + 1), 0)), "drill": ((0, 0, 0), (0, 720 * t, 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.9, move)}


def paint(t, variant):
    import numpy as np
    from nod_tick_tank import darken, rust, sign
    from paint_lib import armour, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    armour(t, t["hull"], rgb(98, 98, 103), 0.5, 0.4)
    armour(t, t["scute"], rgb(122, 122, 127), 0.6, 0.4)
    armour(t, t["shell"], rgb(138, 138, 142), 1.0, 0.6)
    armour(t, t["back"], rgb(134, 134, 138), 0.8, 0.6)
    armour(t, t["belly"], rgb(58, 58, 62), 0.6, 0.6)
    team_paint(t, t["team"], 0.82, 0.68)
    metal(t, t["steel"], rgb(140, 140, 146), 1.0, 0.42, 0.7)
    metal(t, t["dark"], rgb(40, 40, 44), 0.7, 0.6, 0.4)
    metal(t, t["bar"], rgb(46, 46, 49), 1.3, 0.55, 0.45)
    # Hull: a paler, scraped spine in front of the steps, a dark joint before each plate, the sign on the flanks.
    s = t["hull"] & (y < 0.24)
    spine = step(0.20, 0.03, ax[s] - 0.25 * np.clip(-0.35 - y[s], 0, 1)) * step(-0.62, -0.40, y[s]) * step(0.10, -0.25, y[s]) * step(0.80, 0.86, z[s])
    t.col[s] = mix(t.col[s], rgb(158, 158, 162), 0.55 * spine * step(0.30, 0.65, noise(p[s], (30, 5, 30), 3, 71)))
    for e in (-0.895, -0.585, -0.295, -0.025):
        darken(t, s, step(0.030, 0.0, y[s] - e + 0.012) * (y[s] > e - 0.014) * 1.0, 0.55, 0.0)
    slope = (np.abs(n[s, 0]) > 0.35) & (n[s, 2] > 0.02)
    sign(t, s, np.sign(x[s]) * (y[s] + 0.165), z[s] - 0.664, 0.212, slope * 1.0)
    # Shell: planks that follow the leaf, one row of bolts.
    s = t["shell"] & (np.abs(n[:, 0]) > 0.6)
    t.col[s] *= (0.86 + 0.28 * noise(p[s], (20, 5, 44), 3, 72))[:, None]
    # Tracks: black links.
    s = t["track"]
    metal(t, s, rgb(50, 49, 49), 1.0, 0.75, 0.35)
    face = np.abs(n[s, 0]) < 0.5
    along = np.where(np.abs(n[s, 1]) > 0.7, z[s], y[s])
    links = line(along, 0.066, 0.020)
    darken(t, s, links * np.where(face, 1.0, 0.8), 0.75, 0.007)
    t.col[s] = mix(t.col[s], rgb(104, 88, 66), 0.40 * step(0.45, 0.70, noise(p[s], 9, 4, 63)) * step(0.36, 0.05, z[s]))
    # Drill: dark cutting rings with bright worn edges between pale necks.
    s = t["drill pale"] | (t["steel"] & (y > 0.64) & (np.hypot(x, z - DRILL[2]) < 0.31))
    t.ao[s] = np.maximum(t.ao[s], 0.80)  # it turns, so no side of it stays in the shade
    metal(t, t["drill"], rgb(52, 52, 56), 1.7, 0.38, 0.7)
    metal(t, t["pale"], rgb(196, 196, 199), 0.7, 0.36, 0.45)
    s = t["pale"]
    a = np.degrees(np.arctan2(z[s] - DRILL[2], x[s])) - np.degrees(1.5) * (y[s] - DRILL[1])
    darken(t, s, line(a, 30, 7), 0.6, 0.005)
    # Collar: the joint to the hull, one outline around the front half, louvres low on the side.
    s = t["team"] & (y > 0.15)
    up = n[s, 2] > 0.75
    d = np.maximum(np.abs(y[s] - 0.375) - 0.150, np.abs(ax[s] - 0.0) - 0.335)
    darken(t, s, step(0.008, 0.004, np.abs(d)) * up, 0.6)
    lateral = np.abs(n[s, 0]) > 0.7
    darken(t, s, line(z[s], 0.036, 0.016) * lateral * (np.abs(y[s] - 0.375) < 0.085) * (np.abs(z[s] - 0.375) < 0.072), 0.85, 0.006)
    # Warning edge around the mouth of the collar, as in the original's sidebar picture; kept grey and black.
    s = t["steel"] & (np.hypot(x, z - DRILL[2]) > 0.30) & (y > 0.49) & (y < 0.65) & (ax < 0.335)
    a = np.degrees(np.arctan2(z[s] - DRILL[2], x[s]))
    darken(t, s, line(a, 20, 9), 0.75, 0.0)
    # Back wall: the ramp in one outline, two hinges, a pale handle.
    s = t["back"] & (n[:, 1] < -0.7)
    d = np.maximum(ax[s] - 0.215, np.abs(z[s] - 0.415) - 0.105)
    darken(t, s, step(0.009, 0.004, np.abs(d)), 0.8, 0.005)
    darken(t, s, line(z[s] - 0.415, 0.050, 0.014) * (ax[s] < 0.150) * (np.abs(z[s] - 0.415) < 0.068), 0.6, 0.004)
    # Hatch and exhausts.
    s = t["steel"] & (n[:, 2] > 0.8) & (y < 0.45) & (y > 0.2)
    darken(t, s, line(np.hypot(x[s] - 0.165, y[s] - 0.335) - 0.045, 9, 0.010), 0.7)
    s = t["steel"] & (y < -1.262)
    darken(t, s, step(0.034, 0.028, np.hypot(ax[s] - 0.150, z[s] - 0.205)), 0.9)
    s = t["glass"]
    t.col[s], t.rough[s] = mix(rgb(12, 15, 19), rgb(48, 58, 66), step(0.745, 0.805, z[s])), 0.12
    for name, colour, glow in (("lamp", (255, 250, 232), (255, 244, 210)), ("tail", (190, 24, 16), (220, 26, 14))):
        s = t[name]
        t.col[s], t.glow[s], t.rough[s] = rgb(*colour), rgb(*glow), 0.22
    rust(t, t["shell"], 0.5)
    s = t["hull shell scute team bar back belly steel"]
    dust = step(0.36, 0.05, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.38 * dust * (1 - 0.6 * t.team[s]))
