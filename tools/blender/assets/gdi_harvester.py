"""Harvester of both sides, 2.9 m long. Front is +Y.

Size, wheels, ribs, recess and team areas after the original voxel model (HARV, 0.059 m per voxel), which GDI and Nod share; shapes after the
Rewire painting that works it out: low cab with a dark face, tusks on a pick-up drum, tank in a frame with collars. Westwood's icon gives the
colours: worn pale cab, ochre container with a dark band, pale rake.
What else uses this file: gdi_harvester_docked.py (the same without the container), nod_harvester.py and nod_harvester_docked.py (the same shape in
Nod's paint), and the grabber of both refineries (grabber.py), which builds container() and paints it with paint(). The clamp of that grabber runs
between the ribs and hooks under the side beams: ribs, beams and outer width of the container stay where they are."""
import math

NAME = "gdi_harvester"
FOLDER = "vehicles/gdi"
ART = "vehicles/harvester_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 31
PARTS = ["team", "face", "glass", "steel", "dark", "tank", "frame", "rust", "fork", "belt", "roller", "tyre", "rim", "lamp", "tail", "ochre", "cargo"]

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
            b.loft([rect_front(0.335, 0.90, 0.478, 0.070, 0.054), rect_front(0.335, 1.045, 0.478, 0.066, 0.050)], "steel", top="lamp")
            # Exhaust behind the cab.
            b.tube([(0.318, -0.022, 0.80), (0.318, -0.022, 1.070), (0.318, -0.062, 1.150)], 0.044, 8, "rust", cap=True)
    # Antenna on its foot, thinner towards the tip.
    b.box((0.262, 0.215, 0.985), (0.085, 0.085, 0.05), "dark", taper=0.012)
    b.tube([(0.262, 0.215, 1.00), (0.262, 0.210, 1.18), (0.262, 0.195, 1.50)], [0.025, 0.017, 0.010], 5, "dark", cap=True)
    # Conveyor pipe from the cab into the tank.
    b.tube([(0, 0.29, 0.90), (0, 0.20, 0.985), (0, 0.02, 1.005), (0, -0.10, 0.975)], [0.110, 0.118, 0.118, 0.118], 12, "rust", cap=True)
    for y, h in ((0.185, 0.988), (-0.055, 0.988)):
        b.tube([(0, y, h), (0, y + 0.05, h)], 0.142, 12, "steel", cap=True)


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


GLASS = (0.590, 0.754)  # lower and upper edge of the windows in the tank; the beam above hides all over 0.725 from the game camera, over 0.70 at an angle
WINDOWS = ((-0.425, -0.325), (-0.815, -0.605), (-1.127, -0.983))  # from y to y
WALL, INNER, LOAD = 0.345, 0.318, 0.334  # x of the tank's wall, of the dark wall behind the windows, of the crystals between them
CARGO = (0.585, 0.738)  # lowest and highest place of the crystals, full
LOAD_BONE = "load__150"  # the engine lets this sink by so many millimetres until the harvester is empty: docs/model-authoring-contract.md


def cargo(b):
    """The harvest behind the windows, faces of their own: 0.15 lower they are gone behind the sill and the container is empty. The top is ragged and
    just under the beam when full, so that the game camera sees every bit that they sink."""
    low, high = CARGO
    was, b.bone = b.bone, LOAD_BONE
    peaks = (0.721, 0.738, 0.724, 0.733, 0.720, 0.736, 0.727)
    for s in (-1, 1):  # not with b.at(): it takes the wrong faces once prune() has removed some
        for k, (y0, y1) in enumerate(WINDOWS):
            n = max(2, round((y1 - y0) / 0.05))
            rows = []
            for i in range(n + 1):
                y, x = y0 - 0.006 + (y1 - y0 + 0.012) * i / n, LOAD + (0.004 if (i + k) % 2 else -0.004)
                top = peaks[(2 * k + i) % len(peaks)]
                rows.append([b.bm.verts.new(p) for p in ((s * x, y, low), (s * x, y, top), (s * INNER, y, min(high, top + 0.004)))])
            for p, q in zip(rows, rows[1:]):
                for face in ((p[0], q[0], q[1], p[1]), (p[1], q[1], q[2], p[2])):
                    b.face(face[::s], "cargo")
    b.bone = was


def container(b, full=True):
    # The tank itself lies behind the frame. Its windows are a groove along each side, closed again by the posts between them.
    side = [(0.30, 0.40), (WALL, 0.45), (WALL, GLASS[0]), (INNER, GLASS[0]), (INNER, GLASS[1]), (WALL, GLASS[1]), (WALL, 0.86), (0.25, 0.965)]
    b.loft([ring(-1.30, side), ring(-0.20, side)], "tank", floor=False, cap=False)
    ends = [-1.21, *(y for w in WINDOWS[::-1] for y in w), -0.24]
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            for y0, y1 in zip(ends[::2], ends[1::2]):
                line = [[b.bm.verts.new((x, y, z)) for x, y in ((INNER, y0), (WALL, y0), (WALL, y1), (INNER, y1))] for z in GLASS]
                for i in range(3):
                    b.face((line[0][i], line[0][i + 1], line[1][i + 1], line[1][i]), "tank")
    if full:
        cargo(b)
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
            b.tube([(0.385, -1.20, 0.548), (0.385, -0.255, 0.548)], 0.042, 6, "rust")
            # Columns at the back in the owner's colour.
            b.prism([(0.165, -1.470, 0.40), (0.335, -1.470, 0.40), (0.335, -1.40, 0.40), (0.165, -1.40, 0.40)],
                    [(0.165, -1.455, 0.985), (0.300, -1.455, 0.985), (0.300, -1.33, 1.010), (0.165, -1.33, 1.010)], "team", floor=True)
            b.box((0.245, -1.452, 0.355), (0.12, 0.030, 0.050), "tail", floor=True)
    b.box((0, -1.435, 0.66), (0.26, 0.035, 0.40), "steel", taper=0.0, floor=True)
    b.box((0, -1.40, 0.345), (0.66, 0.10, 0.07), "dark", floor=True)


def fork(b):
    from kit import solid

    b.bone = "fork"
    # Arms and the belt that carries the crystals up under the cab.
    with solid(b):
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
                b.loft([spike(y0 - 0.03, w * 0.95, 0.075, 0.170), spike(y0 + 0.130, w * 1.05, 0.048, 0.215), spike(tip - 0.09, w * 0.52, 0.045, 0.125), spike(tip, 0.012, 0.045, 0.074)], "fork")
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


MOVING = ("fork", "roller", *(f"axle_{n}" for n in AXLES))


def shape(b, variant):
    from kit import prune

    b.bone = "body"
    chassis(b)
    cab(b)
    container(b, full=False)
    fork(b)
    wheels(b)
    prune(b, keep=MOVING, turns=24, ups=(4, 14, 30, 60))
    cargo(b)  # after prune(), which would take away the wall behind it


JOINTS = {"body": (None, (0, 0, 0.30)), "fork": ("body", HINGE), "roller": ("fork", ROLLER), LOAD_BONE: ("body", (0, -0.715, CARGO[0])),
          **{f"axle_{n}": (None, (0, y, WHEEL_R)) for n, y in AXLES.items()}}


def idle(t):
    """At work in the field, since the game has no clip of its own for it: the drum turns, the fork digs in twice and lifts what it has got.
    The angle stays small, because the docked harvester stands still at 1 degree when it takes this one's place."""
    a = math.tau * t
    dig = math.sin(2 * a) + 0.35 * math.sin(4 * a + 0.6)
    return {"body": ((0, 0, 0.003 * math.sin(8 * a)), (0.18 * dig, 0.25 * math.sin(6 * a), 0)), "fork": ((0, 0, 0), (1.2 + 2.0 * dig, 0, 0)),
            "roller": ((0, 0, 0), (-720 * t, 0, 0))}


def move(t):
    """2 turns of the wheels at 3 m/s."""
    a = math.tau * t
    pose = {"body": ((0, 0, 0.010 * math.sin(2 * a)), (0.8 * math.sin(a), 0.7 * math.sin(2 * a + 1), 0)),
            "fork": ((0, 0, 0), (3.5 + 1.2 * math.sin(2 * a), 0, 0)), "roller": ((0, 0, 0), (-360 * t, 0, 0))}
    for i, n in enumerate(AXLES):
        pose[f"axle_{n}"] = ((0, 0, 0.008 * max(0, math.sin(2 * a - 1.1 * i))), (-720 * t, 0, 0))
    return pose


CLIPS = {"idle": (4.0, idle), "move": (0.7667, move)}


# --- Paint. Positions are always the harvester's own axes, also in the container of the refineries (grabber.load_paint).

WARM, RED = ((255, 246, 226), (255, 238, 205)), ((150, 22, 14), (190, 22, 12))
FRAMES = "steel"  # the container's frames and beams and the docked bulkhead: "steel", bare and worn, or "mustard", army paint like the cab
RIBS = (-1.17, -0.30)  # between these y the part "frame" is rib or side beam


def lens(t, sel, r, big, colour, glow):
    """Lamp with a dark rim and a bright middle. r: metres from its middle, big: its radius."""
    import numpy as np
    from paint_lib import mix, rgb, step

    core = step(0.95 * big, 0.45 * big, r)
    c = mix(np.broadcast_to(rgb(92, 92, 96), (len(r), 3)), rgb(*colour), core)
    t.col[sel] = mix(c, rgb(17, 17, 18), step(0.90 * big, 1.02 * big, r))
    t.glow[sel] = rgb(*glow) * (0.95 * core)[:, None]
    t.rough[sel], t.metal[sel], t.team[sel] = 0.28, 0, 0


def film(t, sel, share, seed=700):
    """Dark green dust of tiberium that has settled in corners. share: 0 to 1 per texel."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    p = t.p[sel]
    field = 0.62 * noise(p, 13, 4, seed) + 0.38 * noise(p, 44, 3, seed + 1)
    w = step(0.0, 0.12, field - 0.74 + 0.40 * share * step(0.95, 0.55, t.ao[sel]))
    t.col[sel] = mix(t.col[sel], mix(rgb(26, 40, 20), rgb(48, 66, 32), noise(p, 52, 3, seed + 2)), 0.70 * w)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.9), w)
    t.metal[sel] *= 1 - w


def splinters(t, sel, heaps, seed=700, glow=0.10):
    """Broken crystals: pointed, two facets, 2.5 to 5 cm long, so that the game shows them as crystals. heaps: (x, y, z, radius, number)."""
    import numpy as np
    from paint_lib import mix, rgb

    where = np.flatnonzero(sel)
    p, n = t.p[where], t.n[where]
    texel = 1 / t.density
    for k, (*middle, radius, number) in enumerate(heaps):
        rng = np.random.default_rng(seed + 31 * k)
        d = np.linalg.norm(p - np.array(middle, np.float32), axis=1)
        pool = np.flatnonzero(d < radius)
        if not len(pool):
            continue
        chance = np.exp(-((1.6 * d[pool] / radius) ** 2))
        for j in rng.choice(pool, number, p=chance / chance.sum()):
            along = rng.normal(size=3)
            along -= n[j] * (along @ n[j])
            along /= np.linalg.norm(along)
            long = rng.uniform(0.025, 0.050)
            wide = long * rng.uniform(0.32, 0.44)
            near = np.flatnonzero((np.abs(p - p[j]).max(1) < 0.6 * long) & (n @ n[j] > 0.85))
            q = p[near] - p[j]
            a, b = q @ along, q @ np.cross(n[j], along)
            inside = np.minimum(wide / 2 - np.abs(b), np.minimum(long / 2 - a - 1.3 * np.abs(b), long / 2 + a - 0.3 * np.abs(b)))
            i, tone = where[near], rng.uniform(0.85, 1.15)
            t.col[i] *= (1 - 0.6 * np.clip(inside / texel + 1.6, 0, 1))[:, None]  # its shadow
            w = np.clip(inside / texel + 0.5, 0, 1)
            lit = (b > 0.1 * wide)[:, None]
            t.col[i] = mix(t.col[i], np.clip(np.where(lit, rgb(132, 206, 100), rgb(62, 132, 48)) * tone, 0, 1), w)
            t.glow[i] = mix(t.glow[i], np.where(lit, rgb(60, 170, 56), rgb(24, 96, 26)) * glow, w)
            t.rough[i], t.metal[i], t.team[i] = mix(t.rough[i], np.float32(0.35), w), t.metal[i] * (1 - w), t.team[i] * (1 - w)


def sight_glasses(t):
    """Three windows in the tank, one in each bay of the recess: a dark border, a dark wall behind them and, faces of their own, the crystals."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    x, y, z = np.abs(t.p[:, 0]), t.p[:, 1], t.p[:, 2]
    s = t["tank"] & (np.abs(t.n[:, 0]) > 0.7) & (x > WALL - 0.004)
    d = np.max([np.minimum(np.minimum(y[s] - y0, y1 - y[s]), np.minimum(z[s] - GLASS[0], GLASS[1] - z[s])) for y0, y1 in WINDOWS], axis=0)
    rim = step(-0.022, -0.016, d)
    t.col[s] = mix(t.col[s], rgb(50, 50, 49), rim)
    t.h[s] += 0.004 * rim
    t.metal[s] *= 1 - rim
    s = t["tank"] & (x < WALL - 0.002) & (z > GLASS[0] - 0.002) & (z < GLASS[1] + 0.002)
    t.col[s], t.rough[s], t.metal[s] = rgb(17, 18, 17), 0.95, 0
    s = t["cargo"]
    p = t.p[s]
    lump = 0.6 * noise(p, (30, 30, 17), 3, 72) + 0.4 * noise(p, 75, 2, 73)
    full = step(0.32, 0.62, lump + 0.04 + 0.25 * (t.n[s, 2] > 0.5))
    t.col[s] = mix(rgb(16, 46, 18), rgb(104, 190, 78), full)
    t.glow[s] = rgb(34, 132, 38) * (0.10 + 0.62 * full * step(0.35, 0.7, lump))[:, None]
    t.rough[s], t.metal[s], t.team[s] = 0.35, 0, 0
    t.ao[s] = np.maximum(t.ao[s], 0.8)  # they are going to move


def wheel_axes(t, s):
    """For texels of the wheels: metres outwards from the wheel's middle, angle in degrees, distance from its axle (1 = tread), index of the wheel."""
    import numpy as np

    x, y, z = t.p[s].T
    centres = np.array(list(AXLES.values()))
    i = np.argmin(np.abs(y[:, None] - centres[None]), axis=1)
    v, w = y - centres[i], z - WHEEL_R
    return np.abs(x) - WHEEL_X, np.degrees(np.arctan2(w, v)), np.hypot(v, w) / WHEEL_R, i


def paint_wheels(t, cover, lug=16.0):
    """Fat tyres with slanting lugs round a pressed steel cover of three parts, as in the painting. cover(selection) coats the steel."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    s = t["tyre"]
    t.ao[s] = np.maximum(t.ao[s], 0.55)  # they turn, so no side of them stays in the shade
    m.coat(t, s, "rubber", 5)
    out, a, r, _ = wheel_axes(t, s)
    f = ((a + 150 * np.abs(out)) / (360 / 14)) % 1
    groove = step(0.24, 0.32, np.abs(f - 0.5)) * step(0.84, 0.92, r)
    m.darken(t, s, lug * groove + 12 * step(0.018, 0.008, np.abs(r - 0.90)) * (out > 0.06) - 4)
    t.h[s] -= 0.009 * groove
    s = t["rim"]
    t.ao[s] = np.maximum(t.ao[s], 0.60)
    cover(s)
    out, a, r, _ = wheel_axes(t, s)
    b = np.radians(np.abs((a + 90) % 120 - 60)) * r * WHEEL_R  # from the middle of a part
    joint = step(0.010, 0.005, np.radians(60) * r * WHEEL_R - b) * (r > 0.27)
    ringed = np.maximum(step(0.045, 0.02, np.abs(r - 0.27)), step(0.045, 0.015, np.abs(r - 0.70)))
    m.darken(t, s, 26 * np.maximum(joint, 0.8 * ringed))
    m.darken(t, s, 20 * step(0.030, 0.018, np.hypot(((a / 60) % 1 - 0.5) * 0.18, r - 0.16)))
    t.h[s] -= 0.005 * np.maximum(joint, ringed)


def soiled(t, k=1.0, dust=0.26):
    """Earth of the fields: caked on the wheels, thinning out over sills, rail and the lowest edges."""
    import materials_gdi as g
    import numpy as np
    from paint_lib import step

    sel = t["tyre rim ochre dark steel frame team fork"] & (t.p[:, 2] < 0.62) & (t.glow.max(1) < 0.01)
    if not sel.any():
        return
    p = t.p[sel]
    tyre, rim = t["tyre"][sel], t["rim"][sel]
    side = np.sign(p[:, 0])
    share = np.interp(p[:, 2], (0.14, 0.38, 0.56), (0.30, 0.13, 0.0))
    share = np.where(t["fork"][sel], 0.06, np.where(t["steel"][sel], 0.25 * share, share))
    groups = [~tyre & ~rim & (side == q) for q in (1, -1)]
    if tyre.any():
        _, _, r, i = wheel_axes(t, sel)
        share = np.where(tyre, 0.20, np.where(rim, 0.10 + 0.22 * step(0.35, 0.72, r), share))
        groups += [part & (i == j) & (side == q) for part in (tyre, rim) for j in range(len(AXLES)) for q in (1, -1)]
    g.caked_mud(t, sel, k * share, 80, groups, None, dust)


def dress(t, layout, painted, metal, wear, soil, tones=(), light=0.40, high=0.55):
    """The order of the work for GDI's vehicles (dress() of gdi_hover_mlrs.py): layout, two tones of old paint, wear, earth, dirt, borders.
    painted, metal: names of parts; tones: (mask, L darker, share of the colour strength that stays)."""
    import materials as m
    import materials_gdi as g
    import numpy as np
    from paint_lib import noise

    baked = t.ao
    kinds, patches, seams = m.KIND, m.PATCH, m.SEAM
    m.KIND = {**kinds, **{k: (0.5 * kinds[k][0], 0.45 * kinds[k][1], *kinds[k][2:]) for k in ("gdi", "team", "steel")}}
    m.PATCH = {k: (0.5 * a, 0.5 * b) for k, (a, b) in patches.items()}
    m.SEAM = {**seams, "flap": (0.013, 9.0, 0.002), "vehicle": (0.022, 10.0, 0.003)}
    t.ao = 0.55 + 0.45 * baked
    layout(t)
    baked = np.maximum(baked, (t.ao - 0.55) / 0.45)  # what the layout lifted stays so
    quiet = t.glow.max(1) < 0.01
    painted, metal = t[painted] & quiet, t[metal] & quiet
    ours = painted & (t.team < 0.5)
    m.retint(t, ours, 3.5, 0.99)
    for sel, by, strong in tones:
        m.darken(t, sel & quiet, by)
        m.retint(t, sel & quiet, 0, strong)
    g.hull_light(t, painted, light)
    m.flakes(t, ours, k=0.45, size=0.60)
    m.flakes(t, painted & (t.team > 0.5), k=0.30, size=0.60)
    m.weathered(t, painted & (t.team > 0.5))
    calm, before = painted & (np.abs(t.n[:, 2]) > 0.3) & (np.abs(t.n[:, 2]) < 0.93), t.col.copy()
    wear(t)
    t.col[calm] = before[calm] + 0.45 * (t.col[calm] - before[calm])
    g.nicks(t, painted, 60, 0.5)
    g.nicks(t, metal, 64, 0.5)
    soil(t)
    m.grime(t, painted, 0.5)
    m.contact(t, quiet, 0.3)
    m.finish(t, quiet, 0.4)
    t.rough[painted] = np.maximum(t.rough[painted], 0.55)
    t.rough[metal] = np.maximum(t.rough[metal], 0.46)
    m.darken(t, quiet, -5 * (noise(t.p[quiet], 1.1, 3, 97) - 0.5))
    t.metal[painted | metal] *= 0.30
    g.black_openings(t, quiet)
    m.KIND, m.PATCH, m.SEAM = kinds, patches, seams
    t.ao = 1 - high + high * baked


def stencil(t, sel, text, u, v, high, k=0.90):
    """Number in black, worn like the paint; u, v: metres from its middle."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    ink = k * stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(0.16, 0.25, noise(t.p[sel], 24, 3, 55))
    rim = np.max([stamp(mask, 0.5 + (u + a) / wide, 0.5 + (v + b) / high) for a, b in ((0.008, 0), (-0.008, 0), (0, 0.008), (0, -0.008))], axis=0)
    t.col[sel] = mix(mix(t.col[sel], m.shade(m.P["gdi_light"][None], 9)[0], 0.8 * rim), m.P["gap"], ink)  # a border of mustard: readable on a dark owner's colour
    t.team[sel] *= 1 - np.maximum(0.8 * rim, ink)


def emblem(t, sel, u, v, size):
    """GDI's sign: dark disc, pale fields; u, v: metres from its middle, u to the viewer's right."""
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    import materials as m

    kept = step(0.14, 0.24, noise(t.p[sel], 24, 3, 56))
    disc = 0.94 * kept * stamp(gdi_disc(), 0.5 + u / size, 0.5 + v / size)
    t.col[sel] = mix(t.col[sel], m.P["gap"], disc)
    t.team[sel] *= 1 - disc
    t.col[sel] = mix(t.col[sel], m.shade(m.P["gdi_sand"][None], 22)[0], 0.95 * kept * stamp(gdi_emblem(), 0.5 + u / size, 0.5 + v / size))


def cab_window(t, s):
    """Side window of the cab for flank texels s: distance to its border, positive inside. Its front edge follows the face."""
    import numpy as np

    y, z = t.p[s, 1], t.p[s, 2]
    return np.minimum.reduce([z - 0.628, 0.752 - z, y - 0.640, 0.950 - y - 0.45 * (0.752 - z)])


def glass(t, s, d, frame=10.0):
    """Black, dull pane with one narrow streak of sky; d: distance to its border. A glossy one mirrors the sky and turns grey, its border white."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    k = step(-0.004, 0.004, d)
    m.darken(t, s, (frame + 16 * step(-0.012, -0.002, d) * t.team[s]) * step(-0.024, -0.014, d) * (1 - k))  # dark before the owner's mask ends, or a pale line shows
    p = t.p[s]
    streak = step(0.62, 0.72, noise(np.stack([p[:, 0] + p[:, 1] + 0.6 * p[:, 2]] * 3, 1) * np.array((1, 0, 0), np.float32), 9, 2, 51))
    t.col[s] = mix(t.col[s], mix(rgb(4, 5, 6), rgb(26, 34, 39), streak), k)
    t.rough[s], t.metal[s] = mix(t.rough[s], np.float32(0.90), k), mix(t.metal[s], np.float32(0.4), k)  # black as metal mirrors little; at 0.8 the panes are holes, at 0 they are grey
    t.team[s] *= 1 - k
    t.h[s] -= 0.004 * step(-0.010, 0.010, d)


def joint(t, sel, other, by=44.0):
    """Dark line where the owner's colour sel meets the parts in other: the mask ends there between two texels, which showed as a pale, jagged line."""
    import materials as m
    from paint_lib import step
    from scipy.spatial import cKDTree

    if sel.any() and other.any():
        d, _ = cKDTree(t.p[other]).query(t.p[sel], distance_upper_bound=0.02, workers=8)
        m.darken(t, sel, by * step(0.015, 0.004, d))


def paint_face(t, lamps=WARM):
    """Dark face as in the voxel model: one wide pane, slats below it, a grille in the jaw."""
    import materials as m
    import numpy as np
    from paint_lib import rgb, step

    x, y, z = t.p.T
    s = t["glass"]
    m.coat(t, s, "machinery", 2)
    v = z[s]
    m.darken(t, s, 22 * step(0.10, 0.22, np.abs(((v - 0.52) / 0.030) % 1 - 0.5) - 0.12) * step(0.606, 0.600, v))
    glass(t, s, np.minimum(np.minimum(v - 0.612, 0.264 - np.abs(x[s])), np.abs(np.abs(x[s]) - 0.110) - 0.008), 0)
    s = t["face"] & (t.n[:, 1] > 0.3) & (y > 0.90) & (z < 0.52)
    slot = step(0.22, 0.30, np.abs((x[s] / 0.050) % 1 - 0.5)) * step(0.215, 0.205, np.abs(x[s])) * step(0.0, 0.006, 0.492 - z[s]) * step(0.0, 0.006, z[s] - 0.405)
    m.darken(t, s, 40 * slot)
    s = t["lamp"]
    lens(t, s, np.hypot((np.abs(x[s]) - 0.335) / 1.30, z[s] - 0.478), 0.048, *lamps)
    s = t["tail"]
    t.col[s], t.glow[s], t.rough[s] = rgb(*RED[0]), rgb(*RED[1]), 0.3


def flank_marks(t, s):
    """Lines on the cab's side that both paints share: door, joints, vent. s: its flank."""
    import materials as m
    import numpy as np
    from paint_lib import step

    y, z = t.p[s, 1], t.p[s, 2]
    m.seam(t, s, np.abs(z - 0.478), "vehicle")
    m.hatch(t, s, y, z, (0.350, 0.585, 0.498, 0.790), 3, 0.03, seams="flap")
    m.darken(t, s, 40 * step(0.0, 0.004, m.box(y, z, 0.372, 0.396, 0.605, 0.665)))
    mask = t.team[s].copy()
    m.vent(t, s, y, z, (0.095, 0.285, 0.508, 0.580), 0.018, 0.014)
    t.team[s] = mask  # black stays black in any colour; without the mask the borders of the slots came out pale


def ribs(t):
    """The ribs over the tank, which are the same part as the frames."""
    import numpy as np

    x, y, z = t.p.T
    return t["frame"] & (y > RIBS[0]) & (y < RIBS[1]) & (z > 0.842) & (np.abs(x) < 0.428) & ~((np.abs(t.n[:, 0]) > 0.7) & (z < 0.907))


def leftovers(t, s):
    """Bare frames were painted once: three scraps of mustard, rust at the foot."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    p = t.p[s]
    d = np.min([np.linalg.norm(p - np.array(q, np.float32), axis=1) for q in ((0.465, -0.17, 0.78), (-0.44, -1.30, 0.86), (0.44, -0.74, 0.85))], axis=0)
    t.col[s] = mix(t.col[s], m.P["gdi_main"], 0.85 * step(0.0, 0.10, noise(p, 24, 3, 58) - 0.35 - 7 * d))
    t.col[s] = mix(t.col[s], m.shade(m.P["rust"][None], -4)[0], 0.40 * step(0.52, 0.66, noise(p, (26, 26, 8), 3, 59)) * step(0.60, 0.46, p[:, 2]))


def layout(t):
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, steep, top = np.abs(x), np.abs(n[:, 0]) > 0.7, n[:, 2] > 0.8
    # Cab: the owner's colour over a band of army paint.
    s = t["team"]
    m.coat(t, s, "team", 2)
    m.coat(t, s & (y > -0.5) & (z < 0.478) & (n[:, 1] < 0.6), "gdi_main", 9)
    f = s & steep & (y > 0.0) & (y < 1.0)
    flank_marks(t, f)
    stencil(t, f, "08", (y[f] - 0.195) * np.sign(x[f]), z[f] - 0.700, 0.150)
    glass(t, f, cab_window(t, f))
    f = s & (n[:, 2] > 0.35) & (y > 0.05) & (y < 0.80)
    m.seam(t, f, np.where(ax[f] > 0.235, y[f] - 0.315, 9), "vehicle")
    paint_face(t)
    m.coat(t, t["face"] & ~(n[:, 1] > 0.9) & (z > 0.50), "steel_dark", -20)
    m.coat(t, t["face"] & (z <= 0.50) & (n[:, 1] <= 0.3), "machinery", 6)
    f = t["face"] & (n[:, 1] > 0.3) & (z > 0.50)
    m.coat(t, f, "steel_dark", -14)
    # Steel: hatch on the roof, brackets, rail, collars of the pipe, back door.
    s = t["steel"]
    m.coat(t, s, "steel", -15)
    f = s & (n[:, 2] > 0.7) & (z > 0.94) & (y > 0.3)
    m.hatch(t, f, x[f], y[f], (-0.150, 0.150, 0.380, 0.690), 4, 0.03, seams="flap")
    m.vent(t, f, x[f], y[f], (-0.090, 0.090, 0.410, 0.500), 0.018, 0.014)
    f = s & (n[:, 1] < -0.8) & (y < -1.42)
    m.seam(t, f, np.where(z[f] < 0.665, ax[f] - 0.005, 9), "flap")
    m.vent(t, f, x[f], z[f], (-0.095, 0.095, 0.700, 0.800), 0.018, 0.014)
    # Container: end frames and side beams, paler ribs, a dark tank between them.
    s = t["frame"]
    ends = s & ((y < RIBS[0]) | (y > RIBS[1]))
    if FRAMES == "mustard":
        m.coat(t, s, "gdi_main", 8)
        m.coat(t, ends & (y > -0.5), "gdi_light", 4)
    else:
        m.coat(t, s, "steel", -15)
        m.retint(t, s, to=(94, 4))
    m.coat(t, ribs(t), "steel", -11)
    f = ends & steep
    m.seam(t, f, np.where(y[f] > -0.5, z[f] - 0.520, 9), "flap")
    emblem(t, f, (y[f] + 1.295) * np.sign(x[f]), z[f] - 0.655, 0.158)
    f = ends & top
    m.seam(t, f, np.where(y[f] < -0.5, ax[f] - 0.200, 9), "flap")
    s = t["tank"]
    m.coat(t, s, "machinery", -10)
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["rust"], (int(s.sum()), 3)), -10), 0.06 * step(0.54, 0.66, noise(p[s], (9, 9, 4), 4, 71)))
    sight_glasses(t)
    # Pipes: brown ribbed hose from the cab to the tank, burnt exhausts.
    s = t["rust"]
    m.coat(t, s, "machinery", 8)
    t.col[s] = mix(t.col[s], m.P["rust"], 0.28 + 0.27 * step(0.45, 0.65, noise(p[s], 12, 4, 74)))
    f = s & (ax < 0.2) & (z > 0.80)
    groove = step(0.13, 0.30, np.abs((y[f] / 0.036) % 1 - 0.5))
    m.darken(t, f, 17 * groove - 4)
    t.h[f] -= 0.007 * groove
    m.darken(t, s & (ax > 0.25) & (z > 1.06), 13)
    m.coat(t, t["dark"], "machinery", -2)
    # Lockers between the wheels and cheeks of the fork.
    s = t["ochre"]
    m.coat(t, s, "gdi_light", 2)
    f = s & steep
    band = np.where(y[f] > 0.6, step(0.172, 0.166, z[f]), step(0.215, 0.209, z[f]))
    m.stripes(t, f, y[f] + z[f], band, 0.105, 0.45)
    m.hatch(t, f, y[f], z[f], (-0.145, -0.015, 0.232, 0.338), 3, 0.02, seams="flap")
    # Cutter: bare steel, a toothed drum, a belt with cleats.
    m.coat(t, t["fork"], "steel", -13)
    s = t["roller"]
    m.coat(t, s, "steel_dark", -21)
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    s = t["belt"]
    m.coat(t, s, "rubber", -1)
    cleat = step(0.12, 0.22, np.abs(((z[s] - y[s]) * 0.7 / 0.055) % 1 - 0.5))
    m.darken(t, s, 14 * cleat - 6)
    t.h[s] -= 0.008 * cleat
    paint_wheels(t, lambda sel: m.coat(t, sel, "steel", -12))


def worn(t):
    """The docked harvester has no ribs and the container of the refineries no wheels, fork or cab: parts that are missing are left out."""
    import materials_gdi as g
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    steep = np.abs(t.n[:, 2]) < 0.35
    army = FRAMES == "mustard"
    for i, (part, low, k) in enumerate((("team", 0.5 * step(0.62, 0.42, z), 0.35), ("frame", step(1.0, 0.45, z), 1.0), ("ochre", 0.9 + 0 * z, 1.0))):
        if t[part].any() and (army or part != "frame"):
            g.hull_wear(t, t[part], 200 + 30 * i, np.clip(low[t[part]], 0, 1), k)
    for i, (part, under, k, long) in enumerate((("team", np.where(y < -0.5, 1.0, 0.80) - z, 0.15, 0.16), ("frame", 0.845 - z, 0.80 if army else 0.20, 0.24))):
        s = t[part] & steep
        if s.any():
            g.rain_runs(t, s, np.maximum(under[s], 0), k, 340 + 4 * i, long)
    along = np.where(np.abs(t.n[:, 2]) > 0.5, y, z)
    for i, (part, streak, dark) in enumerate((("steel", 0.30, 0.25), ("fork", 0.45, 0.35), ("rim", 0.30, 0.35), ("face", 0.3, 0.3))):
        if t[part].any():
            g.bare_steel(t, t[part], 360 + 15 * i, along[t[part]], streak, dark)
    # Ribs: rain runs off them to both sides.
    s = ribs(t)
    if s.any():
        g.bare_steel(t, s, 420, np.abs(x[s]) - z[s], 0.20, 0.20)
    s = t["frame"] & ~s
    if s.any() and not army:
        g.bare_steel(t, s, 435, z[s], 0.20, 0.22)
        leftovers(t, s)


MOUTH = ((-0.11, 0.955, 0.33, 0.08, 10), (0.12, 1.00, 0.25, 0.08, 9), (-0.29, 1.06, 0.24, 0.08, 10), (0.30, 1.05, 0.24, 0.08, 10), (0.33, 1.10, 0.09, 0.05, 4))


def worked(t, k=1.0):
    """Traces of the job: tusks rubbed bright, a dark mouth with some dust in the corners and a few heaps of crystals."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    y, z = t.p[:, 1], t.p[:, 2]
    s = t["fork"] & (y > 1.08)
    w = step(1.12, 1.36, y[s] + 0.12 * (noise(t.p[s], 22, 3, 75) - 0.5))
    t.col[s] = mix(t.col[s], rgb(168, 168, 164) * (0.80 + 0.4 * noise(t.p[s], (60, 6, 60), 3, 76))[:, None], 0.75 * w)
    film(t, t["roller belt"] | t["fork"] & (y < 1.02), k * 0.55, 700)
    s = t["tank"] & (t.glow.max(1) < 0.01) & (z < 0.62)
    film(t, s, k * 0.5, 720)
    s = t["steel"] & (t.n[:, 2] > 0.6) & (y < 0) & (y > -1.40) & (z < 0.56)
    film(t, s, k * 0.4, 730)
    splinters(t, t["roller belt"] | t["fork"] & (y < 1.13) & (z < 0.12), MOUTH, 700)


def exhaust_mouths(t):
    """The capped ends of the two pipes become openings: a scorched rim round a black hole."""
    import numpy as np
    from paint_lib import mix, rgb, step

    s = t["rust"] & (np.abs(t.p[:, 0]) > 0.25) & (t.p[:, 2] > 1.10) & (t.n @ np.array((0, -0.447, 0.894), np.float32) > 0.85)
    r = np.linalg.norm(np.stack([np.abs(t.p[s, 0]) - 0.318, t.p[s, 1] + 0.062, t.p[s, 2] - 1.150], 1), axis=1)
    hole = step(0.034, 0.028, r)
    t.col[s] = mix(mix(t.col[s], rgb(74, 66, 60), 0.7), rgb(9, 9, 9), hole)
    t.rough[s], t.metal[s] = 0.95, 0
    t.h[s] -= 0.008 * hole


def paint(t, variant, more=lambda t: None, metal="steel fork rim face"):
    """more: what the docked harvester has besides, painted before the wear."""
    import numpy as np

    def all_of_it(t):
        layout(t)
        more(t)

    z, top = t.p[:, 2], t.n[:, 2] > 0.45
    team = t["team"] & (z > 0.478)
    tones = [(team & top, -1, 1.03), (team & ~top, -6, 1.04)]  # as light and strong as on the war factory and the Mammoth Tank
    painted = "team ochre"
    if FRAMES == "mustard":
        painted += " frame"
        tones.append((t["frame"] & ~ribs(t) & (z > 0.40), 3, 0.95))  # a step darker than the cab, which has to stand out
    else:
        metal += " frame"
    dress(t, all_of_it, painted, metal, worn, soiled, tones)
    joint(t, team, t["face"] | t["team"] & ~team & (t.p[:, 1] > -0.5), 30)
    worked(t)
    exhaust_mouths(t)


# --- Used by other assets that are not repainted yet: name and behaviour stay as they were.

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
