"""Nod Devil's Tongue, the flame tank that digs, 2.8 m long. Front is +Y.

Shapes after Westwood's renders of the "tunnel tank" (flmtnk1, flmtnk2, flm_e040, tunl01 to tunl04, hi_res_tunltank): two jaws of
thick rollers full of big pointed teeth. Every roller has two halves whose axes lean, so that the upper lip arches up, the lower
one down, and the mouth stands open in the middle; more teeth and wide links follow over the roof. Beside the jaws the S-shaped housings
with the headlights between their hubs, tracks that run over the roof and down the slanted back, a long black fuel tank with yellow marks
on the deck, a tail of two prongs with a flap on pistons. The flame-thrower arms reach past the housings, so the fire passes them.
Length, width, height, rails, prongs and housings in the owner's colour after the voxel model (SUBTANK, 0.059 m per voxel).
No separate turret in the original; when it fires, the elbows of the arms swing out and the nozzles stay where they are."""
import math

from kit import prune, solid

NAME = "nod_devils_tongue"
FOLDER, ART = "vehicles/nod", "vehicles/nod_devils_tongue_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 34
PARTS = ["hull", "skirt", "frame", "face", "team", "arm", "fore", "joint", "hub", "tank", "lamp", "tail", "track", "well", "drum", "ring", "tooth", "rib", "post",
         "ram", "rod", "gun", "deck", "maw", "flap"]

# Rollers on the right side: (middle of the vehicle, outer end, radius, height of the teeth).
ROLLS = {"upper": ((0, 1.200, 0.645), (0.690, 1.160, 0.566), 0.118, 0.084), "lower": ((0, 1.200, 0.202), (0.690, 1.160, 0.250), 0.112, 0.082),
         "roof": ((0, 0.945, 0.640), (0.690, 0.915, 0.585), 0.108, 0.074)}
X0, X1 = 0.330, 0.690  # track
# Track from the side, (y, z).
LOOP = [(-0.620, 0.0), (0.380, 0.0), (0.560, 0.120), (0.680, 0.430), (0.700, 0.600), (0.640, 0.705), (-1.050, 0.705), (-1.170, 0.650), (-1.210, 0.540),
        (-1.150, 0.420)]
SHOULDER, ELBOW = (0.772, -0.010, 0.585), (0.800, -0.610, 0.500)
GUN_X, GUN_Z = 0.842, 0.392
MUZZLE = 0.985
SPROCKET = (-1.040, 0.535)
LAMP = (0.728, 0.405)
# Housing of the jaws from the side: a bar along the upper edge, a strut that falls to the lower roller, a pocket for the lamp between the hubs.
_arc = lambda cy, cz, r, turns: [(cy + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))) for a in turns]  # noqa: E731


def housing(k=0.0):
    """Outline; k: metres further in."""
    r = 0.150 - k
    line = [(0.130 + k, 0.476 + k), (0.625 + 0.3 * k, 0.462 + k), (0.930 + k, 0.150 + k)]
    line += _arc(1.160, 0.250, r, (-125, -80, -35, 10, 55, 90)) + [(0.985 - 0.6 * k, 0.400), (1.030 - k, 0.452)] + _arc(1.160, 0.566, r, (-75, -35, 5, 45, 85))
    return line + [(0.480, 0.712 - k), (0.130 + k, 0.668 - k)]


def inset(line, d):
    """The same outline, d further in."""
    out = []
    for i, (y, z) in enumerate(line):
        (ya, za), (yb, zb) = line[i - 1], line[(i + 1) % len(line)]
        a, b = math.atan2(z - za, y - ya), math.atan2(zb - z, yb - y)
        half = ((b - a + math.pi) % math.tau - math.pi) / 2
        m = a + half + math.pi / 2
        out.append((y + d * math.cos(m) / math.cos(half), z + d * math.sin(m) / math.cos(half)))
    return out


def tooth(b, base, top):
    put, tip = [b.bm.verts.new(p) for p in base], b.bm.verts.new(top)
    for k in range(4):
        b.face((put[k], put[(k + 1) % 4], tip), "tooth")
    b._seam(put[0], tip)


def roller(b, name):
    """One half of a jaw: a drum with rows of teeth that wind around it."""
    from mathutils import Vector

    middle, end, r, high = ROLLS[name]
    along = Vector(end) - Vector(middle)
    size = along.length
    turn = Vector((0, 0, 1)).rotation_difference(along).to_euler()
    with b.at(loc=middle, rot=[math.degrees(a) for a in turn]):
        if name == "roof":
            b.lathe((0, 0, 0), [(r, -0.012, "drum"), (r * 0.96, size, "drum")], 10)
        else:
            # The flange ends well before the housing: the axis leans, so its rim reaches further out than its middle.
            b.lathe((0, 0, 0), [(r, -0.012, "drum"), (r * 0.96, size - 0.074, "ring"), (r * 1.26, size - 0.074, "ring"), (r * 1.26, size - 0.034, "ring"), (r * 0.5, size, "ring")], 10)
        count, rows = 5, 5 if name == "roof" else 6
        pitch = (size - (0.075 if name == "roof" else 0.095)) / count
        for row in range(rows):
            for i in range(count):
                w = 0.024 + pitch * (i + (0.27 if row % 2 else 0.73))
                a = math.radians(360 / rows * row + 62 * w)
                ra, hw, ha = r * 0.90, pitch * 0.62, math.radians(28)
                tooth(b, [(q * math.cos(c), q * math.sin(c), h) for q, c, h in ((ra, a, w - hw), (ra, a + ha, w), (ra, a, w + hw), (ra, a - ha, w))],
                      ((r + high) * math.cos(a), (r + high) * math.sin(a), w))


def links(b):
    """Thick links on the parts of the track that show, roof and back: angular blocks with steep sides."""
    walk = [LOOP[4], LOOP[5], LOOP[6], LOOP[7], LOOP[8], LOOP[9], LOOP[0]]
    spots, pitch, left = [], 0.150, 0.03
    for (ya, za), (yb, zb) in zip(walk, walk[1:]):
        size = math.hypot(yb - ya, zb - za)
        d = ((yb - ya) / size, (zb - za) / size)
        while left < size:
            spots.append((ya + d[0] * left, za + d[1] * left, d))
            left += pitch
        left -= size
    x0, x1 = X0 + 0.004, X1 + 0.016
    for y, z, (dy, dz) in spots:
        ny, nz = dz, -dy  # outwards
        row = [[b.bm.verts.new((x, y + dy * s + ny * up, z + dz * s + nz * up)) for s, up in ((-0.066, -0.004), (-0.046, 0.030), (0.030, 0.042), (0.050, -0.004))] for x in (x0, x1)]
        for k in range(3):
            b.face((row[0][k], row[0][k + 1], row[1][k + 1], row[1][k]), "track")
        b.face(row[1], "track")


def jaw_frame(b):
    """Right side of the jaws: the housing, its plate in the owner's colour, hubs, headlight, and the ram that opens the lower jaw."""
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    with solid(b):
        b.loft([put(housing(), 0.686), put(housing(), 0.762)], "frame", floor=False)
    with solid(b):
        b.loft([put(housing(0.034), 0.758), put(housing(0.034), 0.786), put(housing(0.044), 0.794)], "face", floor=False)
    for y, z in (ROLLS["upper"][1][1:], ROLLS["lower"][1][1:]):
        with b.at(loc=(0.790, y, z), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(0.066, 0, "hub"), (0.058, 0.026, "hub"), (0, 0.026, "hub")], 10)
    x, z = LAMP
    can = lambda y, w, h: [(x + a, y, z + c) for a, c in ((w, -h + 0.02), (w - 0.02, -h), (-w + 0.02, -h), (-w, -h + 0.02), (-w, h - 0.02), (-w + 0.02, h), (w - 0.02, h), (w, h - 0.02))]  # noqa: E731
    b.loft([can(1.060, 0.040, 0.054), can(1.262, 0.050, 0.064)], "joint", top="lamp", floor=False)
    b.tube([(0.735, -0.060, 0.190), (0.735, 0.480, 0.205)], 0.072, 8, "ram", cap=True)
    b.tube([(0.735, 0.470, 0.205), (0.735, 0.990, 0.232)], 0.036, 6, "rod")


def side(b):
    """Right side: track with its machinery, wall, ribs, post, prong of the tail."""
    inner = inset(LOOP, 0.070)
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    b.loft([put(LOOP, X0), put(LOOP, X1), put(inner, X1), put(inner, 0.600)], ["track", "track", "well"], top="well", floor=False)
    links(b)
    b.prism([(0.590, -0.60, 0.085), (0.712, -0.58, 0.085), (0.712, 0.42, 0.085), (0.590, 0.44, 0.085)],
            [(0.590, -0.66, 0.650), (0.672, -0.64, 0.640), (0.672, 0.62, 0.640), (0.590, 0.64, 0.650)], "skirt", floor=True)
    with b.at(loc=(0.600, *SPROCKET), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.122, 0, "hub"), (0.122, 0.100, "hub"), (0.090, 0.100, "hub"), (0.080, 0.066, "hub"), (0, 0.078, "hub")], 12)
    # Bent ribs under the roof, behind the wall.
    for y in (-0.870, -0.755):
        with solid(b):
            b.loft([[(0.600, y - 0.034, z), (x, y - 0.034, z), (x, y + 0.034, z), (0.600, y + 0.034, z)] for x, z in ((0.690, 0.300), (0.736, 0.470), (0.700, 0.680))], "rib")
    b.tube([(0.690, -0.690, 0.150), (0.760, -0.690, 0.185), (0.760, -0.690, 0.590), (0.680, -0.690, 0.635)], 0.036, 5, "post")
    # Rail of the channel; at the back it becomes the prong that carries the flap.
    b.prism([(0.215, -1.06, 0.560), (0.326, -1.06, 0.560), (0.326, 0.52, 0.560), (0.215, 0.52, 0.560)],
            [(0.222, -1.06, 0.752), (0.318, -1.06, 0.752), (0.318, 0.52, 0.752), (0.222, 0.52, 0.752)], "team")
    b.slab([(-1.405, 0.660), (-1.225, 0.380), (-0.930, 0.120), (-0.800, 0.300), (-1.000, 0.700), (-1.056, 0.700), (-1.056, 0.752), (-1.405, 0.752)], "x", 0.222, 0.318, "team")
    b.box((0.270, -1.410, 0.706), (0.064, 0.026, 0.050), "tail", floor=True)
    b.tube([(0.165, -1.330, 0.670), (0.165, -1.285, 0.500)], 0.048, 8, "ram", cap=True)
    b.tube([(0.165, -1.288, 0.505), (0.165, -1.225, 0.300)], 0.030, 6, "rod")
    b.tube([(0.235, -1.330, 0.670), (0.000, -1.330, 0.670)], 0.036, 6, "joint")


def arm(b, name):
    """Flame-thrower of the right side: two links back to the elbow, the forearm forwards past the housing with the nozzle at its end."""
    from asset_lib import rect_y

    (sx, sy, sz), (ex, ey, ez) = SHOULDER, ELBOW
    b.bone = f"arm_{name}"
    b.tube([(sx, sy, sz - 0.125), (sx, sy, sz + 0.085)], 0.060, 8, "joint", cap=True)
    b.box((sx - 0.060, sy, sz - 0.020), (0.120, 0.090, 0.120), "joint", floor=True)
    for z in (sz - 0.082, sz + 0.038):
        b.beam((sx + 0.004, sy - 0.030, z), (ex, ey + 0.040, z), 0.082, 0.066, "arm")
    b.bone = f"fore_{name}"
    b.tube([(ex, ey, 0.330), (ex, ey, sz + 0.098)], 0.066, 8, "arm", cap=True)
    x, z = GUN_X, GUN_Z
    with solid(b):
        b.loft([rect_y(x - 0.012, ey - 0.095, z, 0.036, 0.040, 0.012), rect_y(x - 0.010, ey - 0.040, z, 0.052, 0.062, 0.016), rect_y(x - 0.006, 0.060, z, 0.050, 0.062, 0.016),
                rect_y(x, 0.200, z, 0.036, 0.046, 0.012), rect_y(x, 0.420, z, 0.036, 0.044, 0.012)], "fore")
    b.tube([(x, v, z) for v in (0.400, 0.840, 0.841, 0.950, MUZZLE)], [0.028, 0.028, 0.036, 0.037, 0.030], 8, "gun", cap=True)


def shape(b, variant):
    b.bone = "hull"
    w = X0 + 0.004

    def cut(y, z0, z1):
        return [(w, y, z0), (-w, y, z0), (-w, y, z1), (w, y, z1)]

    b.loft([cut(-1.140, 0.440, 0.640), cut(-0.720, 0.110, 0.640), cut(0.480, 0.110, 0.640), cut(0.760, 0.230, 0.640)], "hull")
    # Throat: a dark wall with the owner's colour in it, so that no ground shows through the mouth;
    # its foot runs forwards behind the lower jaw and stays within the outline of the housing.
    b.slab([(0.870, 0.690), (0.830, 0.262), (0.990, 0.140), (0.875, 0.275)], "x", -0.695, 0.695, "maw")
    # Wide links over the roof behind the teeth, and two rows of teeth on them.
    for y in (0.800, 0.690, 0.580):
        b.loft([[(-v, y - 0.058, z), (v, y - 0.058, z), (v, y + d, z), (-v, y + d, z)] for z, v, d in ((0.600, 0.676, 0.050), (0.716, 0.676, 0.050), (0.748, 0.660, 0.010))], "track", floor=False)
    for y, high, shift in ((0.800, 0.066, 0.0), (0.690, 0.048, 0.5)):
        for i in range(8):
            x = -0.525 + 0.140 * (i + shift)
            tooth(b, ((x, y - 0.052, 0.738), (x + 0.064, y, 0.738), (x, y + 0.046, 0.728), (x - 0.064, y, 0.738)), (x, y - 0.012, 0.748 + high))
    # Deck of the channel and the long fuel tank on it: round nose, ledge along its flanks, upright back.
    b.prism([(-0.215, -1.17, 0.620), (0.215, -1.17, 0.620), (0.215, 0.52, 0.620), (-0.215, 0.52, 0.620)],
            [(-0.205, -1.16, 0.655), (0.205, -1.16, 0.655), (0.205, 0.50, 0.655), (-0.205, 0.50, 0.655)], "deck", floor=True)

    def bow(y, k, h):
        return [(px * k, y, 0.640 + pz * h) for px, pz in ((-1, 0), (-1, 0.42), (-0.90, 0.60), (-0.62, 0.92), (-0.25, 1.0), (0.25, 1.0), (0.62, 0.92), (0.90, 0.60), (1, 0.42), (1, 0))]

    with solid(b):
        b.loft([bow(y, k, h) for y, k, h in ((-0.955, 0.176, 0.130), (-0.915, 0.196, 0.185), (-0.480, 0.208, 0.212), (0.080, 0.208, 0.212), (0.320, 0.188, 0.172), (0.450, 0.130, 0.090))], "tank")
    b.box((0, -1.060, 0.670), (0.300, 0.130, 0.050), "deck", taper=0.016)
    with solid(b):
        b.prism([(-0.215, -0.84, 0.090), (0.215, -0.84, 0.090), (0.215, -1.245, 0.260), (-0.215, -1.245, 0.260)],
                [(-0.215, -0.84, 0.160), (0.215, -0.84, 0.160), (0.215, -1.275, 0.340), (-0.215, -1.275, 0.340)], "flap", floor=True)
    for s, name in ((-1, "l"), (1, "r")):
        with b.at(mirror=s < 0):
            b.bone = "hull"
            side(b)
            jaw_frame(b)
            arm(b, name)
            for roll in ROLLS:
                b.bone = f"{roll}_{name}"
                roller(b, roll)
    moving = [f"{x}_{s}" for x in (*ROLLS, "arm", "fore") for s in "lr"]
    # Also what is seen when the nose comes out of the ground (negative heights).
    prune(b, keep=moving, turns=24, ups=(-32, 8, 30, 60))


def _joints():
    out = {"hull": (None, (0, 0, 0.30))}
    for s, name in ((-1, "l"), (1, "r")):
        for roll, (middle, _, _, _) in ROLLS.items():
            out[f"{roll}_{name}"] = ("hull", middle)
        out[f"arm_{name}"] = ("hull", (s * SHOULDER[0], *SHOULDER[1:]))
        out[f"fore_{name}"] = (f"arm_{name}", (s * ELBOW[0], *ELBOW[1:]))
    return out


JOINTS = _joints()


def rolls(degrees):
    """The rollers turn around their leaning axes; the jaws run against each other and pull the ground into the mouth."""
    from mathutils import Quaternion, Vector

    pose = {}
    for s, name in ((-1, "l"), (1, "r")):
        for roll, (middle, end, _, _) in ROLLS.items():
            axis = (Vector(end) - Vector(middle)).normalized()
            axis = Vector((axis.x, s * axis.y, s * axis.z))
            turn = degrees if roll == "lower" else -degrees
            pose[f"{roll}_{name}"] = ((0, 0, 0), [math.degrees(a) for a in Quaternion(axis, math.radians(turn)).to_euler("XYZ")])
    return pose


def swing(degrees, back=0.0):
    """The elbows swing out while the nozzles stay in their place; back: recoil in metres."""
    a = math.radians(degrees)
    ex, ey = ELBOW[0] - SHOULDER[0], ELBOW[1] - SHOULDER[1]
    nx, ny = GUN_X - ELBOW[0], MUZZLE - ELBOW[1]
    ox, oy = ex * math.cos(a) - ey * math.sin(a), ex * math.sin(a) + ey * math.cos(a)  # shoulder to elbow, turned
    wx, wy = ex + nx - ox, ey + ny - oy  # from there to the nozzle
    turned = math.atan2(wy, wx) - math.atan2(ny, nx)
    slide = math.hypot(wx, wy) - math.hypot(nx, ny) - back
    # Along the gun, in the axes of the bone at rest, which have turned with the arm.
    dx, dy = slide * math.cos(math.atan2(wy, wx) - a), slide * math.sin(math.atan2(wy, wx) - a)
    pose = {}
    for s, name in ((-1, "l"), (1, "r")):
        pose[f"arm_{name}"] = ((0, 0, 0), (0, 0, s * degrees))
        pose[f"fore_{name}"] = ((s * dx, dy, 0), (0, 0, s * (math.degrees(turned) - degrees)))
    return pose


def idle(t):
    return {**swing(0.5 + 0.5 * math.sin(math.tau * t)), "hull": ((0, 0, 0.0012 * math.sin(math.tau * 9 * t)), (0, 0.06 * math.sin(math.tau * 7 * t), 0))}


def move(t):
    a = math.tau * t
    return {**rolls(360 * t), **swing(0.7 + 0.7 * math.sin(2 * a)), "hull": ((0, 0, 0.004 * math.sin(3 * a)), (0.35 * math.sin(2 * a), 0.25 * math.sin(3 * a + 1), 0))}


def fire(t):
    """The elbows jerk out, the nozzles shake while the flame burns, then the arms fold again. The jaws keep still."""
    out = min(1, t * 9) * min(1, 4.0 * (1 - t))
    out = out * out * (3 - 2 * out)
    shake = out * math.sin(math.tau * 14 * t)
    return {**swing(13 * out, 0.012 * out + 0.004 * shake), "hull": ((0, -0.004 * out, 0.0010 * shake), (0.25 * out + 0.06 * shake, 0, 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.9, move), "fire": (1.2, fire)}


# --- Paint. cutter() is for everything that bites into the ground, here and on the Subterranean APC.

def cutter(t, sel, out, seed=0, tone=0.0, earth=1.0):
    """Teeth and cutting edges: worn steel, bare and pale towards the point, caked with dark earth at the root. out: 0 at the root, 1 at
    the point. No two teeth are alike, since the tone wanders over some centimetres. In the game: L 20 at the root, 60 at the point."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    grit, big = noise(p, 34, 3, 351 + seed), noise(p, 6.5, 2, 352 + seed)
    k = np.clip(out + 0.55 * (grit - 0.5) + 0.35 * (big - 0.5), 0, 1)
    c = mix(rgb(50, 43, 36), rgb(102, 94, 84), step(0.05, 0.50, k))
    c = mix(c, rgb(174, 171, 165), step(0.50, 0.95, k))
    c = mix(c, rgb(74, 57, 40), 0.65 * earth * step(0.56, 0.68, noise(p, 15, 4, 353 + seed)) * step(1.05, 0.55, out))
    t.col[sel] = m.shade(c, tone + 12 * (noise(p, 60, 2, 354) - 0.5) + 14 * (big - 0.5))
    t.rough[sel] = np.clip(0.78 - 0.30 * k + 0.2 * (grit - 0.5), 0.4, 0.9)
    t.metal[sel], t.team[sel] = 0.30 * step(0.35, 0.8, k), 0
    t.ao[sel] = np.maximum(t.ao[sel], 0.82)  # they turn, so no side of them stays in the shade


def knocks(t, sel, spots, size=0.07, seed=0):
    """A few clusters of wear on the owner's colour, at the real outer edges near the spots (|x|, y, z): dark primer, bare steel on the edge."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
    far = np.min([np.linalg.norm(q - np.array(c), axis=1) for c in spots], axis=0) + 0.06 * (noise(p, 14, 3, 391 + seed) - 0.5)
    edge = m.edge_distance(t)[sel] + 0.050 * (noise(p, 26, 3, 392 + seed) - 0.5)
    here = step(size, 0.7 * size, far)
    chip = here * step(0.019, 0.015, edge)
    t.col[sel] = mix(t.col[sel], rgb(44, 39, 38), chip)
    t.col[sel] = mix(t.col[sel], rgb(140, 138, 134), 0.85 * here * step(0.006, 0.002, edge))
    t.team[sel] *= 1 - step(0.4, 0.8, chip)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.8), chip)
    t.h[sel] -= 0.0012 * chip


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from nod_tick_tank import bolts, enamel, lens, round_the, rusted, sign, skin
    from paint_lib import mix, noise, rgb, stamp, step, text_mask

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    flank = np.abs(n[:, 0]) > 0.6

    # --- Dark steel.
    skin(t, t["frame"], "machinery", -8, 1, wear=0.35, black=True)
    skin(t, t["hull deck"], "machinery", -8, 2, wear=0.4)
    rusted(t, t["skirt"], "machinery", -1, 0.16, 0.12, 3, 0.62)
    skin(t, t["hub joint"], "nod_dark", -6, 4, rust=0.3)
    skin(t, t["fore"], "nod_dark", -4, 5, rust=0.35)
    skin(t, t["ram"], "machinery", 0, 6, rust=0.3)
    skin(t, t["flap"], "nod_dark", -6, 7, rust=0.4)
    skin(t, t["post"], "steel", -10, 8, rain=0.8, rust=0.3)
    skin(t, t["rod"], "steel_light", -14, 9)
    skin(t, t["gun"], "steel_dark", -8, 10)
    skin(t, t["tank"], "machinery", -10, 11, wear=0.5, black=True)
    skin(t, t["rib"], "machinery", -4, 12, wear=0.8)
    s = t["skirt"] & flank
    m.seam(t, s, np.min([np.abs(y[s] - c) for c in (0.250, -0.180, -0.430)], axis=0), "vehicle")
    s = t["deck"] & (n[:, 2] > 0.7)
    m.seam(t, s, np.abs(ax[s] - 0.150), "flap")
    s = t["flap"]
    along = np.hypot(y[s] + 0.84, z[s] - 0.16)
    m.darken(t, s, 14 * step(0.30, 0.38, np.abs((along / 0.075) % 1 - 0.5)))
    # Tank: a groove above the ledge of its flanks, two bands across it.
    s = t["tank"]
    m.seam(t, s, np.min([np.abs(y[s] - c) for c in (0.105, -0.600)], axis=0), "flap")
    m.darken(t, s, 16 * step(0.010, 0.005, np.abs(z[s] - 0.733)) * (y[s] < 0.12) * (np.abs(n[s, 1]) < 0.6))
    # Hubs: a ring of bolts; the sprocket has holes.
    for name in ("upper", "lower"):
        _, cy, cz = ROLLS[name][1]
        s = t["hub"] & (n[:, 0] * np.sign(x) > 0.8) & (np.hypot(y - cy, z - cz) < 0.08)
        r = np.hypot(y[s] - cy, z[s] - cz)
        m.darken(t, s, 12 * step(0.008, 0.004, np.abs(r - 0.022)))
        bolts(t, s, y[s] - cy, z[s] - cz, [(0.043 * math.cos(math.radians(a)), 0.043 * math.sin(math.radians(a))) for a in range(0, 360, 60)], 0.008)
    s = t["hub"] & (y < -0.8)
    r, a = np.hypot(y[s] - SPROCKET[0], z[s] - SPROCKET[1]), np.degrees(np.arctan2(z[s] - SPROCKET[1], y[s] - SPROCKET[0]))
    m.darken(t, s, 20 * step(0.30, 0.22, np.abs((a / 60) % 1 - 0.5)) * step(0.012, 0.006, np.abs(r - 0.056)) - 7 * step(0.092, 0.098, r) + 8 * (r < 0.024))
    m.finish(t, t["frame hull deck skirt hub joint fore ram flap post gun tank rib"], 0.35)

    # --- Jaws: dark earthy drums, scored round; rusty flanges; teeth.
    near, out, wind, turned = (np.full(len(x), v, np.float32) for v in (9.0, 0.0, 0.0, 0.0))
    for middle, end, r, high in ROLLS.values():
        a, d = np.array(middle), np.array(end) - np.array(middle)
        size = np.linalg.norm(d)
        q = np.stack([ax, y, z], 1) - a
        w = np.clip(q @ (d / size), 0, size)
        off = q - w[:, None] * d / size
        rad = np.linalg.norm(off, axis=1)
        mine = rad < near
        near, out = np.where(mine, rad, near), np.where(mine, (rad - r) / high, out)
        wind, turned = np.where(mine, w, wind), np.where(mine, np.arctan2(off[:, 2], off[:, 1]), turned)
    s = t["drum ring"]
    skin(t, s, "machinery", -6, 13, wear=0.0, rain=0.0, cast=(70, 5))
    q = np.stack([wind[s] * 34, turned[s] * 1.2, 0 * wind[s]], 1).astype(np.float32)
    m.darken(t, s, 14 * (noise(q, 1.0, 3, 361) - 0.5) + 6 * step(0.05, 0.0, wind[s]))
    t.col[s] = mix(t.col[s], rgb(104, 78, 50), 0.55 * step(0.56, 0.68, noise(p[s], 13, 4, 362)))
    s = t["ring"]
    t.col[s] = mix(t.col[s], rgb(112, 66, 36), 0.85 * step(0.40, 0.58, noise(p[s], 17, 4, 363)))
    s = t["drum ring"]
    t.rough[s], t.metal[s], t.ao[s] = 0.85, 0.2, np.maximum(t.ao[s], 0.62)
    s = t["tooth"]
    fixed = (y[s] < ROLLS["roof"][1][1] - 0.08) & (z[s] > 0.725) & (near[s] > 0.17)
    cutter(t, s, np.clip(np.where(fixed, (z[s] - 0.738) / 0.060, out[s]), 0, 1), tone=9)

    # --- Tracks: angular links of dark steel, black between them, ochre earth in uneven patches, their edges rubbed bare in places.
    s = t["track"]
    long = round_the(LOOP, y[s], z[s])
    best = np.full(len(long), 9.0)
    for (ay, az), (cy, cz) in zip(LOOP, LOOP[1:] + LOOP[:1]):
        k = np.clip(((y[s] - ay) * (cy - ay) + (z[s] - az) * (cz - az)) / ((cy - ay) ** 2 + (cz - az) ** 2), 0, 1)
        best = np.minimum(best, np.hypot(y[s] - ay - k * (cy - ay), z[s] - az - k * (cz - az)))
    high = np.where((y[s] > 0.50) & (z[s] > 0.6), z[s] - 0.708, best)  # above the belt
    plain = z[s] < 0.41
    skin(t, s, "nod_main", 2, 14, wear=0.0, rain=0.0, cast=(80, 2.5))
    m.darken(t, s, -9 * step(0.010, 0.030, high) * ~plain)
    grit = noise(p[s], 24, 3, 371)
    wide = (y[s] > 0.50) & (z[s] > 0.6)
    # links() begins to count at the fifth corner of the outline; link: which one, off: metres from its middle.
    first = sum(math.hypot(c - a, d - b) for (a, b), (c, d) in zip(LOOP[:4], LOOP[1:5])) + 0.03
    link = np.where(wide, 40 + np.floor(y[s] / 0.110), np.floor((long - first) / 0.150 + 0.5))
    off = long - first - 0.150 * link
    each = lambda k: noise(np.stack([link * 3.7, 2.3 * np.sign(x[s]) * ~wide, 0 * long], 1).astype(np.float32), 1.0, 1, k)  # noqa: E731
    m.darken(t, s, 7 * ~plain + 24 * (each(372) - 0.5) + 16 * (grit - 0.5))
    m.darken(t, s, (9 * step(0.004, -0.004, off) - 2) * step(0.026, 0.030, high) * ~plain * ~wide)  # the rear half of a link lies lower
    # Bare steel along the edges of the cleats, the middle of a cleat keeps its dirt.
    ridge = step(0.030, 0.012, m.edge_distance(t)[s] + 0.022 * (grit - 0.5))
    crest = step(0.022, 0.030, high) * ridge * step(0.44, 0.56, noise(p[s], (15, 5, 5), 3, 374)) * ~wide * (m.edge_distance(t)[s] < 0.016)
    t.col[s] = mix(t.col[s], rgb(150, 145, 136), 0.75 * crest)
    # Every link is made of two shoes with a joint between them.
    joint = np.where(wide, np.abs((ax[s] / 0.255 + 0.5) % 1 - 0.5) * 0.255, np.abs(ax[s] - 0.518))
    clear = step(0.42, 0.62, each(376)) * ~plain  # on some links it is worn shut
    m.darken(t, s, (18 * step(0.011, 0.005, joint) + 4 * step(0.030, 0.012, joint)) * clear)
    t.h[s] -= 0.006 * step(0.011, 0.005, joint) * clear
    # Two pockets in each link, one per shoe: they make it a casting and not a plank.
    pocket = step(0.052, 0.044, np.min([np.abs(ax[s] - c) for c in (0.422, 0.612)], axis=0)) * step(0.018, 0.012, np.abs(off + 0.008))
    pocket = pocket * step(0.026, 0.030, high) * ~plain * ~wide
    m.darken(t, s, 17 * pocket)
    t.h[s] -= 0.007 * pocket
    # Earth: about a third of the surface, much on one link and little on the next; it fills the joints too.
    mud = noise(p[s], (11, 9, 11), 4, 373) + 0.20 * (each(377) - 0.5) + 0.10 * (grit - 0.5) + 0.05 * step(0.030, 0.016, high)
    mud = step(0.52, 0.58, mud) * (1 - 0.45 * plain)
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(rgb(106, 78, 44), (len(mud), 3)), 4 * wide + 22 * (grit - 0.5)), 0.86 * mud)
    m.darken(t, s, 12 * wide)
    m.darken(t, s, (12 * step(0.011, 0.002, high) + 14 * step(0.030, 0.018, high)) * ~plain * (np.abs(n[s, 0]) < 0.6) + 13 * (np.abs(n[s, 0]) > 0.6))
    gap = step(0.34, 0.42, np.abs((long / 0.125) % 1 - 0.5)) * plain
    m.darken(t, s, 22 * gap)
    t.h[s] -= 0.012 * gap
    t.rough[s], t.metal[s] = 0.82 - 0.3 * crest, 0.25 * crest

    # --- The owner's colour.
    s = t["face"]
    enamel(t, s, 1, 1, chips=0.0)
    knocks(t, s, [(0.79, 0.24, 0.51), (0.79, 0.52, 0.68), (0.79, 0.72, 0.41), (0.79, 1.02, 0.67), (0.79, 1.27, 0.56), (0.79, 0.99, 0.18), (0.79, 1.22, 0.17)], 0.11)
    # A few thin runs from the upper edge and the hubs.
    q = np.stack([y[s] * 30, z[s] * 1.3, 0 * z[s]], 1).astype(np.float32)
    m.darken(t, s, 9 * step(0.68, 0.76, noise(q, 1.0, 2, 387)) * step(0.36, 0.44, noise(p[s], 6, 2, 388)))
    for _, (_, cy, cz), _, _ in (ROLLS["upper"], ROLLS["lower"]):
        r = np.hypot(y[s] - cy, z[s] - cz) + 0.030 * (noise(p[s], 30, 3, 389) - 0.5)
        m.darken(t, s, 12 * step(0.086, 0.070, r))
    m.seam(t, s, np.where(z[s] > 0.44, np.abs(y[s] - 0.700), 9), "flap")
    bolts(t, s, y[s], z[s], [(0.200, 0.530), (0.200, 0.625), (0.740, 0.480), (0.760, 0.665)], 0.010)
    # Its number, as on Westwood's machine: large, pale, worn, upright on both sides.
    word, tall = text_mask("BT-16"), 0.104
    broad = tall * word.shape[1] / word.shape[0] * 1.06
    right = np.where(x[s] > 0, y[s] - 0.452, 0.452 - y[s])
    word = stamp(word, right / broad + 0.5, (z[s] - 0.584) / tall + 0.5) * (np.abs(n[s, 0]) > 0.6)
    word = word * (1 - 0.75 * step(0.60, 0.68, noise(p[s], 24, 4, 390)))
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(rgb(188, 180, 168), (len(word), 3)), 14 * (noise(p[s], 40, 3, 398) - 0.5)), 0.9 * word)
    t.team[s] *= 1 - step(0.15, 0.6, word)
    t.metal[s] *= 1 - word
    enamel(t, t["team"], 3, 9, chips=0.0)
    knocks(t, t["team"], [(0.320, 0.300, 0.752), (0.220, -0.300, 0.752), (0.320, -0.700, 0.752), (0.270, -1.390, 0.740), (0.320, -0.950, 0.150)], 0.10, 1)
    s = t["team"] & (y < 0.53) & (y > -1.04) & (n[:, 2] > 0.6)
    m.seam(t, s, np.min([np.abs(y[s] - c) for c in (0.140, -0.560)], axis=0), "flap")
    s = t["arm"]
    red = s & (y < -0.335 + 0.03 * (noise(p, 25, 3, 381) - 0.5))
    skin(t, s, "nod_dark", -8, 15, rust=0.3)
    enamel(t, red, 3, 4)
    red = t["rib"] & (y > -0.80)
    enamel(t, red, -4, 5)
    wall = np.minimum.reduce([0.600 - z, 0.215 - y, y + 0.395, z - 0.420 - 0.62 * (-0.05 - y), z - 0.300]) + 0.010 * (noise(p, 32, 3, 382) - 0.5)
    enamel(t, t["skirt"] & flank & (wall > 0), -8, 6)
    s = t["ram"] & (ax > 0.5)
    enamel(t, s & (np.abs(y - 0.330) < 0.045 + 0.02 * (noise(p, 30, 3, 383) - 0.5)), -6, 7)

    # --- Black: openings, wells, throat; in the throat two wedges in the owner's colour, as in the render.
    skin(t, t["well maw"], "machinery", -10, 16, wear=0.0, black=True)
    s = t["maw"]
    nod.nod_black(t, s, 0.75)
    wedge = t["maw"] & (n[:, 1] > 0.5) & (0.110 - np.abs(ax - 0.300 - 0.5 * (z - 0.40)) > 0) & (np.abs(z - 0.40) < 0.135)
    enamel(t, wedge, -10, 8, chips=0.3)
    nod.nod_black(t, t["well"], 0.55)
    s = t["gun"]
    m.darken(t, s, 22 * step(0.80, 0.95, y[s]) + 14 * (noise(p[s], (4, 18, 4), 3, 384) - 0.5))
    nod.nod_black(t, s, (n[s, 1] > 0.6) * step(0.028, 0.022, np.hypot(ax[s] - GUN_X, z[s] - GUN_Z)))
    slot = step(0.009, 0.006, np.abs(z[s] - GUN_Z)) * step(0.040, 0.036, np.abs(y[s] - 0.900)) * (np.abs(n[s, 0]) > 0.5)
    nod.nod_black(t, s, slot)
    s = t["deck"] & (y < -0.98) & (n[:, 2] > 0.7) & (ax < 0.15)
    nod.nod_slot(t, s, ((x[s] / 0.050 + 0.5) % 1 - 0.5) * 0.050, np.minimum(0.045 - np.abs(y[s] + 1.060), 0.120 - ax[s]), 0.014, 0.008)

    # --- Tank: a row of yellow marks on each shoulder, the sign on its back.
    s = t["tank"] & (n[:, 2] > 0.25)
    mark = step(0.0, 0.006, np.minimum(0.034 - np.abs(((y[s] + 0.03) / 0.145 % 1 - 0.5) * 0.145), 0.019 - np.abs(ax[s] - 0.158))) * (y[s] < 0.115) * (y[s] > -0.755)
    mark = mark * step(0.80, 0.70, noise(p[s], 30, 3, 385))
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["warning"], (len(mark), 3)), -4 + 14 * (noise(p[s], 24, 3, 386) - 0.5)), 0.92 * mark)
    t.metal[s] *= 1 - mark
    s = t["tank"] & (n[:, 2] > 0.85)
    sign(t, s, -x[s], -(y[s] + 0.240), 0.200, worn=0.6, tone=170)

    # Dust from below, on everything that stands low.
    s = t["skirt track hull frame ram flap face fore hub"]
    w = 0.42 * step(0.26, 0.03, z[s] + 0.16 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(92, 73, 48), w * (1 - 0.5 * t.team[s]))
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)

    s = t["lamp"]
    lens(t, s, np.hypot((ax[s] - LAMP[0]) * 1.28, z[s] - LAMP[1]), 0.056)
    s = t["tail"]
    t.col[s], t.glow[s], t.rough[s] = rgb(128, 18, 12), rgb(105, 12, 7), 0.3
