"""Paints the Nod Power Plant: python3 nod_power_plant_paint.py <work folder> <texture size> all|body|damaged"""
import sys

import numpy as np
from nod_power_plant_spec import (
    BITE, CRACK_BELOW, DEAD_LAMPS, FINS, LAMP_AZIMUTHS, LAMP_HALF_ANGLE, LAMP_ROWS, PARTS, PLATE, SPLIT, TOWER,
    cone_radius, plate_edge,
)
from paint_lib import (
    RUST, Painter, around, fractures, line, metal, mix, noise, rgb, step, team_paint, turn,
)

PALE = rgb(150, 150, 172)  # the plate and all bare metal of the original
SLOT_TOP = 2.16


def lamps(ang, z, dead=()):
    on = np.zeros(len(z), bool)
    for i, row in enumerate(LAMP_ROWS):
        for c in range(len(LAMP_AZIMUTHS)):
            if (i, c) in dead:
                continue
            on |= (np.abs(turn(ang, LAMP_AZIMUTHS[c])) < LAMP_HALF_ANGLE) & (np.abs(z - row) < 0.024)
    return on


def tower(t, ang, streak_p, damaged):
    s = t["tower"]
    p, z, a = t.p[s], t.p[s, 2], ang[s]
    big, fine, runs = noise(p, 2.2, 5, 1), noise(p, 26, 3, 2), noise(streak_p[s], (8, 8, 8), 4, 3)
    c = mix(rgb(62, 62, 60), rgb(98, 97, 94), big)
    # Olive-brown grime in vertical runs, as speckled all over the original.
    c = mix(c, rgb(98, 82, 48), 0.62 * step(0.50, 0.70, noise(p, (5, 5, 2.2), 4, 4)))
    c = mix(c, rgb(38, 38, 42), 0.6 * step(0.55, 0.74, runs) * step(0.9, 2.2, z))
    c = mix(c, rgb(120, 100, 62), 0.45 * step(0.95, 0.64, z + 0.25 * (runs - 0.5)))
    # Plates: eight upright seams between the fins, two level ones, rivets along them.
    seam = line(a + 22.5, 45, 1.1)
    level = np.maximum(np.abs(z - 1.02) < 0.007, np.abs(z - 1.80) < 0.007).astype(np.float32)
    lip = step(1.0, 1.6, np.abs((a + 22.5 + 22.5) % 45 - 22.5)) * step(3.0, 1.8, np.abs((a + 22.5 + 22.5) % 45 - 22.5))
    c = mix(c, rgb(150, 148, 142), 0.22 * lip * step(0.4, 0.6, fine))
    rivets = (np.abs(np.abs((a + 45) % 45 - 22.5) - 19.6) < 0.55) & (np.abs((z / 0.17) % 1 - 0.5) < 0.06)
    # Slots the fins slide down in while the plant is built.
    slot, edge = np.zeros(len(z)), np.zeros(len(z))
    for azimuth, *_ in FINS.values():
        d = np.abs(turn(a, azimuth)) * np.radians(1) * cone_radius(z)
        low = step(0.62, 0.70, z)
        slot = np.maximum(slot, step(0.042, 0.032, d) * step(SLOT_TOP + 0.02, SLOT_TOP, z) * low)
        edge = np.maximum(edge, step(0.075, 0.066, d) * step(0.034, 0.042, d) * step(SLOT_TOP + 0.07, SLOT_TOP + 0.05, z) * low)
        slot = np.maximum(slot, 1.0 * (d < 0.055) * (np.abs(z - SLOT_TOP + 0.05) < 0.05))
    c = mix(c, c * 1.3 + 0.03, 0.8 * edge)
    c = mix(c, rgb(16, 16, 18), 0.86 * slot)
    dark = np.maximum(np.maximum(seam, level) * 0.6, rivets * 0.35)
    c = mix(c, rgb(165, 162, 155), 0.5 * t.edge[s] * step(0.45, 0.6, fine))
    t.col[s] = c * (0.88 + 0.24 * fine[:, None]) * (1 - dark[:, None])
    t.rough[s] = 0.70 + 0.25 * (runs - 0.5)
    t.metal[s] = 0.25
    t.h[s] += 0.002 * fine - 0.006 * np.maximum(seam, level) - 0.014 * slot + 0.004 * edge + 0.003 * rivets
    on, works = lamps(a, z), lamps(a, z, DEAD_LAMPS if damaged else ())
    around_lamp = np.zeros(len(z), bool)
    for row in LAMP_ROWS:
        for azimuth in LAMP_AZIMUTHS:
            around_lamp |= (np.abs(turn(a, azimuth)) < LAMP_HALF_ANGLE + 1.4) & (np.abs(z - row) < 0.045)
    t.col[s] = np.where(around_lamp[:, None], rgb(24, 24, 28), t.col[s])
    t.col[s] = np.where(on[:, None], np.where(works[:, None], rgb(112, 112, 118), rgb(44, 44, 48)), t.col[s])
    t.glow[s] = np.where(works[:, None], rgb(34, 34, 38), 0)


def plate(t, damaged):
    s = t["plate"]
    p = t.p[s]
    a, r, _ = around(p, *PLATE)
    big, fine = noise(p, 2.4, 5, 5), noise(p, 30, 3, 6)
    c = mix(rgb(122, 122, 142), rgb(172, 172, 196), big)
    # Yellow-brown stains, most of them along the rim and around the tower's foot.
    stain = noise(p * np.array((1, 1, 0.4), np.float32), 3.6, 5, 7)
    foot = np.hypot(p[:, 0] - TOWER[0], p[:, 1] - TOWER[1])
    where = 0.35 + 0.65 * np.maximum(step(1.25, 1.55, r), step(1.35, 1.05, foot))
    c = mix(c, rgb(158, 128, 62), 0.85 * where * step(0.50, 0.64, stain))
    c = mix(c, rgb(112, 106, 88), 0.55 * step(0.55, 0.72, noise(p, 7, 4, 8)))
    c = mix(c, rgb(66, 64, 70), 0.6 * step(1.16, 1.0, foot + 0.1 * (fine - 0.5)))
    c = c * (0.86 + 0.28 * fine[:, None])
    # Plates: eight rays and one circle, with rivets.
    ray = line(a + 11.25, 45, 0.018 / np.maximum(r, 0.4) * 57.3) * (r < 1.60)
    circle = step(0.013, 0.007, np.abs(r - 1.30))
    groove = np.maximum(ray, circle)
    rim = step(1.585, 1.605, r)
    rivets = (np.abs(r - 1.52) < 0.013) & (np.abs((a / 7.5) % 1 - 0.5) < 0.07)
    # Louvres on the left and the right of the plate.
    vent = np.zeros(len(r))
    for at, dist in ((-152, 1.28), (-14, 1.10)):
        x, y = np.cos(np.radians(at)), np.sin(np.radians(at))
        u = (p[:, 0] - PLATE[0]) * x + (p[:, 1] - PLATE[1]) * y - dist
        w = -(p[:, 0] - PLATE[0]) * y + (p[:, 1] - PLATE[1]) * x
        vent = np.maximum(vent, line(w, 0.095, 0.045) * (np.abs(w) < 0.19) * (np.abs(u) < 0.13))
    c = mix(c, rgb(206, 206, 218), 0.55 * np.maximum(rim, t.edge[s]) * step(0.35, 0.6, fine))
    c = c * (1 - 0.5 * np.maximum(groove, 0.6 * rivets))[:, None]
    c = mix(c, rgb(18, 18, 24), 0.9 * vent)
    t.col[s] = c
    t.rough[s] = 0.55 + 0.3 * step(0.50, 0.64, stain) * where
    t.metal[s] = 0.35 * (1 - 0.7 * step(0.50, 0.64, stain) * where)
    t.h[s] += 0.002 * fine - 0.006 * groove - 0.014 * vent + 0.003 * rivets


def damage(t, ang):
    p, z = t.p, t.p[:, 2]
    solid = t["plate foot leg"]
    crack = fractures(p) * step(0.52, 0.60, noise(p, 1.4, 2, 32)) * solid
    t.col *= 1 - 0.8 * crack[:, None]
    t.h -= 0.008 * crack
    fine = noise(p, 9.0, 4, 33)
    top = t["tower band ring inside"]
    soot = np.zeros(len(p))
    # Smoke around the split, and the thin cracks that run on from it.
    left, right = (np.interp(z, [r[0] for r in SPLIT], [r[k] for r in SPLIT]) for k in (1, 2))
    beside = np.maximum(np.maximum(left - ang, ang - right), 0) * np.radians(1) * 0.7
    soot = np.maximum(soot, step(0.30, 0.0, beside + 0.30 * (fine - 0.5)) * top * step(1.70, 2.05, z) * 0.85)
    rough = 1.6 * (noise(p, 14, 3, 35) - 0.5)
    for path, start in ((CRACK_BELOW, 0.026), ([(1.52, -18), (1.44, -10), (1.30, -7), (1.16, 2)], 0.012),
                        ([(1.76, -16), (1.84, -6), (1.80, 4), (1.93, 13)], 0.012),
                        ([(2.09, -21), (2.02, -33), (2.10, -42), (1.98, -52)], 0.013),
                        ([(2.42, -30), (2.55, -44), (2.66, -41), (2.84, -47)], 0.020)):
        crack = np.zeros(len(p))
        for (z0, a0), (z1, a1) in zip(path, path[1:]):
            # Distance to this piece of the crack, on the unrolled wall.
            q = np.stack([(turn(ang, a0) + rough) * np.radians(1) * 0.75, z - z0], 1)
            d = np.array(((a1 - a0) * np.radians(1) * 0.75, z1 - z0))
            k = np.clip(q @ d / (d @ d), 0, 1)
            crack = np.maximum(crack, step(start, start * 0.45, np.hypot(*(q - k[:, None] * d).T)))
        crack *= t["tower band ring"]
        t.col *= 1 - 0.92 * crack[:, None]
        t.h -= 0.012 * crack
    s = t["wall"]
    t.col[s] = mix(rgb(96, 92, 86), rgb(44, 42, 40), noise(p[s], 12, 4, 36)) * (0.7 + 0.6 * fine[s])[:, None]
    t.rough[s] = 0.95
    # The torn plate: bare, dark blue, blackened at the tear.
    a, r, _ = around(p, *PLATE)
    edge = np.interp(a, np.arange(-180, 181), [plate_edge(v) for v in range(-180, 181)])
    bite = step(BITE[1] + 12, BITE[1] - 8, np.abs(turn(a, BITE[0]))) * t["plate"]
    t.col[:] = mix(t.col, rgb(104, 104, 140) * (0.6 + 0.8 * fine[:, None]), 0.7 * bite * step(0.55, 0.25, edge - r))
    soot = np.maximum(soot, 0.8 * bite * step(0.30, 0.02, edge - r + 0.3 * (fine - 0.5)))
    soot = np.maximum(soot, 0.55 * step(0.60, 0.74, noise(p, 1.9, 4, 34)) * t["plate leg foot"])
    for name, cut in (("left", 2.16), ("front", 1.86), ("far_left", 1.42)):
        d = np.hypot(p[:, 0] - TOWER[0], p[:, 1] - TOWER[1])
        near = (np.abs(turn(ang, FINS[name][0])) < 14) & t["fin"]
        soot = np.maximum(soot, 0.9 * near * step(0.16, 0.02, np.abs(d - cut - 0.03) + 0.12 * (fine - 0.5)))
    t.col[:] = mix(t.col, rgb(26, 25, 30), 0.88 * soot)
    t.rough[:] = np.maximum(t.rough, 0.9 * soot)
    t.metal *= 1 - 0.7 * soot
    t.glow *= (1 - soot)[:, None]


def body(folder, out, damaged=False):
    t = Painter(folder, PARTS)
    p, z = t.p, t.p[:, 2]
    ang, rad, streak_p = around(p, *TOWER)
    tower(t, ang, streak_p, damaged)
    plate(t, damaged)
    metal(t, t["band"], rgb(24, 24, 26), 0.5, 0.6, 0.2)
    s = t["band"]
    t.h[s] += 0.006 * line(z[s], 0.06, 0.02)
    # Only seen during the buildup, before the plate shades it.
    t.ao[t["foot"]] = 1.0
    metal(t, t["foot"], PALE * 0.72, 0.8, 0.6, 0.4)
    s = t["foot"]
    joint = line(ang[s] + 22.5, 45, 1.0)
    t.col[s] *= (1 - 0.5 * joint[:, None]) * (0.55 + 0.45 * step(0.0, 0.2, z[s]))[:, None]
    s = t["inside"]
    t.col[s] = rgb(84, 82, 78) * (0.5 + noise(p[s], (6, 6, 1.5), 4, 9))[:, None] * step(1.75, 2.75, z[s])[:, None]
    t.col[s] *= 1 - 0.5 * line(ang[s], 15, 1.6)[:, None]
    t.rough[s] = 0.95
    team_paint(t, t["ring"], 0.88, 0.70)
    s = t["ring"]
    t.col[s] *= (1 - 0.75 * step(0.030, 0.008, np.abs(z[s] - 2.668)) * (rad[s] > 0.66))[:, None]
    t.col[s] *= (1 - 0.4 * line(ang[s] + 7, 30, 0.8))[:, None]
    team_paint(t, t["fin"], 0.86, 0.66)
    s = t["fin"]
    # Dirt towards the ground and a welded frame along the outline.
    t.col[s] *= (0.62 + 0.38 * step(0.0, 0.30, z[s]))[:, None]
    metal(t, t["leg"], PALE * 0.80, 0.9, 0.6, 0.4)
    s = t["leg"] & (np.abs(t.n[:, 2]) < 0.5) & (z > 0.14) & (z < 0.36)
    slat = line(z[s], 0.055, 0.024)
    t.col[s] *= 1 - 0.6 * slat[:, None]
    t.h[s] -= 0.010 * slat
    metal(t, t["box"], rgb(30, 30, 36), 0.9, 0.55, 0.3)
    metal(t, t["under"], rgb(34, 34, 40), 0.3, 0.9, 0.1)
    metal(t, t["pipe"], rgb(74, 60, 44), 1.0, 0.6, 0.5)
    metal(t, t["sleeve"], PALE * 0.95, 1.0, 0.45, 0.5)
    metal(t, t["conduit"], rgb(186, 186, 196), 0.5, 0.45, 0.4)
    s = t["pipe sleeve"]
    t.col[s] = mix(t.col[s], RUST, 0.5 * step(0.55, 0.72, noise(p[s], 7, 4, 10)))
    metal(t, t["hose"], rgb(46, 46, 54), 0.4, 0.7, 0.1)
    s = t["hose"]
    along = hose_length(p[s])
    rib = 0.5 + 0.5 * np.cos(along / 0.075 * 2 * np.pi)
    t.col[s] *= (0.35 + 1.0 * step(0.25, 0.75, rib))[:, None]
    t.h[s] += 0.014 * rib
    if damaged:
        damage(t, ang)
    t.save(out)


def hose_length(p):
    """Distance along the hose for points on its surface."""
    from scipy.spatial import cKDTree

    path = np.load(f"{sys.argv[1]}/hose.npy")
    steps = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    _, i = cKDTree(path).query(p, workers=8)
    return steps[i]


if __name__ == "__main__":
    work, size, only = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    for name in ("body", "damaged"):
        if only in ("all", name):
            body(f"{work}/{name}", size, damaged=name == "damaged")
