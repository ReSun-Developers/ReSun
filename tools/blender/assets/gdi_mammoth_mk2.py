"""GDI Mammoth Mk. II: huge walker on four columns, 3.7 m long and 2.45 m high. Front is +Y.

Shapes after Westwood's renders (hooded cab with two rows of windows, grey side plate, ball under the chin, leg columns with
hydraulic struts and spread toes), layout, proportions and team areas after the voxel model (HMEC): the head is half of the
length and the front hips sit before the broad back. Rocket racks, chin gun and rails are variants on sockets; sockets play
no clips, so the hull stays almost still while the legs walk."""
import math

from gdi_titan import badge, boxed, darken, metals, mud, plate, print_on, warning, worn

NAME = "gdi_mammoth_mk2"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_mammoth_mk2_art.tres"
SIZE = {"": 2048, "rail": 512, "rocket": 512, "chaingun": 256}
GRADE = (4.5, 0.85, 1.06)  # see paint_lib.grade
VARIANTS = ("", "rail", "rocket", "chaingun")
PARTS = ["hull", "sand", "neck", "back", "limb", "shin", "foot", "team", "plate", "steel", "piston", "dark", "gun", "lamp", "tail", "glass",
         "mouth", "spine", "warhead"]
BEVEL = 0.010

# The hull is written down LIFT lower than it stands on its legs.
LIFT = 0.170
RAIL, POD, NOSE_GUN = (0.955, -0.62, 1.720 + LIFT), (0.915, -1.27, 1.965 + LIFT), (0, 1.48, 1.020 + LIFT)
SOCKETS = [("rocket_l", "rocket", (-POD[0], *POD[1:]), 0.30, True, (0, 0, 0.18)), ("rocket_r", "rocket", POD, 0.30, True, (0, 0, 0.18)),
           ("chaingun", "chaingun", NOSE_GUN, 0.52),
           ("rail_l", "rail", (-RAIL[0], *RAIL[1:]), 1.26, False), ("rail_r", "rail", RAIL, 1.26, False)]

LEG_X, HIP_Z, ANKLE_Z, UPPER, LOWER = 0.490, 1.395, 0.110, 0.648, 0.639
# Name: side, y, and where the knee points: elbows of the front legs back, knees of the rear legs forward.
LEGS = {"fr": (1, 0.40, -1), "fl": (-1, 0.40, -1), "rr": (1, -1.27, 1), "rl": (-1, -1.27, 1)}


def bend(y, z, knee):
    """Turn of the two leg parts around X for an ankle that is y in front of and z below the hip."""
    d = min(math.hypot(y, z), UPPER + LOWER - 1e-4)
    a = math.atan2(y, z)
    return (math.degrees(a + knee * math.acos((UPPER**2 + d**2 - LOWER**2) / (2 * UPPER * d))),
            math.degrees(a - knee * math.acos((LOWER**2 + d**2 - UPPER**2) / (2 * LOWER * d))))


REST = bend(0, HIP_Z - ANKLE_Z, 1)[0]
KNEE_Y, KNEE_Z = UPPER * math.sin(math.radians(REST)), HIP_Z - UPPER * math.cos(math.radians(REST))


def profile(b, pts, parts, x0, x1, ends):
    """Bar along X from an outline of (y, z), counter-clockwise seen from +X, with a part for each edge; None leaves it out."""
    lo, hi = ([b.bm.verts.new((x, y, z)) for y, z in pts] for x in (x0, x1))
    for i, part in enumerate(parts):
        j = (i + 1) % len(pts)
        if part:
            b.face((lo[i], lo[j], hi[j], hi[i]), part)
            for e in ((lo[i], lo[j]), (hi[i], hi[j]), (lo[i], hi[i]), (lo[j], hi[j])):
                b._seam(*e)
    if ends:
        b.face(hi, ends)
        b.face(lo[::-1], ends)


def leg(b, name):
    from asset_lib import rect

    side, hip_y, knee = LEGS[name]
    x, ky = LEG_X, KNEE_Y * knee
    with b.at(loc=(0, hip_y, 0), mirror=side < 0):
        b.bone = f"thigh_{name}"
        # Hip: dark drum between two bright flanges.
        b.tube([(x - 0.230, 0, HIP_Z), (x + 0.190, 0, HIP_Z)], 0.165, 8, "dark")
        for x0, x1 in ((x - 0.205, x - 0.150), (x + 0.125, x + 0.180)):
            b.tube([(x0, 0, HIP_Z), (x1, 0, HIP_Z)], 0.205, 8, "sand", cap=x0 < x)
        # Upper leg: one long armoured block from the shoulder down to the joint.
        at = lambda z: ky * (HIP_Z - z) / (HIP_Z - KNEE_Z)
        b.loft([rect(x, at(z), z, hx, hy, 0.045) for z, hx, hy in
                ((KNEE_Z + 0.050, 0.175, 0.195), (KNEE_Z + 0.095, 0.197, 0.240), (1.230, 0.197, 0.240), (1.350, 0.165, 0.190))], "limb", cap=False)
        # Tall shield outside the hip.
        hip = [(-0.170, 1.085), (0.170, 1.085), (0.225, 1.145), (0.225, 1.500), (0.150, 1.580), (-0.150, 1.580), (-0.225, 1.500), (-0.225, 1.145)]
        plate(b, hip, x + 0.180, x + 0.292, 0.030, "hull")
        b.bone = f"shin_{name}"
        b.tube([(x - 0.195, ky, KNEE_Z), (x + 0.200, ky, KNEE_Z)], 0.165, 8, "plate", cap=True)
        # Lower leg: a box as long as the upper one, a little wider towards the foot.
        low = lambda z: ky * (z - ANKLE_Z) / (KNEE_Z - ANKLE_Z)
        b.loft([rect(x, low(z), z, hx, hy, 0.045) for z, hx, hy in
                ((0.075, 0.222, 0.262), (0.250, 0.218, 0.256), (KNEE_Z - 0.100, 0.198, 0.228), (KNEE_Z - 0.055, 0.170, 0.185))], "shin", floor=False)
        shin = [(low(0.50) - 0.120, 0.470), (low(0.50) + 0.120, 0.470), (low(0.55) + 0.185, 0.545), (low(0.90) + 0.185, 0.950), (low(0.95) + 0.115, 1.030),
                (low(0.95) - 0.115, 1.030), (low(0.90) - 0.185, 0.950), (low(0.55) - 0.185, 0.545)]
        plate(b, shin, x + 0.190, x + 0.272, 0.028, "team")
        # Raised plate before and behind the shin, over the seats of the struts.
        for s in (-1, 1):
            c, t = low(0.42) + 0.238 * s, low(0.62) + 0.222 * s
            lo = [(x - 0.140, c, 0.420), (x + 0.140, c, 0.420), (x + 0.125, c + 0.045 * s, 0.440), (x - 0.125, c + 0.045 * s, 0.440)]
            hi = [(x - 0.135, t, 0.635), (x + 0.135, t, 0.635), (x + 0.115, t + 0.040 * s, 0.610), (x - 0.115, t + 0.040 * s, 0.610)]
            b.prism(lo[::s], hi[::s], "sand", floor=True)
        b.bone = f"foot_{name}"
        b.loft([rect(x, 0, 0.0, 0.285, 0.310, 0.10), rect(x, 0, 0.055, 0.280, 0.305, 0.10), rect(x, 0, 0.115, 0.205, 0.235, 0.07)], "foot", floor=False)
        # Four spread toes; a piston leads from each up to a sleeve at a third of the shin.
        for a, near, far in ((0, 0.250, 0.545), (90, 0.225, 0.390), (180, 0.250, 0.545), (270, 0.225, 0.600)):
            b.bone = f"foot_{name}"
            with b.at(loc=(x, 0, 0), rot=(0, 0, a)):
                b.prism([(-0.155, near, 0), (0.155, near, 0), (0.125, far, 0), (-0.125, far, 0)],
                        [(-0.125, near, 0.125), (0.125, near, 0.125), (0.090, far - 0.040, 0.060), (-0.090, far - 0.040, 0.060)], "foot")
                b.tube([(0, far - 0.085, 0.060), (0, near + 0.005, 0.355)], 0.030, 4, "piston")
                b.tube([(0, far - 0.075, 0.050), (0, far * 0.7 + near * 0.3 - 0.055, 0.135)], 0.050, 4, "foot", cap=True)
            b.bone = f"shin_{name}"
            with b.at(loc=(x, low(0.33), 0), rot=(0, 0, a)):
                b.tube([(0, near * 0.7 + far * 0.3 - 0.010, 0.255), (0, near - 0.010, 0.400)], 0.050, 5, "dark", cap=True)


def head(b):
    """The tall cab: a hood around two rows of windows, each row the lip of a hopper."""
    from asset_lib import rect_y

    b.loft([rect_y(0, 0.960, 1.590, 0.240, 0.445, 0.07), rect_y(0, 1.000, 1.585, 0.252, 0.460, 0.07), rect_y(0, 1.610, 1.585, 0.252, 0.460, 0.07)], "hull", cap=False)
    b.loft([rect_y(0, 1.600, 1.585, 0.240, 0.450, 0.07), rect_y(0, 1.630, 1.585, 0.275, 0.485, 0.08), rect_y(0, 1.825, 1.585, 0.275, 0.485, 0.08),
            rect_y(0, 1.850, 1.585, 0.258, 0.468, 0.07), rect_y(0, 1.848, 1.585, 0.226, 0.436, 0.055), rect_y(0, 1.580, 1.585, 0.222, 0.432, 0.050)],
           ["sand", "sand", "sand", "sand", "mouth"], top="mouth", floor=False)
    for z in (0, -0.360):
        # Upper slope, window, panel that falls back below it.
        profile(b, [(1.590, 1.700 + z), (1.700, 1.700 + z), (1.800, 1.800 + z), (1.812, 1.885 + z), (1.600, 1.975 + z)],
                [None, "hull", "glass", "sand", None], -0.215, 0.215, None)
    profile(b, [(1.590, 1.155), (1.835, 1.155), (1.835, 1.185), (1.590, 1.300)], [None, "hull", "hull", None], -0.215, 0.215, None)
    # Chin, a dark collar for the ball.
    b.loft([rect_y(0, 1.080, 1.165, 0.170, 0.050, 0.02), rect_y(0, 1.200, 1.130, 0.205, 0.075, 0.03), rect_y(0, 1.690, 1.110, 0.205, 0.075, 0.03),
            rect_y(0, 1.780, 1.130, 0.170, 0.040, 0.02)], "back")
    # Search light on the brow and a hatch behind it.
    b.loft([rect_y(-0.110, 1.640, 2.085, 0.060, 0.045, 0.012), rect_y(-0.110, 1.800, 2.095, 0.066, 0.052, 0.015), rect_y(-0.110, 1.815, 2.095, 0.054, 0.042, 0.015)],
           ["dark", "dark"], top="lamp")
    b.lathe((0.060, 1.330, 2.030), [(0.125, 0, "sand"), (0.125, 0.045, "sand"), (0.095, 0.062, "sand"), (0, 0.062, "sand")], 8)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.box((0.165, 1.838, 1.218), (0.070, 0.030, 0.050), "lamp", floor=True)
            # Cheek with the number, louvre box above it, and the bare plate that hangs from the roof.
            plate(b, [(1.170, 1.190), (1.560, 1.190), (1.585, 1.220), (1.585, 1.930), (1.540, 1.975), (1.170, 1.975)], 0.245, 0.282, 0.014, "hull")
            plate(b, [(0.905, 1.250), (1.140, 1.250), (1.140, 2.000), (0.905, 1.985)], 0.225, 0.312, 0.014, "plate")
            plate(b, [(0.560, 1.110), (0.985, 1.110), (0.985, 1.420), (0.560, 1.420)], 0.205, 0.272, 0.022, "back")
            b.beam((0.250, 0.930, 1.760), (0.250, 0.030, 1.640), 0.070, 0.075, "dark")
            for y in (1.290, 1.500, 0.700, 0.360):
                b.box((0.238 if y < 1 else 0.268, y, 1.965), (0.050, 0.045, 0.090), "dark", taper=0.008)


def hull(b):
    from asset_lib import rect_y

    # Neck: the narrow half of the hull, up to the broad back.
    b.loft([rect_y(0, -0.050, 1.610, 0.222, 0.370, 0.05), rect_y(0, 0.970, 1.610, 0.232, 0.400, 0.06)], "neck", floor=False, cap=False)

    def section(y, grow, wide=0.705):
        half = [(0.60 * wide, 1.455 + grow * 0.5), (wide - 0.05 - grow, 1.455 + grow * 0.5), (wide - grow, 1.510 + grow * 0.5), (wide - grow, 1.850 - grow * 0.7),
                (0.250, 2.010 - grow * 0.7)]
        return [(x, y, z) for x, z in half[::-1]] + [(-x, y, z) for x, z in half]

    b.loft([section(-1.560, 0.075), section(-1.500, 0.0), section(0.040, 0.0), section(0.100, 0.060)], "back")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Raised roof plates beside the spine, with a shoulder that hangs over the edge.
            for y0, y1 in ((-1.440, -0.900), (-0.860, -0.360), (-0.320, 0.020)):
                rows = []
                for y in (y0, y1):
                    k = 0.025 if y == y0 else -0.025
                    rows.append(([(0.180, y, 2.020), (0.735, y, 1.835), (0.735, y, 1.730)], [(0.200, y + k, 2.075), (0.695, y + k, 1.912), (0.740, y + k, 1.755)]))
                (la, ha), (lb, hb) = rows
                b.prism([la[0], la[1], lb[1], lb[0]], [ha[0], ha[1], hb[1], hb[0]], "hull")
            # Arm to the rail and its collar.
            b.loft([[(0.66, y, z) for y, z in ((-0.86, 1.58), (-0.38, 1.58), (-0.38, 1.85), (-0.86, 1.85))],
                    [(0.86, y, z) for y, z in ((-0.80, 1.60), (-0.44, 1.60), (-0.44, 1.83), (-0.80, 1.83))]], "dark", floor=False, cap=False)
            for y in (0.40, -1.27):
                b.tube([(0.150, y, HIP_Z - LIFT), (0.330, y, HIP_Z - LIFT)], 0.125, 8, "dark")
            # Bracket between neck and back, seen above the front leg.
            b.prism([(0.215, 0.06, 1.300), (0.330, 0.06, 1.300), (0.330, 0.24, 1.300), (0.215, 0.24, 1.300)],
                    [(0.215, 0.06, 1.800), (0.330, 0.06, 1.800), (0.330, 0.12, 1.800), (0.215, 0.12, 1.800)], "plate", floor=True)
            # Flood light on the front of the back.
            b.box((0.500, 0.105, 1.700), (0.150, 0.060, 0.130), "dark", floor=True)
            b.box((0.500, 0.137, 1.700), (0.100, 0.020, 0.080), "lamp")
            # Rear: exhausts, lights and a bumper over the hips.
            b.tube([(0.420, -1.500, 1.740), (0.420, -1.680, 1.765)], 0.085, 8, "gun", cap=True)
            b.box((0.420, -1.568, 1.560), (0.200, 0.030, 0.060), "tail", floor=True)
    # Spine of bare metal, closed by a block over the tail.
    b.loft([rect_y(0, -1.660, 1.985, 0.105, 0.070, 0.02), rect_y(0, -1.560, 2.015, 0.135, 0.090, 0.03), rect_y(0, 0.060, 2.015, 0.135, 0.090, 0.03),
            rect_y(0, 0.180, 2.000, 0.105, 0.050, 0.02)], "spine")
    b.loft([rect_y(0, 0.140, 1.985, 0.155, 0.045, 0.02), rect_y(0, 0.980, 2.000, 0.165, 0.052, 0.02)], "hull", floor=False)
    b.loft([rect_y(0, -1.640, 1.700, 0.220, 0.170, 0.03), rect_y(0, -1.540, 1.700, 0.240, 0.190, 0.03)], "dark", cap=False)
    # Deep keel between the legs.
    b.loft([rect_y(0, -1.560, 1.350, 0.150, 0.150, 0.03), rect_y(0, -1.440, 1.268, 0.222, 0.272, 0.05), rect_y(0, 0.480, 1.268, 0.222, 0.272, 0.05),
            rect_y(0, 1.020, 1.330, 0.190, 0.160, 0.04)], "neck")
    first = len(b.bm.verts)
    head(b)
    # The nose is askew: its roof falls towards the front and its face leans back.
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        up, front = max(0.0, (v.co.z - 1.10) / 0.95), max(0.0, (v.co.y - 1.17) / 0.68)
        v.co.z -= 0.115 * min(up, 1.0) * front
        v.co.y -= 0.075 * up * min(1.0, max(0.0, (v.co.y - 1.17) / 0.40))
    b.tube([(0.160, 0.560, 1.98), (0.160, 0.560, 2.06), (0.160, 0.520, 2.72)], [0.020, 0.011, 0.006], 4, "gun", cap=True)


def body(b):
    b.bone = "hull"
    with b.at(loc=(0, 0, LIFT)):
        hull(b)
    for name in LEGS:
        leg(b, name)


def rail(b):
    """Twin bores in a long housing; the origin is the middle of the hub."""
    from asset_lib import rect_y

    b.loft([rect_y(0, 0.200, 0, 0.140, 0.220, 0.05), rect_y(0, 0.235, 0, 0.165, 0.245, 0.060), rect_y(0, 1.225, 0, 0.165, 0.245, 0.060),
            rect_y(0, 1.250, 0, 0.150, 0.230, 0.055), rect_y(0, 1.248, 0, 0.132, 0.212, 0.045), rect_y(0, 1.190, 0, 0.128, 0.208, 0.045)],
           ["team", "team", "team", "team", "dark"], top="dark")
    for z in (0.112, -0.112):
        with b.at(loc=(0, 0, z), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.092, 1.185, "gun"), (0.092, 1.262, "gun"), (0.064, 1.262, "mouth"), (0, 1.150, "mouth")], 10)
    # Hub with a big round cover outside.
    b.loft([rect_y(0, -0.240, 0, 0.135, 0.215, 0.05), rect_y(0, 0.240, 0, 0.135, 0.215, 0.05)], "steel", floor=False, cap=False)
    for s in (-1, 1):
        with b.at(rot=(0, 90, 0), mirror=s < 0):
            b.lathe((0, 0, 0), [(0.205, 0.110, "plate"), (0.205, 0.175, "plate"), (0.150, 0.200, "plate"), (0.060, 0.200, "steel"), (0, 0.215, "steel")], 10)
    # Rear part: a step higher and lower than the front, with a heavy foot below.
    b.loft([rect_y(0, -0.910, 0, 0.125, 0.180, 0.05), rect_y(0, -0.870, 0, 0.158, 0.235, 0.055), rect_y(0, -0.260, 0, 0.158, 0.235, 0.055),
            rect_y(0, -0.225, 0, 0.140, 0.215, 0.05)], "hull")
    b.prism([(-0.105, -0.760, -0.315), (0.105, -0.760, -0.315), (0.105, -0.330, -0.315), (-0.105, -0.330, -0.315)],
            [(-0.130, -0.840, -0.215), (0.130, -0.840, -0.215), (0.130, -0.250, -0.215), (-0.130, -0.250, -0.215)], "back", floor=True)


def rocket(b):
    """Box with two rows of four rockets under a hood; the origin is on top of the rail."""
    from asset_lib import rect_y

    b.lathe((0, 0, 0), [(0.105, -0.030, "dark"), (0.085, 0.060, "dark")], 8)
    b.loft([rect_y(0, -0.310, 0.150, 0.165, 0.085, 0.02), rect_y(0, -0.270, 0.155, 0.200, 0.115, 0.02), rect_y(0, 0.235, 0.155, 0.200, 0.115, 0.02),
            rect_y(0, 0.250, 0.155, 0.188, 0.103, 0.015)], ["dark", "team", "steel"], top="steel")
    # Hood that hangs over the face.
    b.prism([(-0.206, -0.280, 0.262), (0.206, -0.280, 0.262), (0.206, 0.300, 0.268), (-0.206, 0.300, 0.268)],
            [(-0.190, -0.240, 0.312), (0.190, -0.240, 0.312), (0.190, 0.270, 0.312), (-0.190, 0.270, 0.312)], "team", floor=True)
    for s in (-1, 1):
        b.box((0.210 * s, 0.00, 0.150), (0.030, 0.160, 0.080), "dark", floor=True)
    b.tube([(0.150, -0.230, 0.300), (0.150, -0.260, 0.780)], 0.007, 3, "gun")
    for i in range(4):
        for k in range(2):
            with b.at(loc=(-0.138 + 0.092 * i, 0.248, 0.105 + 0.098 * k), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(0.034, 0.0, "warhead"), (0.025, 0.026, "warhead"), (0, 0.040, "warhead")], 6)


def chaingun(b):
    """Ball under the chin: a gun with two barrels, and a lamp below it."""
    from asset_lib import rect_y

    r = 0.165
    b.lathe((0, 0, 0), [(0, -r, "sand"), (r * 0.60, -r * 0.80, "sand"), (r * 0.95, -r * 0.31, "sand"), (r, r * 0.12, "sand"), (r * 0.80, r * 0.60, "sand")], 12)
    b.loft([rect_y(0, 0.060, -0.030, 0.062, 0.062, 0.02), rect_y(0, 0.210, -0.030, 0.055, 0.055, 0.02), rect_y(0, 0.225, -0.030, 0.045, 0.045, 0.02)], "dark", floor=False)
    for s in (-1, 1):
        b.tube([(0.024 * s, 0.210, -0.030), (0.024 * s, 0.520, -0.030)], 0.019, 5, "gun", cap=True)
    b.loft([rect_y(0, 0.340, -0.030, 0.050, 0.028, 0.01), rect_y(0, 0.390, -0.030, 0.050, 0.028, 0.01)], "steel")
    b.loft([rect_y(0, 0.020, -0.130, 0.050, 0.038, 0.01), rect_y(0, 0.135, -0.130, 0.044, 0.034, 0.01), rect_y(0, 0.142, -0.130, 0.032, 0.024, 0.01)], "hull", top="lamp")


def shape(b, variant):
    {"": body, "rail": rail, "rocket": rocket, "chaingun": chaingun}[variant](b)
    b.bm.normal_update()


JOINTS = {"hull": (None, (0, 0, 1.6))}
for _n, (_s, _y, _k) in LEGS.items():
    JOINTS[f"thigh_{_n}"] = ("hull", (LEG_X * _s, _y, HIP_Z))
    JOINTS[f"shin_{_n}"] = (f"thigh_{_n}", (LEG_X * _s, _y + KNEE_Y * _k, KNEE_Z))
    JOINTS[f"foot_{_n}"] = (f"shin_{_n}", (LEG_X * _s, _y, ANKLE_Z))
# 4 cells of speed are 2.4 m/s. A foot stands for 60 % of the cycle and goes back 0.672 m in that time.
STEP, STAND = 0.672, 0.60
SECONDS = STEP / STAND / 2.4
PHASE = {"fr": 0.0, "rl": 0.06, "fl": 0.5, "rr": 0.56}


def legs(pose, feet, drop=0.0, back=0.0):
    """feet: {name: (forward, lift, pitch)}; the hull goes down by drop and back."""
    pose["hull"] = ((0, -back, -drop), pose.get("hull", (0, (0, 0, 0)))[1])
    for name, (forward, lift, pitch) in feet.items():
        knee = LEGS[name][2]
        a, c = bend(forward + back, HIP_Z - drop - ANKLE_Z - lift, knee)
        a0, c0 = bend(0, HIP_Z - ANKLE_Z, knee)
        t, s = a - a0, c - c0
        pose[f"thigh_{name}"] = ((0, 0, 0), (t, 0, 0))
        pose[f"shin_{name}"] = ((0, 0, 0), (s - t, 0, 0))
        pose[f"foot_{name}"] = ((0, 0, 0), (pitch - s, 0, 0))
    return pose


def walk(t):
    t %= 1.0
    if t < STAND:
        return STEP * (0.5 - t / STAND), 0.0, 0.0
    s = (t - STAND) / (1 - STAND)
    return STEP * (s * s * (3 - 2 * s) - 0.5), 0.17 * math.sin(math.pi * s), -8 * math.sin(math.tau * s) * (1 - 0.4 * s)


def idle(t):
    drop = 0.002 + 0.002 * math.sin(math.tau * t)
    return legs({}, {n: (0, 0, 0) for n in LEGS}, drop)


def move(t):
    drop = 0.048 + 0.004 * math.cos(2 * math.tau * t)
    return legs({}, {n: walk(t + p) for n, p in PHASE.items()}, drop)


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 7)
    return legs({}, {n: (0, 0, 0) for n in LEGS}, 0.030 * kick, 0.045 * kick)


CLIPS = {"idle": (4.0, idle), "move": (SECONDS, move), "fire": (0.6, fire)}


COLOURS = {"hull": (180, 138, 62), "sand": (200, 163, 94), "neck": (116, 97, 58), "back": (96, 79, 50), "limb": (156, 120, 60), "shin": (142, 111, 62),
           "foot": (146, 114, 64)}


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T.copy()
    for part, colour in COLOURS.items():
        worn(t, t[part], colour, dirt=0.75 if part in ("hull", "sand") else 0.95)
    metals(t)
    metal(t, t["piston"], rgb(98, 124, 170), 0.6, 0.25, 0.8)
    # Bare plates: bluish steel with streaks of old paint.
    s = t["plate"]
    metal(t, s, rgb(116, 116, 128), 1.0, 0.5, 0.55)
    streak = step(0.50, 0.64, noise(p[s], (26, 26, 2.0), 4, 69))
    t.col[s] = mix(t.col[s], rgb(92, 70, 46), 0.55 * streak)
    team_paint(t, t["team"], 0.84, 0.66)
    s = t["team"]
    run = step(0.54, 0.70, noise(p[s], (24, 24, 1.8), 4, 67)) * (np.abs(n[s, 2]) < 0.6)
    t.col[s] *= (1 - 0.32 * run)[:, None]
    s = t["mouth"]
    t.col[s], t.rough[s], t.metal[s] = rgb(20, 20, 22), 0.8, 0.2
    s = t["glass"]
    t.col[s], t.rough[s] = rgb(28, 58, 96), 0.12
    s = t["warhead"]
    t.col[s], t.rough[s] = rgb(172, 40, 30) * (0.85 + 0.3 * noise(p[s], 30, 2, 71))[:, None], 0.4
    side = np.abs(n[:, 0]) > 0.75
    if variant == "rail":
        s = t["team"] & side
        # One closed panel with grip slots, and the number.
        darken(t, s, line(boxed(y[s] - 0.730, z[s], 0.430, 0.165, 0.04), 9, 0.010), 0.6)
        slot = step(0.016, 0.009, np.abs(np.abs(z[s]) - 0.045)) * step(0.86, 0.87, y[s]) * step(1.08, 1.07, y[s])
        darken(t, s, slot, 0.85, 0.008)
        m = stamp(text_mask("17"), 0.5 + (y[s] - 0.55) * np.sign(x[s]) / 0.27, (z[s] + 0.095) / 0.19)
        print_on(t, s, m)
        t.team[s] *= 1 - 0.9 * m
        s = t["hull"] & side
        warning(t, s, y[s] + 0.8 * z[s], (y[s] > -0.330) & (y[s] < -0.265), 0.10)
        darken(t, s, line(boxed(y[s] + 0.600, z[s], 0.190, 0.150, 0.03), 9, 0.010), 0.6)
        darken(t, s, line(z[s], 0.052, 0.020) * (np.abs(y[s] + 0.600) < 0.120) * (np.abs(z[s]) < 0.105), 0.85, 0.008)
        s = t["dark"] & (n[:, 1] > 0.7) & (y > 1.1)
        t.col[s] = rgb(126, 98, 56) * (0.8 + 0.4 * noise(p[s], 20, 3, 5))[:, None]
        darken(t, s, line(x[s], 0.026, 0.011) * (np.abs(z[s]) < 0.026) * (np.abs(x[s]) < 0.080), 0.9, 0.006)
        return
    if variant == "rocket":
        s = t["steel"] & (n[:, 1] > 0.7)
        u, v = (x[s] + 0.046) / 0.092, (z[s] - 0.105) / 0.098
        r = np.hypot((u - np.rint(u)) * 0.092, (v - np.clip(np.rint(v), 0, 1)) * 0.098)
        darken(t, s, (r < 0.041) * (np.abs(x[s]) < 0.185), 0.93, 0.004)
        s = t["team"] & side
        darken(t, s, line(y[s] + 0.205, 9, 0.010), 0.5)
        s = t["dark"] & (n[:, 1] < -0.7)
        darken(t, s, line(z[s], 0.045, 0.018), 0.8, 0.006)
        return
    if variant == "chaingun":
        s = t["sand"]
        darken(t, s, line(z[s] + 0.035, 9, 0.008), 0.6)
        return
    # Heights of the hull as they are written down in hull(); ground is the height of the legs.
    ground, z = z, z - LIFT
    # Back to the straight nose, as it was before body() bent it.
    up, front = np.clip((z - 1.10) / 0.95, 0, None), np.clip((y - 1.17) / 0.68, 0, None)
    y = y + 0.075 * up * np.clip((y - 1.17) / 0.40, 0, 1)
    z = z + 0.115 * np.minimum(up, 1) * front
    metal(t, t["spine"], rgb(150, 150, 156), 1.0, 0.42, 0.7)
    s = t["spine"] & (n[:, 2] > 0.7) & (y < 0.1)
    darken(t, s, step(0.030, 0.022, np.abs(np.abs(x[s]) - 0.060)) * (y[s] > -1.52), 0.72, 0.012)
    # Windows glow blue under their lip, in three panes.
    s = t["glass"]
    pane = 1 - line(x[s] + 0.0715, 0.143, 0.010)
    t.glow[s] = rgb(44, 104, 190) * (0.5 * pane * (0.7 + 0.5 * noise(p[s], 9, 2, 9)))[:, None]
    # Hopper panels below the windows: a closed outline.
    s = t["hull"] & (y > 1.60) & (y < 1.81) & (np.abs(x) < 0.216) & (n[:, 2] < 0)
    c = np.where(z[s] > 1.62, 1.750, 1.390)
    darken(t, s, line(boxed(x[s], z[s] - c, 0.160, 0.034, 0.012), 9, 0.008), 0.55)
    # Cheeks: louvres above, the number below them.
    s = t["hull"] & side & (y > 1.15) & (y < 1.60) & (np.abs(x) > 0.26) & (z > 1.1)
    f = np.sign(x[s])
    vent = np.abs(y[s] - 1.300) < 0.085
    slot = line(z[s] + 0.25 * y[s], 0.048, 0.022) * vent * (np.abs(z[s] - 1.790) < 0.135)
    darken(t, s, line(boxed(y[s] - 1.300, z[s] - 1.790, 0.105, 0.155, 0.015), 9, 0.008), 0.55)
    darken(t, s, slot, 0.9, 0.012)
    print_on(t, s, stamp(text_mask("17"), 0.5 + (y[s] - 1.375) * f / 0.30, (z[s] - 1.340) / 0.235))
    # Emblem on the hip shields.
    s = t["hull"] & side & (np.abs(x) > 0.75) & (ground < 1.60) & (y < 1)
    c = np.where(y[s] > -0.4, 0.40, -1.27)
    badge(t, s, (y[s] - c) * np.sign(x[s]), ground[s] - 1.335, 0.310)
    # Roof plates: neighbours differ in tone, one outline each, vents on the last pair.
    s = t["hull"] & (np.abs(x) > 0.18) & (y < 0.03) & (z > 1.70)
    t.col[s] *= np.where(y[s] < -0.88, 0.80, np.where(y[s] < -0.34, 1.0, 0.90))[:, None]
    s = s & (n[:, 2] > 0.6)
    c = np.where(y[s] < -0.88, -1.170, np.where(y[s] < -0.34, -0.610, -0.150))
    h = np.where(y[s] < -0.88, 0.190, np.where(y[s] < -0.34, 0.170, 0.100))
    darken(t, s, line(boxed(y[s] - c, np.abs(x[s]) - 0.450, h, 0.165, 0.03), 9, 0.010), 0.5)
    vent = line(y[s], 0.066, 0.030) * (np.abs(np.abs(x[s]) - 0.45) < 0.110) * (np.abs(y[s] + 1.170) < 0.135)
    darken(t, s, vent, 0.88, 0.012)
    # Neck and keel: a hatch, and grime that thickens downwards.
    s = t["neck"] & side
    t.col[s] *= (0.62 + 0.38 * step(0.95, 1.55, z[s]))[:, None]
    darken(t, s, line(boxed(y[s] + 0.480, z[s] - 1.260, 0.330, 0.120, 0.03), 9, 0.012), 0.55)
    # Warning stripes along the lower rim of the hood.
    s = t["sand"] & (n[:, 1] > 0.5) & (y > 1.80) & (z < 1.140)
    warning(t, s, x[s] + 0.8 * z[s], z[s] > 0, 0.080)
    # Lower legs: paint torn off in sheets, bare metal under it.
    s = t["shin foot sand"] & (ground < 0.68)
    z = ground
    torn = step(0.585, 0.605, noise(p[s], 8.5, 4, 72)) * step(0.68, 0.40, z[s])
    rim = step(0.565, 0.585, noise(p[s], 8.5, 4, 72)) * step(0.68, 0.40, z[s])
    t.col[s] = mix(mix(t.col[s], rgb(70, 50, 30), 0.6 * rim), rgb(104, 104, 112), 0.8 * torn)
    t.metal[s] = np.maximum(t.metal[s], 0.55 * torn)
    t.h[s] -= 0.003 * torn
    # Chin of the upper leg: a grille between two bolts.
    s = t["limb"] & (np.abs(n[:, 1]) > 0.7) & (np.abs(z - 1.040) < 0.18)
    u = np.abs(x[s]) - LEG_X
    darken(t, s, line(boxed(u, z[s] - 1.040, 0.125, 0.130, 0.02), 9, 0.010), 0.55)
    s = t["plate"] & (z < 0.95) & (np.abs(n[:, 0]) < 0.4)
    darken(t, s, line(np.abs(x[s]) - LEG_X, 0.052, 0.020), 0.75, 0.010)
    s = t["dark"] & (n[:, 1] < -0.7) & (y < -1.5) & (z > 1.5 + LIFT)
    darken(t, s, line(z[s], 0.060, 0.026) * (np.abs(x[s]) < 0.19), 0.8, 0.010)
    mud(t, t["foot steel dark sand shin team piston"], 0.18, 0.45)
