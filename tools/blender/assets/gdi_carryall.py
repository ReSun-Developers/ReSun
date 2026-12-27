"""Orca Carryall, 3.1 m long and 2.3 m wide. Front is +Y.

Shapes after Westwood's renders (ca_01 to ca_05): spine arched like a whale's back, bulbous cabin with a dark blunt nose and a
round open chin, four deep fans with ribs (the front pair on broad stubs, the rear pair on tubes), shells with intakes and three
exhaust elbows on each side of the spine, a big round-ended fin with a fan across it over a deep tail block, grapple of a
fluted dark cone and four jointed claws, legs with flat shoes. Size and team areas (shells) after the voxel model (TRNSPORT,
0.059 m per voxel). The cargo hangs under the cone: free between the claws from x = -0.50 to 0.50, below z = 0.40, along y from
-0.70 to 0.55. The other models of this round import the small shapes and the paint from here."""
import math

NAME = "gdi_carryall"
FOLDER = "aircraft/gdi"
ART = "aircraft/gdi_carryall_art.tres"
SIZE = 1024
GRADE = (3, 0.85, 1.06)  # see paint_lib.grade
PARTS = ["hull", "cabin", "nose", "chin", "belly", "team", "steel", "dark", "lip", "duct", "blade", "hub", "cone", "arm", "ram",
         "pipe", "hot", "jack", "shoe", "rib", "ring", "lamp", "red", "green", "white"]
BEVEL = 0.008
FANS = {"fl": (-0.720, 0.700, 0.800), "fr": (0.720, 0.700, 0.800), "rl": (-0.770, -1.085, 0.720), "rr": (0.770, -1.085, 0.720)}
FAN_R, TAIL_FAN, TAIL_R = 0.320, (0, -1.345, 0.965), 0.150
FIN = 0.095  # half thickness of the fin
MID = -0.080  # middle of the grapple along the body
CLAWS = (35, 145, 215, 325)


# --- small shapes shared by the models of this round

def ring(y, half):
    """Mirrored outline for a loft towards +Y; half: (x, z) on the right side from the bottom up."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y, z) for x, z in pts]


def block(b, rows, part, cut=0.03, **kw):
    """Loft towards +Y through rectangles with cut corners: (y, x middle, z middle, half width, half height[, cut])."""
    from asset_lib import rect_y

    b.loft([rect_y(cx, y, cz, hx, hz, (c or [cut])[0]) for y, cx, cz, hx, hz, *c in rows], part, **kw)


def rect_x(x, cy, cz, hy, hz, cut=0.02):
    """Outline for a loft towards +X."""
    from asset_lib import rect

    return [(x, u, v) for u, v, _ in rect(cy, cz, 0, hy, hz, cut)]


def duct(b, r, low, high, segs=16, floor=0.35, shell="hull", flare=0.94):
    """Fan housing around the origin: outer wall, lip, throat, dark bottom under the blades. Open below."""
    h = high - low
    b.lathe((0, 0, 0), [(r * flare, low, shell), (r, high - 0.16 * h, "lip"), (r * 0.965, high, "lip"),
                        (r * 0.86, high - 0.06 * h, "duct"), (r * 0.80, low + floor * h, "duct"), (0, low + floor * h, "duct")], segs)


def blades(b, r, z, count, pitch=0.30, hub=0.24, height=0.06):
    """Turning part around the origin: twisted blades and a cone in the middle."""
    r *= 0.835
    for k in range(count):
        a, w = math.tau * k / count, math.pi / count * 0.62
        pts = []
        for rad, turn, rise in ((hub * r * 0.9, -w * 1.5, -1), (r, -w, -0.55), (r, w, 0.55), (hub * r * 0.9, w * 1.5, 1)):
            pts.append((rad * math.cos(a + turn), rad * math.sin(a + turn), z + rise * pitch * r * 0.22))
        b.face([b.bm.verts.new(p) for p in pts], "blade")
    b.lathe((0, 0, z), [(hub * r, -height * 0.5, "hub"), (hub * r, height * 0.35, "hub"), (hub * r * 0.62, height, "hub"), (0, height * 1.1, "hub")], 6)


def bulb(b, at, r, part, out=(0, 0, 1), base="dark"):
    """Small lamp on a socket; out: direction it stands out to."""
    from mathutils import Vector

    turn = Vector((0, 0, 1)).rotation_difference(Vector(out)).to_euler()
    with b.at(loc=at, rot=[math.degrees(a) for a in turn]):
        b.lathe((0, 0, 0), [(r * 1.35, -r, base), (r * 1.25, r * 0.25, base), (r, r * 0.25, part), (0, r * 1.15, part)], 6)


def drum(b, at, r, half, part, segs=8, axis="x"):
    """Joint: a short round bolt across the axis."""
    d = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    b.tube([[c - e * half for c, e in zip(at, d)], [c + e * half for c, e in zip(at, d)]], r, segs, part, cap=True)


def spin(t, turns):
    return ((0, 0, 0), (0, 0, 360 * turns * t))


# --- the carryall

def cabin(b):
    b.loft([ring(0.470, [(0.100, 0.560), (0.165, 0.610), (0.180, 0.730), (0.130, 0.850), (0.060, 0.895)]),
            ring(0.700, [(0.125, 0.400), (0.245, 0.500), (0.265, 0.700), (0.200, 0.850), (0.095, 0.915)]),
            ring(1.080, [(0.135, 0.360), (0.255, 0.460), (0.275, 0.670), (0.205, 0.820), (0.110, 0.880)]),
            ring(1.375, [(0.110, 0.375), (0.215, 0.445), (0.232, 0.605), (0.178, 0.690), (0.100, 0.712)])], "cabin", floor=False, cap=False)
    b.loft([ring(1.368, [(0.115, 0.400), (0.224, 0.452), (0.242, 0.608), (0.186, 0.702), (0.102, 0.728)]),
            ring(1.440, [(0.112, 0.405), (0.214, 0.455), (0.230, 0.595), (0.176, 0.690), (0.098, 0.714)]),
            ring(1.545, [(0.080, 0.450), (0.150, 0.480), (0.160, 0.570), (0.120, 0.628), (0.070, 0.642)])], "nose", floor=True)
    # Round chin, open in front.
    with b.at(loc=(0, 0.760, 0.375), rot=(-94, 0, 0), scale=(1.30, 1, 1)):
        b.lathe((0, 0, 0), [(0, 0, "chin"), (0.110, 0.040, "chin"), (0.158, 0.230, "chin"), (0.160, 0.560, "chin"), (0.138, 0.668, "chin"),
                            (0.112, 0.650, "duct"), (0.095, 0.450, "duct"), (0, 0.450, "duct")], 12)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Landing light beside the chin; broad stub of the front fan.
            block(b, [(1.330, 0.180, 0.425, 0.028, 0.028, 0), (1.450, 0.180, 0.425, 0.028, 0.028, 0)], "dark", top="lamp")
            b.loft([rect_x(0.170, 0.690, 0.800, 0.190, 0.062, 0.03), rect_x(0.420, 0.700, 0.800, 0.135, 0.048, 0.025)], "hull", floor=False, cap=False)
            leg(b, 0.150, 0.860, 0.33, 0.64, 0.50)


def leg(b, x, y, top, y2, top2, splay=0.035):
    """Two struts to one ankle over a flat shoe that points forwards."""
    ankle = (x + splay, y - 0.090, 0.095)
    b.beam((x, y, top), ankle, 0.056, 0.060, "jack")
    b.beam((x, y2, top2), (ankle[0], ankle[1] - 0.050, 0.190), 0.040, 0.046, "steel")
    b.beam((ankle[0], ankle[1] - 0.055, 0.205), (ankle[0], ankle[1], 0.080), 0.040, 0.046, "steel")
    drum(b, ankle, 0.050, 0.045, "steel", 6)
    f = lambda y, z, w: [(ankle[0] - w, ankle[1] + y, z), (ankle[0] + w, ankle[1] + y, z)]
    b.prism(f(-0.120, 0, 0.055) + f(0.200, 0, 0.034)[::-1], f(-0.050, 0.062, 0.040) + f(0.060, 0.062, 0.034)[::-1], "shoe")


def spine(b):
    def r(y, low, high, w):
        h = high - low
        return ring(y, [(w * 0.50, low), (w * 0.92, low + 0.24 * h), (w, low + 0.55 * h), (w * 0.72, low + 0.86 * h), (w * 0.30, high)])

    b.loft([r(-0.860, 0.580, 0.840, 0.140), r(-0.740, 0.600, 0.870, 0.152), r(-0.450, 0.640, 0.945, 0.172), r(-0.050, 0.655, 0.995, 0.190), r(0.300, 0.625, 0.985, 0.198),
            r(0.630, 0.530, 0.905, 0.200)], "hull", floor=False, cap=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Shells: the rear one overlaps the front one, which has an intake.
            block(b, [(-0.600, 0.180, 0.750, 0.030, 0.030, 0.012), (-0.420, 0.215, 0.780, 0.085, 0.085), (-0.060, 0.232, 0.805, 0.104, 0.118, 0.045), (0.060, 0.228, 0.808, 0.092, 0.104, 0.042)], "team")
            block(b, [(0.050, 0.222, 0.800, 0.080, 0.090, 0.035), (0.300, 0.224, 0.795, 0.084, 0.084, 0.035), (0.440, 0.215, 0.785, 0.066, 0.066, 0.028),
                      (0.448, 0.215, 0.785, 0.050, 0.050, 0.02), (0.340, 0.215, 0.785, 0.050, 0.050, 0.02)], ["team", "team", "lip", "duct"], floor=False)
            for y in (-0.200, -0.350, -0.500):
                x = 0.310 + 0.06 * (y + 0.2)
                b.tube([(0.240, y, 0.768), (x + 0.040, y, 0.765), (x + 0.058, y, 0.676)], [0.042, 0.046, 0.046], 6, "pipe")
                b.face([b.bm.verts.new((x + 0.058 + 0.046 * math.cos(math.tau * k / 6), y - 0.046 * math.sin(math.tau * k / 6), 0.678)) for k in range(6)], "hot")
            # Upright jack with its bright fork.
            b.tube([(0.352, -0.050, 0.830), (0.352, -0.050, 0.600)], 0.034, 6, "jack", cap=True)
            b.tube([(0.352, -0.050, 0.600), (0.352, -0.050, 0.520)], 0.020, 5, "ram", cap=True)
            b.box((0.345, -0.050, 0.770), (0.080, 0.090, 0.040), "dark", floor=True)


def tail(b):
    cy, cz = TAIL_FAN[1:]
    arc = [(cy + 0.190 * math.cos(math.radians(a)), cz + 0.190 * math.sin(math.radians(a))) for a in (60, 95, 130, 165, 200, 235)]
    outline = [(-1.290, 0.420), (-0.760, 0.560), (-0.700, 0.760), (-0.790, 0.880)] + arc
    def thin(k):
        my, mz = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
        return [(my + (y - my) * k, mz + (z - mz) * k) for y, z in outline]
    b.loft([[(x, y, z) for y, z in line] for x, line in ((-FIN, thin(0.94)), (-FIN + 0.03, outline), (FIN - 0.03, outline), (FIN, thin(0.94)))], "hull")
    for turn in (90, -90):
        with b.at(loc=TAIL_FAN, rot=(0, turn, 0)):
            r = TAIL_R
            b.lathe((0, 0, 0), [(r * 1.10, FIN - 0.004, "lip"), (r * 1.04, FIN + 0.034, "lip"), (r * 0.92, FIN + 0.028, "duct"), (r * 0.88, FIN + 0.003, "duct"), (0, FIN + 0.003, "duct")], 14)
    # Deep block under it, with six red lamps on its slanting front.
    b.loft([ring(-1.330, [(0.085, 0.330), (0.140, 0.360), (0.150, 0.520), (0.090, 0.700)]), ring(-1.180, [(0.120, 0.265), (0.185, 0.300), (0.195, 0.560), (0.105, 0.780)]),
            ring(-0.960, [(0.125, 0.285), (0.190, 0.320), (0.200, 0.600), (0.130, 0.790)]), ring(-0.720, [(0.095, 0.580), (0.150, 0.610), (0.165, 0.700), (0.120, 0.800)])], "belly")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.tube([(0.180, -0.830, 0.690), (0.215, -1.250, 0.360)], [0.034, 0.030], 6, "jack", cap=True)
            b.tube([(0.080, -1.085, 0.725), (0.340, -1.085, 0.725)], 0.070, 8, "jack")
            b.tube([(0.300, -1.085, 0.725), (0.470, -1.085, 0.725)], 0.088, 8, "hull")
            leg(b, 0.185, -1.000, 0.36, -1.240, 0.40, 0.075)


def grapple(b):
    b.tube([(0, MID, 0.500), (0, MID, 0.700)], 0.062, 10, "ram")
    b.lathe((0, MID, 0), [(0, 0.405, "cone"), (0.215, 0.405, "cone"), (0.300, 0.430, "cone"), (0.300, 0.446, "cone"), (0.110, 0.540, "cone"), (0.085, 0.560, "ram"), (0, 0.560, "ram")], 14)
    for a in CLAWS:
        with b.at(loc=(0, MID, 0), rot=(0, 0, a)):
            # Bracket standing on the rim, shoulder.
            b.prism([(0.235, -0.052, 0.400), (0.330, -0.052, 0.400), (0.330, 0.052, 0.400), (0.235, 0.052, 0.400)],
                    [(0.285, -0.046, 0.575), (0.330, -0.046, 0.575), (0.330, 0.046, 0.575), (0.285, 0.046, 0.575)], "arm", floor=True)
            drum(b, (0.365, 0, 0.470), 0.046, 0.062, "steel", 6, "y")
            # Upper link with a rod below it.
            b.loft([rect_x(0.330, 0, 0.470, 0.044, 0.040, 0), rect_x(0.440, 0, 0.484, 0.052, 0.048, 0), rect_x(0.610, 0, 0.462, 0.036, 0.032, 0)], "arm")
            b.tube([(0.330, 0, 0.415), (0.625, 0, 0.375)], 0.017, 4, "ram")
            drum(b, (0.618, 0, 0.452), 0.045, 0.060, "steel", 6, "y")
            # Lower link: two bars that close up, a tie between them.
            for s in (-1, 1):
                b.beam((0.622, 0.040 * s, 0.460), (0.682, 0.020 * s, 0.165), 0.032, 0.066, "arm")
            b.beam((0.640, 0, 0.330), (0.655, 0, 0.255), 0.055, 0.030, "ram")
            # Claw, bent in under the cargo.
            b.loft([[(0.655 - u, -w, v), (0.655 - u, w, v), (0.655 - u + d, w, v + 0.3 * d), (0.655 - u + d, -w, v + 0.3 * d)]
                    for u, v, w, d in ((0.0, 0.170, 0.030, 0.058), (-0.010, 0.095, 0.034, 0.052), (0.080, 0.008, 0.012, 0.018))], "steel")


def pod(b, at, side):
    with b.at(loc=at):
        duct(b, FAN_R, -0.130, 0.110, 14, floor=0.42, shell="ring", flare=0.98)
        for k in range(6):
            b.ridge((0, 0, 0), 30 + 60 * k, 0.062, [(FAN_R + 0.075, -0.170), (FAN_R + 0.004, 0.095)], [(FAN_R * 0.9, -0.170), (FAN_R * 0.96, 0.095)], "rib")


def shape(b, variant):
    b.bone = "hull"
    cabin(b)
    spine(b)
    tail(b)
    bulb(b, (0, -1.330, 0.480), 0.020, "white", (0, -1, 0))
    b.tube([(0.070, 0.500, 0.93), (0.070, 0.400, 1.17)], [0.009, 0.004], 3, "dark")
    b.bone = "beacon"
    bulb(b, (0, 0.060, 0.998), 0.024, "red")
    b.bone = "grip"
    grapple(b)
    for name, at in FANS.items():
        side = -1 if name.endswith("l") else 1
        b.bone = f"pod_{name}"
        pod(b, at, side)
        if name[0] == "r":
            bulb(b, (at[0] + side * (FAN_R + 0.004), at[1], at[2] + 0.030), 0.020, "red" if side < 0 else "green", (side, 0, 0.3))
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            blades(b, FAN_R, 0.035, 10, height=0.075, hub=0.27)
    b.bone = "fan_t"
    for turn in (90, -90):
        with b.at(loc=TAIL_FAN, rot=(0, turn, 0)):
            blades(b, TAIL_R * 1.04, FIN + 0.012, 9, pitch=0.22, height=0.022)


JOINTS = {"hull": (None, (0, 0, 0.60)), "beacon": ("hull", (0, 0.060, 0.985)), "grip": ("hull", (0, MID, 0.640)), "fan_t": ("hull", TAIL_FAN),
          **{f"pod_{n}": ("hull", at) for n, at in FANS.items()}, **{f"fan_{n}": (f"pod_{n}", at) for n, at in FANS.items()}}


def fly(t, turns, tilt):
    pose = {f"fan_{n}": spin(t, turns * (1 if n in ("fl", "rr") else -1)) for n in FANS}
    pose |= {f"pod_{n}": ((0, 0, 0), (-tilt, 0, 0)) for n in FANS}
    pose["fan_t"] = ((0, 0, 0), (360 * (turns + 1) * t, 0, 0))
    pose["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if (2 * t) % 1 < 0.14 else (0.02, 0.02, 0.02))
    return pose


def idle(t):
    return fly(t, 4, 0)


def move(t):
    """The grapple lags behind a little; the load hangs from the game's own node and stays level."""
    a = math.tau * t
    return {**fly(t, 5, 14), "hull": ((0, 0, 0.012 * math.sin(a)), (-2.5 + 0.3 * math.sin(a + 1), 0.6 * math.sin(a), 0)),
            "grip": ((0, 0, 0), (2.5 + 0.8 * math.sin(a - 0.8), 0.8 * math.sin(a - 0.8), 0))}


CLIPS = {"idle": (4.0, idle), "move": (2.4, move)}


# --- paint shared by the models of this round

def darken(t, sel, mask, amount=0.65, depth=0.003):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def tint(t, sel, mask, colour, amount=0.92, worn=0.74):
    """Printed or painted-on colour that has worn off in small spots."""
    from paint_lib import mix, noise, rgb

    m = amount * mask * (noise(t.p[sel], 26, 3, 41) < worn)
    t.col[sel] = mix(t.col[sel], rgb(*colour), m)
    t.team[sel] *= 1 - m


def warning(t, sel, u, mask, width=0.065):
    """Black and yellow stripes along u where the mask is set."""
    import numpy as np
    from paint_lib import noise, rgb

    m = mask & (noise(t.p[sel], 26, 3, 43) < 0.74)
    c = np.where(((u / width) % 1 < 0.5)[:, None], rgb(214, 168, 34), rgb(26, 24, 22))
    t.col[sel] = np.where(m[:, None], c, t.col[sel])
    t.team[sel] = np.where(m, 0, t.team[sel])


def outline(u, v, cu, cv, hu, hv, r=0.02, width=0.006):
    """Closed outline with round corners, the seam of a hatch."""
    import numpy as np
    from paint_lib import step

    d = np.hypot(np.maximum(np.abs(u - cu) - hu + r, 0), np.maximum(np.abs(v - cv) - hv + r, 0)) - r
    return step(width, width * 0.4, np.abs(d))


def inside(u, v, pts):
    """Which points lie in a polygon."""
    import numpy as np

    out = np.zeros(len(u), bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if y0 != y1:
            out ^= ((v >= y0) != (v >= y1)) & (u < x0 + (v - y0) * (x1 - x0) / (y1 - y0))
    return out


def coat(t, sel, colour, wear=1.0, grime=1.0, patch=None):
    """Worn paint: a clear tone of its own, sharp-edged faded patches, streaks running down, grime in corners, chipped edges.
    patch: second colour for the faded patches."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, colour = t.p[sel], rgb(*colour)
    big, mid, fine = noise(p, 3.2, 4, 21), noise(p, 13, 3, 22), noise(p, 44, 3, 23)
    run = noise(p, (24, 24, 2.4), 4, 24)
    c = mix(colour * 0.86, colour * 1.12, big)
    second = rgb(*patch) if patch else np.minimum(colour * 1.22, 1)
    c = mix(c, second, (0.75 if patch else 0.4) * step(0.555, 0.575, noise(p, 4.6, 4, 61)))
    c = mix(c, colour * np.array((0.50, 0.46, 0.42), np.float32), 0.55 * grime * step(0.52, 0.74, run) * (np.abs(t.n[sel, 2]) < 0.75))
    c = mix(c, colour * 0.30, 0.75 * grime * step(0.70, 0.18, t.ao[sel]))
    edge = t.edge[sel]
    c = mix(c, np.minimum(colour * 1.5 + 0.03, 1), 0.60 * wear * edge * step(0.35, 0.60, mid))
    chip = np.maximum(wear * step(0.70, 0.76, fine * 0.60 + 0.42 * edge), wear * step(0.775, 0.79, fine))
    c = mix(c, rgb(92, 84, 74), 0.85 * chip)
    t.col[sel] = c * (0.94 + 0.12 * fine[:, None])
    t.rough[sel] = 0.60 + 0.25 * (big - 0.5)
    t.metal[sel] = 0.5 * chip
    t.h[sel] += 0.0006 * mid - 0.0014 * chip


def lamps(t):
    from paint_lib import rgb

    for name, colour, light in (("red", (210, 30, 20), (255, 40, 24)), ("green", (30, 190, 70), (40, 255, 90)), ("white", (250, 250, 250), (255, 255, 255)),
                                ("lamp", (255, 246, 214), (255, 236, 184)), ("tail", (190, 24, 16), (220, 26, 14))):
        if name in t.ids:
            s = t[name]
            t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(*colour), rgb(*light), 0.2, 0


def glaze(t, sel, mask, height, low=(12, 17, 22), high=(120, 142, 158)):
    """Turns the masked texels of a selection into window glass; height: 0 at the sill, 1 at the roof."""
    from paint_lib import mix, noise, rgb, step

    p = t.p[sel]
    shine = step(0.46, 0.56, noise(p @ [[1, 0, 0], [0.5, 0, 0], [1.4, 0, 0]], 3.0, 2, 81))
    c = mix(rgb(*low), rgb(*high), 0.65 * step(0.15, 1.0, height) * (0.40 + 0.60 * shine))
    t.col[sel] = mix(t.col[sel], c, mask)
    t.rough[sel], t.metal[sel] = mix(t.rough[sel], 0.10, mask), t.metal[sel] * (1 - mask)
    t.h[sel] = mix(t.h[sel], -0.004, mask)


def machinery(t):
    """Steel, joints, fans, for the parts of these names."""
    from paint_lib import metal, rgb

    for name, colour, *args in (("steel", (140, 138, 132), 1.2, 0.42, 0.7), ("dark", (52, 52, 54), 1.3, 0.55, 0.45), ("lip", (84, 76, 58), 1.3, 0.5, 0.4),
                                ("duct", (26, 26, 28), 0.3, 0.75, 0.3), ("blade", (112, 108, 98), 0.8, 0.4, 0.6), ("hub", (172, 164, 146), 0.8, 0.38, 0.6),
                                ("ram", (206, 204, 198), 0.6, 0.22, 0.9)):
        if name in t.ids:
            metal(t, t[name], rgb(*colour), *args)


def paint(t, variant):
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    import numpy as np

    machinery(t)
    lamps(t)
    sand = (198, 160, 82)
    coat(t, t["hull"], (166, 124, 52), patch=sand)
    coat(t, t["cabin"], (160, 120, 54), patch=(188, 150, 78))
    coat(t, t["nose"], (104, 88, 60), 1.3)
    coat(t, t["chin"], (200, 148, 60))
    coat(t, t["belly"], (134, 98, 46))
    coat(t, t["ring"], (138, 110, 56), patch=(168, 136, 70))
    coat(t, t["rib"], (128, 101, 50), 1.3)
    coat(t, t["jack"], (206, 154, 58))
    coat(t, t["pipe"], (206, 200, 184), 0.8)
    metal(t, t["cone"], rgb(58, 60, 64), 1.2, 0.42, 0.7)
    metal(t, t["arm"], rgb(66, 67, 70), 1.6, 0.42, 0.65)
    metal(t, t["shoe"], rgb(150, 146, 134), 1.2, 0.5, 0.6)
    team_paint(t, t["team"], 0.86, 0.72)
    p, n = t.p, t.n
    x, y, z = p.T
    ax, flip = np.abs(x), np.sign(x)
    cream = (232, 226, 206)
    # Hot insides of the exhausts, a red ring at their mouths.
    s = t["hot"]
    t.col[s], t.glow[s] = rgb(110, 34, 22), rgb(190, 60, 20) * 0.5
    s = t["pipe"]
    tint(t, s, step(0.716, 0.712, z[s]) * step(0.698, 0.702, z[s]), (176, 40, 28))
    # Windows: windscreen, side pane with a stepped sill, small pane behind the post.
    s = t["cabin"]
    top = n[s, 2] > 0.35
    roof = lambda v: 0.880 - (v - 1.080) * 0.570  # line of the windscreen
    v, w = y[s], z[s]
    side = inside(v, w, [(1.345, 0.600), (1.345, 0.735), (1.110, 0.850), (1.110, 0.560), (1.170, 0.560), (1.180, 0.590)])
    rear = inside(v, w, [(1.080, 0.735), (1.080, 0.875), (0.950, 0.900), (0.930, 0.770)]) & (ax[s] > 0.122)
    front = (v > 1.110) & (v < 1.345) & top & (ax[s] < 0.215)
    post = step(0.011, 0.015, np.abs(ax[s] - (0.108 - 0.02 * (v - 1.1)))) * step(0.004, 0.008, ax[s])
    glass = (side | rear | front) * post
    glaze(t, s, glass, (w - 0.56) / 0.32)
    ridge = step(0.018, 0.012, np.abs(v - 1.095)) * (w > 0.56)
    t.col[s] = mix(t.col[s], rgb(196, 148, 66), 0.8 * ridge)
    # Door, seams of the cabin's plates, registration, a small triangle.
    body = (np.abs(n[s, 0]) > 0.5) & (w < 0.74)
    darken(t, s, np.maximum(outline(v, w, 0.985, 0.590, 0.080, 0.110, 0.015, 0.006), line(v - 0.800, 9, 0.008)) * body, 0.6)
    tint(t, s, stamp(text_mask("CA 024"), 0.5 + flip[s] * (v - 0.925) / 0.230, (w - 0.500) / 0.058) * body, cream)
    tint(t, s, inside(v, w, [(0.955, 0.675), (1.000, 0.675), (0.978, 0.635)]) * body, (206, 92, 26))
    # Nose: bolted cap with an edge.
    s = t["nose"]
    darken(t, s, line(y[s] - 1.440, 9, 0.010), 0.55)
    # Fin: large letters.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.9) & (y < -0.72) & (y > -1.30) & (ax < 0.12)
    tint(t, s, stamp(text_mask("CA"), 0.5 + flip[s] * (y[s] + 1.045) / 0.190, (z[s] - 0.885) / 0.090), cream)
    tint(t, s, stamp(text_mask("024"), 0.5 + flip[s] * (y[s] + 1.035) / 0.190, (z[s] - 0.805) / 0.062), cream)
    # Spine: seams at its joints, a hatch before the fin.
    s = t["hull"] & (ax < 0.21) & (y > -0.95) & (y < 0.60) & (np.abs(n[:, 1]) < 0.9)
    darken(t, s, np.max([line(y[s] - v0, 9, 0.010) for v0 in (-0.680, -0.300, 0.180, 0.500)], 0), 0.6)
    top = n[s, 2] > 0.6
    darken(t, s, outline(x[s], y[s], 0, -0.480, 0.045, 0.110, 0.015, 0.006) * top, 0.55)
    # Shells: slots over the rear one.
    s = t["team"] & (n[:, 2] > 0.7)
    darken(t, s, line(y[s], 0.040, 0.015) * step(0.040, 0.035, np.abs(ax[s] - 0.235)) * step(0.110, 0.104, np.abs(y[s] + 0.170)), 0.8, 0.005)
    # Tail block: six red lamps on the front, stripes at the lower edge, louvres behind.
    s = t["belly"] & (n[:, 1] > 0.3) & (y > -0.97)
    u, v = x[s], (z[s] - 0.440) / 0.055
    k = np.clip(np.round(u / 0.080), -1, 1)
    r = np.hypot(u - k * 0.080, z[s] - np.where(z[s] > 0.440, 0.475, 0.400))
    darken(t, s, step(0.032, 0.028, r), 0.7)
    lens = step(0.025, 0.022, r)
    t.col[s], t.glow[s] = mix(t.col[s], rgb(200, 40, 28), lens), lens[:, None] * rgb(200, 30, 16) * 0.7
    s = t["belly"] & (np.abs(n[:, 0]) > 0.7)
    darken(t, s, outline(y[s], z[s], -1.070, 0.470, 0.085, 0.070, 0.015, 0.006), 0.6)
    warning(t, s, y[s] + z[s], (z[s] < 0.345) & (y[s] < -0.90), 0.060)
    s = t["belly"] & (n[:, 1] < -0.4)
    darken(t, s, line(z[s], 0.034, 0.015) * step(0.100, 0.092, ax[s]) * step(0.090, 0.084, np.abs(z[s] - 0.610)), 0.8, 0.006)
    # Fan housings: a broad dark band with two grooves, as in the renders; tips of the ribs striped.
    s = t["ring"]
    cz = np.where(y[s] > 0, FANS["fr"][2], FANS["rr"][2])
    v = z[s] - cz
    darken(t, s, step(0.056, 0.046, np.abs(v + 0.035)), 0.12, 0.004)
    darken(t, s, np.maximum(line(v - 0.018, 9, 0.014), line(v + 0.088, 9, 0.012)), 0.45, 0.004)
    s = t["rib"]
    cz = np.where(y[s] > 0, FANS["fr"][2], FANS["rr"][2])
    t.col[s] = mix(t.col[s], rgb(40, 34, 28), 0.6 * step(-0.100, -0.120, z[s] - cz))
    # Cone: flutes; claws: worn bright tips.
    s = t["cone"] & (n[:, 2] > 0.3)
    a = np.degrees(np.arctan2(y[s] - MID, x[s]))
    darken(t, s, line(a, 10, 3.6), 0.6, 0.005)
    s = t["steel"] & (ax > 0.42) & (z < 0.15) & (np.abs(y - MID) < 0.5)
    warning(t, s, z[s] * 1.0 + ax[s], (z[s] > 0.085), 0.045)
    # Broad front stubs: grip strip on top.
    s = t["hull"] & (n[:, 2] > 0.8) & (ax > 0.24) & (ax < 0.42) & (y > 0.5)
    darken(t, s, outline(ax[s], y[s], 0.325, 0.695, 0.045, 0.090, 0.012, 0.006), 0.6)
