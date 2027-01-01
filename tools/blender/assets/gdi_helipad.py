"""GDI Helipad (GAHPAD), 2x2 cells: a low, six-sided platform with a raised landing circle; along its back edge stand
the flight control with its small radar dish, a cooler, two fuel tanks, a covered duct and the control tower.

Third version, December 2026. The wireframe is drawn over the last frame of the original buildup, the only one with the platform:
px = 48 + 12 (x + y), py = 72 - 6 (y - x) - 14.7 z. Kept from the second version, which the player had corrected: platform, landing circle and
its lamps, tanks, the size of the dish. New after the sprite: the tower with its wide head on a dark shaft, the stepped flight
control with a sloping roof, the sand-coloured skirt with the dark machinery at -Y. Westwood's render shows an earlier design; from it come
the buttresses, the brown cooler in a pale frame, the exhaust clusters, the window band with the emblem below it and the wear.
The circle lies one pixel of the sprite (7 cm) above the deck and the owner's ring slopes up to it: aircraft stand PAD = 0.37 m high."""
import math

from buildup_poses import Bone, late, mix, ramp
from kit import prune, solid
from materials_gdi import hull_light, hull_wear, nicks, only, rain_runs

NAME = "gdi_helipad"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_helipad_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
PARTS = ["deck", "skirt", "rib", "under", "gap", "team", "ring", "floor", "rim", "plinth", "wall", "roof", "brow", "glass", "shaft", "bunker", "duct", "steel", "cooler", "frame", "strap", "hose",
         "dish", "horn", "stack", "lamp", "white", "torn", "inner", "beam", "fallen", "debris"]
BEVEL = 0.012
SHARP = 33.0
# The lamps run from the tips of the cross to its middle: 8 frames of two ticks.
CHASE = {"seconds": 16 / 15, "steps": 8, "row_delay": 1, "warm": (0.7, 0.7, 0.7), "pale": (0.8, 0.8, 0.85), "flare": (0.7, 0.7, 0.8), "deep": (0.5, 0.5, 0.55)}

OUTLINE = [(0.66, -1.76), (1.58, -0.72), (1.58, 0.79), (0.55, 1.82), (-0.98, 1.82), (-0.98, -1.76)]
CIRCLE, RADIUS = (0.28, 0.06), 1.01
TOP, PAD = 0.30, 0.37  # deck, landing circle
FLARE = (0.25, 0.26, 0.20, 0.15, 0.0, 0.09)  # how far the skirt leans out at the ground, side by side
STEPS = (0.90, 0.735, 0.57, 0.405, 0.24)  # lamps along the arms of the cross
TANKS = ((-1.23, -0.15), (-1.32, 0.49))
TANK_Z, TANK_R = 0.520, 0.260
# Flight control: the prow with the sloping roof and the block beside it (x, y); z of the prow's roof at its front and rise per metre.
PROW = [(-1.78, -1.36), (-1.51, -1.72), (-1.25, -1.72), (-1.42, -1.13), (-1.42, -0.76), (-1.78, -0.76)]
BLOCK = (-1.52, -1.10, -1.21, -0.75)
EAVE, SLOPE, BLOCK_TOP = 0.775, 0.36, 0.935
STAND = 0.30  # the dark block below them
# Radar dish: middle, half width, half height, the way it looks (azimuth, up).
DISH, WIDE, HIGH, LOOK = (-1.52, -0.95, 1.195), 0.310, 0.140, (-50, 30)
HEAD = (-1.585, -0.950, 1.335, 2.0)  # head of the tower
HEAD_Z = (0.65, 0.900, 0.985, 1.085, 1.135)  # underside, sill, lintel, eaves, roof
SHAFT = (-1.49, -0.985, 1.42, 1.97)
LAMPS = ((-1.47, 1.205, 0.30, 0), (-1.10, 1.205, 0.30, 0), (-0.905, 1.62, 0.30, 90))  # work lamps on the bunker: x, y, z, yaw
STACKS = ((-0.78, -1.36, 90), (0.42, 1.52, 45))  # clusters of exhausts: x, y, yaw


def shrink(outline, d):
    """Convex outline (counter-clockwise) with every side moved inwards by d, or by one d for each."""
    n, lines = len(outline), []
    d = d if isinstance(d, (list, tuple)) else (d,) * n
    for i in range(n):
        (ax, ay), (bx, by) = outline[i], outline[(i + 1) % n]
        long = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / long, (bx - ax) / long
        lines.append((nx, ny, nx * ax + ny * ay + d[i]))
    out = []
    for i in range(n):
        (a, c, e), (f, g, h) = lines[i - 1], lines[i]
        det = a * g - c * f
        out.append(((e * g - c * h) / det, (a * h - e * f) / det))
    return out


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
    import numpy as np

    p = [np.array(q, float) for q in pts]
    if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), toward) < 0:
        p = p[::-1]
    verts = [b.bm.verts.new(q) for q in p]
    b.face(verts, part)
    for i in range(len(verts)):
        b._seam(verts[i], verts[(i + 1) % len(verts)])


def bite(b, bone, parts, low, level, outline, thick=0.055):
    """Cuts a hole of any outline (from gdi_barracks) through all faces of this bone above `low`, along DOWN, and gives the break its thickness. Builder.at()
    counts on the order of the corners, which this breaks: bite last."""
    import numpy as np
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
    import numpy as np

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
    import numpy as np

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


# --- Damage: the finished model with pieces bitten out of it.

DOWN = (0.30, -0.14, 1.0)  # the way a bite goes through walls and roofs; no face lies along it
KEPT = ("inner", "beam", "torn", "fallen", "debris", "floor", "glass", "plinth")
THICK = ("deck", "skirt", "roof", "wall", "brow", "team", "dish", "ring", "rim")
# (bone, parts or None for all, lowest z it reaches, z of the outline, thickness of the break, outline (x, y))
BITES = [
    # The front edge between flight control and landing circle has caved in.
    ("deck", None, 0.1, TOP, 0.05, [(-0.72, -1.95), (-0.80, -1.62), (-0.66, -1.52), (-0.74, -1.34), (-0.56, -1.36), (-0.50, -1.16), (-0.36, -1.30), (-0.20, -1.20), (-0.16, -1.42), (-0.02, -1.48), (-0.08, -1.64), (0.02, -1.95)]),
    # A bite out of the right edge, up to the ring.
    ("deck", None, 0.1, TOP, 0.05, [(1.80, -0.02), (1.60, 0.02), (1.52, 0.16), (1.40, 0.12), (1.44, 0.30), (1.33, 0.40), (1.45, 0.48), (1.42, 0.62), (1.55, 0.60), (1.80, 0.72)]),
    ("skirt", None, 0.05, TOP, 0.05, [(1.80, 0.04), (1.62, 0.06), (1.50, 0.20), (1.50, 0.50), (1.60, 0.56), (1.80, 0.62)]),
    # The front half of the tower's head is gone, down to the sill.
    ("tower", None, 0.955, HEAD_Z[4], 0.055, [(-1.80, 1.20), (-1.72, 1.66), (-1.52, 1.70), (-1.46, 1.58), (-1.34, 1.72), (-1.22, 1.60), (-1.17, 1.74), (-1.04, 1.64), (-0.80, 1.80), (-0.70, 1.20)]),
    ("tank 1", ("team", "strap"), 0.40, TANK_Z + TANK_R, 0.03, [(-1.24, 0.40), (-1.14, 0.30), (-1.06, 0.37), (-0.96, 0.26), (-0.92, 0.42), (-0.80, 0.44), (-0.90, 0.54), (-0.98, 0.50), (-1.04, 0.60), (-1.13, 0.52), (-1.22, 0.55)]),
]


# --- Shape -----------------------------------------------------------------------------------------------------------------


def bent(p0, p1, p2, p3, n=8):
    """Points of a smooth curve for a hose: it leaves p0 towards p1 and comes to p3 from p2."""
    out = []
    for i in range(n + 1):
        t = i / n
        k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3)
        out.append(tuple(sum(w * p[j] for w, p in zip(k, (p0, p1, p2, p3))) for j in range(3)))
    return out


def platform(b):
    b.bone = "skirt"
    foot = [(max(x, -0.98), y) for x, y in shrink(OUTLINE, [-f for f in FLARE])]
    head = [(max(x, -0.98), y) for x, y in shrink(OUTLINE, 0.012)]
    foot[0] = (0.72, -2.02)  # the front facet ends in a heel beside the pipes
    with solid(b):
        b.loft([[(0.60, -1.70, 0), (0.60, -1.98, 0), (0.74, -1.99, 0), (0.74, -1.70, 0)], [(0.60, -1.70, 0.222), (0.60, -1.742, 0.222), (0.68, -1.742, 0.222), (0.68, -1.70, 0.222)]], "rib")
    high, ledge = 0.222, shrink(OUTLINE, 0.06)
    for i in range(5):
        j = (i + 1) % 6
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = foot[i], foot[j], head[j], head[i]
        out = (by - ay, ax - bx, 0.4)
        quad(b, [(ax, ay, 0), (bx, by, 0), (cx, cy, high), (dx, dy, high)], "skirt", out)
        quad(b, [(dx, dy, high), (cx, cy, high), (*ledge[j], high), (*ledge[i], high)], "gap", (0, 0, 1))
    # The side at -Y is open: a dark wall behind pipes that the buttresses hold.
    x0, x1, wall, front = -0.98, OUTLINE[0][0] + 0.02, -1.66, foot[5][1]
    quad(b, [(x0, wall, 0), (x1, wall, 0), (x1, wall, high + 0.03), (x0, wall, high + 0.03)], "under", (0, -1, 0))
    quad(b, [(x0, front + 0.02, 0.025), (x1 + 0.08, front + 0.02, 0.025), (x1, wall, 0.025), (x0, wall, 0.025)], "under", (0, 0, 1))
    quad(b, [(x0, front + 0.02, 0), (x1 + 0.08, front + 0.02, 0), (x1 + 0.08, front + 0.02, 0.025), (x0, front + 0.02, 0.025)], "under", (0, -1, 0))
    for y, z, r in ((-1.765, 0.075, 0.042), (-1.735, 0.165, 0.036)):
        b.tube([(-0.99, y, z), (0.67, y, z)], r, 8, "hose", cap=True)
    b.box((0.02, -1.735, 0.12), (0.26, 0.13, 0.17), "steel", taper=0.012)  # pump on the pipes
    # Buttresses all round, pale and tapered as in the render; the corner beside the pipes gets a full cheek.
    for i, shares in ((5, (0.02, 0.26, 0.50, 0.76)), (0, (0.12, 0.37, 0.63, 0.88)), (1, (0.12, 0.37, 0.63, 0.88)), (2, (0.12, 0.38, 0.64, 0.90)), (3, (0.2, 0.6))):
        (ax, ay), (bx, by) = OUTLINE[i], OUTLINE[(i + 1) % 6]
        turn = math.degrees(math.atan2(by - ay, bx - ax)) - 90
        for k in shares:
            out = FLARE[i] + 0.035
            with b.at(loc=(ax + (bx - ax) * k, ay + (by - ay) * k, 0), rot=(0, 0, turn)), solid(b):
                b.loft([[(-0.05, -0.075, 0), (out, -0.060, 0), (out, 0.060, 0), (-0.05, 0.075, 0)],
                        [(-0.05, -0.070, 0.05), (out - 0.015, -0.054, 0.05), (out - 0.015, 0.054, 0.05), (-0.05, 0.070, 0.05)],
                        [(-0.05, -0.040, 0.235), (0.035, -0.030, 0.235), (0.035, 0.030, 0.235), (-0.05, 0.040, 0.235)]], "rib")
    # A dark joint, then the edge of the deck.
    b.bone = "deck"
    ring = lambda d, z: [(max(x, -0.985), y, z) for x, y in shrink(OUTLINE, d)]  # noqa: E731
    b.loft([ring(0.055, 0.215), ring(0.055, 0.258), ring(-0.022, 0.258), ring(-0.022, 0.284), ring(0.0, TOP)], ["gap", "gap", "rim", "rim"], floor=False, cap=False)
    ringed(b, OUTLINE, CIRCLE, RADIUS + 0.17, TOP, "deck", 40)
    (cx, cy), r = CIRCLE, RADIUS
    b.lathe((cx, cy, 0), [(r + 0.176, TOP - 0.012, "ring"), (r + 0.166, TOP + 0.016, "ring"), (r + 0.030, PAD + 0.004, "steel"), (r - 0.010, PAD + 0.004, "steel"), (r - 0.018, PAD, "steel")], 48)
    b.bone = "floor"
    b.lathe((cx, cy, 0), [(r - 0.018, PAD, "floor"), (0.0, PAD, "floor")], 48)


def stacks(b, which):
    """Clusters of short exhausts on a dark foot, as on the pads of the render."""
    b.bone = "deck"
    x, y, yaw = STACKS[which]
    with b.at(loc=(x, y, TOP), rot=(0, 0, yaw)):
        b.box((0, 0, 0.015), (0.40, 0.17, 0.050), "stack", taper=0.014)
        for i in range(3):
            high = 0.13 + 0.025 * (i % 2)
            b.lathe(((i - 1) * 0.125, 0, 0.02), [(0.062, 0.0, "stack"), (0.054, high, "stack"), (0.036, high, "gap"), (0.0, high - 0.035, "gap")], 12)


def plinth(b):
    """Dark machine deck behind the platform, with hoses and the cooler."""
    b.bone = "plinth"
    foot = [(-1.86, -1.34), (-1.53, -1.79), (-1.21, -1.79), (-0.97, -1.66), (-0.97, 1.95), (-1.74, 1.95), (-1.86, 1.82)]
    b.loft([[(x, y, 0.0) for x, y in foot], [(x, y, 0.11) for x, y in foot], [(x, y, 0.14) for x, y in shrink(foot, 0.03)]], "plinth", floor=False)
    stand = [(-1.85, -1.34), (-1.53, -1.775), (-1.21, -1.775), (-1.03, -1.52), (-1.03, -0.72), (-1.85, -0.72)]
    b.loft([[(x, y, 0.10) for x, y in stand], [(x, y, STAND - 0.02) for x, y in shrink(stand, 0.012)], [(x, y, STAND) for x, y in shrink(stand, 0.035)]], "plinth", floor=False)
    b.box((-1.60, 0.15, 0.24), (0.34, 1.10, 0.24), "plinth", taper=0.03)
    # From the block down to the deck, from the first tank to the deck, along the foot of the tanks.
    hoses = ((bent((-1.18, -0.96, 0.52), (-0.92, -0.96, 0.52), (-0.74, -0.95, 0.60), (-0.74, -0.94, TOP - 0.01), 7), 0.046), (bent((-0.92, -0.20, 0.40), (-0.78, -0.26, 0.56), (-0.76, -0.36, 0.52), (-0.80, -0.42, TOP - 0.01)), 0.042),
             (bent((-1.05, -0.40, 0.19), (-1.03, -0.10, 0.22), (-1.03, 0.60, 0.22), (-1.05, 1.24, 0.22), 4), 0.045))
    for i, (line, r) in enumerate(hoses):
        b.tube(line, r, 10, "hose")
        if i < 2:
            b.lathe((*line[-1][:2], TOP - 0.005), [(r + 0.032, 0.0, "steel"), (r + 0.030, 0.035, "steel"), (r - 0.01, 0.045, "steel")], 12)
    with b.at(loc=(BLOCK[1] - 0.006, -0.96, 0.52), rot=(0, 90, 0)):  # the same collar where the first one leaves the wall
        b.lathe((0, 0, 0), [(0.078, 0.0, "steel"), (0.076, 0.035, "steel"), (0.036, 0.045, "steel")], 12)
    # Brown ribs between two pale end frames.
    x, y, wide, long, high, z = -1.24, -0.58, 0.44, 0.22, 0.36, 0.13
    b.box((x, y, z + 0.03), (wide + 0.04, long + 0.12, 0.07), "plinth")
    for s in (-1, 1):
        b.box((x, y + s * (long / 2 + 0.030), z + high / 2 + 0.03), (wide + 0.05, 0.060, high + 0.03), "frame", taper=0.012)
    b.box((x, y, z + high / 2 + 0.02), (wide - 0.09, long, high - 0.05), "gap")
    for i in range(4):
        b.box((x, y - long / 2 + long * (i + 0.5) / 4, z + high / 2 + 0.03), (wide, 0.034, high - 0.01), "cooler", taper=0.007)


def flight_control(b):
    """A prow with windows below a sloping roof, a block behind its shoulder, both on the owner's stripe."""
    b.bone = "cabin"
    rise = lambda y: EAVE + SLOPE * (y + 1.72)  # noqa: E731
    ring = lambda d, z: [(x, y, z) for x, y in shrink(PROW, d)]  # noqa: E731
    tilt = lambda d, z: [(x, y, rise(y) + z) for x, y in shrink(PROW, d)]  # noqa: E731
    b.loft([ring(-0.022, STAND - 0.01), ring(-0.022, 0.385), ring(0.0, 0.400), ring(0.0, 0.505), ring(0.040, 0.505), ring(0.040, 0.625), ring(0.0, 0.625), tilt(0.0, -0.095), tilt(-0.040, -0.095), tilt(-0.040, -0.025), tilt(-0.008, 0.0)],
           ["team", "team", "wall", "wall", "glass", "brow", "wall", "brow", "brow", "roof"], top="roof", floor=False)
    glazed = shrink(PROW, 0.022)
    for x, y in (glazed[1], glazed[2], mix_xy(glazed[2], glazed[3], 0.50)):
        b.box((x, y, 0.565), (0.055, 0.055, 0.13), "wall")
    x0, x1, y0, y1 = BLOCK
    box = lambda d, z: [(x0 + d, y0 + d, z), (x1 - d, y0 + d, z), (x1 - d, y1 - d, z), (x0 + d, y1 - d, z)]  # noqa: E731
    b.loft([box(-0.022, STAND - 0.01), box(-0.022, 0.385), box(0.0, 0.400), box(0.0, 0.665), box(0.035, 0.665), box(0.035, 0.780), box(-0.028, 0.780), box(-0.028, BLOCK_TOP - 0.030), box(0.004, BLOCK_TOP)],
           ["team", "team", "wall", "wall", "glass", "brow", "brow", "roof"], top="roof", floor=False)
    b.box((x1 - 0.020, y0 + 0.020, 0.722), (0.050, 0.050, 0.13), "wall")


def mix_xy(p, q, t):
    return mix(p[0], q[0], t), mix(p[1], q[1], t)


def radar(b, damaged):
    b.bone = "dish"
    x, y, z = DISH
    foot = EAVE + SLOPE * (y + 1.72)
    b.lathe((x - 0.02, y + 0.02, foot - 0.04), [(0.110, 0.0, "steel"), (0.110, 0.060, "steel"), (0.075, 0.075, "plinth"), (0.062, 0.110, "plinth"), (0.0, 0.110, "plinth")], 14)
    b.box((x - 0.025, y + 0.025, foot + 0.12), (0.075, 0.075, 0.20), "steel", yaw=LOOK[0])
    turn = (0, 90 - LOOK[1], LOOK[0])
    with b.at(loc=DISH, rot=turn, scale=(HIGH, WIDE, 1.0)):
        if damaged:
            reflector(b)
        else:
            b.lathe((0, 0, 0), [(0.0, -0.105, "steel"), (0.40, -0.090, "steel"), (0.78, -0.045, "steel"), (1.0, 0.0, "steel"), (1.0, 0.026, "steel"), (0.90, 0.022, "dish"), (0.62, -0.022, "dish"), (0.32, -0.050, "dish"), (0.0, -0.058, "dish")], 24)
    with b.at(loc=DISH, rot=turn):  # feed on one bent arm from the lower rim
        b.beam((HIGH * 0.86, 0, -0.01), (0.045, 0, 0.175), 0.036, 0.036, "horn")
        b.lathe((0.03, 0, 0.13), [(0.0, 0.0, "horn"), (0.040, 0.0, "horn"), (0.028, 0.065, "horn"), (0.0, 0.065, "horn")], 10)


def reflector(b):
    """The broken dish as a unit circle (x down, y sideways): its right part ends in a ragged edge."""
    n = 24
    depth = lambda r: -0.058 + 0.080 * r * r  # noqa: E731
    gone = lambda a: 25 < a < 130  # noqa: E731  (degrees of the part that is missing, measured from below towards +y)
    rag = (1.0, 0.62, 0.80, 0.45, 0.70, 0.38, 0.58, 0.42, 0.75, 0.50)
    rows = []
    for i in range(n + 1):
        a = 360 * i / n
        k = rag[i % len(rag)] * 0.80 if gone(a) else 1.0
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        rows.append(([b.bm.verts.new((r * k * c, r * k * s, depth(r * k))) for r in (0.35, 0.7, 1.0)], [b.bm.verts.new((r * k * c, r * k * s, depth(r * k) - 0.040)) for r in (0.35, 0.7, 1.0)], gone(a)))
    top, low = b.bm.verts.new((0, 0, depth(0))), b.bm.verts.new((0, 0, depth(0) - 0.045))
    for (t0, l0, g0), (t1, l1, g1) in zip(rows, rows[1:]):
        b.face((top, t0[0], t1[0]), "dish")
        b.face((low, l1[0], l0[0]), "steel")
        for k in (0, 1):
            b.face((t0[k], t0[k + 1], t1[k + 1], t1[k]), "dish")
            b.face((l0[k], l1[k], l1[k + 1], l0[k + 1]), "steel")
        b.face((t0[2], l0[2], l1[2], t1[2]), "torn" if g0 or g1 else "steel")
        b._seam(t0[2], t1[2])
        b._seam(l0[2], l1[2])


def tank(b, i, damaged):
    b.bone = f"tank {i}"
    x, y = TANKS[i]
    r, z = TANK_R, TANK_Z
    for dx in (-0.25, 0.22):
        with solid(b):
            b.prism([(x + dx - 0.06, y - 0.27, 0.12), (x + dx + 0.06, y - 0.27, 0.12), (x + dx + 0.06, y + 0.27, 0.12), (x + dx - 0.06, y + 0.27, 0.12)],
                    [(x + dx - 0.045, y - 0.21, 0.38), (x + dx + 0.045, y - 0.21, 0.38), (x + dx + 0.045, y + 0.21, 0.38), (x + dx - 0.045, y + 0.21, 0.38)], "steel")
    off = damaged and i == 1  # knocked off its front cradle
    with b.at(loc=(x - 0.03 * off, y - 0.02 * off, z - 0.025 * off), rot=(0, 90 + 5 * off, -4 * off)):
        dome = [(r * math.sin(math.radians(a)), 0.27 + 0.195 * math.cos(math.radians(a))) for a in (90, 68, 46, 24, 0)]
        line = [(q, -w, "team") for q, w in dome[::-1]] + [(r, -0.185, "strap"), (r + 0.016, -0.185, "strap"), (r + 0.016, -0.095, "strap"), (r, -0.095, "team")] + [(q, w, "team") for q, w in dome]
        b.lathe((0, 0, 0), line, 24, back=0)
        with b.at(loc=(-r + 0.012, 0, 0.12), rot=(0, -90, 0)):
            b.lathe((0, 0, 0), [(0.060, 0.0, "steel"), (0.060, 0.045, "steel"), (0.036, 0.062, "steel"), (0.0, 0.062, "steel")], 12)
        if off:
            with solid(b):
                b.lathe((0, 0, 0), [(0.0, -0.32, "inner"), (r - 0.05, -0.27, "inner"), (r - 0.05, 0.27, "inner"), (0.0, 0.36, "inner")], 14)


def tower(b, damaged):
    """Control tower: a wide head with a window band under a thick eaves plate, on a dark shaft in a low bunker."""
    b.bone = "tower"
    b.loft([[(x, y, z) for x, y in shrink([(-1.74, 1.21), (-0.90, 1.21), (-0.90, 1.985), (-1.74, 1.985)], d)] for d, z in ((0.0, 0.10), (0.05, 0.345), (0.075, 0.375))], "bunker", floor=False)
    for x, y, z, yaw in LAMPS:
        with b.at(loc=(x, y, z), rot=(0, 0, yaw)):
            b.box((0, 0.035, 0), (0.15, 0.13, 0.085), "steel", floor=True, taper=0.010)
            quad(b, [(-0.052, -0.034, -0.030), (0.052, -0.034, -0.030), (0.052, -0.030, 0.028), (-0.052, -0.030, 0.028)], "lamp", (0, -1, 0))
    # Covered duct to the tanks with three collars.
    with solid(b):
        b.prism([(-1.40, 0.74, 0.12), (-1.08, 0.74, 0.12), (-1.08, 1.30, 0.12), (-1.40, 1.30, 0.12)], [(-1.37, 0.76, 0.35), (-1.11, 0.76, 0.35), (-1.11, 1.30, 0.40), (-1.37, 1.30, 0.40)], "duct")
    for y, z in ((0.80, 0.385), (1.01, 0.405)):
        b.box((-1.24, y, z / 2 + 0.05), (0.38, 0.065, z - 0.08), "frame", taper=0.022)
    x0, x1, y0, y1 = SHAFT
    shaft = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    b.loft([[(x, y, z) for x, y in shrink(shaft, d)] for d, z in ((0, 0.36), (0, 0.70))], "shaft", floor=False, cap=False)
    x0, x1, y0, y1 = HEAD
    low, sill, lintel, eaves, top = HEAD_Z

    def ring(d, z, cut=0.055):
        a0, a1, c0, c1 = x0 + d, x1 - d, y0 + d, y1 - d
        return [(x, y, z) for x, y in ((a0 + cut, c0), (a1 - cut, c0), (a1, c0 + cut), (a1, c1 - cut), (a1 - cut, c1), (a0 + cut, c1), (a0, c1 - cut), (a0, c0 + cut))]

    b.loft([ring(0.10, low - 0.045), ring(0.0, low + 0.03), ring(0.0, sill), ring(0.045, sill), ring(0.045, lintel), ring(-0.025, lintel), ring(-0.025, eaves), ring(0.055, top)], ["brow", "wall", "wall", "glass", "brow", "brow", "roof"], top="roof")
    post = [(x, y) for x, y, _ in ring(0.022, 0)]
    for x, y in (post[0], post[1], post[2], post[3], ((x0 + x1) / 2, y0 + 0.022), (x1 - 0.022, (y0 + y1) / 2)):
        b.box((x, y, (sill + lintel) / 2), (0.045, 0.045, lintel - sill + 0.01), "wall")
    # Lift house, vent and a short mast on the rear half of the roof.
    b.box((-1.34, 1.80, top + 0.030), (0.24, 0.20, 0.09), "white", taper=0.012)
    b.lathe((-1.10, 1.80, top - 0.01), [(0.070, 0.0, "steel"), (0.070, 0.060, "steel"), (0.052, 0.078, "steel"), (0.0, 0.078, "steel")], 14)
    b.tube([(-1.47, 1.90, top - 0.01), (-1.47, 1.90, top + 0.14)], [0.030, 0.022], 6, "horn", cap=True)
    if damaged:  # the room behind the broken front, the roof plate that fell into it, bent bars
        with solid(b):
            b.loft([ring(0.06, low + 0.12), ring(0.06, sill - 0.03)], "inner")
        for q, n in (([(x0 + 0.06, 1.80, sill - 0.04), (x1 - 0.06, 1.80, sill - 0.04), (x1 - 0.06, 1.80, top - 0.05), (x0 + 0.06, 1.80, top - 0.05)], (0, -1, 0)),):
            quad(b, q, "inner", n)
        with b.at(loc=(-1.31, 1.50, sill + 0.055), rot=(-14, 13, 10)):
            b.box((0, 0, 0), (0.42, 0.24, 0.055), "fallen", floor=True)
        rafter(b, (-1.12, 1.78, 1.10), (-1.06, 1.48, 1.04), 0.055, 3)
        rafter(b, (-1.46, 1.74, 1.09), (-1.50, 1.44, 1.00), 0.055, 4)


def wreck(b):
    """What the damaged platform has more: broken girders in the holes, pieces of the deck, rubble."""
    b.bone = "deck"
    lining = shrink(OUTLINE, 0.075)
    quad(b, [(x, y, 0.02) for x, y in [lining[5], lining[0], lining[1], lining[2]]], "inner", (0, 0, 1))
    quad(b, [(x, y, 0.02) for x, y in [lining[5], lining[2], lining[3], lining[4]]], "inner", (0, 0, 1))
    for i in range(6):
        (ax, ay), (bx, by) = lining[i], lining[(i + 1) % 6]
        quad(b, [(ax, ay, 0.02), (bx, by, 0.02), (bx, by, TOP - 0.02), (ax, ay, TOP - 0.02)], "inner", (ay - by, bx - ax, 0))
    # Below the broken skirt: black ground out to its foot, a dark wall at both ends, a girder along the lining and one that hangs out.
    quad(b, [(1.45, -0.62, 0.012), (1.825, -0.62, 0.012), (1.825, 0.86, 0.012), (1.45, 0.86, 0.012)], "inner", (0, 0, 1))
    quad(b, [(1.50, 0.70, 0.012), (1.80, 0.70, 0.012), (1.60, 0.70, 0.20), (1.50, 0.70, 0.20)], "inner", (0, -1, 0))
    b.beam((1.535, -0.10, 0.150), (1.535, 0.69, 0.135), 0.05, 0.05, "beam")
    rafter(b, (1.52, 0.50, 0.215), (1.74, 0.42, 0.060), 0.055, 9)
    rafter(b, (-0.86, -1.30, 0.22), (-0.22, -1.50, 0.14), 0.060, 5)
    rafter(b, (-0.40, -1.08, 0.23), (-0.46, -1.66, 0.08), 0.060, 6)
    rafter(b, (-0.05, -1.10, 0.23), (-0.12, -1.46, 0.20), 0.055, 7)
    rafter(b, (1.30, 0.28, 0.23), (1.62, 0.34, 0.12), 0.055, 8)
    for loc, rot, size, part in (((-0.52, -1.52, 0.12), (24, 12, 20), (0.34, 0.26, 0.045), "fallen"), ((-0.20, -1.72, 0.09), (38, -8, -14), (0.24, 0.20, 0.045), "fallen"), ((1.62, 0.22, 0.09), (6, 36, 8), (0.22, 0.24, 0.045), "fallen"),
                                 ((-0.58, -1.95, 0.035), (0, 0, 30), (0.13, 0.10, 0.07), "debris"), ((-0.30, -1.98, 0.030), (0, 0, 70), (0.09, 0.08, 0.06), "debris"), ((1.86, 0.10, 0.035), (0, 0, 15), (0.12, 0.09, 0.07), "debris"),
                                 ((1.90, 0.38, 0.030), (0, 0, 60), (0.09, 0.07, 0.06), "debris"), ((-1.02, -1.30, 0.34), (0, 0, 40), (0.10, 0.08, 0.06), "debris")):
        with b.at(loc=loc, rot=rot):
            b.box((0, 0, 0), size, part, floor=True, taper=0.012)


def shape(b, variant):
    damaged = variant == "damaged"
    if not damaged:  # dark ground below the deck, seen through its opening during the buildup
        b.bone = "pit"
        quad(b, [(x, y, 0.02) for x, y in shrink(OUTLINE, (0.06, 0.06, 0.06, 0.06, -0.05, 0.06))], "gap", (0, 0, 1))
    platform(b)
    for i in range(damaged, 2):  # the first cluster fell into the hole
        stacks(b, i)
    plinth(b)
    flight_control(b)
    radar(b, damaged)
    for i in (0, 1):
        tank(b, i, damaged)
    tower(b, damaged)
    if damaged:
        wreck(b)
        for bone, parts, low, level, thick, outline in BITES:
            bite(b, bone, parts, low, level, outline, thick)
    prune(b, ("inner", "floor", "plinth"), lambda bone, part, n: bone == "pit")


def arms(damaged):
    """(x, y, row) of every lamp of the cross that works."""
    cx, cy = CIRCLE
    out = [(cx, cy, len(STEPS))]
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        for row, d in enumerate(STEPS):
            if not (damaged and (dx, dy) in ((0, 1), (1, 0)) and row < 3):
                out.append((cx + dx * d, cy + dy * d, row))
    return out


def lights(b, damaged):
    for x, y, row in arms(damaged):
        size = 0.34 if row == len(STEPS) else 0.22
        b.glow((x, y, PAD + 0.006), (0, 0, 1), size, size * 0.9, row, up=(-0.7071, 0.7071, 0))


def grow(start, end):
    def pose(f):
        if f < start:
            return (0, 0, -30.0), 0, (1, 1, 1)
        return (0, 0, 0), 0, (1, 1, max(0.03, ramp(f, start, end, "smooth")))

    return pose


def buildup():
    """Machine deck, the deck unfolds on the ground, the skirt lifts it, tanks, flight control and tower come up; last the landing
    circle turns out of its opening like a coin and lies down. Deck and skirt go up together: the skirt has no inner side."""

    def unfold(f):
        s = max(0.04, ramp(f, 1, 4.5, "smooth"))
        return (0, 0, 0), 0, (s, 1, 1)

    def lifted(f):
        return (0, 0, -0.215 * (1 - max(0.03, ramp(f, 4.5, 8.5, "smooth")))), 0, unfold(f)[2]

    def coin(f):
        if f < 10.5:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s, lean = max(0.05, ramp(f, 10.5, 14.5, "smooth")), math.radians(70) * (1 - ramp(f, 13.0, 18.0, "smooth"))
        return (0, 0, (RADIUS * s * math.sin(lean) - 0.02 * (1 - s))), lean, (s, s, 1)

    return 19, {"skirt": Bone((0.4, 0, 0), grow(4.5, 8.5)), "plinth": Bone((-1.46, 0, 0), grow(3, 5.5)), "deck": Bone((-0.98, 0, 0), lifted), "pit": Bone((-0.98, 0, 0), unfold),
                "cabin": Bone((0, 0, 0), late(1.5, 9, 13)), "dish": Bone((0, 0, 0), late(1.6, 12.5, 15.5)), "tower": Bone((0, 0, 0), late(1.6, 9.5, 14)), "tank 0": Bone((0, 0, 0), late(0.9, 7.5, 10)), "tank 1": Bone((0, 0, 0), late(0.9, 8.3, 11)),
                "floor": Bone((*CIRCLE, PAD), coin, "X")}


# --- Paint -----------------------------------------------------------------------------------------------------------------

# Tones of the deck: x, x, y, y, L. No lines between them; the four short joints below run from the edge or the ring and end.
DECK = [(-9, -0.40, -9, -1.02, 2), (-0.40, 0.46, -9, -0.60, -4), (0.46, 9, -9, -0.55, 5), (0.46, 9, 0.42, 9, -5), (-9, -0.40, -0.36, 0.98, -6), (-9, 0.02, 0.98, 9, 5), (0.02, 0.62, 0.98, 9, -2)]
DECK_JOINTS = ((0.46, -1.76, 0.46, -1.10), (1.28, -0.55, 1.58, -0.55), (-0.98, 0.98, -0.45, 0.98), (0.62, 1.19, 0.62, 1.76))
GRATES = ((-0.99, -0.62, -0.74, -0.57), (0.98, 1.36, -0.93, -0.79), (-0.66, -0.24, 1.44, 1.62))  # painted gratings: x, x, y, y
SIGN = (-0.05, -1.42, 0.32)  # "01": middle and height; reads right in the camera of the game


def strong(t, sel, name, tone, much=1.0, rough=0.85, turn=0):
    """Coat that has to keep its colour in the game: laid on after finish(), matt, with little occlusion (from gdi_barracks)."""
    import materials as m
    import numpy as np

    m.coat(t, sel, name, tone)
    m.retint(t, sel, turn, much)
    t.rough[sel], t.metal[sel] = rough, 0
    t.ao[sel] = np.maximum(t.ao[sel], 0.85)


def border(p, outline):
    """Distance of every point (x, y) to the border of a convex outline, positive inside."""
    import numpy as np

    d = np.full(len(p), 9.0)
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        long = math.hypot(bx - ax, by - ay)
        d = np.minimum(d, ((p[:, 1] - ay) * (bx - ax) - (p[:, 0] - ax) * (by - ay)) / long)
    return d


def paint_deck(t, damaged):
    import materials as m
    import numpy as np
    from paint_lib import noise, stamp, step, text_mask

    x, y, _ = t.p.T
    s = t["deck"]
    p, u, v = t.p[s], x[s], y[s]
    m.coat(t, s, "gdi_main")
    way = np.hypot(u - CIRCLE[0], v - CIRCLE[1]) - RADIUS - 0.17
    wave = 0.10 * (noise(p, 5, 4, 26) - 0.5)
    for a, b, c, d, by in DECK:
        m.darken(t, s, -by * step(-0.03, 0.03, m.box(u, v, a, b, c, d) + wave))
    # Patches of olive and of chalky sand, as the sprite has them in place of plates.
    q = p + 0.10 * np.stack([noise(p, 6, 3, 27 + i) - 0.5 for i in range(3)], 1).astype(np.float32)
    m.smudge(t, s, "gdi_olive", 0.55 * step(0.50, 0.64, noise(q, 1.5, 4, 30)))
    m.smudge(t, s, "gdi_sand", 0.50 * step(0.52, 0.66, noise(q, 1.8, 4, 31)))
    for x0, y0, x1, y1 in DECK_JOINTS:
        k = np.clip(((u - x0) * (x1 - x0) + (v - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        d = np.hypot(u - x0 - k * (x1 - x0), v - y0 - k * (y1 - y0))
        m.darken(t, s, (12 * step(0.011, 0.006, d) + 4 * step(0.035, 0.008, d)) * (0.35 + 0.65 * step(0.38, 0.56, noise(p, 6, 3, 32))))
    collar = only(t, s, way < 0.045)
    m.coat(t, collar, "gdi_dark", 0)
    for i, (a, b, c, d) in enumerate(GRATES):
        m.hole(t, s, u, v, (a, b, c, d), "gap", 0.02, 0.03, -8, 0.02)
        inside = m.box(u, v, a, b, c, d) > 0
        bar = inside & ((u / 0.052) % 1 > 0.55)
        m.coat(t, only(t, s, bar), "machinery", 4)
    # Soot and dust that the engines blow outwards from the circle, as tongues; oil in front of the tanks.
    angle = np.arctan2(v - CIRCLE[1], u - CIRCLE[0])
    fan = np.stack([np.cos(angle) * 4.2, np.sin(angle) * 4.2, way * 1.3], 1).astype(np.float32)
    n = noise(fan, 1.3, 4, 21)
    m.smudge(t, s, "soot", 0.50 * step(0.26, 0.0, way + 0.40 * (0.5 - n)) * step(0.35, 0.60, n))
    m.smudge(t, s, "mud", 0.22 * step(0.52, 0.70, noise(p, 2.6, 4, 22)))
    m.smudge(t, s, "soot", 0.55 * step(0.40, 0.10, np.hypot(u + 0.80, (v - 0.15) * 0.7) + 0.35 * (noise(p, 5, 4, 23) - 0.5)))
    # The number, worn; turned 45 degrees like the camera.
    cx, cy, high = SIGN
    a, c = (u - cx + v - cy) * 0.7071, (v - cy - u + cx) * 0.7071
    high2 = high * 1.35  # seen from 30 degrees: drawn taller, as signs on roads
    mask = stamp(text_mask("01"), a / high / 1.45 + 0.5, c / high2 + 0.5) * (0.60 + 0.40 * step(0.66, 0.54, noise(p, 9, 4, 24)))
    m.smudge(t, s, "concrete_light", 0.62 * mask)
    if damaged:
        m.smudge(t, s, "soot", 0.18 * step(0.50, 0.66, noise(p, 1.9, 4, 25)))


def paint_skirt(t):
    """Sand-coloured plates between pale buttresses; at -Y a dark wall with pipes."""
    import materials as m

    x, y, z = t.p.T
    s = t["skirt"]
    m.coat(t, s, "gdi_sand", -4)
    for i, sel in enumerate((s & (t.n[:, 0] > 0.4) & (t.n[:, 1] < -0.4), s & (t.n[:, 0] > 0.8), s & (t.n[:, 1] > 0.3))):
        u, v = m.flat(t, sel)
        k = (-0.27, 0.13, -0.42)[i]
        m.plates(t, sel, u, v, [(-9, k - 0.55, -9, 9, "gdi_sand", 1), (k - 0.55, k + 0.05, -9, 9, "gdi_light", -1), (k + 0.05, k + 0.50, -9, 9, "gdi_sand", -7), (k + 0.50, 9, -9, 9, "gdi_light", -4)], "vehicle")
    m.coat(t, t["rib"], "gdi_sand", 5)
    m.coat(t, t["rib"] & (y < -1.70) & (x < 0.58), "gdi_main", -12)
    m.coat(t, t["rim"], "gdi_light", 0)
    m.coat(t, t["gap"], "gap", -4)
    m.coat(t, t["under"], "gdi_shade", -10)
    s = t["under"]
    m.vent(t, s, x[s], z[s], (-0.70, -0.32, 0.04, 0.20), 0.030, 0.026)
    m.vent(t, s, x[s], z[s], (0.24, 0.50, 0.04, 0.20), 0.030, 0.026)
    low = t["hose"] & (y < -1.62) & (x < 0.7)
    m.coat(t, low & (z < 0.119), "rust", -6)
    m.coat(t, low & (z >= 0.119), "steel_dark", -22)
    m.retint(t, low & (z >= 0.119), to=(265, 9))
    m.coat(t, t["hose"] & ~low, "rubber", -4)


def paint_houses(t):
    """Flight control, tower and duct: chalky yellow plates, dark glass with one gleam, sign and door."""
    import materials as m

    x, y, z = t.p.T
    here = x < -0.8
    tower, cabin = here & (y > 0.9), here & (y < -0.6)
    s = t["wall"] & cabin
    m.coat(t, s, "gdi_sand", 4)
    u, v = m.flat(t, s)
    m.coat(t, s & (t.n[:, 0] > 0.5), "gdi_main", -4)
    s = t["wall"] & cabin & (t.n[:, 1] < -0.8) & (y > -1.3)
    m.hole(t, s, x[s], z[s], (-1.42, -1.25, 0.10, 0.625), "gdi_shade", 0.015, 0.018, -6, 0.015)
    s = t["wall"] & cabin & (t.n[:, 0] > 0.8) & (x > -1.2)
    m.raised(t, s, y[s], z[s], (-1.05, -0.88, 0.42, 0.62), -6, 0.012, 0.015, rim=0.02)
    s = t["wall"] & tower
    m.coat(t, s, "gdi_sand", 2)
    m.coat(t, s & (t.n[:, 0] > 0.5), "gdi_main", -6)
    x0, x1, y0, y1 = HEAD
    for face, u, mid in ((t.n[:, 1] < -0.8, x, (x0 + x1) / 2), (t.n[:, 0] > 0.8, y, (y0 + y1) / 2)):
        one = t["wall"] & tower & face
        if not one.any():
            continue
        m.plates(t, one, u[one], z[one], [(-9, mid - 0.17, -9, 9, t_name(face, t, 0), -2), (mid - 0.17, mid + 0.17, -9, 9, t_name(face, t, 0), 2), (mid + 0.17, 9, -9, 9, t_name(face, t, 1), -3)], "vehicle")
    m.coat(t, t["brow"], "gdi_pale", 3)
    m.coat(t, t["brow"] & (t.n[:, 2] < -0.5), "gdi_shade", -4)
    m.coat(t, t["brow"] & (t.n[:, 0] > 0.6), "gdi_main", 0)
    s = t["roof"]
    m.coat(t, s, "gdi_main", -3)
    m.plates(t, s, x[s], y[s], [(-9, 9, -9, -1.22, "gdi_light", -5), (-9, -1.47, -1.22, -0.6, "gdi_main", -2), (-1.47, 9, -1.22, -0.6, "gdi_sand", -3), (-9, -1.20, 1.0, 1.70, "gdi_light", -4), (-1.20, 9, 1.0, 1.70, "gdi_main", -6), (-9, 9, 1.70, 9, "gdi_main", 0)], "vehicle")
    m.coat(t, t["white"], "gdi_pale", 8)
    m.coat(t, t["duct"], "gdi_sand", -8)
    m.coat(t, t["bunker"], "gdi_shade", -6)
    m.coat(t, t["shaft"], "machinery", -10)
    s = t["shaft"]
    m.vent(t, s & (t.n[:, 0] > 0.8), *(c[s & (t.n[:, 0] > 0.8)] for c in (y, z)), (1.50, 1.74, 0.44, 0.60), 0.034, 0.030)
    s = t["glass"]
    m.coat(t, s, "glass", -4)


def t_name(face, t, i):
    """Paint of a wall of the tower: sand in the sun, plain yellow in the shade."""
    return (("gdi_sand", "gdi_light"), ("gdi_main", "gdi_olive"))[bool((t.n[face][:, 0] > 0.8).mean() > 0.5)][i]


def paint_signs(t):
    """After finish(), which would drown them."""
    import materials as m
    from paint_lib import gdi_disc, gdi_emblem, stamp

    # The signs of the two sides of the tower that the camera sees.
    x, y, z = t.p.T
    x0, x1, y0, y1 = HEAD
    dark, light = gdi_disc(512), gdi_emblem(512)
    for face, u, mid, way in ((t.n[:, 1] < -0.8, x, (x0 + x1) / 2, 1), (t.n[:, 0] > 0.8, y, (y0 + y1) / 2, 1)):
        one = t["wall"] & (y > 0.9) & face & (z < HEAD_Z[1])
        a, b = way * (u[one] - mid) / 0.235 + 0.5, (z[one] - (HEAD_Z[0] + HEAD_Z[1]) / 2 - 0.015) / 0.235 + 0.5
        m.smudge(t, one, "gap", 0.92 * stamp(dark, a, b))
        m.smudge(t, one, "warning", 0.92 * stamp(light, a, b))


def paint_machines(t):
    import materials as m
    from paint_lib import noise, step

    x, y, z = t.p.T
    m.coat(t, t["plinth"], "machinery", -10)
    m.coat(t, t["steel"], "steel_dark", -12)
    m.coat(t, t["stack"], "gdi_shade", -2)
    m.coat(t, t["cooler"], "gdi_brown", -2)
    m.coat(t, t["frame"], "gdi_pale", 0)
    m.coat(t, t["horn"], "steel_dark", -6)
    s = t["dish"]
    m.coat(t, s, "steel", 4)
    p = t.p[s]
    m.smudge(t, s, "stain", 0.35 * step(0.46, 0.66, noise(p, 5, 4, 31)))
    m.darken(t, s, 5 * step(0.52, 0.66, noise(p, (14, 14, 3), 3, 32)))
    t.metal[s], t.rough[s] = 0, 0.8


def paint_pad(t, damaged):
    """Black rubber with four worn white arcs along its rim and a faint cross, laid on after finish(): matt, or the sky turns it grey."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    s = t["floor"]
    m.coat(t, s, "gap", -15)
    m.retint(t, s, strong=0.4)
    p = t.p[s]
    u, v = p[:, 0] - CIRCLE[0], p[:, 1] - CIRCLE[1]
    r = np.hypot(u, v)
    m.darken(t, s, -5 * step(0.50, 0.66, noise(p, 3.0, 4, 41)) - 3 * step(0.55, 0.70, noise(p, (9, 9, 9), 3, 42)))
    m.smudge(t, s, "mud", 0.22 * step(0.72, 1.0, r + 0.5 * (noise(p, 4, 4, 43) - 0.5)))
    # The arcs lie between the arms of the cross, 26 degrees to both sides.
    along = np.abs((np.degrees(np.arctan2(v, u)) % 90) - 45)
    arc = step(0.046, 0.038, np.abs(r - 0.865)) * step(26.0, 25.0, along)
    worn = step(0.70, 0.56, noise(p, 8, 4, 44))
    m.smudge(t, s, "steel_light", 0.80 * arc * (0.35 + 0.65 * worn))
    cross = np.minimum(np.abs(u), np.abs(v))
    m.smudge(t, s, "steel_dark", 0.50 * step(0.030, 0.022, cross) * step(0.99, 0.97, r) * step(0.66, 0.50, noise(p, 7, 4, 45)))
    for d in (0.0, *STEPS):  # seats of the lamps, dark at rest
        for a, c in ((d, 0), (-d, 0), (0, d), (0, -d)):
            q = np.hypot(u - a, v - c)
            m.smudge(t, s, "steel_dark", 0.85 * step(0.048, 0.042, q))
            m.smudge(t, s, "gap", 0.9 * step(0.030, 0.026, q))
    t.rough[s], t.metal[s], t.ao[s], t.bend[s] = 0.96, 0, 0.55, 0


def paint_colours(t):
    """The owner's colour: ring, tanks, stripe at the foot of flight control. Straps in two tones."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    x, y, z = t.p.T
    for sel, tone, k in ((t["ring"], 21, 1.0), (t["team"], 20, 1.0)):
        strong(t, sel, "team", tone, rough=0.78)
        p = t.p[sel]
        m.darken(t, sel, 4 * step(0.50, 0.70, noise(p, 3.2, 4, 51)) + 3 * step(0.52, 0.62, noise(p, 11, 3, 52)))
    s = t["ring"]
    a = np.arctan2(y[s] - CIRCLE[1], x[s] - CIRCLE[0])
    joint = np.abs(((a / (2 * math.pi) * 8 + 0.5) % 1) - 0.5) / 8 * 2 * math.pi * 1.1
    m.seam(t, s, joint, "vehicle")
    m.smudge(t, s, "soot", 0.35 * step(0.55, 0.72, noise(np.stack([np.cos(a) * 3, np.sin(a) * 3, a * 0], 1).astype(np.float32), 1.6, 4, 53)))
    s = t["team"] & (y > -0.6)
    m.darken(t, s, 13 * step(0.50, 0.30, z[s]))
    m.smudge(t, s, "soot", 0.18 * step(0.58, 0.75, noise(t.p[s], (13, 13, 2.5), 4, 54)))
    for tx, ty in TANKS:  # welded from three rings and two domes
        one = t["team"] & (np.abs(y - ty) < 0.30) & (np.abs(z - TANK_Z) < 0.4)
        m.seam(t, one, np.min([np.abs(x[one] - tx - k) for k in (-0.27, 0.085, 0.27)], axis=0), "vehicle")
    s = t["strap"]
    strong(t, s, "gdi_red", -6)
    m.retint(t, s, to=(35, 26))
    for tx, ty in TANKS:
        one = t["strap"] & (np.abs(y - ty) < 0.30) & (x > tx - 0.135)
        strong(t, one, "warning", -8)
        m.retint(t, one, to=(66, 46))


def paint_damage(t):
    """Burnt and cracked round the holes only."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step
    from scipy.spatial import cKDTree

    s = t["inner"]
    m.coat(t, s, "gap", -8)
    m.darken(t, s, -8 * step(0.50, 0.68, noise(t.p[s], 3.5, 4, 12)) - np.where(t.p[s][:, 2] > 0.7, 31, 0))
    t.rough[s] = 1
    s = t["inner"] & (t.p[:, 2] > 0.7)  # daylight falls into the open tower
    t.ao[s] = np.maximum(t.ao[s], 0.85)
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
    m.coat(t, s, "gdi_dark", -8)
    t.ao[s] = np.maximum(t.ao[s], 0.8)
    s = t["fallen"]
    m.coat(t, s, "gdi_main", 18)
    m.smudge(t, s, "soot", 0.50 * step(0.36, 0.58, noise(t.p[s], 5, 4, 14)))
    s = ~t["inner beam torn floor debris glass"]
    d = np.minimum(cKDTree(t.p[t["torn"]][::5]).query(t.p[s], distance_upper_bound=0.5, workers=8)[0], 9) + 0.18 * (noise(t.p[s], 6, 4, 13) - 0.5)
    m.smudge(t, s, "soot", np.where(t.p[s][:, 2] > 0.7, 0.45, 0.80) * step(0.15, 0.02, d) * np.where(t.team[s] > 0.5, 0.7, 1))
    way = np.array(DOWN)
    for i, (bone, parts, _, level, _, outline) in enumerate(BITES):
        if parts or bone == "skirt":
            continue
        s = t["deck"] if bone == "deck" else t["roof wall brow"] & (np.hypot(t.p[:, 0] - outline[0][0], t.p[:, 1] - outline[0][1]) < 1.4) & (t.p[:, 2] > 0.4)
        p = t.p[s]
        q = p[:, :2] - way[:2] * (p[:, 2:] - level)
        mask = np.zeros(len(p))
        for a, b, w0, w1 in crack_lines(outline, i + 3):
            near = np.flatnonzero((np.abs(q - (a + b) / 2) < np.linalg.norm(b - a) / 2 + 0.02).all(1))
            k = np.clip((q[near] - a) @ (b - a) / np.dot(b - a, b - a), 0, 1)
            d = np.linalg.norm(q[near] - a - k[:, None] * (b - a), axis=1)
            w = mix(w0, w1, k)
            mask[near] = np.maximum(mask[near], step(w + 0.002, w - 0.002, d))
        m.darken(t, s, 24 * mask)
        t.h[s] -= 0.002 * mask


# Lighter by so many steps of L after finish(), measured in the picture of the game against the sprite: part, side (axis, sign) or None.
LIFT = [("deck rim", None, 9), ("skirt rib", (1, -1), 51), ("skirt rib", (0, 1), 17), ("wall", (1, -1), 57), ("wall", (0, 1), 5), ("brow", (1, -1), 50), ("brow", (0, 1), 10), ("roof white", None, 13), ("duct frame", None, 12), ("cooler", None, 16)]


def lighten(t):
    import materials as m
    import numpy as np

    for parts, side, by in LIFT:
        s = t[parts]
        w = np.ones(int(s.sum())) if side is None else np.clip(t.n[s, side[0]] * side[1] * 1.6 - 0.35, 0, 1)
        m.darken(t, s, -by * w)
        t.ao[s] = np.maximum(t.ao[s], 0.55)
    m.darken(t, t["roof white"] & (t.p[:, 1] > 0.9), -11)  # the roof of the tower is lighter than that of flight control
    s = t["wall brow"] & (t.n[:, 1] < -0.6)
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    s = t["brow"] & (t.n[:, 1] < -0.6)  # sun-bleached, nearly white
    m.retint(t, s, strong=0.55)
    # Chalky instead of orange: the skirt and the houses more than the deck.
    m.retint(t, t["deck rim roof white duct"], 4, 0.86)
    m.retint(t, t["skirt rib"], 5, 0.68)
    m.retint(t, t["wall brow frame"], 4, 0.62)


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    damaged = variant == "damaged"
    x, y, z = t.p.T
    # The deck lies bare during the buildup: no shade or ink of what comes later.
    s = t["deck"]
    t.ao[s] = np.maximum(t.ao[s], 0.5 if damaged else 0.9)
    t.bend[t["deck roof skirt rib gap under"]] = 0
    paint_deck(t, damaged)
    paint_skirt(t)
    paint_houses(t)
    paint_machines(t)
    paint_ = t["deck skirt rib rim wall roof brow white duct frame"]
    hull_light(t, paint_, 0.9)
    walls = t["skirt rib wall brow duct frame"]
    floor = t["deck skirt rib rim"]  # specks near the edges only: spread evenly they look like a pattern
    hull_wear(t, paint_ & ~floor, 61, np.where(walls[paint_ & ~floor], step(0.24, 0.02, z[paint_ & ~floor]), 0), 0.7)
    edge = floor & (m.edge_distance(t) < 0.09) & (noise(t.p, 1.7, 3, 64) > 0.50)
    hull_wear(t, edge, 61, 0.0 * z[edge], 0.6)
    m.flakes(t, paint_, size=0.55, k=0.6)
    m.chips(t, t["deck brow roof frame"], size=0.4)
    nicks(t, t["wall brow roof rim white"], 62, 0.8)
    s = t["wall"]
    top = np.where(y[s] > 0.9, HEAD_Z[1], np.where(z[s] > 0.6, 0.78, 0.62))
    rain_runs(t, s, np.maximum(top - z[s], 0), 0.6, 63)
    m.rubbed(t, t["stack steel plinth"])
    m.foot(t, t["skirt rib"], 0.0, 0.16)
    m.grime(t, t["wall roof brow duct frame plinth bunker cooler steel"], 0.4)
    m.contact(t, ~t["lamp floor"], 0.28)
    m.finish(t, ~t["lamp torn inner beam floor debris"], 0.55)
    lighten(t)
    t.metal[t["steel horn"]] = 0.3
    s = t["dish"]
    t.metal[s], t.rough[s], t.ao[s] = 0, 0.8, 1
    s = t["skirt rib rim deck brow wall roof"]
    t.rough[s] = np.clip(t.rough[s] + 0.25, 0.66, 0.95)
    s = t["gap"] | t["cooler"] & (t.n[:, 2] < -0.5)
    t.ao[s], t.rough[s] = 0.1, 1
    s = t["shaft under plinth bunker"]
    t.rough[s], t.metal[s] = 0.9, 0
    t.ao[t["shaft"]] *= 0.6
    s = t["glass"]
    t.rough[s], t.metal[s] = 0.28, 0
    s = t["lamp"]
    m.coat(t, s, "steel_dark", -6)
    t.rough[s] = 0.5
    paint_signs(t)
    paint_pad(t, damaged)
    paint_colours(t)
    if damaged:
        paint_damage(t)
