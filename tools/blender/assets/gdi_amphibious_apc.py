"""GDI Amphibious APC, 2.4 m long and 1.35 m wide. Front is +Y.

Shapes after Westwood's press renders: boat hull with an undercut bow, a belt of ribs and grilles all round, sloping roof
with hatches, raised cab, two search lights, a winch at the bow and six big tyres (one axle in front, two behind).
Sizes after the voxel model (APC). Rear ramp and two water jets at the tail."""
import math

from gdi_hover_mlrs import BROWN, OLIVE, coat, field, owner, sign
from gdi_titan import darken, metals, mud, print_on, warning

NAME = "gdi_amphibious_apc"
FOLDER, ART = "vehicles/gdi", "vehicles/apc_art.tres"
SIZE = 1024
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
PARTS = ["hull", "limb", "team", "steel", "dark", "gun", "tyre", "rim", "lamp", "tail", "glass", "mouth", "winch", "rail"]

WHEEL_R, WHEEL_X = 0.205, 0.560
AXLES = (0.500, -0.270, -0.715)
WHEELS = {f"{side}{i}": (s, y) for side, s in (("r", 1), ("l", -1)) for i, y in enumerate(AXLES)}
SEGS = 14
BELT = [(0.500, -1.170), (0.620, -1.080), (0.620, 0.800), (0.360, 1.170)]
ROOF = [(0.280, -1.050), (0.335, -0.980), (0.335, 0.600), (0.220, 0.720)]
Z0, Z1, Z2 = 0.455, 0.600, 0.770


def around(half, z, grow=0.0):
    """Closed outline, counter-clockwise from above, from its right half (listed from tail to nose)."""
    return [(x + grow, y, z) for x, y in half] + [(-x - grow, y, z) for x, y in half[::-1]]


def wheel(b):
    """Around the Z axis, outside up. Every other corner of the tread stands out, changing sides."""
    w = 0.120
    first = len(b.bm.verts)
    b.lathe((0, 0, 0), [(0.150, -w, "tyre"), (WHEEL_R, -w * 0.72, "tyre"), (WHEEL_R, w * 0.72, "tyre"), (0.165, w, "tyre"), (0.122, w * 0.86, "rim"), (0.104, w * 0.42, "rim"),
                        (0.050, w * 0.62, "rim"), (0, w * 0.72, "rim")], SEGS)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(math.hypot(v.co.x, v.co.y) - WHEEL_R) < 1e-4:
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / SEGS)) % SEGS
            grow = 1.0 if (i % 2 == 0) == (v.co.z > 0) else 0.955
            v.co.x, v.co.y = v.co.x * grow, v.co.y * grow


def slope(y, k):
    """Point on the sloping side of the roof; k = 0 at the belt, 1 at the ridge."""
    return 0.620 + (0.335 - 0.620) * k, y, Z1 + (Z2 - Z1) * k


def shape(b, variant):
    from asset_lib import rect

    b.bone = "hull"
    # Belt and roof in one skin.
    b.loft([around(BELT, Z0 - 0.02, -0.035), around(BELT, Z0), around(BELT, Z1), around(BELT, Z1 + 0.012, -0.022), around(ROOF, Z2)], "hull", floor=False)
    # Hull below: narrow between the wheels, bow like a boat, full width between the axles and at the tail.
    b.loft([rect(0, -0.160, 0.150, 0.360, 0.900, 0.05), rect(0, -0.160, 0.200, 0.425, 0.950, 0.05), rect(0, -0.160, 0.450, 0.425, 0.950, 0.05)], "dark", cap=False)

    def bow(z, a, y0, y1, c, y2):
        return [(a, y0, z), (a, y1, z), (c, y2, z), (-c, y2, z), (-a, y1, z), (-a, y0, z)]

    b.loft([bow(0.130, 0.400, 0.640, 0.700, 0.290, 0.790), bow(0.235, 0.450, 0.700, 0.765, 0.310, 0.880), bow(0.450, 0.590, 0.735, 0.800, 0.345, 1.135)], "hull", cap=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.prism([(0.40, 0.000, 0.140), (0.560, 0.010, 0.140), (0.560, 0.225, 0.140), (0.40, 0.235, 0.140)], [(0.40, -0.040, 0.450), (0.600, -0.040, 0.450), (0.600, 0.270, 0.450), (0.40, 0.270, 0.450)],
                    "limb", floor=True)
            b.prism([(0.30, -1.060, 0.215), (0.520, -1.060, 0.250), (0.540, -0.950, 0.330), (0.30, -0.950, 0.330)],
                    [(0.30, -1.145, 0.450), (0.560, -1.110, 0.450), (0.590, -0.950, 0.450), (0.30, -0.950, 0.450)], "limb", floor=True)
            # Handrails beside the steps.
            for y in (-0.020, 0.250):
                b.tube([(0.585, y, 0.205), (0.665, y, 0.215), (0.665, y, 0.640), (0.555, y, 0.630)], 0.013, 5, "rail")
            # Water jet.
            with b.at(loc=(0.400, -1.060, 0.260), rot=(90, 0, 0)):
                b.lathe((0, 0, 0), [(0.076, 0, "gun"), (0.080, 0.140, "steel"), (0.064, 0.142, "mouth"), (0.060, 0.080, "mouth"), (0, 0.080, "mouth")], 10)
            # Hatches on the slopes, in the owner's colour, and smaller vents.
            for y0, y1 in ((-0.985, -0.680), (-0.620, -0.315), (0.085, 0.390)):
                lo = [slope(y, k) for y, k in ((y0, 0.16), (y1, 0.16), (y1, 0.86), (y0, 0.86))]
                hi = [slope(y, k) for y, k in ((y0 + 0.02, 0.21), (y1 - 0.02, 0.21), (y1 - 0.02, 0.81), (y0 + 0.02, 0.81))]
                b.prism(lo, [(x + 0.018, y, z + 0.030) for x, y, z in hi], "team")
            # Search light on the shoulder, square lamp at the edge of the bow, rail behind them.
            b.tube([(0.440, 0.610, 0.690), (0.455, 0.800, 0.695)], 0.050, 9, "limb", cap=True)
            b.tube([(0.455, 0.795, 0.695), (0.460, 0.855, 0.695)], 0.066, 10, "steel", cap=True)
            b.tube([(0.460, 0.850, 0.695), (0.461, 0.863, 0.695)], 0.052, 10, "lamp", cap=True)
            b.prism([(0.195, 0.960, 0.640), (0.345, 0.960, 0.620), (0.345, 1.150, 0.600), (0.195, 1.150, 0.600)], [(0.205, 0.970, 0.715), (0.335, 0.970, 0.715), (0.335, 1.135, 0.700), (0.205, 1.135, 0.700)], "hull")
            b.prism([(0.220, 1.138, 0.622), (0.320, 1.138, 0.622), (0.320, 1.152, 0.622), (0.220, 1.152, 0.622)], [(0.220, 1.130, 0.682), (0.320, 1.130, 0.682), (0.320, 1.146, 0.682), (0.220, 1.146, 0.682)], "lamp", floor=True)
            b.tube([(0.545, 0.440, 0.640), (0.560, 0.440, 0.720), (0.560, 0.600, 0.720), (0.545, 0.600, 0.640)], 0.014, 5, "rail")
            # Round lamps in the bow, tow hooks and the bracket of the winch.
            b.tube([(0.120, 1.150, 0.530), (0.120, 1.185, 0.530)], 0.040, 9, "lamp", cap=True)
            b.beam((0.350, 0.780, 0.215), (0.350, 0.985, 0.190), 0.055, 0.090, "limb")
            b.box((0.350, 0.990, 0.160), (0.050, 0.060, 0.075), "steel", floor=True, taper=0.010)
            b.box((0.545, -1.135, 0.530), (0.060, 0.070, 0.070), "tail", floor=True)
    b.tube([(-0.330, 0.930, 0.205), (0.330, 0.930, 0.205)], 0.042, 8, "winch")
    # Cab: raked windscreen, roof that runs out to the back.
    def cross(y, low, half, high, top):
        return [(half, y, low), (-half, y, low), (-top, y, high), (top, y, high)]

    b.loft([cross(0.180, 0.755, 0.175, 0.780, 0.150), cross(0.420, 0.750, 0.235, 0.865, 0.165), cross(0.720, 0.740, 0.245, 0.880, 0.175), cross(0.965, 0.645, 0.235, 0.705, 0.215)], "glass")
    # Round hatch with a periscope, vent box and radio mast.
    b.lathe((0, -0.265, 0.768), [(0.135, 0.0, "limb"), (0.135, 0.034, "limb"), (0.112, 0.050, "limb"), (0, 0.050, "limb")], 12)
    b.box((0.095, -0.165, 0.830), (0.070, 0.100, 0.060), "dark", taper=0.010)
    b.box((-0.150, -0.130, 0.800), (0.080, 0.130, 0.060), "dark", taper=0.010)
    b.loft([rect(0, -0.720, 0.765, 0.190, 0.150, 0.02), rect(0, -0.720, 0.812, 0.180, 0.140, 0.02), rect(0, -0.720, 0.824, 0.165, 0.125, 0.02)], "limb", floor=False)
    b.tube([(-0.250, -1.000, 0.760), (-0.250, -1.000, 0.850), (-0.250, -1.040, 1.450)], [0.022, 0.010, 0.005], 4, "gun", cap=True)
    # Ramp at the back, its hinge and the exhaust.
    b.prism([(-0.290, -1.195, 0.215), (0.290, -1.195, 0.215), (0.290, -1.030, 0.215), (-0.290, -1.030, 0.215)], [(-0.290, -1.210, 0.585), (0.290, -1.210, 0.585), (0.290, -1.150, 0.585), (-0.290, -1.150, 0.585)],
            "team", floor=True)
    b.tube([(-0.310, -1.150, 0.205), (0.310, -1.150, 0.205)], 0.030, 7, "steel", cap=True)
    for name, (s, y) in WHEELS.items():
        b.bone = f"wheel_{name}"
        with b.at(loc=(WHEEL_X * s, y, WHEEL_R), rot=(0, 90 * s, 0)):
            wheel(b)
    b.bm.normal_update()


JOINTS = {"hull": (None, (0, 0, 0.35)), **{f"wheel_{n}": (None, (WHEEL_X * s, y, WHEEL_R)) for n, (s, y) in WHEELS.items()}}
# 8 cells of speed are 4.8 m/s: three turns of the wheels in one clip.
SECONDS = 3 * math.tau * WHEEL_R / 4.8


def idle(t):
    hum = math.sin(math.tau * 6 * t)
    return {"hull": ((0, 0, 0.0018 * hum), (0, 0.18 * math.sin(math.tau * 5 * t), 0))}


def move(t):
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.007 * math.sin(2 * a)), (0.6 * math.sin(a), 0.6 * math.sin(a + 1), 0))}
    for i, n in enumerate(WHEELS):
        pose[f"wheel_{n}"] = ((0, 0, 0.007 * max(0, math.sin(a + 1.3 * i))), (-1080 * t, 0, 0))
    return pose


CLIPS = {"idle": (2.0, idle), "move": (SECONDS, move)}


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, text_mask

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    # Roof, belt and boat hull in tones of their own.
    coat(t, t["hull"] & (z > Z1 + 0.004), (168, 132, 64))
    coat(t, t["hull"] & (z <= Z1 + 0.004) & (z > Z0 - 0.004), (150, 118, 56))
    coat(t, t["hull"] & (z <= Z0 - 0.004), OLIVE)
    coat(t, t["limb"], BROWN)
    metals(t)
    owner(t, t["team"])
    s = t["mouth"]
    t.col[s], t.rough[s], t.metal[s] = rgb(20, 20, 22), 0.8, 0.2
    metal(t, t["rail"], rgb(142, 138, 130), 0.8, 0.45, 0.7)
    metal(t, t["winch"], rgb(136, 128, 112), 1.0, 0.45, 0.7)
    s = t["winch"]
    darken(t, s, line(ax[s], 0.040, 0.016) * (ax[s] > 0.070), 0.75, 0.010)
    # Belt: raised ribs in pairs along the sides, mesh in front of the steps.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.8) & (z > Z0) & (z < Z1)
    v = z[s] - (Z0 + Z1) / 2
    where = ((y[s] > -1.02) & (y[s] < -0.080)) | ((y[s] > 0.545) & (y[s] < 0.770)) | ((y[s] > 0.02) & (y[s] < 0.22))
    d = np.abs((y[s] / 0.094) % 1 - 0.5) * 0.094
    rib = step(0.0165, 0.0125, d) * step(0.050, 0.046, np.abs(v)) * where
    edge = step(0.0235, 0.0195, d) * step(0.057, 0.053, np.abs(v)) * where * (1 - rib)
    darken(t, s, edge, 0.55, 0.003)
    t.col[s] = mix(t.col[s], np.minimum(t.col[s] * 1.18, 1), rib)
    t.h[s] += 0.010 * rib
    box = np.maximum(np.abs(y[s] - 0.400) - 0.115, np.abs(v) - 0.050)
    mesh = np.maximum(line(y[s] + z[s], 0.026, 0.009), line(y[s] - z[s], 0.026, 0.009))
    t.col[s] = mix(t.col[s], mix(rgb(16, 15, 15) * np.ones((s.sum(), 1), np.float32), rgb(120, 100, 66), mesh), step(0, -0.004, box))
    darken(t, s, step(0.010, 0.006, np.abs(box)), 0.6, 0.003)
    # Cheeks of the bow: unit number and badge; stripes on the front edge of the belt.
    s = t["hull"] & (z > Z0) & (z < Z1) & (n[:, 1] > 0.3) & (n[:, 1] < 0.9)
    q = (np.hypot(ax[s] - 0.620, y[s] - 0.800) / math.hypot(0.260, 0.370) - 0.5) * np.sign(x[s])
    ln = math.hypot(0.260, 0.370)
    print_on(t, s, stamp(text_mask("05"), 0.5 + (q * ln - 0.075 * 1) / 0.150, (z[s] - 0.470) / 0.115))
    sign(t, s, q * ln + 0.105, z[s] - 0.528, 0.132)
    s = t["hull"] & (z > Z0) & (z < Z1) & (n[:, 1] > 0.9) & (y > 1.1)
    warning(t, s, x[s] + 0.8 * z[s], z[s] < Z0 + 0.040, 0.080)
    # Edges of the belt above and below.
    s = t["hull"]
    darken(t, s, line(z[s] - Z1 - 0.006, 9, 0.012) * (n[s, 2] < 0.98) * (y[s] < 1.16), 0.35)
    # Roof: number at the back. Slopes: the big emblem between the hatches, as on the original's shoulder.
    s = t["hull"] & (n[:, 2] > 0.95) & (z > Z2 - 0.01)
    print_on(t, s, stamp(text_mask("05"), 0.5 + (x[s] - 0.02) / 0.270, (y[s] + 1.040) / 0.130))
    s = t["hull"] & (ax > 0.30) & (n[:, 2] > 0.5) & (z > Z1)
    k = (z[s] - Z1) / (Z2 - Z1)
    sign(t, s, (y[s] + 0.115) * np.sign(x[s]), (k - 0.545) * math.hypot(0.285, Z2 - Z1), 0.268)
    # Hatches: dark window in a frame.
    s = t["team"] & (np.abs(n[:, 0]) > 0.3) & (n[:, 2] > 0.4)
    c = np.select([y[s] < -0.65, y[s] < -0.2], [-0.8325, -0.4675], 0.2375)
    k = (z[s] - 0.030 - Z1) / (Z2 - Z1)
    pane = step(0.088, 0.083, np.abs(y[s] - c)) * step(0.170, 0.145, np.abs(k - 0.51))
    t.col[s] = mix(t.col[s], rgb(24, 34, 42), pane)
    t.team[s] *= 1 - pane
    t.rough[s] = mix(t.rough[s], 0.18, pane)
    t.h[s] -= 0.006 * pane
    # Cab: windscreen of two panes and a side window; the rest is painted.
    s = t["glass"]
    u, v, w = x[s], y[s], z[s]
    front = (n[s, 1] > 0.35) & (np.abs(n[s, 0]) < 0.5)
    half = np.interp(v, (0.72, 0.965), (0.175, 0.215))
    side = (np.abs(n[s, 0]) > 0.5) & (v > 0.470) & (v < 0.745)
    pane = np.where(front, step(0.014, 0.022, half - np.abs(u)) * step(0.008, 0.013, np.abs(u)) * step(0.742, 0.752, v) * step(0.945, 0.935, v),
                    side * step(0.862, 0.852, w) * step(0.785, 0.795, w) * step(0.008, 0.013, np.abs(v - 0.600))) > 0.5
    rest, clear = np.zeros(len(p), bool), np.zeros(len(p), bool)
    rest[np.flatnonzero(s)[~pane]] = True
    clear[np.flatnonzero(s)[pane]] = True
    coat(t, rest, (168, 132, 64))
    t.h[rest] += 0.004
    q = p[clear]
    t.col[clear] = mix(rgb(16, 24, 30), rgb(62, 92, 108), step(0.70, 0.90, q[:, 2])) * (0.88 + 0.24 * noise(q, 12, 2, 51))[:, None]
    t.rough[clear], t.metal[clear] = 0.12, 0.0
    # Steps between the wheels: dark rungs; the engine cover.
    s = t["limb"] & (np.abs(n[:, 0]) > 0.7) & (y > -0.05) & (y < 0.28) & (z < 0.46)
    hole = step(0.075, 0.069, np.abs(y[s] - 0.115)) * step(0.024, 0.019, np.abs((z[s] - 0.165) % 0.072 - 0.036)) * (z[s] > 0.165)
    darken(t, s, hole, 0.88, 0.012)
    s = t["limb"] & (n[:, 2] > 0.8) & (y < -0.55) & (z > 0.78)
    darken(t, s, line(y[s], 0.042, 0.019) * step(0.145, 0.138, ax[s]), 0.88, 0.010)
    # Ramp: closed seam, handles, number.
    s = t["team"] & (n[:, 1] < -0.8)
    u, v = x[s], z[s] - 0.400
    out = np.hypot(np.maximum(np.abs(u) - 0.215, 0), np.maximum(np.abs(v) - 0.110, 0))
    darken(t, s, line(out - 0.035, 9, 0.009), 0.65)
    darken(t, s, step(0.030, 0.026, np.abs(np.abs(u) - 0.165)) * step(0.010, 0.007, np.abs(v - 0.090)), 0.85, 0.006)
    m = stamp(text_mask("05"), 0.5 + u / 0.230, (v + 0.105) / 0.165)
    print_on(t, s, m)
    t.team[s] *= 1 - 0.9 * m
    # Tyres: deep blocks; pale rims with five holes.
    s = t["tyre rim"]
    axle = np.array(AXLES)[np.argmin(np.abs(y[s][:, None] - np.array(AXLES)), axis=1)]
    q, w, v = ax[s] - WHEEL_X, y[s] - axle, z[s] - WHEEL_R
    a, r = np.degrees(np.arctan2(v, w)), np.hypot(w, v)
    tyre = t["tyre"][s]
    rubber = mix(rgb(38, 36, 35), rgb(62, 58, 53), noise(p[s], 16, 4, 52))
    groove = line(a + np.sign(q) * 6, 360 / SEGS, 4.5) * step(0.158, 0.170, r)
    groove = np.maximum(groove, line(q, 9, 0.016) * step(0.18, 0.19, r))
    rubber *= (1 - 0.70 * np.maximum(groove, 0.5 * line(r - 0.150, 9, 0.007)))[:, None]
    dust = step(0.42, 0.70, noise(p[s], 8, 4, 53)) * step(0.13, 0.20, r)
    rubber = mix(rubber, rgb(112, 88, 60), 0.35 * dust)
    disc = rgb(126, 106, 68) * (0.82 + 0.3 * noise(p[s], 9, 3, 54))[:, None]
    hole = np.hypot(r - 0.078, ((a + 36) % 72 - 36) / 57.3 * 0.078) < 0.016
    disc = disc * (1 - 0.85 * hole - 0.5 * line(r - 0.102, 9, 0.008) * (1 - hole))[:, None]
    t.col[s] = np.where(tyre[:, None], rubber, disc)
    t.rough[s], t.metal[s] = np.where(tyre, 0.9, 0.55), np.where(tyre, 0.0, 0.35)
    t.h[s] -= 0.014 * groove * tyre
    field(t, t["hull limb team"], 0, 1.0, 0.60)
    field(t, rest)
    mud(t, t["hull limb dark steel gun winch"], 0.40, 0.55)
