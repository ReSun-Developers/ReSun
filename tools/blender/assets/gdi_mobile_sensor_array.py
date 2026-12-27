"""Mobile Sensor Array of both sides, 2.3 m long. Front is +Y.

Size, layout and team areas after the original voxel model (LPST, 0.059 m per voxel): cab with a bluish window on the
left, the lying mast on the right, a housing with a sloping front and a thick antenna behind, four track pods under
grey guards. gdi_deployed_sensor_array.py builds the same vehicle anchored, with the mast up."""
import math

from gdi_harvester import clean
from gdi_mcv import guard, outline, paint_tracks, pod

NAME = "gdi_mobile_sensor_array"
FOLDER = "vehicles/gdi"
ART = ("vehicles/gdi_mobile_sensor_array_art.tres", "vehicles/nod_mobile_sensor_array_art.tres")
SIZE = 1024
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
# Names with "mast" belong to the part that is raised.
PARTS = ["hull", "team", "glass", "dark", "steel", "guard", "track", "well", "wheel", "lamp", "tail", "pipe", "leg", "deck",
         "mast", "mast_team", "mast_dark", "mast_steel", "torn", "dish_back", "dish", "feed"]
MAST_PARTS = "mast mast_team mast_dark mast_steel"

POD_X = (0.385, 0.660)
PODS = {"f": (0.020, 1.045), "r": (-1.100, -0.035)}
TRACK_H, ROAD_R = 0.235, 0.075
PIVOT = (0.20, -0.90, 0.62)          # the mast turns around X here
RAM_FOOT, RAM_AT = (0.30, 0.43), 0.63  # (y, z) of the rams' feet; how far from the pivot they hold the mast
RAM_X = (0.095, 0.305)
MAST_X, MAST_Z, HALF, TALL = 0.20, 0.725, 0.155, 0.162


def axle_y(pair, i, wheels=3):
    y0, y1 = PODS[pair]
    return y0 + 0.215 + (y1 - y0 - 0.43) * i / (wheels - 1)


def plate_x(b, line, x0, x1, bevel, part, both=True):
    """Thick plate across X from an outline of (y, z) that runs counter-clockwise seen from +X, its edges bevelled."""
    cy, cz = (sum(p[i] for p in line) / len(line) for i in (0, 1))

    def shrink(x, i):
        out = []
        for y, z in line:
            d = math.hypot(y - cy, z - cz)
            out.append((x, y - (y - cy) / d * i, z - (z - cz) / d * i))
        return out

    layers = [shrink(x0, bevel if both else 0)] + ([shrink(x0 + bevel, 0)] if both else []) + [shrink(x1 - bevel, 0), shrink(x1, bevel)]
    b.loft(layers, part)


def running_gear(b, bone, axles=True):
    for pair, ys in PODS.items():
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                b.bone = bone
                guard(b, POD_X, ys, "guard")
                pod(b, POD_X, ys, TRACK_H, ROAD_R, 3, (lambda i, pair=pair: f"axle_{pair}{i}") if axles else (lambda i: bone))
    b.bone = bone


def hull(b):
    from asset_lib import rect

    b.box((0, -0.03, 0.225), (0.76, 2.10, 0.23), "dark", floor=True)
    # Sill along both sides, end beams that carry the legs.
    for s in (-1, 1):
        b.box((0.360 * s, -0.03, 0.350), (0.055, 2.08, 0.045), "hull", taper=0.010)
    b.prism([(-0.40, 1.00, 0.150), (0.40, 1.00, 0.150), (0.40, 1.055, 0.150), (-0.40, 1.055, 0.150)],
            [(-0.40, 1.00, 0.330), (0.40, 1.00, 0.330), (0.40, 1.045, 0.330), (-0.40, 1.045, 0.330)], "hull", floor=True)
    b.prism([(-0.40, -1.115, 0.150), (0.40, -1.115, 0.150), (0.40, -1.05, 0.150), (-0.40, -1.05, 0.150)],
            [(-0.40, -1.100, 0.330), (0.40, -1.100, 0.330), (0.40, -1.05, 0.330), (-0.40, -1.05, 0.330)], "hull", floor=True)
    # Cab: window band all around, thick roof that hangs over it.
    def level(z, x0, x1, y0, y1, cut=0.035):
        return rect((x0 + x1) / 2, (y0 + y1) / 2, z, (x1 - x0) / 2, (y1 - y0) / 2, cut)

    b.loft([level(0.340, -0.345, 0.030, 0.545, 1.020), level(0.650, -0.345, 0.030, 0.545, 1.020), level(0.690, -0.330, 0.020, 0.560, 1.000),
            level(0.691, -0.312, 0.010, 0.575, 0.985), level(0.845, -0.290, 0.005, 0.585, 0.945)],
           ["hull", "hull", "dark", "glass"], floor=False)
    b.loft([level(0.835, -0.335, 0.030, 0.545, 0.985), level(0.850, -0.352, 0.036, 0.530, 1.015), level(0.895, -0.352, 0.036, 0.530, 1.005),
            level(0.940, -0.290, 0.010, 0.580, 0.930, 0.05)], "hull")
    b.box((-0.155, 0.735, 0.952), (0.17, 0.16, 0.035), "dark", taper=0.02)
    # Plate below the window in the owner's colour, and one on the cab door.
    b.prism([(-0.300, 1.015, 0.435), (-0.020, 1.015, 0.435), (-0.020, 1.045, 0.450), (-0.300, 1.045, 0.450)],
            [(-0.300, 1.015, 0.635), (-0.020, 1.015, 0.635), (-0.020, 1.040, 0.615), (-0.300, 1.040, 0.615)], "team", floor=True)
    # Two lamp housings at the front.
    for x, w in ((-0.205, 0.17), (0.200, 0.17)):
        b.prism([(x - w / 2, 1.03, 0.335), (x + w / 2, 1.03, 0.335), (x + w / 2, 1.135, 0.345), (x - w / 2, 1.135, 0.345)],
                [(x - w / 2, 1.03, 0.430 if x < 0 else 0.500), (x + w / 2, 1.03, 0.430 if x < 0 else 0.500), (x + w / 2, 1.120, 0.425 if x < 0 else 0.470),
                 (x - w / 2, 1.120, 0.425 if x < 0 else 0.470)], "dark", floor=True)
        b.beam((x, 1.120, 0.387), (x, 1.137, 0.387), 0.115, 0.048, "lamp")
    # Low deck behind the cab: hatch, reel, step.
    b.box((-0.155, 0.27, 0.352), (0.35, 0.58, 0.040), "deck")
    b.tube([(-0.290, 0.430, 0.445), (-0.040, 0.430, 0.445)], 0.075, 9, "pipe", cap=True)
    for x in (-0.295, -0.035):
        b.tube([(x - 0.012, 0.430, 0.445), (x + 0.012, 0.430, 0.445)], 0.096, 9, "steel", cap=True)
    # Housing with the sloping front.
    plate_x(b, [(-1.045, 0.340), (0.060, 0.340), (0.050, 0.430), (-0.270, 0.880), (-0.985, 0.880), (-1.045, 0.810)], -0.350, 0.025, 0.028, "hull")
    slope = math.degrees(math.atan2(0.45, -0.32)) - 180
    for at, size in ((0.36, 0.115), (0.72, 0.115)):
        y, z = 0.050 - 0.32 * at, 0.430 + 0.45 * at
        with b.at(loc=(-0.162, y, z), rot=(slope, 0, 0)):
            b.box((0, 0, 0.008), (0.255, size, 0.040), "dark", taper=0.014)
    b.box((-0.165, -0.560, 0.890), (0.21, 0.20, 0.035), "steel", taper=0.022)
    # L-shaped plate on its side in the owner's colour, exhaust grille behind.
    for x0, x1, part, line in ((-0.374, -0.340, "team", [(-0.790, 0.430), (-0.170, 0.430), (-0.170, 0.555), (-0.490, 0.590), (-0.490, 0.745), (-0.790, 0.745)]),):
        lo, hi = [(x1, y, z) for y, z in line], [(x0, y + (0.012 if y < -0.6 else -0.012), z + (0.012 if z < 0.5 else -0.012)) for y, z in line]
        b.prism(hi, lo, part, floor=True)
    b.box((-0.350, -0.915, 0.610), (0.035, 0.150, 0.210), "dark", floor=True)
    # Antenna.
    b.lathe((-0.155, -0.890, 0), [(0.052, 0.870, "steel"), (0.044, 0.925, "steel"), (0.024, 0.940, "dark"), (0.020, 1.250, "dark"), (0.009, 1.265, "dark"),
                                 (0.006, 1.520, "dark"), (0, 1.520, "dark")], 6)
    # Tail: striped locker, lamps.
    b.box((-0.200, -1.105, 0.420), (0.230, 0.100, 0.170), "leg", taper=0.014, floor=True)
    for x in (-0.360, 0.360):
        b.box((x * 0.93, -1.078, 0.362), (0.075, 0.050, 0.064), "dark")
        b.box((x * 0.93, -1.108, 0.366), (0.055, 0.014, 0.044), "tail", floor=True)


def mast_bed(b):
    """What the mast lies on: trestle in front, yoke at the pivot. It stays down."""
    b.loft([[(0.045, 0.360, 0.340), (0.365, 0.360, 0.340), (0.365, 1.010, 0.340), (0.045, 1.010, 0.340)],
            [(0.045, 0.380, 0.490), (0.365, 0.380, 0.490), (0.365, 0.995, 0.490), (0.045, 0.995, 0.490)],
            [(0.075, 0.420, 0.535), (0.335, 0.420, 0.535), (0.335, 0.960, 0.535), (0.075, 0.960, 0.535)]], "hull", floor=False)
    b.box((0.205, 0.690, 0.548), (0.270, 0.060, 0.030), "dark")
    b.box((0.205, -0.32, 0.362), (0.31, 1.36, 0.030), "deck")
    cheek = [(-1.050, 0.340), (-0.720, 0.340), (-0.830, 0.690), (-0.900, 0.715), (-0.970, 0.690)]
    for x0, x1 in ((0.018, 0.043), (0.357, 0.392)):
        b.slab(cheek, "x", x0, x1, "steel")
    b.tube([(0.350, PIVOT[1], PIVOT[2]), (0.412, PIVOT[1], PIVOT[2])], 0.050, 9, "dark", cap=True)
    y, z = RAM_FOOT
    b.box((0.200, y, z - 0.045), (0.300, 0.080, 0.050), "steel", taper=0.010)


def section(y, half, tall, cut):
    """Eight corners from the lower left on, counter-clockwise seen from behind; then turned for a loft towards +Y."""
    x, z, c = MAST_X, MAST_Z, cut
    pts = [(-half + c, -tall), (half - c, -tall), (half, -tall + c), (half, tall - c), (half - c, tall), (-half + c, tall), (-half, tall - c), (-half, -tall + c)]
    return [(x + u, y, z + v) for u, v in pts[::-1]]


def shell(b, stations, part, skip=()):
    """Armour of the mast: stations of (y, half, tall, cut). skip: (layer, side) left open.
    Sides count from -X upper corner on; 4 is the side +X, 5 the lower corner next to it, 6 the under side."""
    rows = [[b.bm.verts.new(p) for p in section(*s)] for s in stations]
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(8):
            j = (i + 1) % 8
            if (k, i) not in skip:
                b.face((lo[i], lo[j], hi[j], hi[i]), part)
        b._seam(lo[2], hi[2])
        b._seam(lo[6], hi[6])
    b.face(rows[-1], part)
    b.face(rows[0][::-1], part)
    for row in (rows[0], rows[-1]):
        for i in range(8):
            b._seam(row[i], row[(i + 1) % 8])
    return [[tuple(v.co) for v in row] for row in rows]


def mast(b, skip=()):
    """The mast as it lies on the vehicle."""
    x, z = MAST_X, MAST_Z
    b.box((x, -0.02, z), (0.23, 2.0, 0.24), "mast_dark", floor=True)
    e = 0.012
    knuckle = ((-1.060, HALF - 0.03, TALL - 0.03, 0.05), (-1.040, HALF, TALL, 0.05), (-0.745, HALF, TALL, 0.05), (-0.730, HALF - e, TALL - e, 0.045))
    main = ((-0.700, HALF - 0.022, TALL - 0.022, 0.045), (-0.685, HALF - 0.008, TALL - 0.008, 0.05), (0.050, HALF - 0.008, TALL - 0.008, 0.05),
            (0.350, HALF - 0.008, TALL - 0.008, 0.05), (0.525, HALF - 0.008, TALL - 0.008, 0.05), (0.540, HALF - 0.022, TALL - 0.022, 0.045))
    head = ((0.570, HALF - 0.012, TALL - 0.012, 0.05), (0.590, HALF + 0.006, TALL + 0.004, 0.055), (0.935, HALF + 0.006, TALL + 0.004, 0.055),
            (0.985, HALF - 0.020, TALL - 0.020, 0.05))
    shell(b, knuckle, "mast")
    rows = shell(b, main, "mast", skip)
    shell(b, head, "mast")
    # Steel clamps over the joints.
    for y in (-0.715, 0.555):
        shell(b, ((y - 0.028, HALF + 0.012, TALL + 0.012, 0.055), (y + 0.028, HALF + 0.012, TALL + 0.012, 0.055)), "mast_steel")
    # Plate in the owner's colour on the outer side, pipes along the lower edge and on the back.
    b.prism([(x + HALF - 0.02, -0.640, 0.600), (x + HALF + 0.014, -0.625, 0.612), (x + HALF + 0.014, -0.045, 0.612), (x + HALF - 0.02, -0.030, 0.600)],
            [(x + HALF - 0.02, -0.640, 0.775), (x + HALF + 0.014, -0.625, 0.763), (x + HALF + 0.014, -0.045, 0.763), (x + HALF - 0.02, -0.030, 0.775)], "mast_team", floor=True)
    for y in (-0.36, 0.16, 0.44):
        if y > 0.4 or not skip:
            b.box((x, y, z + TALL), (0.17, 0.10, 0.035), "mast_steel", taper=0.016)
    b.box((x, 0.770, z + TALL + 0.006), (0.19, 0.22, 0.040), "mast_dark", taper=0.022)
    # Eye for the rams on the under side, closed shutter at the tip.
    b.box((x, PIVOT[1] + RAM_AT, z - TALL + 0.002), (0.25, 0.070, 0.030), "mast_steel", floor=True)
    with b.at(loc=(x, 0.984, z), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.112, -0.01, "mast_dark"), (0.112, 0.016, "mast_dark"), (0.090, 0.024, "mast_dark"), (0.070, 0.006, "mast_dark"), (0, 0.006, "mast_dark")], 10)
    return rows


def ram_line(lift):
    """Feet and eyes of the rams with the mast raised by `lift` degrees: length and angle in the plane of (y, z)."""
    a = math.radians(lift)
    u, v = RAM_AT, MAST_Z - TALL - PIVOT[2]
    y = PIVOT[1] + u * math.cos(a) - v * math.sin(a) - RAM_FOOT[0]
    z = PIVOT[2] + u * math.sin(a) + v * math.cos(a) - RAM_FOOT[1]
    return math.hypot(y, z), math.atan2(z, y)


CYLINDER, STAGE = 0.54, 0.56


def rams(b, lift, bones=(None, None, None)):
    """Cylinder and two stages; those that are inside the cylinder with the mast down are left out then."""
    length, a = ram_line(lift)
    first, _ = ram_line(0)
    last, _ = ram_line(90)
    slide = 0.42 * (length - first) / (last - first)
    at = lambda x, s: (x, RAM_FOOT[0] + s * math.cos(a), RAM_FOOT[1] + s * math.sin(a))  # noqa: E731
    for x in RAM_X:
        parts = [(0.0, CYLINDER, 0.036, "steel", 8)]
        parts += [(slide, slide + STAGE, 0.026, "pipe", 7), (length - 0.51, length, 0.018, "steel", 6)] if lift else [(length - 0.10, length, 0.018, "steel", 6)]
        for (s0, s1, r, part, n), bone in zip(parts, bones):
            if bone:
                b.bone = bone
            b.tube([at(x, s0), at(x, s1)], r, n, part, cap=True)


LEG_X, LEG_Y, LEG_LONG = 0.360, {1: 1.085, -1: -1.140}, 0.300
LEG_UP, FOOT_UP = 0.050, 0.120  # how much higher they are when folded


def legs(b, out, bone=None):
    """Four legs on hinges at the end beams; folded in front of the beam or standing beside the tracks."""
    for sy in (1, -1):
        for sx in (1, -1):
            turn = 0.0 if out else 180.0 - 10.0
            if bone:
                b.bone = "leg_" + bone(sx, sy)
            with b.at(mirror=sx < 0):
                with b.at(loc=(LEG_X, LEG_Y[sy], 0 if out else LEG_UP), rot=(0, 0, sy * (10 + turn))):
                    b.beam((0.0, 0, 0.215), (LEG_LONG, 0, 0.190), 0.062, 0.070, "leg")
                    b.tube([(0, 0, 0.155), (0, 0, 0.265)], 0.042, 7, "steel", cap=True)
            if bone:
                b.bone = "foot_" + bone(sx, sy)
            with b.at(mirror=sx < 0):
                with b.at(loc=(LEG_X, LEG_Y[sy], 0 if out else LEG_UP + FOOT_UP), rot=(0, 0, sy * (10 + turn))):
                    b.prism([(LEG_LONG - 0.038, -0.034, 0.02), (LEG_LONG + 0.034, -0.034, 0.02), (LEG_LONG + 0.034, 0.034, 0.02), (LEG_LONG - 0.038, 0.034, 0.02)],
                            [(LEG_LONG - 0.030, -0.028, 0.225), (LEG_LONG + 0.026, -0.028, 0.225), (LEG_LONG + 0.026, 0.028, 0.225), (LEG_LONG - 0.030, 0.028, 0.225)], "steel")
                    b.prism([(LEG_LONG - 0.075, -0.060, 0), (LEG_LONG + 0.065, -0.060, 0), (LEG_LONG + 0.065, 0.060, 0), (LEG_LONG - 0.075, 0.060, 0)],
                            [(LEG_LONG - 0.055, -0.045, 0.034), (LEG_LONG + 0.050, -0.045, 0.034), (LEG_LONG + 0.050, 0.045, 0.034), (LEG_LONG - 0.055, 0.045, 0.034)],
                            "steel", floor=True)


def shape(b, variant):
    running_gear(b, "tracks")
    b.bone = "body"
    hull(b)
    mast_bed(b)
    legs(b, False)
    rams(b, 0)
    b.bone = "mast"
    mast(b)


JOINTS = {"tracks": (None, (0, 0, 0.1)), "body": (None, (0, 0, 0.25)), "mast": ("body", PIVOT),
          **{f"axle_{p}{i}": (None, (0, axle_y(p, i), ROAD_R + 0.030)) for p in PODS for i in range(3)}}


def idle(t):
    a = math.tau * t
    return {"body": ((0, 0, 0.0025 * math.sin(8 * a)), (0, 0.25 * math.sin(6 * a), 0)), "mast": ((0, 0, 0), (0.12 * (1 + math.sin(6 * a + 1)), 0, 0))}


def move(t):
    """6 turns of the road wheels at 3.6 m/s."""
    a = math.tau * t
    pose = {"body": ((0, 0, 0.008 * math.sin(2 * a)), (0.9 * math.sin(a), 0.6 * math.sin(2 * a + 1), 0)),
            "mast": ((0, 0, 0), (0.35 * (1 + math.sin(2 * a - 0.8)), 0, 0)), "tracks": ((0, 0, 0.0025 * math.sin(3 * a)), (0, 0, 0))}
    for name in JOINTS:
        if name.startswith("axle"):
            pose[name] = ((0, 0, 0), (-2160 * t, 0, 0))
    return pose


CLIPS = {"idle": (4.0, idle), "move": (0.8, move)}


def paint(t, variant):
    """Works in the coordinates of the vehicle with the mast down, also for the deployed model."""
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)

    def darken(sel, mask, amount=0.65, depth=0.003):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    ochre = rgb(204, 154, 72)
    s = t["hull mast leg"]
    clean(t, s, ochre)
    t.col[s] = mix(t.col[s], rgb(222, 184, 110), 0.30 * step(0.45, 0.72, noise(p[s], 5, 3, 61)))
    team_paint(t, t["team mast_team"], 0.88, 0.68)
    clean(t, t["guard"], rgb(106, 107, 108))
    metal(t, t["dark mast_dark"], rgb(52, 52, 54), 0.9, 0.6, 0.4)
    metal(t, t["steel mast_steel"], rgb(142, 143, 144), 0.9, 0.48, 0.5)
    metal(t, t["deck"], rgb(88, 84, 78), 0.9, 0.65, 0.35)
    metal(t, t["pipe"], rgb(96, 82, 72), 0.9, 0.5, 0.5)
    # Guards: grip strips.
    s = t["guard"] & (n[:, 2] > 0.8) & (z > 0.345)
    for y0, y1 in PODS.values():
        near = s & (y > y0) & (y < y1)
        mid = (y0 + y1) / 2 - 0.04
        darken(near, line(y[near] - mid, 0.050, 0.016) * step(0.18, 0.172, np.abs(y[near] - mid)) * step(0.050, 0.044, np.abs(ax[near] - 0.498)), 0.5, 0.004)
    # Cab: glass with posts, door outline, slots under the roof.
    s = t["glass"]
    t.col[s] = mix(rgb(24, 30, 42), rgb(96, 108, 138), step(0.70, 0.84, z[s])) * (0.9 + 0.2 * noise(p[s], 18, 2, 51))[:, None]
    t.rough[s] = 0.12
    front = np.abs(n[s, 1]) > 0.7
    post = np.where(front, step(0.011, 0.007, np.abs(x[s] + 0.152)), step(0.012, 0.008, np.abs(y[s] - 0.735)))
    post = np.maximum(post, (np.minimum(np.abs(n[s, 0]), np.abs(n[s, 1])) > 0.35) * 1.0)
    t.col[s], t.rough[s] = mix(t.col[s], ochre * 0.7, post), mix(t.rough[s], 0.6, post)
    s = t["hull"] & (n[:, 0] < -0.8) & (y > 0.55) & (z < 0.66)
    darken(s, outline(y[s], z[s], 0.765, 0.505, 0.125, 0.115, 0.02, 0.006), 0.6)
    darken(s, step(0.010, 0.007, np.maximum(np.abs(y[s] - 0.675) / 2.2, np.abs(z[s] - 0.52))), 0.8)
    s = t["team"] & (n[:, 1] > 0.7)
    darken(s, line(z[s] - 0.535, 0.040, 0.014) * step(0.090, 0.080, np.abs(x[s] + 0.160)) * step(0.050, 0.044, np.abs(z[s] - 0.535)), 0.7, 0.005)
    # Trestle under the mast: side panel and stripes.
    s = t["hull"] & (n[:, 0] > 0.8) & (y > 0.35) & (z > 0.35)
    band = (np.abs(z[s] - 0.462) < 0.020) & (noise(p[s], 26, 3, 41) < 0.76)
    stripe = ((y[s] + z[s]) / 0.080) % 1 < 0.5
    warn = np.where(stripe[:, None], rgb(27, 26, 25), rgb(226, 176, 46))
    t.col[s] = np.where(band[:, None], warn, t.col[s])
    # Housing: slats on the slope, grille, outline on its roof.
    s = t["dark"] & (n[:, 1] > 0.4) & (n[:, 2] > 0.3) & (x < 0.0) & (y < 0.06)
    t.col[s] *= 1.4
    darken(s, line(z[s], 0.026, 0.012) * step(0.115, 0.108, np.abs(x[s] + 0.162)), 0.8, 0.007)
    s = t["dark"] & (n[:, 0] < -0.8) & (y < -0.8)
    t.col[s] *= 1.4
    darken(s, line(z[s], 0.030, 0.014) * step(0.064, 0.058, np.abs(y[s] + 0.915)), 0.85, 0.008)
    s = t["steel"] & (n[:, 2] > 0.8) & (y < -0.45) & (y > -0.66) & (z > 0.88)
    darken(s, line(x[s] + 0.165, 0.032, 0.013) * step(0.060, 0.052, np.abs(y[s] + 0.560)), 0.75, 0.005)
    s = t["hull"] & (n[:, 2] > 0.8) & (y < -0.3) & (z > 0.85)
    darken(s, outline(x[s], y[s], -0.162, -0.355, 0.115, 0.050, 0.015, 0.006), 0.55)
    # Mast: one outlined cover on each segment, bolts beside the clamps, louvres in the head.
    s = t["mast"] & (np.abs(n[:, 0]) > 0.8)
    darken(s, outline(y[s], z[s], 0.305, MAST_Z, 0.180, 0.075, 0.02, 0.006), 0.5)
    darken(s, outline(y[s], z[s], -0.900, MAST_Z, 0.095, 0.075, 0.02, 0.006), 0.5)
    vent = line(z[s] - MAST_Z, 0.034, 0.014) * step(0.110, 0.102, np.abs(y[s] - 0.765)) * step(0.070, 0.062, np.abs(z[s] - MAST_Z))
    darken(s, vent, 0.8, 0.007)
    s = t["mast"] & (np.abs(n[:, 2]) > 0.8)
    darken(s, outline(x[s], y[s], MAST_X, -0.100, 0.085, 0.170, 0.02, 0.006) * (z[s] > MAST_Z), 0.45)
    s = t["mast_steel"]
    band = (np.abs(y[s] - 0.555) < 0.024) & (noise(p[s], 26, 3, 44) < 0.78)
    stripe = ((x[s] + y[s] + z[s]) / 0.075) % 1 < 0.5
    t.col[s] = np.where(band[:, None], np.where(stripe[:, None], rgb(27, 26, 25), rgb(226, 176, 46)), t.col[s])
    s = t["mast_team"] & (n[:, 0] > 0.8)
    darken(s, outline(y[s], z[s], -0.335, 0.6875, 0.255, 0.052, 0.015, 0.007), 0.4)
    # Locker at the tail and the legs: stripes.
    s = t["leg"]
    legs_ = np.abs(y[s]) > 1.055
    stripe = ((x[s] + z[s]) / 0.085) % 1 < 0.5
    worn = noise(p[s], 24, 3, 43) < 0.76
    locker = (np.abs(x[s] + 0.2) < 0.13) & (z[s] > 0.33) & (n[s, 1] < -0.7)
    t.col[s] = np.where((legs_ & locker & stripe & worn)[:, None], rgb(27, 26, 25), t.col[s])
    s = t["pipe"] & (y > 0.30) & (x < 0.0)
    darken(s, line(x[s], 0.022, 0.009), 0.6, 0.005)
    s = t["deck"]
    darken(s, line(y[s], 0.045, 0.014), 0.35, 0.003)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(255, 250, 232), rgb(255, 244, 210), 0.2
    s = t["tail"]
    t.col[s], t.glow[s], t.rough[s] = rgb(190, 24, 16), rgb(220, 26, 14), 0.25
    paint_tracks(t, TRACK_H, [axle_y(q, i) for q in PODS for i in range(3)], ROAD_R)
    s = t["team hull steel dark guard leg"]
    dust = step(0.42, 0.12, z[s] + 0.16 * (noise(p[s], 7, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(122, 98, 68), 0.42 * dust * (1 - 0.5 * t.team[s]))
