"""Nod Stealth Tank, 2.07 m long and as wide. Front is +Y.

Shapes after Westwood's render: a low cab with a big slanted window in a thick frame, four launching tubes sunk into the front slope of the
roof, a roof that rounds off to the back, and four fat limbs that meet at toothed joints beside the body, each with a rounded hood over a
broad roller and a cyan lens at its outer end. Size, plan and team areas after the original voxel model (STNK, 0.059 m per voxel). No
separate turret in the original. The outer two tubes are the muzzles: `primary_fire_offset` of the art file lies in the mouth of the left
one, and the game mirrors every second shot."""
import math

NAME = "nod_stealth_tank"
FOLDER, ART = "vehicles/nod", "vehicles/nod_stealth_tank_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 47  # keeps the eight-sided limbs and hoods round
# The owner's band, painted on the shoulder of the hull: (y, lower edge, upper edge); above the fold of the hull it simply ends there.
BAND = [(-0.600, 0.440, 0.482), (-0.360, 0.462, 0.600), (0.240, 0.452, 0.600), (0.530, 0.350, 0.446)]
PARTS = ["hull", "roof", "glass", "frame", "steel", "dark", "roller", "cyan", "lamp", "tail", "torn", "hood", "arm", "joint", "inner"]

ROLL_R, ROLL_X, ROLL_Y, ROLL_W = 0.170, 0.765, 0.765, 0.205
JOINT = (0.560, 0.105, 0.345)
# name: (left side, back end). The back right limb is the front left one turned round, and so on.
LIMBS = {"fr": (False, 0), "fl": (True, 0), "rl": (False, 180), "rr": (True, 180)}
CUT = 16
# Front slope of the roof, from its upper to its lower edge: (y, z, half width). The tubes sit in its middle.
SLOPE = ((0.140, 0.685, 0.172), (0.335, 0.555, 0.231))
TUBE_R = 0.040


def sides(name):
    mirror, turn = LIMBS[name]
    s = 1 if turn == 0 else -1
    return s * (-1 if mirror else 1), s


def arch(y, side):
    """Ring for a loft that grows towards +Y, from the points (x, z) of the right half, bottom to top."""
    return [(-x, y, z) for x, z in side] + [(x, y, z) for x, z in side[::-1]]


def limb(b, name, turn):
    """Front right one."""
    from asset_lib import rect_y

    # Hood: rounded towards the front, ends drawn in.
    outline = [(0.500, 0.195), (1.022, 0.195), (1.036, 0.262), (1.012, 0.345), (0.945, 0.410), (0.830, 0.440), (0.640, 0.436), (0.505, 0.385)]

    def ring(x, k):
        return [(x, 0.77 + (y - 0.77) * k, 0.31 + (z - 0.31) * k if z > 0.2 else z) for y, z in outline]

    b.loft([ring(0.496, 0.86), ring(0.535, 1.0), ring(0.982, 1.0), ring(1.020, 0.90)], "hood")
    # Lens at the outer end.
    with b.at(loc=(1.014, 0.765, 0.305), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.112, -0.01, "joint"), (0.106, 0.018, "joint"), (0.090, 0.020, "cyan"), (0.058, 0.040, "cyan"), (0.0, 0.048, "cyan")], 14)
    # Arm from the hood to the joint: as thick as in the render, round at its end.
    b.loft([rect_y(0.560, -0.012, 0.345, 0.078, 0.082, 0.044), rect_y(0.560, 0.028, 0.345, 0.120, 0.124, 0.066), rect_y(0.560, 0.160, 0.350, 0.134, 0.140, 0.076),
            rect_y(0.585, 0.360, 0.362, 0.140, 0.132, 0.074), rect_y(0.660, 0.600, 0.352, 0.156, 0.098, 0.060)], "arm")
    with b.at(loc=(0.690, 0.112, 0.345), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.108, -0.055, "joint"), (0.104, 0.030, "joint"), (0.074, 0.034, "dark"), (0.066, 0.010, "dark"), (0.0, 0.010, "dark")], 14)
    b.bone = f"roller_{name}"
    first = len(b.bm.verts)
    with b.at(loc=(ROLL_X, ROLL_Y, ROLL_R), rot=(0, 90, 0)):
        r, w = ROLL_R, ROLL_W
        b.lathe((0, 0, 0), [(0.0, -w * 0.94, "dark"), (r * 0.62, -w * 0.94, "roller"), (r * 0.92, -w, "roller"), (r, -w * 0.93, "roller"), (r, w * 0.93, "roller"),
                            (r * 0.92, w, "roller"), (r * 0.62, w * 0.94, "dark"), (0.0, w * 0.94, "dark")], CUT)
        # Every other edge stands out: bars across the roller.
        b.bm.verts.ensure_lookup_table()
        for v in b.bm.verts[first:]:
            if abs(math.hypot(v.co.x, v.co.y) - r) < 1e-4:
                i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / CUT)) % CUT
                k = 1.0 if i % 2 == 0 else 0.955
                v.co.x, v.co.y = v.co.x * k, v.co.y * k


def roof(b):
    """Rounded block; its front slope is a plate with four real holes."""
    from kit import holed

    (y0, z0, w0), (y1, z1, w1) = SLOPE
    first = len(b.bm.faces)
    b.loft([arch(-0.800, [(0.180, 0.420), (0.158, 0.452), (0.090, 0.468)]), arch(-0.670, [(0.214, 0.480), (0.190, 0.553), (0.112, 0.580)]),
            arch(-0.440, [(0.232, 0.530), (0.208, 0.628), (0.128, 0.658)]), arch(y0, [(0.240, 0.545), (0.222, 0.645), (w0, z0)]),
            arch(y1, [(0.262, 0.500), (0.256, 0.535), (w1, z1)])], "roof", floor=False)
    b.bm.faces.ensure_lookup_table()
    for f in b.bm.faces[first:]:
        c = f.calc_center_median()
        if len(f.verts) == 4 and abs(c.x) < 0.01 and y0 < c.y < y1 and c.z > 0.57:
            b.bm.faces.remove(f)
            break
    else:
        raise RuntimeError("front slope not found")
    long = math.hypot(y1 - y0, z1 - z0)
    dy, dz = (y1 - y0) / long, (z1 - z0) / long

    def frame(u, v, w):
        """u to the right, v down the slope, w out of it."""
        return (u, y0 + dy * v - dz * w, z0 + dz * v + dy * w)

    def width(v):
        return w0 + (w1 - w0) * v / long

    for i in range(4):
        a, c = -1 + i / 2, -0.5 + i / 2
        mid = (a + c) / 2 * width(long / 2)
        corners = [(a * width(0), 0), (a * width(long), long), (c * width(long), long), (c * width(0), 0)]
        hole = [(mid + TUBE_R * math.cos(math.tau * k / 14), long / 2 + TUBE_R * math.sin(math.tau * k / 14)) for k in range(14)]
        holed(b, frame, corners, hole, "roof", 0.01, deep=0.085)


def shape(b, variant):
    from asset_lib import rect_y

    b.bone = "hull"
    b.loft([arch(-0.830, [(0.19, 0.25), (0.240, 0.36), (0.165, 0.440)]), arch(-0.700, [(0.25, 0.19), (0.315, 0.36), (0.228, 0.520)]),
            arch(-0.350, [(0.27, 0.17), (0.345, 0.37), (0.258, 0.580)]), arch(0.250, [(0.27, 0.17), (0.345, 0.37), (0.268, 0.572)]),
            arch(0.530, [(0.27, 0.19), (0.330, 0.35), (0.268, 0.525)])], "hull")
    # Window: a wedge of glass in a frame, over a thick lip with cut corners.
    b.loft([arch(0.505, [(0.262, 0.27), (0.246, 0.528)]), arch(0.560, [(0.262, 0.27), (0.244, 0.508)]), arch(0.775, [(0.232, 0.27), (0.224, 0.300)])], "glass", floor=False)
    b.loft([rect_y(0, 0.470, 0.235, 0.312, 0.058, 0.025), rect_y(0, 0.705, 0.235, 0.300, 0.058, 0.025), rect_y(0, 0.832, 0.240, 0.222, 0.040, 0.018)], "frame")
    b.beam((-0.268, 0.540, 0.530), (0.268, 0.540, 0.530), 0.070, 0.046, "frame")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.beam((0.240, 0.790, 0.272), (0.266, 0.530, 0.528), 0.054, 0.056, "frame")
            # Trunnion between the body and the limbs.
            b.prism([(0.26, -0.30, 0.20), (0.50, -0.20, 0.23), (0.50, 0.20, 0.23), (0.26, 0.30, 0.20)],
                    [(0.26, -0.27, 0.41), (0.50, -0.17, 0.41), (0.50, 0.17, 0.41), (0.26, 0.27, 0.41)], "dark", floor=True)
            # Hatch with two windows under the band.
            b.prism([(0.300, -0.29, 0.35), (0.392, -0.29, 0.35), (0.392, 0.19, 0.35), (0.300, 0.19, 0.35)],
                    [(0.280, -0.27, 0.500), (0.352, -0.27, 0.482), (0.352, 0.17, 0.482), (0.280, 0.17, 0.500)], "steel")
            b.box((0.150, 0.834, 0.241), (0.090, 0.022, 0.040), "lamp", floor=True)
            b.box((0.150, -0.838, 0.375), (0.075, 0.024, 0.032), "tail", floor=True)
    roof(b)
    # Engine at the back: grille and two aerials.
    b.box((0, -0.836, 0.320), (0.17, 0.028, 0.11), "dark", floor=True)
    for x, y, top in ((0.115, -0.420, 1.02), (0.160, -0.500, 0.88)):
        b.tube([(x, y, 0.61), (x, y, 0.68), (x, y - 0.012, top)], [0.022, 0.016, 0.011], 5, "dark", cap=True)
    for name, (mirror, turn) in LIMBS.items():
        b.bone = f"limb_{name}"
        with b.at(rot=(0, 0, turn), mirror=mirror):
            limb(b, name, turn)
    from kit import prune

    prune(b, keep=("roller", "cyan"), turns=24, ups=(8, 30, 60))  # last: Builder.at() counts vertices, so nothing may be built after it


JOINTS = {"hull": (None, (0, 0, 0.35))}
for _n in LIMBS:
    _x, _y = sides(_n)
    JOINTS[f"limb_{_n}"] = (None, (JOINT[0] * _x, JOINT[1] * _y, JOINT[2]))
    JOINTS[f"roller_{_n}"] = (f"limb_{_n}", (ROLL_X * _x, ROLL_Y * _y, ROLL_R))


def idle(t):
    return {"hull": ((0, 0, 0.004 * math.sin(math.tau * t)), (0.25 * math.sin(math.tau * t + 1), 0, 0))}


def move(t):
    # Four turns of the rollers in 0.9 s are 4.8 metres per second.
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.010 * math.sin(2 * a)), (0.9 * math.sin(2 * a + 1), 0.8 * math.sin(a), 0))}
    for i, n in enumerate(LIMBS):
        lift = 1.5 * max(0.0, math.sin(2 * a + 1.8 * i)) ** 2
        pose[f"limb_{n}"] = ((0, 0, 0), (lift * sides(n)[1], 0, 0))
        pose[f"roller_{n}"] = ((0, 0, 0), (-360 * 4 * t, 0, 0))
    return pose


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 8)
    return {"hull": ((0, -0.025 * kick, -0.010 * kick), (3.0 * kick, 0, 0))}


CLIPS = {"idle": (2.4, idle), "move": (0.9, move), "fire": (0.45, fire)}


# Paint helpers of the Nod vehicles, first written for the Tick Tank; own copies, so that a change there does not change this model.
def bolts(t, sel, u, v, places, r=0.011):
    """Bolt heads: u, v: metres in the plane of the face; places: [(u, v)]."""
    import materials as m
    import numpy as np
    from paint_lib import step

    d = np.min([np.hypot(u - a, v - c) for a, c in places], axis=0)
    m.darken(t, sel, 9 * step(1.7 * r, 1.1 * r, d) - 24 * step(r, 0.7 * r, d))
    t.h[sel] += 0.004 * step(r, 0.6 * r, d)


def skin(t, sel, name="machinery", tone=0.0, seed=0, wear=1.0, rain=1.0, rust=0.0, cast=(285, 1.5), black=False, brushed=1.0):
    """Calm paint for the plates of a vehicle: one even tone without clouds, brushed grain, thin runs down the sides; bare metal only in small
    hard-edged chips and short scratches along the edges, in some places. wear, rain, rust: 0 to 1 and a little more. cast: hue and C of the
    grey; the sun of the game adds the yellow. brushed: strength of the grain; black: half metal, so that the sky does not lift the darkest plates."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    p, d, up = t.p[sel], m.edge_distance(t)[sel], np.abs(t.n[sel, 2])
    u, v = m.flat(t, sel)
    zero = 0 * u + 3.1 * seed
    grain = 0.55 * (noise(p, 62, 2, 401) - 0.5) + 0.45 * (noise(np.stack([u * 9, v * 110, zero], 1).astype(np.float32), 1.0, 2, 402) - 0.5)
    grain = brushed * grain
    lane = step(0.56, 0.70, noise(np.stack([u * 42, v * 1.7, zero], 1).astype(np.float32), 1.0, 3, 403)) * step(0.80, 0.40, up)
    by = tone + 13 * grain + 5 * (noise(p, 1.1, 2, 404 + seed) - 0.5) - 6 * rain * lane
    t.col[sel] = m.shade(np.broadcast_to(m.P[name], (len(p), 3)), by)
    m.retint(t, sel, to=cast)
    t.metal[sel], t.team[sel] = 0.46 * black, 0
    t.rough[sel] = np.clip(0.62 + 0.5 * grain, 0.45, 0.8)
    t.h[sel] += 0.0006 * grain
    # Chips and scratches: they keep to the edges.
    where = step(0.50, 0.55, noise(p, 5.5, 3, 405 + seed))
    chip = step(0.0075, 0.0055, d + 0.024 * (noise(p, 34, 3, 406 + seed) - 0.44)) * where
    q = np.stack([(u * 0.5 + v * 0.87) * 8, (v * 0.5 - u * 0.87) * 120, zero], 1).astype(np.float32)
    cut = step(0.73, 0.77, noise(q, 1.0, 2, 407)) * step(0.060, 0.020, d) * where
    w = wear * np.maximum(0.85 * chip, 0.55 * cut)
    t.col[sel] = mix(t.col[sel], rgb(140, 140, 141), w)
    if rust:
        w = rust * step(0.62, 0.70, noise(np.stack([u * 15, v * 7, zero], 1).astype(np.float32), 1.0, 4, 408) + 0.05 * step(0.05, 0.0, d))
        t.col[sel] = mix(t.col[sel], rgb(112, 76, 38), 0.8 * w)
        t.rough[sel] = mix(t.rough[sel], np.float32(0.88), w)


def enamel(t, sel, tone=0.0, seed=0, chips=1.0, cuts=0.0):
    """The owner's colour as in the renders of the vehicles: even and saturated; dark chips on the edges only, faint runs on the sides. cuts: a
    few parallel scratches, 0 or 1. The hue is the owner's: every tone here is neutral. Keep finish() and grime() away from it."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step

    if not sel.any():
        return
    p, d, up = t.p[sel], m.edge_distance(t)[sel], np.abs(t.n[sel, 2])
    u, v = m.flat(t, sel)
    zero = 0 * u + 2.3 * seed
    grain = noise(p, 55, 2, 421) - 0.5
    lane = step(0.55, 0.70, noise(np.stack([u * 34, v * 1.6, zero], 1).astype(np.float32), 1.0, 3, 422)) * step(0.85, 0.45, up)
    by = tone + 9 * grain + 12 * (noise(p, 1.6, 2, 423 + seed) - 0.5) - 7 * lane - 5 * step(0.05, 0.0, d) * step(0.45, 0.60, noise(p, 7, 3, 424 + seed))
    if cuts:
        q = np.stack([(u * 0.93 + v * 0.36) * 2.6, (v * 0.93 - u * 0.36) * 60, zero], 1).astype(np.float32)
        by += 26 * cuts * step(0.80, 0.84, noise(q, 1.0, 2, 425 + seed)) * step(0.55, 0.62, noise(p, 2.6, 2, 426 + seed))
    t.col[sel] = m.shade(np.broadcast_to(m.P["team"], (len(p), 3)), by)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.rough[sel] = 0.25, np.clip(0.52 + 0.4 * grain, 0.4, 0.75)  # a little metal keeps the grey of the sky out of the colour
    t.ao[sel] = np.maximum(t.ao[sel], 0.80)
    chip = chips * step(0.0085, 0.0060, d + 0.026 * (noise(p, 30, 3, 427 + seed) - 0.44)) * step(0.52, 0.57, noise(p, 5.0, 3, 428 + seed))
    t.col[sel] = mix(t.col[sel], m.shade(np.broadcast_to(m.P["primer"], (len(p), 3)), -10 + 12 * grain), step(0.0, 0.45, chip))
    t.team[sel] = 1 - step(0.50, 0.90, chip)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.8), chip)
    t.h[sel] -= 0.0015 * chip


def sign(t, s, right, up, width, mask=1.0, worn=0.45, tone=250):
    """The Brotherhood's sign from paint_lib on the texels s: a black shield, on it frame and tail in the owner's colour, worn
    like the paint around it. right, up: metres from its middle, as the onlooker sees them; width: metres across the frame; tone: how pale
    the lines are before the owner's colour comes on them."""
    import numpy as np
    from paint_lib import mix, nod_emblem, nod_shield, noise, rgb, stamp, step

    n = int(np.clip(width * t.density, 48, 512))  # as fine as the texture, so that the thin parts stay smooth
    mark, shield = (m(n * 8).reshape(n, 8, n, 8).mean((1, 3)) for m in (nod_emblem, nod_shield))
    u, v = np.asarray(right) / width, np.asarray(up) / width
    p = t.p[s]
    chips = 1 - worn * step(0.64, 0.72, noise(p, 34, 3, 55))
    # A narrow black rim outside the frame, for signs on plates of the owner's colour.
    shield = stamp(shield, u / 1.09 + 0.5, v / 1.09 + 0.5) * mask * (1 - 0.5 * worn * step(0.70, 0.76, noise(p, 34, 3, 57)))
    mark = stamp(mark, u + 0.5, v + 0.5) * mask * chips
    # Paler than the full colour of the owner, so that it stands out from the black in the shade as well.
    t.col[s] = mix(mix(t.col[s], rgb(17, 16, 18), 0.96 * shield), rgb(tone, tone, tone), mark)
    t.team[s] = np.maximum(t.team[s] * (1 - shield), 0.90 * mark)
    t.ao[s] = np.maximum(t.ao[s], 0.9 * mark)
    t.rough[s], t.metal[s] = mix(t.rough[s], 0.62, shield), t.metal[s] * (1 - shield)


def owner_field(t, sel, d, *args, over=0.006, fade=0.0, **k):
    """enamel() where d < 0, with a smooth edge: d is the distance in metres outside of it, one value for each texel of sel. What lies there
    already stays beside it. The owner's mask reaches `over` metres over that dark paint, else a pale line shows where the blurred mask only half
    covers the pale paint. fade: metres in which the mask then runs out, for a border in the middle of a plate."""
    import numpy as np
    from paint_lib import mix, step

    index = np.flatnonzero(sel)[d < 0.004]
    inside = np.zeros(len(sel), bool)
    inside[index] = True
    before = [a[index].copy() for a in (t.col, t.rough, t.metal, t.ao, t.h)]
    enamel(t, inside, *args, **k)
    w = step(-0.008, -0.001, d[d < 0.004])
    for a, old in zip((t.col, t.rough, t.metal, t.ao, t.h), before):
        a[index] = mix(a[index], old, w)
    near = (d > -0.008) & (d < over + fade)
    t.team[np.flatnonzero(sel)[near]] = step(over + fade, over, d[near]) if fade else 1


def cover(t, dark, reach=0.014):
    """The owner's mask runs on over dark paint that touches the owner's colour across a fold, for the same reason as in owner_field()."""
    import numpy as np
    from scipy.spatial import cKDTree

    index = np.flatnonzero(dark & (t.team < 0.05))
    near, _ = cKDTree(t.p[t.team > 0.9]).query(t.p[index], distance_upper_bound=reach)
    t.team[index[near < reach]] = 1


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, ay = np.abs(x), np.abs(y)
    top = n[:, 2] > 0.6

    def groove(sel, d, width=0.011, by=20):
        """Dark joint at d = 0, metres."""
        w = step(width, 0.4 * width, np.abs(d))
        m.darken(t, sel, by * w)
        t.h[sel] -= 0.003 * w

    # One black skin, in three steps: body darkest, then limbs, then hoods and frame.
    skin(t, t["hull"], "machinery", -9, 1, wear=0.7, black=True)
    skin(t, t["roof"], "machinery", -4, 2, wear=0.8, black=True)
    skin(t, t["arm"], "machinery", -1, 3, wear=0.5)
    skin(t, t["hood"], "nod_dark", -9, 4, wear=0.8)
    skin(t, t["frame"], "nod_dark", -2, 5, wear=0.15)  # worn edges would draw a pale line round the window
    skin(t, t["joint"], "nod_main", -2, 6, wear=0.4)
    skin(t, t["steel"], "steel_dark", -15, 7, wear=0.3)
    skin(t, t["dark"], "machinery", -10, 8, wear=0.0, rain=0.0, black=True)

    # Roof: a joint before the rounded back. None along the owner's fields, it would read as their outline.
    s = t["roof"]
    groove(s, np.where(n[s, 2] > 0.2, y[s] + 0.455, 9))
    # Limbs: the curved joints of the render, from the ring over the back of the arm, and the edge of the hood.
    s = t["arm"]
    groove(s, ay[s] - 0.250 - 0.9 * np.abs(ax[s] - 0.555), 0.012, 24)
    groove(s, ay[s] - 0.520, 0.011, 20)
    # Hoods: broad flat ribs over the curved front, below a cross joint.
    s = t["hood"]
    front = step(0.885, 0.895, ay[s]) * (np.abs(n[s, 0]) < 0.6) * step(0.225, 0.240, z[s])
    rib = step(0.017, 0.024, np.abs((ax[s] / 0.105) % 1 - 0.5) * 0.105)
    m.darken(t, s, front * (9 - 16 * rib))
    t.h[s] += 0.005 * front * rib
    groove(s, np.where((np.abs(n[s, 0]) < 0.6) & (z[s] > 0.3), ay[s] - 0.885, 9), 0.011, 20)
    m.darken(t, s, 16.0 * (n[s, 2] < -0.7))
    dark = t["hull roof arm hood frame joint steel dark"]
    m.finish(t, dark, 0.35)
    t.metal[t["steel joint"]] = 0.3
    t.rough[t["steel joint"]] = np.maximum(t.rough[t["steel joint"]], 0.7)  # else their ends mirror the sky as pale patches

    # Mud from the rollers, in ragged patches over the foot of the hoods.
    s = t["hood"]
    w = step(0.36, 0.20, z[s] + 0.20 * (noise(p[s], 9, 4, 42) - 0.5)) * step(0.42, 0.58, noise(p[s], 15, 4, 43))
    t.col[s] = mix(t.col[s], rgb(98, 82, 58), 0.55 * w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)
    s = t["hull frame arm"]
    w = 0.30 * step(0.34, 0.18, z[s] + 0.14 * (noise(p[s], 9, 4, 44) - 0.5))
    t.col[s] = mix(t.col[s], rgb(90, 74, 52), w)

    # Launching tubes: black panel round the inner two, as in the render, black bores.
    (y0, z0, w0), (y1, z1, w1) = SLOPE
    s = t["roof"] & (y > y0 + 0.004) & (y < y1 - 0.004) & (n[:, 1] > 0.3) & (ax < 0.24)
    half = np.interp(y[s], (y0, y1), (w0, w1)) * 0.5
    nod.nod_black(t, s, 0.8 * step(0.0, 0.006, half - ax[s]))
    nod.nod_black(t, t["torn inner"], 1.0)

    # Window: dark teal glass, lighter towards the sky, one broad and one thin reflection.
    s = t["glass"]
    c = mix(rgb(9, 17, 20), rgb(36, 62, 66), step(0.29, 0.52, z[s]))
    slant = x[s] + 0.55 * (z[s] - 0.40)
    shine = step(0.050, 0.030, np.abs(slant - 0.05)) + 0.6 * step(0.014, 0.006, np.abs(slant - 0.125))
    c = mix(c, rgb(84, 116, 120), 0.40 * shine * (n[s, 1] > 0.3))
    t.col[s], t.rough[s], t.metal[s] = c * (0.9 + 0.2 * noise(p[s], 20, 2, 51))[:, None], 0.50, 0.75  # smoother glass mirrors the sky; metal, because its gloss is as dark as its colour
    t.ao[s] = np.minimum(t.ao[s], 0.45)

    # The owner's colour. Bands over the shoulders; fields on the roof and on the hoods, at the places of the voxel model, inside the plates.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.5) & (n[:, 2] > 0.1)
    at, low, high = zip(*BAND)
    d = np.max([np.interp(y[s], at, low) - z[s], z[s] - np.interp(y[s], at, high), at[0] - y[s]], axis=0)
    owner_field(t, s, d, 11, 1, chips=0.0, over=0.014)
    cover(t, t["hull"] & ~s)

    # Those fields simply end against the dark paint: no border, no groove.
    s = t["roof"] & top & (y < 0.12) & (y > -0.45)
    owner_field(t, s, -m.box(ax[s], y[s], 0.024, 0.160, -0.405, 0.105, 0.03), 12, 2, chips=0.0, cuts=0.5, over=0.003, fade=0.004)
    s = t["hood"] & top
    owner_field(t, s, -m.box(ax[s], ay[s], 0.610, 0.930, 0.665, 0.850, 0.03), 12, 3, chips=0.0, cuts=0.5, over=0.003, fade=0.004)

    # Hatch: pale frame with a small and a big window.
    s = t["steel"] & (np.abs(n[:, 0]) > 0.5)
    u, v = np.sign(x[s]) * 0 + y[s], z[s]
    for a, h in ((-0.155, 0.095), (0.075, 0.055)):
        nod.nod_black(t, s, step(0.004, -0.002, np.maximum(np.abs(u - a) - h, np.abs(v - 0.418) - 0.036)))
    # Rings of the joints: teeth round the dark hole.
    s = t["joint"] & (ay < 0.25) & (ax > 0.55) & (np.abs(n[:, 0]) > 0.6)
    a, r = np.degrees(np.arctan2(z[s] - JOINT[2], ay[s] - 0.112)), np.hypot(z[s] - JOINT[2], ay[s] - 0.112)
    nod.nod_black(t, s, step(0.093, 0.088, r) * line(a, 30, 14))
    s = t["dark"] & (ax > 0.64) & (ay < 0.25)
    nod.nod_black(t, s)
    # Bolts at the corners of the hoods, sparse.
    s = t["hood"] & top
    bolts(t, s, ax[s], ay[s], [(0.555, 0.68), (0.972, 0.68), (0.555, 0.85), (0.972, 0.85)])

    # The sign on the slope at the back of the roof.
    s = t["roof"] & (y < -0.46) & (n[:, 2] > 0.5)
    sign(t, s, x[s], (y[s] + 0.565) / 0.93, 0.190, worn=0.4, tone=200)
    # Grille at the back.
    s = t["dark"] & (y < -0.83)
    t.col[s], t.metal[s] = rgb(84, 84, 87), 0.3
    nod.nod_slot(t, s, ((z[s] / 0.030 + 0.5) % 1 - 0.5) * 0.030, 0.075 - ax[s], 0.009, 0.006)

    # Rollers: black rubber, worn pale bars, mud.
    s = t["roller"]
    t.ao[s] = np.maximum(t.ao[s], 0.80)  # they turn, so no side of them stays in the shade
    cy, sx = np.sign(y[s]) * ROLL_Y, np.abs(ax[s] - ROLL_X)
    r = np.hypot(y[s] - cy, z[s] - ROLL_R)
    a = np.degrees(np.arctan2(z[s] - ROLL_R, y[s] - cy))
    bar = line(a - 135, 45, 15) * step(0.145, 0.155, r)
    c = mix(rgb(30, 29, 28), rgb(50, 46, 42), noise(p[s], 16, 4, 52))
    c = mix(c, rgb(112, 108, 102), 0.75 * bar)
    c = mix(c, rgb(98, 78, 52), 0.50 * step(0.45, 0.70, noise(p[s], 8, 4, 53)) * (1 - 0.5 * bar))
    t.col[s] = c * (1 - 0.6 * line(sx - 0.10, 9, 0.012) * step(0.15, 0.16, r))[:, None]
    t.rough[s], t.metal[s] = 0.85 - 0.3 * bar, 0.2 * bar
    t.h[s] += 0.006 * bar

    # Cyan lenses: flat and bright in the render; a little darker at the rim, so that they read as glass.
    s = t["cyan"]
    r = np.hypot(ay[s] - 0.765, z[s] - 0.305)
    c = mix(rgb(20, 74, 80), rgb(108, 232, 232), step(0.100, 0.070, r))
    t.col[s], t.glow[s], t.rough[s] = c, rgb(30, 150, 158) * step(0.098, 0.060, r)[:, None], 0.2
    s = t["lamp"]
    d = np.maximum(np.abs(ax[s] - 0.150) - 0.036, np.abs(z[s] - 0.241) - 0.013)
    core = step(0.0, -0.006, d) * (n[s, 1] > 0.5)
    t.col[s] = mix(np.broadcast_to(rgb(26, 27, 31), (len(d), 3)), rgb(255, 248, 230), core)
    t.glow[s], t.rough[s] = rgb(255, 240, 206) * core[:, None], 0.25
    s = t["tail"]
    d = np.maximum(np.abs(ax[s] - 0.150) - 0.030, np.abs(z[s] - 0.375) - 0.010)
    core = step(0.0, -0.005, d) * (n[s, 1] < -0.5)
    t.col[s], t.glow[s], t.rough[s] = mix(np.broadcast_to(rgb(28, 13, 12), (len(d), 3)), rgb(150, 20, 13), core), rgb(150, 16, 9) * core[:, None], 0.3
