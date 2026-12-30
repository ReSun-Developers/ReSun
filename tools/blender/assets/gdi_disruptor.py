"""GDI Disruptor (sonic tank): 2.8 m long and 1.5 m wide. Front is +Y.

Shapes after Westwood's press renders: a tall, blunt nose between the tracks, undercut below two far-apart blocks with six lamps each, a sunk
grille between them. The driver's cab stands over the lamps on the right (left for who looks at its front) and over the grille, and ends where the
grille ends: a row of windows under a lip, a small window beside it, then an upright wall. The lamps on the left stand before a low deck, as in the voxel
and in both renders. Four boat-shaped
track pods with broad skirts; on a striped platform two heavy posts, thick tubes that run forward to the emitter, and the dish of two lobes
into which it shoots. Sizes after the voxel model (SONIC); the owner's colour lies where it is gold there: on the covers over the tracks.
The platform (variant "turret") sits 0.5 m behind the middle, as TurretOffset=-64 says."""
import math

from kit import prune, solid
from materials_gdi import bare_steel, black_openings, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_disruptor"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_disruptor_art.tres"
SIZE = {"": 1024, "turret": 512}
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.007
SHARP = 24
VARIANTS = ("", "turret")
PARTS = ["track", "skirt", "lid", "core", "flank", "cab", "glass", "block", "panel", "grille", "roller", "steel", "layer", "deck", "exhaust", "bumper",
         "tail", "antenna", "low", "rim", "plate", "post", "tube", "hose", "axle", "arm", "emitter", "clamp", "cap", "dish", "shell", "lip"]

RING = (0, -0.50, 0.735)
# The wave leaves the middle of the dish.
MUZZLE, DISH_Z = 0.06, 0.530
SOCKETS = [("main", "turret", RING, MUZZLE, True, (0, 0, DISH_Z))]
POD_X, POD_Y = 0.600, 0.620
PODS = {"fr": (1, 1), "fl": (-1, 1), "rr": (1, -1), "rl": (-1, -1)}
W = 0.468  # half width of the nose, between the tracks
CAB = -0.190  # the cab ends here: the left edge of the grille
LID = 0.470  # top of the covers over the tracks
# Track seen from the side: half length at the ground and at the widest place.
FOOT, WIDEST = 0.355, 0.560
SKIRT = ((0.052, 0.365), (0.395, 0.552))  # height and half length of its lower and upper edge


def pod(b, name):
    side, along = PODS[name]
    x = POD_X
    b.bone = f"pod_{name}"
    with b.at(mirror=side < 0), solid(b):
        put = lambda u, line: [(u, along * (POD_Y + y), z) for y, z in line]  # noqa: E731
        half = [(FOOT, 0.0), (FOOT + 0.035, 0.022), (WIDEST - 0.010, 0.290), (WIDEST, 0.345), (WIDEST - 0.040, 0.400)]
        tread = half + [(-y, z) for y, z in half[::-1]]
        b.loft([put(u, tread) for u in (x - 0.120, x + 0.095)], "track", floor=True)
        # Broad skirt, widest at the top, that leans in towards the ground.
        rows = []
        for out, d in ((0.080, 0.0), (0.126, 0.0), (0.143, 0.016)):
            (z0, y0), (z1, y1) = SKIRT
            edge = [(-y0 + d, z0 + d), (y0 - d, z0 + d), (y1 - d, z1), (-y1 + d, z1)]
            rows.append([(x + out - 0.040 * (1 - z / z1), along * (POD_Y + y), z) for y, z in edge])
        b.loft(rows, "skirt", floor=False)
        # Cover: level on top, with a broad slope in front and a small one behind; it hangs over the skirt.
        lid = [(-0.606, 0.380), (0.640, 0.342), (0.652, 0.362), (0.578, LID), (-0.562, LID), (-0.606, 0.430)]
        inner = [(-0.590, 0.396), (0.622, 0.360), (0.634, 0.372), (0.568, LID - 0.018), (-0.552, LID - 0.018), (-0.590, 0.424)]
        b.loft([put(x - 0.128, lid), put(x + 0.147, lid), put(x + 0.166, inner)], "lid")
    if along < 0:
        with b.at(mirror=side < 0):
            b.box((x + 0.020, -POD_Y - 0.611, 0.408), (0.125, 0.030, 0.046), "tail", floor=True)


def relabel(b, first, rule):
    """Gives faces made since number `first` another part: rule(middle, normal) returns its name or None."""
    b.bm.faces.ensure_lookup_table()
    b.bm.normal_update()
    for f in b.bm.faces[first:]:
        name = rule(f.calc_center_median(), f.normal)
        if name:
            f[b.part] = b.ids[name]


def body(b):
    from asset_lib import rect, rect_y

    b.bone = "hull"
    for y in (POD_Y, -POD_Y):
        b.box((0, y, 0.250), (1.02, 0.400, 0.180), "core", floor=True)
    b.loft([[(x, y, z) for x, z in ((-0.36, 0.150), (0.36, 0.150), (0.455, 0.260), (0.455, 0.480), (-0.455, 0.480), (-0.455, 0.260))] for y in (-1.300, 1.000)][::-1], "core")

    # Cab: from the right flank to the end of the grille; its roof is high on the right, falls to the left over the small window, and to the back.
    def cross(low_y, top_y, low, right, roof, left):
        mid = (low_y + top_y) / 2
        return [(W, low_y, low), (W, mid, right), (0.415, top_y, roof), (-0.020, top_y, roof), (CAB, mid, left), (CAB, low_y, low)]

    first = len(b.bm.faces)
    with solid(b):
        b.loft([cross(-0.260, -0.020, 0.420, 0.625, 0.675, 0.640), cross(1.020, 1.020, 0.420, 0.745, 0.800, 0.712), cross(1.150, 1.150, 0.420, 0.666, 0.692, 0.650),
                cross(1.350, 1.350, 0.540, 0.592, 0.616, 0.592)], ["cab", "glass", "cab"], floor=True)
    relabel(b, first, lambda c, n: "flank" if abs(n.x) > 0.75 or n.y < -0.5 or n.z < -0.3 else "cab" if c.y > 1.02 and c.x < -0.03 else None)
    # Low deck behind the lamps on the left, with a dark gap between it and the wall of the cab.
    first = len(b.bm.faces)
    with solid(b):
        def deck(y, low, top, d=0.0):
            return [(CAB - 0.036 - d, y, low), (CAB - 0.036 - d, y, top - 0.012), (CAB - 0.048 - d, y, top), (-W + 0.034 + d, y, top), (-W + 0.004 + d, y, top - 0.026), (-W + 0.004 + d, y, low)]

        b.loft([deck(-0.260, 0.420, 0.558, 0.004), deck(-0.246, 0.420, 0.572), deck(0.890, 0.420, 0.606), deck(0.902, 0.420, 0.594, 0.004)], "low", floor=True)
    relabel(b, first, lambda c, n: "core" if n.x > 0.75 else "flank" if n.x < -0.8 or abs(n.y) > 0.5 else None)
    # Lip over the windows with a cheek at its open end, and the small window beside it.
    with solid(b):
        b.loft([[(-0.040, y, z), (0.440, y, z), (0.440, y, z + 0.034), (-0.040, y, z + 0.034)] for y, z in ((0.940, 0.784), (1.045, 0.778))], "lip")
        b.prism([(-0.040, 1.000, 0.690), (-0.008, 1.000, 0.690), (-0.008, 1.120, 0.690), (-0.040, 1.120, 0.690)],
                [(-0.040, 1.000, 0.780), (-0.008, 1.000, 0.780), (-0.008, 1.042, 0.780), (-0.040, 1.042, 0.780)], "lip")
        b.loft([[(x, y, z) for x, y, z in ((-0.180, 1.082, z0), (-0.052, 1.082, z0 + 0.030), (-0.052, 1.190, z1 + 0.022), (-0.180, 1.190, z1))] for z0, z1 in ((0.640, 0.600), (0.728, 0.672))], "panel")
    # Two heavy blocks for the lamps, cut back below; between them a sunk panel with the grille above it, and the roller below.
    front = [(0.900, 0.110), (1.125, 0.110), (1.386, 0.352), (1.397, 0.375), (1.397, 0.570), (1.340, 0.624), (0.900, 0.624)]
    small = [(0.900, 0.126), (1.118, 0.126), (1.368, 0.358), (1.378, 0.380), (1.378, 0.562), (1.331, 0.606), (0.900, 0.606)]
    with solid(b):
        for s in (-1, 1):
            b.loft([[(s * x, y, z) for y, z in o] for x, o in ((0.186, front), (W - 0.018, front), (W + 0.002, small))], "block")
            b.box((0.330 * s, 1.262, 0.215), (0.050, 0.090, 0.055), "steel", floor=True, taper=0.012)
        middle = [(0.950, 0.124), (1.105, 0.124), (1.240, 0.262), (1.240, 0.372), (1.334, 0.376), (1.334, 0.400), (1.320, 0.404), (1.320, 0.588), (1.345, 0.592), (1.345, 0.614), (0.950, 0.614)]
    first = len(b.bm.faces)
    b.loft([[(x, y, z) for y, z in middle] for x in (-0.190, 0.190)], "panel", floor=False, cap=False)
    relabel(b, first, lambda c, n: "grille" if c.y > 1.2 and (0.41 < c.z < 0.59 and c.y < 1.33 or 0.262 < c.z < 0.374) else None)
    b.tube([(-0.300, 1.065, 0.104), (0.300, 1.065, 0.104)], 0.052, 10, "roller", cap=True)
    # Roof: a flat hatch and two antennas.
    b.lathe((0.180, 0.420, 0.700), [(0.118, 0.0, "cab"), (0.118, 0.052, "cab"), (0.100, 0.064, "cab"), (0, 0.064, "cab")], 14)
    for x, y, top in ((0.330, 0.800, 1.340), (0.330, 0.690, 1.120)):
        b.tube([(x, y, 0.740), (x, y, 0.830), (x, y - 0.030, top)], [0.024, 0.015, 0.008], 5, "antenna", cap=True)

    # Stepped layers below the platform.
    y = RING[1]
    b.loft([rect(0, y, 0.470, 0.440, 0.410, 0.13), rect(0, y, 0.595, 0.440, 0.410, 0.13)], "core", floor=False)
    b.loft([rect(0, y, 0.560, 0.466, 0.372, 0.12), rect(0, y, 0.632, 0.466, 0.372, 0.12), rect(0, y, 0.655, 0.442, 0.348, 0.12)], "layer")
    b.lathe((0, y, 0), [(0.360, 0.640, "core"), (0.360, 0.745, "core")], 16)
    # Engine deck behind, a row of exhaust blocks, bumper; a pipe on either side.
    b.loft([rect(0, -1.045, 0.450, 0.440, 0.262, 0.03), rect(0, -1.045, 0.575, 0.430, 0.252, 0.03), rect(0, -1.045, 0.624, 0.385, 0.207, 0.03)], "deck", floor=False)
    with solid(b):
        for k in range(4):
            x = 0.178 * (k - 1.5)
            b.loft([[(x + u, y, z) for y, z in ((-1.270, 0.360), (-1.392, 0.360), (-1.392, 0.420), (-1.330, 0.530), (-1.270, 0.545))] for u in (-0.058, 0.058)], "exhaust")
        b.loft([rect_y(0, y, 0.315, 0.430, h, 0.014) for y, h in ((-1.400, 0.036), (-1.386, 0.046), (-1.290, 0.046))], "bumper")
    for s in (-1, 1):
        b.tube([(0.468 * s, -0.120, 0.535), (0.468 * s, -0.980, 0.535), (0.440 * s, -1.060, 0.535)], 0.036, 8, "steel", cap=True)
    for name in PODS:
        pod(b, name)


def dish(b):
    """Two lobes on one arc, bulging in front and closed behind."""
    wide, bow, half = 0.560, 0.150, 0.126
    with solid(b):
        for middle in (0.121, -0.121):
            rings = []
            for u, h in ((-1.0, 0.030), (-0.965, 0.078), (-0.88, 0.108), (-0.60, half), (-0.2, half + 0.004), (0.2, half + 0.004), (0.60, half), (0.88, 0.108), (0.965, 0.078), (1.0, 0.030)):
                x, y, a = wide * u, bow * u * u, math.atan(2 * bow * u / wide)
                e = min(1.0, (1 - abs(u)) / 0.25)  # thin at the ends
                back, deep = -0.030 - 0.045 * e, 0.026 + 0.022 * e
                rings.append([(x - d * math.sin(a), y + d * math.cos(a), middle + k * h) for d, k in ((back, -0.55), (0.012, -1.0), (0.026, -0.90), (deep, 0.0), (0.026, 0.90), (0.012, 1.0), (back, 0.55))])
            b.loft(rings, "shell")
    b.bm.faces.ensure_lookup_table()
    b.bm.normal_update()


def turret(b):
    """Origin on the ring."""
    from asset_lib import rect_y

    b.lathe((0, 0, 0), [(0.400, -0.022, "rim"), (0.462, 0.002, "rim"), (0.482, 0.022, "rim"), (0.482, 0.050, "rim"), (0.455, 0.070, "rim"), (0.420, 0.070, "plate"), (0, 0.070, "plate")], 24)
    with solid(b):
        for s in (-1, 1):
            # Heavy post with a slanted back, a collar in front of it, the thick tube and the hose to the emitter.
            post = [(-0.330, 0.060), (-0.030, 0.060), (-0.030, 0.250), (-0.075, 0.300), (-0.190, 0.300), (-0.330, 0.170)]
            cut = [(-0.314, 0.060), (-0.046, 0.060), (-0.046, 0.243), (-0.082, 0.284), (-0.183, 0.284), (-0.314, 0.163)]
            b.loft([[(s * x, y, z) for y, z in o] for x, o in ((0.206, cut), (0.222, post), (0.362, post), (0.378, cut))], "post")
            b.tube([(0.292 * s, -0.050, 0.190), (0.292 * s, 0.000, 0.190)], 0.078, 10, "axle", cap=True)
            b.tube([(0.292 * s, -0.020, 0.205), (0.262 * s, 0.075, 0.205), (0.070 * s, 0.205, 0.215)], 0.046, 8, "tube")
            b.tube([(0.292 * s, -0.020, 0.128), (0.250 * s, 0.090, 0.112), (0.150 * s, 0.185, 0.115), (0.050 * s, 0.235, 0.165)], 0.034, 7, "hose")
            # Pin and lever that carry the dish.
            b.tube([(0.378 * s, -0.130, 0.235), (0.408 * s, -0.130, 0.235)], 0.045, 8, "axle", cap=True)
            b.tube([(0.080 * s, -0.115, 0.330), (0.300 * s, -0.115, 0.330)], 0.026, 7, "axle")
            b.loft([rect_y(0.300 * s, y, z, 0.034, 0.050, 0.012) for y, z in ((-0.160, 0.330), (-0.075, 0.345))], "post")
            # Striped arms: two legs that meet at the rim of the platform.
            for y in (0.150, 0.325):
                b.beam((0.200 * s, 0.245, 0.055), (0.200 * s, y, 0.250), 0.034, 0.046, "arm")
            b.tube([(0.215 * s, 0.322, 0.247), (0.060 * s, 0.322, 0.247)], 0.017, 6, "axle", cap=True)
        b.loft([rect_y(0, -0.330, 0.180, 0.110, 0.095, 0.02), rect_y(0, -0.290, 0.190, 0.130, 0.130, 0.02), rect_y(0, -0.060, 0.215, 0.110, 0.155, 0.02), rect_y(0, -0.045, 0.215, 0.095, 0.140, 0.02)], "post")
        b.beam((0, -0.215, 0.330), (0, -0.180, 0.580), 0.170, 0.080, "post")
    # Emitter: lies on its arms and points back and up into the dish.
    with b.at(loc=(0, 0.285, 0.232), rot=(-27, 0, 0)):
        with b.at(rot=(90, 0, 0)):
            b.lathe((0, 0, 0), [(0, -0.176, "cap"), (0.054, -0.166, "cap"), (0.062, -0.140, "emitter"), (0.088, -0.128, "emitter"), (0.088, -0.066, "emitter"), (0.074, -0.056, "emitter"),
                                (0.074, 0.084, "emitter"), (0.058, 0.100, "emitter"), (0.052, 0.172, "cap"), (0.050, 0.205, "cap"), (0.030, 0.226, "cap"), (0, 0.230, "cap")], 14)
        for a in (30, 150, 270):
            c, k = math.cos(math.radians(a)), math.sin(math.radians(a))
            b.beam((0.088 * c, 0.105, 0.088 * k), (0.088 * c, -0.090, 0.088 * k), 0.030, 0.030, "clamp")
    with b.at(loc=(0, -0.085, DISH_Z), rot=(8, 0, 0)):
        first = len(b.bm.faces)
        dish(b)
        relabel(b, first, lambda c, n: "dish" if n.y > 0.35 else None)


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
        prune(b, turns=24, ups=(4, 14, 30, 60))
    # Warped faces are cut before the exporter sees them.
    b.bm.normal_update()
    quads = [f for f in b.bm.faces if len(f.verts) == 4 and sum(abs((f.verts[i].co - f.verts[0].co).dot(f.normal)) for i in (2, 3)) > 0.0005]
    bmesh.ops.triangulate(b.bm, faces=quads, quad_method="BEAUTY")
    b.bm.normal_update()
    # Every hard edge is a border in the texture too; else one row of texels there belongs to both faces and draws a line.
    for e in b.bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(SHARP):
            e.seam = True


# The hull turns around the platform's ring, so the platform, which plays no clips, keeps its place on it.
JOINTS = {"hull": (None, RING)}
for _n, (_s, _a) in PODS.items():
    JOINTS[f"pod_{_n}"] = (None, (POD_X * _s, POD_Y * _a, 0.15))


def idle(t):
    hum = math.sin(math.tau * 6 * t)
    return {"hull": ((0, 0, 0.0015 * hum), (0, 0.12 * math.sin(math.tau * 5 * t), 0))}


def move(t):
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.003 * math.sin(a)), (0.35 * math.sin(a + 0.6), 0.15 * math.sin(a), 0))}
    for i, (n, (_, along)) in enumerate(PODS.items()):
        # The pods follow the ground one after the other; no pod sinks into it.
        rock = 1.0 * math.sin(a + (0 if along > 0 else -1.8) + 1.2 * (i % 2))
        pose[f"pod_{n}"] = ((0, 0, 0.36 * math.sin(math.radians(abs(rock)))), (rock, 0, 0))
    return pose


def fire(t):
    shake = (1 - t) * min(1, t * 6)
    return {"hull": ((0, 0, 0), (0.45 * shake * math.sin(math.tau * 9 * t) + 0.5 * shake, 0.15 * shake * math.cos(math.tau * 8 * t), 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.7, move), "fire": (0.8, fire)}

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
    # The hull stays an olive mustard like the Titan's, below the owner's parts; signs and vents on it keep their tone.
    m.darken(t, ours, 8 * step(0.16, 0.34, t.col[ours].max(1)))
    m.retint(t, ours, 0, 0.84)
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
TONES = {"": (("lid low", "top", -8, 1.04), ("lid low", "side", -2, 1.06), ("cab", "all", -9, 1.12), ("lip", "all", -2, 1.10), ("deck", "all", -2, 1.12), ("flank", "all", -16, 1.12), ("block panel", "all", -7, 1.10), ("exhaust", "all", 0, 1.05),
              ("skirt", "all", -7, 1.10)),
         "turret": (("post", "all", 1, 1.05),)}


def paint_body(t):
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, ay = np.abs(x), np.abs(y)
    local, steep = ay - POD_Y, np.abs(n[:, 0]) > 0.7

    # Covers of the tracks in the owner's colour: a flap in front, a vent behind.
    s = t["lid"]
    m.coat(t, s, "team")
    f = s & (n[:, 2] > 0.9) & (y > 0)
    m.seam(t, f, y[f] - 0.350, "flap")
    m.hatch(t, f, ax[f], y[f], (0.520, 0.690, 0.560, 0.860), 5, 0.03, seams="flap")
    f = s & (n[:, 2] > 0.9) & (y < 0)
    m.seam(t, f, y[f] + 0.360, "flap")
    m.vent(t, f, ax[f], y[f], (0.525, 0.690, -1.020, -0.780), 0.030, 0.026)

    # Skirts, duller and darker: the slot low down that turns up along both ends, two seams, and an access flap.
    s = t["skirt"]
    m.coat(t, s, "gdi_main", 2)
    f = s & steep
    u, v = local[f], z[f]
    end = np.interp(v, (0.052, 0.395), (0.365, 0.552)) - 0.075 - np.abs(u)
    slot = np.maximum(step(0.011, 0.007, np.abs(v - 0.118)) * (end > -0.009), step(0.011, 0.007, np.abs(end)) * (v > 0.115) * (v < 0.330))
    m.darken(t, f, 40 * slot)
    t.h[f] -= 0.008 * slot
    m.seam(t, f, np.where(v > 0.130, u - 0.150, 9), "flap")
    m.hatch(t, f, u, v, (-0.200, 0.020, 0.190, 0.320), 4, 0.02, seams="flap")

    # Nose: roof of three plates with the round hatch, hood with a bolted flap, worn flanks with emblem and number.
    s = t["cab"]
    m.coat(t, s, "gdi_light", 2)
    f = s & (n[:, 2] > 0.7) & (y < 1.02)
    m.plates(t, f, x[f], y[f], [(-0.020, 9, -9, 0.150, "gdi_main", 9), (-0.020, 9, 0.150, 0.640, "gdi_light", 2), (-0.020, 9, 0.640, 9, "gdi_light", 6), (-9, -0.020, -9, 0.480, "gdi_main", 4),
                                (-9, -0.020, 0.480, 9, "gdi_light", 0)], "vehicle")
    r = np.hypot(x[f] - 0.180, y[f] - 0.420)
    m.darken(t, f, 12 * step(0.150, 0.118, r))
    m.seam(t, f, np.where(r < 0.090, y[f] - 0.395, 9), "flap")
    m.vent(t, f, x[f], y[f], (0.060, 0.260, 0.740, 0.880), 0.026, 0.022)
    # Low deck in the owner's colour, as in the voxel: number and vent.
    m.coat(t, t["low"], "team")
    f = t["low"] & (n[:, 2] > 0.8)
    m.seam(t, f, y[f] - 0.500, "flap")
    m.vent(t, f, x[f], y[f], (-0.415, -0.265, 0.610, 0.800), 0.028, 0.024)
    letters(t, f, "R8", x[f] + 0.338, y[f] - 0.265, 0.150, plate=False)
    m.coat(t, t["lip"], "gdi_light", 2)
    f = s & (y > 1.155) & (n[:, 2] > 0.5)
    m.darken(t, f, 7)  # the hood stays below the covers in the owner's colour
    m.seam(t, f, x[f] + 0.022, "vehicle")
    m.hatch(t, f, x[f], y[f], (0.030, 0.300, 1.185, 1.300), 4, 0.02, seams="flap")
    du, dv = np.abs(np.abs(x[f] - 0.165) - 0.115), np.abs(np.abs(y[f] - 1.2425) - 0.042)
    m.darken(t, f, 22 * step(0.011, 0.008, np.hypot(du, dv)))
    s = t["flank"]
    m.coat(t, s, "gdi_main", 7)
    f = s & steep & (x > CAB - 0.01) & (x < 0)  # wall of the cab over the low deck
    m.vent(t, f, y[f], z[f], (0.640, 0.820, 0.636, 0.690), 0.022, 0.018)
    m.seam(t, f, y[f] - 0.480, "flap")
    f = s & steep & (y > -0.03) & (ax > 0.40)
    # The left side is low: signs and openings sit lower and are smaller there.
    left = x[f] < 0
    u, v = y[f], z[f] + 0.034 * left
    m.plates(t, f, u, v, [(-9, 0.335, -9, 9, "gdi_main", 4), (0.335, 0.605, -9, 9, "gdi_main", 9), (0.605, 9, -9, 9, "gdi_main", 6)], "flap")
    m.hole(t, f, u, v, (0.200, 0.290, 0.525, 0.575), frame=0, deep=0.010)
    m.vent(t, f, u, v, (0.020, 0.130, 0.500, 0.580), 0.020, 0.016)
    side = np.sign(x[f])
    for one, size, high in ((~left, 0.180, 0.120), (left, 0.090, 0.076)):
        g = f.copy()
        g[f] = one
        emblem(t, g, ((u - 0.745) * side)[one], (v - np.where(left, 0.557, 0.590))[one], size)
        letters(t, g, "R8", ((u - np.where(left, 0.530, 0.465)) * side)[one], (v - np.where(left, 0.557, 0.570))[one], high)
    # Dark raked panes in a painted frame, below the lip; the small window is a slot in its hood.
    s = t["glass"]
    m.coat(t, s, "gdi_main", 2)
    f = s & (x > -0.030) & (x < 0.415)
    pane = step(0.030, 0.034, np.abs((x[f] - 0.203) / 0.084 - np.rint((x[f] - 0.203) / 0.084)) * -0.084 + 0.072) * (n[f, 1] > 0.3)
    m.coat(t, f, "glass")
    streak = noise(p[f] @ np.array([[1, 0, 0], [0.5, 0, 0], [0, 0, 0]], np.float32), 24, 3, 51)
    t.col[f] = mix(rgb(14, 20, 25), rgb(70, 84, 92), step(0.56, 0.78, streak))
    m.darken(t, f, 45 * (1 - pane))
    t.rough[f] = 0.30  # smoother panes would mirror the grey sky
    s = t["panel"]
    m.coat(t, s, "gdi_main", 7)
    f = s & (y > 1.07) & (x < -0.03) & (z > 0.62) & (n[:, 2] > 0.4)
    m.hole(t, f, x[f], y[f], (-0.164, -0.068, 1.104, 1.166), "glass", 0, 0.01, deep=0.004)

    # Lamp blocks: two rows of three in a sunk dark box, the outer lower one amber; a seam and the hook below.
    s = t["block"]
    m.coat(t, s, "gdi_light", 5)
    f = s & (n[:, 1] > 0.8) & (z > 0.37)
    u, v = ax[f] - 0.327, z[f] - 0.474
    m.hole(t, f, u, v, (-0.108, 0.108, -0.068, 0.068), "gap", 0.012, 0.014, deep=0.012)
    for i in range(3):
        for k in (0, 1):
            lens(t, f, u - 0.068 * (i - 1), v - 0.058 * (k - 0.5), (0.028, 0.023), *(AMBER if (i, k) == (2, 0) else WARM))
    f = s & (n[:, 2] < -0.3)
    m.coat(t, f, "gdi_main", 6)
    m.seam(t, f, z[f] - 0.290, "flap")
    f = s & (n[:, 2] > 0.6)
    m.seam(t, f, y[f] - 1.200, "flap")
    s = t["panel"] & (ax < 0.195) & (z < 0.46)
    m.coat(t, s, "gdi_main", 10)
    f = s & (n[:, 2] < -0.3) & (y > 1.10)
    letters(t, f, "R8", -x[f], z[f] - 0.195, 0.075, plate=False)
    m.coat(t, s & (n[:, 2] > 0.6) & (y > 1.20), "gap")
    s = t["grille"]
    m.coat(t, s, "gap")
    mesh = np.maximum(line(x[s], 0.036, 0.009), line(z[s], 0.032, 0.008)) * (z[s] > 0.39)
    m.darken(t, s, -15 * mesh)
    t.h[s] += 0.008 * mesh
    m.coat(t, t["core"], "machinery", -4)
    m.coat(t, t["roller"], "machinery", 4)
    m.coat(t, t["steel"], "steel", -14)
    m.coat(t, t["antenna"], "gap", -4)

    # Behind: layers below the platform, engine deck with its grille, exhaust blocks, bumper.
    s = t["layer"]
    m.coat(t, s, "gdi_brown", 2)
    f = s & (n[:, 2] < 0.3) & (z > 0.575)
    m.darken(t, f, 16 * step(0.20, 0.24, np.abs((np.where(np.abs(n[f, 0]) > 0.7, y[f], x[f]) / 0.155) % 1 - 0.5) - 0.05))
    s = t["deck"]
    m.coat(t, s, "gdi_main", 6)
    f = s & (n[:, 2] > 0.8)
    m.vent(t, f, ax[f], y[f], (0.050, 0.330, -1.180, -1.010), 0.034, 0.028)
    m.seam(t, f, ax[f] - 0.0, "flap")
    m.seam(t, f, y[f] + 0.955, "flap")
    s = t["exhaust"]
    m.coat(t, s, "gdi_light", 5)
    f = s & (n[:, 1] < -0.3) & (z > 0.40)
    v = np.abs((ax[f] / 0.178) % 1 - 0.5) * 0.178
    m.darken(t, f, 42 * step(0.040, 0.036, v) * step(0.500, 0.494, z[f]) * step(0.424, 0.430, z[f]))
    m.coat(t, t["bumper"], "steel", -10)
    s = t["tail"]
    m.coat(t, s, "machinery")
    f = s & (n[:, 1] < -0.7)
    lens(t, f, ax[f] - POD_X - 0.020, z[f] - 0.408, (0.050, 0.015), *RED)

    # Tracks: wide links with one worn cleat each.
    s = t["track"]
    m.coat(t, s, "machinery", -3)
    over = np.abs(local) - FOOT
    way = np.where(over > 0, FOOT + np.hypot(over, z), np.abs(local))
    belt = np.abs(n[s, 0]) < 0.6
    cleat = step(0.10, 0.17, np.abs((way[s] / 0.078) % 1 - 0.5))
    m.darken(t, s, np.where(belt, 9 - 24 * cleat, 12))
    t.h[s] += 0.014 * cleat * belt
    t.metal[s] = 0.5 * cleat * belt


def paint_turret(t):
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    # Striped rim round a steel plate, striped arms.
    s = t["rim"]
    m.coat(t, s, "machinery")
    r = np.hypot(x[s], y[s])
    hazard(t, s, np.arctan2(y[s], x[s]) * 0.470 + 0.8 * (z[s] - 0.03), step(0.425, 0.432, r) * (z[s] > -0.012), math.tau * 0.470 / 26, 11.0)
    s = t["plate"]
    m.coat(t, s, "steel_dark", -6)
    r = np.hypot(x[s], y[s])
    m.seam(t, s, r - 0.345, "flap")
    bolts = np.hypot(r - 0.384, ((np.degrees(np.arctan2(y[s], x[s])) + 15) % 30 - 15) / 57.3 * 0.384)
    m.darken(t, s, 22 * step(0.013, 0.009, bolts))
    s = t["arm"]
    m.coat(t, s, "machinery")
    hazard(t, s, y[s] + 0.9 * z[s], np.ones(s.sum(), np.float32), 0.105, 9.0)
    # Posts in the dull paint of the hull; axles, collars and tubes steel, hoses with their folds.
    s = t["post"]
    m.coat(t, s, "gdi_olive", 4)
    f = s & (np.abs(n[:, 0]) > 0.7) & (ax > 0.33)
    m.seam(t, f, y[f] + 0.225, "flap")
    f = s & (n[:, 1] < -0.6) & (ax < 0.11)
    m.vent(t, f, x[f], z[f], (-0.075, 0.075, 0.125, 0.230), 0.022, 0.018)
    m.coat(t, t["axle"], "steel", -6)
    m.coat(t, t["tube"], "steel", -20)
    s = t["hose"]
    m.coat(t, s, "machinery", 2)
    fold = step(0.12, 0.30, np.abs(((ax[s] + y[s]) / 0.032) % 1 - 0.5))
    m.darken(t, s, 10 - 18 * fold)
    t.h[s] += 0.008 * fold
    # Emitter: light steel with rings, dark clamps, red ends.
    s = t["emitter"]
    m.coat(t, s, "steel", 4)
    c, k = math.cos(math.radians(27)), math.sin(math.radians(27))
    along = (y - 0.285) * c - (z - 0.232) * k
    m.darken(t, s, 26 * line(along[s], 0.040, 0.012))
    m.coat(t, t["clamp"], "machinery", 4)
    s = t["cap"]
    m.coat(t, s, "gdi_red")
    t.col[s] = rgb(150, 34, 26)
    m.darken(t, s, 14 * step(0.48, 0.64, noise(p[s], 24, 3, 71)))
    # Dish: a glowing face, white in the middle, blue with mauve clouds outside, thin joints; pale metal behind.
    s = t["shell"]
    m.coat(t, s, "steel", -12)
    f = s & (n[:, 1] < -0.6)
    m.darken(t, f, 14 * np.maximum.reduce([line(x[f] - v, 9, 0.012) for v in (-0.30, 0.0, 0.30)]))
    s = t["dish"]
    m.coat(t, s, "steel", 6)
    q = p[s]
    up = (z[s] - DISH_Z) - 0.14 * (y[s] + 0.085)
    lobe = np.abs(np.abs(up) - 0.115) / 0.125
    cloud = noise(q, (26, 26, 9), 4, 81)
    mid = np.exp(-((x[s] / 0.24) ** 2) - (up / 0.26) ** 2)
    c = mix(rgb(98, 142, 188), rgb(158, 206, 232), step(0.28, 0.66, cloud))
    c = mix(c, rgb(116, 118, 150), 0.55 * step(0.50, 0.72, noise(q, (16, 16, 7), 4, 82)) * (1 - 0.7 * mid))
    c = mix(c, rgb(214, 232, 244), 0.70 * mid * step(0.30, 0.55, cloud))
    edge = (1 - 0.55 * step(0.62, 1.0, lobe)) * (1 - 0.6 * step(0.47, 0.54, ax[s]))  # each lobe is round
    t.col[s] = c * edge[:, None]
    g = mix(rgb(32, 62, 98), rgb(58, 100, 136), step(0.28, 0.66, cloud)) + rgb(84, 98, 106) * (mid * (0.45 + 0.55 * step(0.30, 0.60, cloud)))[:, None]
    t.glow[s] = g * edge[:, None] ** 2
    m.darken(t, s, 22 * np.maximum.reduce([line(x[s] - v, 9, 0.008) for v in (-0.27, 0.27)]))
    t.rough[s], t.metal[s] = 0.28, 0


def soiled(t):
    """Earth: thick on the tracks and the feet of the skirts, a little on nose and covers."""
    import numpy as np
    from paint_lib import noise, step

    sel = t["track skirt lid block panel roller core flank bumper"]
    run, skirt, cover, mid = t["track"][sel], t["skirt"][sel], t["lid"][sel], t["block panel roller core flank bumper"][sel]
    p = t.p[sel]
    x, y, z = p.T
    share = np.where(run, 0.22, 0.0)
    share = np.where(skirt, np.interp(z, (0.06, 0.13, 0.21, 0.30), (0.62, 0.40, 0.10, 0.0)), share)
    share = np.where(cover, 0.22 * step(0.45, 0.36, z) * step(0.95, 1.20, np.abs(y)), share)
    share = np.where(mid, np.interp(z, (0.10, 0.22, 0.36, 0.45), (0.60, 0.34, 0.06, 0.0)), share)
    closed = run * step(0.05, 0.0, z + 0.05 * (noise(p, 16, 3, 81) - 0.5)) * 0.4
    side = np.sign(x)
    groups = [part & (side == k) & (np.sign(y) == a) for part in (run, skirt, cover) for k in (1, -1) for a in (1, -1)] + [mid]
    caked_mud(t, sel, share, 80, groups, closed, 0.26)


def worn_body(t):
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    for i, (part, low, k) in enumerate((("lid low", 0.5 + 0 * z, 0.9), ("skirt", step(0.36, 0.10, z), 1.0), ("cab deck", 0.6 + 0 * z, 1.0), ("flank block panel exhaust layer", step(0.70, 0.40, z), 1.0))):
        hull_wear(t, t[part], 200 + 30 * i, np.clip(low[t[part]], 0, 1), 0.6 * k)
    nicks(t, t["lip"] & (y > 1.0), 66, 0.35)  # a few chips along its front edge, or it reads as a rag
    steep = np.abs(t.n[:, 2]) < 0.30
    top = np.where(x > 0, np.interp(y, (-0.02, 1.02), (0.625, 0.745)), np.where(x > CAB - 0.01, np.interp(y, (-0.02, 1.02), (0.640, 0.712)), 0.585))
    for i, (part, under, k, long) in enumerate((("skirt", 0.385 - z, 0.55, 0.17), ("flank", top - z, 0.75, 0.20), ("deck layer exhaust", 0.60 - z, 0.5, 0.12))):
        s = t[part] & steep
        rain_runs(t, s, np.maximum(under[s], 0), k, 340 + 4 * i, long)
    for i, (part, streak, dark) in enumerate((("steel", 0.7, 0.5), ("bumper", 0.5, 0.5))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


def worn_turret(t):
    import numpy as np

    x, y, z = t.p.T
    s = t["post"]
    hull_wear(t, s, 200, 0.6 + 0 * z[s], 0.7)
    s = s & (np.abs(t.n[:, 2]) < 0.30)
    rain_runs(t, s, np.maximum(0.30 - z[s], 0), 0.6, 340, 0.14)
    for i, (part, down, streak, dark) in enumerate((("plate", y, 0.4, 0.7), ("axle tube emitter", None, 0.5, 0.5), ("shell", None, 0.5, 0.4))):
        bare_steel(t, t[part], 360 + 15 * i, None if down is None else down[t[part]], streak, dark)


def paint(t, variant):
    if variant:
        dress(t, paint_turret, "post", "rim plate axle tube emitter shell cap arm clamp hose", TONES[variant], worn_turret)
    else:
        dress(t, paint_body, "lip lid low skirt cab flank block panel layer deck exhaust", "steel bumper track grille core tail roller", TONES[variant], worn_body, soiled, calm_part="lip")
