"""GDI Service Depot (GADEPT), 3x3 cells: a flat seven-sided plate to drive on, 5 cm high, and behind its -X edge the
machine: a low deck in the owner's colour, a ribbed drum with two hoops, and the hood that covers it. The hood lies closed over the sunken
drum while the depot is idle; it tips open and the drum comes up when a vehicle is repaired.

Third version, December 2026. Kept from the second: all places and heights, the lamps, the clips and the movement of the arm. New: the
paint (steel plates in grey instead of the lilac floor, concrete rim with a slope that is wide enough to be seen), the arm from few thick bars,
the pit in the damaged plate, rounder hoops; the bands on the cheeks of the hood are paint.

Every place was measured in the original sprites (GADEPT, GADEPTBB and the animations). What moves there:
  GADEPT_A  always: lamps along the lines of the plate           -> lights()
  GADEPT_B  always: the lens of the drum flares up and fades     -> variant "arm", bone "flare"; only at work, as the hood covers it otherwise
  GADEPT_C  a vehicle is repaired: hatch, arm, welding, back     -> variant "arm", clips "extend", "work", "retract"
  GADEPT_D  a vehicle is repaired: the whole floor flashes       -> variant "floor_lights", clip "flash"
The variant "arm" holds all that moves: hood, drum, leaves of the hatch, arm. It is always shown and rests at the first frame of "extend",
where the hood is closed. Everything is modelled with the hood open and the drum up, as the sprite shows it."""
import math

import numpy as np
from buildup_poses import grow, mix, move, ramp, turn
from kit import prune, solid
from materials_gdi import hull_light, hull_wear, nicks, only, rain_runs

NAME = "gdi_service_depot"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_service_depot_art.tres"
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
SIZE = {"": 2048, "damaged": 2048, "arm": 1024, "arm_damaged": 1024, "floor_lights": 1024, "floor_lights_damaged": 1024}
VARIANTS = ("", "damaged", "arm", "arm_damaged", "floor_lights", "floor_lights_damaged")
PARTS = ["slope", "base", "rim", "disc", "tread", "deck", "team", "gold", "steel", "bright", "dark", "drum", "lens", "wing", "lip", "back", "roof", "rust", "hose", "lattice", "tool", "joint", "leaf", "spark", "flare", "lamp", "inside", "torn", "inner", "beam", "fallen", "debris"]
PARTS += [f"flash_{i}" for i in range(6)]
BEVEL = 0.012
SHARP = 33.0
# 28 ticks: the drum flares once, the lamps of the plate run three rounds (GADEPT_A: 5 frames of 2 ticks, GADEPT_B: 7 of 4).
CHASE = {"seconds": 28 / 15, "steps": 14, "row_delay": 1, "warm": (0.40, 0.36, 0.25), "pale": (0.42, 0.40, 0.34), "flare": (0.34, 0.33, 0.30), "deep": (0.20, 0.19, 0.18)}
# The floor while it repairs, GADEPT_D: 7 frames of 2 ticks, L 100 (pure white, one frame), 89, 76, 63, 53, 48, 48. Here the first ones are lower on purpose, so that
# lines, ring and feet stay readable: L 82, 76, 68, 58, 53, 51 in the game (measured on the free floor), then dark. Brightness of the glow per step; the game shows the lit floor + 1.9 x glow (linear).
FLOOR_SECONDS = 14 / 15
FLASH = (0.54, 0.48, 0.39, 0.26, 0.17, 0.12)

MIDDLE, WIDE = (0.08, -0.10), 2.32  # the plate has seven sides in the sprite (one corner is under the machine), and is a little off the ring
CORNERS = [22.5 + 360 / 7 * i for i in range(7)]
PLATE = [(MIDDLE[0] + WIDE * math.cos(math.radians(a)), MIDDLE[1] + WIDE * math.sin(math.radians(a))) for a in CORNERS]
RING = 1.70
FLOOR = 0.05
DRUM, DR = (-2.02, 0.49), 0.240  # x and height of its axis, which runs along Y, and its radius
ENDS = (-0.66, 0.24)
GAP = (-0.385, -0.015)  # between the hoops: here the hatch is
HATCH = (46, 134)  # its edges, in degrees from +X upwards
# The hood: back, panel and front edge (x); ends of the panel and of the hood (y); heights.
XB, XP, XR = -2.97, -2.66, -2.40
YP, YR = (-0.85, 0.44), (-1.13, 0.69)
Z0, ZP, ZR, ZB = 0.13, 1.14, 1.52, 0.96
HINGE = (-2.665, 0.395)  # x and height of the axle of the hood: a quarter turn lays it down over the machine
SINK = 0.60  # so far the drum goes down before the hood can close over its hoops
# Lines let into the plate with a lamp every 1/6 m: first lamp, direction, the frame of GADEPT_A that lights each one.
P = 0.167
LINES = (((0.01, 0.55), (0, 1), (0, 0, 0, 0, 2, 2, 2)), ((-0.32, 0.19), (1, 0), (1, 1, 1, 1, 1, 2, 2, 2, 2)), ((0.51, -1.45), (0, 1), (1, 1, 1, 1, 1, 2, 2, 4)), ((0.51, -0.13), (1, 0), (4, 3, 3, 0, 0)),
         ((0.50, 0.52), (1, 0), (2, 2, 2, 2, 2, 2, 2)), ((0.50, 0.86), (1, 0), (3, 3, 2, 2, 2, 3)), ((0.78, -0.35), (1, 0), (4, 4, 0, 0, 0)), ((0.78, -0.54), (1, 0), (4, 4, 1, 1, 1)),
         ((-0.27, -0.40), (1, 0), (0, 0, 0)), ((-0.27, -0.91), (1, 0), (3, 3, 3)))



def ringed(b, outline, center, radius, z, part, each=28):
    """Flat face between an outline and a round opening."""
    cx, cy = center
    corners = [math.atan2(y - cy, x - cx) % math.tau for x, y in outline]  # all stay; a regular step close to one is left out
    angles = sorted(corners + [a for a in (math.tau * i / each for i in range(each)) if min(abs((a - c + math.pi) % math.tau - math.pi) for c in corners) > 0.03])
    inner, outer = [], []
    for a in angles:
        dx, dy = math.cos(a), math.sin(a)
        best = 9.0
        for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
            ex, ey = x1 - x0, y1 - y0
            d = dx * ey - dy * ex
            if abs(d) > 1e-9:
                k = ((x0 - cx) * ey - (y0 - cy) * ex) / d
                u = ((x0 - cx) * dy - (y0 - cy) * dx) / d
                if k > 0 and -1e-6 <= u <= 1 + 1e-6:
                    best = min(best, k)
        inner.append(b.bm.verts.new((cx + radius * dx, cy + radius * dy, z)))
        outer.append(b.bm.verts.new((cx + best * dx, cy + best * dy, z)))
    n = len(angles)
    for i in range(n):
        j = (i + 1) % n
        b.face((inner[i], outer[i], outer[j], inner[j]), part)
        b._seam(inner[i], inner[j])
        b._seam(outer[i], outer[j])
    b._seam(inner[0], outer[0])


def quad(b, pts, part, toward):
    """Flat face that looks along `toward`, whatever the order of its corners."""
    p = [np.array(q, float) for q in pts]
    if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), toward) < 0:
        p = p[::-1]
    verts = [b.bm.verts.new(q) for q in p]
    b.face(verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])


# --- Damage: the finished model with pieces bitten out of it.

DOWN = (0.30, -0.14, 1.0)  # the way a bite goes through walls and roofs; no face lies along it
KEPT = ("inner", "inside", "beam", "torn", "fallen", "debris")
THICK = ("disc", "rim", "slope", "wing", "back", "roof", "team", "lip")
# (bone, parts or None for all, lowest z it reaches, z of the outline, thickness of the break, outline (x, y))
BITES = [
    # The pit in the plate: most of the right quarter, as in the sprite.
    ("disc", None, 0.02, FLOOR, 0.045, [(0.98, -0.10), (1.10, 0.06), (1.26, -0.04), (1.34, -0.24), (1.46, -0.02), (1.57, 0.16), (1.50, 0.34), (1.58, 0.52), (1.40, 0.74), (1.30, 0.96), (1.16, 0.84), (1.02, 0.98), (0.94, 0.72), (0.74, 0.66), (0.88, 0.46), (0.70, 0.30), (0.92, 0.14)]),
    ("disc", None, 0.02, FLOOR, 0.045, [(0.18, 0.92), (0.32, 0.98), (0.40, 1.10), (0.54, 1.06), (0.48, 1.22), (0.34, 1.20), (0.24, 1.30), (0.20, 1.12), (0.06, 1.06)]),
]


# --- Shape -----------------------------------------------------------------------------------------------------------------


def bite(b, bone, parts, low, level, outline, thick=0.055):
    """Cuts a hole of any outline (from gdi_barracks) through all faces of this bone above `low`, along DOWN, and gives the break its thickness. Builder.at()
    counts on the order of the corners, which this breaks: bite last."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    way = np.array(DOWN)
    flat = lambda p: Vector((p[0] - way[0] * (p[2] - level), p[1] - way[1] * (p[2] - level)))  # noqa: E731
    hole = [Vector(p) for p in outline]
    if sum(p.cross(q) for p, q in zip(hole, hole[1:] + hole[:1])) < 0:
        hole.reverse()
    lo, hi = [min(p[i] for p in hole) for i in (0, 1)], [max(p[i] for p in hole) for i in (0, 1)]
    b.bm.normal_update()
    names = {i: n for n, i in b.ids.items()}
    for f in list(b.bm.faces):
        if b.bones[f[b._bone]] != bone or names[f[b.part]] in KEPT or parts and names[f[b.part]] not in parts:
            continue
        if max(v.co.z for v in f.verts) < low:
            continue
        own = [flat(v.co) for v in f.verts]
        if any(max(p[i] for p in own) < lo[i] or min(p[i] for p in own) > hi[i] for i in (0, 1)):
            continue
        n, o = np.array(f.normal), np.array(f.verts[0].co)
        area = sum(p.cross(q) for p, q in zip(own, own[1:] + own[:1]))
        k, m = len(own), len(hole)
        verts, _, faces, _, _, owner = delaunay_2d_cdt(own + hole, [], [list(range(k))[::1 if area > 0 else -1], list(range(k, k + m))], 1, 1e-5)
        if not any(1 in w and 0 in w for w in owner):
            continue
        kept = [face for face, w in zip(faces, owner) if 0 in w and 1 not in w]

        def back(p):
            q = np.array((p.x, p.y, level), float)
            return q + way * (np.dot(o - q, n) / np.dot(way, n))

        gone = {frozenset((i, j)) for face, w in zip(faces, owner) if 0 in w and 1 in w for i, j in zip(face, face[1:] + face[:1])}
        deep = thick
        part, b.bone = names[f[b.part]], b.bones[f[b._bone]]
        smooth = {i: b.bm.verts.new(back(verts[i])) for face in kept for i in face}
        for face in kept:
            turned = face if area > 0 else face[::-1]
            b.face([smooth[i] for i in turned], part)
        sides = {}
        for face in kept:
            for i, j in zip(face, face[1:] + face[:1]):
                sides.setdefault(frozenset((i, j)), []).append((i, j))
        for key, users in sides.items():
            i, j = users[0]
            if len(users) == 1:
                b._seam(smooth[i], smooth[j])
                if key in gone and part in THICK:
                    p, q = back(verts[i]), back(verts[j])
                    if np.linalg.norm(p - q) > 0.004:
                        inside = np.cross(q - p, n) * (1 if area > 0 else -1)
                        quad(b, [p, q, q - n * deep, p - n * deep], "torn", inside)
        b.bm.faces.remove(f)
    for v in [v for v in b.bm.verts if not v.link_faces]:
        b.bm.verts.remove(v)


def rafter(b, a, c, wide, seed):
    """Burnt beam that broke at c: uneven in thickness, bent out of line, with a splintered end."""
    rng = np.random.default_rng(seed)
    a, c = np.array(a, float), np.array(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    side = np.cross((0, 0, 1.0), d)
    side /= np.linalg.norm(side)
    up = np.cross(d, side)
    rings = []
    for t, k in ((0.0, 1.0), (0.45, 1.05), (0.80, 0.90), (1.0, 0.60)):
        off = rng.uniform(-0.010, 0.010, 3) * (t > 0)
        rag = rng.permutation([-0.05, 0.01, 0.05, 0.11]) if t == 1 else np.zeros(4)
        rings.append([a + (c - a) * t + off + (side * x + up * y) * wide / 2 * k * rng.uniform(0.85, 1.12) + d * e for (x, y), e in zip(((-1, -1), (1, -1), (1, 1), (-1, 1)), rag)])
    with solid(b):
        b.loft(rings, "beam")


def crack_lines(outline, seed):
    """Cracks that leave the corners of a hole outwards and fork: [(from, to, width at both ends)] in the plane of its outline."""
    rng = np.random.default_rng(seed)
    pts = np.array(outline, float)
    middle, lines = pts.mean(0), []

    def run(at, angle, long, wide, forks):
        count = max(2, round(long / 0.07))
        for i in range(count):
            angle += rng.uniform(-0.55, 0.55)
            to = at + long / count * np.array((math.cos(angle), math.sin(angle)))
            lines.append((at, to, wide * (1 - i / count), wide * (1 - (i + 1) / count) + 0.001))
            at = to
            if forks and i == count // 2 - 1:
                run(at, angle + rng.choice((-1, 1)) * rng.uniform(0.7, 1.1), long * 0.45, wide * 0.6, False)

    for i, p in enumerate(pts):
        before, after = pts[i - 1], pts[(i + 1) % len(pts)]
        if np.linalg.norm(p - middle) > np.linalg.norm((before + after) / 2 - middle) and rng.random() < 0.75:
            away = p - middle
            run(p, math.atan2(away[1], away[0]) + rng.uniform(-0.4, 0.4), rng.uniform(0.14, 0.30), rng.uniform(0.007, 0.011), True)
    return lines


def scaled(k, z, dx=0.0):
    return [(MIDDLE[0] + (x - MIDDLE[0]) * k + dx, MIDDLE[1] + (y - MIDDLE[1]) * k, z) for x, y in PLATE]


LEDGE = 0.945  # where the slope ends, as a share of the outline


def plate(b, damaged):
    """A concrete frame with a slope all round to drive up, and the round floor with the owner's ring."""
    b.bone = "plate"
    b.loft([scaled(1.0, 0.0), scaled(0.996, 0.016), scaled(LEDGE, FLOOR)], "slope", floor=False, cap=False)
    ringed(b, [(x, y) for x, y, _ in scaled(LEDGE, 0)], (0, 0), RING + 0.060, FLOOR, "rim", 48)
    if not damaged:  # closes the frame while it unfolds; the finished floor lies on it
        b.lathe((0, 0, 0), [(RING + 0.065, FLOOR - 0.012, "base"), (0.0, FLOOR - 0.012, "base")], 24)
    b.bone = "disc"
    b.lathe((0, 0, 0), [(RING + 0.060, FLOOR, "disc"), (0.0, FLOOR, "disc")], 48)


def deck(b):
    """Low deck under the machine with sloping noses towards the plate."""
    b.bone = "deck"
    foot = [(-2.98, -1.24), (-1.60, -1.24), (-1.42, -1.02), (-1.42, 0.94), (-1.60, 1.16), (-2.98, 1.16)]
    top = [(-2.98, -1.12), (-1.76, -1.12), (-1.66, -0.98), (-1.66, 0.90), (-1.76, 1.04), (-2.98, 1.04)]
    with solid(b):
        b.loft([[(x, y, 0.0) for x, y in foot], [(x, y, 0.050) for x, y in foot], [(x, y, Z0) for x, y in top]], "team")
    x, (y0, y1) = DRUM[0], ENDS
    # Cradle of the drum: a step, two saddles, and the block under the lens.
    b.box((x, (y0 + y1) / 2, 0.17), (0.92, y1 - y0 + 0.10, 0.09), "gold", taper=0.03)
    for y in (y0 + 0.11, y1 - 0.02):
        b.box((x, y, 0.27), (0.56, 0.13, 0.18), "team", taper=0.03)
    with solid(b):
        b.prism([(x - 0.30, y0 - 0.26, Z0), (x + 0.30, y0 - 0.26, Z0), (x + 0.30, y0 - 0.02, Z0), (x - 0.30, y0 - 0.02, Z0)],
                [(x - 0.24, y0 - 0.16, 0.215), (x + 0.24, y0 - 0.16, 0.215), (x + 0.24, y0 - 0.02, 0.215), (x - 0.24, y0 - 0.02, 0.215)], "team")
    # Tread plates to both sides, lamps on the corners of the deck.
    b.box((-1.90, -1.02, 0.14), (0.40, 0.16, 0.025), "tread", taper=0.008)
    b.box((-1.76, 0.42, 0.14), (0.12, 0.44, 0.025), "tread", taper=0.008)
    b.box((-1.80, -0.80, 0.155), (0.13, 0.13, 0.05), "lamp", taper=0.02)
    # Pump block at the far end with a sloping face and a grille.
    with solid(b):
        b.prism([(-2.24, 0.73, Z0), (-1.76, 0.73, Z0), (-1.70, 0.96, Z0), (-1.76, 1.03, Z0), (-2.24, 1.03, Z0)],
                [(-2.18, 0.76, 0.31), (-1.92, 0.76, 0.31), (-1.88, 0.92, 0.29), (-1.92, 0.96, 0.29), (-2.18, 0.96, 0.31)], "gold")
    # The dark slot that the drum sinks into, and the axles of the hood in their bearings.
    quad(b, [(x - 0.20, y0 + 0.06, 0.219), (x + 0.20, y0 + 0.06, 0.219), (x + 0.20, y1 - 0.10, 0.219), (x - 0.20, y1 - 0.10, 0.219)], "inside", (0, 0, 1))
    for s, end in ((-1, YR[0]), (1, YR[1])):
        b.box((HINGE[0], end + s * 0.075, 0.24), (0.24, 0.11, 0.36), "rust", floor=True, taper=0.03)
        with b.at(loc=(HINGE[0], end, HINGE[1]), rot=(-90 * s, 0, 0)):
            b.lathe((0, 0, 0), [(0.115, 0.012, "bright"), (0.115, 0.150, "bright"), (0.080, 0.185, "bright"), (0.0, 0.195, "bright")], 16)


def hinge_blocks(b):
    """The red feet of the hood's axles."""
    for s in (-1, 1):
        m = s * 1.06 if s < 0 else 0.86
        foot = [(-2.94, m - 0.24), (-2.30, m - 0.24), (-2.30, m + 0.24), (-2.94, m + 0.24)]
        head = [(-2.86, m - 0.17, 0.30), (-2.46, m - 0.17, 0.25), (-2.46, m + 0.17, 0.25), (-2.86, m + 0.17, 0.30)]
        if s < 0:  # the near one runs out to a point beside the deck
            foot[:2], head[:2] = [(-2.96, -1.24), (-2.20, -1.60), (-2.14, -1.26)], [(-2.88, -1.20, 0.30), (-2.28, -1.46, 0.10), (-2.26, -1.24, 0.12)]
        with solid(b):
            b.prism([(x, y, 0.0) for x, y in foot], head, "rust")


def strip(b, r, a0, a1, y0, y1, part, segs, inward=False):
    """Part of the drum's shell between two angles, seen from outside or inside."""
    x, h = DRUM
    rows = [[b.bm.verts.new((x + r * math.cos(a), y, h + r * math.sin(a))) for y in (y0, y1)] for a in (math.radians(a0 + (a1 - a0) * i / segs) for i in range(segs + 1))]
    for lo, hi in zip(rows, rows[1:]):
        q = (lo[0], lo[1], hi[1], hi[0])
        b.face(q[::-1] if inward else q, part)
        b._seam(lo[0], hi[0])
        b._seam(lo[1], hi[1])
    b._seam(*rows[0])
    b._seam(*rows[-1])


def hoop(b, y, broken):
    """Fat white pipe in a narrow arch over the drum, with straight legs that go down into a collar on both sides."""
    x, h = DRUM
    thick, r, high = 0.070, 0.265, 0.600  # the arch starts at `high`
    line = [(x + r * math.cos(math.pi * k / 12), y, high + r * math.sin(math.pi * k / 12)) for k in range(13)]
    line = [(x + r, y, 0.18)] + line + [(x - r, y, 0.18)]
    if broken:
        line = line[6:]
    b.tube(line, thick, 14, "bright", cap=broken)
    for s in (-1, 1):
        b.lathe((x + s * r, y, Z0), [(0.112, 0.0, "steel"), (0.112, 0.06, "steel"), (0.094, 0.09, "steel"), (0.094, 0.14, "steel"), (0.06, 0.14, "steel")], 14)
    if broken:
        # The end that came off stands askew in its collar, open at the top.
        b.tube([(x + r, y, 0.20), (x + r + 0.03, y + 0.02, 0.38), (x + r + 0.10, y + 0.05, 0.60)], thick, 14, "bright")
        b.tube([(x + r + 0.095, y + 0.047, 0.585), (x + r + 0.092, y + 0.046, 0.575)], thick * 0.97, 14, "inside", cap=True)


def drum(b, damaged):
    x, h = DRUM
    y0, y1 = ENDS
    g0, g1 = GAP
    r = DR
    b.bone = "drum"
    # Lathes laid down along Y: the end with the lens, and the far end behind the hatch.
    with b.at(loc=(x, 0, h), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.0, -g0, "inside"), (r, -g0, "drum"), (r, -y0 - 0.05, "drum"), (r * 1.07, -y0 - 0.05, "steel"), (r * 1.07, -y0 + 0.03, "steel"), (r * 0.80, -y0 + 0.05, "steel"), (r * 0.70, -y0, "lens"), (0.0, -y0, "lens")], 24)
        b.lathe((0, 0, 0), [(0.0, -y1, "steel"), (r * 0.7, -y1, "steel"), (r, -y1 + 0.05, "drum"), (r, -g1, "inside"), (0.0, -g1, "inside")], 24)
    a0, a1 = HATCH
    strip(b, r, a1, 360 + a0, g0, g1, "drum", 18)
    strip(b, r - 0.03, a1, 360 + a0, g0, g1, "inside", 12, inward=True)
    for a, s in ((a0, 1), (a1, -1)):  # bright edges of the opening
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        b.beam((x + (r - 0.012) * c, g0, h + (r - 0.012) * d), (x + (r - 0.012) * c, g1, h + (r - 0.012) * d), 0.045, 0.035, "steel")
    hoop(b, y0 + 0.20, False)
    hoop(b, y1 - 0.18, damaged)
    # Hoses from the drum to the motor and to the deck.
    b.tube([(x + 0.05, y1 - 0.02, h + 0.07), (x + 0.07, y1 + 0.16, h + 0.10), (x + 0.10, y1 + 0.30, h - 0.04), (x + 0.08, y1 + 0.42, 0.32)], 0.050, 10, "hose")
    if damaged:
        b.tube([(x - 0.12, y1 - 0.02, h), (x - 0.13, y1 + 0.10, h + 0.04), (x - 0.10, y1 + 0.20, h + 0.13)], 0.048, 10, "hose", cap=True)
    else:
        b.tube([(x - 0.12, y1 - 0.02, h), (x - 0.15, y1 + 0.12, h), (x - 0.18, y1 + 0.20, h - 0.10), (x - 0.20, y1 + 0.24, 0.14)], 0.048, 10, "hose")
    b.tube([(x + 0.18, y1 - 0.02, h - 0.12), (x + 0.22, y1 + 0.14, h - 0.16), (x + 0.20, y1 + 0.26, 0.15)], 0.045, 10, "hose")
    # Motor behind it: finned cylinder on a block, with a small red lamp on its gauge.
    mx, my = -2.20, 0.52
    b.box((mx, my, 0.20), (0.30, 0.26, 0.17), "dark", taper=0.02)
    b.lathe((mx, my, 0.27), [(0.115, 0.0, "steel"), (0.115, 0.05, "dark"), (0.095, 0.05, "dark"), (0.095, 0.09, "steel"), (0.115, 0.09, "steel"), (0.115, 0.14, "dark"), (0.095, 0.14, "dark"), (0.095, 0.18, "steel"), (0.115, 0.18, "steel"), (0.115, 0.22, "steel"), (0.07, 0.25, "steel"), (0.0, 0.25, "steel")], 16)
    b.box((mx + 0.17, my + 0.02, 0.36), (0.09, 0.10, 0.10), "dark", taper=0.012)
    # Cable from the foot of the hood's panel to the hinge.
    b.tube([(-2.52, -0.40, 0.20), (-2.49, -0.64, 0.18), (-2.46, -0.80, 0.17), (-2.46, -1.00, 0.14)], 0.050, 10, "hose")


def post(b, x, y, z0, z1, wide, part):
    b.box((x, y, (z0 + z1) / 2), (wide, wide, z1 - z0), part, floor=True)


# The break in the far cheek of the hood: share of the way from the panel to the front edge, and height; then the same on the end of the hood
# with its x.
TEAR = ([(1, 0.62), (0.82, 0.70), (0.66, 0.63), (0.50, 0.79), (0.36, 0.75), (0.22, 0.92), (0.33, 1.00), (0.44, 0.98), (0.54, 1.12), (0.72, 1.10), (0.80, 1.24), (0.92, 1.20), (1, 1.32)],
        [(XR, 1.32), (-2.47, 1.22), (-2.53, 1.24), (-2.56, 1.08), (-2.66, 1.02), (-2.60, 0.88), (-2.66, 0.76), (-2.53, 0.72), (-2.48, 0.60), (XR, 0.62)])


def torn_cheek(b):
    """The far cheek and the end wall behind it, bitten from their common edge, with a thick break."""
    d, e = (XP, YP[1]), (XR, YR[1])
    at = lambda k, z: (mix(d[0], e[0], k), mix(d[1], e[1], k), z)  # noqa: E731
    walls = (([at(0, Z0), at(1, Z0)] + [at(k, z) for k, z in TEAR[0]] + [at(1, ZR - 0.045), at(0, ZP)], len(TEAR[0]), (1, -1, 0)),
             ([(XB, e[1], Z0), (XB, e[1], ZB), (XR - 0.02, e[1], ZR), (XR, e[1], ZR - 0.045)] + [(x, e[1], z) for x, z in TEAR[1]] + [(XR, e[1], Z0)], len(TEAR[1]), (0, 1, 0)))
    for (outline, count, look), first in zip(walls, (2, 4)):
        quad(b, outline, "wing", look)
        n = np.cross(np.array(outline[1]) - outline[0], np.array(outline[2]) - outline[1])
        n = n / np.linalg.norm(n) * (1 if np.dot(n, look) > 0 else -1)
        quad(b, [np.array(p) - n * 0.035 for p in outline], "torn", -n)
        middle = np.mean(outline[first:first + count], axis=0)
        for p, q in zip(outline[first:first + count], outline[first + 1:first + count]):
            p, q = np.array(p), np.array(q)
            quad(b, [p, q, q - n * 0.035, p - n * 0.035], "torn", middle - (p + q) / 2)


HOOD_BITE = [(-2.32, -0.98), (-2.16, -0.90), (-2.04, -0.97), (-1.90, -0.84), (-1.80, -0.86), (-1.86, -0.66), (-1.74, -0.54), (-1.92, -0.46), (-2.02, -0.30), (-2.14, -0.44), (-2.28, -0.40), (-2.24, -0.60), (-2.40, -0.72)]


def lay(b, way):
    """Turns the hood a quarter round its axle: 1 lays it down, -1 opens it again."""
    px, pz = HINGE
    number = b.bones.index("screen")
    for v in {v for f in b.bm.faces if f[b._bone] == number for v in f.verts}:
        dx, dz = v.co.x - px, v.co.z - pz
        v.co.x, v.co.z = (px + dz, pz - dx) if way > 0 else (px - dz, pz + dx)


def hood(b, damaged):
    """The housing of the machine tipped open: a deep box with its panel set back under a black lip, cheeks that run out to both sides."""
    b.bone = "screen"
    (p0, p1), (r0, r1) = YP, YR
    v = lambda *p: b.bm.verts.new(p)  # noqa: E731
    with solid(b):
        # Front, from left to right: cheek, panel, cheek; the lip above them; roof, back and both ends.
        a, c, d, e = v(XR, r0, Z0), v(XP, p0, Z0), v(XP, p1, Z0), v(XR, r1, Z0)
        a1, c1, d1, e1 = v(XR, r0, ZR - 0.045), v(XP, p0, ZP), v(XP, p1, ZP), v(XR, r1, ZR - 0.045)
        f0, f1 = v(XR - 0.02, r0, ZR), v(XR - 0.02, r1, ZR)
        g0, g1, h0, h1 = v(XB, r0, ZB), v(XB, r1, ZB), v(XB, r0, Z0), v(XB, r1, Z0)
        for q, part in (((a, c, c1, a1), "wing"), ((c, d, d1, c1), "team"), ((d, e, e1, d1), "wing"), ((c1, d1, e1, a1), "lip"), ((a1, e1, f1, f0), "dark"), ((f0, f1, g1, g0), "roof"),
                        ((g0, g1, h1, h0), "back"), ((h0, a, a1, f0, g0), "wing"), ((e, h1, g1, f1, e1), "wing"), ((a, h0, h1, e, d, c), "dark")):
            if not (damaged and part == "wing" and e in q):  # the far cheek is torn: torn_cheek()
                b.face(q, part)
        for q in ((a, c, d, e), (a1, c1, d1, e1), (f0, f1), (g0, g1), (h0, h1)):
            for m, n in zip(q, q[1:]):
                b._seam(m, n)
        for m, n in ((a, a1), (c, c1), (d, d1), (e, e1), (a1, f0), (e1, f1), (f0, g0), (f1, g1), (g0, h0), (g1, h1), (a, h0), (e, h1), (a1, e1)):
            b._seam(m, n)
    # Frames in the owner's colour: posts beside the panel, along the slanting edges, and the bands across the cheeks.
    out = 0.012
    for s, p, r in ((-1, p0, r0), (1, p1, r1)):
        post(b, XP + 0.01, p, Z0, ZP + 0.01, 0.055, "team")
        b.beam((XP + 0.015, p, ZP - 0.005), (XR, r, ZR - 0.055), 0.058, 0.058, "team")
        for low, high in ((Z0, 0.60), (1.32, ZR - 0.03)) if damaged and s > 0 else ((Z0, ZR - 0.03),):
            post(b, XR, r, low, high, 0.045, "dark")
        b.beam((XR - 0.01, r + s * out, ZR - 0.035), (XB, r + s * out, ZB - 0.035), 0.050, 0.060, "team")
        post(b, XB + 0.02, r + s * out, Z0, ZB - 0.02, 0.044, "team")  # thinner than the beam above, or their sides lie in one plane
    # Sill with a row of bolts, two stiffeners on the panel, ribs on the back.
    b.box((XP + 0.045, (p0 + p1) / 2, Z0 + 0.07), (0.11, p1 - p0 - 0.05, 0.16), "dark", taper=0.02)
    for y in (-0.42, 0.01):
        post(b, XP + 0.004, y, 0.30, ZP - 0.03, 0.050, "team")
    truss = [(r0, Z0 + 0.03, -0.66, ZB - 0.04), (-0.66, ZB - 0.04, -0.205, Z0 + 0.03), (-0.205, Z0 + 0.03, 0.25, ZB - 0.04), (0.25, ZB - 0.04, r1, Z0 + 0.03)]
    for i, (ya, za, yb, zb) in enumerate(truss):  # every second one thinner: where two meet they lay in one plane and turned black
        b.beam((XB, ya, za), (XB, yb, zb), 0.06 - 0.008 * (i % 2), 0.06, "team")
    b.beam((XB, r0, ZB - 0.02), (XB, r1, ZB - 0.02), 0.055, 0.055, "team")
    b.beam((XB, r0, Z0 + 0.02), (XB, r1, Z0 + 0.02), 0.055, 0.055, "team")
    for y in (-0.66, -0.205, 0.25):
        b.beam((XB + 0.01, y, ZB - 0.012), (XR - 0.04, y, ZR - 0.032), 0.06, 0.05, "gold")
    # On top of the closed hood: a vent box between the bars.
    b.box((XB - 0.012, -0.205, 0.70), (0.07, 0.30, 0.26), "gold", floor=True, taper=0.015)
    for i in range(3):
        b.box((XB - 0.046, -0.205, 0.62 + 0.08 * i), (0.02, 0.22, 0.040), "dark", floor=True)
    if damaged:
        with solid(b):
            b.loft([[(x0, r0 + 0.10, z), (x1, r0 + 0.10, z), (x1, r1 - 0.08, z), (x0, r1 - 0.08, z)]
                    for z, x0, x1 in ((Z0 + 0.03, XB + 0.06, XP - 0.05), (ZB - 0.06, XB + 0.06, XP - 0.05), (1.10, XB + 0.22, XP - 0.03), (1.37, -2.535, -2.505))], "inner")
        torn_cheek(b)
        # The hole that shows while it is closed: bitten with the hood laid down, for a bite goes from above.
        lay(b, 1)
        bite(b, "screen", ("back", "roof", "team", "gold", "dark"), 0.44, HINGE[1] - (XB - HINGE[0]), HOOD_BITE, 0.045)
        lay(b, -1)
        rafter(b, (XP + 0.03, p1 + 0.02, 0.80), (XR - 0.04, r1 - 0.05, 0.98), 0.055, 3)


def body(b, damaged):
    plate(b, damaged)
    deck(b)
    hinge_blocks(b)
    if damaged:
        # Under the pit black ground with broken bars; pieces of the floor lie tilted at its border, as in the sprite.
        b.bone = "disc"
        for z, x, y, wide, long in ((0.006, 1.14, 0.38, 1.02, 1.36), (0.006, 0.32, 1.10, 0.52, 0.44)):
            quad(b, [(x - wide / 2, y - long / 2, z), (x + wide / 2, y - long / 2, z), (x + wide / 2, y + long / 2, z), (x - wide / 2, y + long / 2, z)], "inner", (0, 0, 1))
        for a, c, k in (((1.60, 0.20, 0.035), (1.16, 0.10, 0.060), 5), ((1.02, 0.96, 0.030), (1.12, 0.52, 0.065), 6), ((0.74, 0.32, 0.030), (1.06, 0.40, 0.055), 7)):
            rafter(b, a, c, 0.050, k)
        for x, y, long, wide, yaw, lean, part in ((1.44, 0.66, 0.42, 0.30, 25, 13, "fallen"), (1.28, 0.16, 0.36, 0.28, -70, 12, "fallen"), (0.92, 0.34, 0.32, 0.24, 165, 12, "fallen"), (1.10, 0.76, 0.28, 0.22, 100, 14, "fallen")):
            with b.at(loc=(x, y, 0.055), rot=(0, lean, yaw + 180)), solid(b):
                b.prism([(-long / 2, -wide / 2, -0.025), (long / 2, -wide * 0.38, -0.025), (long * 0.42, wide / 2, -0.025), (-long * 0.4, wide * 0.42, -0.025)],
                        [(-long / 2, -wide / 2, 0.015), (long / 2, -wide * 0.38, 0.015), (long * 0.42, wide / 2, 0.015), (-long * 0.4, wide * 0.42, 0.015)], part)
        for x, y, s, yaw in ((0.80, 0.02, 0.10, 20), (1.16, -0.18, 0.08, 50), (0.62, 0.62, 0.08, 75), (1.02, 1.12, 0.10, 10), (-2.36, 1.32, 0.13, 35), (-2.62, 1.42, 0.09, 70), (-1.60, 0.62, 0.09, 15)):
            b.box((x, y, (0.0 if y > 1.2 else 0.045) + s * 0.24), (s, s * 0.8, s * 0.55), "debris", yaw=yaw, taper=s * 0.16)
        for bone, parts, low, level, thick, outline in BITES:
            bite(b, bone, parts, low, level, outline, thick)
    # The ends of the frames stay: where two of them meet, one looks into the other.
    prune(b, ("disc", "deck", "inside", "inner", "plate"), lambda bone, part, n: False)


# --- The arm. At rest it stands folded under the closed hatch of the drum, most of it below the ground.

BOOM, FORE = 1.36, 0.80
AX, AY = DRUM[0], (GAP[0] + GAP[1]) / 2
LOW = 0.80  # height of the boom's foot when it is up
SUNK = 1.64
SWING = 46.0  # of each leaf
LEAN, KNEE = 47.0, -90.0
CLIP = 12 / 15  # six frames of two ticks: the arm at work
OPENS = 24 / 15  # hood, drum and arm come out one after the other


def lattice(b, x, y, z0, z1, half, part, open_side=False, thick=0.060):
    """Square boom: four thick chords and one slanting bar per field; open towards +Y if the forearm folds into it."""
    for dx in (-half, half):
        for dy in (-half, half):
            b.box((x + dx, y + dy, (z0 + z1) / 2), (thick, thick, z1 - z0), part, floor=True)
    n = 4
    for i in range(n):
        lo, hi = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        s = 1 if i % 2 else -1
        for k in (-half, half):
            b.beam((x - s * half, y + k, lo), (x + s * half, y + k, hi), 0.050, 0.040, part)
            if not (open_side and k > 0):
                b.beam((x + k, y - s * half, lo), (x + k, y + s * half, hi), 0.040, 0.050, part)


def arm(b, damaged):
    drum(b, damaged)
    b.bone = "flare"  # GADEPT_B: the lens flares up while it works, damaged or not
    with b.at(loc=(DRUM[0], ENDS[0] - 0.006, DRUM[1]), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(DR * 0.70, 0.0, "flare"), (0.0, 0.0, "flare")], 24)
    # Two leaves that slide around the drum; seen from the lens the right one is "leaf a".
    y0, y1 = GAP[0] + 0.012, GAP[1] - 0.012
    middle = (HATCH[0] + HATCH[1]) / 2
    for name, a0, a1, edge in (("leaf a", HATCH[0] - 3, middle, 1), ("leaf b", middle, HATCH[1] + 3, -1)):
        b.bone = name
        rows = []
        for i in range(7):
            q = math.radians(a0 + (a1 - a0) * i / 6)
            c, d = math.cos(q), math.sin(q)
            rows.append([(AX + v * c, w, DRUM[1] + v * d) for v, w in ((DR + 0.005, y0), (DR + 0.026, y0), (DR + 0.026, y1), (DR + 0.005, y1))])
        with solid(b):
            b.loft(rows, "leaf")
        # A handle on the leaf.
        a = middle - edge * 20
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        b.beam((AX + (DR + 0.030) * c, y0 + 0.10, DRUM[1] + (DR + 0.030) * s), (AX + (DR + 0.030) * c, y1 - 0.10, DRUM[1] + (DR + 0.030) * s), 0.035, 0.020, "tool")
    b.bone = "boom"
    b.box((AX, AY, LOW - 0.13), (0.25, 0.25, 0.20), "joint", floor=True, taper=0.02)
    lattice(b, AX, AY, LOW - 0.04, LOW + BOOM, 0.103, "lattice", True)
    b.tube([(AX - 0.13, AY - 0.05, LOW - 0.02), (AX - 0.145, AY - 0.05, LOW + BOOM * 0.5), (AX - 0.13, AY - 0.05, LOW + BOOM - 0.03)], 0.028, 8, "hose")
    for dy in (-0.115, 0.115):
        b.box((AX, AY + dy, LOW + BOOM), (0.17, 0.035, 0.17), "joint", floor=True, taper=0.015)
    b.bone = "fore"
    b.tube([(AX, AY - 0.15, LOW + BOOM), (AX, AY + 0.15, LOW + BOOM)], 0.050, 14, "tool", cap=True)
    b.box((AX, AY, LOW + BOOM), (0.15, 0.17, 0.15), "tool", floor=True, taper=0.02)
    foot = LOW + BOOM - FORE
    top = LOW + BOOM - 0.06  # one tapered box with a collar in place of a lattice of thin bars
    with solid(b):
        b.loft([[(AX + i * h, AY + j * h, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, h in ((foot + 0.12, 0.052), (foot + 0.30, 0.060), (top, 0.066))], "lattice")
    b.box((AX, AY, foot + 0.33), (0.155, 0.155, 0.07), "joint", floor=True, taper=0.012)
    b.lathe((AX, AY, foot), [(0.0, -0.01, "joint"), (0.018, 0.0, "joint"), (0.026, 0.07, "joint"), (0.060, 0.09, "tool"), (0.078, 0.13, "tool"), (0.0, 0.16, "tool")], 14)
    b.bone = "spark"
    with b.at(loc=(AX, AY, foot - 0.03)):
        for i in range(6):
            with b.at(rot=(35 + 50 * (i % 3), 0, 60 * i)):
                b.prism([(-0.017, -0.017, 0), (0.017, -0.017, 0), (0.017, 0.017, 0), (-0.017, 0.017, 0)], [(-0.002, -0.002, 0.17), (0.002, -0.002, 0.17), (0.002, 0.002, 0.17), (-0.002, 0.002, 0.17)], "spark", floor=True)
        b.lathe((0, 0, 0), [(0.0, -0.055, "spark"), (0.055, 0.0, "spark"), (0.0, 0.055, "spark")], 8)
    hood(b, damaged)  # last: at() does not work after a bite


def pose(lid, up, hatch, boom, out, sway=0.0, burst=0.0, flare=0.0):
    """How far the hood is open, the drum up, its hatch open, the boom up and the arm swung out, each 0 to 1."""
    return {"screen": ((0, 0, 0), (0, 90 * (1 - lid), 0)), "drum": ((0, 0, -SINK * (1 - up)), (0, 0, 0)), "leaf a": ((0, 0, 0), (0, SWING * hatch, 0)), "leaf b": ((0, 0, 0), (0, -SWING * hatch, 0)),
            "boom": ((0, 0, -SUNK * (1 - boom)), (0, LEAN * out + 0.8 * sway, 2.2 * sway)), "fore": ((0, 0, 0), (0, KNEE * out + 1.6 * sway, 0)),
            "spark": ((0, 0, 0), (0, 0, 0), (max(0.01, burst),) * 3), "flare": ((0, 0.02 * (flare < 0.02), 0), (0, 0, 0), (max(0.01, flare), 1, max(0.01, flare)))}


def extend(t):
    k = lambda a, c, ease="smooth": ramp(1 + 19 * t, 1 + 19 * a, 1 + 19 * c, ease)  # noqa: E731
    return pose(k(0.0, 0.42), k(0.18, 0.50), k(0.42, 0.54), k(0.48, 0.76), k(0.72, 1.0))


def work(t):
    """GADEPT_C2: a white flash at the tip in its second frame that dies down; a few weaker ones make it flicker."""
    flash = max(size * max(0.0, 1 - abs(t - at) / (0.05 if t < at else fall)) for at, size, fall in ((0.17, 1.15, 0.16), (0.40, 0.65, 0.07), (0.54, 0.90, 0.11), (0.74, 0.55, 0.06), (0.86, 0.75, 0.08)))
    return pose(1, 1, 1, 1, 1, math.sin(math.tau * t), flash if t < 0.97 else 0, max(0.0, 1 - abs(t - 0.45) / 0.45))


# The last clip lies on top in Blender, so that previews at frame 0 show the arm stowed.
JOINTS_ARM = {"screen": (None, (HINGE[0], 0, HINGE[1])), "drum": (None, (AX, AY, 0)), "leaf a": ("drum", (AX, AY, DRUM[1])), "leaf b": ("drum", (AX, AY, DRUM[1])), "boom": ("drum", (AX, AY, LOW)),
              "fore": ("boom", (AX, AY, LOW + BOOM)), "spark": ("fore", (AX, AY, LOW + BOOM - FORE - 0.03)), "flare": ("drum", (AX, ENDS[0], DRUM[1]))}


def flashes(b, damaged):
    """One disc over the floor for every step of the light, with the holes of the damaged floor. The clip shows them in turn; the others wait below the ground."""
    for i in range(len(FLASH)):
        b.bone = f"flash {i}"
        z = FLOOR + 0.010 + 0.003 * i
        b.lathe((0, 0, 0), [(RING - 0.055, z, f"flash_{i}"), (0.0, z, f"flash_{i}")], 48)
        if damaged:
            for bone, _, _, level, _, outline in BITES:
                bite(b, f"flash {i}", None, 0.0, z, outline)


def flash(t):
    out, step_ = {}, t * (len(FLASH) + 1)
    for i in range(len(FLASH)):
        # Both ends count: the next disc comes up on top of this one before it leaves, so that nothing blinks.
        shown = i + 1 - 1e-4 <= step_ <= i + 2 + 1e-4 and t < 0.999
        out[f"flash {i}"] = ((0, 0, 0 if shown else -0.12), (0, 0, 0), (1.0 if shown else 0.01,) * 3)
    return out


LIT = ({f"flash {i}": (None, (0, 0, 0)) for i in range(6)}, {"flash": (FLOOR_SECONDS, flash)}, "PRODUCTION")
ARM = {"work": (CLIP, work), "retract": (OPENS, lambda t: extend(1 - t)), "extend": (OPENS, extend)}
LOOPS = {"floor_lights": LIT, "floor_lights_damaged": LIT, "arm": (JOINTS_ARM, ARM, "SPECIAL"), "arm_damaged": (JOINTS_ARM, ARM, "SPECIAL")}
CLIP_DATA = {"arm": {"clip_name": "extend"}}


def shape(b, variant):
    if variant.startswith("floor_lights"):
        flashes(b, variant.endswith("damaged"))
    elif variant.startswith("arm"):
        arm(b, variant.endswith("damaged"))
    else:
        body(b, variant == "damaged")


def lamps(damaged):
    """Lamps of the plate as (x, y, row); the damaged plate has lost those around the pit."""
    out = [(x + dx * P * i, y + dy * P * i, row) for (x, y), (dx, dy), rows in LINES for i, row in enumerate(rows)]
    return [q for q in out if not damaged or math.hypot((q[0] - 1.30) / 1.0, (q[1] - 0.45) / 0.85) > 0.72]


def lights(b, damaged):
    for x, y, row in lamps(damaged):
        for again in (0, 5, 10):
            b.glow((x, y, FLOOR + 0.004), (0, 0, 1), 0.17, 0.145, row + again, up=(-0.7071, 0.7071, 0))


def in_buildup(bone, part, middle):
    """The leaves of the hatch go with the drum; the arm inside is left out."""
    return "drum" if bone.startswith("leaf") else None if bone in ("boom", "fore", "spark", "flare") else bone


SOURCES = [(NAME, "", np.eye(4), [], lambda bone, part, middle: bone), (NAME, "arm", np.eye(4), [], in_buildup)]


def unfold(f):
    """The machine comes up with its hood open, as it stands in the sprite, and shows the drum; the plate unfolds beside it, the ring comes. In the last
    frames the drum goes down and the hood shuts over it, for that is how the depot waits."""
    s = lambda a, c: ramp(f, a, c, "smooth")  # noqa: E731
    wide = max(0.04, s(1, 6.5))
    ring = max(0.03, ramp(f, 9.5, 13.0))
    shut = s(15.0, 19.6)
    return {"deck": grow(1, 1, max(0.05, ramp(f, 1, 2.5))), "plate": grow(wide, 0.35 + 0.65 * wide, 1, (-1.7, 0, 0)), "disc": grow(ring, ring, 1) if f >= 9.5 else move(0, 0, -30),
            "screen": move(0, 0, -2.1 * (1 - s(1, 6.5))) @ turn("Y", 90 * shut, (HINGE[0], 0, HINGE[1])), "drum": move(0, 0, -1.4 * (1 - s(4.0, 8.5)) - SINK * s(14.0, 18.0))}


def buildup():
    return {"buildup": (2.6, 20, 4, unfold)}


# --- Paint -----------------------------------------------------------------------------------------------------------------

GRATING = -0.455  # from here to the machine a grating lies under the glass


def strong(t, sel, name, tone, much=1.0, rough=0.85, turn=0):
    """Coat that has to keep its colour in the game: laid on after finish(), matt, with little occlusion (from gdi_barracks)."""
    import materials as m

    m.coat(t, sel, name, tone)
    m.retint(t, sel, turn, much)
    t.rough[sel], t.metal[sel] = rough, 0
    t.ao[sel] = np.maximum(t.ao[sel], 0.85)


def border(p, outline):
    """Distance of every point (x, y) to the border of a convex outline, positive inside."""

    d = np.full(len(p), 9.0)
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        long = math.hypot(bx - ax, by - ay)
        d = np.minimum(d, ((p[:, 1] - ay) * (bx - ax) - (p[:, 0] - ax) * (by - ay)) / long)
    return d


def frosted(t, sel, tone=0.0, seed=0):
    """Milky glass over a coat: the calm lilac grey of the sprite, in broad clouds that hardly differ."""
    import materials as m
    from paint_lib import noise, step

    if not sel.any():
        return
    p = t.p[sel]
    m.coat(t, sel, "steel_dark", -4 - tone)
    t.col[sel] = t.col[sel].mean(0)  # without the grain of the steel
    m.retint(t, sel, to=(290, 15))
    m.darken(t, sel, 2.5 * step(0.40, 0.66, noise(p, 1.3, 3, seed + 4)) + 1.5 * (noise(p, 7, 3, seed + 6) - 0.5))
    t.rough[sel], t.metal[sel] = 0.60, 0


def paint_floor(t, damaged):
    """One pane of milky glass with light below it. What carries it shows through as soft shadows; only the lines of the lamps are let in."""
    import materials as m
    from paint_lib import noise, rgb, step

    s = t["disc"] | np.any([t[f"flash_{i}"] for i in range(len(FLASH))], axis=0)
    p = t.p[s]
    u, v = p[:, 0], p[:, 1]
    r = np.hypot(u, v)
    frosted(t, s, 0, 5)
    # Shadows from below: wide and without edges. The grating in broad bars along the machine, the girders of the rest far apart.
    grate = step(GRATING + 0.03, GRATING - 0.03, u)
    bars = 0.5 - 0.5 * np.cos(math.tau * (u - GRATING) / 0.135)
    shade = grate * (0.30 + 0.50 * bars)
    for d, wide in ((np.abs(u - 0.42), 0.10), (np.abs(v + 0.24), 0.10), (np.abs(v - 0.69), 0.10)):
        shade = np.maximum(shade, (1 - grate) * 0.55 * step(wide, 0.0, d))
    shade = np.maximum(shade, 0.8 * step(0.16, 0.0, RING - 0.05 - r))
    m.darken(t, s, 5 * shade)
    # Lines with their lamps: fine and faint, of the warm grey that they have in the sprite.
    line = np.zeros(len(p))
    for (x0, y0), (dx, dy), rows in LINES:
        end = P * (len(rows) - 1)
        k = np.clip((u - x0) * dx + (v - y0) * dy, -0.07, end + 0.07)
        line = np.maximum(line, step(0.034, 0.018, np.hypot(u - x0 - k * dx, v - y0 - k * dy)))
    m.smudge(t, s, "steel_dark", 0.45 * line)
    m.darken(t, s, 3 * line)
    dots = np.zeros(len(p))
    for lx, ly, _ in lamps(False):
        dots = np.maximum(dots, step(0.030, 0.020, np.maximum(np.abs(u - lx), np.abs(v - ly))))
    m.smudge(t, s, "concrete_light", 0.36 * dots)
    # A breath of rubber where they drive in, and of dust along the ring.
    for y0 in (-0.36, 0.36):
        m.smudge(t, s, "rubber", 0.13 * step(0.17, 0.04, np.abs(v - y0)) * step(-0.60, 0.40, u) * step(0.36, 0.64, noise(p, (2.0, 9, 1), 3, 14)))
    through = np.ones(len(t.p))  # how much of the light below comes through
    through[s] = (1 - 0.65 * shade) * (1 - 0.6 * line)
    if t["disc"].any():
        t.glow[s] = rgb(25, 26, 44) * (through[s] * (0.8 + 0.4 * noise(p, 1.1, 2, 21)))[:, None]
    return through


def paint_frame(t):
    """Concrete round the floor, the slope in cast slabs, lighter where it faces the sun; stains of clay in the corners."""
    import materials as m
    from paint_lib import noise, step

    s = t["rim slope"]
    p = t.p[s]
    m.concrete(t, s, border(p, PLATE))
    m.retint(t, s, strong=0.20)
    m.darken(t, s, 5)
    slope = t["slope"]
    m.coat(t, slope, "concrete_light", 0)
    m.darken(t, slope, -13 * np.clip(-t.n[slope, 1] * 2.2 + 1.2 * np.clip(-t.n[slope, 0], 0, 1), -0.4, 1))
    m.retint(t, slope, strong=0.18)
    # Three breaks across the frame, uneven and worn away in places; no joint follows an edge.
    around = np.degrees(np.arctan2(p[:, 1] - MIDDLE[1], p[:, 0] - MIDDLE[0]))
    away = np.hypot(p[:, 0] - MIDDLE[0], p[:, 1] - MIDDLE[1])
    wave = 0.05 * (noise(p, 3, 3, 76) - 0.5)
    d = np.min([np.abs((around - a + 180) % 360 - 180) * math.pi / 180 * away + wave for a in (-139, -62, 31)], axis=0)
    m.darken(t, s, (14 * step(0.010, 0.005, np.abs(d)) + 4 * step(0.035, 0.008, np.abs(d))) * step(0.36, 0.52, noise(p, 5, 3, 77)))
    corner = np.min([np.hypot(p[:, 0] - x * 0.93, p[:, 1] - y * 0.93) for x, y in PLATE], axis=0)
    m.smudge(t, s, "stain", 0.50 * step(0.46, 0.10, corner + 0.55 * (noise(p, 3.4, 4, 72) - 0.5)) * step(0.34, 0.56, noise(p, 7, 4, 73)))
    m.smudge(t, s, "mud", 0.30 * step(0.54, 0.70, noise(p, 2.4, 5, 74)))
    m.darken(t, s, 7 * step(0.52, 0.66, noise(p, 5.5, 4, 75)))
    for y0 in (-0.36, 0.36):  # the way in
        m.smudge(t, s, "rubber", 0.40 * step(0.16, 0.06, np.abs(p[:, 1] - y0)) * (p[:, 0] > 1.2) * step(0.36, 0.60, noise(p, (2.0, 9, 1), 3, 14)))
    m.coat(t, t["base"], "concrete", -9)
    m.retint(t, t["base"], strong=0.3)
    t.rough[s] = 0.94


def paint_hood(t):
    """Cheeks in two tones of old light grey, black lip, dull back; the bands, the red line and the panel follow after finish()."""
    import materials as m

    x, y, z = t.p.T
    s = t["wing"]
    m.coat(t, s, "nod_panel", 14)
    u, v = m.flat(t, s)
    m.plates(t, s, y[s] + x[s] * 0.5, z[s], [(-9, 9, -9, 0.44, "nod_panel", 8), (-9, 9, 0.44, 0.96, "nod_panel", 15), (-9, 9, 0.96, 9, "nod_panel", 11)], "vehicle")
    m.retint(t, s, to=(95, 4))
    # Closed, the back is the top: steel plates between the owner's bars. The slope below it takes the owner's colour, see paint_colours().
    s = t["back"]
    m.coat(t, s, "nod_panel", 4)
    m.plates(t, s, y[s], z[s], [(-9, -0.66, -9, 9, "nod_panel", 3), (-0.66, -0.205, -9, 0.52, "nod_panel", 8), (-0.66, -0.205, 0.52, 9, "nod_panel", 1), (-0.205, 0.25, -9, 9, "nod_panel", 6), (0.25, 9, -9, 9, "nod_panel", 2)], "vehicle")
    m.retint(t, s, to=(95, 5))
    m.coat(t, t["lip"], "gap", -8)
    m.coat(t, t["dark"], "machinery", -14)
    m.coat(t, t["rust"], "gdi_red", -6)
    m.retint(t, t["rust"], to=(34, 24))


def paint_machine(t):
    import materials as m
    from paint_lib import line

    x, y, z = t.p.T
    m.coat(t, t["gold"], "gdi_light", -6)
    m.coat(t, t["tread"], "machinery", 2)
    s = t["tread"] & (t.n[:, 2] > 0.9)
    m.darken(t, s, -14 * line(x[s] + y[s], 0.062, 0.024))
    m.coat(t, t["steel"], "steel_dark", -8)
    m.coat(t, t["hose"], "rubber", -6)
    s = t["drum"]
    m.coat(t, s, "machinery", -6)
    k = line(y[s], 0.058, 0.024)
    m.darken(t, s, 14 * k - 5)
    t.h[s] -= 0.008 * k
    s = t["gold"] & (y > 0.6) & (t.n[:, 0] > 0.5)
    m.vent(t, s, y[s], z[s], (0.70, 0.86, 0.17, 0.27), 0.034, 0.026)


def paint_colours(t):
    """The owner's colour on ring, deck, panel and frames; what has to stay light or black in the game."""
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p.T
    r = np.hypot(x, y)
    ring = t["disc rim"] & (np.abs(r - RING) < 0.058) & (t.n[:, 2] > 0.9) & (z > FLOOR - 0.004)
    keep = t.h[ring].copy()
    strong(t, ring, "team", 22, rough=0.8)
    t.h[ring] = keep
    p = t.p[ring]
    m.smudge(t, ring, "soot", 0.30 * step(0.58, 0.72, noise(p, 4, 4, 81)) + 0.5 * step(0.62, 0.66, noise(p, 19, 3, 82)))
    m.darken(t, ring, 4 * step(0.45, 0.65, noise(p, 2.4, 4, 83)))
    s = t["disc rim"] & (t.n[:, 2] > 0.9)
    m.darken(t, s, 9 * step(0.012, 0.004, np.abs(np.abs(r[s] - RING) - 0.062)) * step(0.40, 0.60, noise(t.p[s], 4, 3, 94)))
    s = t["team"]
    strong(t, s, "team", 23, rough=0.8)
    p = t.p[s]
    m.darken(t, s, 4 * step(0.50, 0.70, noise(p, 3.2, 4, 84)) + 4 * step(0.54, 0.64, noise(p, (13, 13, 9), 3, 85)))
    m.smudge(t, s, "soot", 0.28 * step(0.58, 0.76, noise(p, (12, 12, 1.8), 4, 86)))
    m.smudge(t, s, "mud", 0.55 * step(0.16, 0.02, z[s]) * step(0.36, 0.60, noise(p, 5, 4, 87)))
    # The deck of the machine: four plates in two tones, dirt along their joints.
    s = t["team"] & (t.n[:, 2] > 0.9) & (z < 0.30) & (x < -1.0)
    edges = np.array((-0.95, -0.10, 0.72))
    m.darken(t, s, np.array((0, 5, 1, 6))[np.searchsorted(edges, y[s])])
    d = np.abs(y[s, None] - edges).min(1)
    m.smudge(t, s, "soot", 0.30 * step(0.09, 0.01, d + 0.06 * (noise(t.p[s], 7, 4, 93) - 0.5)))
    m.seam(t, s, d, "vehicle")
    # The panel at the back lies in the shade of the lip: darker than the frames, three plates in two tones.
    s = t["team"] & (np.abs(x - XP) < 0.006) & (y > YP[0]) & (y < YP[1])
    m.darken(t, s, np.where((y[s] > -0.42) & (y[s] < 0.01), -5, -2) + 5 * step(ZP - 0.22, ZP, z[s]) + 6 * step(0.45, 0.20, z[s]))
    t.ao[s] = 1
    for y0 in (-0.635, -0.205, 0.225):
        m.seam(t, s, np.abs(np.maximum(np.abs(y[s] - y0) - 0.150, np.abs(z[s] - 0.72) - 0.33)), "vehicle")
    # Bands across the cheeks, and a red-brown line under their slanting frames, as in the sprite.
    s = t["wing"] & (np.abs(t.n[:, 2]) < 0.3)
    ends = np.abs(t.n[s, 1]) > 0.95
    top = np.where(ends, ZR + (x[s] - XR) * (ZR - ZB) / (XR - XB), ZP + (x[s] - XP) * (ZR - ZP) / (XR - XP))
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    red = step(0.128, 0.116, top - z[s]) * step(0.62, 0.52, noise(t.p[s], 9, 4, 88))
    m.smudge(t, s, "gdi_red", 0.80 * red)
    band = only(t, s, np.abs(z[s] - np.where(ends, 0.60, 0.74)) < 0.030)
    strong(t, band, "team", 18, rough=0.8)
    m.smudge(t, band, "soot", 0.5 * step(0.55, 0.70, noise(t.p[band], 9, 4, 89)))
    m.seam(t, s, np.abs(np.abs(z[s] - np.where(ends, 0.60, 0.74)) - 0.034), "vehicle")
    # The slope of the hood: three plates between the ribs, a stencilled stripe along the edge that comes down on the deck.
    s = t["roof"]
    if s.any():
        strong(t, s, "team", 19, rough=0.8)
        p = t.p[s]
        run = (x[s] - XB) / (XR - XB)
        m.darken(t, s, np.array((3, 0, 5, 1))[np.searchsorted((-0.66, -0.205, 0.25), y[s])] + 4 * step(0.46, 0.62, noise(p, 3.0, 4, 95)))
        m.seam(t, s, np.abs(run - 0.42), "vehicle")
        m.stripes(t, s, y[s] + 0.9 * run, step(0.80, 0.81, run), 0.17, 0.5)
        m.smudge(t, s, "soot", 0.30 * step(0.54, 0.70, noise(p, 6, 4, 96)) + 0.35 * step(0.90, 1.0, run + 0.2 * (noise(p, 8, 3, 97) - 0.5)))
        m.chips(t, s, size=0.5)
    # Hoops and hinge balls are the lightest thing of the building.
    s = t["bright"]
    strong(t, s, "steel_light", 8, rough=0.55)
    m.retint(t, s, strong=0.5)
    p = t.p[s]
    m.smudge(t, s, "stain", 0.35 * step(0.50, 0.70, noise(p, (9, 9, 3), 4, 90)))
    m.darken(t, s, 16 * step(0.40, 0.20, z[s]) + 7 * step(0.54, 0.64, noise(p, (15, 15, 6), 3, 91)))


def paint_lamps(t, damaged):
    import materials as m
    from paint_lib import rgb, step

    x, y, z = t.p.T
    s = t["lamp"]
    m.coat(t, s, "warning", 0)
    t.rough[s] = 0.35
    s = t["lens"]
    d = np.hypot(x[s] - DRUM[0], z[s] - DRUM[1])
    m.coat(t, s, "steel_light", 0)
    m.retint(t, s, to=(275, 7))
    m.darken(t, s, 34 * step(0.04, 0.16, d) + (22 if damaged else 0))
    t.rough[s], t.metal[s] = 0.22, 0
    if not damaged:
        t.glow[s] = rgb(62, 66, 78) * step(0.16, 0.04, d)[:, None]
    s = t["flare"]
    d = np.hypot(x[s] - DRUM[0], z[s] - DRUM[1]) / (0.70 * DR)
    t.col[s], t.rough[s] = rgb(210, 214, 225), 0.4
    t.glow[s] = rgb(240, 243, 255) * step(1.0, 0.55, d)[:, None]
    s = t["dark"] & (np.hypot(y - 0.54, z - 0.36) < 0.032) & (np.abs(x + 2.03) < 0.05) & (t.n[:, 0] > 0.7)
    t.col[s] = rgb(150, 26, 18)
    if not damaged:
        t.glow[s] = rgb(110, 10, 6)


def paint_damage(t):
    """Burnt and cracked round the holes only."""
    import materials as m
    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    s = t["inner"]
    m.coat(t, s, "gap", -8)
    m.darken(t, s, -8 * step(0.50, 0.68, noise(t.p[s], 3.5, 4, 12)))
    t.rough[s] = 1
    s = t["torn"]
    m.coat(t, s, "steel_dark", -24)
    m.smudge(t, s, "rust", 0.45 * step(0.48, 0.62, noise(t.p[s], 5, 4, 9)))
    s = t["beam"]
    m.coat(t, s, "gap", 2)
    p = t.p[s]
    m.bared(t, s, 0.55 * step(0.60, 0.66, noise(p, (11, 11, 7), 4, 11)))
    m.smudge(t, s, "rust", 0.40 * step(0.52, 0.64, noise(p, 5, 3, 15)))
    t.rough[s] = 0.85
    s = t["debris"]
    m.coat(t, s, "concrete", -16)
    t.ao[s] = np.maximum(t.ao[s], 0.8)
    s = t["fallen"]
    frosted(t, s, 4, 25)
    m.smudge(t, s, "soot", 0.60 * step(0.36, 0.58, noise(t.p[s], 5, 4, 14)))
    s = ~t["inner beam torn debris lens lamp bright"]
    d = np.minimum(cKDTree(t.p[t["torn"]][::5]).query(t.p[s], distance_upper_bound=0.5, workers=8)[0], 9) + 0.18 * (noise(t.p[s], 6, 4, 13) - 0.5)
    m.smudge(t, s, "soot", np.where(t["wing"][s], 0.10, 0.88) * step(0.34, 0.03, d) * np.where(t.team[s] > 0.5, 0.7, 1))
    s = t["wing"] & (t.p[:, 1] > 0.2)  # the torn cheek stays paint, not soot
    m.darken(t, s, -8)
    s = t["disc rim"]
    if s.any():
        k = cracks(t, s)
        m.darken(t, s, 30 * k)
        d = to_holes(t.p[s]) + 0.18 * (noise(t.p[s], 6, 4, 13) - 0.5)
        t.glow[s] *= ((1 - 0.9 * k) * step(0.03, 0.40, d))[:, None]  # no light round the holes


def to_holes(p):
    """Metres from every point of the floor to the rim of the nearest hole in it."""

    best = np.full(len(p), 9.0)
    for _, parts, _, level, _, outline in BITES:
        if parts:
            continue
        q = p[:, :2] - np.array(DOWN[:2]) * (p[:, 2:] - level)
        for a, b in zip(np.array(outline), np.roll(np.array(outline), -1, axis=0)):
            k = np.clip((q - a) @ (b - a) / np.dot(b - a, b - a), 0, 1)
            best = np.minimum(best, np.linalg.norm(q - a - k[:, None] * (b - a), axis=1))
    return best


def cracks(t, s):
    """0 to 1 per texel: the cracks round the holes in the floor. Lowers the surface there."""
    from paint_lib import step

    way, every = np.array(DOWN), np.zeros(int(s.sum()))
    for i, (bone, parts, _, level, _, outline) in enumerate(BITES):
        if parts:
            continue
        p = t.p[s]
        q = p[:, :2] - way[:2] * (p[:, 2:] - level)
        mask = np.zeros(len(p))
        for a, b, w0, w1 in crack_lines(outline, i + 3):
            near = np.flatnonzero((np.abs(q - (a + b) / 2) < np.linalg.norm(b - a) / 2 + 0.02).all(1))
            k = np.clip((q[near] - a) @ (b - a) / np.dot(b - a, b - a), 0, 1)
            d = np.linalg.norm(q[near] - a - k[:, None] * (b - a), axis=1)
            w = mix(w0, w1, k)
            mask[near] = np.maximum(mask[near], step(w + 0.002, w - 0.002, d))
        every = np.maximum(every, mask)
    t.h[s] -= 0.002 * every
    return every


def paint_arm(t):
    """The arm that repairs: the owner's boom, dark joints, bright tool; the leaves of the hatch with a few stripes where they meet."""
    import materials as m
    from paint_lib import noise, rgb, step

    x, y, z = t.p.T
    strong(t, t["lattice"], "team", -3, rough=0.8)
    s = t["lattice"]
    m.smudge(t, s, "soot", 0.55 * step(0.52, 0.68, noise(t.p[s], 7, 4, 92)))
    m.chips(t, s, size=0.4)
    s = t["leaf"] & (t.n[:, 2] > 0.6)
    m.stripes(t, s, (y + x)[s], step(0.080, 0.074, np.abs(x[s] - AX)), 0.11, 0.5)
    s = t["joint tool leaf lattice"]
    t.ao[s] = np.maximum(t.ao[s], 0.6)
    s = t["spark"]
    t.col[s], t.glow[s] = rgb(250, 250, 255), rgb(235, 242, 255)


def paint(t, variant):
    import materials as m
    from paint_lib import mix as blend, noise, rgb, step

    damaged = variant.endswith("damaged")
    x, y, z = t.p.T
    # The plate lies bare during the buildup: hardly any shade or ink of the machine on it.
    ground = t["disc rim slope base"] | np.any([t[f"flash_{i}"] for i in range(len(FLASH))], axis=0)
    t.ao[ground] = np.maximum(t.ao[ground], 0.75)
    t.bend[ground] = 0
    through = paint_floor(t, damaged)
    if variant.startswith("floor_lights"):  # the same floor, lit from below: nearly white at first, then lilac and fainter
        t.ao[:] = 0.9
        for i, k in enumerate(FLASH):
            s = t[f"flash_{i}"]
            t.glow[s] = blend(rgb(200, 202, 255), rgb(246, 246, 255), k / FLASH[0]) * (k * through[s] ** 0.3)[:, None]
            end = RING - 0.055 - np.hypot(x[s], y[s])
            if damaged:  # the cracks and the soot of the floor below
                k, d = cracks(t, s), to_holes(t.p[s])
                burnt = 0.88 * step(0.34, 0.03, d + 0.18 * (noise(t.p[s], 6, 4, 13) - 0.5))
                m.darken(t, s, 30 * k)
                m.smudge(t, s, "soot", burnt)
                t.glow[s] *= ((1 - 0.9 * k) * (1 - 0.7 * burnt))[:, None]
                end = np.minimum(end, d)
            t.glow[s] *= step(0.005, 0.040, end)[:, None]  # dark at the border, or the white disc bleeds into the outline of the others
        return
    paint_frame(t)
    paint_hood(t)
    paint_machine(t)
    dry = t["wing back gold rust"]
    hull_light(t, t["gold rust"], 0.8)
    hull_wear(t, dry, 61, step(0.55, 0.15, z[dry]), 0.6)
    s = t["wing back"]
    rain_runs(t, s, np.maximum(ZR - 0.1 - z[s], 0), 0.9, 63, 0.35)
    m.flakes(t, dry, size=0.5, k=0.7)
    nicks(t, dry, 62, 0.8)
    m.coat(t, t["joint"], "machinery", 2)
    m.coat(t, t["tool"], "steel_dark", -2)
    m.coat(t, t["leaf"], "nod_panel", 6)
    m.retint(t, t["leaf"], strong=0.5)
    m.rubbed(t, t["dark steel tread joint tool"])
    m.foot(t, t["wing back gold rust"], 0.0, 0.35)
    m.grime(t, dry | t["steel tread dark"], 0.6)
    if not variant:
        m.contact(t, ~(t["lamp lens"] | ground), 0.35)
    m.finish(t, ~(t["lamp lens flare spark lattice torn inner inside beam debris fallen"] | ground), 0.55)
    # Lighter by so many steps of L, measured in the picture of the game against the sprite.
    for sel, by in ((t["wing"] & (t.n[:, 1] < -0.9), 9), (t["wing"] & (t.n[:, 0] > 0.4), 27), (t["gold"], 17), (t["rust"], 3)):
        m.darken(t, sel, -by)
        t.ao[sel] = np.maximum(t.ao[sel], 0.8)
    m.retint(t, t["wing"], strong=0.5)
    m.retint(t, t["wing"] & (t.n[:, 0] > 0.4), strong=0.5)
    t.metal[t["steel"]] = 0.3
    s = t["wing back gold rust"]
    t.rough[s] = np.clip(t.rough[s] + 0.25, 0.66, 0.95)
    s = t["lip"]
    t.ao[s], t.rough[s], t.metal[s] = 0.15, 1, 0
    s = t["inside"]
    m.coat(t, s, "gap", -8)
    t.ao[s], t.rough[s] = 0.2, 1
    paint_colours(t)
    paint_arm(t)
    paint_lamps(t, damaged)
    if damaged:
        paint_damage(t)
