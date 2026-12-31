"""GDI Wolverine: an armoured suit, 1.55 m high without its antenna. Front is +Y.

Shapes after Westwood's render of the firing suit: separate plates over dark joints. Overall size after the sprite (SMECH). It goes 4.8 m/s,
three times its height a second, and still walks: very long, low steps, one foot always on the ground, hips calm."""
import math

from materials_gdi import bare_steel, black_openings, burnt_barrel, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_wolverine"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_wolverine_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.006
SHARP = 24
PARTS = ["shell", "chest", "collar", "hood", "limb", "shin", "foot", "team", "steel", "dark", "rust", "drum", "face", "gun",
         "belt", "lamp", "block"]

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
        b.loft([coffin(0.440, 0.062, 0.02, 0.052, 0.130), coffin(0.735, 0.142, 0.00, 0.098, 0.255),
                coffin(0.805, 0.140, 0.00, 0.118, 0.180)], "chest")
        b.box((0, -0.01, 0.76), (0.36, 0.17, 0.14), "dark", floor=True)
        # Pack on the back, in the owner's colour.
        b.loft([rect(0, -0.265, 0.84, 0.150, 0.045, 0.015), rect(0, -0.285, 0.90, 0.175, 0.065, 0.02),
                rect(0, -0.290, 1.20, 0.190, 0.065, 0.02), rect(0, -0.265, 1.265, 0.165, 0.035, 0.015)], "team")
        # Antenna and searchlight.
        b.tube([(0.165, -0.10, 1.48), (0.165, -0.10, 1.60), (0.165, -0.14, 2.16)], [0.030, 0.016, 0.008], 5, "dark", cap=True)
        with b.at(loc=(0.235, 0.0, 1.500), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.0, -0.030, "rust"), (0.042, -0.030, "rust"), (0.064, 0.030, "rust"), (0.048, 0.030, "lamp"),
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
        b.beam((0.300, 0.205, 1.280), (0.300, 0.030, 1.330), 0.092, 0.092, "block")
        b.beam((0.296, 0.010, 1.336), (0.296, -0.215, 1.400), 0.084, 0.084, "block")
        # Headlight in the front of the first block.
        b.beam((0.300, 0.202, 1.281), (0.300, 0.216, 1.277), 0.080, 0.074, "steel")
        b.beam((0.300, 0.214, 1.2775), (0.300, 0.219, 1.276), 0.066, 0.058, "lamp")
    b.bone = f"arm_{name}"
    with b.at(**ON_ARM, mirror=mirror):
        # Rounded plate over the shoulder.
        def bow(y, lift, wide):
            pts = ((1.070, 0.345), (1.205, 0.345), (1.216, 0.400), (1.188, 0.462), (1.125, 0.508), (1.060, 0.520), (1.022, 0.548))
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
        b.loft([rect(x, -0.008, 0.194, 0.135, 0.196, 0.020), rect(x, -0.008, 0.214, 0.146, 0.214, 0.022), rect(x, 0.000, 0.335, 0.124, 0.142, 0.022),
                rect(x, 0.000, 0.470, 0.116, 0.128, 0.022), rect(x, 0.000, 0.490, 0.100, 0.112, 0.020)], "shin")
        b.tube([(x, -0.150, 0.445), (x, -0.200, 0.290)], 0.026, 5, "steel")
        b.tube([(x, 0, 0.10), (x, 0, 0.22)], 0.082, 8, "dark")
    b.bone = f"foot_{name}"
    with b.at(mirror=mirror, scale=(1, 1.2, 1)):
        x = LEG_X + 0.010
        b.loft([rect(x, -0.050, 0.0, 0.142, 0.190, 0.020), rect(x, -0.050, 0.080, 0.142, 0.190, 0.020), rect(x, -0.055, 0.118, 0.112, 0.150, 0.020)],
               "foot", floor=False)
        b.tube([(x - 0.128, 0.158, 0.052), (x + 0.128, 0.158, 0.052)], 0.036, 7, "steel", cap=True)
        for i in (-1, 1):
            c = x + 0.074 * i
            b.prism([(c - 0.058, 0.186, 0), (c + 0.058, 0.186, 0), (c + 0.050, 0.350, 0), (c - 0.050, 0.350, 0)],
                    [(c - 0.044, 0.196, 0.104), (c + 0.044, 0.196, 0.104), (c + 0.036, 0.318, 0.052), (c - 0.036, 0.318, 0.052)], "foot")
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
    import bmesh

    # Warped faces are cut before the exporter sees them.
    b.bm.normal_update()
    quads = [f for f in b.bm.faces if len(f.verts) == 4 and sum(abs((f.verts[i].co - f.verts[0].co).dot(f.normal)) for i in (2, 3)) > 0.0005]
    bmesh.ops.triangulate(b.bm, faces=quads, quad_method="BEAUTY")
    b.bm.normal_update()
    # Every hard edge is a border in the texture too; else one row of texels there belongs to both faces and draws a line.
    for e in b.bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(SHARP):
            e.seam = True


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
# The walk. 8 cells of speed are 4.8 m/s, more than five times the length of a leg each second. So that it walks and does not run, every step is as
# long as the legs allow: the foot lands on its heel far in front, lies flat, and stays down behind until the leg is stretched and lifts the heel.
# For DOWN of the cycle a foot is on the ground, more than half of it, so that both are down at each change. That is 9 of the 16 frames of the
# clip, and touchdown and lift-off fall on frames: between two of them a planted foot does not slip.
SPEED, SECONDS, DOWN = 4.8, 16 / 30, 9 / 16
TRAVEL = SPEED * SECONDS * DOWN  # metres that the body goes while a foot is down
LAND = 0.606  # how far before the hip the flat foot would be at touchdown
TOE, HEEL = 0.350 * 1.2, 0.310 * 1.2  # from the ankle to the tip of the toes and to the end of the heel
TOES_UP, SLAP = 14, 0.22  # degrees at touchdown; share of the contact after which the sole is flat
STRETCH = 0.985 * (HIP - ANKLE) * LEG  # longest distance from hip to ankle, with the knee a little bent
DROP, BOB, CLEAR = 0.120, 0.032, 0.072  # how far the hips sink, how far they go up and down, height of the swing
LATE = 0.05  # share of the cycle by which the body follows the feet: it is lowest just after a foot lands
TURN, SWAY = 6.0, 0.042  # degrees that the body turns with the legs, how far it goes over the standing foot


def smooth(a, b, x):
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def hips(t):
    """How far the hips are down, and how far the hip of a foot that lands at t = 0 is forward. Highest over the standing foot; they fall
    quickly on the foot that lands and rise slowly."""
    a = math.tau * (t - 0.5 * DOWN)
    b = a - math.tau * LATE
    return DROP - BOB * (math.cos(2 * b) + 0.2 * math.sin(4 * b)), -LEG_X * math.sin(math.radians(TURN * math.sin(a)))


def tipped(nose):
    """Ankle (forward, lift) of a foot that stands on its toes (nose down, degrees) or on its heel (below zero), against the flat foot."""
    a, high, arm = math.radians(abs(nose)), ANKLE * LEG, TOE if nose > 0 else HEEL
    forward = arm - arm * math.cos(a) + high * math.sin(a)
    return forward if nose > 0 else -forward, arm * math.sin(a) + high * math.cos(a) - high


def planted(g):
    """A foot on the ground at share g of its contact: forward, lift, nose down in degrees. Its point of contact goes back as fast as the ground."""
    nose = -TOES_UP * max(0.0, 1 - g / SLAP) ** 1.5
    drop, ahead = hips(g * DOWN)
    flat = LAND - TRAVEL * g

    def far(tilt):
        y, z = tipped(tilt)
        return math.hypot(flat + y - ahead, (HIP - ANKLE) * LEG - drop - z)

    if g > 0.3:
        low, high = 0.0, 60.0
        while far(0.0) > STRETCH and high - low > 1e-6:
            mid = (low + high) / 2
            low, high = (mid, high) if far(mid) > STRETCH else (low, mid)
        nose = high if low else 0.0
    y, z = tipped(nose)
    return flat + y, z, nose


def tread(t):
    """One foot over the whole cycle; it is down from t = 0 to DOWN, then swings low over the ground."""
    t %= 1.0
    if t < DOWN:
        return planted(t / DOWN)
    s, d = (t - DOWN) / (1 - DOWN), 1e-3
    y0, y1 = planted(1.0)[0], planted(0.0)[0]
    # The curve leaves and meets the ground with a part of the speed that the foot has there.
    pace = (1 - DOWN) / DOWN / d
    v0, v1 = (y0 - planted(1.0 - d)[0]) * pace * 0.5, (planted(d)[0] - y1) * pace * 0.5
    y = (2 * s**3 - 3 * s**2 + 1) * y0 + (s**3 - 2 * s**2 + s) * v0 + (3 * s**2 - 2 * s**3) * y1 + (s**3 - s**2) * v1
    nose = planted(1.0)[2] * (1 - smooth(-0.10, 0.50, s)) / (1 - smooth(-0.10, 0.50, 0)) - TOES_UP * smooth(0.50, 0.85, s)
    # Highest when the knee is in front: a foot lifted early would come into the shin above it.
    return y, tipped(nose)[1] + CLEAR * math.sin(math.pi * s**1.4) ** 0.8, nose


def level(leg, lean, pitch):
    """Turn of the foot in its joint so that it only pitches: the leg above it is turned forward by `leg` and to the side by `lean` (degrees)."""
    w, b, p = (math.radians(v) for v in (leg, lean, pitch))
    s, c = math.sin(b), math.cos(b)
    side, up = c * math.sin(p) * math.cos(w) - math.cos(p) * math.sin(w), math.sin(p) * math.sin(w) + c * math.cos(p) * math.cos(w)
    return tuple(math.degrees(v) for v in (math.atan2(side, up), -math.asin(s * math.cos(w)), math.atan2(s * math.sin(w), c)))


def legs(pose, feet, drop, side_shift=0.0, hips=None):
    """feet: {side: (forward, lift, nose down in degrees)}; hips: how far each hip is forward while the body turns.
    side_shift: how far the hips go to the side; the legs lean against it, so the feet stay where they are."""
    from rig_lib import leg

    for side, (forward, lift, tilt) in feet.items():
        ahead = (hips or {}).get(side, 0.0)
        thigh, shin, foot = leg(forward - ahead, lift, (HIP - KNEE) * LEG, (KNEE - ANKLE) * LEG, drop)
        lean = math.degrees(math.asin(side_shift / ((HIP - ANKLE) * LEG - drop - lift)))
        pose[f"thigh_{side}"] = ((side_shift, ahead, -drop), (thigh, lean, 0))
        pose[f"shin_{side}"] = ((0, 0, 0), (shin, 0, 0))
        pose[f"foot_{side}"] = ((0, 0, 0), level(thigh + shin, lean, thigh + shin + foot - tilt))
    return pose


def idle(t):
    wave = math.sin(math.tau * t)
    pose = {"torso": ((0, 0, -0.012 - 0.006 * wave), (0, 0, 2.5 * math.sin(math.tau * t + 0.6))),
            "forearm_r": ((0, 0, 0), (2.5 * wave, 0, 0)), "forearm_l": ((0, 0, 0), (-2 * wave, 0, 0))}
    return legs(pose, {"r": (0, 0, 0), "l": (0, 0, 0)}, 0.012 + 0.006 * wave)


def move(t):
    """After the original film: the body stands high on one leg while the other foot is carried forward level, comes down on the heel, and the
    weight falls on it: the body drops, rolls to that side and nods. The guns hang and swing up and down, each against its own leg."""
    t += 4 / 16  # begins with the right foot flat under the body and the left one passing it: near to standing
    a = math.tau * (t - 0.5 * DOWN)
    sway, swing = math.cos(a), math.sin(a)  # 1: over the right foot; 1: right leg behind
    falls, late = math.cos(a + 0.6), math.cos(a - 0.5)  # the roll comes with the landing, the guns come after the body
    drop, reach = hips(t)
    nod = -2.0 - 1.6 * (drop - DROP) / BOB
    pose = {"torso": ((SWAY * sway, 0, -drop), (nod, 3.0 * falls, -TURN * swing)),
            "arm_r": ((0, 0, 0), (7 * swing, -3.0 * falls, 0)), "arm_l": ((0, 0, 0), (-7 * swing, -3.0 * falls, 0)),
            "forearm_r": ((0, 0, 0), (9 * late, 0, 0)), "forearm_l": ((0, 0, 0), (-9 * late, 0, 0))}
    return legs(pose, {"r": tread(t), "l": tread(t + 0.5)}, drop, SWAY * sway, {"r": reach, "l": -reach})


def fire(t):
    kick = abs(math.sin(4 * math.pi * t))
    pose = {"torso": ((0, -0.012 * kick, -0.03), (1.5 * kick, 0, 0))}
    for side, s in (("r", 1), ("l", -1)):
        shake = abs(math.sin(4 * math.pi * t + (0.8 if s < 0 else 0))) * math.sin(math.pi * t)
        pose[f"forearm_{side}"] = ((0, -0.03 * shake, 0), (2 * shake, 0, 0))
        pose[f"gun_{side}"] = ((0, 0, 0), (0, 360 * t * s, 0))
    return legs(pose, {"r": (0, 0, 0), "l": (0, 0, 0)}, 0.03)


def die(t):
    """The knees give way, then it falls on its back."""
    def part(a, b):
        s = min(1.0, max(0.0, (t - a) / (b - a)))
        return s * s
    buckle, fall = part(0.0, 0.45), part(0.35, 1.0)
    # The feet slip forward from under it and stay on the ground.
    down, back = 0.17 * buckle + 0.355 * fall, 0.10 * fall
    pose = {"torso": ((0, -back, -down), (85 * fall, 0, 5 * fall))}
    for side, s in (("r", 1), ("l", -1)):
        pose[f"arm_{side}"] = ((0, 0, 0), (25 * buckle + 12 * fall, -30 * s * fall, 0))
        pose[f"forearm_{side}"] = ((0, 0, 0), (-20 * fall, 0, 0))
    legs(pose, {"r": (0.72 * fall, 0, 0), "l": (0.62 * fall, 0, 0)}, down)
    for side in "rl":
        pose[f"thigh_{side}"] = ((0, -back, -down), pose[f"thigh_{side}"][1])
    return pose


CLIPS = {"idle": (4.0, idle), "move": (SECONDS, move), "fire": (0.4, fire), "die": (1.1, die)}


# --- Paint. Materials, seams and wear from materials.py and materials_gdi.py; here only the layout.

WARM, AMBER, RED = ((0.97, 0.93, 0.84), (0.62, 0.55, 0.41)), ((0.96, 0.62, 0.14), (0.55, 0.28, 0.04)), ((0.52, 0.07, 0.05), (0.30, 0.035, 0.02))


def field_(t, sel, w):
    """Colour and share of the owner after a pale field of weight w, old and dusty."""
    from paint_lib import mix, noise

    import materials as m
    import numpy as np

    old = m.shade(np.broadcast_to(m.P["gdi_pale"], (int(sel.sum()), 3)), 7.0 + 14 * (noise(t.p[sel], 9, 4, 58) - 0.5))
    w = 0.94 * w * (1 - 0.6 * (noise(t.p[sel], 26, 4, 59) > 0.66))
    return mix(t.col[sel], old, w), t.team[sel] * (1 - w)


def letters(t, sel, text, u, v, high, k=0.92, worn=0.12, plate=True):
    """Stencil around (0, 0), `high` metres high, worn like the paint below it, on a pale worn field: dark signs vanish on a dark owner."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    d = np.minimum(wide / 2 + 0.16 * high - np.abs(u), high / 2 + 0.14 * high - np.abs(v)) + 0.030 * (noise(t.p[sel], 16, 4, 57) - 0.5)
    if plate:
        t.col[sel], t.team[sel] = field_(t, sel, step(0.0, 0.005, d))
    ink = stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(worn, worn + 0.10, noise(t.p[sel], 24, 3, 55)) * k
    t.col[sel] = mix(t.col[sel], m.P["gap"], ink)
    t.team[sel] *= 1 - ink
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), ink)


def emblem(t, sel, u, v, size):
    """The official emblem: dark disc, light fields."""
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    import materials as m
    import numpy as np

    t.col[sel], t.team[sel] = field_(t, sel, step(0.5 * size + 0.018, 0.5 * size + 0.012, np.hypot(u, v)))
    kept = step(0.12, 0.22, noise(t.p[sel], 24, 3, 56))
    disc = 0.92 * kept * stamp(gdi_disc(), 0.5 + u / size, 0.5 + v / size)
    t.col[sel] = mix(t.col[sel], m.P["gap"], disc)
    t.team[sel] *= 1 - disc
    t.col[sel] = mix(t.col[sel], m.shade(m.P["gdi_pale"][None], 8)[0], 0.95 * kept * stamp(gdi_emblem(), 0.5 + u / size, 0.5 + v / size))


def lens(t, sel, u, v, half, colour, glow):
    """Lit window: bright in the middle, darker towards its rim."""
    from paint_lib import mix, step

    import numpy as np

    w = step(-0.003, 0.003, np.minimum(half[0] - np.abs(u), half[1] - np.abs(v)))
    lit = 1 - 0.55 * step(0.3, 1.1, np.hypot(u / half[0], v / half[1]))
    t.col[sel] = mix(t.col[sel], np.array(colour, np.float32) * lit[:, None], w)
    t.glow[sel] += np.array(glow, np.float32) * (w * lit)[:, None]
    t.rough[sel] = mix(t.rough[sel], np.float32(0.2), w)
    t.metal[sel] *= 1 - w


def hazard(t, sel, along, inside, period, lift=8.0):
    """Warning stripes whose light half is a clear yellow."""
    import materials as m

    m.stripes(t, sel, along, inside, period, 0.25)
    light = sel.copy()
    light[sel] = (inside > 0.5) & (t.col[sel].max(1) > 0.42)
    m.darken(t, light, -lift)
    m.retint(t, light, 6, 1.06)


def dress(t, layout, painted, metal, tones, wear, soil=None, high=0.55, light=0.45, calm_part=None):
    """Everything after the layout, the same for every vehicle: two tones of old paint, wear, earth, dirt, borders. painted, metal: names of parts, or
    functions that return masks; tones: (parts, "top" | "side" | "all", L darker, share of the colour strength that stays);
    light: strength of the fields of old paint, whose size suits larger vehicles; calm_part: a small part without flakes."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    on, baked = np.ones(len(t.p), bool), t.ao
    # Small plates: less grain of rolled sheets, half of the clouds; the detail comes from the wear.
    kinds, patches, seams = m.KIND, m.PATCH, m.SEAM
    m.KIND = {**kinds, **{k: (0.5 * kinds[k][0], 0.45 * kinds[k][1], *kinds[k][2:]) for k in ("gdi", "team", "steel")}}
    m.PATCH = {k: (0.5 * a, 0.5 * b) for k, (a, b) in patches.items()}
    m.SEAM = {**seams, "flap": (0.013, 9.0, 0.002), "vehicle": (0.022, 10.0, 0.003)}  # fine joints, no drawn lines
    t.ao = 0.55 + 0.45 * baked
    layout(t)
    quiet = t.glow.max(1) < 0.01
    painted = (painted(t) if callable(painted) else t[painted]) & quiet
    metal = (metal(t) if callable(metal) else t[metal]) & quiet
    ours = painted & (t.team < 0.5)
    flaking = painted & ~t[calm_part] if calm_part else painted
    m.retint(t, ours, 3.5, 0.99)
    top = t.n[:, 2] > 0.45
    for part, where, by, strong in tones:
        s = t[part] & {"top": top, "side": ~top, "all": on}[where] & painted
        # Only the paint gets lighter: signs, vents and seams on it stay dark.
        m.darken(t, s, by * step(0.16, 0.34, t.col[s].max(1)) if by < 0 else by)
        m.retint(t, s, 0, strong)
    hull_light(t, painted, light)
    m.flakes(t, ours & flaking, k=0.40, size=0.60)
    m.flakes(t, painted & (t.team > 0.5), k=0.30, size=0.60)
    m.weathered(t, painted & (t.team > 0.5))
    # Chamfers stay calm: streaks side by side on them look like corrugated iron.
    calm, before = painted & (np.abs(t.n[:, 2]) > 0.3) & (np.abs(t.n[:, 2]) < 0.93), t.col.copy()
    wear(t)
    t.col[calm] = before[calm] + 0.35 * (t.col[calm] - before[calm])
    nicks(t, flaking, 60, 0.5)
    nicks(t, metal, 64, 0.5)
    if soil:
        soil(t)
    m.grime(t, painted, 0.5)
    m.contact(t, on, 0.3)
    m.finish(t, quiet, 0.4)
    # No white glints along bevels.
    t.rough[painted] = np.maximum(t.rough[painted], 0.55)
    t.rough[metal] = np.maximum(t.rough[metal], 0.46)
    m.darken(t, quiet, -5 * (noise(t.p[quiet], 1.1, 3, 97) - 0.5))  # half of its clouds taken back
    # Bare steel shows its own light tone: as full metal it would only mirror the dark sky and ground.
    t.metal[painted | metal] *= 0.30
    black_openings(t, quiet & (t.rough > 0.40))  # not the glass
    m.KIND, m.PATCH, m.SEAM = kinds, patches, seams
    t.ao = 1 - high + high * baked


# Last change of tone, measured in the game: parts, faces, L darker, share of the colour strength that stays.
TONES = (("team", "all", -11, 1.04), ("hood", "top", -6, 1.08), ("hood", "side", -9, 1.08), ("chest", "all", -24, 1.10), ("collar", "all", -8, 1.08), ("shell", "all", -18, 1.10), ("limb", "top", -9, 1.08), ("limb", "side", -23, 1.10),
         ("shin", "all", -19, 1.10), ("foot", "top", -9, 1.10), ("foot", "side", -24, 1.12))


def own_numbers(t):
    """Undoes the scales of the shape, so that its own numbers count: x, y, z and the masks of the arms and the trunk."""
    import numpy as np

    x, y, z = t.p.T.copy()
    arm = t["belt drum gun face"] | (t["limb team steel dark"] & (np.abs(x) > 0.385) & (z > 0.40))
    x[arm] = np.sign(x[arm]) * (np.abs(x[arm]) - ON_ARM["loc"][0]) / ARM
    y[arm], z[arm] = y[arm] / ARM, (z[arm] - UP - ON_ARM["loc"][2]) / ARM
    trunk = ~arm & (t["shell chest collar hood rust block"] | (t["team steel dark lamp"] & (z > 0.70)))
    x[trunk], y[trunk] = x[trunk] / WIDE, y[trunk] / DEEP
    z[trunk] -= UP
    z[~arm & ~trunk] /= LEG
    return x, y, z, arm, trunk


def layout(t):
    import materials as m
    import numpy as np
    from paint_lib import line, mix, rgb, step

    n = t.n
    x, y, z, arm, trunk = own_numbers(t)
    ax = np.abs(x)

    # Chest: worn stripes along the top and bottom, the number upper left (the suit's left), bolts; the shield below it a step darker.
    s = t["chest"]
    m.coat(t, s, "gdi_main", 8)
    m.coat(t, s & (z < 0.800), "gdi_main", 3, 2)
    f = s & (n[:, 1] > 0.8) & (z > 0.80)
    u, v = x[f], z[f]
    band = np.maximum(step(0.0165, 0.0135, np.abs(v - 0.828)), step(0.0165, 0.0135, np.abs(v - 1.196)))
    hazard(t, f, u + 0.8 * v, band, 0.075, 9.0)
    letters(t, f, "7", -(u + 0.085), v - 1.075, 0.135)
    m.seam(t, f, v - 0.930, "flap")
    d = np.minimum.reduce([np.hypot(np.abs(u) - a, v - c) for a, c in ((0.155, 1.150), (0.118, 0.960), (0.108, 0.895))])
    m.darken(t, f, 24 * step(0.010, 0.007, d))
    f = s & (n[:, 1] > 0.5) & (z < 0.735)
    m.seam(t, f, z[f] - 0.660, "flap")

    # Hatch over the pilot: view slit, lid with the emblem, a small grille behind it.
    s = t["hood"]
    m.coat(t, s, "gdi_light", 4)
    f = s & (n[:, 1] > 0.35) & (y > 0.15)
    m.hole(t, f, x[f], z[f], (-0.185, 0.185, 1.321, 1.353), "gap", 0.010, 0.012, deep=0.010)
    f = s & (n[:, 2] > 0.6) & (ax < 0.180) & (y < 0.19)
    out = np.hypot(np.maximum(ax[f] - 0.100, 0), np.maximum(np.abs(y[f] - 0.005) - 0.100, 0))
    m.seam(t, f, out - 0.036, "flap")
    m.darken(t, f, -4 * step(0.040, 0.034, out))
    f = f & (ax < 0.084) & (y < 0.10)
    emblem(t, f, -x[f] * WIDE, -(y[f] + 0.052) * DEEP * 1.056, 0.150)
    f = s & (np.abs(n[:, 0]) > 0.6)
    m.vent(t, f, y[f], z[f], (-0.180, -0.060, 1.320, 1.385), 0.020, 0.016)
    s = t["collar"]
    m.coat(t, s, "gdi_main", 6)
    s = t["block"]
    m.coat(t, s, "team")
    f = s & (n[:, 2] > 0.6)
    m.vent(t, f, ax[f], y[f], (0.268, 0.324, -0.160, -0.050), 0.020, 0.016)

    # Panels beside the chest: louvres behind and on the sloping front, a seam.
    s = t["shell"]
    m.coat(t, s, "gdi_main", 2)
    f = s & (np.abs(n[:, 0]) > 0.7)
    m.vent(t, f, y[f], z[f], (-0.175, -0.080, 0.860, 1.000), 0.022, 0.018)
    m.seam(t, f, np.where(z[f] > 0.80, y[f] + 0.030, 9), "flap")
    f = s & (n[:, 1] > 0.5)
    m.vent(t, f, ax[f], z[f], (0.180, 0.225, 0.810, 0.900), 0.018, 0.014)

    # Limbs: boxy thighs with the emblem on the left one, gauntlets with an access flap.
    s = t["limb"]
    m.coat(t, s, "gdi_main", 7)
    m.coat(t, s & arm, "gdi_main", 4, 2)
    f = s & ~arm & (n[:, 1] > 0.75) & (x < 0) & (y > 0.10)
    emblem(t, f, -(x[f] + LEG_X + 0.004), (z[f] - 0.698) * LEG, 0.185)
    f = s & ~arm & (np.abs(n[:, 0]) > 0.7)
    m.hatch(t, f, y[f], z[f], (-0.070, 0.090, 0.640, 0.760), 5, 0.02, seams="flap")
    f = s & ~arm & (n[:, 1] < -0.7)
    m.vent(t, f, ax[f] - LEG_X, z[f], (-0.060, 0.060, 0.660, 0.740), 0.022, 0.018)
    f = s & arm & (np.abs(n[:, 0]) > 0.7) & (ax > ELBOW[0]) & (z < 0.95) & (y < 0.10)
    m.hole(t, f, y[f], z[f], (-0.040, 0.045, ELBOW[2] - 0.075, ELBOW[2] - 0.040), "gap", 0.005, 0.010, deep=0.006)
    s = t["shin"]
    m.coat(t, s, "gdi_light", 4)
    f = s & (n[:, 1] > 0.3)
    m.seam(t, f, z[f] - 0.345, "flap")
    f = s & (np.abs(n[:, 0]) > 0.7)
    m.hatch(t, f, y[f], z[f], (-0.060, 0.070, 0.370, 0.450), 5, 0.02, seams="flap")
    m.coat(t, t["foot"], "gdi_light", 2)

    # Shoulders and pack in the owner's colour.
    s = t["team"]
    m.coat(t, s, "team")
    f = s & (n[:, 1] < -0.7) & (y < -0.25) & trunk
    m.vent(t, f, x[f], z[f], (-0.120, 0.120, 0.940, 1.150), 0.044, 0.034)
    f = s & arm
    m.seam(t, f, y[f] + 0.062, "flap")
    f = s & arm & (np.abs(n[:, 0]) > 0.5)
    m.darken(t, f, 22 * step(0.012, 0.008, np.hypot(np.abs(y[f] - 0.025) - 0.055, z[f] - 1.070)))

    # Joints, steel, light, drum with a brass band, guns, belts.
    s = t["dark"]
    m.coat(t, s, "machinery", -13)  # nearly black joints part the yellow blocks
    f = s & arm & (z > 0.86)
    m.darken(t, f, 12 * step(0.14, 0.26, np.abs((z[f] / 0.034) % 1 - 0.5)) - 8)
    f = s & (z < 0.62) & ~arm & (np.abs(n[:, 0]) < 0.6)
    m.darken(t, f, 5 * step(0.14, 0.26, np.abs((ax[f] / 0.040) % 1 - 0.5)) - 2)
    m.coat(t, t["steel"], "steel", -10)
    s = t["rust"]
    m.coat(t, s, "gdi_brown", 0)
    t.metal[s] = 0.2
    s = t["lamp"]
    m.coat(t, s, "machinery")
    f = s & (z > 1.40)
    r = np.hypot(ax[f] - 0.235, (z[f] - 1.500) / 1.0)
    lit = 1 - 0.55 * step(0.012, 0.044, r)
    t.col[f], t.glow[f], t.rough[f] = np.array(WARM[0], np.float32) * lit[:, None], np.array(WARM[1], np.float32) * lit[:, None], 0.2
    f = s & (z < 1.40)
    lens(t, f, ax[f] - 0.300, z[f] - 1.276, (0.031, 0.027), *WARM)
    s = t["drum"]
    m.coat(t, s, "gdi_sand", -9)
    t.metal[s] = 0.6
    m.darken(t, s, 28 * line(y[s] - 0.208, 9, 0.014))
    s = t["face"]
    m.coat(t, s, "machinery", 2)
    r = np.hypot(ax[s] - ELBOW[0], z[s] - BARREL)
    m.darken(t, s, 20 * step(0.016, 0.012, np.abs(r - 0.056)) - 10)
    s = t["gun"]
    burnt_barrel(t, s, np.clip((y[s] - 0.255) / 0.175, 0, 1))
    m.darken(t, s, -8 * (y[s] > 0.375))
    f = s & (n[:, 1] > 0.7) & (y > 0.42)
    a = np.round((np.arctan2(z[f] - BARREL, ax[f] - ELBOW[0]) / math.tau * 5) - 0.25) + 0.25
    r = np.hypot(ax[f] - ELBOW[0] - 0.056 * np.cos(math.tau * a / 5), z[f] - BARREL - 0.056 * np.sin(math.tau * a / 5))
    m.darken(t, f, 40 * step(0.014, 0.010, r))
    s = t["belt"]
    ex, _, ez = ELBOW
    t.col[s], t.rough[s], t.metal[s] = rgb(176, 132, 58), 0.45, 0.35
    across = ax[s] - ex
    along = np.where(z[s] > ez - 0.235, z[s] * np.sign(y[s]), np.arctan2(y[s], ez - 0.235 - z[s]) * 0.095)
    t.col[s] = mix(t.col[s], rgb(150, 104, 54), step(0.024, 0.028, across))
    m.darken(t, s, 30 * line(along, 0.024, 0.009) + 14 * line(across + 0.012, 9, 0.012))
    t.h[s] -= 0.004 * line(along, 0.024, 0.009)


def soiled(t):
    """Earth of the field: a closed edge along the soles and the lower rim of the shins, and what sits in the joints; the plates stay clean."""
    import numpy as np
    from paint_lib import noise, step

    _, _, _, arm, _ = own_numbers(t)
    sel = t["foot shin dark"] & ~arm & (t.p[:, 2] < 0.60)
    foot, shin, rest = t["foot"][sel], t["shin"][sel], ~(t["foot shin"][sel])
    x, y, z = t.p[sel].T
    share = np.where(foot, np.interp(z, (0.0, 0.05, 0.10), (0.35, 0.20, 0.0)), 0.0)
    share = np.where(shin, np.interp(z, (0.20, 0.27, 0.35), (0.30, 0.12, 0.0)), share)
    share = np.where(rest, np.interp(z, (0.10, 0.30, 0.45), (0.30, 0.10, 0.0)), share)
    side = np.sign(x)
    groups = [part & (side == k) for part in (foot, shin, rest) for k in (1, -1)]
    rag = 0.05 * (noise(t.p[sel], 16, 3, 81) - 0.5)
    # The noise at twice its place: lumps half as large as on the Titan, whose legs are twice as tall.
    caked_mud(t, sel, share, 80, groups, foot * step(0.044, 0.032, z + rag), 0.08, 2 * t.p[sel])


def worn(t):
    import numpy as np
    from paint_lib import step

    x, y, z, arm, _ = own_numbers(t)
    for i, (part, low, k) in enumerate((("chest shell", step(1.15, 0.70, z), 1.0), ("hood collar", 0.5 + 0 * z, 0.9), ("limb", 0.6 + 0 * z, 1.0), ("shin foot", 0.8 + 0 * z, 1.0), ("team block", 0.5 + 0 * z, 0.8))):
        hull_wear(t, t[part], 200 + 30 * i, np.clip(low[t[part]], 0, 1), 0.6 * k)
    steep = np.abs(t.n[:, 2]) < 0.30
    runs = ((t["chest"] & (z > 0.80), 1.185 - z, 0.75, 0.26), (t["chest"] & (z < 0.80), 0.74 - z, 0.5, 0.16), (t["shell"], 1.21 - z, 0.7, 0.24), (t["hood"], 1.36 - z, 0.4, 0.06),
            (t["limb"] & ~arm, 0.80 - z, 0.55, 0.15), (t["limb"] & arm, 0.90 - z, 0.5, 0.10), (t["shin"], 0.47 - z, 0.5, 0.16), (t["team"] & arm, 1.18 - z, 0.45, 0.12), (t["team"] & ~arm, 1.20 - z, 0.55, 0.20))
    for i, (part, under, k, long) in enumerate(runs):
        s = part & steep
        rain_runs(t, s, np.maximum(under[s], 0), k, 340 + 4 * i, long)
    bare_steel(t, t["steel"], 360, None, 0.6, 0.5)


def paint(t, variant):
    dress(t, layout, "team block hood chest collar shell limb shin foot", "steel dark drum face", TONES, worn, soiled)
