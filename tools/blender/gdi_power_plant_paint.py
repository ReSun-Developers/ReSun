"""Paints the GDI Power Plant: python3 gdi_power_plant_paint.py <work folder> <texture size> all|body|damaged|turbine"""
import sys

import numpy as np
from gdi_power_plant_spec import (
    BODY_PARTS, BREAKS, CONE_BOTTOM, CONE_HOLE, CONE_SEAMS, CONE_TOP, D, DOOR, LAMP_HALF_ANGLE, LAMP_ROWS,
    LID_HEIGHT, TURBINE_PARTS, WALL_TOP, WORKING_LAMPS, base_radius, broken_top, cone_radius, crack_line,
)
from paint_lib import (
    BARE, RUST, Painter, around, fractures, line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask, turn,
)

STEEL = rgb(116, 119, 142)


def damage(t, ang, rad):
    """Cracks, soot and the hole, over the finished paint."""
    p, z = t.p, t.p[:, 2]
    solid = t["concrete ledge plaza cone rim collar"]  # the cracks of the lids are modelled
    crack = fractures(p) * step(0.50, 0.58, noise(p, 1.3, 2, 32)) * solid
    t.col *= 1 - 0.8 * crack[:, None]
    t.team *= 1 - crack
    t.h -= 0.008 * crack

    fine = noise(p, 9.0, 4, 33)
    soot = np.zeros(len(p))
    tower = (p[:, 0] < 0) & (p[:, 1] > 0)
    azimuth, height, size = CONE_HOLE
    side = turn(ang, azimuth) * np.radians(1) * cone_radius(height)
    cone = t["cone"]
    away = np.hypot(side, z - height) / size + 0.7 * (fine - 0.5)
    soot = np.maximum(soot, step(2.5, 0.8, away) * cone)
    edge = np.array([broken_top(a) for a in range(-180, 181)])
    below = np.interp(ang, np.arange(-180, 181), edge) - z
    gap = step(75, 40, np.abs(turn(ang, -72)))
    soot = np.maximum(soot, step(0.42, 0.02, below + 0.35 * (fine - 0.5)) * (0.35 + 0.6 * gap) * cone)
    for name, (x, y) in {"left": (-D, -D), "front": (D, -D)}.items():
        at = BREAKS[name][0]
        near = (np.abs(p[:, 0] - x) < 0.95) & (np.abs(p[:, 1] - y) < 0.95)
        # Soot around the gap, on the pieces of the lid beside it and on the concrete below.
        gx, gy = x + 0.52 * np.cos(np.radians(at)), y + 0.52 * np.sin(np.radians(at))
        d = np.sqrt((p[:, 0] - gx) ** 2 + (p[:, 1] - gy) ** 2 + (z - LID_HEIGHT + 0.08) ** 2) + 0.30 * (fine - 0.5)
        soot = np.maximum(soot, 0.85 * step(0.36, 0.10, d) * near * t["concrete rim lid torn shard"])
        # One wide crack from the gap to the ground.
        s = near & t["concrete"]
        side = np.radians(turn(ang[s], at)) * rad[s]
        off = np.full(s.sum(), 9.0)
        line_ = [(np.radians(a - at) * base_radius(h), h) for a, h in crack_line(name)]
        for (u0, v0), (u1, v1) in zip(line_, line_[1:]):
            k = np.clip(((side - u0) * (u1 - u0) + (z[s] - v0) * (v1 - v0)) / ((u1 - u0) ** 2 + (v1 - v0) ** 2), 0, 1)
            off = np.minimum(off, np.hypot(side - u0 - k * (u1 - u0), z[s] - v0 - k * (v1 - v0)))
        wide = 0.008 + 0.020 * z[s] / WALL_TOP + 0.008 * (fine[s] - 0.5)
        gash = step(wide, wide * 0.6, off)
        t.col[s] = mix(t.col[s], rgb(26, 24, 26), gash)
        t.h[s] -= 0.02 * gash
    soot = np.maximum(soot, 0.5 * step(0.62, 0.75, noise(p, 1.9, 4, 34)) * ~tower)
    t.col[:] = mix(t.col, rgb(30, 29, 36), 0.86 * soot)
    t.team *= 1 - 0.75 * soot
    t.rough[:] = np.maximum(t.rough, 0.9 * soot)
    t.metal *= 1 - 0.7 * soot
    hole = step(1.0, 0.86, away) * cone
    lip = step(1.0, 1.08, away) * step(1.35, 1.12, away) * cone
    t.col[:] = mix(t.col, BARE * 0.9, 0.55 * lip)
    t.col[:] = mix(t.col, rgb(20, 20, 40), hole)
    t.h -= 0.015 * hole
    t.glow *= (1 - hole)[:, None]
    s = t["torn"]
    t.col[s] = mix(rgb(84, 78, 68), rgb(150, 144, 126), noise(p[s], 14, 4, 36))
    t.col[s] = mix(t.col[s], rgb(30, 29, 32), 0.7 * soot[s])
    t.rough[s] = 0.95
    metal(t, t["shard"], rgb(92, 94, 108), 0.6, 0.55, 0.5)
    t.col[t["shard"]] *= 1 - 0.5 * soot[t["shard"]][:, None]
    s = t["pit"]
    t.col[s] = rgb(24, 23, 26) * (0.5 + 0.9 * noise(p[s], 6, 3, 37))[:, None]
    t.rough[s] = 0.95
    s = t["cone_inside"]
    t.col[s] = rgb(46, 46, 78) * (0.45 + 0.9 * noise(p[s], 7, 4, 35))[:, None] * step(1.55, 2.4, z[s])[:, None]


def body(folder, out, damaged=False):
    t = Painter(folder, BODY_PARTS)
    p, z = t.p, t.p[:, 2]
    # Angle and radius around the nearest of the four round bases.
    cx, cy = np.where(p[:, 0] > 0, D, -D), np.where(p[:, 1] > 0, D, -D)
    ang, rad, streak_p = around(p, cx, cy)
    streak_p = streak_p + np.stack([cx * 3, cy * 3, 0 * cx], 1).astype(np.float32)

    # Concrete: pale where the rain washes it, else under ochre dust from the ground, rust from the rims and grime.
    side = t["concrete"] & (p[:, 1] > 0) & (np.abs(p[:, 0]) < 0.66) & (np.abs(t.n[:, 1]) > 0.95)  # walls of the passage
    streak_p[side] = np.stack([1.2 * p[side, 0] + 7, 0 * p[side, 0], 0.12 * z[side]], 1)
    s = t["concrete ledge"]
    big, fine = noise(p[s], 2.2, 5, 5), noise(p[s], 30, 3, 6)
    runs, thin = noise(streak_p[s], (9, 9, 9), 4, 7), noise(streak_p[s], (17, 17, 12), 3, 41)
    patch, spots = noise(p[s], 2.7, 4, 42), noise(p[s], 7.5, 4, 43)
    up = np.minimum(z[s] / WALL_TOP, 1)
    c = mix(rgb(112, 109, 92), rgb(166, 161, 138), big)
    c = mix(c, rgb(154, 124, 72), 0.50 * step(0.46, 0.68, 0.7 * patch + 0.3 * spots))
    c = mix(c, rgb(64, 68, 46), 0.55 * step(0.50, 0.70, runs) * step(0.05, 1.0, up))
    c = mix(c, rgb(128, 84, 42), 0.50 * step(0.52, 0.68, thin) * step(0.15, 0.95, up + 0.5 * (patch - 0.5)))
    c = mix(c, rgb(144, 108, 58), 0.58 * step(0.42, -0.05, up + 0.9 * (spots - 0.5)))
    c = mix(c, rgb(68, 52, 34), 0.72 * step(0.28, 0.0, up + 0.35 * (big - 0.5)))
    c = mix(c, rgb(70, 58, 42), 0.45 * step(0.86, 1.0, up + 0.25 * (runs - 0.5)) * t["concrete"][s])
    t.col[s] = c * (0.78 + 0.28 * fine[:, None])
    t.rough[s] = 0.92
    joint = line(ang[s], 45, 0.9) * step(0.5, 0.55, rad[s]) * ~side[s]
    grime = line(ang[s], 45, 4.0) * step(0.5, 0.55, rad[s]) * step(0.35, 0.62, spots) * ~side[s]
    t.col[s] = mix(t.col[s], rgb(66, 50, 32), np.maximum(0.45 * joint, 0.40 * grime))
    t.h[s] += 0.004 * fine - 0.005 * joint

    # The floor under the bases and the hub is only seen during the buildup: open ground, no shade.
    t.ao[t["plaza"] & ((rad < 0.79) | (np.abs(p[:, :2]).max(1) < 0.31))] = 1
    s = t["plaza"]
    big, fine = noise(p[s], 2.5, 4, 9), noise(p[s], 38, 3, 10)
    c = mix(rgb(120, 118, 104), rgb(172, 168, 148), big) * (0.70 + 0.5 * fine[:, None])
    c = mix(c, rgb(146, 118, 72), 0.42 * step(0.45, 0.68, noise(p[s], 3.4, 4, 11)))
    c = mix(c, rgb(74, 60, 42), 0.60 * step(0.80, 0.35, t.ao[s] + 0.3 * (noise(p[s], 7, 3, 44) - 0.5)))
    joint = np.maximum(line(p[s, 0], 0.53, 0.012), line(p[s, 1], 0.53, 0.012))
    t.col[s] = mix(c, rgb(60, 48, 32), 0.55 * joint)
    t.rough[s] = 0.95
    t.h[s] += 0.006 * fine - 0.01 * joint

    s = t["cone"]
    big, fine = noise(p[s], 2.0, 5, 12), noise(p[s], 24, 3, 13)
    runs = noise(streak_p[s], (8, 8, 8), 4, 14)
    zs, an = z[s], ang[s]
    c = mix(rgb(124, 92, 38), rgb(172, 134, 60), big)
    steps = np.array([CONE_BOTTOM[1], *CONE_SEAMS, CONE_TOP[1]])
    plate = np.clip(np.searchsorted(steps, zs) - 1, 0, 4)
    c = c * np.array([0.90, 1.03, 0.95, 1.05, 0.92], np.float32)[plate][:, None]
    below = steps[np.minimum(plate + 1, 5)] - zs  # distance to the seam above
    joint = line(an + plate * 15 + 7, 30, 0.75)
    c = mix(c, rgb(78, 54, 22), 0.7 * step(0.55, 0.74, runs) * step(0.42, 0.02, below))
    c = mix(c, rgb(110, 120, 100), 0.55 * step(0.60, 0.72, noise(p[s], 4.2, 4, 15)) * step(1.95, 1.7, zs))
    # The rusty mouth.
    c = mix(c, mix(rgb(118, 54, 26), rgb(66, 36, 24), step(0.35, 0.65, noise(p[s], 7, 4, 22))),
            0.92 * step(2.56, 2.80, zs + 0.30 * (runs - 0.5)))
    c = mix(c, rgb(214, 176, 92), 0.7 * t.edge[s] * step(0.45, 0.6, fine) * step(2.6, 2.5, zs))
    # "01", to the left of the corner that faces the player.
    u, v = turn(an, -91) * np.radians(1) * 0.43 / 0.33, (zs - 2.17) / 0.35
    worn = stamp(text_mask("01"), u, v) * (0.55 + 0.45 * step(0.25, 0.40, noise(p[s], 16, 3, 16)))
    c = mix(c, rgb(48, 40, 28), 0.88 * worn)
    # Painted seams: a groove, worn paint on the plate below it, dirt and shade on the plate above.
    above = zs - steps[plate]
    groove = np.maximum(step(0.009, 0.004, below) * (plate < 4), step(0.009, 0.004, above) * (plate > 0))
    lip = step(0.006, 0.011, below) * step(0.026, 0.016, below) * (plate < 4)
    c = mix(c, rgb(210, 172, 92), 0.28 * lip * step(0.38, 0.55, fine))
    c = c * (1 - 0.12 * step(0.05, 0.0, above) * (plate > 0))[:, None]
    dark = np.maximum(joint, 0.75 * groove)
    t.col[s] = c * (0.90 + 0.2 * fine[:, None]) * (1 - 0.55 * dark[:, None])
    t.rough[s] = 0.72 + 0.2 * (runs - 0.5)
    t.h[s] += 0.0025 * fine - 0.006 * joint - 0.004 * groove + 0.001 * lip
    # Lamps in the seams, at rest: dim amber. The moving pulse is a separate model.
    lamp = np.zeros(len(zs), bool)
    lit = np.zeros(len(zs), bool)
    for row, (height, azimuths) in enumerate(LAMP_ROWS):
        for index, azimuth in enumerate(azimuths):
            here = (np.abs(turn(an, azimuth)) < LAMP_HALF_ANGLE) & (np.abs(zs - height) < 0.012)
            lamp |= here
            if not damaged or (row, index) in WORKING_LAMPS:
                lit |= here
    t.col[s] = np.where(lamp[:, None], np.where(lit[:, None], rgb(200, 180, 105), rgb(58, 54, 44)), t.col[s])
    t.glow[s] = np.where(lit[:, None], rgb(150, 122, 62), 0)

    s = t["cone_inside"]
    t.col[s] = rgb(66, 40, 26) * (0.5 + noise(p[s], 6, 4, 17))[:, None] * step(1.75, 2.8, z[s])[:, None]
    t.rough[s] = 0.95

    team_paint(t, t["rim"], 0.74, 0.58)
    # Dust and grime on the rims, over the owner's colour: thin, most of it at the lower edge and in the corner to the lid.
    s = t["rim"]
    dust = noise(p[s], 6.0, 4, 45)
    low = np.maximum(step(0.035, -0.03, z[s] - LID_HEIGHT), step(0.60, 0.575, rad[s]))
    dust = np.clip(0.22 * step(0.52, 0.68, dust) + 0.42 * low * step(0.42, 0.62, dust), 0, 0.55)
    t.col[s] = mix(t.col[s], rgb(112, 84, 48), dust)
    t.team[s] *= 1 - 0.8 * dust
    t.rough[s] = np.maximum(t.rough[s], 0.9 * dust)
    team_paint(t, t["dome"], 0.85, 0.75)
    team_paint(t, t["bracket"], 0.68, 0.62)
    team_paint(t, t["collar"], 0.58, 0.60)
    s = t["collar"]
    joint = line(ang[s] + 22.5, 45, 1.2)
    t.col[s] *= 1 - 0.6 * joint[:, None]
    t.h[s] -= 0.006 * joint
    # Door (left) and louvres (right) on the two boxes in the collar.
    s = t["bracket"] & (rad < 0.62) & (np.abs(z - DOOR[0]) < DOOR[1] + 0.005)
    left = np.abs(turn(ang, -92)) < 18
    right = np.abs(turn(ang, 0)) < 18
    side = turn(ang, np.where(left, -92, 0)) * np.radians(1) * 0.58
    d = s & left
    frame = np.maximum(np.abs(side[d]) / 0.078, np.abs(z[d] - DOOR[0]) / (DOOR[1] - 0.045))
    groove = step(0.86, 0.92, frame) * step(1.06, 1.0, frame)
    knob = np.hypot(side[d] - 0.045, z[d] - DOOR[0] + 0.01) < 0.012
    t.col[d] *= 1 - 0.7 * np.maximum(groove, knob)[:, None]
    t.h[d] -= 0.008 * groove
    d = s & right & (np.abs(side) < 0.105) & (np.abs(z - DOOR[0]) < DOOR[1] - 0.04)
    slat = line(z[d] - DOOR[0], 0.048, 0.022)
    t.col[d] *= 1 - 0.8 * slat[:, None]
    t.h[d] -= 0.012 * slat

    metal(t, t["lid"], STEEL, 0.6, 0.45, 0.55)
    s = t["lid"]
    r, a = rad[s], np.radians(ang[s] + 45)
    lx, ly = r * np.cos(a), r * np.sin(a)
    hole = np.min([np.hypot(lx - x, ly - y) for x, y in ((0.31, 0), (-0.31, 0), (0, 0.31), (0, -0.31))], axis=0)
    ring = step(0.085, 0.078, hole) * step(0.055, 0.062, hole)
    pit = step(0.062, 0.056, hole)
    t.col[s] = mix(t.col[s] * (1 + 0.15 * ring[:, None]), rgb(14, 14, 18), pit)
    t.metal[s] *= 1 - pit
    t.rough[s] = np.maximum(t.rough[s], pit)
    grime = step(0.50, 0.57, r + 0.06 * (noise(p[s], 6, 3, 18) - 0.5))
    t.col[s] *= 1 - 0.5 * grime[:, None]
    # Ochre dust: a ring along the rim, some around the holes, thin drifts between them.
    near, drift = noise(p[s], 9, 4, 46), noise(p[s], 3.2, 4, 47)
    dust = 0.62 * step(0.43, 0.57, r + 0.20 * (near - 0.5))
    dust = np.maximum(dust, 0.45 * step(0.13, 0.07, hole + 0.12 * (near - 0.5)))
    dust = np.maximum(dust, 0.34 * step(0.48, 0.68, 0.7 * drift + 0.3 * near)) * (1 - pit)
    t.col[s] = mix(t.col[s], rgb(124, 100, 64) * (0.75 + 0.5 * near[:, None]), dust)
    t.metal[s] *= 1 - 0.8 * dust
    t.rough[s] = np.maximum(t.rough[s], 0.45 + 0.45 * dust)
    t.h[s] += 0.002 * ring - 0.012 * step(0.075, 0.045, hole)

    metal(t, t["roof"], rgb(72, 78, 98), 0.6, 0.6, 0.4)
    s = t["roof"] & (t.n[:, 2] > 0.9)
    slat = line(p[s, 0], 0.065, 0.016)
    t.col[s] *= 1 - 0.55 * slat[:, None]
    t.h[s] -= 0.01 * slat
    metal(t, t["cabinet"], rgb(74, 80, 106), 0.8, 0.55, 0.4)
    s = t["cabinet"] & (np.abs(z - 0.58 * WALL_TOP) < 0.075) & (np.abs(t.n[:, 2]) < 0.5)
    along = np.where(np.abs(t.n[s, 0]) > 0.5, p[s, 1] - 0.06, p[s, 0] + 1.22)
    vent = line(along, 0.085, 0.035) * (np.abs(along) < 0.17)
    t.col[s] *= 1 - 0.8 * vent[:, None]
    t.h[s] -= 0.012 * vent
    metal(t, t["insulator"], rgb(78, 84, 112), 0.3, 0.45, 0.0)
    s = t["insulator"]
    rib = 0.5 + 0.5 * np.cos((z[s] - WALL_TOP - 0.18) / 0.072 * 2 * np.pi)
    t.col[s] *= (0.22 + 0.95 * step(0.15, 0.7, rib))[:, None]
    t.h[s] += 0.012 * rib
    metal(t, t["hub"], rgb(94, 70, 44), 1.0, 0.65, 0.5)
    s = t["hub"] & (t.n[:, 2] > 0.9) & (z > 0.3)
    grate = np.maximum(line(p[s, 0], 0.05, 0.02), line(p[s, 1], 0.05, 0.02))
    t.col[s] = mix(t.col[s] * 0.35, t.col[s] * 1.1, grate)
    t.h[s] += 0.006 * grate
    metal(t, t["pipe"], rgb(100, 80, 46), 1.0, 0.6, 0.5)
    s = t["pipe hub"]
    t.col[s] = mix(t.col[s], RUST, 0.6 * step(0.55, 0.72, noise(p[s], 7, 4, 19)))
    if damaged:
        damage(t, ang, rad)
    t.save(out)


def turbine(folder, out):
    t = Painter(folder, TURBINE_PARTS)
    p, z = t.p, t.p[:, 2]
    ang, rad, streak_p = around(p, 0, 0)
    metal(t, t["shell"], STEEL * 1.08, 0.6, 0.42, 0.55)
    s = t["shell"]
    joint = line(ang[s] + 22.5, 45, 1.3)
    runs = noise(streak_p[s], (7, 7, 7), 4, 20)
    t.col[s] = mix(t.col[s], rgb(64, 60, 58), 0.6 * step(0.52, 0.72, runs))
    t.col[s] *= (1 - 0.5 * joint[:, None]) * (0.55 + 0.45 * step(0.0, 0.05, z[s]))[:, None]
    t.h[s] -= 0.006 * joint
    # The orange mark that shows the turning in the original sprite.
    mark = (np.abs(turn(ang[s], -45)) < 7) & (np.abs(z[s] - 0.17) < 0.045)
    t.col[s] = np.where(mark[:, None], rgb(196, 98, 34) * (0.8 + 0.4 * runs[:, None]), t.col[s])
    metal(t, t["cap"], STEEL * 1.15, 0.8, 0.40, 0.55)
    metal(t, t["shell_top"], rgb(60, 50, 46), 0.2, 0.7, 0.3)
    s = t["shell_top"]
    t.glow[s] = rgb(120, 46, 8) * step(0.34, 0.25, rad[s])[:, None]
    metal(t, t["rib"], rgb(158, 44, 22), 0.8, 0.55, 0.1)
    s = t["glow"]
    heat = 0.75 + 0.5 * (noise(p[s], 9, 3, 21) - 0.5)
    t.col[s] = rgb(255, 190, 70)
    t.glow[s] = rgb(255, 170, 48) * heat[:, None]
    t.save(out)


if __name__ == "__main__":
    work, size, only = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    if only in ("all", "body"):
        body(f"{work}/body", size)
    if only in ("all", "damaged"):
        body(f"{work}/damaged", size, damaged=True)
    if only in ("all", "turbine"):
        turbine(f"{work}/turbine", size // 4)
