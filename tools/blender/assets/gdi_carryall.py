"""Orca Carryall, 3.05 m long and 2.25 m wide. Front is +Y.

Shapes after Westwood's renders (ca_01 to ca_05): a fat spine, a bulbous cabin with a dark blunt nose and a round open chin, four deep fans with
fins (the front pair on broad stubs, the rear pair on tubes), shells with intakes and three exhaust elbows on each side of the spine, a big
round-ended fin with a fan across it over a deep tail block, a fluted dark cone with four jointed claws, legs with long flat shoes. Places and
sizes after the voxel model (TRNSPORT, 0.059 m per voxel); as there the shells, the chin and the fins of the fans are the owner's. The load
hangs from CarryallComponent, its ground 0.8 m below this model's: the claws reach down beside its deck, outside x = +-0.45."""
import math

from kit import prune, solid
from materials_gdi import bare_steel, black_openings, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_carryall"
FOLDER = "aircraft/gdi"
ART = "aircraft/gdi_carryall_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
SHARP = 30
PARTS = ["hull", "cabin", "nose", "chin", "belly", "shell", "steel", "dark", "lip", "duct", "blade", "hub", "cone", "arm", "ram",
         "pipe", "hot", "jack", "shoe", "rib", "ring", "lamp", "red", "stub", "fin"]
BEVEL = 0.008
FANS = {"fl": (-0.615, 0.815, 0.755), "fr": (0.615, 0.815, 0.755), "rl": (-0.745, -1.065, 0.715), "rr": (0.745, -1.065, 0.715)}
FAN_R, TAIL_FAN, TAIL_R = 0.350, (0, -1.340, 0.895), 0.150
FIN = 0.095  # half thickness of the fin
MID = -0.060  # middle of the grapple along the body
CLAWS = (46, 134, 226, 314)
STEP = 16  # degrees per frame of a fan: ten blades, so less than 18


def ring(y, half):
    """Mirrored outline for a loft towards +Y; half: (x, z) on the right side from the bottom up."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y, z) for x, z in pts]


def block(b, rows, part, cut=0.03, **kw):
    """Loft towards +Y through rectangles with cut corners: (y, x middle, z middle, half width, half height[, cut])."""
    from asset_lib import rect_y

    b.loft([rect_y(cx, y, cz, hx, hz, (c or [cut])[0]) for y, cx, cz, hx, hz, *c in rows], part, **kw)


def rect_x(x, cy, cz, hy, hz, cut=0.02):
    """Outline for a loft towards +X."""
    from asset_lib import rect

    return [(x, u, v) for u, v, _ in rect(cy, cz, 0, hy, hz, cut)]


def drum(b, at, r, half, part, segs=8, axis="x"):
    """Joint: a short round bolt across the axis."""
    d = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    b.tube([[c - e * half for c, e in zip(at, d)], [c + e * half for c, e in zip(at, d)]], r, segs, part, cap=True)


def leg(b, top, ankle, brace, toe, heel):
    """Strong strut with a brace behind it, on an ankle over a long flat shoe; thicker downwards."""
    x, y, _ = ankle
    b.beam(top, ankle, 0.120, 0.130, "jack")
    b.beam(brace, (x, y + (0.05 if brace[1] > y else -0.05), 0.150), 0.085, 0.085, "steel")
    drum(b, ankle, 0.066, 0.078, "steel", 6)
    f = lambda y0, y1, w, z: [(x - w, y + y0, z), (x + w, y + y0, z), (x + w, y + y1, z), (x - w, y + y1, z)]  # noqa: E731
    b.loft([f(-heel, toe, 0.092, 0), f(-heel, toe, 0.092, 0.040), f(-heel + 0.09, toe - 0.12, 0.066, 0.085)], "shoe")


def cabin(b):
    b.loft([ring(0.400, [(0.100, 0.500), (0.172, 0.570), (0.188, 0.720), (0.140, 0.835), (0.062, 0.876)]),
            ring(0.700, [(0.120, 0.400), (0.235, 0.490), (0.255, 0.690), (0.190, 0.838), (0.090, 0.896)]),
            ring(1.060, [(0.130, 0.370), (0.245, 0.455), (0.262, 0.660), (0.195, 0.805), (0.105, 0.862)]),
            ring(1.350, [(0.105, 0.385), (0.200, 0.445), (0.215, 0.600), (0.166, 0.682), (0.094, 0.704)])], "cabin", floor=False, cap=False)
    b.loft([ring(1.342, [(0.110, 0.400), (0.208, 0.452), (0.225, 0.603), (0.174, 0.694), (0.096, 0.718)]),
            ring(1.415, [(0.105, 0.405), (0.198, 0.455), (0.214, 0.592), (0.165, 0.682), (0.092, 0.704)]),
            ring(1.520, [(0.074, 0.450), (0.138, 0.480), (0.148, 0.566), (0.112, 0.622), (0.066, 0.636)])], "nose", floor=False)
    # Round chin, open in front.
    with b.at(loc=(0, 0.740, 0.440), rot=(-94, 0, 0), scale=(1.28, 1, 1)):
        b.lathe((0, 0, 0), [(0.085, 0.020, "chin"), (0.160, 0.230, "chin"), (0.166, 0.560, "chin"), (0.142, 0.665, "lip"), (0.112, 0.645, "duct"), (0.100, 0.470, "duct"), (0, 0.470, "duct")], 10)


def spine(b):
    def r(y, low, high, w):
        h = high - low
        return ring(y, [(w * 0.50, low), (w * 0.92, low + 0.24 * h), (w, low + 0.55 * h), (w * 0.72, low + 0.86 * h), (w * 0.30, high)])

    b.loft([r(-0.860, 0.560, 0.840, 0.145), r(-0.050, 0.550, 0.908, 0.190), r(0.300, 0.535, 0.902, 0.198), r(0.560, 0.480, 0.882, 0.196)], "hull", floor=False, cap=False)
    with b.at(mirror=True):
        flank(b)
    flank(b)
    b.prism([(-0.030, 0.310, 0.890), (0.030, 0.310, 0.890), (0.030, 0.480, 0.880), (-0.030, 0.480, 0.880)],
            [(-0.026, 0.290, 1.010), (0.026, 0.290, 1.010), (0.026, 0.370, 1.010), (-0.026, 0.370, 1.010)], "dark")


def flank(b):
    # Shells: the rear one overlaps the front one, which has an intake.
    block(b, [(-0.600, 0.180, 0.710, 0.034, 0.034, 0.012), (-0.420, 0.215, 0.735, 0.090, 0.090), (-0.060, 0.236, 0.760, 0.110, 0.124, 0.045), (0.060, 0.232, 0.763, 0.098, 0.110, 0.042)], "shell", floor=False)
    block(b, [(0.050, 0.226, 0.755, 0.086, 0.094, 0.035), (0.440, 0.217, 0.740, 0.072, 0.072, 0.028),
              (0.448, 0.217, 0.740, 0.050, 0.050, 0.02), (0.330, 0.217, 0.740, 0.050, 0.050, 0.02)], ["shell", "lip", "duct"], floor=False)
    for y in (-0.190, -0.345, -0.500):
        x = 0.318 + 0.10 * (y + 0.19)
        b.tube([(0.200, y, 0.728), (x + 0.036, y, 0.726), (x + 0.062, y, 0.628)], [0.050, 0.054, 0.054], 6, "pipe")
        b.face([b.bm.verts.new((x + 0.062 + 0.054 * math.cos(math.tau * k / 6), y - 0.054 * math.sin(math.tau * k / 6), 0.630)) for k in range(6)], "hot")
    # Upright jack with its bright rod.
    b.tube([(0.372, -0.040, 0.800), (0.372, -0.040, 0.590)], 0.050, 6, "jack", cap=True)
    b.tube([(0.372, -0.040, 0.600), (0.372, -0.040, 0.480)], 0.032, 6, "ram", cap=True)
    # Landing light: a dark box with its lens in front. Broad stub of the front fan, tube of the rear one.
    b.box((0.212, 1.255, 0.400), (0.100, 0.180, 0.095), "lamp", floor=True, taper=0.008)
    b.loft([rect_x(0.170, 0.780, 0.755, 0.230, 0.080, 0.035), rect_x(0.360, 0.805, 0.755, 0.170, 0.066, 0.03)], "stub", floor=False, cap=False)
    b.tube([(0.080, -1.065, 0.715), (0.300, -1.065, 0.715)], 0.118, 8, "stub")
    b.tube([(0.300, -1.065, 0.715), (0.440, -1.065, 0.715)], 0.092, 8, "stub")
    b.face([b.bm.verts.new((0.300, -1.065 + 0.118 * math.cos(math.tau * k / 8), 0.715 + 0.118 * math.sin(math.tau * k / 8))) for k in range(8)], "stub")
    leg(b, (0.190, 0.950, 0.500), (0.315, 0.970, 0.105), (0.170, 0.720, 0.480), 0.300, 0.150)
    leg(b, (0.150, -1.140, 0.420), (0.270, -1.000, 0.105), (0.110, -1.230, 0.500), 0.290, 0.210)


def tail(b):
    cy, cz = TAIL_FAN[1:]
    arc = [(cy + 0.182 * math.cos(math.radians(a)), cz + 0.182 * math.sin(math.radians(a))) for a in (50, 85, 120, 155, 185)]
    outline = [(-1.290, 0.420), (-0.760, 0.540), (-0.700, 0.740), (-0.800, 0.862)] + arc + [(-1.500, 0.620)]
    my, mz = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    thin = [(my + (y - my) * 0.93, mz + (z - mz) * 0.93) for y, z in outline]
    b.loft([[(x, y, z) for y, z in line] for x, line in ((-FIN, thin), (-FIN + 0.032, outline), (FIN - 0.032, outline), (FIN, thin))], "fin")
    for turn in (90, -90):
        with b.at(loc=TAIL_FAN, rot=(0, turn, 0)):
            r = TAIL_R
            b.lathe((0, 0, 0), [(r * 1.06, FIN - 0.006, "lip"), (r * 1.02, FIN + 0.040, "lip"), (r * 0.86, FIN + 0.032, "duct"), (r * 0.82, FIN + 0.003, "duct"), (0, FIN + 0.003, "duct")], 8)
    # Deep block under it, with six red lamps on its slanting front.
    b.loft([ring(-1.340, [(0.090, 0.330), (0.145, 0.360), (0.155, 0.520), (0.090, 0.700)]), ring(-1.180, [(0.125, 0.255), (0.195, 0.295), (0.205, 0.560), (0.105, 0.780)]),
            ring(-0.950, [(0.130, 0.275), (0.200, 0.315), (0.210, 0.600), (0.130, 0.780)]), ring(-0.700, [(0.095, 0.550), (0.150, 0.590), (0.165, 0.700), (0.110, 0.790)])], "belly", floor=True)


def grapple(b):
    b.tube([(0, MID, 0.470), (0, MID, 0.580)], 0.075, 8, "ram")
    b.lathe((0, MID, 0), [(0, 0.355, "cone"), (0.310, 0.388, "cone"), (0.305, 0.412, "cone"), (0.115, 0.500, "cone"), (0.075, 0.505, "ram")], 10)
    for a in CLAWS:
        with b.at(loc=(0, MID, 0), rot=(0, 0, a)):
            # Bracket standing on the rim, shoulder, upper link with a rod below it.
            b.prism([(0.200, -0.062, 0.400), (0.330, -0.062, 0.400), (0.330, 0.062, 0.400), (0.200, 0.062, 0.400)],
                    [(0.262, -0.052, 0.535), (0.330, -0.052, 0.535), (0.330, 0.052, 0.535), (0.262, 0.052, 0.535)], "arm")
            b.loft([rect_x(0.290, 0, 0.454, 0.06, 0.056, 0), rect_x(0.590, 0, 0.432, 0.050, 0.046, 0)], "arm")
            b.tube([(0.330, 0, 0.375), (0.600, 0, 0.320)], 0.032, 5, "ram")
            drum(b, (0.592, 0, 0.428), 0.066, 0.076, "steel", 6, "y")
            # Lower link and the claw, bent in under the cargo.
            w = lambda x0, x1, z, h, s: [(x0, -h, z), (x1, -h, z + s), (x1, h, z + s), (x0, h, z)]  # noqa: E731
            with solid(b):
                b.loft([w(0.545, 0.640, 0.420, 0.056, 0), w(0.592, 0.680, 0.165, 0.050, 0.015)], "arm")
                b.loft([w(0.580, 0.692, 0.175, 0.060, 0.015), w(0.584, 0.686, 0.105, 0.056, 0.02), w(0.520, 0.570, 0.022, 0.030, 0.0)], "steel")


def pod(b, at):
    with b.at(loc=at):
        r = FAN_R
        b.lathe((0, 0, 0), [(r * 0.955, -0.130, "ring"), (r, 0.060, "ring"), (r * 0.955, 0.112, "lip"), (r * 0.850, 0.098, "duct"), (r * 0.800, -0.010, "duct"), (0, -0.010, "duct")], 12)
        for k in range(6):
            b.ridge((0, 0, 0), 30 + 60 * k, 0.084, [(r + 0.070, -0.175), (r + 0.002, 0.092)], [(r * 0.90, -0.175), (r * 0.95, 0.092)], "rib")


def fan_blades(b, r, z, count, pitch, hub, high):
    """Turning part around the origin: twisted blades and a hub."""
    for k in range(count):
        a, w = math.tau * k / count, math.pi / count * 0.62
        rim = ((hub * 0.9, -w * 1.5, -1), (r, -w, -0.55), (r, w, 0.55), (hub * 0.9, w * 1.5, 1))
        b.face([b.bm.verts.new((q * math.cos(a + turn), q * math.sin(a + turn), z + rise * pitch)) for q, turn, rise in rim], "blade")
    b.lathe((0, 0, z), [(hub, -high * 0.4, "hub"), (hub * 0.90, high * 0.75, "hub"), (0, high * 1.08, "hub")], 6)


def shape(b, variant):
    b.bone = "hull"
    cabin(b)
    spine(b)
    tail(b)
    b.bone = "beacon"
    b.lathe((0, 0.060, 0.900), [(0.044, -0.010, "red"), (0.036, 0.030, "red"), (0, 0.044, "red")], 6)
    b.bone = "grip"
    grapple(b)
    for name, at in FANS.items():
        b.bone = f"pod_{name}"
        pod(b, at)
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            fan_blades(b, FAN_R * 0.815, 0.040, 10, 0.022, 0.088, 0.055)
    b.bone = "fan_t"
    for turn in (90, -90):
        with b.at(loc=TAIL_FAN, rot=(0, turn, 0)):
            fan_blades(b, TAIL_R * 0.84, FIN + 0.016, 10, 0.008, 0.045, 0.022)
    # Seen from below too: aircraft hang over the ground.
    prune(b, keep=["fan_t"] + [f"fan_{n}" for n in FANS], ups=(-35, -10, 10, 32, 60))


JOINTS = {"hull": (None, (0, 0, 0.60)), "beacon": ("hull", (0, 0.060, 0.880)), "grip": ("hull", (0, MID, 0.560)), "fan_t": ("hull", TAIL_FAN),
          **{f"pod_{n}": ("hull", at) for n, at in FANS.items()}, **{f"fan_{n}": (f"pod_{n}", at) for n, at in FANS.items()}}


def fly(t, tilt):
    turn = 360 * 4 * t  # STEP degrees in each of the 90 frames
    pose = {f"fan_{n}": ((0, 0, 0), (0, 0, turn if n in ("fl", "rr") else -turn)) for n in FANS}
    pose |= {f"pod_{n}": ((0, 0, 0), (-tilt, 0, 0)) for n in FANS}
    pose["fan_t"] = ((0, 0, 0), (turn, 0, 0))
    pose["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if (2 * t) % 1 < 0.20 else (0.02, 0.02, 0.02))
    return pose


def idle(t):
    """Also when it stands: the fans run all the time, the grapple hangs still."""
    return fly(t, 0)


def move(t):
    """The grapple lags behind a little; the load hangs from the game's own node and stays level."""
    a = math.tau * t
    return {**fly(t, 14), "hull": ((0, 0, 0.012 * math.sin(a)), (-2.5 + 0.3 * math.sin(a + 1), 0.6 * math.sin(a), 0)),
            "grip": ((0, 0, 0), (2.5 + 0.8 * math.sin(a - 0.8), 0.8 * math.sin(a - 0.8), 0))}


CLIPS = {"idle": (3.0, idle), "move": (3.0, move)}


# --- Paint. Materials, seams and wear from materials.py and materials_gdi.py; here only the layout.

WARM, RED, GREEN = ((0.97, 0.93, 0.84), (0.62, 0.55, 0.41)), ((0.62, 0.08, 0.05), (0.42, 0.05, 0.03)), ((0.12, 0.55, 0.20), (0.06, 0.34, 0.11))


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


def pane(t, sel, d, u, v):
    """Window glass where the distance d is positive, with a streak of sky and a dark rubber line round it."""
    from paint_lib import mix, noise, rgb, step

    import materials as m
    import numpy as np

    k = step(-0.002, 0.002, d)
    streak = noise(np.stack([u + 0.4 * v, u * 0, v * 0], 1).astype(np.float32), 16, 3, 51)
    t.col[sel] = mix(t.col[sel], mix(rgb(12, 17, 21), rgb(74, 90, 98), step(0.60, 0.80, streak)), k)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.30), k)
    m.darken(t, sel, 12 * step(0.014, 0.008, np.abs(d + 0.004)) * (1 - k))


def inwards(u, v, pts):
    """Distance to the border of a convex polygon, positive inside; pts counter-clockwise."""
    import numpy as np

    d = np.full(len(u), 9.0, np.float32)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        w = math.hypot(x1 - x0, y1 - y0)
        d = np.minimum(d, ((x1 - x0) * (v - y0) - (y1 - y0) * (u - x0)) / w)
    return d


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
TONES = (("shell rib chin", "all", -6, 1.04), ("hull fin stub ring cabin", "top", -14, 1.16), ("hull fin stub ring cabin", "side", -15, 1.16), ("belly jack", "all", -7, 1.12), ("nose", "all", -4, 1.05))


def layout(t):
    import materials as m
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side, steep, top = np.abs(x), np.sign(x), np.abs(n[:, 0]) > 0.6, n[:, 2] > 0.6

    # Spine: plates across it, a hatch and a grille on its back.
    s = t["hull"]
    m.plates(t, s, y[s], z[s], [(-9, -0.560, -9, 9, "gdi_main", 4), (-0.560, -0.250, -9, 9, "gdi_light", 0), (-0.250, 0.120, -9, 9, "gdi_main", 7), (0.120, 9, -9, 9, "gdi_light", 3)], "flap")
    f = s & top
    m.hatch(t, f, x[f], y[f], (-0.055, 0.055, -0.500, -0.310), 5, 0.02, seams="flap")
    m.vent(t, f, x[f], y[f], (-0.060, 0.060, 0.150, 0.260), 0.022, 0.018)
    m.hatch(t, f, x[f], y[f], (-0.050, 0.050, -0.770, -0.640), 4, 0.02, seams="flap")
    # Cabin: door, stepped side window, windscreen in two halves, a small pane behind the post.
    s = t["cabin"]
    m.plates(t, s, y[s], z[s], [(-9, 0.760, -9, 9, "gdi_main", 5), (0.760, 1.095, -9, 9, "gdi_light", 3), (1.095, 9, -9, 9, "gdi_main", 7)], "flap")
    f = s & steep & (z < 0.80)
    m.hatch(t, f, y[f], z[f], (0.820, 1.050, 0.475, 0.735), 5, 0.03, seams="flap")
    d = np.minimum(inwards(y[f], z[f], [(1.120, 0.530), (1.335, 0.575), (1.335, 0.660), (1.120, 0.760)]), 9)
    pane(t, f, d, y[f], z[f])
    stencil(t, f, "CA 024", (y[f] - 0.935) * side[f], z[f] - 0.530, 0.056)
    f = s & steep & (z < 0.80) & (y > 0.40)
    m.vent(t, f, y[f], z[f], (0.560, 0.690, 0.590, 0.700), 0.022, 0.018)
    f = s & (n[:, 2] > 0.30) & (z > 0.66)
    half = np.interp(y[f], (1.06, 1.35), (0.225, 0.190))
    d = np.minimum(np.minimum(y[f] - 1.115, 1.332 - y[f]), np.minimum(half - ax[f], ax[f] - 0.013))
    back = np.minimum(np.minimum(y[f] - 0.930, 1.050 - y[f]), np.minimum(ax[f] - 0.120, 0.225 - ax[f]))
    pane(t, f, np.maximum(d, back), x[f], y[f])
    f = s & (n[:, 2] > 0.8)
    m.hatch(t, f, x[f], y[f], (-0.070, 0.070, 0.560, 0.720), 5, 0.02, seams="flap")
    s = t["nose"]
    m.coat(t, s, "gdi_shade", 2)
    m.seam(t, s, y[s] - 1.416, "flap")
    # Chin: the owner's, a ring at its joint; dark inside with the blades of a compressor.
    s = t["chin"]
    m.coat(t, s, "team")
    m.seam(t, s, y[s] - 1.290, "flap")
    m.seam(t, s, y[s] - 1.000, "flap")
    f = s & steep
    m.hatch(t, f, y[f], z[f], (1.060, 1.220, 0.330, 0.430), 5, 0.02, seams="flap")
    m.coat(t, t["lip"], "steel_dark", -14)
    s = t["duct"]
    m.coat(t, s, "gap", -3)
    f = s & (y > 1.1) & (n[:, 1] > 0.7)
    r, a = np.hypot(x[f] / 1.28, z[f] - 0.400), np.degrees(np.arctan2(z[f] - 0.400, x[f]))
    m.darken(t, f, -20 * step(0.0, 0.3, ((a + 260 * r) % 36) / 36 - 0.35) * step(0.100, 0.094, r) - 18 * step(0.034, 0.030, r))

    # Shells: seam, slots on the back, a lid on the side.
    s = t["shell"]
    m.coat(t, s, "team")
    m.seam(t, s, y[s] - 0.190, "flap")
    m.seam(t, s, y[s] + 0.400, "flap")
    f = s & (n[:, 2] > 0.7)
    m.vent(t, f, ax[f], y[f], (0.175, 0.300, -0.300, -0.130), 0.022, 0.020)
    m.hatch(t, f, ax[f], y[f], (0.185, 0.285, 0.230, 0.340), 5, 0.02, seams="flap")
    # Pale exhausts with a red rim and a hot, sooty mouth.
    s = t["pipe"]
    m.coat(t, s, "steel_light", 0)
    f = s & (z < 0.668)
    m.coat(t, f, "steel_dark", -14)
    f = s & (np.abs(z - 0.676) < 0.011)
    t.col[f] = m.shade(np.broadcast_to(m.P["gdi_red"], (int(f.sum()), 3)), 6)
    s = t["hot"]
    m.coat(t, s, "gap")
    t.glow[s] = rgb(120, 44, 14)

    # Fin: letters on it, a joint to the block below; deep block with louvres and six red lamps.
    s = t["fin"]
    m.coat(t, s, "gdi_light", 3)
    f = s & (np.abs(n[:, 0]) > 0.8)
    m.plates(t, f, y[f], z[f], [(-9, 9, 0.700, 9, "gdi_light", 4), (-9, 9, -9, 0.700, "gdi_main", 4)], "flap")
    stencil(t, f, "CA", (y[f] + 1.085) * side[f], z[f] - 0.945, 0.070)
    stencil(t, f, "024", (y[f] + 1.075) * side[f], z[f] - 0.872, 0.056)
    m.seam(t, f, np.hypot(y[f] - TAIL_FAN[1], z[f] - TAIL_FAN[2]) - 0.172, "flap")
    s = t["belly"]
    m.coat(t, s, "gdi_main", -2)
    f = s & steep
    m.plates(t, f, y[f], z[f], [(-9, -0.960, -9, 9, "gdi_main", 2), (-0.960, 9, -9, 9, "gdi_dark", 4)], "flap")
    m.vent(t, f, y[f], z[f], (-1.160, -0.990, 0.420, 0.560), 0.024, 0.020)
    hazard(t, f, y[f] + z[f], step(0.352, 0.346, z[f]) * step(-0.930, -0.940, y[f]), 0.090, 6.0)
    f = s & (n[:, 1] > 0.3) & (y > -0.97)
    m.coat(t, f, "gdi_shade", 0)
    k = np.clip(np.round(x[f] / 0.080), -1, 1)
    for low in (0.380, 0.470):
        r = np.hypot(x[f] - k * 0.080, z[f] - low)
        m.darken(t, f, 20 * step(0.033, 0.029, r))
        lens(t, f, x[f] - k * 0.080, z[f] - low, (0.024, 0.024), *RED)
    f = s & (n[:, 1] < -0.4)
    m.vent(t, f, x[f], z[f], (-0.085, 0.085, 0.555, 0.665), 0.024, 0.020)
    f = s & (n[:, 1] < -0.4) & (z < 0.530)
    m.darken(t, f, 16 * step(0.052, 0.048, np.abs(x[f])) * step(0.034, 0.030, np.abs(z[f] - 0.450)))
    lens(t, f, x[f], z[f] - 0.450, (0.040, 0.022), *RED)

    # Fans: two grooves round the ring, a sooty band below them; owner's fins; black throats, pale hubs. Position lamps outside behind.
    front = y > 0
    cx, cy, cz = np.where(front, FANS["fr"][0], FANS["rr"][0]), np.where(front, FANS["fr"][1], FANS["rr"][1]), np.where(front, FANS["fr"][2], FANS["rr"][2])
    w = z - cz
    s = t["ring"]
    a = np.degrees(np.arctan2(y - cy, ax - cx))
    m.plates(t, s, a[s], w[s], [(-181, -90, -9, 9, "gdi_main", 5), (-90, 30, -9, 9, "gdi_light", 2), (30, 150, -9, 9, "gdi_main", 7), (150, 181, -9, 9, "gdi_main", 5)], "flap")
    for low in (0.035, -0.070):
        m.seam(t, s, w[s] - low, "flap")
    f = s & (w < -0.070)
    m.coat(t, f, "gdi_shade", 2)
    m.coat(t, s & (np.abs(w + 0.0175) < 0.0465), "team")  # the band between the grooves
    f = s & ~front & (np.abs(a) < 25)
    m.darken(t, f, 24 * step(0.044, 0.040, np.maximum(np.abs(y[f] - cy[f]) * 0.75, np.abs(w[f] + 0.018))))
    for sign, colour in ((-1, RED), (1, GREEN)):
        g = f & (side == sign)
        lens(t, g, (y[g] - cy[g]), w[g] + 0.018, (0.044, 0.030), *colour)
    s = t["rib"]
    m.coat(t, s, "team")
    f = s & (w < -0.135)
    m.coat(t, f, "gdi_shade", -2)
    m.coat(t, t["blade"], "steel_dark", -22)
    s = t["blade"]
    r = np.where(np.abs(ax[s] - cx[s]) < 0.4, np.hypot(ax[s] - cx[s], y[s] - cy[s]), 0)
    m.darken(t, s, -16 * step(0.250, 0.262, r))
    s = t["hub"]
    m.coat(t, s, "steel_light", -2)
    m.coat(t, t["stub"], "gdi_main", 6)
    s = t["stub"]
    m.seam(t, s, ax[s] - np.where(front[s], 0.300, 0.380), "flap")
    f = s & front & top
    m.hatch(t, f, ax[f], y[f], (0.255, 0.330, 0.680, 0.900), 8, 0.015, seams="flap")

    # Grapple: dark fluted cone on a bright rod, steel claws.
    s = t["cone"]
    m.coat(t, s, "steel_dark", -20)
    a = np.degrees(np.arctan2(y[s] - MID, x[s]))
    m.darken(t, s, 16 * step(0.20, 0.34, np.abs((a / 15) % 1 - 0.5)) * (np.abs(n[s, 2]) > 0.3) * (np.hypot(x[s], y[s] - MID) < 0.285))
    m.coat(t, t["ram"], "steel_light", 4)
    s = t["arm"]
    m.coat(t, s, "steel_dark", -24)
    r = np.hypot(x[s], y[s] - MID)
    m.seam(t, s, np.where(z[s] > 0.36, r - 0.450, 9), "flap")
    m.coat(t, t["steel"], "steel", -16)
    s = t["steel"]
    m.darken(t, s, 14 * step(0.10, 0.06, z[s]) * (np.abs(y[s]) < 0.6))
    # Legs: painted struts with a steel shin, pale flat shoes with worn tread.
    s = t["jack"]
    m.coat(t, s, "gdi_main", 4)
    f = s & (z < 0.225)
    m.coat(t, f, "steel", -4)
    f = s & (np.abs(z - 0.235) < 0.012)
    m.darken(t, f, 26)
    m.coat(t, t["shoe"], "steel", 0)
    m.coat(t, t["dark"], "machinery", 4)
    s = t["lamp"]
    m.coat(t, s, "machinery", -4)
    f = s & (n[:, 1] > 0.7)
    lens(t, f, ax[f] - 0.212, z[f] - 0.400, (0.036, 0.032), *WARM)
    s = t["red"]
    m.coat(t, s, "gdi_red")
    t.col[s], t.glow[s] = rgb(200, 34, 22), rgb(220, 36, 20)


def soil(t):
    """Dust on what stands on the ground and on the belly, soot behind the exhausts."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    sel = t["shoe jack belly chin steel"]
    x, y, z = t.p[sel].T
    shoe, belly = t["shoe"][sel], t["belly chin"][sel]
    share = np.where(shoe, 0.13, np.where(belly, 0.16 * step(0.42, 0.30, z), 0.10 * step(0.30, 0.10, z)))
    caked_mud(t, sel, share, 80, [shoe, belly, ~shoe & ~belly], None, 0.30)
    s = t["shell hull fin"] & (np.abs(t.n[:, 2]) < 0.8)
    x, y, z = t.p[s].T
    w = step(-0.36, -0.62, y) * step(-1.05, -0.70, y) * step(0.16, 0.04, np.abs(z - 0.690)) * step(0.30, 0.62, noise(t.p[s] * np.array((1, 0.25, 1), np.float32), 14, 4, 71) + 0.15)
    m.darken(t, s, 16 * w)


def wear(t):
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    for i, (part, low, k) in enumerate((("hull stub", step(0.80, 0.55, z), 0.9), ("cabin nose", step(0.70, 0.40, z), 0.8), ("shell", 0.4 + 0 * z, 0.7), ("chin", step(0.5, 0.25, z), 0.7),
                                        ("ring", 0.5 + 0 * z, 0.9), ("fin belly", step(0.8, 0.3, z), 0.9), ("rib jack", 0.6 + 0 * z, 0.8))):
        s = t[part]
        hull_wear(t, s, 200 + 30 * i, np.clip(low[s], 0, 1), 0.6 * k)
    steep = np.abs(t.n[:, 2]) < 0.30
    for i, (part, under, k, long) in enumerate((("cabin", 0.78 - z, 0.35, 0.16), ("shell", 0.84 - z, 0.35, 0.10), ("fin", 0.95 - z, 0.35, 0.18), ("belly", 0.62 - z, 0.40, 0.16))):
        s = t[part] & steep
        rain_runs(t, s, np.maximum(under[s], 0), k, 340 + 4 * i, long)
    for i, (part, streak, dark) in enumerate((("cone", 0.5, 0.5), ("arm steel", 0.6, 0.5), ("shoe", 0.5, 0.6), ("pipe ram", 0.3, 0.3))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


def paint(t, variant):
    dress(t, layout, "hull cabin nose chin belly shell fin stub ring rib jack", "cone arm steel shoe pipe ram lip hub blade", TONES, wear, soil, calm_part="cabin")
