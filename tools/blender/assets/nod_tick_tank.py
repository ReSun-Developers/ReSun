"""Nod Tick Tank, 2.0 m long. Front is +Y.

Shapes after Westwood's render: a wide, low hull on two pairs of tracks behind leaning skirts, a ribbed drum between
the tracks, lamps on the front fenders, trays at the back, a long hump. The turret has round cheeks, a long gun with
a slotted muzzle and a small rotary gun beside it. Size and team areas after the original voxel model (TTNK, 0.059 m
per voxel). The plate at the back of the hump is where the turret ends up when the tank has dug itself in; the rail it
slides on runs along the hump (nod_deployed_tick_tank.py uses hull(), turret() and the paint of this file)."""
import math

NAME = "nod_tick_tank"
FOLDER, ART = "vehicles/nod", "vehicles/nod_tick_tank_art.tres"
SIZE = {"": 1024, "turret": 512}
VARIANTS = ("", "turret")
PARTS = ["hull", "skirt", "team", "steel", "dark", "track", "drum", "lamp", "tail", "gun", "vent"]

RING = (0, 0.40, 0.545)
SOCKETS = [("main", "turret", RING, 0.94, True, (0, 0, 0.315))]
DRUM_Y, DRUM_Z, DRUM_R = 0.855, 0.375, 0.130


def arch(y, side):
    """Ring for a loft that grows towards +Y, from the points (x, z) of the right half, bottom to top."""
    return [(-x, y, z) for x, z in side] + [(x, y, z) for x, z in side[::-1]]


def track(b, x0, x1):
    """One run of links."""
    b.slab([(-0.62, 0.0), (0.58, 0.0), (0.72, 0.085), (0.84, 0.185), (0.925, 0.29), (0.90, 0.385), (0.80, 0.42),
            (-0.80, 0.42), (-0.93, 0.36), (-0.945, 0.25), (-0.87, 0.12), (-0.76, 0.03)], "x", x0, x1, "track")


def hull(b, drum=None):
    """Everything but the turret. drum: name of a bone for the drum."""
    from asset_lib import rect_y

    # Belly, with the sloping bow behind the drum.
    b.loft([arch(-0.93, [(0.24, 0.20), (0.27, 0.46)]), arch(-0.86, [(0.27, 0.13), (0.27, 0.49)]), arch(0.50, [(0.27, 0.13), (0.27, 0.49)]),
            arch(0.73, [(0.26, 0.25), (0.27, 0.455)])], "hull")
    # Hump: starts low behind the turret, ends with cut corners.
    b.loft([arch(-0.965, [(0.215, 0.44), (0.205, 0.60), (0.165, 0.695)]), arch(-0.88, [(0.29, 0.46), (0.275, 0.62), (0.195, 0.745)]),
            arch(-0.70, [(0.31, 0.48), (0.30, 0.65), (0.205, 0.770)]), arch(-0.04, [(0.30, 0.48), (0.29, 0.60), (0.20, 0.690)]),
            arch(0.11, [(0.27, 0.48), (0.25, 0.505), (0.17, 0.515)])], "hull")
    # Rail on the hump and the seat at its end.
    b.loft([rect_y(0, -0.90, 0.742, 0.062, 0.030, 0.012), rect_y(0, -0.70, 0.772, 0.062, 0.026, 0.012), rect_y(0, -0.055, 0.692, 0.062, 0.026, 0.012),
            rect_y(0, 0.02, 0.62, 0.045, 0.020, 0.012)], "steel")
    with b.at(loc=(0, -0.955, 0.553), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.080, 0.0, "steel"), (0.138, 0.0, "steel"), (0.138, 0.030, "steel"), (0.118, 0.045, "team"), (0.0, 0.045, "team")], 14)
    # Raised plate in front of the turret and the ring it turns on.
    b.prism([(-0.25, 0.64, 0.450), (0.25, 0.64, 0.450), (0.255, 0.735, 0.43), (-0.255, 0.735, 0.43)],
            [(-0.22, 0.65, 0.500), (0.22, 0.65, 0.500), (0.235, 0.725, 0.475), (-0.235, 0.725, 0.475)], "hull")
    b.lathe((0, RING[1], 0), [(0.265, 0.480, "steel"), (0.265, 0.520, "steel"), (0.235, 0.538, "dark"), (0, 0.538, "dark")], 16)
    # Drum in its fork.
    if drum:
        b.bone = drum
    with b.at(loc=(0, DRUM_Y, DRUM_Z), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.0, -0.205, "steel"), (DRUM_R * 0.86, -0.205, "steel"), (DRUM_R, -0.185, "drum"), (DRUM_R, 0.185, "drum"),
                            (DRUM_R * 0.86, 0.205, "steel"), (0.0, 0.205, "steel")], 18)
    if drum:
        b.bone = "hull"
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            fork = [(0.68, 0.24), (0.86, 0.265), (0.955, 0.33), (0.955, 0.42), (0.86, 0.480), (0.68, 0.47)]
            b.slab(fork, "x", 0.212, 0.268, "hull")
            b.tube([(0.262, DRUM_Y, DRUM_Z), (0.288, DRUM_Y, DRUM_Z)], 0.062, 8, "steel", cap=True)
            track(b, 0.292, 0.425)
            track(b, 0.452, 0.588)
            # Skirt: leans out to a waist, a band of the owner's colour above it, front edge cut back.
            def plate(z, x0, x1, back, front):
                return [(x0, back, z), (x1, back, z), (x1, front, z), (x0, front, z)]

            b.loft([plate(0.075, 0.592, 0.612, -0.86, 0.565), plate(0.345, 0.592, 0.655, -0.985, 0.790), plate(0.405, 0.592, 0.655, -0.990, 0.830),
                    plate(0.470, 0.560, 0.600, -0.970, 0.800)], ["skirt", "skirt", "team"], top="team", floor=True)
            # Shelf over the tracks.
            b.loft([plate(0.415, 0.255, 0.594, -0.955, 0.70), plate(0.500, 0.255, 0.565, -0.950, 0.66)], "hull")
            # Front fender with a turned down lip and two lamps.
            b.loft([[(0.618, 0.52, 0.485), (0.285, 0.52, 0.485), (0.285, 0.52, 0.525), (0.600, 0.52, 0.525)],
                    [(0.632, 0.84, 0.470), (0.285, 0.84, 0.470), (0.285, 0.84, 0.520), (0.610, 0.84, 0.520)],
                    [(0.632, 0.965, 0.425), (0.330, 0.965, 0.425), (0.330, 0.965, 0.475), (0.610, 0.965, 0.475)]], "team")
            for x in (0.385, 0.530):
                b.tube([(x, 0.665, 0.540), (x, 0.78, 0.558), (x, 0.862, 0.556)], [0.030, 0.045, 0.047], 8, "hull", cap=True)
                b.tube([(x, 0.858, 0.556), (x, 0.872, 0.556)], [0.040, 0.034], 8, "lamp", cap=True)
            # Tray at the back.
            for x0, x1 in ((0.555, 0.600), (0.335, 0.372)):
                b.slab([(-0.955, 0.49), (-0.58, 0.49), (-0.58, 0.605), (-0.985, 0.605)], "x", x0, x1, "team")
                b.slab([(-0.58, 0.49), (-0.20, 0.49), (-0.20, 0.515), (-0.58, 0.605)], "x", x0, x1, "team")
            b.box((0.4635, -0.955, 0.545), (0.185, 0.050, 0.112), "team", floor=True)
            b.prism([(0.370, -0.62, 0.49), (0.557, -0.62, 0.49), (0.557, -0.20, 0.49), (0.370, -0.20, 0.49)],
                    [(0.370, -0.62, 0.560), (0.557, -0.62, 0.560), (0.557, -0.20, 0.500), (0.370, -0.20, 0.500)], "team", floor=True)
            b.prism([(0.370, -0.94, 0.495), (0.557, -0.94, 0.495), (0.557, -0.60, 0.495), (0.370, -0.60, 0.495)],
                    [(0.370, -0.94, 0.520), (0.557, -0.94, 0.520), (0.557, -0.60, 0.520), (0.370, -0.60, 0.520)], "vent", floor=True)
            # Tail: lamp and exhaust.
            b.box((0.465, -0.968, 0.452), (0.13, 0.030, 0.040), "tail", floor=True)
            b.tube([(0.155, -0.88, 0.30), (0.155, -1.000, 0.31)], 0.042, 8, "steel", cap=True)


def turret(b):
    """Origin on the ring, gun along +Y."""
    from asset_lib import rect_y

    b.lathe((0, 0, 0), [(0.160, -0.010, "steel"), (0.235, -0.010, "steel"), (0.235, 0.018, "steel"), (0.215, 0.030, "hull"), (0.170, 0.115, "hull"), (0, 0.115, "hull")], 14)
    # Body: wedge that opens towards the guns, louvres under it.
    b.loft([arch(-0.235, [(0.105, 0.115), (0.135, 0.20), (0.085, 0.300)]), arch(-0.150, [(0.145, 0.075), (0.180, 0.20), (0.115, 0.345)]),
            arch(0.040, [(0.150, 0.070), (0.185, 0.20), (0.120, 0.355)]), arch(0.215, [(0.115, 0.090), (0.130, 0.20), (0.085, 0.305)])], "hull", cap=False)
    b.loft([arch(0.215, [(0.115, 0.090), (0.130, 0.20), (0.085, 0.305)]), arch(0.190, [(0.100, 0.105), (0.112, 0.20), (0.075, 0.290)])], "hull", top="vent", floor=False)
    # Mantlet.
    b.loft([rect_y(0, 0.12, 0.285, 0.070, 0.060, 0.02), rect_y(0, 0.235, 0.290, 0.062, 0.056, 0.02), rect_y(0, 0.275, 0.292, 0.050, 0.046, 0.016)], "gun")
    # Hatch with two periscopes.
    b.lathe((-0.015, -0.070, 0), [(0.082, 0.340, "dark"), (0.082, 0.366, "dark"), (0.066, 0.378, "dark"), (0, 0.378, "dark")], 10)
    for x in (-0.062, 0.035):
        b.box((x, 0.045, 0.362), (0.040, 0.034, 0.030), "steel", taper=0.007)
    # Bustle on its pipes.
    b.loft([rect_y(0, -0.375, 0.225, 0.150, 0.060, 0.028), rect_y(0, -0.350, 0.225, 0.172, 0.080, 0.028), rect_y(0, -0.250, 0.225, 0.172, 0.080, 0.028),
            rect_y(0, -0.225, 0.225, 0.145, 0.060, 0.028)], "hull")
    outline = [(0.120, 0.022), (0.052, 0.180), (0.040, 0.245), (0.0, 0.290), (-0.052, 0.306), (-0.104, 0.290), (-0.144, 0.245), (-0.152, 0.180), (-0.185, 0.022)]
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Cheek with a round top, on a strut that is thicker at its foot. It leans in.
            for x0, x1, part, k in ((0.282, 0.322, "team", 1.0), (0.225, 0.284, "hull", 0.86)):
                lo, hi = ([(x - 0.16 * z, -0.045 + (y + 0.045) * k, z * k + 0.022 * (1 - k)) for y, z in outline] for x in (x0, x1))
                b.prism(lo, hi, part, floor=True)
            b.tube([(0.10, -0.06, 0.200), (0.235, -0.06, 0.200)], 0.052, 7, "dark")
            b.tube([(0.225, -0.10, 0.225), (0.200, -0.20, 0.235), (0.150, -0.245, 0.235)], 0.036, 6, "gun")
            # Long plate from the mantlet down to the cheek.
            b.prism([(0.080, 0.310, 0.325), (0.222, -0.010, 0.215), (0.222, -0.010, 0.115), (0.080, 0.310, 0.255)],
                    [(0.100, 0.318, 0.320), (0.246, 0.012, 0.205), (0.250, 0.012, 0.105), (0.105, 0.318, 0.250)], "hull", floor=True)
    # Gun: sleeve, three bright rods, collar, barrel, slotted muzzle.
    with b.at(loc=(0, 0.26, 0.292), rot=(2.0, 0, 0)):
        def y(*pairs):
            b.tube([(0, v, 0) for v, _ in pairs], [r for _, r in pairs], 10, "gun", cap=True)

        y((0.0, 0.043), (0.050, 0.043), (0.051, 0.030), (0.200, 0.030), (0.201, 0.046), (0.262, 0.044), (0.263, 0.034), (0.470, 0.031))
        for a in (30, 90, 150):
            x, z = 0.036 * math.cos(math.radians(a)), 0.036 * math.sin(math.radians(a))
            b.tube([(x, 0.045, z), (x, 0.205, z)], 0.0095, 4, "steel")
        b.tube([(0, v, 0) for v in (0.468, 0.480, 0.662, 0.680)], [0.034, 0.045, 0.045, 0.038], 10, "gun", cap=True)
    # Small rotary gun, on the right as in the render.
    b.box((0.150, 0.205, 0.180), (0.080, 0.130, 0.085), "hull", floor=True, taper=0.012)
    b.tube([(0.150, v, 0.186) for v in (0.265, 0.300, 0.301, 0.560)], [0.034, 0.034, 0.025, 0.025], 8, "steel", cap=True)
    for v in (0.372, 0.445, 0.518):
        b.tube([(0.150, v, 0.186), (0.150, v + 0.020, 0.186)], 0.033, 8, "gun", cap=True)


def shape(b, variant):
    if variant == "turret":
        turret(b)
    else:
        b.bone = "hull"
        hull(b, "drum")


JOINTS = {"hull": (None, (0, 0, 0.25)), "drum": ("hull", (0, DRUM_Y, DRUM_Z))}


# The turret does not take part in clips, so the hull only trembles.
def idle(t):
    return {"hull": ((0, 0, 0.0012 * math.sin(math.tau * 9 * t)), (0, 0.06 * math.sin(math.tau * 7 * t), 0))}


def move(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.004 * math.sin(3 * a)), (0.35 * math.sin(2 * a), 0.25 * math.sin(3 * a + 1), 0)), "drum": ((0, 0, 0), (-360 * t, 0, 0))}


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 8)
    return {"hull": ((0, -0.010 * kick, 0), (0.8 * kick, 0, 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.9, move), "fire": (0.4, fire)}


def sign(t, s, right, up, width, mask=1.0, worn=0.45):
    """The Brotherhood's sign from paint_lib on the texels s: a black shield, on it frame and tail in the owner's colour, worn
    like the paint around it. right, up: metres from its middle, as the onlooker sees them; width: metres across the frame."""
    import numpy as np
    from paint_lib import mix, nod_emblem, nod_shield, noise, rgb, stamp, step

    n = int(np.clip(width * t.density, 48, 512))  # as fine as the texture, so that the thin parts stay smooth
    mark, shield = (m(n * 8).reshape(n, 8, n, 8).mean((1, 3)) for m in (nod_emblem, nod_shield))
    u, v = np.asarray(right) / width, np.asarray(up) / width
    p = t.p[s]
    chips = 1 - worn * step(0.64, 0.72, noise(p, 34, 3, 55))
    # A narrow black rim outside the frame, for signs on plates of the owner's colour.
    shield = stamp(shield, u / 1.09 + 0.5, v / 1.09 + 0.5) * mask * (1 - 0.5 * worn * step(0.70, 0.76, noise(p, 34, 3, 57)))
    mark = stamp(mark, u + 0.5, v + 0.5) * mask * chips
    # Paler than the full colour of the owner, so that it stands out from the black in the shade as well.
    t.col[s] = mix(mix(t.col[s], rgb(17, 16, 18), 0.96 * shield), rgb(250, 250, 250), mark)
    t.team[s] = np.maximum(t.team[s] * (1 - shield), 0.90 * mark)
    t.ao[s] = np.maximum(t.ao[s], 0.9 * mark)
    t.rough[s], t.metal[s] = mix(t.rough[s], 0.62, shield), t.metal[s] * (1 - shield)


def darken(t, sel, mask, amount=0.65, depth=0.003):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def rust(t, sel, amount, floor=0.0):
    """Thin orange stains that run down, mostly low on the plate."""
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    m = step(0.60, 0.80, noise(p, (15, 15, 5), 4, 61)) * step(0.45, 0.05, p[:, 2] - floor)
    t.col[sel] = mix(t.col[sel], rgb(112, 74, 40), amount * m)
    t.rough[sel] = np_max(t.rough[sel], 0.8 * m)


def np_max(a, b):
    return a * (a > b) + b * (b >= a)


def paint_common(t, on):
    """Materials both halves share."""
    from paint_lib import armour, metal, rgb, team_paint

    armour(t, t["hull"] & on, rgb(76, 76, 81), 1.0, 0.7)
    armour(t, t["skirt"] & on, rgb(104, 104, 111), 1.0, 0.8)
    team_paint(t, t["team"] & on, 0.80, 0.68)
    metal(t, t["steel"] & on, rgb(142, 142, 150), 1.0, 0.40, 0.75)
    metal(t, t["dark"] & on, rgb(42, 42, 46), 0.8, 0.6, 0.4)
    metal(t, t["gun"] & on, rgb(86, 86, 92), 1.3, 0.4, 0.7)
    for name, colour, glow in (("lamp", (255, 250, 232), (255, 244, 210)), ("tail", (190, 24, 16), (220, 26, 14))):
        s = t[name] & on
        t.col[s], t.glow[s], t.rough[s] = rgb(*colour), rgb(*glow), 0.22


def paint_hull(t, on, lean=0.0):
    """Paint of hull(); t.p and t.n must be in the tank's own axes for the texels in `on`. lean: how many degrees the tank is
    tipped onto its nose, so that the sign stays upright."""
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step

    paint_common(t, on)
    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    # Skirt: three joints that lean like the front edge, a rib under the band, bolts.
    s = t["skirt"] & on & (np.abs(n[:, 0]) > 0.6)
    v = y[s] - 0.18 * (z[s] - 0.2)
    darken(t, s, np.maximum.reduce([line(v - c, 9, 0.011) for c in (0.33, -0.12, -0.56)]) * (z[s] < 0.352), 0.75)
    darken(t, s, line(z[s] - 0.352, 9, 0.010), 0.6)
    bolts = step(0.012, 0.008, np.hypot(np.abs((v + 0.12) / 0.45 % 1 - 0.5) * 0.45 - 0.19, z[s] - 0.315))
    t.col[s] = mix(t.col[s], rgb(130, 130, 136), 0.6 * bolts)
    t.h[s] += 0.003 * bolts
    rust(t, t["skirt"] & on, 0.75)
    # Band: dark line along the middle, as if of two plates.
    s = t["team"] & on & (ax > 0.59) & (z < 0.48) & (y < 0.80) & (np.abs(n[:, 0]) > 0.3)
    darken(t, s, line(z[s] - 0.424, 9, 0.007), 0.6)
    # Tracks: a wave on every link.
    s = t["track"] & on
    metal(t, s, rgb(66, 64, 63), 1.0, 0.75, 0.5)
    face = np.abs(n[s, 0]) < 0.5
    along = np.where(y[s] > 0, 1, -1) * z[s] * 1.0
    along = np.where(np.abs(n[s, 2]) > 0.75, y[s], along)
    wave = 0.012 * np.abs((ax[s] / 0.045) % 1 - 0.5) * 2
    bars = line(along + wave, 0.030, 0.013) * face
    t.col[s] *= (0.62 + 0.75 * bars)[:, None]
    t.h[s] += 0.004 * bars
    side = ~face
    t.col[s] = np.where(side[:, None], t.col[s] * (1 - 0.6 * line(y[s], 0.10, 0.02))[:, None], t.col[s])
    t.col[s] = mix(t.col[s], rgb(104, 82, 56), 0.40 * step(0.45, 0.70, noise(p[s], 9, 4, 63)) * step(0.32, 0.05, z[s]))
    # Drum: fine ribs along its axis.
    s = t["drum"] & on
    t.ao[s] = np.maximum(t.ao[s], 0.85)  # it turns, so no side of it stays in the shade
    metal(t, s, rgb(158, 158, 164), 0.7, 0.42, 0.7)
    a = np.degrees(np.arctan2(z[s] - DRUM_Z, y[s] - DRUM_Y))
    ribs = line(a, 9, 3.6)
    t.col[s] *= (1 - 0.62 * ribs)[:, None]
    t.h[s] -= 0.004 * ribs
    t.col[s] = mix(t.col[s], rgb(128, 90, 52), 0.40 * step(0.55, 0.75, noise(p[s], (9, 5, 5), 4, 64)))
    # Vents at the bottom of the trays.
    s = t["vent"] & on
    t.col[s], t.rough[s], t.metal[s] = rgb(96, 96, 102), 0.5, 0.6
    slat = line(y[s], 0.045, 0.026)
    t.col[s] *= (1 - 0.88 * slat)[:, None]
    t.h[s] -= 0.006 * slat
    # Hump: one long panel on each flank, louvres behind the turret.
    s = t["hull"] & on & (z > 0.52) & (y < 0.0) & (y > -0.90)
    flank = np.abs(n[s, 0]) > 0.80
    u, w = y[s] + 0.30, z[s] - np.interp(-y[s], (0.04, 0.70), (0.55, 0.57))
    d = np.maximum(np.abs(u) - 0.21, np.abs(w) - 0.034)
    darken(t, s, step(0.008, 0.004, np.abs(d)) * flank, 0.7)
    slats = line(y[s], 0.030, 0.014) * (np.abs(y[s] + 0.42) < 0.075) * (np.abs(w) < 0.024) * flank
    darken(t, s, slats, 0.85, 0.005)
    # Top of the hump: long covers beside the rail.
    top = n[s, 2] > 0.85
    d = np.maximum(np.abs(y[s] + 0.40) - 0.27, np.abs(ax[s] - 0.133) - 0.042)
    darken(t, s, step(0.008, 0.004, np.abs(d)) * top, 0.7)
    # Bow plate and belly.
    s = t["hull"] & on & (n[:, 2] > 0.4) & (y > 0.68)
    darken(t, s, line(x[s], 0.05, 0.014) * (np.abs(x[s]) < 0.17), 0.7)
    # Rail: a slot down its middle.
    s = t["steel"] & on & (z > 0.60) & (y > -0.92) & (y < 0.06) & (ax < 0.08)
    darken(t, s, step(0.020, 0.014, ax[s]) * (n[s, 2] > 0.4), 0.8, 0.006)
    # Seat at the back: ring of bolts.
    s = t["team"] & on & (y < -0.97) & (ax < 0.16)
    r, a = np.hypot(x[s], z[s] - 0.553), np.degrees(np.arctan2(z[s] - 0.553, x[s]))
    darken(t, s, np.maximum(line(r - 0.080, 9, 0.010), line(a, 45, 7) * step(0.010, 0.006, np.abs(r - 0.100))), 0.75)
    # Exhausts are open.
    s = t["steel"] & on & (y < -0.995)
    darken(t, s, step(0.034, 0.028, np.hypot(ax[s] - 0.155, z[s] - 0.31)), 0.9)
    # Dust.
    s = t["hull skirt team steel"] & on
    dust = step(0.34, 0.06, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.40 * dust * (1 - 0.6 * t.team[s]))
    # The sign on the armour plate below the tray.
    s = t["skirt"] & on & (np.abs(n[:, 0]) > 0.6)
    c, sn = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    fore, high = y[s] + 0.722, z[s] - 0.212
    sign(t, s, np.sign(x[s]) * (c * fore + sn * high), c * high - sn * fore, 0.245)


def paint_turret(t, on):
    import numpy as np
    from paint_lib import line, rgb, step

    paint_common(t, on)
    p, n = t.p, t.n
    x, y, z = p.T
    s = t["vent"] & on
    t.col[s], t.rough[s], t.metal[s] = rgb(100, 100, 106), 0.5, 0.6
    slat = line(x[s], 0.034, 0.018) * (z[s] < 0.235)
    t.col[s] *= (0.45 - 0.37 * slat)[:, None]
    t.h[s] -= 0.006 * slat
    # Muzzle: the slot through both sides and the bore.
    s = t["gun"] & on & (y > 0.70)
    slot = (np.abs(n[s, 0]) > 0.55) * step(0.018, 0.012, np.abs(z[s] - 0.292 - 0.035 * (y[s] - 0.26))) * step(0.062, 0.054, np.abs(y[s] - 0.825))
    bore = (n[s, 1] > 0.8) * step(0.028, 0.024, np.hypot(x[s], z[s] - 0.292 - 0.035 * (y[s] - 0.26)))
    darken(t, s, np.maximum(slot, bore), 0.92, 0.006)
    # Rotary gun: gaps between the barrels.
    s = t["steel"] & on & (np.hypot(x - 0.150, z - 0.186) < 0.036) & (y > 0.30)
    a = np.degrees(np.arctan2(z[s] - 0.186, x[s] - 0.150))
    darken(t, s, line(a, 60, 22) * (n[s, 1] < 0.7), 0.85)
    darken(t, s, (n[s, 1] > 0.7) * step(0.012, 0.009, np.hypot(x[s] - 0.150, z[s] - 0.186)), 0.8)
    # Bustle: box with a lid.
    s = t["hull"] & on & (y < -0.24) & (z > 0.15)
    d = np.maximum(np.abs(x[s]) - 0.120, np.abs(y[s] + 0.300) - 0.030) * (n[s, 2] > 0.7) + (n[s, 2] <= 0.7)
    darken(t, s, step(0.007, 0.003, np.abs(d)), 0.7)
    darken(t, s, line(x[s], 0.040, 0.018) * (n[s, 1] < -0.7) * (np.abs(x[s]) < 0.11) * (np.abs(z[s] - 0.225) < 0.030), 0.85, 0.005)
    # Cheeks: a seam that follows their outline.
    s = t["team"] & on & (np.abs(n[:, 0]) > 0.7)
    d = np.abs(np.hypot(y[s] + 0.052, np.maximum(z[s] - 0.200, 0)) - 0.066)
    darken(t, s, step(0.007, 0.003, d) * (z[s] > 0.10), 0.55)


def paint(t, variant):
    import numpy as np

    every = np.ones(len(t.p), bool)
    (paint_turret if variant == "turret" else paint_hull)(t, every)
