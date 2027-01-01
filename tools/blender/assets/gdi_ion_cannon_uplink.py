"""GDI Ion Cannon Uplink (GAPLUG3, sprite GAPLUG_F), a plug-in of the GDI Upgrade Center: a round tower with a gallery, and on
its neck a turning head with a house and a tall curved reflector, the feed on an arm in front of it.

After Westwood's render of the early radar, where it stands on the left mount (gdi_radar/renders/01), with the heights and the
ribbed drum of the sprite. Origin, mounting and the clip "idle" as in gdi_seeker_control.py."""
import math

from kit import FOOT, STEP, Hidden, bevelled, burst, chunks, prune, smooth, solid

NAME = "gdi_ion_cannon_uplink"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_ion_cannon_uplink_art.tres"
SIZE = 1024
VARIANTS = ("", "damaged")
PARTS = ["sand", "gold", "brown", "olive", "steel", "dark", "mirror", "back", "torn"]
BEVEL = 0.010
SHARP = 30.0
GROUND = False
AO_IN_COLOUR, DOUBLE = 0.0, True

DRUM, GALLERY = 0.500, 0.655
FLOOR = 0.840  # of the gallery
NECK = 1.500  # where the head turns
PLATFORM = 1.665
WIDTH = 0.345  # half of the reflector
# Section of the reflector as (y, z), from the lower lip to the upper one: hollow towards -Y.
CURVE = [(-0.500 + 0.235 * (1 - ((i - 3.5) / 3.5) ** 2) + 0.010 * i, 1.965 + 0.094 * i) for i in range(8)]
RAIL = 0.15


def tower(b, damaged):
    segs = 24
    back = 135 + 180 / segs
    b.bone = "tower"
    first = len(b.bm.faces)
    b.lathe((0, 0, 0), [(FOOT, 0.0, "dark"), (FOOT, 0.075, "dark"), (0.515, 0.085, "gold"), (0.525, 0.235, "gold"), (0.505, 0.270, "dark"), (0.475, 0.285, "dark"), (0.475, 0.330, "brown"),
                        (0.490, 0.500, "brown"), (0.500, FLOOR - 0.165, "dark"), (0.630, FLOOR - 0.120, "olive"), (GALLERY, FLOOR - 0.095, "olive"), (GALLERY, FLOOR + 0.030, "olive"), (0.625, FLOOR + 0.030, "olive"),
                        (0.625, FLOOR, "olive"), (0.27, FLOOR, "olive")], segs, back=back)
    if damaged:
        from mathutils import Vector

        spot = Vector((0.36, -0.42, 0.56))
        burst(b, first, lambda c: ((c - spot) * Vector((1, 1, 0.62))).length < 0.30 and c.z > 0.30, (0, 0, 0.56), 0.05, 0.05, 8)
        b.lathe((0, 0, 0), [(0.40, 0.25, "torn"), (0.40, FLOOR - 0.02, "torn"), (0, FLOOR - 0.02, "torn")], 12)
        for p, q in (((0.17, -0.40, 0.30), (0.20, -0.46, 0.62)), ((0.40, -0.24, 0.30), (0.45, -0.25, 0.56)), ((0.33, -0.33, FLOOR - 0.025), (0.45, -0.50, 0.70)), ((0.24, -0.36, FLOOR - 0.025), (0.27, -0.53, 0.75))):
            b.beam(p, q, 0.034, 0.034, "steel")
    # Ribs under the gallery.
    for i in range(16):
        a = 360 / 16 * i + 11.25
        # The two sides that the player never sees need none.
        if 95 < a < 175 or damaged and 268 < a < 348:
            continue
        b.ridge((0, 0, 0), a, 0.085, [(0.535, FLOOR - 0.375), (0.555, FLOOR - 0.335), (0.625, FLOOR - 0.125)], [(0.485, FLOOR - 0.375), (0.490, FLOOR - 0.335), (0.500, FLOOR - 0.125)], "sand")
    # Railing: thick enough to be seen from the game's height.
    n = 24
    spots = [(0.632 * math.cos(math.radians(360 / n * i + 7.5)), 0.632 * math.sin(math.radians(360 / n * i + 7.5))) for i in range(n)]
    gone = set(range(n - 5, n)) if damaged else set()
    for i, (x, y) in enumerate(spots):
        if i not in gone and i % 3 == 0:
            b.tube([(x, y, FLOOR), (x, y, FLOOR + RAIL)], 0.026, 5, "dark")
    line = [i for i in range(n + 1)] if not damaged else [i for i in range(n - 5)]
    b.tube([(*spots[i % n], FLOOR + RAIL) for i in line], 0.028, 6, "dark", cap=damaged)
    # The neck with a box and a plate at its foot.
    b.lathe((0, 0, 0), [(0.315, FLOOR, "dark"), (0.310, FLOOR + 0.045, "brown"), (0.245, NECK - 0.115, "dark"), (0.262, NECK - 0.105, "dark"), (0.262, NECK - 0.020, "dark"), (0.20, NECK, "dark")], 14)
    bevelled(b, [(-0.10, FLOOR - 0.01), (0.10, FLOOR - 0.01), (0.10, FLOOR + 0.24), (-0.10, FLOOR + 0.24)], "x", -0.42, -0.22, "sand", 0.02, 0.018)
    with b.at(rot=(0, 0, -20)):
        bevelled(b, [(-0.13, FLOOR - 0.01), (0.13, FLOOR - 0.01), (0.11, FLOOR + 0.20), (-0.11, FLOOR + 0.20)], "y", -0.365, -0.26, "gold", 0.015, 0.015)
    for x, y, s in ((0.42, -0.20, 0.13), (0.30, 0.36, 0.15)):
        b.box((x, y, FLOOR + s * 0.45), (s, s, s * 0.9), "sand", yaw=25, taper=0.015)


def reflector(b, damaged):
    """The bent sheet, 5 cm thick, with a frame; the damaged one lacks a ragged piece."""
    thick = 0.045
    rows = []
    for i, (y, z) in enumerate(CURVE):
        p, q = CURVE[max(i - 1, 0)], CURVE[min(i + 1, len(CURVE) - 1)]
        d = math.hypot(q[0] - p[0], q[1] - p[1])
        rows.append((y, z, y + thick * (q[1] - p[1]) / d, z - thick * (q[0] - p[0]) / d))
    # How far each row reaches to both sides. The left upper corner is the one that stands against the ground in the player's view.
    right = [WIDTH] * 8 if not damaged else [WIDTH * k for k in (1, 1, 1, 1, 1, 0.93, 1, 0.75)]
    left = [-WIDTH] * 8 if not damaged else [-WIDTH * k for k in (1, 1, 0.82, 0.91, 0.39, 0.55, -0.05, -0.23)]
    with solid(b):
        front = [[b.bm.verts.new((x, y, z)) for x in (left[i], right[i])] for i, (y, z, _, _) in enumerate(rows)]
        rear = [[b.bm.verts.new((x, y, z)) for x in (left[i], right[i])] for i, (_, _, y, z) in enumerate(rows)]
        for i in range(7):
            b.face((front[i][0], front[i][1], front[i + 1][1], front[i + 1][0]), "mirror")
            b.face((rear[i][1], rear[i][0], rear[i + 1][0], rear[i + 1][1]), "back")
            b.face((front[i][0], front[i + 1][0], rear[i + 1][0], rear[i][0]), "torn" if damaged and i > 0 else "back")
            b.face((front[i][1], front[i + 1][1], rear[i + 1][1], rear[i][1]), "torn" if damaged and i > 3 else "back")
        for i in (0, 7):
            b.face((front[i][0], front[i][1], rear[i][1], rear[i][0]), "torn" if damaged and i else "back")
    for side in (front, rear):
        for i in range(7):
            b._seam(side[i][0], side[i + 1][0])
            b._seam(side[i][1], side[i + 1][1])
        for i in (0, 7):
            b._seam(*side[i])
    b._seam(front[0][0], rear[0][0])
    b._seam(front[7][0], rear[7][0])
    b._seam(front[0][1], rear[0][1])
    b._seam(front[7][1], rear[7][1])


def head(b, damaged):
    b.bone = "head"
    b.lathe((0, 0, 0), [(0.215, NECK - 0.005, "dark"), (0.440, NECK + 0.060, "gold"), (0.470, NECK + 0.085, "gold"), (0.470, PLATFORM - 0.020, "gold"), (0.450, PLATFORM, "olive"),
                        (0.0, PLATFORM, "olive")], 18)
    # Thick post under the house, the house itself with its cut roof, a door-like vent at each side.
    b.lathe((0, 0.10, 0), [(0.270, PLATFORM, "brown"), (0.255, PLATFORM + 0.29, "brown")], 12)
    z0, z1 = PLATFORM + 0.265, 2.52
    house = [(-0.265, z0), (0.265, z0), (0.265, z1 - 0.17), (0.150, z1), (-0.150, z1), (-0.265, z1 - 0.17)]
    bevelled(b, house, "y", -0.215, 0.405, "olive", 0.028, 0.024)
    for s in (-1, 1):
        b.box((0.272 * s, 0.12, z0 + 0.185), (0.045, 0.25, 0.25), "dark", floor=True)
        b.box((0.20 * s, -0.10, PLATFORM + 0.075), (0.13, 0.19, 0.16), "sand", taper=0.02)
    b.box((0, 0.12, z1 + 0.010), (0.17, 0.20, 0.05), "steel", taper=0.015)
    reflector(b, damaged)
    # A rib across the back of the reflector, the box at its lower lip, and the strut that carries both from the post.
    b.box((0, -0.222, 2.13), (0.55 if not damaged else 0.34, 0.09, 0.07), "gold", floor=True)
    bevelled(b, [(-0.13, 1.895), (0.15, 1.895), (0.15, 1.990), (-0.13, 1.990)], "y", -0.560, -0.400, "olive", 0.018, 0.016)
    for s in (-0.09, 0.09):
        b.beam((s, -0.12, 1.79), (s, -0.44, 1.925), 0.055, 0.060, "gold")
    # The arm with the feed, left of the middle.
    x = -0.14
    arm = [(x + 0.08, -0.46, 1.930), (x + 0.04, -0.63, 1.935), (x, -0.735, 2.030), (x, -0.745, 2.170)]
    if damaged:
        b.tube(arm[:3] + [(x - 0.03, -0.75, 2.07)], [0.044, 0.042, 0.034, 0.022], 5, "brown", cap=True)
    else:
        b.tube(arm, [0.052, 0.050, 0.044, 0.040], 5, "sand")
        with b.at(loc=(x, -0.730, 2.215), rot=(-78, 0, 0)):
            b.lathe((0, 0, 0), [(0.0, -0.075, "gold"), (0.062, -0.055, "gold"), (0.074, 0.050, "steel"), (0.054, 0.065, "dark"), (0.018, 0.165, "dark"), (0, 0.170, "dark")], 8)
    if damaged:
        chunks(b, [(0.30, -0.30, PLATFORM, 0.09, 20, "back")])
        b.bone = "tower"
        chunks(b, [(0.47, 0.22, FLOOR, 0.10, 50, "back"), (-0.30, -0.45, FLOOR, 0.08, 15, "sand")])


def shape(b, variant):
    damaged = variant == "damaged"
    tower(b, damaged)
    head(b, damaged)
    prune(b)


# It turns towards the player and back (PingPong): 14 pictures there, 14 back.
YAW = [-10 + 42 * i / 14 for i in range(14)] + [32 - 42 * i / 14 for i in range(14)]


def idle(t):
    return {"head": ((0, 0, 0), (0, 0, smooth(t, YAW)))}


JOINTS = {"tower": (None, (0, 0, 0)), "head": (None, (0, 0, NECK))}
CLIPS = {"idle": (len(YAW) * STEP, idle)}
LOOPS = Hidden(damaged=(JOINTS, CLIPS))


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step

    import materials as m
    import materials_gdi as g

    p, n = t.p, t.n
    x, y, z = p.T
    g.plugin_paint(t)
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    # The drum behind the ribs lies in the shade of the gallery: its paint is lighter for that.
    s = t["brown"] & (z < FLOOR - 0.1)
    m.darken(t, s, -20)
    t.ao[s] = 0.45 + 0.55 * t.ao[s]
    # Lower band: closed plates with a gap between them.
    s = t["gold"] & (z < 0.28)
    g.grooves(t, s, line(a[s] + 9, 45, 2.2), 0.62, 0.005)
    # Gallery floor: a grille along the edge, a lighter lip.
    s = t["olive"] & (n[:, 2] > 0.9) & (np.abs(z - FLOOR) < 0.01) & (r > 0.33)
    g.grooves(t, s, line(a[s], 7.5, 1.6) * step(0.44, 0.45, r[s]) * step(0.605, 0.595, r[s]), 0.45, 0.004)
    s = t["olive"] & (r > GALLERY - 0.01) & (z < 1.1)
    g.grooves(t, s, line(a[s], 22.5, 1.1), 0.55, 0.004)
    # Neck: two rings, a row of bolts.
    s = t["brown"] & (z > FLOOR) & (z < NECK)
    g.grooves(t, s, step(0.010, 0.004, np.abs(z[s] - 1.20)), 0.6, 0.004)
    # Platform: black and yellow warning plates on its edge.
    s = t["gold"] & (z > NECK + 0.08) & (z < PLATFORM - 0.015) & (r > 0.46)
    g.grooves(t, s, line(a[s], 30, 1.6), 0.6, 0.004)
    # Vents of the house, its ladder painted on the post.
    s = t["dark"] & (np.abs(x) > 0.285) & (z > 1.9) & (np.abs(n[:, 0]) > 0.8)
    g.grooves(t, s, line(z[s], 0.045, 0.016), -0.9, 0.004)
    g.plugin_seal(t, t["mirror back"], variant == "damaged")
    m.darken(t, t["brown gold olive"], -5)  # as light as the sprite
    # Mirror: brushed silver, dull and brown in the middle of the lower half, the frame around it.
    s = t["mirror"]
    metal(t, s, rgb(178, 176, 166), 0, 0.48, 0.25)
    h = (z[s] - CURVE[0][1]) / (CURVE[-1][1] - CURVE[0][1])
    brush = noise(np.stack([x[s] * 22, z[s] * 1.5, z[s] * 0], 1).astype(np.float32), 1.0, 4, 3)
    cloud = noise(p[s], (4, 3, 5), 4, 4)
    t.col[s] *= 0.80 * (0.72 + 0.30 * brush + 0.25 * step(0.35, 0.7, cloud))[:, None]
    t.col[s] = mix(t.col[s], rgb(150, 134, 104), 0.65 * step(0.40, 0.58, cloud) * step(0.80, 0.3, h))
    # Rain and dust have run down from the upper lip, one panel is duller than the others.
    runs = noise(np.stack([x[s] * 13, h * 1.2, h * 0], 1).astype(np.float32), 1.0, 4, 8)
    t.col[s] = mix(t.col[s], rgb(84, 76, 62), 0.60 * step(0.42, 0.60, runs) * step(0.20, 0.9, h))
    t.col[s] *= (1 - 0.38 * ((np.abs(x[s]) < WIDTH / 3) & (h > 0.5)))[:, None]
    t.rough[s] += 0.25 * step(0.50, 0.68, runs)
    g.grooves(t, s, np.maximum(line(x[s] + WIDTH / 3, WIDTH / 1.5, 0.010) * (np.abs(x[s]) < 0.7 * WIDTH), step(0.012, 0.005, np.abs(h - 0.5) * 0.8)), 0.40, 0.003)
    edge = np.minimum(np.minimum(WIDTH - x[s], x[s] + WIDTH), np.minimum(h, 1 - h) * 0.82)
    t.col[s] = mix(t.col[s], rgb(92, 74, 44), 0.92 * step(0.040, 0.033, edge))
    t.metal[s] *= step(0.033, 0.040, edge)
    t.rough[s] = mix(t.rough[s], 0.7, step(0.040, 0.033, edge))
    s = t["back"]
    g.flaked(t, s, "gdi_main", -4, 15, 0.6)
