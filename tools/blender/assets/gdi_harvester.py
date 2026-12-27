"""Harvester of both sides, 2.9 m long. Front is +Y.

Size, wheels, ribs, recess and team areas after the original voxel model (HARV, 0.059 m per voxel); shapes after the
Rewire painting that works out the original: low cab with a dark face, spiked fork, tank in a frame with collars.
The docked harvester (gdi_harvester_docked.py) uses the same parts without the container."""
import math

NAME = "gdi_harvester"
FOLDER = "vehicles/gdi"
ART = ("vehicles/harvester_art.tres", "vehicles/nod_harvester_art.tres")
SIZE = 1024
GRADE = (5, 0.85, 1.06, "tyre rust")  # see paint_lib.grade
PARTS = ["team", "face", "glass", "steel", "dark", "tank", "frame", "rust", "fork", "belt", "roller", "tyre", "rim", "lamp", "tail", "ochre"]

WHEEL_R, WHEEL_W, WHEEL_X = 0.182, 0.092, 0.425
AXLES = {"a": 0.56, "b": 0.175, "c": -0.335, "d": -0.72, "e": -1.105}
SEGS = 14
HINGE, ROLLER = (0, 0.86, 0.34), (0, 1.045, 0.165)


def ring(y, half, lean=0.0, mid=0.65):
    """Mirrored outline for a loft towards +Y. half: (x, z) on the right side from the bottom up.
    lean moves the lower points forward, the upper ones back."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y + (mid - z) * lean, z) for x, z in pts]


def wheel(b):
    """Around the Z axis, outside up; every other corner of the tread stands out."""
    r, w = WHEEL_R, WHEEL_W
    first = len(b.bm.verts)
    b.lathe((0, 0, 0), [(0, -w * 0.8, "tyre"), (r, -w, "tyre"), (r, w * 0.74, "tyre"), (r * 0.88, w, "tyre"),
                        (r * 0.74, w * 0.78, "rim"), (0, w * 0.98, "rim")], SEGS)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(math.hypot(v.co.x, v.co.y) - r) < 1e-4:
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / SEGS)) % SEGS
            grow = 1.02 if (i % 2 == 0) == (v.co.z > 0) else 0.985
            v.co.x, v.co.y = v.co.x * grow, v.co.y * grow


def cab(b):
    from asset_lib import rect

    nose = [(0.315, 0.485), (0.392, 0.535), (0.388, 0.735), (0.315, 0.805)]
    lip = [(0.285, 0.525), (0.345, 0.565), (0.342, 0.712), (0.285, 0.762)]
    b.loft([ring(0.02, [(0.32, 0.36), (0.40, 0.43), (0.40, 0.80), (0.29, 0.955)]), ring(0.06, [(0.34, 0.345), (0.43, 0.42), (0.43, 0.82), (0.31, 0.985)]),
            ring(0.50, [(0.34, 0.345), (0.43, 0.42), (0.43, 0.815), (0.31, 0.980)]), ring(0.80, [(0.33, 0.40), (0.425, 0.47), (0.42, 0.785), (0.31, 0.915)]),
            ring(1.00, nose, 0.35), ring(1.005, lip, 0.35), ring(0.945, lip, 0.35)], ["face"] + ["team"] * 3 + ["face", "dark"], top="glass")
    # Raised steel hatch on the roof, its front follows the slope.
    b.prism([(-0.225, 0.30, 0.970), (0.225, 0.30, 0.970), (0.205, 0.78, 0.905), (-0.205, 0.78, 0.905)],
            [(-0.190, 0.335, 1.020), (0.190, 0.335, 1.020), (0.170, 0.735, 0.965), (-0.170, 0.735, 0.965)], "steel")
    # Visor over the face.
    b.prism([(-0.31, 0.80, 0.840), (0.31, 0.80, 0.840), (0.330, 1.000, 0.785), (-0.330, 1.000, 0.785)],
            [(-0.29, 0.81, 0.940), (0.29, 0.81, 0.940), (0.315, 1.035, 0.842), (-0.315, 1.035, 0.842)], "team", floor=True)
    # Jaw with the headlights.
    b.loft([ring(0.62, [(0.27, 0.22), (0.31, 0.27), (0.31, 0.44)]), ring(0.96, [(0.25, 0.34), (0.31, 0.39), (0.31, 0.50)]),
            ring(1.055, [(0.24, 0.42), (0.29, 0.44), (0.29, 0.505)])], "face", floor=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.loft([rect_front(0.335, 0.93, 0.475, 0.060, 0.045), rect_front(0.335, 1.035, 0.475, 0.056, 0.041)], "steel", top="lamp")
            # Air intake box on the shoulder, engine louvres behind the door, step under it.
            b.box((0.345, 0.150, 0.905), (0.105, 0.17, 0.10), "steel", taper=0.018)
            b.box((0.445, 0.155, 0.600), (0.050, 0.150, 0.230), "face", taper=0.0, floor=True)
            b.box((0.400, 0.370, 0.335), (0.120, 0.200, 0.035), "steel", floor=True)
            # Door, a plate of its own.
            b.prism([(0.42, 0.300, 0.455), (0.442, 0.310, 0.465), (0.442, 0.580, 0.465), (0.42, 0.590, 0.455)],
                    [(0.42, 0.300, 0.800), (0.442, 0.310, 0.785), (0.442, 0.580, 0.785), (0.42, 0.590, 0.800)], "team", floor=True)
            # Exhaust behind the cab.
            b.tube([(0.315, -0.035, 0.80), (0.315, -0.035, 1.090), (0.315, -0.075, 1.165)], 0.032, 6, "rust", cap=True)
    # Warning lamp and antenna.
    b.lathe((-0.265, 0.62, 0.940), [(0.030, 0, "dark"), (0.030, 0.030, "ochre"), (0.018, 0.062, "ochre"), (0, 0.062, "ochre")], 6)
    b.tube([(0.262, 0.255, 0.98), (0.262, 0.255, 1.06), (0.262, 0.235, 1.62)], [0.016, 0.008, 0.005], 4, "dark", cap=True)
    # Conveyor pipe from the cab into the tank.
    b.tube([(0, 0.29, 0.90), (0, 0.20, 0.985), (0, 0.02, 1.005), (0, -0.10, 0.975)], [0.110, 0.115, 0.115, 0.115], 10, "rust", cap=True)
    for y, h in ((0.185, 0.988), (-0.055, 0.988)):
        b.tube([(0, y, h), (0, y + 0.05, h)], 0.140, 10, "steel", cap=True)
    b.box((0, 0.10, 1.115), (0.12, 0.11, 0.05), "dark", taper=0.015)


def rect_front(x, y, z, hx, hz):
    from asset_lib import rect_y

    return rect_y(x, y, z, hx, hz, 0.014)


def chassis(b):
    b.loft([ring(-1.36, [(0.24, 0.20), (0.24, 0.375)]), ring(0.72, [(0.24, 0.20), (0.24, 0.375)])], "dark")
    b.box((0, -0.05, 0.665), (0.50, 0.22, 0.60), "dark")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Tool box between the wheels.
            b.loft([ring_box(-0.185, 0.20, 0.445, 0.165, 0.345), ring_box(-0.165, 0.20, 0.475, 0.150, 0.360), ring_box(0.005, 0.20, 0.475, 0.150, 0.360),
                    ring_box(0.025, 0.20, 0.445, 0.165, 0.345)], "ochre")
            b.beam((0.20, -1.34, 0.225), (0.20, -1.44, 0.225), 0.08, 0.05, "dark")


def ring_box(y, x0, x1, z0, z1):
    return [(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)]


def container(b):
    # The tank itself lies behind the frame.
    b.loft([ring(-1.30, [(0.30, 0.40), (0.345, 0.45), (0.345, 0.86), (0.25, 0.965)]), ring(-0.20, [(0.30, 0.40), (0.345, 0.45), (0.345, 0.86), (0.25, 0.965)])],
           "tank", floor=False, cap=False)
    full = [(0.36, 0.365), (0.465, 0.44), (0.465, 0.835), (0.315, 0.995)]
    slim = [(0.33, 0.395), (0.430, 0.46), (0.430, 0.815), (0.295, 0.960)]
    b.loft([ring(-0.275, slim), ring(-0.255, full), ring(-0.100, full), ring(-0.065, slim)], "frame")
    b.loft([ring(-1.425, slim), ring(-1.390, full), ring(-1.200, full), ring(-1.180, slim)], "frame")
    # Four ribs over the top.
    for y, hw in ((-0.385, 0.062), (-0.610, 0.062), (-0.850, 0.080), (-1.085, 0.062)):
        lo = [(0.330, 0.860), (0.405, 0.900), (0.255, 1.050)]
        hi = [(0.330, 0.860), (0.425, 0.900), (0.265, 1.080)]
        b.loft([ring(y - hw, lo), ring(y - hw + 0.02, hi), ring(y + hw - 0.02, hi), ring(y + hw, lo)], "frame")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Rail under the recess, turned up and out at the back, and the beam above it.
            b.loft([[(0.560, -1.500, 0.395), (0.42, -1.500, 0.395), (0.42, -1.500, 0.440), (0.560, -1.500, 0.440)],
                    [(0.505, -1.360, 0.385), (0.34, -1.360, 0.385), (0.34, -1.360, 0.500), (0.480, -1.360, 0.500)],
                    [(0.505, -0.060, 0.385), (0.34, -0.060, 0.385), (0.34, -0.060, 0.500), (0.480, -0.060, 0.500)]], "steel")
            b.loft([[(0.455, -1.21, 0.795), (0.33, -1.21, 0.795), (0.33, -1.21, 0.905), (0.405, -1.21, 0.905)],
                    [(0.455, -0.25, 0.795), (0.33, -0.25, 0.795), (0.33, -0.25, 0.905), (0.405, -0.25, 0.905)]], "frame", floor=False, cap=False)
            # Two brackets, a strut and the pipes in the recess.
            for y in (-0.520, -0.900):
                b.prism([(0.330, y - 0.055, 0.49), (0.478, y - 0.055, 0.49), (0.478, y + 0.055, 0.49), (0.330, y + 0.055, 0.49)],
                        [(0.330, y - 0.045, 0.80), (0.448, y - 0.045, 0.80), (0.448, y + 0.045, 0.80), (0.330, y + 0.045, 0.80)], "steel")
            b.beam((0.425, -0.295, 0.50), (0.425, -0.500, 0.735), 0.060, 0.050, "steel")
            b.tube([(0.385, -1.20, 0.545), (0.385, -0.255, 0.545)], 0.034, 5, "rust")
            # Columns at the back in the owner's colour.
            b.prism([(0.165, -1.470, 0.40), (0.335, -1.470, 0.40), (0.335, -1.40, 0.40), (0.165, -1.40, 0.40)],
                    [(0.165, -1.455, 0.985), (0.300, -1.455, 0.985), (0.300, -1.33, 1.010), (0.165, -1.33, 1.010)], "team", floor=True)
            b.box((0.245, -1.452, 0.355), (0.12, 0.030, 0.050), "tail", floor=True)
    b.box((0, -1.435, 0.66), (0.26, 0.035, 0.40), "steel", taper=0.0, floor=True)
    b.tube([(-0.10, -1.445, 0.60), (-0.10, -1.485, 0.60), (0.10, -1.485, 0.60), (0.10, -1.445, 0.60)], 0.013, 4, "dark")
    b.box((0, -1.40, 0.345), (0.66, 0.10, 0.07), "dark", floor=True)


def fork(b):
    b.bone = "fork"
    # Arms and the belt that carries the crystals up under the cab.
    b.prism([(-0.215, 0.80, 0.375), (-0.215, 0.98, 0.130), (0.215, 0.98, 0.130), (0.215, 0.80, 0.375)],
            [(-0.215, 0.90, 0.430), (-0.215, 1.03, 0.205), (0.215, 1.03, 0.205), (0.215, 0.90, 0.430)], "belt", floor=True)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.beam((0.250, 0.830, 0.400), (0.250, 1.000, 0.165), 0.075, 0.120, "fork")
            # Cheek plate with an upward horn at the back.
            cheek = [(0.80, 0.075), (1.02, 0.060), (1.13, 0.095), (1.06, 0.215), (0.88, 0.290), (0.77, 0.270)]
            b.slab(cheek, "x", 0.455, 0.525, "ochre")
            b.beam((0.22, 0.930, 0.255), (0.470, 0.930, 0.215), 0.070, 0.070, "fork")
            for x, y0, tip, w in ((0.150, 1.07, 1.450, 0.052), (0.485, 1.03, 1.395, 0.062)):
                def spike(y, half, low, high, x=x):
                    return [(x + half, y, low), (x - half, y, low), (x - half, y, (low + high) / 2 + 0.01), (x, y, high), (x + half, y, (low + high) / 2 + 0.01)]
                b.loft([spike(y0 - 0.03, w * 0.8, 0.075, 0.235), spike(y0 + 0.085, w * 1.15, 0.050, 0.240), spike(tip, 0.008, 0.045, 0.062)], "fork")
    b.prism([(-0.46, 0.955, 0.065), (0.46, 0.955, 0.065), (0.46, 1.10, 0.050), (-0.46, 1.10, 0.050)],
            [(-0.46, 0.955, 0.105), (0.46, 0.955, 0.105), (0.46, 1.12, 0.075), (-0.46, 1.12, 0.075)], "fork", floor=True)
    b.bone = "roller"
    x, y, z = ROLLER
    n = 10
    rows = []
    # Pick-up roller with rows of teeth.
    for i, px in enumerate((-0.455, -0.30, -0.15, 0.0, 0.15, 0.30, 0.455)):
        rows.append([(px, y + math.cos(a) * r, z + math.sin(a) * r) for k in range(n)
                     for a, r in [(math.tau * (k + 0.5 * (i % 2)) / n, 0.078 if k % 2 else 0.052)]])
    b.loft(rows, "roller")


def wheels(b):
    for name, y in AXLES.items():
        b.bone = f"axle_{name}"
        for s in (-1, 1):
            with b.at(loc=(WHEEL_X * s, y, WHEEL_R), rot=(0, 90 * s, 0)):
                wheel(b)


def shape(b, variant):
    b.bone = "body"
    chassis(b)
    cab(b)
    container(b)
    fork(b)
    wheels(b)


JOINTS = {"body": (None, (0, 0, 0.30)), "fork": ("body", HINGE), "roller": ("fork", ROLLER),
          **{f"axle_{n}": (None, (0, y, WHEEL_R)) for n, y in AXLES.items()}}


def idle(t):
    a = math.tau * t
    return {"body": ((0, 0, 0.003 * math.sin(8 * a)), (0, 0.25 * math.sin(6 * a), 0)), "fork": ((0, 0, 0), (0.8 * math.sin(a), 0, 0)),
            "roller": ((0, 0, 0), (-360 * t, 0, 0))}


def move(t):
    """2 turns of the wheels at 3 m/s."""
    a = math.tau * t
    pose = {"body": ((0, 0, 0.010 * math.sin(2 * a)), (0.8 * math.sin(a), 0.7 * math.sin(2 * a + 1), 0)),
            "fork": ((0, 0, 0), (3.5 + 1.2 * math.sin(2 * a), 0, 0)), "roller": ((0, 0, 0), (-360 * t, 0, 0))}
    for i, n in enumerate(AXLES):
        pose[f"axle_{n}"] = ((0, 0, 0.008 * max(0, math.sin(2 * a - 1.1 * i))), (-720 * t, 0, 0))
    return pose


CLIPS = {"idle": (4.0, idle), "move": (0.7667, move)}


def clean(t, sel, colour, wear=1.0):
    """Painted steel that is looked after: soft variation, paler edges with a few small nicks, no spots."""
    from paint_lib import armour, mix, noise, rgb, step

    import numpy as np

    armour(t, sel, colour, 0.0, 0.25)
    p = t.p[sel]
    t.col[sel] *= (0.95 + 0.10 * noise(p, (50, 6, 50), 3, 63))[:, None]
    fine = noise(p, 40, 3, 64)
    edge = t.edge[sel]
    t.col[sel] = mix(t.col[sel], np.minimum(colour * 1.4, 1), 0.45 * wear * edge * step(0.35, 0.60, fine))
    nick = wear * edge * step(0.62, 0.68, fine)
    t.col[sel] = mix(t.col[sel], rgb(104, 96, 86), 0.7 * nick)
    t.metal[sel] = 0.4 * nick


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)

    def darken(sel, mask, amount=0.65, depth=0.003):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    def box_line(u, v, cu, cv, hu, hv, r, width):
        """Closed outline with round corners."""
        d = np.hypot(np.maximum(np.abs(u - cu) - hu + r, 0), np.maximum(np.abs(v - cv) - hv + r, 0)) - r
        return step(width, width * 0.4, np.abs(d))

    def inside(u, v, cu, cv, hu, hv):
        return step(1.0, 0.9, np.maximum(np.abs(u - cu) / hu, np.abs(v - cv) / hv))

    team_paint(t, t["team"], 0.88, 0.68)
    # Cab: side window and door.
    s = t["team"] & (np.abs(n[:, 0]) > 0.75) & (y > 0.0) & (y < 0.98)
    u, v = y[s], z[s]
    win = step(0.0, 0.010, np.minimum.reduce([v - 0.640, 0.745 - v, u - 0.665 - 0.0, 0.935 - u - 0.3 * (0.745 - v)]))
    edge = step(-0.022, -0.012, np.minimum.reduce([v - 0.640, 0.745 - v, u - 0.665, 0.935 - u - 0.3 * (0.745 - v)])) * (1 - win)
    t.col[s] = mix(t.col[s] * (1 - 0.55 * edge[:, None]), rgb(20, 26, 32) * (0.8 + 1.6 * step(0.66, 0.74, v))[:, None], win)
    t.team[s] *= 1 - win
    t.rough[s], t.metal[s] = mix(t.rough[s], 0.12, win), t.metal[s] * (1 - win)
    t.h[s] -= 0.005 * win
    darken(s, box_line(u, v, 0.445, 0.627, 0.112, 0.135, 0.02, 0.006), 0.35)
    grip = inside(u, v, 0.350, 0.60, 0.012, 0.030)
    t.col[s], t.team[s] = mix(t.col[s], rgb(40, 40, 42), grip), t.team[s] * (1 - grip)
    # One closed outline on the roof shoulders.
    s = t["team"] & (n[:, 2] > 0.8) & (y > 0.05) & (y < 0.30)
    darken(s, box_line(x[s], y[s], -0.16, 0.19, 0.085, 0.055, 0.02, 0.006), 0.55)
    metal(t, t["steel"], rgb(142, 142, 142), 0.8, 0.50, 0.45)
    clean(t, t["frame"], rgb(146, 148, 150))
    clean(t, t["face"], rgb(92, 93, 94))
    metal(t, t["dark"], rgb(46, 46, 48), 0.7, 0.7, 0.3)
    metal(t, t["tank"], rgb(84, 82, 78), 0.8, 0.6, 0.4)
    metal(t, t["rust"], rgb(112, 80, 58), 0.9, 0.65, 0.3)
    s = t["rust"] & (ax < 0.2) & (z > 0.80)
    darken(s, line(y[s], 0.036, 0.012), 0.5, 0.006)
    clean(t, t["ochre"], rgb(206, 148, 52))
    metal(t, t["fork"], rgb(128, 130, 132), 1.2, 0.48, 0.5)
    metal(t, t["roller"], rgb(92, 84, 76), 1.4, 0.5, 0.6)
    # Louvres.
    s = t["face"] & (np.abs(n[:, 0]) > 0.7) & (y < 0.3) & (z > 0.50) & (z < 0.70)
    darken(s, line(z[s], 0.040, 0.018) * step(0.066, 0.058, np.abs(y[s] - 0.155)), 0.85, 0.008)
    s = t["face"] & (n[:, 1] > 0.3) & (y > 0.90) & (z < 0.52)
    darken(s, line(x[s], 0.052, 0.020) * step(0.20, 0.19, ax[s]) * step(0.0, 0.01, 0.485 - z[s]), 0.85, 0.006)
    s = t["steel"] & (n[:, 2] > 0.7) & (z > 0.94) & (y > 0.3)
    darken(s, box_line(x[s], y[s], 0, 0.535, 0.135, 0.155, 0.03, 0.007), 0.6)
    darken(s, line(y[s], 0.034, 0.013) * step(0.085, 0.078, ax[s]) * step(0.055, 0.048, np.abs(y[s] - 0.45)), 0.8, 0.005)
    # The face: dark glass above, a grille below it.
    s = t["glass"]
    u, v = x[s], z[s]
    t.col[s] = mix(rgb(9, 11, 14), rgb(46, 58, 66), step(0.63, 0.77, v)) * (0.9 + 0.2 * noise(p[s], 20, 2, 51))[:, None]
    t.rough[s] = 0.14
    grille = step(0.606, 0.598, v)
    slats = 0.35 + 0.65 * line(v, 0.022, 0.010)
    t.col[s] = mix(t.col[s], rgb(92, 92, 92) * slats[:, None], grille)
    t.rough[s] = mix(t.rough[s], 0.6, grille)
    post = line(np.abs(u) - 0.115, 9, 0.016) * (1 - grille)
    t.col[s], t.rough[s] = mix(t.col[s], rgb(52, 52, 54), post), mix(t.rough[s], 0.6, post)
    # Tank: three sight glasses with the harvest glowing behind them, one in each bay, and rust below.
    s = t["tank"] & (np.abs(n[:, 0]) > 0.7)
    u, v = y[s], z[s]
    t.col[s] = mix(t.col[s], rgb(104, 72, 46), 0.45 * step(0.50, 0.70, noise(p[s], (9, 9, 5), 4, 71)))
    for c, h in ((-0.375, 0.050), (-0.710, 0.100), (-1.055, 0.070)):
        rim = inside(u, v, c, 0.690, h + 0.020, 0.062)
        pane = inside(u, v, c, 0.690, h, 0.042)
        crystal = noise(p[s], (26, 26, 14), 3, 72)
        t.col[s] = mix(mix(t.col[s], rgb(58, 58, 58), rim), mix(rgb(24, 92, 30), rgb(120, 236, 96), step(0.35, 0.65, crystal)), pane)
        t.glow[s] = mix(t.glow[s], rgb(40, 170, 46) * (0.25 + 0.75 * step(0.35, 0.68, crystal))[:, None], pane)
        t.h[s] += 0.004 * (rim - pane)
        t.rough[s] = mix(t.rough[s], 0.2, pane)
    # Back door of the container.
    s = t["steel"] & (n[:, 1] < -0.8) & (y < -1.42) & (ax < 0.14)
    darken(s, line(z[s] - 0.74, 0.050, 0.020) * step(0.10, 0.09, ax[s]) * step(0.0, 0.01, z[s] - 0.70), 0.75, 0.006)
    # Rib plates: bolts at their feet.
    s = t["frame"] & (np.abs(n[:, 0]) > 0.8) & (y < -1.20)
    darken(s, step(0.010, 0.006, np.hypot((y[s] + 1.295) % 1 - 0.5 + 0.5, (z[s] % 0.11) - 0.055)), 0.6)
    s = t["frame"] & (np.abs(n[:, 0]) > 0.8) & (y > -0.27)
    darken(s, step(0.010, 0.006, np.hypot(y[s] + 0.178, (z[s] % 0.11) - 0.055)), 0.6)
    # Warning stripes on the cheeks of the fork and along the bottom of the tool boxes.
    s = t["ochre"] & (np.abs(n[:, 0]) > 0.8)
    band = np.where(y[s] > 0.6, z[s] < 0.150, z[s] < 0.215) & (noise(p[s], 30, 3, 41) < 0.76)
    warn = ((y[s] + z[s]) / 0.075) % 1 < 0.5
    t.col[s] = np.where((band & warn)[:, None], rgb(26, 25, 24), t.col[s])
    t.col[s] = np.where((band & ~warn)[:, None], rgb(222, 172, 44) * (0.85 + 0.3 * noise(p[s], 9, 3, 43))[:, None], t.col[s])
    s = t["ochre"] & (np.abs(n[:, 0]) > 0.8) & (y < 0.5)
    darken(s, box_line(y[s], z[s], -0.08, 0.283, 0.060, 0.045, 0.012, 0.006), 0.6)
    # Belt with cleats, green dust on belt, roller and spikes.
    s = t["belt"]
    metal(t, s, rgb(52, 50, 48), 0.5, 0.8, 0.2)
    along = (z[s] - y[s]) * 0.7
    darken(s, line(along, 0.055, 0.026), 0.6, 0.008)
    s = t["belt roller fork"]
    green = step(0.60, 0.76, noise(p[s], 17, 4, 73)) * step(1.36, 1.10, y[s])
    t.col[s] = mix(t.col[s], rgb(92, 150, 62), 0.40 * green)
    s = t["fork"] & (y > 1.15)
    t.col[s] = mix(t.col[s], rgb(196, 198, 200), 0.6 * step(1.26, 1.44, y[s]))
    # Lamps.
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(255, 250, 232), rgb(255, 244, 210), 0.2
    s = t["tail"]
    t.col[s], t.glow[s], t.rough[s] = rgb(190, 24, 16), rgb(220, 26, 14), 0.25
    paint_wheels(t)
    s = t["team frame steel face ochre dark"]
    dust = step(0.62, 0.20, z[s] + 0.18 * (noise(p[s], 7, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(116, 92, 64), 0.42 * dust * (1 - 0.5 * t.team[s]))


def paint_wheels(t):
    from paint_lib import line, metal, mix, noise, rgb, step

    import numpy as np

    s = t["tyre rim"]
    x, y, z = t.p[s].T
    centres = np.array(list(AXLES.values()))
    near = centres[np.argmin(np.abs(y[:, None] - centres[None]), axis=1)]
    out, v, w = np.abs(x) - WHEEL_X, y - near, z - WHEEL_R
    a, r = np.degrees(np.arctan2(w, v)), np.hypot(v, w) / WHEEL_R
    tyre = t["tyre"][s]
    rubber = mix(rgb(52, 45, 40), rgb(80, 66, 54), noise(t.p[s], 14, 4, 52))
    tread = line(a + 130 * np.abs(out), 360 / 14, 9) * step(0.86, 0.94, r)
    rubber *= (1 - 0.6 * np.maximum(tread, 0.6 * line(r - 0.93, 9, 0.03) * (out > 0.06)))[:, None]
    rubber = mix(rubber, rgb(120, 90, 60), 0.35 * step(0.45, 0.70, noise(t.p[s], 9, 4, 53)))
    metal(t, t["rim"], rgb(140, 141, 142), 0.9, 0.5, 0.5)
    # Cover of three parts around a hub.
    spoke = np.abs(((a + 90) % 120) - 60) * np.radians(1) * r * WHEEL_R
    joint = step(0.009, 0.005, np.where(r > 0.30, 0.0 * r + (60 * np.radians(1) * r * WHEEL_R - spoke), 1.0))
    ringed = np.maximum(line(r - 0.30, 9, 0.035), line(r - 0.68, 9, 0.030))
    steel = t.col[s] * (1 - 0.65 * np.maximum(joint, ringed))[:, None]
    steel = mix(steel, rgb(110, 84, 58), 0.35 * step(0.45, 0.72, r) * step(0.40, 0.65, noise(t.p[s], 12, 3, 54)))
    t.col[s] = np.where(tyre[:, None], rubber, steel)
    t.rough[s] = np.where(tyre, 0.92, t.rough[s])
    t.h[s] -= np.where(tyre, 0.007 * tread, 0.004 * np.maximum(joint, ringed))
