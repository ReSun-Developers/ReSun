"""GDI Amphibious APC, 2.35 m long and 1.3 m wide. Front is +Y.

Shapes after Westwood's press renders: a boat hull with a deep undercut bow and a winch below it, a belt of ribs and grilles all round whose nose
has two blocks with lamp boxes, a low roof with sloping shoulders and hatches, a raked cab, two search lights, steps with hand rails, six fat tyres
(one axle in front, two behind). Sizes after the voxel model (APC); from it also the ring of dark blocks round the roof hatch and the dark bar
across the tail. Rear ramp and two water jets."""
import math

from kit import prune, solid
from materials_gdi import bare_steel, black_openings, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_amphibious_apc"
FOLDER, ART = "vehicles/gdi", "vehicles/apc_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.007
SHARP = 24
PARTS = ["belt", "roof", "bow", "sill", "under", "step", "rail", "hatch", "cab", "pane", "box", "spot", "lid", "scope", "mast", "ramp", "bar", "jet", "tail", "winch", "hook", "tyre", "rim"]

WHEEL_R, WHEEL_X, WHEEL_W = 0.215, 0.545, 0.108
AXLES = (0.480, -0.265, -0.715)
WHEELS = {f"{side}{i}": (s, y) for side, s in (("r", 1), ("l", -1)) for i, y in enumerate(AXLES)}
SEGS = 14
Z0, Z1, Z2 = 0.445, 0.595, 0.750
EAVE, RIDGE = 0.588, 0.335  # half widths of the roof
SLOPE = math.hypot(EAVE - RIDGE, Z2 - Z1)
HATCHES = ((-0.985, -0.665), (-0.605, -0.285))
SPOT = (0.445, 0.700)
BOX = (0.290, 0.700)


def both(half, z):
    """Closed outline, counter-clockwise from above, from its right half (listed from tail to nose)."""
    return [(x, y, z) for x, y in half] + [(-x, y, z) for x, y in half[::-1]]


def belt(z, g):
    """Tail, long sides, cut corners, two blocks at the nose with a recess between them. g: how much smaller."""
    return both([(0.490, -1.140 + g), (0.600 - g, -1.040), (0.600 - g, 0.790), (0.385 - 0.6 * g, 1.150 - g), (0.200 + g, 1.150 - g), (0.185 + g, 1.085 - g)], z)


def slope(y, k):
    """Point on the shoulder; k = 0 at the belt, 1 at the ridge."""
    return EAVE + (RIDGE - EAVE) * k, y, Z1 + (Z2 - Z1) * k


def wheel(b):
    """Around the Z axis, outside up: a fat round tyre, a deep rim, a hub."""
    r, w = WHEEL_R, WHEEL_W
    b.lathe((0, 0, 0), [(r * 0.86, -w, "tyre"), (r, -w * 0.62, "tyre"), (r, w * 0.55, "tyre"), (r * 0.90, w * 0.95, "tyre"), (r * 0.60, w, "tyre"), (r * 0.54, w * 0.45, "rim"),
                        (r * 0.24, w * 0.50, "rim"), (r * 0.20, w * 0.88, "rim"), (0, w * 0.88, "rim")], SEGS)


def flank(b):
    """What stands on both sides, built on the right."""
    # Steps between the axles, with rails on both sides of them.
    b.loft([[(0.36, 0.012, 0.135), (0.545, 0.012, 0.135), (0.545, 0.208, 0.135), (0.36, 0.208, 0.135)],
            [(0.36, -0.030, 0.460), (0.592, -0.030, 0.460), (0.592, 0.250, 0.460), (0.36, 0.250, 0.460)]], "step", cap=False)
    for y in (-0.010, 0.230):
        b.tube([(0.545, y, 0.190), (0.642, y, 0.215), (0.642, y, 0.625), (0.560, y, 0.650)], 0.021, 5, "rail")
    # Quarter behind the last wheel, water jet below the tail.
    b.loft([[(0.28, -1.030, 0.235), (0.500, -1.030, 0.250), (0.520, -0.960, 0.330), (0.28, -0.960, 0.330)],
            [(0.28, -1.125, 0.460), (0.480, -1.125, 0.460), (0.580, -0.960, 0.460), (0.28, -0.960, 0.460)]], "bow", cap=False)
    with b.at(loc=(0.405, -1.030, 0.215), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.080, 0, "jet"), (0.088, 0.150, "jet"), (0.066, 0.156, "jet"), (0.056, 0.080, "jet"), (0, 0.080, "jet")], 12)
    # Hatches on the shoulder: thick wedges that stand out towards the belt.
    for y0, y1 in HATCHES:
        lo = [slope(y, k) for y, k in ((y0, 0.12), (y1, 0.12), (y1, 0.90), (y0, 0.90))]
        up = lambda q, h: (q[0] + 0.52 * h, q[1], q[2] + 0.85 * h)  # noqa: E731
        hi = [up(slope(y, k), h) for y, k, h in ((y0 + 0.016, 0.18, 0.046), (y1 - 0.016, 0.18, 0.046), (y1 - 0.016, 0.84, 0.026), (y0 + 0.016, 0.84, 0.026))]
        b.prism(lo, hi, "hatch")
    # Search light on the shoulder, lamp box on the block of the nose, hook below the bow, tail lamp.
    x, z = SPOT
    with b.at(loc=(x, 0.560, z), rot=(-90, 0, 4)):
        b.lathe((0, 0, 0), [(0.030, 0, "spot"), (0.050, 0.030, "spot"), (0.050, 0.215, "spot"), (0.072, 0.225, "spot"), (0.072, 0.290, "spot"), (0.058, 0.294, "spot"), (0.054, 0.276, "spot"), (0, 0.276, "spot")], 12)
    b.box((x, 0.660, z - 0.055), (0.060, 0.120, 0.070), "spot")
    c = BOX[0]
    b.loft([[(c - 0.090, 0.900, 0.590), (c + 0.090, 0.900, 0.590), (c + 0.090, 1.128, 0.590), (c - 0.090, 1.128, 0.590)],
            [(c - 0.090, 0.900, 0.688), (c + 0.090, 0.900, 0.688), (c + 0.090, 1.128, 0.682), (c - 0.090, 1.128, 0.682)],
            [(c - 0.074, 0.915, 0.704), (c + 0.074, 0.915, 0.704), (c + 0.074, 1.112, 0.698), (c - 0.074, 1.112, 0.698)]], "box", floor=False)
    b.loft([[(0.305, 0.700, 0.130), (0.375, 0.700, 0.130), (0.375, 0.965, 0.155), (0.305, 0.965, 0.155)],
            [(0.305, 0.700, 0.255), (0.375, 0.700, 0.255), (0.375, 0.945, 0.235), (0.305, 0.945, 0.235)]], "hook")
    b.box((0.520, -1.108, 0.520), (0.090, 0.050, 0.075), "tail", floor=True)


def body(b):
    b.bone = "hull"
    with solid(b):
        b.loft([belt(Z0 - 0.022, 0.030), belt(Z0, 0), belt(Z1 - 0.020, 0), belt(Z1, 0.020)], "belt")
        # Roof: long shoulders that run down to the blocks of the nose.
        b.loft([both([(0.470, -1.115), (EAVE, -1.025), (EAVE, 0.775), (0.375, 1.075)], Z1 - 0.012), both([(0.270, -1.035), (RIDGE, -0.965), (RIDGE, 0.500), (0.250, 0.640)], Z2)], "roof", floor=False)
    # Hull below: narrow between the wheels, a boat in front.
    b.loft([both([(0.33, -1.020), (0.33, 0.700)], 0.150), both([(0.425, -1.060), (0.425, 0.700)], 0.235), both([(0.425, -1.100), (0.425, 0.700)], 0.460)], "under", cap=False)
    with solid(b):
        b.loft([both([(a, y0), (a, y1), (c, y2)], z) for z, a, y0, y1, c, y2 in ((0.120, 0.395, 0.600, 0.640, 0.300, 0.740), (0.215, 0.440, 0.690, 0.720, 0.325, 0.840), (0.455, 0.572, 0.725, 0.785, 0.350, 1.120))], "bow", cap=False)
    flank(b)
    with b.at(mirror=True):
        flank(b)
    b.tube([(-0.320, 0.925, 0.195), (0.320, 0.925, 0.195)], 0.044, 8, "winch")

    # Cab: raked screen, a roof that runs out to the back.
    def cross(y, low, half, high, top):
        return [(half, y, low), (-half, y, low), (-top, y, high), (top, y, high)]

    first = len(b.bm.faces)
    with solid(b):
        b.loft([cross(-0.020, 0.735, 0.165, 0.752, 0.140), cross(0.250, 0.735, 0.250, 0.850, 0.165), cross(0.590, 0.730, 0.268, 0.866, 0.178), cross(0.930, 0.615, 0.262, 0.655, 0.235)], "cab")
    b.bm.faces.ensure_lookup_table()
    b.bm.normal_update()
    for f in b.bm.faces[first:]:
        if f.normal.y > 0.3 and f.normal.z > 0.5:
            f[b.part] = b.ids["pane"]
    # Round hatch in its ring of vision blocks; box of the radio, snorkel and antenna at the tail.
    b.lathe((0, -0.330, 0), [(0.165, 0.740, "lid"), (0.165, 0.772, "lid"), (0.140, 0.796, "lid"), (0, 0.804, "lid")], 14)
    for a in (28, 100, 152, 208, 260, 332):
        with b.at(loc=(0.176 * math.sin(math.radians(a)), -0.330 + 0.176 * math.cos(math.radians(a)), 0.740), rot=(0, 0, -a)):
            b.prism([(-0.046, -0.028, 0), (0.046, -0.028, 0), (0.046, 0.034, 0), (-0.046, 0.034, 0)], [(-0.038, -0.024, 0.074), (0.038, -0.024, 0.074), (0.038, 0.014, 0.074), (-0.038, 0.014, 0.074)], "scope")
    b.tube([(-0.405, -1.000, 0.640), (-0.405, -1.000, 0.880), (-0.405, -1.060, 0.905)], 0.030, 7, "mast", cap=True)
    b.tube([(-0.250, -1.000, 0.735), (-0.250, -1.000, 0.810), (-0.250, -1.050, 1.300)], [0.032, 0.022, 0.009], 5, "mast", cap=True)
    # Ramp, and the dark bar that carries its hinge.
    b.loft([[(-0.275, -1.150, 0.265), (0.275, -1.150, 0.265), (0.275, -1.030, 0.265), (-0.275, -1.030, 0.265)],
            [(-0.300, -1.184, 0.300), (0.300, -1.184, 0.300), (0.300, -1.030, 0.300), (-0.300, -1.030, 0.300)],
            [(-0.300, -1.184, 0.585), (0.300, -1.184, 0.585), (0.300, -1.030, 0.585), (-0.300, -1.030, 0.585)],
            [(-0.275, -1.158, 0.612), (0.275, -1.158, 0.612), (0.275, -1.030, 0.612), (-0.275, -1.030, 0.612)]], "ramp")
    b.box((0, -1.130, 0.222), (0.620, 0.110, 0.085), "bar", floor=True, taper=0.012)


def shape(b, variant):
    import bmesh

    body(b)
    for name, (s, y) in WHEELS.items():
        b.bone = f"wheel_{name}"
        with b.at(loc=(WHEEL_X * s, y, WHEEL_R), rot=(0, 90 * s, 0)):
            wheel(b)
    prune(b, turns=24, ups=(4, 14, 30, 60), spare=lambda bone, part, normal: part == "tyre")
    b.bm.normal_update()
    quads = [f for f in b.bm.faces if len(f.verts) == 4 and sum(abs((f.verts[i].co - f.verts[0].co).dot(f.normal)) for i in (2, 3)) > 0.0005]
    bmesh.ops.triangulate(b.bm, faces=quads, quad_method="BEAUTY")
    b.bm.normal_update()
    # Every hard edge is a border in the texture too; else one row of texels there belongs to both faces and draws a line.
    for e in b.bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(SHARP):
            e.seam = True


JOINTS = {"hull": (None, (0, 0, 0.35)), **{f"wheel_{n}": (None, (WHEEL_X * s, y, WHEEL_R)) for n, (s, y) in WHEELS.items()}}
# 8 cells of speed are 4.8 m/s: three turns of the wheels in one clip.
SECONDS = 3 * math.tau * WHEEL_R / 4.8


def idle(t):
    hum = math.sin(math.tau * 6 * t)
    return {"hull": ((0, 0, 0.0018 * hum), (0, 0.18 * math.sin(math.tau * 5 * t), 0))}


def move(t):
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.007 * math.sin(2 * a)), (0.6 * math.sin(a), 0.6 * math.sin(a + 1), 0))}
    for i, n in enumerate(WHEELS):
        pose[f"wheel_{n}"] = ((0, 0, 0.007 * max(0, math.sin(a + 1.3 * i))), (-1080 * t, 0, 0))
    return pose


CLIPS = {"idle": (2.0, idle), "move": (SECONDS, move)}


# --- Paint. Materials, seams and wear from materials.py and materials_gdi.py; here only the layout.

WARM, RED = ((0.97, 0.93, 0.84), (0.62, 0.55, 0.41)), ((0.52, 0.07, 0.05), (0.30, 0.035, 0.02))


def field_(t, sel, w):
    """Colour and share of the owner after a field of weight w in GDI's yellow, only on the owner's colour: nobody sees it on a yellow owner,
    and on a dark one the sign keeps its contrast."""
    from paint_lib import mix, noise

    import materials as m
    import numpy as np

    # What the game makes of the grey below with the yellow of GDI; a little lighter and stronger, as dress() takes that from the hull.
    linear = t.col[sel] ** 2.2 * np.array((1.0, 0.875, 0.373), np.float32) ** 2.2
    old = m.shade(linear ** (1 / 2.2), 4.0 + 5 * (noise(t.p[sel], 9, 4, 58) - 0.5))
    w = 0.94 * w * np.clip(t.team[sel], 0, 1)
    return mix(t.col[sel], old.astype(np.float32), w), t.team[sel] * (1 - w)


def letters(t, sel, text, u, v, high, k=0.92, worn=0.12, plate=True):
    """Stencil around (0, 0), `high` metres high, worn like the paint below it, on a yellow field where the plate has the owner's colour: dark signs vanish on a dark owner."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    if plate:
        d = np.minimum(wide / 2 + 0.16 * high - np.abs(u), high / 2 + 0.14 * high - np.abs(v)) + 0.010 * (noise(t.p[sel], 16, 4, 57) - 0.5)
        t.col[sel], t.team[sel] = field_(t, sel, step(-0.012, 0.022, d))
    ink = stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(worn, worn + 0.10, noise(t.p[sel], 24, 3, 55)) * k
    t.col[sel] = mix(t.col[sel], m.P["gap"], ink)
    t.team[sel] *= 1 - ink
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), ink)


def emblem(t, sel, u, v, size):
    """The official emblem: dark disc, light fields."""
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    import materials as m
    import numpy as np

    t.col[sel], t.team[sel] = field_(t, sel, step(0.5 * size + 0.030, 0.5 * size, np.hypot(u, v)))
    kept = step(0.12, 0.22, noise(t.p[sel], 24, 3, 56))
    disc = 0.92 * kept * stamp(gdi_disc(), 0.5 + u / size, 0.5 + v / size)
    t.col[sel] = mix(t.col[sel], m.P["gap"], disc)
    t.team[sel] *= 1 - disc
    t.col[sel] = mix(t.col[sel], m.shade(m.P["gdi_pale"][None], 8)[0], 0.95 * kept * stamp(gdi_emblem(), 0.5 + u / size, 0.5 + v / size))


def lens(t, sel, u, v, half, colour, glow, round_=False):
    """Lit window: bright in the middle, darker towards its rim."""
    from paint_lib import mix, step

    import numpy as np

    far = np.hypot(u / half[0], v / half[1])
    w = step(-0.003, 0.003, (1 - far) * half[0] if round_ else np.minimum(half[0] - np.abs(u), half[1] - np.abs(v)))
    lit = 1 - 0.55 * step(0.3, 1.1, far)
    t.col[sel] = mix(t.col[sel], np.array(colour, np.float32) * lit[:, None], w)
    t.glow[sel] += np.array(glow, np.float32) * (w * lit)[:, None]
    t.rough[sel] = mix(t.rough[sel], np.float32(0.2), w)
    t.metal[sel] *= 1 - w


def glazed(t, sel, inside, seed=51):
    """Dark dusty pane where inside (metres to its frame) is positive, a dark gap round it."""
    from paint_lib import mix, noise, rgb, step

    import materials as m
    import numpy as np

    k = step(-0.002, 0.002, inside)
    streak = noise(t.p[sel] @ np.array([[1, 0, 0], [0, 0.4, 0], [0.4, 0, 0]], np.float32), 13, 2, seed)
    t.col[sel] = mix(t.col[sel], mix(rgb(20, 24, 26), rgb(56, 64, 67), step(0.62, 0.78, streak)), k)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.14), k)
    t.metal[sel] *= 1 - k
    t.team[sel] *= 1 - k
    m.darken(t, sel, 14 * step(0.014, 0.008, np.abs(inside + 0.004)) * (1 - k))
    t.h[sel] -= 0.006 * k


def mesh(t, sel, u, v, inside):
    """Woven wire over a dark opening, where inside (metres to its frame) is positive."""
    from paint_lib import mix, step

    import materials as m
    import numpy as np

    k = step(-0.002, 0.002, inside)
    wire = np.maximum(*(step(0.36, 0.44, np.abs((c / 0.030) % 1 - 0.5)) for c in (u + v, u - v)))
    t.col[sel] = mix(t.col[sel], mix(np.broadcast_to(m.P["gap"], (len(u), 3)) * 0.8, m.P["steel_dark"] * 0.75, wire), k)
    t.team[sel] *= 1 - k


def dress(t, layout, painted, metal, tones, wear, soil=None, high=0.55, light=0.45, whole=None):
    """Everything after the layout, the same for every vehicle: two tones of old paint, wear, earth, dirt, borders. painted, metal: names of parts, or
    functions that return masks; tones: (parts, "top" | "side" | "under" | "all", L darker, share of the colour strength that stays);
    light: strength of the fields of old paint, whose size suits larger vehicles; whole(t): mask of what keeps its edges."""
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
    glass = t.rough < 0.142
    painted = (painted(t) if callable(painted) else t[painted]) & quiet & ~glass
    metal = (metal(t) if callable(metal) else t[metal]) & quiet
    ours = painted & (t.team < 0.5)
    m.retint(t, ours, 3.5, 0.99)
    top = t.n[:, 2] > 0.45
    for part, where, by, strong in tones:
        s = t[part] & {"top": top, "side": ~top, "under": t.n[:, 2] < -0.45, "all": on}[where] & painted
        # Only the paint gets lighter: signs, vents and seams on it stay dark.
        m.darken(t, s, by * step(0.16, 0.34, t.col[s].max(1)) if by < 0 else by)
        m.retint(t, s, 0, strong)
    hull_light(t, painted, light)
    m.flakes(t, ours, k=0.40, size=0.60)
    m.flakes(t, painted & (t.team > 0.5), k=0.30, size=0.60)
    m.weathered(t, painted & (t.team > 0.5))
    # Chamfers stay calm: streaks side by side on them look like corrugated iron.
    calm, before = painted & (np.abs(t.n[:, 2]) > 0.3) & (np.abs(t.n[:, 2]) < 0.93), t.col.copy()
    wear(t)
    t.col[calm] = before[calm] + 0.35 * (t.col[calm] - before[calm])
    nicks(t, painted & ~whole(t) if whole else painted, 60, 0.5)
    nicks(t, metal, 64, 0.5)
    if soil:
        soil(t)
    # The hull stays a mustard below the owner's parts, as on the rest of the family; signs and vents on it keep their tone.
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
    black_openings(t, quiet)
    m.KIND, m.PATCH, m.SEAM = kinds, patches, seams
    t.ao = 1 - high + high * baked


# Last change of tone, measured in the game: parts, faces, L darker, share of the colour strength that stays.
TONES = (("belt ramp hatch", "all", -8, 1.06), ("roof", "all", -4, 1.15), ("cab pane box", "all", -7, 1.15), ("bow", "all", 2, 1.08), ("step", "all", 2, 1.05))


def layout(t):
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side, top = np.abs(x), np.sign(x), n[:, 2] > 0.93

    # Roof: large plates across, the shoulders in their own tones; grille of the engine at the tail.
    s = t["roof"]
    m.coat(t, s, "gdi_main", 6)
    f = s & top
    m.plates(t, f, x[f], y[f], [(-9, 9, -9, -0.660, "gdi_main", 7), (-9, 9, -0.660, -0.120, "gdi_light", 5), (-9, 9, -0.120, 9, "gdi_main", 10)], "vehicle")
    m.vent(t, f, x[f], y[f], (-0.170, 0.170, -0.930, -0.725), 0.032, 0.026)
    m.hatch(t, f, x[f], y[f], (-0.255, 0.255, -0.985, -0.690), 0, 0.03, seams="flap")
    f = s & (n[:, 1] > 0.15) & (ax < 0.5) & (y > 0.5)
    m.coat(t, f, "gdi_light", 4, 5)
    m.seam(t, f, ax[f] - 0.205, "flap")
    f = s & ~top & (np.abs(n[:, 0]) > 0.4) & (n[:, 1] < 0.35) & (n[:, 1] > -0.35)
    u, v = y[f], (z[f] - Z1) / (Z2 - Z1) * SLOPE
    m.plates(t, f, u, v, [(-9, -0.635, -9, 9, "gdi_main", 7), (-0.635, -0.245, -9, 9, "gdi_light", 2), (-0.245, 0.030, -9, 9, "gdi_main", 11), (0.030, 0.530, -9, 9, "gdi_light", 5), (0.530, 9, -9, 9, "gdi_main", 8)], "flap")
    m.hatch(t, f, u, v, (-0.205, -0.010, 0.060, 0.235), -4, 0.03, seams="flap")
    m.hole(t, f, u, v, (-0.170, -0.045, 0.135, 0.165), frame=0, deep=0.008)
    emblem(t, f, (u - 0.150) * side[f], v - 0.150, 0.225)
    letters(t, f, "05", (u - 0.402) * side[f], v - 0.148, 0.172)

    # Belt in the owner's colour: raised ribs in two groups, a mesh grille, lamps in the recess of the nose.
    s = t["belt"]
    m.coat(t, s, "team")
    f = s & (np.abs(n[:, 0]) > 0.9) & (z > Z0 - 0.005)
    u, v = y[f], z[f] - (Z0 + Z1 - 0.020) / 2
    where = ((u > -1.000) & (u < -0.090)) | ((u > 0.555) & (u < 0.765))
    d = np.abs((u / 0.105) % 1 - 0.5) * 0.105
    rib = step(0.021, 0.015, d) * step(0.052, 0.046, np.abs(v)) * where
    shadow = step(0.032, 0.022, np.abs((u / 0.105 + 0.10 * side[f]) % 1 - 0.5) * 0.105) * step(0.060, 0.052, np.abs(v)) * where * (1 - rib)
    m.darken(t, f, 20 * shadow - 5 * rib)
    t.h[f] += 0.014 * rib
    grille = np.minimum(0.130 - np.abs(u - 0.400), 0.050 - np.abs(v))
    mesh(t, f, u, v, grille)
    m.seam(t, f, np.where(np.abs(grille) < 0.06, grille + 0.010, 9), "flap")
    m.seam(t, f, np.minimum(np.abs(u - 0.250), np.abs(u + 0.040)), "flap")
    f = s & (n[:, 1] > 0.8) & (ax < 0.19) & (z > Z0 - 0.005)
    m.coat(t, f, "gdi_dark", 0)
    lens(t, f, ax[f] - 0.130, z[f] - 0.520, (0.038, 0.038), *WARM, True)
    f = s & (n[:, 1] > 0.8) & (ax > 0.19) & (z > Z0 - 0.005)
    m.stripes(t, f, x[f] + 0.8 * z[f], step(0.486, 0.480, z[f]), 0.110, 0.35)
    f = s & (n[:, 1] < -0.8)
    m.coat(t, f, "gdi_main", 6)

    # Boat hull below: older, duller.
    s = t["bow"]
    m.coat(t, s, "gdi_dark", 8)
    f = s & (np.abs(n[:, 0]) > 0.5) & (y > 0)
    m.coat(t, f, "gdi_main", 3, 3)
    f = s & (n[:, 1] > 0.4) & (ax < 0.36)
    m.seam(t, f, ax[f] - 0.150, "vehicle")
    m.coat(t, t["sill under"], "machinery", -3)
    # Steps: dark treads in a painted frame.
    s = t["step"]
    m.coat(t, s, "gdi_main", 4)
    f = s & (np.abs(n[:, 0]) > 0.7)
    rung = ((z[f] - 0.150) / 0.074) % 1
    hole = step(0.090, 0.083, np.abs(y[f] - 0.110)) * step(0.24, 0.30, rung) * (z[f] < 0.44)
    t.col[f] = mix(t.col[f], m.P["gap"], 0.95 * hole)
    t.h[f] -= 0.012 * hole
    m.coat(t, t["rail"], "steel_dark", -4)
    m.coat(t, t["hook"], "gdi_main", 2)
    s = t["winch"]
    m.coat(t, s, "steel_dark", 2)
    coil = np.cos(ax[s] / 0.044 * math.tau) * step(0.045, 0.060, ax[s]) * step(0.285, 0.270, ax[s])
    m.darken(t, s, -13 * coil)
    t.h[s] += 0.012 * coil

    # Hatches: a thick frame with a dark slit of armoured glass.
    s = t["hatch"]
    m.coat(t, s, "team")
    f = s & (n[:, 2] > 0.6)
    u = np.abs(np.where(y[f] < -0.635, y[f] + 0.825, y[f] + 0.445))
    k = (ax[f] - RIDGE) / (EAVE - RIDGE)  # 0 at the ridge
    glazed(t, f, np.minimum(0.102 - u, 0.062 - np.abs(k * SLOPE - 0.160)))
    # Cab: raked screen of two panes in a painted frame, a slit on each side.
    s = t["cab"]
    m.coat(t, s, "gdi_light", 5)
    m.coat(t, s & ~top & (y < 0.345), "gdi_light", -4)  # the wedges behind the side windows catch the sun
    f = s & (np.abs(n[:, 0]) > 0.5)
    w = z[f] - np.interp(y[f], (0.250, 0.590, 0.930), (0.850, 0.866, 0.655))
    glazed(t, f, np.minimum(np.minimum(y[f] - 0.345, -0.030 - w), np.minimum(z[f] - 0.775, 0.300 - np.abs(y[f] - 0.40))))
    f = s & top
    m.seam(t, f, y[f] - 0.420, "flap")
    s = t["pane"]
    m.coat(t, s, "gdi_light", 5)
    w = (y[s] - 0.590) / 0.340
    half = 0.178 + 0.057 * w - 0.026
    glazed(t, s, np.minimum(np.minimum(half - np.abs(x[s]), np.abs(x[s]) - 0.009), np.minimum(w - 0.085, 0.900 - w) * 0.40))
    # Lamps: square ones in boxes on the nose, search lights in steel tubes.
    s = t["box"]
    m.coat(t, s, "gdi_main", 9)
    f = s & (n[:, 1] > 0.8)
    m.coat(t, f, "machinery", 2)
    lens(t, f, ax[f] - BOX[0], z[f] - 0.638, (0.068, 0.030), *WARM)
    s = t["spot"]
    m.coat(t, s, "steel_dark", -6)
    f = s & (y > 0.780)
    m.coat(t, f, "steel", 4)
    f = s & (n[:, 1] > 0.8) & (y > 0.80)
    r = np.hypot(ax[f] - np.median(ax[f]), z[f] - SPOT[1]) if f.any() else ax[f]
    lens(t, f, r, 0 * r, (0.053, 0.053), *WARM, True)
    # Roof hatch in its ring of dark vision blocks.
    s = t["lid"]
    m.coat(t, s, "gdi_dark", 11)
    f = s & (n[:, 2] > 0.9)
    r = np.hypot(x[f], y[f] + 0.330)
    m.seam(t, f, r - 0.105, "flap")
    m.seam(t, f, np.where(r < 0.105, x[f], 9), "flap")
    m.coat(t, t["scope"], "machinery", -4)
    m.coat(t, t["mast"], "machinery", -6)
    # Tail: ramp with a pressed field and its number, dark bar, jets, lamps.
    s = t["ramp"]
    m.coat(t, s, "team")
    f = s & (n[:, 1] < -0.8)
    d = m.box(x[f], z[f], -0.240, 0.240, 0.330, 0.560, 0.05)
    m.seam(t, f, d, "vehicle")
    t.h[f] -= 0.008 * step(-0.004, 0.010, d)
    m.darken(t, f, 34 * step(0.030, 0.026, np.abs(np.abs(x[f]) - 0.185)) * step(0.011, 0.007, np.abs(z[f] - 0.525)))
    letters(t, f, "05", x[f], z[f] - 0.435, 0.135)
    s = t["bar"]
    m.coat(t, s, "machinery", 0)
    s = t["jet"]
    m.coat(t, s, "steel_dark", -10)
    f = s & (np.hypot(ax - 0.405, z - 0.215) < 0.068)
    m.coat(t, f, "gap", -4)
    s = t["tail"]
    m.coat(t, s, "machinery")
    f = s & (n[:, 1] < -0.7)
    lens(t, f, ax[f] - 0.520, z[f] - 0.520, (0.036, 0.029), *RED)

    # Tyres: fat rubber blocks with deep gaps, a gap round the middle; a pale painted rim with bolts.
    s = t["tyre rim"]
    axle = np.array(AXLES)[np.argmin(np.abs(y[s][:, None] - np.array(AXLES)), axis=1)]
    q, w, v = ax[s] - WHEEL_X, y[s] - axle, z[s] - WHEEL_R
    a, r = np.degrees(np.arctan2(v, w)), np.hypot(w, v)
    m.coat(t, t["tyre"], "rubber", -4)
    f, on = t["tyre"], t["tyre"][s]
    a, r, q = a[on], r[on], q[on]
    block = np.abs(((a / (360 / 16)) + 0.18 * np.sign(q)) % 1 - 0.5)  # 0 in the middle of a block, 0.5 in the gap
    outer = step(0.132, 0.160, r)
    gap = step(0.40, 0.47, block) * outer
    m.darken(t, f, 9 * gap - 4 * outer * step(0.34, 0.05, block) + 9 * step(0.010, 0.004, np.abs(q)) * step(0.20, 0.21, r) + 10 * step(0.012, 0.005, np.abs(r - 0.139)))
    t.h[f] += 0.011 * outer * step(0.46, 0.20, block)
    # Dry earth has coloured the blocks low down; the gaps stay black.
    dust = (0.10 + 0.40 * (noise(p[f], 9, 4, 53) - 0.5)) * (1 - 0.75 * gap) * step(0.10, 0.15, r) * step(0.26, 0.10, z[f])
    m.smudge(t, f, "mud", np.clip(dust, 0, 1).astype(np.float32))
    m.smudge(t, f, "gdi_olive", np.clip(0.5 * dust, 0, 1).astype(np.float32))
    f, on = t["rim"], t["rim"][s]
    m.coat(t, f, "steel", 4)  # light neutral hubs in dark tyres: six dots that the voxel lives by
    a, r = np.degrees(np.arctan2(z[f] - WHEEL_R, w[on])), np.hypot(w[on], z[f] - WHEEL_R)
    bolt = np.hypot(r - 0.078, ((a + 30) % 60 - 30) * np.radians(1) * 0.078)
    m.darken(t, f, 26 * step(0.013, 0.009, bolt) + 22 * step(0.106, 0.114, r) + 10 * step(0.010, 0.004, np.abs(r - 0.050)))


def soiled(t):
    """Earth: on the lowest third of the tyres, a few patches low on the bow, the steps and the tail, a breath along the belt. None on the rims."""
    import numpy as np
    from paint_lib import step

    sel = t["tyre bow step under hook winch bar jet belt ramp"]
    x, y, z = t.p[sel].T
    tyre, low, belt_ = (t[q][sel] for q in ("tyre", "bow step under hook winch bar jet", "belt ramp"))
    share = np.where(tyre, np.interp(z, (0.05, 0.145), (0.30, 0.0)), 0.0)
    share = np.where(low, np.interp(z, (0.13, 0.26, 0.40), (0.15, 0.08, 0.0)), share)
    share = np.where(belt_, 0.10 * step(0.50, 0.43, z) + 0.05 * (y < -1.0) * step(0.36, 0.28, z), share)
    side = np.sign(x)
    wheel_ = np.argmin(np.abs(y[:, None] - np.array(AXLES)), axis=1)
    groups = [part & (side == k) & (wheel_ == i) for part in (tyre,) for k in (1, -1) for i in range(3)] + [part & (side == k) for part in (low, belt_) for k in (1, -1)]
    caked_mud(t, sel, share, 80, groups, None, 0.30)


def worn(t):
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    for i, (part, low, k) in enumerate((("roof", 0.4 + 0.4 * (y > 0.6), 1.0), ("belt", 0.6 + 0 * z, 0.8), ("bow step", step(0.46, 0.20, z), 1.0), ("cab hatch box", 0.4 + 0 * z, 0.8), ("ramp lid", 0.6 + 0 * z, 0.9))):
        s = t[part] & ~(t["cab"] & (np.abs(t.n[:, 0]) > 0.5))  # no crumbs round the narrow side windows
        hull_wear(t, s, 200 + 30 * i, np.clip(low[s], 0, 1), 0.6 * k)
    steep = np.abs(t.n[:, 2]) < 0.35
    for i, (part, under, k, long) in enumerate((("belt", 0.585 - z, 0.45, 0.10), ("bow", 0.440 - z, 0.60, 0.20), ("ramp", 0.590 - z, 0.60, 0.18), ("cab", 0.80 - z, 0.4, 0.08))):
        s = t[part] & steep
        rain_runs(t, s, np.maximum(under[s], 0), k, 340 + 4 * i, long)
    for i, (part, streak, dark) in enumerate((("rail", 0.4, 0.4), ("spot", 0.4, 0.4), ("winch hook", 0.4, 0.4), ("jet", 0.5, 0.5))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


def round_the_windows(t):
    """The sides of the cab and the roof close to them: chips there look like crumbs."""
    import numpy as np

    x, y, z = t.p.T
    return t["cab"] & (np.abs(t.n[:, 0]) > 0.5) | t["roof"] & (np.abs(x) < 0.42) & (y > 0.20) & (z > 0.69)


def paint(t, variant):
    dress(t, layout, "belt roof bow step hatch cab pane box lid ramp hook", "rail spot winch jet bar rim", TONES, worn, soiled, whole=round_the_windows)
