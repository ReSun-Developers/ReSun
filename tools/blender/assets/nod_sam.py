"""SAM Site (NASAM), 1x1 cell: a flat three-cornered plate with hazard stripes, its red apron towards the camera.

Plate, stripes, apron and the dark mound of the turntable follow the original sprite, which has no picture of a raised launcher. The launcher
follows Westwood's render: a long, dark six-sided pod, raised, on two rows of stout rams that stand on a cone; beside it a crate of shells and two
drums. Five missiles sit behind three-cornered mouths; they fly along +Y and upwards. Each mouth has one lid of its own shape, hinged on its
broad side: three hang below, two stand above. LIDS = 0 shuts them.

The launcher is a model of its own on a socket, which the game hides during the buildup. So the clip is made of both models (SOURCES): a shaft
opens in the plate, the turntable lifts the launcher out of it, nose up and shut, turns it round and lays it on its rams; the lids open last.
The clip ends in the pose of the socket at rest."""
import math

import numpy as np
from buildup_poses import GONE, grow, mix, move, ramp, turn
from kit import prune, solid

NAME = "nod_sam"
FOLDER, ART = "structures/nod", "structures/nod/nod_sam_art.tres"
SIZE = {"": 512, "damaged": 512, "turret": 512}
AO_IN_COLOUR, DOUBLE = 0.0, True  # shadow only in the occlusion map; painted at double size
VARIANTS = ("", "damaged", "turret")
PARTS = ["plate", "hazard", "team", "table", "steel", "dark", "pod", "frame", "hole", "red", "lens", "torn", "shell", "pipe"]
BEVEL = 0.01
SHARP = 31.0  # hard edges on the pod; still round with 12 sides and more
# Middle of the turntable, and the height the launcher stands on.
AT, RING = (-0.14, 0.03), 0.36
STORES = (0.46, 0.12)  # crate and drums
SOCKETS = [("main", "turret", (*AT, RING), 0.48, True, (-0.284, 0, 0.54))]
TILT, AXLE = 24.0, (0.0, -0.04, 0.40)
# Mouths: distance between their middles, half their height, half the gap between them, place of the front; angle of the lids.
PITCH, HALF, GAP, FACE, LIDS = 0.142, 0.140, 0.022, 0.545, 145.0

LEFT, RIGHT, REAR = (-0.80, -1.09), (1.09, 0.03), (-0.59, 0.94)
THICK = 0.17
# Broken places of the front edge, from left to right: share of the edge, depth.
BITE = [(0.350, 0.0), (0.372, 0.105), (0.408, 0.070), (0.436, 0.150), (0.478, 0.095), (0.500, 0.025), (0.510, 0.0)]
NICK = [(0.755, 0.0), (0.772, 0.090), (0.806, 0.120), (0.822, 0.030), (0.830, 0.0)]
# Bars that stick out of the breaks: share of the edge, height, how far, bent downwards or not.
BARS = [(0.392, 0.105, 0.075, 0), (0.428, 0.060, 0.120, 1), (0.474, 0.110, 0.045, 0), (0.786, 0.090, 0.070, 1), (0.808, 0.050, 0.040, 0)]
RAMS = {"ram front": ((0.100, 0.050), (0.215, 0.340)), "ram back": ((-0.120, 0.050), (-0.165, 0.180))}  # (y, z) of foot and head
SHAFT = 0.468  # as wide as the foot of the turntable
SOURCES = [(NAME, "", np.eye(4), [], lambda bone, part, c: bone), (NAME, "turret", move(*AT, RING), [], lambda bone, part, c: bone)]
BOW = 0.030  # the front edge bulges a little, as in the sprite


def on_edge(t, deep):
    d = math.dist(LEFT, RIGHT)
    deep -= BOW * 4 * t * (1 - t)
    ex, ey = (RIGHT[0] - LEFT[0]) / d, (RIGHT[1] - LEFT[1]) / d
    return LEFT[0] + ex * d * t - ey * deep, LEFT[1] + ey * d * t + ex * deep


def offset(line, d):
    """Moves a closed outline inwards; d one per point."""
    out, n = [], len(line)
    for i, p in enumerate(line):
        q, w = line[i - 1], line[(i + 1) % n]
        a, c = math.dist(q, p), math.dist(p, w)
        ax, ay, cx, cy = (p[0] - q[0]) / a, (p[1] - q[1]) / a, (w[0] - p[0]) / c, (w[1] - p[1]) / c
        m = math.hypot(ax + cx, ay + cy)
        mx, my = (ax + cx) / m, (ay + cy) / m
        k = d[i] / max(0.6, mx * ax + my * ay)
        out.append((p[0] - my * k, p[1] + mx * k))
    return out


def plate(b, damaged):
    bite, nick = [on_edge(*q) for q in BITE], [on_edge(*q) for q in NICK]
    b.bone = "plate"
    line = [LEFT, *([on_edge(0.17, 0), *bite, on_edge(0.63, 0), *nick] if damaged else [on_edge(t, 0) for t in (0.2, 0.4, 0.6, 0.8)]), RIGHT, REAR]
    # Blunt corners.
    blunt = []
    for i, q in enumerate(line):
        if q in (LEFT, RIGHT, REAR):
            for other in (line[i - 1], line[(i + 1) % len(line)]):
                d = math.dist(q, other)
                blunt.append(tuple(a + (c - a) * 0.078 / d for a, c in zip(q, other)))
        else:
            blunt.append(q)
    n = len(blunt)
    broken = set(bite + nick)
    # Broken edges stand upright; the others lean in.
    lean = [0.012 if q in broken else 0.045 for q in blunt]
    low = [b.bm.verts.new((x, y, 0.0)) for x, y in blunt]
    lip = [b.bm.verts.new((x, y, 0.035)) for x, y in blunt]
    top = [b.bm.verts.new((x, y, THICK)) for x, y in offset(blunt, lean)]

    def on_front(p, q):
        """Edge of the apron: between the two front corners."""
        d = [abs((c[0] - LEFT[0]) * (RIGHT[1] - LEFT[1]) - (c[1] - LEFT[1]) * (RIGHT[0] - LEFT[0])) for c in (p, q)]
        return max(d) < 0.13

    for i in range(n):
        j = (i + 1) % n
        p, q = blunt[i], blunt[j]
        part = "torn" if p in broken and q in broken else "team" if on_front(p, q) else "plate"
        b.face((low[i], low[j], lip[j], lip[i]), "dark" if part != "torn" else part)
        b.face((lip[i], lip[j], top[j], top[i]), part)
        for v, w in ((low, lip), (lip, top)):
            b._seam(v[i], w[i])
        b._seam(top[i], top[j])
    b.face(top, "hazard")


def table(b, damaged):
    b.bone = "table"
    x, y = AT
    b.lathe((x, y, 0), [(0.475, THICK - 0.02, "dark"), (0.470, THICK + 0.030, "table"), (0.415, THICK + 0.105, "table"), (0.300, RING, "steel"), (0.0, RING, "steel")], 24)
    b.bone = "stores"
    stores(b, damaged)
    if not damaged:  # floor of the shaft: only the buildup shows it, later the turntable covers it
        b.bone = "shaft"
        b.lathe((x, y, 0), [(SHAFT, THICK + 0.004, "hole"), (0, THICK + 0.004, "hole")], 24)


def stores(b, damaged):
    """Crate with pale upright shells and two drums, as beside the turntable of the render. After a hit the crate has tipped over and one drum is left."""
    with b.at(loc=(*STORES, THICK), rot=(0, 0, 24)):
        with b.at(loc=(0.0, -0.02, 0.040), rot=(-82, 0, 35)) if damaged else b.at():
            b.box((0, 0.012, 0.037), (0.150, 0.056, 0.074), "dark", floor=damaged, taper=0.004)
            for i in range(5):
                if not (damaged and i in (1, 4)):
                    b.box((-0.060 + 0.030 * i, -0.024, 0.045), (0.016, 0.022, 0.090), "shell", taper=0.003)
        if damaged:
            b.box((-0.070, -0.110, 0.009), (0.090, 0.018, 0.018), "shell", yaw=25)
        for x, y in ((0.135, -0.040), (0.200, 0.045))[damaged:]:
            b.lathe((x, y, 0), [(0.044, 0.0, "dark"), (0.044, 0.042, "steel"), (0.030, 0.048, "dark"), (0, 0.048, "dark")], 12)


def debris(b):
    outline = [(-0.70, -0.30), (-0.25, -0.42), (0.10, -0.28), (0.62, -0.50), (0.72, 0.05), (0.30, 0.22), (0.12, 0.55), (-0.30, 0.30)]
    for x, y, size, turned, part, thick in ((0.10, -0.76, 0.16, 25, "team", 0.07), (0.27, -0.70, 0.08, 80, "hazard", 0.05), (-0.04, -0.80, 0.07, 150, "torn", 0.04), (0.62, -0.42, 0.09, 200, "team", 0.05),
                                            (0.46, -0.58, 0.05, 70, "torn", 0.04), (0.74, -0.40, 0.045, 10, "torn", 0.03)):
        with b.at(loc=(x, y, 0.62 * thick), rot=(8, -8, turned)), solid(b):
            b.loft([[(size * u, size * v, z) for u, v in outline] for z in (-thick / 2, thick / 2)], "torn", top=part)
    for t, z, out, bent in BARS:
        x0, y0 = on_edge(t, 0.16)
        x1, y1 = on_edge(t + 0.004, 0.10 - out)
        b.beam((x0, y0, z), (x1, y1, z), 0.016, 0.016, "steel")
        if bent:
            x2, y2 = on_edge(t + 0.016, 0.075 - out)
            b.beam((x1, y1, z + 0.004), (x2, y2, z - 0.045), 0.016, 0.016, "steel")


def hexa(y, k=1.0, dz=0.0, m=None):
    """Six-sided section of the pod; m pulls it in by a fixed distance."""
    line = [(0.42, 0.205), (-0.42, 0.205), (-0.565, 0.02), (-0.40, -0.205), (0.40, -0.205), (0.565, 0.02)]
    m = m or 0.0
    return [(x * k - math.copysign(m * (1.25 if abs(x) > 0.5 else 0.75), x), y, z * k + dz - (math.copysign(m, z) if abs(z) > 0.1 else 0.0)) for x, z in line[::-1]]


def mouth(i, inset=0.0):
    """Corners (x, z) of mouth i: the broad side at the hinge first, then the point. Counter-clockwise from the front."""
    x, down = (i - 2) * PITCH, 1 if i % 2 == 0 else -1  # 1: broad side below
    wide = PITCH - GAP - inset * 1.35
    return [(x + wide * down, down * (inset - HALF)), (x - wide * down, down * (inset - HALF)), (x, down * (HALF - inset * 2.6))]


def front(b):
    """Front plate with its five mouths, a missile in each, and the lids."""
    rim = [b.bm.verts.new(q) for q in hexa(FACE, 1.0, 0, 0.004)]
    right, low_right, low_left, left, top_left, top_right = rim
    holes = [[b.bm.verts.new((x, FACE, z)) for x, z in mouth(i)] for i in range(5)]
    below = [v for i in range(4, -1, -1) for v in ((holes[i][0], holes[i][1]) if i % 2 == 0 else (holes[i][2],))]
    above = [v for i in range(5) for v in ((holes[i][2],) if i % 2 == 0 else (holes[i][0], holes[i][1]))]
    b.face([low_right, low_left, *below[::-1]], "frame")
    b.face([top_left, top_right, *above[::-1]], "frame")
    b.face([right, low_right, below[0], above[-1], top_right], "frame")
    b.face([left, top_left, above[0], below[-1], low_left], "frame")
    for i in range(4):
        p, q = holes[i], holes[i + 1]
        b.face((p[0], p[2], q[0], q[2]) if i % 2 == 0 else (q[1], p[2], p[1], q[2]), "frame")
    for i, hole in enumerate(holes):
        back = [b.bm.verts.new((v.co.x, 0.40, v.co.z)) for v in hole]
        for k in range(3):
            j = (k + 1) % 3
            b.face((hole[k], hole[j], back[j], back[k]), "hole")
            b._seam(hole[k], hole[j])
            b._seam(hole[k], back[k])
            b._seam(back[k], back[j])
        b.face(back, "hole")
        x, down = (i - 2) * PITCH, 1 if i % 2 == 0 else -1
        with b.at(loc=(x, 0.41, -0.043 * down), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.060, 0.0, "steel"), (0.060, 0.050, "steel"), (0.055, 0.050, "red"), (0.040, 0.095, "red"), (0.0, 0.140, "red")], 12)
        # The lid is the mouth itself, a little smaller, turned out round its hinge.
        b.bone = "lids low" if down > 0 else "lids top"
        line = np.array(mouth(i, 0.004))
        hinge = line[0, 1]
        with b.at(loc=(0, FACE + 0.004, hinge), rot=(-LIDS * down, 0, 0)):
            b.prism([(u, 0.0, v - hinge) for u, v in line], [(u + (x - u) * 0.10, 0.022, (v - hinge) * 0.92 + 0.008 * down) for u, v in line], "team", floor=True)
        b.bone = "pod"
        for u in (-0.065, 0.065):
            b.box((x + u, FACE + 0.010, hinge - 0.006 * down), (0.026, 0.030, 0.030), "steel", floor=True, taper=0.005)


def turret(b):
    b.bone = "seat"
    b.lathe((0, 0, 0), [(0.255, 0.0, "dark"), (0.255, 0.045, "dark"), (0.215, 0.070, "table"), (0.0, 0.070, "table")], 24)
    for x in (-0.150, 0.150):
        # Rams: angular shoes at foot and head, a bright rod between them; tall in front, short behind.
        for b.bone, ((y0, z0), (y1, z1)) in RAMS.items():
            dy, dz = y1 - y0, z1 - z0
            b.beam((x, y0, z0), (x, y0 + 0.36 * dy, z0 + 0.36 * dz), 0.115, 0.095, "dark")
            b.beam((x, y0 + 0.30 * dy, z0 + 0.30 * dz), (x, y0 + 0.72 * dy, z0 + 0.72 * dz), 0.052, 0.052, "shell")
            b.beam((x, y0 + 0.66 * dy, z0 + 0.66 * dz), (x, y1, z1), 0.100, 0.085, "steel")
    b.bone = "pod"
    with b.at(loc=AXLE, rot=(TILT, 0, 0)):
        # Long six-sided body with hard edges and a slanting tail, and the frame around the mouths.
        b.loft([hexa(-0.660, 0.62), hexa(-0.535, 1.0), hexa(0.34, 1.0)], "pod")
        b.loft([hexa(0.31, 1.0, 0, -0.022), hexa(0.52, 1.0, 0, -0.022), hexa(FACE, 1.0, 0, 0.004)], "frame", cap=False)
        front(b)
        # One broad plate on the back, as on the render, the tracking box behind it, the owner's colour along the flanks.
        b.box((0, 0.010, 0.215), (0.740, 0.560, 0.045), "pod", taper=0.024)
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                b.beam((0.545, -0.34, 0.03), (0.545, 0.24, 0.03), 0.055, 0.15, "team")
        b.box((0.0, -0.36, 0.250), (0.25, 0.17, 0.12), "frame", taper=0.025)
        b.box((0.0, -0.272, 0.255), (0.15, 0.02, 0.06), "lens", taper=0.004)
        for x in (-0.20, 0.0, 0.20):
            with b.at(loc=(x, -0.655, 0.0), rot=(90, 0, 0)):
                b.lathe((0, 0, 0), [(0.078, 0.0, "pipe"), (0.070, 0.045, "pipe"), (0.054, 0.045, "hole"), (0.0, 0.010, "hole")], 16)
    prune(b, turns=20, ups=(0, 12, 32, 60))


def shape(b, variant):
    if variant == "turret":
        turret(b)
        return
    damaged = variant == "damaged"
    plate(b, damaged)
    table(b, damaged)
    if damaged:
        b.bone = "plate"
        debris(b)
    prune(b, keep=("shaft",))


def unfold(f):
    """Plate, shaft, then the turntable with the launcher on it. Matrices from the finished building."""
    s = lambda a, c: ramp(f, a, c, "smooth")  # noqa: E731
    out = {"plate": move(0, 0, -0.13 * (1 - s(1, 3.2)))}
    k = ramp(f, 3.1, 3.7)
    out["shaft"] = grow(k, k, 1, (*AT, 0)) if k > 0 else GONE
    k = ramp(f, 6.0, 7.2)
    out["stores"] = grow(k, k, k, (*STORES, THICK)) if k > 0 else GONE
    seat = GONE if f < 3.5 else move(0, 0, -1.72 * (1 - s(3.5, 5.9))) @ turn("Z", -170 * (1 - s(4.3, 7.0)), (*AT, 0))
    out["table"] = out["seat"] = seat
    # The launcher stands on its tail, a little smaller so that it clears the shaft, and leans over onto the rams.
    lay = s(5.7, 7.6)
    size = mix(0.80, 1, lay)

    def stand(angle, y, z, size):
        return move(0, y, z) @ turn("X", angle) @ grow(size, size, size)

    onto = move(*AT, RING)
    back = np.linalg.inv(onto)
    now = stand(mix(90, TILT, lay), mix(0.0, AXLE[1], lay), mix(0.68, AXLE[2], lay) + 0.10 * math.sin(math.pi * lay), size)
    then = stand(TILT, *AXLE[1:], 1)
    out["pod"] = seat @ onto @ now @ np.linalg.inv(then) @ back
    shut = LIDS * (1 - s(7.0, 8.0))
    for name, down in (("lids low", 1), ("lids top", -1)):
        out[name] = seat @ onto @ now @ turn("X", shut * down, (0, FACE + 0.004, down * (0.004 - HALF))) @ np.linalg.inv(then) @ back
    # The rams lie flat below the tail until it leaves them.
    for name, ((y0, z0), (y1, z1)) in RAMS.items():
        flat = math.degrees(math.atan2(z1 - z0, abs(y1 - y0))) * (1 - s(6.1, 7.6))
        out[name] = seat @ onto @ turn("X", -flat if y1 > y0 else flat, (0, y0, z0)) @ back
    return out


def buildup():
    return {"buildup": (2.0, 8, 4, unfold)}


CRACKS = [[(0.14, -0.36), (0.20, -0.20), (0.33, -0.22), (0.40, -0.10)], [(0.20, -0.20), (0.30, -0.34), (0.42, -0.30)], [(-0.02, -0.58), (-0.16, -0.50), (-0.30, -0.56), (-0.42, -0.50), (-0.58, -0.58)], [(-0.30, -0.56), (-0.36, -0.68), (-0.33, -0.86)],
          [(0.64, -0.20), (0.72, -0.08), (0.68, 0.04), (0.80, 0.10)], [(0.40, -0.42), (0.36, -0.30)]]


def sign(t, s, right, up, width):
    """The Brotherhood's sign on a dark plate: frame and tail in the owner's colour, worn like the paint around it.
    right, up: metres from its middle; width: metres across the frame."""
    from paint_lib import mix, nod_emblem, noise, rgb, stamp, step

    n = int(np.clip(width * t.density, 48, 512))  # as fine as the texture, so that the thin parts stay smooth
    mark = nod_emblem(n * 8).reshape(n, 8, n, 8).mean((1, 3))
    p = t.p[s]
    mark = stamp(mark, np.asarray(right) / width + 0.5, np.asarray(up) / width + 0.5) * (1 - 0.3 * step(0.66, 0.70, noise(p, 30, 3, 55))) * (1 - 0.3 * step(0.62, 0.70, noise(p, 7, 4, 56)))
    t.col[s] = mix(t.col[s], rgb(225, 225, 225), mark)
    t.team[s] = np.maximum(t.team[s], 0.92 * mark)
    t.ao[s] = np.maximum(t.ao[s], 0.9 * mark)
    t.rough[s] = mix(t.rough[s], np.float32(0.62), mark)


def worn_team(t, sel, tone, seed=0):
    """The owner's colour without scratches: faded fields, rain on the sides, short ragged chips at the edges."""
    import materials as m
    from paint_lib import mix, noise, step

    m.coat(t, sel, "team", tone, seed)
    m.retint(t, sel, to=(0, 0.0))
    t.metal[sel], t.rough[sel], t.ao[sel] = 0, np.clip(t.rough[sel] + 0.16, 0.42, 0.8), np.maximum(t.ao[sel], 0.85)
    p, d, side = t.p[sel], m.edge_distance(t)[sel], step(0.8, 0.5, np.abs(t.n[sel, 2]))
    fade = 9 * step(0.47, 0.55, noise(p, 3.1, 5, 260 + seed)) + 8 * step(0.53, 0.60, noise(p, 5.5, 5, 263 + seed)) + (20 + 10 * side) * (noise(p, 22, 3, 264 + seed) - 0.5)
    fade += 14 * (noise(p, 52, 2, 268 + seed) - 0.5) + side * 13 * step(0.54, 0.64, noise(p, (17, 17, 1.6), 3, 266 + seed)) * step(0.42, 0.58, noise(p, 2.4, 2, 267 + seed))
    m.darken(t, sel, fade * (0.72 + 0.5 * side))
    chip = 0.55 * noise(p, 17, 5, 284 + seed) + 0.45 * noise(p, 46, 2, 285 + seed) + 0.18 * step(0.030, 0.0, d) * step(0.46, 0.58, noise(p, 2.9, 3, 283 + seed)) - 0.02
    bare = step(0.640, 0.675, chip) * step(0.034, 0.022, d)
    t.col[sel] = mix(t.col[sel], m.shade(np.broadcast_to(m.P["primer"], (len(p), 3)), -15 + 14 * (noise(p, 26, 3, 286) - 0.5)), bare)
    t.team[sel] = 1 - bare
    t.rough[sel] = mix(t.rough[sel], np.float32(0.8), bare)
    t.h[sel] -= 0.002 * bare


def paint(t, variant):
    import materials as m
    from materials_nod import crack_lines, nod_black, nod_grime, nod_plates, nod_steel, unround
    from paint_lib import mix, noise, rgb, step
    from scipy.spatial import cKDTree

    p, n = t.p, t.n
    x, y, z = p.T
    unround(t)
    turning, damaged = variant == "turret", variant == "damaged"
    if turning:
        a = math.radians(-TILT)
        dy, dz = y - AXLE[1], z - AXLE[2]
        v, w = dy * math.cos(a) - dz * math.sin(a), dy * math.sin(a) + dz * math.cos(a)
        # The player sees the pod's underside while it comes up: no shade there from the rams and the turntable, they aren't at their places yet.
        belly = t["pod frame"] & (w < -0.19)
        t.ao[belly] = 1
        # Pod: dark, clean faces with broad streaks along it; two long tones as on the render.
        s = t["pod"]
        across = np.where(np.abs(n[s, 0]) > 0.8, w[s], x[s])
        nod_plates(t, s, across, v[s], (), base=-36.0, seed=3)
        nod_grime(t, s, across, v[s], 0.15, broad=5.0, seed=3)
        m.retint(t, s, to=(310, 3.0), w=0.85)
        t.metal[s], t.rough[s] = 0, np.maximum(t.rough[s], 0.58)  # paint, not metal: else its flat faces mirror the sky
        m.darken(t, s, -5 * step(0.215, 0.235, w[s]))
        # Plates of the flanks and the back: few, of different length, a few L apart, with sunken joints; their edges are worn in places.
        up = w[s] > 0.02
        for part, joints in ((up & (np.abs(n[s, 0]) > 0.4), (-0.30, 0.16)), (~up, (-0.12, 0.23)), (up & (np.abs(n[s, 0]) <= 0.4), (-0.42,))):
            ahead = v[s] + 0.0 * x[s]
            index = np.searchsorted(np.array(joints), ahead)
            m.darken(t, s, part * np.array((3.5, -3.5, 2.0))[index] * np.where(x[s] > 0, 1, np.array((-0.6, 1, 1))[index]))
            near = np.min(np.abs(ahead[:, None] - np.array(joints)), axis=1)
            groove = part * step(0.022, 0.010, near)
            m.darken(t, s, 13 * groove)
            t.h[s] -= 0.014 * groove
        # Underside: a long joint out of the middle and a short one beside it.
        near = np.minimum(np.abs(x[s] - 0.13), np.abs(x[s] + 0.21) + 9 * (v[s] > -0.12))
        groove = (w[s] < -0.19) * step(0.016, 0.007, near)
        m.darken(t, s, 13 * groove - 4 * (w[s] < -0.19) * (x[s] > 0.13))
        t.h[s] -= 0.014 * groove
        worn = step(0.016, 0.004, m.edge_distance(t)[s] + 0.012 * (noise(p[s], 20, 3, 71) - 0.5)) * step(0.42, 0.58, noise(p[s], 3.0, 3, 72))
        m.darken(t, s, -25 * worn)
        lid = t["pod"] & (w > 0.225) & (np.abs(x) < 0.36)
        m.seam(t, lid, np.where(np.abs(v[lid] - 0.01) < 0.24, np.abs(x[lid]) - 0.015, 9), "flap")
        m.coat(t, t["frame"], "machinery", -4)
        m.retint(t, t["frame"], to=(300, 2.5))
        t.metal[t["frame"]] = 0
    # Turntable: worn dark steel, paler on the upper half as in the sprite.
    s = t["table"]
    turn = np.arctan2(y[s] - (0 if turning else AT[1]), x[s] - (0 if turning else AT[0]))
    nod_steel(t, s, "steel_dark", -5, 1.0, gloss=0.66)
    m.darken(t, s, 14 * (noise(np.stack([turn * 1.3, z[s] * 1.2, z[s] * 0], 1).astype(np.float32), 2.6, 4, 501) - 0.5))
    m.darken(t, s, -7 * step(0.26, 0.34, z[s] + 0.05 * (noise(p[s], 5, 4, 506) - 0.5)) * (not turning))
    nod_steel(t, t["pipe"], "steel_dark", -20, gloss=0.6)
    nod_steel(t, t["steel"], "steel_dark", -2)
    nod_steel(t, t["dark"], "machinery", -4)
    m.coat(t, t["shell"], "steel_light", -2)
    t.metal[t["shell"]] = 0
    m.coat(t, t["hole"], "gap", 0)
    m.coat(t, t["torn"], "machinery", -6)
    m.coat(t, t["plate"], "nod_panel", -8)
    m.coat(t, t["hazard"], "machinery", -2)
    s = t["red"]
    m.coat(t, s, "steel", 0)
    t.col[s], t.rough[s], t.metal[s] = rgb(132, 30, 20), 0.45, 0
    m.chips(t, t["table"], size=0.4)
    m.finish(t, ~t["team hole torn lens red shell hazard"], 0.45)
    s = t["pod frame"]
    t.ao[s] = np.minimum(t.ao[s], 0.75)  # the sky lifts dark paint: takes some of it away
    t.metal[t["steel pipe table dark"]] = 0.2
    nod_black(t, t["hole"], 0.8)
    s = t["team"]
    worn_team(t, s, 42 if turning else 37, seed=6)
    if not turning:  # else its last texels mix with the dark lip below to a pale line
        m.darken(t, s, 45 * step(0.050, 0.040, z[s]))
    s = t["lens"]
    t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(110, 16, 10), rgb(150, 16, 7), 0.25, 0
    if turning:
        sign(t, t["pod"] & (w > 0.225) & (np.abs(x) < 0.36), x[lid] + 0.185, v[lid] - 0.01, 0.300)
        return
    # Stripes, level across the screen: along X + Y. Worn off where the edge and the turntable are.
    s = t["hazard"]
    t.ao[s] = np.maximum(t.ao[s], 0.82)  # lies bare first during the buildup
    m.stripes(t, s, x[s] - y[s] + 0.015 * (noise(p[s], 5, 3, 502) - 0.5), np.ones(int(s.sum())), 0.34, 0.25)
    r = np.hypot(x[s] - AT[0], y[s] - AT[1]) - 0.47
    yellow = t.col[s][:, 0] > 0.45
    m.darken(t, s, -9 - 13 * yellow + 10 * (noise(p[s], 3.2, 4, 503) - 0.5) + 10 * step(0.16, 0.0, r + 0.12 * (noise(p[s], 7, 3, 504) - 0.5)))
    m.smudge(t, s, "soot", 0.26 * step(0.54, 0.70, noise(p[s], 4.0, 5, 505)))
    m.retint(t, s, strong=1.0 + 0.25 * yellow)
    m.flakes(t, s, k=0.4, size=0.6)
    if not damaged:
        return
    s = t["hazard team dark table"] & (np.hypot(x, y) < 9)
    d, _ = cKDTree(p[t["torn"] & (np.abs((x - LEFT[0]) * 0.510 - (y - LEFT[1]) * 0.860) < 0.20)][::2]).query(p[s], distance_upper_bound=0.5, workers=8)
    m.wounds(t, s, np.minimum(d, 9) * 1.9 + 0.045)  # not at the very edge: the bare rim would look drawn
    mask = np.zeros(len(z), np.float32)
    s = t["hazard team"] & (z > 0.03)
    rag = 0.03 * np.stack([noise(p[s], 14, 3, 35 + i) - 0.5 for i in range(2)], 1)
    mask[s] = crack_lines(p[s][:, :2] + rag, CRACKS, 0.034)
    m.cracks(t, slice(None), mask)
    s = t["torn"]
    ember = step(0.20, 0.06, np.hypot(x[s] - on_edge(0.42, 0.1)[0], y[s] - on_edge(0.42, 0.1)[1])) * step(0.50, 0.66, noise(p[s], 10, 3, 61))
    t.glow[s] = rgb(46, 9, 3) * ember[:, None]
