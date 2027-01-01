"""Nod Subterranean APC, 2.5 m long. Front is +Y.

Size, side view and team areas after the original voxel model (SAPC, 0.059 m per voxel), roundness of the back and the long pods after the
original's sidebar picture, the only picture by Westwood: a drill with two toothed threads around a pale core, a hood in the owner's
colour with a periscope on its left, a smooth rounded shell of three large plates with a triangle of steps running down its end,
and on each side a black track under a leaf-shaped pod with three claws over it. In its flat back the ramp for the passengers."""
import math

from kit import prune, solid

NAME = "nod_subterranean_apc"
FOLDER, ART = "vehicles/nod", "vehicles/nod_subterranean_apc_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 32
PARTS = ["shell", "hood", "plate", "step", "mouth", "dark", "core", "thread", "pod", "claw", "track", "belly", "back", "ramp", "block", "glass", "hatch", "can", "lamp",
         "tail", "pipe"]

DRILL = (0, 0.600, 0.428)
LONG = 0.665
TURNS, SEGS = 1.55, 16  # of each of the two threads; teeth are two steps long
# Back: (y, half of the width, height): one smooth shell that falls ever faster towards the rear.
BACK = [(0.240, 0.402, 0.785), (0.050, 0.420, 0.818), (-0.150, 0.431, 0.838), (-0.350, 0.436, 0.846), (-0.550, 0.434, 0.841), (-0.720, 0.427, 0.820), (-0.880, 0.411, 0.783),
        (-1.020, 0.390, 0.731), (-1.140, 0.365, 0.668), (-1.225, 0.340, 0.606)]
JOINTS_AT = (-0.225, -0.735)  # between its three plates
LOW = 0.36
CLAWS = ((-0.190, 0.046, 0.525), (-0.460, 0.060, 0.560), (-0.760, 0.060, 0.535))  # middle, half of the width, upper end
TRACK = [(-1.090, 0.0), (0.060, 0.0), (0.150, 0.085), (0.212, 0.250), (0.190, 0.390), (0.100, 0.440), (-1.080, 0.440), (-1.175, 0.380), (-1.200, 0.240), (-1.165, 0.085)]
LIGHT = (0.392, 0.452)
SIGN = (0.375, 0.445)


def core(h):
    return 0.226 - 0.355 * h


def edge(h):
    return 0.303 - 0.375 * h


def back(y):
    """Half of the width and height of the back at y."""
    for (ya, wa, ha), (yb, wb, hb) in zip(BACK, BACK[1:]):
        if y >= yb:
            break
    k = (y - ya) / (yb - ya)
    return wa + (wb - wa) * k, ha + (hb - ha) * k


def dome(half, high, low=LOW, count=18, square=2.6):
    """Section of the back, (x, z) from the right foot over the top to the left one, in equal steps."""
    fine = [(half, low)]
    for i in range(121):
        a = math.pi * i / 120
        c, s = math.cos(a), math.sin(a)
        fine.append((half * math.copysign(abs(c) ** (2 / square), c), low + (high - low) * (0.25 + 0.75 * s ** (2 / square))))
    fine.append((-half, low))
    way = [0.0]
    for p, q in zip(fine, fine[1:]):
        way.append(way[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    out, j = [], 0
    for i in range(count + 1):
        at = way[-1] * i / count
        while j < len(way) - 2 and way[j + 1] < at:
            j += 1
        k = (at - way[j]) / max(way[j + 1] - way[j], 1e-9)
        out.append((fine[j][0] + (fine[j + 1][0] - fine[j][0]) * k, fine[j][1] + (fine[j + 1][1] - fine[j][1]) * k))
    return out


def shell(b):
    """The back: one rounded shell from the hood to the rear wall. Its few large plates are only drawn."""
    b.loft([[(x, y, z) for x, z in dome(w, h)] for y, w, h in BACK], "shell", top="back", floor=False)


def steps(b):
    """The owner's colour on the end of the back: a triangle, narrow in front, in steps."""
    count = 6
    places = [-0.500 - 0.130 * i for i in range(count)] + [-1.285]

    def top(y):
        return back(max(y, -1.225))[1]

    for i, (y1, y0) in enumerate(zip(places, places[1:])):
        w1, w0 = 0.040 + 0.040 * i, 0.066 + 0.040 * i
        z1, z0 = top(y1 - 0.02) + 0.022, max(top(y) for y in (y0 + 0.001, y0 + 0.04, y0 + 0.08)) + 0.040
        z1, z0 = max(z1, z0 + 0.4 * (top(y1) - top(y0))), z0
        with solid(b):
            b.prism([(-w0, y0, z0 - 0.15), (w0, y0, z0 - 0.15), (w1, y1 + 0.02, z1 - 0.10), (-w1, y1 + 0.02, z1 - 0.10)],
                    [(-w0, y0, z0), (w0, y0, z0), (w1, y1, z1), (-w1, y1, z1)], "step", floor=True)


def drill(b):
    """Around +Y: a pale core and two threads whose edges are cut into teeth. Right-handed, so that it bores forwards when it turns."""
    b.bone = "drill"
    with b.at(loc=DRILL, rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.250, -0.02, "mouth"), (0.250, 0.040, "core"), (core(0.045), 0.045, "core"), (core(0.46), 0.46, "thread"), (0.084, 0.475, "thread"), (0.058, 0.560, "thread"),
                            (0.004, LONG, "thread")], 14)
        count = round(TURNS * SEGS)
        for start in (0, math.pi):
            rows = []
            for i in range(count + 1):
                h, a = 0.075 + 0.400 * i / count, start + math.tau * i / SEGS
                fade = min(1, (i + 0.4) / 2, (count - i + 0.8) / 2)
                r = core(h) + (edge(h) * (1.10 if i % 2 else 0.90) - core(h)) * fade
                rows.append([b.bm.verts.new((q * math.cos(a), q * math.sin(a), h + d)) for q, d in ((core(h - 0.045) - 0.006, -0.045), (r, -0.013), (r, 0.013), (core(h + 0.030) - 0.006, 0.030))])
            for p, q in zip(rows, rows[1:]):
                for j in range(3):
                    b.face((p[j], q[j], q[j + 1], p[j + 1]), "thread")
                    b._seam(p[j], q[j])
                b._seam(p[3], q[3])
            b.face(rows[0], "thread")
            b.face(rows[-1][::-1], "thread")
    b.bone = "hull"


def side(b):
    """Right side: track, pod, claws, side of the hood, headlight."""
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    b.loft([put(TRACK, 0.240), put(TRACK, 0.480)], "track", floor=True)

    def leaf(k, x):
        cy, cz = -0.520, 0.390
        line = [(-1.060, 0.195), (-0.060, 0.195), (0.105, 0.285), (0.170, 0.390), (0.060, 0.495), (-0.280, 0.590), (-0.800, 0.605), (-1.120, 0.520), (-1.195, 0.360)]
        return [(x - 0.22 * max(0, z - 0.42), cy + (y - cy) * (1 - (1 - k) * 0.5), cz + (z - cz) * k) for y, z in line]

    b.loft([leaf(1.0, 0.360), leaf(1.0, 0.468), leaf(0.80, 0.528)], "pod", floor=False)
    for y, w, high in CLAWS:
        line = [(0.550, 0.120, 0.7), (0.566, 0.180, 1.0), (0.564, 0.420, 1.0), (0.512, high, 0.55)]
        with solid(b):
            b.loft([[(x, y + w * k, z), (0.440, y + w * k, z), (0.440, y - w * k, z), (x, y - w * k, z)] for x, z, k in line], "claw")
    # Side of the hood: a thick plate that reaches down between drill and track.
    cheek = [(0.190, 0.262), (0.520, 0.290), (0.592, 0.372), (0.580, 0.560), (0.500, 0.640), (0.170, 0.640)]
    with solid(b):
        b.loft([put(cheek, 0.250), put(cheek, 0.436), put([(0.385 + (y - 0.385) * 0.93, 0.450 + (z - 0.450) * 0.92) for y, z in cheek], 0.452)], "plate", floor=False)
    x, z = LIGHT
    b.tube([(x, 0.480, z), (x, 0.640, z), (x, 0.672, z)], [0.050, 0.054, 0.050], 12, "can", cap=False)
    b.tube([(x, 0.672, z), (x, 0.674, z)], [0.050, 0.046], 12, "lamp", cap=True)
    b.box((0.292, -1.268, 0.590), (0.080, 0.034, 0.042), "tail", floor=True)
    b.tube([(0.165, -1.12, 0.205), (0.165, -1.262, 0.212)], 0.046, 10, "pipe", cap=True)


def shape(b, variant):
    b.bone = "hull"
    b.loft([[(0.245, y, z0), (-0.245, y, z0), (-0.245, y, 0.50), (0.245, y, 0.50)] for y, z0 in ((-1.180, 0.215), (-1.05, 0.130), (0.20, 0.130), (0.54, 0.185))], "belly")
    shell(b)
    # Mouth of the hood: a steel ring, dark inside, from which the drill comes.
    with b.at(loc=(0, 0.470, DRILL[2]), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.322, 0.0, "mouth"), (0.330, 0.150, "mouth"), (0.300, 0.172, "mouth"), (0.276, 0.172, "dark"), (0.250, 0.100, "dark"), (0.0, 0.100, "dark")], 20)
    with solid(b):
        rows = [[(x, y, z) for x, z in dome(w, h, 0.40, 14, 3.4)] for y, w, h in ((0.150, 0.436, 0.812), (0.430, 0.428, 0.798), (0.560, 0.390, 0.745), (0.612, 0.348, 0.716))]
        b.loft(rows, "hood", top="dark", floor=True)  # its front lies inside the mouth
    # Periscope on the left of the hood, hatch on the right.
    with solid(b):
        b.loft([[(-0.200 - h, y0, z), (-0.200 + h, y0, z), (-0.200 + h, y1, z), (-0.200 - h, y1, z)] for z, h, y0, y1 in
                ((0.690, 0.108, 0.270, 0.535), (0.850, 0.100, 0.280, 0.505), (0.890, 0.074, 0.305, 0.460))], "block", floor=True)
    with solid(b):
        b.loft([[(-0.200 - h, y, z), (-0.200 + h, y, z), (-0.200 + h, y + 0.03, z), (-0.200 - h, y + 0.03, z)] for z, h, y in ((0.778, 0.074, 0.492), (0.842, 0.070, 0.484))], "glass", floor=True)
    with b.at(loc=(0.165, 0.320, 0.782), rot=(-3, 0, 0)):
        b.lathe((0, 0, 0), [(0.094, 0.0, "hatch"), (0.090, 0.034, "hatch"), (0.070, 0.044, "hatch"), (0, 0.044, "hatch")], 12)
    # Flat back wall: a thick frame, the ramp set into it, its hinge below.
    x0, z0, z1, y = 0.340, 0.262, 0.570, -1.280
    rim = lambda d, y: [(x0 - d, y, z0 + d), (-x0 + d, y, z0 + d), (-x0 + d, y, z1 - d), (x0 - d, y, z1 - d)][::-1]  # noqa: E731
    with solid(b):
        b.loft([rim(0, -1.14), rim(0, y), rim(0.052, y), rim(0.060, y + 0.036)], "back", top="ramp", floor=True)
    b.tube([(0.235, y - 0.004, z0 + 0.022), (-0.235, y - 0.004, z0 + 0.022)], 0.034, 8, "hatch", cap=True)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            side(b)
    steps(b)
    drill(b)
    # Also what is seen when the nose comes out of the ground (negative heights).
    prune(b, keep=("drill", "step"), turns=24, ups=(-32, 8, 30, 60))


JOINTS = {"hull": (None, (0, 0, 0.30)), "drill": ("hull", DRILL)}


def idle(t):
    return {"hull": ((0, 0, 0.0012 * math.sin(math.tau * 9 * t)), (0, 0.08 * math.sin(math.tau * 7 * t), 0))}


def move(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.004 * math.sin(3 * a)), (0.40 * math.sin(2 * a), 0.35 * math.sin(3 * a + 1), 0)), "drill": ((0, 0, 0), (0, 360 * t, 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.7, move)}


# --- Paint.

def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from nod_devils_tongue import cutter, knocks
    from nod_tick_tank import belt, bolts, enamel, lens, round_the, sign, skin
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    flank = np.abs(n[:, 0]) > 0.6

    # --- Shell: lead grey, brushed towards the back, three large plates with fine joints.
    s = t["shell"]
    ys, zs = y[s], z[s]
    skin(t, s, "nod_main", 1, 1, wear=0.0, rain=0.0, cast=(285, 1.8))
    around = np.arctan2(zs - 0.40, x[s])
    grain = noise(np.stack([around * 12, ys * 1.5, 0 * ys], 1).astype(np.float32), 1.0, 4, 502) - 0.5
    fine = noise(np.stack([around * 45, ys * 2.6, 0 * ys], 1).astype(np.float32), 1.0, 3, 503) - 0.5
    plate = sum((ys < c).astype(float) for c in JOINTS_AT)
    m.darken(t, s, 11 * grain + 5 * fine + 2.5 * (plate == 1) - 1.5 * (plate == 2))
    # The light runs along both shoulders and falls off towards the pods, so that the curve reads from above as well.
    nz = n[s, 2]
    m.darken(t, s, -9 * step(0.45, 0.70, nz) * step(0.97, 0.82, nz) + 8 * step(0.45, 0.05, nz))
    # A few long scratches from the way through the ground.
    cut = step(0.70, 0.74, noise(np.stack([around * 30, ys * 1.3, 0 * ys], 1).astype(np.float32), 1.0, 2, 511)) * step(0.50, 0.62, noise(p[s], 3.5, 3, 512))
    m.darken(t, s, -12 * cut)
    # Joints: two across, one along each shoulder; faint.
    joint = np.minimum(np.min([np.abs(ys - c) for c in JOINTS_AT], axis=0), np.where(ys < JOINTS_AT[0], np.abs(np.abs(x[s]) - 0.86 * np.interp(-ys, [-b[0] for b in BACK], [b[1] for b in BACK])), 9))
    line = step(0.0075, 0.0030, joint)
    m.darken(t, s, 13 * line + 3 * step(0.030, 0.008, joint) - 6 * step(0.004, 0.0, np.abs(joint - 0.011)) * step(0.45, 0.6, noise(p[s], 7, 3, 504)))
    t.h[s] -= 0.003 * line
    # Dust and dull patches low at the back.
    dust = 0.35 * step(0.55, 0.72, noise(p[s], (5, 5, 9), 4, 505)) * step(0.72, 0.52, zs)
    t.col[s] = mix(t.col[s], rgb(104, 92, 76), dust)
    t.metal[s], t.rough[s] = 0.15, 0.44 + 0.16 * (grain + 0.5) + 0.2 * dust

    # --- Other plating.
    s = t["pod"]
    skin(t, s, "nod_main", 8, 3, rust=0.2, cast=(285, 1.6))
    crest = noise(np.stack([y[s] * 1.8, (z[s] - 0.10 * y[s]) * 30, np.sign(x[s])], 1).astype(np.float32), 1.0, 4, 506) - 0.5
    m.darken(t, s, 15 * crest)
    m.seam(t, s, z[s] - 0.405 - 0.05 * np.cos((y[s] + 0.5) * 2.2), "vehicle")
    m.darken(t, s, 8 * (z[s] < 0.40))
    skin(t, t["claw"], "machinery", -8, 4, wear=0.3, rust=0.25, black=True)
    skin(t, t["block mouth can"], "nod_dark", 0, 5, wear=1.2, rust=0.2)
    skin(t, t["hatch"], "nod_main", -4, 6)
    skin(t, t["back"], "nod_dark", 0, 7, rust=0.3)
    skin(t, t["ramp"], "nod_main", -6, 8, rust=0.3)
    skin(t, t["belly"], "nod_main", -4, 9, rust=0.4)
    skin(t, t["pipe"], "steel_dark", -6, 10, rust=0.6)
    s = t["ramp"]
    # Ramp: a frame, two stiffeners, treads as black slots.
    m.seam(t, s, np.min([np.abs(ax[s] - 0.105)], axis=0), "vehicle")
    m.darken(t, s, 12 * step(0.020, 0.006, np.minimum(0.280 - ax[s], np.minimum(z[s] - 0.322, 0.510 - z[s]))))
    s = t["hatch"] & (y > 0)
    r = np.hypot(ax[s] - 0.165, y[s] - 0.322)
    m.darken(t, s, 14 * step(0.007, 0.003, np.abs(r - 0.055)))
    bolts(t, s, x[s] - 0.165, y[s] - 0.322, [(0.034, 0.0), (-0.034, 0.0)], 0.009)
    s = t["mouth"] & (y > 0.63)
    a = np.degrees(np.arctan2(z[s] - DRILL[2], x[s]))
    m.darken(t, s, 12 * step(0.40, 0.45, np.abs((a / 30) % 1 - 0.5)))
    m.finish(t, t["shell pod claw block mouth can hatch back ramp belly pipe"], 0.35)

    # --- Drill: a bare pale core, dark threads whose teeth are ground bright.
    q = p - np.array(DRILL)
    h, rad = q[:, 1], np.hypot(q[:, 0], q[:, 2])
    s = t["core"]
    skin(t, s, "steel", -8, 11, wear=0.0, rain=0.0, cast=(80, 1.5))
    turned = np.arctan2(q[s, 2], q[s, 0])
    score = noise(np.stack([h[s] * 60, turned * 1.0, 0 * turned], 1).astype(np.float32), 1.0, 3, 507) - 0.5
    m.darken(t, s, 26 * score)
    t.col[s] = mix(t.col[s], rgb(86, 64, 42), 0.45 * step(0.56, 0.68, noise(p[s], 14, 4, 508)))
    t.metal[s], t.rough[s], t.ao[s] = 0.35, 0.5, np.maximum(t.ao[s], 0.75)
    s = t["thread"]
    out = np.where(h[s] > 0.478, 0.10 + 1.1 * (h[s] - 0.50) / (LONG - 0.50), (rad[s] - core(h[s])) / np.maximum(edge(h[s]) - core(h[s]), 0.02))
    cutter(t, s, np.clip(1.5 * out - 0.75, 0, 1), 1, tone=-15, earth=0.4)
    m.retint(t, s, strong=0.5)

    # --- Tracks: nearly black under the pods.
    s = t["track"]
    look = {"pitch": 0.085, "mud": 0.7, "bars": 0.55, "tone": -4}
    # Round both ends the links would draw a fan of lines on the sides: there they show only near the rim.
    ends = s & (np.abs(n[:, 0]) > 0.6) & ((y > 0.045) | (y < -1.075))
    belt(t, s & ~ends, round_the(TRACK, y, z)[s & ~ends], ax[s & ~ends] - 0.36, **look)
    belt(t, ends, np.full(ends.sum(), 0.0425), ax[ends] - 0.36, **look)
    m.darken(t, s, 8 * (np.abs(n[s, 0]) > 0.6))

    # --- The owner's colour.
    s = t["hood"]
    enamel(t, s, 5, 1, chips=0.0, cuts=0.6)
    knocks(t, s, [(0.330, 0.612, 0.640), (0.120, 0.612, 0.672), (0.330, 0.150, 0.760)], 0.075)
    m.seam(t, s, np.where(np.abs(n[s, 0]) < 0.8, np.abs(y[s] - 0.485), 9), "flap")
    m.seam(t, s, np.where(y[s] < 0.485, np.abs(ax[s] - 0.310), 9), "flap")
    s = t["plate"]
    enamel(t, s, 3, 2, chips=0.0)
    knocks(t, s, [(0.45, 0.580, 0.390), (0.45, 0.200, 0.270), (0.45, 0.510, 0.630)], 0.075, 1)
    bolts(t, s, y[s], z[s], [(0.225, 0.315), (0.225, 0.590), (0.485, 0.590), (0.530, 0.375)], 0.011)
    s = t["step"]
    enamel(t, s, 6, 3, chips=0.0)
    knocks(t, s, [(0.066, -0.630, 0.880), (0.190, -1.020, 0.780), (0.260, -1.285, 0.640)], 0.050, 2)
    m.darken(t, s, 6 * step(0.35, 0.55, noise(p[s], (9, 30, 9), 3, 509)) * (n[s, 2] > 0.6))

    # --- Black, glass, lamps, sign.
    skin(t, t["dark"], "machinery", -16, 12, wear=0.0, black=True)
    nod.nod_black(t, t["dark"], 0.8)
    s = t["glass"]
    gleam = step(0.004, 0.0, np.abs((x[s] + 0.200) * 0.6 + (z[s] - 0.812)) - 0.010)
    t.col[s] = mix(np.broadcast_to(rgb(16, 20, 27), (len(gleam), 3)), rgb(104, 122, 142), 0.8 * gleam)
    t.rough[s], t.metal[s] = 0.15, 0
    s = t["pipe"] & (n[:, 1] < -0.6)
    nod.nod_black(t, s, step(0.036, 0.030, np.hypot(ax[s] - 0.165, z[s] - 0.212)))
    s = t["plate"] & flank
    right = np.where(x[s] > 0, y[s] - SIGN[0], SIGN[0] - y[s])
    sign(t, s, right, z[s] - SIGN[1], 0.185, worn=0.6, tone=170)

    # Dust from below, on everything that stands low.
    s = t["pod claw belly plate back ramp mouth"]
    w = 0.42 * step(0.30, 0.04, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(92, 73, 48), w * (1 - 0.5 * t.team[s]))
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)

    s = t["lamp"]
    lens(t, s, np.hypot(ax[s] - LIGHT[0], z[s] - LIGHT[1]), 0.052)
    s = t["tail"]
    t.col[s], t.glow[s], t.rough[s] = rgb(128, 18, 12), rgb(105, 12, 7), 0.3
