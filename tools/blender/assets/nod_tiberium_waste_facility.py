"""Tiberium Waste Facility (NAWAST), 3x3 cells: three beaked shells and a ribbed tunnel round a vat of glowing waste, with
the filter tower in the middle. The tunnel opens towards +X, where the weed eater unloads on the low, free pad:
a rectangle whose far end is an oval.

Places and team colour were measured in the sprite with its ground picture (NAWASTBB); tower, pipes and ribs follow
Rewire's version."""
import math

import numpy as np

from buildup_poses import Bone, late, mix, ramp, rise
from nod_hand_of_nod import rubble, soot, strip, torn, wound
from nod_missile_silo import concrete, grimy, in_frame, lamp_glass, world
from nod_war_factory import bar

NAME = "nod_tiberium_waste_facility"
FOLDER, ART = "structures/nod", "structures/nod/nod_tiberium_waste_facility_art.tres"
SIZE = {"": 2048, "damaged": 2048, "waste": 256}
VARIANTS = ("", "damaged", "waste")
PARTS = ["shell", "plate", "beak", "team", "rim", "inside", "rib", "arch", "lip", "deck", "steel", "vat", "pool", "tower", "dome", "pipe", "dark", "pad", "lamp", "goo", "bubble", "torn"]
BEVEL = 0.014
# Eight frames at 900 / 350 ticks: the two lamps on the pad take turns.
CHASE = {"seconds": 1.37, "steps": 8, "row_delay": 4}

CENTRE = (-0.42, -0.10)
SHELLS = {"north": (88, 2.56), "west": (184, 2.58), "south": (265, 2.66)}  # direction and reach
# Section of a shell: distance, half width, height, roundness (2 is round, 1 a roof), part of the layer that starts here.
BODY = [(0.97, 0.50, 0.50, 2.3, "rim"), (1.00, 0.535, 0.535, 2.3, "rim"), (1.10, 0.585, 0.600, 2.3, "rim"), (1.101, 0.565, 0.580, 2.3, "shell"), (1.24, 0.620, 0.680, 2.2, "shell"),
        (1.25, 0.645, 0.705, 2.2, "plate"), (1.38, 0.650, 0.715, 2.1, "plate"), (1.50, 0.625, 0.680, 1.95, "plate"), (1.51, 0.595, 0.645, 1.9, "beak"), (1.68, 0.545, 0.575, 1.75, "beak"),
        (1.88, 0.450, 0.460, 1.6, "beak"), (2.08, 0.325, 0.320, 1.45, "beak"), (2.26, 0.180, 0.180, 1.35, "beak"), (2.40, 0.02, 0.045, 1.2, "beak")]
SIDES = 14
TUNNEL = (0.94, 1.58)
BOLLARDS = ((0.50, -1.90), (0.47, 1.88))
POOL = 0.25
DECK, PAD = 0.08, 0.05
# The pad: half its width, its straight rear edge, and where the oval end begins.
HALF, BACK, END = 2.64, -0.85, 0.70
WOUNDS = {"south": (1.84, 0.16, 0.44, 0.44), "north": (1.86, -0.16, 0.44, 0.40)}  # in the frame of the shell; last the radius


def section(w, h, n, sides=SIDES):
    """Half an oval over the ground, from -y over the top to +y."""
    out = []
    for i in range(sides + 1):
        a = math.pi * (1 - i / sides)
        c, s = math.cos(a), max(0.0, math.sin(a))
        out.append((w * math.copysign(abs(c) ** (2 / n), c) if abs(c) > 1e-9 else 0.0, h * s ** (2 / n) if s > 1e-9 else 0.0))
    return out


def vault(b, stations, inward=False, sides=SIDES):
    """Skin over half ovals (x, half width, height, roundness, part)."""
    rows = [[b.bm.verts.new((x, y, z)) for y, z in section(w, h, n, sides)] for x, w, h, n, _ in stations]
    for (lo, hi), (*_, part) in zip(zip(rows, rows[1:]), stations):
        for i in range(sides):
            quad = (lo[i + 1], lo[i], hi[i], hi[i + 1])
            b.face(quad[::-1] if inward else quad, part)
    for k, row in enumerate(rows):
        if k in (0, len(rows) - 1) or stations[k][4] != stations[k - 1][4]:
            for i in range(sides):
                b._seam(row[i], row[i + 1])
    return rows


def reach(x, length):
    return x if x < 1.2 else 1.2 + (x - 1.2) * (length - 1.2) / 1.2


def on_shell(x, side, length):
    """Point on the shell's skin at the nominal distance x; side -1..1 from one foot over the ridge to the other."""
    w, h, n = (float(np.interp(x, [s[0] for s in BODY], [s[k] for s in BODY])) for k in (1, 2, 3))
    a = math.pi / 2 * (1 - side)
    c, s = math.cos(a), max(0.0, math.sin(a))
    return np.array((reach(x, length), w * math.copysign(abs(c) ** (2 / n), c), h * s ** (2 / n)))


def shell(b, name, damaged):
    b.bone = name
    turn, length = SHELLS[name]
    with in_frame(b, turn, CENTRE):
        vault(b, [(reach(x, length), w, h, n, part) for x, w, h, n, part in BODY])
        # The lining, and the dark end of the hollow.
        inner = [(0.97, 0.50, 0.50, 2.3, "rim"), (0.99, 0.450, 0.450, 2.3, "inside"), (1.28, 0.54, 0.60, 2.2, "inside"), (1.50, 0.50, 0.58, 2.0, "inside")]
        rows = vault(b, inner, inward=True)
        b.face([b.bm.verts.new(v.co) for v in rows[-1]][::-1], "inside")
        # Ridge and lower edges of the beak in the owner's colour, joined at the tip.
        cut = damaged and name in WOUNDS
        xs = (1.53, 1.70, 1.88, 2.07, 2.24, 2.395) if not cut else (2.14, 2.24, 2.395)
        strip(b, [on_shell(x, 0, length) for x in xs], [(0.25, 0, 1)] * len(xs), np.interp(xs, (1.56, 1.8, 2.395), (0.09, 0.14, 0.13)), 0.040, "team", sink=0.05)
        for s in (-1, 1):
            line = xs[1:] if not cut else (1.98, 2.10, 2.24, 2.395)
            pts = [on_shell(x, s * 0.93, length) for x in line]
            strip(b, pts, [(0.35, s, 0.45)] * len(pts), np.interp(line, (1.7, 2.0, 2.395), (0.11, 0.17, 0.16)), 0.045, "team", sink=0.05)
        # Two raised seams along the belly.
        for s in (-0.42, 0.42):
            pts = [on_shell(x, s, length) for x in (1.12, 1.18, 1.235)]
            strip(b, pts, [(0, s * 1.6, 1)] * 3, 0.07, 0.03, "rim", sink=0.03)
        if cut:
            x, side, r = WOUNDS[name][0], WOUNDS[name][1], WOUNDS[name][3]
            at = on_shell(x, side, length)
            wound(b, at, r, 0.13, ("beak", "plate"), seed=7 if name == "south" else 11, away=(-0.35, -0.2, -1), squash=(1.15, 1, 1.2), cuts=2, facing=True)
            # A dark skin inside, so that no hole looks out through the far side.
            vault(b, [(reach(q[0], length), q[1] * 0.88, q[2] * 0.87, q[3], "torn") for q in BODY[5:13]], sides=8)
            # Bare ribs stay over the hole.
            for k in (-0.24, 0.0, 0.24):
                pts = [on_shell(x + k, side + u, length) - (0, 0, 0.03) for u in (-0.55, -0.25, 0.05, 0.35)][: 3 if k == 0 else 4]
                b.tube(pts, 0.026, 5, "steel", cap=True)


def tunnel(b, damaged):
    b.bone = "tunnel"
    x0, x1 = TUNNEL
    with in_frame(b, 0, CENTRE):
        rows = [(x0, 0.60, 0.64, 2.3, "lip"), (x0 + 0.02, 0.65, 0.70, 2.3, "lip"), (x0 + 0.13, 0.65, 0.70, 2.3, "lip"), (x0 + 0.14, 0.60, 0.645, 2.3, "arch")]
        for k in range(3):
            x = x0 + 0.165 + 0.110 * k
            rows += [(x, 0.60, 0.645, 2.3, "arch"), (x + 0.020, 0.635, 0.685, 2.3, "arch"), (x + 0.070, 0.635, 0.685, 2.3, "arch"), (x + 0.09, 0.60, 0.645, 2.3, "arch")]
        rows += [(x1 - 0.14, 0.605, 0.655, 2.3, "lip"), (x1 - 0.125, 0.665, 0.725, 2.3, "lip"), (x1 - 0.02, 0.665, 0.725, 2.3, "lip"), (x1, 0.64, 0.70, 2.3, "lip"), (x1 + 0.001, 0.55, 0.60, 2.3, "inside"),
                 (x1 - 0.05, 0.52, 0.57, 2.3, "inside"), (x0 + 0.04, 0.52, 0.57, 2.3, "inside")]
        last = vault(b, rows)
        b.face([b.bm.verts.new(v.co) for v in last[-1]][::-1], "inside")
        # Towards the vat the end of the tunnel is closed as well.
        b.face([b.bm.verts.new((v.co.x - 0.002, v.co.y, v.co.z)) for v in last[-1]], "inside")
        vault(b, [(x0 + 0.04, 0.52, 0.57, 2.3, "lip"), (x0, 0.52, 0.57, 2.3, "lip"), (x0 + 0.0005, 0.60, 0.64, 2.3, "lip")])
        # Frame in the mouth, rails on the floor, a lamp box over the lip.
        for s in (-1, 1):
            b.box((x1 - 0.27, s * 0.42, DECK + 0.05), (0.52, 0.08, 0.10), "steel", taper=0.012)
            b.box((x1 - 0.075, s * 0.690, 0.15), (0.13, 0.10, 0.30), "steel", taper=0.02)
        b.box((x1 - 0.075, 0, 0.735), (0.11, 0.24, 0.09), "steel", taper=0.02)


def vat(b):
    b.bone = "deck"
    x0, x1, y0, y1 = -1.46, 1.13, -1.04, 0.98
    b.prism([(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)], [(x0 + 0.04, y0 + 0.04, DECK), (x1 - 0.03, y0 + 0.04, DECK), (x1 - 0.03, y1 - 0.04, DECK), (x0 + 0.04, y1 - 0.04, DECK)], "deck")
    # The vat bulges into the four gaps between the shells, where the player can look into it.
    grid = [[b.bm.verts.new((*vat_point(a, k), z)) for a in ROUND] for k, z in ((1.10, DECK - 0.01), (1.08, POOL + 0.03), (1.055, POOL + 0.055), (1.00, POOL + 0.055), (0.97, POOL + 0.02), (0.96, POOL - 0.02))]
    pool = [[b.bm.verts.new((*vat_point(a, k), POOL)) for a in ROUND] for k in (0.985, 0.62, 0.25)]
    n = len(ROUND)
    # The middle shows during the buildup, before the tower stands on it.
    b.face([b.bm.verts.new(v.co) for v in pool[-1]], "pool")
    for rows, part in ((grid, "vat"), (pool, "pool")):
        for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
            for i in range(n):
                b.face((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]), part)
            for i in range(0, n, n // 4):
                b._seam(lo[i], hi[i])
            if k in (0, 3):
                for i in range(n):
                    b._seam(hi[i], hi[(i + 1) % n])


ROUND = [360 * i / 48 for i in range(48)]


def vat_point(a, share):
    r = share * (0.90 + 0.22 * abs(math.sin(math.radians(2 * (a - 1)))) ** 1.6)
    return CENTRE[0] + r * math.cos(math.radians(a)), CENTRE[1] + r * math.sin(math.radians(a))


def tower(b, damaged):
    from asset_lib import rect

    b.bone = "tower"
    cx, cy = CENTRE
    top = 1.42 if damaged else 1.86
    b.loft([rect(cx, cy, 0.05, 0.27, 0.27, 0.07), rect(cx, cy, 0.30, 0.25, 0.25, 0.07), rect(cx, cy, 0.42, 0.17, 0.17, 0.05), rect(cx, cy, top, 0.155, 0.155, 0.045)], ["dark", "dark", "dark"], top="torn" if damaged else None, floor=False)
    heights = {0: 1.74, 90: 1.58, 180: 1.74, 270: 1.30} if damaged else {a: 1.80 for a in (0, 90, 180, 270)}
    for a, h in heights.items():
        with in_frame(b, a, CENTRE):
            # Four slabs round the core, each with four wedges in the owner's colour.
            b.prism([(0.13, -0.095, 0.32), (0.285, -0.080, 0.32), (0.285, 0.080, 0.32), (0.13, 0.095, 0.32)], [(0.13, -0.095, h), (0.245, -0.070, h - 0.05), (0.245, 0.070, h - 0.05), (0.13, 0.095, h)], "tower")
            for k in range(4):
                z = 0.93 + 0.205 * k
                if z + 0.12 < h:
                    b.prism([(0.20, -0.085, z), (0.285, -0.075, z), (0.285, 0.075, z), (0.20, 0.085, z)], [(0.20, -0.10, z + 0.115), (0.365, -0.09, z + 0.075), (0.365, 0.09, z + 0.075), (0.20, 0.10, z + 0.115)], "team", floor=True)
            # Buttress at its foot.
            b.prism([(0.24, -0.06, 0.10), (0.42, -0.05, 0.10), (0.42, 0.05, 0.10), (0.24, 0.06, 0.10)], [(0.24, -0.06, 0.74), (0.30, -0.05, 0.66), (0.30, 0.05, 0.66), (0.24, 0.06, 0.74)], "steel")
    if damaged:
        # The cap is gone; bent-free, broken posts stick out of the core.
        for x, y, h in ((-0.09, -0.08, 1.98), (0.08, 0.07, 1.80), (0.07, -0.10, 1.60)):
            b.box((cx + x, cy + y, (1.3 + h) / 2), (0.05, 0.05, h - 1.3), "steel", taper=0.012)
    else:
        b.lathe((cx, cy, 0), [(0.19, 1.78, "steel"), (0.21, 1.82, "steel"), (0.21, 1.88, "steel"), (0.19, 1.90, "dome"), (0.205, 1.96, "dome"), (0.190, 2.06, "dome"), (0.135, 2.18, "dome"), (0.055, 2.29, "dome"),
                              (0.025, 2.40, "steel"), (0.0, 2.42, "steel")], 14)
    # Masts: a tall one on the left, a stout one on the right, a bright pipe down the front.
    b.tube([(cx - 0.36, cy - 0.16, 0.15), (cx - 0.36, cy - 0.16, 1.62), (cx - 0.36, cy - 0.16, 1.63), (cx - 0.36, cy - 0.16, 2.34 if not damaged else 1.95)], [0.045, 0.040, 0.026, 0.018], 7, "dark", cap=True)
    b.beam((cx - 0.36, cy - 0.16, 1.18), (cx - 0.12, cy - 0.06, 1.18), 0.05, 0.06, "steel")
    b.tube([(cx + 0.14, cy + 0.44, 0.15), (cx + 0.14, cy + 0.44, 1.56)], 0.058, 8, "dark", cap=True)
    b.beam((cx + 0.14, cy + 0.44, 1.02), (cx + 0.05, cy + 0.16, 1.02), 0.05, 0.06, "steel")
    b.tube([(cx + 0.18, cy - 0.17, 1.40), (cx + 0.29, cy - 0.28, 1.40), (cx + 0.34, cy - 0.33, 1.32), (cx + 0.34, cy - 0.33, 0.12)], 0.046, 8, "pipe")


def pipes(b):
    """Pairs of pipes between the shells, over the rim of the vat and down into the ground."""
    b.bone = "pipes"
    for turn, reach_ in ((226, 1.52), (316, 1.50), (42, 1.50)):
        with in_frame(b, turn, CENTRE):
            for s, z in ((-1, 0.46), (1, 0.53)):
                y = s * 0.085
                b.tube([(0.46, y, 0.10), (0.46, y, z - 0.08), (0.54, y, z), (reach_ - 0.09, y, z), (reach_, y, z - 0.09), (reach_, y, 0.0)], 0.040, 7, "pipe")
                b.lathe((reach_, y, 0), [(0.080, 0.03, "dark"), (0.080, 0.13, "dark"), (0.045, 0.14, "dark")], 8)
            b.box((1.17, 0, 0.38), (0.08, 0.27, 0.13), "steel", taper=0.01)


def pad(b):
    b.bone = "pad"
    # Measured in the ground picture: straight sides, then half an ellipse.
    line = [(END + 2.28 * math.cos(t), HALF * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 33)] + [(BACK, HALF), (BACK, -HALF)]
    centre = np.array((0.4, 0.0))
    inner = [tuple(np.array(p) + (centre - p) / np.linalg.norm(centre - p) * 0.05) for p in line]
    b.loft([[(x, y, -0.02) for x, y in line], [(x, y, PAD - 0.02) for x, y in line], [(x, y, PAD) for x, y in inner]], "pad", floor=False)
    for i, (x, y) in enumerate(BOLLARDS):
        b.bone = f"bollard {i}"
        b.lathe((x, y, 0), [(0.165, 0.02, "team"), (0.165, 0.10, "team"), (0.130, 0.13, "team"), (0.105, 0.135, "dark"), (0.095, 0.15, "lamp"), (0.065, 0.185, "lamp"), (0.0, 0.20, "lamp")], 12)


def shape(b, variant):
    if variant == "waste":
        waste(b)
        return
    damaged = variant == "damaged"
    vat(b)
    for name in SHELLS:
        shell(b, name, damaged)
    tunnel(b, damaged)
    tower(b, damaged)
    pipes(b)
    pad(b)
    if damaged:
        b.bone = "pad"
        rubble(b, ((-0.02, -2.52, 0.18, "beak"), (0.20, -2.28, 0.11, "team"), (0.42, -1.45, 0.15, "tower"), (0.18, -1.62, 0.10, "team"), (0.36, 2.40, 0.16, "beak"), (1.45, 1.72, 0.12, "steel"),
                   (-1.62, -1.72, 0.14, "shell")))
        bar(b, (0.62, -1.62, 0.04), (1.02, -1.38, 0.10), 0.09, 0.08, "tower")


# ---- the waste -----------------------------------------------------------------------------------------------

def bubbles():
    """Distance, angle, size, and when in the cycle each one swells; all where the player looks into the vat."""
    rng = np.random.default_rng(21)
    out = []
    for k in range(14):
        turn = (226, 316, 42, 270, 355, 200, 130)[k % 7] + 20 * (rng.random() - 0.5)
        r = 0.46 + (0.52 if k % 7 < 3 else 0.30) * rng.random()
        out.append((CENTRE[0] + r * math.cos(math.radians(turn)), CENTRE[1] + r * math.sin(math.radians(turn)), 0.060 + 0.055 * rng.random(), (k * 0.381) % 1.0))
    return out


def waste(b):
    """Bright froth that wells up through the dim surface of the body, and bubbles that swell and burst."""
    from mathutils import noise

    b.bone = "froth"
    rings, segs = 8, 40
    verts = []
    for i in range(rings + 1):
        row = []
        for k in range(segs):
            a = math.tau * (k + 0.5 * (i % 2)) / segs
            u, v = vat_point(math.degrees(a), 0.24 + 0.73 * i / rings)
            row.append(b.bm.verts.new((u, v, POOL + 0.004 + 0.065 * noise.noise((u * 5.5, v * 5.5, 3.7)))))
        verts.append(row)
    for lo, hi in zip(verts, verts[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            b.face((lo[k], hi[k], hi[j], lo[j]), "goo")
        b._seam(lo[0], hi[0])
        b._seam(lo[segs // 2], hi[segs // 2])
    for k, (x, y, s, _) in enumerate(bubbles()):
        b.bone = f"b{k}"
        b.lathe((x, y, POOL - 0.02), [(s, 0.0, "bubble"), (s * 0.95, s * 0.45, "bubble"), (s * 0.6, s * 0.85, "bubble"), (0.0, s, "bubble")], 9)


def bubbling(t):
    """Bright at the start of the cycle and dim in the middle, as in the sprite's twenty frames."""
    pose = {"froth": ((0, 0, 0.045 * math.cos(math.tau * t) - 0.022), (0, 0, 0))}
    for k, (_x, _y, _s, start) in enumerate(bubbles()):
        now = (t * 2 + start) % 1.0
        size = 0.15 + 0.95 * min(1.0, now / 0.72) ** 0.7 if now < 0.80 else max(0.15, 1.1 * (1 - (now - 0.80) / 0.08))
        pose[f"b{k}"] = ((0, 0, -0.05 if size <= 0.16 else 0.0), (0, 0, 0), (size, size, size))
    return pose


LOOPS = {"waste": ({"froth": (None, (*CENTRE, POOL)), **{f"b{k}": (None, (x, y, POOL - 0.02)) for k, (x, y, _s, _p) in enumerate(bubbles())}}, {"bubble": (3.43, bubbling)})}


def lights(b, damaged):
    for i, (x, y) in enumerate(BOLLARDS):
        b.glow((x + 0.03, y - 0.03, 0.235), (0.45, -0.45, 0.77), 0.44, 0.40, i)


def buildup():
    """Deck and vat; one shell after the other comes up on end and lies down; tunnel, tower, and the pad spreads."""
    table = {"deck": Bone((-0.2, 0, 0), lambda f: ((0, 0, -0.26 * (1 - ramp(f, 0.3, 2))), 0, (mix(0.55, 1, ramp(f, 0.3, 2)),) * 2 + (1,)))}
    for name, start in (("north", 1.6), ("west", 4.6), ("south", 7.4)):
        turn, length = SHELLS[name]
        across = (-math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0)

        def pose(f, a=start, steep=40 if name == "south" else 78):
            # On end the shell is `reach` high; the skin starts 0.74 from the middle. Steeper than 42 degrees the southern one
            # would show the player its open underside.
            up = ramp(f, a, a + 2.0)
            down = ramp(f, a + 2.0, a + 4.4, "smooth")
            s = mix(0.45, 1, up)
            return (0, 0, -30.0 if f < a else -2.3 * (1 - up)), -math.radians(steep) * (1 - down), (s, s, 1)

        table[name] = Bone(tuple(world(turn, 1.15, 0, 0, CENTRE)), pose, axis=across)
    table["tunnel"] = Bone(tuple(world(0, 1.1, 0, 0, CENTRE)), late(0.95, 10.5, 13.0))
    table["pipes"] = Bone((*CENTRE, 0), late(0.60, 12.5, 14.5))
    table["tower"] = Bone((*CENTRE, 0), late(2.55, 13.0, 17.2))
    table["pad"] = Bone((-0.4, 0, 0), lambda f: ((0, 0, -30.0 if f < 12.3 else -0.08 * (1 - ramp(f, 12.3, 13.3))), 0, (mix(0.45, 1, ramp(f, 12.3, 18)), mix(0.72, 1, ramp(f, 12.3, 17)), 1)))
    for i, (x, y) in enumerate(BOLLARDS):
        table[f"bollard {i}"] = Bone((x, y, 0), late(0.25, 15, 16.5))
    return 19, table


# ---- paint ---------------------------------------------------------------------------------------------------

def paint(t, variant):
    from paint_lib import fractures, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    dx, dy = x - CENTRE[0], y - CENTRE[1]
    r = np.hypot(dx, dy)

    def groove(sel, mask, amount=0.6, depth=0.004):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    if variant == "waste":
        s = t["goo"]
        k = step(-0.03, 0.05, z[s] - POOL)
        t.col[s] = mix(rgb(62, 98, 50), rgb(204, 216, 178), k)
        t.glow[s] = mix(rgb(18, 66, 12), rgb(92, 122, 62), k)
        s = t["bubble"]
        t.col[s], t.glow[s] = rgb(140, 190, 104), rgb(50, 112, 28)
        t.rough[:] = 0.25
        return
    grimy(t, t["shell"], rgb(84, 83, 81), 0.9)
    grimy(t, t["plate"], rgb(110, 109, 105), 0.8)
    grimy(t, t["beak"], rgb(64, 63, 60), 1.0)
    grimy(t, t["rim"], rgb(76, 76, 78), 0.7)
    grimy(t, t["arch"], rgb(86, 84, 77), 1.0)
    grimy(t, t["lip"], rgb(58, 58, 58), 0.8)
    grimy(t, t["tower"], rgb(74, 75, 78), 0.6)
    # Plates of the shells: one joint over the ridge and one on each side, in the light belt only.
    for turn, _ in SHELLS.values():
        a = math.radians(turn)
        out, side = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        s = t["plate"] & (out > 1.1) & (np.abs(side) < 0.72)
        tilt = np.degrees(np.arctan2(side[s], z[s]))
        groove(s, step(2.0, 1.0, np.abs(np.abs(tilt) - 34)), 0.6, 0.007)
        s = t["beak"] & (out > 1.4) & (np.abs(side) < 0.62)
        t.col[s] *= (1.12 - 0.30 * step(1.5, 2.3, out[s]))[:, None]
    metal(t, t["steel"], rgb(112, 112, 116), 1.0, 0.45, 0.55)
    metal(t, t["dark"], rgb(52, 52, 56), 0.8, 0.5, 0.5)
    metal(t, t["pipe"], rgb(116, 116, 120), 0.9, 0.40, 0.55)
    metal(t, t["dome"], rgb(100, 100, 110), 0.8, 0.36, 0.55)
    metal(t, t["inside"], rgb(38, 37, 37), 0.3, 0.8, 0.2)
    # The waste shines into the hollows.
    s = t["inside"] & (r < 1.60)
    shine = step(1.55, 0.95, r[s]) * step(0.62, 0.10, z[s])
    t.col[s] = mix(t.col[s], rgb(62, 120, 40), 0.7 * shine)
    t.glow[s] = rgb(16, 54, 9) * (0.75 * shine * (0.6 + 0.8 * noise(p[s], 5, 3, 24)))[:, None]
    metal(t, t["vat"], rgb(112, 113, 112), 1.0, 0.5, 0.5)
    s = t["vat"] & (n[:, 2] < 0.3) & ((n[:, 0] * dx + n[:, 1] * dy) < 0)
    t.glow[s] = rgb(10, 36, 6)
    s = t["pool"]
    k = noise(p[s], 6, 4, 25)
    t.col[s] = mix(rgb(34, 46, 30), rgb(82, 118, 62), step(0.35, 0.68, k))
    t.glow[s] = mix(rgb(5, 20, 3), rgb(26, 72, 14), step(0.40, 0.70, k))
    t.rough[s], t.ao[s] = 0.25, 1.0
    team_paint(t, t["team"], 0.80, 0.72)
    # Deck: bare plates with a warning stripe in front of the tunnel.
    s = t["deck"]
    concrete(t, s, (86, 85, 79), (118, 116, 103), 0.45)
    t.ao[s] = 1
    # Shade right under the shells only, where the buildup never shows the bare deck for long.
    front = s & (x > 1.13 - 0.15) & (n[:, 2] > 0.5)
    lane = ((y[front] + x[front]) / 0.24) % 1 < 0.5
    worn = step(0.28, 0.42, noise(p[front], 9, 4, 19))
    t.col[front] = mix(t.col[front], np.where(lane[:, None], rgb(206, 158, 28), rgb(26, 25, 25)) * (0.8 + 0.3 * noise(p[front], 14, 3, 20))[:, None], 0.92 * worn)
    # Pad: pale concrete, sandy towards its edge, with the hatched mark in front of the tunnel.
    s = t["pad"]
    concrete(t, s, (100, 98, 91), (146, 142, 131), 0.42)
    q = p[s]
    edge = 2.9 * np.where(q[:, 0] > END, np.hypot((q[:, 0] - END) / 2.28, q[:, 1] / HALF), np.abs(q[:, 1]) / HALF)
    t.col[s] = mix(t.col[s], rgb(134, 110, 64), 0.75 * step(0.50, 0.72, noise(q, 1.9, 5, 27) * 0.7 + 0.42 * step(2.2, 2.9, edge)))
    t.ao[s] = np.maximum(t.ao[s], 0.6)
    end = 1.80 + 0.46 * (np.abs(q[:, 1] + 0.10) / 0.95) ** 2
    zone = (np.abs(q[:, 1] + 0.10) < 0.95) & (q[:, 0] > 1.20) & (q[:, 0] < end) & (n[s, 2] > 0.8)
    u = (q[:, 0] - q[:, 1]) * 0.7071
    worn = 0.35 + 0.65 * step(0.32, 0.48, noise(q, 8, 4, 19))
    # Bands of the same width in the owner's colour and in dark grey.
    stripe = zone * step(0.077, 0.069, np.abs((u / 0.292 % 1) - 0.5) * 0.292) * worn
    v = 0.80 * (0.85 + 0.25 * noise(q, 6, 3, 20))
    t.col[s] = mix(t.col[s], rgb(30, 29, 30) * (0.75 + 0.5 * noise(q, 14, 3, 22))[:, None], 0.94 * zone * worn)
    t.col[s] = mix(t.col[s], np.repeat(v[:, None], 3, 1).astype(np.float32), 0.94 * stripe)
    t.team[s] = np.maximum(t.team[s], stripe)
    lamp_glass(t, t["lamp"])
    torn(t, t["torn"])
    if variant == "damaged":
        crack = fractures(p * (0.5, 0.5, 0.9) + (0.2, 0, 0.3)) * t["shell plate beak rim arch lip deck pad team tower"] * step(0.49, 0.57, noise(p, 0.9, 2, 32))
        t.col *= 1 - 0.85 * crack[:, None]
        t.h -= 0.008 * crack
        for name, (out, side, up, radius) in WOUNDS.items():
            turn, length = SHELLS[name]
            soot(t, tuple(world(turn, reach(out, length), side, up, CENTRE)), radius * 1.9)
        soot(t, (*CENTRE, 1.65), 0.60)
