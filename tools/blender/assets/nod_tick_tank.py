"""Nod Tick Tank, 2.0 m long. Front is +Y.

Shapes after Westwood's render: two pairs of tracks behind thick leaning skirts, dark sponsons above them with a red scoop cut into each
rear half, a ribbed drum between two guards, red fenders with lamps. The black middle piece is one long arched spine over the whole hull: high
at the back, falling under the turret and on to a lip over the drum, its two edges raised and pale (SPINE). The turret sits on a wide cone
between two red bells, a long gun with a slotted muzzle in front and a small rotary gun beside it. Size, height of the hump and team areas
after the original voxel model (TTNK, 0.059 m per voxel). The disc at the back of the hump is where the turret ends up when the tank has dug
itself in, the rail on the hump is its way there: nod_deployed_tick_tank.py uses hull(), turret() and the paint of this file."""
import math

from kit import prune, solid

NAME = "nod_tick_tank"
FOLDER, ART = "vehicles/nod", "vehicles/nod_tick_tank_art.tres"
SIZE = {"": 1024, "turret": 512}
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 31
VARIANTS = ("", "turret")
PARTS = ["hump", "belly", "guard", "sponson", "skirt", "band", "fender", "scoop", "rail", "seat", "disc", "ring", "track", "drum", "cap", "can", "lamp",
         "tail", "pipe", "cone", "body", "louvre", "plate", "strut", "bell", "tube", "bustle", "hatch", "eye", "mantlet", "barrel", "muzzle", "rod", "rotary", "rotor"]

RING = (0, 0.40, 0.615)
ROTOR_Z = 0.232
PITCH, BORE = 6.5, 0.316  # the gun rises towards its muzzle, so that it clears the hump when it looks back
SOCKETS = [("main", "turret", RING, 0.94, True, (0, 0, 0.393))]
DRUM_Y, DRUM_Z, DRUM_R = 0.872, 0.362, 0.138
SEAT = (-0.975, 0.660)
LAMPS, LAMP_Z = (0.395, 0.520), 0.552
SIGN = (0.316, -0.775, 0.763)  # lower end of the slope that carries the sign, at its middle
# The spine from the back to the lip over the drum: y, foot (x, z), shoulder (x, z), outer end of the raised edge (x, z).
SPINE = [(-0.975, (0.235, 0.480), (0.225, 0.730), (0.145, 0.845)), (-0.905, (0.322, 0.480), (0.308, 0.765), (0.176, 0.912)), (-0.700, (0.332, 0.480), (0.318, 0.762), (0.184, 0.916)),
         (-0.400, (0.332, 0.480), (0.318, 0.722), (0.192, 0.872)), (-0.150, (0.332, 0.480), (0.319, 0.675), (0.207, 0.790)), (-0.050, (0.332, 0.480), (0.321, 0.632), (0.230, 0.705)),
         (0.025, (0.332, 0.480), (0.324, 0.592), (0.262, 0.628)), (0.090, (0.332, 0.480), (0.325, 0.578), (0.276, 0.602)), (0.600, (0.332, 0.480), (0.325, 0.578), (0.276, 0.602)),
         (0.710, (0.328, 0.480), (0.320, 0.560), (0.272, 0.586)), (0.790, (0.322, 0.492), (0.314, 0.540), (0.268, 0.570)), (0.838, (0.314, 0.506), (0.308, 0.530), (0.264, 0.553))]
EDGE, SUNK = 0.072, 0.030  # how broad the raised edges are, how deep the bed between them lies
RUN = [(-0.690, 0.0), (0.560, 0.0), (0.700, 0.070), (0.900, 0.285), (0.930, 0.370), (0.880, 0.425), (-0.860, 0.425), (-0.950, 0.360), (-0.955, 0.240),
       (-0.900, 0.110), (-0.800, 0.022)]


def across(b, part, rows, **k):
    """Loft towards +X from outlines of (y, z)."""
    b.loft([[(x, y, z) for y, z in outline] for x, outline in rows], part, **k)


def along(b, part, rows, **k):
    """Loft towards +Y from outlines of (x, z)."""
    b.loft([[(x, y, z) for x, z in reversed(outline)] for y, outline in rows], part, **k)


def half(points):
    """Symmetric outline from its right half, bottom to top."""
    return points + [(-x, z) for x, z in reversed(points)]


def sponson(b):
    """Dark box over the tracks. Behind its middle the outer wall is cut down and a red scoop lies in it, open to the side and up."""
    side = [(-0.385, 0.400), (0.900, 0.400), (0.900, 0.500), (0.600, 0.522), (-0.385, 0.530)]
    across(b, "sponson", [(0.250, side), (0.594, side)])
    x0, x1, y0, y1 = 0.250, 0.612, -0.975, -0.375
    v = {k: b.bm.verts.new(p) for k, p in dict(
        b1=(x0, y1, 0.40), b2=(x1, y1, 0.40), b3=(x1, y0 + 0.02, 0.40), b4=(x0, y0 + 0.02, 0.40), t1=(x0, y1, 0.530), t2=(0.594, y1, 0.530),
        d=(0.607, -0.500, 0.486), e=(0.607, -0.790, 0.486), f=(0.594, -0.905, 0.655), h=(0.594, y0, 0.655), i=(x0, y0, 0.672),
        a=(0.345, -0.430, 0.580), c=(0.345, -0.885, 0.672)).items()}
    for part, *names in (("sponson", "b2", "b3", "h", "f", "e", "d", "t2"), ("sponson", "b3", "b4", "i", "h"), ("sponson", "b4", "b1", "t1", "i"),
                         ("sponson", "b1", "b2", "t2", "t1"), ("sponson", "b4", "b3", "b2", "b1"), ("scoop", "t1", "a", "c", "i"), ("scoop", "i", "c", "f", "h"),
                         ("scoop", "t1", "t2", "a"), ("scoop", "t2", "d", "a"), ("scoop", "a", "d", "e", "c"), ("scoop", "c", "e", "f")):
        b.face([v[n] for n in names], part)
        for p, q in zip(names, names[1:] + names[:1]):
            b._seam(v[p], v[q])


def hull(b, drum=None):
    """Everything but the turret. drum: name of a bone for the drum."""
    with solid(b):
        along(b, "belly", [(-0.930, half([(0.250, 0.230), (0.270, 0.500)])), (-0.860, half([(0.270, 0.165), (0.270, 0.540)])),
                           (0.480, half([(0.270, 0.165), (0.270, 0.540)])), (0.735, half([(0.262, 0.250), (0.270, 0.470)]))])
        # Spine: its raised edges belong to the same body as the bed between them.
        along(b, "hump", [(y, half([foot, shoulder, (x, z), (x - EDGE, z), (x - EDGE - 0.012, z - SUNK)])) for y, foot, shoulder, (x, z) in SPINE])
        along(b, "rail", [(y, half([(0.048, z - SUNK - 0.02), (0.038, z + 0.004)])) for y, _, _, (_, z) in SPINE[1:5]] + [(0.000, half([(0.048, 0.590), (0.038, 0.650)]))])
        with b.at(loc=(0, *SEAT), rot=(90, 0, 0)):
            b.lathe((0, 0, 0), [(0, -0.02, "seat"), (0.132, -0.02, "seat"), (0.132, 0.022, "seat"), (0.108, 0.040, "disc"), (0.0, 0.040, "disc")], 16)
        b.lathe((0, RING[1], 0), [(0, 0.56, "ring"), (0.284, 0.56, "ring"), (0.284, 0.606, "ring"), (0.276, 0.614, "ring"), (0, 0.614, "ring")], 20)
    if drum:
        b.bone = drum
    with b.at(loc=(0, DRUM_Y, DRUM_Z), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.0, -0.206, "cap"), (DRUM_R * 0.88, -0.206, "cap"), (DRUM_R, -0.190, "drum"), (DRUM_R, 0.190, "cap"),
                            (DRUM_R * 0.88, 0.206, "cap"), (0.0, 0.206, "cap")], 18)
    if drum:
        b.bone = "hull"
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            with solid(b):
                # Thick guard that holds the drum and hides the lower back half of its end.
                guard = [(0.640, 0.190), (0.840, 0.205), (0.930, 0.275), (0.925, 0.380), (0.825, 0.508), (0.640, 0.545)]
                across(b, "guard", [(0.196, guard), (0.262, guard), (0.286, [(y - 0.02 * (y > 0.7), z + (0.02 if z < 0.3 else -0.02)) for y, z in guard])])
                for x0, x1 in ((0.292, 0.428), (0.450, 0.592)):
                    across(b, "track", [(x0, RUN), (x1, RUN)])

                # Skirt: a slab that leans out to its waist, the worn band in the owner's colour on it.
                def slab(z, x1, back, front):
                    return [(0.585, back, z), (x1, back, z), (x1, front, z), (0.585, front, z)]

                b.loft([slab(0.070, 0.620, -0.850, 0.640), slab(0.386, 0.664, -0.990, 0.930), slab(0.482, 0.612, -0.975, 0.890)],
                       ["skirt", "band"], top="band")
                sponson(b)
                # Fender: a long thin plate that tapers inwards and ends beside the red bell of the turret; two lamps on it.
                plan = [(0.372, 0.220), (0.408, 0.220), (0.636, 0.580), (0.636, 0.940), (0.606, 0.985), (0.420, 0.985), (0.336, 0.870), (0.346, 0.740), (0.372, 0.580)]
                top = {0.220: 0.546, 0.580: 0.544, 0.740: 0.538, 0.870: 0.528, 0.940: 0.522, 0.985: 0.514}
                b.loft([[(x, y, top[y] - 0.038) for x, y in plan], [(x, y, top[y]) for x, y in plan]], "fender")
            for x in LAMPS:
                b.tube([(x, 0.560, 0.541), (x, 0.770, LAMP_Z - 0.002), (x, 0.866, LAMP_Z)], [0.008, 0.028, 0.033], 10, "can", cap=False)
                b.tube([(x, 0.866, LAMP_Z), (x, 0.870, LAMP_Z)], [0.033, 0.028], 10, "lamp", cap=True)
            b.box((0.455, -0.978, 0.530), (0.150, 0.024, 0.044), "tail", floor=True)
            b.tube([(0.150, -0.880, 0.310), (0.150, -1.000, 0.322)], 0.054, 10, "pipe", cap=True)


def turret(b):
    """Origin on the ring, gun along +Y."""
    from asset_lib import rect_y

    b.lathe((0, 0, 0), [(0.286, -0.020, "cone"), (0.286, 0.014, "cone"), (0.250, 0.034, "cone"), (0.180, 0.125, "cone"), (0, 0.125, "cone")], 16)
    # Body: a wedge that opens towards the guns, louvres in its mouth.
    front = [(0.135, 0.085), (0.155, 0.200), (0.095, 0.312)]
    with solid(b):
        along(b, "body", [(-0.250, half([(0.115, 0.110), (0.150, 0.200), (0.095, 0.298)])), (-0.160, half([(0.160, 0.070), (0.198, 0.200), (0.120, 0.348)])),
                          (0.050, half([(0.165, 0.070), (0.202, 0.200), (0.125, 0.358)])), (0.230, half(front))])
    b.loft([[(x, y, z) for x, z in reversed(half([(p * k, 0.2 + (z - 0.2) * k) for p, z in front]))] for y, k in ((0.231, 0.90), (0.200, 0.84))], "body", top="louvre", floor=False)
    b.loft([rect_y(0, 0.110, 0.285, 0.088, 0.066, 0.022), rect_y(0, 0.240, 0.292, 0.078, 0.064, 0.022), rect_y(0, 0.285, 0.294, 0.060, 0.054, 0.018)], "mantlet")
    b.lathe((-0.018, -0.070, 0), [(0.088, 0.335, "hatch"), (0.088, 0.368, "hatch"), (0.070, 0.382, "hatch"), (0, 0.382, "hatch")], 12)
    for x in (-0.070, 0.038):
        b.box((x, 0.055, 0.366), (0.050, 0.044, 0.036), "eye", taper=0.009)
    b.loft([rect_y(0, -0.385, 0.228, 0.160, 0.066, 0.030), rect_y(0, -0.355, 0.228, 0.186, 0.088, 0.030), rect_y(0, -0.252, 0.228, 0.186, 0.088, 0.030),
            rect_y(0, -0.225, 0.228, 0.155, 0.066, 0.030)], "bustle")
    # Bell: round top, upright front edge, flared to the back; it leans in. Behind it the strut, wide at its foot.
    bell = [(0.100, 0.018), (0.108, 0.212), (0.092, 0.262), (0.056, 0.300), (0.005, 0.316), (-0.048, 0.304), (-0.086, 0.270), (-0.104, 0.215), (-0.128, 0.150), (-0.212, 0.070)]
    foot = [(0.200, 0.000), (0.112, 0.130), (0.074, 0.268), (-0.074, 0.268), (-0.112, 0.150), (-0.205, 0.020)]
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            with solid(b):
                for x0, x1, part, outline in ((0.284, 0.330, "bell", bell), (0.205, 0.290, "strut", foot)):
                    b.prism(*([(x - 0.16 * z, y, z) for y, z in outline] for x in (x0, x1)), part, floor=True)
                # Long armour plate from the mantlet to the strut.
                b.prism([(0.084, 0.335, 0.345), (0.236, 0.000, 0.232), (0.248, 0.010, 0.118), (0.090, 0.335, 0.250)],
                        [(0.118, 0.350, 0.335), (0.272, 0.030, 0.218), (0.284, 0.040, 0.112), (0.122, 0.350, 0.246)], "plate", floor=True)
            b.tube([(0.120, -0.040, 0.215), (0.238, -0.040, 0.215)], 0.058, 8, "tube")
            b.tube([(0.225, -0.080, 0.235), (0.215, -0.190, 0.240), (0.165, -0.260, 0.240)], 0.046, 8, "tube")
    # Gun: sleeve with bright rods, collar, barrel, slotted muzzle.
    with b.at(loc=(0, 0.26, BORE), rot=(PITCH, 0, 0)):
        def y(part, *pairs, segs=12):
            b.tube([(0, v, 0) for v, _ in pairs], [r for _, r in pairs], segs, part, cap=True)

        y("barrel", (0.0, 0.052), (0.045, 0.052), (0.046, 0.036), (0.200, 0.036), (0.201, 0.056), (0.268, 0.054), (0.269, 0.042), (0.480, 0.040))
        for a in (30, 90, 150):
            x, z = 0.044 * math.cos(math.radians(a)), 0.044 * math.sin(math.radians(a))
            b.tube([(x, 0.040, z), (x, 0.206, z)], 0.0125, 4, "rod")
        y("muzzle", (0.470, 0.042), (0.484, 0.055), (0.668, 0.055), (0.682, 0.047))
    # Small rotary gun, on the right as in the render. Short, so that it passes in front of the hump.
    b.box((0.158, 0.190, 0.222), (0.092, 0.140, 0.095), "rotary", floor=True, taper=0.014)
    b.tube([(0.158, v, ROTOR_Z) for v in (0.252, 0.285, 0.286, 0.430)], [0.042, 0.042, 0.034, 0.034], 8, "rotor", cap=True)


def thin(b, keep=(), spare=None):
    """Drops the faces of hull() that nobody can see. Last of all: Builder.at() counts vertices, so nothing may be built after it."""
    prune(b, keep=("drum", "cap", *keep), spare=spare, turns=24, ups=(8, 30, 60))


def shape(b, variant):
    if variant == "turret":
        turret(b)
        prune(b, turns=24, ups=(8, 30, 60))
    else:
        b.bone = "hull"
        hull(b, "drum")
        thin(b)


JOINTS = {"hull": (None, (0, 0, 0.25)), "drum": ("hull", (0, DRUM_Y, DRUM_Z))}


# The turret does not take part in clips, so the hull only trembles.
def idle(t):
    return {"hull": ((0, 0, 0.0012 * math.sin(math.tau * 9 * t)), (0, 0.06 * math.sin(math.tau * 7 * t), 0))}


def move(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.004 * math.sin(3 * a)), (0.35 * math.sin(2 * a), 0.25 * math.sin(3 * a + 1), 0)), "drum": ((0, 0, 0), (-360 * t, 0, 0))}


def fire(t):
    return {}


CLIPS = {"idle": (2.0, idle), "move": (0.9, move), "fire": (0.4, fire)}


# --- Paint. General for Nod vehicles: skin, enamel, rusted, streaked, belt, lens, bolts. Positions are always those of the tank's own axes.

def bolts(t, sel, u, v, places, r=0.011):
    """Bolt heads: u, v: metres in the plane of the face; places: [(u, v)]."""
    import materials as m
    import numpy as np
    from paint_lib import step

    d = np.min([np.hypot(u - a, v - c) for a, c in places], axis=0)
    m.darken(t, sel, 9 * step(1.7 * r, 1.1 * r, d) - 24 * step(r, 0.7 * r, d))
    t.h[sel] += 0.004 * step(r, 0.6 * r, d)


def skin(t, sel, name="machinery", tone=0.0, seed=0, wear=1.0, rain=1.0, rust=0.0, cast=(285, 1.5), black=False):
    """Calm paint for the plates of a vehicle: one even tone without clouds, brushed grain, thin runs down the sides; bare metal only in small
    hard-edged chips and short scratches along the edges, in some places. wear, rain, rust: 0 to 1 and a little more. cast: hue and C of the
    grey; the sun of the game adds the yellow. black: half metal, so that the sky does not lift the darkest plates."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    p, d, up = t.p[sel], m.edge_distance(t)[sel], np.abs(t.n[sel, 2])
    u, v = m.flat(t, sel)
    zero = 0 * u + 3.1 * seed
    grain = 0.55 * (noise(p, 62, 2, 401) - 0.5) + 0.45 * (noise(np.stack([u * 9, v * 110, zero], 1).astype(np.float32), 1.0, 2, 402) - 0.5)
    lane = step(0.56, 0.70, noise(np.stack([u * 42, v * 1.7, zero], 1).astype(np.float32), 1.0, 3, 403)) * step(0.80, 0.40, up)
    by = tone + 13 * grain + 5 * (noise(p, 1.1, 2, 404 + seed) - 0.5) - 6 * rain * lane
    t.col[sel] = m.shade(np.broadcast_to(m.P[name], (len(p), 3)), by)
    m.retint(t, sel, to=cast)
    t.metal[sel], t.team[sel] = 0.46 * black, 0
    t.rough[sel] = np.clip(0.62 + 0.5 * grain, 0.45, 0.8)
    t.h[sel] += 0.0006 * grain
    # Chips and scratches: they keep to the edges.
    where = step(0.50, 0.55, noise(p, 5.5, 3, 405 + seed))
    chip = step(0.0075, 0.0055, d + 0.024 * (noise(p, 34, 3, 406 + seed) - 0.44)) * where
    q = np.stack([(u * 0.5 + v * 0.87) * 8, (v * 0.5 - u * 0.87) * 120, zero], 1).astype(np.float32)
    cut = step(0.73, 0.77, noise(q, 1.0, 2, 407)) * step(0.060, 0.020, d) * where
    w = wear * np.maximum(0.85 * chip, 0.55 * cut)
    t.col[sel] = mix(t.col[sel], rgb(140, 140, 141), w)
    if rust:
        w = rust * step(0.62, 0.70, noise(np.stack([u * 15, v * 7, zero], 1).astype(np.float32), 1.0, 4, 408) + 0.05 * step(0.05, 0.0, d))
        t.col[sel] = mix(t.col[sel], rgb(112, 76, 38), 0.8 * w)
        t.rough[sel] = mix(t.rough[sel], np.float32(0.88), w)


def enamel(t, sel, tone=0.0, seed=0, chips=1.0, cuts=0.0):
    """The owner's colour as in the renders of the vehicles: even and saturated; dark chips on the edges only, faint runs on the sides. cuts: a
    few parallel scratches, 0 or 1. The hue is the owner's: every tone here is neutral. Keep finish() and grime() away from it."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    if not sel.any():
        return
    p, d, up = t.p[sel], m.edge_distance(t)[sel], np.abs(t.n[sel, 2])
    u, v = m.flat(t, sel)
    zero = 0 * u + 2.3 * seed
    grain = noise(p, 55, 2, 421) - 0.5
    lane = step(0.55, 0.70, noise(np.stack([u * 34, v * 1.6, zero], 1).astype(np.float32), 1.0, 3, 422)) * step(0.85, 0.45, up)
    by = tone + 9 * grain + 12 * (noise(p, 1.6, 2, 423 + seed) - 0.5) - 7 * lane - 5 * step(0.05, 0.0, d) * step(0.45, 0.60, noise(p, 7, 3, 424 + seed))
    if cuts:
        q = np.stack([(u * 0.93 + v * 0.36) * 2.6, (v * 0.93 - u * 0.36) * 60, zero], 1).astype(np.float32)
        by += 26 * cuts * step(0.80, 0.84, noise(q, 1.0, 2, 425 + seed)) * step(0.55, 0.62, noise(p, 2.6, 2, 426 + seed))
    t.col[sel] = m.shade(np.broadcast_to(m.P["team"], (len(p), 3)), by)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.rough[sel] = 0.25, np.clip(0.52 + 0.4 * grain, 0.4, 0.75)  # a little metal keeps the grey of the sky out of the colour
    t.ao[sel] = np.maximum(t.ao[sel], 0.80)
    chip = chips * step(0.0085, 0.0060, d + 0.026 * (noise(p, 30, 3, 427 + seed) - 0.44)) * step(0.52, 0.57, noise(p, 5.0, 3, 428 + seed))
    t.col[sel] = mix(t.col[sel], m.shade(np.broadcast_to(m.P["primer"], (len(p), 3)), -10 + 12 * grain), step(0.0, 0.45, chip))
    t.team[sel] = 1 - step(0.50, 0.90, chip)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.8), chip)
    t.h[sel] -= 0.0015 * chip


def rusted(t, sel, name="nod_dark", tone=0.0, ochre=0.12, pale=0.12, seed=0, size=1.0):
    """The skin of Nod's vehicles in Westwood's renders: near black steel, ochre rust in ragged specks that gather in clusters and run down, and
    cool grey flecks where the paint has worn thin. ochre, pale: about which share of the area they take; size: 1 for clusters of 5 to 12 cm."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    m.coat(t, sel, name, tone, seed)
    m.retint(t, sel, to=(288, 2.5))  # against the brown ground less than this reads as green
    t.metal[sel] = 0
    p = t.p[sel]
    u, v = m.flat(t, sel)
    q = np.stack([u, v, 0 * u + 0.37 * seed], 1).astype(np.float32) / size
    q = q + 0.030 * np.stack([noise(p, 14, 3, 300 + i) - 0.5 for i in range(3)], 1).astype(np.float32)
    grit, crumb = noise(p, 60, 2, 304) - 0.5, noise(p, 26, 3, 310) - 0.5

    def field(share, freq, k):
        # Measured on this noise: 5 % lie above 0.68, 12 % above 0.63, 25 % above 0.58.
        return 0.70 * noise(q, freq, 4, k) + 0.30 * noise(q, 3.1, 2, k + 20) + 0.30 * crumb + 0.16 * grit - np.interp(share, (0, 0.05, 0.12, 0.25, 0.4), (0.9, 0.68, 0.63, 0.58, 0.54))

    w = field(pale, (17, 13, 1), 305)
    t.col[sel] = mix(t.col[sel], rgb(132, 132, 138), 0.60 * step(-0.02, 0.07, w))
    f = field(ochre, (13, 8.5, 1), 306)
    t.col[sel] = mix(t.col[sel], rgb(80, 60, 38), 0.60 * step(-0.045, 0.01, f))
    t.col[sel] = mix(t.col[sel], rgb(160, 113, 48), 0.85 * step(-0.005, 0.09, f))
    t.rough[sel] = np.clip(t.rough[sel] + 0.10 + 0.30 * step(-0.04, 0.05, f), 0.3, 0.92)
    # Streaks down, black pores, pale grit.
    m.darken(t, sel, 10 * step(0.52, 0.70, noise(q, (24, 2.4, 1), 3, 307)) + 13 * step(0.59, 0.70, noise(p, 34, 3, 308)) - 9 * step(0.60, 0.72, noise(p, 30, 3, 309)))


def streaked(t, sel, u, seed=0, k=1.0):
    """Team paint that has suffered most: ochre and grey runs through the owner's colour. u: metres along the edge they start from."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    q = np.stack([u, p[:, 2], 0 * u], 1).astype(np.float32)
    rag = 0.35 * (noise(p, 34, 3, 331 + seed) - 0.5)
    crowd = 0.30 * (noise(p, 3.0, 2, 332 + seed) - 0.5)
    for colour, f, at, much in ((rgb(118, 68, 24), (26, 11, 1), 0.61, 0.95), (rgb(34, 30, 30), (38, 12, 1), 0.60, 0.95)):
        w = much * k * step(at, at + 0.08, noise(q, f, 4, 330 + seed) + rag + crowd)
        t.col[sel] = mix(t.col[sel], colour, step(0.0, 0.45, w))
        t.team[sel] *= 1 - step(0.50, 0.90, w)  # late, so that no pale undercoat shows at the borders
        t.rough[sel] = mix(t.rough[sel], np.float32(0.85), w)
        seed, crowd = seed + 7, -crowd


def round_the(outline, y, z):
    """Metres along a closed outline of (y, z) for the points of it nearest to y, z."""
    import numpy as np

    best, along, start = np.full(len(y), 9.0), np.zeros(len(y)), 0.0
    for (ay, az), (cy, cz) in zip(outline, outline[1:] + outline[:1]):
        long = math.hypot(cy - ay, cz - az)
        k = np.clip(((y - ay) * (cy - ay) + (z - az) * (cz - az)) / long**2, 0, 1)
        d = np.hypot(y - ay - k * (cy - ay), z - az - k * (cz - az))
        near = d < best
        best, along = np.where(near, d, best), np.where(near, start + k * long, along)
        start += long
    return along


def belt(t, sel, along, across, pitch=0.072, mud=1.0, bars=0.75, tone=2.0):
    """Tracks as in the render: broad dark links with two zigzag bars each, black gaps between them, mud where they touch the ground.
    along: metres round the track; across: metres from the middle of the link; bars: how pale the bars are."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    skin(t, sel, "machinery", tone, 9, wear=0.0, rain=0.0, black=True)
    p, n = t.p[sel], np.abs(t.n[sel, 0]) < 0.6
    t.rough[sel] = 0.75
    f = (along / pitch) % 1
    gap = step(0.40, 0.46, np.abs(f - 0.5))
    m.darken(t, sel, 22 * gap)
    t.h[sel] -= 0.010 * gap
    wave = 0.17 * (np.abs(((across / 0.046) % 1) - 0.5) * 2 - 0.5)
    bar = np.maximum(step(0.085, 0.045, np.abs(f - 0.33 - wave)), step(0.085, 0.045, np.abs(f - 0.66 - wave))) * n
    t.h[sel] += 0.010 * bar
    t.col[sel] = mix(t.col[sel], rgb(112, 112, 112), bars * bar * step(0.35, 0.65, noise(p, 11, 4, 340)))
    w = mud * (0.55 * step(0.42, 0.62, noise(p, 9, 4, 341)) * step(0.50, 0.10, p[:, 2]) + 0.25 * step(0.55, 0.70, noise(p, 5, 3, 342)))
    t.col[sel] = mix(t.col[sel], rgb(100, 77, 45), w * (1 - 0.5 * gap))
    m.darken(t, sel, 9 * ~n)  # their sides stand in the shade of the armour and must not melt into the ground


def lens(t, sel, r, big, colour=(255, 246, 226), glow=(255, 236, 200)):
    """Headlight: a bright core in blue-grey glass, dark at its rim. r: metres from its middle."""
    import numpy as np
    from paint_lib import mix, rgb, step

    core = step(0.72 * big, 0.25 * big, r)
    c = mix(np.broadcast_to(rgb(88, 92, 118), (len(r), 3)), rgb(*colour), core)
    t.col[sel] = mix(c, rgb(16, 16, 20), step(0.84 * big, 0.92 * big, r))
    t.glow[sel] = rgb(*glow) * (0.95 * core)[:, None]
    t.rough[sel], t.metal[sel], t.team[sel] = 0.25, 0, 0


def paint_hull(t, on, upright=None):
    """Paint of hull(); t.p and t.n must be in the tank's own axes for the texels in `on`. upright: texels where the sign is that of the tank dug in,
    with its nose down: on the right slope only, larger and turned."""
    import materials as m
    import materials_nod as nod
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    flank = np.abs(n[:, 0]) > 0.6

    # Skirt: the most rusted plate, three upright joints.
    s = on & t["skirt"]
    rusted(t, s, "machinery", -3, 0.20, 0.16, 1, 0.62)
    f = s & flank
    m.seam(t, f, np.min([np.abs(y[f] - c) for c in (0.36, -0.10, -0.62)], axis=0), "vehicle")
    # Sponsons: a calm grey, lighter than the skirt, so that the tank keeps its layers.
    s = on & t["sponson"]
    skin(t, s, "nod_main", -13, 2, rust=0.35)
    top = s & (n[:, 2] > 0.7)
    m.seam(t, top, np.where(ax[top] > 0.300, np.abs(y[top] - 0.120), 9), "vehicle")
    m.hatch(t, top, ax[top], y[top], (0.400, 0.555, -0.230, 0.020), 2, 0.02, seams="flap")
    # Spine: one near black, a joint across it here and there; its raised edges are pale and rubbed.
    s = on & t["hump"]
    skin(t, s, "machinery", -10, 3, wear=0.8, black=True)
    m.seam(t, s, np.where(z[s] > 0.50, np.min([np.abs(y[s] - c) for c in (-0.520, 0.030)], axis=0), 9), "vehicle")
    at = [row[0] for row in SPINE]
    x1, top = (np.interp(y, at, [row[3][i] for row in SPINE]) for i in (0, 1))
    s = s & (z > top - 0.006) & (ax > x1 - EDGE - 0.004) & (n[:, 2] > 0.35)
    skin(t, s, "nod_panel", -13, 21, wear=1.2, rain=0.0, rust=0.45)
    skin(t, on & t["belly guard"], "machinery", -10, 4, wear=0.6, black=True)
    skin(t, on & t["ring seat pipe can cap"], "machinery", -6, 6)
    # Ring of the turret: a groove and bolts.
    s = on & t["ring"] & (n[:, 2] > 0.6)
    r = np.hypot(x[s], y[s] - RING[1])
    m.darken(t, s, 10 * step(0.010, 0.005, np.abs(r - 0.220)) + 5 * (r < 0.220))
    bolts(t, s, x[s], y[s] - RING[1], [(k * math.cos(math.radians(a)), k * math.sin(math.radians(a))) for k in (0.250, 0.185) for a in range(0, 360, 30)])
    # Drum: dark steel, fine ribs, rust at its left end.
    s = on & t["drum"]
    skin(t, s, "nod_main", -2, 7, wear=0.0, rain=0.0)
    t.ao[s] = np.maximum(t.ao[s], 0.85)  # it turns, so no side of it stays in the shade
    a = np.degrees(np.arctan2(z[s] - DRUM_Z, y[s] - DRUM_Y))
    q = np.stack([x[s], a / 57, 0 * a], 1).astype(np.float32)
    m.darken(t, s, 7 * (noise(q, (3, 9, 1), 3, 65) - 0.5))
    t.col[s] = mix(t.col[s], rgb(104, 68, 36), 0.75 * step(0.42, 0.58, noise(q, (22, 5, 1), 4, 64) - 0.30 * step(-0.04, 0.10, x[s])))
    rib = step(0.16, 0.30, np.abs((a / 7.5) % 1 - 0.5))
    m.darken(t, s, 17 * rib)
    t.h[s] -= 0.004 * rib
    # Tracks.
    s = on & t["track"]
    belt(t, s, round_the(RUN, y[s], z[s]), ax[s] - np.where(ax[s] < 0.44, 0.360, 0.521), mud=0.30, bars=0.28, tone=-10)

    dark = on & t["skirt sponson hump belly guard ring seat pipe can cap"]
    m.finish(t, dark, 0.4)
    # Dust from below.
    s = on & t["skirt track guard belly"]
    w = 0.22 * step(0.20, 0.03, z[s] + 0.14 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(90, 72, 48), w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)

    # The strip on the hump, where the turret slides back: bright worn steel.
    s = on & t["rail"]
    skin(t, s, "steel", 0, 8, rain=0.6)
    m.darken(t, s, 16 * step(0.55, 0.70, noise(p[s], (30, 3, 30), 3, 66)))

    # The owner's colour: fenders and scoops clean, all the wear on the band.
    s = on & t["fender"]
    enamel(t, s, -7, 1)
    s = on & t["scoop"]
    enamel(t, s, -8, 2)
    s = on & t["disc"]
    enamel(t, s, 0, 3)
    r, a = np.hypot(x[s], z[s] - SEAT[1]), np.degrees(np.arctan2(z[s] - SEAT[1], x[s]))
    m.darken(t, s, 34 * np.maximum(step(0.008, 0.004, np.abs(r - 0.066)), step(0.012, 0.008, np.hypot(((a / 45) % 1 - 0.5) * 0.068, r - 0.090))))
    s = on & t["band"]
    enamel(t, s, 6, 4, chips=0.0)
    streaked(t, s, np.where(np.abs(n[s, 1]) > 0.7, x[s], y[s]))
    f = s & flank
    m.darken(t, f, 40 * step(0.0075, 0.0035, np.abs(z[f] - 0.414)))
    t.h[f] -= 0.004 * step(0.010, 0.004, np.abs(z[f] - 0.414))
    # Its lower lip sticks out furthest and is rubbed down to bright steel.
    s = on & t["skirt band"] & (np.abs(z - 0.392) < 0.03)
    lip = step(0.0115, 0.0095, np.abs(z[s] - 0.391) + 0.014 * (noise(p[s], 23, 3, 67) - 0.45)) * step(0.36, 0.41, noise(p[s], (9, 7, 1), 3, 68))
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["steel"], (int(s.sum()), 3)), 30 * (noise(p[s], 30, 3, 69) - 0.5)), lip)
    t.team[s] *= 1 - step(0.2, 0.7, lip)
    t.rough[s] = mix(t.rough[s], np.float32(0.5), lip)

    # Black: slots in the front of the spine, bores of the exhausts, the channel beside the drum.
    s = on & t["hump"] & (n[:, 1] > 0.12) & (n[:, 2] > 0.5) & (y > 0.66) & (ax < 0.186)
    off = ((x[s] / 0.058 + 0.5) % 1 - 0.5) * 0.058
    nod.nod_slot(t, s, off, np.minimum(y[s] - 0.722, 0.782 - y[s]) * step(0.176, 0.172, ax[s]) - 0.05 * (ax[s] > 0.176), 0.016, 0.008)
    s = on & t["pipe"] & (y < -0.996)
    nod.nod_black(t, s, step(0.040, 0.034, np.hypot(ax[s] - 0.150, z[s] - 0.322)))
    # Louvres in the flank of the hump, beside the turret.
    s = on & t["hump"] & flank & (z > 0.56)
    nod.nod_slot(t, s, ((y[s] / 0.040 + 0.5) % 1 - 0.5) * 0.040, np.minimum(np.minimum(0.050 - np.abs(z[s] - 0.605), 0.100 - np.abs(y[s] + 0.260)), 1), 0.012, 0.006)

    s = on & t["lamp"]
    near = np.where(ax[s] < sum(LAMPS) / 2, *LAMPS)
    lens(t, s, np.hypot(ax[s] - near, z[s] - LAMP_Z), 0.030)
    s = on & t["tail"]
    t.col[s], t.glow[s], t.rough[s] = rgb(128, 18, 12), rgb(150, 18, 10), 0.3
    # The sign, small and worn, on the slopes of the hump, at its back as in the render.
    slope = on & t["hump"] & (np.abs(n[:, 0]) > 0.45) & (n[:, 2] > 0.3)
    for s, turned in (((slope, False),) if upright is None else ((slope & ~upright, False), (slope & upright & (x > 0), True))):
        along, up = y[s] - SIGN[1], np.hypot(SIGN[0] - ax[s], z[s] - SIGN[2]) - 0.093
        sign(t, s, up if turned else np.sign(x[s]) * along, -along if turned else up, 0.140 if turned else 0.127, worn=0.7, tone=130)


def paint_turret(t, on):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    flank = np.abs(n[:, 0]) > 0.6
    skin(t, on & t["cone strut"], "machinery", -10, 11, black=True)
    skin(t, on & t["body"], "machinery", -6, 12, rust=0.25)
    skin(t, on & t["bustle"], "machinery", -2, 13, rust=0.35)
    skin(t, on & t["plate mantlet rotary"], "nod_dark", -4, 14, rust=0.35)
    skin(t, on & t["hatch tube louvre"], "machinery", -7, 15)
    skin(t, on & t["eye"], "nod_panel", 10, 16)
    skin(t, on & t["barrel"], "machinery", -2, 17)
    skin(t, on & t["muzzle"], "machinery", 3, 18)
    skin(t, on & t["rod"], "steel_light", 8, 19)
    skin(t, on & t["rotor"], "steel_dark", -2, 20)

    # Body: one joint round the roof, the lid of the bustle.
    s = on & t["body"]
    m.seam(t, s, np.where((z[s] > 0.12) & (y[s] < 0.20), np.abs(y[s] - 0.100), 9), "flap")
    s = on & t["bustle"] & (n[:, 2] > 0.7)
    m.hatch(t, s, x[s], y[s], (-0.120, 0.120, -0.350, -0.262), 4, 0.02, seams="flap")
    s = on & t["mantlet"]
    m.seam(t, s, np.abs(y[s] - 0.262), "flap")
    s = on & t["muzzle barrel"]
    m.darken(t, s, 22 * (noise(p[s], (3, 16, 3), 3, 57) - 0.5) + 8 * step(0.76, 0.94, y[s]))
    dark = on & t["cone strut body bustle plate mantlet rotary hatch tube louvre eye barrel muzzle"]
    m.finish(t, dark, 0.35)

    enamel(t, on & t["bell"], -4, 5)

    # Black: louvres of the mouth, hatch, slot and bore of the muzzle, gaps between the barrels.
    s = on & t["louvre"]
    nod.nod_slot(t, s, ((x[s] / 0.046 + 0.5) % 1 - 0.5) * 0.046, np.minimum(0.300 - z[s], z[s] - 0.100), 0.014, 0.010)
    s = on & t["hatch"] & (n[:, 2] < 0.9)
    nod.nod_black(t, s, 0.7)
    c, k = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
    along, off = (y - 0.26) * c + (z - BORE) * k, (z - BORE) * c - (y - 0.26) * k
    s = on & t["muzzle"]
    ny = n[s, 1] * c + n[s, 2] * k
    slot = (np.abs(n[s, 0]) > 0.35) * step(0.026, 0.020, np.abs(off[s])) * step(0.060, 0.054, np.abs(along[s] - 0.580))
    nod.nod_black(t, s, np.maximum(slot, (ny > 0.8) * step(0.036, 0.030, np.hypot(x[s], off[s]))))
    s = on & t["rotor"]
    a = np.degrees(np.arctan2(z[s] - ROTOR_Z, x[s] - 0.158))
    clamp = np.min([np.abs(y[s] - v) for v in (0.300, 0.360, 0.416)], axis=0) < 0.010
    m.darken(t, s, 45 * step(0.17, 0.27, np.abs((a / 60) % 1 - 0.5)) * (n[s, 1] < 0.7) * ~clamp + 12 * clamp)
    nod.nod_black(t, s, (n[s, 1] > 0.7) * step(0.24, 0.32, np.abs(np.hypot(x[s] - 0.158, z[s] - ROTOR_Z) / 0.034 - 0.62) * 2) * 0.9)
    s = on & t["bustle"] & (n[:, 1] < -0.7)
    nod.nod_slot(t, s, ((x[s] / 0.048 + 0.5) % 1 - 0.5) * 0.048, np.minimum(0.038 - np.abs(z[s] - 0.228), 0.110 - np.abs(x[s])), 0.014, 0.008)
    s = on & t["eye"] & (n[:, 1] > 0.6)
    t.col[s], t.rough[s] = rgb(150, 156, 170), 0.2


def paint(t, variant):
    import numpy as np

    (paint_turret if variant == "turret" else paint_hull)(t, np.ones(len(t.p), bool))


# --- Used by other assets that are not repainted yet: names and behaviour stay as they were.

def sign(t, s, right, up, width, mask=1.0, worn=0.45, tone=250):
    """The Brotherhood's sign from paint_lib on the texels s: a black shield, on it frame and tail in the owner's colour, worn
    like the paint around it. right, up: metres from its middle, as the onlooker sees them; width: metres across the frame; tone: how pale
    the lines are before the owner's colour comes on them."""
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
    t.col[s] = mix(mix(t.col[s], rgb(17, 16, 18), 0.96 * shield), rgb(tone, tone, tone), mark)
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
