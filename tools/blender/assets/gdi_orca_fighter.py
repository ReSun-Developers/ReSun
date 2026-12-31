"""Orca fighter, 2.5 m long. Front is +Y.

After Westwood's renders part by part (press kit: orcaftr1, orcatp, samatck1; cutscene stills): deep nose with a large flat-paned canopy and a
shark's mouth, blocky shoulders with double intakes, swept pods with four red warheads round a chequered star, drop-shaped outer nacelles with a
landing light, two fans behind the shoulders, a deep boom, a flat fan in the tail and kinked fins. Size and the owner's parts (fins, tops of the
shoulders, housings of the fans) after the original voxel model (ORCA, 0.059 m per voxel). Holds what the other two Orcas share: solids, fans,
the turning of the fans, and the paint of the family (orca_paint, panes)."""
import math

from kit import prune

NAME = "gdi_orca_fighter"
FOLDER = "aircraft/gdi"
ART = "aircraft/orca_art.tres"
SIZE = 768
AO_IN_COLOUR = 0.0
SHARP = 38
PARTS = ["hull", "nose", "light", "olive", "team", "glass", "steel", "dark", "duct", "blade", "hub", "pit", "war", "jet", "lamp", "red", "green", "white", "gun"]
BEVEL = 0.007
FANS = {"l": (-0.395, -0.435, 0.610), "r": (0.395, -0.435, 0.610)}
FAN_R, TAIL_FAN, TAIL_R = 0.232, (0, -1.150, 0.665), 0.128
# Corners of the canopy on the right side: nose, foot and head of the post, lower and upper end of the back edge, roof.
CANOPY = [(0.085, 1.050, 0.405), (0.218, 0.600, 0.505), (0.105, 0.490, 0.800), (0.247, 0.210, 0.565), (0.238, 0.110, 0.700), (0.115, 0.090, 0.848)]
WAR = [(x, z) for x in (0.345, 0.495) for z in (0.295, 0.435)]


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
    b.loft([trunk(-1.095, 0.060, 0.622, 0.706), trunk(-0.900, 0.108, 0.505, 0.742), trunk(-0.550, 0.156, 0.385, 0.782), trunk(-0.250, 0.190, 0.265, 0.815),
            trunk(0.000, 0.236, 0.165, 0.850), trunk(0.130, 0.240, 0.140, 0.842), trunk(0.205, 0.215, 0.135, 0.790)], "hull", top="dark")
    b.loft([low(0.180, 0.250, 0.569, 0.135), low(0.600, 0.222, 0.505, 0.150), low(0.800, 0.163, 0.461, 0.190), low(0.930, 0.125, 0.432, 0.262),
            low(1.050, 0.089, 0.405, 0.318), low(1.105, 0.074, 0.392, 0.338)], ["nose"] * 4 + ["light"], floor=False)
    canopy(b, CANOPY)
    # Collar behind the canopy, roof intake with ribs, a double scoop on either side.
    b.loft([trunk(-0.035, 0.232, 0.40, 0.842), trunk(-0.005, 0.254, 0.40, 0.868), trunk(0.085, 0.256, 0.40, 0.866), trunk(0.110, 0.230, 0.40, 0.842)], "light", floor=False, cap=False)
    hull(b, [(-0.260, 0, 0.810, 0.060, 0.025, 0.018), (-0.080, 0, 0.862, 0.092, 0.042, 0.025), (0.135, 0, 0.880, 0.096, 0.040, 0.020), (0.140, 0, 0.880, 0.078, 0.026, 0.010),
             (0.050, 0, 0.880, 0.078, 0.026, 0.010)], ["hull", "hull", "olive", "duct"], top="duct")
    b.box((0, 0.112, 0.880), (0.030, 0.056, 0.060), "olive")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            with b.at(loc=(0.182, 0.130, 0.782), rot=(0, 52, 0)):
                hull(b, [(-0.220, 0, -0.022, 0.050, 0.020, 0.014), (-0.060, 0, 0, 0.076, 0.038, 0.022), (0, 0, 0, 0.076, 0.038, 0.022), (0.001, 0, 0, 0.058, 0.022, 0.012)], ["light", "olive", "olive"], top="duct")
    # Eye of the sensors under the overhanging lip, twin guns.
    b.lathe((0, 0.900, 0.262), [(0, -0.080, "gun"), (0.055, -0.058, "gun"), (0.082, 0.010, "gun")], 7)
    for x in (-0.044, 0.044):
        b.tube([(x, 0.90, 0.205), (x, 1.090, 0.205)], 0.022, 5, "gun", cap=True)


def side(b):
    """Right side: shoulder with two intakes, missile pod, outer nacelle, arm of the fan."""
    s, r = 0.30, 0.30
    hull(b, [(-0.225, 0.405, 0.585, 0.110, 0.055, 0.045), (-0.165, 0.412, 0.598, 0.168, 0.100, 0.065), (0.020, 0.425, 0.618, 0.200, 0.122, 0.075), (0.200, 0.428, 0.606, 0.200, 0.112, 0.060, s, r)],
         "hull", 2)
    hull(b, [(0.190, 0.428, 0.604, 0.208, 0.114, 0.050, s, r), (0.290, 0.430, 0.590, 0.200, 0.092, 0.045, s, r), (0.298, 0.430, 0.590, 0.190, 0.082, 0.040, s, r),
             (0.298, 0.430, 0.590, 0.166, 0.052, 0.030, s, r), (0.215, 0.430, 0.591, 0.160, 0.050, 0.030, s, r)], ["olive", "olive", "olive", "duct"], 2, floor=False, top="duct")
    hull(b, [(0.200, 0.430, 0.590, 0.026, 0.060, 0.006, s, r), (0.300, 0.430, 0.590, 0.021, 0.060, 0.006, s, r)], "olive")
    # Pod: warheads lie deep in a thick frame.
    hull(b, [(-0.200, 0.400, 0.360, 0.110, 0.085, 0.05), (-0.130, 0.412, 0.360, 0.172, 0.140, 0.07), (0.230, 0.420, 0.365, 0.182, 0.152, 0.07, s, 0.1)], "hull", 2)
    hull(b, [(0.220, 0.420, 0.365, 0.190, 0.160, 0.070, s, 0.1), (0.345, 0.420, 0.365, 0.188, 0.158, 0.070, s, 0.1), (0.358, 0.420, 0.365, 0.176, 0.146, 0.060, s, 0.1),
             (0.358, 0.420, 0.365, 0.152, 0.122, 0.045, s, 0.1), (0.255, 0.420, 0.365, 0.150, 0.120, 0.045, s, 0.1)], ["olive", "olive", "olive", "duct"], 2, floor=False, top="pit")
    # Upper lobe running into the drop-shaped nacelle with its landing light.
    hull(b, [(-0.290, 0.535, 0.430, 0.060, 0.060, 0.045), (-0.220, 0.555, 0.430, 0.108, 0.108, 0.070), (0.030, 0.572, 0.432, 0.116, 0.112, 0.070), (0.205, 0.572, 0.415, 0.085, 0.085, 0.055)], "light")
    hull(b, [(-0.300, 0.600, 0.290, 0.050, 0.055, 0.04), (-0.295, 0.600, 0.290, 0.070, 0.078, 0.05), (-0.225, 0.620, 0.295, 0.112, 0.120, 0.08), (-0.040, 0.640, 0.302, 0.122, 0.136, 0.09),
             (0.110, 0.650, 0.300, 0.106, 0.118, 0.08), (0.260, 0.678, 0.290, 0.058, 0.064, 0.050), (0.300, 0.684, 0.288, 0.047, 0.049, 0.042)],
         ["steel", "hull", "hull", "hull", "hull", "olive"], top="gun")
    with b.at(loc=(0.684, 0.304, 0.288), rot=(-90, 0, -10)):
        b.lathe((0, 0, 0), [(0.032, -0.02, "lamp"), (0.026, 0.012, "lamp"), (0, 0.020, "lamp")], 5)
    b.face([b.bm.verts.new((0.600 + 0.036 * math.cos(math.tau * k / 8), -0.304, 0.290 + 0.040 * math.sin(math.tau * k / 8))) for k in range(8)], "jet")
    # Arm and the tab on the housing of the fan.
    hull(b, [(-0.560, 0.142, 0.590, 0.050, 0.045, 0.02), (-0.300, 0.148, 0.590, 0.050, 0.060, 0.02)], "dark")
    b.slab([(-0.700, 0.500), (-0.560, 0.500), (-0.560, 0.630), (-0.640, 0.630)], "x", 0.470, 0.500, "olive")
    strut(b, 0.430, -0.020, 0.25)


def tail(b):
    with b.at(loc=TAIL_FAN):
        housing(b, TAIL_R, -0.050, 0.046, 11, 0.35, "hull", "olive")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            def wing(rows, part):
                """Lens-shaped sections: (x, z, back, front, half thickness, lean of the thickness)."""
                b.loft([[(x - n * w, (y0 + y1) / 2 + 0.02, z - m * w), (x, y0, z), (x + n * w, (y0 + y1) / 2 + 0.02, z + m * w), (x, y1, z)] for x, z, y0, y1, w, n, m in rows], part)

            b.loft([[(x, y0, z), (x, (y0 + y1) / 2, z - h), (x, y1, z), (x, (y0 + y1) / 2, z + h)] for x, y0, y1, z, h in ((0.105, -1.213, -1.087, 0.665, 0.040), (0.165, -1.290, -1.075, 0.665, 0.040), (0.250, -1.315, -1.130, 0.665, 0.038), (0.500, -1.400, -1.235, 0.665, 0.036))], "hull")
            wing([(0.485, 0.650, -1.410, -1.190, 0.042, 0.9, -0.4), (0.560, 0.840, -1.415, -1.235, 0.038, 0.9, -0.4), (0.632, 1.020, -1.425, -1.290, 0.030, 0.9, -0.4)], "team")
            wing([(0.485, 0.680, -1.410, -1.190, 0.042, -0.95, -0.25), (0.550, 0.420, -1.425, -1.285, 0.030, -0.95, -0.25)], "team")


def shape(b, variant):
    b.bone = "hull"
    fuselage(b)
    tail(b)
    strut(b, 0, 0.560, 0.20, lean=0.03)
    for s, colour in ((-1, "red"), (1, "green")):
        with b.at(mirror=s < 0):
            side(b)
            bulb(b, (0.757, -0.030, 0.345), 0.017, colour, (1, 0, 0.35))
            for i, (x, z) in enumerate(WAR):
                b.bone = "shot" if i == 1 else "hull"
                with b.at(loc=(x, 0.245 - 0.30 * (x - 0.420), z), rot=(-90, 0, 0)):
                    b.lathe((0, 0, 0), [(0.055, 0, "war"), (0.044, 0.058, "war"), (0, 0.090, "war")], 7)
            b.bone = "hull"
    bulb(b, (0, -1.283, 0.665), 0.016, "white", (0, -1, 0))
    b.bone = "beacon"
    bulb(b, (0, -0.330, 0.812), 0.019, "red")
    for name, at in FANS.items():
        b.bone = f"pod_{name}"
        with b.at(loc=at):
            housing(b, FAN_R, -0.105, 0.080, 16, 0.35, "team", "team")
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            blades(b, FAN_R, 0.012, 8, height=0.055)
    b.bone = "fan_t"
    with b.at(loc=TAIL_FAN):
        blades(b, TAIL_R, 0.008, 5, height=0.032)
    prune(b, keep=("pit", "war", "shot", "fan_l", "fan_r", "fan_t", "jet"), turns=24, ups=(3, 14, 32, 60))


JOINTS = {"hull": (None, (0, 0, 0.45)), "shot": ("hull", (0, 0.250, 0.365)), "beacon": ("hull", (0, -0.330, 0.800)), "fan_t": ("hull", TAIL_FAN),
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
    k = np.clip((u - 0.455) / 0.500, 0, 1)
    bow = np.maximum(np.sin(np.pi * k ** 0.85), 0)
    top = 0.358 + 0.018 * bow - 0.050 * k
    low_ = top - 0.158 * bow ** 0.8
    inside = (u > 0.455) & (u < 0.955)
    d = np.maximum(v - top, low_ - v)
    black, gum = step(0.012, 0.007, d) * inside, step(0.0, -0.004, d) * inside
    t.col[s] = mix(t.col[s], rgb(13, 11, 10), black)
    t.col[s] = mix(t.col[s], rgb(150, 20, 17), gum * step(0.006, -0.002, v - top + 0.42 * (top - low_)))
    saw = np.abs((u / 0.062) % 1 - 0.5) * 2
    tooth = np.maximum(step(0, 0.004, v - (top - 0.072 * saw * np.sqrt(bow))), step(0, 0.004, (low_ + 0.044 * saw * np.sqrt(bow)) - v))
    dirt = (0.80 + 0.20 * step(0.35, 0.55, noise(p[s], 22, 3, 17)))[:, None]
    t.col[s] = mix(t.col[s], rgb(205, 200, 180) * dirt, gum * tooth)
    eye = np.hypot((u - 0.790) / 0.048, (v - 0.418 - 0.18 * (0.790 - u)) / 0.023)
    t.col[s] = mix(t.col[s], rgb(13, 11, 10), step(1.34, 1.18, eye))
    t.col[s] = mix(t.col[s], rgb(205, 200, 180), step(1.0, 0.86, eye))
    t.col[s] = mix(t.col[s], rgb(13, 11, 10), step(0.016, 0.012, np.hypot(u - 0.798, v - 0.417)))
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
    # Tops of the shoulders in the owner's colour.
    s = t["hull"] & (n[:, 2] > 0.30) & (ax > 0.22) & (ax < 0.64) & (z > 0.60) & (y < 0.20) & (y > -0.24)
    border(t, s, m.box(ax[s], y[s] + 0.30 * (ax[s] - 0.424), 0.268, 0.580, -0.165, 0.160, 0.05))
    # Joints: rings of the boom, the middle of the nacelle, the flap of the nose.
    s = t["hull"] & (ax < 0.17) & (y < -0.45)
    for at in (0.690, 0.905, 1.060):
        m.seam(t, s, y[s] + at, "flap")
    m.darken(t, s, 6 * step(-0.900, -0.912, y[s]))
    m.darken(t, s, -6 * step(-0.690, -0.702, y[s]))
    s = t["hull"] & (ax > 0.52) & (z < 0.47)
    m.seam(t, s, y[s] + 0.080, "flap")
    m.darken(t, s, 7 * step(-0.075, -0.087, y[s]))
    m.darken(t, t["hull"] & (ax > 0.20) & (z > 0.47) & (ax < 0.66), 5)  # the shoulders a tone darker than the boom
    s = t["nose"] & (z > 0.385) & (np.abs(n[:, 0]) > 0.3)
    m.seam(t, s, y[s] - 0.640 - 0.4 * (z[s] - 0.44), "flap")
    # Slots of the engine on the flank of the shoulder.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.7) & (ax > 0.52) & (z > 0.50) & (y < 0.12)
    m.vent(t, s, y[s] + 0.25 * (z[s] - 0.6), z[s], (-0.110, 0.030, 0.560, 0.650), 0.020, 0.017)
    s = t["nose"] & (np.abs(n[:, 0]) > 0.5) & (y > 0.38) & (y < 0.62)
    letters(t, s, "12", side[s] * (y[s] - 0.500), z[s] - 0.428, 0.090, worn=0.06, plate=False)
    s = t["hull"] & (ax < 0.17) & (np.abs(n[:, 0]) > 0.5) & (y > -0.92) & (y < -0.66)
    letters(t, s, "GDI", side[s] * (y[s] + 0.800), z[s] - 0.605, 0.085, worn=0.08, plate=False)
    # Chequered star between the warheads.
    s = t["pit"]
    a, c = ax[s] - 0.420, z[s] - 0.365
    arms = np.minimum(np.abs(a - c), np.abs(a + c)) < 0.030
    check = (np.floor((a + c) / 0.044) + np.floor((a - c) / 0.044)) % 2 < 1
    t.col[s] = np.where((arms & check)[:, None], rgb(150, 122, 32), t.col[s])
    s = t["war"]
    t.col[s], t.rough[s], t.metal[s], t.glow[s] = rgb(158, 22, 20), 0.40, 0.0, rgb(40, 4, 3)
    # Soot behind the exhausts.
    s = t["hull light"] & (ax > 0.52) & (y < -0.10)
    m.smudge(t, s, "gap", 0.65 * step(-0.13, -0.30, y[s]))


TONES = (("hull", "top", -12, 1.22), ("hull", "side", -12, 1.22), ("nose", "all", -11, 1.20), ("light", "all", -11, 1.20), ("olive", "all", -6, 1.13))


def paint(t, variant):
    orca_paint(t, layout, "hull nose light olive team", TONES)
    shark(t)
    panes(t, CANOPY)
