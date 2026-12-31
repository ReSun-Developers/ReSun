"""Nod Harpy, attack helicopter, 2.85 m long without its rotor. Front is +Y.

Size, side view and team areas after the original voxel model (APACHE, 0.059 m per voxel): hanging beak, long dark canopy, covers in the
owner's colour over the engines and along the boom, a slanted fin around the tail fan, grey pods over the skids. In the stills of the cutscene
it is one black, unbroken line from the beak to the fin; the red beak comes from the sidebar icon. The voxel model has no main rotor;
here it has one with four broad sickle blades on a bone of their own."""
import math

from kit import prune

NAME = "nod_harpy"
FOLDER, ART = "aircraft/nod", "aircraft/harpy_art.tres"
SIZE = 768
AO_IN_COLOUR = 0.0
SHARP = 40
PARTS = ["hull", "plate", "team", "glass", "steel", "dark", "blade", "hub", "tyre", "gun", "jet", "red", "lamp", "mouth", "fan"]
BEVEL = 0.007

MAST, ROTOR_R = (0, 0.160, 0.790), 1.16
FAN, FAN_R = (0, -1.130, 0.400), 0.128
GUN = (0, 0.930, 0.165)
# Canopy on the right side: foot of the windscreen, sill, roof. Front seat, then the higher back seat.
A, B, C = (0.050, 1.215, 0.330), (0.080, 1.030, 0.462), (0.088, 0.815, 0.520)
E, D, F = (0.092, 0.815, 0.570), (0.104, 0.680, 0.650), (0.100, 0.520, 0.661)
SA, SB, SC, SD, SF = (0.082, 1.190, 0.308), (0.138, 1.010, 0.350), (0.176, 0.800, 0.400), (0.188, 0.660, 0.425), (0.196, 0.520, 0.440)


def half_ring(y, half):
    """Mirrored outline for a loft towards +Y; half: (x, z) on the right side from the bottom up."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y, z) for x, z in pts]


def round_y(y, cx, cz, hx, hz, n=12, power=2.6):
    """Rounded outline for a loft towards +Y."""
    out = []
    for i in range(n):
        a = math.tau * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        out.append((cx - hx * math.copysign(abs(c) ** (2 / power), c), y, cz + hz * math.copysign(abs(s) ** (2 / power), s)))
    return out


def bead(b, at, r, part, out=(0, 0, 1), segs=8):
    """Lamp in a dark rim."""
    from mathutils import Vector

    turn = Vector((0, 0, 1)).rotation_difference(Vector(out)).to_euler()
    with b.at(loc=at, rot=[math.degrees(a) for a in turn]):
        b.lathe((0, 0, 0), [(r * 1.35, -r, "dark"), (r * 1.25, r * 0.25, "dark"), (r, r * 0.25, part), (r * 0.7, r * 0.85, part), (0, r * 1.05, part)], segs)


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
            b.loft([round_y(y, x, z, hx, hz, 12, 3.0) for y, x, z, hx, hz in cover] + [round_y(0.446, 0.222, 0.472, 0.050, 0.070, 12, 3.0), round_y(0.350, 0.222, 0.472, 0.044, 0.062, 12, 3.0)],
                   ["team"] * 4 + ["steel", "dark"], top="dark")
            strip(b, [(-0.905, (0.062, 0.532), (0.058, 0.580)), (-0.600, (0.082, 0.522), (0.076, 0.582)), (-0.390, (0.102, 0.512), (0.094, 0.586)), (-0.340, (0.072, 0.511), (0.066, 0.584))], 0.013, "team")  # runs into the skin just behind the cover
            # Exhaust, turned outwards.
            with b.at(loc=(0.186, -0.302, 0.465), rot=(90, 0, 28)):
                b.lathe((0, 0, 0), [(0.050, -0.10, "steel"), (0.056, 0.050, "steel"), (0.046, 0.055, "steel"), (0.040, 0.036, "jet"), (0, 0.036, "jet")], 10)
            # Stub with a rocket pod, the long grey body over the skid.
            b.prism([(0.150, -0.020, 0.270), (0.330, 0.050, 0.262), (0.330, 0.330, 0.262), (0.150, 0.400, 0.270)], [(0.150, 0.000, 0.330), (0.330, 0.060, 0.300), (0.330, 0.320, 0.300), (0.150, 0.380, 0.330)], "plate", floor=True)
            with b.at(loc=(0.330, 0.190, 0.248), rot=(-90, 0, 0)):
                b.lathe((0, 0, 0), [(0.0, -0.250, "jet"), (0.034, -0.250, "dark"), (0.040, -0.275, "steel"), (0.052, -0.265, "plate"), (0.078, -0.150, "plate"), (0.082, 0.180, "plate"), (0.076, 0.235, "steel"), (0.062, 0.235, "mouth"), (0.0, 0.215, "mouth")], 12)
            # Tailplane, bent down at its end like a claw.
            b.loft([[(0.050, -0.560, 0.535), (0.050, -0.700, 0.552), (0.050, -0.800, 0.540), (0.050, -0.700, 0.520)], [(0.255, -0.655, 0.520), (0.255, -0.765, 0.532), (0.255, -0.845, 0.522), (0.255, -0.765, 0.510)],
                    [(0.318, -0.740, 0.440), (0.330, -0.800, 0.446), (0.318, -0.860, 0.440), (0.306, -0.800, 0.434)]], "plate")
            skid(b)
    # Fairing under the mast and a spine behind it.
    b.loft([half_ring(-0.420, [(0.018, 0.600), (0.024, 0.630), (0.012, 0.640)]), half_ring(-0.080, [(0.050, 0.620), (0.056, 0.690), (0.030, 0.712)]), half_ring(0.120, [(0.072, 0.640), (0.076, 0.712), (0.040, 0.738)]),
            half_ring(0.360, [(0.070, 0.640), (0.070, 0.698), (0.036, 0.718)]), half_ring(0.480, [(0.060, 0.630), (0.056, 0.660), (0.030, 0.672)])], "plate")
    b.lathe((MAST[0], MAST[1], 0), [(0.052, 0.700, "steel"), (0.044, 0.750, "steel"), (0.030, 0.756, "steel"), (0.030, 0.800, "steel")], 8)


def skid(b):
    x = 0.345
    b.tube([(x, 1.000, 0.115), (x, 0.965, 0.050), (x, 0.900, 0.024), (x, 0.300, 0.024), (x, -0.200, 0.024), (x, -0.255, 0.040)], [0.022, 0.028, 0.030, 0.030, 0.030, 0.020], 6, "tyre", cap=True)
    for y0, y1 in ((0.640, 0.600), (0.060, 0.090)):
        b.beam((0.120, y1, 0.200), (x, y0, 0.034), 0.074, 0.050, "steel")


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


def tail_fan(b):
    """Four broad blades: seven thin ones only flickered."""
    with b.at(loc=FAN, rot=(0, 90, 0)):
        for k in range(4):
            a = math.tau * k / 4
            pts = [(rad * math.cos(a + turn), rad * math.sin(a + turn), 0.016 * rise) for rad, turn, rise in ((0.030, -0.45, -1), (FAN_R, -0.36, -0.7), (FAN_R, 0.36, 0.7), (0.030, 0.45, 1))]
            b.face([b.bm.verts.new((u, v, w + 0.003)) for u, v, w in pts], "fan")
            b.face([b.bm.verts.new((u, v, w - 0.003)) for u, v, w in pts[::-1]], "fan")
        b.lathe((0, 0, 0), [(0.0, -0.038, "hub"), (0.044, -0.032, "hub"), (0.044, 0.032, "hub"), (0.0, 0.040, "hub")], 10)


def rotor(b):
    """Four broad sickle blades with cuffs around a dome."""
    with b.at(loc=MAST):
        b.lathe((0, 0, 0), [(0.036, -0.036, "hub"), (0.084, -0.022, "hub"), (0.088, 0.014, "hub"), (0.056, 0.042, "hub"), (0.0, 0.052, "hub")], 12)
    for k in range(4):
        with b.at(loc=MAST, rot=(0, 0, 45 + 90 * k)):
            b.beam((0.050, 0, 0), (0.235, 0, 0.004), 0.062, 0.036, "hub")
            rows = []
            # Station along the blade: distance, leading edge, trailing edge, height, half thickness.
            for r, lead, trail, z, h in ((0.200, 0.034, -0.040, 0.004, 0.011), (0.330, 0.058, -0.066, 0.005, 0.012), (0.780, 0.056, -0.072, 0.002, 0.011), (0.950, 0.044, -0.084, -0.002, 0.010), (1.080, 0.004, -0.106, -0.005, 0.008), (ROTOR_R, -0.066, -0.126, -0.008, 0.005)):
                rows.append([(r, trail, z), (r, lead * 0.6 + trail * 0.4, z - h), (r, lead, z), (r, lead * 0.6 + trail * 0.4, z + h)])
            b.loft(rows, "blade")


def chin(b):
    x, y, z = GUN
    b.lathe((x, y, z), [(0.0, -0.070, "gun"), (0.040, -0.062, "gun"), (0.058, -0.030, "gun"), (0.058, 0.030, "gun")], 8)
    b.tube([(0, y - 0.02, z - 0.036), (0, y + 0.200, z - 0.040)], 0.026, 8, "steel", cap=True)
    b.tube([(0, y + 0.190, z - 0.040), (0, y + 0.265, z - 0.040)], 0.036, 8, "gun", cap=True)
    b.box((0, y - 0.075, z - 0.018), (0.070, 0.090, 0.050), "gun", floor=True, taper=0.008)


def shape(b, variant):
    b.bone = "hull"
    fuselage(b)
    fin(b)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            bead(b, (0.086, 1.215, 0.236), 0.030, "lamp", (0.40, 1, 0.10))
    bead(b, (0, -1.378, 0.430), 0.024, "red", (0, -1, 0.35))
    b.bone = "beacon"
    bead(b, (0, -0.250, 0.650), 0.024, "red")
    b.bone = "gun"
    chin(b)
    b.bone = "fan"
    tail_fan(b)
    b.bone = "rotor"
    rotor(b)
    # The top of the hull stays under canopy and fairing: its rim shows beside them in narrow slits.
    prune(b, keep=("rotor", "fan", "gun"), spare=lambda bone, part, normal: part == "hull" and normal.z > 0.8, turns=24, ups=(3, 14, 32, 60))


JOINTS = {"hull": (None, (0, 0, 0.45)), "rotor": ("hull", MAST), "fan": ("hull", FAN), "gun": ("hull", GUN), "beacon": ("hull", (0, -0.250, 0.640))}


def fly(t, turns):
    on = (2 * t) % 1 < 0.12
    return {"rotor": ((0, 0, 0), (0, 0, 360 * turns * t)), "fan": ((0, 0, 0), (-360 * turns * t, 0, 0)),
            "beacon": ((0, 0, 0), (0, 0, 0), (1, 1, 1) if on else (0.02, 0.02, 0.02))}


def idle(t):
    a = math.tau * t
    return {**fly(t, 8), "hull": ((0, 0, 0), (0.25 * math.sin(2 * a), 0.25 * math.sin(3 * a), 0)), "gun": ((0, 0, 0), (0, 0, 14 * math.sin(a)))}


def move(t):
    a = math.tau * t
    return {**fly(t, 8), "hull": ((0, 0, 0.012 * math.sin(a)), (-6 + 0.6 * math.sin(a + 1), 1.2 * math.sin(a), 0))}


def fire(t):
    """The gun shakes in quick bursts while the nose is pushed up a little."""
    kick = min(1, t * 6) * (1 - t)
    return {**fly(t, 2), "hull": ((0, -0.020 * kick, 0), (1.6 * kick, 0, 0)), "gun": ((0, -0.030 * kick * (0.5 + 0.5 * math.cos(t * 10 * math.tau)), 0), (0, 0, 0))}


# The blades move 32 to 34 degrees from one frame of the clip to the next in all three clips: no divisor of 90, so they never seem to stand still.
CLIPS = {"idle": (3.0, idle), "move": (3.0, move), "fire": (0.7, fire)}


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import numpy as np
    from nod_tick_tank import enamel, sign, skin
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side = np.abs(x), np.sign(x)

    def joint(sel, d, width=0.011, by=20):
        """Seam between two plates."""
        w = step(width, 0.4 * width, np.abs(d))
        m.darken(t, sel, by * w)
        t.h[sel] -= 0.003 * w

    skin(t, t["hull"], "machinery", 8, 1, wear=0.5, rain=0.6, black=True)
    skin(t, t["plate"], "nod_main", 3, 2, wear=0.8, rain=0.9)
    skin(t, t["steel"], "steel_dark", 2, 3, wear=0.6)
    skin(t, t["dark gun"], "machinery", -6, 4, wear=0.5, black=True)
    skin(t, t["tyre"], "machinery", 8, 5, wear=0.9)
    skin(t, t["hub"], "machinery", 6, 6, wear=0.5, rain=0.0)
    skin(t, t["blade"], "machinery", -9, 7, wear=0.0, rain=0.0)
    skin(t, t["fan"], "steel_dark", -12, 8, wear=0.0, rain=0.0)

    # Hull: sleeves of the boom, a longer plate low on the flank, the outline of a door on the cheek.
    s = t["hull"] & (y < -0.30)
    for at in (-0.420, -0.700):
        joint(s, y[s] - at)
    s = t["hull"] & (y > -0.05) & (y < 0.53) & (np.abs(n[:, 0]) > 0.5)
    joint(s, y[s] - 0.225 - 0.25 * (z[s] - 0.35))
    m.darken(t, s, -5 * step(-0.004, 0.004, y[s] - 0.225 - 0.25 * (z[s] - 0.35)))
    s = t["plate"] & (y > 0.42) & (np.abs(n[:, 0]) > 0.6) & (z < 0.43)
    joint(s, y[s] - 0.780 + 0.3 * (z[s] - 0.32))
    # Ribs of the cooler behind the mast.
    s = t["plate"] & (ax < 0.08) & (z > 0.60) & (y < 0.0)
    nod.nod_black(t, s, 0.8 * step(0.013, 0.009, np.abs(((y[s] + 0.30) / 0.052) % 1 - 0.5) * 0.052) * step(0.034, 0.029, ax[s]) * (y[s] > -0.300) * (y[s] < -0.04))
    m.finish(t, t["hull plate steel dark tyre gun hub"], 0.35)
    t.metal[t["plate steel hub tyre"]] = 0.3
    # Rubbed pale along the back of the spine and on the upper edge of the cheeks, where the light of the renders lies.
    s = t["plate"] & (n[:, 2] > 0.6)
    m.darken(t, s, -7 * step(0.40, 0.62, noise(p[s] * np.array((1, 0.5, 1), np.float32), 6, 3, 88)))
    # Soot behind the exhausts.
    s = t["hull plate"] & (y < -0.24) & (y > -0.62)
    m.smudge(t, s, "gap", 0.6 * step(-0.60, -0.30, y[s]) * step(0.06, 0.12, ax[s]) * step(0.36, 0.60, noise(p[s] * np.array((1, 0.3, 1), np.float32), 10, 3, 89) + 0.12))

    # The owner's colour: beak, covers, rails, fin.
    s = t["team"]
    rail = (ax[s] > 0.045) & (y[s] < -0.33) & (y[s] > -0.92) & (z[s] > 0.49)
    enamel(t, s, 5, 2, chips=0.7 * np.where(rail, step(0.56, 0.62, noise(p[s] * np.array((0, 1, 0), np.float32), 5, 2, 90)), 1), cuts=0.3)  # on the rails in a few groups only
    s = t["team"] & (ax > 0.15) & (n[:, 2] > -0.3) & (y < 0.44) & (y > -0.34)
    joint(s, y[s] - 0.105, 0.010, 24)
    # Outlet of the engine: four long slits.
    s = t["team"] & (ax > 0.15) & (np.abs(n[:, 0]) > 0.35) & (y < 0.08)
    v = z[s] - 0.500
    w = step(0.0105, 0.0075, np.abs(((v + 0.070) / 0.035) % 1 - 0.5) * 0.035) * step(0.057, 0.053, np.abs(v)) * step(0.082, 0.077, np.abs(y[s] + 0.050 + 0.3 * v))
    nod.nod_black(t, s, w)
    t.h[s] -= 0.004 * w
    s = t["team"] & (ax > 0.15) & (np.abs(n[:, 0]) > 0.45) & (y > 0.105)
    sign(t, s, side[s] * (y[s] - 0.268), z[s] - 0.482, 0.200, worn=0.3, tone=190)
    # Fin: a groove round the fan, and the rudder.
    s = t["team"] & (y < -0.86) & (np.abs(n[:, 0]) > 0.6)
    joint(s, np.where(z[s] < 0.33, (z[s] - 0.215 - 0.25 * (y[s] + 1.3)) * 0.97, 9), 0.011, 24)

    # Canopy: black glass, a cold light on the roof panes, narrow dark frames.
    s = t["glass"]
    up = step(0.02, 0.17, z[s] - np.interp(y[s], (0.52, 0.80, 1.19), (0.440, 0.400, 0.300)))
    sweep = step(0.44, 0.60, noise(p[s] @ np.array([[1, 0, 0], [0.35, 0, 0], [1.3, 0, 0]], np.float32), 2.4, 2, 81))
    t.col[s] = mix(rgb(8, 10, 13), rgb(58, 74, 80), 0.75 * up * (0.25 + 0.75 * sweep))
    t.rough[s], t.metal[s], t.ao[s] = 0.24, 0.0, np.maximum(t.ao[s], 0.8)
    edges = [(SA, A), (A, B), (B, C), (E, D), (D, F), (SB, B), (SD, D), (SA, SB), (SB, SC), (SC, SD), (SD, SF), (SF, F), (C, E)]
    edges += [(q, (-q[0], q[1], q[2])) for q in (A, B, C, E, D, F)]
    q, near = np.stack([ax[s], y[s], z[s]], 1), np.full(int(s.sum()), 9.0)
    for a, c in edges:
        a, c = np.array(a), np.array(c)
        k = np.clip((q - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
        near = np.minimum(near, np.linalg.norm(q - a - k[:, None] * (c - a), axis=1))
    frame = step(0.0125, 0.0095, near)
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["nod_main"], (len(near), 3)), -7), frame)
    t.rough[s], t.h[s] = mix(t.rough[s], np.float32(0.55), frame), 0.001 * frame

    # Pods: four tubes in a dark plate, one joint.
    s = t["mouth"]
    skin(t, s, "steel_dark", -10, 9, wear=0.0)
    u, v = ax[s] - 0.330, z[s] - 0.248
    d = np.min([np.hypot(u - 0.028 * a, v - 0.028 * c) for a in (-1, 1) for c in (-1, 1)], axis=0)
    nod.nod_black(t, s, step(0.0215, 0.0180, d))
    s = t["plate"] & (np.hypot(ax - 0.330, z - 0.248) < 0.09) & (ax > 0.24)
    joint(s, y[s] - 0.310, 0.012, 26)
    joint(s, y[s] - 0.030, 0.012, 26)

    # Blades: dull black, the tips a shade lighter. No bright bands: they turn into dotted rings.
    s = t["blade"]
    far = np.hypot(x[s] - MAST[0], y[s] - MAST[1])
    m.darken(t, s, -10 * step(0.985, 1.000, far))
    t.rough[s], t.metal[s] = 0.62, 0.0
    t.ao[t["blade hub fan"]] = np.maximum(t.ao[t["blade hub fan"]], 0.85)

    # Dust from below, and the lamps.
    s = t["tyre hull plate steel"] & (z < 0.34)
    dust = step(0.24, 0.03, z[s] + 0.12 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(92, 76, 54), 0.40 * dust)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), 0.5 * dust)
    for name, colour, glow in (("lamp", (255, 252, 236), (255, 246, 214)), ("red", (200, 28, 18), (235, 30, 18)), ("jet", (90, 38, 18), (138, 50, 14))):
        s = t[name]
        t.col[s], t.glow[s], t.rough[s], t.metal[s], t.team[s] = rgb(*colour), rgb(*glow), 0.3, 0.0, 0.0
