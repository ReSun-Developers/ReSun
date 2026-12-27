"""Nod Mobile Repair Vehicle, 1.7 m long and 1.5 m high. Front is +Y.

Size, layout and team areas after the original voxel model (REPAIR, 0.059 m per voxel), details after its sidebar icon:
tracks under two long sponsons in the owner's colour that reach past the bow like prongs, pale plates along their outer
sides, a flat dark deck with a small hatch, at the back a raised console from which a big hydraulic arm rises, bends
forward and ends in a pair of jaws above the front deck."""
import math

from gdi_mcv import ring
from nod_artillery import plate
from nod_tick_tank import darken, sign

NAME = "nod_mobile_repair_vehicle"
FOLDER, ART = "vehicles/nod", "vehicles/nod_mobile_repair_vehicle_art.tres"
SIZE = 1024
PARTS = ["hull", "deck", "team", "plate", "hatch", "steel", "dark", "track", "well", "wheel", "lamp", "tail", "arm", "rod", "jaw"]

# Wheels of a track: (y, height of the axle, radius).
WHEELS = {"idler": (0.475, 0.205, 0.088), "w0": (0.270, 0.098, 0.072), "w1": (0.055, 0.098, 0.072), "w2": (-0.160, 0.098, 0.072),
          "w3": (-0.375, 0.098, 0.072), "sprocket": (-0.585, 0.200, 0.080)}
TRACK_X = (0.385, 0.560)
SHOULDER, ELBOW, WRIST = (0.0, -0.625, 0.800), (0.0, -0.440, 1.330), (0.0, 0.185, 1.165)


def disc(b, x0, x1, y, z, r, part, segs=12):
    """Round boss across the arm."""
    b.tube([(x0, y, z), (x1, y, z)], r, segs, part, cap=True)


def track(b):
    outer = [(-0.500, 0.0), (0.385, 0.0), (0.535, 0.082), (0.600, 0.180), (0.590, 0.260), (0.535, 0.310), (-0.640, 0.310), (-0.700, 0.255), (-0.700, 0.165), (-0.640, 0.075)]
    cy, cz = -0.05, 0.155
    inner = [(y - math.copysign(0.030, y - cy), z - math.copysign(0.028, z - cz)) for y, z in outer]
    x0, x1 = TRACK_X
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    b.loft([put(outer, x0), put(outer, x1), put(inner, x1), put(inner, x1 - 0.060)], ["track", "track", "well"], top="well")


def side(b):
    """Right side: sponson with its prong, pale plates."""
    def box(y, x1, z0, z1, c=0.028):
        return ring(y, [(0.272, z0), (x1, z0), (x1, z1 - c), (x1 - c, z1), (0.272 + c, z1), (0.272, z1 - c)])

    # Prong: the tip hangs down, then two steps up to the long part.
    b.loft([box(0.440, 0.590, 0.385, 0.478), box(0.655, 0.590, 0.350, 0.478), box(0.685, 0.590, 0.330, 0.428), box(0.770, 0.590, 0.290, 0.424),
            box(0.790, 0.590, 0.232, 0.423), box(0.822, 0.590, 0.232, 0.421), box(0.856, 0.580, 0.236, 0.385)], "team")
    b.loft([box(-0.856, 0.540, 0.265, 0.395), box(-0.800, 0.545, 0.240, 0.470), box(-0.735, 0.545, 0.240, 0.535), box(0.125, 0.545, 0.300, 0.535),
            box(0.165, 0.545, 0.330, 0.482), box(0.445, 0.545, 0.375, 0.482)], "team")
    # Side plate with a slanting front edge, a bright rail along its top that follows the step.
    plate(b, [(-0.800, 0.236), (0.300, 0.236), (0.455, 0.400), (0.455, 0.455), (0.160, 0.455), (0.130, 0.480), (-0.760, 0.480), (-0.856, 0.400), (-0.856, 0.280)], 0.540, 0.606, 0.010, "plate")
    b.loft([ring(-0.862, [(0.520, 0.300), (0.612, 0.300), (0.612, 0.385), (0.585, 0.410), (0.520, 0.410)]),
            ring(-0.755, [(0.520, 0.440), (0.618, 0.440), (0.618, 0.510), (0.585, 0.545), (0.520, 0.545)]),
            ring(0.128, [(0.520, 0.440), (0.618, 0.440), (0.618, 0.510), (0.585, 0.545), (0.520, 0.545)]),
            ring(0.168, [(0.520, 0.410), (0.618, 0.410), (0.618, 0.460), (0.590, 0.492), (0.520, 0.492)]),
            ring(0.450, [(0.520, 0.410), (0.618, 0.410), (0.618, 0.460), (0.590, 0.492), (0.520, 0.492)]),
            ring(0.472, [(0.540, 0.420), (0.605, 0.420), (0.605, 0.450), (0.580, 0.470), (0.540, 0.470)])], "hatch")
    b.box((0.405, -0.852, 0.325), (0.130, 0.024, 0.042), "tail", floor=True)


def hull(b):
    def cut(y, hw, z0, z1, c=0.02):
        return ring(y, [(-hw, z0), (hw, z0), (hw, z1 - c), (hw - c, z1), (-hw + c, z1), (-hw, z1 - c)])

    # Lower body with a stepped bow, then the raised deck.
    b.loft([cut(-0.815, 0.276, 0.200, 0.420), cut(-0.770, 0.276, 0.125, 0.520), cut(0.600, 0.276, 0.125, 0.520), cut(0.690, 0.276, 0.250, 0.505),
            cut(0.735, 0.276, 0.330, 0.455)], "hull")
    b.loft([cut(-0.765, 0.262, 0.500, 0.560), cut(-0.690, 0.262, 0.500, 0.592), cut(0.255, 0.262, 0.500, 0.592), cut(0.335, 0.262, 0.500, 0.545)], "deck")
    for x in (-0.215, 0.215):
        b.box((x, 0.480, 0.532), (0.060, 0.330, 0.045), "deck", taper=0.012)
    b.box((0, 0.672, 0.522), (0.300, 0.050, 0.040), "deck", taper=0.012)
    # Hatch in the front deck.
    b.box((0.0, 0.490, 0.548), (0.270, 0.250, 0.060), "steel", taper=0.012)
    b.box((0.015, 0.500, 0.590), (0.200, 0.190, 0.040), "hatch", taper=0.022)
    # Headlights in the bow.
    for x in (-0.180, 0.180):
        b.beam((x, 0.700, 0.400), (x, 0.762, 0.396), 0.130, 0.080, "dark")
        b.beam((x, 0.757, 0.3965), (x, 0.770, 0.3955), 0.098, 0.050, "lamp")
    # Radiator in the tail.
    b.box((0, -0.812, 0.330), (0.400, 0.036, 0.170), "dark", floor=True)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            side(b)
            track(b)
            # Console: a stepped wall in the owner's colour on either side of a trough.
            def wall(y, x1, z1, c=0.022):
                return ring(y, [(0.082, 0.585), (x1, 0.585), (x1, z1 - c), (x1 - c, z1), (0.082 + c, z1), (0.082, z1 - c)])

            b.loft([wall(-0.705, 0.245, 0.700), wall(-0.670, 0.268, 0.770), wall(-0.160, 0.262, 0.770), wall(-0.125, 0.244, 0.716), wall(0.070, 0.236, 0.712),
                    wall(0.100, 0.220, 0.660), wall(0.190, 0.214, 0.655), wall(0.225, 0.205, 0.622)], "team")
            b.box((0.262, -0.420, 0.660), (0.040, 0.260, 0.085), "team", floor=True, taper=0.008)
    b.prism([(-0.09, -0.40, 0.585), (0.09, -0.40, 0.585), (0.09, 0.165, 0.585), (-0.09, 0.165, 0.585)],
            [(-0.09, -0.40, 0.690), (0.09, -0.40, 0.690), (0.09, 0.140, 0.622), (-0.09, 0.140, 0.622)], "team")
    # Operator's seat in front of the arm.
    b.box((0, -0.400, 0.722), (0.168, 0.150, 0.085), "hatch", taper=0.006)
    b.slab([(-0.480, 0.720), (-0.425, 0.720), (-0.430, 0.900), (-0.450, 0.935), (-0.490, 0.935)], "x", -0.082, 0.082, "hatch")
    # Foot of the arm.
    b.box((0, -0.640, 0.680), (0.300, 0.230, 0.200), "steel", taper=0.018)


def mast(b):
    """Two cheeks with a hydraulic ram between them."""
    y, z = SHOULDER[1:]
    line = [(y - 0.115, z - 0.075), (y + 0.115, z - 0.075), (y + 0.135, z + 0.060), (-0.360, 1.290), (-0.365, 1.375), (-0.440, 1.415), (-0.510, 1.375), (-0.545, 1.250), (y - 0.055, z + 0.200), (y - 0.115, z + 0.080)]
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            plate(b, line, 0.090, 0.146, 0.014, "arm")
            b.face([b.bm.verts.new((0.090, u, v)) for u, v in line[::-1]], "arm")
            disc(b, 0.10, 0.160, *SHOULDER[1:], 0.052, "steel")
            disc(b, 0.10, 0.160, *ELBOW[1:], 0.048, "steel")
    b.box((0, y - 0.020, z + 0.060), (0.190, 0.150, 0.230), "dark", floor=True, taper=0.010)
    b.tube([(0, y + 0.020, z + 0.10), (0, -0.505, 1.110)], 0.050, 8, "arm", cap=True)
    b.tube([(0, -0.510, 1.100), (0, -0.455, 1.300)], 0.028, 7, "rod")


def boom(b):
    outline = [(-0.520, 1.300), (-0.440, 1.235), (-0.060, 1.250), (0.010, 1.222), (0.115, 1.105), (0.185, 1.085), (0.250, 1.120), (0.262, 1.190), (0.075, 1.425), (0.010, 1.470), (-0.440, 1.478), (-0.510, 1.430)]
    b.slab(outline, "x", -0.080, 0.080, "arm")
    # Thicker box around the middle, bosses, a ram along the top that works the wrist.
    b.slab([(-0.380, 1.262), (-0.100, 1.262), (-0.040, 1.300), (-0.040, 1.420), (-0.090, 1.456), (-0.380, 1.456), (-0.420, 1.415), (-0.420, 1.300)], "x", -0.094, 0.094, "dark")
    disc(b, -0.100, 0.100, *WRIST[1:], 0.050, "steel")
    b.box((0, -0.290, 1.492), (0.080, 0.070, 0.050), "arm", taper=0.006)
    b.tube([(0, -0.330, 1.510), (0, -0.060, 1.510), (0, -0.055, 1.510)], [0.034, 0.034, 0.024], 8, "arm", cap=True)
    b.tube([(0, -0.070, 1.510), (0, 0.085, 1.450)], 0.018, 6, "rod")
    b.beam((0, 0.070, 1.462), (0, 0.235, 1.215), 0.050, 0.034, "arm")


def tool(b):
    y, z = WRIST[1:]
    b.slab([(y - 0.050, z - 0.075), (y + 0.120, z - 0.095), (y + 0.150, z - 0.060), (y + 0.150, z + 0.050), (y + 0.115, z + 0.080), (y - 0.040, z + 0.065)], "x", -0.090, 0.090, "arm")
    b.tube([(0, y + 0.140, z - 0.010), (0, y + 0.215, z - 0.010), (0, y + 0.240, z - 0.010)], [0.030, 0.026, 0.012], 7, "rod", cap=True)


def jaw(b):
    """Right one of the two."""
    y, z = WRIST[1:]
    line = [(y + 0.110, z - 0.080), (y + 0.260, z - 0.098), (y + 0.335, z - 0.080), (y + 0.345, z - 0.015), (y + 0.290, z + 0.055), (y + 0.110, z + 0.060)]
    b.slab(line, "x", 0.040, 0.092, "jaw")


def shape(b, variant):
    b.bone = "hull"
    hull(b)
    for name, (y, z, r) in WHEELS.items():
        b.bone = name
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                with b.at(loc=(TRACK_X[1] - 0.060, y, z), rot=(0, 90, 0)):
                    b.lathe((0, 0, 0), [(r, 0.0, "wheel"), (r, 0.046, "wheel"), (r * 0.45, 0.036, "wheel"), (0, 0.058, "wheel")], 10)
    b.bone = "mast"
    mast(b)
    b.bone = "boom"
    boom(b)
    b.bone = "tool"
    tool(b)
    for s, name in ((1, "jaw_r"), (-1, "jaw_l")):
        b.bone = name
        with b.at(mirror=s < 0):
            jaw(b)


JOINTS = {"hull": (None, (0, 0, 0.2)), **{n: (None, (0, y, z)) for n, (y, z, r) in WHEELS.items()},
          "mast": ("hull", SHOULDER), "boom": ("mast", ELBOW), "tool": ("boom", WRIST),
          "jaw_r": ("tool", (0.066, WRIST[1] + 0.110, WRIST[2])), "jaw_l": ("tool", (-0.066, WRIST[1] + 0.110, WRIST[2]))}


def arm(mast, boom, tool, jaws, turn=0.0):
    return {"mast": ((0, 0, 0), (mast, 0, turn)), "boom": ((0, 0, 0), (boom, 0, 0)), "tool": ((0, 0, 0), (tool, 0, 0)),
            "jaw_r": ((0, 0, 0), (0, 0, -jaws)), "jaw_l": ((0, 0, 0), (0, 0, jaws))}


def idle(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.0012 * math.sin(16 * a)), (0, 0.06 * math.sin(12 * a), 0)),
            **arm(0.8 * math.sin(a), 1.4 * math.sin(a + 0.8), 2.5 * math.sin(a + 1.6), 4 + 4 * math.sin(2 * a), 1.2 * math.sin(a))}


def move(t):
    """7 turns of the road wheels at 3.6 m/s."""
    a = math.tau * t
    pose = {"hull": ((0, 0, 0.004 * math.sin(3 * a)), (0.6 * math.sin(2 * a), 0.35 * math.sin(3 * a + 1), 0)),
            **arm(0.5 * math.sin(2 * a - 0.6), 0.8 * math.sin(2 * a - 1.0), 0.6 * math.sin(2 * a - 1.4), 2, 0.4 * math.sin(a))}
    for name, (_, _, r) in WHEELS.items():
        pose[name] = ((0, 0, 0), (-360 * (7 if name[0] == "w" else 6) * t, 0, 0))
    return pose


def fire(t):
    """Reaches down over the bow, works with the jaws and comes back."""
    from buildup_poses import ramp

    k = ramp(t, 0, 0.30, "smooth") * (1 - ramp(t, 0.72, 1, "smooth"))
    work = k * math.sin(math.tau * 6 * t)
    return {"hull": ((0, 0, -0.004 * k), (-0.8 * k, 0, 0)), **arm(-13 * k, -15 * k + 1.0 * work, 14 * k + 3 * work, 2 + 14 * k * abs(math.sin(math.tau * 3 * t)), 3 * work)}


CLIPS = {"idle": (4.0, idle), "move": (0.9, move), "fire": (1.4, fire)}


def paint(t, variant):
    import numpy as np
    from gdi_mcv import outline
    from paint_lib import armour, line, metal, mix, noise, rgb, step, team_paint

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    armour(t, t["hull"], rgb(60, 60, 65), 0.9, 0.5)
    armour(t, t["deck"], rgb(82, 82, 87), 0.9, 0.4)
    armour(t, t["plate"], rgb(146, 146, 151), 0.8, 0.6)
    armour(t, t["hatch"], rgb(178, 178, 182), 0.8, 0.4)
    armour(t, t["arm"], rgb(76, 76, 81), 1.0, 0.4)
    team_paint(t, t["team"], 0.84, 0.69)
    metal(t, t["steel"], rgb(112, 112, 118), 0.9, 0.45, 0.7)
    metal(t, t["dark"], rgb(42, 42, 46), 0.8, 0.6, 0.4)
    metal(t, t["jaw"], rgb(62, 62, 67), 1.4, 0.5, 0.6)
    metal(t, t["rod"], rgb(190, 190, 196), 0.6, 0.25, 0.9)
    metal(t, t["well"], rgb(36, 35, 35), 0.5, 0.8, 0.2)
    # Tracks: bars across the links.
    s = t["track"]
    metal(t, s, rgb(64, 62, 61), 1.0, 0.75, 0.5)
    rim = np.abs(n[s, 0]) > 0.7
    along = np.where((np.abs(n[s, 1]) > 0.6) | rim & (np.abs(y[s] + 0.05) > 0.57), z[s], y[s])
    bars = line(along, 0.048, 0.023)
    t.col[s] *= (0.55 + 0.75 * bars)[:, None]
    t.h[s] += 0.005 * bars
    # Wheels: bright rim and hub with five bolts.
    s = t["wheel"]
    metal(t, s, rgb(134, 134, 140), 0.9, 0.5, 0.6)
    axles = np.array([(a, b) for a, b, _ in WHEELS.values()])
    radii = np.array([r for *_, r in WHEELS.values()])
    d = np.hypot(y[s, None] - axles[:, 0], z[s, None] - axles[:, 1])
    k = np.argmin(d, axis=1)
    r = d[np.arange(len(k)), k] / radii[k]
    a = np.degrees(np.arctan2(z[s] - axles[k, 1], y[s] - axles[k, 0]))
    bolt = step(0.15, 0.10, np.hypot(r - 0.62, ((a + 36) % 72 - 36) * np.radians(1) * 0.62))
    dark = np.maximum(bolt, 0.8 * step(0.88, 0.94, r))
    t.col[s] *= 1 - 0.75 * dark[:, None]
    # Side plates: three vents, two joints; the sign comes last, near the back.
    s = t["plate"] & (np.abs(n[:, 0]) > 0.8)
    for c in (0.065, -0.235, -0.545):
        near = step(0.056, 0.050, np.abs(y[s] - c)) * step(0.026, 0.021, np.abs(z[s] - 0.395))
        darken(t, s, near * (0.45 + 0.55 * line(y[s] - c, 0.026, 0.012)), 0.85, 0.006)
    darken(t, s, np.maximum.reduce([line(y[s] - c, 9, 0.008) for c in (-0.085, -0.390)]), 0.6)
    bolts = step(0.010, 0.006, np.hypot((y[s] + 0.0125) % 0.155 - 0.0775, z[s] - 0.268)) * (y[s] < 0.28)
    darken(t, s, bolts, 0.55)
    # Sponsons: one line that follows the edge of the long cover, bolts on the prong.
    s = t["team"] & (n[:, 2] > 0.8) & (ax > 0.28) & (z > 0.50)
    darken(t, s, outline(ax[s], y[s], 0.405, -0.300, 0.085, 0.385, 0.02, 0.008), 0.55)
    s = t["team"] & (n[:, 2] > 0.8) & (ax > 0.28) & (y > 0.17)
    darken(t, s, step(0.010, 0.006, np.hypot(np.abs(ax[s] - 0.430) - 0.105, np.minimum(np.abs(y[s] - 0.215), np.abs(y[s] - 0.620)))), 0.7)
    s = t["team"] & (n[:, 1] > 0.8) & (y > 0.80) & (ax > 0.28)
    darken(t, s, line(z[s] - 0.305, 0.034, 0.013) * step(0.095, 0.088, np.abs(ax[s] - 0.430)) * step(0.045, 0.040, np.abs(z[s] - 0.305)), 0.75, 0.005)
    # Trough of the console.
    s = t["team"] & (ax < 0.081) & (z > 0.60)
    darken(t, s, line(y[s], 0.050, 0.014) * (n[s, 2] > 0.7) * step(0.066, 0.060, ax[s]), 0.65, 0.004)
    # Deck: joint across, grips; louvres in the tail.
    s = t["deck"] & (n[:, 2] > 0.8) & (z > 0.57)
    darken(t, s, line(y[s] - 0.232, 9, 0.008), 0.6)
    s = t["dark"] & (n[:, 1] < -0.8) & (y < -0.80)
    t.col[s] *= 1.8
    darken(t, s, line(z[s], 0.034, 0.016), 0.85, 0.008)
    s = t["hatch"] & (n[:, 2] > 0.8) & (y > 0.38) & (ax < 0.13)
    darken(t, s, np.maximum(outline(x[s], y[s], 0.015, 0.500, 0.058, 0.052, 0.015, 0.007), step(0.014, 0.010, np.abs(x[s] - 0.015)) * step(0.030, 0.025, np.abs(y[s] - 0.500))), 0.65)
    s = t["hatch"] & (n[:, 1] > 0.8) & (z > 0.77) & (y < -0.3)
    darken(t, s, outline(x[s], z[s], 0, 0.850, 0.055, 0.050, 0.015, 0.008), 0.6)
    # Arm: seams along the cheeks, wear near the jaws' teeth.
    s = t["dark"] & (z > 1.2) & (np.abs(n[:, 0]) > 0.8)
    darken(t, s, outline(y[s], z[s], -0.230, 1.360, 0.140, 0.062, 0.02, 0.008), 0.7)
    s = t["jaw"]
    t.col[s] = mix(t.col[s], rgb(150, 150, 156), 0.6 * step(WRIST[1] + 0.27, WRIST[1] + 0.33, y[s]))
    darken(t, s, line(y[s], 0.026, 0.010) * (y[s] > WRIST[1] + 0.20) * (np.abs(n[s, 0]) > 0.8) * (ax[s] < 0.06), 0.7)
    for name, colour, glow in (("lamp", (255, 250, 232), (255, 244, 210)), ("tail", (190, 24, 16), (220, 26, 14))):
        s = t[name]
        t.col[s], t.glow[s], t.rough[s] = rgb(*colour), rgb(*glow), 0.22
    s = t["hull team plate steel"]
    dust = step(0.36, 0.10, z[s] + 0.14 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.36 * dust * (1 - 0.6 * t.team[s]))
    s = t["plate"] & (np.abs(n[:, 0]) > 0.8)
    sign(t, s, np.sign(x[s]) * (y[s] + 0.703), z[s] - 0.336, 0.205)
