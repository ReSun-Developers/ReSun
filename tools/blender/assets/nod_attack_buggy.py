"""Nod Attack Buggy, 1.95 m long. Front is +Y.

Size, wheels and team areas after the original voxel model (BGGY, 0.059 m per voxel); shapes after Westwood's
film still: a wedge with a framed canopy and intakes behind the doors. The gun stands in a low tray: two cheeks
on a round base with two short barrels above each other, as in Tiberian Sun: Reborn. The player approved this shape: change it in small
steps only. Paint: the family of the Tick Tank (skin, enamel)."""
import math

NAME = "nod_attack_buggy"
FOLDER, ART = "vehicles/nod", "vehicles/bggy_attack_buggy_art.tres"
SIZE = 896
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 24  # flat plates with crisp bends
PARTS = ["hull", "glass", "team", "steel", "gun", "tyre", "rim", "lamp", "dark", "tail", "mesh", "flank", "cheek", "drum"]

WHEEL_R, WHEEL_X, AXLE_Y = 0.265, 0.515, 0.66
WHEELS = {"fr": (1, 1), "fl": (-1, 1), "rr": (1, -1), "rl": (-1, -1)}
GUN = (0, -0.56, 0.660)
LUGS = 24


def wheel(b):
    """Around the Z axis, outside up. Every other corner of the tread stands out, changing sides."""
    w = 0.165
    first = len(b.bm.verts)
    b.lathe((0, 0, 0), [(0.10, -w * 0.8, "tyre"), (0.215, -w, "tyre"), (WHEEL_R, -w * 0.80, "tyre"), (WHEEL_R, w * 0.80, "tyre"),
                        (0.215, w, "tyre"), (0.150, w * 0.92, "rim"), (0.132, w * 0.50, "rim"), (0.0, w * 0.62, "rim")], LUGS)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(math.hypot(v.co.x, v.co.y) - WHEEL_R) < 1e-4:
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / LUGS)) % LUGS
            grow = 1.018 if (i % 2 == 0) == (v.co.z > 0) else 0.985
            v.co.x, v.co.y = v.co.x * grow, v.co.y * grow
    b.lathe((0, 0, 0), [(0.034, w * 0.60, "team"), (0.028, w * 0.86, "team"), (0, w * 0.86, "team")], 6)


def shape(b, variant):
    from asset_lib import rect_y

    b.bone = "body"

    def section(y, low, half_low, waist, half_waist, high, half_high):
        return [(half_low, y, low), (-half_low, y, low), (-half_waist, y, waist), (-half_high, y, high), (half_high, y, high), (half_waist, y, waist)]

    # Body from tail to nose.
    b.loft([section(-0.96, 0.24, 0.17, 0.33, 0.20, 0.42, 0.17), section(-0.90, 0.17, 0.19, 0.36, 0.225, 0.50, 0.185),
            section(-0.74, 0.15, 0.20, 0.38, 0.245, 0.600, 0.180), section(-0.26, 0.15, 0.20, 0.38, 0.255, 0.640, 0.170),
            section(0.14, 0.15, 0.20, 0.35, 0.245, 0.455, 0.215), section(0.56, 0.16, 0.17, 0.31, 0.215, 0.405, 0.185),
            section(0.88, 0.19, 0.15, 0.26, 0.185, 0.330, 0.160), section(0.93, 0.21, 0.13, 0.26, 0.170, 0.300, 0.145)], "hull")

    def cabin(y, low, half, high, top):
        return [(half, y, low), (-half, y, low), (-top, y, high), (top, y, high)]

    b.loft([cabin(-0.30, 0.42, 0.215, 0.655, 0.135), cabin(-0.15, 0.40, 0.232, 0.672, 0.132), cabin(0.16, 0.38, 0.225, 0.600, 0.130),
            cabin(0.60, 0.36, 0.190, 0.418, 0.150)], "glass")
    # Tray for the gun behind the cabin.
    b.box((0, -0.60, 0.605), (0.38, 0.46, 0.07), "team", taper=0.015)
    b.box((0, -0.80, 0.665), (0.37, 0.06, 0.08), "team", taper=0.01)
    for s in (-1, 1):
        b.box((0.168 * s, -0.60, 0.665), (0.045, 0.42, 0.08), "team", taper=0.01)
    # Bumper with a bar.
    b.loft([rect_y(0, 0.90, 0.255, 0.232, 0.076, 0.02), rect_y(0, 0.965, 0.255, 0.212, 0.056, 0.02)], "team")
    b.box((0, -0.955, 0.345), (0.28, 0.02, 0.12), "mesh", floor=True)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Flank over the rear axle with an open intake in front.
            b.loft([[(0.36, -0.90, 0.25), (0.20, -0.90, 0.22), (0.20, -0.90, 0.46), (0.31, -0.90, 0.44)],
                    [(0.375, -0.72, 0.20), (0.20, -0.72, 0.17), (0.20, -0.72, 0.55), (0.32, -0.72, 0.51)],
                    [(0.350, -0.36, 0.18), (0.20, -0.36, 0.16), (0.20, -0.36, 0.50), (0.31, -0.36, 0.42)]], "flank", cap=False)
            b.loft([[(0.350, -0.36, 0.18), (0.20, -0.36, 0.16), (0.20, -0.36, 0.50), (0.31, -0.36, 0.42)],
                    [(0.320, -0.385, 0.205), (0.20, -0.385, 0.19), (0.20, -0.385, 0.46), (0.29, -0.385, 0.39)]], ["flank"], top="mesh", floor=False)
            b.prism([(0.245, -0.912, 0.335), (0.330, -0.912, 0.335), (0.330, -0.89, 0.335), (0.245, -0.89, 0.335)],
                    [(0.245, -0.912, 0.375), (0.325, -0.912, 0.375), (0.325, -0.89, 0.375), (0.245, -0.89, 0.375)], "tail")
            # Wedge between the wheels; its upper edge is cut off, so that it catches the light.
            b.loft([[(0.20, -0.33, 0.155), (0.40, -0.31, 0.165), (0.47, 0.10, 0.165), (0.44, 0.26, 0.17), (0.20, 0.34, 0.16)],
                    [(0.20, -0.33, 0.310), (0.385, -0.30, 0.235), (0.462, 0.09, 0.200), (0.432, 0.24, 0.200), (0.20, 0.32, 0.270)],
                    [(0.20, -0.30, 0.335), (0.345, -0.270, 0.284), (0.418, 0.075, 0.246), (0.395, 0.195, 0.240), (0.20, 0.28, 0.302)]], "team")
            b.beam((0.170, 0.80, 0.405), (0.285, 0.50, 0.455), 0.050, 0.028, "steel")
            # Axles with a brake drum that sits in the wheel, in front with wishbones and a damper.
            for y in (AXLE_Y, -AXLE_Y):
                b.tube([(0.332, y, WHEEL_R), (0.402, y, WHEEL_R)], 0.118, 10, "drum", cap=True)
                b.tube([(0.15 if y > 0 else 0.30, y, WHEEL_R), (0.34, y, WHEEL_R)], 0.050, 7, "drum")
                if y > 0:
                    b.beam((0.14, y + 0.12, 0.215), (0.345, y + 0.055, 0.250), 0.052, 0.040, "steel")
                    b.beam((0.14, y - 0.15, 0.215), (0.345, y - 0.055, 0.250), 0.052, 0.040, "steel")
                    b.tube([(0.165, y - 0.02, 0.375), (0.345, y - 0.01, 0.300)], 0.030, 6, "steel")
            b.box((0.118, 0.735, 0.392), (0.085, 0.120, 0.055), "hull", taper=0.012)
            b.beam((0.118, 0.790, 0.392), (0.118, 0.800, 0.391), 0.070, 0.042, "lamp")
            b.tube([(0.095, -0.93, 0.215), (0.095, -1.0, 0.220)], 0.030, 6, "steel", cap=True)
    b.tube([(0.10, -0.80, 0.69), (0.10, -0.80, 0.76), (0.10, -0.84, 1.30)], [0.026, 0.019, 0.014], 5, "dark", cap=True)
    b.bone = "gun"
    _, y, z = GUN
    b.lathe(GUN, [(0.142, -0.030, "dark"), (0.142, 0.022, "dark"), (0.122, 0.036, "dark"), (0, 0.036, "dark")], 12)
    # Cheeks with round tops, leaning in.
    cheek = [(-0.105, 0.030), (0.115, 0.030), (0.072, 0.175), (0.045, 0.220), (0.0, 0.236), (-0.045, 0.220), (-0.078, 0.175)]
    for s in (-1, 1):
        lo, hi = ([(s * (x - 0.10 * v), y + u, z + v) for u, v in cheek] for x in (0.080, 0.112))
        b.prism(*((lo, hi) if s > 0 else (lo[::-1], hi[::-1])), "cheek", floor=True)
        b.tube([(0.080 * s, y, z + 0.165), (0.108 * s, y, z + 0.165)], 0.030, 6, "dark", cap=True)
    # Housing between them, higher at the back, with an ammunition box behind it.
    b.loft([rect_y(0, y - 0.095, z + 0.185, 0.050, 0.095, 0.012), rect_y(0, y - 0.080, z + 0.185, 0.056, 0.110, 0.012),
            rect_y(0, y + 0.085, z + 0.180, 0.056, 0.105, 0.012), rect_y(0, y + 0.100, z + 0.180, 0.048, 0.094, 0.012)], "gun")
    b.box((0, y - 0.125, z + 0.105), (0.100, 0.070, 0.110), "dark", floor=True, taper=0.006)
    for dz in (0.130, 0.232):
        b.tube([(0, y + 0.095, z + dz), (0, y + 0.128, z + dz), (0, y + 0.129, z + dz), (0, y + 0.265, z + dz), (0, y + 0.266, z + dz), (0, y + 0.315, z + dz)],
               [0.030, 0.030, 0.018, 0.018, 0.024, 0.024], 7, "steel", cap=True)
    for name, (sx, sy) in WHEELS.items():
        b.bone = f"wheel_{name}"
        with b.at(loc=(WHEEL_X * sx, AXLE_Y * sy, WHEEL_R), rot=(0, 90 * sx, 0)):
            wheel(b)


JOINTS = {"body": (None, (0, 0, 0.27)), "gun": ("body", GUN),
          **{f"wheel_{n}": (None, (WHEEL_X * x, AXLE_Y * y, WHEEL_R)) for n, (x, y) in WHEELS.items()}}


def idle(t):
    hum = math.sin(math.tau * 6 * t)
    return {"body": ((0, 0, 0.0025 * hum), (0, 0.35 * math.sin(math.tau * 5 * t), 0))}


def move(t):
    a = math.tau * t
    pose = {"body": ((0, 0, 0.012 * math.sin(2 * a)), (1.3 * math.sin(3 * a), 1.0 * math.sin(2 * a + 1), 0)),
            "gun": ((0, 0, 0), (0.8 * math.sin(4 * a), 0, 0))}
    for i, n in enumerate(WHEELS):
        pose[f"wheel_{n}"] = ((0, 0, 0.010 * max(0, math.sin(2 * a + 1.7 * i))), (-360 * 3 * t, 0, 0))
    return pose


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 8)
    return {"body": ((0, -0.012 * kick, 0), (1.8 * kick, 0, 0)), "gun": ((0, -0.05 * kick, 0), (2 * kick, 0, 0))}


# Three turns of a wheel of 1.665 m in 25 frames: 6.0 metres per second, the speed of the buggy.
CLIPS = {"idle": (2.0, idle), "move": (25 / 30, move), "fire": (0.35, fire)}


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
    from paint_lib import line, metal, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)

    def joint(sel, d, width, by):
        """Dark joint at d = 0, metres."""
        m.darken(t, sel, by * step(width, 0.4 * width, np.abs(d)))
        t.h[sel] -= 0.003 * step(width, 0.4 * width, np.abs(d))

    # Body near black, the flanks over the rear wheels and the nose lighter, struts and gun of bare steel: dark, middle and light as in the sprite.
    calm = away_from(p, p[t["glass"]])  # no wear beside the glass: there it looks like scraps
    skin(t, t["hull"], "machinery", -6, 1, wear=calm[t["hull"]], black=True)
    nose = t["hull"] & (y > 0.60) & (n[:, 2] > 0.3)
    skin(t, nose, "nod_main", 0, 2, wear=calm[nose])
    skin(t, t["flank"], "nod_main", -6, 3, wear=1.0, rust=0.30)
    skin(t, t["dark"], "machinery", -10, 4, wear=0.5, black=True)
    skin(t, t["drum"], "machinery", -8, 5, wear=0.6)
    skin(t, t["steel"], "steel_dark", 8, 6, wear=0.6, rust=0.25)
    skin(t, t["cheek"], "steel_dark", 1, 7, wear=0.9)
    skin(t, t["gun"], "machinery", 2, 8, wear=1.0)
    s = t["hull"] & (n[:, 2] > 0.4) & (ax < 0.17) & (y > 0.58)
    joint(s, y[s] - 0.625, 0.012, 20)
    s = t["flank"]
    joint(s, y[s] + 0.735, 0.011, 18)
    s = t["gun"]
    joint(s, (y[s] + 0.560 + 0.0275) % 0.055 - 0.0275, 0.008, 16)
    s = t["mesh"]
    t.col[s], t.rough[s], t.metal[s] = rgb(104, 104, 106), 0.55, 0.3
    m.finish(t, t["hull flank dark drum steel cheek gun"], 0.35)
    s = t["steel cheek"]
    t.metal[s] = 0.3  # full metal mirrors the dark ground

    # Grilles: rear, and the intakes in front of the rear wheels.
    s = t["mesh"]
    rear = y[s] < -0.9
    holes = np.where(rear, line(z[s], 0.030, 0.016), np.maximum(line(x[s] + z[s], 0.026, 0.012), line(x[s] - z[s], 0.026, 0.012)))
    nod.nod_black(t, s, np.where(rear, holes, 1 - holes))

    # Canopy: black glass in a frame of the owner's colour, with a soft light where it faces the sky.
    s = t["glass"]
    u, v, w = x[s], y[s], z[s]
    glass = mix(rgb(9, 10, 12), rgb(34, 40, 46), step(0.42, 0.70, w)) * (0.85 + 0.3 * noise(p[s], 14, 2, 51))[:, None]
    sheen = step(0.10, 0.02, np.abs(v - 0.02 + 0.55 * u)) + 0.6 * step(0.035, 0.010, np.abs(v - 0.17 + 0.55 * u))
    glass = mix(glass, rgb(96, 104, 112), 0.42 * np.clip(sheen, 0, 1) * (n[s, 2] > 0.5) * step(-0.15, -0.05, v))
    t.col[s], t.rough[s], t.metal[s] = glass, 0.16, 0.0
    lower = np.interp(v, (-0.17, 0.16, 0.60), (0.455, 0.445, 0.405))
    upper = np.interp(v, (-0.30, -0.15, 0.16, 0.60), (0.655, 0.672, 0.600, 0.418))
    side = np.abs(n[s, 0]) > 0.55
    inside = np.where(side, np.maximum(0.029 - np.abs(w - lower), 0.029 - (upper - w)), 0.029 - (np.interp(v, (-0.30, 0.16, 0.60), (0.135, 0.130, 0.150)) - np.abs(u)))
    inside = np.maximum(inside, np.where(side, -1, 0.038 - np.abs(v - 0.585)))  # metres from the border of the frame
    frame = (inside > 0).astype(np.float32)
    hoop = np.maximum.reduce([line(v - c, 9, 0.028) for c in (-0.15, 0.16)] + [step(0.030, 0.018, np.abs(v + 0.28))]) * (1 - frame) * (w > lower)
    t.col[s], t.rough[s] = mix(t.col[s], rgb(26, 26, 28), hoop), mix(t.rough[s], 0.6, hoop)
    t.h[s] += 0.003 * hoop
    index = np.flatnonzero(s)
    paintwork, below = np.zeros((2, len(p)), bool)
    paintwork[index[frame > 0.5]] = True
    below[index[side & (w < lower - 0.029)]] = True
    enamel(t, paintwork, 12, 1, chips=0.0)
    # Its border is black for more than a texel, and the mask reaches over this border to the glass: pale paint that a blurred or compressed
    # mask only half covers shows as a grey line in the game.
    t.col[index] *= np.where(frame > 0.5, step(0.008, 0.015, inside), 1.0)[:, None]
    t.ao[index] = np.where(frame > 0.5, np.minimum(t.ao[index], 0.2 + 0.8 * step(0.006, 0.014, inside)), t.ao[index])
    skin(t, below, "machinery", -4, 9, wear=0.0, black=True)

    # The owner's colour: even and saturated, chips on the edges.
    enamel(t, t["team"], 9, 2, chips=0.6, cuts=0.4)
    s = t["team"] & (ax < 0.13) & (n[:, 1] < -0.7) & (y < -0.80)
    nod.nod_slot(t, s, ((x[s] / 0.045 + 0.5) % 1 - 0.5) * 0.045, np.minimum(z[s] - 0.638, 0.694 - z[s]), 0.012, 0.006)
    # Bumper: a black slot across it, as in the voxel model.
    s = t["team"] & (y > 0.92) & (n[:, 1] > 0.6)
    nod.nod_black(t, s, step(0.014, 0.010, np.abs(z[s] - 0.255)) * step(0.165, 0.160, ax[s]))
    # Dust from the wheels on the wedge.
    s = t["team"] & (np.abs(y) < 0.40)
    dust = 0.30 * step(0.25, 0.15, z[s] + 0.10 * (noise(p[s], 11, 4, 42) - 0.5)) * step(0.40, 0.60, noise(p[s], 7, 3, 43) + 0.1)
    t.col[s] = mix(t.col[s], rgb(84, 74, 58), dust)

    # The sign on the flank behind the seat.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.6) & (z > 0.32) & (y < 0.0) & (y > -0.40)
    sign(t, s, np.sign(x[s]) * (y[s] + 0.215), z[s] - 0.450, 0.205, worn=0.35, tone=215)

    # Lamps: a bright core in dark glass.
    s = t["lamp"]
    d = np.maximum(np.abs(ax[s] - 0.118) - 0.035, np.abs(z[s] - 0.391) - 0.021)
    core = step(-0.002, -0.009, d) * (n[s, 1] > 0.5)
    t.col[s] = mix(np.broadcast_to(rgb(30, 31, 36), (len(d), 3)), rgb(255, 248, 230), core)
    t.glow[s], t.rough[s] = rgb(255, 240, 206) * core[:, None], 0.25
    s = t["tail"]
    core = step(0.0, 0.006, np.minimum(np.minimum(ax[s] - 0.251, 0.321 - ax[s]), np.minimum(z[s] - 0.341, 0.369 - z[s]))) * (n[s, 1] < -0.5)
    t.col[s], t.glow[s], t.rough[s] = mix(np.broadcast_to(rgb(30, 14, 13), (len(core), 3)), rgb(150, 20, 13), core), rgb(170, 18, 10) * core[:, None], 0.3

    # Wheels: coordinates around the axle. Brown treads, as before.
    s = t["tyre rim"]
    t.ao[s] = np.maximum(t.ao[s], 0.8)  # they turn, so no side of them stays in the shade
    q = np.stack([np.abs(x[s]) - WHEEL_X, y[s] - np.sign(y[s]) * AXLE_Y, z[s] - WHEEL_R], 1)
    a, r = np.degrees(np.arctan2(q[:, 2], q[:, 1])), np.hypot(q[:, 1], q[:, 2])
    tyre = t["tyre"][s]
    rubber = mix(rgb(36, 34, 33), rgb(62, 57, 52), noise(p[s], 16, 4, 52))
    groove = line(a + np.sign(q[:, 0]) * 9 + 60 * np.abs(q[:, 0]), 18, 5.0) * step(0.222, 0.232, r)
    groove = np.maximum(groove, line(q[:, 0], 9, 0.012) * step(0.24, 0.25, r))
    ring = line(r - 0.195, 9, 0.008)
    rubber *= (1 - 0.75 * np.maximum(groove, 0.5 * ring))[:, None]
    mud = step(0.45, 0.70, noise(p[s], 8, 4, 53)) * step(0.17, 0.25, r)
    rubber = mix(rubber, rgb(104, 80, 54), 0.55 * mud * (1 - 0.6 * groove))
    metal(t, t["rim"], rgb(140, 140, 142), 0.9, 0.5, 0.3)
    hole = np.hypot(r - 0.090, ((a + 22.5) % 45 - 22.5) * np.radians(1) * 0.090) < 0.018
    steel = t.col[s] * (1 - 0.88 * hole - 0.5 * line(r - 0.125, 9, 0.010))[:, None]
    t.col[s] = np.where(tyre[:, None], rubber, steel)
    t.rough[s] = np.where(tyre, 0.92, t.rough[s])
    t.h[s] -= np.where(tyre, 0.008 * groove, 0.006 * hole)
    # Dust from below.
    s = t["hull flank steel drum"]
    dust = step(0.34, 0.10, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(92, 76, 54), 0.32 * dust)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), 0.5 * dust)
