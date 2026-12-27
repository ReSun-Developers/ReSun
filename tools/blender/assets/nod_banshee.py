"""Nod Banshee, 1.75 m long and 2.06 m wide. Front is +Y.

There is no Westwood render of it: shapes after the sidebar icon (a crescent whose two broad vanes sweep forwards, a pale
collar around a black cockpit) with the overlapping shells and glowing gills of Westwood's Scrin ship; size, plan and team
areas after the original voxel model (SCRIN, 0.059 m per voxel). It stands on three talons."""
import math

NAME = "nod_banshee"
FOLDER, ART = "aircraft/nod", "aircraft/nod_banshee_art.tres"
SIZE = 1024
SHARP = 50
PARTS = ["hull", "shell", "team", "skin", "bone", "steel", "dark", "glass", "plasma", "jet", "red", "green", "white", "lamp"]
BEVEL = 0.006
LIFT = 0.075

# Right wing from the tail to the tip: inner edge x, y, outer edge x, y, height of the inner edge, crest, rim.
WING = [
    (0.300, -0.800, 0.470, -0.850, 0.250, 0.265, 0.170),
    (0.330, -0.560, 0.745, -0.630, 0.280, 0.310, 0.150),
    (0.350, -0.300, 0.930, -0.340, 0.300, 0.330, 0.140),
    (0.360, -0.050, 1.015, -0.030, 0.310, 0.335, 0.125),
    (0.365, 0.200, 1.030, 0.260, 0.295, 0.315, 0.110),
    (0.390, 0.420, 0.985, 0.520, 0.245, 0.270, 0.095),
    (0.450, 0.620, 0.870, 0.735, 0.185, 0.210, 0.080),
    (0.535, 0.790, 0.715, 0.875, 0.125, 0.140, 0.065),
    (0.585, 0.905, 0.615, 0.925, 0.085, 0.088, 0.060)]
LAST = len(WING) - 1


def station(s):
    """Smooth values between the rows of WING."""
    i = min(int(s), LAST - 1)
    t = s - i
    rows = [WING[max(0, min(LAST, k))] for k in range(i - 1, i + 3)]
    return [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3) for a, b, c, d in zip(*rows)]


def surf(s, u, up=0.0):
    """Point on the upper side of the right wing; u runs from the inner edge (0) to the rim (1)."""
    xi, yi, xo, yo, zi, crest, rim = station(s)
    z = (1 - u) ** 2 * zi + 2 * u * (1 - u) * (2 * crest - 0.5 * zi - 0.5 * rim) * 0.98 + u * u * rim
    bow = 0.030 * math.sin(math.pi * u)
    return (xi + (xo - xi) * u, yi + (yo - yi) * u + bow, z + up)


def grid(b, rows, part, sides=None, close=()):
    """Skin over rows of points; every row runs from left to right as seen with the rows growing upwards."""
    vs = [[b.bm.verts.new(p) for p in row] for row in rows]
    n = len(vs[0])
    for lo, hi in zip(vs, vs[1:]):
        for i in range(n - 1):
            b.face((lo[i], lo[i + 1], hi[i + 1], hi[i]), part)
    rim = vs[0] + [r[-1] for r in vs[1:]] + vs[-1][-2::-1] + [r[0] for r in vs[-2:0:-1]]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        b._seam(p, q)
    return rim


def shell(b, s0, s1, edge, part, up=0.022, ns=4, nu=4, side=None, lap=0.018):
    """Plate on the wing between the stations s0 and s1, `up` above it, with walls down to it.
    edge(t) gives its borders (u0, u1) for t from 0 (s0) to 1 (s1); s0 and s1 may depend on u."""
    f0 = s0 if callable(s0) else lambda u: s0
    f1 = s1 if callable(s1) else lambda u: s1
    rows, low = [], []
    for i in range(ns + 1):
        t = i / ns
        u0, u1 = edge(t)
        us = [u0 + (u1 - u0) * k / nu for k in range(nu + 1)]
        ss = [f0(u) + (f1(u) - f0(u)) * t for u in us]
        # Thickest at the middle, bent down along the borders.
        rows.append([surf(s, u, up * (0.62 if k in (0, nu) or i in (0, ns) else 1.0)) for k, (s, u) in enumerate(zip(ss, us))])
        low.append([surf(s, u, -lap) for s, u in zip(ss, us)])
    rim = grid(b, rows, part)
    foot = low[0] + [r[-1] for r in low[1:]] + low[-1][-2::-1] + [r[0] for r in low[-2:0:-1]]
    foot = [b.bm.verts.new(p) for p in foot]
    n = len(rim)
    for i in range(n):
        j = (i + 1) % n
        b.face((foot[i], foot[j], rim[j], rim[i]), side or part)
    b._seam(foot[0], rim[0])


def half_ring(y, half):
    """Mirrored outline for a loft towards +Y; half: (x, z) on the right side from the bottom up."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y, z) for x, z in pts]


def round_y(y, cx, cz, hx, hz, n=10, power=2.6):
    """Rounded outline for a loft towards +Y."""
    out = []
    for i in range(n):
        a = math.tau * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        out.append((cx - hx * math.copysign(abs(c) ** (2 / power), c), y, cz + hz * math.copysign(abs(s) ** (2 / power), s)))
    return out


def claw(b, points, radii, part, segs=6):
    """Curved horn through the points, ending in a tip."""
    b.tube(points, radii, segs, part, cap=True)


def bead(b, at, r, part, out=(0, 0, 1), segs=6):
    from mathutils import Vector

    turn = Vector((0, 0, 1)).rotation_difference(Vector(out)).to_euler()
    with b.at(loc=at, rot=[math.degrees(a) for a in turn]):
        b.lathe((0, 0, 0), [(r * 1.4, -r, "dark"), (r * 1.25, r * 0.25, "dark"), (r, r * 0.25, part), (r * 0.7, r * 0.95, part), (0, r * 1.15, part)], segs)


def wing(b):
    rows = []
    for i in range(LAST + 1):
        xi, yi, xo, yo, zi, crest, rim = WING[i]
        k = 0.35 if i == LAST else 1
        top = [surf(i, u) for u in (0, 0.25, 0.5, 0.78, 1)]
        rows.append(top + [(xo - 0.07 * k * (xo - xi), yo, rim - 0.050 * k), (xi + 0.3 * (xo - xi), yi + 0.3 * (yo - yi), max(0.030, rim - 0.075 * k)), (xi, yi, max(0.030, rim - 0.060 * k))])
    b.loft(rows, "skin")
    # Vane in the owner's colour: its back edge is swept, its inner edge leaves the dark leading blade free.
    # It is made of two scales, the front one over the rear one.
    shell(b, lambda u: 3.05 + 0.55 * u, lambda u: 5.40, lambda t: (0.02 + 0.12 * t, 0.97), "team", up=0.024, ns=4, nu=4)
    shell(b, lambda u: 4.75 + 1.10 * abs(u - 0.45), 7.75, lambda t: (0.10 + 0.24 * t ** 1.5, 0.98), "team", up=0.046, ns=4, nu=4, side="steel")
    # Blade along the inner edge of the horn.
    shell(b, 4.15, 7.95, lambda t: (0.01, 0.05 + 0.28 * t ** 1.5), "steel", up=0.038, ns=5, nu=1)
    # Two dark shells behind it, one over the other.
    shell(b, lambda u: 1.75 + 0.10 * u, lambda u: 2.80 + 0.42 * u, lambda t: (0.10, 0.80 - 0.05 * t), "shell", up=0.030, ns=3, nu=4)
    shell(b, lambda u: 0.15, lambda u: 1.62 + 0.24 * u, lambda t: (0.10, 0.97), "shell", up=0.022, ns=3, nu=4)
    # Ribs across the glowing gill at the rim.
    for i in range(6):
        t = 1.98 + 0.29 * i
        b.beam(surf(t, 0.74, 0.008), surf(t + 0.10, 0.965, 0.006), 0.026, 0.040, "bone")


def nacelle(b):
    """Engine on the right of the spine: a rounded pod in two sleeves, a scoop in front, a glowing nozzle."""
    x, z = 0.262, 0.305
    b.loft([round_y(-0.800, x, z - 0.030, 0.150, 0.098), round_y(-0.640, x, z - 0.015, 0.178, 0.118), round_y(-0.350, x, z, 0.172, 0.118),
            round_y(-0.330, x, z, 0.156, 0.102)], "shell", cap=False, floor=False)
    b.loft([round_y(-0.440, x, z + 0.005, 0.156, 0.102), round_y(-0.180, x, z + 0.008, 0.160, 0.106), round_y(0.000, x - 0.010, z + 0.002, 0.132, 0.080),
            round_y(0.004, x - 0.010, z + 0.002, 0.108, 0.058), round_y(-0.080, x - 0.010, z + 0.002, 0.100, 0.050)], ["hull", "hull", "steel", "dark"], top="plasma", floor=False)
    b.loft([round_y(-0.756, x, z - 0.030, 0.090, 0.048), round_y(-0.760, x, z - 0.030, 0.096, 0.054), round_y(-0.862, x, z - 0.036, 0.112, 0.066), round_y(-0.866, x, z - 0.036, 0.130, 0.084), round_y(-0.795, x, z - 0.030, 0.150, 0.100)][::1],
           ["jet", "dark", "steel", "steel"], floor=True, cap=False)


def shape(b, variant):
    b.bone = "hull"
    with b.at(loc=(0, 0, LIFT)):
        body(b)
    for s, colour, name in ((-1, "red", "wing_l"), (1, "green", "wing_r")):
        b.bone = name
        with b.at(loc=(0, 0, LIFT), mirror=s < 0):
            wing(b)
            bead(b, (1.022, 0.16, 0.105), 0.016, colour, (1, 0, 0.3))


def body(b):
    # Belly and core.
    b.loft([half_ring(-0.700, [(0.20, 0.090), (0.330, 0.150), (0.330, 0.270), (0.18, 0.330)]), half_ring(-0.450, [(0.25, 0.035), (0.400, 0.110), (0.385, 0.290), (0.20, 0.370)]),
            half_ring(-0.050, [(0.26, 0.020), (0.420, 0.100), (0.400, 0.300), (0.21, 0.390)]), half_ring(0.090, [(0.25, 0.025), (0.420, 0.095), (0.395, 0.280), (0.21, 0.370)]),
            half_ring(0.160, [(0.25, 0.028), (0.415, 0.095), (0.390, 0.235), (0.21, 0.240)]), half_ring(0.470, [(0.23, 0.045), (0.380, 0.090), (0.340, 0.180), (0.19, 0.190)]), half_ring(0.585, [(0.17, 0.075), (0.265, 0.100), (0.240, 0.160), (0.14, 0.185)])], "hull")
    # Spine: four bony plates, one over the other, growing towards the cockpit.
    for i, (y0, y1, w, z0, z1) in enumerate(((-0.690, -0.470, 0.090, 0.330, 0.392), (-0.530, -0.300, 0.112, 0.372, 0.430), (-0.360, -0.110, 0.130, 0.402, 0.458), (-0.170, 0.110, 0.146, 0.424, 0.476))):
        b.loft([half_ring(y0, [(w * 0.75, z0 - 0.05), (w * 0.80, z0 - 0.006), (w * 0.40, z0 + 0.004)]), half_ring(y0 + 0.03, [(w * 0.9, z0 - 0.06), (w * 0.95, z0 + 0.010), (w * 0.45, z0 + 0.028)]),
                half_ring(y1 - 0.02, [(w, z1 - 0.12), (w, z1 - 0.022), (w * 0.50, z1)]), half_ring(y1 + 0.02, [(w * 0.9, z1 - 0.13), (w * 0.9, z1 - 0.065), (w * 0.45, z1 - 0.045)])], "bone")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            nacelle(b)
            # Plate in the owner's colour from the spine to the wing, and one behind the spine.
            b.loft([[(0.150, -0.040, 0.330), (0.150, -0.040, 0.420), (0.300, -0.010, 0.395), (0.425, 0.010, 0.345), (0.425, 0.010, 0.28)][::1],
                    [(0.170, 0.120, 0.300), (0.170, 0.120, 0.395), (0.300, 0.115, 0.372), (0.420, 0.105, 0.325), (0.420, 0.105, 0.26)][::1]], "team")
            # Mandibles beside the snout, each with a plasma gun in its root.
            claw(b, [(0.300, 0.380, 0.150), (0.330, 0.540, 0.130), (0.322, 0.660, 0.105), (0.285, 0.760, 0.085)], [0.060, 0.050, 0.032, 0.006], "steel")
            with b.at(loc=(0.128, 0.520, 0.130), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(0.052, 0, "steel"), (0.056, 0.095, "steel"), (0.046, 0.112, "steel"), (0.034, 0.112, "dark"), (0.030, 0.085, "plasma"), (0, 0.085, "plasma")], 10)
            bead(b, (0.205, 0.560, 0.175), 0.020, "lamp", (0.15, 1, 0.05))
            claw(b, [(0.300, 0.080, 0.06), (0.360, 0.110, 0.020), (0.375, 0.150, -0.035), (0.365, 0.195, -LIFT + 0.004)], [0.036, 0.034, 0.022, 0.004], "dark", 5)
    claw(b, [(0, -0.420, 0.06), (0, -0.500, 0.020), (0, -0.545, -0.035), (0, -0.530, -LIFT + 0.004)], [0.040, 0.036, 0.022, 0.004], "dark", 5)
    collar(b)
    bead(b, (0, -0.712, 0.335), 0.018, "white", (0, -1, 0.3))


def collar(b):
    """Pale ring around the cockpit, high at the back and drawn out into a lip in front, and the black eye in it."""
    n = 20
    rows = []
    for i in range(n):
        a = math.tau * i / n
        c, s = math.cos(a), math.sin(a)
        front = max(0.0, s)
        base = 0.392 - 0.150 * (0.5 + 0.5 * s) ** 1.2  # height of the crest
        thick = 0.055 + 0.040 * front ** 2
        out = []
        for grow, dz in ((-0.020, -0.185), (0.030, -0.110), (0.022, -0.030), (0.0, 0.0), (-thick * 0.55, -0.006), (-thick * 0.85, -0.030), (-thick - 0.012, -0.075)):
            rx, ry = 0.268 + grow, 0.232 + grow + 0.05 * front
            out.append((rx * c, 0.300 + ry * s, base + dz))
        rows.append(out)
    vs = [[b.bm.verts.new(p) for p in r] for r in rows]
    for i in range(n):
        j = (i + 1) % n
        for k in range(6):
            b.face((vs[i][k], vs[j][k], vs[j][k + 1], vs[i][k + 1]), "bone" if k < 4 else "dark")
        b._seam(vs[i][0], vs[j][0])
        b._seam(vs[i][6], vs[j][6])
    b._seam(vs[15][0], vs[15][1])
    # Eye.
    m = 14
    rings = []
    for q, h in ((1.04, -0.024), (0.86, 0.034), (0.46, 0.066)):
        ring = []
        for i in range(m):
            a = math.tau * i / m
            c, s = math.cos(a), math.sin(a)
            ring.append((0.215 * q * c, 0.300 + 0.190 * q * s, 0.330 - 0.090 * (0.5 + 0.5 * s * q) - 0.030 + h))
        rings.append(ring)
    b.loft(rings, "glass", floor=False)


JOINTS = {"hull": (None, (0, 0, 0.30)), "wing_l": ("hull", (-0.36, 0, 0.30)), "wing_r": ("hull", (0.36, 0, 0.30))}


def flap(up):
    return {"wing_l": ((0, 0, 0), (0, up, 0)), "wing_r": ((0, 0, 0), (0, -up, 0))}


def idle(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.010 * (1 - math.cos(a))), (0.5 * math.sin(a), 0, 0)), **flap(1.2 * (1 - math.cos(a)))}


def move(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.012 * math.sin(a)), (-3.5 + 0.6 * math.sin(a + 1), 1.6 * math.sin(a), 0)), **flap(3.0 + 2.0 * math.sin(a + 0.8))}


def fire(t):
    kick = min(1, t * 7) * (1 - t) ** 2
    return {"hull": ((0, -0.050 * kick, 0.008 * kick), (3.0 * kick, 0, 0)), **flap(5.0 * kick)}


CLIPS = {"idle": (3.0, idle), "move": (2.0, move), "fire": (0.6, fire)}


def paint(t, variant):
    import numpy as np
    from nod_tick_tank import sign
    from paint_lib import armour, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    ax, z0 = np.abs(x), z - LIFT

    def darken(sel, mask, amount=0.65, depth=0.003):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    # Grown rather than built: overlapping plates like the shell of a beetle, in wide bows behind one another; the edge of
    # each throws a soft shadow on the next.
    around = np.hypot(ax, 0.9 * (y - 1.05)) + 0.030 * (noise(p, 3, 2, 90) - 0.5)
    share = (around / 0.135) % 1
    fold = step(0.22, 0.0, share) * step(0.0, 0.03, share)

    def grown(sel, colour, sheen, amount=0.45, depth=0.0035):
        armour(t, sel, colour, 0.55, 0.25)
        t.col[sel] = mix(t.col[sel], sheen, 0.45 * step(0.45, 0.75, noise(p[sel], 3.2, 3, 96)))
        t.col[sel] *= (1 - amount * fold[sel])[:, None]
        t.h[sel] -= depth * fold[sel]
        t.rough[sel] = 0.42 + 0.25 * fold[sel]
        t.metal[sel] = np.maximum(t.metal[sel], 0.25)

    grown(t["shell"], rgb(62, 62, 70), rgb(58, 74, 72))
    grown(t["hull"], rgb(80, 80, 87), rgb(74, 82, 84), 0.30, 0.0025)
    grown(t["skin"], rgb(44, 42, 44), rgb(50, 58, 52), 0.35)
    team_paint(t, t["team"], 0.84, 0.72)
    s = t["team"]
    t.col[s] *= (1 - 0.05 * fold[s])[:, None]
    t.h[s] -= 0.0008 * fold[s]
    metal(t, t["bone"], rgb(168, 168, 172), 0.7, 0.40, 0.55)
    metal(t, t["steel"], rgb(112, 112, 120), 1.0, 0.42, 0.65)
    metal(t, t["dark"], rgb(32, 32, 36), 0.6, 0.55, 0.4)
    # Sign on both vanes.
    s = t["team"] & (n[:, 2] > 0.3) & (y > 0.02) & (ax > 0.5)
    sign(t, s, x[s] - 0.765 * np.sign(x[s]), y[s] - 0.270, 0.300)
    # Gills: plasma between the ribs, brightest in the middle.
    s = t["skin"] & (n[:, 2] > 0.2) & (y > -0.42) & (y < 0.09) & (ax > 0.72)
    k = step(-0.40, -0.30, y[s]) * step(0.09, 0.02, y[s]) * (0.35 + 0.65 * step(0.35, 0.70, noise(p[s], 11, 3, 98))) * step(1.03, 0.90, ax[s])
    t.col[s] = mix(t.col[s], rgb(150, 226, 110), k)
    t.glow[s] = rgb(84, 210, 62) * k[:, None]
    # Eye: black with a thin cold reflection along its upper edge.
    s = t["glass"]
    r = np.hypot(x[s] / 0.215, (y[s] - 0.300) / 0.190)
    a = np.degrees(np.arctan2(y[s] - 0.300, x[s]))
    c = mix(rgb(8, 10, 13), rgb(34, 46, 50), step(0.95, 0.35, r))
    shine = step(0.10, 0.03, np.abs(r - 0.76)) * step(62, 40, np.abs(a - 120))
    t.col[s], t.rough[s], t.metal[s] = mix(c, rgb(150, 176, 180), 0.65 * shine), 0.07, 0.0
    # Collar: bright lip in front, slots at the back.
    s = t["bone"] & (y > 0.05) & (np.hypot(x / 0.29, (y - 0.30) / 0.27) < 1.25) & (ax < 0.33)
    t.col[s] = mix(t.col[s], rgb(214, 214, 216), 0.55 * step(0.42, 0.58, y[s]))
    # Spine: a groove along the middle and glowing slits beside it.
    s = t["bone"] & (y < 0.115) & (ax < 0.16) & (n[:, 2] > 0.6)
    darken(s, step(0.010, 0.005, ax[s]), 0.55)
    # Sleeves of the engines: ring grooves; soot at the end.
    s = t["shell"] & (ax < 0.45) & (y < -0.33) & (z0 > 0.25) & (np.abs(n[:, 1]) < 0.6)
    s &= np.hypot((ax - 0.262) / 0.19, (z0 - 0.300) / 0.135) < 1.10
    for v in (-0.44, -0.62):
        darken(s, step(0.008, 0.004, np.abs(y[s] - v)), 0.7)
    s = t["shell hull steel"] & (y < -0.60)
    t.col[s] = mix(t.col[s], rgb(26, 24, 24), 0.6 * step(-0.70, -0.86, y[s]))
    signals(t, {"plasma": ((180, 255, 150), (110, 236, 84)), "jet": ((190, 255, 160), (110, 236, 84))})


def signals(t, more=()):
    """Lamps: red left, green right, white behind, warm headlights; more: {part: (colour, light)}."""
    from paint_lib import rgb

    table = {"lamp": ((255, 252, 236), (255, 246, 214)), "red": ((210, 30, 20), (255, 40, 24)), "green": ((30, 190, 70), (40, 255, 90)), "white": ((250, 250, 250), (255, 255, 255)), **dict(more)}
    for name, (colour, glow) in table.items():
        if name in t.ids:
            s = t[name]
            t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(*colour), rgb(*glow), 0.25, 0.0
