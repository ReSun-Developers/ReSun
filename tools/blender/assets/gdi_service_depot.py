"""GDI Service Depot (GADEPT), 3x3 cells: a flat eight-sided plate to drive on, 5 cm high, and behind its -X edge the
machine: a low deck in the owner's colour, a ribbed drum with two hoops, and the hood that covered it, tipped open.

Every place was measured in the original sprites (GADEPT, GADEPTBB and the animations). What moves there:
  GADEPT_A  always: lamps along the lines of the plate           -> lights()
  GADEPT_B  always: the lens of the drum flares up and fades     -> lights()
  GADEPT_C  a vehicle is repaired: hatch, arm, welding, back     -> variant "arm", clips "extend", "work", "retract"
  GADEPT_D  a vehicle is repaired: the whole floor flashes       -> variant "floor_lights", clip "flash"
The arm carries the leaves of the hatch: it is always shown and rests at the first frame of "extend"."""
import math
import random

from buildup_poses import Bone, late, ramp
from gdi_component_tower import concrete, dirt, grooves, plaster, prune, solid, torn, wounds
from gdi_silo import hole

NAME = "gdi_service_depot"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_service_depot_art.tres"
SIZE = {"": 2048, "damaged": 2048, "arm": 512, "floor_lights": 1024}
VARIANTS = ("", "damaged", "arm", "floor_lights")
PARTS = ["rim", "disc", "deck", "team", "gold", "steel", "bright", "dark", "drum", "lens", "wing", "lip", "back", "rust", "hose", "lattice", "tool", "joint", "leaf", "spark", "lamp", "inside", "torn"]
PARTS += [f"flash_{i}" for i in range(6)]
BEVEL = 0.012
# 28 ticks: the drum flares once, the lamps of the plate run three rounds (GADEPT_A: 5 frames of 2 ticks, GADEPT_B: 7 of 4).
CHASE = {"seconds": 28 / 15, "steps": 14, "row_delay": 1, "warm": (0.95, 0.85, 0.55), "pale": (0.95, 0.9, 0.75), "flare": (0.75, 0.72, 0.65), "deep": (0.45, 0.42, 0.4)}
# The floor while it repairs, GADEPT_D: 7 frames of 2 ticks. Dark, then white, then lilac and fainter with every frame.
FLOOR_SECONDS = 14 / 15
FLASH = (1.0, 0.80, 0.58, 0.40, 0.25, 0.12)

A, C = 2.08, 0.87  # the plate: half its width, and half the length of a side
PLATE = [(-C, -A), (C, -A), (A, -C), (A, C), (C, A), (-C, A), (-A, C), (-A, -C)]
RING = 1.70
FLOOR = 0.05
DRUM, DR = (-2.02, 0.49), 0.285  # x and height of its axis, which runs along Y, and its radius
ENDS = (-0.66, 0.24)
GAP = (-0.385, -0.015)  # between the hoops: here the hatch is
HATCH = (46, 134)  # its edges, in degrees from +X upwards
# The hood: back, panel and front edge (x); ends of the panel and of the hood (y); heights.
XB, XP, XR = -2.97, -2.66, -2.40
YP, YR = (-0.85, 0.44), (-1.13, 0.69)
Z0, ZP, ZR, ZB = 0.13, 1.17, 1.56, 1.00
# Lines let into the plate with a lamp every 1/6 m: first lamp, direction, the frame of GADEPT_A that lights each one.
P = 0.167
LINES = (((0.01, 0.55), (0, 1), (0, 0, 0, 0, 2, 2, 2)), ((-0.32, 0.19), (1, 0), (1, 1, 1, 1, 1, 2, 2, 2, 2)), ((0.51, -1.45), (0, 1), (1, 1, 1, 1, 1, 2, 2, 4)), ((0.51, -0.13), (1, 0), (4, 3, 3, 0, 0)),
         ((0.50, 0.52), (1, 0), (2, 2, 2, 2, 2, 2, 2)), ((0.50, 0.86), (1, 0), (3, 3, 2, 2, 2, 3)), ((0.78, -0.35), (1, 0), (4, 4, 0, 0, 0)), ((0.78, -0.54), (1, 0), (4, 4, 1, 1, 1)),
         ((-0.27, -0.40), (1, 0), (0, 0, 0)), ((-0.27, -0.91), (1, 0), (3, 3, 3)))


def scaled(k, z, dx=0.0):
    return [(x * k + dx, y * k, z) for x, y in PLATE]


def plate(b):
    b.bone = "plate"
    # A wide, shallow slope all around, a dark joint, the disc.
    b.loft([scaled(1.0, 0.0), scaled(0.998, 0.018), scaled(0.955, FLOOR), scaled(0.900, FLOOR), scaled(0.897, FLOOR - 0.012)], ["rim", "rim", "rim", "dark"], floor=False, cap=False)
    b.loft([scaled(0.893, FLOOR - 0.012), scaled(0.890, FLOOR)], "rim", floor=False, cap=False)
    from gdi_helipad import ringed

    b.bone = "disc"
    k = 0.890
    ringed(b, [(x * k, y * k) for x, y in PLATE], (0, 0), RING + 0.10, FLOOR, "rim", 32)
    b.lathe((0, 0, 0), [(RING + 0.10, FLOOR, "disc"), (0.9, FLOOR, "disc"), (0.0, FLOOR, "disc")], 36)


def deck(b):
    """Low deck under the machine with sloping noses towards the plate."""
    b.bone = "deck"
    foot = [(-2.98, -1.24), (-1.60, -1.24), (-1.42, -1.02), (-1.42, 0.94), (-1.60, 1.16), (-2.98, 1.16)]
    top = [(-2.98, -1.12), (-1.76, -1.12), (-1.66, -0.98), (-1.66, 0.90), (-1.76, 1.04), (-2.98, 1.04)]
    with solid(b):
        b.loft([[(x, y, 0.0) for x, y in foot], [(x, y, 0.045) for x, y in foot], [(x, y, Z0) for x, y in top]], "team")
    x, (y0, y1) = DRUM[0], ENDS
    # Cradle of the drum: a step, two saddles, and the block under the lens.
    b.box((x, (y0 + y1) / 2, 0.17), (0.92, y1 - y0 + 0.10, 0.09), "gold", taper=0.03)
    for y in (y0 + 0.11, y1 - 0.02):
        b.box((x, y, 0.27), (0.56, 0.13, 0.18), "team", taper=0.03)
    with solid(b):
        b.prism([(x - 0.30, y0 - 0.26, Z0), (x + 0.30, y0 - 0.26, Z0), (x + 0.30, y0 - 0.02, Z0), (x - 0.30, y0 - 0.02, Z0)],
                [(x - 0.24, y0 - 0.16, 0.215), (x + 0.24, y0 - 0.16, 0.215), (x + 0.24, y0 - 0.02, 0.215), (x - 0.24, y0 - 0.02, 0.215)], "team")
    # Tread plates to both sides, lamps on the corners of the deck.
    b.box((-1.90, -1.02, 0.14), (0.40, 0.16, 0.025), "deck", taper=0.008)
    b.box((-1.76, 0.42, 0.14), (0.12, 0.44, 0.025), "deck", taper=0.008)
    b.box((-1.80, -0.80, 0.155), (0.13, 0.13, 0.05), "lamp", taper=0.02)
    # Pump block at the far end with a sloping face and a grille.
    with solid(b):
        b.prism([(-2.24, 0.62, Z0), (-1.76, 0.62, Z0), (-1.70, 0.90, Z0), (-1.76, 0.98, Z0), (-2.24, 0.98, Z0)],
                [(-2.18, 0.68, 0.36), (-1.92, 0.68, 0.36), (-1.88, 0.88, 0.33), (-1.92, 0.92, 0.33), (-2.18, 0.92, 0.36)], "gold")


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
    """Fat white pipe that bends over the drum and goes down into a collar on both sides."""
    x, h = DRUM
    thick, r = 0.080, DR + 0.085
    line = [(x + r * math.cos(math.pi * k / 10), y, h + r * math.sin(math.pi * k / 10)) for k in range(11)]
    line = [(x + r, y, 0.18)] + line + [(x - r, y, 0.18)]
    if broken:
        line = line[5:]
    b.tube(line, thick, 10, "bright", cap=broken)
    for s in (-1, 1):
        b.lathe((x + s * r, y, Z0), [(0.125, 0.0, "steel"), (0.125, 0.06, "steel"), (0.105, 0.09, "steel"), (0.105, 0.14, "steel"), (0.07, 0.14, "steel")], 10)
    if broken:
        # The end that came off stands askew in its collar, open at the top.
        b.tube([(x + r, y, 0.20), (x + r + 0.03, y + 0.02, 0.38), (x + r + 0.10, y + 0.05, 0.60)], thick, 10, "bright")
        b.tube([(x + r + 0.095, y + 0.047, 0.585), (x + r + 0.092, y + 0.046, 0.575)], thick * 0.97, 10, "inside", cap=True)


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
    b.tube([(x + 0.05, y1 - 0.02, h + 0.07), (x + 0.07, y1 + 0.16, h + 0.10), (x + 0.10, y1 + 0.30, h - 0.04), (x + 0.08, y1 + 0.42, 0.32)], 0.050, 7, "hose")
    if damaged:
        b.tube([(x - 0.12, y1 - 0.02, h), (x - 0.13, y1 + 0.10, h + 0.04), (x - 0.10, y1 + 0.20, h + 0.13)], 0.045, 7, "hose", cap=True)
    else:
        b.tube([(x - 0.12, y1 - 0.02, h), (x - 0.15, y1 + 0.12, h), (x - 0.18, y1 + 0.20, h - 0.10), (x - 0.20, y1 + 0.24, 0.14)], 0.045, 7, "hose")
    b.tube([(x + 0.18, y1 - 0.02, h - 0.12), (x + 0.22, y1 + 0.14, h - 0.16), (x + 0.20, y1 + 0.26, 0.15)], 0.035, 6, "hose")
    # Motor behind it: finned cylinder on a block, with a small red lamp on its gauge.
    mx, my = -2.20, 0.52
    b.box((mx, my, 0.22), (0.30, 0.26, 0.19), "dark", taper=0.02)
    b.lathe((mx, my, 0.31), [(0.115, 0.0, "steel"), (0.115, 0.05, "dark"), (0.095, 0.05, "dark"), (0.095, 0.09, "steel"), (0.115, 0.09, "steel"), (0.115, 0.14, "dark"), (0.095, 0.14, "dark"), (0.095, 0.18, "steel"), (0.115, 0.18, "steel"), (0.115, 0.22, "steel"), (0.07, 0.25, "steel"), (0.0, 0.25, "steel")], 12)
    b.box((mx + 0.19, my + 0.02, 0.40), (0.09, 0.10, 0.10), "dark", taper=0.012)
    # Cable from the foot of the hood's panel to the hinge.
    b.tube([(-2.52, -0.40, 0.20), (-2.50, -0.72, 0.17), (-2.48, -0.92, 0.20), (-2.50, -1.05, 0.32)], 0.050, 7, "hose")


def post(b, x, y, z0, z1, wide, part):
    b.box((x, y, (z0 + z1) / 2), (wide, wide, z1 - z0), part, floor=True)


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
        for q, part in (((a, c, c1, a1), "wing"), ((c, d, d1, c1), "team"), ((d, e, e1, d1), "wing"), ((c1, d1, e1, a1), "lip"), ((a1, e1, f1, f0), "dark"), ((f0, f1, g1, g0), "back"),
                        ((g0, g1, h1, h0), "back"), ((h0, a, a1, f0, g0), "wing"), ((e, h1, g1, f1, e1), "wing"), ((a, h0, h1, e, d, c), "dark")):
            b.face(q, part)
        for q in ((a, c, d, e), (a1, c1, d1, e1), (f0, f1), (g0, g1), (h0, h1)):
            for m, n in zip(q, q[1:]):
                b._seam(m, n)
        for m, n in ((a, a1), (c, c1), (d, d1), (e, e1), (a1, f0), (e1, f1), (f0, g0), (f1, g1), (g0, h0), (g1, h1), (a, h0), (e, h1), (a1, e1)):
            b._seam(m, n)
    # Frames in the owner's colour: posts beside the panel, along the slanting edges, and the bands across the cheeks.
    out = 0.012
    for s, p, r in ((-1, p0, r0), (1, p1, r1)):
        lost = damaged and s > 0
        post(b, XP + 0.01, p, Z0, ZP + 0.01, 0.055, "team")
        b.beam((XP + 0.015, p, ZP - 0.005), (XR, r, ZR - 0.055), 0.050, 0.050, "team")
        post(b, XR, r, Z0, 0.62 if lost else ZR - 0.03, 0.045, "dark")
        if not lost:
            b.beam((XP + 0.02, p + s * 0.01, 0.74), (XR, r - s * 0.015, 0.74), 0.030, 0.050, "team")
        b.beam((XR - 0.01, r + s * out, ZR - 0.035), (XB, r + s * out, ZB - 0.035), 0.050, 0.060, "team")
        post(b, XB + 0.02, r + s * out, Z0, ZB - 0.02, 0.050, "team")
        if not lost:
            b.beam((XR, r + s * out, 0.60), (XB + 0.03, r + s * out, 0.60), 0.035, 0.050, "team")
        # Hinge block with its ball on top.
        b.bone = "deck"
        m = s * 1.06 if s < 0 else 0.86
        with solid(b):
            b.prism([(-2.94, m - 0.24, 0.0), (-2.30, m - 0.24, 0.0), (-2.30, m + 0.24, 0.0), (-2.94, m + 0.24, 0.0)],
                    [(-2.86, m - 0.17, 0.30), (-2.46, m - 0.17, 0.25), (-2.46, m + 0.17, 0.25), (-2.86, m + 0.17, 0.30)], "rust")
        b.lathe((-2.56, m + s * 0.06, 0.25), [(0.105, 0.0, "bright"), (0.105, 0.06, "bright"), (0.070, 0.12, "bright"), (0.0, 0.135, "bright")], 10)
        b.bone = "screen"
    # Sill with a row of bolts, two stiffeners on the panel, ribs on the back.
    b.box((XP + 0.045, (p0 + p1) / 2, Z0 + 0.07), (0.11, p1 - p0 - 0.05, 0.16), "dark", taper=0.02)
    for y in (-0.42, 0.01):
        post(b, XP + 0.004, y, 0.30, ZP - 0.03, 0.036, "gold")
    truss = [(r0, Z0 + 0.03, -0.66, ZB - 0.04), (-0.66, ZB - 0.04, -0.205, Z0 + 0.03), (-0.205, Z0 + 0.03, 0.25, ZB - 0.04), (0.25, ZB - 0.04, r1, Z0 + 0.03)]
    for ya, za, yb, zb in truss:
        b.beam((XB, ya, za), (XB, yb, zb), 0.05, 0.05, "team")
    b.beam((XB, r0, ZB - 0.02), (XB, r1, ZB - 0.02), 0.055, 0.055, "team")
    b.beam((XB, r0, Z0 + 0.02), (XB, r1, Z0 + 0.02), 0.055, 0.055, "team")
    for y in (-0.66, -0.205, 0.25):
        b.beam((XB + 0.01, y, ZB), (XR - 0.04, y, ZR - 0.02), 0.05, 0.04, "team")
    if damaged:
        with solid(b):
            b.loft([[(XB + 0.06, r0 + 0.10, z), (XP - 0.06, r0 + 0.10, z), (XP - 0.03, r1 - 0.08, z), (XB + 0.06, r1 - 0.08, z)] for z in (Z0 + 0.03, ZB - 0.06)], "inside")
        hole(b, "wing team dark", (XR - 0.04, r1 - 0.02, 1.06), 0.27, (-0.03, -0.02, 0), 4, 0.10)
        b.beam((XP + 0.03, p1 + 0.03, 0.72), (XR - 0.03, r1 - 0.04, 0.86), 0.035, 0.03, "steel")


def body(b, damaged):
    plate(b)
    deck(b)
    drum(b, damaged)
    hood(b, damaged)
    if damaged:
        # The plate broke at the right: tilted pieces around a pit, and small stuff.
        b.bone = "plate"
        hole(b, "rim dark", (-1.30, -1.62, 0.03), 0.24, (0, 0, -0.03), 7, 0.10)
        b.bone = "disc"
        for x, y, long, wide, yaw, lean, part in ((1.36, 0.62, 0.52, 0.36, 20, 15, "disc"), (1.62, 0.10, 0.44, 0.34, -65, 14, "disc"), (1.02, 0.18, 0.40, 0.30, 160, 13, "disc"), (1.24, 1.02, 0.34, 0.26, 75, 16, "disc"), (-1.06, -1.52, 0.30, 0.22, 60, 12, "rim")):
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            with b.at(loc=(x + 0.20 * c, y + 0.20 * s, 0.05), rot=(0, lean, yaw + 180)):
                with solid(b):
                    b.prism([(-long / 2, -wide / 2, -0.03), (long / 2, -wide * 0.38, -0.03), (long * 0.42, wide / 2, -0.03), (-long * 0.4, wide * 0.42, -0.03)],
                            [(-long / 2, -wide / 2, 0.012), (long / 2, -wide * 0.38, 0.012), (long * 0.42, wide / 2, 0.012), (-long * 0.4, wide * 0.42, 0.012)], part)
        rng = random.Random(6)
        for x, y, s, part in ((1.50, 0.40, 0.08, "steel"), (1.18, 0.48, 0.10, "disc"), (1.80, 0.86, 0.09, "rim"), (0.96, 0.78, 0.06, "disc"), (-1.42, -1.46, 0.10, "rim"), (-1.30, -1.72, 0.07, "team"), (-2.42, 1.34, 0.10, "wing"), (-2.66, 1.44, 0.07, "team"), (-1.56, 0.62, 0.07, "bright")):
            b.box((x, y, (0.0 if y > 1.2 or y < -1.6 else 0.04) + s * 0.26), (s, s * 0.8, s * 0.6), part, yaw=rng.uniform(0, 90), taper=s * 0.16)
    prune(b, ("disc", "deck", "inside", "plate"))


# --- The arm. At rest it stands folded under the closed hatch of the drum, most of it below the ground.

BOOM, FORE = 1.36, 0.80
AX, AY = DRUM[0], (GAP[0] + GAP[1]) / 2
LOW = 0.80  # height of the boom's foot when it is up
DOWN = 1.56
SWING = 46.0  # of each leaf
LEAN, KNEE = 47.0, -90.0
CLIP = 12 / 15  # six frames of two ticks, each of the three clips


def lattice(b, x, y, z0, z1, half, part, open_side=False, thick=0.040):
    """Square boom: four chords and slanting braces on its sides; open towards +X if the forearm folds into it."""
    for dx in (-half, half):
        for dy in (-half, half):
            b.box((x + dx, y + dy, (z0 + z1) / 2), (thick, thick, z1 - z0), part, floor=True)
    n = max(2, round((z1 - z0) / 0.23))
    for i in range(n):
        lo, hi = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        s = 1 if i % 2 else -1
        for k in (-half, half):
            b.beam((x - s * half, y + k, lo), (x + s * half, y + k, hi), 0.026, 0.026, part)
            if not (open_side and k > 0):
                b.beam((x + k, y - s * half, lo), (x + k, y + s * half, hi), 0.026, 0.026, part)


def arm(b):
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
    b.tube([(AX - 0.13, AY - 0.05, LOW - 0.02), (AX - 0.145, AY - 0.05, LOW + BOOM * 0.5), (AX - 0.13, AY - 0.05, LOW + BOOM - 0.03)], 0.018, 5, "hose")
    for dy in (-0.115, 0.115):
        b.box((AX, AY + dy, LOW + BOOM), (0.17, 0.035, 0.17), "joint", floor=True, taper=0.015)
    b.bone = "fore"
    b.tube([(AX, AY - 0.15, LOW + BOOM), (AX, AY + 0.15, LOW + BOOM)], 0.050, 10, "tool", cap=True)
    b.box((AX, AY, LOW + BOOM), (0.15, 0.17, 0.15), "tool", floor=True, taper=0.02)
    foot = LOW + BOOM - FORE
    lattice(b, AX, AY, foot + 0.12, LOW + BOOM - 0.06, 0.056, "tool", thick=0.034)
    b.lathe((AX, AY, foot), [(0.0, -0.01, "joint"), (0.018, 0.0, "joint"), (0.026, 0.07, "joint"), (0.060, 0.09, "tool"), (0.078, 0.13, "tool"), (0.0, 0.16, "tool")], 8)
    b.bone = "spark"
    with b.at(loc=(AX, AY, foot - 0.03)):
        for i in range(6):
            with b.at(rot=(35 + 50 * (i % 3), 0, 60 * i)):
                b.prism([(-0.017, -0.017, 0), (0.017, -0.017, 0), (0.017, 0.017, 0), (-0.017, 0.017, 0)], [(-0.002, -0.002, 0.17), (0.002, -0.002, 0.17), (0.002, 0.002, 0.17), (-0.002, 0.002, 0.17)], "spark", floor=True)
        b.lathe((0, 0, 0), [(0.0, -0.055, "spark"), (0.055, 0.0, "spark"), (0.0, 0.055, "spark")], 8)


def pose(open_, up, out, sway=0.0, burst=0.0):
    """How far the hatch is open, the boom up and the arm swung out, each 0 to 1."""
    return {"leaf a": ((0, 0, 0), (0, SWING * open_, 0)), "leaf b": ((0, 0, 0), (0, -SWING * open_, 0)), "boom": ((0, 0, -DOWN * (1 - up)), (0, LEAN * out + 0.8 * sway, 2.2 * sway)),
            "fore": ((0, 0, 0), (0, KNEE * out + 1.6 * sway, 0)), "spark": ((0, 0, 0), (0, 0, 0), (max(0.01, burst),) * 3)}


def extend(t):
    k = lambda a, c, ease="smooth": ramp(1 + 19 * t, 1 + 19 * a, 1 + 19 * c, ease)  # noqa: E731
    return pose(k(0.0, 0.18), k(0.08, 0.48), k(0.44, 1.0))


def work(t):
    """GADEPT_C2: a white flash at the tip in its second frame that dies down; a few weaker ones make it flicker."""
    flash = max(size * max(0.0, 1 - abs(t - at) / (0.05 if t < at else fall)) for at, size, fall in ((0.17, 1.15, 0.16), (0.40, 0.65, 0.07), (0.54, 0.90, 0.11), (0.74, 0.55, 0.06), (0.86, 0.75, 0.08)))
    return pose(1, 1, 1, math.sin(math.tau * t), flash if t < 0.97 else 0)


# The last clip lies on top in Blender, so that previews at frame 0 show the arm stowed.
JOINTS_ARM = {"leaf a": (None, (AX, AY, DRUM[1])), "leaf b": (None, (AX, AY, DRUM[1])), "boom": (None, (AX, AY, LOW)), "fore": ("boom", (AX, AY, LOW + BOOM)), "spark": ("fore", (AX, AY, LOW + BOOM - FORE - 0.03))}


def flashes(b):
    """One disc over the floor for every step of the light. The clip shows them in turn; the others wait below the ground."""
    for i in range(len(FLASH)):
        b.bone = f"flash {i}"
        z = FLOOR + 0.010 + 0.003 * i
        b.lathe((0, 0, 0), [(RING - 0.055, z, f"flash_{i}"), (0.0, z, f"flash_{i}")], 36)


def flash(t):
    out, step_ = {}, t * (len(FLASH) + 1)
    for i in range(len(FLASH)):
        # Both ends count: the next disc comes up on top of this one before it leaves, so that nothing blinks.
        shown = i + 1 - 1e-4 <= step_ <= i + 2 + 1e-4 and t < 0.999
        out[f"flash {i}"] = ((0, 0, 0 if shown else -0.12), (0, 0, 0), (1.0 if shown else 0.01,) * 3)
    return out


LOOPS = {"floor_lights": ({f"flash {i}": (None, (0, 0, 0)) for i in range(6)}, {"flash": (FLOOR_SECONDS, flash)}, "PRODUCTION"),
         "arm": (JOINTS_ARM, {"work": (CLIP, work), "retract": (CLIP, lambda t: extend(1 - t)), "extend": (CLIP, extend)}, "SPECIAL")}
CLIP_DATA = {"arm": {"clip_name": "extend"}}


def shape(b, variant):
    if variant == "floor_lights":
        flashes(b)
    elif variant == "arm":
        arm(b)
    else:
        body(b, variant == "damaged")


def lamps(damaged):
    """Lamps of the plate as (x, y, row); the damaged plate has lost those around the pit."""
    out = [(x + dx * P * i, y + dy * P * i, row) for (x, y), (dx, dy), rows in LINES for i, row in enumerate(rows)]
    return [q for q in out if not damaged or math.hypot((q[0] - 1.30) / 1.0, (q[1] - 0.45) / 0.85) > 0.72]


def lights(b, damaged):
    for x, y, row in lamps(damaged):
        for again in (0, 5, 10):
            b.glow((x, y, FLOOR + 0.004), (0, 0, 1), 0.20, 0.17, row + again, up=(-0.7071, 0.7071, 0))
    x, h = DRUM
    if not damaged:  # GADEPT_B has no damaged frames, but the sprite's lens stays dark then
        for row, size in ((0, 1.0), (2, 0.72), (4, 0.45)):
            b.glow((x, ENDS[0] - 0.045 - 0.004 * row, h), (0, -1, 0.0), 1.05 * size, 0.80 * size, row)


def buildup():
    """The folded machine opens: its hood is the lid. The plate unfolds from the deck, the ring comes last."""

    def unfold(f):
        s = max(0.04, ramp(f, 1, 6.5, "smooth"))
        return (0, 0, 0), 0, (s, 0.35 + 0.65 * s, 1)

    def disc(f):
        if f < 10.5:
            return (0, 0, -30.0), 0, (1, 1, 1)
        s = max(0.03, ramp(f, 10.5, 15))
        return (0, 0, 0), 0, (s, s, 1)

    def lid(f):
        return (0, 0, 0.0), math.radians(78) * (1 - ramp(f, 4.0, 10.5, "smooth")), (1, 1, 1)

    return 20, {"deck": Bone((-2.9, 0, 0), lambda f: ((0, 0, 0), 0, (1, 1, max(0.05, ramp(f, 1, 2.5))))), "plate": Bone((-1.7, 0, 0), unfold), "screen": Bone((XB, 0, Z0 + 0.04), lid),
                "drum": Bone((0, 0, 0), late(1.0, 9.0, 13.5)), "disc": Bone((0, 0, 0), disc)}


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    metal(t, t["dark"], rgb(48, 48, 52), 0.9, 0.6, 0.5)
    metal(t, t["hose"], rgb(40, 40, 44), 0.6, 0.65, 0.3)
    metal(t, t["tool"], rgb(120, 122, 146), 1.0, 0.45, 0.6)
    if variant == "arm":
        t.ao[:] = np.maximum(t.ao, 0.6)
        team_paint(t, t["lattice"], 0.92, 0.72)
        metal(t, t["joint"], rgb(78, 79, 88), 1.0, 0.45, 0.6)
        metal(t, t["leaf"], rgb(150, 151, 158), 1.0, 0.42, 0.5)
        # Warning stripes along the edges where the two leaves meet.
        s = t["leaf"] & (n[:, 2] > 0.6) & (np.abs(x - AX) < 0.075)
        t.col[s] = np.where((((y[s] + x[s]) / 0.052) % 1 < 0.5)[:, None], rgb(204, 154, 44), rgb(32, 31, 29)) * (0.8 + 0.3 * noise(p[s], 14, 3, 8))[:, None]
        t.metal[s] = 0.1
        s = t["spark"]
        t.col[s], t.glow[s] = rgb(250, 250, 255), rgb(235, 242, 255)
        return
    r = np.hypot(x, y)
    s = t["rim"]
    concrete(t, s, 0.5)
    t.col[s] = mix(t.col[s], rgb(138, 138, 142) * (0.86 + 0.28 * noise(p[s], 3.0, 4, 71))[:, None], 0.72)
    slope = s & (n[:, 2] < 0.97) & (np.maximum(np.abs(x), np.abs(y)) > 1.0)
    t.col[slope] = mix(t.col[slope], rgb(204, 204, 207), 0.6)
    # Oil and mud in the corners, as in the sprite; a joint at every corner of the plate.
    flat = s & (n[:, 2] > 0.97)
    corner = step(1.86, 2.02, r[flat] + 0.22 * (noise(p[flat], 4.0, 4, 72) - 0.5))
    t.col[flat] = mix(t.col[flat], rgb(112, 90, 56), 0.50 * corner * step(0.30, 0.60, noise(p[flat], 7.0, 3, 73)))
    ang = np.degrees(np.arctan2(y[s], x[s]))
    seam = np.min([np.abs((ang - a + 180) % 360 - 180) for a in (22.5 + 45 * i for i in range(8))], axis=0) * math.pi / 180 * r[s]
    grooves(t, s, step(0.012, 0.005, seam), 0.45, 0.004)
    # The plate: blue-grey steel with a grating along the machine and single plates let into it.
    s = t["disc"] | np.any([t[f"flash_{i}"] for i in range(6)], axis=0)
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    u, v = x[s], y[s]
    c = mix(rgb(100, 101, 122), rgb(126, 127, 150), noise(p[s], 1.3, 4, 5)) * (0.94 + 0.12 * noise(p[s], 26, 3, 6))[:, None]
    c = mix(c, rgb(84, 80, 78), 0.45 * step(0.55, 0.75, noise(p[s], 1.9, 4, 12)))
    t.col[s], t.rough[s], t.metal[s] = c, 0.60, 0.35
    t.h[s] += 0.001 * noise(p[s], 26, 3, 6)
    inside = r[s] < RING - 0.10
    band = step(-0.44, -0.46, u) * inside
    hatch = np.maximum(line(u, 0.085, 0.030), line(v, 0.085, 0.030))
    t.col[s] *= (1 - band * (0.38 - 0.30 * hatch))[:, None]
    hatch_all = np.zeros(len(p))
    hatch_all[s] = band * (1 - hatch)
    t.h[s] += 0.005 * band * hatch
    beam = step(0.150, 0.140, np.abs(u + 0.85)) * inside  # the darker girder in the grating
    t.col[s] *= (1 - 0.30 * beam)[:, None]
    for x0, wide in ((-0.455, 0.016), (-0.70, 0.012), (-1.00, 0.012)):
        slot = step(wide, wide - 0.008, np.abs(u - x0)) * inside
        t.col[s] *= (1 - 0.55 * slot)[:, None]
        t.h[s] -= 0.005 * slot
    # The lines with their lamps.
    alive = {(round(a, 3), round(q, 3)) for a, q, _ in lamps(variant == "damaged")}
    for (x0, y0), (dx, dy), rows in LINES:
        end = P * (len(rows) - 1)
        k = np.clip((u - x0) * dx + (v - y0) * dy, -0.06, end + 0.06)
        near = np.hypot(u - x0 - k * dx, v - y0 - k * dy)
        t.col[s] = mix(t.col[s] * (1 - 0.45 * step(0.046, 0.034, near))[:, None], rgb(116, 108, 84), step(0.026, 0.020, near))
        t.h[s] -= 0.003 * step(0.046, 0.034, near)
    for lx, ly, row in lamps(False):
        d = np.maximum(np.abs(u - lx), np.abs(v - ly))
        spot = step(0.036, 0.029, d)
        dead = (round(lx, 3), round(ly, 3)) not in alive
        t.col[s] = mix(t.col[s], rgb(40, 38, 36) if dead else rgb(166, 158, 130), spot)
        t.rough[s] = mix(t.rough[s], 0.3, spot)
        if not dead:
            t.glow[s] = mix(t.glow[s], rgb(26, 23, 15), spot)
    # Tyre marks in from +X.
    for y0 in (-0.34, 0.34):
        tyre = step(0.15, 0.07, np.abs(v - y0)) * step(-0.6, 0.6, u) * step(0.35, 0.65, noise(p[s], (2.0, 9, 1), 3, 14))
        t.col[s] *= (1 - 0.30 * tyre)[:, None]
    if variant == "floor_lights":  # the same floor, lit
        t.ao[:] = 0.9
        for i, k in enumerate(FLASH):
            s = t[f"flash_{i}"]
            t.glow[s] = mix(rgb(120, 112, 205), rgb(238, 236, 255), k) * (k * (1 - 0.35 * (1 - k) * step(0.25, 0.75, noise(p[s], 2.2, 3, 33))) * (1 - 0.20 * hatch_all[s]))[:, None]
        return
    # The owner's ring.
    ring = (t["disc"] | t["rim"]) & (np.abs(r - RING) < 0.058) & (z > FLOOR - 0.004) & (n[:, 2] > 0.9)
    keep = t.h[ring].copy()
    team_paint(t, ring, 0.92, 0.70)
    t.h[ring], t.metal[ring] = keep, 0.0
    s = t["disc rim"] & (z > FLOOR - 0.004) & (n[:, 2] > 0.9)
    grooves(t, s, step(0.012, 0.005, np.abs(np.abs(r[s] - RING) - 0.062)), 0.45, 0.003)

    team_paint(t, t["team"], 0.86, 0.68)
    s = (x < -2.42) & (z > 0.25) & (x > XP - 0.02)  # inside of the hood: light enough to be read under its lip
    t.ao[s] = np.maximum(t.ao[s], 0.75)
    plaster(t, t["gold"], ((112, 82, 34), (158, 120, 54)), 1.0, 0.9)
    metal(t, t["deck"], rgb(100, 100, 104), 1.0, 0.6, 0.45)
    s = t["deck"] & (n[:, 2] > 0.9)
    grooves(t, s, line(x[s] + y[s], 0.055, 0.020) * line(x[s] - y[s] + 0.0275, 0.11, 0.075), 0.45, 0.004)
    metal(t, t["steel"], rgb(122, 124, 132), 1.0, 0.5, 0.55)
    metal(t, t["bright"], rgb(214, 215, 220), 0.8, 0.40, 0.35)
    metal(t, t["lip"], rgb(26, 25, 25), 1.0, 0.6, 0.4)
    plaster(t, t["rust"], ((92, 38, 28), (132, 60, 44)), 0.9, 0.7)
    metal(t, t["drum"], rgb(66, 67, 74), 0.9, 0.42, 0.6)
    s = t["drum"]
    grooves(t, s, line(y[s], 0.052, 0.020), 0.65, 0.007)
    plaster(t, t["wing"], ((138, 139, 144), (186, 187, 191)), 0.9, 1.0, 0.9)
    plaster(t, t["back"], ((74, 75, 80), (112, 113, 118)), 0.9, 1.0, 0.9)
    # Grime runs down from under the lip and gathers at the foot of the hood.
    s = t["wing team gold back"] & (z > 0.14) & (x < -2.30)
    run = noise(p[s], (16, 16, 1.6), 4, 61)
    t.col[s] *= (1 - 0.38 * step(0.50, 0.72, run) * step(0.1, 0.9, z[s]) - 0.30 * step(0.42, 0.14, z[s]))[:, None]
    # Panel: darker than the frames, plates of two tones.
    s = t["team"] & (np.abs(x - XP) < 0.004) & (y > YP[0]) & (y < YP[1])
    t.col[s] *= np.where((y[s] > -0.42) & (y[s] < 0.01), 1.02, 0.90)[:, None]
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    for y0 in (-0.635, -0.205, 0.225):
        near = np.maximum(np.abs(y[s] - y0) - 0.155, np.abs(z[s] - 0.72) - 0.35)
        grooves(t, s, step(0.012, 0.005, np.abs(near)), 0.45, 0.004)
    # A red-brown line under the frame of the cheeks, as in the sprite, and bolts along the frames.
    s = t["wing"] & (np.abs(n[:, 2]) < 0.3)
    ends = np.abs(n[s, 1]) > 0.95
    top = np.where(ends, ZR + (x[s] - XR) * (ZR - ZB) / (XR - XB), ZP + (x[s] - XP) * (ZR - ZP) / (XR - XP))
    t.col[s] = mix(t.col[s], rgb(150, 82, 62), 0.75 * step(0.125, 0.112, top - z[s]))
    along = x[s]
    for lx, lz in ((-2.50, 0.30), (-2.86, 0.30), (-2.50, 0.50), (-2.86, 0.50), (-2.50, 0.72), (-2.86, 0.72), (-2.50, 1.22)):
        d = np.hypot(along - lx, z[s] - lz)
        grooves(t, s, step(0.024, 0.017, d) * ends, 0.45, -0.004)
    s = t["gold"] & (y > 0.6) & (n[:, 0] > 0.5)
    grooves(t, s, line(z[s], 0.050, 0.022) * (np.abs(y[s] - 0.78) < 0.10) * (np.abs(z[s] - 0.24) < 0.07), 0.7, 0.006)
    s = t["lamp"]
    t.col[s], t.rough[s] = rgb(214, 150, 60), 0.3
    t.glow[s] = rgb(150, 84, 20) if variant != "damaged" else rgb(0, 0, 0)
    s = t["dark"] & (np.hypot(y - 0.54, z - 0.40) < 0.032) & (np.abs(x + 2.01) < 0.05) & (n[:, 0] > 0.7)
    t.col[s], t.glow[s] = rgb(170, 30, 20), rgb(160, 14, 8)
    s = t["lens"]
    d = np.hypot(x[s] - DRUM[0], z[s] - DRUM[1])
    t.col[s], t.rough[s] = mix(rgb(206, 210, 224), rgb(96, 100, 116), step(0.04, 0.20, d)), 0.15
    if variant != "damaged":
        t.glow[s] = rgb(62, 66, 78) * step(0.22, 0.06, d)[:, None]
    s = t["inside"]
    t.col[s], t.rough[s] = rgb(18, 18, 18), 0.95
    torn(t, t["torn"])
    dirt(t, t["steel dark rust wing team gold"] & (z > FLOOR + 0.02), 0.24, 0.45)
    if variant == "damaged":
        # The pit in the plate: black in the middle, bent edges stand up around it.
        s = t["disc"] & (n[:, 2] > 0.97)
        d = np.hypot((x[s] - 1.32) / 1.05, (y[s] - 0.45) / 1.2) + 0.30 * (noise(p[s], 4.0, 4, 51) - 0.5)
        pit = step(0.34, 0.24, d)
        t.col[s] = mix(t.col[s], rgb(13, 12, 12), pit)
        t.glow[s] *= (1 - pit)[:, None]
        t.h[s] -= 0.03 * pit
        wounds(t, t["disc rim team wing deck back"], ((1.32, 0.45, 0.05, 0.60, 0.8), (-1.25, -1.55, 0.05, 0.34, 0.75), (XR, YR[1], 0.98, 0.42, 0.75), (0.0, 1.25, 0.05, 0.42, 0.6), (DRUM[0], 0.2, 0.75, 0.30, 0.6)), 0.75)
