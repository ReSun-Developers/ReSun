"""GDI Hover MLRS, 2.4 m long and 1.25 m wide. Front is +Y.

Shapes after Westwood's press renders: two long pontoons with raked, open intakes and a raised second intake halfway, whose lower edge is lifted
in the middle and striped there; slanted thrusters below it, ribbed skirts under nose and tail; a flat deck with a blunt lip set back between
them, the cockpit right of its middle; two flat boxes of eight rockets on heavy brackets. Sizes after the voxel model (HVR); as there the
pontoons are the owner's, here their upper faces. The launcher (variant "turret") sits 0.5 m behind the middle, as TurretOffset=-64 says."""
import math

from kit import prune, solid
from materials_gdi import bare_steel, black_openings, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_hover_mlrs"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_hover_mlrs_art.tres"
SIZE = {"": 1024, "turret": 512}
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.007
SHARP = 24
VARIANTS = ("", "turret")
PARTS = ["pontoon", "raised", "rim", "mouth", "leg", "nozzle", "skirt", "pad", "hook", "tail", "deck", "core", "lamp", "cockpit", "pane", "ring", "engine", "pipe",
         "table", "bracket", "arm", "axle", "cradle", "box", "face", "warhead", "knob", "antenna"]

RING = (0, -0.50, 0.545)
MUZZLE = 0.42
SOCKETS = [("main", "turret", RING, MUZZLE, True, (-0.3, 0, 0.4))]
IN, OUT = 0.315, 0.630
RAKE = 0.42
# Pontoon from tail to nose: y, lower and upper edge.
STATIONS = [(-1.165, 0.385, 0.500), (-1.010, 0.262, 0.532), (-0.620, 0.225, 0.555), (-0.470, 0.312, 0.560), (0.360, 0.300, 0.548), (0.560, 0.215, 0.538), (1.190, 0.195, 0.500)]
BOX = (0.300, -0.030, 0.375)  # middle of a rocket box
LEAN = 5


def beam(b, sections, part, rake, inset, depth, cut):
    """Box beam along +Y through (y, x0, x1, low, high) with cut upper corners and an open, raked mouth in front."""
    def ring(y, x0, x1, lo, hi, c, k):
        pts = [(x1 - 0.5 * c, lo), (x0, lo), (x0, hi - 0.6 * c), (x0 + 0.6 * c, hi), (x1 - c, hi), (x1, hi - c), (x1, lo + 0.5 * c)]
        return [(x, y - k * (hi - z), z) for x, z in pts]

    y, x0, x1, lo, hi = sections[-1]
    rings = [ring(*s, cut, 0) for s in sections[:-1]] + [ring(*sections[-1], cut, rake)]
    i = inset
    inner = (x0 + i, x1 - i, lo + i, hi - i)
    rings += [ring(y - rake * i - 0.004, *inner, cut * 0.6, rake), ring(y - rake * i - depth, *inner, cut * 0.6, rake)]
    b.loft(rings, [part] * (len(sections) - 1) + ["rim", "mouth"], top="mouth")


def pontoon(b):
    middle = (IN + OUT) / 2
    beam(b, [(y, IN + 0.012 * (k == 0), OUT - 0.030 * (k == 0), lo, hi) for k, (y, lo, hi) in enumerate(STATIONS)], "pontoon", RAKE, 0.034, 0.26, 0.036)
    beam(b, [(-1.090, IN + 0.040, OUT - 0.045, 0.490, 0.528), (-0.760, IN + 0.026, OUT - 0.026, 0.520, 0.612), (0.210, IN + 0.016, OUT - 0.014, 0.510, 0.652)], "raised", 0.55, 0.026, 0.15, 0.034)
    with solid(b):
        # Slanted thrusters below the lifted middle, with their nozzles.
        x = middle + 0.050
        for y in (0.190, -0.050, -0.290):
            b.loft([[(x + u, y + v + d, z) for u, v in ((-0.046, -0.044), (0.046, -0.044), (0.046, 0.044), (-0.046, 0.044))] for z, d in ((0.345, 0.035), (0.190, -0.072), (0.168, -0.084))], ["leg", "nozzle"], floor=False, top="nozzle")
        # Broad skirts of rubber under nose and tail; they sit on their cushion of light.
        for y0, y1, z in ((-0.985, -0.640, 0.262), (0.585, 0.985, 0.225)):
            foot = lambda g, h: [(IN + 0.040 + g, y0 + g, h), (OUT - 0.040 - g, y0 + g, h), (OUT - 0.040 - g, y1 - g, h), (IN + 0.040 + g, y1 - g, h)]  # noqa: E731
            b.loft([foot(0.0, z), foot(-0.006, 0.170), foot(0.030, 0.140), foot(0.050, 0.140)], ["skirt", "skirt", "pad"], floor=False, top="pad")
    b.box((middle - 0.02, 1.030, 0.180), (0.055, 0.080, 0.060), "hook", floor=True, taper=0.012)
    b.box((middle + 0.030, -1.166, 0.443), (0.120, 0.024, 0.046), "tail", floor=True)


def body(b):
    from asset_lib import rect, rect_y

    b.bone = "hull"
    pontoon(b)
    with b.at(mirror=True):
        pontoon(b)
    w = IN + 0.01
    # Deck between the pontoons: a thin, blunt lip that hangs over a dark hull.
    b.loft([rect_y(0, -1.015, 0.405, w, 0.070), rect_y(0, 0.420, 0.400, w, 0.082), rect_y(0, 0.925, 0.382, w, 0.050), rect_y(0, 0.965, 0.378, w, 0.030)], "deck")
    b.loft([rect_y(0, -0.930, 0.300, w, 0.045), rect_y(0, 0.700, 0.300, w, 0.050), rect_y(0, 0.860, 0.330, w, 0.025)], "core")
    for s in (-1, 1):
        b.loft([rect_y(0.248 * s, y, 0.402, h, v, 0.010) for y, h, v in ((0.870, 0.050, 0.030), (0.985, 0.054, 0.044), (0.995, 0.046, 0.036))], "lamp")

    # Cockpit right of the middle: a steep pane in front, a flatter one above it, the hood falls back to the ring.
    c = 0.100

    def cross(y, low, half, high, top):
        return [(c + half, y, low), (c - half, y, low), (c - half + 0.004, y, low + 0.45 * (high - low)), (c - top, y, high), (c + top, y, high), (c + half - 0.004, y, low + 0.45 * (high - low))]

    first = len(b.bm.faces)
    with solid(b):
        b.loft([cross(-0.110, 0.450, 0.160, 0.500, 0.120), cross(0.170, 0.450, 0.200, 0.675, 0.110), cross(0.330, 0.450, 0.204, 0.692, 0.112), cross(0.560, 0.440, 0.204, 0.590, 0.150),
                cross(0.760, 0.400, 0.200, 0.440, 0.180)], "cockpit")
    b.bm.faces.ensure_lookup_table()
    b.bm.normal_update()
    for f in b.bm.faces[first:]:
        if f.normal.z > 0.5 and f.calc_center_median().y > 0.33:
            f[b.part] = b.ids["pane"]
    # Steel ring; behind it the engine cover, the pipe with its clamps along the tail edge and two exhausts below.
    b.lathe((RING[0], RING[1], 0), [(0.296, 0.470, "ring"), (0.296, 0.508, "ring"), (0.272, 0.522, "ring"), (0, 0.522, "ring")], 18)
    with solid(b):
        b.loft([rect(0, -0.900, 0.440, 0.255, 0.082, 0.02), rect(0, -0.900, 0.512, 0.250, 0.078, 0.02), rect(0, -0.900, 0.532, 0.225, 0.055, 0.02)], "engine", floor=False)
        for s in (-1, 1):
            b.box((0.190 * s, -1.030, 0.420), (0.045, 0.070, 0.085), "hook", floor=True)
            with b.at(loc=(0.155 * s, -0.990, 0.350), rot=(90, 0, 0)):
                b.lathe((0, 0, 0), [(0.064, 0, "pipe"), (0.070, 0.115, "pipe"), (0.054, 0.120, "nozzle"), (0.046, 0.060, "nozzle"), (0, 0.060, "nozzle")], 10)
    b.tube([(-0.325, -1.040, 0.478), (0.325, -1.040, 0.478)], 0.024, 7, "pipe")
    b.tube([(-0.240, -0.180, 0.462), (-0.240, 0.420, 0.452), (-0.150, 0.520, 0.440)], 0.026, 6, "pipe", cap=True)


def pod(b):
    """Box of eight rockets, a little wider in front; its groove is painted."""
    from asset_lib import rect_y

    b.loft([rect_y(0, -0.390, 0, 0.196, 0.096, 0.026), rect_y(0, -0.350, 0, 0.218, 0.116, 0.028), rect_y(0, 0.150, 0, 0.226, 0.121, 0.028), rect_y(0, 0.352, 0, 0.232, 0.126, 0.028),
            rect_y(0, 0.368, 0, 0.220, 0.114, 0.024)], "box", top="face")
    for i in range(4):
        for k in (-1, 1):
            with b.at(loc=(0.101 * (i - 1.5), 0.366, 0.053 * k), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(0.034, -0.006, "warhead"), (0.027, 0.014, "warhead"), (0, 0.028, "warhead")], 8)


def turret(b):
    """Origin on the ring."""
    from asset_lib import rect

    b.lathe((0, 0, 0), [(0.240, -0.040, "table"), (0.240, 0.018, "table"), (0.216, 0.034, "table"), (0, 0.034, "table")], 16)
    y, z = 0.050, 0.128
    with solid(b):
        for s in (-1, 1):
            # Two rounded shoes on every side with a swing arm between them.
            shoe = [(-0.160, 0.020), (0.128, 0.020)] + [(y + 0.080 * math.cos(math.radians(a)), z + 0.080 * math.sin(math.radians(a))) for a in (0, 45, 90, 135)] + [(-0.130, 0.090)]
            for x0, x1 in ((0.085, 0.138), (0.196, 0.249)):
                b.loft([[(s * x, u, v) for u, v in shoe] for x in (x0, x1)], "bracket")
            b.beam((0.167 * s, 0.075, z - 0.015), (0.167 * s, -0.165, 0.235), 0.052, 0.070, "arm")
            b.tube([(0.240 * s, y, z), (0.276 * s, y, z)], 0.044, 8, "axle", cap=True)
    b.tube([(-0.100, y, z), (0.100, y, z)], 0.030, 7, "axle")
    b.tube([(0, -0.170, 0.030), (0, 0.120, 0.215)], 0.036, 6, "axle")
    b.loft([rect(0, -0.030, 0.200, 0.330, 0.180, 0.03), rect(0, -0.030, 0.232, 0.430, 0.255, 0.03), rect(0, -0.030, 0.262, 0.430, 0.255, 0.03)], "cradle")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            with b.at(loc=BOX, rot=(LEAN, 0, 0)):
                pod(b)
                # Round fittings outside; the upper one holds the antenna.
                for v in (-0.058, 0.058):
                    b.tube([(0.205, -0.235, v), (0.247, -0.235, v)], 0.046, 10, "knob", cap=True)
                b.tube([(0.262, -0.235, 0.050), (0.262, -0.235, 0.150), (0.262, -0.250, 0.620)], [0.024, 0.014, 0.007], 5, "antenna", cap=True)


def shape(b, variant):
    import bmesh

    (turret if variant else body)(b)
    lift = RING[2] if variant else 0
    for v in b.bm.verts:
        v.co.z += lift
    prune(b, turns=24, ups=(4, 14, 30, 60))
    for v in b.bm.verts:
        v.co.z -= lift
    # Warped faces are cut before the exporter sees them.
    b.bm.normal_update()
    quads = [f for f in b.bm.faces if len(f.verts) == 4 and sum(abs((f.verts[i].co - f.verts[0].co).dot(f.normal)) for i in (2, 3)) > 0.0005]
    bmesh.ops.triangulate(b.bm, faces=quads, quad_method="BEAUTY")
    b.bm.normal_update()
    # Every hard edge is a border in the texture too; else one row of texels there belongs to both faces and draws a line.
    for e in b.bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(SHARP):
            e.seam = True


# The hull turns around the launcher's ring, so the launcher, which plays no clips, keeps its place on it.
JOINTS = {"hull": (None, RING)}


def idle(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.012 * math.sin(a)), (0.7 * math.sin(a + 1.0), 0.8 * math.sin(a + 2.6), 0))}


def move(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.012 * math.sin(2 * a)), (-0.8 + 0.8 * math.sin(a), 1.0 * math.sin(a + 1.2), 0))}


def fire(t):
    kick = min(1, t * 6) * (1 - t) ** 2
    return {"hull": ((0, 0, -0.018 * kick), (2.4 * kick * math.cos(5 * t), 0, 0))}


CLIPS = {"idle": (3.0, idle), "move": (2.0, move), "fire": (0.6, fire)}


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
    m.darken(t, ours, 5 * step(0.16, 0.34, t.col[ours].max(1)))
    m.retint(t, ours, 0, 0.88)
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
TONES = {"": (("raised", "all", -8, 1.04), ("pontoon", "top", 0, 1.08), ("pontoon", "side", -13, 1.12), ("deck", "all", 1, 1.08), ("cockpit pane", "all", 1, 1.08), ("engine", "all", 2, 1.05)),
         "turret": (("box", "top", -8, 1.10), ("box", "side", -21, 1.12), ("cradle", "all", 2, 1.0))}


def paint_body(t):
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, steep, top = np.abs(x), np.abs(n[:, 0]) > 0.7, n[:, 2] > 0.8
    middle = (IN + OUT) / 2

    # Pontoons: blocks with a joint all round, each in its own tone; the nose is the owner's.
    s = t["pontoon"]
    m.coat(t, s, "gdi_main", 6)
    joints = (-0.720, -0.300, 0.110, 0.500, 0.860)
    m.plates(t, s, y[s], z[s], [(a, b, -9, 9, name, tone) for a, b, name, tone in zip((-9,) + joints, joints + (9,), ("gdi_main", "gdi_light", "gdi_main", "gdi_light", "gdi_main", "gdi_main"), (7, 0, 10, 2, 9, 5))], "flap")
    f = s & (n[:, 2] > 0.3) & (y > 0.230) & (y < 0.860)
    m.coat(t, f, "team")
    m.seam(t, f, y[f] - 0.500, "flap")
    f = s & top & (y > 0.50) & (y < 0.86)
    m.vent(t, f, ax[f], y[f], (middle - 0.070, middle + 0.070, 0.590, 0.730), 0.028, 0.024)
    f = s & steep & (ax > middle)
    u, v, side = y[f], z[f], np.sign(x[f])
    low = np.interp(u, [q[0] for q in STATIONS], [q[1] for q in STATIONS])
    hazard(t, f, u + 0.8 * v, step(0.052, 0.046, v - low) * step(-0.700, -0.690, u) * step(0.640, 0.630, u), 0.110, 6.0)
    m.seam(t, f, np.where((u > -0.70) & (u < 0.64), v - low - 0.052, 9), "flap")
    emblem(t, f, (u - 0.965) * side, v - 0.360, 0.175)
    letters(t, f, "8", (u + 0.860) * side, v - 0.400, 0.150)
    d = np.hypot(np.abs((u + 0.095) % 0.41 - 0.205) - 0.165, v - 0.500)
    m.darken(t, f, 20 * step(0.011, 0.007, d) * (u < 0.8))
    m.coat(t, t["rim"], "gdi_main", 12)
    s = t["raised"]
    m.coat(t, s, "team")
    f = s & (n[:, 2] > 0.3)
    m.seam(t, s, y[s] + 0.300, "flap")
    f = s & top
    m.hatch(t, f, ax[f], y[f], (middle - 0.075, middle + 0.075, -0.215, 0.040), 4, 0.03, seams="flap")
    f = s & (n[:, 2] > 0.8) & (y < -0.40)
    m.vent(t, f, ax[f], y[f], (middle - 0.070, middle + 0.070, -0.680, -0.520), 0.028, 0.024)

    # Intakes: black, with the blades of a fan at the end.
    s = t["mouth"]
    m.coat(t, s, "gap", -3)
    # Light falls a little way in, onto the ribs of the duct.
    front = np.where(y > 0.4, 1.190 - RAKE * (0.500 - z), 0.210 - 0.55 * (0.652 - z)) - y
    m.darken(t, s, -16 * step(0.110, 0.020, front[s]) - 6 * step(0.10, 0.2, np.abs((front[s] / 0.050) % 1 - 0.5) - 0.1))
    f = s & (n[:, 1] > 0.7) & (y > 0.5)
    r, a = np.hypot(ax[f] - middle, z[f] - 0.350), np.degrees(np.arctan2(z[f] - 0.350, x[f] - np.sign(x[f]) * middle))
    m.darken(t, f, -20 * step(0.0, 0.3, ((a + 260 * r) % 45) / 45 - 0.35) * step(0.110, 0.104, r) - 16 * step(0.030, 0.026, r))
    # Thrusters with a dark mouth and a red band, rubber skirts with ribs, the cushion below them.
    s = t["leg"]
    m.coat(t, s, "steel", -8)
    f = s & (np.abs(z - 0.235) < 0.012)
    t.col[f] = m.shade(np.broadcast_to(m.P["gdi_red"], (int(f.sum()), 3)), 4)
    s = t["nozzle"]
    m.coat(t, s, "gap")
    f = s & (n[:, 2] < -0.5) & (y > -0.6)
    t.glow[f] = rgb(26, 60, 74)
    f = s & (n[:, 1] < -0.7) & (y < -0.9) & (y > -1.08)
    r = np.hypot(ax[f] - 0.155, z[f] - 0.350)
    t.glow[f] = rgb(110, 46, 14) * step(0.050, 0.010, r)[:, None]
    s = t["skirt"]
    m.coat(t, s, "rubber", 2)
    rib = np.where(np.abs(n[s, 0]) > np.abs(n[s, 1]), y[s], x[s])
    m.darken(t, s, 12 * step(0.10, 0.22, np.abs((rib / 0.050) % 1 - 0.5)) - 6)
    t.glow[s] = rgb(16, 46, 56) * step(0.190, 0.168, z[s])[:, None]
    s = t["pad"]
    m.coat(t, s, "machinery")
    t.col[s] = rgb(86, 150, 168)
    t.glow[s] = rgb(44, 96, 112)
    m.coat(t, t["hook"], "steel_dark", -14)
    s = t["tail"]
    m.coat(t, s, "machinery")
    f = s & (n[:, 1] < -0.7)
    lens(t, f, ax[f] - middle - 0.030, z[f] - 0.443, (0.050, 0.016), *RED)

    # Deck, duller: three plates, a grille beside the cockpit; its lip and the hull below.
    s = t["deck"]
    m.coat(t, s, "gdi_dark", -6)
    f = s & (n[:, 2] > 0.6)
    m.plates(t, f, x[f], y[f], [(-9, 9, -9, -0.160, "gdi_dark", 2), (-9, 9, -0.160, 0.560, "gdi_dark", -5), (-9, 9, 0.560, 9, "gdi_olive", 2)], "vehicle")
    m.vent(t, f, x[f], y[f], (-0.205, -0.125, 0.020, 0.300), 0.026, 0.022)
    m.hatch(t, f, x[f], y[f], (-0.215, -0.110, 0.620, 0.800), 5, 0.02, seams="flap")
    m.coat(t, t["core"], "machinery", -4)
    s = t["lamp"]
    m.coat(t, s, "machinery", 2)
    f = s & (n[:, 1] > 0.8)
    lens(t, f, ax[f] - 0.248, z[f] - 0.402, (0.040, 0.029), *WARM)
    # Cockpit: worn flanks, dark raked panes in a painted frame.
    s = t["cockpit"]
    m.coat(t, s, "gdi_light", 4)
    f = s & steep
    glass = np.minimum(np.minimum(y[f] - 0.215, 0.545 - y[f]), np.minimum(z[f] - 0.565 + 0.10 * (y[f] - 0.2), 0.668 - z[f] - 0.42 * np.maximum(y[f] - 0.335, 0)))
    glass = np.minimum(glass, np.abs(y[f] - 0.375) - 0.011)
    k = step(-0.002, 0.002, glass)
    t.col[f] = mix(t.col[f], rgb(12, 17, 21), k)
    t.rough[f] = mix(t.rough[f], np.float32(0.30), k)
    m.darken(t, f, 12 * step(0.014, 0.008, np.abs(glass + 0.004)) * (1 - k))
    s = t["pane"]
    m.coat(t, s, "gdi_light", 4)
    u, w = x[s] - 0.100, y[s]
    half = np.interp(w, (0.330, 0.560, 0.760), (0.112, 0.150, 0.180)) - 0.022
    glass = np.minimum(np.minimum(half - np.abs(u), np.abs(w - 0.560) - 0.012), np.minimum(w - 0.350, 0.735 - w))
    k = step(-0.002, 0.002, glass)
    streak = noise(p[s] @ np.array([[1, 0, 0], [0.4, 0, 0], [0, 0, 0]], np.float32), 22, 3, 51)
    t.col[s] = mix(t.col[s], mix(rgb(12, 17, 21), rgb(74, 90, 98), step(0.62, 0.80, streak)), k)
    t.rough[s] = mix(t.rough[s], np.float32(0.30), k)
    m.darken(t, s, 12 * step(0.014, 0.008, np.abs(glass + 0.004)) * (1 - k))
    # Steel ring, engine cover, pipes.
    s = t["ring"]
    m.coat(t, s, "steel", -12)
    a = np.degrees(np.arctan2(y[s] - RING[1], x[s]))
    r = np.hypot(x[s], y[s] - RING[1])
    m.darken(t, s, 24 * step(0.013, 0.009, np.hypot(r - 0.262, ((a + 10) % 20 - 10) / 57.3 * 0.262)) * (n[s, 2] > 0.8))
    s = t["engine"]
    m.coat(t, s, "gdi_dark", 0)
    f = s & (n[:, 2] > 0.8)
    m.vent(t, f, ax[f], y[f], (0.030, 0.200, -0.945, -0.862), 0.022, 0.018)
    m.coat(t, t["pipe"], "steel_dark", -16)


def paint_turret(t):
    import materials as m
    import numpy as np
    from paint_lib import noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    c, k = math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))
    u, dy, dz = ax - BOX[0], y - BOX[1], z - BOX[2]
    v, w = dy * c + dz * k, dz * c - dy * k  # along the box, and up

    # Boxes: two halves with a dark joint, a band near the front, a hatch on the roof.
    s = t["box"]
    m.coat(t, s, "gdi_light", 5)
    side = s & (np.abs(n[:, 2]) < 0.6)
    m.plates(t, side, v[side], w[side], [(-9, 9, 0, 9, "gdi_light", 5), (-9, 9, -9, 0, "gdi_main", 4)], "flap")
    m.darken(t, side, 26 * step(0.010, 0.006, np.abs(w[side])))
    f = s & (n[:, 2] > 0.6)
    m.plates(t, f, u[f], v[f], [(-9, 9, 0.200, 9, "gdi_main", 6), (-9, 9, -0.210, 0.200, "gdi_light", 4), (-9, 9, -9, -0.210, "gdi_main", 3)], "flap")
    m.hatch(t, f, u[f], v[f], (-0.110, 0.110, -0.110, 0.100), 4, 0.03, seams="flap")
    f = s & (np.abs(n[:, 0]) > 0.7) & (u > 0)
    m.seam(t, f, np.where(np.abs(w[f]) > 0.012, v[f] - 0.200, 9), "flap")
    f = s & (n[:, 1] < -0.7)
    for i in range(4):
        for j in (-1, 1):
            m.darken(t, f, 32 * step(0.031, 0.027, np.hypot(u[f] - 0.094 * (i - 1.5), w[f] - 0.053 * j)))
    # Sooty face with black tubes round dark red noses.
    s = t["face"] | (t["box"] & (n[:, 1] > 0.6))
    m.coat(t, s, "steel_dark", -24)
    r = np.hypot(((u[s] / 0.101) % 1 - 0.5) * 0.101, np.abs(w[s]) - 0.053)
    m.darken(t, s, 30 * step(0.044, 0.040, r))
    s = t["warhead"]
    m.coat(t, s, "gdi_red")
    t.col[s] = rgb(104, 28, 20)
    r = np.hypot(((u[s] / 0.101) % 1 - 0.5) * 0.101, np.abs(w[s]) - 0.053)
    m.darken(t, s, 20 * step(0.020, 0.030, r) + 14 * step(0.48, 0.64, noise(p[s], 22, 3, 71)))
    s = t["knob"]
    m.coat(t, s, "steel", -4)
    r = np.hypot(v[s] + 0.235, np.abs(w[s]) - 0.058)
    m.darken(t, s, 30 * step(0.006, 0.003, np.abs(r - 0.030)) * (np.abs(n[s, 0]) > 0.7))
    m.coat(t, t["antenna"], "gap", -4)
    # Carriage: dark cradle, steel shoes, bright pins.
    s = t["cradle"]
    m.coat(t, s, "gdi_dark", 4)
    m.coat(t, t["bracket"], "steel_dark", -4)
    s = t["bracket"] & (np.abs(n[:, 0]) > 0.7)
    m.darken(t, s, 24 * step(0.012, 0.008, np.hypot(y[s] + 0.095, z[s] - 0.052)))
    m.coat(t, t["arm"], "machinery", 6)
    m.coat(t, t["axle"], "steel", -2)
    s = t["table"]
    m.coat(t, s, "machinery", 2)
    f = s & (n[:, 2] > 0.8)
    m.seam(t, f, np.hypot(x[f], y[f]) - 0.185, "flap")


def soiled(t):
    """Dust that the cushion throws up: on the lower edges of the pontoons and the thrusters, never thick."""
    import numpy as np
    from paint_lib import step

    sel = t["pontoon leg core deck"]
    hull, low = t["pontoon"][sel], t["leg core"][sel]
    x, y, z = t.p[sel].T
    share = np.where(hull, np.interp(z, (0.20, 0.26, 0.34), (0.34, 0.14, 0.0)) + 0.10 * step(-0.95, -1.12, y), 0.0)
    share = share * step(0.10, 0.16, np.hypot(y - 0.965, z - 0.360))  # not over the emblem
    share = np.where(low, 0.22, share)
    side = np.sign(x)
    groups = [hull & (side == k) for k in (1, -1)] + [low]
    caked_mud(t, sel, share, 80, groups, None, 0.34)


def worn_body(t):
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    for i, (part, low, k) in enumerate((("pontoon", step(0.50, 0.22, z), 1.0), ("raised", 0.5 + 0 * z, 0.9), ("deck engine", 0.7 + 0 * z, 1.0), ("cockpit pane", 0.4 + 0 * z, 0.8))):
        hull_wear(t, t[part], 200 + 30 * i, np.clip(low[t[part]], 0, 1), 0.6 * k)
    steep = np.abs(t.n[:, 2]) < 0.30
    for i, (part, under, k, long) in enumerate((("pontoon", 0.525 - z, 0.38, 0.18), ("raised", 0.615 - z, 0.45, 0.09), ("cockpit", 0.66 - z, 0.4, 0.10))):
        s = t[part] & steep
        rain_runs(t, s, np.maximum(under[s], 0), k, 340 + 4 * i, long)
    for i, (part, streak, dark) in enumerate((("ring", 0.4, 0.7), ("leg", 0.6, 0.5), ("hook pipe", 0.4, 0.5))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


def worn_turret(t):
    import numpy as np

    x, y, z = t.p.T
    s = t["box"]
    hull_wear(t, s, 200, 0.6 + 0 * z[s], 0.62)
    s = s & (np.abs(t.n[:, 2]) < 0.30)
    rain_runs(t, s, np.maximum(BOX[2] + 0.10 - z[s], 0), 0.28, 340, 0.12)
    s = t["cradle"]
    hull_wear(t, s, 230, 0.6 + 0 * z[s], 0.5)
    for i, (part, streak, dark) in enumerate((("bracket", 0.6, 0.6), ("axle knob", 0.5, 0.4), ("face", 0.3, 0.3))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


def paint(t, variant):
    if variant:
        dress(t, paint_turret, "box cradle", "bracket axle knob face table arm", TONES[variant], worn_turret)
    else:
        dress(t, paint_body, "pontoon raised deck cockpit pane engine rim", "ring leg hook pipe core skirt", TONES[variant], worn_body, soiled, calm_part="cockpit pane")
