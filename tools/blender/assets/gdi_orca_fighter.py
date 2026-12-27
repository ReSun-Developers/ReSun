"""Orca fighter, 2.5 m long. Front is +Y.

Follows Westwood's renders part by part (press kit: orcaftr1, orcatp, samatck1): deep nose with a large flat-paned canopy and a
shark's mouth, blocky shoulders with double intakes, swept pods with four red warheads around a chequered star, drop-shaped outer
nacelles with a landing light, two fans behind the shoulders, a deep boom, a flat fan in the tail and kinked fins. Size and team
areas after the original voxel model (ORCA, 0.059 m per voxel). The other GDI aircraft import fans and small parts from here."""
import math

NAME = "gdi_orca_fighter"
FOLDER = "aircraft/gdi"
ART = "aircraft/orca_art.tres"
SIZE = 1024
GRADE = (0, 0.85, 1.06)  # see paint_lib.grade
PARTS = ["hull", "nose", "light", "olive", "fin", "glass", "steel", "dark", "lip", "duct", "blade", "hub", "pit", "war", "jet",
         "lamp", "red", "green", "white", "gun"]
BEVEL = 0.009
FANS = {"l": (-0.395, -0.435, 0.610), "r": (0.395, -0.435, 0.610)}
FAN_R, TAIL_FAN, TAIL_R = 0.232, (0, -1.150, 0.665), 0.128
# Corners of the canopy on the right side: nose, foot and head of the post, lower and upper end of the back edge, roof.
CANOPY = [(0.085, 1.050, 0.405), (0.218, 0.600, 0.505), (0.105, 0.490, 0.800), (0.247, 0.210, 0.565), (0.238, 0.110, 0.700), (0.115, 0.090, 0.848)]
WAR = [(x, z) for x in (0.345, 0.495) for z in (0.295, 0.435)]


# --- shared by the four aircraft

def ring(y, half):
    """Mirrored outline for a loft towards +Y; half: (x, z) on the right side from the bottom up."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y, z) for x, z in pts]


def block(b, rows, part, cut=0.03, **kw):
    """Loft towards +Y through rectangles with cut corners: (y, x middle, z middle, half width, half height[, cut])."""
    from asset_lib import rect_y

    b.loft([rect_y(cx, y, cz, hx, hz, (c or [cut])[0]) for y, cx, cz, hx, hz, *c in rows], part, **kw)


def duct(b, r, low, high, segs=16, floor=0.35, shell="hull", flare=0.94):
    """Housing of a fan around the origin: outer wall, lip, dark throat and a dark bottom under the blades."""
    h = high - low
    b.lathe((0, 0, 0), [(0, low, "dark"), (r * flare * 0.93, low, "dark"), (r * flare, low + 0.10 * h, shell), (r, high - 0.16 * h, "lip"),
                        (r * 0.965, high, "lip"), (r * 0.87, high - 0.06 * h, "duct"), (r * 0.80, low + floor * h, "duct"),
                        (0, low + floor * h, "duct")], segs)


def blades(b, r, z, count, pitch=0.30, hub=0.24, height=0.06):
    """Turning part around the origin: twisted blades and a cone in the middle."""
    r *= 0.835
    for k in range(count):
        a, w = math.tau * k / count, math.pi / count * 0.62
        pts = []
        for rad, turn, rise in ((hub * r * 0.9, -w * 1.5, -1), (r, -w, -0.55), (r, w, 0.55), (hub * r * 0.9, w * 1.5, 1)):
            pts.append((rad * math.cos(a + turn), rad * math.sin(a + turn), z + rise * pitch * r * 0.22))
        b.face([b.bm.verts.new(p) for p in pts], "blade")
    b.lathe((0, 0, z), [(hub * r, -height * 0.5, "hub"), (hub * r, height * 0.35, "hub"), (hub * r * 0.62, height, "hub"), (0, height * 1.1, "hub")], 8)


def bulb(b, at, r, part, out=(0, 0, 1), base="dark"):
    """Small lamp on a socket; out: direction it stands out to."""
    from mathutils import Vector

    turn = Vector((0, 0, 1)).rotation_difference(Vector(out)).to_euler()
    with b.at(loc=at, rot=[math.degrees(a) for a in turn]):
        b.lathe((0, 0, 0), [(r * 1.35, -r, base), (r * 1.25, r * 0.25, base), (r, r * 0.25, part), (r * 0.8, r * 0.9, part), (0, r * 1.15, part)], 6)


def leg(b, x, y, top, foot=(0.050, 0.110), width=0.035, lean=0.0):
    """Landing gear: a strut and a pad on the ground."""
    from asset_lib import rect

    fx, fy = foot
    b.loft([rect(x, y + lean, 0, fx * 0.9, fy * 0.9, fx * 0.4), rect(x, y + lean, 0.022, fx, fy, fx * 0.4), rect(x, y + lean, 0.040, fx * 0.7, fy * 0.7, fx * 0.3)], "dark")
    b.beam((x, y + lean, 0.030), (x, y + 0.001, top), width, width * 1.3, "steel")
    b.lathe((x, y + lean, 0.035), [(width * 0.95, 0, "dark"), (width * 0.95, 0.045, "dark"), (0, 0.045, "dark")], 6)


def base_paint(t, glass=(12, 17, 24), sky=(84, 104, 122), nicks=1.0):
    """The materials all aircraft share."""
    from gdi_harvester import clean
    from gdi_titan import metals
    from paint_lib import metal, mix, noise, rgb, step, team_paint

    has = lambda names: t[" ".join(n for n in names.split() if n in t.ids)]
    s = has("hull nose")
    clean(t, s, rgb(212, 148, 58))
    # As the walkers' paint: soft paler and darker areas, a few grey nicks.
    q = t.p[s]
    c = mix(t.col[s], rgb(224, 180, 104), 0.32 * step(0.45, 0.70, noise(q, 6.0, 3, 61)))
    c = mix(c, rgb(146, 112, 58), 0.16 * step(0.50, 0.75, noise(q, 5.0, 3, 62)))
    nick = nicks * step(0.845, 0.86, noise(q, 40, 2, 64))
    t.col[s] = mix(c, rgb(122, 112, 98), 0.7 * nick)
    t.h[s] -= 0.0015 * nick
    metals(t)
    team_paint(t, has("team"), 0.88, 0.80)
    metal(t, t["lip"], rgb(74, 72, 68), 1.2, 0.5, 0.5)
    metal(t, t["duct"], rgb(30, 31, 34), 0.3, 0.75, 0.3)
    metal(t, t["blade"], rgb(168, 170, 174), 0.6, 0.36, 0.6)
    metal(t, t["hub"], rgb(188, 186, 180), 0.8, 0.35, 0.6)
    s = t["glass"]
    up = t.p[s] @ (0.0, -0.25, 1.0)
    up = (up - up.min()) / max(np_ptp(up), 1e-6)
    streak = step(0.42, 0.62, noise(t.p[s] @ [[1, 0, 0], [0.4, 0, 0], [1.2, 0, 0]], 2.2, 2, 81))
    t.col[s] = mix(rgb(*glass), rgb(*sky), 0.55 * step(0.25, 1.0, up) * (0.45 + 0.55 * streak))
    t.rough[s], t.metal[s] = 0.10, 0.0
    for name, colour, light in (("red", (210, 30, 20), (255, 40, 24)), ("green", (30, 190, 70), (40, 255, 90)), ("white", (250, 250, 250), (255, 255, 255))):
        if name in t.ids:
            s = t[name]
            t.col[s], t.glow[s], t.rough[s] = rgb(*colour), rgb(*light), 0.2
    if "jet" in t.ids:
        s = t["jet"]
        t.col[s], t.glow[s], t.rough[s] = rgb(60, 34, 22), rgb(236, 112, 34) * 0.75, 0.6


def np_ptp(v):
    return v.max() - v.min()


def seg(p, a, b):
    """Distance of the points from the line a-b."""
    import numpy as np

    a, b = np.array(a, np.float32), np.array(b, np.float32)
    u = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - u[:, None] * (b - a), axis=1)


def frames(t, sel, lines, width, colour=(120, 120, 116)):
    """Window frames along 3D lines, on both sides."""
    import numpy as np
    from paint_lib import mix, rgb, step

    q = t.p[sel] * (1, 1, 1)
    q[:, 0] = np.abs(q[:, 0])
    d = np.min([seg(q, a, b) for a, b in lines], axis=0)
    m = step(width, width * 0.75, d)
    t.col[sel] = mix(t.col[sel], rgb(*colour), m)
    t.rough[sel], t.metal[sel] = mix(t.rough[sel], 0.5, m), 0.5 * m


def outline(u, v, cu, cv, hu, hv, r=0.02, width=0.006):
    """Closed outline with round corners, the seam of a hatch."""
    import numpy as np
    from paint_lib import step

    d = np.hypot(np.maximum(np.abs(u - cu) - hu + r, 0), np.maximum(np.abs(v - cv) - hv + r, 0)) - r
    return step(width, width * 0.4, np.abs(d))


def ease(a, b, t):
    """paint_lib.step for poses, which run inside Blender."""
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def spin(t, turns):
    return ((0, 0, 0), (0, 0, 360 * turns * t))


def sect(y, cx, cz, hx, hz, cut=0.03, seg=1, sweep=0.0, rake=0.0):
    """Round-cornered outline for a loft towards +Y. sweep and rake lean it back towards the outside and the top."""
    pts = []
    for k, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        for i in range(seg + 1):
            a = math.pi * (1 + 0.5 * (k + i / seg))
            u, v = sx * (hx - cut) + cut * math.cos(a), sz * (hz - cut) + cut * math.sin(a)
            pts.append((cx - u, y + sweep * u - rake * v, cz + v))
    return pts


def hull(b, rows, part, seg=1, **kw):
    """Loft through sect() outlines: (y, x, z, half width, half height, corner[, sweep, rake])."""
    b.loft([sect(*r[:6], seg, *r[6:]) for r in rows], part, **kw)


def canopy(b, corners):
    """Flat panes over the nose; corners as in CANOPY."""
    a, s1, h, s2, s3, c = corners
    m = lambda p: (-p[0], p[1], p[2])
    f = lambda *pts: b.face([b.bm.verts.new(p) for p in pts[::-1]], "glass")
    f(a, h, m(h), m(a))
    f(h, c, m(c), m(h))
    f(a, s1, h)
    f(m(a), m(h), m(s1))
    f(s1, s2, s3, c, h)
    f(m(s1), m(h), m(c), m(s3), m(s2))


def canopy_lines(corners):
    a, s1, h, s2, s3, c = corners
    m = lambda p: (-p[0], p[1], p[2])
    return [(a, h), (h, c), (a, s1), (s1, s2), (s2, s3), (s3, c), (s1, h), (a, m(a)), (h, m(h)), (c, m(c))]


def low(y, w, sill, bottom):
    """Outline of the nose under the canopy."""
    d = sill - bottom
    return ring(y, [(w * 0.48, bottom), (w * 0.86, bottom + 0.20 * d), (w * 1.02, bottom + 0.60 * d), (w, sill)])


def trunk(y, w, bottom, top):
    d = top - bottom
    return ring(y, [(w * 0.42, bottom), (w * 0.84, bottom + 0.20 * d), (w, bottom + 0.48 * d), (w * 0.93, bottom + 0.74 * d), (w * 0.62, bottom + 0.94 * d), (w * 0.24, top)])


def unseen(b, keep=()):
    """Removes the faces that cannot be seen from anywhere, above or below; keep: parts or bones to leave alone."""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    b.bm.normal_update()
    tree = BVHTree.FromBMesh(b.bm)
    names = {i: n for n, i in b.ids.items()}
    ways = [Vector((0, 0, 1)), Vector((0, 0, -1))]
    for up in (-50, -18, 8, 32, 60):
        for i in range(16):
            a, e = math.tau * (i + 0.5) / 16, math.radians(up)
            ways.append(Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))))
    spots = {}
    for tri in b.bm.calc_loop_triangles():
        p, q, r = (loop.vert.co for loop in tri)
        spots.setdefault(tri[0].face, []).extend(
            p * ((i + 0.2) / 4.4) + q * ((j + 0.2) / 4.4) + r * (1 - (i + j + 0.4) / 4.4) for i in range(5) for j in range(5 - i))
    gone = [f for f, points in spots.items() if names[f[b.part]] not in keep and b.bones[f[b._bone]] not in keep and not any(
        w.dot(f.normal) > 0.03 and tree.ray_cast(p + f.normal * 0.002, w)[0] is None for p in points for w in ways)]
    bmesh.ops.delete(b.bm, geom=gone, context="FACES")


def housing(b, r, low, high, segs, floor, shell, flare=0.95):
    """Fan housing with a thick lip; fewer faces than duct()."""
    h = high - low
    b.lathe((0, 0, 0), [(0, low, "dark"), (r * flare, low, shell), (r, high - 0.18 * h, "lip"), (r * 0.97, high, "lip"), (r * 0.86, high - 0.03 * h, "duct"),
                        (r * 0.80, low + floor * h, "duct"), (0, low + floor * h, "duct")], segs)


def strut(b, x, y, top, foot=(0.060, 0.130), width=0.046, lean=0.0):
    """Landing gear with a thick strut and a boat-shaped pad."""
    from asset_lib import rect

    fx, fy = foot
    b.loft([rect(x, y + lean, 0, fx, fy, fx * 0.5), rect(x, y + lean, 0.045, fx * 0.62, fy * 0.62, fx * 0.3)], "dark", floor=False)
    b.beam((x, y + lean, 0.030), (x, y + 0.001, top), width, width * 1.4, "steel")


def skin(t, sel, colour, wear=1.0, seed=0, flakes=0.690):
    """Dirty olive mustard of the Orcas in the renders: soft tones, runs of dirt along the flight, grime in the corners, pale
    edges and flaked patches with a bright rim (flakes: 0.66 many, 0.70 few)."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    p, n = t.p[sel], t.n[sel]
    big, fine = noise(p, 3.0, 4, 121 + seed), noise(p, 42, 3, 122)
    c = mix(colour * 0.82, colour * 1.13, step(0.25, 0.75, big))
    c = mix(c, colour * np.array((0.80, 0.84, 0.78), np.float32), 0.62 * step(0.48, 0.60, noise(p, 4.5, 3, 123 + seed)))
    c = mix(c, colour * np.array((0.55, 0.50, 0.44), np.float32), 0.45 * step(0.52, 0.72, noise(p, (19, 2.6, 19), 4, 124)))
    c = c * (0.86 + 0.16 * np.clip(n[:, 2], -0.8, 1))[:, None]
    c = mix(c, colour * np.array((0.32, 0.28, 0.24), np.float32), 0.72 * step(0.68, 0.18, t.ao[sel]))
    edge = t.edge[sel]
    c = mix(c, np.minimum(colour * 1.55, 1), 0.55 * wear * edge * step(0.32, 0.60, fine))
    q = noise(p, 7.0, 4, 125 + seed) + 0.10 * wear * (edge - 0.5)
    chip, rim = step(flakes, flakes + 0.010, q), step(flakes - 0.016, flakes - 0.006, q)
    c = mix(c, np.minimum(colour * 1.45, 1), 0.7 * (rim - chip))
    c = mix(c, rgb(104, 98, 82) * (0.75 + 0.5 * fine[:, None]), 0.9 * chip)
    t.col[sel] = c * (0.93 + 0.14 * fine[:, None])
    t.rough[sel] = 0.60 + 0.22 * (big - 0.5) - 0.08 * chip
    t.metal[sel] = 0.5 * chip
    t.h[sel] += 0.0006 * fine - 0.0022 * chip


def colours_of(t, sel, shade=0.72):
    """Owner's colour on some plates, as worn as the paint around it."""
    from paint_lib import mix, noise, step, team_paint

    team_paint(t, sel, shade, 0.76)
    p = t.p[sel]
    t.col[sel] = mix(t.col[sel], t.col[sel] * 0.55, 0.5 * step(0.52, 0.74, noise(p, (19, 2.6, 19), 4, 124)))


# --- the fighter

def fuselage(b):
    b.loft([trunk(-1.095, 0.060, 0.622, 0.706), trunk(-0.900, 0.108, 0.505, 0.742), trunk(-0.550, 0.156, 0.385, 0.782), trunk(-0.250, 0.190, 0.265, 0.815),
            trunk(0.000, 0.236, 0.165, 0.850), trunk(0.130, 0.240, 0.140, 0.842), trunk(0.205, 0.215, 0.135, 0.790)], "hull", top="dark")
    b.loft([low(0.180, 0.250, 0.569, 0.135), low(0.600, 0.222, 0.505, 0.150), low(0.800, 0.163, 0.461, 0.190), low(0.930, 0.125, 0.432, 0.262),
            low(1.050, 0.089, 0.405, 0.318), low(1.105, 0.074, 0.392, 0.338)], ["nose"] * 4 + ["light"], floor=False)
    canopy(b, CANOPY)
    # Collar behind the canopy, roof intake with ribs, a double scoop on either side.
    b.loft([trunk(-0.035, 0.232, 0.40, 0.842), trunk(-0.005, 0.254, 0.40, 0.868), trunk(0.085, 0.256, 0.40, 0.866), trunk(0.110, 0.230, 0.40, 0.842)], "light", floor=False, cap=False)
    hull(b, [(-0.260, 0, 0.810, 0.060, 0.025, 0.018), (-0.080, 0, 0.862, 0.092, 0.042, 0.025), (0.135, 0, 0.880, 0.096, 0.040, 0.020), (0.140, 0, 0.880, 0.078, 0.026, 0.010),
             (0.050, 0, 0.880, 0.078, 0.026, 0.010)], ["hull", "hull", "lip", "duct"], top="duct")
    for x in (-0.026, 0.026):
        b.box((x, 0.115, 0.880), (0.010, 0.050, 0.054), "lip")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            with b.at(loc=(0.182, 0.130, 0.782), rot=(0, 52, 0)):
                hull(b, [(-0.220, 0, -0.022, 0.050, 0.020, 0.014), (-0.060, 0, 0, 0.074, 0.036, 0.022), (0, 0, 0, 0.074, 0.036, 0.022), (0, 0, 0, 0.058, 0.022, 0.012), (-0.040, 0, 0, 0.058, 0.022, 0.012)],
                     ["light", "olive", "olive", "duct"], top="duct")
                b.box((0, -0.018, 0), (0.016, 0.040, 0.050), "olive")
    # Eye of the sensors under the overhanging lip, twin guns.
    b.lathe((0, 0.900, 0.262), [(0, -0.080, "gun"), (0.055, -0.058, "gun"), (0.082, 0.010, "gun")], 10)
    for x in (-0.036, 0.036):
        b.tube([(x, 0.90, 0.205), (x, 1.090, 0.205)], 0.016, 5, "gun", cap=True)


def side(b):
    """Right side: shoulder with two intakes, missile pod, outer nacelle, arm of the fan."""
    s, r = 0.30, 0.30
    hull(b, [(-0.225, 0.405, 0.585, 0.110, 0.055, 0.045), (-0.165, 0.412, 0.598, 0.168, 0.100, 0.065), (0.020, 0.425, 0.618, 0.200, 0.122, 0.075), (0.200, 0.428, 0.606, 0.200, 0.112, 0.060, s, r)],
         "hull", 2)
    hull(b, [(0.190, 0.428, 0.604, 0.208, 0.114, 0.050, s, r), (0.290, 0.430, 0.590, 0.200, 0.092, 0.045, s, r), (0.298, 0.430, 0.590, 0.190, 0.082, 0.040, s, r),
             (0.298, 0.430, 0.590, 0.166, 0.052, 0.030, s, r), (0.180, 0.430, 0.592, 0.160, 0.050, 0.030, s, r)], ["olive", "olive", "olive", "duct"], 2, floor=False, top="duct")
    hull(b, [(0.200, 0.430, 0.590, 0.018, 0.060, 0.006, s, r), (0.300, 0.430, 0.590, 0.013, 0.060, 0.006, s, r)], "olive")
    # Pod: warheads lie deep in a thick frame.
    hull(b, [(-0.200, 0.400, 0.360, 0.110, 0.085, 0.05), (-0.130, 0.412, 0.360, 0.172, 0.140, 0.07), (0.230, 0.420, 0.365, 0.182, 0.152, 0.07, s, 0.1)], "hull", 2)
    hull(b, [(0.220, 0.420, 0.365, 0.190, 0.160, 0.070, s, 0.1), (0.345, 0.420, 0.365, 0.188, 0.158, 0.070, s, 0.1), (0.358, 0.420, 0.365, 0.176, 0.146, 0.060, s, 0.1),
             (0.358, 0.420, 0.365, 0.152, 0.122, 0.045, s, 0.1), (0.255, 0.420, 0.365, 0.150, 0.120, 0.045, s, 0.1)], ["olive", "olive", "olive", "duct"], 2, floor=False, top="pit")
    # Upper lobe running into the drop-shaped nacelle with its landing light.
    hull(b, [(-0.290, 0.535, 0.430, 0.060, 0.060, 0.045), (-0.220, 0.555, 0.430, 0.108, 0.108, 0.070), (0.030, 0.572, 0.432, 0.116, 0.112, 0.070), (0.205, 0.572, 0.415, 0.085, 0.085, 0.055)], "light", 2)
    hull(b, [(-0.300, 0.600, 0.290, 0.050, 0.055, 0.04), (-0.295, 0.600, 0.290, 0.070, 0.078, 0.05), (-0.225, 0.620, 0.295, 0.112, 0.120, 0.08), (-0.040, 0.640, 0.302, 0.122, 0.136, 0.09),
             (0.110, 0.650, 0.300, 0.106, 0.118, 0.08), (0.260, 0.678, 0.290, 0.058, 0.064, 0.050), (0.300, 0.684, 0.288, 0.047, 0.049, 0.042)],
         ["steel", "hull", "hull", "hull", "hull", "olive"], 2, top="lamp")
    b.face([b.bm.verts.new((x, -0.303, z)) for x, z in ((0.580, 0.250), (0.660, 0.250), (0.660, 0.330), (0.580, 0.330))], "jet")
    # Arm and the tab on the housing of the fan.
    hull(b, [(-0.560, 0.142, 0.590, 0.050, 0.045, 0.02), (-0.300, 0.148, 0.590, 0.050, 0.060, 0.02)], "dark")
    b.slab([(-0.700, 0.500), (-0.560, 0.500), (-0.560, 0.630), (-0.640, 0.630)], "x", 0.470, 0.500, "olive")
    strut(b, 0.430, -0.020, 0.25, foot=(0.060, 0.130), width=0.046)


def tail(b):
    with b.at(loc=TAIL_FAN):
        housing(b, TAIL_R, -0.050, 0.042, 12, 0.35, "olive")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            def wing(rows, part):
                """Lens-shaped sections: (x, z, back, front, half thickness, lean of the thickness)."""
                b.loft([[(x - n * w, (y0 + y1) / 2 + 0.02, z - m * w), (x, y0, z), (x + n * w, (y0 + y1) / 2 + 0.02, z + m * w), (x, y1, z)] for x, z, y0, y1, w, n, m in rows], part)

            b.loft([[(x, y0, z), (x, (y0 + y1) / 2, z - h), (x, y1, z), (x, (y0 + y1) / 2, z + h)] for x, y0, y1, z, h in ((0.105, -1.213, -1.087, 0.665, 0.032), (0.165, -1.290, -1.075, 0.665, 0.032), (0.250, -1.315, -1.130, 0.665, 0.030), (0.500, -1.400, -1.235, 0.665, 0.024))], "hull")
            wing([(0.485, 0.650, -1.410, -1.215, 0.028, 0.9, -0.4), (0.560, 0.840, -1.415, -1.265, 0.024, 0.9, -0.4), (0.632, 1.020, -1.425, -1.315, 0.016, 0.9, -0.4)], "fin")
            wing([(0.485, 0.680, -1.410, -1.215, 0.026, -0.95, -0.25), (0.550, 0.420, -1.425, -1.300, 0.015, -0.95, -0.25)], "fin")


def shape(b, variant):
    b.bone = "hull"
    fuselage(b)
    tail(b)
    strut(b, 0, 0.560, 0.20, foot=(0.052, 0.115), width=0.044, lean=0.03)
    for s, colour in ((-1, "red"), (1, "green")):
        with b.at(mirror=s < 0):
            side(b)
            bulb(b, (0.757, -0.030, 0.345), 0.017, colour, (1, 0, 0.35))
            for i, (x, z) in enumerate(WAR):
                b.bone = "shot" if i in (1, 2) else "hull"
                with b.at(loc=(x, 0.245 - 0.30 * (x - 0.420), z), rot=(-90, 0, 0)):
                    b.lathe((0, 0, 0), [(0.055, 0, "war"), (0.044, 0.058, "war"), (0, 0.090, "war")], 9)
            b.bone = "hull"
    bulb(b, (0, -1.283, 0.665), 0.016, "white", (0, -1, 0))
    b.bone = "beacon"
    bulb(b, (0, -0.330, 0.812), 0.019, "red")
    for name, at in FANS.items():
        b.bone = f"pod_{name}"
        with b.at(loc=at):
            housing(b, FAN_R, -0.105, 0.075, 16, 0.35, "olive")
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            blades(b, FAN_R, 0.012, 9, height=0.055)
    b.bone = "fan_t"
    with b.at(loc=TAIL_FAN):
        blades(b, TAIL_R, 0.008, 7, height=0.032)
    unseen(b, ("pit", "war", "shot", "fan_l", "fan_r", "fan_t"))


JOINTS = {"hull": (None, (0, 0, 0.45)), "shot": ("hull", (0, 0.250, 0.365)), "beacon": ("hull", (0, -0.330, 0.800)), "fan_t": ("hull", TAIL_FAN),
          **{f"pod_{n}": ("hull", at) for n, at in FANS.items()}, **{f"fan_{n}": (f"pod_{n}", at) for n, at in FANS.items()}}


def fly(t, turns, tilt):
    """Fans (the right one turns the other way), pods tilted forwards by tilt degrees, and two flashes of the beacon."""
    pose = {"fan_l": spin(t, turns), "fan_r": spin(t, -turns), "fan_t": spin(t, turns + 1)}
    pose["pod_l"] = pose["pod_r"] = ((0, 0, 0), (-tilt, 0, 0))
    on = (2 * t) % 1 < 0.14
    pose["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if on else (0.02, 0.02, 0.02))
    return pose


def idle(t):
    return fly(t, 4, 0)


def move(t):
    a = math.tau * t
    return {**fly(t, 6, 14), "hull": ((0, 0, 0.012 * math.sin(a)), (-4 + 0.5 * math.sin(a + 1), 1.0 * math.sin(a), 0))}


def fire(t):
    """One missile leaves each pod, the aircraft nods back, then the next one slides into place."""
    kick = ease(0.0, 0.10, t) * ease(0.55, 0.10, t)
    pose = {**fly(t, 1, 0), "hull": ((0, -0.035 * kick, 0.006 * kick), (2.2 * kick, 0, 0))}
    if t < 0.14:
        pose["shot"] = ((0, 2.2 * t, 0), (0, 0, 0))
    elif t < 0.5:
        pose["shot"] = ((0, -0.12, 0), (0, 0, 0), (0.02, 0.02, 0.02))
    else:
        pose["shot"] = ((0, -0.10 * ease(0.9, 0.5, t), 0), (0, 0, 0))
    return pose


CLIPS = {"idle": (4.0, idle), "move": (2.0, move), "fire": (0.8, fire)}


def paint(t, variant):
    from gdi_titan import darken, print_on, warning
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, text_mask

    import numpy as np

    base_paint(t, glass=(8, 9, 11), sky=(40, 45, 48))
    p, n = t.p, t.n
    x, y, z = p.T
    ax, flip = np.abs(x), np.sign(x)
    skin(t, t["hull"], rgb(146, 118, 58), flakes=0.655)
    skin(t, t["nose"], rgb(154, 125, 64), 1.0, 3, 0.675)
    skin(t, t["light"], rgb(164, 135, 72), 1.0, 5, 0.655)
    skin(t, t["olive"], rgb(104, 97, 66), 1.0, 7)
    skin(t, t["lip"], rgb(84, 80, 62), 1.0, 9)
    metal(t, t["blade"], rgb(118, 114, 100), 0.6, 0.42, 0.5)
    frames(t, t["glass"], canopy_lines(CANOPY), 0.013, (132, 132, 122))
    # The owner's colour: fins and a plate on either shoulder.
    colours_of(t, t["fin"])
    s = t["hull"] & (n[:, 2] > 0.45) & (np.abs(ax - 0.424) < 0.135) & (np.abs(y - 0.010) < 0.140) & (z > 0.66)
    colours_of(t, s)
    s = t["hull"] & (n[:, 2] > 0.3) & (ax > 0.25) & (ax < 0.60) & (z > 0.62)
    darken(t, s, outline(ax[s], y[s], 0.424, 0.010, 0.138, 0.143, 0.02, 0.010), 0.75)
    # Shark's mouth: k runs from the corner at the back to the front.
    s = t["nose"] & (np.abs(n[:, 0]) > 0.12)
    u, v = y[s], z[s]
    k = np.clip((u - 0.455) / 0.500, 0, 1)
    bow = np.maximum(np.sin(np.pi * k ** 0.85), 0)
    top = 0.352 + 0.018 * bow - 0.050 * k
    low_ = top - 0.150 * bow ** 0.8
    inside = (u > 0.455) & (u < 0.955)
    d = np.maximum(v - top, low_ - v)
    black, gum = step(0.009, 0.005, d) * inside, step(0.0, -0.003, d) * inside
    middle = top - 0.42 * (top - low_)
    t.col[s] = mix(t.col[s], rgb(16, 13, 12), black)
    t.col[s] = mix(t.col[s], rgb(168, 22, 20), gum * step(0.006, -0.002, v - middle))
    saw = np.abs((u / 0.052) % 1 - 0.5) * 2
    tooth = np.maximum(step(0, 0.003, v - (top - 0.066 * saw * np.sqrt(bow))), step(0, 0.003, (low_ + 0.040 * saw * np.sqrt(bow)) - v))
    t.col[s] = mix(t.col[s], rgb(232, 228, 212), gum * tooth)
    eye = np.hypot((u - 0.790) / 0.044, (v - 0.415 - 0.18 * (0.790 - u)) / 0.021)
    t.col[s] = mix(t.col[s], rgb(16, 13, 12), step(1.30, 1.16, eye))
    t.col[s] = mix(t.col[s], rgb(232, 228, 212), step(1.0, 0.9, eye))
    t.col[s] = mix(t.col[s], rgb(16, 13, 12), step(0.014, 0.012, np.hypot(u - 0.796, v - 0.415)))
    t.metal[s] *= 1 - black
    # Number and small print under the window.
    s = t["nose"] & (ax > 0.12) & (y < 0.62)
    print_on(t, s, stamp(text_mask("12"), 0.5 + flip[s] * (y[s] - 0.495) / 0.100, (z[s] - 0.392) / 0.076))
    print_on(t, s, stamp(text_mask("ORCA VTOL"), 0.5 + flip[s] * (y[s] - 0.500) / 0.130, (z[s] - 0.486) / 0.018))
    s = t["nose"]
    darken(t, s, line(y[s] - 0.640, 9, 0.008) * step(0.385, 0.395, z[s]), 0.6)
    # Chequered star between the warheads.
    s = t["pit"]
    a, c = ax[s] - 0.420, z[s] - 0.365
    arms = np.minimum(np.abs(a - c), np.abs(a + c)) < 0.026
    check = (np.floor((a + c) / 0.034) + np.floor((a - c) / 0.034)) % 2 < 1
    t.col[s] = np.where(arms[:, None], np.where(check[:, None], rgb(200, 184, 44), rgb(18, 18, 16)), rgb(30, 29, 27))
    t.rough[s] = 0.7
    metal(t, t["war"], rgb(186, 26, 28), 0.3, 0.35, 0.05)
    t.glow[t["war"]] = rgb(58, 5, 5) * 0.6
    # Seams of real joints: rings of the boom, the middle of the nacelles; hatch on the back.
    s = t["hull"] & (ax < 0.17) & (y < -0.45)
    darken(t, s, np.maximum.reduce([line(y[s] + o, 9, 0.009) for o in (0.690, 0.905, 1.060)]), 0.65)
    s = t["hull"] & (n[:, 2] > 0.55) & (ax < 0.12)
    darken(t, s, outline(x[s], y[s], 0, -0.500, 0.055, 0.100, 0.02, 0.008), 0.6)
    s = t["hull"] & (ax > 0.55) & (y < 0.10) & (z < 0.45)
    darken(t, s, step(0.034, 0.030, np.abs(y[s] + 0.080)), 0.55, 0.003)
    warning(t, s, 1.2 * z[s] + ax[s], (np.abs(y[s] + 0.080) < 0.020) & (n[s, 2] > -0.3), 0.055)
    s = t["hull"] & (ax < 0.17) & (np.abs(n[:, 0]) > 0.5) & (y > -0.90) & (y < -0.68)
    print_on(t, s, stamp(text_mask("GDI"), 0.5 + flip[s] * (y[s] + 0.800) / 0.170, (z[s] - 0.600) / 0.070))
    t.glow[t["jet"]] *= 0.4
    # Soot behind the jets and under the fans.
    s = t["hull"] & (ax > 0.52) & (y < -0.12)
    t.col[s] = mix(t.col[s], rgb(34, 29, 25), 0.7 * step(-0.14, -0.30, y[s]))
