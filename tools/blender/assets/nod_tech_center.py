"""Nod Tech Center (NATECH), 2x2 cells: on a round concrete pad a stepped tower, a dome of steel rings under a red
beam that splits into two claws, and a ribbed wing with sloping flanks and a flat top, which sweeps down from the tower
in a curve. After the original sprite; wing and dome also after two fan models (Tiberian Sun: Reborn, Rewire)."""
import math

from buildup_poses import Bone, mix, ramp, rise
from gdi_component_tower import arc, dirt, grooves, prune, solid, torn, wounds

NAME = "nod_tech_center"
FOLDER, ART = "structures/nod", "structures/nod/nod_tech_center_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
PARTS = ["pad", "side", "ring", "dome", "back", "team", "tower", "gap", "shell", "rib", "hole", "steel", "lamp", "torn", "truss", "plate"]
BEVEL = 0.012
# 20 frames of 2 ticks; the rows are the sprite's frames.
CHASE = {"seconds": 2.67, "steps": 20, "row_delay": 1, "energy": 2.4, "warm": (0.75, 0.78, 1.0), "flash": (1.0, 1.0, 1.0), "pale": (0.80, 0.84, 1.0),
         "flare": (0.50, 0.52, 0.95), "deep": (0.25, 0.26, 0.75)}

TOP = 0.09
DOME = (-0.89, -0.20)
RINGS = [(0.88, 0.0, 0.20), (0.77, 0.20, 0.375), (0.64, 0.375, 0.505)]
BEAM_Z = 0.805
SPLIT, FEET = (-0.95, -0.50), ((-1.27, -1.30), (-0.66, -1.31))
CUPS = ((0.27, -1.36), (1.29, -0.80))
TAIL_Y, TAIL_W, TAIL_T, TAIL_H = 1.20, 0.54, 0.29, 0.51
TAIL = (-0.70, 1.57)
HINGE = (-1.66, 0.0, TOP)


def pad_line():
    """Rather more than a quarter disc: straight along the two rear sides, round towards the camera."""
    cx, cy, r = -1.46, 1.50, 3.27
    fuller = 2 / 2.4
    out = [(cx + r * max(0.0, math.cos(a)) ** fuller, cy - r * abs(math.sin(a)) ** fuller) for a in (math.radians(-90 + 87 * i / 20) for i in range(21))]

    def corner(x, y, rad, start):
        return [(x + rad * math.cos(a), y + rad * math.sin(a)) for a in (math.radians(start + 90 * i / 4) for i in range(5))]

    return out + corner(1.46, 1.50, 0.32, 5)[1:] + corner(-1.30, 1.36, 0.46, 90) + corner(-1.44, -1.44, 0.32, 180)[:-1]


def pad(b, damaged):
    from nod_hand_of_nod import offset

    b.bone = "pad"
    line = pad_line()
    n = len(line)
    b.loft([[(x, y, 0.0) for x, y in line], [(x, y, TOP - 0.03) for x, y in offset(line, [0.02] * n)], [(x, y, TOP) for x, y in offset(line, [0.07] * n)]], ["side", "side"], top="pad", floor=False)
    # Two worn terraces, a crescent each, around the free corner of the pad.
    for (cx, cy, r), z, start, end in (((-0.55, 0.42, 1.42), 0.035, -100, 8), ((-0.42, 0.40, 0.98), 0.065, -88, 14)):
        rim = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in (math.radians(start + (end - start) * i / 14) for i in range(15))]
        inner = [(cx - 0.12, cy + 0.10)]
        out = rim + inner
        m = len(out)
        b.loft([[(x, y, TOP - 0.01) for x, y in out], [(x, y, TOP + z) for x, y in offset(out, [0.05] * m)]], "pad", floor=False)


def dome(b, damaged):
    from nod_hand_of_nod import strip

    x, y = DOME
    b.bone = "dome"
    line = [(RINGS[0][0] - 0.03, TOP, "ring")]
    for r, lo, hi in RINGS:
        lo, hi = lo + TOP, hi + TOP
        line += [(r, lo + 0.015, "ring"), (r - 0.005, hi - 0.050, "ring"), (r - 0.045, hi - 0.008, "dome"), (r - 0.105, hi, "gap")]
    line += [(0.505, 0.598, "ring"), (0.500, 0.650, "ring"), (0.462, 0.688, "dome"), (0.395, 0.694, "gap"), (0.365, 0.696, "ring"), (0.335, 0.722, "dome"), (0.20, 0.752, "dome"), (0.0, 0.762, "dome")]
    b.lathe((x, y, 0), line, 28)
    # Its underside only shows while it is folded up.
    b.lathe((x, y, 0), [(0.0, TOP + 0.01, "back"), (0.30, TOP + 0.03, "back"), (0.36, TOP + 0.004, "back"), (0.62, TOP + 0.03, "back"), (0.85, TOP, "back")], 28)
    # Plates across the rings.
    for a in (-78, -30, 12, 58, 105, 150, 197, 244):
        if damaged and a in (12, -30):
            continue
        with b.at(loc=(x, y, 0), rot=(0, 0, a)):
            strip(b, [(0.874, 0, 0.225), (0.795, 0, 0.335), (0.735, 0, 0.455), (0.600, 0, 0.585)], [(1, 0, 0.25), (1, 0, 0.7), (1, 0, 0.8), (1, 0, 1.6)], (0.12, 0.115, 0.10, 0.08), 0.032, "steel")
    # Black cowl around its rear.
    with b.at(loc=(x, y, 0)):
        with solid(b):
            arc(b, [(0.915, 0.0), (0.955, TOP + 0.10), (0.925, 0.40), (0.79, 0.575), (0.60, 0.665), (0.55, 0.60), (0.72, 0.50), (0.86, 0.30), (0.86, 0.0)], 86, 236, 12, "back")


def beam_line(foot):
    """Middle line of the beam and one claw, from the tower down to the pad."""
    fx, fy = foot
    sx, sy = SPLIT
    return [(sx, 1.12, BEAM_Z), (sx, 0.30, BEAM_Z), (sx + (fx - sx) * 0.05, sy + 0.12, BEAM_Z - 0.03), (sx + (fx - sx) * 0.45, sy + (fy - sy) * 0.45, 0.66),
            (sx + (fx - sx) * 0.80, sy + (fy - sy) * 0.80, 0.32), (fx, fy, TOP + 0.02)]


def bar(b, line, wide, high, part):
    """Bar of rectangular section along points that never run upright."""
    import numpy as np

    pts = [np.array(q, float) for q in line]
    rows = []
    for i, q in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        d /= np.linalg.norm(d)
        side = np.cross(d, (0, 0, 1.0))
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        w, h = (v[i] if isinstance(v, (list, tuple)) else v for v in (wide, high))
        c = 0.30 * h
        rows.append([tuple(q + side * u * w / 2 + up * v) for u, v in ((-1, -h / 2), (1, -h / 2), (1, h / 2 - c), (0.62, h / 2), (-0.62, h / 2), (-1, h / 2 - c))])
    with solid(b):
        b.loft(rows, part)


def beam(b, damaged):
    b.bone = "dome"
    x = SPLIT[0]
    bar(b, beam_line(FEET[0])[:3], [0.20, 0.20, 0.22], [0.13, 0.13, 0.13], "team")
    # Gusset under it, against the tower.
    b.slab([(0.42, BEAM_Z - 0.03), (1.10, 0.22), (1.10, BEAM_Z - 0.03)], "x", x - 0.045, x + 0.045, "team")
    for i, foot in enumerate(FEET):
        line = beam_line(foot)[1:]
        line[0], line[1] = (line[0][0] + (0.05 if i else -0.05), -0.25, BEAM_Z - 0.004), (line[1][0] + (0.035 if i else -0.035), line[1][1], line[1][2])
        wide, high = [0.11, 0.115, 0.125, 0.13, 0.12], [0.12, 0.125, 0.13, 0.13, 0.12]
        if damaged and i == 0:
            stump = line[:2] + [tuple(mix(p, q, 0.45) for p, q in zip(line[1], line[2]))]
            bar(b, stump, wide[:3], high[:3], "team")
            broken_end(b, stump[-1], (-0.10, -0.45, -0.40))
            # The lower half still stands on its foot; a piece of the gap lies beside it.
            rest = [tuple(mix(p, q, 0.35) for p, q in zip(line[2], line[3]))] + line[3:]
            bar(b, rest, wide[2:], high[2:], "team")
            broken_end(b, rest[0], (0.10, 0.45, 0.40))
            b.box((*foot, TOP + 0.045), (0.22, 0.20, 0.09), "steel", taper=0.03)
            with b.at(loc=(-1.50, -0.98, TOP + 0.06), rot=(0, 0, 28)):
                bar(b, [(0, 0.12, 0.0), (0, 0.0, 0.0), (0, -0.12, 0.0)], 0.125, 0.12, "team")
                broken_end(b, (0, 0.12, 0.0), (0, 1, 0.05))
                broken_end(b, (0, -0.12, 0.0), (0, -1, 0.05))
            continue
        bar(b, line, wide, high, "team")
        b.bone = "dome"
        fx, fy = foot
        b.box((fx, fy - 0.01, TOP + 0.045), (0.22, 0.20, 0.09), "steel", taper=0.03)


def broken_end(b, at, way):
    """Three splinters in a fracture."""
    import numpy as np

    way = np.array(way, float) / np.linalg.norm(way)
    side = np.cross(way, (0, 0, 1.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, way)
    for u, v, reach in ((-0.03, 0.0, 0.085), (0.025, 0.025, 0.05), (0.02, -0.03, 0.07)):
        c = np.array(at) + side * u + up * v
        base = [tuple(c - way * 0.02 + side * p * 0.028 + up * q * 0.03) for p, q in ((-1, -1), (1, -1), (0, 1))]
        with solid(b):
            b.loft([base, [tuple(c + way * reach + (np.array(q) - c) * 0.12) for q in base]], "torn")


def tower(b, damaged):
    from asset_lib import rect

    b.bone = "tower"
    cx = -0.95
    # Core that shows in the joints, then four storeys, each a wedge that is longer at its foot.
    b.loft([rect(cx, 1.50, 0.0, 0.16, 0.33, 0.03), rect(cx, 1.44, 0.86, 0.115, 0.20, 0.03)], "gap", floor=False)
    tiers = [(1.10, 1.93, 0.215, 0.05, 0.30), (1.12, 1.86, 0.200, 0.33, 0.51), (1.145, 1.79, 0.185, 0.54, 0.705), (1.17, 1.72, 0.170, 0.735, 1.00)]
    for k, (y0, y1, hx, z0, z1) in enumerate(tiers):
        if damaged and k == 3:
            z1 = 0.79
        back = 0.10 if k < 3 else 0.06
        b.loft([rect(cx, (y0 + y1) / 2, z0, hx, (y1 - y0) / 2, 0.04), rect(cx, (y0 + y1 - back * 0.7) / 2, z1 - 0.035, hx - 0.012, (y1 - y0 - back * 0.7) / 2, 0.04),
                rect(cx, (y0 + y1 - back) / 2, z1, hx - 0.045, (y1 - y0 - back) / 2 - 0.035, 0.03)], "tower", floor=False)
    if damaged:
        # Torn walls of the top storey.
        for x, y, h, lean in ((-1.08, 1.22, 0.17, 6), (-0.99, 1.20, 0.09, 0), (-0.83, 1.30, 0.13, -5), (-0.83, 1.52, 0.23, -8), (-1.07, 1.60, 0.12, 4), (-0.92, 1.66, 0.19, 0)):
            with b.at(loc=(x, y, 0.77), rot=(lean, lean, 0)):
                flat = (0.018, 0.085) if abs(x + 0.95) > 0.1 else (0.075, 0.018)
                u, v = flat
                b.prism([(-u, -v, 0), (u, -v, 0), (u, v, 0), (-u, v, 0)], [(-u * 0.6, -v * 0.2, h), (u * 0.6, -v * 0.3, h * 0.9), (u * 0.6, v * 0.25, h * 0.8), (-u * 0.6, v * 0.2, h)], "tower")
        b.loft([rect(cx, 1.42, 0.79, 0.12, 0.20, 0.02), rect(cx, 1.42, 0.82, 0.10, 0.17, 0.05)], "torn", floor=False)
    # Rungs of steel up the side towards the camera.
    for y in (1.30, 1.56):
        b.beam((cx + 0.215, y + 0.05, 0.14), (cx + 0.165, y, 0.70), 0.045, 0.045, "steel")


def aside(x):
    """The wing bends in plan: its first block comes a little towards the camera, the second one goes back again."""
    joint = mix(TAIL[0], TAIL[1], JOINT)
    if x < joint:
        return mix(-0.02, -0.11, (x - TAIL[0]) / (joint - TAIL[0]))
    return mix(-0.11, -0.01, (x - joint) / (TAIL[1] - joint))


def section(x, d=0.0, deep=0.0):
    """Cross-section of the wing, an A with a flat, level top. d: metres inwards, deep: how far only the flanks lie back."""
    w, t, h = TAIL_W - d - deep, TAIL_T - 0.6 * d - deep * 0.7, TAIL_H - max(d, 0.0)
    half = [(w, 0.0), (mix(w, t, 0.30), 0.30 * h), (mix(w, t, 0.62), 0.62 * h), (t + 0.012, 0.95 * h), (t - 0.018, h)]
    return [(x, TAIL_Y - v, z) for v, z in half] + [(x, TAIL_Y + v, z) for v, z in half[::-1]]


# Thick plates on the flanks of the wing, in shares of its length: from, to, how far they lie back, surface. It consists of
# two blocks; the second one is a little wider.
JOINT = 0.40
PLATES = [(0.0, 0.11, 0.0, "shell"), (0.11, 0.135, 0.045, "tower"), (0.135, 0.25, 0.0, "plate"), (0.25, 0.275, 0.045, "tower"), (0.275, 0.385, 0.0, "shell"), (0.385, 0.415, 0.08, "gap"),
          (0.415, 0.53, -0.03, "shell"), (0.53, 0.555, 0.015, "tower"), (0.555, 0.70, -0.03, "plate"), (0.70, 0.725, 0.015, "tower"), (0.725, 0.82, -0.03, "shell"), (0.82, 0.845, 0.015, "tower"), (0.845, 0.945, -0.03, "plate")]
RIBS = (0.055, 0.33, 0.4725, 0.7725)
HIT = (1.05, TAIL_Y - 0.36, 0.31)


def tunnel(b, damaged):
    from nod_hand_of_nod import strip

    b.bone = "tail"
    count = len(b.bm.verts)
    x0, x1 = TAIL
    long = x1 - x0

    def at_(u):
        return x0 + long * u

    rows, parts = [], []
    for u0, u1, deep, part in PLATES:
        d = 0.045 if part == "gap" else 0.0
        rows += [section(at_(u0) + 0.002, d, deep), section(at_(u1), d, deep)]
        parts += [part, "tower"]
    # Thick lip and the dark mouth at the free end.
    for dx, d in ((-0.10, -0.045), (-0.015, -0.045), (0.0, -0.025), (0.0, 0.065), (-0.10, 0.075)):
        rows.append(section(x1 + dx, d))
    parts = parts[:-1] + ["rib", "rib", "rib", "rib", "hole"]
    with solid(b):
        b.loft(rows, parts, top="hole")
    for i, u in enumerate(RIBS):
        pts = section(at_(u), 0.0, 0.0 if u < JOINT else -0.03)
        for part, m in ((pts[:4], -1), (pts[-4:], 1)):
            strip(b, part, [(0, m, 0.42)] * 4, 0.085 if i % 3 else 0.12, 0.055 if i % 3 else 0.075, "rib")
    # A lattice girder over the dark top of either block: two booms and a zigzag between them.
    for lo, hi, bays in ((0.015, 0.375, 5), (0.425, 0.93, 7)):
        hit = damaged and lo > JOINT
        for m in (-1, 1):
            for a, c in ((lo, 0.60), (0.83, hi)) if hit and m < 0 else ((lo, hi),):
                strip(b, [(at_(q), TAIL_Y + m * 0.245, TAIL_H - 0.008) for q in (a, c)], [(0, 0, 1)] * 2, 0.048, 0.060, "truss")
        for i in range(bays):
            a, c, m = mix(lo, hi, i / bays), mix(lo, hi, (i + 1) / bays), 1 if i % 2 else -1
            if hit and 0.60 < (a + c) / 2 < 0.80:
                continue
            b.beam((at_(a), TAIL_Y - m * 0.23, TAIL_H + 0.018), (at_(c), TAIL_Y + m * 0.23, TAIL_H + 0.018), 0.034, 0.034, "truss")
    for y in (-0.21, 0.0, 0.21):
        high = TAIL_H * 0.88 - 0.02
        b.box((x1 - 0.03, TAIL_Y + y, high / 2), (0.035, 0.035, high), "steel")
    # The lamp on the edge of the top.
    if not damaged:
        b.lathe((0.42, TAIL_Y - 0.245, 0), [(0.05, TAIL_H - 0.05, "steel"), (0.05, TAIL_H + 0.05, "steel"), (0.036, TAIL_H + 0.055, "lamp"), (0.0, TAIL_H + 0.085, "lamp")], 8)
    # The free end slopes like the flanks, and the whole wing bends in plan.
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[count:]:
        k = min(1.0, max(0.0, (v.co.x - x1 + 0.45) / 0.45))
        v.co.x += 0.13 * k * (1 - v.co.z / TAIL_H)
        v.co.y += aside(v.co.x)


def cup(b, k):
    b.bone = f"cup {k}"
    b.lathe((*CUPS[k], 0.03), [(0.20, -0.03, "team"), (0.245, 0.04, "team"), (0.245, 0.115, "team"), (0.215, 0.145, "team"), (0.185, 0.125, "team"), (0.165, 0.10, "gap"), (0.150, 0.12, "steel"),
                            (0.150, 0.17, "steel"), (0.118, 0.215, "steel"), (0.088, 0.218, "lamp"), (0.055, 0.252, "lamp"), (0.0, 0.265, "lamp")], 16)


def shape(b, variant):
    from nod_hand_of_nod import rubble, wound

    damaged = variant == "damaged"
    pad(b, damaged)
    dome(b, damaged)
    beam(b, damaged)
    tower(b, damaged)
    tunnel(b, damaged)
    cup(b, 0)
    if not damaged:
        cup(b, 1)
    prune(b, ("back", "gap", "side"))
    if damaged:
        x, y = DOME
        wound(b, (x + 0.50, y - 0.28, 0.54), 0.36, 0.17, ("ring", "dome", "gap"), 4, (-0.45, 0.25, -1))
        wound(b, (HIT[0], HIT[1] + aside(HIT[0]), HIT[2]), 0.31, 0.16, ("shell", "plate", "rib", "tower"), 6, (0, 0.7, -0.6), (1.1, 1, 1))
        wound(b, (1.23, -0.74, TOP), 0.36, 0.07, ("pad", "side"), 9, (0, 0, -1), (1, 1, 1))
        b.bone = "pad"
        rubble(b, ((1.42, -1.02, 0.15, "team"), (1.62, -0.72, 0.09, "steel"), (1.18, -1.22, 0.10, "side"), (1.30, -0.62, 0.17, "steel"), (0.88, -1.20, 0.07, "team"), (1.60, -1.10, 0.06, "side")))
        with b.at(loc=(0, 0, TOP)):
            rubble(b, ((-0.10, -0.42, 0.12, "ring"), (0.06, -0.20, 0.07, "ring"), (0.95, 0.52, 0.12, "shell"), (1.12, 0.60, 0.07, "rib"), (-1.05, -1.32, 0.07, "team"), (-0.58, 0.62, 0.09, "tower")))


def lights(b, damaged):
    look = (1, -1, 1.15)

    def spot(c, normal, wide, row):
        b.glow(c, normal, wide, wide, row, (0, 0, 1) if abs(normal[2]) < 0.9 * math.hypot(*normal) else (-1, 1, 0))

    for k, row in ((0, 1), (1, 3)):
        if damaged and k == 1:
            continue
        x, y = CUPS[k]
        spot((x + 0.03, y - 0.03, 0.30), look, 0.62, row)
    x, y = DOME
    for turn, r, z, row in ((-36, 0.875, 0.225, 1), (18, 0.79, 0.41, 5), (-100, 0.875, 0.225, 6)):
        if damaged and row == 5:
            continue
        a = math.radians(turn)
        spot((x + r * math.cos(a), y + r * math.sin(a), z), (math.cos(a), math.sin(a), 0.5), 0.26, row)
    if not damaged:
        for row in (4, 5):
            spot((0.44, TAIL_Y - 0.265 + aside(0.42), TAIL_H + 0.08), look, 0.40, row)


def buildup():
    def unfold(f):
        """The dome comes out of the ground on its edge, then falls over with the beam."""
        up, over = ramp(f, 3, 7, "smooth"), ramp(f, 6.5, 11.5, "smooth")
        return (0, 0, -1.75 * (1 - up)), -math.radians(97) * (1 - over), (1, 1, 1)

    def tail(f):
        """The tunnel leans folded on the tower and stretches as it comes down; above 39 degrees its open underside would show."""
        up, down = ramp(f, 2, 8, "smooth"), ramp(f, 9, 16, "smooth")
        return (0, 0, -1.0 * (1 - up)), -math.radians(34) * (1 - down), (mix(0.16, 1, down), 1, 1)

    def pad_pose(f):
        s = max(0.05, ramp(f, 0, 2.6))
        return (0, 0, 0), 0, (s, s, 1)

    return 18, {"pad": Bone((-0.9, 0.9, 0), pad_pose), "tower": Bone((-0.95, 1.5, 0), rise(1.05, 1, 9)), "dome": Bone(HINGE, unfold), "tail": Bone((TAIL[0], TAIL_Y, 0.05), tail),
                "cup 0": Bone((*CUPS[0], 0), rise(0.32, 13.5, 17)), "cup 1": Bone((*CUPS[1], 0), rise(0.32, 14.5, 18))}


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p.T
    # The pad lies open first during the buildup: hardly any shadow of what comes later.
    up = t["pad"] & (n[:, 2] > 0.9)
    t.ao[up] = np.maximum(t.ao[up], 0.82)
    # ---- pad: pale worn concrete, ochre towards the rim
    s = t["pad side"]
    fine, big = noise(p[s], 28, 3, 6), noise(p[s], 2.2, 5, 5)
    c = mix(rgb(108, 108, 103), rgb(156, 155, 147), big)
    c = mix(c, rgb(66, 66, 66), 0.50 * step(0.52, 0.72, noise(p[s], 4.6, 5, 15)))
    r = np.hypot(x[s] + 1.46, y[s] - 1.50)
    rim = np.maximum(step(2.55, 3.25, r), step(-1.15, -1.72, x[s]))
    stain = step(0.62, 0.86, noise(p[s], 3.2, 5, 8) + 0.34 * rim)
    c = mix(c, rgb(146, 110, 50), 0.72 * stain)
    # A sand drift against the corner between dome and tunnel.
    c = mix(c, rgb(146, 113, 56), 0.65 * step(0.42, 0.16, np.hypot(x[s] + 0.28, y[s] - 0.62) + 0.22 * (noise(p[s], 6, 4, 19) - 0.5)))
    c = mix(c, rgb(60, 58, 54), 0.6 * step(0.5, 0.15, t.ao[s]))
    c = mix(c, rgb(172, 170, 160), 0.45 * t.edge[s] * step(0.36, 0.6, fine))
    t.col[s] = c * (0.86 + 0.28 * fine)[:, None]
    t.rough[s], t.h[s] = 0.9, 0.003 * fine
    # Few expansion joints, all from the rear corner.
    s = t["pad"] & (z < TOP + 0.004)
    turn, r = np.degrees(np.arctan2(y[s] - 1.50, x[s] + 1.46)), np.hypot(x[s] + 1.46, y[s] - 1.50)
    grooves(t, s, step(0.013, 0.007, np.abs(r - 2.72)), 0.45)
    grooves(t, s, step(0.013, 0.007, np.abs(np.radians(np.mod(turn + 15, 30) - 15) * r)) * (r > 2.72), 0.45)
    # ---- dome: bare steel, bright on the shoulders
    metal(t, t["ring"], rgb(112, 110, 106), 1.0, 0.36, 0.6)
    metal(t, t["dome"], rgb(136, 133, 126), 0.9, 0.32, 0.6)
    metal(t, t["steel"], rgb(88, 88, 95), 1.0, 0.42, 0.7)
    metal(t, t["back"], rgb(38, 38, 43), 1.0, 0.5, 0.5)
    metal(t, t["gap"], rgb(28, 28, 32), 0.3, 0.7, 0.4)
    metal(t, t["hole"], rgb(12, 12, 14), 0.0, 0.9, 0.1)
    s = t["back"]
    a = np.degrees(np.arctan2(y[s] - DOME[1], x[s] - DOME[0]))
    grooves(t, s, line(a, 15, 1.6), 0.5)
    s = t["ring"]
    a = np.degrees(np.arctan2(y[s] - DOME[1], x[s] - DOME[0]))
    grooves(t, s, line(a, 24, 0.9), 0.45)
    # ---- tower and tunnel: dark plates, pale ribs
    metal(t, t["tower"], rgb(74, 74, 79), 1.2, 0.5, 0.55)
    metal(t, t["shell"], rgb(86, 83, 78), 1.3, 0.5, 0.5)
    metal(t, t["rib"], rgb(122, 119, 112), 1.2, 0.45, 0.6)
    metal(t, t["plate"], rgb(108, 105, 98), 1.3, 0.5, 0.5)
    metal(t, t["truss"], rgb(104, 74, 56), 1.0, 0.7, 0.35)
    s = t["shell plate"]
    top = n[s, 2] > 0.85
    t.col[s] *= np.where(top, 0.42, 0.84 + 0.30 * step(0.42, 0.10, z[s]))[:, None]
    # One joint along each flank, where the wall bends, and a bolted strip under the edge of the top.
    for part, h in (("plate", 0.62), ("shell", 0.28)):
        k = t[part] & (np.abs(n[:, 2]) < 0.8)
        near = np.abs(z[k] - h * TAIL_H)
        grooves(t, k, step(0.012, 0.005, near), 0.55)
    # Windows round the middle step of the dome.
    k = t["ring"] & (z > TOP + 0.225) & (z < TOP + 0.315) & (np.abs(n[:, 2]) < 0.5)
    a = np.mod(np.degrees(np.arctan2(y[k] - DOME[1], x[k] - DOME[0])) + 8, 24) - 12
    pane = step(8.6, 8.0, np.abs(a)) * step(TOP + 0.226, TOP + 0.232, z[k]) * step(TOP + 0.314, TOP + 0.308, z[k])
    t.col[k] = mix(t.col[k], rgb(13, 14, 17), 0.97 * pane)
    t.rough[k], t.metal[k] = mix(t.rough[k], 0.15, pane), t.metal[k] * (1 - pane)
    t.h[k] -= 0.012 * pane
    s = t["shell"]
    grime = step(0.52, 0.74, noise(p[s], (6, 6, 2.0), 4, 24))
    t.col[s] = mix(t.col[s], rgb(82, 66, 42), 0.45 * grime)
    s = t["tower"] & (np.abs(n[:, 2]) < 0.6) & (x > -1.3) & (x < -0.6)
    # Louvres on the two upper storeys.
    grooves(t, s, line(z[s], 0.042, 0.014) * (np.abs(y[s] - 1.44) < 0.17) * (((z[s] > 0.77) & (z[s] < 0.94)) | ((z[s] > 0.57) & (z[s] < 0.66))), 0.65)
    t.col[s] *= (0.80 + 0.45 * step(-0.5, -0.9, n[s, 1]))[:, None]
    team_paint(t, t["team"], 0.76, 0.72)
    s = t["team"] & (z > 0.2) & (y < 1.1)
    grooves(t, s, step(0.012, 0.006, np.abs(y[s] - 0.20)) + step(0.012, 0.006, np.abs(y[s] - 0.75)), 0.45)
    s = t["lamp"]
    t.col[s], t.rough[s], t.metal[s] = rgb(196, 198, 214), 0.2, 0.0
    t.glow[s] = rgb(64, 66, 96)
    s = t["lamp"] & (z > 0.35)
    t.col[s], t.glow[s] = rgb(214, 88, 22), rgb(236, 92, 14)
    torn(t, t["torn"])
    dirt(t, t["ring steel tower shell plate rib"] & (z > 0.0), 0.26, 0.40)
    if damaged:
        spots = [(DOME[0] + 0.50, DOME[1] - 0.28, 0.54, 0.50, 0.9), (HIT[0], HIT[1] + aside(HIT[0]), HIT[2], 0.42, 0.9), (1.25, -0.76, 0.08, 0.52, 0.85), (-0.95, 1.42, 0.88, 0.34, 0.8), (-1.15, -0.95, 0.1, 0.34, 0.5)]
        wounds(t, t["pad side ring dome tower shell plate team"], spots, 1.4)
        s = t["torn"]
        d = np.minimum(np.linalg.norm(p[s] - np.array((DOME[0] + 0.50, DOME[1] - 0.28, 0.46), np.float32), axis=1), np.linalg.norm(p[s] - np.array((1.02, HIT[1] + 0.20, 0.30), np.float32), axis=1))
        t.glow[s] = rgb(80, 16, 5) * (step(0.34, 0.08, d) * step(0.54, 0.72, noise(p[s], 9, 3, 61)))[:, None]
