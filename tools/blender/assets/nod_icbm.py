"""Nod missile launcher, 3.7 m long. Front is +Y.

Layout, team areas (cradle with its end plate, wheel hubs) and proportions after the original voxel model (ICBM) and the
sprite of the deployed launcher (GAICBM), which show the same truck in two sizes: 4.6 m and 2.9 m. Both models here share one
size in between (K), so that nothing jumps when the truck sets up: the cab under the missile's nose, a ram plate in front,
three and five axles, four outriggers, and the missile in a ladder-like cradle that swings up around the back of the frame.

The parts are built at the voxel model's size and scaled by K; nod_deployed_icbm.py uses the same functions."""
import math

from nod_banshee import half_ring

NAME = "nod_icbm"
FOLDER, ART = "vehicles/nod", "vehicles/nod_icbm_art.tres"
SIZE = 1024
SHARP = 42
PARTS = ["hull", "plate", "steel", "dark", "team", "hub", "tyre", "glass", "lamp", "tail", "missile", "tip", "clamp", "bell", "crate", "leg"]
BEVEL = 0.007

K = 0.80
WHEEL_R, WHEEL_X = 0.165, 0.300
AXLES = (1.180, 0.825, 0.470, -0.115, -0.470, -0.825, -1.180, -1.535)
HINGE = (-1.870, 0.560)  # y, z of the axis the cradle turns around
SHOT = 0.850  # height of the missile's middle on the road
RAM_FOOT, RAM_HEAD = (-0.620, 0.400), 0.620  # foot on the frame (y, z); distance of the head from the hinge along the cradle
TUBE, ROD = 0.660, 0.830
LEGS = {"fr": (1, 0.175), "fl": (-1, 0.175), "rr": (1, -1.795), "rl": (-1, -1.795)}
STOWED = (-0.330, 0.105)  # how far the outriggers are drawn in and up on the road


def slab_y(b, rows, part, cut=0.03, **kw):
    """Loft towards +Y through (y, half width, z low, z high), corners cut."""
    from asset_lib import rect_y

    b.loft([rect_y(0, y, (lo + hi) / 2, hx, (hi - lo) / 2, cut) for y, hx, lo, hi in rows], part, **kw)


def wheel(b):
    r, w = WHEEL_R, 0.075
    b.lathe((0, 0, 0), [(r * 0.98, -w, "tyre"), (r, w * 0.55, "tyre"), (r * 0.76, w, "tyre"), (r * 0.62, w * 0.45, "hub"), (0.0, w * 0.95, "hub")], 10)


def running_gear(b, bones=False):
    for i, y in enumerate(AXLES):
        if bones:
            b.bone = f"axle_{i}"
        for s in (-1, 1):
            with b.at(loc=(WHEEL_X, y, WHEEL_R), rot=(0, 90, 0), mirror=False) if s > 0 else b.at(loc=(-WHEEL_X, y, WHEEL_R), rot=(0, -90, 0)):
                wheel(b)


def cab(b):
    # Body of the cab: low, with a broken nose and a slanted window all the way round.
    b.loft([half_ring(1.360, [(0.340, 0.190), (0.375, 0.260), (0.375, 0.420), (0.330, 0.565)]), half_ring(1.700, [(0.340, 0.170), (0.375, 0.250), (0.375, 0.400), (0.318, 0.565)]),
            half_ring(1.905, [(0.320, 0.170), (0.360, 0.240), (0.360, 0.350), (0.300, 0.400)])], "hull")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            f = lambda *pts: b.face([b.bm.verts.new(p) for p in pts], "glass")
            # Panes stand a finger's breadth in front of the body.
            f((0.028, 1.898, 0.418), (0.028, 1.725, 0.556), (0.292, 1.725, 0.556), (0.278, 1.898, 0.418))
            f((0.329, 1.660, 0.548), (0.341, 1.420, 0.548), (0.374, 1.420, 0.438), (0.374, 1.660, 0.425))
            # Brow over the windows and lamps in the corners.
            b.beam((0.318, 1.400, 0.572), (0.300, 1.730, 0.572), 0.060, 0.026, "plate")
            b.box((0.275, 1.912, 0.300), (0.090, 0.030, 0.050), "lamp", floor=True)
            b.box((0.275, -1.925, 0.330), (0.090, 0.024, 0.040), "tail", floor=True)
    b.beam((-0.310, 1.722, 0.574), (0.310, 1.722, 0.574), 0.060, 0.026, "plate")
    # Ram plate: a blade bent like a plough, on two arms.
    blade = [(1.985, 0.075), (2.030, 0.180), (2.070, 0.210), (2.110, 0.120), (2.125, 0.045), (2.070, 0.050)]
    b.slab(blade[::-1], "x", -0.395, 0.395, "steel")
    b.slab([(2.015, 0.170), (2.075, 0.200), (2.045, 0.330), (1.995, 0.330)], "x", -0.360, 0.360, "plate")
    for x in (-0.18, 0.18):
        b.beam((x, 1.880, 0.215), (x, 2.030, 0.190), 0.070, 0.070, "dark")


def carrier(b, lost=False):
    """Frame, mudguards, stowage and the hinge of the cradle. lost: one crate is missing."""
    slab_y(b, [(-1.900, 0.170, 0.215, 0.440), (1.380, 0.170, 0.215, 0.440)], "dark", 0.03)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Armour over the wheels: two pieces, ends drawn down between the axle groups.
            for y0, y1 in ((0.290, 1.350), (-1.715, 0.060)):
                b.loft([[(0.385, y, 0.345 - d), (0.160, y, 0.345), (0.160, y, 0.500), (0.330, y, 0.500), (0.385, y, 0.440)] for y, d in ((y0, 0.10), (y0 + 0.075, 0.0), (y1 - 0.075, 0.0), (y1, 0.10))], "hull")
            # Crates and tanks on the front piece, a long tool box behind.
            for y in (1.225, 1.045)[lost and s > 0:]:
                b.box((0.318, y, 0.520), (0.120, 0.140, 0.100), "crate", taper=0.012)
            b.tube([(0.312, 0.930, 0.528), (0.312, 0.420, 0.528)], 0.048, 7, "steel", cap=True)
            b.box((0.322, -0.560, 0.520), (0.110, 0.620, 0.060), "plate", taper=0.012)
            # Bracket of the hinge.
            b.slab([(-1.700, 0.400), (-1.780, 0.560), (-1.830, 0.615), (-1.915, 0.615), (-1.940, 0.560), (-1.920, 0.380)], "x", 0.105, 0.160, "steel")
    # Deck between the mudguards, seen when the cradle is up: ochre generator behind the cab, plates over the frame.
    b.box((0, 1.130, 0.480), (0.310, 0.380, 0.130), "crate", taper=0.025)
    b.box((0, 0.600, 0.450), (0.310, 0.340, 0.060), "plate", taper=0.015)
    b.box((0, 0.080, 0.445), (0.310, 0.540, 0.040), "hull", taper=0.010)
    # Cross member that the cradle rests on, and the back wall.
    b.box((0, 0.840, 0.470), (0.300, 0.110, 0.150), "steel", taper=0.02)
    b.box((0, -1.330, 0.470), (0.300, 0.100, 0.080), "steel", taper=0.01)
    b.tube([(-0.175, HINGE[0], HINGE[1]), (0.175, HINGE[0], HINGE[1])], 0.032, 8, "clamp", cap=True)


def cradle(b, rounds=12, wound=False):
    """Two rails with rungs, the end plate, three claws, the missile. Built lying down."""
    y, z = HINGE
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.loft([[(0.290, py, 0.590 + d), (0.205, py, 0.575 + d), (0.205, py, 0.655), (0.262, py, 0.700), (0.290, py, 0.700)] for py, d in ((-2.250, 0.0), (1.400, 0.0), (1.540, 0.060))], "team")
            # Claws around the missile, open at the top.
            for py in (0.560, 0.040, -1.500):
                hooks = []
                for a, r0, r1 in ((-32, 0.200, 0.262), (8, 0.200, 0.250), (42, 0.200, 0.236), (62, 0.198, 0.212)):
                    c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
                    hooks.append([(r0 * c, py - 0.045, SHOT + r0 * q), (r1 * c, py - 0.045, SHOT + r1 * q), (r1 * c, py + 0.045, SHOT + r1 * q), (r0 * c, py + 0.045, SHOT + r0 * q)])
                b.loft(hooks, "clamp")
    for i in range(9):
        b.box((0, 1.330 - 0.425 * i, 0.614), (0.420, 0.060, 0.050), "team", floor=True)
    # End plate, eight-sided, with a ring for the engine.
    b.loft([[(px, py, SHOT - 0.012 + pz) for px, pz in ((0.215, -0.265), (-0.215, -0.265), (-0.290, -0.190), (-0.290, 0.165), (-0.215, 0.240), (0.215, 0.240), (0.290, 0.165), (0.290, -0.190))] for py in (-2.300, -2.235)], "team")
    missile(b, rounds, wound)


def missile(b, rounds=12, wound=False):
    # From the bell to the tip; collars where the stages meet.
    profile = [(0.120, -2.240, "bell"), (0.090, -2.140, "bell"), (0.178, -2.110, "missile"), (0.192, -2.070, "missile"), (0.192, 0.700, "clamp"), (0.202, 0.715, "clamp"), (0.202, 0.775, "clamp"),
               (0.178, 0.800, "missile"), (0.178, 1.380, "clamp"), (0.194, 1.400, "clamp"), (0.194, 1.450, "tip"), (0.176, 1.720, "tip"), (0.122, 1.985, "tip"), (0.060, 2.170, "steel"), (0.034, 2.260, "steel"), (0.0, 2.295, "steel")]
    with b.at(loc=(0, 0, SHOT), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), profile, rounds, 90)
    # Cable duct along the top.
    b.loft([half_ring(py, [(0.026, SHOT + 0.170), (0.024, SHOT + 0.208 - d), (0.014, SHOT + 0.214 - d)]) for py, d in ((-1.980, 0.02), (-1.930, 0.0), (0.600, 0.0), (0.660, 0.02))], "clamp")


def ram(lift):
    """Foot, head and direction (degrees above +Y) of the ram when the cradle stands `lift` degrees high."""
    a = math.radians(lift)
    y, z = RAM_HEAD, -0.005
    head = (HINGE[0] + y * math.cos(a) - z * math.sin(a), HINGE[1] + y * math.sin(a) + z * math.cos(a))
    return RAM_FOOT, head, math.degrees(math.atan2(head[1] - RAM_FOOT[1], head[0] - RAM_FOOT[0]))


def ram_tube(b):
    """Along +Y from the foot in the origin."""
    b.tube([(0, -0.040, 0), (0, TUBE, 0)], 0.044, 8, "steel", cap=True)


def ram_rod(b):
    """Along -Y from the head in the origin."""
    b.tube([(0, -ROD, 0), (0, 0.020, 0)], 0.027, 6, "clamp", cap=True)


def rams(b, lift, bones=(None, None)):
    foot, head, angle = ram(lift)
    for (y, z), build, bone in ((foot, ram_tube, bones[0]), (head, ram_rod, bones[1])):
        if bone:
            b.bone = bone
        with b.at(loc=(0, y, z), rot=(angle, 0, 0)):
            build(b)


def outrigger(b, name, out=True):
    s, y = LEGS[name]
    dx, dz = (0, 0) if out else STOWED
    with b.at(mirror=s < 0):
        with b.at(loc=(dx, y, dz)):
            b.beam((0.140, 0, 0.255), (0.660, 0, 0.225), 0.085, 0.085, "leg")
            b.box((0.690, 0, 0.215), (0.110, 0.130, 0.130), "leg", floor=True, taper=0.015)
            b.lathe((0.690, 0, 0), [(0.036, 0.040, "clamp"), (0.036, 0.170, "clamp")], 6)
            b.lathe((0.690, 0, 0), [(0.0, 0.0, "steel"), (0.105, 0.0, "steel"), (0.105, 0.025, "steel"), (0.050, 0.055, "steel"), (0.0, 0.055, "steel")], 8)


def shape(b, variant):
    b.bone = "hull"
    with b.at(scale=K):
        cab(b)
        carrier(b)
        for name in LEGS:
            outrigger(b, name, False)
        rams(b, 0.0)
        b.bone = "cradle"
        cradle(b)
        running_gear(b, True)


JOINTS = {"hull": (None, (0, 0, 0.35 * K)), "cradle": ("hull", (0, HINGE[0] * K, HINGE[1] * K)),
          **{f"axle_{i}": (None, (0, y * K, WHEEL_R * K)) for i, y in enumerate(AXLES)}}


def idle(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.0025 * math.sin(6 * a)), (0.06 * math.sin(a), 0, 0))}


def move(t):
    # Three turns of the wheels in 1.03 s are 2.4 metres per second.
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.006 * math.sin(2 * a)), (0.35 * math.sin(a + 1), 0.7 * math.sin(a), 0)), "cradle": ((0, 0, 0), (0.12 * math.sin(2 * a + 1), 0, 0))}
    for i in range(len(AXLES)):
        pose[f"axle_{i}"] = ((0, 0, 0.006 * max(0.0, math.sin(2 * a + 1.3 * i))), (-360 * 3 * t, 0, 0))
    return pose


CLIPS = {"idle": (2.4, idle), "move": (3 * math.tau * WHEEL_R * K / 2.4, move)}


def paint_truck(t, p, n, on, erect=False):
    """p, n: points and normals in the axes of the lying truck at the voxel model's size; on: texels to paint; erect: the
    missile stands on its tail, so its sign is turned to be upright then."""
    from gdi_orca_fighter import outline
    from nod_banshee import signals
    from nod_tick_tank import sign
    from paint_lib import armour, line, metal, mix, noise, rgb, step, team_paint

    import numpy as np

    x, y, z = p.T
    ax, side = np.abs(x), np.sign(x)

    def darken(sel, mask, amount=0.65, depth=0.003):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    armour(t, t["hull"], rgb(76, 76, 82), 1.0, 0.6)
    armour(t, t["plate"], rgb(98, 98, 105), 1.0, 0.5)
    armour(t, t["leg"], rgb(118, 118, 122), 1.0, 0.5)
    armour(t, t["crate"], rgb(126, 108, 72), 0.8, 0.5)
    team_paint(t, t["team"], 0.84, 0.72)
    team_paint(t, t["hub"], 0.80, 0.74)
    metal(t, t["steel"], rgb(118, 118, 126), 1.0, 0.45, 0.65)
    metal(t, t["dark"], rgb(40, 40, 44), 0.7, 0.6, 0.4)
    metal(t, t["clamp"], rgb(58, 58, 64), 1.1, 0.42, 0.6)
    metal(t, t["bell"], rgb(96, 84, 74), 0.8, 0.45, 0.7)
    # Missile: smooth dark coat, paler nose.
    armour(t, t["missile"], rgb(84, 85, 90), 0.4, 0.35)
    armour(t, t["tip"], rgb(56, 56, 62), 0.4, 0.2)
    t.rough[t["missile tip"]] = 0.42
    s = t["missile"]
    a = np.degrees(np.arctan2(z[s] - SHOT, x[s]))
    for v in (-1.180, -0.330):
        darken(s, step(0.010, 0.006, np.abs(y[s] - v)), 0.7)
    pale = rgb(206, 205, 198)
    t.col[s] = mix(t.col[s], pale, 0.88 * np.maximum(step(0.026, 0.021, np.abs(y[s] - 0.630)), step(0.016, 0.012, np.abs(y[s] + 1.990))))
    # Black and white quarters on the second stage, for the cameras of the range.
    q = (np.floor((a + 45) / 90) % 2 < 1) & (y[s] > 1.080) & (y[s] < 1.340)
    t.col[s] = mix(t.col[s], pale, 0.85 * q)
    # Sign on the flanks and a service hatch with a pale frame.
    flank = np.abs(n[s, 0]) > 0.35
    along, across = y[s] - 0.310, z[s] - SHOT
    if erect:
        sign(t, s, -side[s] * across, along, 0.300, flank * 1.0)
    else:
        sign(t, s, side[s] * along, across - 0.035, 0.300, flank * 1.0)
    k = outline(y[s], z[s], -0.760, SHOT + 0.030, 0.150, 0.060, 0.02, 0.008) * flank
    t.col[s] = mix(t.col[s], pale, 0.55 * k)
    # A few drips of soot below the collars and heat at the bell.
    t.col[s] = mix(t.col[s], rgb(34, 32, 32), 0.6 * step(-1.90, -2.10, y[s]))
    # Panes: dark with the teal light of the instruments in their lower half, as in the voxel model.
    s = t["glass"]
    front = n[s, 1] > 0.4
    low, high = 0.420, 0.555
    v = (z[s] - low) / (high - low)
    t.col[s] = mix(rgb(12, 18, 22), rgb(50, 66, 74), step(0.35, 1.0, v))
    inner = np.where(front, step(0.028, 0.040, ax[s] - 0.0) * step(0.296, 0.272, ax[s]), step(1.665, 1.640, y[s]) * step(1.415, 1.440, y[s])) * step(0.02, 0.10, v) * step(1.0, 0.92, v)
    lit = inner * step(0.62, 0.30, v) * (0.35 + 0.65 * noise(p[s], (26, 26, 60), 2, 51))
    t.glow[s] = rgb(26, 150, 150) * lit[:, None]
    t.col[s] = mix(rgb(70, 70, 76), t.col[s], inner)
    t.rough[s], t.metal[s] = 0.12, 0.0
    # Mudguards: one seam per axle would be a grid, so only a lid each; a white stencil line.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.5) & (y < 1.36)
    t.col[s] = mix(t.col[s], pale, 0.85 * step(0.014, 0.010, np.abs(z[s] - 0.470)) * step(0.215, 0.205, np.abs(y[s] - 0.600)))
    s = t["hull"] & (n[:, 0] * side > 0.5) & (y > 1.38) & (ax > 0.36)
    darken(s, outline(y[s], z[s], 1.540, 0.330, 0.115, 0.085, 0.02, 0.008), 0.7)
    # Generator behind the cab: two grilles.
    s = t["crate"] & (ax < 0.13) & (n[:, 2] > 0.7)
    darken(s, line(y[s], 0.042, 0.018) * step(0.105, 0.098, ax[s]) * step(0.070, 0.064, np.abs(np.abs(y[s] - 1.130) - 0.088)), 0.8, 0.006)
    # Crates: straps. Blade: scraped bright below, striped band.
    s = t["crate"] & (ax > 0.24)
    darken(s, step(0.014, 0.010, np.abs(np.abs(y[s] - np.where(y[s] > 1.135, 1.225, 1.045)) - 0.032)), 0.6)
    s = t["steel"] & (y > 1.95)
    t.col[s] = mix(t.col[s], rgb(150, 146, 140), 0.6 * step(0.16, 0.06, z[s] + 0.06 * (noise(p[s], 14, 3, 57) - 0.5)))
    # End plate: sign of the Brotherhood, bolts around it.
    s = t["team"] & (n[:, 1] < -0.6) & (y < -2.2)
    sign(t, s, x[s], z[s] - SHOT + 0.010, 0.420)
    # Tyres: broad cleats, dusty; hubs with five bolts.
    s = t["tyre hub"]
    i = np.argmin(np.abs(y[s][:, None] - np.array(AXLES)[None]), axis=1)
    dy, dz = y[s] - np.array(AXLES)[i], z[s] - WHEEL_R
    r, a = np.hypot(dy, dz), np.degrees(np.arctan2(dz, dy))
    rubber = t["tyre"][s]
    c = mix(rgb(44, 42, 41), rgb(82, 74, 66), noise(p[s], 14, 4, 52))
    cleat = line(a, 20, 7) * step(0.135, 0.145, r)
    c = mix(c, c * 0.45, cleat)
    t.col[s] = np.where(rubber[:, None], c, t.col[s])
    t.rough[s] = np.where(rubber, 0.92, t.rough[s])
    t.h[s] -= 0.005 * cleat * rubber
    bolt = step(0.013, 0.009, np.hypot(r - 0.066, (a % 72 - 36) / 57.3 * r))
    t.col[s] *= (1 - 0.7 * bolt * ~rubber)[:, None]
    t.ao[s] = np.maximum(t.ao[s], 0.62)
    signals(t, {"tail": ((190, 24, 16), (220, 26, 14))})
    s = t["hull plate steel leg crate dark"]
    dust = step(0.42, 0.14, z[s] + 0.20 * (noise(p[s], 8, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.42 * dust)
    # Sign on the roof of the cab, to be read from in front: the missile's own one is behind the ladder when it stands.
    s = t["hull"] & (n[:, 2] > 0.9) & (y > 1.36) & (z > 0.54) & (z < 0.575)
    sign(t, s, -x[s], 1.550 - y[s], 0.335)


def paint(t, variant):
    import numpy as np

    paint_truck(t, t.p / K, t.n, np.ones(len(t.p), bool))
