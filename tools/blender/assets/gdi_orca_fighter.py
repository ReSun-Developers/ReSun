"""Orca fighter, front +Y. Slender fuselage based on the Westwood flight stills.

The side and front shots of the escort in orcatp and samatck1 show the glass wedge, wing-mounted
missile racks and landing lamps. The long tail tapers along its belly into a small steering fan
and swept fork, per orcaftr1. The Fighter's game icon places the lift fans just behind the wings.
The two other Orcas reuse the solid helpers, fan motions and paint recipes in this file.
"""
import math

from kit import prune

NAME = "gdi_orca_fighter"
FOLDER = "aircraft/gdi"
ART = "aircraft/orca_art.tres"
SIZE = 576
AO_IN_COLOUR = 0.0
SHARP = 38
PARTS = ["hull", "nose", "light", "olive", "team", "glass", "steel", "dark", "duct", "blade", "hub", "pit", "war", "jet", "lamp", "red", "green", "white", "gun"]
BEVEL = 0.007
FANS = {"l": (-0.330, -0.170, 0.438), "r": (0.330, -0.170, 0.438)}
FAN_R, TAIL_FAN, TAIL_R = 0.192, (0, -1.115, 0.536), 0.112
CANOPY = [(0.064, 1.148, 0.313), (0.147, 0.777, 0.408), (0.086, 0.639, 0.601),
          (0.181, 0.330, 0.455), (0.168, 0.287, 0.540), (0.083, 0.267, 0.623)]
WAR = [(x, z) for x in (0.245, 0.365) for z in (0.236, 0.358)]


# --- solids that the Orcas share

def ring(y, half):
    """Mirrored outline for a loft towards +Y; half: (x, z) on the right side from the bottom up."""
    pts = [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]
    return [(x, y, z) for x, z in pts]


def blades(b, r, z, count, pitch=0.30, hub=0.24, height=0.06):
    """Turning part round the origin: broad twisted blades, seen from above only, and a cone in the middle."""
    r *= 0.835
    for k in range(count):
        a, w = math.tau * k / count, math.pi / count * 0.62
        pts = [(rad * math.cos(a + turn), rad * math.sin(a + turn), z + rise * pitch * r * 0.22) for rad, turn, rise in ((hub * r * 0.9, -w * 1.5, -1), (r, -w, -0.55), (r, w, 0.55), (hub * r * 0.9, w * 1.5, 1))]
        b.face([b.bm.verts.new(p) for p in pts], "blade")
    b.lathe((0, 0, z), [(hub * r, -height * 0.5, "hub"), (hub * r, height * 0.35, "hub"), (hub * r * 0.62, height, "hub"), (0, height * 1.1, "hub")], 8)


def bulb(b, at, r, part, out=(0, 0, 1), base="dark"):
    """Small lamp on a socket; out: direction it stands out to."""
    from mathutils import Vector

    turn = Vector((0, 0, 1)).rotation_difference(Vector(out)).to_euler()
    with b.at(loc=at, rot=[math.degrees(a) for a in turn]):
        b.lathe((0, 0, 0), [(r * 1.40, -r, base), (r * 1.05, r * 0.4, part), (0, r * 1.2, part)], 6)


def ease(a, b, t):
    """paint_lib.step for poses, which run inside Blender."""
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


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


def housing(b, r, low, high, segs, floor, shell, lip, flare=0.95):
    """Housing of a fan round the origin: wall, thick lip, dark throat with a bottom under the blades."""
    h = high - low
    b.lathe((0, 0, 0), [(0, low, "dark"), (r * flare, low, shell), (r, high - 0.22 * h, lip), (r * 0.97, high, lip), (r * 0.86, high - 0.03 * h, "duct"),
                        (r * 0.80, low + floor * h, "duct"), (0, low + floor * h, "duct")], segs)


def strut(b, x, y, top, foot=(0.070, 0.140), width=0.075, lean=0.0):
    """Landing leg: a stout strut on a boat-shaped pad."""
    from asset_lib import rect

    fx, fy = foot
    b.loft([rect(x, y + lean, 0, fx, fy, fx * 0.5), rect(x, y + lean, 0.050, fx * 0.70, fy * 0.70, fx * 0.3)], "dark", floor=False)
    b.beam((x, y + lean, 0.030), (x, y + 0.001, top), width, width * 1.3, "steel")


# --- how the fans turn

def spin(t, turns):
    return ((0, 0, 0), (0, 0, 360 * turns * t))


def fly(t, turns, tilt, tail=True):
    """The fans turn against each other, their housings lean forwards by tilt degrees, the beacon flashes twice. All fans go 16 degrees from one
    picture of a clip to the next: with eight blades that is a good third of the way to the next blade, so they never seem to turn back."""
    pose = {"fan_l": spin(t, turns), "fan_r": spin(t, -turns)}
    if tail:
        pose["fan_t"] = spin(t, turns)
    pose["pod_l"] = pose["pod_r"] = ((0, 0, 0), (-tilt, 0, 0))
    pose["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if (2 * t) % 1 < 0.14 else (0.02, 0.02, 0.02))
    return pose


# --- the fighter

def fuselage(b):
    """A low chine under the glass, a single spine flowing into the tail boom."""
    b.loft([trunk(y, width, belly, roof) for y, width, belly, roof in (
        (-1.040, 0.052, 0.501, 0.569), (-0.829, 0.067, 0.444, 0.570),
        (-0.471, 0.095, 0.354, 0.578), (-0.110, 0.124, 0.275, 0.594),
        (0.093, 0.163, 0.160, 0.614), (0.264, 0.194, 0.115, 0.631),
        (0.339, 0.183, 0.113, 0.588))], "hull", top="dark")
    # Match the sill at the three bottom corners of the glazing.
    b.loft([low(y, w, sill, bottom) for y, w, sill, bottom in (
        (0.274, 0.177, 0.461, 0.116), (0.330, 0.181, 0.455, 0.111),
        (0.632, 0.15803, 0.42325, 0.114), (0.777, 0.147, 0.408, 0.128),
        (0.997, 0.09778, 0.35167, 0.212), (1.148, 0.064, 0.313, 0.261),
        (1.175, 0.054, 0.305, 0.274))], ["nose"] * 5 + ["light"], floor=False)
    canopy(b, CANOPY)
    # End the cabin on a sloping bulkhead, seated inside the spine.
    b.loft([trunk(0.183, 0.183, 0.310, 0.624), trunk(0.240, 0.201, 0.310, 0.647),
            trunk(0.280, 0.193, 0.310, 0.642), trunk(0.326, 0.184, 0.310, 0.603)],
           "light", floor=False, top="dark")
    # A single forward-facing intake and the dark chin sensor of the close view.
    hull(b, [(-0.109, 0, 0.577, 0.054, 0.033, 0.023),
             (0.164, 0, 0.628, 0.085, 0.047, 0.023),
             (0.189, 0, 0.634, 0.074, 0.041, 0.020),
             (0.190, 0, 0.634, 0.054, 0.021, 0.009),
             (0.136, 0, 0.634, 0.054, 0.021, 0.009)],
         ["hull", "light", "olive", "duct"], top="duct", floor=False)
    hull(b, [(0.890, 0, 0.198, 0.079, 0.055, 0.032),
             (0.991, 0, 0.208, 0.063, 0.045, 0.026),
             (1.035, 0, 0.226, 0.047, 0.040, 0.020)], "gun", top="duct")


def side(b):
    """Right wing. One continuous shoulder over the rack sweeps back into the outer light."""
    # The upper and lower apertures rake back together. The duct sits above the four-round rack.
    hull(b, [(-0.033, 0.259, 0.430, 0.124, 0.064, 0.031),
             (0.092, 0.294, 0.449, 0.188, 0.098, 0.049),
             (0.325, 0.331, 0.454, 0.211, 0.106, 0.049, 0.29, 0.10),
             (0.495, 0.330, 0.456, 0.182, 0.085, 0.040, 0.43, 0.28),
             (0.542, 0.325, 0.458, 0.168, 0.071, 0.034, 0.43, 0.28),
             (0.546, 0.325, 0.460, 0.139, 0.040, 0.020, 0.43, 0.28),
             (0.463, 0.325, 0.460, 0.137, 0.038, 0.020, 0.43, 0.28)],
         ["hull", "hull", "hull", "light", "olive", "duct"], 2, top="duct")
    hull(b, [(0.440, 0.325, 0.460, 0.018, 0.047, 0.008),
             (0.545, 0.325, 0.460, 0.018, 0.044, 0.008, 0.43, 0.28)], "olive")
    hull(b, [(0.006, 0.276, 0.315, 0.087, 0.074, 0.040),
             (0.128, 0.303, 0.309, 0.141, 0.127, 0.060),
             (0.424, 0.309, 0.297, 0.164, 0.138, 0.067, 0.25, 0.13),
             (0.560, 0.307, 0.297, 0.159, 0.140, 0.061, 0.27, 0.13),
             (0.598, 0.305, 0.297, 0.145, 0.133, 0.059, 0.27, 0.13),
             (0.599, 0.305, 0.297, 0.121, 0.112, 0.043, 0.27, 0.13),
             (0.503, 0.305, 0.297, 0.119, 0.110, 0.043, 0.27, 0.13)],
         ["hull", "hull", "olive", "light", "olive", "duct"], 2, top="pit")
    # Landing light and exhaust share a single streamlined tip. The point on its top joins the wing.
    hull(b, [(-0.034, 0.436, 0.315, 0.054, 0.055, 0.040),
             (0.077, 0.475, 0.330, 0.115, 0.096, 0.063),
             (0.245, 0.523, 0.336, 0.133, 0.112, 0.074),
             (0.382, 0.546, 0.323, 0.108, 0.088, 0.062),
             (0.488, 0.590, 0.304, 0.054, 0.052, 0.039),
             (0.516, 0.593, 0.300, 0.044, 0.042, 0.036)],
         ["steel", "hull", "light", "hull", "olive"], 2, top="gun")
    with b.at(loc=(0.593, 0.514, 0.300), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.033, -0.006, "lamp"), (0.027, 0.012, "lamp"), (0, 0.021, "lamp")], 7)
    with b.at(loc=(0.436, -0.035, 0.315), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.046, -0.010, "dark"), (0.044, 0.015, "dark"), (0.033, 0.015, "jet"), (0, 0.004, "jet")], 7)
    b.beam((0.081, -0.170, 0.444), (0.166, -0.170, 0.440), 0.100, 0.093, "dark")
    strut(b, 0.305, 0.164, 0.206, foot=(0.061, 0.108), width=0.055)


def tail(b):
    """Steering fan, long swept stabilisers and two canted pairs of vertical fins."""
    with b.at(loc=TAIL_FAN):
        housing(b, TAIL_R, -0.041, 0.035, 12, 0.31, "hull", "olive")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.loft([[(x, y0, 0.536), (x, y0 + 0.55 * (y1 - y0), 0.536 - h),
                     (x, y1, 0.536), (x, y0 + 0.55 * (y1 - y0), 0.536 + h)]
                    for x, y0, y1, h in ((0.082, -1.180, -1.068, 0.034),
                                         (0.168, -1.212, -1.051, 0.035),
                                         (0.451, -1.305, -1.182, 0.028))], "hull", floor=False)
            def fin(rows):
                b.loft([[(x - w, (y0 + y1) / 2, z), (x, y0, z),
                         (x + w, (y0 + y1) / 2, z), (x, y1, z)]
                        for x, y0, y1, z, w in rows], "team")

            fin([(0.488, -1.364, -1.249, 0.328, 0.026), (0.437, -1.312, -1.146, 0.536, 0.041),
                 (0.546, -1.346, -1.202, 0.760, 0.034), (0.608, -1.391, -1.285, 0.854, 0.026)])


def shape(b, variant):
    b.bone = "hull"
    fuselage(b)
    tail(b)
    strut(b, 0, 0.731, 0.164, foot=(0.061, 0.108), width=0.055, lean=0.016)
    for s, colour in ((-1, "red"), (1, "green")):
        with b.at(mirror=s < 0):
            side(b)
            bulb(b, (0.651, 0.241, 0.333), 0.017, colour, (1, 0, 0.35))
            for i, (x, z) in enumerate(WAR):
                b.bone = "shot" if i == 1 else "hull"
                with b.at(loc=(x, 0.494 - 0.27 * (x - 0.305), z), rot=(-90, 0, 0)):
                    b.lathe((0, 0, 0), [(0.045, 0, "war"), (0.037, 0.059, "war"), (0, 0.099, "war")], 7)
            b.bone = "hull"
    bulb(b, (0, -1.228, 0.536), 0.015, "white", (0, -1, 0))
    b.bone = "beacon"
    bulb(b, (0, 0.067, 0.664), 0.020, "red")
    for name, at in FANS.items():
        b.bone = f"pod_{name}"
        with b.at(loc=at):
            housing(b, FAN_R, -0.079, 0.061, 16, 0.30, "team", "team")
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            blades(b, FAN_R, 0.008, 8, height=0.044)
    b.bone = "fan_t"
    with b.at(loc=TAIL_FAN):
        blades(b, TAIL_R, 0.007, 5, height=0.026)
    prune(b, keep=("pit", "war", "shot", "fan_l", "fan_r", "fan_t", "jet"), turns=24, ups=(3, 14, 32, 60))


JOINTS = {"hull": (None, (0, 0.190, 0.352)), "shot": ("hull", (0, 0.500, 0.358)),
          "beacon": ("hull", (0, 0.067, 0.648)), "fan_t": ("hull", TAIL_FAN),
          **{f"pod_{n}": ("hull", at) for n, at in FANS.items()}, **{f"fan_{n}": (f"pod_{n}", at) for n, at in FANS.items()}}


def idle(t):
    """Hangs on its fans: their housings balance, the hull follows."""
    a = math.tau * t
    pose = {**fly(t, 4, 0), "hull": ((0, 0, 0.010 * math.sin(a)), (0.5 * math.sin(a + 1), 0.8 * math.sin(a), 0))}
    for name, k in (("l", 1), ("r", -1)):
        pose[f"pod_{name}"] = ((0, 0, 0), (3 * k * math.sin(a + 0.5), 0, 0))
    return pose


def move(t):
    a = math.tau * t
    return {**fly(t, 4, 18), "hull": ((0, 0, 0.012 * math.sin(a)), (-5 + 0.5 * math.sin(2 * a + 1), 1.0 * math.sin(a), 0))}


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


CLIPS = {"idle": (3.0, idle), "move": (3.0, move), "fire": (23 / 30, fire)}


# --- the paint of the family

def seg(p, a, b):
    """Distance of the points from the line a-b."""
    import numpy as np

    a, b = np.array(a, np.float32), np.array(b, np.float32)
    u = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - u[:, None] * (b - a), axis=1)


def panes(t, corners, width=0.013):
    """The game lights the glass. Only the steel frame follows the pane edges."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    s = t["glass"]
    p = t.p[s]
    m.coat(t, s, "glass")
    t.ao[s] = np.maximum(t.ao[s], 0.8)
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    frame = step(width, width * 0.75, np.min([seg(q, a, b) for a, b in canopy_lines(corners)], axis=0))
    t.col[s] = mix(t.col[s], m.shade(np.broadcast_to(m.P["steel_dark"], (len(p), 3)), -2), frame)
    t.rough[s], t.h[s] = mix(t.rough[s], np.float32(0.55), frame), 0.001 * frame
    t.metal[s] = frame


def fittings(t):
    """What is not painted: steel, dark openings, blades, lamps, red ammunition. Part of the layout."""
    import materials as m
    from paint_lib import rgb

    has = lambda *names: t[" ".join(n for n in names if n in t.ids)]
    m.coat(t, has("steel"), "steel_dark", 0)
    m.coat(t, has("dark"), "machinery", -8)
    m.coat(t, has("gun"), "machinery", -10)
    m.coat(t, has("duct"), "machinery", -14)
    m.coat(t, has("pit"), "machinery", -12)
    m.coat(t, has("blade"), "machinery", 11)
    m.coat(t, has("hub"), "steel_dark", 4)
    for name, colour, glow in (("lamp", (255, 252, 236), (255, 240, 205)), ("white", (250, 250, 250), (255, 255, 255)), ("red", (200, 28, 18), (235, 30, 18)), ("green", (30, 180, 70), (40, 225, 90)), ("jet", (44, 22, 14), (92, 34, 10))):
        if name in t.ids:
            s = t[name]
            t.col[s], t.glow[s], t.rough[s], t.metal[s] = rgb(*colour), rgb(*glow), 0.3, 0.0


def orca_paint(t, layout, parts, tones, light=0.55):
    """The paint of the family over a layout: old mustard, the owner's parts brighter and clean, dirt along the flight. parts: names of the painted
    parts; tones: as in gdi_disruptor.dress; light: strength of the fields of old paint."""
    import numpy as np
    from gdi_disruptor import dress
    from materials_gdi import bare_steel, hull_wear, rain_runs
    from paint_lib import noise, step

    import materials as m

    names = " ".join(n for n in parts.split() if n in t.ids)
    metal = " ".join(n for n in ("steel", "dark", "gun", "duct", "pit", "hub", "cowl", "core") if n in t.ids)

    def worn(t):
        for i, part in enumerate(names.split()):
            s = t[part]
            if part == "team":
                hull_wear(t, s, 200, np.full(s.sum(), 0.3), 0.32)
                continue
            hull_wear(t, s, 230 + 30 * i, np.clip(0.9 - t.p[s, 2], 0.2, 1), 0.70)
            m.flakes(t, s, k=0.4, size=0.45)
            # Dirt that the wind has drawn back along the hull.
            lane = step(0.52, 0.74, noise(t.p[s] * np.array((1, 0.13, 1), np.float32), 19, 4, 124 + i)) * step(0.35, 0.60, noise(t.p[s], 3.0, 2, 140 + i))
            m.darken(t, s, 13 * lane)
        s = t[names] & (t.team < 0.5) & (np.abs(t.n[:, 2]) < 0.5)
        rain_runs(t, s, np.maximum(0.75 - t.p[s, 2], 0), 0.4, 344, 0.14)
        bare_steel(t, t["steel"], 360, None, 0.4, 0.4)

    dress(t, layout, names, metal, tones, worn, light=light)
    t.team[t["team"]] = t.team[t["team"]].clip(0, 1)
    s = t["blade hub"]
    t.ao[s] = t.ao[s].clip(0.8, 1)
    t.rough[t["blade"]] = 0.60  # else single blades flash white in the sun
    t.rough[t["duct"]] = 0.9


def border(t, sel, d, dark=17):
    """Edge of a field in the owner's colour on a hull: d is the distance inside it. The pale ground ends before the owner's colour does."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    texel = 1 / t.density
    inside = step(1.6 * texel, 4.0 * texel, d)
    t.col[sel] = mix(t.col[sel], m.P["team"], inside)
    t.team[sel] = np.maximum(t.team[sel], step(-1.6 * texel, 1.6 * texel, d))
    m.darken(t, sel, dark * step(4.2 * texel, 1.6 * texel, np.abs(d)))


# --- the paint of the fighter

def shark(t):
    """Mouth, teeth and eye on the nose; k runs from the corner at the back to the front."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    s = t["nose"] & (np.abs(n[:, 0]) > 0.12)
    u, v = p[s, 1], p[s, 2]
    k = np.clip((u - 0.567) / 0.489, 0, 1)
    bow = np.maximum(np.sin(np.pi * k ** 0.85), 0)
    top = 0.309 + 0.018 * bow - 0.045 * k
    low_ = top - 0.145 * bow ** 0.8
    inside = (u > 0.567) & (u < 1.056)
    d = np.maximum(v - top, low_ - v)
    black, gum = step(0.012, 0.007, d) * inside, step(0.0, -0.004, d) * inside
    t.col[s] = mix(t.col[s], rgb(13, 11, 10), black)
    t.col[s] = mix(t.col[s], rgb(150, 20, 17), gum * step(0.006, -0.002, v - top + 0.42 * (top - low_)))
    saw = np.abs((u / 0.062) % 1 - 0.5) * 2
    tooth = np.maximum(step(0, 0.004, v - (top - 0.072 * saw * np.sqrt(bow))), step(0, 0.004, (low_ + 0.044 * saw * np.sqrt(bow)) - v))
    dirt = (0.80 + 0.20 * step(0.35, 0.55, noise(p[s], 22, 3, 17)))[:, None]
    t.col[s] = mix(t.col[s], rgb(205, 200, 180) * dirt, gum * tooth)
    eye = np.hypot((u - 0.866) / 0.042, (v - 0.348 - 0.18 * (0.866 - u)) / 0.020)
    t.col[s] = mix(t.col[s], rgb(13, 11, 10), step(1.34, 1.18, eye))
    t.col[s] = mix(t.col[s], rgb(205, 200, 180), step(1.0, 0.86, eye))
    t.col[s] = mix(t.col[s], rgb(13, 11, 10), step(0.014, 0.011, np.hypot(u - 0.874, v - 0.347)))
    whole = np.maximum(black, step(1.34, 1.18, eye))
    t.metal[s] *= 1 - whole
    t.rough[s] = mix(t.rough[s], np.float32(0.6), whole)


def layout(t):
    import materials as m
    import numpy as np
    from gdi_disruptor import letters
    from paint_lib import rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side = np.abs(x), np.sign(x)
    m.coat(t, t["hull"], "gdi_main", 2)
    m.coat(t, t["nose"], "gdi_light", 0)
    m.coat(t, t["light"], "gdi_light", 2)
    m.coat(t, t["olive"], "gdi_dark", -2)
    m.coat(t, t["team"], "team")
    fittings(t)
    # Swept shoulder inserts and nacelle covers. Keep the deck quiet behind the glass.
    s = t["hull"] & (n[:, 2] > 0.30) & (ax > 0.17) & (ax < 0.54) & (z > 0.472) & (y > 0)
    border(t, s, m.box(ax[s], y[s] + 0.28 * (ax[s] - 0.324), 0.203, 0.466, 0.109, 0.428, 0.034))
    # Tail boom collars and elevator access panels.
    s = t["hull"] & (ax < 0.165) & (y < -0.22)
    for at in (0.350, 0.658, 0.772, 0.965):
        m.seam(t, s, y[s] + at, "flap")
    m.darken(t, s, 9 * step(-0.651, -0.665, y[s]) * step(-0.778, -0.766, y[s]))
    m.darken(t, s, -5 * step(-0.350, -0.362, y[s]) * step(-0.663, -0.651, y[s]))
    s = t["hull"] & (ax > 0.15) & (y < -1.02)
    m.seam(t, s, ax[s] - 0.341, "flap")
    s = t["light hull"] & (ax > 0.446) & (z < 0.40)
    m.seam(t, s, y[s] - 0.180 + 0.33 * (ax[s] - 0.54), "flap")
    s = t["nose"] & (np.abs(n[:, 0]) > 0.3)
    m.seam(t, s, y[s] - 0.389 + 0.18 * (z[s] - 0.31), "flap")
    s = t["nose"] & (np.abs(n[:, 0]) > 0.5) & (y > 0.394) & (y < 0.565)
    letters(t, s, "12", side[s] * (y[s] - 0.482), z[s] - 0.310, 0.083, worn=0.06, plate=False)
    s = t["hull"] & (ax < 0.14) & (np.abs(n[:, 0]) > 0.5) & (y > -0.652) & (y < -0.356)
    letters(t, s, "GDI", side[s] * (y[s] + 0.504), z[s] - 0.465, 0.074, worn=0.08, plate=False)
    # Chequered star between the warheads.
    s = t["pit"]
    a, c = ax[s] - 0.305, z[s] - 0.297
    arms = np.minimum(np.abs(a - c), np.abs(a + c)) < 0.030
    check = (np.floor((a + c) / 0.044) + np.floor((a - c) / 0.044)) % 2 < 1
    t.col[s] = np.where((arms & check)[:, None], rgb(150, 122, 32), t.col[s])
    s = t["war"]
    t.col[s], t.rough[s], t.metal[s], t.glow[s] = rgb(158, 22, 20), 0.40, 0.0, rgb(40, 4, 3)
    # Soot behind the exhausts.
    s = t["hull light"] & (ax > 0.365) & (y < 0.12) & (y > -0.04)
    m.smudge(t, s, "gap", 0.65 * step(0.110, 0.012, y[s]))


TONES = (("hull", "top", -12, 1.22), ("hull", "side", -12, 1.22), ("nose", "all", -11, 1.20), ("light", "all", -11, 1.20), ("olive", "all", -6, 1.13))


def paint(t, variant):
    orca_paint(t, layout, "hull nose light olive team", TONES)
    shark(t)
    panes(t, CANOPY)
