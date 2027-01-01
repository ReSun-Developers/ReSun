"""Nod Tech Center (NATECH), 2x2 cells: on a round concrete pad a stepped tower, a dome of steel rings under a red
beam that splits into two claws, and a ribbed wing with sloping flanks and a flat top, which sweeps down from the tower
in one straight line. After the original sprite; wing and dome also after two fan models (Tiberian Sun: Reborn, Rewire): the player wants the wing level
and as fat as there, and the dome high and near the claws. Measured on the sprite: px = 48 + 12 (x + y), py = 72 - 6 (y - x) - 14.7 z."""
import math

import numpy as np

from buildup_poses import Bone, mix, ramp, rise
from kit import burst, prune, solid
from materials_nod import calm_red, crack_lines, nod_black, nod_grime, nod_slab, nod_steel, unround

NAME = "nod_tech_center"
FOLDER, ART = "structures/nod", "structures/nod/nod_tech_center_art.tres"
SIZE = {"": 1536, "damaged": 1536, "wing_lamp": 128}
VARIANTS = ("", "damaged", "wing_lamp")
NO_SHADOW = ("wing_lamp",)
AO_IN_COLOUR, DOUBLE = 0.0, True
PARTS = ["pad", "side", "ring", "dome", "back", "team", "tower", "gap", "shell", "rib", "hole", "steel", "lamp", "torn", "truss", "plate", "core", "glow_0", "glow_1", "glow_2", "glow_3"]
BEVEL = 0.012
SHARP = 32.0
# 20 frames of 2 ticks; the rows are the sprite's frames.
CHASE = {"seconds": 2.67, "steps": 20, "row_delay": 1, "energy": 2.4, "warm": (0.75, 0.78, 1.0), "flash": (1.0, 1.0, 1.0), "pale": (0.80, 0.84, 1.0),
         "flare": (0.50, 0.52, 0.95), "deep": (0.25, 0.26, 0.75)}

TOP = 0.09
DOME = (-0.89, -0.20)
RINGS = [(0.88, 0.0, 0.235), (0.70, 0.235, 0.47)]  # and a small plate on top: three steps in all, the owner counts them
PLATE = 0.47
BEAM_Z = 0.755
SPLIT, FEET = (-0.93, -0.52), ((-1.20, -1.33), (-0.66, -1.32))
CUPS = ((0.27, -1.36), (1.29, -0.80))
TAIL_Y, TAIL_W, TAIL_T, TAIL_H = 1.145, 0.54, 0.29, 0.51
TAIL = (-0.70, 1.50)
HINGE = (-1.66, 0.0, TOP)
WING_LAMP = (0.27, 1.21, TAIL_H + 0.062)  # on the middle line of the wing, as in the sprite


def pad_line():
    """Rather more than a quarter disc: straight along the two rear sides, round towards the camera. Read off the sprite, its near side in pixels."""
    near = [(12.6, 66.0), (10.6, 68.4), (10.4, 70.5), (11.6, 73.3), (14.0, 75.6), (18, 77.8), (23, 79.7), (29, 81.4), (35, 82.7), (41, 83.5), (47, 83.9), (53, 83.9), (59, 83.4), (65, 82.6), (71, 81.4), (77, 79.7), (82, 77.6), (86, 75.0), (88.8, 72.2), (90.0, 69.6)]
    out = [((px - 48) / 24 - (71.1 - py) / 12, (px - 48) / 24 + (71.1 - py) / 12) for px, py in near]

    def corner(x, y, rad, start, end):
        return [(x + rad * math.cos(a), y + rad * math.sin(a)) for a in (math.radians(mix(start, end, i / 4)) for i in range(5))]

    return out + corner(1.42, 1.72, 0.20, 40, 90) + corner(-1.40, 1.46, 0.46, 90, 180)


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


def arc(b, line, start, end, segs, part):
    """Closed outline of (radius, height), turned round the axis from one azimuth to another."""
    rings = [[(r * math.cos(a), r * math.sin(a), z) for r, z in line] for a in (math.radians(mix(start, end, i / segs)) for i in range(segs + 1))]
    with solid(b):
        b.loft(rings, part)


HOLE = (DOME[0] + 0.45, DOME[1] - 0.14, 0.44)  # in the damaged dome


def pocket(b, middle, deep):
    """A black hollow behind a hole made by burst(), so that no back of a sheet shows in there."""
    rims = [e for f in b.bm.faces if f[b.part] == b.ids["torn"] for e in f.edges if len(e.link_faces) == 1]
    verts = {v for e in rims for v in e.verts}
    hollow = sum((np.array(v.co) for v in verts), np.zeros(3)) / len(verts)
    way = (middle - hollow) / np.linalg.norm(middle - hollow)
    # The floor is flat: a tip with a fan of faces round it catches the light as a star.
    floor = {v: b.bm.verts.new(tuple(q + way * (deep + (hollow - q) @ way))) for v in verts for q in (mix(np.array(v.co), hollow, 0.10),)}
    tip = b.bm.verts.new(tuple(hollow + way * deep))
    for e in rims:
        loop = next(x for x in e.link_faces[0].loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, floor[p], floor[q]), "core")
        b.face((floor[q], floor[p], tip), "core")
        b._seam(p, q)
        b._seam(floor[p], floor[q])


def dome(b, damaged):
    x, y = DOME
    b.bone = "dome"
    line = [(RINGS[0][0] - 0.03, TOP, "ring")]
    for (r, lo, hi), above in zip(RINGS, (RINGS[1][0], PLATE)):
        lo, hi = lo + TOP, hi + TOP
        line += [(r, lo + 0.015, "ring"), (r - 0.005, hi - 0.050, "ring"), (r - 0.045, hi - 0.008, "dome"), (above + 0.020, hi + 0.004, "gap")]
    line += [(PLATE, 0.575, "ring"), (PLATE - 0.005, 0.670, "ring"), (PLATE - 0.045, 0.715, "dome"), (0.24, 0.750, "dome"), (0.0, 0.762, "dome")]
    first = len(b.bm.faces)
    b.lathe((x, y, 0), line, 54 if damaged else 32)
    if damaged:
        c = np.array(HOLE)

        def inside(co):
            q = (np.array(co) - c) / (0.95, 1.15, 0.85)
            t = math.atan2(q[2], q[1])
            return math.hypot(co[0] - x, co[1] - y) > 0.42 and np.linalg.norm(q) < 0.38 * (1 + 0.16 * math.sin(3 * t + 1) + 0.13 * math.sin(7 * t))

        burst(b, first, inside, (x, y, 0.15), 0.085, 0.05, seed=5)
        pocket(b, np.array((x, y, 0.15)), 0.24)
        # The frame of the dome stands in there, bent and broken off.
        for a0, r0, z0, r1, z1, turned in ((-60, 0.80, 0.22, 0.52, 0.52, 6), (-32, 0.80, 0.20, 0.58, 0.42, -4), (-8, 0.79, 0.24, 0.42, 0.60, 5), (24, 0.79, 0.24, 0.55, 0.47, 0), (50, 0.74, 0.34, 0.45, 0.60, -6)):
            p, q = ((x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), z) for r, z, a in ((r0, z0, a0), (r1, z1, a0 + turned)))
            b.beam(p, q, 0.060, 0.050, "torn")
        b.tube([(x + 0.60 * math.cos(a), y + 0.60 * math.sin(a), 0.40 + 0.02 * math.sin(5 * a)) for a in (math.radians(-66 + 21 * i) for i in range(5))], 0.028, 6, "torn", cap=True)
    # Its underside only shows while it is folded up.
    b.lathe((x, y, 0), [(0.0, TOP + 0.01, "back"), (0.30, TOP + 0.03, "back"), (0.36, TOP + 0.004, "back"), (0.62, TOP + 0.03, "back"), (0.85, TOP, "back")], 32)
    # Black cowl around its rear.
    with b.at(loc=(x, y, 0)):
        arc(b, [(0.895, 0.0), (0.925, TOP + 0.10), (0.895, 0.38), (0.750, 0.535), (0.52, 0.650), (0.46, 0.59), (0.67, 0.49), (0.85, 0.29), (0.85, 0.0)], 86, 236, 14, "back")


def beam_line(foot):
    """Middle line of the beam and one claw, from the tower down to the pad."""
    fx, fy = foot
    sx, sy = SPLIT
    return [(sx, 1.17, BEAM_Z), (sx, 0.30, BEAM_Z), (sx + (fx - sx) * 0.05, sy + 0.12, BEAM_Z - 0.03), (sx + (fx - sx) * 0.45, sy + (fy - sy) * 0.45, 0.66),
            (sx + (fx - sx) * 0.80, sy + (fy - sy) * 0.80, 0.32), (fx, fy, TOP + 0.02)]


def bar(b, line, wide, high, part):
    """Bar of rectangular section along points that never run upright."""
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
        fx, fy = foot
        b.box((fx, fy - 0.01, TOP + 0.045), (0.22, 0.20, 0.09), "steel", taper=0.03, floor=True)  # the buildup shows the sole
        if damaged:
            # The stumps at the split; of the left claw the lower half has swung out on its foot, of the right one it still stands.
            stump = line[:2] + [tuple(mix(np.array(line[1]), np.array(line[2]), 0.42 - 0.14 * i))]
            bar(b, stump, wide[:3], high[:3], "team")
            broken_end(b, stump[-1], np.array(line[2]) - line[1])
            if i == 0:
                rest = [(-1.80, -1.24, 0.60), (-1.60, -1.27, 0.40), (-1.38, -1.30, 0.22), (fx, fy, TOP + 0.02)]
            else:
                rest = [(-0.74, -0.74, 0.55), tuple(mix(np.array(line[2]), np.array(line[3]), 0.55)), line[3], line[4]]
            bar(b, rest, wide[1:], high[1:], "team")
            broken_end(b, rest[0], np.array(rest[0]) - rest[1])
            continue
        bar(b, line, wide, high, "team")


def unit(v):
    return np.array(v, float) / np.linalg.norm(v)


def broken_end(b, at, way):
    """Three splinters in a fracture."""
    way = np.array(way, float) / np.linalg.norm(way)
    side = np.cross(way, (0, 0, 1.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, way)
    for u, v, reach in ((-0.03, 0.0, 0.085), (0.025, 0.025, 0.05), (0.02, -0.03, 0.07)):
        c = np.array(at) + side * u + up * v
        base = [tuple(c - way * 0.02 + side * p * 0.028 + up * q * 0.03) for p, q in ((-1, -1), (1, -1), (0, 1))]
        with solid(b):
            b.loft([base, [tuple(c + way * reach + (np.array(q) - c) * 0.12) for q in base]], "torn")


TIERS = [(1.10, 1.98, 0.275, 0.0, 0.30), (1.11, 1.93, 0.250, 0.32, 0.51), (1.125, 1.86, 0.220, 0.53, 0.705), (1.14, 1.72, 0.190, 0.725, 1.075)]  # y from, to, half width, heights


def storey(b, tier, last, part="tower"):
    from asset_lib import rect

    y0, y1, hx, z0, z1 = tier
    cx, back, slim = -0.95, 0.15 if last else 0.10, 0.045 if last else 0.012  # the top storey narrows all the way up
    b.loft([rect(cx, (y0 + y1) / 2, z0, hx, (y1 - y0) / 2, 0.05), rect(cx, (y0 + y1 - back * 0.7) / 2, z1 - 0.040, hx - slim, (y1 - y0 - back * 0.7) / 2, 0.05),
            rect(cx, (y0 + y1 - back) / 2, z1, hx - slim - 0.038, (y1 - y0 - back) / 2 - 0.040, 0.04)], part, floor=not last)


def tower(b, damaged):
    from asset_lib import rect

    b.bone = "tower"
    cx = -0.95
    # The core fills the joints between four storeys, each a wedge that is longer at its foot.
    b.loft([rect(cx, 1.52, 0.0, 0.20, 0.36, 0.04), rect(cx, 1.45, 0.80, 0.150, 0.26, 0.04)], "gap", floor=False)
    for k, tier in enumerate(TIERS[:3] if damaged else TIERS):
        storey(b, tier, k == 3)
    if damaged:
        # The top storey is torn open: walls of uneven height, black inside, its frame still stands.
        y0, y1, hx, z0, z1 = TIERS[3]
        base = rect(cx, (y0 + y1) / 2, 0, hx, (y1 - y0) / 2, 0.05)
        line = [tuple(mix(np.array(p[:2]), np.array(q[:2]), i / 4)) for p, q in zip(base, base[1:] + base[:1]) for i in range(4)]
        rng = np.random.default_rng(8)
        # What is left is highest at the far right corner, as in the sprite.
        high = [z0 + 0.06 + 0.27 * max(0.0, min(1.0, 0.45 + 1.5 * (x - cx) + 0.9 * (y - 1.40))) + 0.075 * rng.uniform(-1, 1) for x, y in line]
        inn = [(cx + (x - cx) * 0.80, 1.445 + (y - 1.445) * 0.87) for x, y in line]
        b.loft([[(x, y, z0) for x, y in line], [(x, y, h) for (x, y), h in zip(line, high)], [(x, y, h - 0.012) for (x, y), h in zip(inn, high)], [(x, y, z0 + 0.03) for x, y in inn]], ["tower", "torn", "core"], top="core", floor=True)
        for x, y, h, lean in ((-1.07, 1.24, 0.32, 0.02), (-1.00, 1.42, 0.27, -0.03), (-0.86, 1.30, 0.20, 0.03), (-0.90, 1.60, 0.31, 0.01)):
            b.beam((x, y, z0), (x + lean, y + lean, z0 + h), 0.045, 0.055, "torn")
        b.beam((-1.075, 1.20, z0 + 0.20), (-0.96, 1.46, z0 + 0.22), 0.040, 0.045, "torn")
    # Rungs of steel up the side towards the camera.
    for y in (1.30, 1.60):
        b.beam((cx + 0.285, y + 0.05, 0.12), (cx + 0.225, y, 0.69), 0.055, 0.050, "steel")


def section(x, d=0.0, deep=0.0):
    """Cross-section of the wing, an A with a flat, level top. d: metres inwards, deep: how far only the flanks lie back."""
    w, t, h = TAIL_W - d - deep, TAIL_T - 0.6 * d - deep * 0.7, TAIL_H - max(d, 0.0)
    half = [(w, 0.0), (mix(w, t, 0.30), 0.30 * h), (mix(w, t, 0.62), 0.62 * h), (t + 0.012, 0.95 * h), (t - 0.018, h)]
    return [(x, TAIL_Y - v, z) for v, z in half] + [(x, TAIL_Y + v, z) for v, z in half[::-1]]


# Thick plates on the flanks of the wing, in shares of its length: from, to, how far they lie back, surface. One straight line
# from the tower to the free end: the owner saw the two blocks of the sprite as a bend.
PLATES = [(0.0, 0.11, 0.0, "shell"), (0.11, 0.135, 0.045, "tower"), (0.135, 0.25, 0.0, "plate"), (0.25, 0.275, 0.045, "tower"), (0.275, 0.385, 0.0, "shell"), (0.385, 0.415, 0.045, "tower"),
          (0.415, 0.53, 0.0, "shell"), (0.53, 0.555, 0.045, "tower"), (0.555, 0.70, 0.0, "plate"), (0.70, 0.725, 0.045, "tower"), (0.725, 0.82, 0.0, "shell"), (0.82, 0.845, 0.045, "tower"), (0.845, 0.945, 0.0, "plate")]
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
        if damaged and u0 > 0.52:
            break
        rows += [section(at_(u0) + 0.002, 0.0, deep), section(at_(u1), 0.0, deep)]
        parts += [part, "tower"]
    if damaged:
        wreck(b, rows, parts, at_)
    else:
        # Thick lip and the dark mouth at the free end.
        for dx, d in ((-0.12, -0.012), (-0.015, -0.012), (0.0, 0.006), (0.0, 0.075), (-0.12, 0.085)):
            rows.append(section(x1 + dx, d))
        with solid(b):
            b.loft(rows, parts[:-1] + ["rib", "rib", "rib", "rib", "hole"], top="hole")
        for y in (-0.15, 0.15):
            high = TAIL_H * 0.86 - 0.02
            b.box((x1 - 0.045, TAIL_Y + y, high / 2), (0.05, 0.06, high), "steel")
    for i, u in enumerate(RIBS):
        if damaged and u > 0.55:
            continue
        pts = section(at_(u))
        rear = [mix(np.array(pts[-4]), np.array(pts[-3]), 0.24), *pts[-3:]]  # ends below the edge, else its head stands pale against the ground
        for part, m in ((pts[:4], -1), (rear, 1)):
            strip(b, part, [(0, m, 0.42)] * 4, 0.095 if i % 3 else 0.13, 0.055 if i % 3 else 0.075, "rib")
    # A lattice girder over the dark top: two booms and a zigzag between them, sunk into the plate.
    lo, hi, bays = 0.015, 0.93, 11
    for m in (-1, 1):
        strip(b, [(at_(q), TAIL_Y + m * 0.240, TAIL_H - 0.008) for q in (lo, 0.53 + 0.03 * m if damaged else hi)], [(0, 0, 1)] * 2, 0.064, 0.060, "truss")
    for i in range(6 if damaged else bays):
        a, c, m = mix(lo, hi, i / bays), mix(lo, hi, (i + 1) / bays), 1 if i % 2 else -1
        b.beam((at_(a), TAIL_Y - m * 0.243, TAIL_H + 0.010), (at_(c), TAIL_Y + m * 0.243, TAIL_H + 0.010), 0.056, 0.050, "truss")
    # The lamp on the top; it burns in the variant "wing_lamp".
    x, y, z = WING_LAMP
    b.lathe((x, y, z - 0.062), [(0.085, -0.02, "steel"), (0.080, 0.030, "steel"), (0.062, 0.045, "steel"), (0.052, 0.045, "lamp"), (0.040, 0.078, "lamp"), (0.0, 0.092, "lamp")], 10)
    # The free end slopes like the flanks.
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[count:]:
        k = min(1.0, max(0.0, (v.co.x - x1 + 0.45) / 0.45))
        v.co.x += 0.13 * k * (1 - v.co.z / TAIL_H)


def fine(points, n):
    """The same outline with n points on every side."""
    p = [np.array(q, float) for q in points]
    return [mix(a, c, i / n) for a, c in zip(p, p[1:] + p[:1]) for i in range(n)]


def wreck(b, rows, parts, at_):
    """The outer half of the wing, blown open: a ragged end, black inside, bent frames, the lip of the mouth still on its feet."""
    rng = np.random.default_rng(6)
    n = 3
    rows = [fine(r, n) for r in rows]
    jag = rng.uniform(-0.07, 0.09, len(rows[0])) + 0.04 * np.sin(np.arange(len(rows[0])) * 0.9)
    last = fine(section(at_(0.588)), n)
    inner = fine(section(at_(0.588), 0.055), n)
    deep = fine(section(at_(0.44), 0.065, 0.0), n)
    rows.append([p + (j, 0, 0) for p, j in zip(last, jag)])
    rows.append([p + (j, 0, 0) for p, j in zip(inner, jag)])
    rows.append(deep)
    with solid(b):
        b.loft([[tuple(p) for p in r] for r in rows], parts[:len(rows) - 4] + ["shell", "torn", "core"], top="core")
    # A burnt heap where the hall was, and what stands of the flanks.
    heap(b, at_(0.46), at_(0.955), TAIL_Y - TAIL_W + 0.02, TAIL_Y + TAIL_W - 0.02)
    for m, high in ((-1, (0.34, 0.19, 0.27, 0.15, 0.22, 0.14, 0.27, 0.42)), (1, (0.40, 0.33, 0.36, 0.22, 0.27, 0.16, 0.25, 0.42))):
        us = np.linspace(0.57, 0.955, len(high))
        out, inn = [], []
        for u, h in zip(us, high):
            y = m * (TAIL_W + 0.03 - 0.34 * h)
            out.append([(at_(u), TAIL_Y + m * (TAIL_W + 0.03), 0.0), (at_(u), TAIL_Y + y, h)])
            inn.append([(at_(u), TAIL_Y + m * (TAIL_W - 0.03), 0.0), (at_(u), TAIL_Y + y - m * 0.055, h - 0.01)])
        with solid(b):
            b.loft([[o[0], o[1], i[1], i[0]] for o, i in zip(out, inn)], "shell")
    for u, stop, lean in ((0.655, 0.80, 0.03), (0.75, 0.52, -0.04), (0.865, 0.66, 0.05)):
        pts = section(at_(u), 0.05)
        for side, k in ((pts[:5], stop), (pts[::-1][:5], 1.0 if u < 0.7 else 0.72)):
            c = [np.array(q) for q in side]
            whole = c[0], c[2], c[4]
            top = mix(whole[1], whole[2], k)
            for p, q in ((whole[0], whole[1]), (whole[1], top)):
                b.beam(p, tuple(np.array(q) + (lean * (q[2] / TAIL_H), 0, 0)), 0.050, 0.055, "torn")
    x1 = TAIL[1]
    feet = section(x1 - 0.06, -0.045)
    for pts, k in ((feet[:4], 0.55), (feet[::-1][:4], 1.0)):
        c = [np.array(q) for q in pts]
        if k < 1:
            c = [c[0], c[1], mix(c[1], c[2], k)]
        for p, q in zip(c, c[1:]):
            b.beam(p, q, 0.12, 0.09, "rib")
        way = unit(c[-1] - c[-2])
        for v, reach in ((-0.040, 0.075), (0.0, 0.035), (0.038, 0.10)):  # torn off
            b.beam(c[-1] - way * 0.03 + (v, 0, 0), c[-1] + way * reach + (v * 1.2, 0, 0), 0.040, 0.075 - 0.3 * reach, "torn")


def bits(b, spots, seed=3):
    """Broken plates that lie flat: (x, y, size, part)."""
    rng = np.random.default_rng(seed)
    for x, y, s, part in spots:
        turned, sides = rng.random() * math.tau, 5
        base = [(x + s * 0.62 * math.cos(turned + math.tau * i / sides) * k, y + s * 0.42 * math.sin(turned + math.tau * i / sides) * k) for i, k in enumerate(0.75 + 0.5 * rng.random(sides))]
        lift = s * (0.12 + 0.35 * rng.random(sides))
        b.prism([(u, v, 0.0) for u, v in base], [(x + (u - x) * 0.85, y + (v - y) * 0.85, h) for (u, v), h in zip(base, lift)], part)


def heap(b, x0, x1, y0, y1):
    """What is left of the roof: a low, uneven field of burnt sheets that runs out raggedly over the slab."""
    rng = np.random.default_rng(12)
    nx, ny = 13, 9
    grid = []
    for i in range(nx + 1):
        row = []
        for j in range(ny + 1):
            u, v = i / nx, j / ny
            rim = min(1.0, 4.5 * min(1 - u, v, 1 - v))
            high = (mix(0.27, 0.12, u) + rng.uniform(-0.055, 0.075)) * rim
            wild = 0.045
            if u > 0.6 and 0 < j < ny:  # broken up as far as its edge, which runs out in tongues over the slab
                high = max(high, 0.02) + rng.uniform(-0.02, 0.09) * (i < nx)
                wild = 0.06 if i < nx else 0.15
            row.append(b.bm.verts.new((mix(x0, x1, u) + rng.uniform(-wild, wild) * (i > 0) + (1 - rim) * 0.05 * math.sin(7 * v), mix(y0, y1, v) + rng.uniform(-0.04, 0.04), max(TOP + high, TOP - 0.02 + 0.05 * rim))))
        grid.append(row)
    for i in range(nx):
        for j in range(ny):
            p, q, r, s = grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]
            for tri in (((p, q, r), (p, r, s)) if (i + j) % 2 else ((p, q, s), (q, r, s))):
                b.face(tri, "core")
    for x, y, s in ((x1 + 0.03, y0 + 0.30, 0.19), (x1 + 0.12, y0 + 0.62, 0.13), (x1 - 0.02, y0 + 0.80, 0.21), (x1 + 0.09, y0 + 0.44, 0.08)):  # single sheets
        turned = rng.random() * math.tau
        base = [(x + s * 0.7 * math.cos(turned + math.tau * i / 5) * k, y + s * 0.5 * math.sin(turned + math.tau * i / 5) * k) for i, k in enumerate(0.7 + 0.6 * rng.random(5))]
        b.prism([(u, v, TOP - 0.01) for u, v in base], [(u, v, TOP + s * h) for (u, v), h in zip(base, 0.10 + 0.45 * rng.random(5))], "core")
    for i, k in ((0.20, 0.3), (0.45, 0.62), (0.62, 0.28), (0.80, 0.70), (0.90, 0.35)):
        x, y = mix(x0, x1, i), mix(y0, y1, k)
        a = rng.random() * math.pi
        dx, dy = 0.19 * math.cos(a), 0.19 * math.sin(a)
        b.beam((x - dx, y - dy, TOP + 0.10), (x + dx, y + dy, TOP + 0.23 - 0.08 * i), 0.050, 0.045, "torn")


def cup(b, k, damaged=False):
    b.bone = f"cup {k}"
    if damaged:  # half of its collar is left, black inside
        x, y = CUPS[k]
        with b.at(loc=(x, y, 0.0), rot=(7, -5, 0)):
            arc(b, [(0.18, 0.0), (0.245, 0.06), (0.245, 0.135), (0.215, 0.165), (0.175, 0.13)], 40, 205, 9, "team")
            b.lathe((0, 0, 0), [(0.19, 0.03, "core"), (0.10, 0.075, "core"), (0, 0.06, "core")], 12)
            b.lathe((0.03, -0.02, 0), [(0.10, 0.05, "steel"), (0.09, 0.12, "steel"), (0.05, 0.15, "torn"), (0, 0.10, "torn")], 9)
        return
    b.lathe((*CUPS[k], 0.03), [(0.20, -0.03, "team"), (0.245, 0.04, "team"), (0.245, 0.115, "team"), (0.215, 0.145, "team"), (0.185, 0.125, "team"), (0.165, 0.10, "gap"), (0.150, 0.12, "steel"),
                            (0.150, 0.17, "steel"), (0.118, 0.215, "steel"), (0.088, 0.218, "lamp"), (0.076, 0.238, "lamp"), (0.048, 0.256, "lamp"), (0.0, 0.265, "lamp")], 14)


def star(b):
    """What burns in the lamp of the wing: red, orange, yellow and a white and yellow star, one inside the other; the clip lets them take turns."""
    at = np.array(WING_LAMP)
    for i, r in enumerate((0.054, 0.058, 0.062)):
        b.bone = f"glow {i}"
        b.lathe(tuple(at), [(0.0, -r * 0.6, f"glow_{i}"), (r, -r * 0.2, f"glow_{i}"), (r * 0.85, r * 0.5, f"glow_{i}"), (0.0, r * 0.95, f"glow_{i}")], 8)
    b.bone = "glow 3"
    b.lathe(tuple(at), [(0.0, -0.05, "glow_3"), (0.075, 0.0, "glow_3"), (0.052, 0.055, "glow_3"), (0.0, 0.075, "glow_3")], 8)
    side, up, out = np.array((0.7071, 0.7071, 0)), np.array((-0.3536, 0.3536, 0.866)), np.array((0.6124, -0.6124, 0.5))
    for way, across, reach in ((side, up, 0.18), (-side, up, 0.18), (up, side, 0.15), (-up, side, 0.12)):
        c = at + (0, 0, 0.015)
        base = [b.bm.verts.new(tuple(c + across * 0.045 * u + out * 0.045 * v)) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        tip = b.bm.verts.new(tuple(c + way * reach))
        turn = 1 if np.dot(np.cross(across, out), way) > 0 else -1
        for i in range(4):
            b.face((base[i], base[(i + 1) % 4], tip)[::turn], "glow_2")


PICTURES = (None, 0, 0, 1, 2, 3, 2, 1, 1, 0)  # which one burns in the ten pictures of the sprite


def shine(t):
    out = {}
    for i in range(4):
        # Both ends count, so that nothing blinks between two pictures.
        on = any(PICTURES[k] == i and k / 10 - 1e-4 <= t <= (k + 1) / 10 + 1e-4 for k in range(10))
        out[f"glow {i}"] = ((0, 0, 0), (0, 0, 0), (1.0 if on else 0.01,) * 3)
    return out


LOOPS = {"wing_lamp": ({f"glow {i}": (None, tuple(np.subtract(WING_LAMP, (0, 0, 0.02)))) for i in range(4)}, {"glow": (CHASE["seconds"], shine)})}


def shape(b, variant):
    if variant == "wing_lamp":
        star(b)
        return
    damaged = variant == "damaged"
    pad(b, damaged)
    dome(b, damaged)
    beam(b, damaged)
    tower(b, damaged)
    tunnel(b, damaged)
    cup(b, 0)
    cup(b, 1, damaged)
    prune(b, ("back", "gap", "side", "hole", "team", "steel"), turns=36, ups=(5, 20, 30, 40, 60), spare=lambda bone, part, n: n.z > 0.8 or part == "ring" and n.z < -0.3 or damaged and part in ("torn", "core"))
    if damaged:
        b.bone = "pad"
        bits(b, ((1.50, -0.98, 0.24, "team"), (1.62, -0.82, 0.13, "steel"), (1.30, -1.12, 0.17, "side"), (1.42, -1.13, 0.09, "steel"), (1.66, -1.02, 0.08, "team")))
        with b.at(loc=(0, 0, TOP)):
            bits(b, ((-0.02, -0.50, 0.15, "ring"), (0.14, -0.22, 0.10, "ring"), (0.92, 0.42, 0.17, "shell"), (1.22, 0.50, 0.12, "rib"), (0.62, 0.52, 0.10, "shell"), (-0.45, 0.66, 0.12, "tower")))


def lights(b, damaged):
    look = (1, -1, 1.15)

    def spot(c, normal, wide, row):
        b.glow(c, normal, wide, wide, row, (0, 0, 1) if abs(normal[2]) < 0.9 * math.hypot(*normal) else (-1, 1, 0))

    for k, row in ((0, 1), (1, 3)):
        if damaged and k == 1:
            continue
        x, y = CUPS[k]
        spot((x + 0.075, y - 0.075, 0.33), look, 0.62, row)  # in front of the whole lamp
    x, y = DOME
    for turn, r, z, row in ((-36, 0.875, 0.225, 1), (18, 0.72, 0.42, 5), (-100, 0.875, 0.225, 6)):
        if damaged and row == 5:
            continue
        a = math.radians(turn)
        spot((x + r * math.cos(a), y + r * math.sin(a), z), (math.cos(a), math.sin(a), 0.5), 0.26, row)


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


# --- Paint. Tones are steps of L, set by measuring part by part in the game picture against the same place in the sprite.

TONE = dict(ring=1, dome=5, steel=-20, back=-10, tower=-12, shell=-7, plate=2, rib=4, truss=6, team=1)


def paint(t, variant):
    import materials as m
    from paint_lib import mix, noise, rgb, step

    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p.T
    if variant == "wing_lamp":
        for i, c in enumerate(((200, 14, 0), (222, 76, 0), (232, 128, 8), (255, 238, 176))):
            s = t[f"glow_{i}"]
            k = 0.62 + 0.38 * step(-0.03, 0.05, z[s] - WING_LAMP[2])[:, None]  # darker towards its socket, else it looks like a flat disc
            t.col[s], t.glow[s], t.rough[s], t.metal[s], t.ao[s] = rgb(*c) * 0.4, rgb(*c) * k, 0.6, 0, 1
        return
    unround(t)
    # The pad lies open first during the buildup: hardly any shadow of what comes later.
    up = t["pad side"]
    t.ao[up] = np.maximum(t.ao[up], 0.80)

    # The pad: Nod's concrete, grey in the middle, ochre towards the rim and in the corner between dome and wing.
    from scipy.spatial import cKDTree

    line = np.array(pad_line(), np.float32)
    edge = np.concatenate([mix(a, c, np.linspace(0, 1, 24, endpoint=False)) for a, c in zip(line, np.roll(line, -1, 0))])
    s = t["pad side"]
    rim = cKDTree(edge).query(p[s][:, :2], workers=8)[0].astype(np.float32)
    t.edge[s] = 0
    nod_slab(t, s, np.maximum(rim, 0.075), rim * 0 + 9, stains=0.55, warm=True)  # no dirt round dome and wing: the buildup shows the bare slab
    grey = step(0.20, 0.55, rim + 0.30 * (noise(p[s], 3.0, 4, 19) - 0.5))
    drift = step(0.46, 0.18, np.hypot(x[s] + 0.24, y[s] - 0.52) + 0.24 * (noise(p[s], 6, 4, 18) - 0.5))
    m.retint(t, s, to=(280, 1.5), w=0.85 * grey * (1 - drift))
    t.col[s] = mix(t.col[s], rgb(140, 112, 58), 0.60 * np.maximum(drift, 0.8 * (1 - grey) * step(0.40, 0.62, noise(p[s], 3.4, 5, 8))))
    m.darken(t, s, 6 + 2 * grey + 9 * step(0.52, 0.70, noise(p[s], 2.6, 5, 15)))
    m.darken(t, s, 7 * step(0.7, 1.2, x[s]))
    # Its terraces: a dark worn line along each step.
    s = t["pad"] & (n[:, 2] < 0.93)
    m.darken(t, s, 9)

    # The dome: brushed steel, the shoulders bright, the upright bands dark; streaks of light that run up it.
    a, r = np.degrees(np.arctan2(y - DOME[1], x - DOME[0])), np.hypot(x - DOME[0], y - DOME[1])
    glint = 0.5 + step(0.30, 0.62, r) * (-0.5 + noise(np.stack([np.cos(np.radians(a)) * 2.6, np.sin(np.radians(a)) * 2.6, z * 0.4], 1).astype(np.float32), 1.0, 3, 501))
    for part in ("ring", "dome"):
        s = t[part]
        nod_steel(t, s, "nod_panel", TONE[part], 0.7, 0.34)
        m.darken(t, s, -22 * (step(0.44, 0.66, glint[s]) - 0.45) + 6 * step(0.56, 0.70, noise(np.stack([a[s] * 0.35, r[s] * 9, z[s] * 9], 1).astype(np.float32), 1.0, 3, 502)))
        t.metal[s] = 0.25
    # The light comes from the left: half of it lies in the shade, and the cap has clouds instead of rays.
    s = t["ring dome"]
    cloud = noise(p[s], 2.4, 4, 504)
    m.darken(t, s, 21 * step(-62, -10, a[s]) * step(120, 80, a[s]) + 20 * (step(0.40, 0.62, cloud) - 0.45))
    s = t["ring"]
    for _, lo, hi in (*RINGS, (PLATE, 0.47, 0.62)):  # every disc is darkest at its foot, where the one below it juts out
        k = np.clip((z[s] - TOP - lo) / (hi - lo), -0.1, 1.1)
        m.darken(t, s, 15 * step(0.55, 0.05, k) * (k > -0.02) * (k < 1.02))
    s = t["dome"]
    for (_, _, hi), above in zip(RINGS, (RINGS[1][0], PLATE)):  # and so is the tread round it
        m.darken(t, s, 13 * step(0.085, 0.01, r[s] - above) * (np.abs(z[s] - TOP - hi) < 0.03))
    m.smudge(t, t["ring dome"], "stain", 0.30 * step(0.58, 0.72, noise(p[t["ring dome"]], (5, 5, 3), 4, 503)))
    for part in ("steel", "back", "rib", "truss"):
        nod_steel(t, t[part], dict(steel="nod_main", back="machinery", rib="nod_panel", truss="machinery")[part], TONE[part])
    m.retint(t, t["truss"], to=(48, 13))

    # Tower: the side towards the light pale, the other one nearly black, fine lines across the storeys.
    s = t["tower"] & (x < TAIL[0] - 0.01) & (y > 1.0)
    nod_steel(t, t["tower"], "nod_main", TONE["tower"])
    left = np.clip(-n[s, 1], 0, 1) * (np.abs(n[s, 2]) < 0.5)
    m.darken(t, s, -36 * left * np.where(z[s] > 0.70, 1, 0.45) + 17 * np.clip(n[s, 0], 0, 1))
    band = step(0.30, 0.42, np.abs(z[s] / 0.062 % 1 - 0.5)) * (np.abs(n[s, 2]) < 0.6) * ((np.abs(z[s] - 0.62) < 0.06) | (np.abs(z[s] - 0.90) < 0.12) | (np.abs(z[s] - 0.42) < 0.05)) * step(0.27, 0.25, np.abs(y[s] - 1.46))
    m.darken(t, s, 12 * band * (n[s, 0] > 0.5))
    nod_grime(t, s, y[s] + x[s], -z[s], 0.9, seed=11, broad=3.0)

    # Wing: dark sheets of different age, paler towards the foot; its top is black.
    for part in ("shell", "plate"):
        s = t[part]
        k = np.floor((x[s] - TAIL[0]) / 0.36 + 0.3)
        nod_steel(t, s, "nod_main" if part == "shell" else "nod_panel", TONE[part])
        m.darken(t, s, 5 * (((k * 0.618) % 1) - 0.5) - 13 * step(0.34, 0.06, z[s]) + 3)
        nod_grime(t, s, x[s], -z[s], 1.1, seed=13, broad=5.0)
    s = t["plate shell"] & (np.abs(n[:, 2]) < 0.8)
    m.darken(t, s, 9 * step(0.012, 0.005, np.abs(z[s] - np.where(t["plate"][s], 0.62, 0.28) * TAIL_H)))
    s = t["plate shell tower"] & (n[:, 2] > 0.85) & (z > TAIL_H - 0.06) & (y < 1.6) & (y > 0.8) & (x > TAIL[0] - 0.01)
    nod_steel(t, s, "nod_main", -13)
    nod_grime(t, s, x[s], y[s], 1.0, seed=15)
    s = t["rib shell plate"] & (x > 0.8)  # the sprite falls off towards the free end
    m.darken(t, s, np.where(t["rib"][s], 12, 9) * step(0.85, 1.35, x[s]))
    m.darken(t, t["rib"] & (y > TAIL_Y + 0.1) & (n[:, 2] > 0.3) & (z > TAIL_H - 0.12), 14)  # heads of the rear ribs
    for part in ("shell plate rib tower", "ring"):
        s = t[part]
        m.foot(t, s, TOP * 0.6, high=0.13, name="stain", k=0.45)
    m.chips(t, t["shell plate tower"], size=0.4)
    t.ao[t["ring dome"]] = np.maximum(t.ao[t["ring dome"]], 0.45)
    m.retint(t, t["shell plate rib tower ring dome steel back"], to=(272, 2.5), w=0.5)
    m.finish(t, t["ring dome steel back tower shell plate rib truss"])

    nod_black(t, t["gap"], np.where(r[t["gap"]] < 0.62, 0.45, 0.85))
    nod_black(t, t["hole"])
    under = t["back"] & (z < TOP + 0.05) & (n[:, 2] < -0.5)  # of the dome; only the buildup shows it
    nod_black(t, t["back"] & ~under, 0.45)
    t.ao[under] = 0.75
    m.darken(t, under, -6 + 12 * step(0.35, 0.65, np.abs(a[under] / 15 % 1 - 0.5) * 2) * step(0.36, 0.40, r[under]))
    s = t["team"]
    calm_red(t, s, TONE["team"], [(*FEET[0], 0.25, 0.22), (*FEET[1], 0.25, 0.20), (SPLIT[0], 0.55, BEAM_Z, 0.22), (*CUPS[0], 0.1, 0.20)], seed=3, low=np.where(z[s] < 0.3, z[s] - TOP, 9))
    s = t["lamp"]
    t.col[s], t.rough[s], t.metal[s] = rgb(120, 122, 132), 0.45, 0
    m.darken(t, s, 14 * np.clip(n[s, 0], 0, 1))
    s = t["lamp"] & (z > 0.35)
    t.col[s], t.glow[s] = rgb(110, 26, 14), rgb(34, 5, 0)
    if damaged:
        paint_damage(t)


SPLITS = [[(1.55, -0.95), (1.28, -0.62), (1.32, -0.30), (0.98, -0.05), (0.92, 0.28)], [(1.28, -0.62), (0.90, -0.70), (0.62, -0.52)], [(0.98, -0.05), (0.66, -0.10)],
          [(-0.05, -0.98), (0.14, -0.72), (0.05, -0.50)]]  # in the pad


def paint_damage(t):
    import materials as m
    from paint_lib import fractures, noise, step
    from scipy.spatial import cKDTree

    p, n = t.p, t.n
    x, y, z = p.T
    s = t["torn"]
    m.coat(t, s, "gap", 10)
    m.smudge(t, s, "rust", 0.60 * step(0.46, 0.60, noise(p[s], 6, 4, 9)))
    t.metal[s], t.rough[s] = 0, 0.8
    nod_black(t, t["core"], 0.95)
    t.ao[t["core"]] = 0.5  # one tone, else the faces of the pocket show
    s = t["core"] & (x > 0.2) & (y > 0.4) & (z < 0.42) & (n[:, 2] > 0.3)  # the heap: olive black, no two sheets alike
    m.coat(t, s, "gap", 0)
    m.retint(t, s, to=(105, 9))
    m.darken(t, s, 4 + 22 * (0.5 - noise(p[s], 7, 4, 41)) - 9 * step(0.60, 0.72, noise(p[s], (18, 6, 18), 3, 42)))
    m.smudge(t, s, "rust", 0.4 * step(0.58, 0.70, noise(p[s], 8, 3, 43)))
    t.metal[s], t.rough[s], t.ao[s] = 0, 0.85, np.maximum(t.ao[s], 0.5)
    whole = t["ring dome steel back tower shell plate rib team truss pad"]
    from_ = p[t["torn"] & (z > 0.13)][::4]
    d, _ = cKDTree(from_).query(p[whole], distance_upper_bound=0.7, workers=8)
    m.wounds(t, whole, np.minimum(d, 9) * 1.5 + 0.045)
    s = t["pad side"]
    for cx, cy, r in ((1.27, -0.76, 0.46), (0.95, 0.55, 0.42), (1.45, 0.62, 0.34), (1.62, 1.10, 0.46), (-0.10, -0.35, 0.30)):
        far = np.hypot(x[s] - cx, y[s] - cy) / r + 0.5 * (noise(p[s], 6, 4, 33) - 0.5)
        m.smudge(t, s, "soot", 0.75 * step(1.0, 0.35, far))
    s = t["rib"] & (x > 1.3)  # what stands of the lip
    m.smudge(t, s, "soot", 0.25 + 0.55 * step(0.10, 0.34, z[s] + 0.12 * (noise(p[s], 8, 3, 47) - 0.5)))
    mask = np.zeros(len(z), np.float32)
    s = t["pad"]
    rough = 0.06 * np.stack([noise(p[s], 8, 3, 36 + i) - 0.5 for i in range(2)], 1)
    mask[s] = crack_lines(p[s][:, :2] + rough, SPLITS, 0.030)
    s = t["ring dome shell tower"]
    far = np.minimum(np.linalg.norm((p[s] - np.float32(HOLE)) / (1, 1.1, 1), axis=1), np.linalg.norm(p[s] - np.float32((0.5, 0.85, 0.3)), axis=1))
    mask[s] = fractures(p[s] * 0.8) * step(0.62, 0.45, far)
    m.cracks(t, slice(None), mask)
