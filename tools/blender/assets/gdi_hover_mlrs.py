"""GDI Hover MLRS, 2.4 m long and 1.25 m wide. Front is +Y.

Shapes after Westwood's press render: two long pontoons with raked intakes at the front and a raised second intake
halfway, a flat deck with a glass cockpit right of the middle, striped lower edges and slanted thrusters. Sizes after
the voxel model (HVR). The launcher (variant "turret") sits 0.5 m behind the middle, as TurretOffset=-64 says."""
import math

from gdi_titan import darken, metals, plate, print_on, warning

NAME = "gdi_hover_mlrs"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_hover_mlrs_art.tres"
SIZE = {"": 1024, "turret": 1024}
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
VARIANTS = ("", "turret")
PARTS = ["hull", "deck", "limb", "team", "steel", "dark", "gun", "lamp", "tail", "glass", "mouth", "warhead", "pad", "knob"]

RING = (0, -0.50, 0.545)
MUZZLE = 0.42
SOCKETS = [("main", "turret", RING, MUZZLE, True, (-0.3, 0, 0.4))]
IN, OUT = 0.315, 0.630
RAKE = 0.42
# Pontoon from tail to nose: y, lower and upper edge.
STATIONS = [(-1.13, 0.375, 0.500), (-0.98, 0.265, 0.535), (-0.60, 0.225, 0.555), (-0.45, 0.305, 0.560), (0.36, 0.290, 0.545), (0.56, 0.212, 0.535), (1.19, 0.195, 0.500)]


def tube_box(b, sections, part, rake=0.0, inset=0.028, depth=0.20, cut=0.030):
    """Box beam along +Y through (y, x0, x1, low, high) with cut upper corners and an open, raked mouth at the front."""
    def ring(y, x0, x1, lo, hi, c, k):
        pts = [(x1 - 0.35 * c, lo), (x0, lo), (x0, hi - 0.7 * c), (x0 + 0.7 * c, hi), (x1 - c, hi), (x1, hi - c), (x1, lo + 0.35 * c)]
        return [(x, y - k * (hi - z), z) for x, z in pts]

    y, x0, x1, lo, hi = sections[-1]
    rings = [ring(*s, cut, 0) for s in sections[:-1]] + [ring(*sections[-1], cut, rake)]
    i = inset
    inner = (x0 + i, x1 - i, lo + i, hi - i)
    rings += [ring(y - rake * i, *inner, cut * 0.6, rake), ring(y - rake * i - depth, *inner, cut * 0.6, rake)]
    n = len(sections) - 1
    b.loft(rings, [part] * n + ["limb", "mouth"], top="mouth")


def pontoon(b):
    tube_box(b, [(y, IN + (0.02 if k == 0 else 0), OUT - (0.05 if k == 0 else 0), lo, hi) for k, (y, lo, hi) in enumerate(STATIONS)], "hull", RAKE, 0.030, 0.30)
    # Raised rear half with the second intake, in the owner's colour.
    tube_box(b, [(-1.05, IN + 0.045, OUT - 0.045, 0.500, 0.540), (-0.72, IN + 0.030, OUT - 0.022, 0.530, 0.605), (0.20, IN + 0.020, OUT - 0.012, 0.520, 0.640)],
             "team", 0.55, 0.026, 0.16, 0.030)
    # Slanted thrusters below the raised middle, tow hook at the nose, lifting pads.
    x = (IN + OUT) / 2 + 0.03
    for y in (0.17, -0.06, -0.29):
        b.prism([(x - 0.045, y - 0.155, 0.150), (x + 0.045, y - 0.155, 0.150), (x + 0.045, y - 0.085, 0.135), (x - 0.045, y - 0.085, 0.135)],
                [(x - 0.055, y - 0.02, 0.320), (x + 0.055, y - 0.02, 0.320), (x + 0.055, y + 0.075, 0.320), (x - 0.055, y + 0.075, 0.320)], "steel", floor=True)
    b.box((IN + 0.16, 1.02, 0.170), (0.050, 0.070, 0.075), "steel", floor=True, taper=0.010)
    for y in (0.80, -0.78):
        b.lathe((x - 0.01, y, 0), [(0.105, 0.128, "pad"), (0.122, 0.150, "dark"), (0.122, 0.176, "dark"), (0.085, 0.235, "dark")], 12)
    # Tail lamp in the cut-off end, ridge of a skirt under the tail.
    b.box((IN + 0.140, -1.133, 0.450), (0.125, 0.030, 0.045), "tail", floor=True)
    for k in range(3):
        b.box((IN + 0.155, -0.72 - 0.085 * k, 0.222 + 0.010 * k), (0.300, 0.050, 0.045), "dark", floor=True, taper=0.008)


def body(b):
    from asset_lib import rect, rect_y

    b.bone = "hull"
    pontoon(b)
    with b.at(mirror=True):
        pontoon(b)
    w = IN + 0.01
    # Deck between the pontoons with an overhanging, blunt nose.
    b.loft([rect_y(0, -1.02, 0.395, w, 0.085), rect_y(0, -0.98, 0.395, w, 0.100), rect_y(0, 0.40, 0.390, w, 0.105), rect_y(0, 0.93, 0.375, w, 0.050),
            rect_y(0, 0.965, 0.375, w, 0.030)], "deck")
    b.loft([rect_y(0, -0.90, 0.300, w, 0.040), rect_y(0, 0.70, 0.290, w, 0.050), rect_y(0, 0.86, 0.325, w, 0.020)], "dark")
    # Two lamps under the nose, and one in each corner beside the deck.
    for s in (-1, 1):
        b.tube([(0.235 * s, 0.84, 0.315), (0.235 * s, 0.945, 0.305)], 0.038, 8, "gun", cap=True)
        b.tube([(0.235 * s, 0.940, 0.3055), (0.235 * s, 0.955, 0.304)], 0.030, 8, "lamp", cap=True)
        b.tube([((IN - 0.045) * s, 0.86, 0.440), ((IN - 0.045) * s, 0.965, 0.430)], 0.034, 8, "steel", cap=True)
        b.tube([((IN - 0.045) * s, 0.960, 0.4305), ((IN - 0.045) * s, 0.975, 0.429)], 0.026, 8, "lamp", cap=True)
    # Cockpit right of the middle: steep front pane, a second one above it, hood behind.
    c = 0.105

    def cross(y, low, half, high, top):
        return [(c + half, y, low), (c - half, y, low), (c - top, y, high), (c + top, y, high)]

    b.loft([cross(-0.080, 0.470, 0.155, 0.500, 0.115), cross(0.190, 0.470, 0.195, 0.655, 0.100), cross(0.370, 0.465, 0.200, 0.690, 0.105), cross(0.590, 0.440, 0.200, 0.575, 0.140),
            cross(0.790, 0.400, 0.195, 0.440, 0.175)], "glass")
    # Engine deck behind the ring.
    b.lathe((RING[0], RING[1], 0), [(0.300, 0.490, "steel"), (0.300, 0.530, "steel"), (0.270, 0.543, "steel"), (0, 0.543, "dark")], 18)
    b.loft([rect(0, -0.900, 0.490, 0.225, 0.100, 0.02), rect(0, -0.900, 0.535, 0.210, 0.085, 0.02)], "limb")
    b.box((0, -1.022, 0.395), (0.540, 0.030, 0.140), "mouth", floor=True)
    for s in (-1, 1):
        with b.at(loc=(0.165 * s, -0.990, 0.400), rot=(90, 0, 0)):
            b.lathe((0, 0, 0), [(0.064, 0, "gun"), (0.074, 0.125, "steel"), (0.058, 0.128, "mouth"), (0.048, 0.060, "mouth"), (0, 0.060, "mouth")], 10)
        b.tube([(0.262 * s, -0.24, 0.515), (0.262 * s, 0.12, 0.510)], 0.018, 5, "gun", cap=True)


def pod(b):
    from asset_lib import rect_y

    # Two halves with a groove between them; the front half flares, a frame carries the tubes.
    w, d = 0.232, 0.058
    for s in (-1, 1):
        z = s * (d + 0.004)
        b.loft([rect_y(0, -0.395, z, w - 0.030, d - 0.016, 0.012), rect_y(0, -0.355, z, w - 0.004, d, 0.016), rect_y(0, 0.180, z, w - 0.004, d, 0.016),
                rect_y(0, 0.360, z, w - 0.022, d, 0.012), rect_y(0, 0.375, z, w - 0.034, d - 0.010, 0.010)], "hull")
    b.box((0, -0.02, 0), (2 * w - 0.05, 0.68, 0.02), "dark")
    # Lid in the owner's colour.
    b.loft([[(x * k, y, z) for x, y in ((-0.190, -0.330), (0.190, -0.330), (0.190, 0.010), (0.150, 0.090), (-0.150, 0.090), (-0.190, 0.010))]
            for z, k in ((0.115, 1), (0.136, 1), (0.146, 0.93))], "team", floor=False)
    for i in range(4):
        for k in (-1, 1):
            with b.at(loc=(0.092 * (i - 1.5) * 1.02, 0.366, 0.062 * k), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(0.0335, 0.004, "warhead"), (0.029, 0.021, "warhead"), (0.016, 0.034, "warhead"), (0, 0.038, "warhead")], 7)


def turret(b):
    """Origin on the ring."""
    from asset_lib import rect

    b.lathe((0, 0, 0), [(0.235, -0.030, "dark"), (0.235, 0.020, "dark"), (0.215, 0.034, "dark"), (0, 0.034, "dark")], 16)
    z = 0.135
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Thick rounded brackets on both sides of a swing arm.
            shoe = [(-0.150, 0.020), (0.110, 0.020)] + [(0.045 + 0.075 * math.cos(math.radians(a)), z - 0.010 + 0.075 * math.sin(math.radians(a))) for a in (0, 45, 90, 135)] + [(-0.120, 0.090)]
            plate(b, shoe, 0.105, 0.150, 0.010, "limb")
            plate(b, shoe, 0.195, 0.240, 0.010, "limb")
            b.beam((0.1725, 0.060, z - 0.010), (0.1725, -0.150, 0.225), 0.050, 0.060, "steel")
            b.tube([(0.245, 0.045, z - 0.010), (0.270, 0.045, z - 0.010)], 0.040, 8, "steel", cap=True)
    b.tube([(-0.110, 0.045, z - 0.010), (0.110, 0.045, z - 0.010)], 0.026, 7, "gun")
    b.tube([(0, -0.170, 0.030), (0, 0.10, 0.215)], 0.032, 6, "gun")
    # Cradle under both boxes.
    b.loft([rect(0, -0.030, 0.205, 0.330, 0.190, 0.03), rect(0, -0.030, 0.232, 0.420, 0.250, 0.03), rect(0, -0.030, 0.250, 0.420, 0.250, 0.03)], "limb")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            with b.at(loc=(0.300, -0.030, 0.372), rot=(5, 0, 0)):
                pod(b)
            # Round fittings at the outside; the upper one holds the antenna.
            for dz in (-0.058, 0.062):
                b.tube([(0.520, -0.290, 0.350 + dz), (0.545, -0.290, 0.350 + dz)], 0.042, 10, "knob", cap=True)
            b.tube([(0.553, -0.290, 0.430), (0.553, -0.290, 0.540), (0.556, -0.310, 0.980)], [0.014, 0.008, 0.005], 4, "gun", cap=True)


def shape(b, variant):
    (turret if variant else body)(b)
    b.bm.normal_update()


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


# Paint of the older GDI vehicles, matched to the Titan; the Mammoth, the disruptor and the APC use it as well.
MUSTARD, SAND, OLIVE, BROWN = (174, 136, 64), (188, 150, 78), (134, 112, 62), (120, 90, 48)


def coat(t, sel, colour=MUSTARD, dirt=0.75):
    """Worn GDI paint as on the Titan, with fewer chips on open plates: field() puts those where they belong."""
    from gdi_titan import worn

    worn(t, sel, colour, 0.55, dirt)


def owner(t, sel, shade=0.74):
    """Owner's colour, as weathered as the paint around it."""
    from paint_lib import noise, step, team_paint

    team_paint(t, sel, shade, 0.86)
    q = t.p[sel]
    run = step(0.52, 0.70, noise(q, (22, 22, 1.8), 4, 67)) * (abs(t.n[sel, 2]) < 0.6)
    stain = step(0.50, 0.72, noise(q, 5, 4, 69))
    t.col[sel] *= (1 - 0.30 * run - 0.16 * stain)[:, None]


def sign(t, sel, u, v, size):
    """GDI's emblem around u = v = 0 (metres, u to the viewer's right); takes the owner's colour away below it."""
    from gdi_titan import badge
    from paint_lib import gdi_disc, gdi_emblem, mix, rgb, stamp

    badge(t, sel, u, v, size)
    t.col[sel] = mix(t.col[sel], rgb(224, 212, 182), 0.6 * stamp(gdi_emblem(), 0.5 + u / size, 0.5 + v / size))
    t.team[sel] *= 1 - stamp(gdi_disc(), 0.5 + u / size, 0.5 + v / size)


def tones(t, sel, steps):
    """A shade of its own for every plate; steps: brightness per texel."""
    t.col[sel] *= steps[:, None]


def field(t, sel, lift=0.0, wear=1.0, top=0.46):
    """What years in the field add over paint and print: chips and grime at the edges and low down, little elsewhere.
    lift: height of the variant's origin."""
    from paint_lib import mix, noise, rgb, step

    sel = sel & (t.glow.max(1) == 0) & (t.rough > 0.3)  # not on lamps and glass
    q, e = t.p[sel], t.edge[sel]
    low = step(top, 0.10, q[:, 2] + lift) * (1 - 0.6 * (t.n[sel, 2] > 0.7))
    dust = low * step(0.32, 0.62, noise(q, (13, 13, 5), 4, 172))
    c = mix(t.col[sel], rgb(84, 64, 42), 0.50 * dust)
    f = noise(q, 12, 4, 171) + wear * (0.075 * low + 0.115 * e) - 0.035 * (1 - low) * (1 - e)
    rim, chip = step(0.672, 0.682, f), step(0.690, 0.700, f)
    bare = step(0.735, 0.750, f)
    c = mix(c, c * 1.35, 0.6 * rim * (1 - chip))
    c = mix(c, rgb(84, 62, 38), 0.85 * chip)
    c = mix(c, rgb(112, 108, 100), 0.8 * bare)
    t.col[sel] = c.clip(0, 1)
    t.team[sel] *= 1 - chip
    t.rough[sel] = mix(t.rough[sel], 0.85, 0.7 * dust)
    t.metal[sel] = mix(t.metal[sel], 0.6, bare)
    t.h[sel] -= 0.0015 * chip


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, text_mask

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    coat(t, t["hull"], SAND if variant else MUSTARD)
    coat(t, t["deck"], OLIVE)
    coat(t, t["limb"], BROWN)
    metals(t)
    owner(t, t["team"])
    s = t["mouth"]
    t.col[s], t.rough[s], t.metal[s] = rgb(24, 24, 27), 0.7, 0.3
    s = t["knob"]
    metal(t, s, rgb(140, 141, 143), 0.8, 0.42, 0.75)
    s = t["warhead"]
    t.col[s] = rgb(172, 28, 20) * (0.75 + 0.35 * noise(p[s], 20, 3, 71))[:, None]
    t.rough[s] = 0.35
    darken(t, s, line(z[s], 0.040, 0.016) * (n[s, 1] > 0.8), -1.6, 0.0)
    if variant:
        # Black holes around the missile heads, on the tilted front of the boxes.
        s = t["hull"] & (y > 0.27) & (n[:, 1] > 0.5)
        c, k = math.cos(math.radians(5)), math.sin(math.radians(5))
        dy, dz = y[s] + 0.030, z[s] - 0.372
        u, v = ax[s] - 0.300, dz * c - dy * k
        d = np.min([np.hypot(u - 0.0938 * (i - 1.5), v - 0.062 * j) for i in range(4) for j in (-1, 1)], axis=0)
        hole = step(0.0425, 0.0385, d)
        t.col[s] = mix(t.col[s] * 0.86, rgb(16, 15, 15), hole)
        t.rough[s] = mix(t.rough[s], 0.8, hole)
        t.h[s] -= 0.010 * hole
        # Exhaust openings at the back.
        s = t["hull"] & (n[:, 1] < -0.8)
        dy, dz = y[s] + 0.030, z[s] - 0.372
        u, v = ax[s] - 0.300, dz * c - dy * k
        d = np.min([np.hypot(u - 0.092 * (i - 1.5), v - 0.062 * j) for i in range(4) for j in (-1, 1)], axis=0)
        t.col[s] = mix(t.col[s], rgb(20, 18, 17), step(0.034, 0.030, d))
        # Lid: hinge line and number. Sides: one seam around the box behind the flare.
        s = t["team"] & (n[:, 2] > 0.7)
        num = stamp(text_mask("07"), 0.5 + (x[s] - 0.300 * np.sign(x[s])) / 0.170, (y[s] + 0.165) / 0.150 + 0.5)
        ink = num * (noise(p[s], 26, 3, 41) < 0.76)
        t.col[s] = mix(t.col[s], rgb(30, 28, 27), 0.9 * ink)
        t.team[s] *= 1 - ink
        s = t["hull"]
        tones(t, s, np.where(z[s] - 0.0875 * (y[s] + 0.030) < 0.372, 0.86, 1.0))
        s = t["knob"]
        r = np.hypot(y[s] + 0.290, np.abs(z[s] - 0.352) - 0.060)
        darken(t, s, line(r - 0.029, 9, 0.009) * (np.abs(n[s, 0]) > 0.8), 0.7)
        field(t, t["hull limb team"], RING[2], 0.9)
        return
    s = t["pad"]
    t.col[s], t.glow[s], t.rough[s] = rgb(120, 200, 235), rgb(70, 170, 235), 0.4
    # Joints between the blocks of the pontoons, all the way round.
    s = t["hull"]
    joints = (-0.480, -0.205, 0.215, 0.60)
    tones(t, s, np.array((0.88, 1.04, 0.92, 1.06, 0.96), np.float32)[np.digitize(y[s], joints)])
    darken(t, s, np.maximum.reduce([line(y[s] - v, 9, 0.009) for v in joints]) * (np.abs(n[s, 1]) < 0.6), 0.62, 0.004)
    s = t["team"]
    tones(t, s, np.array((0.92, 1.03, 0.95), np.float32)[np.digitize(y[s], (-0.480, 0.02))])
    darken(t, s, np.maximum.reduce([line(y[s] - v, 9, 0.009) for v in (0.02, -0.480)]) * (np.abs(n[s, 1]) < 0.6), 0.5, 0.003)
    # Stripes along the lower edge of the raised middle.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.7) & (ax > 0.5)
    low = np.interp(y[s], [q[0] for q in STATIONS], [q[1] for q in STATIONS])
    warning(t, s, y[s] + 0.9 * z[s], (z[s] < low + 0.050) & (y[s] < 0.700) & (y[s] > -0.62), 0.085)
    # Badge at the nose, number and red flash at the tail.
    side = np.sign(x[s])
    sign(t, s, (y[s] - 0.860) * side, z[s] - 0.348, 0.255)
    print_on(t, s, stamp(text_mask("07"), (y[s] + 0.835) * side / 0.150 + 0.5, (z[s] - 0.330) / 0.120))
    # Deck: joints of its plates; panes of the cockpit in a painted frame.
    s = t["deck"] & (n[:, 2] > 0.5)
    darken(t, s, np.maximum(line(y[s] - 0.13, 9, 0.010), line(y[s] + 0.17, 9, 0.010)), 0.65)
    vent = step(0.105, 0.100, np.abs(x[s] + 0.195)) * step(0.075, 0.070, np.abs(y[s] - 0.010))
    darken(t, s, vent * line(y[s], 0.030, 0.014), 0.85, 0.008)
    s = t["deck"] & (n[:, 1] > 0.5)
    warning(t, s, x[s] + 0.8 * z[s], np.abs(z[s] - 0.375) < 0.028, 0.085)
    s = t["glass"]
    c, u, v, w = 0.105, x[s] - 0.105, y[s], z[s]
    front, top = n[s, 1] > 0.25, n[s, 2]
    pane = mix(rgb(14, 20, 26), rgb(52, 76, 90), step(0.45, 0.70, w)) * (0.88 + 0.24 * noise(p[s], 14, 2, 51))[:, None]
    half = np.interp(v, (0.37, 0.59, 0.79), (0.105, 0.140, 0.175))
    upper = np.interp(v, (0.19, 0.37, 0.59), (0.655, 0.690, 0.575))
    lower = np.interp(v, (0.19, 0.37, 0.59, 0.79), (0.605, 0.560, 0.500, 0.400))
    face = front & (np.abs(n[s, 0]) < 0.5)
    glass = np.where(face, step(0.012, 0.020, half - np.abs(u)) * step(0.012, 0.020, np.abs(v - 0.592)) * step(0.725, 0.710, v) * step(0.375, 0.390, v),
                     step(0.012, 0.020, upper - w) * step(0.0, 0.010, w - lower) * step(0.565, 0.555, v) * step(0.180, 0.192, v) * step(0.010, 0.018, np.abs(v - 0.370)) * (np.abs(n[s, 0]) > 0.4))
    gold_part = np.zeros(len(p), bool)
    gold_part[np.flatnonzero(s)[glass < 0.5]] = True
    coat(t, gold_part)
    clear = np.zeros(len(p), bool)
    clear[np.flatnonzero(s)[glass >= 0.5]] = True
    t.col[clear], t.rough[clear], t.metal[clear] = pane[glass >= 0.5], 0.12, 0.0
    t.h[s] += 0.004 * (1 - glass)
    # Engine cover and rear grille.
    s = t["limb"] & (n[:, 2] > 0.7) & (y < -0.8)
    darken(t, s, line(y[s], 0.034, 0.016) * step(0.180, 0.172, np.abs(x[s])), 0.85, 0.008)
    s = t["mouth"] & (n[:, 1] < -0.8)
    darken(t, s, line(z[s], 0.034, 0.014), 0.7, 0.008)
    s = t["steel"] & (z > 0.5)
    ang = np.degrees(np.arctan2(y[s] - RING[1], x[s]))
    r = np.hypot(y[s] - RING[1], x[s])
    darken(t, s, line(ang * r / 57.3, math.tau * r / 24, 0.016) * (r > 0.275) * (n[s, 2] > 0.5), 0.6, 0.004)
    field(t, t["hull deck limb team"])
    # The frame of the cockpit counts as paint, its panes stay clean.
    field(t, gold_part, 0, 0.8)
