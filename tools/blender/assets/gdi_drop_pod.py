"""GDI drop pod for ONE soldier: a stout armoured capsule, 1.15 m long and 0.36 m wide, 1.6 m across the open shells. Front (the nose) is +Y.

After Westwood's trailer and press kit picture: a long tub with a faceted, pointed nose, an armoured hatch hinged at the tail, under it a lid of
teal glass in a steel frame, inside a quilted berth with a console behind the head. After the voxel model (DPOD) and the mark it leaves (DROPPOD):
the hatch is one of four shells hinged round the tail that fold out like a flower.
At rest and in "idle" it has landed: stuck in the ground nose first, hatch and glass up, the side shells down as props. "move" and "fire": on its
way down at 45 degrees (DropPodAngle), glass shut, the four shells out as brakes, the engine burning."""
import math

from kit import solid
from materials_gdi import bare_steel, black_openings, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_drop_pod"
FOLDER, ART = "aircraft/gdi", "aircraft/gdi_drop_pod_art.tres"
SIZE = 512
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
SHARP = 32
PARTS = ["tub", "nose", "hatch", "flap_r", "flap_l", "flap_b", "inner", "lining", "rim", "glass", "pad", "console", "steel", "dark", "gun", "jet", "flame", "beacon"]
BEVEL = 0.007

TILT, HEIGHT = -13.0, 0.170  # how the landed pod lies: nose down, middle above the ground
# Hinges in the axes of the pod: x, y, z. Angles: landed, falling.
HINGE = {"hatch": (0, -0.440, 0.080), "glass": (0, -0.350, 0.065), "flap_r": (0.185, -0.440, -0.050), "flap_l": (-0.185, -0.440, -0.050), "flap_b": (0, -0.440, -0.150)}
LANDED = {"hatch": 101.0, "glass": 56.0, "flap_r": 74.0, "flap_l": 74.0, "flap_b": 0.0}
FALLING = {"hatch": 72.0, "glass": 0.0, "flap_r": 72.0, "flap_l": 72.0, "flap_b": 72.0}
DROOP = 12.0
SHELLS = ("hatch", "flap_r", "flap_l", "flap_b")
THICK = 0.055


def opened(name, angle, droop=0.0):
    """Turn of a lid around its hinge as a matrix."""
    from mathutils import Matrix

    def r(a, axis):
        return Matrix.Rotation(math.radians(a), 3, axis)

    if name == "flap_r":
        return r(droop, "Y") @ r(-angle, "Z")
    if name == "flap_l":
        return r(-droop, "Y") @ r(angle, "Z")
    return r(-angle if name == "flap_b" else angle, "X")


def degrees(m):
    return tuple(math.degrees(a) for a in m.to_euler("XYZ"))


def tub(b):
    from asset_lib import rect

    y = -0.075
    # Belly, chine, rail that stands out, rim, and down to the floor of the berth.
    b.loft([rect(0, y, -0.150, 0.085, 0.330, 0.04), rect(0, y, -0.105, 0.150, 0.365, 0.05), rect(0, y, -0.030, 0.165, 0.375, 0.05), rect(0, y, -0.024, 0.182, 0.375, 0.05),
            rect(0, y, 0.050, 0.182, 0.375, 0.05), rect(0, y, 0.062, 0.170, 0.365, 0.05), rect(0, y, 0.062, 0.128, 0.310, 0.03), rect(0, y, -0.050, 0.120, 0.300, 0.03)],
           ["tub", "tub", "tub", "tub", "rim", "rim", "inner"], top="inner")
    # Ports of the two guns, in front of the rail.
    for s in (-1, 1):
        b.tube([(0.196 * s, 0.170, 0.008), (0.196 * s, 0.330, 0.004)], 0.042, 8, "dark", cap=True)


def nose(b):
    def sec(y, w, low, top):
        h = top - low
        half = [(0.42 * w, low), (0.86 * w, low + 0.17 * h), (w, low + 0.45 * h), (0.93 * w, low + 0.68 * h), (0.42 * w, top)]
        return [(x, y, z) for x, z in [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]]

    b.loft([sec(0.255, 0.180, -0.150, 0.130), sec(0.345, 0.186, -0.154, 0.146), sec(0.480, 0.132, -0.128, 0.078), sec(0.600, 0.066, -0.092, 0.006), sec(0.655, 0.024, -0.066, -0.032)],
           ["nose", "nose", "nose", "nose"], floor=True)


def berth(b):
    # Quilted bed with a raised head end, the console behind it.
    rolls = [(-0.215, 0.074, 0.010), (-0.195, 0.096, 0.036), (-0.060, 0.100, 0.016), (0.120, 0.098, 0.002), (0.225, 0.090, -0.012)]
    with solid(b):
        b.loft([[(-w, y, -0.060), (w, y, -0.060), (w, y, top - 0.045), (0.55 * w, y, top), (-0.55 * w, y, top), (-w, y, top - 0.045)] for y, w, top in rolls], "pad")
    b.box((0, -0.300, 0.030), (0.215, 0.115, 0.170), "console", taper=0.014)


def tail(b):
    from asset_lib import rect_y

    b.loft([rect_y(0, -0.505, -0.030, 0.125, 0.105, 0.035), rect_y(0, -0.440, -0.030, 0.170, 0.130, 0.040)], "steel", cap=True)
    with b.at(loc=(0, -0.495, -0.030), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.085, 0, "steel"), (0.108, 0.075, "steel"), (0.084, 0.075, "dark"), (0.062, 0.015, "jet"), (0, 0.015, "jet")], 12)
    # Hinges.
    for name in SHELLS:
        x, y, z = HINGE[name]
        with b.at(loc=(x, y - 0.010, z), rot=(0, 90, 0) if name in ("hatch", "flap_b") else (0, 0, 0)):
            b.lathe((0, 0, 0), [(0, -0.085, "dark"), (0.040, -0.085, "dark"), (0.040, 0.085, "dark"), (0, 0.085, "dark")], 8)


def plate(b, rows, thick, part, inner, rim):
    """Curved plate along +Y. rows: (y, [(x, z), ...]), the outer side; the inner one lies `thick` towards the middle of the pod."""
    from mathutils import Vector

    rings = []
    for y, pts in rows:
        back = []
        for i, p in enumerate(pts):
            a, c = Vector(pts[max(i - 1, 0)]), Vector(pts[min(i + 1, len(pts) - 1)])
            d = (c - a).normalized()
            n = Vector((-d.y, d.x))
            n = n if n.dot(-Vector(p)) > 0 else -n
            back.append((p[0] + n.x * thick, p[1] + n.y * thick))
        rings.append([(x, y, z) for x, z in pts] + [(x, y, z) for x, z in back[::-1]])
    m = len(rows[0][1])
    with solid(b):
        rowsv = [[b.bm.verts.new(p) for p in ring] for ring in rings]
        for lo, hi in zip(rowsv, rowsv[1:]):
            for i in range(2 * m):
                j = (i + 1) % (2 * m)
                b.face((lo[i], lo[j], hi[j], hi[i]), part if i < m - 1 else rim if i in (m - 1, 2 * m - 1) else inner)
                if i in (0, m - 1, m, 2 * m - 1):
                    b._seam(lo[i], hi[i])
        for ring in (rowsv[0], rowsv[-1]):
            for i in range(m - 1):
                b.face((ring[i], ring[i + 1], ring[2 * m - 2 - i], ring[2 * m - 1 - i]), rim)
                b._seam(ring[i], ring[i + 1])
                b._seam(ring[2 * m - 1 - i], ring[2 * m - 2 - i])


def arc(name, y, k=1.0, inwards=0.0):
    """Outer side of a closed shell at y; k: width, inwards: towards the middle of the pod."""
    d = inwards
    if name == "hatch":
        return y, [(0.198 * k, 0.085 - 0.4 * d), (0.165 * k, 0.175 - d), (0.075 * k, 0.228 - d), (-0.075 * k, 0.228 - d), (-0.165 * k, 0.175 - d), (-0.198 * k, 0.085 - 0.4 * d)]
    if name == "glass":
        return y, [(0.160 * k, 0.066), (0.138 * k, 0.122 - d), (0.062 * k, 0.158 - d), (-0.062 * k, 0.158 - d), (-0.138 * k, 0.122 - d), (-0.160 * k, 0.066)]
    if name == "flap_b":
        return y, [(-0.150 * k, -0.165 + d), (-0.075 * k, -0.215 + d), (0.075 * k, -0.215 + d), (0.150 * k, -0.165 + d)]
    return y, [(0.205 - d, -0.050 - 0.140 * k), (0.250 - d, -0.050 - 0.070 * k), (0.250 - d, -0.050 + 0.070 * k), (0.205 - d, -0.050 + 0.140 * k)]


def shell(b, name):
    """One closed shell in the axes of the pod; its tip bends in, so that it curves forwards when it is out."""
    if name == "glass":
        plate(b, [arc(name, -0.350, 0.90, 0.010), arc(name, -0.180), arc(name, 0.090), arc(name, 0.262, 0.74, 0.045)], 0.030, "glass", "glass", "steel")
        return
    rows = [(-0.440, 0.80, 0.015), (-0.330, 1.0, 0.0), (0.020, 0.98, 0.0), (0.270, 0.70, 0.075)]
    with b.at(mirror=name == "flap_l"):
        plate(b, [arc("flap_r" if name == "flap_l" else name, *row) for row in rows], THICK, name, "lining", "rim")


def shape(b, variant):
    with b.at(loc=(0, 0, HEIGHT), rot=(TILT, 0, 0)):
        b.bone = "hull"
        tub(b)
        nose(b)
        berth(b)
        tail(b)
        b.bone = "beacon"
        b.lathe((0, -0.300, 0.112), [(0.034, 0, "beacon"), (0.028, 0.024, "beacon"), (0, 0.036, "beacon")], 8)
        b.bone = "gun"
        for s in (-1, 1):
            b.tube([(0.196 * s, 0.320, 0.004), (0.196 * s, 0.460, 0.000)], 0.027, 8, "gun", cap=True)
        b.bone = "flame"
        with b.at(loc=(0, -0.505, -0.030), rot=(90, 0, 0)):
            b.lathe((0, 0, 0), [(0.060, 0, "flame"), (0.082, 0.110, "flame"), (0.050, 0.260, "flame"), (0, 0.420, "flame")], 8)
        for name, h in HINGE.items():
            b.bone = name
            droop = DROOP if name in ("flap_r", "flap_l") else 0
            with b.at(loc=h, rot=degrees(opened(name, LANDED[name], droop))):
                with b.at(loc=[-c for c in h]):
                    shell(b, name)


def world(p):
    """Point of the pod in the axes of the model."""
    a = math.radians(TILT)
    x, y, z = p
    return x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a) + HEIGHT


JOINTS = {"hull": (None, (0, 0, HEIGHT)), "gun": ("hull", world((0, 0.30, 0.0))), "beacon": ("hull", world((0, -0.300, 0.100))), "flame": ("hull", world((0, -0.480, -0.030))),
          **{n: ("hull", world(h)) for n, h in HINGE.items()}}


def swing(name, angle, droop=0.0):
    """Turn of the bone that brings a lid from its landed place to this angle."""
    from mathutils import Matrix

    lie = Matrix.Rotation(math.radians(TILT), 3, "X")
    rest = opened(name, LANDED[name], DROOP if name in ("flap_r", "flap_l") else 0)
    return (0, 0, 0), degrees(lie @ opened(name, angle, droop) @ rest.inverted() @ lie.inverted())


def sized(k):
    return (0, 0, 0), (0, 0, 0), (max(k, 0.001),) * 3


def idle(t):
    # The glass lid still sways a little on its springs.
    return {"glass": swing("glass", LANDED["glass"] + 0.8 * math.sin(math.tau * t)), "beacon": sized(1.0 if (2 * t) % 1 < 0.20 else 0.02), "flame": sized(0)}


def falling(t, on):
    a = math.tau * t
    out = {n: swing(n, FALLING[n] + (2.5 * math.sin(3 * a + i * 1.7) if n != "glass" else 0)) for i, n in enumerate(HINGE)}
    out["beacon"] = sized(1.0 if on else 0.02)
    out["flame"] = sized(0.92 + 0.12 * math.sin(7 * a) + 0.06 * math.sin(11 * a + 1))
    return out


def move(t):
    a = math.tau * t
    shake = (0.006 * math.sin(3 * a), 0.006 * math.sin(5 * a + 1), 0.55 + 0.008 * math.sin(4 * a))
    return {**falling(t, (2 * t) % 1 < 0.25), "hull": (shake, (-45 - TILT + 0.8 * math.sin(3 * a + 1), 1.2 * math.sin(2 * a), 0))}


def fire(t):
    """The two guns beside the nose fire bursts on the way down."""
    kick = min(1, t * 6) * (1 - t)
    burst = 0.5 + 0.5 * math.cos(t * 8 * math.tau)
    turn = math.radians(-45 - TILT)
    back = 0.050 * kick * burst
    return {**falling(t, t < 0.2), "gun": ((0, -back * math.cos(math.radians(TILT)), -back * math.sin(math.radians(TILT))), (0, 0, 0)),
            "hull": ((0, -0.012 * kick * math.cos(turn), 0.55 + 0.012 * kick), (-45 - TILT + 1.2 * kick * burst, 0, 0))}


CLIPS = {"idle": (3.0, idle), "move": (1.0, move), "fire": (0.6, fire)}


# --- Paint. Materials, seams and wear from materials.py and materials_gdi.py; here only the layout.

WARM, RED, GREEN = ((0.97, 0.93, 0.84), (0.62, 0.55, 0.41)), ((0.62, 0.08, 0.05), (0.42, 0.05, 0.03)), ((0.12, 0.55, 0.20), (0.06, 0.34, 0.11))


def field_(t, sel, w):
    """Colour and share of the owner after a pale field of weight w, old and dusty."""
    from paint_lib import mix, noise

    import materials as m
    import numpy as np

    old = m.shade(np.broadcast_to(m.P["gdi_pale"], (int(sel.sum()), 3)), 7.0 + 14 * (noise(t.p[sel], 9, 4, 58) - 0.5))
    w = 0.94 * w * (1 - 0.6 * (noise(t.p[sel], 26, 4, 59) > 0.66))
    return mix(t.col[sel], old, w), t.team[sel] * (1 - w)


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


def stencil(t, sel, text, u, v, high):
    """Pale letters on the hull, worn like the paint below them."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    ink = 0.96 * stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(0.12, 0.22, noise(t.p[sel], 24, 3, 55))
    t.col[sel] = mix(t.col[sel], m.shade(m.P["gdi_pale"][None], 44)[0], ink)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), ink)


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
    m.flakes(t, ours & flaking, k=0.30, size=0.40)
    m.flakes(t, painted & (t.team > 0.5), k=0.22, size=0.40)
    m.weathered(t, painted & (t.team > 0.5))
    # Chamfers stay calm: streaks side by side on them look like corrugated iron.
    calm, before = painted & (np.abs(t.n[:, 2]) > 0.3) & (np.abs(t.n[:, 2]) < 0.93), t.col.copy()
    wear(t)
    t.col[calm] = before[calm] + 0.35 * (t.col[calm] - before[calm])
    nicks(t, flaking, 60, 0.3)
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
TONES = (("nose tub", "all", -10, 1.14), ("hatch flap_r flap_l flap_b", "all", -8, 1.12), ("rim", "all", -10, 1.10))


def pod_axes(t):
    """Every texel in the axes of the pod with all lids shut: place, normal, and which lid it is on."""
    import numpy as np

    def rot(a, axis):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return np.array({"X": ((1, 0, 0), (0, c, -s), (0, s, c)), "Y": ((c, 0, s), (0, 1, 0), (-s, 0, c)), "Z": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[axis], np.float32)

    q, n = ((t.p - np.array((0, 0, HEIGHT), np.float32)) @ rot(TILT, "X")).astype(np.float32), t.n @ rot(TILT, "X")
    turns = {"hatch": rot(LANDED["hatch"], "X"), "glass": rot(LANDED["glass"], "X"), "flap_r": rot(DROOP, "Y") @ rot(-LANDED["flap_r"], "Z"), "flap_l": rot(-DROOP, "Y") @ rot(LANDED["flap_l"], "Z"),
             "flap_b": rot(-LANDED["flap_b"], "X")}
    # Rims and linings belong to the lid whose closed place they fall into.
    lid = np.zeros(len(q), int)
    out, on = q.copy(), n.copy()
    for i, (name, r) in enumerate(turns.items()):
        shut = (q - HINGE[name]) @ r + HINGE[name]
        ax, y, z = np.abs(shut[:, 0]), shut[:, 1], shut[:, 2]
        long = (y > -0.46) & (y < 0.29)
        near = {"hatch": long & (z > 0.02) & (z < 0.24) & (ax < 0.21), "glass": long & (z > 0.03) & (z < 0.17) & (ax < 0.17), "flap_b": long & (z < -0.09) & (z > -0.23) & (ax < 0.16)}
        near = near.get(name, long & (z > -0.21) & (z < 0.11) & (np.abs(shut[:, 0] - (0.2 if name == "flap_r" else -0.2)) < 0.07))
        s = t[name] | (t["steel" if name == "glass" else "rim lining"] & near & (lid == 0))
        if name == "flap_b":  # shut at rest, so it could be the tub's rim
            s &= z < -0.10
        out[s], on[s], lid[s] = shut[s], (n @ r)[s], i + 1
    return out, on, lid


def layout(t):
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    q, n, lid = pod_axes(t)
    x, y, z = q.T
    ax, side = np.abs(x), np.sign(x)

    # Tub: rail with dark hoops, number; pale rim, teal walls inside.
    s = t["tub"]
    m.coat(t, s, "gdi_main", 6)
    f = s & (z > -0.028) & (np.abs(n[:, 0]) > 0.6)
    m.plates(t, f, y[f], z[f], [(-9, -0.215, -9, 9, "gdi_main", 9), (-0.215, 0.065, -9, 9, "gdi_light", 5), (0.065, 9, -9, 9, "gdi_main", 9)], "flap")
    stencil(t, f, "GDI 01", (y[f] + 0.075) * side[f], z[f] - 0.012, 0.050)
    f = s & (z < -0.028)
    m.coat(t, f, "gdi_dark", 4)
    m.coat(t, t["rim"], "gdi_light", 4)
    s = t["inner"]
    m.coat(t, s, "machinery", 6)
    t.col[s] = mix(t.col[s], rgb(52, 84, 78), 0.6)
    # Nose: the owner's collar, joints between its facets, a dark burnt tip, two lamps.
    s = t["nose"]
    m.coat(t, s, "gdi_light", 5)
    m.plates(t, s, y[s], z[s], [(-9, 0.340, -9, 9, "gdi_light", 4), (0.340, 0.485, -9, 9, "gdi_light", 7), (0.485, 9, -9, 9, "gdi_main", 6)], "vehicle")
    m.coat(t, s & (y > 0.260) & (y < 0.420), "team")
    m.seam(t, s, y[s] - 0.420, "flap")
    f = s & (n[:, 2] > 0.4)
    emblem(t, f, x[f], (y[f] - 0.350) * 1.1, 0.115)

    # Shells: outside a frame of hull paint round a field of the owner's, a dark joint across; ribbed pale lining inside.
    for i, name in enumerate(SHELLS):
        s = t[name]
        m.coat(t, s, "gdi_main", 7)
        across = x if name in ("hatch", "flap_b") else z + 0.050
        f = s & (np.abs(across) < (0.125 if name in ("hatch", "flap_b") else 0.095)) & (y > -0.330) & (y < 0.110)
        m.coat(t, f, "team")
        m.seam(t, s, np.minimum(np.abs(y[s] + 0.330), 9), "flap")
        m.darken(t, s, 30 * step(0.022, 0.016, np.abs(y[s] - 0.130)))
        edge = 0.125 if name in ("hatch", "flap_b") else 0.095
        m.seam(t, s, np.where((y[s] > -0.33) & (y[s] < 0.11), np.abs(across[s]) - edge, 9), "flap")
        m.vent(t, f, across[f], y[f], (-0.055, 0.055, -0.300, -0.210), 0.022, 0.020)
        if name == "hatch":
            g = f & (n[:, 2] > 0.8)
            emblem(t, g, -x[g], y[g] + 0.060, 0.130)
    s = t["lining"]
    m.coat(t, s, "steel_light", -22)
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["gdi_sand"], (int(s.sum()), 3)), 16), 0.7)
    m.darken(t, s, 11 * step(0.34, 0.42, np.abs((y[s] / 0.140) % 1 - 0.5)))
    m.darken(t, s, 28 * step(0.022, 0.016, np.abs(y[s] - 0.130)))
    # Teal glass in a steel frame: two bars along it, hoops across.
    s = t["glass"]
    p = q[s]
    shine = step(0.40, 0.75, noise(p * np.array((1, 0.5, 1), np.float32), 7, 3, 35) + 0.2 * np.abs(n[s, 2]))
    t.col[s] = mix(rgb(20, 44, 48), rgb(80, 116, 118), shine)
    t.rough[s], t.metal[s], t.team[s] = 0.24, 0.0, 0.0
    bar = np.minimum(np.abs(ax[s] - 0.066), np.min([np.abs(y[s] - v) for v in (-0.335, -0.180, -0.045, 0.090, 0.250)], axis=0))
    bar = np.minimum(bar, np.abs(z[s] - 0.066))
    k = step(0.013, 0.009, bar)
    t.col[s] = mix(t.col[s], m.shade(m.P["steel_dark"][None], -14)[0], k)
    t.rough[s] = mix(t.rough[s], np.float32(0.5), k)
    m.darken(t, s, 10 * step(0.022, 0.013, bar) * (1 - k))
    # Quilted olive berth, console with a lit screen, slats below it.
    s = t["pad"]
    t.col[s] = mix(rgb(82, 80, 48), rgb(112, 106, 66), noise(q[s], 30, 3, 31))
    t.rough[s], t.metal[s], t.team[s] = 0.92, 0.0, 0.0
    m.darken(t, s, 16 * line(y[s], 0.062, 0.016))
    s = t["console"]
    m.coat(t, s, "machinery", 10)
    t.col[s] = mix(t.col[s], rgb(58, 86, 82), 0.5)
    f = s & (n[:, 1] > 0.6)
    m.vent(t, f, x[f], z[f], (-0.070, 0.070, -0.010, 0.050), 0.016, 0.014)
    f = s & (n[:, 2] > 0.7)
    m.darken(t, f, 14 * step(0.004, 0.0, np.maximum(np.abs(x[f]) - 0.085, np.abs(y[f] + 0.300) - 0.040)))
    lens(t, f, np.abs(x[f]) - 0.060, y[f] + 0.300, (0.022, 0.028), (0.30, 0.62, 0.52), (0.14, 0.44, 0.34))
    # Tail, engine, hinges, guns.
    s = t["steel"] & (lid == 0)
    m.coat(t, s, "steel_dark", -14)
    s = t["steel"] & (lid > 0)
    m.coat(t, s, "steel_dark", -6)
    m.coat(t, t["dark"], "machinery", -4)
    m.coat(t, t["gun"], "steel_dark", -24)
    s = t["gun"] & (n[:, 1] > 0.8)
    m.darken(t, s, 30 * step(0.017, 0.013, np.hypot(ax[s] - 0.196, z[s])))
    s = t["jet"]
    m.coat(t, s, "gap")
    t.glow[s] = rgb(120, 46, 14)
    s = t["flame"]
    far = np.clip((-0.505 - y[s]) / 0.42, 0, 1)
    t.col[s] = mix(np.broadcast_to(rgb(255, 214, 140), (int(s.sum()), 3)), rgb(214, 86, 22), step(0.0, 0.8, far))
    t.glow[s] = mix(np.broadcast_to(rgb(255, 206, 130), (int(s.sum()), 3)), rgb(190, 62, 12), step(0.0, 0.8, far))
    t.rough[s], t.metal[s], t.team[s] = 0.9, 0.0, 0.0
    s = t["beacon"]
    m.coat(t, s, "gdi_red")
    t.col[s], t.glow[s] = rgb(200, 34, 22), rgb(220, 36, 20)


def soil(t):
    """Scorched on the way down: nose, edges of the shells, round the engine; earth where it stuck in the ground."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    q, _, lid = pod_axes(t)
    ragged = noise(q * np.array((1, 0.45, 1), np.float32), 9, 4, 33) - 0.5
    s = t["nose"]
    burnt = step(0.44, 0.66, q[s, 1] + 0.16 * ragged[s])
    t.col[s] = mix(t.col[s], m.P["soot"], 0.80 * burnt)
    t.team[s] *= 1 - burnt
    s = t["hatch flap_r flap_l flap_b"]
    m.darken(t, s, 16 * step(0.14, 0.30, q[s, 1] + 0.16 * ragged[s]))
    s = t["tub"] & (lid == 0)
    m.darken(t, s, 16 * step(-0.05, -0.16, q[s, 2] + 0.08 * ragged[s]) + 12 * step(-0.34, -0.48, q[s, 1] + 0.10 * ragged[s]))
    sel = t["nose tub"] & (t.p[:, 2] < 0.16)
    caked_mud(t, sel, 0.42 * step(0.12, 0.02, t.p[sel][:, 2]), 80, None, None, 0.30)


def wear(t):
    import numpy as np

    for i, (part, k) in enumerate((("nose", 0.8), ("tub", 0.9), ("hatch", 0.8), ("flap_r flap_l", 0.8), ("rim", 0.6))):
        s = t[part]
        hull_wear(t, s, 200 + 30 * i, np.full(int(s.sum()), 0.6, np.float32), 0.6 * k)
    s = t["tub"] & (np.abs(t.n[:, 2]) < 0.35)
    rain_runs(t, s, np.maximum(HEIGHT + 0.10 - t.p[s][:, 2], 0), 0.35, 340, 0.12)
    for i, (part, streak, dark) in enumerate((("steel", 0.4, 0.5), ("gun", 0.2, 0.3))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


def paint(t, variant):
    dress(t, layout, "nose tub hatch flap_r flap_l flap_b rim", "steel gun dark lining", TONES, wear, soil)
