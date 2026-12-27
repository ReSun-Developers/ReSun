"""GDI Wolverine: an armoured suit, 1.55 m high without its antenna. Front is +Y.

Shapes after Westwood's render of the firing suit: separate plates over dark joints. Overall size after the sprite (SMECH)."""
import math

from gdi_hover_mlrs import MUSTARD, SAND, coat, field, owner, sign, tones
from gdi_titan import darken, metals, mud, print_on

NAME = "gdi_wolverine"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_wolverine_art.tres"
SIZE = 1024
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
PARTS = ["shell", "chest", "collar", "hood", "limb", "shin", "foot", "team", "steel", "dark", "rust", "drum", "face", "gun",
         "belt", "lamp"]

# The body is drawn slim and then widened; the arms move out by as much and grow around the shoulder.
WIDE, DEEP, OUT = 1.08, 1.10, 0.075
LEG_X, HIP, KNEE, ANKLE = 0.245, 0.80, 0.52, 0.15
# The legs are stretched by this and carry the body higher.
LEG = 1.16
UP = HIP * (LEG - 1)
ARM, SHOULDER = 1.24, (0.360, 0.0, 1.150)
ELBOW = (0.462, -0.01, 0.825)
BARREL = 0.800
ON_ARM = {"loc": tuple(c * (1 - ARM) + o for c, o in zip(SHOULDER, (OUT, 0, 0))), "scale": (ARM, ARM, ARM)}


def on_arm(x, y, z, s=1):
    """Where a point drawn on the arm ends up."""
    return tuple(k * (c * ARM + o) for k, c, o in zip((s, 1, 1), (x, y, z), ON_ARM["loc"][:2] + (ON_ARM["loc"][2] + UP,)))

ROOF_FRONT, ROOF_SLOPE = 1.395, 0.34


def roof(y):
    """Height of the hatch, which rises towards the back."""
    return ROOF_FRONT + (0.20 - y) * ROOF_SLOPE


def coffin(z, back, y0, front, y1):
    """Outline with a narrower front: gives the bevelled sides of the chest."""
    return [(-back, y0, z), (back, y0, z), (front, y1, z), (-front, y1, z)]


def ribbon(b, x, path, half, thick, part):
    """Flat band through points of (y, z)."""
    import numpy as np

    pts = [np.array((x, y, z)) for y, z in path]
    side = np.array((half, 0, 0))
    rings = []
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        up = np.cross(d / np.linalg.norm(d), (1.0, 0, 0)) * thick / 2
        rings.append([p - side - up, p + side - up, p + side + up, p - side + up])
    b.loft(rings, part)


def torso(b):
    from asset_lib import rect

    b.bone = "torso"
    with b.at(scale=(WIDE, DEEP, 1)):
        b.loft([rect(0, -0.02, 0.80, 0.19, 0.17), rect(0, -0.01, 1.22, 0.27, 0.22)], "dark")
        # Chest: a coffin lid, wide at the top, with bevelled sides.
        b.loft([coffin(0.785, 0.138, 0.13, 0.098, 0.215), coffin(0.805, 0.152, 0.13, 0.110, 0.230),
                coffin(1.225, 0.226, 0.18, 0.182, 0.300)], "chest")
        # Collar that hangs over the chest, and the hatch above it.
        b.loft([rect(0, 0.03, 1.213, 0.245, 0.275), rect(0, 0.03, 1.228, 0.268, 0.300), rect(0, 0.025, 1.290, 0.252, 0.275)], "collar")
        low, mid = rect(0, 0.01, 1.285, 0.240, 0.280, 0.035), rect(0, 0.005, 1.378, 0.226, 0.248, 0.045)
        top = [(x, y, roof(y)) for x, y, _ in rect(0, -0.02, 0, 0.186, 0.205, 0.080)]
        b.loft([low, mid, top], "hood")
        for s in (-1, 1):
            b.beam((0.105 * s, 0.03, roof(0.03) + 0.010), (0.105 * s, -0.22, roof(-0.22) + 0.012), 0.040, 0.030, "hood")
        b.beam((0.045, 0.125, roof(0.125) + 0.012), (-0.045, 0.125, roof(0.125) + 0.012), 0.030, 0.022, "steel")
        b.tube([(-0.190, -0.215, 1.475), (0.190, -0.215, 1.475)], 0.055, 8, "dark", cap=True)
        # Shield in front of the hips.
        b.loft([coffin(0.440, 0.062, 0.02, 0.052, 0.130), coffin(0.735, 0.155, 0.00, 0.098, 0.255),
                coffin(0.805, 0.145, 0.00, 0.118, 0.180)], "chest")
        b.box((0, -0.01, 0.76), (0.36, 0.17, 0.14), "dark", floor=True)
        # Pack on the back, in the owner's colour.
        b.loft([rect(0, -0.265, 0.84, 0.150, 0.045, 0.015), rect(0, -0.285, 0.90, 0.175, 0.065, 0.02),
                rect(0, -0.290, 1.20, 0.190, 0.065, 0.02), rect(0, -0.265, 1.265, 0.165, 0.035, 0.015)], "team")
        # Antenna and searchlight.
        b.tube([(0.165, -0.10, 1.48), (0.165, -0.10, 1.56), (0.165, -0.10, 2.20)], [0.018, 0.010, 0.006], 4, "dark", cap=True)
        with b.at(loc=(0.235, 0.0, 1.500), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.0, -0.030, "rust"), (0.036, -0.030, "rust"), (0.056, 0.030, "rust"), (0.043, 0.030, "lamp"),
                                (0.0, 0.018, "lamp")], 10)


def arm_side(b, name, mirror):
    from asset_lib import rect, rect_y

    ex, ez = ELBOW[0], ELBOW[2]
    b.bone = "torso"
    with b.at(scale=(WIDE, DEEP, 1), mirror=mirror):
        # Panel beside the chest: wider at the top, its front edge carries the grab rail.
        b.prism([(0.150, -0.20, 0.785), (0.262, -0.20, 0.785), (0.262, 0.140, 0.785), (0.196, 0.190, 0.785)],
                [(0.210, -0.25, 1.225), (0.350, -0.23, 1.225), (0.350, 0.180, 1.225), (0.276, 0.250, 1.225)], "shell", floor=True)
        b.tube([(0.270, 0.185, 0.975), (0.274, 0.225, 0.985), (0.300, 0.245, 1.130), (0.300, 0.205, 1.142)], 0.012, 5, "steel")
        # Two blocks along the hatch.
        b.beam((0.300, 0.205, 1.280), (0.300, 0.030, 1.330), 0.092, 0.092, "collar")
        b.beam((0.296, 0.010, 1.336), (0.296, -0.215, 1.400), 0.084, 0.084, "collar")
        # Headlight in the front of the first block.
        b.beam((0.300, 0.202, 1.281), (0.300, 0.216, 1.277), 0.074, 0.066, "steel")
        b.beam((0.300, 0.214, 1.2775), (0.300, 0.219, 1.276), 0.058, 0.050, "lamp")
    b.bone = f"arm_{name}"
    with b.at(**ON_ARM, mirror=mirror):
        # Rounded plate over the shoulder.
        def bow(y, lift, wide):
            pts = ((1.070, 0.345), (1.205, 0.345), (1.216, 0.400), (1.188, 0.462), (1.125, 0.508), (1.035, 0.524))
            return [(0.345 + (x - 0.345) * wide, y, 1.035 + (z - 1.035) * (1 - lift)) for z, x in pts]

        b.loft([bow(-0.150, 0.30, 0.90), bow(-0.115, 0.06, 0.98), bow(0.105, 0.0, 1.0), bow(0.150, 0.26, 0.92)], "team")
        b.lathe((0.440, 0, 1.075), [(0.050, -0.115, "limb"), (0.060, -0.085, "limb"), (0.064, -0.02, "limb"), (0.062, 0.03, "limb")], 10)
        b.tube([(0.443, 0, 1.00), (0.460, -0.01, 0.84)], 0.062, 10, "dark")
        for x in (0.384, 0.540):
            b.loft([rect(x, -0.01, 0.76, 0.017, 0.045), rect(x, -0.01, 0.865, 0.017, 0.060, 0.02), rect(x, -0.01, 0.925, 0.013, 0.030, 0.012)], "limb")
    b.bone = f"forearm_{name}"
    with b.at(**ON_ARM, mirror=mirror):
        b.loft([rect_y(ex, -0.165, ez - 0.01, 0.060, 0.062, 0.02), rect_y(ex, -0.125, ez - 0.015, 0.086, 0.090, 0.030),
                rect_y(ex, 0.075, ez - 0.02, 0.086, 0.090, 0.030)], "limb")
        with b.at(loc=(ex, 0, BARREL), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.070, 0.030, "limb"), (0.092, 0.045, "limb"), (0.092, 0.150, "drum"), (0.092, 0.195, "drum"),
                                (0.106, 0.203, "drum"), (0.106, 0.262, "drum"), (0.090, 0.274, "face"), (0.0, 0.274, "face")], 12)
        # Dark plates around the gun, and a sight.
        with b.at(loc=(ex, 0, BARREL), rot=(-90, 22.5, 0)):
            b.lathe((0, 0, 0), [(0.090, 0.050, "dark"), (0.116, 0.066, "dark"), (0.116, 0.150, "dark"), (0.092, 0.168, "dark")], 8)
        b.beam((ex, -0.09, ez + 0.082), (ex, 0.015, ez + 0.088), 0.075, 0.040, "dark")
        b.tube([(ex + 0.085, -0.105, ez + 0.005), (ex + 0.092, 0.040, ez - 0.005)], 0.011, 5, "steel", cap=True)
        b.box((ex + 0.02, -0.215, ez + 0.035), (0.062, 0.070, 0.070), "steel", floor=True, taper=0.008)
        b.box((ex, -0.110, ez - 0.135), (0.105, 0.085, 0.085), "steel", floor=True)
        b.box((ex, 0.115, ez - 0.128), (0.085, 0.050, 0.035), "steel", floor=True)
        ribbon(b, ex, [(-0.110, ez - 0.170), (-0.108, ez - 0.235), (-0.065, ez - 0.295), (0.005, ez - 0.312), (0.075, ez - 0.280),
                       (0.110, ez - 0.210), (0.115, ez - 0.140)], 0.044, 0.024, "belt")
    b.bone = f"gun_{name}"
    with b.at(**ON_ARM, mirror=mirror):
        for i in range(5):
            a = math.tau * (i + 0.25) / 5
            x, z = ex + 0.056 * math.cos(a), BARREL + 0.056 * math.sin(a)
            b.tube([(x, 0.255, z), (x, 0.375, z), (x, 0.376, z), (x, 0.430, z)], [0.017, 0.017, 0.022, 0.022], 6, "gun", cap=True)
        with b.at(loc=(ex, 0, BARREL), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.022, 0.265, "face"), (0.014, 0.300, "face"), (0, 0.302, "face")], 6)


def leg_side(b, name, mirror):
    from asset_lib import rect

    x = LEG_X
    b.bone = f"thigh_{name}"
    with b.at(mirror=mirror):
        b.loft([rect(x, 0.020, 0.575, 0.122, 0.150, 0.025), rect(x, 0.020, 0.600, 0.134, 0.164, 0.030), rect(x, 0.020, 0.800, 0.134, 0.164, 0.030),
                rect(x, 0.010, 0.855, 0.095, 0.115, 0.030)], "limb")
    b.bone = f"shin_{name}"
    with b.at(mirror=mirror):
        b.tube([(x - 0.100, 0.01, KNEE + 0.010), (x + 0.100, 0.01, KNEE + 0.010)], 0.092, 9, "dark", cap=True)
        # Straight plates above a skirt that points forward and back.
        b.loft([rect(x, -0.010, 0.180, 0.135, 0.205, 0.020), rect(x, -0.010, 0.200, 0.146, 0.222, 0.022), rect(x, 0.000, 0.335, 0.124, 0.142, 0.022),
                rect(x, 0.000, 0.470, 0.116, 0.128, 0.022), rect(x, 0.000, 0.490, 0.100, 0.112, 0.020)], "shin")
        b.tube([(x, -0.150, 0.445), (x, -0.200, 0.290)], 0.026, 5, "steel")
        b.tube([(x, 0, 0.10), (x, 0, 0.20)], 0.082, 8, "dark")
    b.bone = f"foot_{name}"
    with b.at(mirror=mirror, scale=(1, 1.2, 1)):
        x = LEG_X + 0.010
        b.loft([rect(x, -0.050, 0.0, 0.142, 0.190, 0.020), rect(x, -0.050, 0.080, 0.142, 0.190, 0.020), rect(x, -0.055, 0.118, 0.112, 0.150, 0.020)],
               "foot", floor=False)
        b.tube([(x - 0.128, 0.158, 0.052), (x + 0.128, 0.158, 0.052)], 0.036, 7, "steel", cap=True)
        for i in (-1, 1):
            c = x + 0.074 * i
            b.prism([(c - 0.058, 0.186, 0), (c + 0.058, 0.186, 0), (c + 0.050, 0.350, 0), (c - 0.050, 0.350, 0)],
                    [(c - 0.044, 0.196, 0.092), (c + 0.044, 0.196, 0.092), (c + 0.036, 0.318, 0.040), (c - 0.036, 0.318, 0.040)], "foot")
            b.beam((c, 0.120, 0.045), (c, 0.200, 0.045), 0.050, 0.040, "steel")
        b.prism([(x - 0.070, -0.310, 0), (x + 0.070, -0.310, 0), (x + 0.080, -0.236, 0), (x - 0.080, -0.236, 0)],
                [(x - 0.050, -0.275, 0.045), (x + 0.050, -0.275, 0.045), (x + 0.060, -0.236, 0.075), (x - 0.060, -0.236, 0.075)], "foot")


def shape(b, variant):
    with b.at(loc=(0, 0, UP)):
        torso(b)
        arm_side(b, "r", False)
        arm_side(b, "l", True)
    with b.at(scale=(1, 1, LEG)):
        leg_side(b, "r", False)
        leg_side(b, "l", True)


def joints():
    out = {"torso": (None, (0, 0, HIP * LEG))}
    for side, s in (("r", 1), ("l", -1)):
        out[f"arm_{side}"] = ("torso", on_arm(0.42, 0, 1.12, s))
        out[f"forearm_{side}"] = (f"arm_{side}", on_arm(*ELBOW, s))
        out[f"gun_{side}"] = (f"forearm_{side}", on_arm(ELBOW[0], 0.2, BARREL, s))
        out[f"thigh_{side}"] = (None, (LEG_X * s, 0, HIP * LEG))
        out[f"shin_{side}"] = (f"thigh_{side}", (LEG_X * s, 0, KNEE * LEG))
        out[f"foot_{side}"] = (f"shin_{side}", (LEG_X * s, 0, ANKLE * LEG))
    return out


JOINTS = joints()
STEP, DROP = 0.56, 0.060


def legs(pose, feet, drop, side_shift=0.0):
    """feet: {side: (forward, lift)}"""
    from rig_lib import leg

    for side, (forward, lift) in feet.items():
        thigh, shin, foot = leg(forward, lift, (HIP - KNEE) * LEG, (KNEE - ANKLE) * LEG, drop)
        pose[f"thigh_{side}"] = ((side_shift, 0, -drop), (thigh, 0, 0))
        pose[f"shin_{side}"] = ((0, 0, 0), (shin, 0, 0))
        pose[f"foot_{side}"] = ((0, 0, 0), (foot, 0, 0))
    return pose


def idle(t):
    wave = math.sin(math.tau * t)
    pose = {"torso": ((0, 0, -0.012 - 0.006 * wave), (0, 0, 2.5 * math.sin(math.tau * t + 0.6))),
            "forearm_r": ((0, 0, 0), (2.5 * wave, 0, 0)), "forearm_l": ((0, 0, 0), (-2 * wave, 0, 0))}
    return legs(pose, {"r": (0, 0), "l": (0, 0)}, 0.012 + 0.006 * wave)


def move(t):
    from rig_lib import stride

    drop = DROP + 0.018 * math.cos(2 * math.tau * t)
    sway = math.sin(math.tau * t)
    swing = math.cos(math.tau * t)
    pose = {"torso": ((0.018 * sway, 0, -drop), (-3, 2.0 * sway, -5 * swing)),
            "arm_r": ((0, 0, 0), (-13 * swing, 0, 0)), "arm_l": ((0, 0, 0), (13 * swing, 0, 0)),
            "forearm_r": ((0, 0, 0), (6 - 4 * swing, 0, 0)), "forearm_l": ((0, 0, 0), (6 + 4 * swing, 0, 0))}
    return legs(pose, {"r": stride(t, STEP, 0.11), "l": stride(t + 0.5, STEP, 0.11)}, drop, 0.018 * sway)


def fire(t):
    kick = abs(math.sin(4 * math.pi * t))
    pose = {"torso": ((0, -0.012 * kick, -0.03), (1.5 * kick, 0, 0))}
    for side, s in (("r", 1), ("l", -1)):
        shake = abs(math.sin(4 * math.pi * t + (0.8 if s < 0 else 0))) * math.sin(math.pi * t)
        pose[f"forearm_{side}"] = ((0, -0.03 * shake, 0), (2 * shake, 0, 0))
        pose[f"gun_{side}"] = ((0, 0, 0), (0, 360 * t * s, 0))
    return legs(pose, {"r": (0, 0), "l": (0, 0)}, 0.03)


def die(t):
    """The knees give way, then it falls on its back."""
    def part(a, b):
        s = min(1.0, max(0.0, (t - a) / (b - a)))
        return s * s
    buckle, fall = part(0.0, 0.45), part(0.35, 1.0)
    tilt = 86 * fall
    down = (0.15 * buckle + 0.32 * fall) * LEG
    pose = {"torso": ((0, -0.10 * fall, -down), (tilt, 0, 6 * fall))}
    for side, s in (("r", 1), ("l", -1)):
        pose[f"arm_{side}"] = ((0, 0, 0), (25 * buckle + 20 * fall, -34 * s * fall, 0))
        pose[f"forearm_{side}"] = ((0, 0, 0), (-20 * fall, 0, 0))
        pose[f"thigh_{side}"] = ((0, -0.10 * fall, -down), (48 * buckle + 12 * fall, -9 * s * fall, 0))
        pose[f"shin_{side}"] = ((0, 0, 0), (-75 * buckle + 40 * fall, 0, 0))
        pose[f"foot_{side}"] = ((0, 0, 0), (27 * buckle - 5 * fall, 0, 0))
    return pose


CLIPS = {"idle": (4.0, idle), "move": (0.6, move), "fire": (0.4, fire), "die": (1.1, die)}


# Neighbouring plates differ in tone; all of them stay lighter than the joints between them.
COLOURS = {"hood": SAND, "collar": MUSTARD, "chest": (186, 148, 74), "shell": (146, 121, 66), "limb": (160, 126, 62), "shin": (170, 134, 66), "foot": (138, 108, 60)}


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, text_mask

    import numpy as np

    p, n = t.p, t.n
    for part, colour in COLOURS.items():
        coat(t, t[part], colour, 0.6)
    x, y, z = p.T.copy()
    # Undo the scales of the shape: from here on its own numbers count.
    arm = t["belt drum gun face"] | (t["limb team steel dark"] & (np.abs(x) > 0.385) & (z > 0.40))
    x[arm] = np.sign(x[arm]) * (np.abs(x[arm]) - ON_ARM["loc"][0]) / ARM
    y[arm], z[arm] = y[arm] / ARM, (z[arm] - UP - ON_ARM["loc"][2]) / ARM
    trunk = ~arm & (t["shell chest collar hood rust"] | (t["team steel dark lamp"] & (z > 0.70)))
    x[trunk], y[trunk] = x[trunk] / WIDE, y[trunk] / DEEP
    z[trunk] -= UP
    z[~arm & ~trunk] /= LEG
    ax = np.abs(x)
    # Shield below the chest, blocks beside the hatch, forearms: a shade of their own.
    s = t["chest collar limb"]
    tones(t, s, np.where(t["chest"][s] & (z[s] < 0.80), 0.84, np.where(t["collar"][s] & (ax[s] > 0.248) & (z[s] > 1.232), 0.86, np.where(arm[s], 0.90, 1.0))))

    # Chest: warning stripes along the top and bottom of the front, and the number.
    s = t["chest"] & (n[:, 1] > 0.8) & (z > 0.80)
    u, v = x[s], z[s]
    band = (np.abs(v - 0.826) < 0.0145) | (np.abs(v - 1.199) < 0.0145)
    warn = np.where((((u + 0.8 * v) / 0.058) % 1 < 0.5)[:, None], rgb(222, 182, 40), rgb(24, 22, 20))
    whole = noise(p[s], 30, 3, 41) < 0.74
    t.col[s] = np.where((band & whole)[:, None], warn, t.col[s])
    # The left hand of the player's view is the suit's right.
    print_on(t, s, stamp(text_mask("7"), 0.5 - (u + 0.085) / 0.100, (v - 1.025) / 0.142))
    # Emblem on the left thigh, as on the Titan.
    s = t["limb"] & ~arm & (n[:, 1] > 0.75) & (x < 0) & (y > 0.10)
    sign(t, s, -(x[s] + LEG_X + 0.004), (z[s] - 0.698) * LEG, 0.212)
    # A second one on the hatch, which leans towards the front: the guns never hide it.
    s = t["hood"] & (n[:, 2] > 0.6) & (ax < 0.084) & (y < 0.10)
    sign(t, s, -x[s] * WIDE, -(y[s] + 0.052) * DEEP * 1.056, 0.172)
    # View slit.
    s = t["hood"] & (n[:, 1] > 0.35) & (y > 0.15)
    slit = step(0.019, 0.014, np.abs(z[s] - 1.337)) * step(0.196, 0.190, ax[s])
    lip = step(0.028, 0.022, np.abs(z[s] - 1.337)) * step(0.206, 0.198, ax[s]) * (1 - slit)
    t.col[s] = mix(t.col[s] * (1 - 0.35 * lip[:, None]), rgb(7, 8, 10), slit)
    t.rough[s] = mix(t.rough[s], 0.85, slit)
    t.metal[s] *= 1 - slit
    t.h[s] = mix(t.h[s], -0.010, slit)
    # Outline of the hatch, closed and with round corners; louvres of the side panels.
    s = t["hood"] & (n[:, 2] > 0.6)
    out = np.hypot(np.maximum(ax[s] - 0.110, 0), np.maximum(np.abs(y[s] - 0.005) - 0.100, 0))
    darken(t, s, line(out - 0.036, 9, 0.007), 0.55)
    s = t["shell"] & (np.abs(n[:, 0]) > 0.7) & (y < -0.09) & (y > -0.17) & (z < 1.0) & (z > 0.86)
    darken(t, s, line(z[s], 0.030, 0.015), 0.85, 0.006)
    s = t["shell"] & (n[:, 1] > 0.5) & (z < 0.885) & (z > 0.82)
    darken(t, s, line(x[s] - 0.006, 0.022, 0.010), 0.9, 0.006)
    # Owner's colour: shoulders and pack, with the louvres of the pack.
    owner(t, t["team"], 0.80)
    s = t["team"] & (n[:, 1] < -0.7) & (y < -0.25)
    darken(t, s, np.maximum(line(z[s], 0.075, 0.012) * (ax[s] < 0.12) * (z[s] < 1.17) * (z[s] > 0.93), line(ax[s] - 0.142, 9, 0.008)))
    metals(t)
    s = t["dark"] & arm & (z > 0.9)
    darken(t, s, line(z[s], 0.026, 0.009), 0.6)
    metal(t, t["rust"], rgb(104, 66, 40), 0.8, 0.7, 0.3)
    s = t["drum"]
    metal(t, s, rgb(158, 122, 66), 1.4, 0.42, 0.6)
    darken(t, s, line(y[s] - 0.208, 9, 0.012), 0.7)
    metal(t, t["face"], rgb(62, 54, 46), 1.4, 0.45, 0.7)
    # Belt: brass rounds across, copper tips on one side, two dark links along it.
    s = t["belt"]
    ex, _, ez = ELBOW
    metal(t, s, rgb(214, 168, 76), 0.5, 0.42, 0.45)
    across = ax[s] - ex
    along = np.where(z[s] > ez - 0.235, z[s] * np.sign(y[s]), np.arctan2(y[s], ez - 0.235 - z[s]) * 0.095)
    rounds = line(along, 0.0165, 0.006)
    t.col[s] = mix(t.col[s], rgb(170, 88, 46), step(0.026, 0.029, across))
    link = np.maximum(line(across - 0.004, 9, 0.007), line(across + 0.024, 9, 0.007))
    t.col[s] = mix(t.col[s] * (1 - 0.5 * rounds[:, None]), rgb(30, 28, 26), 0.7 * link)
    t.h[s] -= 0.004 * rounds
    # Wear at the edges and towards the ground, dried earth on the feet.
    field(t, t["shell chest collar hood limb shin foot"], 0, 0.7, 0.50)
    # Not on the outer face of the shoulders, where two chips side by side look like eyes.
    field(t, t["team"] & ~(arm & (np.abs(n[:, 0]) > 0.5)), 0, 0.8, 0.30)
    mud(t, t["foot shin steel dark"] & ~arm, 0.40, 0.65)
