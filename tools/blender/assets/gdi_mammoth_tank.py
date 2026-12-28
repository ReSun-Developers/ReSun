"""GDI Mammoth Tank, 2.4 m long and 1.6 m wide without its guns. Front is +Y.

Layout, sizes and lamps after the original voxel model (4TNK), a little larger: four track pods under heavy fenders,
broad sloping turret with two guns, a rocket pod at each side, two whip antennas."""
import math

from gdi_hover_mlrs import BROWN, OLIVE, SAND, coat, field, owner, sign
from gdi_titan import darken, metals, mud, plate, print_on, warning

NAME = "gdi_mammoth_tank"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_mammoth_tank_art.tres"
SIZE = {"": 1024, "turret": 1024}
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
VARIANTS = ("", "turret")
PARTS = ["hull", "limb", "team", "steel", "dark", "gun", "track", "wheel", "lamp", "tail", "mouth", "warhead", "glass"]

RING = (0, -0.12, 0.655)
MUZZLE = 1.86
# The rocket pods turn with the cannons but have a muzzle of their own, so they are a socket without a model.
SOCKETS = [("main", "turret", RING, MUZZLE, True, (-0.21, 0, 0.18)), ("tusk", None, RING, 0.0, True, (-0.665, 0, 0.275))]
POD_X, POD_Y = 0.605, 0.615
PODS = {"fr": (1, 1), "fl": (-1, 1), "rr": (1, -1), "rl": (-1, -1)}
WHEEL_Y, WHEEL_Z, WHEEL_R = 0.345, 0.172, 0.135


def pod(b, name):
    """Track with two large wheels and a small one, under a fender. Built around x = POD_X, y = 0."""
    from asset_lib import rect_y

    side, along = PODS[name]
    x = POD_X
    b.bone = f"pod_{name}"
    with b.at(loc=(0, POD_Y * along, 0), mirror=side < 0):
        r = WHEEL_R + 0.037
        loop = [(-WHEEL_Y - 0.02, 0.0), (WHEEL_Y + 0.02, 0.0)]
        loop += [(WHEEL_Y + r * math.cos(math.radians(a)) + 0.01, WHEEL_Z + r * math.sin(math.radians(a))) for a in (-48, -8, 35, 75)]
        loop += [(-y, z) for y, z in loop[:1:-1]]
        plate(b, loop, x - 0.155, x + 0.132, 0.015, "track")
        for y in (-0.115, 0.115):
            with b.at(loc=(x + 0.112, y, 0.120), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.085, 0.0, "wheel"), (0.085, 0.040, "wheel"), (0, 0.030, "wheel")], 9)
        # Fender: a thick lid, bevelled along the outside and falling at both ends.
        def lid(y, low, high, grow=0.0):
            return [(x + 0.185 - grow, y, low), (x - 0.165, y, low), (x - 0.165, y, high), (x + 0.125 - grow, y, high), (x + 0.185 - grow, y, high - 0.065)]

        out, back = (1, -1) if along > 0 else (-1, 1)
        ends = {1: [(0.500, 0.265, 0.625, 0), (0.590, 0.300, 0.520, 0.01), (0.612, 0.330, 0.480, 0.03)], -1: [(-0.520, 0.265, 0.625, 0), (-0.545, 0.285, 0.605, 0.02)]}
        front, rear = ends[1], ends[-1]
        if along < 0:
            front, rear = [(-y, *v) for y, *v in ends[-1]], [(-y, *v) for y, *v in ends[1]]
        b.loft([lid(*e) for e in rear[::-1] + front], "hull")
        # Skirt in the owner's colour, bolted on the outside.
        skirt = [(-0.440, 0.330), (-0.360, 0.215), (0.360, 0.215), (0.440, 0.330), (0.440, 0.480), (0.395, 0.525), (-0.395, 0.525), (-0.440, 0.480)]
        plate(b, skirt, x + 0.140, x + 0.215, 0.018, "team")
        for y in (0.43 * along,):
            b.box((x - 0.02, y - 0.235 * along, 0.640), (0.200, 0.200, 0.035), "limb", taper=0.012)
        if along < 0:
            b.box((x + 0.01, -0.600, 0.415), (0.150, 0.035, 0.065), "tail", floor=True)
    for i, y in enumerate((WHEEL_Y, -WHEEL_Y)):
        b.bone = f"wheel_{name}{i}"
        with b.at(loc=(0, POD_Y * along + y, 0), mirror=side < 0), b.at(loc=(x + 0.105, 0, WHEEL_Z), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(WHEEL_R, 0.0, "wheel"), (WHEEL_R, 0.042, "wheel"), (0.085, 0.022, "wheel"), (0, 0.052, "wheel")], 10)


def body(b):
    from asset_lib import rect_y

    b.bone = "hull"
    b.loft([rect_y(0, -1.150, 0.400, 0.360, 0.130, 0.03), rect_y(0, -1.090, 0.405, 0.405, 0.200, 0.04), rect_y(0, 0.560, 0.405, 0.415, 0.225, 0.04),
            rect_y(0, 0.950, 0.370, 0.405, 0.160, 0.04), rect_y(0, 1.130, 0.330, 0.380, 0.085, 0.03)], "hull")
    # Axles to the pods.
    for y in (POD_Y, -POD_Y):
        b.box((0, y, 0.34), (0.98, 0.34, 0.20), "dark", floor=True)
    b.lathe((RING[0], RING[1], 0), [(0.400, 0.610, "dark"), (0.400, 0.652, "dark"), (0.340, 0.655, "dark")], 16)
    # Nose: driver's hatch with a slit, tow hooks, lamps.
    b.prism([(-0.150, 0.600, 0.600), (0.150, 0.600, 0.600), (0.130, 0.850, 0.535), (-0.130, 0.850, 0.535)],
            [(-0.120, 0.630, 0.665), (0.120, 0.630, 0.665), (0.105, 0.800, 0.620), (-0.105, 0.800, 0.620)], "limb")
    b.loft([rect_y(0, 1.060, 0.330, 0.300, 0.060, 0.02), rect_y(0, 1.165, 0.325, 0.285, 0.050, 0.02)], "hull")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.box((0.215, 1.185, 0.250), (0.060, 0.080, 0.060), "steel", floor=True, taper=0.012)
            b.loft([rect_y(0.275, 0.820, 0.545, 0.075, 0.055, 0.012), rect_y(0.275, 0.985, 0.525, 0.085, 0.062, 0.014), rect_y(0.275, 1.000, 0.525, 0.075, 0.052, 0.012)], "dark")
            b.loft([rect_y(0.275, 0.995, 0.525, 0.062, 0.040, 0.010), rect_y(0.275, 1.010, 0.525, 0.056, 0.034, 0.010)], "lamp")
            # Exhausts at the end of the engine deck.
            b.tube([(0.300, -0.880, 0.650), (0.300, -1.080, 0.665), (0.300, -1.200, 0.700)], 0.050, 8, "gun", cap=True)
    b.prism([(-0.215, -1.080, 0.600), (0.215, -1.080, 0.600), (0.215, -0.640, 0.620), (-0.215, -0.640, 0.620)],
            [(-0.190, -1.050, 0.650), (0.190, -1.050, 0.650), (0.190, -0.660, 0.665), (-0.190, -0.660, 0.665)], "limb")
    b.box((0, -1.160, 0.410), (0.560, 0.050, 0.210), "mouth", floor=True)
    for name in PODS:
        pod(b, name)


def turret(b):
    """Origin on the ring, y and z from there."""
    from asset_lib import rect_y

    def ring(z, back, w0, y0, w1, y1, y2, front, w2):
        """Outline: back edge, broad middle, narrower front."""
        half = [(w0, back), (w1, y0), (w1, y1), (w2, front)]
        return [(x, y, z) for x, y in half] + [(-x, y, z) for x, y in half[::-1]]

    b.loft([ring(0.0, -0.560, 0.330, -0.400, 0.450, 0.200, 0, 0.520, 0.330), ring(0.075, -0.690, 0.370, -0.480, 0.520, 0.240, 0, 0.620, 0.370),
            ring(0.130, -0.690, 0.370, -0.480, 0.520, 0.235, 0, 0.600, 0.365), ring(0.345, -0.600, 0.270, -0.430, 0.355, 0.090, 0, 0.290, 0.265),
            ring(0.375, -0.570, 0.240, -0.410, 0.325, 0.075, 0, 0.255, 0.240)], "hull")
    # Box at the back in the owner's colour.
    b.loft([rect_y(0, -0.800, 0.185, 0.235, 0.080, 0.02), rect_y(0, -0.775, 0.190, 0.260, 0.105, 0.025), rect_y(0, -0.560, 0.200, 0.260, 0.120, 0.025)], "team", cap=False)
    # Cupola with a glass band, loader's hatch and sight.
    b.lathe((-0.130, -0.080, 0.365), [(0.140, 0.0, "limb"), (0.135, 0.040, "glass"), (0.120, 0.075, "limb"), (0.125, 0.085, "limb"), (0.095, 0.110, "limb"), (0, 0.110, "limb")], 12)
    b.lathe((0.165, -0.200, 0.365), [(0.110, 0.0, "limb"), (0.110, 0.030, "limb"), (0.090, 0.042, "limb"), (0, 0.042, "limb")], 10)
    b.loft([rect_y(0.150, 0.060, 0.400, 0.055, 0.050, 0.012), rect_y(0.150, 0.190, 0.392, 0.055, 0.050, 0.012)], "dark", top="glass")
    # Mantlet and guns.
    b.loft([rect_y(0, 0.300, 0.200, 0.365, 0.120, 0.03), rect_y(0, 0.610, 0.175, 0.365, 0.105, 0.03), rect_y(0, 0.655, 0.175, 0.340, 0.085, 0.03)], "dark")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            x, z = 0.210, 0.180
            b.loft([rect_y(x, 0.560, z + 0.01, 0.118, 0.118, 0.03), rect_y(x, 0.610, z + 0.005, 0.128, 0.128, 0.035), rect_y(x, 0.930, z, 0.098, 0.098, 0.028),
                    rect_y(x, 0.965, z, 0.080, 0.080, 0.025)], "hull")
            c = [(0.940, 0.066, "gun"), (1.130, 0.066, "gun"), (1.130, 0.088, "hull"), (1.290, 0.088, "hull"), (1.290, 0.056, "gun"), (1.690, 0.052, "gun"),
                 (1.690, 0.074, "gun"), (MUZZLE, 0.074, "gun"), (MUZZLE, 0.044, "mouth"), (MUZZLE - 0.09, 0.040, "mouth"), (MUZZLE - 0.09, 0, "mouth")]
            with b.at(loc=(x, 0, z), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(r, y, part) for y, r, part in c], 10)
            # Rocket pod: leans out and points up a little.
            b.beam((0.400, -0.230, 0.215), (0.560, -0.230, 0.235), 0.240, 0.140, "dark")
            with b.at(loc=(0.665, -0.250, 0.270), rot=(5, 10, 0)):
                b.loft([rect_y(0, -0.330, 0, 0.095, 0.125, 0.03), rect_y(0, -0.290, 0, 0.128, 0.165, 0.035), rect_y(0, 0.240, 0, 0.128, 0.165, 0.035),
                        rect_y(0, 0.255, 0, 0.112, 0.148, 0.030)], ["dark", "dark", "steel"], top="steel")
                b.loft([rect_y(0, -0.150, 0, 0.140, 0.177, 0.038), rect_y(0, 0.060, 0, 0.140, 0.177, 0.038)], "team")
                for i in (-1, 1):
                    for k in (-1, 0, 1):
                        with b.at(loc=(0.052 * i, 0.253, 0.092 * k), rot=(-90, 0, 0)):
                            b.lathe((0, 0, 0), [(0.032, 0.0, "warhead"), (0.024, 0.028, "warhead"), (0, 0.042, "warhead")], 6)
            y = -0.500 if s > 0 else -0.470
            b.tube([(0.270, y, 0.31), (0.270, y, 0.44), (0.270, y - 0.05, 1.06)], [0.020, 0.010, 0.005], 4, "gun", cap=True)


def shape(b, variant):
    (turret if variant else body)(b)
    b.bm.normal_update()


JOINTS = {"hull": (None, (0, 0, 0.35))}
for _n, (_s, _a) in PODS.items():
    JOINTS[f"pod_{_n}"] = (None, (POD_X * _s, POD_Y * _a, WHEEL_Z))
    for _i, _y in enumerate((WHEEL_Y, -WHEEL_Y)):
        JOINTS[f"wheel_{_n}{_i}"] = (f"pod_{_n}", (POD_X * _s, POD_Y * _a + _y, WHEEL_Z))
# 6 cells of speed are 3.6 m/s: two turns of the wheels in one clip.
SECONDS = 2 * math.tau * (WHEEL_R + 0.037) / 3.6


def idle(t):
    hum = math.sin(math.tau * 6 * t)
    return {"hull": ((0, 0, 0.0018 * hum), (0, 0.15 * math.sin(math.tau * 5 * t), 0))}


def move(t):
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.004 * math.sin(a)), (0.35 * math.sin(a + 0.6), 0.3 * math.sin(a), 0))}
    for i, (n, (_, along)) in enumerate(PODS.items()):
        # The pods follow the ground one after the other; no pod sinks into it.
        rock = 1.3 * math.sin(a + (0 if along > 0 else -1.8) + 1.2 * (i % 2))
        pose[f"pod_{n}"] = ((0, 0, 0.55 * math.sin(math.radians(abs(rock)))), (rock, 0, 0))
        for w in (0, 1):
            pose[f"wheel_{n}{w}"] = ((0, 0, 0), (-720 * t, 0, 0))
    return pose


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 7)
    pose = {"hull": ((0, -0.035 * kick, 0), (1.3 * kick, 0, 0))}
    for n, (_, along) in PODS.items():
        pose[f"pod_{n}"] = ((0, -0.018 * kick, 0.012 * kick * (along > 0)), (1.0 * kick * (along > 0), 0, 0))
    return pose


CLIPS = {"idle": (2.0, idle), "move": (SECONDS, move), "fire": (0.5, fire)}


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, text_mask

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T.copy()
    # Every armour part has its own tone: turret and fenders lighter, the hull between them darker.
    if variant:
        sleeve = t["hull"] & (np.abs(x) > 0.07) & (y > 0.54)
        coat(t, t["hull"] & ~sleeve)
        coat(t, sleeve, SAND)
    else:
        fender = t["hull"] & (np.abs(x) > 0.43)
        coat(t, fender & (y > 0), (178, 140, 68))
        coat(t, fender & (y < 0), (164, 128, 60))
        coat(t, t["hull"] & ~fender, OLIVE)
    coat(t, t["limb"], BROWN)
    metals(t)
    owner(t, t["team"])
    s = t["mouth"]
    t.col[s], t.rough[s], t.metal[s] = rgb(22, 22, 24), 0.8, 0.25
    s = t["warhead"]
    t.col[s], t.rough[s] = rgb(150, 34, 26) * (0.85 + 0.3 * noise(p[s], 30, 2, 71))[:, None], 0.4
    s = t["glass"]
    t.col[s], t.rough[s], t.metal[s] = rgb(20, 28, 36), 0.35, 0.0

    def closed(sel, u, v, hu, hv, r=0.03, width=0.008, amount=0.55):
        """One outline with round corners around u = v = 0."""
        out = np.hypot(np.maximum(np.abs(u) - hu + r, 0), np.maximum(np.abs(v) - hv + r, 0))
        darken(t, sel, line(out - r, 9, width), amount)

    if variant:
        # Roof: outline of the engine-side plate, seams of the sleeves.
        s = t["hull"] & (n[:, 2] > 0.8) & (z > 0.36)
        closed(s, x[s], y[s] + 0.17, 0.275, 0.205)
        s = t["hull"] & (np.abs(x) > 0.1) & (y > 0.60) & (y < 0.95) & (n[:, 2] > 0.7)
        darken(t, s, step(0.030, 0.022, np.abs(np.abs(x[s]) - 0.21)) * line(y[s], 0.055, 0.020) * step(0.68, 0.69, y[s]) * step(0.86, 0.85, y[s]), 0.85, 0.006)
        s = t["gun"] & (y > 1.70)
        darken(t, s, line(y[s] - 1.775, 9, 0.034) * (np.abs(n[s, 2]) < 0.6), 0.85, 0.006)
        # Face of the rocket pods: dark tubes around the noses.
        for side in (-1, 1):
            s = t["steel"] & (x * side > 0.5) & (y > -0.1)
            c, k = math.cos(math.radians(10)), math.sin(math.radians(10))
            u, v = x[s] * side - 0.665, z[s] - 0.292
            u, v = u * c - v * k, u * k + v * c
            r = np.hypot(np.abs(u) - 0.052, v - 0.092 * np.clip(np.rint(v / 0.092), -1, 1))
            darken(t, s, (r < 0.041).astype(np.float32), 0.92, 0.004)
        s = t["team"] & (y < -0.55)
        w = s & (n[:, 1] < -0.7)
        darken(t, w, line(z[w], 0.042, 0.014) * (np.abs(x[w]) < 0.17) * (z[w] > 0.13) * (z[w] < 0.25), 0.75, 0.006)
        s = t["dark"] & (n[:, 1] > 0.5) & (y > 0.6)
        darken(t, s, line(z[s], 0.050, 0.012), 0.5)
        field(t, t["hull limb team"], RING[2])
        return
    # Tracks: links across the belt, darker sides, worn steel on the pads.
    s = t["track"]
    metal(t, s, rgb(66, 62, 58), 1.2, 0.7, 0.35)
    local = np.where(y[s] > 0, y[s] - POD_Y, y[s] + POD_Y)
    end = np.abs(local) > WHEEL_Y
    around = np.where(end & (np.abs(n[s, 2]) < 0.9), np.arctan2(z[s] - WHEEL_Z, np.abs(local) - WHEEL_Y) * 0.172, local)
    belt = np.abs(n[s, 0]) < 0.5
    darken(t, s, line(around, 0.060, 0.022) * belt, 0.75, 0.012)
    darken(t, s, line(around, 0.060, 0.020) * ~belt, 0.5, 0.006)
    r = np.hypot(np.maximum(np.abs(local) - WHEEL_Y, 0), z[s] - WHEEL_Z)
    t.col[s] *= (1 - 0.75 * step(0.138, 0.128, r) * ~belt)[:, None]
    # Wheels: steel with five holes, coordinates around their axles.
    s = t["wheel"]
    metal(t, s, rgb(128, 122, 112), 1.0, 0.5, 0.6)
    local = np.where(y[s] > 0, y[s] - POD_Y, y[s] + POD_Y)
    q, v = np.abs(local) - WHEEL_Y, z[s] - WHEEL_Z
    r, a = np.hypot(q, v), np.degrees(np.arctan2(v, np.sign(local) * q))
    big = np.abs(local) > 0.205
    hole = np.hypot(r - 0.062, ((a + 36) % 72 - 36) * np.radians(1) * 0.062) < 0.017
    t.col[s] *= (1 - 0.85 * (hole & big) - 0.45 * line(r - 0.110, 9, 0.010) * big)[:, None]
    # Skirts: closed outline, bolts at the corners, number in front.
    s = t["team"] & (np.abs(n[:, 0]) > 0.8)
    local, v = np.where(y[s] > 0, y[s] - POD_Y, y[s] + POD_Y), z[s] - 0.370
    bolt = np.hypot(np.abs(local) - 0.350, v - 0.095) < 0.013
    darken(t, s, bolt.astype(np.float32), 0.55, -0.003)
    m = stamp(text_mask("04"), 0.5 + local * np.sign(x[s]) / 0.26, (z[s] - 0.275) / 0.195) * (y[s] > 0)
    print_on(t, s, m)
    t.team[s] *= 1 - 0.9 * m
    s = s & (y < 0)
    sign(t, s, (y[s] + POD_Y) * np.sign(x[s]), z[s] - 0.370, 0.275)
    # Fenders: slots on the outer bevel of the rear ones, stripes on the front edges.
    s = t["hull"] & (np.abs(x) > 0.43) & (n[:, 1] > 0.35) & (y > 1.10)
    warning(t, s, x[s] + 0.6 * z[s], z[s] > 0.482, 0.095)
    s = t["limb"] & (n[:, 2] > 0.8) & (np.abs(x) > 0.43)
    darken(t, s, line(x[s], 0.045, 0.016) * (np.abs(np.abs(x[s]) - 0.585) < 0.075), 0.8, 0.006)
    # Engine deck and radiator.
    s = t["limb"] & (n[:, 2] > 0.7) & (y < -0.6) & (np.abs(x) < 0.25)
    darken(t, s, line(y[s], 0.056, 0.024) * (np.abs(x[s]) < 0.150) * (y[s] > -1.02) * (y[s] < -0.69), 0.88, 0.010)
    s = t["mouth"] & (n[:, 1] < -0.7)
    t.col[s] = mix(rgb(92, 92, 96) * np.ones((s.sum(), 1), np.float32), rgb(14, 14, 15), line(z[s], 0.042, 0.022))
    t.h[s] -= 0.008 * line(z[s], 0.042, 0.022)
    s = t["limb"] & (n[:, 1] > 0.4) & (y > 0.6) & (np.abs(x) < 0.09) & (z > 0.560) & (z < 0.605)
    t.col[s] = rgb(14, 17, 20)
    s = t["hull"] & (n[:, 1] > 0.8) & (y > 1.15) & (np.abs(x) < 0.3)
    warning(t, s, x[s] + 0.8 * z[s], z[s] > 0, 0.085)
    s = t["hull"] & (n[:, 2] > 0.8) & (y < 0.55) & (np.abs(x) < 0.4)
    darken(t, s, line(y[s] + 0.600, 9, 0.010), 0.5)
    field(t, t["hull limb team"], 0, 1.0, 0.56)
    mud(t, t["hull dark limb steel"], 0.34, 0.60)
    mud(t, t["team"], 0.32, 0.40)
    mud(t, t["track wheel"], 0.30, 0.42)
