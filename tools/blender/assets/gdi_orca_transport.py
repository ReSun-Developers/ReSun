"""Orca transport, 4.1 m long and 2.25 m wide. Front is +Y.

After Westwood's renders part by part (tesv002 to tesv009, orcatp): long flat lifting body with six-sided flanks, big glass cabin with a framed
windscreen, two bull bars with double lamps, bucket-shaped fans beside the cabin and at the back, dark cowl with ribs that rises to the hump, two
exhausts behind it, plates in front of the rear fans, steep ramp with pressed fields, feet on flat pads. Size, order of the decks and places of the
feet after the original voxel model (ORCATRAN, 0.059 m per voxel). Fans and paint of the family come from gdi_orca_fighter.py."""
import math

from gdi_orca_fighter import blades, bulb, fittings, orca_paint, ring, spin
from kit import prune

NAME = "gdi_orca_transport"
FOLDER = "aircraft/gdi"
ART = "aircraft/gdi_orca_transport_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
SHARP = 38
PARTS = ["hull", "cabin", "roof", "deck", "ramp", "pod", "foot", "team", "olive", "cowl", "core", "steel", "dark", "duct", "blade", "hub", "gun", "stripe", "jet", "lamp", "red", "green", "white"]
BEVEL = 0.009
FANS = {"fl": (-0.690, 1.250, 0.535), "fr": (0.690, 1.250, 0.535), "rl": (-0.850, -1.235, 0.500), "rr": (0.850, -1.235, 0.500)}
FAN_R = 0.270
SILL, ROOF = 0.400, 0.735  # sill and upper edge of the cabin's windows
FLANK = [(0.40, 0.130), (0.640, 0.145), (0.775, 0.360), (0.640, 0.590), (0.500, 0.635)]
# The ramp: bottom and top (y, z), and the unit vector up along it.
FOOT, HEAD = (-2.040, 0.150), (-1.740, 0.730)
SLOPE = math.hypot(HEAD[0] - FOOT[0], HEAD[1] - FOOT[1])


def lean(z):
    return FOOT[0] + (z - FOOT[1]) * (HEAD[0] - FOOT[0]) / (HEAD[1] - FOOT[1])


def on_ramp(x, s, out=0.0):
    """Point on the ramp: s metres up along it, out in front of it."""
    dy, dz = (HEAD[0] - FOOT[0]) / SLOPE, (HEAD[1] - FOOT[1]) / SLOPE
    return (x, FOOT[0] + dy * s - dz * out, FOOT[1] + dz * s + dy * out)


def cabin(b):
    def level(z, w, y0, y1):
        return [(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)]

    b.loft([level(0.140, 0.250, 1.000, 1.740), level(0.270, 0.340, 1.000, 1.900), level(SILL, 0.370, 1.000, 1.965), level(ROOF, 0.235, 1.000, 1.540)], "cabin", top="roof")
    b.prism(level(ROOF - 0.004, 0.250, 0.960, 1.560), level(ROOF + 0.026, 0.232, 0.970, 1.540), "roof")
    # Two bull bars with a double lamp each, joined in the middle.
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.tube([(0.350, 1.900, 0.360), (0.385, 2.045, 0.360), (0.385, 2.050, 0.115), (0.140, 2.055, 0.115), (0.090, 2.055, 0.235), (0.170, 2.045, 0.360), (0.385, 2.045, 0.360)], 0.030, 5, "gun")
            b.beam((0.262, 2.000, 0.185), (0.262, 2.085, 0.185), 0.215, 0.090, "dark")
            for x in (0.208, 0.316):
                b.beam((x, 2.080, 0.185), (x, 2.094, 0.185), 0.088, 0.066, "lamp")
    b.tube([(-0.095, 2.055, 0.235), (0.095, 2.055, 0.235)], 0.030, 5, "gun")


def pod(b):
    r = FAN_R
    b.lathe((0, 0, 0), [(r * 0.70, -0.215, "dark"), (r * 0.80, -0.090, "pod"), (r * 0.84, -0.085, "pod"), (r, 0.115, "olive"), (r * 1.02, 0.150, "olive"), (r * 0.90, 0.145, "duct"),
                        (r * 0.80, 0.0, "duct"), (0, 0.0, "duct")], 16)


def body(b):
    wide = lambda y, k=1.0, dz=0.0: ring(y, [(x * k, z + dz * (z > 0.3)) for x, z in FLANK])
    b.loft([ring(-1.520, [(0.40, 0.130), (0.56, 0.150), (0.60, 0.360), (0.560, 0.590), (0.500, 0.635)]), ring(-0.940, [(0.40, 0.130), (0.56, 0.150), (0.60, 0.360), (0.560, 0.590), (0.500, 0.635)]),
            wide(-0.900), wide(0.930), ring(1.020, [(0.38, 0.150), (0.60, 0.170), (0.715, 0.360), (0.595, 0.560), (0.480, 0.600)])], ["hull", "hull", "hull", "cowl"], floor=False)
    # Neck under the cowl, shoulders that carry the front fans.
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.loft([[(0.300, y, z0), (0.300, y, z1), (x, y, z1 - 0.03), (x, y, z0)] for y, x, z0, z1 in ((0.980, 0.600, 0.300, 0.610), (1.240, 0.480, 0.330, 0.600))], "cowl", floor=False)
            # Rail along the edge of the deck, thick vane at the front shoulder.
            b.beam((0.490, 0.960, 0.635), (0.490, -1.500, 0.655), 0.075, 0.060, "deck")
            b.prism([(0.530, 0.290, 0.610), (0.590, 0.290, 0.590), (0.590, 0.930, 0.590), (0.530, 0.930, 0.610)], [(0.632, 0.430, 0.765), (0.682, 0.430, 0.755), (0.682, 0.820, 0.755), (0.632, 0.820, 0.765)], "hull")
            # Plate in front of the rear fan, in the owner's colour.
            b.loft([[(x, y0, z0), (x, y1, z0), (x, y1 - c, z1), (x, y0, z1)] for x, y0, y1, z0, z1, c in
                    ((0.520, -0.930, -0.560, 0.200, 0.690, 0.10), (0.800, -0.930, -0.640, 0.170, 0.640, 0.08), (1.080, -0.960, -0.800, 0.150, 0.400, 0.03))], "team", floor=False)
            b.tube([(0.560, -1.235, 0.480), (0.680, -1.235, 0.480)], 0.095, 8, "cowl")
            # Striped bar along the lower edge.
            b.tube([(0.655, -0.560, 0.135), (0.655, 0.400, 0.135)], 0.036, 6, "stripe", cap=True)
            for x, y in ((0.560, 0.800), (0.560, -0.700), (0.640, -1.680)):
                b.prism([(x - 0.090, y - 0.110, 0.080), (x + 0.090, y - 0.110, 0.080), (x + 0.090, y + 0.110, 0.080), (x - 0.090, y + 0.110, 0.080)],
                        [(x - 0.120, y - 0.150, 0.170), (x + 0.120, y - 0.150, 0.170), (x + 0.120, y + 0.150, 0.170), (x - 0.120, y + 0.150, 0.170)], "foot")
                b.box((x, y, 0.055), (0.115, 0.150, 0.060), "steel")
                b.prism([(x - 0.105, y - 0.190, 0.0), (x + 0.105, y - 0.190, 0.0), (x + 0.105, y + 0.190, 0.0), (x - 0.105, y + 0.190, 0.0)],
                        [(x - 0.070, y - 0.130, 0.034), (x + 0.070, y - 0.130, 0.034), (x + 0.070, y + 0.130, 0.034), (x - 0.070, y + 0.130, 0.034)], "steel")


def decks(b):
    # Cowl from the cabin up to the hump, three ribs on it with two dark channels between them.
    b.loft([ring(0.260, [(0.300, 0.600), (0.450, 0.630), (0.330, 0.735)]), ring(0.700, [(0.300, 0.600), (0.450, 0.630), (0.250, 0.690)]), ring(1.060, [(0.300, 0.560), (0.440, 0.590), (0.200, 0.655)])], "core", floor=False)
    for x0, x1 in ((0, 0), (0.300, 0.190), (-0.300, -0.190)):
        b.loft([[(x + w, y, z - 0.10), (x - w, y, z - 0.10), (x - w * 0.55, y, z), (x + w * 0.55, y, z)] for x, y, z, w in
                ((x0, 0.310, 0.796, 0.074), ((x0 + x1) / 2, 0.640, 0.765, 0.066), (x1, 1.040, 0.690, 0.050))], "cowl", floor=False)
    b.loft([ring(-0.500, [(0.300, 0.600), (0.440, 0.630), (0.350, 0.760), (0.260, 0.780)]), ring(-0.400, [(0.300, 0.600), (0.450, 0.630), (0.380, 0.830), (0.290, 0.858)]),
            ring(0.200, [(0.300, 0.600), (0.460, 0.630), (0.390, 0.825), (0.300, 0.856)]), ring(0.330, [(0.300, 0.610), (0.440, 0.630), (0.360, 0.780), (0.270, 0.800)])], "team", top="duct")
    for x in (-0.150, 0.150):
        b.tube([(x, -0.440, 0.722), (x, -0.590, 0.722)], 0.058, 8, "steel")
        b.face([b.bm.verts.new((x + 0.058 * math.cos(math.tau * k / 8), -0.588, 0.722 + 0.058 * math.sin(math.tau * k / 8))) for k in range(8)], "jet")
    # Grey deck with its grille, upper deck at the back.
    b.box((0, -0.720, 0.640), (0.800, 0.560, 0.070), "core")
    b.loft([ring(-1.750, [(0.400, 0.600), (0.560, 0.640), (0.440, 0.735), (0.380, 0.745)]), ring(-1.700, [(0.400, 0.600), (0.560, 0.640), (0.460, 0.770), (0.380, 0.780)]), ring(-1.040, [(0.400, 0.600), (0.560, 0.640), (0.460, 0.770), (0.380, 0.780)]),
            ring(-0.960, [(0.400, 0.600), (0.540, 0.630), (0.420, 0.690), (0.360, 0.700)])], "deck")


def rear(b):
    half = [(0.560, 0.130), (0.780, 0.150), (0.880, 0.360), (0.690, 0.640), (0.480, 0.745)]
    end = [(x, lean(z), z) for x, _, z in ring(0, half)]
    b.loft([end, ring(-1.590, half), ring(-1.500, [(x * 0.94, z if z < 0.2 else z - 0.02) for x, z in half])], "hull")
    # Ramp: one thick plate and its hinges; the pressed fields are paint.
    def plate(k, out, x_top=0.480):
        edge = [(-0.640, 0.030), (0.640, 0.030), (0.745, 0.240), (0.590, 0.500), (x_top, 0.620), (-x_top, 0.620), (-0.590, 0.500), (-0.745, 0.240)]
        return [on_ramp(x * k, 0.325 + (s - 0.325) * k, out) for x, s in edge]
    b.loft([plate(1.0, 0.0), plate(1.0, 0.030), plate(0.975, 0.040)], "ramp", floor=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.tube([(0.440, -2.050, 0.130), (0.720, -2.050, 0.130)], 0.045, 7, "steel", cap=True)


def shape(b, variant):
    b.bone = "hull"
    cabin(b)
    body(b)
    decks(b)
    rear(b)
    b.bone = "beacon"
    bulb(b, (0, -0.300, 0.862), 0.026, "red")
    for name, at in FANS.items():
        side = -1 if name.endswith("l") else 1
        b.bone = f"pod_{name}"
        with b.at(loc=at):
            pod(b)
        bulb(b, (at[0] + side * (FAN_R + 0.004), at[1], at[2] + 0.090), 0.020, "red" if side < 0 else "green", (side, 0, 0.2))
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            blades(b, FAN_R, 0.050, 8, height=0.070, hub=0.27)
    prune(b, keep=("fan_fl", "fan_fr", "fan_rl", "fan_rr", "jet"), turns=24, ups=(3, 14, 32, 60))


JOINTS = {"hull": (None, (0, 0, 0.40)), "beacon": ("hull", (0, -0.300, 0.852)),
          **{f"pod_{n}": ("hull", at) for n, at in FANS.items()}, **{f"fan_{n}": (f"pod_{n}", at) for n, at in FANS.items()}}


def fly(t, tilt):
    """All fans turn 16 degrees per picture, see fly() of the fighter; their buckets lean forwards by tilt degrees."""
    pose = {f"fan_{n}": spin(t, 4 if n in ("fl", "rr") else -4) for n in FANS}
    pose |= {f"pod_{n}": ((0, 0, 0), (-tilt, 0, 0)) for n in FANS}
    pose["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if (2 * t) % 1 < 0.14 else (0.02, 0.02, 0.02))
    return pose


def idle(t):
    """Hangs on its fans: the front and the rear pair balance against each other, the long hull follows slowly."""
    a = math.tau * t
    pose = {**fly(t, 0), "hull": ((0, 0, 0.012 * math.sin(a)), (0.4 * math.sin(a + 1), 0.5 * math.sin(a), 0))}
    for n in FANS:
        pose[f"pod_{n}"] = ((0, 0, 0), (2.5 * (1 if n[0] == "f" else -1) * math.sin(a + 0.5), 0, 0))
    return pose


def move(t):
    a = math.tau * t
    return {**fly(t, 14), "hull": ((0, 0, 0.012 * math.sin(a)), (-2.5 + 0.3 * math.sin(a + 1), 0.6 * math.sin(a), 0))}


CLIPS = {"idle": (3.0, idle), "move": (3.0, move)}


def ramp_uv(t, s):
    """Metres up along the ramp and out of it."""
    up_y, up_z = (HEAD[0] - FOOT[0]) / SLOPE, (HEAD[1] - FOOT[1]) / SLOPE
    dy, dz = t.p[s, 1] - FOOT[0], t.p[s, 2] - FOOT[1]
    return dy * up_y + dz * up_z, dz * up_y - dy * up_z


def layout(t):
    import materials as m
    import numpy as np
    from gdi_disruptor import emblem, letters
    from paint_lib import step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side = np.abs(x), np.sign(x)
    for part, colour, tone in (("hull", "gdi_main", 2), ("cabin", "gdi_main", 0), ("roof", "gdi_light", 0), ("deck", "gdi_light", 0), ("ramp", "gdi_light", 2), ("pod", "gdi_main", -3), ("foot", "gdi_dark", 0), ("olive", "gdi_dark", 0), ("team", "team", 0)):
        m.coat(t, t[part], colour, tone)
    fittings(t)
    m.coat(t, t["cowl"], "steel_dark", -11)
    m.coat(t, t["core"], "machinery", -4)
    # Roof of the cabin: a hatch. The plate behind it stays free for the wear.
    s = t["roof"] & (n[:, 2] > 0.8)
    m.hatch(t, s, x[s], y[s], (-0.130, 0.130, 1.120, 1.340), 4, 0.03, "flap")
    # Flanks: three chevrons over the whole height, plates in front of them with the sign and the number, slots.
    s = t["hull"] & (ax > 0.50) & (y > -0.90) & (y < 0.93) & (np.abs(n[:, 1]) < 0.5)
    v, w = y[s], z[s]
    jag = np.interp(w, [0.15, 0.235, 0.300, 0.420, 0.480, 0.60], [0.0, 0.0, 0.060, 0.060, 0.0, 0.0])
    out = np.abs(n[s, 2]) < 0.90
    for c in (-0.500, -0.220, 0.060):
        band = step(0.048, 0.042, np.abs(v - c - jag)) * out
        t.col[s] += (m.P["gap"] - t.col[s]) * (0.94 * band)[:, None]
        t.h[s] -= 0.004 * band
    for c in (0.300, 0.690):
        m.seam(t, s, v - c, "flap")
    m.darken(t, s, -5 * step(0.690, 0.702, v))
    m.darken(t, s, 5 * step(0.300, 0.288, v) * step(0.120, 0.132, v))
    s2 = t["hull"] & (ax > 0.50) & (y > 0.31) & (y < 0.68) & (np.abs(n[:, 1]) < 0.5) & (np.abs(n[:, 2]) < 0.9)
    emblem(t, s2, side[s2] * (y[s2] - 0.495), z[s2] - 0.390, 0.260)
    s2 = t["hull"] & (ax > 0.50) & (y > 0.70) & (y < 0.93) & (np.abs(n[:, 1]) < 0.5) & (np.abs(n[:, 2]) < 0.9)
    letters(t, s2, "06", side[s2] * (y[s2] - 0.812), z[s2] - 0.440, 0.105, worn=0.06, plate=False)
    # Deck, hump and its plates.
    s = t["deck"] & (n[:, 2] > 0.8) & (ax < 0.45)
    m.hatch(t, s, x[s], y[s], (-0.260, 0.260, -1.560, -1.160), 5, 0.04, "flap")
    s = t["deck"] & (ax > 0.40)
    for at in (0.500, 0.0, -0.500, -1.000):
        m.seam(t, s, y[s] - at, "flap")
    s = t["core"] & (n[:, 2] > 0.7) & (y < -0.44)
    m.vent(t, s, y[s], x[s], (-0.930, -0.640, -0.300, 0.300), 0.028, 0.030)
    s = t["team"] & (n[:, 2] > 0.8) & (ax < 0.4)
    m.seam(t, s, m.box(x[s], y[s], -0.200, 0.200, -0.300, 0.110, 0.04), "flap")
    s = t["team"] & (np.abs(n[:, 0]) > 0.5) & (ax < 0.5) & (y > -0.45) & (y < 0.3)
    m.vent(t, s, y[s], z[s], (-0.090, 0.130, 0.680, 0.775), 0.024, 0.022)
    # Buckets: a dark foot; the striped bars under the flanks.
    s = t["pod"]
    m.darken(t, s, 9 * step(-0.090, -0.100, z[s] - np.where(y[s] > 0, FANS["fr"][2], FANS["rr"][2])))
    s = t["stripe"]
    m.coat(t, s, "gdi_dark", 0)
    m.stripes(t, s, y[s] + 0.5 * z[s], np.ones(s.sum(), np.float32), 0.150, 0.3)
    # Ramp: pressed fields between thick ribs, striped bar at the foot, sign and number.
    s = t["ramp"]
    along, high = ramp_uv(t, s)
    a = ax[s]
    flat = step(0.012, 0.020, high)
    outer = np.interp(along, [0.03, 0.24, 0.50, 0.62], [0.640, 0.745, 0.590, 0.480])  # half width of the plate
    inner = 0.350 - 0.60 * (along - 0.100)  # the slanting rib beside the sign
    middle = np.minimum(np.minimum(along - 0.135, 0.500 - along), inner - 0.030 - a)
    flank = np.minimum(np.minimum(along - 0.135, 0.500 - along), np.minimum(a - inner - 0.030, outer - 0.070 - a))
    field = np.maximum(middle, flank)
    m.darken(t, s, 9 * flat * step(0.0, 0.006, field))
    m.darken(t, s, 13 * flat * step(0.012, 0.004, np.abs(field - 0.002)))
    t.h[s] -= 0.012 * flat * step(-0.004, 0.008, field)
    m.stripes(t, s, x[s] + along, flat * step(0.036, 0.030, np.abs(along - 0.080)) * step(0.640, 0.630, a), 0.150, 0.25)
    emblem(t, s, x[s], along - 0.300, 0.230)
    s2 = s & (x > 0.30)
    along2, _ = ramp_uv(t, s2)
    letters(t, s2, "06", x[s2] - 0.470, along2 - 0.330, 0.110, worn=0.06, plate=False)
    # Soot behind the exhausts.
    s = t["core"] & (y < -0.40)
    m.smudge(t, s, "gap", 0.5 * step(-0.95, -0.55, y[s]) * step(0.26, 0.18, np.abs(ax[s] - 0.150)))


def glazing(t):
    """Panes of the cabin between frames in the paint of the hull."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    p, n = t.p, t.n
    s = t["cabin"]
    u, v, w = np.abs(p[s, 0]), p[s, 1], p[s, 2]
    k = np.clip((w - SILL) / (ROOF - SILL), 0, 1)
    edge = 0.370 - 0.135 * k  # half width at this height
    front, high, chin = n[s, 1] > 0.45, w > SILL, w <= 0.270
    nose = np.where(high, 1.965 - 0.425 * k, 1.900 + 0.065 * np.clip((w - 0.270) / 0.130, 0, 1))
    band = lambda a, lo, hi: np.minimum(a - lo, hi - a)
    least = lambda *d: np.min(d, axis=0)
    wind = np.where(front & high, least(band(k, 0.09, 0.94) * 0.5, edge - 0.032 - u, u - 0.016), -1)
    slim = np.where(front & ~high & ~chin, least(band(w, 0.290, 0.382), 0.330 - u), -1)
    flank = ~front & (np.abs(n[s, 0]) > 0.4)
    post = np.minimum(np.abs(v - (1.440 - 0.30 * k)), np.abs(v - (1.700 - 0.24 * k))) - 0.016
    panes = np.where(flank & high, least(band(k, 0.09, 0.94) * 0.5, nose - 0.032 - v, v - 1.130 - 0.06 * k, post), -1)
    strip = np.where(flank & ~high & ~chin, least(band(w, 0.290, 0.382), v - 1.420, nose - 0.030 - v), -1)
    d = np.max([wind, slim, panes, strip], 0)
    glass = step(-0.002, 0.004, d)
    m.darken(t, s, 9 * step(0.010, 0.003, np.abs(d + 0.004)))
    t.col[s] = mix(t.col[s], m.P["glass"], glass)
    t.h[s] *= 1 - glass
    t.rough[s], t.metal[s] = mix(t.rough[s], np.float32(m.KIND["glass"][2]), glass), t.metal[s] * (1 - glass)


TONES = (("hull", "top", -12, 1.22), ("hull", "side", -12, 1.22), ("cabin", "all", -12, 1.22), ("roof deck", "all", -10, 1.20), ("ramp", "all", -14, 1.22), ("pod", "all", -12, 1.20), ("foot olive", "all", -8, 1.16))


def paint(t, variant):
    orca_paint(t, layout, "hull cabin roof deck ramp pod foot olive team", TONES)
    glazing(t)
    t.rough[t["cowl"]] = t.rough[t["cowl"]].clip(0.62, 1)
