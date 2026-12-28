"""GDI Titan: two-legged walker with a long gun at its right side, 2.05 m high without sensor box and antennas. Front is +Y.

Shapes after Westwood's renders (faceted carapace over a dark gap, two pods with lamps that run into tail blocks, steel gun
under an armoured arm, round belly, hips like discs, legs bent like a bird's), sizes and team areas after the sprite (MMCH).
The turning variant "turret" is everything above the waist ring; belly and legs are the body. The turret plays no clips, so
the belly moves little and a dark column hides the gap."""
import math

NAME = "gdi_titan"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_titan_art.tres"
SIZE = {"": 1024, "turret": 1024}
GRADE = (5, 0.85, 1.06)  # see paint_lib.grade
VARIANTS = ("", "turret")
PARTS = ["dome", "hull", "belly", "limb", "shin", "foot", "team", "disc", "steel", "dark", "gun", "lamp", "tail", "mouth"]

RING = 1.165
MUZZLE = 1.72
SOCKETS = [("main", "turret", (0, 0, RING), MUZZLE, True, (0.655, 0, 0.165))]
# Side view of the leg: hip, knee and ankle as (y, z). The knee is bent at rest.
LEG_X = 0.365
TOE = (0.215, 0.060)
HIP, ANKLE, UPPER, LOWER = (-0.03, 0.965), (-0.055, 0.180), 0.385, 0.480
GUN = (0.655, 1.330)


def bend(hip, ankle):
    """Turn of thigh and shin around X, in degrees from hanging straight down, for a knee that points forward."""
    y, z = ankle[0] - hip[0], hip[1] - ankle[1]
    d = min(math.hypot(y, z), UPPER + LOWER - 1e-4)
    a = math.atan2(y, z)
    thigh = a + math.acos((UPPER**2 + d**2 - LOWER**2) / (2 * UPPER * d))
    shin = a - math.acos((LOWER**2 + d**2 - UPPER**2) / (2 * LOWER * d))
    return math.degrees(thigh), math.degrees(shin)


REST = bend(HIP, ANKLE)
KNEE = (HIP[0] + UPPER * math.sin(math.radians(REST[0])), HIP[1] - UPPER * math.cos(math.radians(REST[0])))


def plate(b, outline, x0, x1, bevel, part, side=1):
    """Plate from an outline of (y, z), counter-clockwise seen from +X, with a bevelled outer face."""
    small = []
    for i, (y, z) in enumerate(outline):
        (ay, az), (cy, cz) = outline[i - 1], outline[(i + 1) % len(outline)]
        u, v = (math.atan2(z - az, y - ay), math.atan2(cz - z, cy - y))
        # Both neighbouring edges move inwards by the bevel.
        k = bevel / max(0.35, math.cos(((v - u + math.pi) % math.tau - math.pi) / 2))
        m = u + ((v - u + math.pi) % math.tau - math.pi) / 2 + math.pi / 2
        small.append((y + k * math.cos(m), z + k * math.sin(m)))
    rows = [(x0, outline), (x1 - bevel, outline), (x1, small)]
    b.loft([[(x, y, z) for y, z in o] for x, o in rows], part)


def ribbon(b, x, path, half, thick, part):
    """Flat band through points of (y, z); half and thick may be lists."""
    import numpy as np

    pts = [np.array((x, y, z)) for y, z in path]
    rings = []
    for i, p in enumerate(pts):
        w = half[i] if isinstance(half, (list, tuple)) else half
        h = thick[i] if isinstance(thick, (list, tuple)) else thick
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        side, up = np.array((w, 0, 0)), np.cross(d / np.linalg.norm(d), (1.0, 0, 0)) * h / 2
        rings.append([p - side - up, p + side - up, p + side + up, p - side + up])
    b.loft(rings, part)


def ring_x(x, outline):
    return [(x, y, z) for y, z in outline]


def leg_side(b, name, mirror):
    from asset_lib import rect

    x = LEG_X
    (hy, hz), (ky, kz), (ay, az) = HIP, KNEE, ANKLE
    along = lambda s, off: (hy + (ky - hy) * s + off * (hz - kz) / UPPER, hz + (kz - hz) * s + off * (ky - hy) / UPPER)
    b.bone = f"thigh_{name}"
    with b.at(mirror=mirror):
        # Bare steel disc at the hip that runs down to the knee.
        d = math.atan2(kz - hz, ky - hy)
        cam = [(hy + 0.165 * math.cos(d + math.radians(a)), hz + 0.165 * math.sin(d + math.radians(a))) for a in (75, 108, 141, 180, 219, 252, 285)]
        cam += [(ky + 0.105 * math.cos(d + math.radians(a)), kz + 0.105 * math.sin(d + math.radians(a))) for a in (-75, -30, 30, 75)]
        small = [((hy + ky) / 2 + 0.90 * (y - (hy + ky) / 2), (hz + kz) / 2 + 0.92 * (z - (hz + kz) / 2)) for y, z in cam]
        b.loft([ring_x(x - 0.110, cam), ring_x(x + 0.100, cam), ring_x(x + 0.122, small)], "disc")
        # Armour box before it.
        rows = []
        for s, hx, back, front in ((0.10, 0.130, 0.030, 0.185), (0.17, 0.152, 0.010, 0.228), (0.80, 0.152, 0.010, 0.232), (0.88, 0.135, 0.030, 0.205)):
            (y0, z0), (y1, z1), c = along(s, back), along(s, front), 0.035
            rows.append([(x - hx, y0, z0), (x + hx, y0, z0), (x + hx, y1 - c, z1 - c * (z1 - z0) / (y1 - y0)), (x + hx - c, y1, z1), (x - hx + c, y1, z1),
                         (x - hx, y1 - c, z1 - c * (z1 - z0) / (y1 - y0))])
        b.loft(rows[::-1], "limb")
        # Bar and bolt outside.
        p, q = along(0.42, -0.120), along(0.66, 0.010)
        b.beam((x + 0.125, *p), (x + 0.125, *q), 0.040, 0.045, "steel")
    b.bone = f"shin_{name}"
    with b.at(mirror=mirror):
        # Front plate that leans back from the knee, then the greave that spreads over the ankle.
        b.loft([rect(x, 0.075, 0.150, 0.165, 0.180, 0.03), rect(x, 0.070, 0.185, 0.180, 0.200, 0.035), rect(x, -0.005, 0.345, 0.150, 0.185, 0.035),
                rect(x, 0.045, 0.520, 0.135, 0.125, 0.03), rect(x, 0.090, 0.600, 0.128, 0.080, 0.025), rect(x, 0.105, 0.625, 0.105, 0.050, 0.015)], "shin")
        # Heel spur.
        b.prism([(x - 0.110, -0.470, 0.395), (x + 0.110, -0.470, 0.395), (x + 0.150, -0.120, 0.240), (x - 0.150, -0.120, 0.240)],
                [(x - 0.075, -0.495, 0.450), (x + 0.075, -0.495, 0.450), (x + 0.140, -0.100, 0.455), (x - 0.140, -0.100, 0.455)], "shin", floor=True)
        # Lever behind the knee with an open pin, and the damper under the spur.
        b.beam((x, -0.270, 0.430), (x, 0.040, 0.630), 0.150, 0.095, "steel")
        b.tube([(x - 0.135, -0.165, 0.540), (x + 0.135, -0.165, 0.540)], 0.052, 8, "steel", cap=True)
        b.tube([(x, -0.350, 0.410), (x, -0.270, 0.170)], [0.050, 0.042], 6, "gun", cap=True)
        b.tube([(x, ay, 0.10), (x, ay, 0.21)], 0.110, 6, "dark")
    b.bone = f"foot_{name}"
    with b.at(mirror=mirror):
        b.loft([rect(x, -0.050, 0.0, 0.205, 0.250, 0.055), rect(x, -0.050, 0.055, 0.205, 0.250, 0.055), rect(x, -0.065, 0.135, 0.150, 0.190, 0.040)], "foot", floor=False)
        b.tube([(x - 0.085, -0.315, 0.070), (x + 0.085, -0.315, 0.070)], 0.062, 7, "disc", cap=True)
    b.bone = f"toe_{name}"
    with b.at(mirror=mirror):
        b.tube([(x - 0.180, TOE[0], TOE[1]), (x + 0.180, TOE[0], TOE[1])], 0.052, 6, "dark", cap=True)
        # Three broad toes, the outer ones spread.
        for a, dx, far in ((13, -0.145, 0.545), (0, 0, 0.620), (-13, 0.145, 0.545)):
            with b.at(loc=(x + dx, TOE[0], 0), rot=(0, 0, a)):
                f = far - TOE[0]
                lo = [(-0.072, 0.020, 0), (0.072, 0.020, 0), (0.062, f, 0), (-0.062, f, 0)]
                mid = [(-0.058, 0.030, 0.125), (0.058, 0.030, 0.125), (0.048, f - 0.130, 0.095), (-0.048, f - 0.130, 0.095)]
                b.prism(lo[:2] + [(0.066, f - 0.120, 0), (-0.066, f - 0.120, 0)], mid, "foot")
                b.prism([(-0.066, f - 0.120, 0), (0.066, f - 0.120, 0), (0.062, f, 0), (-0.062, f, 0)],
                        [(-0.048, f - 0.130, 0.095), (0.048, f - 0.130, 0.095), (0.044, f - 0.015, 0.038), (-0.044, f - 0.015, 0.038)], "foot")


def body(b):
    b.bone = "pelvis"
    # Round belly under the ring, deeper than wide.
    with b.at(scale=(1, 1.12, 1)):
        b.lathe((0, 0, 0), [(0, 0.765, "belly"), (0.110, 0.800, "belly"), (0.190, 0.910, "belly"), (0.235, 1.030, "belly"), (0.300, 1.095, "belly"),
                            (0.312, 1.150, "belly"), (0.285, 1.165, "dark"), (0.230, 1.165, "dark"), (0.230, 1.260, "dark")], 14)
    b.tube([(-0.290, *HIP), (0.290, *HIP)], 0.100, 8, "dark")
    # Curved shield that hangs in front of the hips, and a smaller one behind.
    ribbon(b, 0, [(0.265, 1.150), (0.375, 1.135), (0.425, 1.045), (0.385, 0.910), (0.255, 0.735)], [0.078, 0.088, 0.092, 0.086, 0.060],
           [0.070, 0.095, 0.105, 0.100, 0.070], "limb")
    ribbon(b, 0, [(-0.270, 1.140), (-0.375, 1.090), (-0.350, 0.900)], [0.120, 0.120, 0.080], 0.070, "limb")
    leg_side(b, "r", False)
    leg_side(b, "l", True)


# Plan of the carapace: half width and y, from the tail to the nose, with the height of the rim and of the shoulder.
SHELL = [(0.225, -0.830, 1.640, 1.905), (0.415, -0.600, 1.655, 1.935), (0.492, -0.270, 1.700, 1.975), (0.492, 0.080, 1.705, 1.975), (0.440, 0.400, 1.665, 1.915),
         (0.285, 0.640, 1.620, 1.845)]


def shell_ring(k, dz, level):
    """Outline of the carapace scaled by k around y = -0.08, dz above the rim (level 0) or the shoulder (level 1)."""
    side = [(w * k, -0.08 + (y + 0.08) * k, (sh if level else rim) + dz) for w, y, rim, sh in SHELL]
    return side + [(-x, y, z) for x, y, z in side[::-1]]


def pod(b):
    """Side of the hull: pod with a lamp in front, a waist, and the block at the tail. In the owner's colour."""
    from asset_lib import rect_y

    def cut(y, x0, x1, z0, z1, step=0.0):
        zm = z0 + 0.52 * (z1 - z0)
        return [(x0, y, z1), (x1 - 0.035, y, z1), (x1, y, z1 - 0.035), (x1, y, zm), (x1 - 0.012 - step, y, zm - 0.015), (x1 - 0.055 - step, y, z0), (x0, y, z0)]

    b.loft([cut(-0.800, 0.235, 0.440, 1.205, 1.440), cut(-0.770, 0.220, 0.462, 1.185, 1.475), cut(-0.470, 0.220, 0.470, 1.255, 1.560), cut(-0.440, 0.240, 0.440, 1.300, 1.540),
            cut(-0.170, 0.240, 0.440, 1.330, 1.570), cut(-0.120, 0.200, 0.480, 1.235, 1.612), cut(0.440, 0.200, 0.480, 1.215, 1.612), cut(0.510, 0.205, 0.468, 1.250, 1.602)],
           ["team"] * 7, top="team")
    # Lamp in a dark frame, tow eye below.
    b.loft([rect_y(0.340, 0.500, 1.500, 0.088, 0.078, 0.015), rect_y(0.340, 0.528, 1.500, 0.080, 0.070, 0.015)], "dark", floor=False)
    b.loft([rect_y(0.340, 0.525, 1.500, 0.060, 0.052, 0.012), rect_y(0.340, 0.538, 1.500, 0.054, 0.046, 0.012)], "lamp", floor=False)
    b.box((0.345, 0.520, 1.300), (0.085, 0.040, 0.040), "dark", floor=True)
    b.box((0.345, -0.795, 1.330), (0.120, 0.020, 0.050), "tail", floor=True)


def turret(b):
    from asset_lib import rect, rect_y

    # Drum on the ring, dark core of the hull and the gap below the carapace.
    b.lathe((0, 0, 0), [(0.255, 1.165, "dark"), (0.315, 1.168, "belly"), (0.322, 1.260, "belly")], 14)
    b.loft([rect(0, -0.080, 1.235, 0.270, 0.470, 0.05), rect(0, -0.060, 1.600, 0.270, 0.530, 0.05), rect(0, -0.060, 1.720, 0.360, 0.560, 0.08)], "dark", cap=False)
    # Carapace: under side, rim, sloping flanks, flat top.
    b.loft([shell_ring(0.80, -0.030, 0), shell_ring(0.975, -0.030, 0), shell_ring(1.0, 0.010, 0), shell_ring(0.80, 0.0, 1), shell_ring(0.52, 0.065, 1)],
           ["dark", "dome", "dome", "dome"], floor=False)
    # Bare plate that hangs off centre between the pods.
    b.loft([rect_y(0.055, 0.360, 1.400, 0.165, 0.085, 0.015), rect_y(0.055, 0.480, 1.400, 0.158, 0.078, 0.015)], "steel", floor=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            pod(b)
            # Three smoke dischargers, fanned out.
            for y in (-0.040, -0.115, -0.190):
                b.beam((0.405, y, 1.850), (0.590, y - 0.075, 2.020), 0.040, 0.080, "gun")
            # Hand rail at the rear flank and exhaust between the tail blocks.
            b.tube([(0.436, -0.480, 1.725), (0.392, -0.480, 1.850), (0.355, -0.530, 1.878)], 0.011, 4, "gun")
            b.tube([(0.115, -0.560, 1.370), (0.115, -0.680, 1.385)], 0.070, 8, "gun", cap=True)
    # Sensor box: a deep hood, open to the front.
    x, y, z0, z1 = -0.150, -0.330, 1.985, 2.440
    b.loft([rect_y(x, y - 0.160, (z0 + z1) / 2 - 0.010, 0.100, 0.215, 0.025), rect_y(x, y - 0.130, (z0 + z1) / 2, 0.116, 0.228, 0.030),
            rect_y(x, y + 0.130, (z0 + z1) / 2, 0.122, 0.235, 0.030), rect_y(x, y + 0.129, (z0 + z1) / 2, 0.096, 0.205, 0.020),
            rect_y(x, y + 0.020, (z0 + z1) / 2, 0.092, 0.200, 0.020)], ["team", "team", "steel", "mouth"], top="mouth")
    b.box((x + 0.105, y + 0.085, 2.370), (0.045, 0.080, 0.100), "gun", floor=True)
    # Cupola with vision blocks, hatch with a grating, search light, red beacon.
    b.lathe((0.120, -0.060, 2.025), [(0.165, 0, "dome"), (0.165, 0.030, "dome"), (0.125, 0.048, "dome"), (0, 0.048, "dome")], 10)
    for a in (-55, 0, 55):
        r = math.radians(a)
        b.box((0.120 + 0.140 * math.sin(r), -0.060 + 0.140 * math.cos(r), 2.075), (0.085, 0.045, 0.045), "dark", yaw=-a)
    b.box((0.120, -0.225, 2.075), (0.130, 0.055, 0.050), "tail")
    b.prism([(-0.215, 0.030, 2.005), (-0.030, 0.030, 2.005), (-0.030, 0.270, 1.900), (-0.215, 0.270, 1.900)],
            [(-0.205, 0.045, 2.054), (-0.040, 0.045, 2.054), (-0.040, 0.255, 1.956), (-0.205, 0.255, 1.956)], "gun")
    b.loft([rect_y(-0.125, 0.285, 1.935, 0.040, 0.040, 0.012), rect_y(-0.125, 0.350, 1.935, 0.046, 0.046, 0.014)], "dark", top="lamp")
    b.tube([(0.260, -0.330, 2.00), (0.260, -0.330, 2.08), (0.260, -0.360, 2.92)], [0.020, 0.011, 0.006], 4, "gun", cap=True)
    b.tube([(-0.190, -0.440, 2.42), (-0.190, -0.440, 2.48), (-0.190, -0.465, 3.00)], [0.018, 0.009, 0.005], 4, "gun", cap=True)
    arm(b)


def arm(b):
    """The gun: disc at the shoulder, armoured arm with a sight, and the steel gun slung below it."""
    from asset_lib import rect_y

    b.tube([(0.420, -0.030, 1.475), (0.660, -0.030, 1.475)], 0.105, 8, "dark")
    with b.at(loc=(0.735, -0.050, 1.490), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.150, -0.110, "hull"), (0.190, -0.050, "hull"), (0.190, 0.030, "hull"), (0.135, 0.085, "hull"), (0, 0.105, "hull")], 12)
    # Arm above the gun, its nose cut like a wedge.
    b.loft([rect_y(0.600, 0.040, 1.490, 0.085, 0.070, 0.02), rect_y(0.600, 0.250, 1.490, 0.085, 0.070, 0.02), rect_y(0.610, 0.265, 1.505, 0.112, 0.092, 0.025),
            rect_y(0.610, 0.500, 1.490, 0.112, 0.078, 0.025), rect_y(0.610, 0.545, 1.470, 0.098, 0.052, 0.02)], "hull")
    b.tube([(0.665, 0.440, 1.590), (0.665, 0.550, 1.590)], 0.040, 7, "gun", cap=True)
    b.tube([(0.560, 0.520, 1.520), (0.560, 0.860, 1.520)], 0.014, 5, "gun", cap=True)
    for y in (0.110, 0.200):
        b.tube([(0.560, y, 1.540), (0.560, y + 0.080, 1.690)], 0.022, 5, "hull", cap=True)
    gx, gz = GUN
    # Cradle, two recoil drums with stripes, bracket.
    b.loft([rect_y(gx, -0.270, gz - 0.045, 0.110, 0.050, 0.01), rect_y(gx, 0.130, gz - 0.045, 0.110, 0.050, 0.01)], "steel")
    b.box((gx + 0.010, -0.255, gz + 0.010), (0.235, 0.060, 0.200), "steel", floor=True)
    for dx, dz in ((0.070, 0.035), (-0.050, 0.035)):
        b.tube([(gx + dx, -0.230, gz + dz), (gx + dx, 0.140, gz + dz)], 0.058, 8, "disc")
    b.loft([rect_y(gx, 0.130, gz + 0.015, 0.128, 0.125, 0.015), rect_y(gx, 0.215, gz + 0.015, 0.128, 0.125, 0.015)], "steel")
    # Sleeve: a dark core between steel rails above and below.
    b.loft([rect_y(gx, 0.210, gz, 0.078, 0.082, 0.02), rect_y(gx, 0.840, gz, 0.078, 0.082, 0.02)], "dark", floor=False)
    for z, h in ((0.075, 0.022), (0.022, 0.015), (-0.075, 0.028)):
        b.box((gx, 0.530, gz + z), (0.200, 0.640, 2 * h), "steel", floor=True)
    b.tube([(gx, 0.830, gz), (gx, MUZZLE - 0.130, gz), (gx, MUZZLE - 0.129, gz), (gx, MUZZLE, gz)], [0.060, 0.056, 0.066, 0.066], 10, "gun", cap=True)


def shape(b, variant):
    if variant:
        with b.at(loc=(0, 0, -RING)):
            turret(b)
    else:
        body(b)
    # Faces that are not convex are cut into triangles by their normal.
    b.bm.normal_update()


JOINTS = {"pelvis": (None, (0, 0, RING))}
for _side, _s in (("r", 1), ("l", -1)):
    JOINTS[f"thigh_{_side}"] = (None, (LEG_X * _s, *HIP))
    JOINTS[f"shin_{_side}"] = (f"thigh_{_side}", (LEG_X * _s, *KNEE))
    JOINTS[f"foot_{_side}"] = (f"shin_{_side}", (LEG_X * _s, *ANKLE))
    JOINTS[f"toe_{_side}"] = (f"foot_{_side}", (LEG_X * _s, *TOE))
# 6 cells of speed are 3.6 m/s; two steps of 0.9 m take half a second.
STEP, SECONDS = 0.90, 0.5


def legs(pose, feet, drop=0.0, back=0.0):
    """feet: {side: (forward, lift, pitch)}; the hips go down by drop and back."""
    for side, (forward, lift, pitch) in feet.items():
        thigh, shin = bend((HIP[0] - back, HIP[1] - drop), (ANKLE[0] + forward, ANKLE[1] + lift))
        t, s = thigh - REST[0], shin - REST[1]
        pose[f"thigh_{side}"] = ((0, -back, -drop), (t, 0, 0))
        pose[f"shin_{side}"] = ((0, 0, 0), (s - t, 0, 0))
        pose[f"foot_{side}"] = ((0, 0, 0), (pitch - s, 0, 0))
        # While the heel is up the toe plate stays level.
        pose[f"toe_{side}"] = ((0, 0, 0), (max(0.0, -pitch), 0, 0))
    return pose


def walk(t):
    """One foot: even on the ground, rolling off over the toes at the end, then a swing forward."""
    from rig_lib import stride

    t %= 1.0
    y, lift = stride(t, STEP, 0.17)
    y -= 0.05
    if t < 0.5:
        roll = max(0.0, (t - 0.32) / 0.18) ** 2
        pitch = -22 * roll
    else:
        s = 2 * t - 1
        pitch = -22 * max(0.0, 1 - 2.2 * s) + 9 * math.sin(math.pi * min(1, max(0, (s - 0.45) / 0.55)))
    if pitch < 0:
        # The heel goes up around the toe joint, which stays where it is.
        dy, dz = ANKLE[0] - TOE[0], ANKLE[1] - TOE[1]
        r, a = math.hypot(dy, dz), math.atan2(dz, dy) + math.radians(pitch)
        y, lift = y + r * math.cos(a) - dy, lift + r * math.sin(a) - dz
    else:
        lift += 0.30 * math.sin(math.radians(pitch))
    return y, lift, pitch


def idle(t):
    wave = math.sin(math.tau * t)
    drop = 0.008 + 0.005 * wave
    return legs({"pelvis": ((0, 0, -drop), (0, 0, 0))}, {"r": (0, 0, 0), "l": (0, 0, 0)}, drop)


def move(t):
    drop = 0.060 + 0.012 * math.cos(2 * math.tau * t)
    pose = {"pelvis": ((0, 0, -drop), (0, 1.5 * math.sin(math.tau * t), 0))}
    return legs(pose, {"r": walk(t), "l": walk(t + 0.5)}, drop)


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 6)
    drop, back = 0.070 * kick, 0.060 * kick
    return legs({"pelvis": ((0, -back, -drop), (1.5 * kick, 0, 0))}, {"r": (0, 0, 0), "l": (0, 0, 0)}, drop, back)


CLIPS = {"idle": (3.0, idle), "move": (SECONDS, move), "fire": (0.5, fire)}


# Painting; the other GDI heavy units use these as well.
def gold(t, sel, scale=1.0, colour=(212, 148, 58)):
    """GDI's mustard paint, clean: soft paler areas, faint brushing and a few grey nicks."""
    from paint_lib import armour, mix, noise, rgb, step

    armour(t, sel, rgb(*colour), 0.9, dirt=0.30, scale=scale)
    q = t.p[sel]
    c = mix(t.col[sel], rgb(224, 180, 104), 0.32 * step(0.45, 0.70, noise(q, 6.0 * scale, 3, 61)))
    c = mix(c, rgb(146, 112, 58), 0.16 * step(0.50, 0.75, noise(q, 5.0 * scale, 3, 62)))
    c *= (0.94 + 0.12 * noise(q, (48, 48, 5), 3, 63))[:, None]
    nick = step(0.815, 0.84, noise(q, 40 * scale, 2, 64))
    t.col[sel] = mix(c, rgb(122, 112, 98), 0.7 * nick)
    t.h[sel] -= 0.0015 * nick


def darken(t, sel, mask, amount=0.65, depth=0.003):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def print_on(t, sel, mask, colour=(34, 28, 22), amount=0.92):
    from paint_lib import mix, noise, rgb

    worn = noise(t.p[sel], 26, 3, 41) < 0.76
    t.col[sel] = mix(t.col[sel], rgb(*colour), amount * mask * worn)


def warning(t, sel, u, mask, width=0.065):
    """Black and yellow stripes along u where the mask is set."""
    import numpy as np
    from paint_lib import noise, rgb

    worn = noise(t.p[sel], 26, 3, 43) < 0.76
    c = np.where(((u / width) % 1 < 0.5)[:, None], rgb(232, 190, 32), rgb(24, 22, 20))
    t.col[sel] = np.where((mask & worn)[:, None], c, t.col[sel])


def eagle(size=256):
    """GDI's official sign as a dark print: 1 where the disc and the eagle are, 0 in the light fields."""
    from paint_lib import gdi_disc, gdi_emblem

    return gdi_disc(size) * (1 - gdi_emblem(size))


def mud(t, sel, top, amount=0.75):
    """Dust and dried earth, dense at the ground and fading out evenly towards the height top."""
    from paint_lib import mix, noise, rgb, step

    q = t.p[sel]
    grain = noise(q, 34, 4, 66)
    cake = amount * step(top, 0.12 * top, q[:, 2] + 0.45 * top * (noise(q, 9, 4, 65) - 0.5))
    cake *= 0.80 + 0.35 * grain
    t.col[sel] = mix(t.col[sel], mix(rgb(96, 72, 48), rgb(138, 108, 72), grain), cake)
    t.rough[sel] = mix(t.rough[sel], 0.95, cake)
    t.metal[sel] *= 1 - cake
    t.h[sel] += 0.004 * cake * (grain - 0.4)


def metals(t):
    """Steel, dark joints, gun metal and lamps, for the parts of these names."""
    from paint_lib import metal, rgb

    for name, colour, args in (("steel", (150, 150, 154), (1.0, 0.38, 0.75)), ("dark", (62, 64, 69), (1.4, 0.5, 0.55)),
                               ("gun", (52, 53, 58), (1.4, 0.36, 0.8))):
        if name in t.ids:
            metal(t, t[name], rgb(*colour), *args)
    if "lamp" in t.ids:
        s = t["lamp"]
        t.col[s], t.rough[s], t.glow[s] = rgb(255, 246, 214), 0.15, rgb(255, 236, 184)
    if "tail" in t.ids:
        s = t["tail"]
        t.col[s], t.rough[s], t.glow[s] = rgb(190, 24, 16), 0.25, rgb(220, 26, 14)


def worn(t, sel, colour, wear=1.0, dirt=0.9):
    """GDI paint after years in the field: faded and brushed downwards, brown runs below the edges, chips."""
    from paint_lib import armour, mix, noise, rgb, step

    armour(t, sel, rgb(*colour), wear, dirt=dirt, scale=0.8)
    q = t.p[sel]
    c = t.col[sel] * (0.86 + 0.28 * noise(q, (30, 30, 3), 3, 63))[:, None]
    run = step(0.52, 0.66, noise(q, (22, 22, 1.6), 4, 67)) * (abs(t.n[sel, 2]) < 0.6)
    c = mix(c, rgb(58, 42, 26), 0.42 * dirt * run)
    grime = step(0.80, 0.35, t.ao[sel]) * step(0.35, 0.60, noise(q, 9, 4, 68))
    t.col[sel] = mix(c, rgb(46, 36, 26), 0.45 * dirt * grime)


def boxed(u, v, half_u, half_v, r=0.02):
    """Distance from the outline of a rounded rectangle around 0, 0; negative inside."""
    import numpy as np

    return np.hypot(np.maximum(np.abs(u) - half_u + r, 0), np.maximum(np.abs(v) - half_v + r, 0)) - r


def badge(t, sel, u, v, size):
    """Official emblem: dark disc, light fields."""
    from paint_lib import gdi_disc, gdi_emblem, noise, rgb, mix, stamp

    ok = noise(t.p[sel], 26, 3, 41) < 0.78
    disc, light = stamp(gdi_disc(), 0.5 + u / size, 0.5 + v / size), stamp(gdi_emblem(), 0.5 + u / size, 0.5 + v / size)
    t.col[sel] = mix(mix(t.col[sel], rgb(34, 28, 22), 0.94 * disc * ok), rgb(214, 182, 122), 0.95 * light * ok)


COLOURS = {"dome": (188, 146, 66), "hull": (178, 134, 58), "belly": (138, 106, 50), "limb": (184, 141, 62), "shin": (168, 128, 60), "foot": (150, 116, 60)}


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    import numpy as np

    p, n = t.p, t.n
    for part, colour in COLOURS.items():
        worn(t, t[part], colour, dirt=0.95 if part == "belly" else 0.75)
    metals(t)
    # Bare discs and drums: brushed, spotted steel.
    s = t["disc"]
    metal(t, s, rgb(136, 136, 140), 1.0, 0.42, 0.7)
    t.col[s] *= (1 - 0.45 * step(0.62, 0.70, noise(p[s], 24, 3, 81)))[:, None]
    x, y, z = p.T.copy()
    side = np.abs(n[:, 0]) > 0.7
    if variant:
        z += RING
        team_paint(t, t["team"], 0.86, 0.68)
        s = t["team"]
        run = step(0.54, 0.70, noise(p[s], (24, 24, 1.8), 4, 67)) * (np.abs(n[s, 2]) < 0.6)
        t.col[s] *= (1 - 0.32 * run)[:, None]
        # Carapace: white stencil on the brow, bolts, louvres behind the dischargers, one seam round the top.
        s = t["dome"] & (n[:, 1] > 0.3) & (y > 0.30) & (z < 1.95)
        m = stamp(text_mask("B1570"), 0.5 - (x[s] - 0.02) / 0.32, (z[s] - 1.715) / 0.075) * (noise(p[s], 60, 2, 12) < 0.72)
        t.col[s] = mix(t.col[s], rgb(226, 214, 184), 0.75 * m)
        s = t["dome"] & (z < 1.80)
        for bx, by in ((0.415, 0.440), (0.270, 0.620), (0.475, 0.100), (0.330, -0.690)):
            d = np.sqrt((np.abs(x[s]) - bx) ** 2 + (y[s] - by) ** 2 + (0.6 * (z[s] - 1.705)) ** 2)
            darken(t, s, step(0.026, 0.020, d), 0.75, 0.004)
        s = t["dome"] & (np.abs(n[:, 0]) > 0.4) & (y < -0.24) & (y > -0.44) & (z > 1.70)
        darken(t, s, line(z[s] - 0.10 * y[s], 0.050, 0.020) * (np.abs(z[s] - 1.835) < 0.095) * (np.abs(y[s] + 0.345) < 0.060), 0.9, 0.010)
        s = t["dome"] & (np.abs(n[:, 0]) > 0.4) & (np.abs(y + 0.250) < 0.024) & (z > 1.72) & (z < 1.93)
        warning(t, s, z[s] + 0.6 * y[s], z[s] > 0, 0.055)
        # Hatch grating, throat of the sensor box.
        s = t["gun"] & (n[:, 2] > 0.6) & (x < 0) & (y > 0.02) & (y < 0.30) & (z > 1.95)
        darken(t, s, line(x[s] + y[s], 0.034, 0.012) + line(x[s] - y[s], 0.034, 0.012), 0.55, 0.004)
        s = t["mouth"]
        t.col[s], t.rough[s], t.metal[s] = rgb(30, 29, 28), 0.6, 0.4
        darken(t, s, line(z[s], 0.066, 0.018) * (n[s, 1] > 0.8), 0.7, 0.008)
        # Pods: a seam at the crease; the bolt with a slot in the middle plate.
        s = t["team"] & side & (np.abs(x) > 0.30) & (z < 1.65)
        darken(t, s, line(y[s] - 0.330, 9, 0.010) + line(y[s] + 0.060, 9, 0.010), 0.55)
        s = t["steel"] & (n[:, 1] > 0.7) & (y > 0.47) & (y < 0.49) & (x < 0.25)
        r, u = np.hypot(x[s] + 0.050, z[s] - 1.395), x[s] + 0.050
        t.col[s] = mix(t.col[s], rgb(196, 150, 50), (r < 0.022).astype(np.float32))
        darken(t, s, (r < 0.022) * (np.abs(z[s] - 1.395 + 0.3 * u) < 0.005), 0.8)
        # Gun: stripes on the drums, slots in the cradle, bore and band of the muzzle.
        s = t["disc"] & (y < 0.16)
        warning(t, s, y[s] + 0.6 * z[s], np.abs(z[s] - 1.372) < 0.020, 0.075)
        s = t["steel"] & (x > 0.70) & side & (y < 0.12) & (z < 1.33)
        darken(t, s, step(0.012, 0.007, np.abs(z[s] - 1.288)) * (((y[s] / 0.055) % 1) < 0.65), 0.9, 0.006)
        s = t["gun"] & (y > MUZZLE - 0.001)
        r = np.hypot(x[s] - GUN[0], z[s] - GUN[1])
        t.col[s] *= np.where(r < 0.046, 0.06, 1.25)[:, None]
        s = t["gun"] & (y > 0.86) & (y < MUZZLE - 0.13) & (x > 0.6) & (z < 1.45)
        t.col[s] *= (1.25 - 0.45 * step(1.15, 1.55, y[s]))[:, None]
        s = t["gun"] & (np.abs(y - 0.550) < 0.001) & (x > 0.6)
        t.col[s] = rgb(60, 96, 110)
        # Rear grille.
        s = t["dark"] & (n[:, 1] < -0.6) & (y < -0.45) & (np.abs(x) < 0.21) & (z > 1.44) & (z < 1.60)
        darken(t, s, line(z[s], 0.040, 0.016), 0.85, 0.008)
        return
    # No large chips on the thighs: they would read as print.
    s = t["limb"]
    lum = t.col[s].mean(1)
    t.col[s] *= np.maximum(1, 0.72 * np.median(lum) / np.maximum(lum, 0.01))[:, None]
    # "13" on its right thigh, the emblem on the left one, a small number on the left greave.
    s = t["limb"] & (n[:, 1] > 0.75) & (np.abs(x) > 0.20)
    u = x[s] - LEG_X * np.sign(x[s])
    right = x[s] > 0
    print_on(t, s, stamp(text_mask("13"), 0.5 - u / 0.180, (z[s] - 0.795) / 0.165) * right)
    keep = t.col[s].copy()
    badge(t, s, -u, (z[s] - 0.878) / 0.93, 0.225)
    t.col[s] = np.where(right[:, None], keep, t.col[s])
    s = t["shin"] & (n[:, 1] > 0.4) & (z > 0.18) & (z < 0.36) & (x < 0)
    print_on(t, s, stamp(text_mask("13"), 0.5 - (x[s] + LEG_X) / 0.130, (z[s] - 0.225) / 0.090))
    # Ribs at the knee, bolts of the hip disc.
    s = t["disc"] & (np.abs(n[:, 0]) < 0.4) & (y > KNEE[0] - 0.02) & (z < KNEE[1] + 0.09) & (z > 0.45)
    darken(t, s, line(z[s] - 0.5 * y[s], 0.034, 0.012), 0.75, 0.008)
    s = t["disc"] & side & (z > 0.45)
    r = np.hypot(y[s] - HIP[0], z[s] - HIP[1])
    darken(t, s, line(r - 0.118, 9, 0.010), 0.6)
    darken(t, s, step(0.034, 0.028, r), 0.7, 0.006)
    s = t["steel"] & side & (np.abs(y + 0.165) < 0.05) & (z > 0.45)
    darken(t, s, step(0.034, 0.028, np.hypot(y[s] + 0.165, z[s] - 0.540)), 0.9, 0.010)
    # Seam round the belly, and shins whose paint has come off in sheets.
    s = t["belly"]
    darken(t, s, line(z[s] - 1.095, 9, 0.010), 0.5)
    s = t["shin foot"]
    torn = step(0.575, 0.595, noise(p[s], 9.5, 4, 72)) * step(0.60, 0.40, z[s])
    rim = step(0.550, 0.575, noise(p[s], 9.5, 4, 72)) * step(0.60, 0.40, z[s])
    t.col[s] = mix(mix(t.col[s], rgb(84, 60, 32), 0.7 * rim), rgb(116, 84, 46), 0.75 * torn)
    t.h[s] -= 0.002 * torn
    mud(t, t["foot steel dark shin disc gun"], 0.16, 0.55)
