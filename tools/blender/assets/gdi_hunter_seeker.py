"""GDI Hunter-Seeker droid, 1.2 m high without its antenna. Front is +Y.

After Westwood's renders of the droid in flight (sand and forest pictures): a long, flat, curved head with a lamp eye on either
cheek and a raised plate on its back, a tilted ring fan behind it, a camera cluster on a double stalk with antennas, a thin dark
telescopic neck, and a small cup a third as wide as the top is long, pointed at the bottom, with four thrusters and three thin probe wires.
nod_hunter_seeker.py builds its darker cousin from the same parts."""
import math

from gdi_titan import darken, metals, print_on

NAME = "gdi_hunter_seeker"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_hunter_seeker_art.tres"
SIZE = 1024
GRADE = (5, 0.85, 1.06)  # see paint_lib.grade
PARTS = ["hull", "limb", "team", "steel", "dark", "gun", "eye", "lens", "jet", "tail"]
FAN, TILT = (0, -0.375, 0.880), 24
LEGS = {"leg0": 0, "leg1": 120, "leg2": 240}


def shell(y, low, high, hx):
    """Cross-section of the head: flat chin, upright cheeks, rounded back."""
    c, h = (low + high) / 2, (high - low) / 2
    pts = [(-0.72, -1), (0.72, -1), (1, -0.50), (1, 0.05), (0.80, 0.62), (0.40, 1), (-0.40, 1), (-0.80, 0.62), (-1, 0.05), (-1, -0.50)]
    return [(-u * hx, y, c + v * h) for u, v in pts]


def lens(b, at, turn, r, part="eye", deep=0.030, segs=10):
    """Round eye in a rim, looking along +Y before it is turned."""
    with b.at(loc=at, rot=turn), b.at(rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(r * 1.22, -deep, "gun"), (r * 1.22, 0.012, "gun"), (r, 0.014, part), (r * 0.6, 0.026, part), (0, 0.030, part)], segs)


def arc(r, z, a0, a1, n):
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), z) for i in range(n + 1)]


def plates(b, profile, count, gap, part, depth=0.022, segs=4, first=0.0):
    """Curved plates round the body: profile [(radius, z)] from the bottom up, each closed at its edges and on top."""
    span = 360 / count
    for k in range(count):
        a0, a1 = first + k * span + gap / 2, first + (k + 1) * span - gap / 2
        outer = [[b.bm.verts.new(p) for p in arc(r, z, a0, a1, segs)] for r, z in profile]
        inner = [[b.bm.verts.new(p) for p in arc(max(r - depth, 0.002), z, a0, a1, segs)] for r, z in profile]
        for j in range(len(profile) - 1):
            for i in range(segs):
                b.face((outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i]), part[j] if isinstance(part, list) else part)
            b.face((inner[j][0], outer[j][0], outer[j + 1][0], inner[j + 1][0]), "dark")
            b.face((outer[j][-1], inner[j][-1], inner[j + 1][-1], outer[j + 1][-1]), "dark")
            b._seam(outer[j][0], outer[j + 1][0])
            b._seam(outer[j][-1], outer[j + 1][-1])
        for i in range(segs):
            b.face((outer[-1][i], outer[-1][i + 1], inner[-1][i + 1], inner[-1][i]), "limb")
            b._seam(outer[-1][i], outer[-1][i + 1])


def thruster(b, r, z, size, cover="limb"):
    """Elbow that leaves the body on +Y and ends in a nozzle that points down."""
    s = size
    b.tube([(0, r - 0.05, z + 0.010), (0, r + 0.55 * s, z + 0.012), (0, r + 1.15 * s, z - 0.30 * s), (0, r + 1.28 * s, z - 0.85 * s)], [0.92 * s, s, s, 0.98 * s], 8, cover, cap=True)
    b.lathe((0, r + 1.30 * s, z), [(0.60 * s, -1.95 * s, "gun"), (0.98 * s, -2.05 * s, "steel"), (0.80 * s, -0.80 * s, "steel")], 8)
    with b.at(loc=(0, r + 1.30 * s, z - 1.94 * s), rot=(180, 0, 0)):
        b.lathe((0, 0, 0), [(0.70 * s, 0, "jet"), (0, 0.004, "jet")], 8)


def neck(b):
    b.tube([(0, 0, 0.470), (0, 0, 0.655)], 0.078, 10, "dark", cap=True)
    b.lathe((0, 0, 0), [(0.088, 0.560, "gun"), (0.088, 0.590, "gun")], 10)
    b.bone = "head"
    b.tube([(0, 0, 0.560), (0, 0, 0.800)], 0.061, 10, "steel")
    for a in (20, 140, 260):
        with b.at(rot=(0, 0, a)):
            b.box((0, 0.063, 0.700), (0.034, 0.020, 0.20), "dark")


def fan(b, at, rot, k, hull, bone, upper="limb"):
    """Ring fan with a turning rotor; k is its size."""
    b.bone = "head"
    with b.at(loc=at, rot=rot):
        b.lathe((0, 0, 0), [(r * k, z * k, part) for r, z, part in ((0.128, -0.062, hull), (0.156, -0.056, hull), (0.164, 0.010, hull), (0.156, 0.058, upper), (0.130, 0.056, "dark"), (0.126, -0.062, "dark"))], 14)
        for a in (30, 150, 270):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            b.beam((0, 0, -0.040 * k), (0.130 * k * c, 0.130 * k * s, -0.039 * k), 0.020 * k, 0.020 * k, "gun")
    b.bone = bone
    with b.at(loc=at, rot=rot):
        b.lathe((0, 0, 0), [(r * k, z * k, part) for r, z, part in ((0.036, -0.030, "gun"), (0.036, 0.018, "steel"), (0.020, 0.040, "lens"), (0, 0.046, "lens"))], 8)
        for a in range(0, 360, 60):
            with b.at(rot=(0, 0, a)):
                low = [(0.025, -0.012, -0.012), (0.120, -0.026, -0.018), (0.120, 0.024, 0.012), (0.025, 0.010, 0.006)]
                b.prism([tuple(v * k for v in q) for q in low], [(x * k, y * k, (z + 0.006) * k) for x, y, z in low], "steel", floor=True)
    b.bone = "head"


def fan_and_camera(b, ring=True):
    """Ring fan behind the head, the camera on its double stalk, and the arm under the head that carries both."""
    from asset_lib import rect

    b.bone = "head"
    b.loft([rect(0, -0.005, 0.755, 0.088, 0.090, 0.03), rect(0, 0.010, 0.800, 0.112, 0.150, 0.04), rect(0, 0.010, 0.850, 0.112, 0.150, 0.04)], "dark")
    b.beam((0, -0.080, 0.822), (0, -0.265, 0.858), 0.100, 0.062, "gun")
    b.beam((0, -0.060, 0.868), (0, -0.250, 0.882), 0.070, 0.050, "limb")
    if ring:
        fan(b, FAN, (TILT, 0, 0), 1.0, "hull", "rotor")
    for s in (-1, 1):
        b.beam((0.042 * s, -0.150, 0.880), (0.036 * s, -0.262, 1.120), 0.030, 0.048, "limb")
    b.tube([(0, -0.170, 0.870), (0, -0.235, 1.010)], 0.021, 6, "steel")
    b.tube([(-0.062, -0.262, 1.112), (0.062, -0.262, 1.112)], 0.030, 6, "dark", cap=True)
    b.beam((0, -0.300, 1.118), (0, -0.120, 1.140), 0.046, 0.044, "limb")
    b.tube([(0.030, -0.285, 1.120), (0.032, -0.300, 1.420)], [0.007, 0.004], 4, "steel", cap=True)
    b.tube([(-0.030, -0.285, 1.120), (-0.032, -0.345, 1.330)], [0.007, 0.004], 4, "steel", cap=True)
    b.bone = "camera"
    with b.at(loc=(0, -0.085, 1.150), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0, -0.060, "gun"), (0.042, -0.054, "gun"), (0.064, 0.012, "gun"), (0.066, 0.062, "steel"), (0.052, 0.064, "lens"), (0, 0.082, "lens")], 10)
    b.box((0.045, -0.075, 1.150), (0.09, 0.034, 0.030), "dark", floor=True)
    for x, z, r in ((0.098, 1.150, 0.034), (-0.052, 1.216, 0.025)):
        with b.at(loc=(x, -0.070, z), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0, -0.036, "gun"), (r, -0.032, "gun"), (r, 0.034, "steel"), (r * 0.8, 0.036, "lens"), (0, 0.044, "lens")], 8)


def leg(b, a, top, foot):
    with b.at(rot=(0, 0, a)):
        b.tube([(0, 0.030, top), (0, foot, 0.004)], [0.009, 0.0045], 4, "steel", cap=True)


def plate(b, y0, y1, z, hx, part):
    """Arched plate that floats a little above the back of the head."""
    from asset_lib import rect_y

    d = y1 - y0
    b.loft([rect_y(0, y0, z - 0.012, hx * 0.55, 0.007), rect_y(0, y0 + 0.14 * d, z - 0.001, hx * 0.92, 0.011), rect_y(0, y0 + 0.45 * d, z + 0.012, hx, 0.012),
            rect_y(0, y0 + 0.80 * d, z + 0.004, hx * 0.92, 0.011), rect_y(0, y1, z - 0.012, hx * 0.55, 0.007)], part)
    b.box((0, (y0 + y1) / 2, z - 0.020), (hx * 1.2, d * 0.6, 0.050), "dark")


BODY = [(0.074, 0.236), (0.108, 0.304), (0.141, 0.396), (0.162, 0.483), (0.169, 0.539), (0.164, 0.568)]


def shape(b, variant):
    b.bone = "base"
    # Slim body: four plates over a dark core, a solid tip, an open rim round the neck.
    plates(b, BODY, 4, 7, "hull")
    b.lathe((0, 0, 0), [(0, 0.160, "gun"), (0.030, 0.165, "limb"), (0.058, 0.196, "limb"), (0.082, 0.242, "limb"), (0.056, 0.246, "dark"), (0.090, 0.304, "dark"), (0.123, 0.396, "dark"),
                        (0.144, 0.483, "dark"), (0.148, 0.548, "dark"), (0.138, 0.548, "dark"), (0.128, 0.500, "gun"), (0, 0.500, "gun")], 16)
    for a in (45, 135, 225, 315):
        with b.at(rot=(0, 0, a)):
            thruster(b, 0.112, 0.342, 0.049)
    for a in (-22, 158):
        lens(b, (0.155 * math.sin(math.radians(-a)), 0.155 * math.cos(math.radians(a)), 0.470), (-13, 0, a), 0.026, "lens", 0.02, 8)
    b.box((0, 0.146, 0.545), (0.062, 0.062, 0.080), "limb", taper=0.008)
    neck(b)
    for name, a in LEGS.items():
        b.bone = name
        leg(b, a, 0.200, 0.160)
    b.bone = "head"
    b.loft([shell(-0.205, 0.866, 0.892, 0.036), shell(-0.130, 0.850, 0.920, 0.092), shell(-0.020, 0.836, 0.950, 0.138), shell(0.120, 0.806, 0.975, 0.160), shell(0.260, 0.776, 0.980, 0.166),
            shell(0.375, 0.762, 0.958, 0.158), shell(0.450, 0.760, 0.912, 0.130), shell(0.485, 0.768, 0.860, 0.090)], "hull")
    plate(b, 0.050, 0.360, 0.996, 0.098, "team")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            lens(b, (0.130, 0.424, 0.858), (4, 0, -52), 0.052, deep=0.045)
            b.box((0.129, 0.340, 0.930), (0.018, 0.018, 0.014), "tail", yaw=-20)
            b.prism([(0.080, -0.060, 0.846), (0.142, 0.020, 0.846), (0.142, 0.020, 0.880), (0.080, -0.060, 0.890)],
                    [(0.150, -0.215, 0.862), (0.166, -0.190, 0.862), (0.166, -0.190, 0.874), (0.150, -0.215, 0.876)], "limb")
    fan_and_camera(b)
    b.bm.normal_update()


JOINTS = {"base": (None, (0, 0, 0.45)), "head": ("base", (0, 0, 0.62)), "camera": ("head", (0, -0.120, 1.140)), "rotor": ("head", FAN),
          **{n: ("base", (0, 0, 0.200)) for n in LEGS}}


def spin(turns, x=TILT, y=0):
    """Turns a fan round its tilted axle."""
    from mathutils import Matrix

    tilt = Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X")
    e = (tilt @ Matrix.Rotation(math.tau * turns, 3, "Z") @ tilt.inverted()).to_euler("XYZ")
    return (0, 0, 0), tuple(math.degrees(v) for v in e)


def fold(pose, degrees):
    """Lifts (positive) the thin legs out of the way, back and up."""
    for n, a in LEGS.items():
        r = math.radians(a)
        pose[n] = ((0, 0, 0), (degrees * math.cos(r), degrees * math.sin(r), 0))
    return pose


def idle(t):
    """Floats, looks left and right; the camera looks the other way."""
    a = math.tau * t
    look = 16 * math.sin(a)
    return fold({"base": ((0, 0, 0.030 + 0.022 * math.sin(2 * a)), (1.6 * math.sin(2 * a + 1), 1.6 * math.sin(a), 0)), "head": ((0, 0, 0), (1.5 * math.sin(2 * a), 0, look)),
                 "camera": ((0, 0, 0), (0, 0, -1.8 * look)), "rotor": spin(8 * t)}, 0)


def move(t):
    """Leans into the flight."""
    a = math.tau * t
    return fold({"base": ((0, 0, 0.050 + 0.014 * math.sin(a)), (-14 + 1.2 * math.sin(a + 1), 2.4 * math.sin(a), 0)), "head": ((0, 0, 0), (9, 0, 3 * math.sin(a + 0.6))),
                 "camera": ((0, 0, 0), (4 * math.sin(a), 0, 10 * math.sin(a))), "rotor": spin(4 * t)}, -22)


CLIPS = {"idle": (4.0, idle), "move": (1.2, move)}


def shared(t, eye, eye_glow):
    """Metals, lenses and neck."""
    from paint_lib import line

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    metals(t)
    for name, k in (("eye", 1.0), ("lens", 0.75)):
        s = t[name]
        shade = np.clip(0.62 + 0.55 * n[s, 2], 0.35, 1.1)[:, None]
        t.col[s], t.rough[s], t.metal[s], t.glow[s] = np.minimum(eye * shade, 1), 0.08, 0.0, eye_glow * k * shade
    s = t["steel"] & (np.hypot(x, y) < 0.10) & (z > 0.5) & (z < 0.8)
    t.col[s] *= 0.55
    s = t["dark"] & (np.hypot(x, y) < 0.12) & (z > 0.48) & (z < 0.67)
    darken(t, s, line(z[s], 0.030, 0.008), 0.55, 0.004)


def paint(t, variant):
    from paint_lib import armour, line, mix, noise, rgb, stamp, step, team_paint, text_mask

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    armour(t, t["hull"], rgb(188, 142, 66), 0.9, 0.9, 1.6)
    armour(t, t["limb"], rgb(132, 98, 50), 0.9, 0.8, 1.6)
    # Olive streaks run down the paint, as on the renders.
    s = t["hull limb"]
    run = noise(p[s], (34, 34, 5), 3, 71)
    t.col[s] = mix(t.col[s], rgb(96, 78, 42), 0.42 * step(0.50, 0.72, run))
    shared(t, rgb(168, 214, 240), rgb(74, 138, 180))
    team_paint(t, t["team"], 0.88, 0.70)
    s = t["jet"]
    t.col[s], t.rough[s], t.glow[s] = rgb(150, 215, 245), 0.4, rgb(90, 180, 240)
    # Number on the cheeks, a dark mouth line, serial number on the front plate of the body.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.45) & (y > 0) & (z > 0.70)
    print_on(t, s, stamp(text_mask("12"), 0.5 + (y[s] - 0.215) * np.sign(x[s]) / 0.155, (z[s] - 0.822) / 0.115))
    s = t["hull"] & (y > 0.30) & (z > 0.70)
    darken(t, s, line(z[s] - 0.790, 9, 0.010) * (np.abs(x[s]) < 0.2), 0.6, 0.004)
    a, r = np.degrees(np.arctan2(y, x)), np.hypot(x, y)
    s = t["hull"] & (z < 0.6)
    darken(t, s, line(z[s] - 0.515, 9, 0.010), 0.6, 0.004)
    m = stamp(text_mask("35-AB1"), 0.5 + ((a[s] + 135) % 180 - 90) / 52, (z[s] - 0.432) / 0.050)
    print_on(t, s, m)
    t.col[s] *= (1 - 0.45 * step(0.38, 0.26, z[s]))[:, None]
