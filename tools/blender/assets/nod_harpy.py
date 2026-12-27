"""Nod Harpy, attack helicopter, 2.85 m long without its rotor. Front is +Y.

There is no large Westwood render of it: size, side view and team areas after the original voxel model (APACHE, 0.059 m per
voxel): hanging beak, long dark canopy, covers in the owner's colour over the engines and along the boom, a slanted fin
around the tail fan, grey pods over the skids. Red beak, mast and gun after the sidebar icon. The voxel model has no main
rotor; here it has one with four sickle blades, moving on its own bone."""
import math

from nod_banshee import bead, claw, half_ring, round_y, signals

NAME = "nod_harpy"
FOLDER, ART = "aircraft/nod", "aircraft/harpy_art.tres"
SIZE = 1024
SHARP = 40
PARTS = ["hull", "plate", "team", "glass", "steel", "dark", "blade", "hub", "tyre", "gun", "jet", "red", "green", "white", "lamp"]
BEVEL = 0.007

MAST, ROTOR_R = (0, 0.160, 0.790), 1.16
FAN, FAN_R = (0, -1.130, 0.400), 0.128
GUN = (0, 0.930, 0.165)
# Canopy on the right side: foot of the windscreen, sill, roof. Front seat, then the higher back seat.
A, B, C = (0.050, 1.215, 0.330), (0.080, 1.030, 0.462), (0.088, 0.815, 0.520)
E, D, F = (0.092, 0.815, 0.570), (0.104, 0.680, 0.650), (0.100, 0.520, 0.668)
SA, SB, SC, SD, SF = (0.082, 1.190, 0.308), (0.138, 1.010, 0.350), (0.176, 0.800, 0.400), (0.188, 0.660, 0.425), (0.196, 0.520, 0.440)


def strip(b, rows, thick, part):
    """Raised armour strip: rows of (y, (x, z) low edge, (x, z) high edge) on the right side, thick outwards."""
    out = []
    for y, (x0, z0), (x1, z1) in rows:
        dx, dz = x1 - x0, z1 - z0
        d = math.hypot(dx, dz)
        nx, nz = dz / d * thick, -dx / d * thick
        k = 0.22
        out.append([(x0 - nx, y, z0 - nz), (x1 - nx, y, z1 - nz), (x1 + nx - dx * k, y, z1 + nz - dz * k), (x0 + nx + dx * k, y, z0 + nz + dz * k)])
    b.loft(out, part)


def fuselage(b):
    b.loft([half_ring(-0.930, [(0.030, 0.475), (0.050, 0.510), (0.048, 0.575), (0.022, 0.600)]), half_ring(-0.560, [(0.036, 0.445), (0.068, 0.490), (0.066, 0.570), (0.030, 0.612)]),
            half_ring(-0.260, [(0.050, 0.400), (0.098, 0.460), (0.092, 0.580), (0.044, 0.632)]), half_ring(0.000, [(0.080, 0.290), (0.165, 0.370), (0.150, 0.580), (0.070, 0.665)]),
            half_ring(0.240, [(0.110, 0.200), (0.208, 0.300), (0.196, 0.560), (0.086, 0.690)]), half_ring(0.525, [(0.112, 0.176), (0.212, 0.270), (0.200, 0.452), (0.100, 0.662)])], "hull")
    # Nose below the sill; the beak hangs down and carries a cap in the owner's colour.
    def low(y, w, sill, bottom):
        return half_ring(y, [(w * 0.50, bottom), (w * 1.02, bottom + (sill - bottom) * 0.42), (w, sill)])

    b.loft([low(0.525, 0.205, 0.442, 0.176), low(0.790, 0.184, 0.402, 0.168), low(1.000, 0.147, 0.354, 0.180), low(1.190, 0.090, 0.310, 0.205)], "hull", floor=False, cap=False)
    b.loft([low(1.180, 0.099, 0.322, 0.196), low(1.300, 0.066, 0.288, 0.208), low(1.410, 0.026, 0.246, 0.206), low(1.432, 0.012, 0.232, 0.212)], "team")
    m = lambda p: (-p[0], p[1], p[2])
    f = lambda *pts: b.face([b.bm.verts.new(p) for p in pts], "glass")
    for q, r in ((SA, A), (A, B), (B, C), (E, D), (D, F)):
        f(q, m(q), m(r), r)
    for q, r, u, v in ((SA, SB, B, A), (SB, SC, C, B), (SC, SD, D, E), (SD, SF, F, D)):
        f(v, u, r, q)
        f(m(q), m(r), m(u), m(v))
    # Hoop between the two seats: the back seat looks over it.
    b.loft([half_ring(0.775, [(0.150, 0.380), (0.196, 0.398), (0.112, 0.602)]), half_ring(0.800, [(0.150, 0.380), (0.198, 0.392), (0.108, 0.588)]), half_ring(0.850, [(0.140, 0.370), (0.184, 0.388), (0.096, 0.527)])], "plate")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Cheek under the canopy: one long plate with a drawn-out point.
            strip(b, [(0.420, (0.226, 0.250), (0.216, 0.415)), (0.620, (0.213, 0.236), (0.204, 0.405)), (0.930, (0.168, 0.236), (0.160, 0.345)), (1.130, (0.117, 0.258), (0.110, 0.302))], 0.016, "plate")
            # Cover of the engine, open in front, and the rail along the boom.
            cover = [(-0.330, 0.150, 0.500, 0.030, 0.052), (-0.200, 0.180, 0.495, 0.062, 0.078), (0.080, 0.212, 0.490, 0.082, 0.108), (0.330, 0.224, 0.478, 0.080, 0.110), (0.440, 0.222, 0.472, 0.068, 0.092)]
            b.loft([round_y(y, x, z, hx, hz, 10, 3.0) for y, x, z, hx, hz in cover] + [round_y(0.446, 0.222, 0.472, 0.050, 0.070, 10, 3.0), round_y(0.350, 0.222, 0.472, 0.044, 0.062, 10, 3.0)],
                   ["team"] * 4 + ["steel", "dark"], top="dark")
            strip(b, [(-0.905, (0.062, 0.532), (0.058, 0.580)), (-0.600, (0.082, 0.522), (0.076, 0.582)), (-0.230, (0.118, 0.505), (0.108, 0.590))], 0.013, "team")
            # Exhaust, turned outwards.
            with b.at(loc=(0.178, -0.285, 0.465), rot=(90, 0, 28)):
                b.lathe((0, 0, 0), [(0.050, -0.10, "steel"), (0.056, 0.050, "steel"), (0.046, 0.055, "steel"), (0.040, 0.020, "jet"), (0, 0.020, "jet")], 8)
            # Stub with a rocket pod, the long grey body over the skid.
            b.prism([(0.150, -0.020, 0.270), (0.330, 0.050, 0.262), (0.330, 0.330, 0.262), (0.150, 0.400, 0.270)], [(0.150, 0.000, 0.330), (0.330, 0.060, 0.300), (0.330, 0.320, 0.300), (0.150, 0.380, 0.330)], "plate", floor=True)
            with b.at(loc=(0.330, 0.190, 0.248), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(0.0, -0.250, "jet"), (0.034, -0.250, "dark"), (0.040, -0.275, "steel"), (0.052, -0.265, "steel"), (0.078, -0.150, "plate"), (0.082, 0.180, "plate"), (0.074, 0.235, "steel"), (0.060, 0.235, "gun"), (0.0, 0.215, "gun")], 10)
            # Talon under the pod and a short fin over it.
            claw(b, [(0.372, -0.010, 0.215), (0.420, 0.080, 0.165), (0.425, 0.230, 0.150), (0.400, 0.390, 0.185)], [0.022, 0.026, 0.018, 0.003], "steel", 5)
            # Tailplane, bent down at its end like a claw.
            b.loft([[(0.050, -0.560, 0.535), (0.050, -0.700, 0.552), (0.050, -0.800, 0.540), (0.050, -0.700, 0.520)], [(0.255, -0.655, 0.520), (0.255, -0.765, 0.532), (0.255, -0.845, 0.522), (0.255, -0.765, 0.510)],
                    [(0.318, -0.740, 0.440), (0.330, -0.800, 0.446), (0.318, -0.860, 0.440), (0.306, -0.800, 0.434)]], "plate")
            skid(b)
    # Fairing under the mast and a spine behind it.
    b.loft([half_ring(-0.420, [(0.018, 0.600), (0.024, 0.630), (0.012, 0.640)]), half_ring(-0.080, [(0.050, 0.620), (0.056, 0.690), (0.030, 0.712)]), half_ring(0.120, [(0.072, 0.640), (0.076, 0.712), (0.040, 0.738)]),
            half_ring(0.360, [(0.070, 0.640), (0.070, 0.698), (0.036, 0.718)]), half_ring(0.480, [(0.060, 0.630), (0.056, 0.660), (0.030, 0.672)])], "plate")
    b.lathe((MAST[0], MAST[1], 0), [(0.052, 0.700, "steel"), (0.044, 0.750, "steel"), (0.030, 0.756, "steel"), (0.030, 0.800, "steel")], 8)
    b.tube([(0.050, -0.18, 0.66), (0.056, -0.27, 0.86)], [0.006, 0.003], 3, "dark")


def skid(b):
    x = 0.345
    b.tube([(x, 1.000, 0.115), (x, 0.965, 0.050), (x, 0.900, 0.024), (x, 0.300, 0.024), (x, -0.200, 0.024), (x, -0.255, 0.040)], [0.016, 0.022, 0.024, 0.024, 0.024, 0.016], 6, "tyre", cap=True)
    for y0, y1 in ((0.640, 0.600), (0.060, 0.090)):
        b.beam((0.120, y1, 0.200), (x, y0, 0.030), 0.050, 0.030, "steel")
    b.beam((x, 0.700, 0.052), (x, 0.0, 0.052), 0.046, 0.012, "steel")


def fin(b):
    """Slanted fin with the tail fan in its ring."""
    outline = [(-0.880, 0.625), (-1.000, 0.640), (-1.130, 0.640), (-1.270, 0.630), (-1.330, 0.560), (-1.365, 0.420), (-1.400, 0.240), (-1.425, 0.075), (-1.370, 0.060), (-1.300, 0.110),
               (-1.200, 0.170), (-1.080, 0.210), (-0.960, 0.250), (-0.895, 0.330), (-0.870, 0.440), (-0.865, 0.540)]
    n = len(outline)
    ring = [(FAN[1] + 0.150 * math.cos(a), FAN[2] + 0.150 * math.sin(a)) for a in (math.atan2(z - FAN[2], y - FAN[1]) for y, z in outline)]

    def row(pts, x, k=1.0):
        return [b.bm.verts.new((x, FAN[1] + (y - FAN[1]) * k, FAN[2] + (z - FAN[2]) * k)) for y, z in pts]

    edge = {s: row(outline, 0.018 * s) for s in (1, -1)}
    rim = {s: row(outline, 0.046 * s, 0.93) for s in (1, -1)}
    hole = {s: row(ring, 0.058 * s) for s in (1, -1)}
    lip = {s: row(ring, 0.066 * s, 0.93) for s in (1, -1)}
    inner = {s: row(ring, 0.050 * s, 0.87) for s in (1, -1)}
    for i in range(n):
        j = (i + 1) % n

        def quad(p, q, part):
            # p and q: rows on one side; faces look towards +x for side 1.
            for s in (1, -1):
                v = (p[s][i], p[s][j], q[s][j], q[s][i])
                b.face(v if s > 0 else v[::-1], part)
        quad(edge, rim, "team")
        quad(rim, hole, "team")
        quad(hole, lip, "steel")
        quad(lip, inner, "steel")
        b.face((edge[-1][i], edge[-1][j], edge[1][j], edge[1][i]), "team")
        b.face((inner[1][i], inner[1][j], inner[-1][j], inner[-1][i]), "dark")
        for r in (hole, inner, edge):
            for s in (1, -1):
                b._seam(r[s][i], r[s][j])
    b._seam(inner[1][0], inner[-1][0])
    for a in (20, 140, 260):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        b.beam((-0.040, FAN[1], FAN[2]), (-0.040, FAN[1] + 0.135 * c + 1e-4, FAN[2] + 0.135 * s), 0.014, 0.014, "steel")


def tail_fan(b):
    with b.at(loc=FAN, rot=(0, 90, 0)):
        for k in range(7):
            a = math.tau * k / 7
            pts = []
            for rad, turn, rise in ((0.030, -0.35, -1), (FAN_R, -0.20, -0.6), (FAN_R, 0.20, 0.6), (0.030, 0.35, 1)):
                pts.append((rad * math.cos(a + turn), rad * math.sin(a + turn), 0.014 * rise))
            b.face([b.bm.verts.new((u, v, w + 0.0025)) for u, v, w in pts], "blade")
            b.face([b.bm.verts.new((u, v, w - 0.0025)) for u, v, w in pts[::-1]], "blade")
        b.lathe((0, 0, 0), [(0.0, -0.030, "hub"), (0.034, -0.026, "hub"), (0.034, 0.026, "hub"), (0.0, 0.034, "hub")], 8)


def rotor(b):
    """Four thin sickle blades with cuffs around a dome."""
    x0, y0, z0 = MAST
    with b.at(loc=MAST):
        b.lathe((0, 0, 0), [(0.030, -0.030, "hub"), (0.070, -0.018, "hub"), (0.074, 0.010, "hub"), (0.046, 0.034, "hub"), (0.0, 0.044, "hub")], 10)
    for k in range(4):
        with b.at(loc=MAST, rot=(0, 0, 45 + 90 * k)):
            b.beam((0.050, 0, 0), (0.215, 0, 0.004), 0.040, 0.026, "hub")
            rows = []
            # Station along the blade: distance, leading edge, trailing edge, height, half thickness.
            for r, lead, trail, z, h in ((0.190, 0.026, -0.030, 0.004, 0.007), (0.300, 0.044, -0.050, 0.004, 0.007), (0.780, 0.040, -0.054, 0.000, 0.006), (0.960, 0.026, -0.066, -0.003, 0.005), (1.080, -0.010, -0.090, -0.005, 0.005), (ROTOR_R, -0.074, -0.118, -0.008, 0.003)):
                rows.append([(r, trail, z), (r, lead * 0.6 + trail * 0.4, z - h), (r, lead, z), (r, lead * 0.6 + trail * 0.4, z + h)])
            b.loft(rows, "blade")


def chin(b):
    x, y, z = GUN
    b.lathe((x, y, z), [(0.0, -0.070, "gun"), (0.040, -0.062, "gun"), (0.058, -0.030, "gun"), (0.058, 0.030, "gun")], 8)
    for s in (-1, 1):
        b.tube([(0.026 * s, y - 0.02, z - 0.034), (0.026 * s, y + 0.240, z - 0.040)], 0.013, 6, "steel", cap=True)
        b.tube([(0.026 * s, y + 0.205, z - 0.040), (0.026 * s, y + 0.265, z - 0.040)], 0.019, 6, "gun", cap=True)
    b.box((0, y - 0.075, z - 0.018), (0.070, 0.090, 0.050), "gun", floor=True, taper=0.008)


def shape(b, variant):
    b.bone = "hull"
    fuselage(b)
    fin(b)
    for s, colour in ((-1, "red"), (1, "green")):
        with b.at(mirror=s < 0):
            bead(b, (0.410, 0.200, 0.275), 0.015, colour, (1, 0, 0.35))
            bead(b, (0.092, 1.205, 0.222), 0.022, "lamp", (0.45, 1, -0.05))
    bead(b, (0, -1.385, 0.420), 0.014, "white", (0, -1, 0.2))
    b.bone = "beacon"
    bead(b, (0, -0.250, 0.645), 0.016, "red")
    b.bone = "gun"
    chin(b)
    b.bone = "fan"
    tail_fan(b)
    b.bone = "rotor"
    rotor(b)


JOINTS = {"hull": (None, (0, 0, 0.45)), "rotor": ("hull", MAST), "fan": ("hull", FAN), "gun": ("hull", GUN), "beacon": ("hull", (0, -0.250, 0.640))}


def fly(t, turns):
    on = (2 * t) % 1 < 0.14
    return {"rotor": ((0, 0, 0), (0, 0, 360 * turns * t)), "fan": ((0, 0, 0), (-360 * turns * t, 0, 0)),
            "beacon": ((0, 0, 0), (0, 0, 0), (1, 1, 1) if on else (0.02, 0.02, 0.02))}


def idle(t):
    a = math.tau * t
    return {**fly(t, 5), "hull": ((0, 0, 0), (0.25 * math.sin(2 * a), 0.25 * math.sin(3 * a), 0)), "gun": ((0, 0, 0), (0, 0, 14 * math.sin(a)))}


def move(t):
    a = math.tau * t
    return {**fly(t, 5), "hull": ((0, 0, 0.012 * math.sin(a)), (-6 + 0.6 * math.sin(a + 1), 1.2 * math.sin(a), 0))}


def fire(t):
    """The gun shakes in quick bursts while the nose is pushed up a little."""
    kick = min(1, t * 6) * (1 - t)
    return {**fly(t, 2), "hull": ((0, -0.020 * kick, 0), (1.6 * kick, 0, 0)), "gun": ((0, -0.030 * kick * (0.5 + 0.5 * math.cos(t * 10 * math.tau)), 0), (0, 0, 0))}


CLIPS = {"idle": (2.0, idle), "move": (2.0, move), "fire": (0.7, fire)}


def paint(t, variant):
    from gdi_orca_fighter import frames, outline
    from nod_tick_tank import sign
    from paint_lib import armour, line, metal, mix, noise, rgb, step, team_paint

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side = np.abs(x), np.sign(x)

    def darken(sel, mask, amount=0.65, depth=0.003):
        t.col[sel] *= 1 - amount * mask[:, None]
        t.h[sel] -= depth * mask

    armour(t, t["hull"], rgb(62, 62, 69), 0.9, 0.4)
    armour(t, t["plate"], rgb(92, 92, 100), 0.9, 0.35)
    team_paint(t, t["team"], 0.84, 0.72)
    metal(t, t["steel"], rgb(130, 130, 138), 1.0, 0.42, 0.7)
    metal(t, t["dark"], rgb(30, 30, 34), 0.5, 0.6, 0.4)
    metal(t, t["tyre"], rgb(58, 58, 64), 1.0, 0.5, 0.5)
    metal(t, t["gun"], rgb(66, 66, 72), 1.0, 0.42, 0.65)
    metal(t, t["hub"], rgb(150, 150, 156), 0.8, 0.40, 0.7)
    metal(t, t["blade"], rgb(50, 50, 55), 0.5, 0.5, 0.35)
    # Glass: nearly black, lighter towards the top, soft streaks along it; frames on the edges.
    s = t["glass"]
    up = step(0.0, 0.17, z[s] - np.interp(y[s], (0.52, 0.80, 1.19), (0.440, 0.400, 0.300)))
    streak = step(0.42, 0.62, noise(p[s] @ np.array([[1, 0, 0], [0.35, 0, 0], [1.3, 0, 0]], np.float32), 2.4, 2, 81))
    t.col[s] = mix(rgb(11, 14, 18), rgb(66, 88, 96), 0.60 * up * (0.35 + 0.65 * streak))
    t.rough[s], t.metal[s] = 0.09, 0.0
    lines = [(SA, A), (A, B), (B, C), (E, D), (D, F), (SB, B), (SC, C), (SD, D), (SA, SB), (SB, SC), (SC, SD), (SD, SF), (SF, F), (C, E)]
    lines += [(q, (-q[0], q[1], q[2])) for q in (A, B, C, E, D, F)]
    frames(t, s, lines, 0.0105, (108, 108, 114))
    # Warheads in the pods: seven tubes in a dark plate.
    s = t["gun"] & (ax > 0.24)
    u, v = ax[s] - 0.330, z[s] - 0.248
    d = np.min([np.hypot(u - r * math.cos(a), v - r * math.sin(a)) for r, a in [(0, 0)] + [(0.037, math.radians(60 * i + 30)) for i in range(6)]], axis=0)
    t.col[s] = mix(t.col[s], rgb(14, 13, 14), step(0.0165, 0.0140, d))
    t.col[s] = mix(t.col[s], rgb(176, 170, 158), step(0.0095, 0.0070, d))
    s = t["plate"] & (ax > 0.24) & (np.hypot(ax - 0.330, z - 0.248) < 0.09)
    for v in (0.300, 0.010):
        darken(s, step(0.007, 0.003, np.abs(y[s] - v)), 0.7)
    t.col[s] = mix(t.col[s], rgb(206, 204, 196), 0.85 * step(0.018, 0.014, np.abs(y[s] - 0.340)))
    # Covers of the engines: the sign, a vent of four slots, one hatch.
    s = t["team"] & (ax > 0.15) & (np.abs(n[:, 0]) > 0.45)
    sign(t, s, side[s] * (y[s] - 0.262), z[s] - 0.490, 0.205)
    s = t["team"] & (ax > 0.15) & (n[:, 2] > -0.2)
    darken(s, line(y[s] + 0.030, 0.030, 0.013) * step(0.062, 0.056, np.abs(y[s] + 0.030)) * step(0.060, 0.052, np.abs(z[s] - 0.500)), 0.85, 0.006)
    darken(s, step(0.007, 0.003, np.abs(y[s] - 0.115)), 0.6)
    s = t["hull plate team"] & (y < -0.10) & (y > -0.55) & (ax < 0.24)
    t.col[s] = mix(t.col[s], rgb(24, 23, 24), 0.55 * step(-0.55, -0.30, y[s]) * step(0.08, 0.15, ax[s]))
    # Body: sleeve joints of the boom, door outline, ribs of the mast fairing.
    s = t["hull"] & (y < -0.30)
    for v in (-0.420, -0.640, -0.860):
        darken(s, step(0.007, 0.003, np.abs(y[s] - v)), 0.65)
    s = t["plate"] & (y > 0.42) & (np.abs(n[:, 0]) > 0.6) & (z < 0.43)
    darken(s, outline(y[s], z[s], 0.560, 0.325, 0.085, 0.055, 0.02, 0.006), 0.65)
    s = t["plate"] & (ax < 0.08) & (z > 0.60) & (y < 0.0)
    darken(s, line(y[s], 0.040, 0.014) * step(0.030, 0.026, ax[s]) * (y[s] > -0.30), 0.8, 0.005)
    # Fin: number of slots and a bright edge strip in front of the fan.
    s = t["team"] & (y < -0.86)
    d = np.hypot(y[s] - FAN[1], z[s] - FAN[2])
    darken(s, step(0.006, 0.003, np.abs(d - 0.172)) * (np.abs(n[s, 0]) > 0.6), 0.6)
    darken(s, step(0.006, 0.003, np.abs(z[s] - 0.200 - 0.25 * (y[s] + 1.3))) * (np.abs(n[s, 0]) > 0.6) * (y[s] < -1.20), 0.6)
    # Blades: worn leading edge, pale bands near the tips.
    s = t["blade"] & (z > 0.7)
    r = np.hypot(x[s] - MAST[0], y[s] - MAST[1])
    t.col[s] = mix(t.col[s], rgb(196, 194, 186), step(0.020, 0.016, np.abs(r - 1.045)))
    t.ao[t["blade hub"]] = np.maximum(t.ao[t["blade hub"]], 0.85)
    # Dust low down.
    s = t["tyre hull plate steel"] & (z < 0.34)
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.35 * step(0.30, 0.04, z[s] + 0.12 * (noise(p[s], 9, 4, 42) - 0.5)))
    signals(t, {"jet": ((120, 52, 24), (236, 112, 34))})
