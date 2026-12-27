"""Orca transport, 4.1 m long and 2.25 m wide. Front is +Y.

Shapes after Westwood's renders (tesv002 to tesv009, orcatp): long flat lifting body with six-sided flanks, big glass cabin with a
framed windscreen, two bull bars with double lamps, bucket-shaped fans beside the cabin and at the back, dark cowl with ribs that
rises to the hump, two exhausts behind it, grey deck, plates in front of the rear fans, steep ramp with ribs, feet on flat pads.
Size, order of the decks and places of the feet after the original voxel model (ORCATRAN, 0.059 m per voxel)."""
import math

from gdi_carryall import blades, bulb, coat, darken, glaze, inside, lamps, machinery, outline, ring, spin, tint, warning

NAME = "gdi_orca_transport"
FOLDER = "aircraft/gdi"
ART = "aircraft/gdi_orca_transport_art.tres"
SIZE = 1024
GRADE = (5, 0.8, 1.06)  # see paint_lib.grade
PARTS = ["hull", "cabin", "roof", "deck", "ramp", "pod", "team", "cowl", "core", "steel", "dark", "lip", "duct", "blade", "hub", "bar", "stripe", "foot",
         "hot", "lamp", "red", "green", "white"]
BEVEL = 0.009
FANS = {"fl": (-0.690, 1.250, 0.535), "fr": (0.690, 1.250, 0.535), "rl": (-0.850, -1.235, 0.500), "rr": (0.850, -1.235, 0.500)}
FAN_R = 0.270
SILL, ROOF = 0.400, 0.735  # heights of the cabin's windows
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
    # Post in the middle of the windscreen and along its sides.
    for x0, x1 in ((0, 0), (0.352, 0.226), (-0.352, -0.226)):
        b.beam((x0, 1.950, SILL + 0.008), (x1, 1.530, ROOF + 0.010), 0.034, 0.026, "roof")
    b.beam((-0.372, 1.962, SILL), (0.372, 1.962, SILL), 0.040, 0.036, "roof")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            loop = [(0.385, 1.930, 0.375), (0.395, 2.050, 0.372), (0.395, 2.062, 0.105), (0.150, 2.066, 0.100), (0.080, 2.066, 0.175), (0.080, 2.062, 0.290), (0.170, 2.055, 0.372), (0.395, 2.050, 0.372)]
            b.tube(loop, 0.019, 5, "bar")
            b.tube([(0.310, 2.055, 0.372), (0.310, 2.062, 0.105)], 0.016, 4, "bar")
            for x in (0.200, 0.345):
                b.beam((x, 2.010, 0.165), (x, 2.092, 0.165), 0.108, 0.076, "dark")
                b.beam((x, 2.090, 0.165), (x, 2.098, 0.165), 0.092, 0.060, "lamp")
    b.tube([(-0.080, 2.064, 0.225), (0.080, 2.064, 0.225)], 0.017, 5, "bar")


def pod(b):
    r = FAN_R
    b.lathe((0, 0, 0), [(r * 0.70, -0.215, "dark"), (r * 0.80, -0.090, "pod"), (r * 0.84, -0.085, "pod"), (r, 0.115, "lip"), (r * 1.02, 0.150, "lip"), (r * 0.90, 0.145, "duct"),
                        (r * 0.80, 0.0, "duct"), (0, 0.0, "duct")], 16)


def body(b):
    wide = lambda y, k=1.0, dz=0.0: ring(y, [(x * k, z + dz * (z > 0.3)) for x, z in FLANK])
    b.loft([ring(-1.520, [(0.40, 0.130), (0.56, 0.150), (0.60, 0.360), (0.560, 0.590), (0.500, 0.635)]), ring(-0.940, [(0.40, 0.130), (0.56, 0.150), (0.60, 0.360), (0.560, 0.590), (0.500, 0.635)]),
            wide(-0.900), wide(0.930), ring(1.020, [(0.38, 0.150), (0.60, 0.170), (0.715, 0.360), (0.595, 0.560), (0.480, 0.600)])], ["hull", "hull", "hull", "cowl"], floor=False)
    # Neck under the cowl, shoulders that carry the front fans.
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.loft([[(0.300, y, z0), (0.300, y, z1), (x, y, z1 - 0.03), (x, y, z0)] for y, x, z0, z1 in ((0.980, 0.600, 0.300, 0.610), (1.240, 0.480, 0.330, 0.600))], "cowl", floor=False)
            # Rail along the edge of the deck, stiff vane at the front shoulder.
            b.beam((0.490, 0.960, 0.635), (0.490, -1.500, 0.655), 0.075, 0.060, "deck")
            b.prism([(0.560, 0.300, 0.615), (0.585, 0.300, 0.605), (0.585, 0.930, 0.605), (0.560, 0.930, 0.615)], [(0.655, 0.420, 0.745), (0.670, 0.420, 0.742), (0.670, 0.830, 0.742), (0.655, 0.830, 0.745)], "hull")
            # Plate in front of the rear fan, in the owner's colour.
            b.loft([[(x, y0, z0), (x, y1, z0), (x, y1 - c, z1), (x, y0, z1)] for x, y0, y1, z0, z1, c in
                    ((0.520, -0.930, -0.560, 0.200, 0.690, 0.10), (0.800, -0.930, -0.640, 0.170, 0.640, 0.08), (1.080, -0.960, -0.800, 0.150, 0.400, 0.03))], "team", floor=False)
            b.tube([(0.560, -1.235, 0.480), (0.680, -1.235, 0.480)], 0.095, 8, "cowl")
            # Striped bar along the lower edge.
            b.tube([(0.655, -0.560, 0.135), (0.655, 0.400, 0.135)], 0.032, 6, "stripe", cap=True)
            for x, y in ((0.560, 0.800), (0.560, -0.700), (0.640, -1.680)):
                b.prism([(x - 0.090, y - 0.110, 0.080), (x + 0.090, y - 0.110, 0.080), (x + 0.090, y + 0.110, 0.080), (x - 0.090, y + 0.110, 0.080)],
                        [(x - 0.120, y - 0.150, 0.170), (x + 0.120, y - 0.150, 0.170), (x + 0.120, y + 0.150, 0.170), (x - 0.120, y + 0.150, 0.170)], "foot")
                b.box((x, y, 0.055), (0.090, 0.120, 0.060), "foot")
                b.prism([(x - 0.105, y - 0.190, 0.0), (x + 0.105, y - 0.190, 0.0), (x + 0.105, y + 0.190, 0.0), (x - 0.105, y + 0.190, 0.0)],
                        [(x - 0.070, y - 0.130, 0.034), (x + 0.070, y - 0.130, 0.034), (x + 0.070, y + 0.130, 0.034), (x - 0.070, y + 0.130, 0.034)], "steel")


def decks(b):
    # Cowl from the cabin up to the hump, three ribs on it with two dark channels between them.
    b.loft([ring(0.260, [(0.300, 0.600), (0.450, 0.630), (0.330, 0.735)]), ring(0.700, [(0.300, 0.600), (0.450, 0.630), (0.250, 0.690)]), ring(1.060, [(0.300, 0.560), (0.440, 0.590), (0.200, 0.655)])], "core", floor=False)
    for x0, x1 in ((0, 0), (0.300, 0.190), (-0.300, -0.190)):
        b.loft([[(x + w, y, z - 0.10), (x - w, y, z - 0.10), (x - w * 0.55, y, z), (x + w * 0.55, y, z)] for x, y, z, w in
                ((x0, 0.240, 0.838, 0.078), ((x0 + x1) / 2, 0.640, 0.765, 0.066), (x1, 1.040, 0.690, 0.050))], "cowl", floor=False)
    b.loft([ring(-0.500, [(0.300, 0.600), (0.440, 0.630), (0.350, 0.760), (0.260, 0.780)]), ring(-0.400, [(0.300, 0.600), (0.450, 0.630), (0.380, 0.830), (0.290, 0.858)]),
            ring(0.200, [(0.300, 0.600), (0.460, 0.630), (0.390, 0.825), (0.300, 0.856)]), ring(0.330, [(0.300, 0.610), (0.440, 0.630), (0.360, 0.780), (0.270, 0.800)])], "team", floor=False, top="duct")
    for x in (-0.150, 0.150):
        b.tube([(x, -0.420, 0.780), (x, -0.580, 0.775)], 0.058, 8, "steel")
        b.face([b.bm.verts.new((x + 0.058 * math.cos(math.tau * k / 8), -0.578, 0.775 + 0.058 * math.sin(math.tau * k / 8))) for k in range(8)], "hot")
    # Grey deck with its grille, upper deck at the back.
    b.box((0, -0.720, 0.640), (0.800, 0.560, 0.070), "core")
    b.box((0, -0.760, 0.690), (0.460, 0.340, 0.040), "cowl", taper=0.030)
    b.loft([ring(-1.750, [(0.400, 0.600), (0.560, 0.640), (0.440, 0.735), (0.380, 0.745)]), ring(-1.700, [(0.400, 0.600), (0.560, 0.640), (0.460, 0.770), (0.380, 0.780)]), ring(-1.040, [(0.400, 0.600), (0.560, 0.640), (0.460, 0.770), (0.380, 0.780)]),
            ring(-0.960, [(0.400, 0.600), (0.540, 0.630), (0.420, 0.690), (0.360, 0.700)])], "deck")


def rear(b):
    half = [(0.560, 0.130), (0.780, 0.150), (0.880, 0.360), (0.690, 0.640), (0.480, 0.745)]
    end = [(x, lean(z), z) for x, _, z in ring(0, half)]
    b.loft([end, ring(-1.590, half), ring(-1.500, [(x * 0.94, z if z < 0.2 else z - 0.02) for x, z in half])], "hull")
    # Ramp plate with a raised frame, ribs, cross bars at top and bottom, hinges.
    def plate(k, out, x_top=0.480):
        edge = [(-0.640, 0.030), (0.640, 0.030), (0.745, 0.240), (0.590, 0.500), (x_top, 0.620), (-x_top, 0.620), (-0.590, 0.500), (-0.745, 0.240)]
        return [on_ramp(x * k, 0.325 + (s - 0.325) * k, out) for x, s in edge]
    b.loft([plate(1.0, 0.0), plate(1.0, 0.030), plate(0.975, 0.040)], "ramp", floor=False)
    ribs = [((-0.640, 0.075), (0.640, 0.075)), ((-0.520, 0.520), (0.520, 0.520)), ((-0.330, 0.085), (-0.075, 0.510)), ((0.330, 0.085), (0.075, 0.510)),
            ((-0.530, 0.085), (-0.600, 0.260)), ((-0.600, 0.260), (-0.470, 0.510)), ((0.530, 0.085), (0.600, 0.260)), ((0.600, 0.260), (0.470, 0.510))]
    for (xa, sa), (xc, sc) in ribs:
        d = math.hypot(xc - xa, sc - sa)
        u, v = (xc - xa) / d * 0.028, (sc - sa) / d * 0.028
        corner = lambda x, s, k, out: on_ramp(x - v * k, s + u * k, out)
        b.prism([corner(xa, sa, -1, 0.036), corner(xc, sc, -1, 0.036), corner(xc, sc, 1, 0.036), corner(xa, sa, 1, 0.036)],
                [corner(xa, sa, -0.6, 0.068), corner(xc, sc, -0.6, 0.068), corner(xc, sc, 0.6, 0.068), corner(xa, sa, 0.6, 0.068)], "ramp")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.tube([(0.440, -2.050, 0.130), (0.720, -2.050, 0.130)], 0.040, 7, "steel", cap=True)
            x, y, z = on_ramp(0.800, 0.170, 0.012)
            b.box((x - 0.015, y, z), (0.060, 0.030, 0.070), "red", floor=True)


def shape(b, variant):
    b.bone = "hull"
    cabin(b)
    body(b)
    decks(b)
    rear(b)
    b.tube([(-0.300, -1.120, 0.76), (-0.300, -1.200, 0.98)], [0.010, 0.004], 3, "dark")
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
            blades(b, FAN_R * 1.02, 0.055, 10, height=0.070, hub=0.27)


JOINTS = {"hull": (None, (0, 0, 0.40)), "beacon": ("hull", (0, -0.300, 0.852)),
          **{f"pod_{n}": ("hull", at) for n, at in FANS.items()}, **{f"fan_{n}": (f"pod_{n}", at) for n, at in FANS.items()}}


def fly(t, turns, tilt):
    pose = {f"fan_{n}": spin(t, turns * (1 if n in ("fl", "rr") else -1)) for n in FANS}
    pose |= {f"pod_{n}": ((0, 0, 0), (-tilt, 0, 0)) for n in FANS}
    pose["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if (2 * t) % 1 < 0.14 else (0.02, 0.02, 0.02))
    return pose


def idle(t):
    return fly(t, 4, 0)


def move(t):
    a = math.tau * t
    return {**fly(t, 6, 12), "hull": ((0, 0, 0.012 * math.sin(a)), (-2.5 + 0.3 * math.sin(a + 1), 0.6 * math.sin(a), 0))}


CLIPS = {"idle": (4.0, idle), "move": (2.4, move)}


def paint(t, variant):
    from paint_lib import gdi_disc, gdi_emblem, line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    import numpy as np

    machinery(t)
    lamps(t)
    sand, cream, olive = (206, 160, 84), (236, 228, 204), (84, 62, 26)
    coat(t, t["hull"], (170, 120, 48), patch=(202, 154, 78))
    coat(t, t["cabin"], (176, 124, 48))
    coat(t, t["roof"], (190, 136, 56))
    coat(t, t["deck"], (190, 142, 64), patch=sand)
    coat(t, t["ramp"], (212, 172, 104), 1.2)
    coat(t, t["pod"], (160, 116, 50), patch=(186, 142, 70))
    coat(t, t["foot"], (150, 106, 44))
    coat(t, t["cowl"], (104, 102, 94), 0.9)
    metal(t, t["core"], rgb(58, 58, 57), 1.0, 0.55, 0.45)
    metal(t, t["bar"], rgb(48, 49, 50), 1.4, 0.45, 0.6)
    team_paint(t, t["team"], 0.86, 0.72)
    p, n = t.p, t.n
    x, y, z = p.T
    ax, flip = np.abs(x), np.sign(x)

    def disc(s, u, v, face, amount=0.95):
        """The official sign: brown disc, light fields."""
        tint(t, s, stamp(gdi_disc(), u, v) * face, cream, amount, 0.80)
        d = np.hypot(u - 0.5, v - 0.5)
        tint(t, s, stamp(gdi_disc(), u, v) * (1 - stamp(gdi_emblem(), u, v)) * (d < 0.485) * face, olive, amount, 0.80)

    s = t["hot"]
    r = np.hypot(ax[s] - 0.150, z[s] - 0.775)
    t.col[s], t.glow[s] = rgb(40, 24, 18), rgb(220, 84, 26) * (0.6 * step(0.046, 0.030, r))[:, None]
    # --- cabin: every pane between its posts
    s = t["cabin"]
    u, v, w = ax[s], y[s], z[s]
    k = np.clip((w - SILL) / (ROOF - SILL), 0, 1)
    edge = 0.370 - 0.135 * k  # half width at this height
    front, up, low, chin = n[s, 1] > 0.45, w > SILL, (w <= SILL) & (w > 0.270), w <= 0.270
    nose = np.where(up, 1.965 - 0.425 * k, 1.900 + 0.065 * np.clip((w - 0.270) / 0.130, 0, 1))
    wind = front & up & (k > 0.09) & (k < 0.95) & (u < edge - 0.030) & (u > 0.022)
    slim = front & low & (w > 0.288) & (w < 0.380) & (u < 0.325)
    under = front & chin & (w > 0.160) & (w < 0.252) & (u < 0.235 + 0.5 * (w - 0.160)) & (np.abs(u - 0.150 + 0.7 * (w - 0.20)) > 0.012)
    side = ~front & (np.abs(n[s, 0]) > 0.4)
    # Posts: one leans forwards from the sill to the roof, one splits the front pane.
    rear_post = np.abs(v - (1.440 - 0.30 * k)) > 0.018
    mid_post = np.abs(v - (1.700 - 0.24 * k)) > 0.013
    panes = side & up & (k > 0.09) & (k < 0.93) & (v < nose - 0.030) & (v > 1.130 + 0.06 * k) & rear_post & mid_post
    strip = side & low & (w > 0.292) & (w < 0.378) & (v > 1.420) & (v < nose - 0.026) & (np.abs(v - 1.700) > 0.012)
    glass = wind | slim | under | panes | strip
    glaze(t, s, glass.astype(np.float32), np.where(up, k, np.where(low, 0.75, 0.2)), (22, 27, 32), (156, 172, 178))
    lit = slim | strip
    t.glow[s] = lit[:, None] * rgb(255, 214, 150) * 0.05
    body = side & ~glass
    darken(t, s, outline(v, w, 1.260, 0.300, 0.090, 0.075, 0.015, 0.007) * body, 0.55)
    # Roof plate: hatch window and the disc.
    s = t["roof"] & (n[:, 2] > 0.8) & (ax < 0.24) & (z > ROOF)
    hatch = ((np.abs(x[s]) < 0.095) & (np.abs(y[s] - 1.465) < 0.040)).astype(np.float32)
    darken(t, s, outline(x[s], y[s], 0, 1.465, 0.112, 0.056, 0.012, 0.008), 0.6)
    glaze(t, s, hatch, np.full(s.sum(), 0.6))
    disc(s, 0.5 + x[s] / 0.370, 0.5 + (y[s] - 1.195) / 0.370, 1.0)
    # --- flanks: chevrons, disc, number, slots, plate seams
    s = t["hull"] & (ax > 0.50) & (y > -0.90) & (y < 0.93) & (np.abs(n[:, 1]) < 0.5)
    v, w = y[s], z[s]
    jag = np.interp(w, [0.15, 0.235, 0.300, 0.420, 0.480, 0.60], [0.0, 0.0, 0.060, 0.060, 0.0, 0.0])
    out = np.abs(n[s, 2]) < 0.90
    for c in (-0.430, -0.190, 0.050):
        d = v - c - jag
        tint(t, s, step(0.054, 0.049, np.abs(d)) * out, (24, 22, 20), 0.95, 0.80)
        tint(t, s, step(0.020, 0.016, np.abs(d - 0.012)) * out, (112, 110, 102), 0.95, 0.80)
        t.h[s] -= 0.004 * step(0.054, 0.049, np.abs(d)) * out
    disc(s, 0.5 + flip[s] * (v - 0.480) / 0.320, 0.5 + (w - 0.355) / 0.320, out)
    tint(t, s, stamp(text_mask("06"), 0.5 + flip[s] * (v - 0.215) / 0.190, (w - 0.415) / 0.110) * out, cream)
    tint(t, s, stamp(text_mask("TC"), 0.5 + flip[s] * (v - 0.260) / 0.075, (w - 0.545) / 0.034) * out, cream)
    darken(t, s, np.max([line(v - c, 9, 0.009) for c in (0.670, 0.330)], 0) * out, 0.65)
    slot = np.max([step(0.052, 0.046, np.abs(v - c)) for c in (0.780, 0.550)], 0) * step(0.013, 0.009, np.abs(w - 0.490))
    darken(t, s, slot * out, 0.85, 0.006)
    darken(t, s, np.max([line(v - c + 0.6 * (w - 0.58), 9, 0.016) for c in (0.45, 0.60, 0.75, 0.88)], 0) * (w > 0.545) * (w < 0.592), 0.8, 0.005)
    # Front end of the flanks: two round holes each.
    s = t["cowl"] & (n[:, 1] > 0.6) & (ax > 0.50) & (y > 0.9)
    hole = np.minimum(np.hypot(ax[s] - 0.610, z[s] - 0.450), np.hypot(ax[s] - 0.630, z[s] - 0.330))
    darken(t, s, step(0.044, 0.036, hole), 0.9, 0.008)
    # Striped bars and feet.
    s = t["stripe"]
    coat(t, s, (206, 160, 34))
    warning(t, s, y[s] + 0.5 * z[s], np.ones(s.sum(), bool), 0.120)
    # Deck: seams, slots on the hump, emblem-free grille.
    s = t["core"] & (n[:, 2] > 0.7) & (y < -0.44)
    darken(t, s, line(y[s], 0.050, 0.018) * (ax[s] > 0.25), 0.6, 0.005)
    s = t["cowl"] & (n[:, 2] > 0.8) & (y < -0.5) & (y > -1.0)
    darken(t, s, line(y[s], 0.038, 0.016) * step(0.180, 0.172, ax[s]) * step(0.130, 0.122, np.abs(y[s] + 0.760)), 0.8, 0.006)
    s = t["team"] & (n[:, 2] > 0.8) & (ax < 0.4)
    darken(t, s, outline(ax[s], y[s], 0, -0.080, 0.200, 0.190, 0.03, 0.008), 0.5)
    s = t["team"] & (np.abs(n[:, 0]) > 0.5) & (ax < 0.5) & (y > -0.3)
    darken(t, s, line(y[s], 0.048, 0.017) * step(0.110, 0.104, np.abs(y[s] - 0.020)) * step(0.052, 0.046, np.abs(z[s] - 0.725)), 0.8, 0.006)
    s = t["deck"] & (n[:, 2] > 0.8) & (ax < 0.42)
    darken(t, s, outline(x[s], y[s], 0, -1.380, 0.240, 0.220, 0.03, 0.008), 0.55)
    darken(t, s, line(y[s] + 1.110, 9, 0.022), 0.75)
    s = t["team"] & (ax > 0.60)
    warning(t, s, z[s] + y[s], z[s] < 0.215, 0.070)
    # Buckets: dark foot and rim, number on the outer side.
    s = t["pod"]
    fy = np.where(y[s] > 0, FANS["fr"][1], FANS["rr"][1])
    fx, fz = np.where(y[s] > 0, FANS["fr"][0], FANS["rr"][0]), np.where(y[s] > 0, FANS["fr"][2], FANS["rr"][2])
    a = np.arctan2(y[s] - fy, ax[s] - fx)
    for c in (0.0, 1.15):
        tint(t, s, stamp(text_mask("06"), 0.5 + flip[s] * (a - c) * FAN_R / 0.180, (z[s] - fz + 0.040) / 0.100) * (np.abs(a - c) < 0.6), cream, 0.8)
    darken(t, s, step(-0.080, -0.090, z[s] - fz), 0.35)
    # --- ramp: striped bars, disc, number, dark fields between the ribs
    s = t["ramp"]
    up_y, up_z = (HEAD[0] - FOOT[0]) / SLOPE, (HEAD[1] - FOOT[1]) / SLOPE
    along = (y[s] - FOOT[0]) * up_y + (z[s] - FOOT[1]) * up_z
    out = -(y[s] - FOOT[0]) * up_z + (z[s] - FOOT[1]) * up_y
    floor = out < 0.050
    dim = floor & (along > 0.100) & (along < 0.500) & (ax[s] < 0.60)
    t.col[s] = mix(t.col[s], t.col[s] * np.array((0.70, 0.62, 0.52), np.float32), dim.astype(np.float32))
    warning(t, s, x[s] + along, (~floor) & (np.abs(along - 0.075) < 0.030) & (ax[s] < 0.62), 0.110)
    warning(t, s, x[s] + along, (~floor) & (np.abs(along - 0.520) < 0.030) & (ax[s] < 0.51), 0.090)
    disc(s, 0.5 + x[s] / 0.250, 0.5 + (along - 0.245) / 0.250, floor)
    tint(t, s, stamp(text_mask("06"), 0.5 + (x[s] - 0.330) / 0.140, (along - 0.390) / 0.075) * floor, cream)
    s = t["roof deck ramp cabin"]
    dust = 0.25 * step(0.55, 0.75, noise(p[s], 7, 3, 77))
    t.col[s] = mix(t.col[s], rgb(92, 72, 44), dust)
