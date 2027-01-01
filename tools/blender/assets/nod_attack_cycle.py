"""Nod Attack Cycle, 1.72 m long. Front is +Y.

Shapes after Westwood's render: a long bubble of smoked glass between a blunt nose with one big headlamp and a tail fairing, the front
wheel on a thick arm, the back wheel on a heavy curved one with a round pivot, a tall rounded launcher on each side of
the tail. Size, wheels and team areas (the launchers) after the original voxel model (BIKE, 0.059 m per voxel). No socket."""
import math

from kit import prune, solid

NAME = "nod_attack_cycle"
FOLDER, ART = "vehicles/nod", "vehicles/bike_art.tres"
SIZE = 768
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 40  # keeps the bubble and the launchers round
PARTS = ["hull", "glass", "hoop", "team", "arm", "steel", "dark", "tyre", "rim", "lamp", "tail", "rocket", "mouth", "nose", "collar", "can"]

FRONT, REAR = (0.610, 0.240, 0.112), (-0.585, 0.255, 0.135)  # axle y, radius, half width
POD_X, POD_Z, POD = 0.335, 0.658, (0.106, 0.164)
TUBES = (-0.074, 0.066)  # the upper one is where the shot of the game starts
LEAN = -0.25  # the mouth looks up a little, so that the game camera sees into it
LAMP = (0, 0.828, 0.612)


def arch(y, side):
    """Ring for a loft that grows towards +Y, from the points (x, z) of the right half, bottom to top."""
    return [(-x, y, z) for x, z in side] + [(x, y, z) for x, z in side[::-1]]


def dome(y, half, sill, top, foot):
    """Cross-section of the bubble: upright at the sill, round above it. foot: half width at the sill."""
    side = [(foot, sill)]
    for a in (12, 38, 62, 80):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        side.append((half * c**0.80, sill + (top - sill) * s**0.90))
    return arch(y, side)


BUBBLE = [(-0.460, 0.176, 0.590, 0.835, 0.190), (-0.215, 0.202, 0.555, 0.848, 0.206), (0.050, 0.200, 0.520, 0.812, 0.206), (0.270, 0.182, 0.505, 0.745, 0.196),
          (0.455, 0.152, 0.540, 0.662, 0.176)]


def wheel(b, r, w, segs):
    """Around the Z axis, round tread, outside up and down."""
    first = len(b.bm.verts)
    b.lathe((0, 0, 0), [(0.0, -w * 0.55, "rim"), (r * 0.40, -w * 0.66, "rim"), (r * 0.60, -w * 0.52, "rim"), (r * 0.66, -w * 0.88, "tyre"), (r * 0.86, -w, "tyre"),
                        (r, -w * 0.56, "tyre"), (r, w * 0.56, "tyre"), (r * 0.86, w, "tyre"), (r * 0.66, w * 0.88, "tyre"), (r * 0.60, w * 0.52, "rim"),
                        (r * 0.40, w * 0.66, "rim"), (0.0, w * 0.55, "rim")], segs)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(math.hypot(v.co.x, v.co.y) - r) < 1e-4:
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / segs)) % segs
            k = 1.0 if (i % 2 == 0) == (v.co.z > 0) else 0.965
            v.co.x, v.co.y = v.co.x * k, v.co.y * k


def band(line, less=0.0, ends=4):
    """Outline of (y, z) round a line of circles [(y, z, radius)]: an arm with round ends. less: how much smaller all round."""
    left, right = [], []
    for i, (y, z, r) in enumerate(line):
        a, c = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        d = math.hypot(c[0] - a[0], c[1] - a[1])
        u, v, r = (c[0] - a[0]) / d, (c[1] - a[1]) / d, r - less
        left.append((y - v * r, z + u * r))
        right.append((y + v * r, z - u * r))
        if i in (0, len(line) - 1):
            way = math.atan2(v, u) if i else math.atan2(-v, -u)
            cap = [(y + r * math.cos(way + math.pi * (k / ends - 0.5)), z + r * math.sin(way + math.pi * (k / ends - 0.5))) for k in range(1, ends)]
            if i:
                tip = cap
            else:
                tail = cap
    return right + tip + left[::-1] + tail


def arm(b, line, lo, hi, cut, part):
    """Arm between x = lo and hi with a chamfer on its outer side."""
    with solid(b):
        b.loft([[(x, y, z) for y, z in band(line, less)] for x, less in ((lo, 0.0), (hi - cut, 0.0), (hi, cut))], part)


REAR_ARM = [(REAR[0], REAR[1] + 0.005, 0.088), (-0.440, 0.225, 0.062), (-0.270, 0.185, 0.058), (-0.090, 0.192, 0.072), (0.045, 0.222, 0.098)]
FRONT_ARM = [(FRONT[0], FRONT[1], 0.088), (0.480, 0.365, 0.066), (0.330, 0.470, 0.070)]


def shape(b, variant):
    from asset_lib import rect_y

    b.bone = "body"
    # Lower shell from the tail to the nose; the glass stands on it.
    b.loft([arch(-0.830, [(0.045, 0.600), (0.090, 0.650), (0.062, 0.735)]), arch(-0.680, [(0.080, 0.545), (0.155, 0.640), (0.108, 0.815)]),
            arch(-0.430, [(0.110, 0.500), (0.205, 0.610), (0.135, 0.855)])], "hull")
    b.loft([arch(-0.430, [(0.110, 0.440), (0.208, 0.590), (0.198, 0.640)]), arch(-0.300, [(0.130, 0.215), (0.224, 0.450), (0.208, 0.600)]),
            arch(0.050, [(0.130, 0.175), (0.228, 0.400), (0.210, 0.530)]), arch(0.300, [(0.120, 0.290), (0.214, 0.430), (0.200, 0.520)]),
            arch(0.440, [(0.105, 0.420), (0.198, 0.475), (0.180, 0.560)])], "hull")
    # Nose over the front wheel: wide and blunt.
    b.loft([arch(0.400, [(0.120, 0.470), (0.206, 0.492), (0.186, 0.600), (0.100, 0.684)]), arch(0.560, [(0.130, 0.486), (0.196, 0.500), (0.172, 0.594), (0.092, 0.660)]),
            arch(0.740, [(0.118, 0.488), (0.164, 0.504), (0.140, 0.580), (0.080, 0.632)]), arch(0.838, [(0.080, 0.500), (0.118, 0.514), (0.102, 0.560), (0.062, 0.598)])], "nose")
    b.loft([dome(*k) for k in BUBBLE], "glass", floor=False)
    b.loft([dome(-0.245, 0.212, 0.550, 0.862, 0.216), dome(-0.190, 0.211, 0.545, 0.860, 0.216)], "hoop")
    # Engine under the shell.
    b.loft([rect_y(0, -0.330, 0.290, 0.110, 0.100, 0.03), rect_y(0, -0.260, 0.262, 0.160, 0.130, 0.04), rect_y(0, 0.200, 0.256, 0.160, 0.124, 0.04),
            rect_y(0, 0.330, 0.310, 0.100, 0.080, 0.03)], "dark")
    b.box((0, -0.836, 0.665), (0.080, 0.022, 0.052), "tail", floor=True)
    b.tube([(0, -0.600, 0.80), (0, -0.622, 0.88), (0, -0.735, 1.17)], [0.027, 0.020, 0.014], 5, "dark", cap=True)
    # One headlamp, half sunk into the nose, looking up a little.
    _, y, z = LAMP
    b.tube([(0, y - 0.200, z + 0.032), (0, y - 0.105, z + 0.016), (0, y - 0.010, z + 0.001)], [0.040, 0.062, 0.066], 12, "can")
    with b.at(loc=LAMP, rot=(-81, 0, 0)):
        b.lathe((0, 0, 0), [(0.066, -0.012, "can"), (0.064, 0.0, "can"), (0.054, 0.002, "lamp"), (0.030, 0.012, "lamp"), (0.0, 0.015, "lamp")], 12)
    fy, fr, _ = FRONT
    ry, rr, _ = REAR
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            arm(b, FRONT_ARM, 0.118, 0.178, 0.014, "arm")
            with b.at(loc=(0.170, fy, fr), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.056, 0.0, "steel"), (0.052, 0.018, "steel"), (0.0, 0.018, "steel")], 10)
            # Axle stubs from the arms into the hubs.
            for (y, r, w), x in ((FRONT, 0.125), (REAR, 0.157)):
                b.tube([(0.50 * w, y, r), (x, y, r)], 0.040, 8, "steel")
            # Back arm: from the axle down to the bend, and on to the big pivot.
            arm(b, REAR_ARM, 0.150, 0.262, 0.018, "arm")
            y, z, _ = REAR_ARM[-1]
            with b.at(loc=(0.150, y, z), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.122, 0.0, "arm"), (0.122, 0.116, "arm"), (0.106, 0.132, "arm"), (0.066, 0.132, "steel"), (0.056, 0.146, "steel"), (0.0, 0.146, "steel")], 14)
            with b.at(loc=(0.256, ry, REAR_ARM[0][1]), rot=(0, 90, 0)):
                b.lathe((0, 0, 0), [(0.050, 0.0, "steel"), (0.044, 0.016, "steel"), (0.0, 0.016, "steel")], 8)

            # Launcher: tall rounded shell, steel mouth with two rockets behind a cut-back edge, carried by a short pylon.
            def pod(y, k, lean=LEAN):
                hx, hz = POD[0] * k, POD[1] - POD[0] * (1 - k)
                c = 0.62 * hx  # two chamfers to a corner, so that it looks round
                corner = [(hx, -hz + c), (hx, hz - c), (hx - 0.30 * c, hz - 0.30 * c), (hx - c, hz)]
                pts = corner + [(-x, z) for x, z in corner[::-1]] + [(-x, -z) for x, z in corner[2:]] + [(x, -z) for x, z in corner[:1:-1]]
                return [(POD_X + x, y + lean * z, POD_Z + z) for x, z in pts[::-1]]

            b.loft([pod(-0.868, 0.50, 0.0), pod(-0.835, 0.84, 0.0), pod(-0.765, 0.98, 0.0), pod(-0.430, 1.0)], "team", cap=False)
            b.loft([pod(-0.445, 1.05), pod(-0.378, 1.05), pod(-0.364, 0.97), pod(-0.364, 0.80), pod(-0.436, 0.76)], ["collar", "collar", "collar", "mouth"])
            for dz in TUBES:
                y = LEAN * dz
                b.tube([(POD_X, y - 0.450, POD_Z + dz), (POD_X, y - 0.405, POD_Z + dz), (POD_X, y - 0.335, POD_Z + dz)], [0.046, 0.046, 0.006], 8, "rocket", cap=True)
            b.prism([(0.130, -0.72, 0.590), (0.300, -0.70, 0.590), (0.300, -0.50, 0.590), (0.130, -0.47, 0.590)],
                    [(0.110, -0.71, 0.700), (0.300, -0.69, 0.700), (0.300, -0.51, 0.700), (0.110, -0.48, 0.700)], "dark", floor=True)
    for name, (y, r, w) in (("front", FRONT), ("rear", REAR)):
        b.bone = f"wheel_{name}"
        with b.at(loc=(0, y, r), rot=(0, 90, 0)):
            wheel(b, r, w, 20)
    prune(b, keep=("wheel_front", "wheel_rear"), turns=24, ups=(3, 14, 32, 60),
          spare=lambda bone, part, normal: part == "hull" and (normal.y < -0.8 or normal.z < -0.9))


JOINTS = {"root": (None, (0, 0, 0)), "body": ("root", (0, -0.1, 0.30)),
          "wheel_front": ("root", (0, FRONT[0], FRONT[1])), "wheel_rear": ("root", (0, REAR[0], REAR[1]))}


def idle(t):
    return {"body": ((0, 0, 0.0025 * math.sin(math.tau * 8 * t)), (0, 0.25 * math.sin(math.tau * 5 * t), 0)), "root": ((0, 0, 0), (0, 0.8 * math.sin(math.tau * t), 0))}


def move(t):
    # In 107 frames the front wheel turns 17 times and the larger back wheel 16 times: both 7.2 metres per second, the speed of the bike.
    a = 2 * math.tau * t
    return {"root": ((0, 0, 0), (0, 5.0 * math.sin(a), 1.2 * math.cos(a))), "body": ((0, 0, 0.008 * math.sin(4 * a)), (0.9 * math.sin(6 * a), 0, 0)),
            "wheel_front": ((0, 0, 0.005 * max(0, math.sin(6 * a))), (-360 * 17 * t, 0, 0)), "wheel_rear": ((0, 0, 0), (-360 * 16 * t, 0, 0))}


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 8)
    return {"body": ((0, -0.030 * kick, -0.008 * kick), (3.5 * kick, 0, 0))}


CLIPS = {"idle": (2.4, idle), "move": (107 / 30, move), "fire": (0.4, fire)}


def away_from(p, q, near=0.040, far=0.060):
    """0 to 1 for the points p: 0 within `near` metres of the nearest of the points q, 1 beyond `far`. q is thinned out to a grid of 1 cm."""
    import numpy as np
    from paint_lib import step

    q = np.unique(np.round(q / 0.010).astype(np.int32), axis=0).astype(np.float32) * 0.010
    out = np.ones(len(p), np.float32)
    box = np.flatnonzero(((p > q.min(0) - far) & (p < q.max(0) + far)).all(1))
    for i in range(0, len(box), 4000):
        k = box[i:i + 4000]
        out[k] = step(near, far, np.sqrt(((p[k, None] - q[None]) ** 2).sum(2).min(1)))
    return out


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from nod_tick_tank import enamel, sign, skin
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)

    def joint(sel, d, width=0.010, by=20):
        m.darken(t, sel, by * step(width, 0.4 * width, np.abs(d)))
        t.h[sel] -= 0.003 * step(width, 0.4 * width, np.abs(d))

    # Shell and engine near black, nose and arms of worn grey steel: the light parts of the voxel model.
    calm = away_from(p, p[t["glass"]])  # no wear beside the glass: there it looks like scraps
    skin(t, t["hull"], "machinery", -4, 1, wear=0.9 * calm[t["hull"]], black=True)
    # A plate of bare steel above the pivot, for the cooling slits.
    off, low = y - 0.105 - 0.45 * (z - 0.425), np.abs(z - 0.425)
    plate = np.minimum(0.128 - np.abs(off), 0.064 - low)
    grille = t["hull"] & (np.abs(n[:, 0]) > 0.4) & (plate > 0)
    skin(t, grille, "steel_dark", -8, 11, wear=0.0, rain=0.0)
    skin(t, t["nose"], "steel_dark", -4, 2, wear=0.5 * calm[t["nose"]], rust=0.10)
    skin(t, t["can"], "machinery", -2, 3, wear=0.5)
    skin(t, t["hoop"], "machinery", 0, 4, wear=0.8)
    skin(t, t["arm"], "nod_light", 9, 5, wear=1.0, rust=0.35)
    skin(t, t["steel"], "steel_dark", 8, 6, wear=0.5)
    skin(t, t["dark"], "machinery", -10, 7, wear=0.5, black=True)
    skin(t, t["collar"], "steel_dark", -3, 8, wear=0.4)
    skin(t, t["rocket"], "steel_light", 4, 9, wear=0.0, rain=0.0)

    # Nose: a joint in front of the glass, the edge of its lid.
    s = t["nose"]
    joint(s, y[s] - 0.476)
    joint(s, np.where((n[s, 2] > 0.5) & (y[s] > 0.476), ax[s] - 0.098 + 0.10 * (y[s] - 0.476), 9), 0.008, 14)
    # Shell: joint of the tail, cooling slits low on the flank.
    s = t["hull"] & (y < -0.43)
    joint(s, y[s] + 0.640)
    m.finish(t, t["hull nose can hoop arm steel dark collar"], 0.35)
    s = t["arm steel nose collar"]
    t.metal[s] = 0.3  # full metal mirrors the dark ground
    s = grille  # six slits that lean like the front arm and end before it
    nod.nod_slot(t, s, ((off[s] / 0.040) % 1 - 0.5) * 0.040, np.minimum(0.050 - low[s], 0.120 - np.abs(off[s])), 0.014, 0.006)

    # Arms: the long groove of the render, and a seat for the bolt of the pivot.
    s = t["arm"] & (ax > 0.24) & (y < -0.09)
    mid = np.interp(y[s], [k[0] for k in REAR_ARM], [k[1] for k in REAR_ARM])
    nod.nod_black(t, s, 0.75 * step(0.019, 0.013, np.abs(z[s] - mid)) * step(-0.500, -0.488, y[s]) * step(-0.105, -0.117, y[s]))
    s = t["arm"] & (y > 0.33) & (ax > 0.165)
    along = np.hypot(y[s] - FRONT[0], z[s] - FRONT[1])
    off = (y[s] - FRONT[0]) * 0.635 + (z[s] - FRONT[1]) * 0.773
    nod.nod_black(t, s, 0.65 * step(0.014, 0.009, np.abs(off)) * step(0.100, 0.112, along) * step(0.270, 0.258, along))

    # Red rivets on the hoop, as in the render.
    s = t["hoop"] & (n[:, 2] > 0.35)
    arc = np.arctan2(x[s], z[s] - 0.60) * 0.215
    dot = step(0.0105, 0.0075, np.hypot(((arc / 0.040) % 1 - 0.5) * 0.040, y[s] + 0.217))
    t.col[s] = mix(t.col[s], np.full(3, 0.72, np.float32), dot)
    t.team[s] = np.maximum(t.team[s], dot)
    # A broken line of the owner's colour low on the side of the nose.
    s = t["nose"] & (np.abs(n[:, 0]) > 0.35) & (y > 0.48) & (y < 0.70)
    w = step(0.0085, 0.0055, np.abs(z[s] - 0.528)) * (np.abs(((y[s] - 0.50) / 0.034) % 1 - 0.5) < 0.36) * (y[s] > 0.50)
    t.col[s], t.team[s] = mix(t.col[s], np.full(3, 0.62, np.float32), w), w

    # Glass: dark and smoked, one soft light along its shoulder.
    s = t["glass"]
    ys = [k[0] for k in BUBBLE]
    sill, top = (np.interp(y[s], ys, [k[i] for k in BUBBLE]) for i in (2, 3))
    up = np.clip((z[s] - sill) / (top - sill), 0, 1)
    c = rgb(16, 22, 20) * (0.55 + 0.75 * up)[:, None] * (0.90 + 0.20 * noise(p[s], 7, 2, 51))[:, None]
    shine = step(0.16, 0.0, np.abs(up - 0.78)) * step(-0.17, -0.05, y[s]) * step(0.42, 0.15, y[s])
    c = mix(c, rgb(104, 116, 112), 0.36 * shine)
    t.col[s], t.rough[s], t.metal[s], t.ao[s] = c, 0.36, 0.0, np.maximum(t.ao[s], 0.8)
    # Frame of the glass: along the sill and round the front.
    edge = np.maximum(step(0.020, 0.013, z[s] - sill), step(0.428, 0.434, y[s]))
    t.col[s], t.rough[s] = mix(t.col[s], rgb(30, 30, 32), edge), mix(t.rough[s], 0.6, edge)

    # Launchers: the owner's colour, one joint, the sign on the outside.
    s = t["team"]
    enamel(t, s, 9, 2, cuts=0.4)
    joint(s, y[s] + 0.765, 0.009, 26)
    s = t["team"] & (n[:, 0] * np.sign(x) > 0.5) & (ax > POD_X)
    sign(t, s, np.sign(x[s]) * (y[s] + 0.600), z[s] - POD_Z, 0.225, worn=0.6, tone=165)
    nod.nod_black(t, t["mouth"])
    s = t["rocket"]
    tip = np.where(z[s] > POD_Z, y[s] - LEAN * TUBES[1], y[s] - LEAN * TUBES[0])
    t.metal[s] = 0.2
    m.darken(t, s, 40 * step(-0.392, -0.400, tip))

    # Wheels, around their axles. Brown treads, like those of the buggy.
    s = t["tyre rim"]
    t.ao[s] = np.maximum(t.ao[s], 0.8)  # they turn, so no side of them stays in the shade
    back = y[s] < 0
    ay, r0, w0 = (np.where(back, REAR[i], FRONT[i]) for i in range(3))
    a, r = np.degrees(np.arctan2(z[s] - r0, y[s] - ay)), np.hypot(y[s] - ay, z[s] - r0) / r0
    skin(t, t["rim"], "steel_dark", -4, 10, wear=0.6, rain=0.0)
    m.darken(t, t["rim"], -12 * step(0.535, 0.560, r[t["rim"][s]]))  # a light lip next to the black tyre
    m.darken(t, t["rim"], 16 * step(0.030, 0.014, np.abs(r[t["rim"][s]] - 0.50)))
    tyre = t["tyre"][s]
    rubber = mix(rgb(36, 34, 33), rgb(62, 57, 52), noise(p[s], 16, 4, 52))
    tread = step(0.88, 0.93, r)
    groove = np.maximum(step(3.2, 2.0, np.abs((a + np.sign(x[s]) * 9 + 130 * ax[s]) % 18 - 9)) * tread, step(0.008, 0.005, ax[s]) * tread)
    rubber *= (1 - 0.75 * np.maximum(groove, 0.6 * step(0.018, 0.010, np.abs(r - 0.80))))[:, None]
    mud = step(0.45, 0.70, noise(p[s], 8, 4, 53)) * step(0.86, 0.96, r)
    rubber = mix(rubber, rgb(104, 80, 54), 0.55 * mud * (1 - 0.6 * groove))
    wall = tyre * step(0.92, 0.87, r)  # black walls, brown tread
    rubber *= (1 - 0.62 * wall)[:, None]
    t.ao[s] *= 1 - 0.40 * wall
    t.col[s] = np.where(tyre[:, None], rubber, t.col[s])
    t.rough[s], t.metal[s] = np.where(tyre, 0.92, t.rough[s]), np.where(tyre, 0, 0.3)
    t.h[s] -= np.where(tyre, 0.007 * groove, 0)

    # Lamps: a bright core in blue-grey glass; an amber marker low on each side of the nose.
    s = t["lamp"]
    r = np.hypot(x[s], (z[s] - LAMP[2]) / 0.99)
    core = step(0.046, 0.030, r)
    t.col[s] = mix(np.broadcast_to(rgb(70, 74, 92), (len(r), 3)), rgb(255, 248, 230), core)
    t.glow[s], t.rough[s], t.metal[s] = rgb(255, 240, 206) * core[:, None], 0.2, 0
    s = t["nose"] & (y > 0.735) & (n[:, 1] > 0.2)
    d = np.maximum(np.abs(ax[s] - 0.108) - 0.026, np.abs(z[s] - 0.526) - 0.012)
    amber = step(0.002, -0.002, d)
    t.col[s] = mix(t.col[s] * (1 - 0.7 * step(0.008, 0.003, d))[:, None], rgb(236, 168, 52), amber)
    t.glow[s] = rgb(130, 80, 16) * amber[:, None]
    s = t["tail"]
    core = step(0.0, 0.006, np.minimum(0.033 - ax[s], 0.019 - np.abs(z[s] - 0.665))) * (n[s, 1] < -0.5)
    t.col[s], t.glow[s], t.rough[s] = mix(np.broadcast_to(rgb(30, 14, 13), (len(core), 3)), rgb(150, 20, 13), core), rgb(170, 18, 10) * core[:, None], 0.3
    # Dust from below.
    s = t["hull arm dark steel"]
    dust = step(0.34, 0.10, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(92, 76, 54), 0.32 * dust)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), 0.5 * dust)
