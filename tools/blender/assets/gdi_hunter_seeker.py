"""GDI Hunter-Seeker droid, 1.25 m high. Front is +Y.

After Westwood's renders of the droid in flight (sand and snow pictures) and the sidebar icon: a long, flat, curved head with a lamp eye on either
cheek and a raised plate on its back, a tilted ring fan behind it, cameras on a stalk, a dark telescopic neck in a cup with a wide open rim,
pointed at the bottom, with four stout thrusters. The antennas and probe wires of the renders are thinner than a pixel in the game: left out.
nod_hunter_seeker.py builds its darker cousin from the same parts."""
import math

from kit import prune

NAME = "gdi_hunter_seeker"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_hunter_seeker_art.tres"
SIZE = 512
AO_IN_COLOUR = 0.0
SHARP = 38
PARTS = ["hull", "limb", "cup", "team", "steel", "dark", "gun", "eye", "lens", "jet", "blade"]
FAN, TILT = (0, -0.385, 0.885), 24
CAMERA = (0, -0.110, 1.165)


def shell(y, low, high, hx):
    """Cross-section of the head: flat chin, upright cheeks, rounded back."""
    c, h = (low + high) / 2, (high - low) / 2
    pts = [(-0.72, -1), (0.72, -1), (1, -0.50), (1, 0.05), (0.80, 0.62), (0.40, 1), (-0.40, 1), (-0.80, 0.62), (-1, 0.05), (-1, -0.50)]
    return [(-u * hx, y, c + v * h) for u, v in pts]


def lens(b, at, turn, r, part="eye", deep=0.030, segs=10, rim=1.30):
    """Round eye, a little domed, in a dark rim, looking along +Y before it is turned."""
    with b.at(loc=at, rot=turn), b.at(rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(r * rim, -deep, "gun"), (r * rim, 0.012, "gun"), (r * 0.98, 0.016, "gun"), (r * 0.95, 0.006, part), (r * 0.6, 0.018, part), (0, 0.024, part)], segs)


def thruster(b, r, z, size, cover="limb"):
    """Stout elbow that leaves the body on +Y and ends in a nozzle that points down; the nozzle is wider than the elbow and laps over its end."""
    s = size
    b.tube([(0, r - 0.06, z + 0.012), (0, r + 0.60 * s, z + 0.012), (0, r + 1.20 * s, z - 0.35 * s), (0, r + 1.32 * s, z - 0.95 * s)], [0.95 * s, 1.05 * s, 1.05 * s, s], 8, cover)
    b.lathe((0, r + 1.34 * s, z), [(0.0, -1.74 * s, "jet"), (0.88 * s, -1.86 * s, "jet"), (0.98 * s, -1.86 * s, "steel"), (1.10 * s, -0.95 * s, "steel"), (0.92 * s, -0.72 * s, "steel")], 8)


def neck(b):
    b.lathe((0, 0, 0), [(0.092, 0.470, "gun"), (0.092, 0.660, "gun"), (0.066, 0.664, "gun")], 10)
    b.bone = "head"
    b.lathe((0, 0, 0), [(0.066, 0.560, "steel"), (0.066, 0.780, "steel")], 10)
    b.bone = "base"


def fan(b, at, rot, k, hull, bone, upper):
    """Ring fan with four broad blades on a bone of their own; k is its size."""
    b.bone = "head"
    with b.at(loc=at, rot=rot):
        b.lathe((0, 0, 0), [(r * k, z * k, part) for r, z, part in ((0.128, -0.066, hull), (0.160, -0.060, hull), (0.170, 0.010, hull), (0.162, 0.060, upper), (0.128, 0.060, "gun"), (0.128, -0.066, "gun"))], 16)
        b.beam((0, -0.130 * k, -0.045 * k), (0, 0.130 * k, -0.045 * k), 0.050 * k, 0.026 * k, "gun")
    b.bone = bone
    with b.at(loc=at, rot=rot):
        b.lathe((0, 0, 0), [(r * k, z * k, "steel") for r, z in ((0.040, -0.030), (0.040, 0.024), (0.022, 0.044), (0, 0.048))], 8)
        for a in range(4):
            pts = [(q * k * math.cos(math.tau * a / 4 + w), q * k * math.sin(math.tau * a / 4 + w), h * k) for q, w, h in ((0.034, -0.45, -0.010), (0.122, -0.34, -0.012), (0.122, 0.34, 0.014), (0.034, 0.45, 0.010))]
            b.face([b.bm.verts.new((u, v, w + 0.003)) for u, v, w in pts], "blade")
            b.face([b.bm.verts.new((u, v, w - 0.003)) for u, v, w in pts[::-1]], "blade")
    b.bone = "head"


def cameras(b, arm="limb"):
    """The arm under the back of the head, the stalk on it and the two cameras."""
    from asset_lib import rect

    b.bone = "head"
    b.loft([rect(0, -0.005, 0.755, 0.100, 0.100, 0.03), rect(0, 0.010, 0.800, 0.124, 0.160, 0.04), rect(0, 0.010, 0.850, 0.124, 0.160, 0.04)], "dark")
    b.beam((0, -0.080, 0.822), (0, -0.265, 0.862), 0.110, 0.074, "gun")
    b.beam((0, -0.130, 0.870), (0, -0.262, 1.140), 0.088, 0.064, arm)
    b.beam((0, -0.300, 1.140), (0, -0.140, 1.160), 0.076, 0.060, arm)
    b.bone = "camera"
    x, y, z = CAMERA
    with b.at(loc=(0, y, z), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0, -0.070, "gun"), (0.050, -0.062, "gun"), (0.078, 0.012, "gun"), (0.078, 0.070, "gun"), (0.060, 0.072, "gun"), (0.058, 0.062, "lens"), (0, 0.076, "lens")], 10)
    with b.at(loc=(0.112, y, z + 0.010), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0, -0.050, "gun"), (0.046, -0.044, "gun"), (0.046, 0.044, "gun"), (0.034, 0.046, "gun"), (0.032, 0.038, "lens"), (0, 0.046, "lens")], 8)
    b.bone = "base"


def plate(b, y0, y1, z, hx, part, skirt=0.034):
    """Arched plate on the back of the head; its rim goes down into the skin by the skirt, so that no gap runs under it."""
    from asset_lib import rect_y

    d, k = y1 - y0, skirt / 2
    b.loft([rect_y(0, y0 + d * at, z + up - k, hx * wide, thick + k) for at, up, wide, thick in ((0, -0.014, 0.60, 0.010), (0.14, -0.001, 0.94, 0.015), (0.45, 0.012, 1, 0.016), (0.80, 0.004, 0.94, 0.015), (1, -0.014, 0.60, 0.010))], part)


def spare(bone, part, normal):
    """Faces of the head that show in a narrow slit between two parts only: prune() would miss them."""
    return bone == "head" and normal.z > -0.1


CUP = [(0.0, 0.120), (0.030, 0.128), (0.072, 0.200), (0.112, 0.300), (0.146, 0.405), (0.168, 0.500)]  # the pointed cup: radius and height


def shape(b, variant):
    b.bone = "base"
    b.lathe((0, 0, 0), [(r, z, "cup") for r, z in CUP] + [(0.176, 0.508, "team"), (0.180, 0.566, "team"), (0.156, 0.570, "gun"), (0.146, 0.500, "gun"), (0.060, 0.498, "gun")], 16)
    for a in (45, 135, 225, 315):
        with b.at(rot=(0, 0, a)):
            thruster(b, 0.106, 0.330, 0.058)
    neck(b)
    b.bone = "head"
    b.loft([shell(-0.205, 0.862, 0.894, 0.042), shell(-0.130, 0.848, 0.922, 0.096), shell(-0.020, 0.836, 0.952, 0.142), shell(0.120, 0.806, 0.978, 0.166), shell(0.260, 0.774, 0.984, 0.174),
            shell(0.375, 0.752, 0.962, 0.168), shell(0.455, 0.744, 0.912, 0.142), shell(0.495, 0.752, 0.850, 0.100)], "hull")
    plate(b, 0.030, 0.350, 0.996, 0.108, "team")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            lens(b, (0.149, 0.432, 0.858), (4, 0, -52), 0.058, deep=0.060, rim=1.13)
    fan(b, FAN, (TILT, 0, 0), 1.06, "hull", "rotor", "limb")
    cameras(b)
    prune(b, keep=("rotor", "jet"), spare=spare, turns=24, ups=(3, 14, 32, 60))
    b.bm.normal_update()


JOINTS = {"base": (None, (0, 0, 0.45)), "head": ("base", (0, 0, 0.62)), "camera": ("head", (0, CAMERA[1] - 0.05, CAMERA[2])), "rotor": ("head", FAN)}


def spin(turns, x=TILT, y=0):
    """Turns a fan round its tilted axle."""
    from mathutils import Matrix

    tilt = Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X")
    e = (tilt @ Matrix.Rotation(math.tau * turns, 3, "Z") @ tilt.inverted()).to_euler("XYZ")
    return (0, 0, 0), tuple(math.degrees(v) for v in e)


def floating(t):
    """Floats, looks left and right; the camera looks the other way."""
    a = math.tau * t
    look = 16 * math.sin(a)
    return {"base": ((0, 0, 0.030 + 0.022 * math.sin(2 * a)), (1.6 * math.sin(2 * a + 1), 1.6 * math.sin(a), 0)), "head": ((0, 0, 0), (1.5 * math.sin(2 * a), 0, look)), "camera": ((0, 0, 0), (0, 0, -1.8 * look))}


def leaning(t):
    """Leans into the flight."""
    a = math.tau * t
    return {"base": ((0, 0, 0.050 + 0.014 * math.sin(a)), (-14 + 1.2 * math.sin(a + 1), 2.4 * math.sin(a), 0)), "head": ((0, 0, 0), (9, 0, 3 * math.sin(a + 0.6))), "camera": ((0, 0, 0), (4 * math.sin(a), 0, 10 * math.sin(a)))}


# The fan turns 24 and 32 degrees from one frame of the clip to the next. Never a step that adds up to 180 degrees (20, 30, 36, 45): the import of the
# engine drops keys, and between two keys half a turn apart the fan would run backwards.
CLIPS = {"idle": (4.0, lambda t: {**floating(t), "rotor": spin(8 * t)}), "move": (1.5, lambda t: {**leaning(t), "rotor": spin(4 * t)})}


def glass(t, name, deep, pale, glow, high=0.5):
    """Lens: dark towards its lower edge, the sky in its upper half, one small light."""
    import numpy as np
    from paint_lib import mix, rgb, step

    s = t[name]
    up = t.n[s, 2]
    t.col[s] = mix(rgb(*deep), rgb(*pale), step(-0.25, 0.45, up))
    t.rough[s], t.metal[s], t.team[s], t.ao[s] = 0.14, 0.0, 0.0, np.maximum(t.ao[s], 0.8)
    t.glow[s] = rgb(*glow) * (0.45 + high * step(-0.3, 0.5, up))[:, None]


def layout(t):
    import materials as m
    import numpy as np
    from gdi_disruptor import letters
    from paint_lib import rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    m.coat(t, t["hull"], "gdi_light", 2)
    m.coat(t, t["limb"], "gdi_main", 2)
    m.coat(t, t["cup"], "gdi_main", 4)
    m.coat(t, t["team"], "team")
    m.coat(t, t["steel"], "steel_dark", -4)
    m.coat(t, t["dark"], "machinery", -10)
    m.coat(t, t["gun"], "machinery", -14)
    m.coat(t, t["blade"], "steel_dark", -14)
    # Head: a seam behind the face, the line of the mouth, the number on both cheeks.
    s = t["hull"] & (y > -0.22) & (z > 0.70)
    m.seam(t, s, y[s] - 0.300 - 0.35 * (z[s] - 0.86), "flap")
    s = t["hull"] & (y > 0.30)
    m.darken(t, s, 24 * step(0.009, 0.004, np.abs(z[s] - 0.792)))
    m.darken(t, s, 7 * step(0.794, 0.786, z[s]))
    s = t["hull"] & (np.abs(n[:, 0]) > 0.45) & (y > -0.02) & (y < 0.27)
    letters(t, s, "12", (y[s] - 0.140) * np.sign(x[s]), z[s] - 0.882, 0.110, worn=0.08, plate=False)
    # Cup: a ring, a flap in front and one behind, darker towards its point.
    s = t["cup"]
    a = (np.degrees(np.arctan2(y[s], x[s])) + 360 + 45) % 90 - 45
    m.seam(t, s, np.where((z[s] > 0.25) & (np.abs(y[s]) > np.abs(x[s])), (np.abs(a) - 27) * math.pi / 180 * np.hypot(x[s], y[s]), 9), "flap")
    m.seam(t, s, z[s] - 0.445, "flap")
    m.darken(t, s, 7 * step(0.30, 0.14, z[s]))
    # Joints of the telescope.
    s = t["gun steel"] & (np.hypot(x, y) < 0.10) & (z > 0.50) & (z < 0.80)
    m.darken(t, s, 14 * step(0.012, 0.006, np.abs(((z[s] - 0.50) / 0.055) % 1 - 0.5) * 0.055))
    glass(t, "eye", (18, 26, 32), (150, 178, 190), (58, 82, 94))
    glass(t, "lens", (14, 22, 30), (112, 146, 164), (30, 48, 58))
    s = t["jet"]
    t.col[s], t.rough[s], t.glow[s], t.metal[s] = rgb(170, 215, 235), 0.4, rgb(96, 170, 214), 0


def worn(t):
    import numpy as np
    from materials_gdi import bare_steel, hull_wear, rain_runs

    z = t.p[:, 2]
    for i, (part, low, k) in enumerate((("hull", 0.5 + 0 * z, 0.62), ("limb", 0.5 + 0 * z, 0.6), ("cup", 0.8 + 0 * z, 0.75), ("team", 0.4 + 0 * z, 0.45))):
        hull_wear(t, t[part], 200 + 30 * i, np.clip(low[t[part]], 0, 1), k)
    s = t["cup"]
    rain_runs(t, s, np.maximum(0.50 - z[s], 0), 0.7, 340, 0.20)
    s = t["hull"] & (np.abs(t.n[:, 2]) < 0.4)
    rain_runs(t, s, np.maximum(0.93 - z[s], 0), 0.45, 344, 0.12)
    bare_steel(t, t["steel"], 360, None, 0.4, 0.4)


TONES = (("hull", "top", -7, 1.16), ("hull", "side", -7, 1.16), ("limb", "all", -11, 1.18), ("cup", "all", -16, 1.18))


def paint(t, variant):
    from gdi_disruptor import dress

    dress(t, layout, "hull limb cup team", "steel dark gun", TONES, worn, light=0.45)
    t.team[t["team"]] = t.team[t["team"]].clip(0, 1)
    t.ao[t["blade"]] = t.ao[t["blade"]].clip(0.8, 1)
    t.rough[t["blade"]], t.metal[t["blade"]] = 0.62, 0.2  # else single blades flash white in the sun
