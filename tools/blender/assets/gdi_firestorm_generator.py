"""GDI Firestorm Generator (GAFIRE), 3x2 cells: a crater like a bowl turned over, with lightning in it, and over it a heavy cap on a jointed arm between
two leaning fins.

Places, sizes, owner's colour, lamps, lightning and the order of the buildup are measured on the original sprite; the bent plate over the cap and the trestles are
clearest in frames 7 to 15 of its buildup. The ribbed cap, the plates of the crater and the ports come from the older model.
Firestorm_Generator_Render.webp shows the low boxed outrigger and its exposed steel end. The taller yellow saddles
carry the two triangular fins. The pivot drum and twin hydraulic cylinders follow the previous arm.
Built in metres of the footprint; crater, ring and cap stand on the axis (CX, 0)."""
import math
import random

from buildup_poses import Bone, disc, late, mix, ramp
from kit import bevelled, holed, prune, ragged, solid

NAME = "gdi_firestorm_generator"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_firestorm_generator_art.tres"
SIZE = {"": 2048, "damaged": 2048, "plasma": 512}
VARIANTS = ("", "damaged", "plasma")
NO_SHADOW = ("plasma",)
PARTS = ["pad", "plinth", "gold", "team", "fin", "dark", "steel", "rim", "ring", "well", "core", "cap", "hood", "house", "arm", "cell", "port", "lamp", "emitter", "torn", "inner", "halo", "bolt", "aura"]
BEVEL = 0.013
SHARP = 32.0
DOUBLE = True
AO_IN_COLOUR = 0.0
# The lamps on the fins take turns: 6 pictures of 4 ticks.
CHASE = {"seconds": 1.6, "steps": 6, "row_delay": 3, "energy": 2.2, "warm": (0.6, 0.6, 0.8), "flash": (1.0, 1.0, 1.0), "pale": (0.8, 0.8, 1.0), "flare": (0.42, 0.42, 1.0),
         "deep": (0.3, 0.3, 0.95)}

CX = 1.03
GROUND = 0.09  # top of the pad
HOLE = 1.18  # radius of the opening in the pad, in which the crater grows
CRATER, RIM, WELL = 1.62, 1.04, 0.685  # radii: foot, outer and inner edge of the pale ring
RING_Z, RING_LOW, FLOOR = 0.545, 0.475, 0.16
BOWL = [(1.62, 0.09), (1.565, 0.235), (1.44, 0.365), (1.27, 0.465), (1.105, 0.525)]  # radius and height of the outside, foot to collar
PLATES = [(-72, -51.5), (-48.5, -11.6), (-8.4, 20), (23, 52), (55, 84), (87, 117), (120, 150), (153, 183), (186, 216), (219, 253)]
TEAM_AT, TEAM_HALF = -89, 14.5  # the plate in the owner's colour
CELL_AT = -10
PORTS = (244, 225, 206, 187)
FIN_Y = (-0.26, 0.84)
TRESTLE_Y = (-0.37, 0.73)
FIN = [(-2.01, 0.18), (-1.25, 0.18), (-1.10, 0.665), (-2.32, 1.48), (-2.49, 1.48), (-2.56, 1.385), (-2.10, 0.68)]
SLOPE = math.atan2(FIN[3][1] - FIN[2][1], FIN[3][0] - FIN[2][0])
ARM_Y = 0.16
SHOULDER, ELBOW = (-1.72, 1.39), (-0.17, 2.35)
CAP = 1.54  # underside of the cap
LAMPS = [(-2.405, y - 0.10, 1.49) for y in FIN_Y]
PAD = [(-1.90, -2.02), (1.74, -2.02), (2.97, -0.80), (2.93, 1.02), (1.88, 2.02), (0.26, 2.02), (-0.46, 1.31), (-2.58, 1.31), (-2.58, -1.42)]
BITE = [(-1.90, -2.02), (1.74, -2.02), (2.97, -0.80), (2.93, 1.02), (1.88, 2.02), (0.26, 2.02), (-0.46, 1.31), (-2.58, 1.31), (-2.58, 0.34), (-2.41, 0.22), (-2.44, 0.02), (-2.24, -0.10),
        (-2.33, -0.33), (-2.20, -0.52), (-2.36, -0.70), (-2.27, -0.92), (-2.48, -1.02), (-2.45, -1.24), (-2.22, -1.40), (-2.24, -1.62), (-2.06, -1.68), (-1.98, -1.93)]


def bowl(t, up=0.0):
    """Radius and height on the outside of the crater: t from the foot (0) to the collar (1), up above the surface."""
    k = min(max(t, 0.0), 1.0) * (len(BOWL) - 1)
    i = min(int(k), len(BOWL) - 2)

    def slope(j):
        (r0, z0), (r1, z1) = BOWL[max(j - 1, 0)], BOWL[min(j + 1, len(BOWL) - 1)]
        d = math.hypot(r1 - r0, z1 - z0)
        return (z1 - z0) / d, (r0 - r1) / d

    (r0, z0), (r1, z1), a, c = BOWL[i], BOWL[i + 1], slope(i), slope(i + 1)
    f = k - i
    return mix(r0, r1, f) + up * mix(a[0], c[0], f), mix(z0, z1, f) + up * mix(a[1], c[1], f)


def on_bowl(az, t, up=0.0):
    (r, z), a = bowl(t, up), math.radians(az)
    return r * math.cos(a), r * math.sin(a), max(z, 0.03)


def bowl_plate(b, a0, a1, part, t0=0.0, t1=1.0, up=0.055, sink=-0.03):
    """Thick plate that follows the bowl between two azimuths, with a chamfer along its upper edge."""
    steps = [i / 4 for i in range(1, 4) if t0 + 0.04 < i / 4 < t1 - 0.04]
    n = max(2, round((a1 - a0) / 9))
    line = [(t0, sink)] + [(t, up) for t in [t0, *steps, t1]] + [(t1, sink)]
    with solid(b):
        b.loft([[on_bowl(mix(a0, a1, i / n), t, w) for t, w in line] for i in range(n + 1)], part)


def pad(b, damaged):
    """Slab with chamfered edges and a round hole for the crater."""
    import bmesh

    b.bone = "pad"
    line = BITE if damaged else PAD
    n, k, bm = len(line), 24, b.bm
    mid = (0.2, -0.05)
    inner = [(x + 0.045 * (mid[0] - x) / math.hypot(mid[0] - x, mid[1] - y), y + 0.045 * (mid[1] - y) / math.hypot(mid[0] - x, mid[1] - y)) for x, y in line]
    low, high = [bm.verts.new((x, y, 0)) for x, y in line], [bm.verts.new((x, y, GROUND - 0.03)) for x, y in line]
    top = [bm.verts.new((x, y, GROUND)) for x, y in inner]
    ring = [bm.verts.new((CX + HOLE * math.cos(math.tau * i / k), HOLE * math.sin(math.tau * i / k), GROUND)) for i in range(k)]
    sunk = [bm.verts.new((CX + HOLE * math.cos(math.tau * i / k), HOLE * math.sin(math.tau * i / k), 0)) for i in range(k)]
    for i in range(n):
        j, part = (i + 1) % n, "torn" if damaged and i >= 8 else "pad"
        b.face((low[i], low[j], high[j], high[i]), part)
        b.face((high[i], high[j], top[j], top[i]), part)
        b._seam(low[i], low[j])
        b._seam(top[i], top[j])
    for i in range(k):
        j = (i + 1) % k
        b.face((ring[i], ring[j], sunk[j], sunk[i]), "pad")
        b._seam(ring[i], ring[j])
    edges = [bm.edges.get((r[i], r[(i + 1) % len(r)])) for r in (top, ring) for i in range(len(r))]
    for f in [g for g in bmesh.ops.triangle_fill(bm, use_beauty=True, edges=edges)["geom"] if isinstance(g, bmesh.types.BMFace)]:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        f[b.part], f[b._bone], f.smooth = b.ids["pad"], b.bones.index("pad"), True


def plinth(b, damaged):
    """Low step of concrete under the fins, with a gully for the hoses."""
    x0, x1, y0, y1 = -2.53, -0.80, -0.86, 1.27
    line = [(x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    if damaged:
        line = [(-1.42, y0), (x1, y0), (x1, y1), (x0, y1), (-2.40, 0.40), (-2.30, 0.10), (-2.12, -0.02), (-2.05, -0.24), (-1.84, -0.30), (-1.80, -0.56), (-1.60, -0.62)]
    with solid(b):
        b.loft([[(x, y, GROUND - 0.03) for x, y in line], [(x, y, GROUND + 0.075) for x, y in line]], "plinth")


def facing(f):
    """Degrees between a face of the crater and the middle of the owner's plate, seen from the axis."""
    c = f.calc_center_median()
    return abs(math.degrees(math.atan2(c.y, c.x - CX)) - TEAM_AT)


def crater(b, damaged):
    b.bone = "crater"
    lo, hi = TEAM_AT - TEAM_HALF, TEAM_AT + TEAM_HALF
    first = len(b.bm.faces)
    under = bowl(0.5, -0.03)
    b.lathe((0, 0, 0), [(CRATER + 0.03, 0.03, "dark"), (CRATER + 0.02, 0.115, "dark"), (1.555, 0.14, "dark"), (under[0], under[1], "dark"), (RIM + 0.075, 0.50, "rim"), (RIM + 0.07, 0.575, "rim"),
                        (RIM + 0.03, 0.592, "rim"), (RIM + 0.015, 0.545, "ring"), (RIM - 0.03, RING_Z, "ring"), (WELL + 0.015, RING_LOW, "ring"), (WELL, RING_LOW - 0.03, "well"),
                        (WELL - 0.03, 0.36, "well"), (WELL - 0.10, 0.34, "well"), (WELL - 0.12, FLOOR, "well"), (0.27, FLOOR, "core"), (0.23, 0.27, "core"), (0.13, 0.33, "core"), (0, 0.33, "core")], 40)
    b.bm.faces.ensure_lookup_table()
    # Room for the pit behind the broken plate. They go at the very end: new faces would take their numbers, and kit.solid() counts on the order.
    gone = [f for f in b.bm.faces[first:] if damaged and f[b.part] == b.ids["dark"] and f.calc_center_median().z > 0.14 and facing(f) < 10]
    for a0, a1 in PLATES:
        bowl_plate(b, a0, a1, "gold")
    # A pale strip of light between two of them.
    bowl_plate(b, CELL_AT - 1.15, CELL_AT + 1.15, "cell", 0.06, 0.93, 0.035)
    if damaged:
        half = math.radians(TEAM_HALF)
        outer = [(-half, i / 5) for i in range(5, 0, -1)] + [(-half + 2 * half * i / 3, 0.0) for i in range(3)] + [(half, i / 5) for i in range(5)] + [(half - 2 * half * i / 3, 1.0) for i in range(3)]
        hole = [(-0.115, 0.30), (-0.05, 0.36), (-0.01, 0.20), (0.05, 0.27), (0.085, 0.10), (0.17, 0.17), (0.205, 0.40), (0.165, 0.50), (0.19, 0.66), (0.11, 0.62), (0.075, 0.80), (0.01, 0.62), (-0.05, 0.70),
                (-0.075, 0.55), (-0.15, 0.50)]
        hole = [(u - 0.045, v) for u, v in hole]
        holed(b, lambda u, v, w: on_bowl(TEAM_AT + math.degrees(u), v, 0.085 + w), outer, hole, "team", 0.06, 0.40)
        x, y, z = on_bowl(TEAM_AT, 0.5)
        middle = (x + CX, y, z)
        for (u0, v0), (u1, v1) in zip(outer, outer[1:] + outer[:1]):  # its rim, down into the crater
            p, q = TEAM_AT + math.degrees(u0), TEAM_AT + math.degrees(u1)
            f = b.face([b.bm.verts.new(c) for c in (on_bowl(p, v0, 0.085), on_bowl(q, v1, 0.085), on_bowl(q, v1, -0.03), on_bowl(p, v0, -0.03))], "team")
            f.normal_update()
            c = f.calc_center_median()
            if sum(f.normal[k] * (c[k] - middle[k]) for k in range(3)) < 0:
                f.normal_flip()
        b.beam(on_bowl(TEAM_AT - 6, 0.34, -0.10), on_bowl(TEAM_AT + 9, 0.62, -0.05), 0.085, 0.085, "dark")
    else:
        bowl_plate(b, lo, hi, "team", 0.0, 1.0, 0.085)
    for i, az in enumerate(PORTS):
        with b.at(loc=on_bowl(az, 0.47, 0.03), rot=(0, 42, az)):
            if damaged and i in (0, 1):  # torn off: a socket with a ragged rim
                b.lathe((0, 0, 0), [(0.12, 0.0, "torn"), (0.105, 0.05, "torn"), (0.075, 0.045, "torn"), (0.06, -0.04, "torn"), (0, -0.04, "torn")], 7)
            else:
                b.lathe((0, 0, 0), [(0.125, 0.0, "port"), (0.125, 0.10, "port"), (0.10, 0.17, "port"), (0.065, 0.17, "dark"), (0.055, 0.09, "emitter"), (0, 0.09, "emitter")], 10)
    return gone


def trestle(b, i, y, broken):
    """Two thick legs under one beam, round the foot of a fin; it widens towards the ground."""
    b.bone = f"foot {i}"
    line = [(-2.47, 0.06), (-1.74, 0.06), (-1.68, 0.47), (-1.54, 0.47), (-1.47, 0.06), (-0.92, 0.06), (-0.965, 0.60), (-1.01, 0.665), (-2.13, 0.575), (-2.195, 0.52)]
    if broken:
        line = [(-2.355, 0.31), (-2.24, 0.24), (-2.16, 0.35), (-2.03, 0.27), (-1.92, 0.38), (-1.80, 0.33), (-1.68, 0.47), (-1.54, 0.47), (-1.47, 0.06), (-0.92, 0.06), (-0.965, 0.60), (-1.01, 0.665), (-1.60, 0.615), (-1.69, 0.52),
                (-1.78, 0.56), (-1.86, 0.46), (-1.95, 0.59), (-2.13, 0.575), (-2.195, 0.52)]
    # Broaden the root in both directions. The original sprite shows the side brace entering the gap.
    line = [(-1.65 + 1.075 * (x + 1.65), 0.06 + 1.18 * (z - 0.06)) for x, z in line]
    first = len(b.bm.faces)

    def ring(half, drop):
        out = []
        for x, z in line:
            flare = 0.085 * (0.60 - min(z, 0.60)) / 0.54
            out.append((x, y + math.copysign(abs(half) + flare, half), z - (drop if z > 0.572 else 0)))
        return out

    with solid(b):
        b.loft([ring(-0.31, 0.045), ring(-0.27, 0), ring(0.27, 0), ring(0.31, 0.045)], "team")
    if broken:
        b.bm.faces.ensure_lookup_table()
        for f in b.bm.faces[first:]:
            c = f.calc_center_median()
            f.normal_update()
            if (c.x < -1.72 and c.z < 0.51 and f.normal.z < -0.3) or (-1.97 < c.x < -1.62 and c.z < 0.78 and f.normal.z > 0.2):
                f[b.part] = b.ids["torn"]


def fin(b, i, y):
    b.bone = f"fin {i}"
    with solid(b):
        b.loft([[(u, v, w) for u, w in FIN] for v in (y - 0.21, y + 0.21)], "fin")
    x, _, z = LAMPS[i]
    b.lathe((x, y - 0.10, z), [(0.070, -0.06, "steel"), (0.070, 0.02, "steel"), (0.052, 0.025, "lamp"), (0.045, 0.075, "lamp"), (0, 0.10, "lamp")], 10)


def along(p, q, s, up=0.0):
    """Point between two joints of the arm, up above their line."""
    dx, dz = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dz)
    return p[0] + dx * s - dz / d * up, p[1] + dz * s + dx / d * up


def machine(b):
    """What stands between the fins and carries the arm."""
    y = (FIN_Y[0] + FIN_Y[1]) / 2
    b.bone = "house"
    bevelled(b, [(-2.05, 0.06), (-1.26, 0.06), (-1.18, 0.87), (-1.38, 1.32), (-2.00, 1.32), (-2.14, 1.08)], "y", y - 0.335, y + 0.335, "house", 0.045, 0.045)
    # Shoulder drum and end bearings, the visible pivot of the arm.
    with b.at(loc=(SHOULDER[0], y, SHOULDER[1]), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0, -0.37, "steel"), (0.17, -0.37, "steel"), (0.17, -0.29, "steel"), (0.275, -0.255, "dark"),
                            (0.275, 0.255, "steel"), (0.17, 0.29, "steel"), (0.17, 0.37, "steel"), (0, 0.37, "steel")], 12)
    b.bone = "arm"
    for start, end, width, tall, part in ((-0.06, 0.61, 0.21, 0.19, "steel"), (0.565, 1.0, 0.16, 0.13, "arm")):
        pts = [along(SHOULDER, ELBOW, s, u) for s, u in ((start, -tall), (end, -tall * 0.83), (end, tall * 0.83), (start, tall))]
        bevelled(b, pts, "y", ARM_Y - width, ARM_Y + width, part, 0.035, 0.03)
    # Both jacks reach from the shoulder to the elbow, with their rods seated in the sleeves.
    for side in (-1, 1):
        v = ARM_Y + side * 0.235
        def pin(s):
            px, pz = along(SHOULDER, ELBOW, s, -0.265 + 0.24 * s)
            return px, v, pz
        b.tube([pin(0.01), pin(0.52)], 0.075, 8, "dark", cap=True)
        b.tube([pin(0.49), pin(0.91)], 0.046, 8, "steel", cap=True)


def head(b):
    """Elbow, the fork that hangs from it and the bent plate that grips the cap."""
    from asset_lib import rect

    b.bone = "head"
    ex, ez = ELBOW
    bevelled(b, [(ex - 0.40, ez - 0.20), (ex - 0.08, ez - 0.30), (ex + 0.24, ez - 0.22), (ex + 0.31, ez - 0.02), (ex + 0.10, ez + 0.26), (ex - 0.10, ez + 0.27), (ex - 0.42, ez + 0.03)], "y", ARM_Y - 0.27, ARM_Y + 0.27,
             "arm", 0.045, 0.04)
    for s in (-1, 1):
        y = ARM_Y + s * 0.165
        bevelled(b, [(ex + 0.02, ez - 0.16), (0.44, 2.02), (0.60, 2.02), (0.56, 2.17), (ex + 0.22, ez + 0.02)], "y", y - 0.065, y + 0.065, "steel", 0.015, 0.015)
    bevelled(b, [(0.34, 2.025), (0.72, 2.025), (0.72, 2.265), (0.61, 2.31), (0.41, 2.31), (0.34, 2.20)], "y", ARM_Y - 0.255, ARM_Y + 0.235, "arm", 0.035, 0.03)
    # The small bent hand grips the crown, leaving the round shoulder visible.
    rings = [rect(CX, 0, z, hx, hy, c) for z, hx, hy, c in ((1.99, 0.54, 0.48, 0.075), (2.065, 0.54, 0.48, 0.075), (2.295, 0.32, 0.28, 0.04))]
    b.loft(rings, "hood")
    b.bone = "cap"
    # The widest part is the lower lip. An inward return leads up into the emitter underneath.
    b.lathe((CX, 0, CAP), [(0, 0.025, "emitter"), (0.415, 0.025, "dark"), (0.765, -0.025, "steel"), (0.91, -0.025, "cap"),
                           (0.95, 0.045, "cap"), (0.92, 0.20, "cap"), (0.868, 0.355, "cap"), (0.705, 0.475, "cap"),
                           (0.48, 0.565, "cap"), (0.28, 0.595, "cap"), (0, 0.595, "cap")], 28)


def body(b, damaged):
    pad(b, damaged)
    with b.at(loc=(CX, 0, 0)):
        gone = crater(b, damaged)
    plinth(b, damaged)
    for i in (0, 1):
        fin(b, i, FIN_Y[i])
        trestle(b, i, TRESTLE_Y[i], damaged and i == 0)
    machine(b)
    head(b)
    b.bone = "hoses"
    for y in (0.07, 0.29):
        b.tube([(-1.30, y, 0.42), (-1.02, y, 0.34), (-0.84, y, 0.20), (-0.62, y, 0.17), (-0.44, y, 0.20)], 0.075, 8, "dark")
    b.bone = "brace"
    # A low boxed buttress seats against the saddle. The exposed end is flat steel.
    if damaged:
        bevelled(b, [(-1.51, 0.065), (-1.00, 0.065), (-1.02, 0.15), (-1.19, 0.125), (-1.30, 0.19), (-1.51, 0.17)], "x", -1.82, -1.405, "torn", 0.015, 0.015)
    else:
        bevelled(b, [(-1.51, 0.065), (-0.56, 0.065), (-0.56, 0.47), (-0.86, 0.47), (-1.51, 0.32)], "x", -1.82, -1.405, "steel", 0.025, 0.025)
        # The dark upright runs from the buttress back into the outer fin.
        b.tube([(-1.49, -0.795, 0.44), (-1.49, -0.795, 0.795), (-1.49, -0.70, 0.875), (-1.49, -0.43, 0.875)], 0.043, 6, "dark")
    if damaged:
        b.bone = "pad"
        for x, y, s, yaw, part in ((-2.24, -0.86, 0.17, 25, "team"), (-1.98, -0.98, 0.11, 60, "team"), (-2.02, -1.52, 0.10, 15, "torn"), (-2.40, 0.12, 0.13, 40, "pad"), (-2.52, -0.44, 0.15, 20, "pad"),
                                   (-2.50, -1.20, 0.10, 65, "pad"), (0.72, -1.82, 0.12, 30, "team"), (1.08, -1.88, 0.08, 10, "torn"), (-0.10, -1.36, 0.09, 45, "port")):
            z = 0.0 if x < -2.3 else GROUND
            b.box((x, y, z + s * 0.24), (s, s * 0.75, s * 0.6), part, yaw=yaw, taper=s * 0.17)
    if gone:
        import bmesh

        bmesh.ops.delete(b.bm, geom=gone, context="FACES")


# --- Lightning: 16 pictures of 1.8 ticks. In every other one it strikes, in between the ring lights up blue and the well lies dark.

SHOTS, FLASHES = 2, 8


def stroke(b, line, wide, sides):
    """A bolt of white light in a blue rim: the rim is a wider tube turned inside out, of which only the far side is drawn."""
    first = len(b.bm.faces)
    b.tube(line, [w * 1.55 + 0.007 for w in wide], sides, "aura")
    b.bm.faces.ensure_lookup_table()
    for f in b.bm.faces[first:]:
        f.normal_flip()
    b.tube(line, wide, sides, "bolt")


def plasma(b):
    rng = random.Random(33)
    for i in range(SHOTS):
        b.bone = f"shot {i}"
        turn = math.tau * i * 3 / SHOTS + 0.4 * i
        for k in range(7):
            # Two thick strokes from the core up into the cap, thinner ones from the wall of the well, and two that crawl over the ring.
            a = turn + math.tau * k / 7 + rng.uniform(-0.3, 0.3)
            if k < 2:
                p, q = (0.10 * math.cos(a), 0.10 * math.sin(a), 0.30), (0.34 * math.cos(a + 1), 0.34 * math.sin(a + 1), CAP + 0.02)
                wide = 0.060
            elif k < 5:
                r = rng.uniform(0.38, 0.56)
                p, q = (r * math.cos(a), r * math.sin(a), FLOOR + 0.02), (0.62 * r * math.cos(a + 0.7), 0.62 * r * math.sin(a + 0.7), mix(0.95, CAP + 0.02, rng.random()))
                wide = 0.036
            else:
                p, q = (0.20 * math.cos(a), 0.20 * math.sin(a), 0.28), (0.98 * math.cos(a + 0.5), 0.98 * math.sin(a + 0.5), RING_Z + 0.02)
                wide = 0.028
            n = 6
            line = [[mix(p[j], q[j], s / n) + (rng.uniform(-0.095, 0.095) if 0 < s < n else 0) for j in range(3)] for s in range(n + 1)]
            if k >= 5:
                for s in range(n + 1):
                    line[s][2] += 0.30 * math.sin(math.pi * s / n)
            stroke(b, line, [wide * w for w in (0.7, 1, 0.8, 1, 0.75, 0.6, 0.25)], 4 if k < 2 else 3)
            at = line[3]
            c = rng.uniform(0, math.tau)
            fork = [at, [at[0] + 0.12 * math.cos(c), at[1] + 0.12 * math.sin(c), at[2] + 0.12], [at[0] + 0.20 * math.cos(c + 0.8), at[1] + 0.20 * math.sin(c + 0.8), at[2] + rng.uniform(0.18, 0.34)]]
            stroke(b, fork, [0.55 * wide, 0.45 * wide, 0.12 * wide], 3)
        # Knots of light where the strokes meet below the cap, as in the sprite.
        for k in range(3):
            a, r, z, size = rng.uniform(0, math.tau), rng.uniform(0.05, 0.30), rng.uniform(0.95, 1.42), rng.uniform(0.09, 0.15)
            at = [r * math.cos(a), r * math.sin(a), z]
            ahead = [rng.uniform(-1, 1) * size, rng.uniform(-1, 1) * size, rng.uniform(0.3, 1) * size]
            stroke(b, [[at[j] + ahead[j] * u for j in range(3)] for u in (-1.2, -0.7, 0, 0.7, 1.2)], [0.006, 0.62 * size, 0.85 * size, 0.55 * size, 0.006], 6)
    b.bone = "halo"
    # The halo covers the ring from above between strikes, with its normal towards the sky.
    b.lathe((0, 0, 0.006), [(RIM - 0.03, RING_Z, "halo"), (WELL + 0.015, RING_LOW, "halo"), (WELL - 0.002, RING_LOW - 0.035, "halo"), (WELL - 0.03, 0.36, "halo")], 40)


def burn(t):
    beat = int(t * 2 * FLASHES + 1e-6) % (2 * FLASHES)
    # Alternate two meshes, turning each to its next angle only while it is hidden.
    out = {}
    for i in range(SHOTS):
        cycle = (beat // 2 - i) % FLASHES
        yaw = 360 * ((cycle + 1) // SHOTS) / (FLASHES // SHOTS)
        visible = cycle % SHOTS == 0 and beat % 2 == 0
        out[f"shot {i}"] = ((0, 0, 0), (0, 0, yaw), (1, 1, 1) if visible else (0.001,) * 3)
    out["halo"] = ((0, 0, 0 if beat % 2 else -0.05), (0, 0, 0))
    return out


_LIVE = {f"shot {i}": (None, (CX, 0, FLOOR)) for i in range(SHOTS)}
_LIVE["halo"] = (None, (CX, 0, 0))
LOOPS = {"plasma": (_LIVE, {"burn": (1.92, burn)})}


def shape(b, variant):
    if variant == "plasma":
        with b.at(loc=(CX, 0, 0)):
            plasma(b)
        return
    body(b, variant == "damaged")
    # Fins, housing and cap stand bare for a while during the buildup; the skin below the crater shows only through narrow joints.
    prune(b, ("pad", "plinth", "well", "core"), lambda bone, part, n: (bone.startswith("fin") and part == "fin") or (bone, part) == ("crater", "dark") or (bone == "cap" and n.z > 0.2) or (bone == "house" and n.y < -0.5))


def lights(b, damaged):
    for row, (x, y, z) in enumerate(LAMPS):
        b.glow((x + 0.03, y - 0.03, z + 0.05), (0.62, -0.60, 0.50), 0.42, 0.42, row)


# --- Buildup


def keyed(f, table):
    """Value at a frame of the sprite, eased between the entries (frame, value)."""
    if f <= table[0][0]:
        return table[0][1]
    for (f0, v0), (f1, v1) in zip(table, table[1:]):
        if f <= f1:
            return mix(v0, v1, ramp(f, f0, f1, "smooth"))
    return table[-1][1]


GONE = (0, 0, -30.0), 0, (1, 1, 1)


def buildup():
    def grow(start, end, low=0.04, wide=1.0):
        def pose(f):
            if f < start:
                return GONE
            s = ramp(f, start, end, "smooth")
            return (0, 0, 0), 0, (mix(wide, 1, s), mix(wide, 1, s), max(low, s))

        return pose

    (sx, sz), (ex, ez) = SHOULDER, ELBOW
    reach, rest = math.hypot(ex - sx, ez - sz), math.degrees(math.atan2(ez - sz, ex - sx))
    # As in the sprite: folded low between the fins, straight up, over to the right, down onto the crater, and a little up to where it works.
    angle = ((7.0, 92), (10.2, 98), (11.2, 92), (12.5, 66), (13.6, 48), (14.6, 24), (15.4, 13.5), (15.9, 13.5), (17, rest))
    length = ((6.6, 0.12), (7.6, 0.22), (10.2, 0.94), (11.5, 1.0))

    def beam(f):
        if f < 6.6:
            return GONE
        s = keyed(f, length)
        return (0, 0, 0), math.radians(rest - keyed(f, angle)), (s, 1, s)

    def place(f):
        """Way of the elbow, tilt and size of everything that hangs on it."""
        s, a = keyed(f, length), math.radians(keyed(f, angle))
        k = mix(0.25, 1, ramp(f, 6.6, 7.8, "smooth"))
        return (sx + reach * s * math.cos(a) - ex, 0, sz + reach * s * math.sin(a) - ez), math.radians(keyed(f, ((10, 8), (12, -6), (14, 0)))), k

    def headed(f):
        if f < 6.6:
            return GONE
        go, a, k = place(f)
        return go, a, (k, k, k)

    top = (CX, 0, 2.135)

    def capped(f):
        if f < 11.8:
            return GONE
        go, a, _ = place(f)
        dx, dz, s = top[0] - ex, top[2] - ez, mix(0.25, 1, ramp(f, 11.8, 13.6, "smooth"))
        return (go[0] + dx * math.cos(a) + dz * math.sin(a) - dx, 0, go[2] - dx * math.sin(a) + dz * math.cos(a) - dz), a, (mix(0.7, 1, s), mix(0.7, 1, s), s)

    def spread(f):
        if f < 4.6:
            return GONE
        s = mix(0.16, 1, ramp(f, 4.6, 10.4, "smooth"))
        return (0, 0, 0), 0, (s, s, s)

    table = {"pad": Bone((CX * 0.6, 0, 0), disc(0.6, 4.8)), "crater": Bone((CX, 0, 0.02), spread), "hoses": Bone((0, 0, 0), late(0.6, 11, 13)), "brace": Bone((-1.62, -1.26, 0.03), grow(9.1, 11.1)),
             "house": Bone((-1.70, 0.30, 0.03), grow(6.2, 8.8)), "arm": Bone((sx, ARM_Y, sz), beam), "head": Bone((ex, ARM_Y, ez), headed), "cap": Bone(top, capped)}
    for i in (0, 1):
        table[f"foot {i}"] = Bone((-1.70, TRESTLE_Y[i], 0.04), grow(7.8 + 0.4 * i, 9.6 + 0.4 * i, 0.04, 0.85))
        table[f"fin {i}"] = Bone((-1.70, FIN_Y[i], 0.03), grow(4.8 + 0.3 * i, 7.0 + 0.3 * i, 0.06, 0.55))
    return 17, table


# --- Paint

TONES = (("gdi_main", 5, 0.8), ("gdi_brown", 6, 0.9), ("gdi_main", 9, 0.6), ("gdi_dark", 9, 0.7), ("gdi_main", 2, 1.0))  # of the plates of crater: material, L, share of worn patches


def paint(t, variant):
    import numpy as np
    from paint_lib import mix, noise, rgb, stamp, step, text_mask
    from paint_lib import turn as angle

    import materials as m
    import materials_gdi as g

    if variant == "plasma":
        s = t["bolt"]
        t.col[s], t.glow[s], t.rough[s] = rgb(150, 152, 200), rgb(214, 216, 255), 0.4
        s = t["aura"]
        t.col[s], t.glow[s], t.rough[s] = rgb(60, 60, 190), rgb(58, 58, 255), 0.5
        s = t["halo"]
        r = np.hypot(t.p[s, 0] - CX, t.p[s, 1])
        blue = mix(rgb(20, 20, 235), rgb(82, 82, 255), step(WELL + 0.01, WELL + 0.05, r))
        t.col[s], t.glow[s], t.rough[s] = rgb(120, 120, 150), 0.85 * blue, 0.5
        return
    damaged = variant == "damaged"
    p, n = t.p, t.n
    x, y, z = p[:, 0] - CX, p[:, 1], p[:, 2]
    r, az = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    on_it = (r < 1.75) & (z < 0.75) & ~t["pad"]
    # Floors that lie open while it is built, and faces that wait for their neighbours: no baked shade, no ink.
    g.quiet(t, t["pad plinth"])
    s = t["ring well core rim"]
    t.ao[s] = np.maximum(t.ao[s], 0.55)
    s = t["fin"] & (z < 0.75)
    t.ao[s], t.bend[s] = np.maximum(t.ao[s], 0.6), 0
    s = t["cap"] & (z > 1.95)
    t.ao[s], t.bend[s] = np.maximum(t.ao[s], 0.7), 0

    paint_pad(t, x, y, r)

    # Crater: every plate has its own tone, joints, one hatch or grille; dirt has run down from the collar and lies at the foot.
    away = np.interp(z, [q for _, q in BOWL], np.linspace(0, 0.76, len(BOWL)))  # metres up the slope
    for i, (a0, a1) in enumerate(PLATES):
        s = t["gold"] & on_it & (np.abs(angle(az, (a0 + a1) / 2)) < (a1 - a0) / 2 + 1.2)
        name, tone, worn = TONES[i % len(TONES)]
        g.flaked(t, s, name, tone, 31 + i, worn)
        u, v = np.radians(angle(az[s], (a0 + a1) / 2)) * 1.42, away[s]
        wide = math.radians(a1 - a0) * 0.71
        if i in (1, 4, 7):
            m.seam(t, s, v - 0.27, "slab")
            m.seam(t, s, np.where(v > 0.27, u - 0.12 * wide, 9), "slab")
        elif i in (2, 5, 8):
            m.vent(t, s, u, v, (-0.17, 0.15, 0.30, 0.52), 0.035, 0.035)
        elif i in (0, 3, 9):
            m.seam(t, s, v - 0.52, "slab")
        if i in (1, 3, 6):
            m.hatch(t, s, u, v, (-0.62 * wide, -0.10 * wide, 0.36, 0.58) if i == 1 else (-0.20, 0.10, 0.12, 0.36), -5, 0.03, "vehicle")
    s = t["gold"] & on_it
    m.darken(t, s, 11)  # as dark as the sprite
    g.rain_runs(t, s, 0.78 - away[s], 0.75, 71, 0.34, np.stack([1.42 * np.radians(az[s]), 0 * z[s] - 9, away[s]], 1).astype(np.float32))
    low = step(0.26, 0.02, away[s] + 0.24 * (noise(p[s], 5, 4, 72) - 0.5))
    m.smudge(t, s, "mud", 0.66 * low)
    m.smudge(t, s, "soot", 0.52 * step(0.10, 0.0, away[s] + 0.10 * (noise(p[s], 6, 3, 73) - 0.5)))
    m.smudge(t, s, "soot", 0.46 * step(0.66, 0.75, away[s] + 0.12 * (noise(p[s], 7, 3, 74) - 0.5)) * step(0.40, 0.58, noise(p[s], 3.5, 3, 75)))

    m.retint(t, s, turn=5, strong=1.55)  # soot has taken too much of its yellow

    # The owner's colour: clean and bright, with few joints; dust only below.
    s = t["team"]
    m.coat(t, s, "team", -7)
    s = t["team"] & on_it
    u, v = np.radians(angle(az[s], TEAM_AT)) * 1.42, away[s]
    m.seam(t, s, np.where(np.abs(u) < 0.8, v - 0.30, 9), "flap")
    s = t["team"] & ~on_it
    m.seam(t, s, np.where(n[s, 2] > 0.7, x[s] + CX + 1.61, 9), "flap")
    m.smudge(t, t["team"], "mud", 0.55 * step(0.20, 0.07, z[t["team"]] + 0.12 * (noise(p[t["team"]], 6, 4, 76) - 0.5)))
    m.flakes(t, t["team"], k=0.30, size=0.5)

    # Fins: dull flanks with a hatch and the number, the bright slope with two panes of light.
    s = t["fin"]
    slope = s & (n[:, 0] > 0.45)
    g.flaked(t, s & ~slope, "gdi_brown", 9, 51, 1.0)
    g.flaked(t, slope, "gdi_main", 4, 52, 0.7)
    m.retint(t, s, strong=0.80)
    a = SLOPE
    run = (x + CX - FIN[2][0]) * math.cos(a) + (z - FIN[2][1]) * math.sin(a)  # metres up the slope from its foot
    side = np.where(y > 0.3, y - FIN_Y[1], y - FIN_Y[0])
    for v0, v1 in ((0.225, 0.57), (0.865, 1.25)):
        d = m.box(side[slope], run[slope], 0.00, 0.125, v0, v1)
        m.darken(t, slope, 9 * step(-0.035, -0.027, d))
        inside = m.hole(t, slope, side[slope], run[slope], (0.00, 0.125, v0, v1), frame=0, deep=0.02)
        pane = step(0.010, 0.016, d)
        dead = damaged and v0 < 0.5
        lit = pane * (y[slope] > 0.3) if dead else pane
        t.col[slope] = mix(t.col[slope], rgb(150, 150, 176), lit)
        t.glow[slope] = np.maximum(t.glow[slope], rgb(104, 104, 150) * lit[:, None])
    flank = s & (n[:, 1] < -0.8)
    u, v = x[flank] + CX, z[flank]
    hole = m.hole(t, flank, u, v, (-2.175, -1.995, 0.855, 1.02), "machinery", 0.03, 0.035, -8.0, 0.02)
    m.darken(t, flank, 12 * hole * step(-0.1, 0.1, np.sin(math.tau * v / 0.075)))
    for i, y0 in enumerate(FIN_Y):
        one = flank & (np.abs(y - y0 + 0.21) < 0.04)
        mark = stamp(text_mask("03"), 0.5 + (x[one] + CX + 1.715) / 0.245, 0.5 + (z[one] - 0.90) / 0.18)
        t.col[one] = mix(t.col[one], m.P["gap"], mark * (0.60 + 0.32 * step(0.34, 0.46, noise(p[one], 14, 4, 77))))
    g.rain_runs(t, s & ~slope, 1.45 - z[s & ~slope], 0.45, 78, 0.35)

    # Machinery between them, arm, elbow with the owner's stripe over its top and front.
    m.coat(t, t["house"], "steel_dark", -13)
    g.bare_steel(t, t["house"], 61, streak=0.35, dark=0.45)
    m.coat(t, t["arm"], "machinery", 2)
    m.coat(t, t["dark"], "machinery", -11)
    m.coat(t, t["steel"], "steel_dark", 0)
    g.bare_steel(t, t["steel"], 62, streak=0.4, dark=0.5)
    if not damaged:
        brace = t["steel"] & (p[:, 0] < -1.39) & (y < -0.54) & (z < 0.5)
        end = brace & (n[:, 1] < -0.9)
        top = brace & (n[:, 2] > 0.7)
        g.flaked(t, brace & ~end & ~top, "gdi_main", 4, 63, 0.65)
        g.flaked(t, top, "gdi_brown", -3, 64, 0.6)
        m.coat(t, end, "steel_light", 4)
    s = t["house"] & (n[:, 1] < -0.8) & (x + CX < -1.05) & (z > 0.95)
    m.vent(t, s, x[s] + CX, z[s], (-2.05, -1.62, 1.10, 1.42), 0.04, 0.035)
    s = t["house"] & (n[:, 0] > 0.5) & (x + CX > -1.45)
    m.vent(t, s, y[s], z[s], (0.05, 0.53, 0.88, 1.10), 0.035, 0.035)
    s = t["arm"] & (z > 2.0) & (x + CX < 0.25) & (x + CX > -0.62)
    dirs = (n[s, 2] > 0.35) | (n[s, 0] > 0.6)
    band = step(0.145, 0.135, np.abs(y[s] - ARM_Y)) * dirs * step(-0.56, -0.53, x[s] + CX)
    cheek = (np.abs(n[s, 1]) > 0.92) & ((np.abs(x[s] + CX - ELBOW[0]) + np.abs(z[s] - ELBOW[1])) < 0.14)
    one = g.only(t, s, (band > 0.5) | cheek)
    m.coat(t, one, "team", -7)

    # Cap: ribs all round, knit by rain and rust; the bent plate is bare grey steel with a fold and few bolts.
    s = t["cap"]
    m.coat(t, s, "gdi_main", -3, 5)
    m.smudge(t, s, "gdi_brown", 0.70 * step(0.46, 0.62, noise(p[s], 3.2, 4, 80)))
    rib = 0.5 + 0.5 * np.cos(np.radians(az[s]) * 40)
    tall = step(CAP + 0.02, CAP + 0.10, z[s]) * step(0.45, 0.68, r[s])
    m.darken(t, s, (9 * step(0.62, 0.25, rib) - 2) * tall)
    t.h[s] += 0.016 * rib * tall
    g.hull_wear(t, s, 81, 0 * z[s] + 0.5, 0.8)
    m.smudge(t, s, "soot", 0.62 * step(CAP + 0.13, CAP + 0.02, z[s] + 0.05 * (noise(p[s], 6, 3, 82) - 0.5)))
    m.retint(t, s, turn=7)
    s = t["hood"]
    m.coat(t, s, "steel_dark", -15)
    g.bare_steel(t, s, 63, streak=0.35, dark=0.55)
    m.smudge(t, s, "gdi_brown", 0.30 * step(0.54, 0.68, noise(p[s], 4.0, 4, 83)))
    top = s & (n[:, 2] > 0.6)
    m.seam(t, top, x[top] - 0.02, "vehicle")
    m.seam(t, top, np.where(x[top] > 0.02, y[top] - 0.10, 9), "vehicle")

    # Ring, collar and well.
    s = t["rim"]
    m.coat(t, s, "steel_dark", -8)
    g.bare_steel(t, s, 64, streak=0.3, dark=0.4)
    s = t["ring"]
    m.coat(t, s, "steel", 4)
    m.retint(t, s, to=(288, 9))
    m.smudge(t, s, "soot", 0.34 * step(0.52, 0.68, noise(p[s], 4.5, 4, 84)))
    joint = np.min([np.abs(angle(az[s], a)) for a in (-150, -112, -58, -20, 35, 80, 128, 170)], axis=0) * math.radians(1) * r[s]
    m.seam(t, s, joint, "vehicle")
    t.glow[s] = rgb(34, 34, 54) * step(0.01, 0.03, joint)[:, None]
    s = t["well"]
    m.coat(t, s, "steel_dark", -26)
    floor = z[s] < FLOOR + 0.01
    m.darken(t, s, 15 * step(0.6, 0.9, np.cos(np.radians(az[s]) * 24)) * np.where(floor, step(0.52, 0.48, r[s]), step(FLOOR + 0.02, FLOOR + 0.05, z[s])))
    s = t["core"]
    m.coat(t, s, "steel_dark", -6)
    m.darken(t, s, 20 * step(0.2, 0.5, np.cos(math.tau * z[s] / 0.05)) * (z[s] < 0.31))
    t.glow[s] = rgb(110, 110, 230) * step(0.12, 0.05, r[s])[:, None]

    # Ports of bare steel, lamps, light.
    s = t["port"]
    m.coat(t, s, "steel", 0)
    g.bare_steel(t, s, 65, streak=0.3, dark=0.4)
    s = t["cell"]
    t.col[s], t.rough[s], t.glow[s] = rgb(150, 150, 176), 0.3, rgb(104, 104, 158)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(170, 172, 190), rgb(60, 62, 84), 0.25
    s = t["emitter"]
    t.col[s], t.glow[s], t.rough[s] = rgb(130, 130, 170), rgb(92, 92, 190), 0.3
    s = t["torn inner"]
    m.coat(t, s, "machinery", -4)
    m.smudge(t, s, "rust", 0.22 * step(0.50, 0.66, noise(p[s], 9, 4, 9)))

    paint_ends(t, x, y, z, r, damaged)


def bowl_depth(r, z):
    """Roughly how far a point lies below the outside of the crater."""
    import numpy as np

    return np.min([np.hypot(r - a, z - c) for a, c in (bowl(i / 24, 0.09) for i in range(25))], axis=0)


def paint_pad(t, x, y, r):
    """Dusty, oily concrete, dark as in the sprite: ochre earth has blown over it, soot lies round the crater, oil under the machine."""
    import numpy as np
    from paint_lib import noise, step

    import materials as m
    import materials_gdi as g

    def near_of(r):
        return r - CRATER - 0.05

    s = t["plinth"]
    m.concrete(t, s)
    m.darken(t, s, 30)
    m.smudge(t, s, "soot", 0.45 * step(0.46, 0.62, noise(t.p[s], 3.2, 4, 98)))
    m.smudge(t, s, "stain", 0.40 * step(0.50, 0.64, noise(t.p[s], 4.0, 4, 99)))
    s = t["pad"]
    p = t.p[s]
    m.concrete(t, s, None)
    m.retint(t, s, strong=0.75)
    m.darken(t, s, 23)
    m.darken(t, s, 16 * (noise(p, 1.3, 5, 89) - 0.5) + 9 * (noise(p, 5.0, 4, 88) - 0.5))
    q = p * np.array((0.6, 1.5, 1), np.float32)
    # Ochre earth blown over it in drifts, thickest along the edge; darker damp fields; crumbs of gravel.
    rim = np.minimum.reduce([p[:, 0] + 2.58, 2.95 - p[:, 0], 2.02 - p[:, 1], p[:, 1] + 2.02])
    m.smudge(t, s, "stain", 0.50 * step(0.47, 0.60, noise(q, 1.9, 5, 90) + 0.08 * step(0.6, 0.0, rim)))
    m.smudge(t, s, "mud", 0.62 * step(0.51, 0.62, noise(q + 7, 2.1, 5, 91)))
    m.smudge(t, s, "stain", 0.40 * step(0.55, 0.64, noise(p, 9.0, 4, 92)))
    m.smudge(t, s, "soot", 0.42 * step(0.54, 0.66, noise(q + 3, 2.7, 5, 85)))
    m.darken(t, s, 9 * (noise(p, 28, 3, 84) - 0.5))
    w, much = g.spots(t, s, 150, (0.006, 0.022), 87, 0.75)
    t.col[s] = m.mix(t.col[s], m.shade(t.col[s], -15.0), 0.8 * w * (0.4 + 0.6 * much))
    near = near_of(r[s])
    m.smudge(t, s, "soot", 0.70 * step(0.34, -0.02, near + 0.46 * (noise(p, 3.6, 4, 93) - 0.45)) * (near > -0.12))
    for cx, cy, size, k in ((-1.72, 0.28, 1.05, 0.42), (-1.25, -1.02, 0.40, 0.70), (-0.42, -1.52, 0.24, 0.62), (-2.10, -0.92, 0.20, 0.55), (1.60, -1.86, 0.22, 0.5)):
        d = np.hypot(p[:, 0] - cx, p[:, 1] - cy) / size + 0.9 * (noise(p, 4.5, 4, 94) - 0.5)
        m.smudge(t, s, "soot", k * step(1.0, 0.45, d) * (near > 0))
    m.retint(t, s, strong=0.85)
    # A line in the owner's colour along the far edge, as in the sprite.
    line = m.box(p[:, 0], p[:, 1], 0.32, 1.80, 1.83, 1.90) * (t.n[s, 2] > 0.9)
    m.coat(t, g.only(t, s, line > 0), "team", -7)


def paint_ends(t, x, y, z, r, damaged):
    """Chips, dirt in the corners, ink; at last the wounds."""
    import numpy as np
    from paint_lib import fractures, noise, step
    from scipy.spatial import cKDTree

    import materials as m
    import materials_gdi as g

    lights = t["lamp emitter cell ring core"]
    paint_ = t["gold fin cap"]
    metal = t["house arm steel hood port rim dark"]
    m.rubbed(t, t["arm house"])
    g.nicks(t, paint_ | t["team"], 95, 0.8)
    m.grime(t, paint_, 0.45)
    m.contact(t, paint_ | metal, 0.40)
    m.finish(t, paint_ | metal | t["well"], 0.45)
    s = t["team"]
    m.finish(t, s, 0.3)
    m.darken(t, s, -4)
    t.metal[paint_ | metal | s | t["pad plinth well"]] = np.minimum(t.metal[paint_ | metal | s | t["pad plinth well"]], 0.3)
    g.black_openings(t, paint_)
    if not damaged:
        return
    p = t.p
    d = np.minimum(cKDTree(p[t["torn"]][::4]).query(p, distance_upper_bound=0.6, workers=8)[0], 9)
    s = ~lights & ~t["torn inner"]
    near = step(0.36, 0.08, d + 0.25 * (noise(p, 3.0, 3, 96) - 0.5))
    m.cracks(t, s, (fractures(p * 1.0) * near)[s])
    m.wounds(t, s, d[s] * 1.6 + 0.045)
    # Burnt ground below the broken leg.
    s = t["pad"]
    burn_ = np.hypot(p[s, 0] + 2.05, p[s, 1] + 0.95)
    m.smudge(t, s, "soot", 0.70 * step(0.75, 0.25, burn_ + 0.5 * (noise(p[s], 4, 4, 97) - 0.5)))
    # Deep inside it is black, the broken edge is lighter.
    s = t["torn"]
    m.darken(t, s, 20 * step(0.05, 0.14, np.where(r[s] < 1.75, bowl_depth(r[s], z[s]), 0)))
    t.metal[s] = 0
