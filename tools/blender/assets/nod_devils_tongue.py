"""Nod Devil's Tongue, the flame tank that digs, 2.8 m long. Front is +Y.

Shapes after Westwood's renders of the "tunnel tank" (flmtnk1, flmtnk2, flm_e040, tunl01 to tunl04, hi_res_tunltank): two jaws of
thick rollers full of big pointed teeth. Every roller has two halves whose axes lean, so that the upper lip arches up, the lower
one down, and the mouth stands open in the middle; a second row of teeth and wide links follow over the roof. Headlights
in the corners of the mouth, thick housings and struts beside it, tracks that run over the roof and down the slanted back,
fuel tank with yellow marks on the deck, flame-thrower arms folded along both sides, a tail of two prongs with a tray on pistons.
Length, width, height, rails and prongs in the owner's colour after the voxel model (SUBTANK, 0.059 m per voxel).
No separate turret in the original; the arms swing out a little when they fire."""
import math

NAME = "nod_devils_tongue"
FOLDER, ART = "vehicles/nod", "vehicles/nod_devils_tongue_art.tres"
SIZE = 1024
PARTS = ["hull", "skirt", "frame", "team", "plate", "steel", "dark", "gun", "tank", "lamp", "tail", "track", "well", "drum", "tooth", "ring", "rod", "deck", "maw"]

# Rollers on the right side: (middle of the vehicle, outer end, radius, height of the teeth).
ROLLS = {"upper": ((0, 1.205, 0.645), (0.700, 1.165, 0.566), 0.116, 0.080), "lower": ((0, 1.205, 0.192), (0.700, 1.165, 0.244), 0.112, 0.080),
         "roof": ((0, 0.950, 0.640), (0.700, 0.920, 0.585), 0.108, 0.072)}
X0, X1 = 0.330, 0.690  # track
# Track from the side, (y, z).
LOOP = [(-0.60, 0.030), (0.38, 0.030), (0.56, 0.150), (0.68, 0.430), (0.70, 0.600), (0.64, 0.705), (-1.05, 0.705), (-1.165, 0.655), (-1.205, 0.545),
        (-1.130, 0.420)]
WHEELS = (0.34, 0.03, -0.28, -0.59)
SHOULDER, ELBOW = (0.770, 0.300, 0.585), (0.788, -0.560, 0.500)


def inset(line, d):
    """The same outline, d further in."""
    out = []
    for i, (y, z) in enumerate(line):
        (ya, za), (yb, zb) = line[i - 1], line[(i + 1) % len(line)]
        a, b = math.atan2(z - za, y - ya), math.atan2(zb - z, yb - y)
        half = ((b - a + math.pi) % math.tau - math.pi) / 2
        m = a + half + math.pi / 2
        out.append((y + d * math.cos(m) / math.cos(half), z + d * math.sin(m) / math.cos(half)))
    return out


def roller(b, name):
    """One half of a jaw: lathe with six rows of teeth that wind around it."""
    from mathutils import Vector

    middle, end, r, high = ROLLS[name]
    along = Vector(end) - Vector(middle)
    size = along.length
    turn = Vector((0, 0, 1)).rotation_difference(along).to_euler()
    with b.at(loc=middle, rot=[math.degrees(a) for a in turn]):
        b.lathe((0, 0, 0), [(r * 1.08, -0.018, "ring"), (r, 0.018, "drum"), (r * 0.94, size - (0.005 if name == "roof" else 0.050), "ring"), (r * 1.24, size - 0.050, "ring"),
                            (r * 1.24, size - 0.018, "dark")][:3 if name == "roof" else None], 9)
        count = 5
        pitch = (size - 0.085) / count
        rows = 5 if name == "roof" else 6
        for row in range(rows):
            for i in range(count):
                w = 0.030 + pitch * (i + (0.27 if row % 2 else 0.73))
                a = math.radians(360 / rows * row + 62 * w)
                ra, hw, ha = r * 0.90, pitch * 0.60, math.radians(27)
                base = [(ra, a, w - hw), (ra, a + ha, w), (ra, a, w + hw), (ra, a - ha, w)]
                put = [b.bm.verts.new((q * math.cos(c), q * math.sin(c), h)) for q, c, h in base]
                top = b.bm.verts.new(((r + high) * math.cos(a), (r + high) * math.sin(a), w))
                for k in range(4):
                    b.face((put[k], put[(k + 1) % 4], top), "tooth")
                b._seam(put[0], top)


def links(b):
    """Every link rises to a sharp edge, on the parts of the track that show: roof and back."""
    walk = [LOOP[4], LOOP[5], LOOP[6], LOOP[7], LOOP[8], LOOP[9], LOOP[0]]
    spots, step, left = [], 0.127, 0.02
    for (ya, za), (yb, zb) in zip(walk, walk[1:]):
        size = math.hypot(yb - ya, zb - za)
        d = ((yb - ya) / size, (zb - za) / size)
        while left < size:
            spots.append((ya + d[0] * left, za + d[1] * left, d))
            left += step
        left -= size
    x0, x1 = X0 + 0.012, X1 + 0.014
    for y, z, (dy, dz) in spots:
        ny, nz = dz, -dy  # outwards
        lo, hi, end = -0.050, 0.030, 0.050

        def at(x, along, up):
            return b.bm.verts.new((x, y + dy * along + ny * up, z + dz * along + nz * up))

        l0, l1, l2 = at(x0, lo, -0.002), at(x0, hi, 0.036), at(x0, end, -0.002)
        r0, r1, r2 = at(x1, lo, -0.002), at(x1, hi, 0.036), at(x1, end, -0.002)
        b.face((l0, l1, r1, r0), "track")
        b.face((l1, l2, r2, r1), "track")
        b.face((r0, r1, r2), "track")


def jaw_frame(b):
    """Right side of the jaws: housing with a round head, strut down to the lower roller, headlight."""
    from asset_lib import rect_y

    (_, uy, uz), (_, ly, lz) = ROLLS["upper"][1], ROLLS["lower"][1]
    arc = lambda cy, cz, r, turns: [(cy + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))) for a in turns]  # noqa: E731
    upper = [(0.330, 0.485), (0.900, 0.465)] + arc(uy, uz, 0.146, (-80, -40, 0, 40, 80)) + [(0.420, 0.690), (0.300, 0.640)]
    lower = [(0.560, 0.480), (0.880, 0.170)] + arc(ly, lz, 0.146, (-120, -75, -30, 15, 60)) + [(0.900, 0.480)]
    for line, x0, x1 in ((upper, 0.690, 0.800), (lower, 0.690, 0.775)):
        my, mz = sum(p[0] for p in line) / len(line), sum(p[1] for p in line) / len(line)
        small = [(my + (y - my) * 0.93, mz + (z - mz) * 0.86) for y, z in line]
        put = lambda pts, x: [(x, y, z) for y, z in pts]  # noqa: E731
        b.loft([put(line, x0), put(line, x1 - 0.022), put(small, x1)], "frame", floor=line is upper)
    for (y, z), x in (((uy, uz), 0.800), ((ly, lz), 0.775)):
        b.tube([(x - 0.01, y, z), (x + 0.022, y, z)], 0.062, 8, "steel", cap=True)
    b.loft([rect_y(0.725, 1.180, 0.402, 0.052, 0.066, 0.012), rect_y(0.725, 1.275, 0.402, 0.052, 0.066, 0.012), rect_y(0.725, 1.277, 0.402, 0.040, 0.054, 0.010),
            rect_y(0.725, 1.265, 0.402, 0.040, 0.054, 0.010)], ["steel", "steel", "lamp"], top="lamp", floor=False)
    # Cylinder that opens the lower jaw.
    b.tube([(0.735, 0.120, 0.215), (0.735, 0.560, 0.215)], 0.056, 8, "hull", cap=True)
    b.tube([(0.735, 0.550, 0.215), (0.735, 0.980, 0.225)], 0.030, 6, "rod")


def side(b):
    """Right side: track with its machinery, plates and ribs, prong of the tail."""
    inner = inset(LOOP, 0.062)
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    b.loft([put(LOOP, X0), put(LOOP, X1), put(inner, X1), put(inner, 0.600)], ["track", "track", "well"], top="well", floor=False)
    links(b)
    b.prism([(0.590, -0.52, 0.130), (0.680, -0.50, 0.130), (0.680, 0.36, 0.130), (0.590, 0.40, 0.130)],
            [(0.590, -0.60, 0.640), (0.655, -0.58, 0.635), (0.655, 0.60, 0.635), (0.590, 0.62, 0.640)], "skirt", floor=True)
    with b.at(loc=(0.602, -1.030, 0.540), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.112, 0, "steel"), (0.112, 0.070, "steel"), (0.078, 0.080, "dark"), (0.062, 0.050, "steel"), (0.0, 0.080, "steel")], 8)
    for y in WHEELS:
        with b.at(loc=(0.665, y, 0.120), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.070, 0, "steel"), (0.064, 0.036, "steel"), (0.0, 0.046, "steel")], 6)
    # Bent ribs under the roof, ladder behind them.
    for i, y in enumerate((-0.880, -0.755, -0.630)):
        b.loft([[(0.600, y - 0.030, z), (x, y - 0.030, z), (x, y + 0.030, z), (0.600, y + 0.030, z)] for x, z in ((0.695, 0.340), (0.738, 0.480), (0.700, 0.680))],
               "plate" if i == 1 else "dark", floor=True)
    b.tube([(0.680, -0.470, 0.120), (0.745, -0.470, 0.135), (0.745, -0.470, 0.400), (0.680, -0.470, 0.415)], 0.018, 3, "rod")
    # Rail of the channel; at the back it becomes the prong that carries the tray.
    b.prism([(0.215, -1.06, 0.560), (0.326, -1.06, 0.560), (0.326, 0.52, 0.560), (0.215, 0.52, 0.560)],
            [(0.222, -1.06, 0.735), (0.318, -1.06, 0.735), (0.318, 0.52, 0.735), (0.222, 0.52, 0.735)], "team")
    b.slab([(-1.405, 0.660), (-1.225, 0.380), (-0.930, 0.120), (-0.800, 0.300), (-1.000, 0.700), (-1.061, 0.700), (-1.061, 0.735), (-1.405, 0.735)], "x", 0.226, 0.314, "team")
    b.box((0.270, -1.408, 0.698), (0.062, 0.024, 0.046), "tail", floor=True)
    b.tube([(0.170, -1.330, 0.655), (0.170, -1.290, 0.520)], 0.036, 6, "steel", cap=True)
    b.tube([(0.170, -1.292, 0.525), (0.170, -1.235, 0.330)], 0.022, 5, "rod")
    b.tube([(0.235, -1.330, 0.655), (0.120, -1.330, 0.655)], 0.030, 6, "dark", cap=True)


def arm(b, name):
    """Flame-thrower of the right side: double link back to the elbow, forearm forwards with the nozzle."""
    (sx, sy, sz), (ex, ey, ez) = SHOULDER, ELBOW
    b.bone = f"arm_{name}"
    b.tube([(sx, sy, sz - 0.115), (sx, sy, sz + 0.105)], 0.054, 8, "steel", cap=True)
    for z in (sz - 0.085, sz + 0.055):
        b.beam((sx + 0.004, sy + 0.030, z), (ex, ey - 0.040, z), 0.070, 0.056, "plate")
    b.box(((sx + ex) / 2, (sy + ey) / 2, sz - 0.015), (0.050, 0.400, 0.100), "dark")
    b.bone = f"fore_{name}"
    b.tube([(ex, ey, ez - 0.105), (ex, ey, ez + 0.185)], 0.058, 8, "steel", cap=True)
    x, z = ex + 0.012, 0.385
    box = lambda y, w, h, c=0.0: [(x + w, y, z - h), (x - w, y, z - h), (x - w, y, z + h - c), (x - w + c, y, z + h), (x + w - c, y, z + h), (x + w, y, z + h - c)]  # noqa: E731
    b.loft([box(ey - 0.090, 0.030, 0.040, 0.010), box(ey - 0.050, 0.046, 0.062, 0.016), box(ey + 0.420, 0.046, 0.062, 0.016), box(ey + 0.560, 0.038, 0.046, 0.012), box(0.200, 0.036, 0.042, 0.012)], "skirt")
    b.box((x + 0.004, ey + 0.200, z + 0.066), (0.082, 0.300, 0.020), "plate", taper=0.008)
    b.tube([(x, 0.190, z), (x, 0.360, z)], 0.032, 8, "rod")
    b.tube([(x, 0.350, z), (x, 0.500, z), (x, 0.510, z), (x, 0.590, z)], [0.022, 0.022, 0.034, 0.030], 7, "gun", cap=True)
    b.tube([(x, 0.120, z - 0.050), (x, 0.480, z - 0.046)], 0.010, 3, "rod")


def shape(b, variant):
    b.bone = "hull"
    x = X0 + 0.004

    def cut(y, z0, z1, w=x):
        return [(w, y, z0), (-w, y, z0), (-w, y, z1), (w, y, z1)]

    b.loft([cut(-1.140, 0.440, 0.640), cut(-0.720, 0.110, 0.640), cut(0.480, 0.110, 0.640), cut(0.760, 0.230, 0.640)], ["hull"] * 3, top="dark")
    # Throat: dark wall with the owner's colour in it, so that no ground shows through the mouth.
    b.box((0, 0.850, 0.400), (1.390, 0.050, 0.560), "maw", floor=True)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.prism([(0.690, 0.870, 0.300), (0.690, 1.050, 0.300), (0.330, 0.870, 0.300)][::1], [(0.690, 0.870, 0.500), (0.690, 1.050, 0.500), (0.330, 0.870, 0.500)], "maw", floor=True)
    # Wide links over the roof behind the teeth.
    for y in (0.800, 0.690, 0.580):
        b.loft([[(-w, y - 0.056, z), (w, y - 0.056, z), (w, y + d, z), (-w, y + d, z)] for z, w, d in ((0.600, 0.640, 0.052), (0.705, 0.640, 0.052), (0.748, 0.610, -0.010))], "track", floor=False)
    # Two more rows of teeth on the links, lower towards the back.
    for y, high, shift in ((0.800, 0.062, 0.0), (0.690, 0.046, 0.5)):
        for i in range(8):
            x = -0.525 + 0.140 * (i + shift)
            put = [b.bm.verts.new(q) for q in ((x, y - 0.050, 0.738), (x + 0.062, y, 0.740), (x, y + 0.045, 0.730), (x - 0.062, y, 0.740))]
            top = b.bm.verts.new((x, y - 0.012, 0.748 + high))
            for k in range(4):
                b.face((put[k], put[(k + 1) % 4], top), "tooth")
            b._seam(put[0], top)
    # Deck of the channel and the fuel tank on it.
    b.prism([(-0.215, -1.17, 0.620), (0.215, -1.17, 0.620), (0.215, 0.52, 0.620), (-0.215, 0.52, 0.620)],
            [(-0.205, -1.16, 0.655), (0.205, -1.16, 0.655), (0.205, 0.50, 0.655), (-0.205, 0.50, 0.655)], "deck", floor=True)

    def bow(y, w, h):
        return [(px * w, y, 0.640 + pz * h) for px, pz in ((-1, 0), (-0.95, 0.52), (-0.55, 0.95), (0.55, 0.95), (0.95, 0.52), (1, 0))]

    b.loft([bow(y, w, h) for y, w, h in ((-0.880, 0.110, 0.050), (-0.800, 0.170, 0.130), (-0.520, 0.208, 0.190), (0.040, 0.208, 0.196), (0.330, 0.180, 0.155), (0.450, 0.115, 0.070))], "tank")
    b.box((0, -1.020, 0.665), (0.260, 0.140, 0.040), "steel", taper=0.014)
    b.prism([(-0.225, -0.84, 0.095), (0.225, -0.84, 0.095), (0.225, -1.235, 0.265), (-0.225, -1.235, 0.265)][::-1],
            [(-0.225, -0.84, 0.150), (0.225, -0.84, 0.150), (0.225, -1.255, 0.330), (-0.225, -1.255, 0.330)][::-1], "rod", floor=True)
    for s, name in ((-1, "l"), (1, "r")):
        with b.at(mirror=s < 0):
            b.bone = "hull"
            side(b)
            jaw_frame(b)
            arm(b, name)
            for roll in ROLLS:
                b.bone = f"{roll}_{name}"
                roller(b, roll)


def _joints():
    out = {"hull": (None, (0, 0, 0.30))}
    for s, name in ((-1, "l"), (1, "r")):
        for roll, (middle, _, _, _) in ROLLS.items():
            out[f"{roll}_{name}"] = ("hull", middle)
        out[f"arm_{name}"] = ("hull", (s * SHOULDER[0], *SHOULDER[1:]))
        out[f"fore_{name}"] = (f"arm_{name}", (s * ELBOW[0], *ELBOW[1:]))
    return out


JOINTS = _joints()


def rolls(degrees):
    """The rollers turn around their leaning axes; the jaws run against each other and pull the ground into the mouth."""
    from mathutils import Quaternion, Vector

    pose = {}
    for s, name in ((-1, "l"), (1, "r")):
        for roll, (middle, end, _, _) in ROLLS.items():
            axis = (Vector(end) - Vector(middle)).normalized()
            axis = Vector((axis.x, s * axis.y, s * axis.z))
            turn = degrees if roll == "lower" else -degrees
            pose[f"{roll}_{name}"] = ((0, 0, 0), [math.degrees(a) for a in Quaternion(axis, math.radians(turn)).to_euler("XYZ")])
    return pose


def swing(degrees, back=0.0, lift=0.0):
    pose = {}
    for s, name in ((-1, "l"), (1, "r")):
        pose[f"arm_{name}"] = ((0, 0, 0), (0, 0, s * degrees))
        pose[f"fore_{name}"] = ((0, -back, 0), (lift, 0, -s * 1.35 * degrees))
    return pose


def idle(t):
    return {**swing(0.6 + 0.6 * math.sin(math.tau * t)), "hull": ((0, 0, 0.0015 * math.sin(math.tau * 9 * t)), (0, 0.06 * math.sin(math.tau * 7 * t), 0))}


def move(t):
    a = math.tau * t
    return {**rolls(360 * t), **swing(0.8 + 0.8 * math.sin(2 * a)), "hull": ((0, 0, 0.005 * math.sin(3 * a)), (0.35 * math.sin(2 * a), 0.25 * math.sin(3 * a + 1), 0))}


def fire(t):
    """The arms swing out, the nozzles push back while the flame burns, then everything folds again."""
    out = min(1, t * 6) * min(1, 3.2 * (1 - t))
    out = out * out * (3 - 2 * out)
    shake = out * math.sin(math.tau * 7 * t)
    return {**rolls(60 * t), **swing(13 * out, 0.030 * out + 0.006 * shake, 0.8 * shake), "hull": ((0, -0.016 * out, 0.002 * shake), (0.6 * out + 0.15 * shake, 0, 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.9, move), "fire": (0.6, fire)}


def paint(t, variant):
    from gdi_carryall import coat, darken, lamps, machinery, tint
    from paint_lib import line, metal, mix, nod_emblem, noise, rgb, stamp, step, team_paint

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax, flip = np.abs(x), np.sign(x)
    machinery(t)
    lamps(t)
    coat(t, t["hull"], (62, 60, 60), patch=(82, 80, 80))
    coat(t, t["skirt"], (76, 75, 76), patch=(98, 96, 96))
    coat(t, t["frame"], (44, 43, 45), 0.8, patch=(60, 58, 60))
    coat(t, t["deck"], (56, 55, 57))
    coat(t, t["tank"], (36, 36, 39), 0.8, patch=(48, 48, 51))
    for name in ("team", "plate"):
        team_paint(t, t[name], 0.76, 0.70)
        s = t[name]
        chip = step(0.70, 0.76, noise(p[s], 30, 3, 91) + 0.22 * t.edge[s])
        t.col[s] = mix(t.col[s], rgb(70, 66, 64), chip)
        t.team[s] *= 1 - chip
    metal(t, t["maw"], rgb(34, 31, 30), 0.8, 0.75, 0.3)
    metal(t, t["well"], rgb(40, 39, 39), 0.5, 0.75, 0.2)
    metal(t, t["rod"], rgb(176, 174, 168), 0.8, 0.30, 0.7)
    metal(t, t["gun"], rgb(92, 90, 88), 1.2, 0.4, 0.7)
    metal(t, t["ring"], rgb(108, 78, 56), 1.2, 0.6, 0.45)

    # Rollers: dark and earthy; teeth of bright worn steel, brown at the root, each a little different.
    s = t["drum"]
    metal(t, s, rgb(62, 52, 45), 0.8, 0.75, 0.3)
    t.ao[s] = np.maximum(t.ao[s], 0.70)
    s = t["tooth"]
    t.ao[s] = np.maximum(t.ao[s], 0.80)  # they turn, so no side of them stays in the shade
    metal(t, s, rgb(206, 186, 150), 1.0, 0.42, 0.55)
    out = np.zeros(s.sum())
    near = np.full(s.sum(), 9.0)
    for middle, end, r, high in ROLLS.values():
        a, d = np.array(middle), np.array(end) - np.array(middle)
        size = np.linalg.norm(d)
        q = p[s] * (1, 1, 1)
        q[:, 0] = ax[s]
        w = np.clip((q - a) @ (d / size), 0, size)
        rad = np.linalg.norm(q - a - w[:, None] * d / size, axis=1)
        mine = rad < near
        near = np.where(mine, rad, near)
        out = np.where(mine, (rad - r) / high, out)
    fixed = y[s] < ROLLS["roof"][1][1] - 0.08
    out = np.where(fixed & (z[s] > 0.735) & (near > 0.19), (z[s] - 0.738) / 0.060, out)
    grit = noise(p[s], 16, 3, 71)
    t.col[s] = mix(t.col[s], rgb(98, 74, 52), 0.80 * step(0.45, 0.0, out + 0.5 * (grit - 0.5)))
    t.col[s] *= (0.72 + 0.42 * step(0.2, 0.95, out))[:, None]
    t.col[s] *= (0.86 + 0.28 * noise(p[s], 9, 2, 72))[:, None]

    # Tracks: caked, pale links with dark gaps, two rows of holes.
    s = t["track"]
    metal(t, s, rgb(142, 134, 120), 1.2, 0.55, 0.45)
    outer = np.abs(n[s, 0]) > 0.7
    t.col[s] *= np.where(outer, 0.66, 1.0)[:, None]
    t.col[s] = mix(t.col[s], rgb(116, 98, 74), 0.55 * step(0.40, 0.75, noise(p[s], (7, 10, 10), 4, 63)))
    rim = outer & (ax[s] < X1 + 0.006) & (y[s] < 0.72)
    darken(t, s, line(np.where(np.abs(n[s, 1]) > 0.7, z[s], y[s]), 0.108, 0.018) * rim, 0.75, 0.005)
    darken(t, s, step(0.022, 0.016, np.abs(np.abs(ax[s] - 0.510) - 0.100)) * ~outer * (z[s] < 0.715) * (z[s] > 0.55) * (y[s] < 0.5), 0.7, 0.004)
    darken(t, s, line(x[s] + 0.08, 0.160, 0.014) * (y[s] > 0.52) * (z[s] > 0.62), 0.75, 0.006)

    def mark(sel, m):
        """In the owner's colour."""
        t.col[sel] = mix(t.col[sel], rgb(212, 212, 212) * (0.75 + 0.35 * noise(p[sel], 6, 3, 58))[:, None], m)
        t.team[sel] = np.maximum(t.team[sel], m)
        t.rough[sel], t.metal[sel] = mix(t.rough[sel], 0.65, m), t.metal[sel] * (1 - m)

    # Throat: two painted wedges.
    s = t["maw"]
    wedge = step(0.0, 0.012, 0.115 - np.abs(ax[s] - 0.330 - 0.5 * (z[s] - 0.40))) * (z[s] > 0.27) * (z[s] < 0.53) * (n[s, 1] > 0.5)
    mark(s, wedge * (noise(p[s], 38, 3, 56) < 0.76))
    # Side: planks, the painted triangle, louvres at the back.
    s = t["skirt"] & (ax < 0.70) & (np.abs(n[:, 0]) > 0.6)
    darken(t, s, np.max([line(y[s] - v, 9, 0.010) for v in (0.20, -0.02, -0.28)], 0), 0.75)
    corner = step(0.0, 0.008, np.minimum.reduce([0.50 - z[s], 0.36 - y[s], z[s] - 0.130 - 0.9 * np.maximum(0.20 - y[s], 0) * 1.2]))
    mark(s, corner * (noise(p[s], 38, 3, 56) < 0.78))
    darken(t, s, line(z[s], 0.040, 0.018) * (np.abs(y[s] + 0.200) < 0.060) * (np.abs(z[s] - 0.230) < 0.055), 0.85, 0.006)
    # Housings of the jaws: pale outline, the sign in the owner's colour where the original has a number, bolts around the hubs.
    s = t["frame"] & (np.abs(n[:, 0]) > 0.7)
    sign = stamp(nod_emblem(), 0.5 + flip[s] * (y[s] - 0.690) / 0.165, 0.5 + (z[s] - 0.580) / 0.165) * (ax[s] > 0.795)
    mark(s, sign)
    stripe = step(0.010, 0.006, np.abs(z[s] - 0.520)) * (y[s] > 0.40) * (y[s] < 1.02) * (ax[s] > 0.795)
    mark(s, stripe * (noise(p[s], 38, 3, 59) < 0.72))
    for name in ("upper", "lower"):
        _, cy, cz = ROLLS[name][1]
        rr, a = np.hypot(y[s] - cy, z[s] - cz), np.degrees(np.arctan2(z[s] - cz, y[s] - cy))
        tint(t, s, line(a, 45, 8) * step(0.009, 0.005, np.abs(rr - 0.085)), (150, 146, 138), 0.8)
    # Flame arms: joints of the plates, soot at the nozzles.
    s = t["plate"]
    darken(t, s, line(y[s] - 0.03, 0.300, 0.012) * (y[s] > -0.66), 0.6)
    s = t["gun"]
    t.col[s] *= (1 - 0.6 * step(0.46, 0.56, y[s]))[:, None]
    darken(t, s, step(0.022, 0.017, np.hypot(ax[s] - ELBOW[0] - 0.012, z[s] - 0.385)) * (n[s, 1] > 0.8), 0.95, 0.006)
    s = t["skirt"] & (ax > 0.70) & (np.abs(n[:, 0]) > 0.6)
    darken(t, s, np.maximum(line(y[s] + 0.290, 9, 0.010), line(y[s] + 0.060, 9, 0.010)), 0.7)
    # Rails.
    s = t["team"] & (ax < 0.34) & (y < 0.53) & (y > -1.10) & (n[:, 2] > 0.6)
    darken(t, s, line(y[s] + 0.33, 0.42, 0.010), 0.65)
    # Tank: ribs along it, a row of yellow marks on each shoulder, the sign on its back.
    s = t["tank"]
    darken(t, s, line(y[s] + 0.05, 0.260, 0.010), 0.6)
    marks = (np.abs((y[s] + 0.05) / 0.130 % 1 - 0.5) < 0.17) & (np.abs(ax[s] - 0.150) < 0.020) & (n[s, 2] > 0.3) & (y[s] > -0.62) & (y[s] < 0.28)
    tint(t, s, marks.astype(np.float32), (222, 178, 34), 0.95)
    mark(s, stamp(nod_emblem(), 0.5 - x[s] / 0.215, 0.5 - (y[s] + 0.250) / 0.215) * (n[s, 2] > 0.8))
    # Sprocket and wheels.
    s = t["steel"] & (ax > 0.58) & (y < -0.90) & (y > -1.15) & (z > 0.40)
    a = np.degrees(np.arctan2(z[s] - 0.540, y[s] + 1.030))
    darken(t, s, line(a, 36, 14) * (np.hypot(z[s] - 0.540, y[s] + 1.030) > 0.086), 0.7, 0.005)
    s = t["steel"] & (ax > 0.65) & (z < 0.20) & (y < 0.5)
    t.col[s] *= 0.62
    s = t["hull"] & (ax > 0.68)
    mark(s, step(0.045, 0.038, np.abs(y[s] - 0.430)) * (noise(p[s], 38, 3, 57) < 0.80))
    darken(t, s, line(y[s] - 0.330, 9, 0.010), 0.7)
    s = t["rod"] & (ax < 0.24) & (y < -0.82) & (np.abs(n[:, 2]) > 0.5)
    t.col[s] *= 0.62
    darken(t, s, line(x[s], 0.090, 0.012), 0.6, 0.004)
    # Rust and dust low down.
    s = t["hull skirt frame team plate track steel dark deck"]
    stain = step(0.58, 0.78, noise(p[s], (15, 15, 5), 4, 61)) * (z[s] < 0.6)
    t.col[s] = mix(t.col[s], rgb(104, 70, 42), 0.35 * stain * (1 - t.team[s]))
    dust = step(0.36, 0.04, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(120, 98, 70), 0.50 * dust * (1 - 0.6 * t.team[s]))
