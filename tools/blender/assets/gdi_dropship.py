"""GDI dropship, 5.7 m long and 3.1 m wide. Front is +Y.

Shapes after Westwood's renders of it: whale-like nose with a raked, open mouth, a flat spine with windscreen and side
windows, bulging cheeks with an intake each; a neck of sleeves, a slab-sided grey middle, a drooping tail; four LARGE engine
nacelles on thick arms, each with a tall intake slot above a wide round scoop; the armoured container CP 034 under it, on which
it stands. Length, plan and team areas (the panels over the doors) after the original voxel model (DSHP, 0.059 m per voxel);
nacelles and arms clearly larger than there, as in the renders: each front one is almost a third of the ship long."""
import math

NAME = "gdi_dropship"
FOLDER, ART = "aircraft/gdi", "aircraft/gdi_dropship_art.tres"
SIZE = 1024
GRADE = (4.5, 0.85, 1.06)  # see paint_lib.grade
SHARP = 34
PARTS = ["hull", "nose", "box", "wing", "team", "mid", "steel", "dark", "door", "glass", "lip", "duct", "jet", "skid", "ramp", "lamp", "red", "green", "white"]
BEVEL = 0.012
# name: (x, y, z of the arm's end, size)
PODS = {"fl": (-1.21, 1.290, 1.130, 1.24), "fr": (1.21, 1.290, 1.130, 1.24), "rl": (-1.21, -0.880, 1.120, 1.15), "rr": (1.21, -0.880, 1.120, 1.15)}


# --- helpers for shapes

def ring(y, half, rake=0.0, z0=0.0):
    """Mirrored outline for a loft towards +Y; half: (x, z) on the right side from the bottom up. rake: metres forward per metre up."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y + rake * (z - z0), z) for x, z in pts]


def block(b, rows, part, cut=0.03, **kw):
    """Loft towards +Y through rectangles with cut corners: (y, x middle, z middle, half width, half height[, cut])."""
    from asset_lib import rect_y

    b.loft([rect_y(cx, y, cz, hx, hz, (c or [cut])[0]) for y, cx, cz, hx, hz, *c in rows], part, **kw)


def round_y(y, cx, cz, hx, hz, n=10, power=2.8, rake=0.0):
    """Rounded outline for a loft towards +Y."""
    out = []
    for i in range(n):
        a = math.tau * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        dz = hz * math.copysign(abs(s) ** (2 / power), s)
        out.append((cx - hx * math.copysign(abs(c) ** (2 / power), c), y + rake * dz, cz + dz))
    return out


def bulb(b, at, r, part, out=(0, 0, 1), base="dark"):
    """Small lamp on a socket; out: direction it stands out to."""
    from mathutils import Vector

    turn = Vector((0, 0, 1)).rotation_difference(Vector(out)).to_euler()
    with b.at(loc=at, rot=[math.degrees(a) for a in turn]):
        b.lathe((0, 0, 0), [(r * 1.35, -r, base), (r * 1.15, r * 0.25, part), (r * 0.8, r * 0.9, part), (0, r * 1.15, part)], 6)


# --- helpers for paint

def outline(u, v, cu, cv, hu, hv, r=0.02, width=0.006):
    """Closed outline with round corners, the seam of a hatch."""
    import numpy as np
    from paint_lib import step

    d = np.hypot(np.maximum(np.abs(u - cu) - hu + r, 0), np.maximum(np.abs(v - cv) - hv + r, 0)) - r
    return step(width, width * 0.4, np.abs(d))


def darken(t, sel, mask, amount=0.65, depth=0.003):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def print_on(t, sel, mask, colour=(34, 28, 22), amount=0.92):
    from paint_lib import mix, noise, rgb

    worn = noise(t.p[sel], 26, 3, 41) < 0.76
    t.col[sel] = mix(t.col[sel], rgb(*colour), amount * mask * worn)


def warning(t, sel, u, mask, width=0.065):
    """Black and yellow stripes along u where the mask is set."""
    import numpy as np
    from paint_lib import noise, rgb

    worn = noise(t.p[sel], 26, 3, 43) < 0.76
    c = np.where(((u / width) % 1 < 0.5)[:, None], rgb(214, 170, 34), rgb(24, 22, 20))
    t.col[sel] = np.where((mask & worn)[:, None], c, t.col[sel])


def mustard(t, sel, colour=(178, 128, 52), streak=1.0, scale=1.0, dark=0.0):
    """GDI's paint as in Westwood's renders: deep mustard, rain and soot in streaks down the sides, pale worn edges."""
    from paint_lib import armour, mix, noise, rgb, step

    base = rgb(*colour)
    armour(t, sel, base, 0.35, dirt=0.25, scale=0.8 * scale)
    q, n = t.p[sel], t.n[sel]
    upright = step(0.92, 0.45, abs(n[:, 2]))
    run, pale = runs(q, n, 24 * scale, 88), runs(q, n, 19 * scale, 61)
    c = t.col[sel]
    c = mix(c, base * rgb(118, 100, 84), 0.42 * streak * upright * step(0.56, 0.72, run) * (0.35 + 0.65 * step(0.35, 0.65, noise(q, 3.0 * scale, 3, 93))))
    c = mix(c, (base * 1.32 + rgb(16, 16, 12)).clip(0, 1), 0.12 * streak * upright * step(0.52, 0.72, pale))
    c = mix(c, (base * 1.5).clip(0, 1), 0.40 * t.edge[sel] * step(0.35, 0.6, noise(q, 16, 3, 66)))
    c = mix(c, base * rgb(92, 78, 66), 0.45 * step(0.80, 0.35, t.ao[sel]))
    t.col[sel] = c * (1 - dark)


def weathered(t, sel, colour=None, axis=1, scale=1.0, amount=1.0):
    """Old paint as in Westwood's renders: rain and dirt in upright streaks over the full height of every plate, pale rubbed
    edges, grime in every corner. Without a colour: the same dirt on the owner's paint. axis: the long axis of the vehicle;
    streaks on the roof run across it, so that they go on down the sides."""
    import numpy as np
    from paint_lib import armour, mix, noise, rgb, step, team_paint

    q, n = t.p[sel], t.n[sel]
    if colour is None:
        team_paint(t, sel, 0.82, 0.93)
    else:
        base = rgb(*colour)
        armour(t, sel, base, 0.5, dirt=0.0, scale=0.8)
    roof = step(0.55, 0.95, abs(n[:, 2]))
    wide, thin, pale = runs(q, n, 5.0 * scale, 31, axis), runs(q, n, 19 * scale, 35, axis), runs(q, n, 11 * scale, 39, axis)
    zone = 0.40 + 0.60 * step(0.38, 0.60, noise(q, 2.2 * scale, 3, 43))
    dirt = amount * (1 - (0.35 if colour is None else 0.58) * roof) * zone * np.maximum(step(0.46, 0.66, 0.5 * wide + 0.5 * thin), 0.55 * step(0.52, 0.66, thin))
    worn = (1 - 0.4 * roof) * step(0.50, 0.68, pale) * (1 - dirt)
    grime = amount * step(0.86, 0.30, t.ao[sel])
    edge = t.edge[sel] * step(0.28, 0.52, noise(q, 9, 3, 47))
    c = t.col[sel]
    if colour is None:
        c = c * (1 - 0.50 * dirt)[:, None] * (1 + 0.12 * worn)[:, None]
        c = mix(c, rgb(74, 60, 40) * 0.8, 0.35 * dirt)
        c = mix(c, rgb(46, 38, 28), 0.60 * grime)
        t.team[sel] *= 1 - 0.30 * dirt - 0.45 * grime
        c = mix(c, np.minimum(c * 1.30, 1), 0.55 * edge)
    else:
        c = mix(c, base * rgb(92, 82, 70), 0.80 * dirt)
        c = mix(c, (base * 1.18 + rgb(26, 26, 24)).clip(0, 1), 0.45 * worn)
        c = mix(c, base * rgb(62, 52, 42), 0.70 * grime)
        c = mix(c, (base * 1.35 + rgb(40, 40, 36)).clip(0, 1), 0.65 * edge)
    t.col[sel] = c
    t.rough[sel] = np.minimum(t.rough[sel] + 0.18 * dirt, 1)


def soot(t, sel, mask, amount=0.8):
    """Black dust, ragged at its rim."""
    from paint_lib import mix, noise, rgb

    m = (mask * (0.55 + 0.9 * noise(t.p[sel], 9, 3, 51))).clip(0, 1) * amount
    t.col[sel] = mix(t.col[sel], rgb(26, 23, 20), m)
    t.team[sel] *= 1 - 0.8 * m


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
    dice, hidden = random.Random(1), []
    for f in b.bm.faces:
        vs, spots = [v.co for v in f.verts], []
        middle = f.calc_center_median()
        for p, q in zip(vs, vs[1:] + vs[:1]):
            for _ in range(min(6 + int((p - middle).cross(q - middle).length / 0.004), 60)):
                u, w = sorted((dice.random(), dice.random()))
                spots.append(middle * u + p * (w - u) + q * (1 - w) + f.normal * 0.0015)
        ways = [d for d in rays if d.dot(f.normal) > 0.03]
        if not any(tree.ray_cast(p, d)[0] is None for d in ways for p in spots):
            hidden.append(f)
    bmesh.ops.delete(b.bm, geom=hidden, context="FACES")


def runs(q, n, freq, seed, axis=None):
    """Streaks that follow the water down each surface, 0..1."""
    from paint_lib import mix, noise

    if axis is not None:  # upright on every side, across the roof
        front = ((abs(n[:, axis]) > 0.7) & (abs(n[:, 2]) < 0.55)).astype(q.dtype)  # bevels go with the roof
        long = [0.4, 0.4, 0.4]
        long[axis] = freq
        return mix(noise(q, tuple(long), 3, seed), noise(q, (0.4, freq, 0.4) if axis == 0 else (freq, 0.4, 0.4), 3, seed + 1), front)
    front = (abs(n[:, 1]) > 0.7).astype(q.dtype)
    return mix(noise(q, (0.4, freq, 0.4), 2, seed), noise(q, (freq, 0.4, 0.4), 2, seed + 1), front)


def chevron(t, sel, u, v, size, colour=(172, 26, 18)):
    """Red arrow head pointing to -u around (0, 0) with white letters' worth of wear, the mark at every intake."""
    import numpy as np
    from paint_lib import mix, rgb, step

    a = np.abs(v)
    m = step(0.20 * size, 0.17 * size, np.abs(u + 0.5 * size - 0.85 * a)) * step(size, 0.96 * size, a)
    t.col[sel] = mix(t.col[sel], rgb(*colour), 0.95 * m)


def signals(t, more=()):
    """Lamps: red left, green right, white behind, warm headlights; more: {part: (colour, light)}."""
    from paint_lib import rgb

    table = {"lamp": ((255, 252, 236), (255, 246, 214)), "red": ((210, 30, 20), (255, 40, 24)), "green": ((30, 190, 70), (40, 255, 90)), "white": ((250, 250, 250), (255, 255, 255)), **dict(more)}
    for name, (colour, glow) in table.items():
        if name in t.ids:
            s = t[name]
            t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(*colour), rgb(*glow), 0.25, 0.0


def emblem(t, sel, u, v, amount=0.92, dark=(52, 42, 30), light=(224, 214, 190)):
    """GDI's sign in dark and light at u, v (0..1)."""
    from paint_lib import gdi_disc, gdi_emblem, stamp

    print_on(t, sel, stamp(gdi_disc(), u, v), dark, amount)
    print_on(t, sel, stamp(gdi_emblem(), u, v), light, amount)


# --- the ship

def fuselage(b):
    def skin(y, w, low, top, sp=0.15, sh=0.80, rake=0.0, end=9.0):
        """Belly, chine, widest line, shoulder, flat spine."""
        h = top - low
        return [(px, min(py, end), pz) for px, py, pz in ring(y, [(w * 0.52, low), (w * 0.90, low + 0.20 * h), (w, low + 0.42 * h), (w * sh, low + 0.78 * h), (sp, top)], rake, low)]

    # Nose: the top line falls in one long curve to a beak that hangs over the mouth.
    b.loft([skin(1.400, 0.500, 0.400, 1.230), skin(1.900, 0.510, 0.420, 1.215), skin(2.250, 0.460, 0.440, 1.110), skin(2.330, 0.400, 0.460, 0.985, 0.14, 0.86, 0.48),
            skin(2.400, 0.315, 0.500, 0.838, 0.150, 0.84, 1.50, 2.780), skin(2.446, 0.275, 0.532, 0.775, 0.13, 0.84, 1.50, 2.784), skin(2.200, 0.220, 0.590, 0.780, 0.10, 0.90, 0.50)],
           ["nose"] * 4 + ["lip", "duct"], top="duct", floor=False)
    # Neck: two sleeves, each a little narrower.
    b.loft([skin(1.150, 0.455, 0.440, 1.195), skin(1.420, 0.470, 0.430, 1.205)], "hull", floor=False, cap=False)
    b.loft([skin(0.820, 0.420, 0.500, 1.165), skin(1.170, 0.432, 0.480, 1.175)], "wing", floor=False, cap=False)
    # Spine from the windscreen back over the neck.
    def spine(y, w, z0, z1, c=0.058):
        return ring(y, [(w + 0.012, z0), (w, z1 - c), (w - c, z1)])
    b.loft([spine(1.050, 0.150, 1.10, 1.265), spine(1.900, 0.165, 1.12, 1.305), spine(2.060, 0.160, 1.10, 1.270), spine(2.200, 0.152, 1.04, 1.200)], "nose", floor=True, cap=False)
    b.loft([spine(2.200, 0.150, 1.04, 1.194), spine(2.480, 0.132, 0.95, 1.052)], "glass", floor=False, cap=False)
    b.loft([spine(2.478, 0.138, 0.93, 1.066), spine(2.560, 0.128, 0.92, 1.022), spine(2.700, 0.108, 0.80, 0.930)], "nose")
    # Slab-sided grey middle and its roof plate.
    b.loft([ring(-1.280, [(0.360, 0.66), (0.360, 0.96), (0.300, 1.200)]), ring(0.860, [(0.360, 0.66), (0.360, 0.96), (0.300, 1.200)])], "mid", floor=False, cap=False)
    b.loft([ring(-0.080, [(0.340, 1.14), (0.340, 1.255), (0.280, 1.295)]), ring(0.880, [(0.340, 1.14), (0.340, 1.255), (0.280, 1.295)])], "steel")
    b.box((0, -0.330, 1.225), (0.46, 0.34, 0.085), "mid", taper=0.030)
    # Tail: collar, then three overlapping sleeves that hang down to a flat, raked end.
    b.loft([skin(-1.420, 0.500, 0.520, 1.260, 0.20), skin(-1.180, 0.500, 0.560, 1.260, 0.20)], "wing")
    b.loft([skin(-1.920, 0.460, 0.350, 1.195, 0.19), skin(-1.400, 0.480, 0.480, 1.240, 0.19)], "hull", floor=True, cap=False)
    b.loft([skin(-2.380, 0.390, 0.260, 1.055, 0.18), skin(-1.900, 0.435, 0.370, 1.170, 0.18)], "hull", floor=True, cap=False)
    b.loft([skin(-2.800, 0.255, 0.225, 0.690, 0.13, rake=0.25), skin(-2.740, 0.300, 0.205, 0.750, 0.14, rake=0.25), skin(-2.360, 0.365, 0.280, 1.025, 0.17)], ["steel", "hull"], floor=True, cap=False)
    b.box((0, -1.640, 1.235), (0.22, 0.28, 0.090), "steel", taper=0.03)
    b.box((0, -2.060, 1.135), (0.24, 0.26, 0.090), "mid", taper=0.03)
    # Antennae.
    for x in (-0.06, 0.06):
        b.tube([(x, 1.10, 1.25), (x, 1.02, 1.47)], [0.012, 0.005], 4, "dark")


def side(b):
    # Cheek: long bulge with a raked intake in front.
    block(b, [(1.180, 0.400, 0.700, 0.030, 0.080, 0.02), (1.480, 0.450, 0.705, 0.110, 0.150, 0.05), (1.900, 0.445, 0.710, 0.140, 0.165, 0.06), (2.260, 0.390, 0.700, 0.125, 0.140, 0.05),
              (2.275, 0.385, 0.700, 0.095, 0.110, 0.04), (2.080, 0.400, 0.700, 0.085, 0.095, 0.03)], ["nose", "nose", "nose", "lip", "duct"], top="duct", floor=False)
    bulb(b, (0.235, 2.415, 0.515), 0.034, "lamp", (0.15, 1, -0.2))
    # Panel in the owner's colour over the doors.
    b.loft([[(0.600, y, 0.780), (0.340, y, 0.760), (0.310, y, 1.110), (0.380, y, 1.110), (0.560, y, 0.900)] for y in (-0.660, 0.420)], "team")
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
                b.loft([[(reach - 0.05 * k, y0, z + 0.046), (reach - 0.05 * k, y0, z + 0.010), (0.400, y0, z - 0.020), (0.400, y0, z + 0.075)] for y0, k in ((-0.400, 1), (-0.300, 0), (0.300, 0), (0.400, 1))], "steel")
            b.loft([[(0.580, y0, 0.790), (0.780 - 0.12 * k, y0, 0.690), (0.750 - 0.12 * k, y0, 0.625), (0.400, y0, 0.610), (0.400, y0, 0.760)] for y0, k in ((-0.600, 1), (-0.420, 0), (0.380, 0), (0.560, 1))], "door")
            for y in (-0.420, 0.420):
                b.tube([(0.500, y, 0.270), (0.640, y * 0.93, 0.620)], 0.022, 5, "steel", cap=False)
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
        b.loft([cut(0.42, 0.290, 0.100, -0.085), cut(0.640, 0.275, 0.098, -0.125), cut(0.860, 0.265, 0.098, -0.105), cut(abs(x) - 0.08, 0.255, 0.098, -0.020)], "wing", floor=False, cap=False)
        b.loft([cut(abs(x) - 0.300 * k, 0.300, 0.122, -0.095), cut(abs(x) - 0.200 * k, 0.300, 0.122, -0.055)], "steel", floor=True, cap=True)


def pod(b, k, front):
    """Nacelle round the end of the arm: tall intake slot, wide round scoop hanging under it, both running into one nozzle."""
    with b.at(scale=k):
        # Upper body with the slot; its front leans forward at the top.
        block(b, [(-0.560, 0, 0.055, 0.135, 0.105, 0.04), (-0.250, 0, 0.080, 0.170, 0.165, 0.055), (0.180, 0, 0.085, 0.180, 0.190, 0.06), (0.500, 0, 0.055, 0.178, 0.225, 0.06),
                  (0.640, 0, 0.035, 0.170, 0.245, 0.06), (0.655, 0, 0.035, 0.132, 0.207, 0.045), (0.400, 0, 0.040, 0.120, 0.180, 0.04)], ["hull", "hull", "hull", "hull", "lip", "duct"], top="duct", floor=False)
        # Scoop.
        b.loft([round_y(-0.520, 0, -0.010, 0.130, 0.080), round_y(-0.280, 0, -0.120, 0.205, 0.190), round_y(0.090, 0, -0.195, 0.252, 0.226), round_y(0.380, 0, -0.205, 0.228, 0.195, rake=0.35),
                round_y(0.385, 0, -0.205, 0.188, 0.155, rake=0.35), round_y(0.120, 0, -0.195, 0.165, 0.135)], ["nose", "nose", "nose", "lip", "duct"], top="duct", floor=False)
        # Nozzle: flat block with a glowing slit.
        block(b, [(-0.620, 0, 0.045, 0.098, 0.064, 0.02), (-0.700, 0, 0.045, 0.108, 0.074, 0.02), (-0.705, 0, 0.045, 0.138, 0.104, 0.03), (-0.530, 0, 0.055, 0.152, 0.122, 0.04)],
              ["dark", "steel", "steel"], floor=False, cap=False)
        b.face([b.bm.verts.new(v) for v in ((-0.098, -0.622, -0.019), (0.098, -0.622, -0.019), (0.098, -0.622, 0.109), (-0.098, -0.622, 0.109))], "jet")
        # Rounded back in the owner's colour, set into the roof.
        b.loft([ring(-0.200, [(0.120, 0.200), (0.118, 0.262), (0.085, 0.280)]), ring(0.180, [(0.130, 0.220), (0.128, 0.292), (0.092, 0.310)]), ring(0.420, [(0.125, 0.220), (0.122, 0.288), (0.088, 0.305)])], "team")
        # Steering jets on both sides below the nozzle.
        for s in (-1, 1):
            b.box((s * 0.120, -0.420, -0.060), (0.110, 0.220, 0.075), "ramp", floor=False, taper=0.012)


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
        with b.at(loc=(x, -2.735, 0.470), rot=(76, 0, 0)):
            b.lathe((0, 0, 0), [(0.095, 0, "steel"), (0.088, 0.075, "steel"), (0.070, 0.075, "dark"), (0.062, 0.030, "jet"), (0, 0.030, "jet")], 10)
    for name, (x, y, z, k) in PODS.items():
        b.bone = f"pod_{name}"
        with b.at(loc=(x, y, z)):
            pod(b, k, name[0] == "f")
            if name[0] == "f":
                bulb(b, (math.copysign(0.182, x), 0.10, 0.10), 0.028, "green" if x > 0 else "red", (math.copysign(1, x), 0, 0.3))
    b.bone = "beacon"
    bulb(b, (0, -0.330, 1.275), 0.028, "red")
    bulb(b, (0, -2.600, 0.900), 0.024, "white", (0, -0.6, 1))
    visible(b)


JOINTS = {"hull": (None, (0, 0, 0.8)), "beacon": ("hull", (0, -0.33, 1.265)), **{f"pod_{n}": ("hull", (x, y, z)) for n, (x, y, z, k) in PODS.items()}}


def pose(t, tilt, sway):
    a = math.tau * t
    out = {f"pod_{n}": ((0, 0, 0), (tilt + sway * math.sin(a + i * 1.6), 0, 0)) for i, n in enumerate(PODS)}
    on = (2 * t) % 1 < 0.14
    out["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if on else (0.02, 0.02, 0.02))
    return out


def idle(t):
    return pose(t, 0.0, 1.2)


def move(t):
    a = math.tau * t
    return {**pose(t, -7.0, 1.6), "hull": ((0, 0, 0.018 * math.sin(a)), (-1.6 + 0.4 * math.sin(a + 1), 0.7 * math.sin(a), 0))}


CLIPS = {"idle": (4.0, idle), "move": (3.0, move)}


def paint(t, variant):
    from paint_lib import armour, line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side = np.abs(x), np.sign(x)
    pods = ax > 0.80
    # Plates in different tones: pale nose, mustard hull, brown sleeves.
    weathered(t, t["nose"], (168, 138, 78))
    weathered(t, t["hull"], (150, 120, 62))
    weathered(t, t["wing"], (110, 92, 56))
    weathered(t, t["box"], (150, 116, 58))
    weathered(t, t["nose"] & pods, (134, 108, 58))
    weathered(t, t["team"])
    for part, colour in (("mid", (92, 91, 88)), ("steel", (122, 120, 114)), ("door", (106, 104, 97)), ("skid", (84, 76, 64))):
        s = t[part]
        armour(t, s, rgb(*colour), 0.5, 0.4, 0.7)
        t.col[s] *= (1 - 0.45 * step(0.47, 0.66, runs(p[s], n[s], 9, 90, 1)) * (0.5 + 0.5 * step(0.9, 0.4, np.abs(n[s, 2]))))[:, None]
    metal(t, t["dark"], rgb(46, 44, 42), 0.6, 0.6, 0.4)
    metal(t, t["lip"], rgb(62, 56, 46), 1.2, 0.5, 0.5)
    metal(t, t["duct"], rgb(20, 20, 21), 0.3, 0.8, 0.3)
    s = t["duct"] & pods
    t.col[s] *= 0.8

    # Windows: windscreen with two bars, dark slits in both sides of the spine.
    s = t["glass"]
    t.col[s], t.rough[s], t.metal[s] = mix(rgb(8, 11, 14), rgb(44, 56, 64), step(1.05, 1.19, z[s])), 0.10, 0.0
    bar = np.maximum(step(0.008, 0.005, np.abs(ax[s] - 0.050)), step(0.010, 0.006, 0.128 - ax[s]) * (n[s, 2] > 0.5))
    t.col[s] = mix(t.col[s], rgb(108, 88, 54), bar)
    # Row of panes in the cut edge of the spine, two more ahead of the windscreen.
    s = t["nose"] & (ax > 0.06) & (ax < np.where(y > 2.3, 0.126, 0.19)) & (np.abs(n[:, 0]) > 0.35) & (n[:, 2] > 0.25) & (y > 1.05)
    top = np.interp(y[s], (1.05, 1.90, 2.06, 2.20, 2.478, 2.56, 2.70), (1.265, 1.305, 1.270, 1.200, 1.066, 1.022, 0.930))
    slit = np.zeros(s.sum(), np.float32)
    for v, h in ((1.50, 0.043), (1.61, 0.043), (1.72, 0.043), (1.83, 0.043), (1.94, 0.043), (2.05, 0.043), (2.150, 0.036), (2.555, 0.030), (2.635, 0.030)):
        slit = np.maximum(slit, step(0.008, 0.0, np.maximum(np.abs(y[s] - v) - h, np.abs(z[s] - top + 0.029) - 0.019)))
    t.col[s] = mix(t.col[s], rgb(10, 13, 16), slit)
    t.rough[s] = mix(t.rough[s], 0.15, slit)
    # Nose: seam round the head, badge ahead, number behind it on both sides.
    s = t["nose"] & ~pods & (np.abs(n[:, 1]) < 0.75) & (z < 1.12)
    darken(t, s, step(0.015, 0.007, np.abs(y[s] - 2.330 + 0.25 * (z[s] - 0.8))), 0.70, 0.006)
    s = t["nose"] & ~pods & (n[:, 2] > 0.15) & (z > 0.84) & (z < 1.20) & (np.abs(n[:, 0]) > 0.25)
    emblem(t, s, side[s] * (y[s] - 2.140) / 0.250 + 0.5, (z[s] - 0.990) / 0.200 + 0.5)
    print_on(t, s, stamp(text_mask("503"), side[s] * (y[s] - 1.785) / 0.270 + 0.5, (z[s] - 0.945) / 0.120), (232, 224, 200), 0.80)
    # Red marks at every intake.
    s = t["nose"] & ~pods & (ax > 0.44) & (y > 1.8) & (np.abs(n[:, 0]) > 0.6)
    chevron(t, s, y[s] - 2.130, z[s] - 0.705, 0.105)
    s = t["hull"] & pods & (np.abs(n[:, 0]) > 0.7)
    for cy, k, cz in ((1.290, 1.24, 1.130), (-0.880, 1.15, 1.120)):
        near = s & (np.abs(y - cy) < 0.80 * k)
        v, w = (y[near] - cy) / k, (z[near] - cz) / k
        chevron(t, near, v - 0.500, w - 0.065, 0.150)
        darken(t, near, step(0.009, 0.005, np.abs(v + 0.250)), 0.65, 0.005)
        near = t["nose"] & pods & (np.abs(y - cy) < 0.80 * k)
        darken(t, near, step(0.010, 0.006, np.abs((y[near] - cy) / k - 0.020)), 0.60, 0.005)
    # Panels over the doors: outline and name of the owner.
    s = t["team"] & ~pods & (np.abs(n[:, 0]) > 0.3)
    print_on(t, s, stamp(text_mask("GDI"), side[s] * (y[s] + 0.120) / 0.420 + 0.5, (z[s] - 0.910) / 0.150), (34, 30, 26))
    darken(t, s, outline(y[s], z[s], -0.120, 0.985, 0.480, 0.105, 0.03, 0.010), 0.55)
    # Roof plate: two hatches, slots between.
    s = t["steel"] & (n[:, 2] > 0.7) & (y > -0.1) & (y < 0.9) & (z > 1.27)
    darken(t, s, np.maximum(outline(x[s], y[s], 0, 0.650, 0.200, 0.150, 0.03, 0.011), outline(x[s], y[s], 0, 0.130, 0.200, 0.130, 0.03, 0.011)), 0.65)
    darken(t, s, line(x[s], 0.050, 0.020) * step(0.19, 0.18, ax[s]) * step(0.050, 0.044, np.abs(y[s] - 0.380)), 0.85, 0.008)
    s = t["mid"] & (np.abs(n[:, 0]) > 0.7) & (np.abs(y) < 1.2) & (z > 0.9)
    # Spars: stripe where nobody steps.
    s = t["steel"] & (ax > 0.60) & (z > 1.0) & (n[:, 2] > 0.6)
    warning(t, s, x[s] + y[s], (np.abs(np.where(y[s] > 0, y[s] - 1.29, y[s] + 0.88)) < 0.24), 0.11)
    # Container: CP 034, emblem on the other end of each side, stripes on runners and ramp, mud below.
    s = t["box"] & (np.abs(n[:, 0]) > 0.5)
    print_on(t, s, stamp(text_mask("CP 034"), side[s] * (y[s] - 0.840) / 0.560 + 0.5, (z[s] - 0.480) / 0.150), (232, 224, 200), 0.88)
    emblem(t, s, side[s] * (y[s] + 0.840) / 0.200 + 0.5, (z[s] - 0.575) / 0.185 + 0.5)
    s = t["skid"] & (np.abs(n[:, 2]) < 0.9)
    warning(t, s, y[s] + ax[s] + z[s], (z[s] < 0.072) & (z[s] > 0.010), 0.17)
    weathered(t, t["ramp"], (140, 108, 54))
    t.col[t["ramp"] & pods] = rgb(104, 54, 34) * (0.8 + 0.4 * noise(p[t["ramp"] & pods], 14, 3, 9))[:, None]
    s = t["ramp"] & ~pods & (n[:, 1] < -0.3)
    darken(t, s, outline(x[s], z[s], 0, 0.420, 0.235, 0.215, 0.03, 0.011), 0.7)
    warning(t, s, x[s] + z[s], (z[s] < 0.215) & (z[s] > 0.150), 0.13)
    s = t["door"]
    darken(t, s, np.maximum(step(0.011, 0.006, np.abs(y[s])), step(0.011, 0.006, np.abs(z[s] - 0.260)) * (ax[s] < 0.49)), 0.65, 0.005)
    s = t["box skid door ramp steel dark"] & (z < 0.45)
    mud = step(0.32, 0.06, z[s] + 0.26 * (noise(p[s], 7, 4, 71) - 0.5))
    t.col[s] = mix(t.col[s], rgb(108, 86, 58) * (0.7 + 0.6 * noise(p[s], 22, 3, 72))[:, None], 0.70 * mud)
    t.rough[s] = np.maximum(t.rough[s], 0.92 * mud)
    # Shadow and soot under the hull, heat round the nozzles.
    s = t["nose hull"] & ~pods & (n[:, 2] < -0.1)
    t.col[s] *= 0.72
    long = np.where(y > 0, (y - 1.29) / 1.24, (y + 0.88) / 1.15)
    s = t["hull nose steel team"] & pods
    soot(t, s, np.maximum(step(-0.18, -0.52, long[s]), 0.75 * step(0.50, 0.66, long[s])))
    s = t["hull steel"] & ~pods
    soot(t, s, step(-2.35, -2.80, y[s]))
    s = t["nose"] & ~pods
    mouth = 2.400 + 1.50 * (z[s] - 0.500) - y[s]
    cheek = step(0.455, 0.490, ax[s]) * step(2.08, 2.26, y[s])
    soot(t, s, np.maximum(0.9 * step(0.15, 0.0, mouth) * step(0.86, 0.70, z[s]), 0.7 * cheek))
    signals(t, {"jet": ((190, 120, 70), (255, 138, 44))})
