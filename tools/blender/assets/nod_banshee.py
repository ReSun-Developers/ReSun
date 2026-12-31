"""Nod Banshee, 1.75 m long and 2.07 m wide. Front is +Y.

After Westwood's render and the stills of the cutscene: one smooth crescent of black skin whose two broad wings sweep forwards, a pale
skull with an angular black visor grown into it, two humps of engines with a red brow, a bar with two headlamps between two guns with green
tips. Size, plan and team areas after the original voxel model (SCRIN, 0.059 m per voxel). It rests on its two engines."""
import math

from kit import prune, solid

NAME = "nod_banshee"
FOLDER, ART = "aircraft/nod", "aircraft/nod_banshee_art.tres"
SIZE = 768
AO_IN_COLOUR = 0.0
SHARP = 42
BEVEL = 0.006
PARTS = ["skin", "skull", "engine", "brow", "intake", "exhaust", "bar", "gun", "tip", "lamp"]

# Half of the skin: distance from the middle, back and front edge, height of the crest, of the back and of the front edge, belly.
COLUMNS = [
    (0.000, -0.700, 0.560, 0.350, 0.235, 0.150, 0.030),
    (0.170, -0.730, 0.560, 0.350, 0.235, 0.150, 0.030),
    (0.320, -0.760, 0.555, 0.345, 0.225, 0.145, 0.035),
    (0.430, -0.765, 0.580, 0.338, 0.215, 0.140, 0.045),
    (0.485, -0.755, 0.735, 0.330, 0.208, 0.134, 0.050),
    (0.530, -0.732, 0.825, 0.322, 0.200, 0.128, 0.052)]
ROWS = 10


def wing(i, n=10):
    """Column i of n outside the engine: the plan is one smooth curve, a little fuller than half an ellipse, with a round tip."""
    k = math.sin(math.pi / 2 * i / (n + 0.8))
    x, half = 0.530 + 0.520 * k, 0.7785 * (1 - k**1.8) ** 0.6
    mid = 0.0465 + 0.103 * (1 - math.exp(-(x - 0.530) / 0.085))
    return (x, mid - half, mid + half, 0.322 - 0.110 * k - 0.084 * k**3, 0.200 - 0.092 * k + 0.020 * k**2, 0.128 - 0.026 * k + 0.021 * k**2, 0.052 + 0.006 * k + 0.034 * k**4)


COLUMNS += [wing(i) for i in range(1, 11)]
ENGINE = 0.345  # middle of an engine
GUN = (0.362, 0.130)
LAMP = (0.112, 0.600, 0.098)


def column(x):
    """Edges and heights of the skin at a distance from the middle."""
    for a, c in zip(COLUMNS, COLUMNS[1:]):
        if x <= c[0]:
            k = (x - a[0]) / (c[0] - a[0])
            return [p + (q - p) * k for p, q in zip(a[1:], c[1:])]
    return COLUMNS[-1][1:]


def top(x, s):
    """Point of the upper side; s runs from the back edge (0) to the front (1)."""
    back, front, crest, low, tip, _ = column(abs(x))
    rim = low + (tip - low) * s
    return (x, back + (front - back) * s, rim + (crest - rim) * math.sin(math.pi * s**0.86) ** 0.72)


def skin(b):
    xs = [-c[0] for c in COLUMNS[:0:-1]] + [c[0] for c in COLUMNS]
    rings = []
    for x in xs:
        back, front, _, low, tip, belly = column(abs(x))
        up = [top(x, 0.5 - 0.5 * math.cos(math.pi * i / ROWS)) for i in range(ROWS + 1)]
        fore, aft = min(0.050, 0.85 * (tip - belly)), min(0.075, 0.85 * (low - belly))
        rings.append(up + [(x, front - 0.008, tip - fore), (x, front + (back - front) * 0.22, belly), (x, back + (front - back) * 0.22, belly), (x, back + 0.008, low - aft)])
    first = len(b.bm.verts)
    with solid(b):
        b.loft(rings, "skin")
    b.bm.verts.ensure_lookup_table()
    n = len(rings[0])
    for i in range(len(rings) - 1):
        for k in (0, ROWS):
            b._seam(b.bm.verts[first + i * n + k], b.bm.verts[first + (i + 1) * n + k])


def arch(y, side):
    """Ring for a loft that grows towards +Y, from the points (x, z) of the right half, bottom to top."""
    return [(-x, y, z) for x, z in side] + [(x, y, z) for x, z in side[::-1]]


def dome(y, half, foot, crown):
    """Round cross-section of the skull; its foot lies inside the skin."""
    side = [(half * 1.04, foot)]
    for a in (14, 34, 54, 74):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        side.append((half * c**0.86, foot + (crown - foot) * s**0.86))
    return arch(y, side)


SKULL = [(-0.660, 0.030, 0.150, 0.225), (-0.560, 0.080, 0.200, 0.335), (-0.430, 0.128, 0.260, 0.392), (-0.240, 0.176, 0.260, 0.426), (-0.060, 0.222, 0.240, 0.440), (0.090, 0.274, 0.215, 0.438),
         (0.210, 0.298, 0.190, 0.414), (0.330, 0.290, 0.160, 0.368), (0.440, 0.248, 0.130, 0.306), (0.525, 0.184, 0.115, 0.240), (0.578, 0.098, 0.115, 0.178)]


def pod(y, half, low, high, power=2.7, n=16, lean=0.0):
    """Rounded cross-section of an engine for a loft towards +Y; lean: how much further forward its upper edge lies."""
    out, mid, h = [], (low + high) / 2, (high - low) / 2
    for i in range(n):
        a = math.tau * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        v = math.copysign(abs(s) ** (2 / power), s)
        out.append((ENGINE - half * math.copysign(abs(c) ** (2 / power), c), y + lean * v, mid + h * v))
    return out


def engine(b):
    """Hump that opens forwards in a mouth: its lip rises out of the wing in the owner's colour, the lower edge lies further forward than
    the upper one, so that the hole shows from above as well."""
    rings = [pod(-0.862, 0.140, 0.074, 0.282), pod(-0.846, 0.170, 0.048, 0.308), pod(-0.700, 0.200, 0.012, 0.362), pod(-0.480, 0.216, 0.000, 0.406), pod(-0.270, 0.212, 0.010, 0.430),
             pod(-0.140, 0.220, 0.100, 0.456, lean=-0.040), pod(-0.056, 0.222, 0.180, 0.464, lean=-0.070), pod(-0.040, 0.206, 0.290, 0.452, lean=-0.070),
             pod(-0.056, 0.176, 0.352, 0.434, lean=-0.060), pod(-0.270, 0.150, 0.346, 0.410)]
    first = len(b.bm.verts)
    b.loft(rings, ["exhaust", "engine", "engine", "engine", "engine", "brow", "brow", "brow", "intake"], top="intake", floor=True)
    b.bm.verts.ensure_lookup_table()
    for i in range(16):
        b._seam(b.bm.verts[first + 7 * 16 + i], b.bm.verts[first + 7 * 16 + (i + 1) % 16])


def shape(b, variant):
    b.bone = "hull"
    skin(b)
    with solid(b):
        b.loft([dome(*k) for k in SKULL], "skull", floor=False)
    # Bar under the snout with the headlamps.
    b.loft([[(-0.400, y, z), (-0.400, y - 0.01, z + h), (0.400, y - 0.01, z + h), (0.400, y, z)] for y, z, h in ((0.420, 0.040, 0.100), (0.540, 0.046, 0.090), (0.575, 0.060, 0.062))], "bar", floor=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            engine(b)
            with b.at(loc=LAMP, rot=(-84, 0, 0)):
                b.lathe((0, 0, 0), [(0.052, -0.090, "bar"), (0.056, -0.010, "bar"), (0.052, 0.008, "bar"), (0.043, 0.008, "lamp"), (0.024, 0.018, "lamp"), (0, 0.021, "lamp")], 12)
    for name, s in (("gun_l", -1), ("gun_r", 1)):
        b.bone = name
        with b.at(mirror=s < 0):
            x, z = GUN
            with b.at(loc=(x, 0.440, z), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(0.030, 0.0, "gun"), (0.056, 0.060, "gun"), (0.056, 0.150, "gun"), (0.034, 0.185, "gun"), (0.034, 0.235, "gun"), (0.043, 0.240, "gun"), (0.043, 0.262, "gun"),
                                    (0.034, 0.264, "tip"), (0.030, 0.310, "tip"), (0, 0.352, "tip")], 10)
    prune(b, turns=24, ups=(4, 14, 32, 60))


JOINTS = {"hull": (None, (0, 0, 0.22)), "gun_l": ("hull", (-GUN[0], 0.5, GUN[1])), "gun_r": ("hull", (GUN[0], 0.5, GUN[1]))}


def idle(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.009 * (1 - math.cos(a))), (0.6 * math.sin(a), 0.5 * math.sin(2 * a), 0))}


def move(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.012 * math.sin(a)), (-4.0 + 0.6 * math.sin(a + 1), 2.2 * math.sin(a), 0))}


def fire(t):
    kick = min(1, t * 7) * (1 - t) ** 2
    back = ((0, -0.060 * kick, 0), (0, 0, 0))
    return {"hull": ((0, -0.020 * kick, 0.004 * kick), (1.6 * kick, 0, 0)), "gun_l": back, "gun_r": back}


CLIPS = {"idle": (3.0, idle), "move": (2.0, move), "fire": (0.6, fire)}


def inside(x, y, polygon):
    """Metres to the border of a convex polygon, positive inside; the points run counter-clockwise."""
    import numpy as np

    out = np.full(len(x), 9.0, np.float32)
    for (ax, ay), (cx, cy) in zip(polygon, polygon[1:] + polygon[:1]):
        d = math.hypot(cx - ax, cy - ay)
        out = np.minimum(out, ((cx - ax) * (y - ay) - (cy - ay) * (x - ax)) / d)
    return out


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from nod_tick_tank import enamel
    from nod_tick_tank import skin as plain
    from paint_lib import mix, nod_emblem, noise, rgb, stamp, step
    from scipy.ndimage import gaussian_filter

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)

    # Where the owner's colour lies: the wings outside a dark blade along the bay, up over the mouths of the engines, and a spot behind the spine.
    blade = np.interp(y, (-0.12, 0.00, 0.10, 0.20, 0.35, 0.60, 0.86), (0.22, 0.27, 0.410, 0.52, 0.605, 0.645, 0.665))
    back = np.interp(ax, (0.40, 0.60, 0.80, 0.95, 1.03), (-0.13, -0.160, -0.215, -0.190, -0.150))
    wing = np.minimum(ax - blade, y - back)
    tail = np.interp(y, (-0.66, -0.56, -0.44, -0.32), (0.05, 0.15, 0.24, 0.25)) - ax
    tail = np.where(y > -0.40, np.minimum(tail, 0.4 * (-0.325 - y) + 0.03), tail)
    lip = y + 0.165 + 0.050 * np.cos(np.clip((ax - ENGINE) / 0.22, -1, 1) * math.pi / 2)  # over the hump the colour runs out in a bow
    border = np.where(t["skin"], np.maximum(wing, np.where(n[:, 2] > 0.2, tail, -9)), np.where(t["brow"], lip, np.where(t["engine"], np.maximum(lip, np.where(n[:, 2] > 0.2, tail, -9)), -9)))
    red = border > 0

    dark = t["skin engine brow bar intake"]
    plain(t, dark, "machinery", 5, 1, wear=0.25, rain=0.3, black=True)
    m.darken(t, dark, 6)
    m.darken(t, t["engine brow"], 4)
    # Grown, not built: long folds in wide bows, one behind the other, each with a soft shadow; no seams and no rivets.
    bow = np.hypot(ax * 0.95, y - 1.15) + 0.09 * (noise(p, 2.2, 2, 90) - 0.5)
    share = (bow / 0.36) % 1
    fold = step(0.16, 0.0, share) * step(0.0, 0.012, share)
    m.darken(t, dark, 6 * fold[dark])
    t.h[dark] -= 0.0012 * fold[dark]
    plain(t, t["skull"], "steel_dark", 4, 3, wear=0.0, rain=0.0)
    s = t["skull"]
    # Bone rather than sheet: cloudy, darker towards the tail, fine cracks that run out from the snout.
    m.darken(t, s, 12 * (noise(p[s], 5.0, 4, 91) - 0.5) + 16 * step(-0.02, -0.50, y[s]) + 7 * step(0.30, 0.16, z[s]))
    ray, far = np.arctan2(x[s], y[s] - 0.455) + 0.35 * (noise(p[s], 7, 3, 92) - 0.5), np.hypot(x[s], 1.1 * (y[s] - 0.455))
    k = ray / 0.50
    lot = np.modf(np.abs(np.sin(np.round(k) * 12.9898 + 4.0)) * 43758.5)[0]  # every crack has its own length and depth
    crack = step(0.0095, 0.0045, np.abs(k - np.round(k)) * 0.50 * np.maximum(far, 0.02)) * step(0.10 + 0.16 * lot, 0.05, far) * step(0.010, 0.022, far) * (0.4 + 0.6 * lot)
    m.darken(t, s, 32 * crack)
    plain(t, t["gun"], "machinery", 6, 4, wear=0.5, black=True)
    plain(t, t["exhaust"], "machinery", 0, 5, wear=0.0)

    m.finish(t, t["skin engine brow bar skull gun exhaust"], 0.35)
    t.metal[t["skull"]] = 0.15
    t.metal[dark] = np.minimum(t.metal[dark], 0.3)
    t.rough[t["skull"]] = 0.46
    t.rough[dark] = np.clip(0.60 + 0.10 * (noise(p[dark], 4, 3, 93) - 0.5), 0.56, 0.66)  # smoother than it mirrors: a glossy skin takes the colour of the sky

    # The colour goes on a little beyond its border and is blended back over two texels, so that no edge shows single texels.
    red = border > -1.5 / t.density
    under = [a[red].copy() for a in (t.col, t.rough, t.metal, t.team, t.h)]
    enamel(t, red, 6, 2, chips=0.12, cuts=0.0)
    m.darken(t, red, 5 * fold[red])
    t.h[red] -= 0.0008 * fold[red]
    t.rough[red] = np.clip(t.rough[red] - 0.04, 0.40, 0.7)
    # The colour runs out into the black at its back edge and towards the engine, as sprayed.
    s = red & t["skin"] & (wing > 0)
    m.darken(t, s, 26 * step(0.09, 0.0, y[s] - back[s] + 0.05 * (noise(p[s], 9, 3, 94) - 0.5)))

    # Dark where it meets the black skin: a mask that ends on pale paint leaves a pale line in the game.
    m.darken(t, red, 14 * step(0.012, 0.0, border[red]))
    texels = border[red] * t.density
    for a, was in zip((t.col, t.rough, t.metal, t.team, t.h), under):
        a[red] = mix(was, a[red], step(0.8, 4.0, texels) if a is t.col else step(-1.5, 0.5, texels))  # the pale ground of the colour ends first, else it shows as a light line at a distance
    red = border > 0

    # The sign, black on the owner's colour, upright for those who stand beside the wing.
    s = red & (n[:, 2] > 0.3) & (ax > 0.5)
    right, up = np.sign(x[s]) * (y[s] - 0.330), 0.800 - ax[s]
    size = 0.365
    k = int(np.clip(size * t.density, 48, 512))
    emblem = nod_emblem(k * 8).reshape(k, 8, k, 8).mean((1, 3))
    mark, near = (stamp(e, right / size + 0.5, up / size + 0.5) for e in (emblem, gaussian_filter(emblem, 1.8)))
    t.col[s] *= 1 - 0.75 * step(0.04, 0.40, near)[:, None]
    t.col[s], t.team[s] = mix(t.col[s], rgb(13, 12, 13), 0.97 * step(0.0, 0.55, mark)), t.team[s] * (1 - step(0.45, 1.0, mark))

    # Gill in the back of the colour, as in the render: a black field with dull bars and a dim light deep between them.
    s = t["skin"] & (n[:, 2] > 0.3) & (ax > 0.6)
    u = (ax[s] - 0.790) * 0.50 + (y[s] + 0.030) * 0.866  # along the rim
    v = (ax[s] - 0.790) * 0.866 - (y[s] + 0.030) * 0.50
    field = np.minimum(0.126 - np.abs(u), 0.066 - np.abs(v) - 0.12 * np.maximum(u, 0))
    slot = np.abs(((u + 0.35 * v) / 0.060) % 1 - 0.5) * 0.060
    whole = step(-0.004, 0.004, field)
    bar = step(0.016, 0.022, slot) * step(0.006, 0.012, field)
    hole = whole * (1 - bar)
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["machinery"], (len(u), 3)), 1 + 8 * (noise(p[s], 30, 2, 95) - 0.5)), bar)
    t.team[s] *= 1 - step(0.3, 1.0, whole)
    nod.nod_black(t, s, np.maximum(hole, step(-0.018, -0.004, field) * (1 - bar)))
    t.h[s] -= 0.008 * hole
    light = hole * step(0.013, 0.0, slot) * step(0.004, 0.030, field)
    t.glow[s] = rgb(30, 84, 28) * light[:, None]

    # Visor: black glass with cut corners, a cold light along its upper edge.
    s = t["skull"] & (n[:, 2] > 0.1)
    d = inside(ax[s], y[s], [(-0.30, 0.205), (0.150, 0.205), (0.222, 0.262), (0.214, 0.345), (0.120, 0.405), (-0.30, 0.405)])
    pane, rim = step(-0.002, 0.002, d), step(-0.016, -0.010, d)
    c = mix(rgb(5, 6, 8), rgb(30, 38, 42), step(0.36, 0.24, y[s]) * step(0.0, 0.03, d))
    c = mix(c, rgb(120, 138, 142), 0.55 * step(0.012, 0.018, d) * step(0.032, 0.024, d) * step(0.30, 0.26, y[s]) * step(0.02, 0.06, x[s]))
    t.col[s] = mix(t.col[s] * (1 - 0.55 * rim)[:, None], c, pane)
    t.rough[s], t.metal[s] = mix(t.rough[s], np.float32(0.14), pane), t.metal[s] * (1 - pane)
    t.h[s] -= 0.012 * step(-0.008, 0.004, d)

    # Mouths of the engines: black, the floor of the wing inside them too.
    nod.nod_black(t, t["intake"])
    s = t["skin"] & (np.abs(ax - ENGINE) < 0.19) & (n[:, 2] > 0.3)
    nod.nod_black(t, s, step(0.005, -0.025, y[s]) * step(-0.36, -0.30, y[s]) * step(0.166, 0.150, np.abs(ax[s] - ENGINE)))
    # Skin that dips under another part is black in the baked shade; without a lower limit the joint shows as a row of teeth.
    s = t["skin brow engine skull"]
    t.ao[s] = np.maximum(t.ao[s], 0.55)
    s = t["bar"]
    m.darken(t, s, -4)
    # Exhausts: two slanted slits in each, hot in the middle.
    s = t["exhaust"] & (n[:, 1] < -0.8)
    u, v = ax[s] - ENGINE, z[s] - 0.178
    d = np.abs(np.abs(v) - 0.047 + 0.16 * u)
    ends = step(0.108, 0.080, np.abs(u))
    nod.nod_black(t, s, step(0.034, 0.028, d) * step(0.120, 0.112, np.abs(u)))
    core = step(0.027, 0.012, d) * ends
    t.col[s] = mix(t.col[s], rgb(255, 214, 130), core)
    t.glow[s] = mix(rgb(210, 92, 20), rgb(255, 190, 96), step(0.4, 1.0, core)) * core[:, None]
    t.metal[s] *= 1 - core
    # Lamps in dark rims, and the green tips of the guns.
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s], t.metal[s], t.team[s] = rgb(255, 252, 240), rgb(255, 246, 222), 0.2, 0, 0
    s = t["tip"]
    c = 0.55 + 0.45 * noise(p[s], 30, 2, 97)
    t.col[s], t.glow[s], t.rough[s], t.metal[s], t.team[s] = rgb(40, 210, 60), rgb(20, 190, 44) * c[:, None], 0.3, 0, 0
