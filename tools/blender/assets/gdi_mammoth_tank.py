"""GDI Mammoth Tank: 2.4 m long and 1.6 m wide without its guns. Front is +Y.

Layout and sizes after the original voxel model (4TNK), traced in metres: a long hull between four track pods whose sides make one wall
with a notch in the middle, a broad faceted turret with its roof far back, two guns in thick sleeves, a dark rocket box at each side, two
antennas. There is no render by Westwood; paint and wear follow the one of the Titan. From the first version stay the skirts in the
owner's colour with "04" and emblem, the road wheels, the rocket boxes, the bin at the back, joints, sockets and clips."""
import math

from kit import prune, solid
from materials_gdi import bare_steel, black_openings, burnt_barrel, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_mammoth_tank"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_mammoth_tank_art.tres"
SIZE = {"": 1024, "turret": 768}
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.007
SHARP = 24
VARIANTS = ("", "turret")
PARTS = ["fender", "skirt", "hull", "deck", "hatch", "core", "track", "wheel", "lamp", "tail", "grille", "steel", "exhaust",
         "shell", "roof", "under", "bin", "mantlet", "sleeve", "recoil", "barrel", "bore", "cupola", "sight", "antenna", "box", "face", "warhead"]

RING = (0, -0.12, 0.580)
MUZZLE = 1.86
GUN_X, GUN_Z = 0.21, 0.150
BOX, LEAN = (0.610, -0.300, 0.205), 3  # middle of a rocket box; how far it leans out, degrees
LAMP = (0.590, 1.118, 0.476)  # front of a headlight, on the nose of the cover
# The rocket boxes turn with the cannons but have a muzzle of their own, so they are a socket without a model.
SOCKETS = [("main", "turret", RING, MUZZLE, True, (-GUN_X, 0, GUN_Z)), ("tusk", None, RING, 0.0, True, (-BOX[0], 0, BOX[2]))]
POD_X, POD_Y = 0.605, 0.615
PODS = {"fr": (1, 1), "fl": (-1, 1), "rr": (1, -1), "rl": (-1, -1)}
WHEEL_Y, WHEEL_Z, WHEEL_R = 0.345, 0.172, 0.135
TREAD = 0.037
# Skirts, seen from the side (y counted away from the middle of the tank, z).
SKIRT = [(0.095, 0.130), (1.110, 0.130), (1.150, 0.178), (1.150, 0.315), (1.035, 0.450), (0.060, 0.450), (0.060, 0.173)]


def shrunk(outline, by):
    """Outline of (y, z), counter-clockwise, with every edge moved inwards."""
    out, n = [], len(outline)
    for i, (y, z) in enumerate(outline):
        (ay, az), (cy, cz) = outline[i - 1], outline[(i + 1) % n]
        u, v = math.atan2(z - az, y - ay), math.atan2(cz - z, cy - y)
        turn = (v - u + math.pi) % math.tau - math.pi
        k, m = by / max(0.45, math.cos(turn / 2)), u + turn / 2 + math.pi / 2
        out.append((y + k * math.cos(m), z + k * math.sin(m)))
    return out


def fender(b, along):
    """Armoured cover of one track, on the right side: a slanted end at the notch, a wedge in front, steep behind."""
    lo, hi, ch, xi, xo = 0.190, 0.560, 0.072, 0.415, 0.785

    def cut(y, low, high):
        s = min(ch, 0.45 * (high - low))
        return [(xi, y, low), (xo, y, low), (xo, y, high - s), (xo - s, y, high), (xi, y, high)]

    if along > 0:
        rows = [cut(0.030, 0.360, hi - 0.02), cut(0.055, 0.330, hi), cut(0.130, lo, hi), cut(0.990, lo, hi), cut(1.115, 0.200, 0.433), cut(1.205, 0.240, 0.349)]
    else:
        rows = [cut(0.030, 0.360, hi - 0.02), cut(0.055, 0.330, hi), cut(0.130, lo, hi), cut(1.050, lo, hi), cut(1.165, 0.235, 0.478), cut(1.205, 0.285, 0.430)]
    with solid(b):
        b.loft([[(x, y * along, z) for x, y, z in r] for r in rows], "fender")
        lines = [(0.750, SKIRT), (0.794, SKIRT), (0.803, shrunk(SKIRT, 0.010))]
        b.loft([[(x, y * along, z) for y, z in o] for x, o in lines], "skirt", floor=False)


def pod(b, name):
    """Track with two large wheels and two small ones, under its cover."""
    from asset_lib import rect_y

    side, along = PODS[name]
    x = POD_X
    b.bone = f"pod_{name}"
    with b.at(mirror=side < 0):
        r = WHEEL_R + TREAD
        loop = [(-WHEEL_Y - 0.02, 0.0), (WHEEL_Y + 0.02, 0.0)]
        loop += [(WHEEL_Y + r * math.cos(math.radians(a)) + 0.01, WHEEL_Z + r * math.sin(math.radians(a))) for a in (-48, -8, 35)]
        loop += [(-y, z) for y, z in loop[:1:-1]]
        with solid(b):
            b.loft([[(u, POD_Y * along + y, z) for y, z in o] for u, o in ((x - 0.160, loop), (x + 0.110, loop), (x + 0.128, shrunk(loop, 0.018)))], "track")
        for y in (-0.112, 0.112):
            with b.at(loc=(x + 0.112, POD_Y * along + y, 0.120), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.088, 0.0, "wheel"), (0.088, 0.038, "wheel"), (0, 0.026, "wheel")], 7)
        fender(b, along)
        if along > 0:
            # Headlight in a hood that grows out of the slope.
            u, y, z = LAMP
            b.loft([rect_y(u, y - 0.150, z + 0.055, 0.070, 0.026, 0.010), rect_y(u, y, z, 0.080, 0.056, 0.016), rect_y(u, y, z, 0.063, 0.040, 0.012), rect_y(u, y - 0.014, z, 0.061, 0.038, 0.012)], "lamp")
        else:
            b.box((x + 0.005, -1.203, 0.355), (0.190, 0.040, 0.080), "tail", floor=True)
    for i, y in enumerate((WHEEL_Y, -WHEEL_Y)):
        b.bone = f"wheel_{name}{i}"
        with b.at(loc=(0, POD_Y * along + y, 0), mirror=side < 0), b.at(loc=(x + 0.105, 0, WHEEL_Z), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(WHEEL_R, 0.0, "wheel"), (WHEEL_R, 0.044, "wheel"), (0.080, 0.020, "wheel"), (0, 0.050, "wheel")], 10)


def body(b):
    from asset_lib import rect_y

    b.bone = "hull"
    w = 0.411

    def cut(y, low, high, half=w, c=0.03):
        return [(half, y, low), (half, y, high - c), (half - c, y, high), (-half + c, y, high), (-half, y, high - c), (-half, y, low)]

    with solid(b):
        # Hull with its long slope in front and the hollow for the radiator behind.
        b.loft([cut(-1.145, 0.200, 0.505, 0.385), cut(-1.120, 0.165, 0.530), cut(0.540, 0.165, 0.530), cut(1.045, 0.165, 0.340), cut(1.140, 0.215, 0.310, 0.385)], ["hull", "deck", "deck", "deck"], floor=False)
        frame = [(u, v) for u, v in ((-0.385, 0.200), (0.385, 0.200), (0.385, 0.475), (0.355, 0.505), (-0.355, 0.505), (-0.385, 0.475))]
        hole = [(u, v) for u, v in ((-0.315, 0.245), (0.315, 0.245), (0.315, 0.447), (0.300, 0.462), (-0.300, 0.462), (-0.315, 0.447))]
        b.loft([[(u, y, v) for u, v in o] for y, o in ((-1.145, frame), (-1.160, hole), (-1.105, hole))], ["hull", "grille"], floor=False, top="grille")
    # Side wall between the pods, a hand's breadth behind their skirts.
    b.box((0, 0, 0.410), (1.450, 0.300, 0.190), "core", floor=True)
    for y in (POD_Y, -POD_Y):
        b.box((0, y, 0.270), (0.98, 0.34, 0.20), "core", floor=True)
    b.lathe((RING[0], RING[1], 0), [(0.400, 0.500, "core"), (0.400, 0.585, "core"), (0.340, 0.588, "core")], 16)
    # Driver's hatch on the slope, with a slit.
    b.prism([(-0.165, 0.560, 0.505), (0.165, 0.560, 0.505), (0.140, 0.850, 0.390), (-0.140, 0.850, 0.390)],
            [(-0.135, 0.605, 0.570), (0.135, 0.605, 0.570), (0.110, 0.780, 0.515), (-0.110, 0.780, 0.515)], "hatch")
    # Bumper with two hooks.
    b.loft([rect_y(0, 1.090, 0.262, 0.235, 0.062, 0.02), rect_y(0, 1.190, 0.258, 0.225, 0.052, 0.02)], "hull", floor=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.box((0.300, 1.140, 0.250), (0.070, 0.120, 0.075), "steel", floor=True, taper=0.012)
            # Exhausts at the end of the engine deck.
            b.tube([(0.300, -0.830, 0.525), (0.300, -1.060, 0.535), (0.300, -1.180, 0.552)], 0.050, 8, "exhaust", cap=True)
    b.prism([(-0.225, -1.090, 0.525), (0.225, -1.090, 0.525), (0.225, -0.640, 0.525), (-0.225, -0.640, 0.525)],
            [(-0.195, -1.050, 0.578), (0.195, -1.050, 0.578), (0.195, -0.660, 0.578), (-0.195, -0.660, 0.578)], "hatch")
    for name in PODS:
        pod(b, name)


# Half of the turret from above, back to front: foot, widest line (twice) and edge of the roof.
RIM = [((0.270, -0.640), (0.300, -0.720), (0.205, -0.585)), ((0.420, -0.500), (0.480, -0.545), (0.330, -0.460)), ((0.480, -0.150), (0.555, -0.150), (0.375, -0.140)),
       ((0.440, 0.250), (0.515, 0.285), (0.345, 0.070)), ((0.300, 0.460), (0.345, 0.560), (0.270, 0.215))]


def turret(b):
    """Origin on the ring, y and z from there."""
    from asset_lib import rect_y

    def ring(k, z, grow=0.0):
        half = [(s[k][0] - grow, s[k][1] * (1 - grow)) for s in RIM]
        return [(x, y, z) for x, y in half] + [(-x, y, z) for x, y in half[::-1]]

    b.loft([ring(0, 0.0), ring(1, 0.055), ring(1, 0.125), ring(2, 0.335), ring(2, 0.362, 0.028)], ["under", "shell", "shell", "roof"], floor=False)
    # The roof as level strips from side to side, instead of one warped face.
    b.bm.faces.ensure_lookup_table()
    cap = b.bm.faces[-1]
    v, n = list(cap.verts), len(cap.verts)
    b.bm.faces.remove(cap)
    for i in range(n // 2 - 1):
        b.face((v[i], v[i + 1], v[n - 2 - i], v[n - 1 - i]), "roof")
    # Bin at the back in the owner's colour.
    b.loft([rect_y(0, -0.770, 0.170, 0.235, 0.085, 0.02), rect_y(0, -0.740, 0.172, 0.265, 0.110, 0.028), rect_y(0, -0.540, 0.180, 0.265, 0.118, 0.028)], "bin", floor=True, cap=False)
    # Flat hatch of the commander, and in front of it on the middle axis the dark sight.
    b.lathe((-0.120, -0.180, 0.350), [(0.145, 0.0, "cupola"), (0.145, 0.034, "cupola"), (0.130, 0.046, "cupola"), (0, 0.046, "cupola")], 12)
    b.loft([rect_y(0, -0.015, 0.385, 0.116, 0.050, 0.014), rect_y(0, 0.212, 0.372, 0.116, 0.044, 0.014)], "sight")
    # Mantlet: the dark block between the cheeks, from which the guns come.
    b.loft([rect_y(0, 0.150, 0.190, 0.340, 0.135, 0.03), rect_y(0, 0.560, 0.150, 0.340, 0.112, 0.03), rect_y(0, 0.615, 0.145, 0.315, 0.088, 0.03)], "mantlet", floor=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            gun(b)
            box(b)
            b.tube([(0.312, -0.500, 0.280), (0.312, -0.500, 0.390), (0.312, -0.508, 0.620), (0.312, -0.520, 0.920)], [0.040, 0.025, 0.020, 0.010], 6, "antenna", cap=True)


def gun(b):
    """Armoured sleeve, recoil cylinder, collar and thick barrel."""
    from asset_lib import rect_y

    x, z = GUN_X, GUN_Z
    b.loft([rect_y(x, 0.130, z + 0.030, 0.108, 0.128, 0.028), rect_y(x, 0.640, z + 0.012, 0.118, 0.128, 0.032), rect_y(x, 0.930, z + 0.002, 0.098, 0.100, 0.028),
            rect_y(x, 0.965, z, 0.080, 0.080, 0.024)], "sleeve", floor=False)
    b.tube([(x, 0.920, z - 0.075), (x, 1.260, z - 0.075)], 0.036, 6, "recoil")
    b.loft([rect_y(x, 1.230, z - 0.012, 0.098, 0.112, 0.026), rect_y(x, 1.390, z - 0.012, 0.098, 0.112, 0.026)], "sleeve")

    def round_(y, r):
        return [(x - r * math.cos(math.tau * i / 16), y, z + r * math.sin(math.tau * i / 16)) for i in range(16)]

    with solid(b):
        b.loft([round_(0.950, 0.068), round_(1.660, 0.064), round_(1.664, 0.086), round_(MUZZLE, 0.086), round_(MUZZLE, 0.056), round_(MUZZLE - 0.090, 0.050)],
               ["barrel", "barrel", "barrel", "barrel", "bore"], top="bore", floor=False)


def box(b):
    """Six rockets in a dark box that points up a little, on a thick arm."""
    from asset_lib import rect_y

    b.beam((0.380, -0.270, 0.185), (0.560, -0.270, 0.205), 0.260, 0.150, "mantlet")
    with b.at(loc=BOX, rot=(5, LEAN, 0)):
        hood = lambda y, k: [(u * k, y, v * k) for u, v in ((-0.130, -0.140), (-0.100, -0.170), (0.100, -0.170), (0.130, -0.140), (0.130, 0.140), (0.100, 0.170), (-0.100, 0.170), (-0.130, 0.140))]
        with solid(b):
            b.loft([hood(-0.330, 0.72), hood(-0.275, 1.0), hood(0.110, 1.0), hood(0.270, 1.0), hood(0.270, 0.86), hood(0.225, 0.84)],
                   ["box", "box", "bin", "bin", "face"], top="face")
        for i in (-1, 1):
            for k in (-1, 0, 1):
                with b.at(loc=(0.050 * i, 0.226, 0.090 * k), rot=(-90, 0, 0)):
                    b.lathe((0, 0, 0), [(0.034, 0.0, "warhead"), (0.026, 0.022, "warhead"), (0, 0.046, "warhead")], 6)


def shape(b, variant):
    import bmesh

    (turret if variant else body)(b)
    if variant:
        for v in b.bm.verts:
            v.co.z += RING[2]
        prune(b, turns=24, ups=(8, 30, 60))
        for v in b.bm.verts:
            v.co.z -= RING[2]
    else:
        prune(b, keep=[n for n in JOINTS if n.startswith("wheel")], turns=24, ups=(4, 14, 30, 60))
    # Warped faces are cut before the exporter sees them.
    b.bm.normal_update()
    quads = [f for f in b.bm.faces if len(f.verts) == 4 and sum(abs((f.verts[i].co - f.verts[0].co).dot(f.normal)) for i in (2, 3)) > 0.0005]
    bmesh.ops.triangulate(b.bm, faces=quads, quad_method="BEAUTY")
    b.bm.normal_update()
    # Every hard edge is a border in the texture too; else one row of texels there belongs to both faces and draws a line.
    for e in b.bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(SHARP):
            e.seam = True


JOINTS = {"hull": (None, (0, 0, 0.35))}
for _n, (_s, _a) in PODS.items():
    JOINTS[f"pod_{_n}"] = (None, (POD_X * _s, POD_Y * _a, WHEEL_Z))
    for _i, _y in enumerate((WHEEL_Y, -WHEEL_Y)):
        JOINTS[f"wheel_{_n}{_i}"] = (f"pod_{_n}", (POD_X * _s, POD_Y * _a + _y, WHEEL_Z))
# 6 cells of speed are 3.6 m/s: two turns of the wheels in one clip.
SECONDS = 2 * math.tau * (WHEEL_R + TREAD) / 3.6


def idle(t):
    hum = math.sin(math.tau * 6 * t)
    return {"hull": ((0, 0, 0.0018 * hum), (0, 0.15 * math.sin(math.tau * 5 * t), 0))}


def move(t):
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.004 * math.sin(a)), (0.35 * math.sin(a + 0.6), 0.3 * math.sin(a), 0))}
    for i, (n, (_, along)) in enumerate(PODS.items()):
        # The pods follow the ground one after the other; no pod sinks into it.
        rock = 0.7 * math.sin(a + (0 if along > 0 else -1.8) + 1.2 * (i % 2))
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


# Last change of tone, measured in the game: parts, faces, L darker, share of the colour strength that stays.
TONES = {"": (("fender", "top", 11.5, 1.12), ("fender", "side", 7, 1.08), ("deck hatch", "top", 5, 1.12), ("skirt", "top", -8, 1.06), ("skirt", "side", 0, 1.1)),
         "turret": (("roof cupola", "all", 6, 1.05), ("shell mantlet", "all", 5, 1.08), ("bin sleeve", "top", -7, 1.0), ("bin sleeve", "side", -3, 1.0))}

# --- Paint. Materials, seams and wear from materials.py and materials_gdi.py; here only the layout.

WARM, RED = ((0.97, 0.93, 0.84), (0.62, 0.55, 0.41)), ((0.52, 0.07, 0.05), (0.30, 0.035, 0.02))


def field_(t, sel, w):
    """Colour and share of the owner after a pale field of weight w, old and dusty."""
    from paint_lib import mix, noise

    import materials as m

    old = m.shade(np_broad(m.P["gdi_pale"], int(sel.sum())), 7.0 + 14 * (noise(t.p[sel], 9, 4, 58) - 0.5))
    w = 0.94 * w * (1 - 0.6 * (noise(t.p[sel], 26, 4, 59) > 0.66))
    return mix(t.col[sel], old, w), t.team[sel] * (1 - w)


def np_broad(c, count):
    import numpy as np

    return np.broadcast_to(c, (count, 3))


def letters(t, sel, text, u, v, high, colour, k=0.92, worn=0.12):
    """Stencil around (0, 0), `high` metres high, worn like the paint below it; it hides the owner's colour."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    # A pale worn field below it: dark signs vanish on the paint of a dark owner.
    d = np.minimum(wide / 2 + 0.035 - np.abs(u), high / 2 + 0.028 - np.abs(v)) + 0.030 * (noise(t.p[sel], 16, 4, 57) - 0.5)
    t.col[sel], t.team[sel] = field_(t, sel, step(0.0, 0.005, d))
    ink = stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(worn, worn + 0.10, noise(t.p[sel], 24, 3, 55)) * k
    t.col[sel] = mix(t.col[sel], m.P[colour], ink)
    t.team[sel] *= 1 - ink
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), ink)


def sign(t, sel, u, v, size):
    """The official emblem: dark disc, light fields."""
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    import materials as m
    import numpy as np

    t.col[sel], t.team[sel] = field_(t, sel, step(0.5 * size + 0.022, 0.5 * size + 0.016, np.hypot(u, v)))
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


def paint_body(t):
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, ay, flank = np.abs(x), np.abs(y), np.abs(n[:, 0]) > 0.55

    # Covers of the tracks: one tone each, a hatch in front, a vent behind.
    s = t["fender"]
    m.coat(t, s, "gdi_main", 14)
    m.coat(t, s & (y < 0), "gdi_main", 9, 2)
    top = s & (n[:, 2] > 0.8)
    f = top & (y > 0)
    m.plates(t, f, ax[f], y[f], [(-9, 9, -9, 0.330, "gdi_main", 8), (-9, 9, 0.330, 9, "gdi_light", 6)], "vehicle")
    m.hatch(t, f, ax[f], y[f], (0.470, 0.650, 0.560, 0.860), 5, 0.03, seams="flap")
    f = top & (y < 0)
    m.plates(t, f, ax[f], y[f], [(-9, 9, -0.560, 9, "gdi_light", 3), (-9, 9, -9, -0.560, "gdi_main", 11)], "vehicle")
    m.vent(t, f, ax[f], y[f], (0.480, 0.640, -0.960, -0.760), 0.030, 0.026)
    # Stripes on the lower half of the nose, worn thin.
    f = s & (n[:, 1] > 0.35) & (y > 1.0) & (n[:, 2] > 0.1)
    m.stripes(t, f, ax[f] + 0.7 * z[f], step(-0.002, 0.002, 0.452 - z[f]), 0.150, 0.40)
    m.seam(t, f, z[f] - 0.452, "flap")

    # Skirts: number in front, emblem behind, both upright on either side.
    s = t["skirt"]
    m.coat(t, s, "team")
    f = s & flank
    u, v = (ay[f] - 0.560) * np.sign(y[f]) * np.sign(x[f]), z[f] - 0.300
    d = np.min([np.hypot(ay[f] - a, z[f] - c) for a, c in ((0.110, 0.405), (0.990, 0.405), (0.110, 0.200), (1.095, 0.200))], axis=0)
    m.darken(t, f, 26 * step(0.019, 0.015, d) - 12 * step(0.010, 0.006, d))
    k = y[f] > 0
    g = np.zeros(len(p), bool)
    g[np.flatnonzero(f)[k]] = True
    letters(t, g, "04", u[k], v[k], 0.185, "gap")
    g = f & ~g
    sign(t, g, u[~k], v[~k], 0.225)
    m.seam(t, g, ay[g] - 0.800, "flap")
    g = f & (y > 0)
    m.seam(t, g, ay[g] - 0.330, "flap")

    # Hull between them, a step darker.
    s = t["hull"]
    m.coat(t, s, "gdi_dark", 6)
    f = s & (y > 1.0)
    m.coat(t, f, "gdi_main", 4)
    s = t["deck"]
    m.coat(t, s, "gdi_dark", 5)
    f = s & (n[:, 2] > 0.6)
    m.plates(t, f, x[f], y[f], [(-9, 9, -9, 0.545, "gdi_main", 2), (-9, 9, 0.545, 0.900, "gdi_main", 8), (-9, 9, 0.900, 9, "gdi_main", 4)], "vehicle")
    s = t["hatch"]
    m.coat(t, s, "gdi_light", 5)
    f = s & (y > 0) & (n[:, 1] > 0.35)
    m.hole(t, f, x[f], z[f], (-0.085, 0.085, 0.440, 0.472), "glass", 0, 0.012, deep=0.006)
    f = s & (y < 0)
    m.coat(t, f, "gdi_main", 7, 3)
    f = f & (n[:, 2] > 0.8)
    m.vent(t, f, x[f], y[f], (-0.155, 0.155, -1.015, -0.705), 0.034, 0.026)
    # Radiator: broad lying slats.
    s = t["grille"]
    m.coat(t, s, "machinery", 2)
    f = s & (n[:, 1] < -0.7) & (y > -1.13)
    slat = step(0.12, 0.20, np.abs(((z[f] - 0.245) / 0.0434) % 1 - 0.5) - 0.08)
    m.darken(t, f, 16 * (1 - slat) - 13 * slat)
    t.h[f] += 0.014 * slat
    m.coat(t, t["core"], "machinery", -4)
    m.coat(t, t["steel"], "steel", -8)
    s = t["exhaust"]
    m.coat(t, s, "steel_dark", -10)
    f = s & (n[:, 1] < -0.7)
    m.darken(t, f, 45 * step(0.038, 0.033, np.hypot(ax[f] - 0.300, z[f] - 0.552)))
    s = t["tail"]
    m.coat(t, s, "machinery")
    f = s & (n[:, 1] < -0.7)
    lens(t, f, ax[f] - 0.610, z[f] - 0.355, (0.078, 0.026), *RED)
    s = t["lamp"]
    m.coat(t, s, "gdi_main", 6)
    f = s & (n[:, 1] > 0.7) & (np.abs(ax - LAMP[0]) < 0.066) & (np.abs(z - LAMP[2]) < 0.043)
    m.coat(t, f, "machinery")
    f = f & (y < LAMP[1] - 0.007)
    lens(t, f, ax[f] - LAMP[0], z[f] - LAMP[2], (0.058, 0.035), *WARM)

    # Tracks: links with one worn cleat each, dark gaps between them.
    s = t["track"]
    m.coat(t, s, "machinery", -3)
    local = ay - POD_Y
    end = np.abs(local) > WHEEL_Y
    way = np.where(end, WHEEL_Y + 0.165 * np.arctan2(np.abs(local) - WHEEL_Y, WHEEL_Z - z), np.abs(local))
    gap = np.abs((way[s] / 0.066) % 1 - 0.5)
    cleat = step(0.12, 0.19, gap)
    belt = np.abs(n[s, 0]) < 0.6
    m.darken(t, s, np.where(belt, 9 - 26 * cleat, 6 - 13 * cleat))
    t.h[s] += np.where(belt, 0.016, 0.006) * cleat
    t.metal[s] = 0.5 * cleat * belt
    f = s & (np.abs(n[:, 0]) > 0.6)
    r = np.hypot(np.maximum(np.abs(local[f]) - WHEEL_Y, 0), z[f] - WHEEL_Z)
    m.darken(t, f, 30 * step(0.138, 0.130, r))
    # Wheels: steel discs with five holes and a dark tyre.
    s = t["wheel"]
    m.coat(t, s, "steel", -6)
    q, v = np.abs(local[s]) - WHEEL_Y, z[s] - WHEEL_Z
    r, a = np.hypot(q, v), np.degrees(np.arctan2(v, np.sign(local[s]) * q))
    big = np.abs(local[s]) > 0.205
    hole = np.hypot(r - 0.060, ((a + 36) % 72 - 36) * np.radians(1) * 0.062) < 0.016
    m.darken(t, s, 40 * (hole & big) + 34 * step(0.100, 0.106, r) * big)


def steel_joint(t):
    """The part of the mantlet that is bare steel: its front end between and beside the guns, and the arms of the rocket boxes."""
    x, y = t.p[:, 0], t.p[:, 1]
    return t["mantlet"] & ((y > 0.515) | ((abs(x) > 0.36) & (y < 0.10)))


def paint_turret(t):
    import materials as m
    import numpy as np
    from paint_lib import noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, flank = np.abs(x), np.abs(n[:, 0]) > 0.45

    # Shell: a dark foot, large plates whose joints lie on the bends of the form.
    m.coat(t, t["under"], "gdi_shade")
    s = t["shell"]
    m.coat(t, s, "gdi_main", 13)
    side = s & flank & (y < 0.30)
    m.plates(t, side, y[side], z[side], [(-9, -0.150, -9, 9, "gdi_main", 7), (-0.150, 9, -9, 9, "gdi_main", 4)], "flap")
    f = side & (y > -0.15)
    m.hatch(t, f, y[f] + 0.55 * (z[f] - 0.24), z[f], (-0.080, 0.110, 0.165, 0.290), 4, 0.02, seams="flap")
    back = s & (n[:, 1] < -0.45)
    m.coat(t, back, "gdi_main", 9, 2)
    m.darken(t, s & (n[:, 2] < -0.05), 8)
    front = s & (n[:, 1] > 0.45)
    m.coat(t, front, "gdi_light", 9, 3)
    # Roof: three plates, the hatch of the loader, a small grille over the engine of the turret.
    s = t["roof"]
    m.coat(t, s, "gdi_light", 5)
    u, v = x[s], y[s]
    m.plates(t, s, u, v, [(-9, 9, -9, -0.330, "gdi_main", 8), (-9, 0.045, -0.330, 9, "gdi_light", 7), (0.045, 9, -0.330, 9, "gdi_light", 1)], "flap")
    r = np.hypot(u - 0.170, v + 0.180)
    m.darken(t, s, -5 * step(0.092, 0.088, r))
    m.seam(t, s, r - 0.092, "flap")
    m.seam(t, s, np.where(r < 0.092, v + 0.180, 9), "flap")
    m.vent(t, s, u, v, (-0.120, 0.120, -0.490, -0.385), 0.024, 0.018)

    # Hatch: the tone of the roof, a round lid with its hinge.
    s = t["cupola"]
    m.coat(t, s, "gdi_light", 3)
    du, dv = x[s] + 0.120, y[s] + 0.180
    flat = n[s, 2] > 0.95
    m.seam(t, s, np.where(flat, np.hypot(du, dv) - 0.108, 9), "flap")
    m.seam(t, s, np.where(flat & (np.hypot(du, dv) < 0.108), dv + 0.055, 9), "flap")
    s = t["sight"]
    m.coat(t, s, "machinery", -4)
    f = s & (n[:, 1] > 0.6)
    m.hole(t, f, x[f], z[f], (-0.085, 0.085, 0.345, 0.400), "glass", 0, 0.01, deep=0.004)

    # Bin and hoods of the rocket boxes in the owner's colour.
    s = t["bin"]
    m.coat(t, s, "team")
    f = s & (n[:, 1] < -0.7) & (ax < 0.3)
    m.vent(t, f, x[f], z[f], (-0.150, 0.150, 0.110, 0.225), 0.026, 0.020)
    f = s & (n[:, 2] > 0.6) & (ax < 0.3)
    m.seam(t, f, x[f] - 0.080, "flap")

    # Guns: cheeks in the paint of the hull with dark steel at the joint, sleeves in the owner's colour with slots, recoil cylinders, burnt barrels.
    s = t["mantlet"]
    m.coat(t, s, "gdi_main", 6)
    m.coat(t, steel_joint(t), "steel_dark", -22)
    s = t["sleeve"]
    m.coat(t, s, "team")
    f = s & (n[:, 2] > 0.7) & (y < 1.0)
    for c in (0.690, 0.750, 0.810):
        m.hole(t, f, ax[f], y[f], (GUN_X - 0.036, GUN_X + 0.036, c, c + 0.030), frame=0, deep=0.012)
    f = s & (np.abs(n[:, 0]) > 0.7) & (y < 1.0)
    m.seam(t, f, y[f] - 0.640, "flap")
    f = s & (n[:, 1] > 0.6) & (y < 1.1)
    m.coat(t, f, "machinery")
    m.coat(t, t["recoil"], "steel", 6)
    s = t["barrel"]
    burnt_barrel(t, s, np.clip((y[s] - 0.95) / (MUZZLE - 0.95), 0, 1))
    f = s & (y > 1.665)
    m.darken(t, f, 24 * step(1.715, 1.722, y[f]) * step(1.798, 1.791, y[f]) * (np.abs(n[f, 2]) < 0.35))
    m.coat(t, t["bore"], "gap", -4)
    f = t["bore"] & (n[:, 1] > 0.7) & (y > MUZZLE - 0.02)
    m.coat(t, f, "steel_dark", -6)
    m.coat(t, t["antenna"], "gap", -4)

    # Rocket boxes: dark steel, black tubes round red noses.
    s = t["box"]
    m.coat(t, s, "machinery", 6)
    f = s & (n[:, 1] < -0.5)
    m.vent(t, f, ax[f] - BOX[0], z[f] - BOX[2], (-0.060, 0.060, -0.080, 0.110), 0.030, 0.024)
    s = t["face"]
    m.coat(t, s, "steel_dark", -8)
    c, k = math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))
    u, v = ax[s] - BOX[0], z[s] - BOX[2] - 0.020
    u, v = u * c - v * k, u * k + v * c
    r = np.hypot(np.abs(u) - 0.050, v - 0.090 * np.clip(np.rint(v / 0.090), -1, 1))
    m.darken(t, s, 34 * step(0.043, 0.039, r))
    s = t["warhead"]
    m.coat(t, s, "gdi_red")
    t.col[s] = rgb(92, 27, 20)
    m.darken(t, s, -10 * step(0.040, 0.012, np.hypot(np.abs(ax[s] - BOX[0]) - 0.05, 0) + 0 * y[s]))
    m.darken(t, s, 26 * step(0.48, 0.64, noise(p[s], 22, 3, 71)))  # soot
    t.rough[s] = 0.6


def soiled(t):
    """Earth: thick on tracks and wheels, in ragged patches along the feet of skirts and covers, a little on the slope in front."""
    import numpy as np
    from paint_lib import noise, step

    sel = t["track wheel skirt fender hull deck steel core"]
    run, disc, skirt, cover, mid = t["track"][sel], t["wheel"][sel], t["skirt"][sel], t["fender"][sel], t["hull deck steel core"][sel]
    p, n = t.p[sel], t.n[sel]
    x, y, z = p.T
    share = np.where(run, 0.22, np.where(disc, 0.08, 0.0))
    share = np.where(skirt, np.interp(z, (0.14, 0.18, 0.22, 0.27), (0.50, 0.30, 0.08, 0.0)), share)
    nose = step(1.02, 1.14, np.abs(y))
    share = np.where(cover, np.maximum(np.interp(z, (0.21, 0.30, 0.42), (0.55, 0.36, 0.0)), 0.16 * nose * step(0.42, 0.28, z)), share)
    share = np.where(mid, np.maximum(np.interp(z, (0.16, 0.26, 0.42), (0.55, 0.36, 0.0)), 0.20 * step(0.75, 0.95, y)), share)
    rag = noise(p, 16, 3, 81) - 0.5
    closed = run * step(0.05, 0.0, z + 0.05 * rag) * 0.4
    side = np.sign(x)
    groups = [part & (side == k) & (np.sign(y) == a) for part in (run, disc, skirt, cover) for k in (1, -1) for a in (1, -1)] + [mid]
    caked_mud(t, sel, share, 80, groups, closed, 0.26)


def used(t, variant):
    """Wear inside the faces, part by part."""
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    # Chamfers stay calm: streaks side by side on them look like corrugated iron.
    calm, before = t["fender skirt" if not variant else "shell roof sleeve"] & (np.abs(t.n[:, 2]) > 0.3) & (np.abs(t.n[:, 2]) < 0.93), t.col.copy()
    if not variant:
        for i, (part, low, k) in enumerate((("fender", step(0.56, 0.30, z), 1.0), ("skirt", step(0.45, 0.16, z), 0.9), ("hull deck hatch lamp", 0.7 + 0 * z, 1.0))):
            hull_wear(t, t[part], 200 + 30 * i, np.clip(low[t[part]], 0, 1), 0.6 * k)
        steep = np.abs(t.n[:, 2]) < 0.30
        for i, (s, under, k, long) in enumerate(((t["fender"] & steep, 0.560 - z, 0.45, 0.16), (t["skirt"] & steep, 0.450 - z, 0.50, 0.17))):
            rain_runs(t, s, under[s], k, 340 + 4 * i, long)
        for i, (part, streak, dark) in enumerate((("steel", 0.7, 0.5), ("wheel", 0.5, 0.5), ("exhaust", 0.5, 0.4))):
            bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)
        t.col[calm] = before[calm] + 0.35 * (t.col[calm] - before[calm])
        return
    s = t["shell"]
    walls = np.abs(t.n[:, 2]) < 0.30  # on a slope the runs stand side by side like corrugated iron
    hull_wear(t, s, 200, np.clip(step(0.34, 0.10, z[s]) + 0.3 * (y[s] > 0.2), 0, 1), 0.62)
    s = s & walls
    rain_runs(t, s, 0.335 - z[s], 0.50, 340, 0.20)
    s = t["roof cupola"]
    hull_wear(t, s, 230, 0.5 + 0 * z[s], 0.55)
    s = t["sleeve mantlet"] & ~steel_joint(t)
    hull_wear(t, s, 260, 0.3 + 0 * z[s], 0.42)
    s = s & walls
    rain_runs(t, s, 0.285 - z[s], 0.40, 344, 0.14)
    t.col[calm] = before[calm] + 0.35 * (t.col[calm] - before[calm])
    s = t["bin"]
    hull_wear(t, s, 290, 0.6 + 0 * z[s], 0.5)
    s = s & (np.abs(x) < 0.3) & walls
    rain_runs(t, s, 0.285 - z[s], 0.50, 348, 0.16)
    for i, (part, streak, dark) in enumerate((("mantlet", 0.4, 0.5), ("recoil", 0.6, 0.4), ("box", 0.7, 0.3), ("face", 0.4, 0.2))):
        s = steel_joint(t) if part == "mantlet" else t[part]
        bare_steel(t, s, 360 + 15 * i, -y[s] if part in ("box", "recoil") else None, streak, dark)


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import noise

    on, baked = np.ones(len(t.p), bool), t.ao
    # Small plates: less grain of rolled sheets, half of the clouds; the detail comes from used().
    kinds, patches = m.KIND, m.PATCH
    m.KIND = {**kinds, **{k: (0.5 * kinds[k][0], 0.45 * kinds[k][1], *kinds[k][2:]) for k in ("gdi", "team", "steel")}}
    m.PATCH = {k: (0.5 * a, 0.5 * b) for k, (a, b) in patches.items()}
    if variant:
        t.ao = 0.57 + 0.43 * baked
        paint_turret(t)
        painted, metal = t["shell roof bin sleeve cupola under mantlet"] & ~steel_joint(t), t["recoil barrel box face sight"] | steel_joint(t)
        quiet = ~t["bore"]
    else:
        t.ao = 0.55 + 0.45 * baked
        paint_body(t)
        painted, metal = t["fender skirt hull deck hatch"] | (t["lamp"] & (t.glow.max(1) < 0.01)), t["steel exhaust wheel track grille core tail"]
        quiet = t.glow.max(1) < 0.01
    ours = painted & (t.team < 0.5)
    m.retint(t, ours, 3.5, 0.99)
    m.darken(t, ours, -3)  # the sprite is paler than the Titan
    # Two tones: the owner's parts are the brightest and strongest, the hull is older and duller.
    top = t.n[:, 2] > 0.45
    for part, where, by, strong in TONES[variant]:
        s = t[part] & {"top": top, "side": ~top, "all": on}[where] & quiet
        m.darken(t, s, by)
        m.retint(t, s, 0, strong)
    hull_light(t, painted, *((0.7, 137) if variant else ()))
    m.flakes(t, ours, k=0.40, size=0.60)
    m.flakes(t, painted & (t.team > 0.5), k=0.30, size=0.60)
    m.weathered(t, painted & (t.team > 0.5))
    used(t, variant)
    nicks(t, painted, 60, 0.5)
    nicks(t, metal, 64, 0.5)
    if not variant:
        soiled(t)
    m.grime(t, painted, 0.5)
    m.contact(t, on, 0.3)
    m.finish(t, quiet, 0.4)
    # No white glints along bevels.
    t.rough[painted] = np.maximum(t.rough[painted], 0.55)
    t.rough[metal] = np.maximum(t.rough[metal], 0.46)
    m.darken(t, quiet, -5 * (noise(t.p[quiet], 1.1, 3, 97) - 0.5))  # half of its clouds taken back
    # Bare steel shows its own light tone: as full metal it would only mirror the dark sky and ground.
    t.metal[painted | metal] *= 0.30
    black_openings(t, t["shell roof bin bore face box cupola sleeve"] if variant else t["fender hatch grille exhaust track hull"])
    m.KIND, m.PATCH = kinds, patches
    t.ao = 0.45 + 0.55 * baked
