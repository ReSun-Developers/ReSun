"""Mobile Sensor Array of Nod: the shape of gdi_mobile_sensor_array.py in the paint of Nod's vehicles (skin, enamel, belt and sign of nod_tick_tank.py):
calm dark steel, the first length of the mast, the cab, the sills and the locker in the owner's colour, black slots, the Brotherhood's sign."""
import gdi_mobile_sensor_array as gdi
from gdi_mobile_sensor_array import CLIPS, JOINTS, PARTS, shape  # noqa: F401

NAME = "nod_mobile_sensor_array"
FOLDER, ART = "vehicles/nod", "vehicles/nod_mobile_sensor_array_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL, SHARP = gdi.BEVEL, gdi.SHARP


def livery(t, steel_only=lambda t: None):
    """In the axes of the vehicle with the mast down. steel_only: more dark parts, painted before finish()."""
    import materials as m
    import materials_nod as nod
    import nod_tick_tank as tank
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, top, flank = np.abs(x), n[:, 2] > 0.8, np.abs(n[:, 0]) > 0.8
    m.edge_distance(t)
    front = y > -0.01
    # Running gear and guards.
    s = t["track"]
    y0, y1, h = 0.0, 1.0, gdi.TRACK_H
    outline = [(y0 + 0.20, 0), (y1 - 0.20, 0), (y1 - 0.055, h * 0.42), (y1, h * 0.72), (y1 - 0.04, h), (y0 + 0.04, h), (y0, h * 0.72), (y0 + 0.055, h * 0.42)]
    along = np.where(front[s], (y[s] - 0.020) / 1.025, (y[s] + 1.100) / 1.065)
    tank.belt(t, s, tank.round_the(outline, along, z[s]), ax[s] - sum(gdi.POD_X) / 2, mud=0.5, bars=0.45, tone=-8)
    tank.skin(t, t["well"], "machinery", -14, 9, wear=0)
    s = t["wheel"]
    tank.skin(t, s, "steel_dark", -22, 10)
    axles = np.array([gdi.axle_y(q, i) for q in gdi.PODS for i in range(3)])
    r = np.hypot(y[s] - axles[np.argmin(np.abs(y[s][:, None] - axles), axis=1)], z[s] - gdi.ROAD_Z)
    m.darken(t, s, 24 * step(0.064, 0.070, r) + 14 * step(0.009, 0.003, np.abs(r - 0.032)))
    s = t["guard"]
    tank.skin(t, s, "nod_main", -3, 21, rust=0.45)
    f = s & (n[:, 2] > 0.5)
    v = y[f] - np.where(front[f], 0.53, -0.57)
    m.seam(t, f, np.abs(np.abs(v) - 0.180), "vehicle")
    # Hull and housings: a few tones of one grey.
    tank.skin(t, t["deck"], "machinery", 0, 22, wear=0.6)
    f = t["deck"] & top
    m.darken(t, f, 7 * step(0.36, 0.44, np.abs((y[f] / 0.050) % 1 - 0.5)))
    tank.skin(t, t["hull bed"], "nod_dark", -2, 24, rust=0.3)
    f = t["bed"] & (n[:, 0] > 0.8)
    m.hatch(t, f, y[f], z[f], (0.560, 0.960, 0.372, 0.468), 3, 0.015, seams="flap")
    s = t["house"]
    tank.skin(t, s, "nod_main", -3, 23, rain=0.25, rust=0.35)
    f = s & (n[:, 0] < -0.8)
    m.seam(t, f, np.minimum(np.abs(y[f] + 0.780), np.where(y[f] > -0.780, np.abs(z[f] - 0.450), 9)), "vehicle")
    f = s & (n[:, 0] > 0.8)
    m.seam(t, f, np.abs(y[f] + 0.600), "vehicle")
    m.hatch(t, f, y[f], z[f], (-0.500, -0.270, 0.440, 0.780), 3, 0.03, seams="flap")
    tank.skin(t, t["vent spot box tail aerial reel beacon"], "machinery", 1, 27)
    s = t["reel"]
    m.darken(t, s, -10 * np.cos(x[s] / 0.036 * 6.2832))
    t.h[s] += 0.010 * np.cos(x[s] / 0.036 * 6.2832)
    tank.skin(t, t["leg"], "nod_light", 6, 28)
    tank.skin(t, t["foot ram yoke"], "steel_dark", -20, 25)
    tank.skin(t, t["rod"], "steel", 0, 26, rain=0)
    tank.skin(t, t["clamp tip"], "machinery", 4, 29)
    s = t["tip"] & (n[:, 1] > 0.8)
    m.darken(t, s, 10 * step(0.008, 0.004, np.abs(np.hypot(x[s] - gdi.MAST_X, z[s] - gdi.MAST_Z) - 0.045)))
    if t["core"].any():
        tank.skin(t, t["core"], "machinery", -12, 30)
    # Mast in dark steel, but for its first length.
    s = t["mast"]
    tank.skin(t, s, "nod_main", 0, 31, rain=0.25, rust=0.25)
    first = s & (y > gdi.CLAMPS[0]) & (y < gdi.CLAMPS[1])
    u = np.where(np.abs(n[s, 0]) > 0.8, z[s] - gdi.MAST_Z, x[s] - gdi.MAST_X)
    straight = np.maximum(np.abs(n[s, 0]), np.abs(n[s, 2])) > 0.9
    bolt = straight * step(0.015, 0.010, np.min([np.hypot(y[s] - c - e, np.abs(u) - o) for c in gdi.CLAMPS for e in (-0.058, 0.058) for o in (0.030, 0.092)], axis=0))
    m.darken(t, s, 10 * bolt)
    f = s & flank
    m.hatch(t, f, y[f], z[f], (0.165, 0.440, gdi.MAST_Z - 0.092, gdi.MAST_Z + 0.092), 3, 0.02, seams="flap")
    # Cab: dark roof, black posts round dusty glass.
    tank.skin(t, t["cab pane"], "nod_dark", 6, 32)
    steel_only(t)
    red = first | t["sill locker"] | t["cab"] & (z < 0.61)
    lit = t["beacon tail"] | (t["box spot"] & (n[:, 1] > 0.8))
    m.finish(t, ~red & ~lit & ~t["pane feed"], 0.4)

    # The narrow sills and the locker: no strings of small chips, but a few long ones at corners.
    narrow = t["sill locker"]
    tank.enamel(t, red & ~narrow, 0, 6, cuts=1.0)
    tank.enamel(t, narrow, 0, 6, chips=0.0)
    f = narrow & (np.abs(n[:, 2]) > 0.2) | narrow & (np.abs(n[:, 0]) > 0.8) & (z > 0.35)
    far = np.min([np.hypot((y[f] - c) / long, (z[f] - h) / 0.012) + 9 * (x[f] * k < 0) for c, h, long, k in ((0.930, 0.388, 0.080, 1), (0.880, 0.388, 0.070, -1), (-1.060, 0.535, 0.060, -1))], axis=0)
    w = step(1.0, 0.85, far + 0.7 * (noise(p[f], 26, 3, 44) - 0.5))
    t.col[f], t.team[f], t.rough[f] = mix(t.col[f], rgb(58, 56, 55), w), t.team[f] * (1 - w), mix(t.rough[f], np.float32(0.75), w)
    m.darken(t, s, 10 * bolt * first[s])
    f = first & ~flank & (np.abs(n[:, 2]) > 0.9)
    m.hatch(t, f, x[f], y[f], (gdi.MAST_X - 0.085, gdi.MAST_X + 0.085, -0.560, -0.120), 4, 0.02, seams="flap")
    f = t["cab"] & (n[:, 0] < -0.8) & (z < 0.61)
    m.hatch(t, f, y[f], z[f], (0.600, 0.930, 0.362, 0.578), 4, 0.02, seams="flap")
    # Black: slots of cab, mast, housing and guards, the grille on the slope.
    f = t["cab"] & (n[:, 1] > 0.7) & (z < 0.61)
    nod.nod_slot(t, f, (((z[f] - 0.520) / 0.036) % 1 - 0.5) * 0.036, np.minimum(0.118 - np.abs(x[f] + 0.164), 0.052 - np.abs(z[f] - 0.520)), 0.012, 0.010)
    for f, c, off in ((s & flank, y, z - gdi.MAST_Z), (s & (n[:, 2] > 0.9), y, x - gdi.MAST_X)):
        nod.nod_slot(t, f, (((c[f] - 0.665) / 0.036) % 1 - 0.5) * 0.036, np.minimum(0.080 - np.abs(off[f]), 0.100 - np.abs(c[f] - 0.773)), 0.012, 0.010)
    f = t["house"] & (n[:, 0] < -0.8)
    nod.nod_slot(t, f, ((z[f] / 0.036) % 1 - 0.5) * 0.036, np.minimum(0.070 - np.abs(y[f] + 0.910), 0.108 - np.abs(z[f] - 0.620)), 0.012, 0.010)
    f = t["house"] & (n[:, 1] > 0.5) & (n[:, 2] > 0.3)
    v = (z[f] - 0.655) / 0.815
    nod.nod_slot(t, f, ((v / 0.050) % 1 - 0.5) * 0.050, np.minimum(0.125 - np.abs(x[f] + 0.168), 0.200 - np.abs(v)), 0.017, 0.012)
    f = t["guard"] & (n[:, 2] > 0.8)
    v = y[f] - np.where(front[f], 0.53, -0.57)
    nod.nod_slot(t, f, ((v / 0.056) % 1 - 0.5) * 0.056, np.minimum(0.126 - np.abs(v), 0.046 - np.abs(ax[f] - 0.480)), 0.014, 0.008)
    f = t["vent"] & top
    nod.nod_slot(t, f, ((y[f] / 0.044) % 1 - 0.5) * 0.044, np.minimum(0.075 - np.abs(x[f] + 0.165), 0.120 - np.abs(y[f] + 0.582)), 0.013, 0.008)

    gdi.windows(t)
    # Lamps.
    f = t["box"] & (n[:, 1] > 0.8)
    u, v = np.where(x[f] < 0, x[f] + 0.190, x[f] - 0.205), z[f] - np.where(x[f] < 0, 0.383, 0.403)
    r = np.hypot(np.abs(u) - 0.046, v)
    w = np.flatnonzero(f)[r < 0.040]
    one = np.zeros(len(p), bool)
    one[w] = True
    tank.lens(t, one, r[r < 0.040], 0.040)
    f = t["spot"] & (n[:, 1] > 0.8) & (y > 0.86)
    tank.lens(t, f, np.hypot(np.min([np.abs(x[f] - c) for c in gdi.SPOTS], axis=0), z[f] - 0.988), 0.050)
    for part, colour, glow in (("tail", (128, 18, 12), (150, 18, 10)), ("beacon", (150, 24, 14), (120, 14, 8))):
        f = t[part] & ((n[:, 1] < -0.7) & (np.hypot(ax - 0.375, z - 0.385) < 0.027) if part == "tail" else z > 0.895)
        t.col[f], t.glow[f], t.rough[f], t.metal[f] = rgb(*colour), rgb(*glow), 0.3, 0
    # Dust low down.
    f = t["guard hull leg foot sill locker cab wheel"] & (z < 0.45)
    w = 0.32 * step(0.32, 0.10, z[f] + 0.16 * (noise(p[f], 9, 4, 42) - 0.5))
    t.col[f] = mix(t.col[f], rgb(90, 72, 48), w)
    t.team[f] *= 1 - w
    t.rough[f] = mix(t.rough[f], np.float32(0.9), w)
    # The sign: on the housing and on the red length of the mast.
    f = t["house"] & (n[:, 0] < -0.8)
    tank.sign(t, f, -(y[f] + 0.460), z[f] - 0.660, 0.200, worn=0.5, tone=200)
    f = first & flank
    tank.sign(t, f, np.sign(n[f, 0]) * (y[f] + 0.335), z[f] - gdi.MAST_Z, 0.200, worn=0.5, tone=220)


def paint(t, variant):
    livery(t)
