"""Stealth Generator (NASTLH), 3x2 cells: a black ball full of circuits in a worn concrete socket, and three red
hoops over a segmented duct that curves away along +X. After the original sprite and Westwood's drawing."""
import math

from buildup_poses import Bone, mix, ramp, rise
from gdi_component_tower import dirt, grooves, prune, solid, torn, wounds

NAME = "nod_stealth_generator"
FOLDER, ART = "structures/nod", "structures/nod/nod_stealth_generator_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
# The ball is glossy metal: the normal compression makes its reflections blotchy.
HIGH_QUALITY = VARIANTS
PARTS = ["ball", "inner", "core", "socket", "collar", "dark", "steel", "team", "duct", "hole", "cap", "torn"]
BEVEL = 0.014
# The circuits swell and fade: 4 frames there and back, 2 ticks each.
CHASE = {"seconds": 0.8, "steps": 6, "row_delay": 1, "energy": 0.7, "warm": (0.8, 0.05, 0.02), "flash": (0.9, 0.09, 0.04), "pale": (0.8, 0.06, 0.03),
         "flare": (0.6, 0.03, 0.01), "deep": (0.45, 0.02, 0.01)}

AT, R, HEIGHT = (-1.92, 0.14), 0.90, 0.98
CENTER = (*AT, HEIGHT)
# Towards the camera; the front half of the ball closes from behind, over the top.
VIEW = math.radians(-45)
TAIL_Y = 0.56
HOOPS = (0.16, 1.24, 2.32)
# Pipe, duct and hoops are built straight along TAIL_Y and then laid on an arc: it leaves the socket at START with this
# heading and swings back to the camera's side, as in Westwood's plan.
START, HEADING, ARC = (-0.88, 0.44), math.radians(19), 5.1
MIDDLE = (START[0] + ARC * math.sin(HEADING), START[1] - ARC * math.cos(HEADING))
# Pattern on the ball, in degrees: it repeats four times around, one panel towards the camera.
TRACK, OUTER = 29.0, 37.0


def on_ball(turn, down, r=R):
    """Point on the ball: degrees around from the middle of the front panel, degrees down from the top."""
    a, d = VIEW + math.radians(turn), math.radians(down)
    n = (math.cos(a) * math.sin(d), math.sin(a) * math.sin(d), math.cos(d))
    return tuple(c + r * k for c, k in zip(CENTER, n)), n


def heading(x):
    return HEADING - (x - START[0]) / ARC


def bend(x, y=TAIL_Y):
    a, r = heading(x), ARC + y - TAIL_Y
    return MIDDLE[0] - r * math.sin(a), MIDDLE[1] + r * math.cos(a)


def half(b, sign, r, part, inside=False, rings=7, segs=28):
    """Half of the ball; its pole looks towards the camera or away from it."""
    with b.at(loc=CENTER, rot=(90 * sign, 0, 45)):
        line = [(r * math.cos(math.pi / 2 * k / rings), r * math.sin(math.pi / 2 * k / rings), part) for k in range(rings + 1)]
        line[-1] = (0.0, r, part)
        b.lathe((0, 0, 0), line[::-1] if inside else line, segs)


def arch(x, wide, high, y=TAIL_Y, n=12, square=2.5, foot=0.0):
    out = []
    for i in range(n + 1):
        a = math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((x, y - math.copysign(abs(c) ** (2 / square), c) * wide, foot + s ** (2 / square) * high))
    return out


def ball(b, damaged):
    b.bone = "ball rear"
    half(b, -1, R, "ball")
    half(b, -1, R * 0.95, "inner", True, 5, 20)
    b.bone = "core"
    b.lathe(CENTER, [(0.0, -0.24, "core"), (0.17, -0.17, "core"), (0.24, 0.0, "core"), (0.17, 0.17, "core"), (0.0, 0.24, "core")], 10)
    b.bone = "ball front"
    half(b, 1, R, "ball")


def socket(b, damaged):
    x, y = AT
    b.bone = "socket"
    # Slightly hollow flanks, a thick lip, then down into the dark around the ball.
    b.lathe((x, y, 0), [(1.29, 0.0, "socket"), (1.27, 0.04, "socket"), (1.14, 0.18, "socket"), (1.03, 0.35, "socket"), (0.955, 0.50, "socket"), (0.925, 0.53, "collar"),
                        (0.885, 0.53, "collar"), (0.865, 0.48, "dark"), (0.76, 0.30, "dark"), (0.45, 0.14, "dark")], 32)
    # Buttresses: the sprite shows one at the front.
    for k in range(6):
        with b.at(loc=(x, y, 0), rot=(0, 0, -45 + 60 * k)):
            b.prism([(1.10, -0.075, 0.0), (1.36, -0.065, 0.0), (1.36, 0.065, 0.0), (1.10, 0.075, 0.0)],
                    [(0.90, -0.045, 0.46), (1.01, -0.040, 0.44), (1.01, 0.040, 0.44), (0.90, 0.045, 0.46)], "socket", floor=False)
    # Nozzle for the duct.
    with b.at(loc=(x, y, 0), rot=(0, 0, 17)):
        with b.at(loc=(0.98, 0, 0.29), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.26, 0.0, "socket"), (0.26, 0.15, "socket"), (0.23, 0.18, "steel"), (0.185, 0.18, "steel"), (0.18, 0.13, "hole"), (0.0, 0.13, "hole")], 16)


def tail(b, damaged):
    from nod_hand_of_nod import strip

    count = len(b.bm.verts)
    straight(b, damaged, strip)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[count:]:
        v.co.x, v.co.y = bend(v.co.x, v.co.y)


def straight(b, damaged, strip):
    b.bone = "pipe"
    b.tube([(-0.88, TAIL_Y, 0.29), (-0.62, TAIL_Y, 0.29), (-0.36, TAIL_Y, 0.285), (-0.10, TAIL_Y, 0.28)], 0.165, 12, "dark")
    for px in (-0.60, -0.42, -0.24):
        with b.at(loc=(px, TAIL_Y, 0.288), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.165, -0.045, "dark"), (0.195, -0.03, "dark"), (0.195, 0.03, "dark"), (0.165, 0.045, "dark")], 12)
    for k, x in enumerate(HOOPS):
        hurt = damaged and k == 1
        b.bone = f"duct {k}"
        end = x + 0.80 if k < 2 else x + 0.10
        rows = [arch(a, 0.285 + e, 0.40 + e, n=10) for a, e in ((x - 0.18, 0.0), (end, 0.0))]
        with solid(b):
            b.loft(rows, "duct", floor=True)
        if k < 2:
            # Segments, and the black arch into the duct.
            for a in (0.36, 0.72):
                with solid(b):
                    b.loft([arch(x + a - 0.045, 0.30, 0.42, n=10), arch(x + a - 0.03, 0.325, 0.445, n=10), arch(x + a + 0.03, 0.325, 0.445, n=10), arch(x + a + 0.045, 0.30, 0.42, n=10)], "duct")
            line = [(x + 0.54 + 0.10 * c, z) for c, z in ((-1, 0.0), (1, 0.0), (1, 0.17), (0.6, 0.245), (0, 0.275), (-0.6, 0.245), (-1, 0.17))]
            b.slab([(pz, px) for px, pz in line[::-1]], "y", TAIL_Y - 0.325, TAIL_Y - 0.20, "hole")
            strip(b, [(px, TAIL_Y - 0.310, z) for px, z in (line[1:] + line[:1])], [(0, -1, 0)] * 7, 0.045, 0.045, "steel")
        else:
            b.bone = "cap"
            with solid(b):
                b.loft([arch(x + 0.05 + 0.50 * math.sin(a), 0.36 * math.cos(a) + 0.004, 0.46 * math.cos(a) + 0.004, n=10) for a in (0.0, 0.5, 0.85, 1.1, 1.32, 1.5)], "cap")
        # Hoop: a thick swelling shell that leans back a little, with a raised saddle.
        b.bone = f"hoop {k}"
        shell = [(-0.335, 0.335, 0.445), (-0.335, 0.395, 0.510), (-0.27, 0.435, 0.555), (0.0, 0.455, 0.585), (0.27, 0.435, 0.555), (0.335, 0.395, 0.510), (0.335, 0.335, 0.445)]
        rows = []
        for dx, w, h in shell:
            rows.append([(px + dx + 0.12 * (pz / 0.58) - 0.03, py, pz) for px, py, pz in arch(x, w, h, n=16)])
        with solid(b):
            b.loft(rows, "team", cap=False)
        for dx in (-0.19, 0.19):
            pts = [(px + dx + 0.12 * (pz / 0.58) - 0.03, py, pz) for px, py, pz in arch(x, 0.445, 0.570, n=16)][2:-2]
            strip(b, pts, [(0, py - TAIL_Y, pz * 0.6) for _, py, pz in pts], 0.075, 0.035, "team")
        with b.at(loc=(x + 0.09, TAIL_Y, 0.575)):
            if not hurt:
                b.box((0, 0, 0.02), (0.22, 0.26, 0.07), "team", taper=0.03)
        # Feet of the hoop.
        for s in (-1, 1):
            b.box((x - 0.02, TAIL_Y + s * 0.44, 0.045), (0.44, 0.13, 0.09), "steel", taper=0.025)


def shape(b, variant):
    from nod_hand_of_nod import rubble, wound

    damaged = variant == "damaged"
    ball(b, damaged)
    socket(b, damaged)
    tail(b, damaged)
    # The ball opens during the buildup; what hides in it has to stay.
    prune(b, ("inner", "core", "ball"))
    # So does the socket's floor: without it the ground shows through until the ball has grown.
    b.bone = "socket"
    turns = [2 * math.pi * k / 16 for k in range(16)]
    b.face([b.bm.verts.new((AT[0] + 0.62 * math.cos(a), AT[1] + 0.62 * math.sin(a), 0.07)) for a in turns], "dark")
    if damaged:
        at, n = on_ball(-4, 102)
        wound(b, at, 0.34, 0.16, ("ball",), 5, tuple(-k for k in n), (1, 1, 1.25))
        for turn, z, r, seed in ((-28, 0.43, 0.22, 3), (12, 0.46, 0.18, 8), (48, 0.30, 0.20, 4), (-75, 0.34, 0.24, 6)):
            a = VIEW + math.radians(turn)
            r0 = 1.29 - 0.69 * z
            wound(b, (AT[0] + r0 * math.cos(a), AT[1] + r0 * math.sin(a), z), r, 0.10, ("socket", "collar"), seed, (-math.cos(a), -math.sin(a), -0.25))
        wound(b, (*bend(HOOPS[1] + 0.08, TAIL_Y - 0.10), 0.56), 0.27, 0.13, ("team",), 7, (0, 0.15, -1), (1.0, 1.15, 1))
        b.bone = "socket"
        rubble(b, ((-2.75, -1.10, 0.20, "socket"), (-2.55, -1.30, 0.09, "socket"), (-1.70, -1.36, 0.13, "socket"), (-1.45, -1.50, 0.07, "socket"), (-0.75, 1.18, 0.12, "socket"),
                   (0.98, -0.16, 0.13, "duct"), (1.22, -0.06, 0.08, "team"), (1.45, -0.20, 0.06, "team"), (-0.62, -0.62, 0.08, "socket"), (-3.05, -0.72, 0.08, "socket")))


def lights(b, damaged):
    # Along the thick circuit lines right and left of each panel; all swell together, the ends a little later.
    for quarter in (0, 90, -90, 180):
        for turn in (TRACK, -TRACK):
            for k, down in enumerate((70, 84, 98, 112)):
                if damaged and quarter == 0 and turn < 0 and k > 1:
                    continue
                c, n = on_ball(quarter + turn, down, R + 0.004)
                up = on_ball(quarter + turn, down - 5)[0]
                # Thinner near the outline, where the ball gets dark.
                b.glow(c, n, 0.17 if quarter == 0 else 0.085, 0.44, (0, 1, 1, 0)[k], tuple(p - q for p, q in zip(up, c)))
    if damaged:
        for turn, down in ((-10, 96), (3, 108)):
            c, n = on_ball(turn, down, R - 0.03)
            b.glow(c, n, 0.34, 0.50, 1)


def buildup():
    zero = (0, 0, 0)

    def rear(f):
        """Swells in the socket. It must not come out of the ground: the terrain would fill the open half."""
        s = mix(0.48, 1, ramp(f, 2.4, 5.5, "smooth"))
        return (0, 0, -30.0 if f < 2.4 else -(HEIGHT - 0.12) * (1 - s)), 0, (s, s, s)

    def front(f):
        """The front half turns out of the rear one, over the top, and closes."""
        k = ramp(f, 4.5, 10, "smooth")
        at, _, (s, _, _) = rear(f)
        s *= 1.0 if k >= 1 else 0.982
        return at, -math.pi * (1 - k), (s, s, s)

    def core(f):
        s = max(0.05, ramp(f, 4, 7))
        return rear(f)[0], 0, (s, s, s)

    def slide(x, start, end, step=1.08):
        """Pushed out of the piece before it."""
        a = heading(x - step / 2)

        def pose(f):
            k = ramp(f, start, end, "smooth")
            s = mix(0.62, 1, k)
            return (-step * (1 - k) * math.cos(a), -step * (1 - k) * math.sin(a), 0 if f >= start else -30.0), 0, (1, s, s)

        return pose

    def wrap(start, end):
        """The hoop rises around the duct."""

        def pose(f):
            k = ramp(f, start, end, "smooth")
            return (0, 0, -0.72 * (1 - k)), 0, (1, 1, 1)

        return pose

    bones = {"socket": Bone(zero, rise(0.72, 1, 3.6)), "ball rear": Bone(CENTER, rear), "core": Bone(CENTER, core),
             "ball front": Bone(CENTER, front, axis=(math.sqrt(0.5), math.sqrt(0.5), 0.0)), "pipe": Bone((*START, 0), slide(-0.5, 5, 8.5, 0.5)),  # as the first duct, which hides its open end
             "cap": Bone((*bend(HOOPS[2]), 0), slide(HOOPS[2], 14, 17.5))}
    for k, x in enumerate(HOOPS):
        bones[f"duct {k}"] = Bone((*bend(x), 0), slide(x, 5 + 4.5 * k, 8.5 + 4.5 * k))
        bones[f"hoop {k}"] = Bone((*bend(x), 0), wrap(12 + 2 * k, 15 + 2 * k))
    return 19, bones


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p.T
    # ---- ball: polished gunmetal; the circuits are cut into it and glow dimly from their depth
    s = t["ball"]
    metal(t, s, rgb(56, 55, 57), 0.6, 0.26, 0.75)
    q = p[s] - np.array(CENTER, np.float32)
    turn = np.degrees(np.arctan2(q[:, 1], q[:, 0])) - math.degrees(VIEW)
    u = np.mod(turn + 45, 90) - 45
    side = np.abs(u)
    down = np.degrees(np.arccos(np.clip(q[:, 2] / np.linalg.norm(q, axis=1), -1, 1)))
    across = np.maximum(np.sin(np.radians(down)), 0.05)

    # Everything is a distance from a line in degrees, so that the light can fade out around it.
    def ring(at, wide, inner=-1.0):
        return np.maximum(np.abs(down - at) - wide, (inner - side) * across)

    def track(at, wide, lo, hi):
        return np.maximum(np.abs(side - at) * across - wide, np.maximum(lo - down, down - hi))

    # Rings, steps from the lowest ring into the lines beside each panel, and a few links as on a circuit board.
    link = np.abs(np.mod(turn + 15, 60) - 30) * across - 1.0
    far = np.min([ring(at, wide) for at, wide in ((8, 0.9), (16, 0.9), (24.5, 0.9), (33, 0.9), (42, 1.0), (54, 1.6))] +
                 [track(TRACK, 1.7, 61, 125), track(OUTER, 0.9, 66, 125), track(43.6, 0.9, 73, 125), ring(61, 0.9, TRACK - 1.9), ring(66.5, 0.8, OUTER - 1.0),
                  np.maximum(link, np.abs(down - 20.2) - 4.2), np.maximum(link, np.abs(down - 48) - 6)], axis=0)
    dots = np.hypot((np.mod(u + 4.5, 9) - 4.5) * across, np.mod(down - 67 + 4.0, 8) - 4.0) - 1.35
    dots = np.where((side < 23) & (down > 64) & (down < 112), dots, 9.0)
    lines, dots = step(0.25, -0.25, far), step(0.25, -0.25, dots)
    marks = np.maximum(lines, dots)
    # What the polish mirrors towards the game camera: dark ground below, a bright band over the horizon, a darker sky above,
    # and the sun overhead. Painted, as the game has little around the ball to mirror.
    # Towards the outline it gets black: a dark Fresnel, painted for the game's one camera, since a material does the opposite and
    # lights up there. Black and fully metallic mirrors nothing in the game; black without metal would still shine grey.
    eye = np.array((0.612372, -0.612372, 0.5), np.float32)
    out = q / np.linalg.norm(q, axis=1)[:, None]
    facing = out @ eye
    # Less behind the outline: that side shows only while the ball closes.
    rim = step(0.86, 0.24, facing) * (1 - 0.6 * step(-0.04, -0.40, facing))
    seen = 2 * (out @ eye)[:, None] * out - eye
    up = seen[:, 2]
    c = mix(rgb(26, 25, 25), rgb(56, 53, 50), step(-1.0, -0.2, up))
    c = mix(c, rgb(118, 117, 119), step(-0.42, 0.12, up))
    c = mix(c, rgb(52, 52, 56), step(0.12, 0.70, up))
    sun = np.array((-0.10, -0.42, 0.90), np.float32)
    shine = np.clip(seen @ (sun / np.linalg.norm(sun)), 0, 1)
    c = mix(c, rgb(192, 191, 194), 0.80 * shine ** 26 + 0.25 * shine ** 5)
    base = mix(t.col[s], c, 0.80)
    # A bright bevel along the cuts.
    base = mix(base, base * 1.3, step(1.1, 0.3, far) * (1 - marks))
    base = mix(base, rgb(3, 3, 4), rim)
    team_paint(t, s, 0.20, 5.0)
    t.col[s] *= (1 - 0.75 * rim)[:, None]
    t.col[s] = mix(base, t.col[s], marks)
    t.team[s] = marks
    t.metal[s] = mix(0.75 * (1 - marks), 1.0, rim)
    t.rough[s] = mix(mix(0.30 + 0.05 * (noise(p[s], 5, 3, 12) - 0.5), 0.95, rim), 0.8, marks)
    t.h[s] = -0.011 * marks
    ember = (0.75 + 0.35 * step(0.30, 0.70, noise(p[s], 2.5, 3, 16))) * (1 - 0.72 * rim)
    haze = np.exp(-np.maximum(far, 0) / 1.1) * (1 - lines)
    t.glow[s] = rgb(72, 3, 1) * ((lines + 0.6 * dots) * ember)[:, None] + rgb(18, 1, 0) * (haze * ember)[:, None]
    s2 = t["inner"]
    t.col[s2], t.glow[s2], t.rough[s2] = rgb(214, 128, 30), rgb(110, 48, 8), 0.6
    metal(t, t["core"], rgb(150, 128, 120), 0.5, 0.4, 0.5)
    # ---- socket: concrete with ochre stains and runs
    s = t["socket collar cap duct"]
    fine, big = noise(p[s], 28, 3, 6), noise(p[s], 2.6, 5, 5)
    c = mix(rgb(70, 69, 64), rgb(128, 126, 114), big)
    stain = step(0.50, 0.72, noise(p[s], (3.4, 3.4, 2.0), 5, 8) + 0.24 * step(0.45, 0.05, z[s]))
    c = mix(c, rgb(122, 92, 46), 0.65 * stain)
    runs = noise(p[s], (8, 8, 1.4), 4, 4)
    c = mix(c, rgb(34, 33, 30), 0.70 * step(0.46, 0.70, runs))
    c = mix(c, rgb(30, 29, 26), 0.4 * step(0.60, 0.74, noise(p[s], 5.5, 4, 31)))
    c = mix(c, rgb(44, 42, 38), 0.55 * step(0.5, 0.15, t.ao[s]))
    c = mix(c, rgb(188, 186, 172), 0.35 * t.edge[s] * step(0.36, 0.6, fine))
    t.col[s] = c * (0.86 + 0.28 * fine)[:, None]
    t.rough[s], t.h[s] = 0.88, 0.003 * fine + 0.012 * (noise(p[s], 7, 3, 32) - 0.5)
    s = t["duct"]
    t.col[s] *= 1.12
    t.metal[s], t.rough[s] = 0.3, 0.6
    t.col[t["cap"]] *= 1.35
    s = t["collar"]
    t.col[s] *= 0.62
    s = t["socket"] & (z < 0.51) & (np.hypot(x - AT[0], y - AT[1]) < 1.31)
    grooves(t, s, step(0.012, 0.005, np.abs(z[s] - 0.235)) * step(0.62, 0.70, noise(p[s], 1.4, 2, 77) + 0.25), 0.5)
    # ---- duct, hoops
    metal(t, t["dark"], rgb(40, 40, 44), 0.8, 0.55, 0.5)
    metal(t, t["steel"], rgb(80, 80, 86), 1.0, 0.45, 0.65)
    metal(t, t["hole"], rgb(10, 10, 12), 0.0, 0.9, 0.1)
    s = t["team"]
    team_paint(t, s, 0.70, 0.68)
    # Soot and grease gather in the folds and run down the flanks.
    t.col[s] *= (1 - 0.38 * step(0.48, 0.74, noise(p[s], (12, 12, 1.4), 4, 41)) - 0.12 * step(0.45, 0.7, noise(p[s], 3.0, 4, 42)))[:, None]
    along = START[0] + (HEADING - np.arctan2(MIDDLE[0] - x[s], y[s] - MIDDLE[1])) * ARC
    # Fine grooves around each hoop.
    lean = along - 0.12 * (z[s] / 0.58) + 0.03
    d = np.min([np.abs(lean - h) for h in HOOPS], axis=0)
    grooves(t, s, step(0.010, 0.004, np.abs(d - 0.095)) * (z[s] < 0.57), 0.5)
    grooves(t, s, step(0.010, 0.004, np.abs(z[s] - 0.15)) * (d < 0.33), 0.45)
    torn(t, t["torn"])
    dirt(t, t["socket cap steel duct"], 0.24, 0.55)
    dirt(t, t["team"], 0.18, 0.40)
    if damaged:
        hole = on_ball(-4, 102)[0]
        spots = [(*hole, 0.50, 0.9), (*bend(HOOPS[1] + 0.08, TAIL_Y - 0.1), 0.56, 0.36, 0.8), (*bend(HOOPS[2], TAIL_Y - 0.4), 0.35, 0.22, 0.5)]
        for turn_, z_, r_ in ((-28, 0.43, 0.32), (12, 0.46, 0.28), (48, 0.30, 0.30), (-75, 0.34, 0.34)):
            a = VIEW + math.radians(turn_)
            spots.append((AT[0] + 1.04 * math.cos(a), AT[1] + 1.04 * math.sin(a), z_, r_, 0.6))
        wounds(t, t["ball socket collar team cap duct"], spots, 1.3)
        dead = step(0.62, 0.40, np.linalg.norm(p - np.array(hole, np.float32), axis=1))
        t.glow *= (1 - dead * t["ball"])[:, None]
        s = t["torn"]
        d = np.linalg.norm(p[s] - np.array(hole, np.float32), axis=1)
        t.glow[s] = rgb(140, 14, 5) * (step(0.46, 0.08, d) * step(0.42, 0.68, noise(p[s], 7, 3, 61)))[:, None]
        # The open hoop shows its red lining.
        d = np.linalg.norm(p[s] - np.array((*bend(HOOPS[1] + 0.08, TAIL_Y - 0.1), 0.5), np.float32), axis=1)
        t.col[s] = mix(t.col[s], rgb(84, 16, 12), 0.7 * step(0.5, 0.3, d))
