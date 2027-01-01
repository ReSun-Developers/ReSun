"""Orca transport, front +Y, 4.1 m long. The voxel fixes length, landing pad positions and fan layout.
The shallow windscreen, wraparound sill, lamp cages and recessed front fans follow Westwood's tesv002,
003, 008, 009 and orcatp. The stepped spine and cargo door are clearest in tesv004 and the side in tesv007.
"""
import math

from gdi_orca_fighter import blades, bulb, fittings, orca_paint, ring, spin
from kit import prune

NAME = "gdi_orca_transport"
FOLDER = "aircraft/gdi"
ART = "aircraft/gdi_orca_transport_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
SHARP = 38
PARTS = ["hull", "cabin", "roof", "deck", "ramp", "pod", "foot", "team", "olive", "cowl", "core", "steel", "dark", "duct", "blade", "hub", "gun", "stripe", "lamp", "red", "sill", "guard", "rail", "grille", "trim", "wing"]
BEVEL = 0.008
FANS = {"fl": (-0.671, 1.150, 0.618), "fr": (0.671, 1.150, 0.618),
        "rl": (-0.891, -1.220, 0.492), "rr": (0.891, -1.220, 0.492)}
SILL, ROOF = 0.566, 0.820
FLANK = [(0.525, 0.172), (0.775, 0.183), (0.924, 0.399), (0.778, 0.645), (0.635, 0.706)]
FOOT, HEAD = (-2.008, 0.177), (-1.704, 0.713)
SLOPE = math.hypot(HEAD[0] - FOOT[0], HEAD[1] - FOOT[1])


def lean(z):
    return FOOT[0] + (z - FOOT[1]) * (HEAD[0] - FOOT[0]) / (HEAD[1] - FOOT[1])


def on_ramp(x, s, out=0.0):
    """Point on the door, s metres up the slope and out metres towards the viewer."""
    dy, dz = (HEAD[0] - FOOT[0]) / SLOPE, (HEAD[1] - FOOT[1]) / SLOPE
    return (x, FOOT[0] + dy * s - dz * out, FOOT[1] + dz * s + dy * out)


def cabin(b):
    def level(z, w, front, back=0.926):
        return [(-w, back, z), (w, back, z), (w, front, z), (-w, front, z)]

    # Undercut below the brow. The lower vision strip wraps the front corners.
    b.loft([level(0.209, 0.181, 1.651), level(0.264, 0.244, 1.774),
            level(0.427, 0.451, 1.973), level(SILL, 0.451, 1.973),
            level(ROOF, 0.229, 1.548)], ["olive", "trim", "sill", "cabin"], top="roof")
    b.prism(level(ROOF - 0.007, 0.240, 1.566, 0.855),
            level(ROOF + 0.011, 0.230, 1.553, 0.864), "roof")
    # The guards turn back down the flanks, leaving the outside of each lamp pair open.
    for side in (-1, 1):
        with b.at(mirror=side < 0):
            b.tube([(0.427, 1.715, 0.435), (0.469, 1.752, 0.423),
                    (0.469, 1.970, 0.423), (0.457, 2.003, 0.429),
                    (0.249, 2.006, 0.429), (0.131, 2.006, 0.379),
                    (0.104, 2.006, 0.352), (0.104, 2.006, 0.248),
                    (0.132, 2.006, 0.213), (0.171, 2.006, 0.197),
                    (0.441, 2.006, 0.197), (0.465, 1.978, 0.197),
                    (0.465, 1.762, 0.197), (0.465, 1.729, 0.230),
                    (0.465, 1.729, 0.397), (0.441, 1.741, 0.429)], 0.017, 6, "guard")
            b.tube([(0.337, 2.006, 0.198), (0.337, 2.006, 0.423)], 0.016, 6, "guard")
            # Each lamp sits on the lower rail, with a metal housing and a luminous lens.
            for x in (0.271, 0.402):
                b.box((x, 1.990, 0.245), (0.108, 0.058, 0.068), "steel")
                b.box((x, 2.021, 0.245), (0.090, 0.016, 0.048), "lamp")
    b.tube([(-0.104, 2.006, 0.302), (0.104, 2.006, 0.302)], 0.016, 6, "guard")


def pod(b, r):
    # The lift ring flares towards the intake. The inner lip overhangs the blades.
    b.lathe((0, 0, 0), [(r * 0.735, -0.169, "olive"), (r * 0.855, -0.076, "pod"),
                        (r, 0.100, "gun"), (r, 0.132, "gun"), (r * 0.873, 0.132, "duct"),
                        (r * 0.828, -0.006, "duct"), (0, -0.006, "duct")], 16)


def gear(b, x, y):
    # A recessed suspension boot over a steel shoe. The top block sits in the hull.
    b.box((x, y, 0.168), (0.233, 0.296, 0.112), "foot", taper=-0.024)
    b.box((x, y, 0.082), (0.145, 0.172, 0.101), "steel")
    b.box((x, y, 0.025), (0.245, 0.384, 0.050), "steel", taper=0.033)


def body(b):
    neck = [(0.442, 0.172), (0.577, 0.183), (0.634, 0.402), (0.584, 0.645), (0.508, 0.687)]
    shoulder = [(0.420, 0.206), (0.708, 0.218), (0.821, 0.400), (0.698, 0.604), (0.601, 0.672)]
    b.loft([ring(-1.540, neck), ring(-0.942, neck), ring(-0.881, FLANK), ring(0.852, FLANK),
            ring(0.955, shoulder)], ["hull", "hull", "hull", "olive"], floor=False, top="cowl")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Cabin-to-fan pylon and the flat wing wrapping the back of the front fan.
            b.loft([[(0.227, y, 0.389), (0.227, y, 0.817), (w, y, 0.752), (w, y, 0.425)]
                    for y, w in ((0.893, 0.558), (1.134, 0.463))], "cowl")
            wing = [(0.318, 0.748), (0.749, 0.764), (0.868, 0.895), (0.884, 1.093),
                    (0.809, 0.999), (0.685, 0.923), (0.547, 0.966), (0.467, 1.122), (0.318, 1.122)]
            b.slab(wing, "z", 0.694, 0.741, "wing")
            # Forward bulkhead visible outside the fan ring with its two round ports.
            b.loft([[(0.697, y, 0.456), (0.697, y, 0.707), (w, y, 0.692), (w, y, 0.456)]
                    for y, w in ((0.851, 0.890), (0.968, 0.864))], "wing")
            b.tube([(0.390, 1.150, 0.593), (0.551, 1.150, 0.593)], 0.087, 6, "cowl")
            # The raised leading vane above the shoulder casts a thin shadow on the flank.
            b.prism([(0.615, 0.375, 0.695), (0.686, 0.375, 0.677),
                     (0.686, 0.872, 0.670), (0.615, 0.872, 0.698)],
                    [(0.716, 0.426, 0.780), (0.801, 0.426, 0.750),
                     (0.801, 0.855, 0.750), (0.716, 0.855, 0.780)], "hull")
            b.beam((0.572, 0.878, 0.705), (0.572, -1.498, 0.689), 0.069, 0.048, "rail")
            # Rear fan bearing and swept deflector ahead of it.
            b.tube([(0.564, -1.220, 0.463), (0.803, -1.220, 0.463)], 0.081, 7, "cowl")
            b.loft([[(x, y0, z0), (x, y1, z0), (x, y1 - c, z1), (x, y0, z1)] for x, y0, y1, z0, z1, c in
                    ((0.650, -0.934, -0.575, 0.232, 0.712, 0.100),
                     (0.867, -0.945, -0.657, 0.205, 0.637, 0.070),
                     (1.080, -0.966, -0.864, 0.182, 0.364, 0.045))], "team", floor=False)
            b.tube([(0.759, -0.623, 0.174), (0.759, 0.422, 0.174)], 0.034, 6, "stripe", cap=True)
            for x, y in ((0.708, 0.640), (0.697, -0.771), (0.689, -1.671)):
                gear(b, x, y)


def decks(b):
    # Wide intake throat with a rib either side of two dark swept channels.
    b.loft([ring(0.148, [(0.322, 0.664), (0.553, 0.701), (0.401, 0.813)]),
            ring(0.519, [(0.322, 0.660), (0.533, 0.700), (0.308, 0.766)]),
            ring(1.039, [(0.312, 0.590), (0.509, 0.683), (0.240, 0.773)])], "core", floor=False)
    for x0, x1 in ((0, 0), (0.339, 0.227), (-0.339, -0.227)):
        b.loft([[(x + w, y, z - 0.092), (x - w, y, z - 0.092), (x - w * 0.60, y, z),
                 (x + w * 0.60, y, z)] for x, y, z, w in
                ((x0, 0.124, 0.924, 0.085), (x0, 0.271, 0.853, 0.085),
                 ((x0 + x1) / 2, 0.555, 0.813, 0.077), (x1, 1.054, 0.807, 0.066))],
               "cowl", floor=False)
    b.loft([ring(y, [(0.306, 0.650), (0.493, 0.690), (w, z - 0.031), (w - 0.102, z)])
            for y, z, w in ((-0.578, 0.792, 0.365), (-0.446, 0.904, 0.389),
                            (-0.207, 0.958, 0.398), (0.078, 0.958, 0.398),
                            (0.155, 0.924, 0.388))], "team", top="duct")
    # Twin exhaust nozzles, recessed and black at the mouth.
    for x in (-0.149, 0.149):
        with b.at(loc=(x, -0.451, 0.806), rot=(90, 0, 0)):
            b.lathe((0, 0, 0), [(0.067, -0.042, "steel"), (0.057, 0.124, "steel"),
                                (0.040, 0.124, "duct"), (0, 0.098, "duct")], 8)
    b.box((0, -0.815, 0.704), (0.891, 0.620, 0.100), "grille", taper=0.029)
    # The dark transverse slot sits between the ramp's head and the raised cargo roof.
    b.loft([ring(y, [(0.451, 0.660), (0.549, 0.712), (0.434, z - 0.026), (0.371, z)])
            for y, z in ((-1.715, 0.843), (-1.637, 0.889), (-1.111, 0.879), (-1.008, 0.781))],
           "deck")
    b.loft([ring(-1.737, [(0.429, 0.709), (0.397, 0.798)]),
            ring(-1.670, [(0.430, 0.709), (0.399, 0.800)])], "duct", cap=False)
    b.loft([ring(y, [(0.408, 0.785), (0.427, 0.813), (0.366, z)])
            for y, z in ((-1.812, 0.818), (-1.653, 0.877), (-1.577, 0.878))], "deck")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.prism([(0.406, -1.793, 0.706), (0.508, -1.775, 0.706),
                     (0.508, -1.667, 0.706), (0.406, -1.667, 0.706)],
                    [(0.369, -1.795, 0.798), (0.419, -1.795, 0.812),
                     (0.419, -1.670, 0.826), (0.369, -1.670, 0.828)], "deck")


def rear(b):
    half = [(0.536, 0.167), (0.825, 0.187), (0.928, 0.418), (0.755, 0.647), (0.542, 0.713)]
    edge = [(x, lean(z), z) for x, _, z in ring(0, half)]
    b.loft([edge, ring(-1.581, half), ring(-1.491, [(x * 0.956, z) for x, z in half])], "hull")

    def door(k, out):
        shape = [(-0.811, 0.001), (0.811, 0.001), (0.856, 0.332), (0.673, 0.612),
                 (-0.673, 0.612), (-0.856, 0.332)]
        return [on_ramp(x * k, 0.306 + (s - 0.306) * k, out) for x, s in shape]

    b.loft([door(1.0, -0.012), door(1.0, 0.025), door(0.977, 0.044)],
           ["duct", "ramp"], top="ramp", floor=False)
    b.tube([(-0.624, -2.046, 0.193), (0.624, -2.046, 0.193)], 0.039, 7, "stripe")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.tube([(0.577, -2.046, 0.193), (0.831, -2.046, 0.193)], 0.043, 7, "steel", cap=True)
            b.slab([(-2.077, 0.168), (-2.015, 0.155), (-1.911, 0.364), (-1.951, 0.397)],
                   "x", 0.798, 0.844, "steel")


def shape(b, variant):
    b.bone = "hull"
    cabin(b)
    body(b)
    decks(b)
    rear(b)
    b.bone = "beacon"
    bulb(b, (0, -0.242, 0.954), 0.019, "red")
    for name, at in FANS.items():
        r = 0.214 if name.startswith("f") else 0.246
        b.bone = f"pod_{name}"
        with b.at(loc=at):
            pod(b, r)
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            blades(b, r, 0.060, 8, height=0.078, hub=0.248)
    prune(b, keep=("fan_fl", "fan_fr", "fan_rl", "fan_rr"), turns=24, ups=(-5, 3, 14, 32, 60))


JOINTS = {"hull": (None, (0, 0, 0.40)), "beacon": ("hull", (0, -0.242, 0.954)),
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


def stencil(t, sel, text, u, v, high, opacity=0.84):
    """The pale airframe number repeated on the flanks, fan housings and rear door."""
    import materials as m
    from paint_lib import mix, stamp, text_mask

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    ink = stamp(mask, 0.5 + u / wide, 0.5 + v / high)
    t.col[sel] = mix(t.col[sel], m.P["steel_light"], opacity * ink)


def layout(t):
    import materials as m
    import numpy as np
    from gdi_disruptor import emblem
    from paint_lib import mix, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side = np.abs(x), np.sign(x)
    for part, colour, tone in (("hull", "gdi_main", 1), ("cabin", "gdi_main", 0), ("roof", "gdi_light", 1),
                               ("deck", "gdi_light", 0), ("ramp", "gdi_light", 2), ("pod", "gdi_main", -3),
                               ("foot", "gdi_dark", 0), ("olive", "gdi_dark", 0), ("team", "team", 0),
                               ("cowl", "steel_dark", -9), ("core", "machinery", 0), ("grille", "steel_dark", -4),
                               ("sill", "gdi_olive", 0), ("rail", "gdi_main", -3), ("wing", "steel_dark", -6),
                               ("trim", "gdi_dark", 0), ("guard", "machinery", -7)):
        m.coat(t, t[part], colour, tone)
    fittings(t)
    # Forward skylight and badge on the flat cabin roof in tesv003.
    s = t["roof"] & (n[:, 2] > 0.8)
    m.hole(t, s, x[s], y[s], (-0.157, 0.157, 1.324, 1.517), "steel_dark", 0.009, 0.022)
    emblem(t, s, -x[s], 1.097 - y[s], 0.286)
    # The lower facet carries the crest, the upper one has three vision slots.
    flank = t["hull"] & (ax > 0.55) & (y > -0.88) & (y < 0.85) & (np.abs(n[:, 1]) < 0.25)
    s = flank & (np.abs(n[:, 2]) < 0.9)
    v, w = y[s], z[s]
    for at in (0.117, 0.341, 0.586):
        m.seam(t, s, v - at, "flap")
    m.darken(t, s, 5 * step(0.345, 0.336, v) * step(0.111, 0.124, v))
    # Two double black bands bend about the chine, leaving a metal stripe between.
    jag = np.interp(w, [0.18, 0.27, 0.345, 0.464, 0.518, 0.666], [0, 0, 0.049, 0.049, 0, 0])
    for c in (-0.456, -0.122):
        d = np.abs(v - c - jag)
        m.darken(t, s, 9 * step(0.096, 0.078, d))
        line = step(0.020, 0.013, np.abs(d - 0.054))
        t.col[s] = mix(t.col[s], m.P["gap"], line)
        m.seam(t, s, v - c - jag, "flap")
    s = flank & (z > 0.400)
    for at in (0.229, 0.466, 0.704):
        m.hole(t, s, y[s], z[s], (at - 0.052, at + 0.052, 0.492, 0.515), frame=0.005, deep=0.016)
    stencil(t, s, "06", side[s] * (y[s] - 0.228), z[s] - 0.441, 0.066)
    stencil(t, s, "TC", side[s] * (y[s] - 0.228), z[s] - 0.567, 0.043)
    s = flank & (z < 0.400)
    emblem(t, s, side[s] * (y[s] - 0.465), (z[s] - 0.291) * 1.20, 0.198)

    # The shoulders end in a metal web with two circular ports, seen in tesv003.
    s = t["wing"] & (n[:, 1] > 0.95)
    for at in (0.545, 0.628):
        d = np.hypot(ax[s] - 0.813, z[s] - at)
        ink = step(0.035, 0.026, d)
        t.col[s] = mix(t.col[s], m.P["gap"], ink)
        t.h[s] -= 0.014 * ink
        t.metal[s] *= 1 - ink
    s = t["wing"] & (n[:, 2] > 0.9)
    for at in (0.826, 0.908):
        d = np.hypot(ax[s] - 0.769, y[s] - at)
        ink = step(0.037, 0.029, d)
        t.col[s] = mix(t.col[s], m.P["gap"], ink)
        t.h[s] -= 0.016 * ink
        t.metal[s] *= 1 - ink
    s = t["pod"] & (y > 0.0) & (x < 0) & (n[:, 1] > 0.35)
    stencil(t, s, "06", -x[s] - 0.671, z[s] - 0.624, 0.086, 0.38)
    s = t["rail"]
    for at in (0.4, -0.16, -0.753, -1.041):
        m.seam(t, s, y[s] - at, "flap")
    s = t["grille"] & (n[:, 2] > 0.7)
    m.vent(t, s, y[s], x[s], (-0.994, -0.615, -0.340, 0.340), 0.022, 0.024)
    m.smudge(t, s, "gap", 0.44 * step(-0.967, -0.520, y[s]) * step(0.125, 0.040, np.abs(ax[s] - 0.149)))
    s = t["team"] & (ax < 0.516) & (np.abs(n[:, 0]) > 0.5)
    for pos in (-0.032, 0.027, 0.086):
        m.hole(t, s, y[s] - 0.38 * (z[s] - 0.880), z[s], (pos - 0.013, pos + 0.013, 0.804, 0.920), frame=0.009)
    s = t["deck"] & (n[:, 2] > 0.8) & (y > -1.710)
    m.seam(t, s, y[s] + 1.122, "flap")
    s = t["duct"] & (y < -1.725) & (ax < 0.435) & (z > 0.706)
    inset = step(0.0, 0.009, np.minimum(0.331 - ax[s] - 0.39 * (z[s] - 0.707), z[s] - 0.721))
    t.col[s] = mix(t.col[s], m.P["gdi_brown"], inset)
    s = t["stripe"]
    m.coat(t, s, "gdi_dark")
    m.stripes(t, s, np.where(y[s] < -1.95, x[s], y[s]) + 0.5 * z[s], np.ones(s.sum(), np.float32), 0.126, 0.21)
    # Deep triangular pressings leave diagonal ribs around the central cargo badge.
    s = t["ramp"]
    along, h = ramp_uv(t, s)
    a = ax[s]
    flat = step(0.027, 0.038, h)
    outer = np.interp(along, [0.0, 0.332, 0.612], [0.811, 0.856, 0.673])
    inner = 0.308 - 0.661 * (along - 0.105)
    ends = np.minimum(along - 0.079, 0.482 - along)
    middle = np.minimum(ends, inner - a)
    flank = np.minimum(ends, np.minimum(a - inner - 0.061, 0.523 - a))
    # Narrow outer presses with a dog-leg at the two side brackets.
    bend = np.clip(0.057 - np.abs(along - 0.250), 0, 0.034)
    rim = np.minimum(ends, np.minimum(a - 0.611 - bend, outer - 0.071 - a))
    field = np.maximum.reduce((middle, flank, rim))
    m.darken(t, s, flat * (8 * step(0.0, 0.009, field) + 22 * step(0.019, 0.004, np.abs(field))))
    t.h[s] -= 0.017 * flat * step(-0.007, 0.011, field)
    m.stripes(t, s, x[s] + 0.2 * along, flat * step(0.021, 0.014, np.abs(along - 0.542)) * step(0.542, 0.526, a), 0.127, 0.22)
    emblem(t, s, x[s], along - 0.241, 0.214)
    stencil(t, s, "06", x[s] - 0.363, along - 0.367, 0.101)


def glazing(t):
    """Separate the black windscreen surround, raked side posts and lower silver band."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    p, n = t.p, t.n
    s = t["cabin sill"]
    x, y, z = p[s].T
    k = np.clip((z - SILL) / (ROOF - SILL), 0, 1)
    w = 0.451 - 0.222 * k
    nose = 1.973 - 0.425 * k
    front = n[s, 1] > 0.35
    flank = np.abs(n[s, 0]) > 0.35
    band = lambda a, lo, hi: np.minimum(a - lo, hi - a)
    # Narrow divider on the centre line and one post on either flank.
    post = np.abs(y - (1.514 - 0.242 * k)) - 0.018
    wind = np.where(front, np.minimum(np.abs(x) - 0.020, w - 0.024 - np.abs(x)), -1)
    panes = np.where(flank, np.minimum(band(y, 1.117, nose - 0.021), post), -1)
    high = np.minimum(np.maximum(wind, panes), band(k, 0.060, 0.959) * 0.470)
    low = np.where(front, 0.433 - np.abs(x), np.where(flank, band(y, 1.387, 1.952), -1))
    low = np.minimum(low, band(z, 0.453, 0.536))
    glass = step(-0.003, 0.004, high)
    silver = step(-0.003, 0.004, low)
    edge = step(0.021, 0.011, np.abs(np.maximum(high, low) + 0.008))
    t.col[s] = mix(t.col[s], m.P["gap"], edge * 0.89)
    t.col[s] = mix(t.col[s], m.P["glass"], glass)
    t.col[s] = mix(t.col[s], m.P["steel_dark"], silver)
    t.h[s] *= 1 - glass - silver
    t.rough[s] = mix(t.rough[s], np.float32(0.17), glass)
    t.rough[s] = mix(t.rough[s], np.float32(0.285), silver)
    t.metal[s] = t.metal[s] * (1 - glass - silver) + 0.55 * silver


TONES = (("hull", "top", -12, 1.22), ("hull", "side", -12, 1.22), ("cabin sill", "all", -12, 1.22),
         ("roof deck rail", "all", -10, 1.20), ("ramp", "all", -12, 1.22), ("pod", "all", -11, 1.20),
         ("foot olive trim", "all", -8, 1.16))


def paint(t, variant):
    orca_paint(t, layout, "hull cabin sill roof deck ramp pod foot olive team rail trim", TONES)
    glazing(t)
    t.rough[t["cowl"]] = t.rough[t["cowl"]].clip(0.62, 1)
