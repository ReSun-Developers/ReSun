"""Nod missile launcher, 3.7 m long. Front is +Y.

Layout, axles, team areas (ladder with its end plate, wheel hubs), the ochre drums behind the cab and the blue-green instruments follow the
original voxel model (ICBM) and the sprite of the deployed launcher (GAICBM); the forms follow Westwood's cutscene of the launch: a blunt
missile, a raked cab with one large window on each side, a plough of upright ribs, a red beacon on the roof, strapped drums, wheels like
black discs with bright hubs. Voxel model and sprite show the truck in two sizes, 4.6 m and 2.9 m; both models here share one size in
between (K), so that nothing jumps when the truck sets up.

The parts are built at the voxel model's size and scaled by K; nod_deployed_icbm.py uses the same functions."""
import math

from kit import bevelled, prune, solid

NAME = "nod_icbm"
FOLDER, ART = "vehicles/nod", "vehicles/nod_icbm_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
SHARP = 40
BEVEL = 0.007
LADDER = ["rail", "rung", "endplate", "claw", "missile", "stage", "nose", "collar", "duct", "bell"]  # swings with the cradle
PARTS = ["cab", "blade", "rib", "frame", "guard", "drum", "generator", "engine", "deck", "bracket", "tyre", "hub", "lamp", "tail", "beacon", "tube", "rod", "leg", "foot"] + LADDER

K = 0.80
WHEEL_R, WHEEL_X, WHEEL_W = 0.165, 0.302, 0.076
AXLES = (1.180, 0.825, 0.470, -0.115, -0.470, -0.825, -1.180, -1.535)
HINGE = (-1.870, 0.560)  # y, z of the axis the cradle turns around
SHOT = 0.850  # height of the missile's middle on the road
RAM_FOOT, RAM_HEAD = (-0.620, 0.400), 0.620  # foot on the frame (y, z); distance of the head from the hinge along the cradle
TUBE, ROD = 0.660, 0.830
LEGS = {"fr": (1, 0.178), "fl": (-1, 0.178), "rr": (1, -1.802), "rl": (-1, -1.802)}
STOWED = (-0.330, 0.105)  # how far the outriggers are drawn in and up on the road
# Side of the cab (y, z), counter-clockwise seen from +X.
CAB = [(1.350, 0.165), (1.870, 0.165), (1.945, 0.250), (1.935, 0.350), (1.725, 0.590), (1.350, 0.590)]
CAB_X, CAB_CUT = 0.368, 0.032
DRUMS = ((1.340, 1.086), (1.070, 0.816))  # ends of the drums behind the cab, y
DRUM_X, DRUM_Z, DRUM_R = 0.290, 0.466, 0.115
RIBS = [-0.369 + 0.123 * i for i in range(7)]
RUNGS = [1.395 - 0.405 * i for i in range(10)]
CLAWS = (0.560, 0.030, -1.690)
SIDES = 14
STAGE = (-2.070, 0.700, 0.197)  # the long first stage: from, to, radius
UPPER = (0.810, 1.375, 0.183)  # the second stage
BEACON = (0.205, 1.660)


def wheel(b):
    r, w = WHEEL_R, WHEEL_W
    b.lathe((0, 0, 0), [(r, -w, "tyre"), (r, w * 0.62, "tyre"), (r * 0.60, w, "hub"), (0.0, w * 0.70, "hub")], 14)


def running_gear(b, bones=False):
    for i, y in enumerate(AXLES):
        if bones:
            b.bone = f"axle_{i}"
        for s in (-1, 1):
            with b.at(loc=(WHEEL_X * s, y, WHEEL_R), rot=(0, 90 * s, 0)):
                wheel(b)


def cab(b, hurt=False):
    bevelled(b, CAB, "x", -CAB_X, CAB_X, "cab", cut=CAB_CUT, inset=CAB_CUT)
    # Step below the door.
    with solid(b):
        b.box((0, 1.560, 0.150), (0.700, 0.420, 0.070), "frame", floor=True, taper=0.02)
    if not hurt:
        b.lathe((*BEACON, 0), [(0.050, 0.575, "frame"), (0.050, 0.612, "beacon"), (0.040, 0.655, "beacon"), (0.0, 0.672, "beacon")], 8)
    for s in (-1, 1):
        b.box((0.262 * s, 1.945, 0.322), (0.115, 0.050, 0.070), "lamp", floor=True)
    # Plough: a leaning plate with seven thick ribs, their feet on the ground.
    with solid(b):
        b.slab([(1.900, 0.255), (1.960, 0.255), (2.035, 0.160), (2.070, 0.050), (1.850, 0.050), (1.850, 0.190)], "x", -0.400, 0.400, "blade")
        for x in RIBS:
            b.slab([(1.935, 0.265), (1.990, 0.278), (2.080, 0.185), (2.135, 0.060), (2.120, 0.030), (2.020, 0.030)], "x", x - 0.034, x + 0.034, "rib")


def carrier(b, lost=False):
    """Frame, guards over the wheels, drums, deck and the hinge of the cradle. lost: one drum is missing."""
    with solid(b):
        b.box((0, -0.260, 0.325), (0.330, 3.300, 0.230), "frame", floor=True)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Armour over the wheels: two pieces, their ends drawn down between the groups of axles.
            for y0, y1 in ((0.300, 0.800), (-1.715, 0.055)):
                with solid(b):
                    b.loft([[(0.392, y, 0.340 - d), (0.150, y, 0.340), (0.150, y, 0.505), (0.345, y, 0.505), (0.392, y, 0.455)] for y, d in ((y0, 0.115), (y0 + 0.085, 0.0), (y1 - 0.085, 0.0), (y1, 0.115 * (y1 < 0.5)))], "guard")
            # Lower in front, where the drums stand on it.
            with solid(b):
                b.loft([[(0.392, y, 0.332 - d), (0.150, y, 0.332), (0.150, y, 0.360), (0.370, y, 0.360), (0.392, y, 0.350)] for y, d in ((0.780, 0.0), (1.267, 0.0), (1.352, 0.115))], "guard")
            for y1, y0 in DRUMS[lost and s > 0:]:
                b.tube([(DRUM_X, y0, DRUM_Z), (DRUM_X, y0 + 0.026, DRUM_Z), (DRUM_X, y1 - 0.026, DRUM_Z), (DRUM_X, y1, DRUM_Z)], [0.085, DRUM_R, DRUM_R, 0.085], 12, "drum", cap=True)
            # Bracket of the hinge, and the rear lamps on the end of the armour.
            b.slab([(-1.700, 0.400), (-1.780, 0.560), (-1.830, 0.620), (-1.915, 0.620), (-1.945, 0.560), (-1.920, 0.300), (-1.800, 0.230)], "x", 0.095, 0.165, "bracket")
            b.box((0.285, -1.722, 0.430), (0.120, 0.050, 0.075), "tail", floor=True)
    # Deck between the guards, seen when the cradle is up: ochre generator, plate, engine.
    with solid(b):
        b.loft([[(-0.170, y0, z), (0.170, y0, z), (0.170, y1, z), (-0.170, y1, z)] for z, y0, y1 in ((0.430, 0.900, 1.330), (0.530, 0.900, 1.330))] + [[(-0.135, 0.935, 0.562), (0.135, 0.935, 0.562), (0.135, 1.295, 0.562), (-0.135, 1.295, 0.562)]], "generator")
        b.box((0, 0.625, 0.465), (0.320, 0.420, 0.080), "deck", taper=0.015)
        b.loft([[(-0.165, y0, z), (0.165, y0, z), (0.165, y1, z), (-0.165, y1, z)] for z, y0, y1 in ((0.430, -0.480, 0.340), (0.520, -0.480, 0.340))] + [[(-0.130, -0.445, 0.552), (0.130, -0.445, 0.552), (0.130, 0.305, 0.552), (-0.130, 0.305, 0.552)]], "engine")
        b.box((0, -1.420, 0.455), (0.320, 0.360, 0.070), "deck", taper=0.015)
    b.tube([(-0.190, HINGE[0], HINGE[1]), (0.190, HINGE[0], HINGE[1])], 0.036, 8, "bracket", cap=True)


def cradle(b, wound=None):
    """Two rails with rungs, the end plate, six claws, the missile. Built lying down. wound: builds the torn second stage; one claw,
    the top of a rail, a rung and half of another are gone."""
    for s in (-1, 1):
        broken = wound and s > 0
        with b.at(mirror=s < 0):
            # The rails are deeper behind, where no drum is below them, and rise at their front end.
            rows = [(-2.260, 0.535), (0.250, 0.535), (0.330, 0.585), (1.300, 0.585), (1.540, 0.645)]
            if broken:
                rows = rows[:3] + [(0.830, 0.585)]
            with solid(b):
                b.loft([[(0.312, y, lo), (0.208, y, lo), (0.208, y, 0.665), (0.262, y, 0.712), (0.312, y, 0.712)] for y, lo in rows], "rail")
            if broken:
                splinters(b)
            for y in CLAWS:
                if broken and y == CLAWS[0]:
                    continue
                rings = []
                for a, r0, r1 in ((-34, 0.195, 0.275), (6, 0.190, 0.262), (40, 0.188, 0.244), (56, 0.186, 0.216)):
                    c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
                    rings.append([(r * c, y + d, SHOT + r * q) for r, d in ((r0, -0.055), (r1, -0.055), (r1, 0.055), (r0, 0.055))])
                with solid(b):
                    b.loft(rings, "claw")
    for i, y in enumerate(RUNGS):
        if wound and i == 0:  # snapped off half way
            with solid(b):
                b.loft([[(-0.220, y - 0.0375, 0.598), (-0.220, y + 0.0375, 0.598), (-0.220, y + 0.0375, 0.658), (-0.220, y - 0.0375, 0.658)],
                        [(-0.060, y - 0.0375, 0.598), (-0.035, y + 0.0375, 0.598), (-0.050, y + 0.0375, 0.658), (-0.085, y - 0.0375, 0.658)],
                        [(-0.045, y - 0.030, 0.606), (0.035, y + 0.020, 0.612), (0.010, y + 0.030, 0.640), (-0.070, y - 0.020, 0.650)]], "rung")
        elif not (wound and i == 1):
            b.box((0, y, 0.628), (0.440, 0.075, 0.060), "rung", floor=True)
    with solid(b):
        b.loft([[(px, y, SHOT - 0.012 + pz) for px, pz in ((0.215, -0.300), (-0.215, -0.300), (-0.300, -0.215), (-0.300, 0.150), (-0.215, 0.235), (0.215, 0.235), (0.300, 0.150), (0.300, -0.215))] for y in (-2.310, -2.232)], "endplate")
    missile(b, wound)


def splinters(b):
    """Broken end of the right rail: three teeth of different length."""
    with solid(b):
        for x0, x1, z0, z1, y in ((0.208, 0.246, 0.590, 0.660, 0.925), (0.246, 0.312, 0.620, 0.708, 0.985), (0.262, 0.312, 0.585, 0.625, 0.880)):
            b.loft([[(x0, 0.815, z0), (x1, 0.815, z0), (x1, 0.815, z1), (x0, 0.815, z1)], [(x0 + 0.012, y, z1 - 0.022), (x1 - 0.004, y, z1 - 0.022), (x1 - 0.004, y, z1), (x0 + 0.012, y, z1)]], "rail")


def missile(b, wound=None):
    """From the bell to the blunt tip; collars where the stages meet."""
    y0, y1, r = STAGE
    up0, up1, q = UPPER
    low = [(0.120, -2.236, "bell"), (0.095, -2.140, "bell"), (0.180, -2.110, "missile"), (r, y0, "missile"), (r, y1, "collar"), (0.208, 0.715, "collar"), (0.208, 0.785, "collar"), (q, up0, "stage")]
    high = [(q, up1, "collar"), (0.197, 1.390, "collar"), (0.197, 1.445, "nose"), (0.186, 1.640, "nose"), (0.168, 1.860, "nose"), (0.132, 2.060, "nose"), (0.082, 2.215, "nose"), (0.0, 2.290, "nose")]
    with b.at(loc=(0, 0, SHOT), rot=(-90, 0, 0)):
        for rings in (low, high) if wound else (low + high,):
            b.lathe((0, 0, 0), rings, SIDES, 90)
    if wound:
        wound(b)
    # Cable duct along the top.
    with solid(b):
        b.loft([[(-0.034, y, SHOT + 0.165), (0.034, y, SHOT + 0.165), (0.026, y, SHOT + 0.226 - d), (-0.026, y, SHOT + 0.226 - d)] for y, d in ((-1.980, 0.040), (-1.930, 0.0), (0.590, 0.0), (0.640, 0.040))], "duct")


def ram(lift):
    """Foot, head and direction (degrees above +Y) of the ram when the cradle stands `lift` degrees high."""
    a = math.radians(lift)
    y, z = RAM_HEAD, -0.005
    head = (HINGE[0] + y * math.cos(a) - z * math.sin(a), HINGE[1] + y * math.sin(a) + z * math.cos(a))
    return RAM_FOOT, head, math.degrees(math.atan2(head[1] - RAM_FOOT[1], head[0] - RAM_FOOT[0]))


def ram_tube(b):
    """Along +Y from the foot in the origin."""
    b.tube([(0, -0.050, 0), (0, TUBE, 0)], 0.050, 8, "tube", cap=True)


def ram_rod(b):
    """Along -Y from the head in the origin."""
    b.tube([(0, -ROD, 0), (0, 0.030, 0)], 0.034, 8, "rod", cap=True)


def rams(b, lift, bones=(None, None)):
    foot, head, angle = ram(lift)
    for (y, z), build, bone in ((foot, ram_tube, bones[0]), (head, ram_rod, bones[1])):
        if bone:
            b.bone = bone
        with b.at(loc=(0, y, z), rot=(angle, 0, 0)):
            build(b)


def outrigger(b, name, out=True):
    """Thick arm, upright jack at its end, round foot."""
    s, y = LEGS[name]
    dx, dz = (0, 0) if out else STOWED
    with b.at(mirror=s < 0):
        with b.at(loc=(dx, y, dz)):
            with solid(b):
                b.beam((0.140, 0, 0.262), (0.700, 0, 0.215), 0.095, 0.090, "leg")
            b.lathe((0.695, 0, 0), [(0.050, 0.045, "leg"), (0.050, 0.268, "leg"), (0.030, 0.290, "leg"), (0.0, 0.290, "leg")], 8)
            b.lathe((0.695, 0, 0), [(0.097, 0.0, "foot"), (0.097, 0.026, "foot"), (0.050, 0.070, "foot")], 10)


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
    prune(b, keep=[f"axle_{i}" for i in range(len(AXLES))], turns=24, ups=(8, 30, 60))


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


def teal(t, sel, inside, low, lit=1.0):
    """Pane with the blue-green light of the instruments behind its lower half, as in the voxel model. inside: metres to its frame; low: 0 at
    its lower edge, 1 at its upper one."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    pane = step(0.0, 0.006, inside)
    glass = mix(rgb(10, 15, 18), rgb(44, 58, 66), step(0.35, 1.0, low))
    t.col[sel] = mix(t.col[sel], glass, pane)
    light = pane * step(0.62, 0.30, low) * step(0.0, 0.028, inside) * (0.35 + 0.65 * noise(p, (26, 26, 60), 2, 51))
    t.glow[sel] = np.maximum(t.glow[sel], rgb(22, 128, 128) * (lit * light)[:, None])
    t.rough[sel], t.metal[sel] = mix(t.rough[sel], np.float32(0.14), pane), t.metal[sel] * (1 - pane)
    t.h[sel] -= 0.006 * pane


def chips(p, places):
    """For enamel(): bare spots only at a few places, (side or 0 for both, y, half length), instead of a row along the whole edge."""
    import numpy as np
    from paint_lib import noise, step

    near = [step(0.0, 0.06, half + 0.10 * (noise(p, 9, 3, 61) - 0.5) - np.abs(p[:, 1] - y)) * (1 if side == 0 else p[:, 0] * side > 0) for side, y, half in places]
    return np.max(near, axis=0).astype(np.float32)


RUBBED = ((1, -1.840, 0.150), (1, -0.520, 0.260), (1, 1.080, 0.080), (-1, -1.200, 0.200), (-1, 0.420, 0.110), (-1, 1.420, 0.090))


def paint_truck(t, lit=1.0):
    """t.p, t.n: in the axes of the lying truck at the voxel model's size, for every part. lit: strength of the lights in the cab."""
    import materials as m
    import materials_nod as nod
    import nod_tick_tank as tank
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    up, flank = n[:, 2] > 0.8, np.abs(n[:, 0]) > 0.8
    m.edge_distance(t)
    # What lies under the missile gets nearly the same shade on the road and on the raised launcher, so that nothing flashes when the one
    # model takes the place of the other; the game casts the real shadow.
    s = t["deck engine generator drum"] | t["guard frame cab"] & up
    t.ao[s] = np.clip(t.ao[s], 0.62, 0.80)

    # --- Truck: near black machinery, the armour a step lighter, the cab in the violet grey of the voxel model.
    tank.skin(t, t["frame"], "machinery", -12, 1, wear=0.3, black=True)
    tank.skin(t, t["guard"], "nod_dark", -8, 2, rust=0.35)
    tank.skin(t, t["cab"], "nod_main", 0, 3, cast=(292, 5.0), rust=0.10)
    tank.skin(t, t["blade"], "machinery", -14, 4, wear=0.0, black=True)
    tank.skin(t, t["rib"], "nod_dark", -4, 5, rust=0.8, wear=1.0)
    tank.skin(t, t["deck"], "nod_dark", -4, 6, rust=0.7)
    tank.skin(t, t["engine"], "nod_dark", -4, 7, rust=0.4)
    tank.skin(t, t["bracket"], "nod_main", -4, 8)
    tank.skin(t, t["tube"], "machinery", 0, 9, wear=0.4)
    tank.skin(t, t["rod"], "steel_dark", -4, 10, wear=0.0, rain=0.4)
    tank.skin(t, t["leg"], "steel_dark", 2, 11, rust=0.2, wear=0.7)
    tank.skin(t, t["foot"], "machinery", 0, 12)
    # Drums and generator: the dusty ochre of the voxel model and the sprite.
    for part, tone, seed in (("drum", 1, 21), ("generator", 5, 22)):
        s = t[part]
        m.coat(t, s, "gdi_olive", tone, seed)
        m.retint(t, s, to=(78, 23))
        t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.55)
        m.darken(t, s, 9 * step(0.52, 0.66, noise(p[s], (9, 9, 9), 4, 23)))

    # The deck behind the generator in the same ochre, worn down to the steel.
    s = t["deck"] & up & (y > 0)
    worn = step(0.60, 0.50, noise(p[s], (7, 7, 7), 4, 26))
    m.retint(t, s, to=(74, 20), w=worn)
    m.darken(t, s, -8 * worn)

    s = t["guard"] & flank
    m.seam(t, s, np.min([np.abs(y[s] - c) for c in (-0.290, -1.000)], axis=0), "flap")
    # The long pale stripe on the front armour, as in the voxel model.
    stripe = step(0.0, 0.006, np.minimum(0.235 - np.abs(y[s] - 0.545), 0.017 - np.abs(z[s] - 0.418)))
    t.col[s] = mix(t.col[s], rgb(196, 194, 184), 0.85 * stripe * step(0.70, 0.62, noise(p[s], 26, 3, 32)))
    s = t["deck engine"] & up
    m.darken(t, s, 9 * step(0.30, 0.42, np.abs((y[s] / 0.052) % 1 - 0.5)) * (y[s] > 0.35))
    s = t["cab"] & flank  # door behind the window
    m.seam(t, s, np.where(z[s] < 0.560, np.abs(y[s] - 1.440), 9), "flap")
    s = t["cab"] & up
    m.seam(t, s, np.abs(y[s] - 1.395), "flap")

    # --- Missile: dark, a paler second stage with streaks, dust that has settled on the shoulder of the first one.
    tank.skin(t, t["missile"], "nod_dark", -9, 13, wear=0.7, rust=0.0, rain=0.7)
    tank.skin(t, t["stage"], "nod_main", -1, 14, wear=0.8, rain=1.6)
    tank.skin(t, t["nose"], "nod_main", -8, 15, wear=0.8, rain=1.0)
    tank.skin(t, t["collar"], "machinery", -8, 16)
    tank.skin(t, t["duct"], "machinery", -4, 17, wear=0.5)
    tank.skin(t, t["claw"], "machinery", -14, 18, wear=0.6, black=True)
    tank.skin(t, t["bell"], "machinery", -2, 19, wear=0)
    # Olive drab below, as in the cutscene; bare grey above.
    m.retint(t, t["missile duct"], to=(100, 7.5))
    s = t["missile"]
    a = np.degrees(np.arctan2(z[s] - SHOT, x[s]))
    m.seam(t, s, np.min([np.abs(y[s] - v) for v in (-1.330, -0.180)], axis=0), "vehicle")
    dust = step(0.42, 0.62, noise(p[s], (5, 5, 5), 4, 24)) * step(0.46, 0.14, np.abs(y[s] + 0.05)) * step(0.0, 0.6, n[s, 2])
    t.col[s] = mix(t.col[s], rgb(110, 92, 58), 0.50 * dust)
    lid = np.where(np.abs(n[s, 0]) > 0.35, np.minimum(np.minimum(y[s] + 0.930, -0.610 - y[s]), 0.075 - np.abs(z[s] - SHOT - 0.030)), -9)
    m.seam(t, s, lid, "flap")
    m.darken(t, s, -5 * (lid > 0))
    m.darken(t, s, 12 * step(-1.930, -2.090, y[s] + 0.08 * (noise(p[s], 14, 3, 25) - 0.5)))
    s = t["stage"]
    m.seam(t, s, np.where(np.abs(n[s, 0]) > 0.3, np.minimum(np.abs(y[s] - 1.180), 9), 9), "flap")
    s = t["nose"]
    m.seam(t, s, np.abs(y[s] - 1.860), "flap")
    m.darken(t, s, 15 * step(2.040, 2.075, y[s]))  # heat shield of the tip

    m.finish(t, t["frame guard cab rib deck engine bracket tube rod leg foot drum generator missile stage nose collar duct bell"], 0.4)
    t.metal[t["leg rod bracket"]] = 0.3

    # --- Black: straps of the drums, grilles of generator and engine, slots of the cab's face, mouth of the engine bell.
    s = t["drum"]
    strap = np.min([np.abs(y[s] - v) for pair in DRUMS for v in (pair[0] - 0.066, pair[1] + 0.066)], axis=0)
    nod.nod_black(t, s, 0.85 * step(0.024, 0.018, strap))
    t.h[s] += 0.006 * step(0.026, 0.020, strap)
    s = t["generator"] & up
    nod.nod_slot(t, s, ((y[s] - 1.115) / 0.048 % 1 - 0.5) * 0.048, np.minimum(0.112 - ax[s], 0.150 - np.abs(np.abs(y[s] - 1.115) - 0.0) - 0.3 * (ax[s] < 0.018)), 0.014, 0.010)
    s = t["engine"] & up
    nod.nod_slot(t, s, ((y[s] / 0.052) % 1 - 0.5) * 0.052, np.minimum(0.100 - ax[s], np.minimum(y[s] + 0.400, 0.010 - y[s])), 0.015, 0.010)
    # Black ports round the second stage and in front of the tail, as in the voxel model.
    for part, middle, count in (("stage", 0.945, 6), ("missile", -1.930, 6)):
        s = t[part]
        a = np.degrees(np.arctan2(z[s] - SHOT, x[s]))
        nod.nod_black(t, s, step(0.030, 0.025, np.maximum(np.abs(y[s] - middle), np.abs((a / 360 * count) % 1 - 0.5) * 360 / count / 57.3 * 0.19)))
    s = t["bell"] & (n[:, 1] < -0.3)
    nod.nod_black(t, s, 1.0)
    s = t["frame"] & (z < 0.225)
    nod.nod_black(t, s, 0.8)

    # --- Windows: the raked windscreen in two panes, one large window on each side, as in the cutscene.
    s = t["cab"] & (n[:, 1] > 0.5) & (n[:, 2] > 0.5)
    low = (z[s] - 0.350) / 0.240
    teal(t, s, np.minimum(np.minimum(ax[s] - 0.022, 0.312 - ax[s]), np.minimum(z[s] - 0.375, 0.560 - z[s]) * 1.3), low, lit)
    s = t["cab"] & flank
    front = 1.885 - (z[s] - 0.350) * 0.875 - y[s]  # runs along the raked front of the cab
    teal(t, s, np.minimum(np.minimum(y[s] - 1.480, front), np.minimum(z[s] - 0.335, 0.545 - z[s])), (z[s] - 0.335) / 0.210, lit)

    # --- The owner's colour: ladder, end plate, hubs.
    for part, tone, seed in (("rail", 21, 1), ("rung", 21, 2), ("endplate", 18, 3)):
        tank.enamel(t, t[part], tone, seed, chips=chips(t.p[t[part]], RUBBED))
    s = t["rail"] & flank
    m.darken(t, s, 11 * step(0.0085, 0.0045, np.min([np.abs(y[s] - v) for v in (-1.420, -0.560, 0.300)], axis=0)))
    s = t["endplate"] & (n[:, 1] < -0.6)
    tank.sign(t, s, x[s], z[s] - SHOT + 0.030, 0.400, worn=0.35, tone=215)
    s = t["cab"] & up
    tank.sign(t, s, -x[s], 1.560 - y[s], 0.290, worn=0.35, tone=215)

    # --- Lights.
    s = t["lamp"]
    tank.skin(t, s, "machinery", -10, 31, wear=0)
    f = s & (n[:, 1] > 0.6)
    tank.lens(t, f, np.maximum(np.abs(ax[f] - 0.262) * 0.72, np.abs(z[f] - 0.322)), 0.034, (244, 250, 255), (226, 240, 255))
    s = t["tail"]
    core = step(0.0, 0.010, np.minimum(0.050 - np.abs(ax[s] - 0.285), 0.028 - np.abs(z[s] - 0.430))) * (n[s, 1] < -0.5)
    t.col[s], t.glow[s], t.rough[s] = mix(np.broadcast_to(rgb(30, 14, 13), (len(core), 3)), rgb(150, 20, 13), core), rgb(170, 18, 10) * core[:, None], 0.3
    s = t["beacon"]
    core = step(0.606, 0.622, z[s])
    t.col[s], t.glow[s], t.rough[s] = mix(np.broadcast_to(rgb(34, 14, 13), (len(core), 3)), rgb(200, 36, 24), core), rgb(225, 26, 14) * core[:, None], 0.25

    # --- Wheels: black tyres, hubs in the owner's colour.
    s = t["tyre hub"]
    t.ao[s] = np.maximum(t.ao[s], 0.7)  # they turn, so no side of them stays in the shade
    axle = np.array(AXLES)[np.argmin(np.abs(y[s][:, None] - np.array(AXLES)[None]), axis=1)]
    dy, dz = y[s] - axle, z[s] - WHEEL_R
    r, a = np.hypot(dy, dz), np.degrees(np.arctan2(dz, dy))
    tyre = t["tyre"][s]
    rubber = mix(rgb(30, 29, 28), rgb(50, 46, 42), noise(p[s], 14, 4, 52))
    cleat = step(0.28, 0.36, np.abs(((a + 160 * np.abs(ax[s] - WHEEL_X)) / 24) % 1 - 0.5)) * step(0.140, 0.150, r)
    mud = step(0.48, 0.66, noise(p[s], 9, 4, 53)) * step(0.105, 0.150, r)
    rubber = mix(rubber * (1 - 0.55 * cleat[:, None]), rgb(84, 66, 44), 0.55 * mud * (1 - 0.5 * cleat))
    tank.enamel(t, t["hub"], 19, 4, chips=0.0)
    bolt = step(0.013, 0.009, np.hypot(r - 0.056, ((a % 72) - 36) / 57.3 * r)) + step(0.006, 0.003, np.abs(r - 0.084))
    hub = t.col[s] * (1 - 0.75 * np.clip(bolt, 0, 1))[:, None]
    t.col[s] = np.where(tyre[:, None], rubber, hub)
    t.rough[s], t.metal[s] = np.where(tyre, 0.92, t.rough[s]), np.where(tyre, 0.0, t.metal[s])
    t.h[s] -= 0.006 * cleat * tyre

    # Dust and mud from below.
    s = t["guard frame leg foot rib blade cab"]
    w = 0.40 * step(0.34, 0.08, z[s] + 0.22 * (noise(p[s], 9, 4, 42) - 0.5)) * step(0.36, 0.58, noise(p[s], 6, 3, 43) + 0.06)
    t.col[s] = mix(t.col[s], rgb(86, 68, 46), w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)


def paint(t, variant):
    t.p = t.p / K
    paint_truck(t)
