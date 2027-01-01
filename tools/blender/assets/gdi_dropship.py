"""GDI dropship, 5.7 m long and 3.1 m wide. Front is +Y.

Shapes after Westwood's renders of it: whale-like nose with a raked, open mouth, a flat spine with windscreen and side
windows, bulging cheeks with an intake each; a neck of sleeves, a slab-sided grey middle, a drooping tail; four LARGE engine
nacelles on thick arms, each with a tall intake slot above a wide round scoop; the armoured container CP 034 under it, on which
it stands. Length, plan and team areas (the panels over the doors) after the original voxel model (DSHP, 0.059 m per voxel);
nacelles and arms clearly larger than there, as in the renders: each front one is almost a third of the ship long."""
import math

from materials_gdi import bare_steel, black_openings, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_dropship"
FOLDER, ART = "aircraft/gdi", "aircraft/gdi_dropship_art.tres"
SIZE = 2048
DOUBLE = True
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
SHARP = 34
PARTS = ["hull", "nose", "pod", "scoop", "box", "wing", "panel", "mid", "steel", "dark", "door", "glass", "lip", "duct", "jet", "burner", "nozzle", "thruster", "skid", "ramp", "lamp", "red"]
BEVEL = 0.012
# name: (x, y, z of the arm's end, size)
PODS = {"fl": (-1.190, 1.270, 1.110, 1.16), "fr": (1.190, 1.270, 1.110, 1.16), "rl": (-1.190, -0.880, 1.100, 1.10), "rr": (1.190, -0.880, 1.100, 1.10)}


# --- helpers for shapes

def ring(y, half, rake=0.0, z0=0.0):
    """Mirrored outline for a loft towards +Y; half: (x, z) on the right side from the bottom up. rake: metres forward per metre up."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y + rake * (z - z0), z) for x, z in pts]


def block(b, rows, part, cut=0.03, **kw):
    """Loft towards +Y through rectangles with cut corners: (y, x middle, z middle, half width, half height[, cut])."""
    from asset_lib import rect_y

    b.loft([rect_y(cx, y, cz, hx, hz, (c or [cut])[0]) for y, cx, cz, hx, hz, *c in rows], part, **kw)


def round_y(y, cx, cz, hx, hz, n=8, power=2.8, rake=0.0):
    """Rounded outline for a loft towards +Y."""
    out = []
    for i in range(n):
        a = math.tau * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        dz = hz * math.copysign(abs(s) ** (2 / power), s)
        out.append((cx - hx * math.copysign(abs(c) ** (2 / power), c), y + rake * dz, cz + dz))
    return out


def visible(b, lowest=-6):
    """Deletes the faces that no camera above `lowest` degrees can see: they only cost triangles and room in the texture."""
    import random

    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    b.bm.normal_update()
    tree = BVHTree.FromBMesh(b.bm)
    rays = []
    for e in (30, 12, 55, lowest, 78):
        for k in range(20):
            a, up = math.tau * (k + 0.37 * (e % 7)) / 20, math.radians(e)
            rays.append(Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up))))
    # A quarter turn during landing exposes the undersides of the nacelles.
    below = [Vector((0.6 * math.cos(a), 0.6 * math.sin(a), -0.8)) for a in (i * math.tau / 12 for i in range(12))]
    dice, hidden = random.Random(1), []
    for f in b.bm.faces:
        vs, spots = [v.co for v in f.verts], []
        middle = f.calc_center_median()
        for p, q in zip(vs, vs[1:] + vs[:1]):
            for _ in range(min(6 + int((p - middle).cross(q - middle).length / 0.004), 60)):
                u, w = sorted((dice.random(), dice.random()))
                spots.append(middle * u + p * (w - u) + q * (1 - w) + f.normal * 0.0015)
        directions = rays + below if b.bones[f[b._bone]].startswith("pod_") else rays
        ways = [d for d in directions if d.dot(f.normal) > 0.03]
        if not any(tree.ray_cast(p, d)[0] is None for d in ways for p in spots):
            hidden.append(f)
    bmesh.ops.delete(b.bm, geom=hidden, context="FACES")


# --- the ship

CREST = ((1.050, 0.155, 1.265), (1.550, 0.180, 1.327), (1.900, 0.182, 1.318),
         (2.225, 0.182, 1.245), (2.470, 0.175, 1.134), (2.650, 0.166, 1.018),
         (2.765, 0.149, 0.920), (2.814, 0.118, 0.836))


def fuselage(b):
    def skin(y, w, low, top, sp=0.15, sh=0.80, rake=0.0, end=9.0):
        """Belly, chine, widest line, shoulder, flat spine."""
        h = top - low
        return [(px, min(py, end), pz) for px, py, pz in ring(y, [(w * 0.52, low), (w * 0.90, low + 0.20 * h), (w, low + 0.42 * h), (w * sh, low + 0.78 * h), (sp, top)], rake, low)]

    # The shoulders carry the cabin ridge all the way to the brow (testb001).
    # In profile the lip overhangs a deep mouth, with a substantial lower jaw.
    b.loft([skin(1.400, 0.500, 0.400, 1.214, 0.18), skin(1.900, 0.525, 0.398, 1.215, 0.185),
            skin(2.225, 0.505, 0.420, 1.150, 0.18), skin(2.470, 0.446, 0.465, 1.036, 0.165),
            ring(2.650, [(0.168, 0.505), (0.328, 0.558), (0.352, 0.684), (0.256, 0.856), (0.155, 0.918)]),
            ring(2.690, [(0.177, 0.530), (0.290, 0.570), (0.306, 0.644), (0.219, 0.785), (0.137, 0.828)], 0.50, 0.530),
            ring(2.710, [(0.152, 0.560), (0.256, 0.589), (0.264, 0.628), (0.176, 0.756), (0.121, 0.768)], 0.50, 0.560),
            ring(2.453, [(0.135, 0.576), (0.218, 0.601), (0.224, 0.644), (0.163, 0.732), (0.110, 0.744)])],
           ["nose"] * 5 + ["lip", "duct"], top="duct", floor=True)
    # Neck: two sleeves, each a little narrower.
    b.loft([skin(1.150, 0.455, 0.440, 1.195), skin(1.420, 0.470, 0.430, 1.205)], "hull", floor=False, cap=False)
    b.loft([skin(0.820, 0.420, 0.500, 1.165), skin(1.170, 0.432, 0.480, 1.175)], "wing", floor=False, cap=False)
    # One continuous raised spine. The three cabin slits and wraparound glass
    # are painted onto this same skin, without separate window panels.
    def spine(y, w, top):
        # The ridge runs into the top lip without occluding its opening.
        h = min(0.156, top - 0.798)
        return ring(y, [(w + 0.010, top - h), (w, top - 0.54 * h), (w - 0.036, top)])
    b.loft([spine(y, w, z) for y, w, z in CREST], "glass")
    # Slab-sided grey middle and its roof plate.
    b.loft([ring(-1.280, [(0.360, 0.66), (0.360, 0.96), (0.300, 1.200)]), ring(0.860, [(0.360, 0.66), (0.360, 0.96), (0.300, 1.200)])], "mid", floor=False, cap=False)
    b.loft([ring(-0.080, [(0.340, 1.14), (0.340, 1.255), (0.280, 1.295)]), ring(0.880, [(0.340, 1.14), (0.340, 1.255), (0.280, 1.295)])], "steel")
    b.box((0, -0.330, 1.225), (0.46, 0.34, 0.085), "mid", taper=0.030)
    # Tail: collar, then three overlapping sleeves that hang down to a flat, raked end.
    b.loft([skin(-1.420, 0.500, 0.520, 1.260, 0.20), skin(-1.180, 0.500, 0.560, 1.260, 0.20)], "wing")
    b.loft([skin(-1.920, 0.485, 0.340, 1.195, 0.19), skin(-1.400, 0.500, 0.480, 1.240, 0.19)], "hull", floor=True, cap=False)
    b.loft([skin(-2.400, 0.420, 0.260, 1.060, 0.18), skin(-1.900, 0.460, 0.365, 1.170, 0.18)], "hull", floor=True, cap=False)
    b.loft([skin(-2.870, 0.290, 0.225, 0.690, 0.13, rake=0.25), skin(-2.810, 0.335, 0.205, 0.755, 0.14, rake=0.25), skin(-2.380, 0.395, 0.280, 1.030, 0.17)], ["steel", "hull"], floor=True, cap=False)
    b.box((0, -1.640, 1.235), (0.22, 0.28, 0.090), "steel", taper=0.03)
    b.box((0, -2.060, 1.135), (0.24, 0.26, 0.090), "mid", taper=0.03)
    # Two horns at the end of the spine: blade antennas.
    for x in (-0.085, 0.085):
        b.prism([(x - 0.028, 1.080, 1.250), (x + 0.028, 1.080, 1.250), (x + 0.028, 1.220, 1.250), (x - 0.028, 1.220, 1.250)],
                [(x - 0.022, 1.040, 1.420), (x + 0.022, 1.040, 1.420), (x + 0.022, 1.110, 1.420), (x - 0.022, 1.110, 1.420)], "dark")


def side(b):
    # Cheek: long bulge with a raked intake in front.
    block(b, [(1.180, 0.400, 0.700, 0.030, 0.080, 0.02), (1.480, 0.443, 0.695, 0.105, 0.150, 0.05),
              (1.940, 0.452, 0.692, 0.145, 0.166, 0.07), (2.340, 0.425, 0.680, 0.128, 0.151, 0.055),
              (2.555, 0.380, 0.664, 0.115, 0.124, 0.052), (2.570, 0.378, 0.664, 0.085, 0.096, 0.04),
              (2.410, 0.388, 0.668, 0.072, 0.082, 0.03)], ["nose"] * 4 + ["lip", "duct"], top="duct", floor=False)
    b.box((0.170, 2.490, 0.630), (0.090, 0.145, 0.075), "lamp", floor=True)
    # Panel in the owner's colour over the doors.
    b.loft([[(0.600, y, 0.780), (0.340, y, 0.760), (0.310, y, 1.110), (0.380, y, 1.110), (0.560, y, 0.900)] for y in (-0.660, 0.420)], "panel")
    # Struts of the neck and the tail down to the container.
    for (y0, z0), (y1, z1) in (((1.360, 0.560), (0.980, 0.560)), ((-1.560, 0.560), (-1.120, 0.520))):
        b.beam((0.300, y0, z0), (0.300, y1, z1), 0.130, 0.130, "dark")


def container(b):
    from asset_lib import rect

    b.loft([rect(0, 0, 0.080, 0.420, 0.80), rect(0, 0, 0.700, 0.420, 0.80)], "dark", floor=True)
    for s in (-1, 1):
        with b.at(rot=(0, 0, 0 if s > 0 else 180)):
            # End block: a wedge with cut corners, thickest at two thirds of its height.
            def end(z, hx, y1, c):
                return [(hx, 0.500, z), (hx, y1 - c, z), (hx - c * 0.8, y1, z), (-hx + c * 0.8, y1, z), (-hx, y1 - c, z), (-hx, 0.500, z)]

            b.loft([end(0.090, 0.500, 1.080, 0.14), end(0.370, 0.600, 1.390, 0.22), end(0.460, 0.600, 1.390, 0.22), end(0.715, 0.500, 1.150, 0.16)], "box")
            for q in (-1, 1):
                with b.at(mirror=q < 0):
                    # Grey seam of the wedge towards the doors.
                    b.loft([[(0.400, 0.400, z), (x, 0.400, z), (x, 0.505, z), (0.400, 0.505, z)] for x, z in ((0.508, 0.090), (0.612, 0.370), (0.612, 0.460), (0.512, 0.725))], "steel", floor=False)
                    # Runner, striped.
                    b.loft([rect(0.390, 0.760, 0.0, 0.140, 0.420, 0.05), rect(0.390, 0.760, 0.075, 0.185, 0.470, 0.05), rect(0.390, 0.760, 0.125, 0.165, 0.450, 0.05)], "skid", floor=False)
    # Folded doors: canopy above, two louvres and the wall below.
    for q in (-1, 1):
        with b.at(mirror=q < 0):
            b.slab([(-0.405, 0.110), (0.405, 0.110), (0.405, 0.420), (-0.405, 0.420)], "x", 0.415, 0.480, "door")
            for z, reach in ((0.400, 0.690), (0.520, 0.760)):
                b.loft([[(reach - 0.05 * k, y0, z + 0.060), (reach - 0.05 * k, y0, z - 0.010), (0.400, y0, z - 0.030), (0.400, y0, z + 0.075)] for y0, k in ((-0.400, 1), (-0.300, 0), (0.300, 0), (0.400, 1))], "steel")
            b.loft([[(0.580, y0, 0.790), (0.780 - 0.12 * k, y0, 0.690), (0.750 - 0.12 * k, y0, 0.625), (0.400, y0, 0.610), (0.400, y0, 0.760)] for y0, k in ((-0.600, 1), (-0.420, 0), (0.380, 0), (0.560, 1))], "door")
            for y in (-0.420, 0.420):
                b.tube([(0.500, y, 0.270), (0.640, y * 0.93, 0.620)], 0.042, 6, "steel", cap=False)
    # Ramp at the back.
    b.loft([[(-w, y0, z), (w, y0, z), (w, y0 + 0.06, z), (-w, y0 + 0.06, z)] for w, y0, z in ((0.310, -1.110, 0.130), (0.310, -1.415, 0.375), (0.310, -1.415, 0.455), (0.280, -1.200, 0.690))], "ramp")


def arm(b, name):
    x, y, z, k = PODS[name]

    def cut(px, half, thick, drop=0.0):
        """Six-sided wing: blunt front and back, thickest in the middle."""
        return [(px, y - half, z - drop - 0.025), (px, y - half * 0.35, z - thick - drop), (px, y + half * 0.55, z - thick - drop), (px, y + half, z - drop),
                (px, y + half * 0.55, z + thick - drop), (px, y - half * 0.35, z + thick - drop)]

    with b.at(mirror=x < 0):
        # Root fairing high on the back, then an arch: up and over, and down into the nacelle.
        b.loft([cut(0.12, 0.450, 0.128, -0.025), cut(0.520, 0.335, 0.122, -0.100)], "hull", floor=False, cap=True)
        b.loft([cut(0.42, 0.290, 0.100, -0.085), cut(0.640, 0.275, 0.098, -0.125), cut(0.860, 0.265, 0.098, -0.105), cut(abs(x) - 0.18, 0.160, 0.080, -0.010)], "wing", floor=False, cap=False)
        b.loft([cut(abs(x) - 0.300 * k, 0.300, 0.122, -0.095), cut(abs(x) - 0.200 * k, 0.300, 0.122, -0.055)], "steel", floor=True, cap=True)


def pod(b, k):
    """Nacelle round the end of the arm: tall intake slot, wide round scoop hanging under it, both running into one nozzle."""
    with b.at(scale=k):
        # Upper body with the slot; its front leans forward at the top.
        block(b, [(-0.560, 0, 0.055, 0.135, 0.105, 0.04), (0.180, 0, 0.085, 0.180, 0.190, 0.06),
                  (0.640, 0, 0.035, 0.170, 0.245, 0.06), (0.655, 0, 0.035, 0.132, 0.207, 0.045), (0.400, 0, 0.040, 0.120, 0.180, 0.04)], ["pod", "pod", "lip", "duct"], top="duct", floor=False)
        # Scoop.
        b.loft([round_y(-0.520, 0, -0.010, 0.130, 0.080), round_y(-0.280, 0, -0.120, 0.205, 0.190), round_y(0.090, 0, -0.195, 0.252, 0.226), round_y(0.380, 0, -0.205, 0.228, 0.195, rake=0.35),
                round_y(0.385, 0, -0.205, 0.188, 0.155, rake=0.35), round_y(0.120, 0, -0.195, 0.165, 0.135)], ["scoop", "scoop", "scoop", "lip", "duct"], top="duct", floor=False)
        # Nozzle: flat block with a glowing slit.
        block(b, [(-0.620, 0, 0.045, 0.098, 0.064, 0.02), (-0.700, 0, 0.045, 0.108, 0.074, 0.02), (-0.705, 0, 0.045, 0.138, 0.104, 0.03), (-0.530, 0, 0.055, 0.152, 0.122, 0.04)],
              ["burner", "nozzle", "nozzle"], floor=False, cap=False)
        b.face([b.bm.verts.new(v) for v in ((-0.098, -0.622, -0.019), (0.098, -0.622, -0.019), (0.098, -0.622, 0.109), (-0.098, -0.622, 0.109))], "jet")
        # Steering jets on both sides below the nozzle.
        for s in (-1, 1):
            b.box((s * 0.120, -0.420, -0.060), (0.120, 0.230, 0.085), "thruster", floor=True, taper=0.012)


def shape(b, variant):
    b.bone = "hull"
    fuselage(b)
    container(b)
    for name in PODS:
        arm(b, name)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            side(b)
    # Engines of the tail.
    for x in (-0.115, 0.115):
        with b.at(loc=(x, -2.805, 0.470), rot=(76, 0, 0)):
            b.lathe((0, 0, 0), [(0.105, 0, "nozzle"), (0.098, 0.085, "nozzle"), (0.076, 0.085, "burner"), (0.068, 0.030, "jet"), (0, 0.030, "jet")], 8)
    for name, (x, y, z, k) in PODS.items():
        b.bone = f"pod_{name}"
        with b.at(loc=(x, y, z)):
            pod(b, k)
    b.bone = "beacon"
    b.lathe((0, -0.330, 1.262), [(0.055, 0, "red"), (0.045, 0.034, "red"), (0, 0.052, "red")], 6)
    visible(b, -20)


JOINTS = {"hull": (None, (0, 0, 0.8)), "beacon": ("hull", (0, -0.33, 1.265)), **{f"pod_{n}": ("hull", (x, y, z)) for n, (x, y, z, k) in PODS.items()}}


def pose(t, tilt, sway):
    a = math.tau * t
    out = {f"pod_{n}": ((0, 0, 0), (tilt + sway * math.sin(a + i * 1.6), 0, 0)) for i, n in enumerate(PODS)}
    on = (2 * t) % 1 < 0.20
    out["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if on else (0.02, 0.02, 0.02))
    return out


def idle(t):
    # Vertical thrust at rest, intake above the exhaust.
    return pose(t, 90.0, 0.0)


def move(t):
    a = math.tau * t
    return {**pose(t, -7.0, 1.6), "hull": ((0, 0, 0.018 * math.sin(a)), (-1.6 + 0.4 * math.sin(a + 1), 0.7 * math.sin(a), 0))}


def taking_off(t):
    # Height drives the clip in both directions. Ease into each end pose.
    share = t * t * (3 - 2 * t)
    return {**pose(t, 90.0 - 97.0 * share, 0.0), "hull": ((0, 0, 0), (-1.6 * share, 0, 0))}


CLIPS = {"idle": (4.0, idle), "move": (3.0, move), "taking_off": (1.6, taking_off)}


# --- Paint. Materials, seams and wear from materials.py and materials_gdi.py; here only the layout.

WARM, RED, GREEN = ((0.97, 0.93, 0.84), (0.62, 0.55, 0.41)), ((0.62, 0.08, 0.05), (0.42, 0.05, 0.03)), ((0.12, 0.55, 0.20), (0.06, 0.34, 0.11))


def field_(t, sel, w):
    """Colour and share of the owner after a pale field of weight w, old and dusty."""
    from paint_lib import mix, noise

    import materials as m
    import numpy as np

    old = m.shade(np.broadcast_to(m.P["gdi_pale"], (int(sel.sum()), 3)), 7.0 + 14 * (noise(t.p[sel], 9, 4, 58) - 0.5))
    w = 0.94 * w * (1 - 0.6 * (noise(t.p[sel], 26, 4, 59) > 0.66))
    return mix(t.col[sel], old, w), t.team[sel] * (1 - w)


def letters(t, sel, text, u, v, high, k=0.92, worn=0.12, plate=True):
    """Stencil around (0, 0), `high` metres high, worn like the paint below it, on a pale worn field: dark signs vanish on a dark owner."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    d = np.minimum(wide / 2 + 0.16 * high - np.abs(u), high / 2 + 0.14 * high - np.abs(v)) + 0.030 * (noise(t.p[sel], 16, 4, 57) - 0.5)
    if plate:
        t.col[sel], t.team[sel] = field_(t, sel, step(0.0, 0.005, d))
    ink = stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(worn, worn + 0.10, noise(t.p[sel], 24, 3, 55)) * k
    t.col[sel] = mix(t.col[sel], m.P["gap"], ink)
    t.team[sel] *= 1 - ink
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), ink)


def emblem(t, sel, u, v, size):
    """The official emblem: dark disc, light fields."""
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    import materials as m
    import numpy as np

    t.col[sel], t.team[sel] = field_(t, sel, step(0.5 * size + 0.018, 0.5 * size + 0.012, np.hypot(u, v)))
    kept = step(0.12, 0.22, noise(t.p[sel], 24, 3, 56))
    disc = 0.92 * kept * stamp(gdi_disc(), 0.5 + u / size, 0.5 + v / size)
    t.col[sel] = mix(t.col[sel], m.P["gap"], disc)
    t.team[sel] *= 1 - disc
    t.col[sel] = mix(t.col[sel], m.shade(m.P["gdi_pale"][None], 8)[0], 0.95 * kept * stamp(gdi_emblem(), 0.5 + u / size, 0.5 + v / size))


def lens(t, sel, u, v, half, colour, glow):
    """Lit window: bright in the middle, darker towards its rim."""
    from paint_lib import mix, step

    import numpy as np

    w = step(-0.003, 0.003, np.minimum(half[0] - np.abs(u), half[1] - np.abs(v)))
    lit = 1 - 0.55 * step(0.3, 1.1, np.hypot(u / half[0], v / half[1]))
    t.col[sel] = mix(t.col[sel], np.array(colour, np.float32) * lit[:, None], w)
    t.glow[sel] += np.array(glow, np.float32) * (w * lit)[:, None]
    t.rough[sel] = mix(t.rough[sel], np.float32(0.2), w)
    t.metal[sel] *= 1 - w


def hazard(t, sel, along, inside, period, lift=8.0):
    """Warning stripes whose light half is a clear yellow."""
    import materials as m

    m.stripes(t, sel, along, inside, period, 0.25)
    light = sel.copy()
    light[sel] = (inside > 0.5) & (t.col[sel].max(1) > 0.42)
    m.darken(t, light, -lift)
    m.retint(t, light, 6, 1.06)


def stencil(t, sel, text, u, v, high):
    """Pale letters on the hull, worn like the paint below them."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = high * mask.shape[1] / mask.shape[0]
    ink = 0.96 * stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(0.12, 0.22, noise(t.p[sel], 24, 3, 55))
    t.col[sel] = mix(t.col[sel], m.shade(m.P["gdi_pale"][None], 44)[0], ink)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), ink)


def pane(t, sel, d):
    """Signed distance to the glazing. The game supplies its reflections."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    k = step(-0.003, 0.003, d)
    t.col[sel] = mix(t.col[sel], m.P["glass"], k)
    t.rough[sel] = mix(t.rough[sel], np.float32(m.KIND["glass"][2]), k)
    t.metal[sel] *= 1 - k
    t.h[sel] *= 1 - k


def dress(t, layout, painted, metal, tones, wear, soil=None, high=0.55, light=0.45, calm_part=None):
    """Everything after the layout, the same for every vehicle: two tones of old paint, wear, earth, dirt, borders. painted, metal: names of parts, or
    functions that return masks; tones: (parts, "top" | "side" | "all", L darker, share of the colour strength that stays);
    light: strength of the fields of old paint, whose size suits larger vehicles; calm_part: a small part without flakes."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    on, baked = np.ones(len(t.p), bool), t.ao
    # Small plates: less grain of rolled sheets, half of the clouds; the detail comes from the wear.
    kinds, patches, seams = m.KIND, m.PATCH, m.SEAM
    m.KIND = {**kinds, **{k: (0.5 * kinds[k][0], 0.45 * kinds[k][1], *kinds[k][2:]) for k in ("gdi", "team", "steel")}}
    m.PATCH = {k: (0.5 * a, 0.5 * b) for k, (a, b) in patches.items()}
    m.SEAM = {**seams, "flap": (0.013, 9.0, 0.002), "vehicle": (0.022, 10.0, 0.003)}  # fine joints, no drawn lines
    t.ao = 0.55 + 0.45 * baked
    layout(t)
    quiet = t.glow.max(1) < 0.01
    painted = (painted(t) if callable(painted) else t[painted]) & quiet
    metal = (metal(t) if callable(metal) else t[metal]) & quiet
    ours = painted & (t.team < 0.5)
    flaking = painted & ~t[calm_part] if calm_part else painted
    m.retint(t, ours, 3.5, 0.99)
    top = t.n[:, 2] > 0.45
    for part, where, by, strong in tones:
        s = t[part] & {"top": top, "side": ~top, "all": on}[where] & painted
        # Only the paint gets lighter: signs, vents and seams on it stay dark.
        m.darken(t, s, by * step(0.16, 0.34, t.col[s].max(1)) if by < 0 else by)
        m.retint(t, s, 0, strong)
    hull_light(t, painted, light)
    m.flakes(t, ours & flaking, k=0.40, size=0.60)
    m.flakes(t, painted & (t.team > 0.5), k=0.30, size=0.60)
    m.weathered(t, painted & (t.team > 0.5))
    # Chamfers stay calm: streaks side by side on them look like corrugated iron.
    calm, before = painted & (np.abs(t.n[:, 2]) > 0.3) & (np.abs(t.n[:, 2]) < 0.93), t.col.copy()
    wear(t)
    t.col[calm] = before[calm] + 0.35 * (t.col[calm] - before[calm])
    nicks(t, flaking, 60, 0.5)
    nicks(t, metal, 64, 0.5)
    if soil:
        soil(t)
    # The hull stays an olive mustard like the Titan's, below the owner's parts; signs and vents on it keep their tone.
    m.darken(t, ours, 5 * step(0.16, 0.34, t.col[ours].max(1)))
    m.retint(t, ours, 0, 0.88)
    m.grime(t, painted, 0.5)
    m.contact(t, on, 0.3)
    m.finish(t, quiet, 0.4)
    # No white glints along bevels.
    t.rough[painted] = np.maximum(t.rough[painted], 0.55)
    t.rough[metal] = np.maximum(t.rough[metal], 0.46)
    m.darken(t, quiet, -5 * (noise(t.p[quiet], 1.1, 3, 97) - 0.5))  # half of its clouds taken back
    # Bare steel shows its own light tone: as full metal it would only mirror the dark sky and ground.
    t.metal[painted | metal] *= 0.30
    black_openings(t, quiet & (t.rough > 0.40))  # not the glass
    m.KIND, m.PATCH, m.SEAM = kinds, patches, seams
    t.ao = 1 - high + high * baked


# Last change of tone, measured in the game: parts, faces, L darker, share of the colour strength that stays.
TONES = (("panel", "all", -6, 1.04), ("nose hull pod scoop box wing", "top", -5, 1.09), ("nose hull pod scoop box wing", "side", -8, 1.12))
LONG = {"f": PODS["fr"][1:], "r": PODS["rr"][1:]}


def layout(t):
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, rgb, stamp, step, text_mask

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side, steep, top = np.abs(x), np.sign(x), np.abs(n[:, 0]) > 0.6, n[:, 2] > 0.6
    out = ax > 0.80

    # Head: plates that end at the seam round the snout, the cheeks darker; emblem, number, red marks at the intakes.
    s = t["nose"]
    u = y - 0.25 * (z - 0.80)
    m.plates(t, s, u[s], z[s], [(-9, 1.640, -9, 9, "gdi_main", 5), (1.640, 1.934, -9, 9, "gdi_light", 2), (1.934, 2.355, -9, 9, "gdi_light", 5), (2.355, 9, -9, 9, "gdi_main", 6)], "vehicle")
    f = s & (np.abs(n[:, 0]) > 0.35) & (z > 0.84) & (n[:, 2] < 0.85)
    emblem(t, f, (y[f] - 2.172) * side[f], (z[f] - 0.982) * 1.15, 0.199)
    stencil(t, f, "503", (y[f] - 1.827) * side[f], z[f] - 0.965, 0.097)
    f = s & steep & (z < 0.88) & (ax > 0.40)
    m.seam(t, f, z[f] - 0.720, "flap")
    m.hatch(t, f, y[f], z[f], (1.560, 1.760, 0.750, 0.840), 6, 0.02, seams="flap")
    chevron(t, f, y[f] - 2.448, z[f] - 0.680, 0.105)
    # testc002 and testb001 show three side slits, a long solid roof,
    # and a single dark windscreen near the tip with two return panes per side.
    s = t["glass"]
    m.coat(t, s, "gdi_main", 11)
    u, a = y[s], ax[s]
    pos, widths, tops = zip(*CREST)
    crest = np.interp(u, pos, tops)
    edge = np.interp(u, pos, widths)
    h = crest - z[s]
    side_d = np.full(len(u), -1.0, np.float32)
    for center, half in ((1.545, 0.082), (1.760, 0.082), (1.975, 0.082), (2.345, 0.061), (2.505, 0.062)):
        side_d = np.maximum(side_d, np.minimum(half - np.abs(u - center), 0.030 - np.abs(h - 0.044)))
    front_d = np.minimum(np.minimum(u - 2.596, 2.765 - u), edge - 0.020 - a)
    pane(t, s, np.maximum(side_d, front_d))
    f = s & (n[:, 2] > 0.8) & (ax < 0.13)
    m.hatch(t, f, x[f], y[f], (-0.075, 0.075, 1.560, 1.760), 5, 0.02, seams="flap")
    m.vent(t, f, x[f], y[f], (-0.070, 0.070, 1.300, 1.440), 0.028, 0.024)

    # Sleeves of neck and arms: olive, a joint and hatches; hull of the tail: overlapping plates, each a tone of its own.
    s = t["wing"]
    m.coat(t, s, "gdi_dark", 6)
    f = s & (ax > 0.42)
    m.plates(t, f, ax[f], y[f], [(-9, 0.640, -9, 9, "gdi_main", 2), (0.640, 0.860, -9, 9, "gdi_dark", 9), (0.860, 9, -9, 9, "gdi_main", 4)], "vehicle")
    mid = np.where(y > 0, LONG["f"][0], LONG["r"][0])
    f = s & (n[:, 2] > 0.8) & (ax > 0.5)
    m.hatch(t, f, ax[f], (y - mid)[f], (0.690, 0.820, -0.080, 0.100), 6, 0.02, seams="flap")
    s = t["hull"]
    m.coat(t, s, "gdi_main", 5)
    f = s & (y < -1.3)
    m.plates(t, f, y[f], z[f], [(-1.910, 9, 0.80, 9, "gdi_light", 2), (-1.910, 9, -9, 0.80, "gdi_main", 3), (-2.390, -1.910, 0.66, 9, "gdi_light", -2), (-2.390, -1.910, -9, 0.66, "gdi_main", 6),
                                (-9, -2.390, 0.52, 9, "gdi_main", 8), (-9, -2.390, -9, 0.52, "gdi_dark", 6)], "vehicle")
    f = s & steep & (y < -1.3)
    m.vent(t, f, y[f], z[f], (-1.800, -1.560, 0.900, 1.010), 0.028, 0.024)
    m.hatch(t, f, y[f], z[f], (-2.290, -2.060, 0.720, 0.860), 6, 0.03, seams="flap")
    f = s & (y > -1.3) & top
    m.hatch(t, f, ax[f], (y - mid)[f], (0.250, 0.460, -0.140, 0.140), 7, 0.03, seams="flap")

    # Grey middle with its roof plate: two hatches, slots between them.
    s = t["mid"]
    m.coat(t, s, "steel_dark", -20)
    s = t["steel"]
    m.coat(t, s, "steel_dark", -8)
    f = s & (n[:, 2] > 0.7) & (y > -0.1) & (y < 0.9) & (z > 1.27)
    m.hatch(t, f, x[f], y[f], (-0.200, 0.200, 0.500, 0.800), 6, 0.03, seams="vehicle")
    m.hatch(t, f, x[f], y[f], (-0.200, 0.200, 0.000, 0.260), 6, 0.03, seams="vehicle")
    m.vent(t, f, x[f], y[f], (-0.180, 0.180, 0.325, 0.435), 0.024, 0.020)
    f = s & (ax > 0.60) & (z > 1.0) & (n[:, 2] > 0.6)
    hazard(t, f, ax[f] + y[f], np.ones(int(f.sum()), np.float32), 0.130, 4.0)
    # Panels over the doors: the owner's, with the owner's name.
    s = t["panel"]
    m.coat(t, s, "team")
    f = s & (np.abs(n[:, 0]) > 0.3)
    m.seam(t, f, np.abs(y[f] + 0.120) - 0.400, "flap")
    letters(t, f, "GDI", (y[f] + 0.120) * side[f], (z[f] - 0.985) * 1.1, 0.120)

    # Nacelles in their own axes: along, up, across.
    k = np.where(y > 0.2, LONG["f"][2], LONG["r"][2])
    v, w = (y - mid) / k, (z - np.where(y > 0.2, LONG["f"][1], LONG["r"][1])) / k
    across = (ax - LONG["f"][0] * 0 - PODS["fr"][0]) / k
    s = t["pod"]
    m.plates(t, s, v[s], w[s], [(-9, -0.255, -9, 9, "gdi_main", 2), (-0.255, 0.190, -9, 9, "gdi_light", 3), (0.190, 9, -9, 9, "gdi_light", -2)], "vehicle")
    f = s & (n[:, 2] > 0.45) & (v > -0.255) & (v < 0.560)
    m.coat(t, f, "team")
    m.seam(t, f, v[f] - 0.190, "flap")
    m.seam(t, f, np.minimum(v[f] + 0.250, 0.555 - v[f]), "flap")
    f = f & (n[:, 2] > 0.8)
    m.vent(t, f, across[f], v[f], (-0.080, 0.080, -0.160, 0.030), 0.026, 0.024)
    m.hatch(t, f, across[f], v[f], (-0.085, 0.085, 0.270, 0.440), 6, 0.02, seams="flap")
    f = s & steep
    chevron(t, f, v[f] - 0.480, w[f] - 0.080, 0.130)
    m.hatch(t, f, v[f], w[f], (-0.170, 0.060, 0.040, 0.170), 5, 0.02, seams="flap")
    for low, colour, sign in ((0, RED, -1), (0, GREEN, 1)):  # position lamps outside on the front ones
        f = s & steep & (side == sign) & (across > 0) & (y > 0.2)
        m.darken(t, f, 24 * step(0.046, 0.042, np.maximum(np.abs(v[f] + 0.360) * 0.75, np.abs(w[f] - 0.100))))
        lens(t, f, v[f] + 0.360, w[f] - 0.100, (0.044, 0.028), *colour)
    s = t["scoop"]
    m.plates(t, s, v[s], w[s], [(-9, -0.110, -9, 9, "gdi_main", -2), (-0.110, 9, -9, 9, "gdi_main", 6)], "vehicle")
    m.coat(t, s & (w > -0.10) & (v > 0.395) & (np.abs(across) < 0.132), "gap")
    m.coat(t, t["thruster"], "gdi_red", 8)
    m.coat(t, t["lip"], "gdi_shade", -4)
    # Intakes: black, ribs that catch a little light, the blades of the compressor at the end.
    s = t["duct"]
    m.coat(t, s, "gap", -3)
    f = s & out & (n[:, 1] > 0.7) & (w > -0.16)
    m.darken(t, f, -15 * step(0.10, 0.2, np.abs((w[f] / 0.060) % 1 - 0.5) - 0.12) * step(0.115, 0.105, np.abs(across[f])))
    f = s & out & (n[:, 1] > 0.7) & (w <= -0.16)
    r, a = np.hypot(across[f], (w[f] + 0.195) * 1.2), np.degrees(np.arctan2(w[f] + 0.195, across[f]))
    m.darken(t, f, -18 * step(0.0, 0.3, ((a + 160 * r) % 36) / 36 - 0.35) * step(0.150, 0.144, r) - 16 * step(0.045, 0.040, r))
    f = s & ~out & (n[:, 1] > 0.6)
    m.darken(t, f, -13 * step(0.10, 0.2, np.abs((z[f] / 0.055) % 1 - 0.5) - 0.12))
    # Nozzles: burnt steel round a glow that is hottest in its middle.
    m.coat(t, t["nozzle"], "steel_dark", -26)
    m.coat(t, t["burner"], "gap", 2)
    s = t["jet"]
    m.coat(t, s, "gap")
    r = np.where(out[s], np.hypot(across[s] / 0.098, (w[s] - 0.045) / 0.064), np.hypot(ax[s] - 0.115, z[s] - 0.470) / 0.068)
    hot = 0.25 + 0.75 * step(1.15, 0.1, r)
    t.col[s] = mix(t.col[s], rgb(150, 74, 30), hot)
    t.glow[s] = rgb(206, 92, 26) * hot[:, None]

    # Container: CP 034 in front, the emblem behind; doors, muddy striped runners, ramp.
    s = t["box"]
    m.coat(t, s, "gdi_main", 4)
    m.seam(t, s, z[s] - 0.415, "vehicle")
    f = s & (np.abs(n[:, 0]) > 0.5)
    m.plates(t, f, y[f], z[f], [(-9, 9, 0.415, 9, "gdi_main", 8), (-9, 9, -9, 0.415, "gdi_main", -1)], "vehicle")
    stencil(t, f, "CP 034", (y[f] - 0.830) * side[f], z[f] - 0.545, 0.120)
    emblem(t, f, (y[f] + 0.830) * side[f], z[f] - 0.560, 0.200)
    m.coat(t, t["dark"], "machinery", 0)
    s = t["door"]
    m.coat(t, s, "steel_dark", -22)
    m.seam(t, s, y[s], "vehicle")
    m.seam(t, s, np.where(ax[s] < 0.49, z[s] - 0.260, 9), "flap")
    s = t["skid"]
    m.coat(t, s, "gdi_dark", 2)
    f = s & (np.abs(n[:, 2]) < 0.9)
    hazard(t, f, y[f] + ax[f] + z[f], step(0.074, 0.068, z[f]) * step(0.004, 0.010, z[f]), 0.170, 4.0)
    s = t["ramp"]
    m.coat(t, s, "gdi_main", 2)
    f = s & (n[:, 1] < -0.3)
    m.hatch(t, f, x[f], z[f], (-0.235, 0.235, 0.220, 0.640), 5, 0.03, seams="vehicle")
    hazard(t, f, x[f] + z[f], step(0.205, 0.198, z[f]), 0.130, 4.0)
    s = t["lamp"]
    m.coat(t, s, "machinery", -4)
    f = s & (n[:, 1] > 0.7)
    lens(t, f, ax[f] - 0.170, z[f] - 0.630, (0.034, 0.026), *WARM)
    s = t["red"]
    m.coat(t, s, "gdi_red")
    t.col[s], t.glow[s] = rgb(200, 34, 22), rgb(220, 36, 20)


def chevron(t, sel, u, v, size):
    """Red arrow head that points backwards, the warning at every intake; worn like the paint below it."""
    from paint_lib import mix, noise, rgb, step

    import numpy as np

    a = np.abs(v)
    w = step(0.20 * size, 0.17 * size, np.abs(u + 0.5 * size - 0.85 * a)) * step(size, 0.96 * size, a)
    w = 0.92 * w * step(0.14, 0.24, noise(t.p[sel], 24, 3, 53))
    t.col[sel] = mix(t.col[sel], rgb(148, 32, 22), w)
    t.team[sel] *= 1 - w


def soil(t):
    """Mud on the runners and the foot of the container, soot behind the engines and in front of the intakes."""
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    sel = t["skid box ramp door dark"] & (t.p[:, 2] < 0.60)
    z = t.p[sel][:, 2]
    skid = t["skid"][sel]
    caked_mud(t, sel, np.where(skid, 0.34, 0.26 * step(0.42, 0.10, z)), 80, [skid, ~skid], None, 0.32)
    x, y, z = t.p.T
    k = np.where(y > 0.2, LONG["f"][2], LONG["r"][2])
    v = (y - np.where(y > 0.2, LONG["f"][0], LONG["r"][0])) / k
    ragged = noise(t.p * np.array((1, 0.35, 1), np.float32), 7, 4, 71) - 0.5
    s = t["pod scoop"]
    m.darken(t, s, 20 * step(-0.30, -0.58, v[s] + 0.30 * ragged[s]) + 9 * step(0.52, 0.66, v[s] + 0.12 * ragged[s]))
    s = t["hull"]
    m.darken(t, s, 20 * step(-2.45, -2.90, y[s] + 0.30 * ragged[s]))
    s = t["nose"]
    mouth = 2.690 + 0.50 * (z[s] - 0.530) - y[s]
    m.darken(t, s, 14 * step(0.16, 0.0, mouth + 0.10 * ragged[s]) * step(0.86, 0.70, z[s]))


def wear(t):
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    for i, (part, low, k) in enumerate((("nose", step(0.95, 0.55, z), 0.9), ("hull", step(1.0, 0.5, z), 1.0), ("wing", 0.6 + 0 * z, 0.9), ("pod", step(1.25, 0.95, z), 0.8), ("scoop", step(1.0, 0.7, z), 1.0),
                                        ("box ramp", step(0.6, 0.2, z), 1.0), ("panel", 0.5 + 0 * z, 0.7))):
        s = t[part]
        hull_wear(t, s, 200 + 30 * i, np.clip(low[s], 0, 1), 0.65 * k)
    steep = np.abs(t.n[:, 2]) < 0.45
    for i, (part, under, k, long) in enumerate((("nose", 1.10 - z, 0.45, 0.30), ("hull", 1.05 - z, 0.45, 0.35), ("pod", 1.32 - z, 0.40, 0.26), ("scoop", 1.02 - z, 0.40, 0.20), ("box", 0.70 - z, 0.45, 0.30), ("mid", 1.18 - z, 0.40, 0.30))):
        s = t[part] & steep
        rain_runs(t, s, np.maximum(under[s], 0), k, 340 + 4 * i, long)
    for i, (part, streak, dark) in enumerate((("mid", 0.4, 0.25), ("steel", 0.4, 0.3), ("door", 0.5, 0.3), ("nozzle", 0.4, 0.5))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


def paint(t, variant):
    dress(t, layout, "nose hull wing pod scoop box panel ramp skid thruster lip", "steel mid door nozzle", TONES, wear, soil, calm_part="glass")
