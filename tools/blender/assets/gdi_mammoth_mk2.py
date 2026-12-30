"""GDI Mammoth Mk. II: huge walker on four columns, 3.7 m long and 2.45 m high. Front is +Y.

Shapes after Westwood's renders (hooded cab with two rows of windows, steel side plate, dark boom along the neck, ball under the chin,
leg columns with tall shields, thick struts from the shins to spread toes), layout, proportions and team areas after the voxel model
(HMEC): the head is half of the length and the front hips sit before the broad back. Rocket racks, chin gun and rails are variants on
sockets; sockets play no clips, so the hull only sinks a little under every pair of steps. The struts have bones of their own, like real
hydraulic cylinders: the rods turn in their seats on the toes, the sleeves on the shins, and the rods slide in the sleeves.
Painted instead of built: the hooks and louvres of the neck, hatches, plates of the back, lights of the hull."""
import math

from kit import prune, solid
from materials_gdi import bare_steel, black_openings, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_mammoth_mk2"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_mammoth_mk2_art.tres"
SIZE = {"": 1536, "rail": 512, "rocket": 384, "chaingun": 256}
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.010
SHARP = 24
VARIANTS = ("", "rail", "rocket", "chaingun")
PARTS = ["shell", "hopper", "glass", "mouth", "chin", "plate", "boom", "light", "neck", "back", "roof", "spine", "keel", "rear", "arm", "exhaust", "antenna",
         "hip", "limb", "shield", "knee", "shin", "guard", "sleeve", "ankle", "foot", "toe", "rod", "rail", "tail", "hub", "disc", "bore", "pod", "face", "warhead",
         "post", "ball", "gun", "lamp", "lens"]

# The hull is written down LIFT lower than it stands on its legs.
LIFT = 0.170
RAIL, POD, NOSE_GUN = (0.955, -0.62, 1.720 + LIFT), (0.915, -1.27, 1.965 + LIFT), (0, 1.48, 0.950 + LIFT)
SOCKETS = [("rocket_l", "rocket", (-POD[0], *POD[1:]), 0.30, True, (0, 0, 0.18)), ("rocket_r", "rocket", POD, 0.30, True, (0, 0, 0.18)),
           ("chaingun", "chaingun", NOSE_GUN, 0.52),
           ("rail_l", "rail", (-RAIL[0], *RAIL[1:]), 1.26, False), ("rail_r", "rail", RAIL, 1.26, False)]

LEG_X, HIP_Z, ANKLE_Z, UPPER, LOWER = 0.490, 1.395, 0.110, 0.648, 0.639
# Name: side, y, and where the knee points: elbows of the front legs back, knees of the rear legs forward.
LEGS = {"fr": (1, 0.40, -1), "fl": (-1, 0.40, -1), "rr": (1, -1.27, 1), "rl": (-1, -1.27, 1)}
# Struts: seats on the toes and middles of the sleeves on the shin, both as distance from the middle of the leg.
SEATS, SLEEVE = {0: 0.470, 90: 0.360, 180: 0.470, 270: 0.480}, 0.215
SEAT_Z, ROD = 0.085, {0: 0.515, 90: 0.360, 180: 0.515, 270: 0.360}
MOUTH = 0.100  # from the middle of a sleeve to its open end


def sleeve_z(a, knee):
    """Height of a sleeve: at the sides below the guard, low where the shin is cut back for the knee, high where the strut gets short."""
    return 0.400 if a in (90, 270) else 0.380 if (a == 0) == (knee < 0) else 0.460


def bend(y, z, knee):
    """Turn of the two leg parts around X for an ankle that is y in front of and z below the hip."""
    d = min(math.hypot(y, z), UPPER + LOWER - 1e-4)
    a = math.atan2(y, z)
    return (math.degrees(a + knee * math.acos((UPPER**2 + d**2 - LOWER**2) / (2 * UPPER * d))),
            math.degrees(a - knee * math.acos((LOWER**2 + d**2 - UPPER**2) / (2 * LOWER * d))))


REST = bend(0, HIP_Z - ANKLE_Z, 1)[0]
KNEE_Y, KNEE_Z = UPPER * math.sin(math.radians(REST)), HIP_Z - UPPER * math.cos(math.radians(REST))


def panel(b, outline, x0, x1, inset, part):
    """Thick plate on a side: outline of (y, z), counter-clockwise seen from +X, slanted towards its face."""
    cy, cz = (sum(p[i] for p in outline) / len(outline) for i in (0, 1))
    hy, hz = (max(abs(p[i] - c) for p in outline) for i, c in ((0, cy), (1, cz)))
    b.prism([(x0, y, z) for y, z in outline], [(x1, cy + (y - cy) * (1 - inset / hy), cz + (z - cz) * (1 - inset / hz)) for y, z in outline], part)


def cut_box(y, z, hy, hz, cut):
    """Outline of (y, z) with cut corners."""
    return [(y - hy + cut, z - hz), (y + hy - cut, z - hz), (y + hy, z - hz + cut), (y + hy, z + hz - cut), (y + hy - cut, z + hz), (y - hy + cut, z + hz),
            (y - hy, z + hz - cut), (y - hy, z - hz + cut)]


def leg(b, name):
    from asset_lib import rect

    side, hip_y, knee = LEGS[name]
    x, ky = LEG_X, KNEE_Y * knee
    # The knee closes on the side it points away from: there both leg parts are cut back.
    shut = lambda y: 0.62 * max(0.0, (ky - y) * knee - 0.03)
    with b.at(loc=(0, hip_y, 0), mirror=side < 0):
        b.bone = f"thigh_{name}"
        # Hip drum, from the keel through the leg into the shield.
        b.tube([(0.180, 0, HIP_Z), (x + 0.200, 0, HIP_Z)], 0.178, 8, "hip")
        at = lambda z: ky * (HIP_Z - z) / (HIP_Z - KNEE_Z)
        low = [(px, y, KNEE_Z + 0.055 + shut(y)) for px, y, _ in rect(x, at(KNEE_Z), 0, 0.190, 0.215, 0.045)]
        chin = [(px, y, max(z + 0.040, KNEE_Z + 0.135)) for (px, y, _), (_, _, z) in zip(rect(x, at(0.880), 0, 0.212, 0.250, 0.050), low)]
        b.loft([low, chin, rect(x, at(1.250), 1.250, 0.212, 0.250, 0.050), rect(x, at(1.420), 1.420, 0.165, 0.170, 0.045)], "limb")
        # Tall shield outside the hip.
        panel(b, cut_box(0, 1.315, 0.235, 0.230, 0.070), x + 0.170, x + 0.300, 0.035, "shield")
        b.bone = f"shin_{name}"
        b.tube([(x - 0.200, ky, KNEE_Z), (x + 0.225, ky, KNEE_Z)], 0.168, 8, "knee", cap=True)
        # Lower leg: a column as long as the upper one, wider towards the foot, cut back at the ankle.
        line = lambda z: ky * (z - ANKLE_Z) / (KNEE_Z - ANKLE_Z)
        top = [(px, y, KNEE_Z - 0.055 - shut(y)) for px, y, _ in rect(x, line(KNEE_Z), 0, 0.200, 0.215, 0.045)]
        neck = [(px, y, min(z - 0.040, KNEE_Z - 0.115)) for (px, y, _), (_, _, z) in zip(rect(x, line(0.640), 0, 0.232, 0.255, 0.050), top)]
        b.loft([rect(x, 0, 0.215, 0.180, 0.140, 0.050), rect(x, line(0.310), 0.310, 0.245, 0.270, 0.060), neck, top], "shin")
        # Guard beside the knee, over the lower end of the upper leg.
        panel(b, cut_box(line(0.720), 0.755, 0.205, 0.270, 0.075), x + 0.216, x + 0.312, 0.030, "guard")
        b.bone = f"foot_{name}"
        with b.at(loc=(x, 0, 0)):
            b.tube([(0, 0, 0.040), (0, 0, 0.200)], 0.150, 6, "ankle")
            b.loft([rect(0, 0, 0.0, 0.270, 0.280, 0.10), rect(0, 0, 0.060, 0.215, 0.225, 0.08)], "foot", floor=False)
        # Four spread toes, thick at the seat of the strut.
        for a, seat in SEATS.items():
            with b.at(loc=(x, 0, 0), rot=(0, 0, a)):
                # A flat block with one hard bevel in front.
                far, near = seat + 0.125, 0.190
                rows = [[(-w, y, 0), (w, y, 0), (w * 0.84, y - e, z), (-w * 0.84, y - e, z)] for w, y, e, z in
                        ((0.150, near, 0.0, 0.045), (0.150, seat - 0.090, 0.0, 0.118), (0.146, seat + 0.062, 0.0, 0.118), (0.122, far, 0.010, 0.042))]
                put = [[b.bm.verts.new(q) for q in r] for r in rows]
                for p, q in zip(put, put[1:]):
                    for i in (1, 2, 3):
                        b.face((p[i], q[i], q[(i + 1) % 4], p[(i + 1) % 4]), "toe")
                b.face(put[-1][::-1], "toe")
        for kind, angles in (("front", (0,)), ("back", (180,)), ("side", (90, 270))):
            for a in angles:
                with b.at(loc=(x, 0, 0), rot=(0, 0, a)):
                    d, h = SEATS[a] - SLEEVE, sleeve_z(a, knee) - SEAT_Z
                    k = 1 / math.hypot(d, h)
                    b.bone = f"{kind}_{name}"
                    b.tube([(0, SEATS[a], SEAT_Z), (0, SEATS[a] - ROD[a] * d * k, SEAT_Z + ROD[a] * h * k)], 0.044, 8, "rod")
                    b.bone = f"{kind}_sleeve_{name}"
                    b.tube([(0, SLEEVE + s * d * k, sleeve_z(a, knee) - s * h * k) for s in (-0.110, MOUTH)], [0.048, 0.072], 8, "sleeve")
                    b.bm.verts.ensure_lookup_table()
                    b.face(b.bm.verts[-8:], "sleeve")


def head(b):
    """The tall cab: a hood around two rows of windows, each row the lip of a hopper."""
    from asset_lib import rect_y

    b.loft([rect_y(0, 0.950, 1.590, 0.236, 0.440, 0.07), rect_y(0, 1.010, 1.585, 0.280, 0.482, 0.08), rect_y(0, 1.800, 1.585, 0.280, 0.482, 0.08),
            rect_y(0, 1.850, 1.585, 0.254, 0.456, 0.07), rect_y(0, 1.848, 1.585, 0.224, 0.428, 0.05), rect_y(0, 1.590, 1.585, 0.218, 0.420, 0.05)],
           ["shell", "shell", "shell", "shell", "mouth"], top="mouth", floor=False)
    for z in (0, -0.360):
        # Lip, window, panel that falls back below it.
        rows = [(1.600, 1.975 + z, "hopper"), (1.806, 1.895 + z, "glass"), (1.794, 1.805 + z, "hopper"), (1.700, 1.690 + z, "mouth"), (1.595, 1.690 + z, None)]
        for (y0, z0, part), (y1, z1, _) in zip(rows, rows[1:]):
            b.face([b.bm.verts.new(q) for q in ((-0.222, y0, z0), (-0.222, y1, z1), (0.222, y1, z1), (0.222, y0, z0))], part)
    rows = [(1.600, 1.300), (1.825, 1.195), (1.846, 1.150)]
    for (y0, z0), (y1, z1) in zip(rows, rows[1:]):
        b.face([b.bm.verts.new(q) for q in ((-0.222, y0, z0), (-0.222, y1, z1), (0.222, y1, z1), (0.222, y0, z0))], "hopper")
    # Chin: a broad collar for the ball.
    b.loft([rect_y(0, 1.080, 1.170, 0.150, 0.050, 0.02), rect_y(0, 1.240, 1.110, 0.205, 0.085, 0.03), rect_y(0, 1.690, 1.100, 0.205, 0.080, 0.03),
            rect_y(0, 1.780, 1.130, 0.165, 0.040, 0.02)], "chin")
    # Search light on the brow.
    b.prism([(-0.175, 1.590, 2.030), (-0.045, 1.590, 2.030), (-0.045, 1.805, 2.030), (-0.175, 1.805, 2.030)],
            [(-0.160, 1.620, 2.150), (-0.060, 1.620, 2.150), (-0.050, 1.790, 2.160), (-0.170, 1.790, 2.160)], "light")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # The bare plate that hangs from the roof, and the dark boom from it to the back.
            panel(b, [(0.880, 1.220), (1.140, 1.220), (1.140, 2.010), (0.880, 1.990)], 0.215, 0.330, 0.016, "plate")
            b.beam((0.255, 0.900, 1.770), (0.255, 0.020, 1.650), 0.100, 0.100, "boom")


def hull(b):
    from asset_lib import rect_y

    # Neck: the narrow half of the hull, up to the broad back.
    b.loft([rect_y(0, -0.050, 1.610, 0.222, 0.390, 0.05), rect_y(0, 0.990, 1.610, 0.236, 0.415, 0.06)], "neck", floor=False, cap=False)

    def section(y, grow, wide=0.705):
        half = [(0.60 * wide, 1.455 + grow * 0.5), (wide - 0.05 - grow, 1.455 + grow * 0.5), (wide - grow, 1.510 + grow * 0.5), (wide - grow, 1.840 - grow * 0.7),
                (0.200, 2.040 - grow * 0.7)]
        return [(x, y, z) for x, z in half[::-1]] + [(-x, y, z) for x, z in half]

    b.loft([section(-1.570, 0.085), section(-1.490, 0.0), section(0.040, 0.0), section(0.110, 0.070)], "back")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # One heavy roof plate beside the spine, with a shoulder that hangs over the edge.
            rows = [[(0.110, y0, 2.030), (0.700, y0, 1.800), (0.750, y0, 1.720), (0.755, y0 + e, 1.790), (0.695, y0 + e, 1.905), (0.150, y0 + e, 2.098)] for y0, e in ((0.020, -0.030), (-1.460, 0.030))]
            b.loft(rows, "roof")
            # Arm to the rail.
            b.loft([[(0.66, y, z) for y, z in ((-0.88, 1.57), (-0.36, 1.57), (-0.36, 1.86), (-0.88, 1.86))],
                    [(0.86, y, z) for y, z in ((-0.80, 1.60), (-0.44, 1.60), (-0.44, 1.83), (-0.80, 1.83))]], "arm", floor=False, cap=False)
            b.tube([(0.430, -1.480, 1.735), (0.430, -1.700, 1.765)], 0.095, 7, "exhaust", cap=True)
    # Spine of bare metal, down over the tail.
    b.loft([[(x, y, z) for x, z in ((0.135, 1.960 - d), (0.112, 2.112 - d), (-0.112, 2.112 - d), (-0.135, 1.960 - d))] for y, d in ((-1.680, 0.060), (-1.560, 0), (0.070, 0), (0.160, 0.050))],
           "spine")
    b.loft([rect_y(0, -1.655, 1.690, 0.215, 0.165, 0.03), rect_y(0, -1.550, 1.690, 0.250, 0.200, 0.03)], "rear", cap=False)
    # Deep keel between the legs.
    b.loft([rect_y(0, -1.560, 1.350, 0.150, 0.150, 0.03), rect_y(0, -1.440, 1.268, 0.225, 0.272, 0.05), rect_y(0, 0.480, 1.268, 0.225, 0.272, 0.05),
            rect_y(0, 1.020, 1.330, 0.190, 0.160, 0.04)], "keel")
    first = len(b.bm.verts)
    head(b)
    # The nose is askew: its roof falls towards the front and its face leans back.
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        v.co.y, v.co.z = askew(v.co.y, v.co.z)
    b.tube([(0.150, 0.560, 1.96), (0.150, 0.555, 2.10), (0.150, 0.520, 2.66)], [0.034, 0.018, 0.009], 4, "antenna", cap=True)


def askew(y, z):
    up, front = max(0.0, (z - 1.10) / 0.95), max(0.0, (y - 1.17) / 0.68)
    return y - 0.075 * up * min(1.0, max(0.0, (y - 1.17) / 0.40)), z - 0.115 * min(up, 1.0) * front


def body(b):
    import bmesh

    b.bone = "hull"
    with solid(b), b.at(loc=(0, 0, LIFT)):
        hull(b)
    # The hoppers are open sheets, solid() cannot know their outside: they all look forwards.
    b.bm.normal_update()
    bmesh.ops.reverse_faces(b.bm, faces=[f for f in b.bm.faces if f[b.part] in (b.ids["hopper"], b.ids["glass"]) and f.normal.y < 0])
    for name in LEGS:
        leg(b, name)
    prune_moving(b, [clip(i / k) for clip, k in ((idle, 1), (move, 16), (fire, 4)) for i in range(k)])


def prune_moving(b, poses):
    """prune() for a body whose parts open and close the view: takes away only the faces that are hidden in every one of the poses."""
    import copy

    from mathutils import Matrix, Vector

    b.bm.faces.index_update()
    number, seen = b.bm.faces.layers.int.new("number"), set()
    b.part, b._bone = (b.bm.faces.layers.int[n] for n in ("part", "bone"))
    for f in b.bm.faces:
        f[number] = f.index
    for pose in poses:
        put = {}
        for name, (parent, at) in JOINTS.items():
            loc, rot = pose.get(name, ((0, 0, 0), (0, 0, 0)))
            turn = Matrix.Rotation(math.radians(rot[0]), 4, "X") if rot else Matrix()
            put[name] = (put[parent] if parent else Matrix()) @ Matrix.Translation(Vector(at) + Vector(loc)) @ turn @ Matrix.Translation(-Vector(at))
        c = copy.copy(b)
        c.bm = b.bm.copy()
        c.part, c._bone, k = (c.bm.faces.layers.int[n] for n in ("part", "bone", "number"))
        bone = {v: c.bones[f[c._bone]] for f in c.bm.faces for v in f.verts}
        for v, name in bone.items():
            v.co = put[name] @ v.co
        prune(c, turns=24, ups=(4, 14, 30, 60))
        seen |= {f[k] for f in c.bm.faces}
        c.bm.free()
    gone = [f for f in b.bm.faces if f[number] not in seen]
    for f in gone:
        b.bm.faces.remove(f)
    for v in [v for v in b.bm.verts if not v.link_faces]:
        b.bm.verts.remove(v)
    b.bm.faces.layers.int.remove(number)
    b.part, b._bone = (b.bm.faces.layers.int[n] for n in ("part", "bone"))


def rail(b):
    """Twin bores in a long housing; the origin is the middle of the hub."""
    from asset_lib import rect_y

    b.loft([rect_y(0, 0.195, 0, 0.140, 0.220, 0.05), rect_y(0, 0.235, 0, 0.168, 0.248, 0.060), rect_y(0, 1.215, 0, 0.168, 0.248, 0.060),
            rect_y(0, 1.250, 0, 0.142, 0.222, 0.050), rect_y(0, 1.200, 0, 0.128, 0.208, 0.045)], ["rail", "rail", "rail", "face"], top="face", floor=False)
    for z in (0.112, -0.112):
        with b.at(loc=(0, 0, z), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.094, 1.195, "gun"), (0.094, 1.262, "gun"), (0.066, 1.262, "bore"), (0, 1.170, "bore")], 8)
    # Hub with a big round cover outside.
    b.loft([rect_y(0, -0.240, 0, 0.138, 0.218, 0.05), rect_y(0, 0.240, 0, 0.138, 0.218, 0.05)], "hub", floor=False, cap=False)
    with b.at(rot=(0, 90, 0)):
        for s in (-1, 1):
            with b.at(rot=(90 - 90 * s, 0, 0)):
                b.lathe((0, 0, 0), [(0.200, 0.110, "disc"), (0.170, 0.200, "disc"), (0, 0.200, "disc")], 10)
    # Rear part: a step higher and lower than the front, with a heavy foot below.
    b.loft([rect_y(0, -0.910, 0, 0.125, 0.180, 0.05), rect_y(0, -0.870, 0, 0.160, 0.236, 0.055), rect_y(0, -0.255, 0, 0.160, 0.236, 0.055),
            rect_y(0, -0.215, 0, 0.140, 0.215, 0.05)], "tail")
    b.prism([(-0.130, -0.840, -0.215), (-0.130, -0.250, -0.215), (0.130, -0.250, -0.215), (0.130, -0.840, -0.215)],
            [(-0.105, -0.760, -0.315), (-0.105, -0.330, -0.315), (0.105, -0.330, -0.315), (0.105, -0.760, -0.315)], "tail")


def rocket(b):
    """Box with two rows of four rockets under a hood; the origin is on top of the rail."""
    from asset_lib import rect_y

    b.tube([(0, 0, -0.030), (0, 0, 0.070)], 0.105, 6, "post")
    b.loft([rect_y(0, -0.310, 0.150, 0.165, 0.085, 0.02), rect_y(0, -0.260, 0.155, 0.205, 0.118, 0.025), rect_y(0, 0.230, 0.155, 0.205, 0.118, 0.025),
            rect_y(0, 0.250, 0.155, 0.186, 0.100, 0.015)], ["face", "pod", "pod"], top="face")
    # Hood that hangs over the face.
    b.prism([(-0.208, -0.265, 0.250), (0.208, -0.265, 0.250), (0.208, 0.300, 0.262), (-0.208, 0.300, 0.262)],
            [(-0.180, -0.230, 0.318), (0.180, -0.230, 0.318), (0.180, 0.265, 0.318), (-0.180, 0.265, 0.318)], "pod", floor=True)
    b.tube([(0.150, -0.235, 0.290), (0.150, -0.260, 0.720)], [0.022, 0.008], 3, "antenna")
    for i in range(4):
        for k in range(2):
            with b.at(loc=(-0.135 + 0.090 * i, 0.250, 0.107 + 0.094 * k), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(0.035, -0.002, "warhead"), (0, 0.040, "warhead")], 6)


def chaingun(b):
    """Big half ball that hangs below the chin: a gun with two barrels, and beside it a round lamp in a box."""
    from asset_lib import rect_y

    r = 0.200
    b.lathe((0, 0, 0), [(0, -r, "ball"), (r * 0.52, -r * 0.854, "ball"), (r * 0.89, -r * 0.456, "ball"), (r, r * 0.04, "ball"), (r * 0.91, r * 0.41, "ball")], 15)
    b.loft([rect_y(-0.030, 0.090, -0.020, 0.056, 0.060), rect_y(-0.030, 0.270, -0.020, 0.044, 0.046)], "gun", floor=False)
    for s in (-1, 1):
        b.tube([(-0.030 + 0.025 * s, 0.230, -0.020), (-0.030 + 0.025 * s, 0.520, -0.020)], 0.023, 5, "gun", cap=True)
    x, y, z = LAMP
    b.loft([rect_y(x, 0.040, z, 0.062, 0.062), rect_y(x, y, z, 0.056, 0.056)], "lamp", floor=False)
    with b.at(loc=(x, y, z), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.045, -0.004, "lens"), (0.043, 0.014, "lens"), (0, 0.022, "lens")], 10)


LAMP = (0.105, 0.200, -0.085)  # on the ball: front of its box


def shape(b, variant):
    import bmesh

    {"": body, "rail": rail, "rocket": rocket, "chaingun": chaingun}[variant](b)
    if variant:
        for v in b.bm.verts:
            v.co.z += 1.0  # the views of prune() start above the ground
        prune(b, turns=24, ups=(4, 14, 30, 60))
        for v in b.bm.verts:
            v.co.z -= 1.0
    # Quads that the skew and the knees have warped get a fixed diagonal.
    b.bm.normal_update()
    warped = [f for f in b.bm.faces if len(f.verts) == 4 and max(abs((v.co - f.calc_center_median()).dot(f.normal)) for v in f.verts) > 0.002]
    bmesh.ops.triangulate(b.bm, faces=warped)
    for e in b.bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(50):
            e.seam = True
    b.bm.normal_update()


JOINTS = {"hull": (None, (0, 0, 1.6))}
for _n, (_s, _y, _k) in LEGS.items():
    JOINTS[f"thigh_{_n}"] = ("hull", (LEG_X * _s, _y, HIP_Z))
    JOINTS[f"shin_{_n}"] = (f"thigh_{_n}", (LEG_X * _s, _y + KNEE_Y * _k, KNEE_Z))
    JOINTS[f"foot_{_n}"] = (f"shin_{_n}", (LEG_X * _s, _y, ANKLE_Z))
    for _part, _d in (("front", SEATS[0]), ("back", -SEATS[180]), ("side", 0)):
        JOINTS[f"{_part}_{_n}"] = (f"foot_{_n}", (LEG_X * _s, _y + _d, SEAT_Z))
        JOINTS[f"{_part}_sleeve_{_n}"] = (f"shin_{_n}", (LEG_X * _s, _y + math.copysign(SLEEVE, _d) * (_d != 0), sleeve_z(90 if _d == 0 else 0 if _d > 0 else 180, _k)))
# 4 cells of speed are 2.4 m/s. A foot stands for 60 % of the cycle and goes back 0.90 m in that time.
STEP, STAND = 0.900, 0.60
SECONDS = STEP / STAND / 2.4
# Front and rear leg of one side step 0.2 apart: with half a cycle their toes would meet.
PHASE = {"fr": 0.0, "rr": 0.80, "fl": 0.5, "rl": 0.30}


def legs(pose, feet, drop=0.0, back=0.0):
    """feet: {name: (forward, lift, share of the shin's lean that the foot follows)}; the hull goes down by drop and back."""
    pose["hull"] = ((0, -back, -drop), pose.get("hull", (0, (0, 0, 0)))[1])
    for name, (forward, lift, pitch) in feet.items():
        knee = LEGS[name][2]
        a, c = bend(forward + back, HIP_Z - drop - ANKLE_Z - lift, knee)
        a0, c0 = bend(0, HIP_Z - ANKLE_Z, knee)
        t, s = a - a0, c - c0
        pitch = pitch * s
        pose[f"thigh_{name}"] = ((0, 0, 0), (t, 0, 0))
        pose[f"shin_{name}"] = ((0, 0, 0), (s - t, 0, 0))
        pose[f"foot_{name}"] = ((0, 0, 0), (pitch - s, 0, 0))
        # Struts point from their seats to their sleeves, as seen from the foot.
        turn = math.radians(s - pitch)
        for part, seat, sleeve, high in (("front", SEATS[0], SLEEVE, sleeve_z(0, knee)), ("back", -SEATS[180], -SLEEVE, sleeve_z(180, knee)), ("side", 0.0, 0.0, sleeve_z(90, knee))):
            h, z = high - ANKLE_Z, SEAT_Z - ANKLE_Z
            y1, z1 = sleeve * math.cos(turn) - h * math.sin(turn), sleeve * math.sin(turn) + h * math.cos(turn)
            now, rest = math.atan2(z1 - z, y1 - seat), math.atan2(h - z, sleeve - seat)
            pose[f"{part}_{name}"] = ((0, 0, 0), (math.degrees((now - rest + math.pi) % math.tau - math.pi), 0, 0))
            pose[f"{part}_sleeve_{name}"] = ((0, 0, 0), (math.degrees((now - rest - turn + math.pi) % math.tau - math.pi), 0, 0))
    return pose


def walk(t):
    t %= 1.0
    if t < STAND:
        return STEP * (0.5 - t / STAND), 0.0, 0.0
    s = (t - STAND) / (1 - STAND)
    # The foot leaves and meets the ground with half of the ground's speed; the toes hang after the shin.
    return STEP * (s * s * (3 - 2 * s) - 0.5) - 0.30 * (2 * s**3 - 3 * s * s + s), 0.13 * math.sin(math.pi * s), 0.35 * math.sin(math.pi * s) ** 2


def idle(t):
    drop = 0.002 + 0.002 * math.sin(math.tau * t)
    return legs({}, {n: (0, 0, 0) for n in LEGS}, drop)


def move(t):
    # Weight: the hull sinks 2.2 cm after each pair of steps, and rises while the legs pass each other.
    drop = 0.092 + 0.011 * math.cos(2 * math.tau * (t - 0.11))
    return legs({}, {n: walk(t + p) for n, p in PHASE.items()}, drop)


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 7)
    return legs({}, {n: (0, 0, 0) for n in LEGS}, 0.030 * kick, 0.045 * kick)


CLIPS = {"idle": (4.0, idle), "move": (SECONDS, move), "fire": (0.6, fire)}


# Last change of tone, measured in the game: parts, faces, L darker, share of the colour strength that stays.
TONES = {"": (("shell hopper", "top", 9, 0.96), ("neck", "top", 9, 1.03), ("roof", "all", 10, 0.92), ("back", "top", 6, 0.9), ("guard", "all", -12, 1.0), ("shin", "side", -7, 1.0)),
         "rail": (("rail", "all", -9, 1.0), ("tail", "top", 10, 0.9)), "rocket": (("pod", "all", -8, 1.0),), "chaingun": ()}

# --- Paint. Materials, seams and wear from materials.py and materials_gdi.py; here only the layout.

WARM, RED = ((0.97, 0.93, 0.84), (0.62, 0.55, 0.41)), ((0.52, 0.07, 0.05), (0.30, 0.035, 0.02))


def letters(t, sel, text, u, v, high, colour, k=0.92, worn=0.12):
    """Stencil around (0, 0), `high` metres high, worn like the paint below it; it hides the owner's colour."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    ink = stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(worn, worn + 0.10, noise(t.p[sel], 24, 3, 55)) * k
    t.col[sel] = mix(t.col[sel], m.P[colour], ink)
    t.team[sel] *= 1 - ink
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), ink)


def sign(t, sel, u, v, size):
    """The official emblem: dark disc, light fields."""
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    import materials as m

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
    t.glow[sel] = np.array(glow, np.float32) * (w * lit)[:, None]
    t.rough[sel] = mix(t.rough[sel], np.float32(0.2), w)
    t.metal[sel] *= 1 - w


def torn(t, sel, ground):
    """Paint torn off the lower legs in sheets, down to bare metal: hard ragged borders with a dark, rusty rim."""
    from paint_lib import mix, noise, step

    import materials as m

    f = noise(t.p[sel], 7.5, 4, 72) - 0.035 + 0.05 * step(0.75, 0.35, ground)
    bare, rim = step(0.600, 0.612, f), step(0.572, 0.590, f)
    t.col[sel] = mix(t.col[sel], m.P["rust"] * 0.55, 0.65 * (rim - bare))
    t.col[sel] = mix(t.col[sel], m.shade(m.P["steel_dark"][None], -10.0)[0], 0.92 * bare)
    m.darken(t, sel, bare * 16 * (noise(t.p[sel] * (1, 1, 0.3), 14, 3, 73) - 0.4))
    t.h[sel] -= 0.004 * bare


def paint_body(t):
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    p, n = t.p, t.n
    x, y, ground = p.T
    z = ground - LIFT
    # Back to the straight nose, as it was before hull() bent it.
    up, front = np.clip((z - 1.10) / 0.95, 0, None), np.clip((y - 1.17) / 0.68, 0, None)
    nose = t["shell hopper glass mouth chin light plate boom"]
    y = np.where(nose, y + 0.075 * up * np.clip((y - 1.17) / 0.40, 0, 1), y)
    z = np.where(nose, z + 0.115 * np.minimum(up, 1) * front, z)
    ax, flank, flat = np.abs(x), np.abs(n[:, 0]) > 0.7, n[:, 2] > 0.7

    # Cab: a few large plates, number on the cheek, louvre above it.
    s = t["shell"]
    m.coat(t, s, "gdi_main", 12)
    f = s & flank
    u, v = y[f], z[f]
    m.plates(t, f, u, v, [(-9, 1.590, 1.340, 9, "gdi_light", 7), (1.590, 9, 1.480, 9, "gdi_main", 4), (1.590, 9, 1.340, 1.480, "gdi_light", 11), (-9, 1.330, -9, 1.340, "gdi_brown", 3),
                          (1.330, 1.660, -9, 1.340, "gdi_main", 9), (1.660, 9, -9, 1.340, "gdi_brown", 9)], "vehicle")
    m.vent(t, f, u, v, (1.215, 1.415, 1.735, 1.945), 0.034, 0.026)
    letters(t, f, "17", (u - 1.390) * np.sign(x[f]), v - 1.525, 0.275, "gap")
    m.hatch(t, f, u, v, (1.450, 1.560, 1.200, 1.290), 6, 0.02, seams="flap")
    f = s & flat
    m.plates(t, f, x[f], y[f], [(-9, 9, -9, 1.440, "gdi_main", 7), (-9, 9, 1.440, 9, "gdi_light", 8)], "vehicle")
    m.hatch(t, f, x[f], y[f], (-0.140, 0.140, 1.140, 1.360), 4, 0.05, seams="vehicle")
    m.coat(t, s & (n[:, 1] > 0.6), "gdi_light", 7, 2)
    # Hoppers of the windows: pale panels, blue glass in three panes.
    s = t["hopper"]
    m.coat(t, s, "gdi_light", 8)
    f = s & (n[:, 2] < 0.2) & (z > 1.28)
    c = np.where(z[f] > 1.62, 1.752, 1.392)
    m.seam(t, f, m.box(x[f], z[f] - c, -0.170, 0.170, -0.040, 0.036), "flap")
    m.coat(t, t["mouth"], "gap", -4)
    s = t["glass"]
    pane = step(0.004, 0.012, np.abs(ax[s] - 0.072)) * step(0.215, 0.205, ax[s])
    t.col[s] = np.array((0.05, 0.14, 0.28), np.float32) * (0.35 + 0.65 * pane)[:, None]
    t.glow[s] = np.array((0.045, 0.14, 0.30), np.float32) * (0.75 * pane * (0.65 + 0.7 * noise(p[s], 9, 2, 9)))[:, None]
    t.rough[s] = 0.15
    m.coat(t, t["chin"], "gdi_dark", 5)
    s = t["light"]
    m.coat(t, s, "machinery", 4)
    f = s & (n[:, 1] > 0.7)
    lens(t, f, x[f] + 0.110, z[f] - 2.094, (0.046, 0.044), *WARM)
    # Bare plate behind the cheek, boom to the back.
    s = t["plate"]
    m.coat(t, s, "steel", -19)
    f = s & flank
    m.seam(t, f, z[f] - 1.640, "vehicle")
    m.seam(t, f, np.where(z[f] > 1.640, y[f] - 1.010, 9), "flap")
    m.coat(t, t["boom"], "machinery", 4)

    # Neck: hooks under the edge of the roof, plates that hang lower towards the front.
    s = t["neck"]
    m.coat(t, s, "gdi_main", 2)
    f = s & flank
    u, v = y[f], z[f]
    m.plates(t, f, u, v, [(-9, 0.290, 1.560, 9, "gdi_brown", 4), (0.290, 0.500, 1.700, 9, "gdi_light", 4), (0.290, 0.500, 1.560, 1.700, "gdi_main", 0), (0.500, 9, 1.560, 9, "gdi_light", 8),
                          (-9, 0.230, -9, 1.560, "gdi_dark", 0), (0.400, 0.840, -9, 1.560, "gdi_main", 9), (0.230, 0.400, -9, 1.560, "steel", -14), (0.840, 9, -9, 1.560, "gdi_brown", 0)], "vehicle")
    for a in (0.170, 0.380, 0.590, 0.800):
        m.hole(t, f, u, v, (a, a + 0.045, 1.840, 1.950), frame=0, deep=0.010)
    f = s & flat
    m.plates(t, f, x[f], y[f], [(-9, 9, -9, 0.480, "gdi_main", 3), (-9, 9, 0.480, 0.790, "gdi_light", 6), (-9, 9, 0.790, 9, "gdi_main", 8)], "vehicle")
    m.seam(t, f, np.abs(ax[f] - 0.105), "flap")

    # Back: dark sides in courses of plates, lamps in front, lights behind.
    s = t["back"]
    m.coat(t, s, "gdi_dark", 5)
    f = s & (np.abs(n[:, 1]) > 0.7)
    m.plates(t, f, ax[f], z[f], [(-9, 0.400, 1.660, 9, "gdi_brown", 1), (0.400, 9, 1.660, 9, "gdi_dark", -4), (-9, 0.540, -9, 1.660, "gdi_dark", -7), (0.540, 9, -9, 1.660, "gdi_main", -2)], "vehicle")
    g = f & (y > 0)
    lens(t, g, ax[g] - 0.480, z[g] - 1.745, (0.070, 0.050), *WARM)
    g = f & (y < 0)
    lens(t, g, ax[g] - 0.480, z[g] - 1.560, (0.095, 0.034), *RED)
    f = s & flank
    m.plates(t, f, y[f], z[f], [(-9, -1.060, -9, 9, "gdi_dark", -5), (-1.060, -0.250, 1.650, 9, "gdi_brown", 2), (-1.060, -0.250, -9, 1.650, "gdi_dark", -7), (-0.250, 9, -9, 9, "gdi_main", -3)], "vehicle")
    # Roof plates: neighbours differ, an engine grille behind, a hatch in the middle.
    s = t["roof"]
    m.coat(t, s, "gdi_dark", 6)
    f = s & (n[:, 2] > 0.6)
    u, v = ax[f], y[f]
    m.plates(t, f, u, v, [(-9, 9, -9, -0.930, "gdi_dark", 4), (-9, 0.430, -0.930, -0.330, "gdi_main", 4), (0.430, 9, -0.930, -0.330, "gdi_brown", 1), (-9, 0.300, -0.330, 9, "gdi_dark", 7),
                          (0.300, 9, -0.330, 9, "gdi_olive", 5)], "vehicle")
    m.vent(t, f, u, v, (0.250, 0.600, -1.360, -1.050), 0.044, 0.034)
    m.hatch(t, f, u, v, (0.200, 0.380, -0.760, -0.500), 4, 0.03, seams="flap")
    # Spine: three rails of bare metal, dark between them.
    s = t["spine"]
    m.coat(t, s, "steel", -10)
    f = s & flat & (y < 0.08)
    groove = step(0.018, 0.011, np.abs(ax[f] - 0.048)) * step(-1.60, -1.56, y[f])
    m.darken(t, f, 32 * groove)
    t.h[f] -= 0.012 * groove
    m.seam(t, f, y[f] + 0.760, "flap")
    s = t["keel"]
    m.coat(t, s, "gdi_dark", 0)
    f = s & flank
    m.plates(t, f, y[f], z[f], [(-9, -0.900, -9, 9, "gdi_dark", 2), (-0.900, -0.060, -9, 9, "gdi_dark", -2), (-0.060, 9, -9, 9, "gdi_dark", 3)], "vehicle")
    m.hatch(t, f, y[f], z[f], (-0.750, -0.250, 1.130, 1.370), 4, 0.04, seams="vehicle")
    s = t["rear"]
    m.coat(t, s, "machinery", 2)
    f = s & (n[:, 1] < -0.7)
    m.vent(t, f, x[f], z[f], (-0.180, 0.180, 1.565, 1.815), 0.036, 0.030)
    m.coat(t, t["arm"], "machinery", 3)
    s = t["exhaust"]
    m.coat(t, s, "steel_dark", -12)
    f = s & (n[:, 1] < -0.8)
    m.darken(t, f, 45 * step(0.072, 0.064, np.hypot(ax[f] - 0.430, z[f] - 1.765)))
    m.coat(t, t["antenna"], "gap", -4)

    # Legs. u: distance from the middle of the leg along y.
    c = np.where(y > -0.435, 0.40, -1.27)
    u, side, z = y - c, ax - LEG_X, ground
    m.coat(t, t["hip"], "steel_dark", -14)
    s = t["limb"]
    m.coat(t, s, "gdi_dark", 7)
    f = s & (np.abs(n[:, 2]) < 0.7)
    m.seam(t, f, z[f] - 1.120, "vehicle")
    f = s & (np.abs(n[:, 1]) > 0.7)
    m.vent(t, f, side[f], z[f], (-0.120, 0.120, 0.955, 1.065), 0.024, 0.020)
    m.hatch(t, f, side[f], z[f], (-0.130, 0.130, 1.165, 1.270), 5, 0.02, seams="flap")
    s = t["shield"]
    m.coat(t, s, "gdi_main", 9)
    f = s & (n[:, 0] * np.sign(x) > 0.9) & (y > -0.4)
    sign(t, f, u[f] * np.sign(x[f]), z[f] - 1.325, 0.330)
    f = s & (n[:, 0] * np.sign(x) > 0.9) & (y < -0.4)
    m.hatch(t, f, u[f], z[f], (-0.120, 0.120, 1.180, 1.470), 5, 0.04, seams="flap")
    s = t["knee"]
    m.coat(t, s, "steel", -19)
    m.darken(t, s, 23 * step(0.13, 0.05, np.abs((side[s] / 0.066) % 1 - 0.5)))
    m.coat(t, t["guard"], "team")
    f = t["guard"] & (n[:, 0] * np.sign(x) > 0.9)
    m.seam(t, f, z[f] - 0.860, "flap")
    s = t["shin"]
    m.coat(t, s, "gdi_main", 5)
    f = s & (np.abs(n[:, 2]) < 0.7)
    m.seam(t, f, z[f] - 0.330, "vehicle")
    m.seam(t, f, np.where(z[f] > 0.330, side[f] - 0.090, 9), "flap")
    m.coat(t, t["foot"], "gdi_main", 0)
    m.coat(t, t["toe"], "gdi_main", 6)
    for part, seed in (("shin", 0), ("toe foot", 1)):
        torn(t, t[part], ground[t[part]])
    m.coat(t, t["sleeve"], "gdi_dark", -8)
    m.coat(t, t["ankle"], "machinery", -2)
    s = t["rod"]
    m.coat(t, s, "steel", -26)
    m.darken(t, s, 18 * step(0.165, 0.145, z[s]) - 24 * step(0.405, 0.420, n[s, 2]))  # wet at the seat, one light line along its upper side


def paint_rail(t):
    import materials as m
    import numpy as np
    from paint_lib import step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, flank = np.abs(x), np.abs(n[:, 0]) > 0.7
    # Housing of the bores in the owner's colour: a long flap with two grips.
    s = t["rail"]
    m.coat(t, s, "team")
    f = s & flank
    m.hatch(t, f, y[f], z[f], (0.330, 1.110, -0.150, 0.150), 3, 0.05, seams="vehicle")
    for c in (-0.045, 0.045):
        m.hole(t, f, y[f], z[f], (0.850, 1.040, c - 0.015, c + 0.015), frame=0, deep=0.010)
    f = s & (n[:, 2] > 0.7)
    m.seam(t, f, y[f] - 0.720, "vehicle")
    s = t["face"]
    m.coat(t, s, "machinery", 2)
    f = s & (n[:, 1] > 0.7)
    m.darken(t, f, 34 * step(0.012, 0.007, np.abs((x[f] / 0.034) % 1 - 0.5) * 0.034) * (np.abs(z[f]) < 0.030) * (ax[f] < 0.086))
    m.coat(t, t["gun"], "machinery", 6)
    m.coat(t, t["bore"], "gap", -5)
    s = t["hub"]
    m.coat(t, s, "steel", -13)
    f = s & (n[:, 2] > 0.7)
    m.seam(t, f, np.abs(y[f]) - 0.130, "vehicle")
    s = t["disc"]
    m.coat(t, s, "steel", -10)
    r = np.hypot(y[s], z[s])
    f = s & (np.hypot(y, z) < 0.115) & (np.abs(n[:, 0]) > 0.7)
    m.coat(t, f, "gdi_main", 8)
    m.seam(t, s, np.where(np.abs(n[s, 0]) > 0.7, r - 0.115, 9), "flap")
    s = t["tail"]
    m.coat(t, s, "gdi_main", 7)
    f = s & flank & (z > -0.230)
    m.vent(t, f, y[f], z[f], (-0.780, -0.560, -0.110, 0.130), 0.034, 0.028)
    m.seam(t, f, y[f] + 0.440, "vehicle")
    m.coat(t, s & (z < -0.225), "gdi_dark", 6)


def paint_rocket(t):
    import materials as m
    import numpy as np
    from paint_lib import rgb, step

    x, y, z = t.p.T
    n = t.n
    m.coat(t, t["post"], "steel_dark", -14)
    m.coat(t, t["antenna"], "gap", -4)
    s = t["pod"]
    m.coat(t, s, "team")
    f = s & (np.abs(n[:, 0]) > 0.7) & (z < 0.255)
    m.hatch(t, f, y[f], z[f], (-0.120, 0.110, 0.090, 0.215), 4, 0.02, seams="flap")
    f = s & (n[:, 2] > 0.7)
    m.seam(t, f, y[f] + 0.060, "flap")
    s = t["face"]
    m.coat(t, s, "steel_dark", -10)
    f = s & (n[:, 1] > 0.7)
    u, v = x[f] / 0.090 + 0.5, (z[f] - 0.107) / 0.094
    r = np.hypot((u - np.rint(u)) * 0.090, (v - np.clip(np.rint(v), 0, 1)) * 0.094)
    m.darken(t, f, 40 * step(0.044, 0.040, r))
    f = s & (n[:, 1] < -0.5)
    m.vent(t, f, x[f], z[f], (-0.140, 0.140, 0.095, 0.205), 0.026, 0.022)
    s = t["warhead"]
    m.coat(t, s, "gdi_red")
    t.col[s], t.rough[s] = rgb(126, 34, 25), 0.45


def paint_chaingun(t):
    import materials as m
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    n = t.n
    s = t["ball"]
    m.coat(t, s, "gdi_light", 4)
    m.seam(t, s, z[s] + 0.060, "flap")
    m.coat(t, s & (z < -0.060), "gdi_brown", 8)
    m.darken(t, s, 40 * step(0.062, 0.054, np.abs(x[s] + 0.030)) * (y[s] > 0.05) * (np.abs(z[s] + 0.020) < 0.085))  # slot of the gun
    m.coat(t, t["gun"], "machinery", -2)
    s = t["lamp"]
    m.coat(t, s, "gdi_main", 10)
    f = s & (n[:, 1] > 0.7)
    m.coat(t, f, "machinery")
    s = t["lens"]
    m.coat(t, s, "machinery", 8)
    f = s & (n[:, 1] > 0.6)
    lens(t, f, x[f] - LAMP[0], z[f] - LAMP[2], (0.050, 0.050), *WARM)


def soiled(t):
    """Earth as in Westwood's leg render: on shins and feet a few large connected patches with hard borders, closed on the soles; crumbs and dust round them."""
    import numpy as np
    from paint_lib import noise, step

    sel = t["shin toe foot sleeve ankle guard knee rod"]
    p, n = t.p[sel], t.n[sel]
    x, y, z = p.T
    toe, shin, soft, sleeve = t["toe foot"][sel], t["shin"][sel], t["guard knee"][sel], t["sleeve"][sel]
    rag = 0.30 * (noise(p, 11, 4, 81) - 0.5) + 0.16 * (noise(p, 34, 3, 82) - 0.5)
    rear = y < -0.435
    groups = [part & ((x > 0) == a) & (rear == b) for part in (toe, shin) for a in (True, False) for b in (True, False)]
    closed = step(0.06, 0.0, z + 0.05 * (noise(p, 12, 3, 81) - 0.5)) * 0.6
    field = noise(p * np.array((1, 1, 0.75), np.float32), 3.4, 3, 88) + rag
    for one, share in zip(groups, [0.42] * 4 + [0.46] * 4):
        i = np.flatnonzero(one)
        # Lower on the shin there is more of it.
        f = field[i] + (0.10 * step(0.75, 0.25, z[i]) if share > 0.44 else 0.0)
        edge = np.quantile(f, 1 - share)
        closed[i] = np.maximum(closed[i], step(edge - 0.004, edge + 0.010, f))
    closed = np.where(sleeve, step(0.40, 0.37, z + 0.35 * rag), closed)
    share = np.where(toe | shin, 0.05, np.where(soft, np.interp(z, (0.45, 0.56, 0.70), (0.22, 0.08, 0.0)), 0.06))
    caked_mud(t, sel, share, 80, groups, closed, 0.35)


def used(t, variant):
    """Wear inside the faces, part by part."""
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    steep = np.abs(t.n[:, 2]) < 0.6
    whole = 0.45 + 0 * z

    def hull_wear_(s, seed, low, k):
        """hull_wear() only along the edges and in a few fields between them: all over the faces its dots look like a coat of fur."""
        import materials as m
        from paint_lib import noise

        old = [a[s].copy() for a in (t.col, t.rough, t.h)]
        hull_wear(t, s, seed, low, k)
        w = np.maximum(step(0.075, 0.030, m.edge_distance(t)[s] + 0.05 * (noise(t.p[s], 14, 3, 91) - 0.5)), step(0.57, 0.64, noise(t.p[s], 3.6, 3, 92)))
        for a, b in zip((t.col, t.rough, t.h), old):
            a[s] = b + (a[s] - b) * (w[:, None] if b.ndim > 1 else w)

    if not variant:
        for i, (part, low, k) in enumerate((("shell hopper chin", step(1.95, 1.25, z), 0.7), ("neck roof", whole, 0.75), ("back keel", whole, 0.9), ("limb shield", step(1.55, 0.95, z), 1.0),
                                            ("shin guard toe", step(1.00, 0.30, z), 0.8))):
            hull_wear_(t[part], 200 + 30 * i, np.clip(low[t[part]], 0, 1), k)
        # Rain has drawn long dark runs under every edge: the render's strongest mark.
        for i, (part, edge, k, long) in enumerate((("shell", 2.215, 0.85, 0.46), ("neck", 2.130, 1.05, 0.50), ("back", 1.960, 0.85, 0.30), ("limb", 1.370, 1.05, 0.44), ("shield", 1.555, 0.50, 0.26),
                                                   ("guard", 1.015, 0.45, 0.24), ("shin", 0.690, 0.70, 0.30), ("keel", 1.690, 0.5, 0.3))):
            s = t[part] & steep
            rain_runs(t, s, edge - z[s], k, 340 + 4 * i, long)
        # Long black runs of oil and water on the upper legs, from the hip down.
        s = t["limb"] & steep
        q = np.stack([x[s] + y[s], 0.12 * z[s], 0 * z[s]], 1).astype(np.float32)
        from paint_lib import noise
        import materials as m

        long = 0.22 + 0.60 * noise(q, (5, 1, 1), 2, 346)
        w = step(0.47, 0.56, noise(q, (11, 3, 1), 3, 345)) * step(1.42 - long, 1.42 - 0.5 * long, z[s])
        m.smudge(t, s, "gap", (0.85 * w).astype(np.float32))
        for i, (part, streak, dark) in enumerate((("plate", 1.0, 0.9), ("spine", 0.6, 0.6), ("knee hip", 0.8, 0.7), ("rod", 0.3, 0.2), ("exhaust arm", 0.5, 0.4))):
            s = t[part]
            bare_steel(t, s, 360 + 15 * i, -y[s] if part == "spine" else None, streak, dark)
        return
    s = t["rail tail pod ball lamp"]
    hull_wear_(s, 200, whole[s], 0.8)
    s = s & steep
    rain_runs(t, s, {"rail": 0.235, "rocket": 0.255, "chaingun": 0.10}[variant] - z[s], 0.45, 340, 0.20)
    s = t["hub disc face"]
    if s.any():
        bare_steel(t, s, 360, None, 0.7, 0.6)


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import noise

    on, baked = np.ones(len(t.p), bool), t.ao
    # Less grain of rolled sheets and half of the clouds; the detail comes from used().
    kinds, patches = m.KIND, m.PATCH
    m.KIND = {**kinds, **{k: (0.6 * kinds[k][0], 0.5 * kinds[k][1], *kinds[k][2:]) for k in ("gdi", "team", "steel")}}
    m.PATCH = {k: (0.6 * a, 0.6 * b) for k, (a, b) in patches.items()}
    t.ao = 0.57 + 0.43 * baked
    {"": paint_body, "rail": paint_rail, "rocket": paint_rocket, "chaingun": paint_chaingun}[variant](t)
    quiet = (t.glow.max(1) < 0.01) & ~t["glass"]
    painted = t["shell hopper chin neck back roof keel limb shield shin guard sleeve foot toe rail tail pod ball"] & quiet
    metal = t["plate boom light spine rear arm exhaust hip knee ankle rod hub disc face gun post"] & quiet
    ours = painted & (t.team < 0.5)
    m.retint(t, ours, 2.0, 1.04)
    m.darken(t, ours, -8)  # near to the sprite
    # Two tones: the owner's boxes are the brightest and strongest, the hull below them is older and duller, the back is dark.
    top, side = t.n[:, 2] > 0.6, np.abs(t.n[:, 2]) <= 0.6
    for part, where, by, strong in TONES[variant]:
        s = t[part] & {"top": top, "side": side, "all": on}[where] & quiet
        m.darken(t, s, by)
        m.retint(t, s, 0, strong)
    hull_light(t, painted)
    m.flakes(t, ours, k=0.75, size=0.65)
    m.flakes(t, painted & (t.team > 0.5), k=0.35, size=0.65)
    m.weathered(t, painted & (t.team > 0.5))
    used(t, variant)
    nicks(t, painted, 60, 0.6)
    nicks(t, metal, 64, 0.4)
    if not variant:
        m.retint(t, t["rod"], to=(258, 11))
        bare = t.h.copy()
        soiled(t)
        t.h = bare + 0.32 * (t.h - bare)  # lumps, not boulders
    m.grime(t, painted, 0.6)
    m.contact(t, on, 0.3)
    m.finish(t, quiet, 0.5)
    # No white glints along bevels.
    t.rough[painted] = np.maximum(t.rough[painted], 0.55)
    t.rough[metal] = np.maximum(t.rough[metal], 0.46)
    m.darken(t, quiet, -5 * (noise(t.p[quiet], 1.1, 3, 97) - 0.5))  # half of its clouds taken back
    # Bare steel shows its own light tone: as full metal it would only mirror the dark sky and ground.
    t.metal[painted | metal] *= 0.30
    black_openings(t, quiet & ~t["rod knee toe foot shin"])
    m.KIND, m.PATCH = kinds, patches
    t.ao = 0.45 + 0.55 * baked
