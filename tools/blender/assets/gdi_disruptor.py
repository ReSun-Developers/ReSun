"""GDI Disruptor (sonic tank), 2.8 m long and 1.5 m wide. Front is +Y.

Shapes after Westwood's press renders: deep, heavy nose as wide as the space between the tracks, undercut below the lamps,
with two blocks of six lamps far apart and a grille between them; above the hood a low row of windows under a lip, and a
roof that falls to one side and to the back; four track pods with skirts widest at the top; on a striped round platform the
emitter that shoots into a glowing dish of two lobes. Sizes after the voxel model (SONIC). The platform (variant "turret") sits 0.5 m behind
the middle, as TurretOffset=-64 says."""
import math

from gdi_hover_mlrs import BROWN, OLIVE, coat, field, owner, sign
from gdi_titan import boxed, darken, metals, mud, plate, print_on, warning

NAME = "gdi_disruptor"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_disruptor_art.tres"
SIZE = {"": 1024, "turret": 1024}
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
VARIANTS = ("", "turret")
PARTS = ["hull", "limb", "team", "steel", "dark", "gun", "track", "lamp", "tail", "glass", "mouth", "dish", "cap", "stripe", "deck"]

RING = (0, -0.50, 0.700)
MUZZLE = 0.46
SOCKETS = [("main", "turret", RING, MUZZLE, True, (0, 0, 0.2))]
POD_X, POD_Y = 0.600, 0.665
PODS = {"fr": (1, 1), "fl": (-1, 1), "rr": (1, -1), "rl": (-1, -1)}


W = 0.468  # half width of the nose, between the tracks


def half_skirt(z):
    """Half length of a skirt at a height: widest at the top."""
    return 0.335 + 0.220 * (z - 0.045) / 0.310


def pod(b, name):
    side, along = PODS[name]
    x = POD_X
    b.bone = f"pod_{name}"
    with b.at(loc=(0, POD_Y * along, 0), mirror=side < 0), b.at(scale=(1, along, 1)):
        tread = [(-0.355, 0.0), (0.355, 0.0), (0.405, 0.018), (0.595, 0.270), (0.602, 0.335), (0.575, 0.375), (-0.575, 0.375), (-0.602, 0.335), (-0.595, 0.270), (-0.405, 0.018)]
        plate(b, tread, x - 0.120, x + 0.095, 0.012, "track")
        # Massive skirt in the owner's colour: a trapeze that leans inwards to the ground.
        rows = []
        for out, d in ((0.060, 0.0), (0.135, 0.0), (0.155, 0.018)):
            edge = [(-half_skirt(0.045), 0.045), (half_skirt(0.045), 0.045), (half_skirt(0.355), 0.355), (half_skirt(0.355), 0.385), (-half_skirt(0.355), 0.385), (-half_skirt(0.355), 0.355)]
            k = [(1, 1), (-1, 1), (-1, -0.6), (-1, -1), (1, -1), (1, -0.6)]
            rows.append([(x + out - 0.045 * (1 - z / 0.385), y + d * a, z + d * c) for (y, z), (a, c) in zip(edge, k)])
        b.loft(rows, "team", floor=False)
        # Fender: flat lid with a flap that hangs down in front.
        lid = [(-0.610, 0.332), (-0.570, 0.378), (0.575, 0.378), (0.642, 0.285), (0.682, 0.318), (0.608, 0.450), (-0.565, 0.450), (-0.628, 0.382)]
        plate(b, lid, x - 0.125, x + 0.168, 0.018, "hull")
        b.box((x + 0.01, 0.060, 0.460), (0.170, 0.420, 0.028), "limb", taper=0.012)
    if along < 0:
        with b.at(mirror=side < 0):
            with b.at(loc=(x + 0.02, -POD_Y - 0.635, 0.384), rot=(-31, 0, 0)):
                b.box((0, 0, 0), (0.130, 0.040, 0.050), "tail", floor=True)
    # Mirroring along Y turned the faces of the rear pods inside out.
    if along < 0:
        import bmesh

        layer = b.bm.faces.layers.int["bone"]
        me = b.bones.index(b.bone)
        tail = b.ids["tail"]
        bmesh.ops.reverse_faces(b.bm, faces=[f for f in b.bm.faces if f[layer] == me and f[b.part] != tail])


def body(b):
    from asset_lib import rect

    def ring(y, low, mid, top, w0, w1, w2):
        """Six-cornered cross-section."""
        return [(w0, y, low), (-w0, y, low), (-w1, y, mid), (-w2, y, top), (w2, y, top), (w1, y, mid)]

    b.bone = "hull"
    b.loft([ring(-1.340, 0.260, 0.400, 0.500, 0.300, 0.400, 0.360), ring(-1.280, 0.185, 0.400, 0.560, 0.360, 0.450, 0.410), ring(0.960, 0.125, 0.400, 0.560, 0.400, 0.460, 0.430)], "hull")
    for y in (POD_Y, -POD_Y):
        b.box((0, y, 0.255), (1.02, 0.420, 0.170), "dark", floor=True)

    # Cab and hood in one: upright flanks, a roof that is high on the right, falls to the left and to the back.
    def cross(y, right, left, roof, top, half=0.405, low=0.420):
        return [(W, y, low), (-W, y, low), (-W, y, right), (-half, y, left), (-0.080, y, top), (half, y, roof), (W, y, right)]

    b.loft([cross(-0.040, 0.570, 0.590, 0.645, 0.650), cross(1.085, 0.632, 0.655, 0.705, 0.710), cross(1.165, 0.600, 0.612, 0.622, 0.624, 0.425), cross(1.350, 0.538, 0.548, 0.551, 0.551, 0.435, 0.524)],
           ["hull", "glass", "hull"])
    # Lip over the windows with a cheek at its side, and the small window at the left.
    b.prism([(-0.105, 0.990, 0.695), (0.430, 0.990, 0.690), (0.430, 1.135, 0.690), (-0.105, 1.135, 0.695)], [(-0.090, 1.000, 0.729), (0.412, 1.000, 0.726), (0.412, 1.130, 0.720), (-0.090, 1.130, 0.722)], "hull", floor=True)
    b.prism([(0.405, 1.070, 0.600), (0.432, 1.070, 0.600), (0.432, 1.155, 0.610), (0.405, 1.155, 0.610)], [(0.405, 1.070, 0.695), (0.428, 1.070, 0.695), (0.428, 1.130, 0.695), (0.405, 1.130, 0.695)], "hull")
    with b.at(loc=(-0.265, 1.160, 0.636), rot=(38, 0, 0)):
        b.box((0, 0, 0), (0.270, 0.060, 0.072), "glass", floor=True, taper=0.008)
    # Two heavy blocks for the lamps, cut back below; between them a sunk panel with the grille on top, and the roller below.
    block = [(0.930, 0.112), (1.115, 0.112), (1.400, 0.372), (1.388, 0.532), (1.300, 0.576), (0.930, 0.576)]
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            plate(b, block, 0.185, 0.462, 0.032, "hull")
            b.box((0.330, 1.262, 0.225), (0.045, 0.080, 0.050), "steel", floor=True, taper=0.010)
    for part, outline in (("hull", [(0.930, 0.130), (1.060, 0.130), (1.318, 0.375), (1.315, 0.400), (0.930, 0.400)]), ("mouth", [(1.000, 0.400), (1.290, 0.400), (1.280, 0.545), (1.000, 0.545)])):
        b.loft([[(x, y, z) for y, z in outline] for x in (-0.190, 0.190)], part, floor=False, cap=False)
    b.tube([(-0.310, 1.020, 0.108), (0.310, 1.020, 0.108)], 0.046, 8, "gun", cap=True)
    # Roof: hatch, ventilators behind the lip, two antennas.
    b.lathe((0.170, 0.420, 0.664), [(0.115, 0.0, "limb"), (0.115, 0.030, "limb"), (0.095, 0.044, "limb"), (0, 0.044, "limb")], 12)
    b.lathe((-0.270, 0.560, 0.628), [(0.080, 0.0, "limb"), (0.080, 0.034, "limb"), (0.064, 0.044, "limb"), (0, 0.044, "limb")], 10)
    for x, h in ((0.070, 0.034), (0.150, 0.026), (0.225, 0.034)):
        b.box((x, 0.930, 0.700 + h / 2), (0.055, 0.075, h), "dark", taper=0.006)
    for x, y, top in ((0.330, 0.780, 1.300), (0.370, 0.700, 1.020)):
        b.tube([(x, y, 0.675), (x, y, 0.735), (x, y - 0.030, top)], [0.016, 0.008, 0.005], 4, "gun", cap=True)
    # Stepped layers that carry the platform.
    y = RING[1]
    b.loft([rect(0, y, 0.560, 0.390, 0.400, 0.12), rect(0, y, 0.618, 0.390, 0.400, 0.12)], "dark")
    b.loft([rect(0, y, 0.612, 0.440, 0.350, 0.12), rect(0, y, 0.655, 0.440, 0.350, 0.12), rect(0, y, 0.668, 0.420, 0.330, 0.12)], "hull")
    b.lathe((0, y, 0), [(0.300, 0.660, "dark"), (0.300, 0.710, "dark"), (0, 0.710, "dark")], 14)
    # Engine box at the back with a row of exhaust blocks, bumper.
    b.loft([rect(0, -1.070, 0.545, 0.370, 0.215, 0.03), rect(0, -1.070, 0.650, 0.355, 0.200, 0.03), rect(0, -1.070, 0.672, 0.330, 0.175, 0.03)], "limb", floor=False)
    for k in range(4):
        b.box((0.165 * (k - 1.5), -1.330, 0.430), (0.095, 0.075, 0.150), "limb", floor=True, taper=0.012)
    b.box((0, -1.350, 0.300), (0.740, 0.060, 0.060), "steel", floor=True, taper=0.010)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.tube([(0.490, -0.010, 0.500), (0.490, -1.100, 0.500)], 0.028, 6, "steel", cap=True)
            b.box((0.485, -0.260, 0.560), (0.120, 0.300, 0.075), "limb", floor=True, taper=0.010)
    for name in PODS:
        pod(b, name)


def lobe(b, z, side):
    """One half of the dish: a shallow trough along an arc, with round ends."""
    rings = []
    for u, h in ((-1.0, 0.050), (-0.955, 0.090), (-0.86, 0.116), (-0.55, 0.126), (-0.2, 0.128), (0.2, 0.128), (0.55, 0.126), (0.86, 0.116), (0.955, 0.090), (1.0, 0.050)):
        x, y = 0.580 * u, 0.170 * u * u
        a = math.atan(2 * 0.170 * u / 0.580)
        ring = []
        e = min(1.0, (1 - abs(u)) / 0.30)  # thin at the ends
        back, deep = -0.062 * (0.15 + 0.85 * e), 0.024 - 0.038 * e
        for d, k in ((back, -0.62), (0.024, -1.0), (deep, -0.55), (deep, 0.55), (0.024, 1.0), (back, 0.62)):
            ring.append((x - d * math.sin(a), y + d * math.cos(a), z + k * h))
        rings.append(ring)
    b.loft(rings, "dish")


def turret(b):
    """Origin on the ring."""
    from asset_lib import rect_y

    b.lathe((0, 0, 0), [(0.330, -0.020, "dark"), (0.455, 0.004, "stripe"), (0.470, 0.022, "stripe"), (0.470, 0.056, "stripe"), (0.450, 0.074, "stripe"), (0.400, 0.074, "deck"), (0, 0.074, "deck")], 20)
    # Housing with the coils behind the dish.
    b.loft([rect_y(0, -0.330, 0.165, 0.180, 0.092, 0.03), rect_y(0, -0.290, 0.175, 0.200, 0.105, 0.03), rect_y(0, 0.060, 0.175, 0.200, 0.105, 0.03), rect_y(0, 0.110, 0.150, 0.160, 0.075, 0.03)], "dark")
    b.loft([rect_y(0, -0.250, 0.290, 0.090, 0.035, 0.01), rect_y(0, -0.080, 0.290, 0.090, 0.035, 0.01)], "steel")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Side posts, pins and pushrods.
            post = [(-0.210, 0.060), (0.030, 0.060), (0.040, 0.230), (-0.015, 0.325), (-0.130, 0.325), (-0.210, 0.200)]
            plate(b, post, 0.290, 0.395, 0.016, "limb")
            b.tube([(0.180, -0.060, 0.235), (0.300, -0.060, 0.235)], 0.040, 8, "steel")
            b.tube([(0.180, -0.150, 0.150), (0.300, -0.150, 0.150)], 0.032, 7, "gun")
            b.tube([(0.390, -0.085, 0.235), (0.420, -0.085, 0.235)], 0.045, 8, "steel", cap=True)
            b.beam((0.335, -0.075, 0.330), (0.335, -0.105, 0.430), 0.060, 0.050, "steel")
            # Striped arms and hoses to the emitter.
            b.beam((0.200, 0.060, 0.110), (0.185, 0.330, 0.105), 0.040, 0.050, "stripe")
            b.beam((0.185, 0.315, 0.085), (0.175, 0.300, 0.300), 0.040, 0.050, "stripe")
            b.beam((0.190, 0.300, 0.275), (0.065, 0.300, 0.275), 0.030, 0.030, "steel")
            b.tube([(0.110, 0.080, 0.150), (0.120, 0.210, 0.125), (0.050, 0.300, 0.215)], 0.026, 6, "gun")
    # Emitter: lies on its arms and points back and up into the dish.
    with b.at(loc=(0, 0.300, 0.275), rot=(-25, 0, 0)):
        with b.at(rot=(90, 0, 0)):
            b.lathe((0, 0, 0), [(0, -0.175, "cap"), (0.052, -0.165, "cap"), (0.060, -0.140, "steel"), (0.086, -0.130, "steel"), (0.086, -0.075, "steel"), (0.070, -0.065, "gun"),
                                (0.070, 0.070, "gun"), (0.080, 0.080, "steel"), (0.080, 0.130, "steel"), (0.052, 0.145, "gun"), (0.045, 0.190, "cap"), (0.030, 0.215, "cap"), (0, 0.222, "cap")], 12)
        for a in (0, 120, 240):
            c, k = math.cos(math.radians(a + 90)), math.sin(math.radians(a + 90))
            b.beam((0.082 * c, 0.075, 0.082 * k), (0.082 * c, -0.080, 0.082 * k), 0.024, 0.024, "steel")
    with b.at(loc=(0, -0.110, 0.520), rot=(9, 0, 0)):
        lobe(b, 0.112, 1)
        lobe(b, -0.112, -1)
        # Ribs on the back of the dish.
        for x in (-0.300, 0, 0.300):
            y = 0.170 * (x / 0.58) ** 2 - 0.062
            b.box((x, y - 0.012, 0), (0.050, 0.050, 0.380), "steel", floor=True, taper=0.008)
        b.beam((-0.330, -0.055, 0), (0.330, -0.055, 0), 0.055, 0.060, "dark")


def shape(b, variant):
    (turret if variant else body)(b)
    b.bm.normal_update()


# The hull turns around the platform's ring, so the platform, which plays no clips, keeps its place on it.
JOINTS = {"hull": (None, RING)}
for _n, (_s, _a) in PODS.items():
    JOINTS[f"pod_{_n}"] = (None, (POD_X * _s, POD_Y * _a, 0.15))


def idle(t):
    hum = math.sin(math.tau * 6 * t)
    return {"hull": ((0, 0, 0.0015 * hum), (0, 0.12 * math.sin(math.tau * 5 * t), 0))}


def move(t):
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.003 * math.sin(a)), (0.35 * math.sin(a + 0.6), 0.3 * math.sin(a), 0))}
    for i, (n, (_, along)) in enumerate(PODS.items()):
        # The pods follow the ground one after the other; no pod sinks into it.
        rock = 1.2 * math.sin(a + (0 if along > 0 else -1.8) + 1.2 * (i % 2))
        pose[f"pod_{n}"] = ((0, 0, 0.36 * math.sin(math.radians(abs(rock)))), (rock, 0, 0))
    return pose


def fire(t):
    shake = (1 - t) * min(1, t * 6)
    return {"hull": ((0, 0, 0), (0.45 * shake * math.sin(math.tau * 9 * t) + 0.5 * shake, 0.3 * shake * math.cos(math.tau * 8 * t), 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.7, move), "fire": (0.8, fire)}


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, text_mask

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    # Fenders, cab with the lamp blocks, and the hull below in tones of their own.
    fender = t["hull"] & (ax > W + 0.003)
    front = t["hull"] & ~fender & (y > -0.05) & ((z > 0.415) | (y > 0.93))
    coat(t, fender, (168, 132, 62))
    coat(t, front, (180, 144, 74))
    coat(t, t["hull"] & ~fender & ~front, OLIVE)
    coat(t, t["limb"], BROWN)
    metals(t)
    owner(t, t["team"])
    s = t["mouth"]
    t.col[s], t.rough[s], t.metal[s] = rgb(24, 24, 27), 0.75, 0.3
    if variant:
        s = t["cap"]
        t.col[s], t.rough[s], t.glow[s] = rgb(176, 34, 28), 0.3, rgb(120, 18, 14)
        # Striped rim and arms.
        coat(t, t["stripe"])
        s = t["stripe"]
        rim = np.hypot(x[s], y[s]) > 0.385
        ang = np.arctan2(y[s], x[s]) * 0.46
        warning(t, s, np.where(rim, ang + 0.5 * z[s], y[s] + z[s]), np.ones(s.sum(), bool), np.where(rim, math.tau * 0.46 / 30, 0.070))
        # Tread plate on the platform.
        s = t["deck"]
        metal(t, s, rgb(118, 116, 114), 0.8, 0.55, 0.6)
        r = np.hypot(x[s], y[s])
        bolts = (np.hypot(r - 0.375, ((np.degrees(np.arctan2(y[s], x[s])) + 15) % 30 - 15) / 57.3 * 0.375) < 0.012).astype(np.float32)
        darken(t, s, np.maximum(bolts, line(r - 0.345, 9, 0.010)), 0.7, 0.004)
        # Glowing face of the dish: pale blue with slow, streaky clouds; steel back.
        s = t["dish"]
        metal(t, s, rgb(150, 152, 158), 0.8, 0.4, 0.75)
        q = p[s]
        face = step(0.52, 0.66, n[s, 1])
        cloud = step(0.36, 0.66, noise(q, (17, 17, 7), 4, 81))
        mid = np.exp(-(x[s] / 0.30) ** 2)
        c = mix(rgb(70, 88, 116), rgb(136, 188, 218), cloud)
        c = mix(c, rgb(220, 240, 250), 0.50 * mid)
        t.col[s] = mix(t.col[s], c, face)
        t.rough[s], t.metal[s] = mix(t.rough[s], 0.25, face), t.metal[s] * (1 - face)
        g = mix(rgb(8, 20, 44), rgb(30, 74, 118), cloud) + rgb(74, 98, 110) * mid[:, None]
        t.glow[s] = g * face[:, None]
        darken(t, s, np.maximum.reduce([line(x[s] - v, 9, 0.007) for v in (-0.30, 0.0, 0.30)]) * face, 0.45, 0.002)
        # Rings on the emitter, folds of the hoses.
        s = t["gun"] & (z > 0.09) & (y > 0.06)
        darken(t, s, line(y[s] + z[s], 0.026, 0.010), 0.6, 0.004)
        field(t, t["stripe limb"], RING[2], 1.2)
        s = t["dark"] & (z > 0.08)
        darken(t, s, line(y[s], 0.050, 0.018) * (y[s] < 0.06) * (np.abs(n[s, 1]) < 0.5) * (z[s] > 0.11) * (z[s] < 0.25), 0.7, 0.008)
        return
    # Windows: a long one below the lip, a small one in a frame at the left.
    s = t["glass"]
    u, v, w = x[s], y[s], z[s]
    c, k = math.cos(math.radians(38)), math.sin(math.radians(38))
    small = np.maximum(np.abs(u + 0.265) - 0.112, np.abs((w - 0.636) * c - (v - 1.160) * k) - 0.019)
    small = np.where((n[s, 1] > 0.6) & ((v - 1.160) * c + (w - 0.636) * k > 0.020), small, 1)
    long_ = np.where(n[s, 2] > 0.3, np.maximum(np.abs(u - 0.163) - 0.226, np.abs(v - 1.126) - 0.033), 1)
    pane = np.minimum(small, long_) < 0
    idx = np.flatnonzero(s)
    rest, clear = np.zeros(len(p), bool), np.zeros(len(p), bool)
    rest[idx[~pane]], clear[idx[pane]] = True, True
    coat(t, rest, (180, 144, 74))
    q = p[clear]
    streak = noise(q @ np.array([[1, 0, 0], [0.5, 0, 0], [0, 0, 0]], np.float32), 26, 3, 51)
    t.col[clear] = mix(rgb(34, 46, 56), rgb(146, 166, 178), step(0.38, 0.68, streak))
    t.rough[clear], t.metal[clear], t.h[clear] = 0.15, 0.0, -0.006
    t.col[idx[~pane & (np.minimum(small, long_) < 0.009)]] *= 0.35
    # Lamps far out in their blocks: two rows of three, the outer lower one amber, in a sunk dark box.
    s = t["hull"] & (n[:, 1] > 0.9) & (y > 1.375) & (ax > 0.19)
    a, w = ax[s] - 0.325, z[s] - 0.455
    bezel = step(0.098, 0.092, np.abs(a)) * step(0.058, 0.053, np.abs(w))
    t.col[s] = mix(t.col[s], rgb(26, 25, 25), bezel)
    cell = (np.abs((a + 0.087) % 0.058 - 0.029) < 0.024) & (np.abs(a) < 0.087) & (np.abs(np.abs(w) - 0.0245) < 0.0195)
    amber = cell & (w < 0) & (a > 0.029)
    t.col[s] = np.where(cell[:, None], np.where(amber[:, None], rgb(255, 170, 40), rgb(255, 250, 228)), t.col[s])
    t.glow[s] = np.where(cell[:, None], np.where(amber[:, None], rgb(235, 128, 16), rgb(255, 242, 204)), 0)
    t.h[s] -= 0.006 * bezel
    # Undercut front: one seam below the lamps, number on the sunk panel.
    s = t["hull"] & (n[:, 1] > 0.3) & (n[:, 2] < -0.3) & (y > 1.10)
    darken(t, s, line(z[s] - 0.285, 9, 0.009) * (ax[s] > 0.19), 0.6, 0.003)
    darken(t, s, step(0.150, 0.144, ax[s]) * step(0.014, 0.010, np.abs(z[s] - 0.205)), 0.9, 0.010)
    print_on(t, s, stamp(text_mask("13"), 0.5 - x[s] / 0.150, (z[s] - 0.258) / 0.090) * (ax[s] < 0.18))
    # Grille between them, under a painted lid.
    coat(t, t["mouth"] & (n[:, 1] < 0.5), (180, 144, 74))
    s = t["mouth"] & (n[:, 1] > 0.5)
    mesh = np.maximum(line(x[s], 0.030, 0.010), line(z[s], 0.027, 0.010))
    t.col[s] = mix(rgb(12, 12, 13) * np.ones((s.sum(), 1), np.float32), rgb(50, 46, 39), mesh)
    t.h[s] += 0.006 * mesh
    # Emblem and number on the flanks of the nose, a hatch and louvres behind them.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.7) & (ax < W + 0.003) & (z > 0.42) & (y > -0.05) & (y < 1.30)
    side = np.sign(x[s])
    darken(t, s, line(boxed(y[s] - 0.250, z[s] - 0.515, 0.130, 0.052, 0.015), 9, 0.008), 0.6)
    darken(t, s, step(0.045, 0.040, np.abs(y[s] - 0.060)) * step(0.040, 0.036, np.abs(z[s] - 0.510)) * line(z[s], 0.022, 0.011), 0.85, 0.006)
    sign(t, s, (y[s] - 0.900) * side, z[s] - 0.533, 0.165)
    print_on(t, s, stamp(text_mask("13"), 0.5 + (y[s] - 0.640) * side / 0.150, (z[s] - 0.474) / 0.108))
    # Roof of the cab, engine box, exhausts.
    s = t["hull"] & (n[:, 2] > 0.9) & (z > 0.64) & (y < 0.98) & (y > -0.05) & (ax < W) & (x > -0.08)
    print_on(t, s, stamp(text_mask("13"), 0.5 + (x[s] - 0.170) / 0.210, (y[s] - 0.170) / 0.190 + 0.5))
    darken(t, s, line(y[s] - 0.620, 9, 0.009), 0.6)
    s = t["limb"] & (n[:, 2] > 0.8) & (y < -0.85) & (z > 0.66)
    darken(t, s, line(y[s], 0.044, 0.020) * step(0.265, 0.257, ax[s]) * step(0.025, 0.030, ax[s]), 0.88, 0.010)
    s = t["limb"] & (n[:, 1] < -0.8) & (z < 0.52)
    darken(t, s, line(z[s], 0.030, 0.013), 0.8, 0.006)
    s = t["limb"] & (n[:, 2] > 0.8) & (ax > 0.5) & (z < 0.50)
    darken(t, s, line(y[s], 0.050, 0.020) * step(0.062, 0.056, np.abs(ax[s] - POD_X - 0.01)), 0.8, 0.006)
    # Tracks: wide links, as in the render.
    s = t["track"]
    metal(t, s, rgb(70, 65, 59), 1.2, 0.7, 0.35)
    local = np.where(y[s] > 0, y[s] - POD_Y, -(y[s] + POD_Y))
    around = np.where(np.abs(n[s, 2]) > 0.85, local, z[s] * 1.25)
    belt = np.abs(n[s, 0]) < 0.5
    darken(t, s, line(around, 0.072, 0.020) * belt, 0.75, 0.012)
    darken(t, s, ~belt * np.ones(s.sum(), np.float32), 0.45, 0)
    # Skirts: slot, bolts, number in front and badge behind.
    s = t["team"] & (np.abs(n[:, 0]) > 0.8)
    local, v = np.where(y[s] > 0, y[s] - POD_Y, -(y[s] + POD_Y)), z[s]
    # As in the render: a dark slot low down that turns up along both slanting ends.
    end = half_skirt(v) - 0.085 - np.abs(local)
    slot = np.maximum(step(0.010, 0.007, np.abs(v - 0.082)) * (end > -0.007), step(0.010, 0.007, np.abs(end)) * (v > 0.082))
    darken(t, s, slot, 0.80, 0.008)
    bolt = np.hypot(np.abs(local) - 0.375, v - 0.335) < 0.012
    darken(t, s, bolt.astype(np.float32), 0.55, -0.003)
    along = np.where(y[s] > 0, y[s] - POD_Y, y[s] + POD_Y) * np.sign(x[s])
    m = stamp(text_mask("13"), 0.5 + along / 0.215, (v - 0.142) / 0.170) * (y[s] > 0)
    print_on(t, s, m)
    t.team[s] *= 1 - 0.9 * m
    s = s & (y < 0)
    sign(t, s, (y[s] + POD_Y) * np.sign(x[s]), z[s] - 0.232, 0.268)
    # Stripes on the points of the front fenders.
    s = t["hull"] & (ax > W + 0.003) & (y > 1.20) & (n[:, 1] > 0.3)
    warning(t, s, x[s] + 0.6 * z[s], z[s] > 0.325, 0.085)
    field(t, t["hull limb"] | rest, 0, 1.0, 0.56)
    field(t, t["team"], 0, 0.75, 0.40)
    mud(t, t["track dark"], 0.24, 0.6)
    mud(t, t["team"], 0.20, 0.45)
