"""Nod Mobile Repair Vehicle, 1.72 m long and 1.4 m high. Front is +Y.

Shapes after Westwood's render: a wedge-nosed body between two long sponsons with red snouts, a flat wedge as turntable, two struts that rise
to the back into a shoulder under a red hood, from there stacked cylinders forward to a pair of big round-topped knee plates, and a forearm
with a claw and its bright welding lamp. Size, height of the arm and places of the owner's colour after the original voxel model (REPAIR,
0.059 m per voxel). Only Nod can build it, so it carries Nod's sign. The arm works in the clip `fire`, which the game plays for every repair."""
import math

from kit import bevelled, prune, ring, solid

NAME = "nod_mobile_repair_vehicle"
FOLDER, ART = "vehicles/nod", "vehicles/nod_mobile_repair_vehicle_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 31
PARTS = ["hull", "nose", "mesh", "sponson", "snout", "skirt", "track", "well", "wheel", "dome", "bezel", "lamp", "tail", "seat", "base",
         "strut", "ram", "rod", "drum", "hood", "boom", "tube", "knee", "fore", "claw", "weld"]

X0, X1 = 0.372, 0.572  # track
RUN = [(-0.560, 0.0), (0.400, 0.0), (0.560, 0.050), (0.735, 0.205), (0.745, 0.280), (0.690, 0.335), (-0.690, 0.335), (-0.765, 0.265), (-0.755, 0.170), (-0.660, 0.045)]
# Wheels: (y, height of the axle, radius).
WHEELS = {"front": (0.640, 0.232, 0.072), "w0": (0.360, 0.118, 0.086), "w1": (0.120, 0.118, 0.086), "w2": (-0.120, 0.118, 0.086), "w3": (-0.360, 0.118, 0.086),
          "rear": (-0.650, 0.205, 0.076)}
FOOT, SHOULDER, KNEE, WRIST = (0, 0.020, 0.800), (0, -0.590, 1.235), (0, 0.110, 1.290), (0, 0.320, 1.045)
RAM, PIN = (0, -0.310, 0.770), (0, -0.560, 1.195)  # foot of the ram in the wedge, its pin under the shoulder
GRIP = (0, 0.580, 1.020)  # root of the claw
CLAWS = {"claw_u": 90, "claw_r": -25, "claw_l": 205}
SKIRT = [(-0.790, 0.455), (-0.835, 0.330), (-0.760, 0.215), (-0.560, 0.180), (-0.500, 0.215), (-0.290, 0.215), (-0.240, 0.165), (-0.050, 0.215), (0.050, 0.215), (0.240, 0.165),
         (0.300, 0.215), (0.450, 0.235), (0.560, 0.330), (0.520, 0.445), (0.330, 0.480), (-0.690, 0.480)]


def half(points):
    """Symmetric outline from its right half, bottom to top."""
    return points + [(-x, z) for x, z in reversed(points)]


def side(b):
    """Right side: track, wheels, sponson with its snout, armour over the track."""
    mid_y, mid_z = 0.0, 0.17
    inner = [(y - math.copysign(0.034, y - mid_y), z - math.copysign(0.030, z - mid_z)) for y, z in RUN]
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    b.loft([put(RUN, X0), put(RUN, X1), put(inner, X1), put(inner, X1 - 0.075)], ["track", "track", "well"], top="well")

    def box(y, z0, z1, x0=0.285, x1=0.612, c=0.034):
        return ring(y, [(x0, z0), (x1, z0), (x1, z1 - c), (x1 - c, z1), (x0, z1)])

    rows = [box(-0.858, 0.340, 0.462, x1=0.590), box(-0.800, 0.320, 0.520), box(0.150, 0.320, 0.520), box(0.440, 0.330, 0.482)]
    b.loft(rows, "sponson", cap=False)
    # Snout: falls to a blunt tip, further forward on its inner side, as in the render.
    tip = ring(0, [(0.292, 0.268), (0.600, 0.268), (0.600, 0.300), (0.580, 0.322), (0.292, 0.330)])
    tip = [(x, 0.862 - 0.17 * (x - 0.29), z) for x, _, z in tip]
    b.loft([box(0.440, 0.330, 0.482), box(0.700, 0.300, 0.408), tip], "snout", floor=False)
    with solid(b):
        out = [(y * 0.988, 0.33 + (z - 0.33) * 0.93) for y, z in SKIRT]
        b.loft([[(0.560, y, z) for y, z in SKIRT], [(0.618, y, z) for y, z in SKIRT], [(0.634, y, z) for y, z in out]], "skirt")
    b.box((0.455, -0.862, 0.402), (0.150, 0.022, 0.044), "tail", floor=True)


def hull(b):
    rows = [(-0.845, half([(0.240, 0.230), (0.265, 0.360), (0.195, 0.500)])), (-0.730, half([(0.290, 0.135), (0.290, 0.500), (0.205, 0.605)])),
            (0.130, half([(0.290, 0.135), (0.290, 0.500), (0.205, 0.605)])), (0.300, half([(0.290, 0.135), (0.290, 0.470), (0.190, 0.565)]))]
    b.loft([[(x, y, z) for x, z in reversed(o)] for y, o in rows], "hull", cap=False)
    rows = [rows[-1], (0.660, half([(0.262, 0.190), (0.268, 0.340), (0.150, 0.432)])), (0.800, half([(0.200, 0.250), (0.205, 0.310), (0.120, 0.350)]))]
    b.loft([[(x, y, z) for x, z in reversed(o)] for y, o in rows], "nose", floor=False)
    b.box((0, -0.848, 0.350), (0.330, 0.030, 0.150), "mesh", floor=True)
    # Round work lamp on the bow, on the left as in the render.
    with b.at(loc=(0.075, 0.455, 0.490), rot=(-19, 0, 0)):
        b.lathe((0, 0, 0), [(0.085, 0.0, "bezel"), (0.082, 0.036, "bezel"), (0.068, 0.040, "dome"), (0.048, 0.070, "dome"), (0, 0.082, "dome")], 12)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Headlight in the corner of the raised deck, two bars of light in its glass.
            b.loft([ring(0.150, [(0.170, 0.500), (0.292, 0.500), (0.292, 0.560), (0.262, 0.610), (0.170, 0.610)]),
                    ring(0.262, [(0.170, 0.490), (0.292, 0.490), (0.292, 0.548), (0.262, 0.594), (0.170, 0.594)])], "bezel", top="lamp")
            side(b)
    b.lathe((0, -0.190, 0), [(0.190, 0.600, "seat"), (0.190, 0.640, "seat"), (0, 0.640, "seat")], 16)


def base(b):
    """Flat wedge on the turntable: the owner's colour above, dark below, a channel for the arm in its middle."""
    for s in (-1, 1):
        with b.at(mirror=s < 0), solid(b):
            def cut(y, x1, z0, zm, z1, x2):
                return ring(y, [(0.0, z0), (x1 - 0.03, z0), (x1, zm), (x2, z1), (0.088, z1), (0.088, zm), (0.0, zm)])

            b.loft([cut(-0.565, 0.120, 0.755, 0.765, 0.780, 0.110), cut(-0.430, 0.205, 0.668, 0.735, 0.808, 0.160), cut(0.020, 0.212, 0.635, 0.715, 0.795, 0.165),
                    cut(0.300, 0.150, 0.640, 0.668, 0.692, 0.130)], "base")


def mast(b):
    """Two struts from the front of the wedge up to the shoulder, the hood."""
    _, y, z = FOOT
    _, u, w = SHOULDER
    with solid(b):
        for s in (-1, 1):
            line = [(y - 0.040, z - 0.060), (y + 0.060, z - 0.030), (y + 0.030, z + 0.050), (u + 0.090, w + 0.040), (u, w + 0.085), (u - 0.085, w + 0.030), (u - 0.070, w - 0.080), (u + 0.020, w - 0.095)]
            b.prism([(s * 0.082, a, c) for a, c in line], [(s * 0.134, a, c) for a, c in line], "strut", floor=True)
    b.tube([(-0.166, u, w), (0.166, u, w)], 0.066, 12, "drum", cap=True)
    hood = [(u - 0.165, w + 0.010), (u - 0.105, w - 0.045), (u + 0.285, w + 0.060), (u + 0.315, w + 0.105), (u + 0.130, w + 0.195), (u - 0.040, w + 0.215), (u - 0.130, w + 0.150)]
    with solid(b):
        shrink = [(u + 0.05 + (a - u - 0.05) * 0.84, w + 0.06 + (c - w - 0.06) * 0.74) for a, c in hood]
        b.loft([[(x, a, c) for a, c in o] for x, o in ((-0.150, shrink), (-0.092, hood), (0.092, hood), (0.150, shrink))], "hood")


def on_ram(v):
    """Point on the axis of the ram, v metres from its foot, at rest."""
    long = math.dist(RAM, PIN)
    return tuple(a + (c - a) * v / long for a, c in zip(RAM, PIN))


def ram(b):
    b.tube([on_ram(0.0), on_ram(0.270)], 0.044, 8, "ram", cap=True)


def rod(b):
    b.tube([on_ram(0.010), PIN], 0.026, 6, "rod", cap=True)


def boom(b):
    """Upper arm: housing, two stacked cylinders with bright rods."""
    from asset_lib import rect_y

    _, u, w = SHOULDER
    _, y, z = KNEE
    tilt = (z - w) / (y - u)
    at = lambda v, up=0.0: w + (v - u) * tilt + up  # noqa: E731
    b.loft([rect_y(0, v, at(v), 0.072, h, 0.018) for v, h in ((u + 0.02, 0.070), (-0.230, 0.078))], "boom")
    for up, r in ((0.040, 0.046), (-0.042, 0.040)):
        b.tube([(0, -0.250, at(-0.25, up)), (0, -0.070, at(-0.07, up))], r, 9, "tube", cap=True)
        b.tube([(0, -0.075, at(-0.075, up)), (0, y, at(y, up * 0.8))], 0.028, 7, "rod")


def knee(b):
    """Two big plates with round tops, falling forward to the wrist; forearm between them."""
    _, y, z = KNEE
    _, u, w = WRIST
    line = [(y - 0.105, z - 0.040), (y - 0.112, z + 0.045), (y - 0.075, z + 0.110), (y - 0.005, z + 0.138), (y + 0.065, z + 0.112), (y + 0.120, z + 0.040), (u + 0.050, w + 0.045), (u + 0.052, w - 0.025),
            (u + 0.005, w - 0.055), (u - 0.060, w - 0.040)]
    for s in (-1, 1):
        a, c = sorted((s * 0.048, s * 0.112))
        bevelled(b, line, "x", a, c, "knee", cut=0.016, inset=0.018)
    b.tube([(-0.128, y, z), (0.128, y, z)], 0.050, 10, "drum", cap=True)
    b.tube([(-0.122, u, w), (0.122, u, w)], 0.030, 8, "drum", cap=True)


def tool(b):
    from asset_lib import rect_y

    _, y, z = WRIST
    _, u, w = GRIP
    b.loft([rect_y(0, y - 0.030, z, 0.044, 0.046, 0.014), rect_y(0, y + 0.110, z - 0.008, 0.054, 0.054, 0.016), rect_y(0, y + 0.170, z - 0.014, 0.040, 0.040, 0.012)], "fore", floor=False)
    b.tube([(0, y + 0.160, z - 0.014), (0, u - 0.030, w), (0, u - 0.028, w), (0, u + 0.012, w)], [0.030, 0.030, 0.052, 0.052], 10, "drum", cap=True)
    # Welding lamp above the forearm.
    b.tube([(0, y + 0.050, z + 0.076), (0, y + 0.165, z + 0.076)], [0.034, 0.046], 9, "fore", cap=False)
    b.tube([(0, y + 0.165, z + 0.076), (0, y + 0.188, z + 0.076)], [0.046, 0.026], 9, "weld", cap=True)


def claw(b, angle):
    """Curved finger: from the root outwards, then inwards to its point."""
    _, u, w = GRIP
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    rows = []
    for v, r, thick, wide in ((-0.010, 0.022, 0.024, 0.030), (0.052, 0.094, 0.026, 0.033), (0.138, 0.098, 0.022, 0.030), (0.205, 0.040, 0.009, 0.014)):
        rows.append([(c * (r + i * thick) - s * j * wide, u + v, w + s * (r + i * thick) + c * j * wide) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    with solid(b):
        b.loft(rows, "claw", floor=False)


def shape(b, variant):
    b.bone = "hull"
    hull(b)
    base(b)
    for name, (y, z, r) in WHEELS.items():
        b.bone = name
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                with b.at(loc=(X1 - 0.076, y, z), rot=(0, 90, 0)):
                    b.lathe((0, 0, 0), [(r, 0.0, "wheel"), (r, 0.058, "wheel"), (r * 0.55, 0.046, "wheel"), (0, 0.060, "wheel")], 12)
    for name, build in (("mast", mast), ("ram", ram), ("rod", rod), ("boom", boom), ("knee", knee), ("tool", tool)):
        b.bone = name
        build(b)
    for name, angle in CLAWS.items():
        b.bone = name
        claw(b, angle)
    prune(b, keep=tuple(WHEELS) + ("mast", "ram", "rod", "boom", "knee", "tool", *CLAWS), turns=24, ups=(8, 30, 60))


def root(angle):
    return (0.020 * math.cos(math.radians(angle)), GRIP[1], GRIP[2] + 0.020 * math.sin(math.radians(angle)))


JOINTS = {"hull": (None, (0, 0, 0.2)), **{n: (None, (0, y, z)) for n, (y, z, r) in WHEELS.items()},
          "mast": ("hull", FOOT), "ram": ("hull", RAM), "rod": ("mast", PIN), "boom": ("mast", SHOULDER), "knee": ("boom", KNEE), "tool": ("knee", WRIST), **{n: ("tool", root(a)) for n, a in CLAWS.items()}}


def arm(mast, boom, knee, tool, grip, turn=0.0):
    """Degrees, positive is up. grip: how far the claw opens."""
    pose = {"mast": ((0, 0, 0), (mast, 0, 0)), "boom": ((0, 0, 0), (boom, 0, 0)), "knee": ((0, 0, 0), (knee, 0, 0)), "tool": ((0, 0, 0), (tool, 0, turn))}
    # The ram follows the shoulder: its foot stays in the wedge, its rod slides out.
    c, s = math.cos(math.radians(mast)), math.sin(math.radians(mast))
    v, w = PIN[1] - FOOT[1], PIN[2] - FOOT[2]
    now = math.atan2(FOOT[2] + v * s + w * c - RAM[2], FOOT[1] + v * c - w * s - RAM[1])
    turn_ram = math.degrees(now - math.atan2(PIN[2] - RAM[2], PIN[1] - RAM[1]))
    pose["ram"], pose["rod"] = ((0, 0, 0), (turn_ram, 0, 0)), ((0, 0, 0), (turn_ram - mast, 0, 0))
    for name, a in CLAWS.items():
        pose[name] = ((0, 0, 0), (grip * math.sin(math.radians(a)), 0, -grip * math.cos(math.radians(a))))
    return pose


def rename():
    """The engine's importer reads name endings: a mesh called `..._vehicle` becomes a VehicleBody3D and loses its skeleton,
    and then no clip plays in the game. make.py names the mesh after the asset, so it gets another name before the export."""
    import bpy

    if NAME in bpy.data.objects:
        bpy.data.objects[NAME].data.name = bpy.data.objects[NAME].name = "body"


def idle(t):
    rename()
    a = math.tau * t
    return {"hull": ((0, 0, 0.0012 * math.sin(16 * a)), (0, 0.06 * math.sin(12 * a), 0)),
            **arm(0.5 * math.sin(a), 0.8 * math.sin(a + 0.8), 1.2 * math.sin(a + 1.6), 1.5 * math.sin(a + 2.2), 3 + 3 * math.sin(a))}


def move(t):
    """6 turns of the road wheels in 0.9 s, 3.6 m/s."""
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.004 * math.sin(3 * a)), (0.5 * math.sin(2 * a), 0.3 * math.sin(3 * a + 1), 0)),
            **arm(0.4 * math.sin(2 * a - 0.6), 0.6 * math.sin(2 * a - 1.0), 0.5 * math.sin(2 * a - 1.4), 0.5 * math.sin(2 * a - 1.8), 0)}
    for name, (_, _, r) in WHEELS.items():
        pose[name] = ((0, 0, 0), (-360 * (6 if name[0] == "w" else 7) * t, 0, 0))
    return pose


def fire(t):
    """Rises, stretches out over the bow and comes down in front of it, grips and welds in three short strokes, and folds up again."""
    from buildup_poses import ramp

    k = ramp(t, 0, 0.24, "smooth") * (1 - ramp(t, 0.76, 1, "smooth"))
    on = ramp(t, 0.20, 0.26) * (1 - ramp(t, 0.72, 0.78))
    work, grip = on * math.sin(math.tau * 9 * t), 26 * k * abs(math.cos(math.tau * 1.5 * (t - 0.24) / 0.52)) if t > 0.24 else 26 * k
    return {"hull": ((0, 0, -0.004 * k), (-0.6 * k, 0, 0)), **arm(-42 * k, 10 * k + 0.4 * work, 50 * k + 0.6 * work, -68 * k + 1.5 * work, grip, 3 * on * math.sin(math.tau * 4 * t))}


CLIPS = {"idle": (4.0, idle), "move": (0.9, move), "fire": (2.0, fire)}


# Paint helpers of the Nod vehicles, first written for the Tick Tank; own copies, so that a change there does not change this model.
def bolts(t, sel, u, v, places, r=0.011):
    """Bolt heads: u, v: metres in the plane of the face; places: [(u, v)]."""
    import materials as m
    import numpy as np
    from paint_lib import step

    d = np.min([np.hypot(u - a, v - c) for a, c in places], axis=0)
    m.darken(t, sel, 9 * step(1.7 * r, 1.1 * r, d) - 24 * step(r, 0.7 * r, d))
    t.h[sel] += 0.004 * step(r, 0.6 * r, d)


def skin(t, sel, name="machinery", tone=0.0, seed=0, wear=1.0, rain=1.0, rust=0.0, cast=(285, 1.5), black=False, brushed=1.0):
    """Calm paint for the plates of a vehicle: one even tone without clouds, brushed grain, thin runs down the sides; bare metal only in small
    hard-edged chips and short scratches along the edges, in some places. wear, rain, rust: 0 to 1 and a little more. cast: hue and C of the
    grey; the sun of the game adds the yellow. brushed: strength of the grain; black: half metal, so that the sky does not lift the darkest plates."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    p, d, up = t.p[sel], m.edge_distance(t)[sel], np.abs(t.n[sel, 2])
    u, v = m.flat(t, sel)
    zero = 0 * u + 3.1 * seed
    grain = 0.55 * (noise(p, 62, 2, 401) - 0.5) + 0.45 * (noise(np.stack([u * 9, v * 110, zero], 1).astype(np.float32), 1.0, 2, 402) - 0.5)
    grain = brushed * grain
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


def owner_field(t, sel, d, *args, over=0.0025, **k):
    """enamel() where d < 0, with a smooth edge: d is the distance in metres outside of it, one value for each texel of sel. What lies there
    already stays beside it. The owner's mask reaches `over` metres over that dark paint, else a pale line shows where the blurred mask only half
    covers the pale paint."""
    import numpy as np
    from paint_lib import mix, step

    index = np.flatnonzero(sel)[d < 0.004]
    inside = np.zeros(len(sel), bool)
    inside[index] = True
    before = [a[index].copy() for a in (t.col, t.rough, t.metal, t.ao, t.h)]
    enamel(t, inside, *args, **k)
    w = step(-0.008, -0.001, d[d < 0.004])
    for a, old in zip((t.col, t.rough, t.metal, t.ao, t.h), before):
        a[index] = mix(a[index], old, w)
    near = (d > -0.008) & (d < 2 * over)
    beside = np.flatnonzero(sel)[near]
    t.team[beside] = np.where(d[near] < 0, 1, step(2 * over, 0.0, d[near]))  # fades out, else its end is a row of dots


def cover(t, dark, reach=0.014):
    """The owner's mask runs on over dark paint that touches the owner's colour across a fold, for the same reason as in owner_field()."""
    import numpy as np
    from scipy.spatial import cKDTree

    index = np.flatnonzero(dark & (t.team < 0.05))
    near, _ = cKDTree(t.p[t.team > 0.9]).query(t.p[index], distance_upper_bound=reach)
    t.team[index[near < reach]] = 1


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    top = n[:, 2] > 0.6
    flank = np.abs(n[:, 0]) > 0.6

    # Body near black, armour over the tracks dark steel, the arm in lighter steel: it must stand out from the deck below it.
    skin(t, t["hull"], "machinery", -8, 1, wear=0.7, black=True)
    skin(t, t["nose"], "machinery", -4, 2, wear=0.9, black=True)
    skin(t, t["sponson"], "machinery", -3, 3, wear=0.6)
    skin(t, t["skirt"], "nod_light", 0, 4, wear=0.9, rust=0.45, brushed=0.5)
    skin(t, t["bezel seat tail"], "machinery", -8, 5, wear=0.4, black=True)
    skin(t, t["base"], "machinery", -8, 6, wear=0.4, black=True)
    skin(t, t["strut"], "nod_main", 4, 7, wear=0.9, rust=0.20)
    skin(t, t["boom fore"], "machinery", 2, 8, wear=0.8)
    skin(t, t["knee"], "nod_main", 8, 9, wear=1.0, rust=0.15)
    skin(t, t["drum ram tube"], "steel_dark", -10, 10, wear=0.5)
    skin(t, t["rod"], "steel_light", -4, 11, wear=0.0, rain=0.0)
    skin(t, t["claw"], "steel_dark", 4, 12, wear=0.9)
    skin(t, t["hood"], "machinery", -8, 13, wear=0.0, black=True)

    # Joints of the hull: across the nose, across the deck, a flap over the engine; of the skirts: one strong upright one and two faint ones.
    s = t["nose"] & (n[:, 2] > 0.3)
    m.seam(t, s, np.where(ax[s] < 0.20, np.abs(y[s] - 0.640), 9), "vehicle")
    s = t["hull"] & (n[:, 2] > 0.4)
    m.hatch(t, s, ax[s], y[s], (-0.150, 0.150, -0.700, -0.440), 3, 0.03, seams="flap")
    s = t["skirt"] & flank
    m.seam(t, s, y[s] + 0.120, "vehicle")
    m.darken(t, s, 6 * step(0.007, 0.003, np.minimum(np.abs(y[s] - 0.250), np.abs(y[s] + 0.500))))
    # Knee: the pin sits in a dark ring.
    s = t["knee"] & flank
    r = np.hypot(y[s] - KNEE[1], z[s] - KNEE[2])
    m.darken(t, s, 18 * step(0.012, 0.005, np.abs(r - 0.066)))
    m.seam(t, s, np.where(r > 0.08, np.abs((y[s] - KNEE[1]) * 0.45 - (z[s] - KNEE[2]) - 0.125), 9), "flap")
    dark = t["hull nose sponson skirt bezel seat tail base strut boom fore knee drum ram tube"]
    m.finish(t, dark, 0.35)
    t.metal[t["drum ram tube claw rod"]] = 0.3
    s = t["skirt"] & (n[:, 2] > 0.3)  # their upper rim faces the sky and would shine as a pale line
    m.darken(t, s, 13)
    t.rough[s] = 0.85
    s = t["claw rod drum"]
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    s = t["skirt"] & flank
    bolts(t, s, y[s], z[s], [(c + d, 0.432) for c in (0.250, -0.120, -0.500) for d in (-0.045, 0.045)])

    # Tracks and wheels.
    s = t["track"]
    belt(t, s, round_the(RUN, y[s], z[s]), ax[s] - (X0 + X1) / 2, mud=0.5, bars=0.45, tone=-8)
    skin(t, t["well"], "machinery", -14, 14, wear=0.0, rain=0.0, black=True)
    s = t["wheel"]
    skin(t, s, "machinery", -2, 15, wear=0.0, rain=0.0)
    t.ao[s] = np.maximum(t.ao[s], 0.8)
    names = list(WHEELS.values())
    d = np.stack([np.hypot(y[s] - wy, z[s] - wz) for wy, wz, _ in names])
    k = d.argmin(0)
    r = d.min(0) / np.array([w[2] for w in names])[k]
    a = np.degrees(np.arctan2(z[s] - np.array([w[1] for w in names])[k], y[s] - np.array([w[0] for w in names])[k]))
    m.darken(t, s, 16 * step(0.76, 0.84, r) + 14 * step(0.10, 0.06, np.abs(r - 0.42)) - 8 * step(0.30, 0.24, r))
    m.darken(t, s, 14 * step(0.11, 0.07, np.hypot(r - 0.62, ((a / 72) % 1 - 0.5) * 72 / 57.3 * 0.62)))
    # Dust and mud from below.
    s = t["skirt hull nose snout"]
    w = 0.45 * step(0.34, 0.12, z[s] + 0.20 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(92, 74, 48), w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)

    # The owner's colour: snouts, the tops of the sponsons round a dark inlay, the upper side of the turntable wedge, the hood.
    enamel(t, t["snout"], 10, 1, chips=0.8, cuts=0.6)
    s = t["snout"] & (n[:, 2] > 0.2)
    m.seam(t, s, y[s] - 0.700, "flap")
    s = t["snout"]
    w = 0.40 * step(0.36, 0.27, z[s] + 0.10 * (noise(p[s], 11, 4, 45) - 0.5))
    t.col[s] = mix(t.col[s], rgb(80, 68, 52), w)
    s = t["sponson"] & (z > 0.430)  # ends behind the skirts, so that their edge cuts it off cleanly
    skin(t, s, "machinery", 5, 16, wear=0.3)
    d = np.where(top[s], m.box(ax[s], y[s], 0.332, 0.512, -0.700, 0.330, 0.05), -9.0)  # above 0 inside the dark inlay
    m.seam(t, s, np.where(d > 0.01, np.min([np.abs(y[s] - c) for c in (0.020, -0.360)], axis=0), 9), "flap")
    owner_field(t, s, d, 8, 2, chips=0.8, cuts=0.5)
    s = t["base"] & (n[:, 2] > 0.05) & (ax > 0.095)
    enamel(t, s, 8, 3, chips=0.7, cuts=0.4)
    cover(t, t["base"] & ~s)
    enamel(t, t["hood"], 11, 5, chips=0.8, cuts=0.6)
    t.ao[t["base"] & (ax < 0.090)] *= 0.6

    # Grille at the back: four black slots.
    s = t["mesh"]
    t.col[s], t.rough[s], t.metal[s] = rgb(84, 84, 87), 0.55, 0.3
    nod.nod_slot(t, s, ((z[s] / 0.034 + 0.5) % 1 - 0.5) * 0.034, 0.150 - ax[s], 0.011, 0.006)
    # The sign on the skirts, at the back where they are highest and calm.
    s = t["skirt"] & flank & (z > 0.20)
    sign(t, s, np.sign(x[s]) * (y[s] + 0.310), z[s] - 0.345, 0.190, worn=0.6, tone=200)

    # Lamps. Dome: milky glass, bright in the middle; headlights: two bars; the welding lamp is the brightest light of the vehicle.
    s = t["dome"]
    r = np.hypot(x[s] - 0.075, y[s] - 0.455)
    core = step(0.066, 0.020, r)
    t.col[s] = mix(np.broadcast_to(rgb(150, 150, 146), (len(r), 3)), rgb(255, 250, 236), core)
    t.glow[s], t.rough[s] = rgb(255, 244, 218) * (0.22 + 0.55 * core)[:, None], 0.25
    s = t["lamp"]
    d = np.maximum(np.abs(ax[s] - 0.226) - 0.046, np.abs(np.abs(z[s] - 0.542) - 0.017) - 0.009)
    core = step(0.001, -0.004, d)
    t.col[s] = mix(np.broadcast_to(rgb(24, 25, 30), (len(d), 3)), rgb(255, 250, 236), core)
    t.glow[s], t.rough[s] = rgb(255, 244, 218) * core[:, None], 0.25
    s = t["weld"]
    r = np.hypot(x[s], z[s] - WRIST[2] - 0.076)
    core = step(0.043, 0.030, r)
    t.col[s] = mix(np.broadcast_to(rgb(40, 46, 54), (len(r), 3)), rgb(240, 250, 255), core)
    t.glow[s], t.rough[s] = rgb(214, 236, 255) * core[:, None], 0.3
    s = t["tail"]
    d = np.maximum(np.abs(ax[s] - 0.455) - 0.062, np.abs(z[s] - 0.402) - 0.014)
    core = step(0.0, -0.006, d) * (n[s, 1] < -0.5)
    t.col[s], t.glow[s], t.rough[s] = mix(np.broadcast_to(rgb(28, 13, 12), (len(d), 3)), rgb(150, 20, 13), core), rgb(150, 16, 9) * core[:, None], 0.3
