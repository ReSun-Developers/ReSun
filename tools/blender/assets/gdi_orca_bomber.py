"""Orca bomber, 2.6 m long and 2.4 m wide. Front is +Y.

Follows Westwood's renders of the final version part by part (ob_canyn, ob_lftof; cockpit, claws, doors and tail also from orca000 to
orca005): blunt snout over a pair of lights, flat-paned canopy, intakes like ears on the cheeks, two wide wing blocks with armour
ribs and claws in front, a big air intake on each, red bombs hanging in the open belly of the blocks, two-part bay doors spread out
like drooping wings with GDI's sign on them, two lift fans behind the blocks, two booms joined by a cross bar, a small fan in each fin.
Nothing shoots forwards. Length, width and height after the original voxel model (ORCAB, 0.059 m per voxel)."""
import math

from gdi_orca_fighter import (base_paint, blades, bulb, canopy, canopy_lines, colours_of, ease, frames, housing, hull, low, outline, skin, spin,
                              strut, trunk, unseen)

NAME = "gdi_orca_bomber"
FOLDER = "aircraft/gdi"
ART = "aircraft/gdi_orca_bomber_art.tres"
SIZE = 1024
GRADE = (0, 0.85, 1.06)  # see paint_lib.grade
PARTS = ["hull", "nose", "light", "olive", "rib", "door", "fin", "glass", "steel", "dark", "lip", "duct", "blade", "hub", "pit",
         "bomb", "jet", "lamp", "red", "green", "white", "gun"]
BEVEL = 0.009
FANS = {"l": (-0.850, -0.470, 0.500), "r": (0.850, -0.470, 0.500)}
FAN_R = 0.345
CANOPY = [(0.080, 1.090, 0.475), (0.208, 0.820, 0.530), (0.098, 0.780, 0.765), (0.230, 0.545, 0.570), (0.220, 0.470, 0.690), (0.112, 0.450, 0.798)]
BOOM = 0.420
# Fin: foot on the boom, lean to the outside, middle of its fan along the fin.
FIN, LEAN, FIN_FAN, FIN_R = (BOOM + 0.010, 0, 0.660), 23.0, (-1.185, 0.215), 0.098
# Doors: hinge, droop of the upper part, its length, droop of the flap.
HINGE, DROOP, SPAN, FLAP = (0.795, 0.622), 13.0, 0.315, 70.0
KNEE = (HINGE[0] + SPAN * math.cos(math.radians(DROOP)), HINGE[1] - SPAN * math.sin(math.radians(DROOP)))
AXIS = (math.cos(math.radians(LEAN)), 0, -math.sin(math.radians(LEAN)))


def fin_fan(s):
    """Middle of the fan in the fin on side s (-1 left, 1 right)."""
    a, z = math.radians(LEAN), FIN_FAN[1]
    return (s * (FIN[0] + z * math.sin(a)), FIN_FAN[0], FIN[2] + z * math.cos(a))


def middle(b):
    b.loft([trunk(-0.250, 0.110, 0.430, 0.690), trunk(-0.130, 0.205, 0.290, 0.745), trunk(0.100, 0.236, 0.225, 0.785), trunk(0.420, 0.240, 0.205, 0.800),
            trunk(0.500, 0.232, 0.205, 0.785), trunk(0.550, 0.205, 0.205, 0.735)], "hull", top="dark")
    b.loft([low(0.500, 0.236, 0.576, 0.205), low(0.820, 0.212, 0.531, 0.195), low(0.980, 0.142, 0.498, 0.255), low(1.090, 0.104, 0.474, 0.330)], "nose", floor=False, top="gun")
    canopy(b, CANOPY)
    # Blunt snout, overhanging a pair of lights.
    hull(b, [(1.060, 0, 0.428, 0.098, 0.062, 0.035), (1.150, 0, 0.430, 0.100, 0.066, 0.035), (1.236, 0, 0.420, 0.070, 0.042, 0.030)], "light", 2)
    hull(b, [(0.960, 0, 0.325, 0.060, 0.034, 0.012), (1.120, 0, 0.330, 0.072, 0.036, 0.014)], "steel")
    for x, part in ((-0.036, "lamp"), (0.036, "lamp")):
        with b.at(loc=(x, 1.115, 0.330), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.030, 0, "gun"), (0.025, 0.022, part), (0, 0.030, part)], 8)
    # Spine: roof intake, hump, ribbed nozzle at its end.
    hull(b, [(-0.260, 0, 0.665, 0.070, 0.045, 0.030), (-0.080, 0, 0.755, 0.092, 0.060, 0.035), (0.250, 0, 0.800, 0.098, 0.048, 0.030), (0.500, 0, 0.815, 0.092, 0.034, 0.018),
             (0.505, 0, 0.815, 0.076, 0.021, 0.010), (0.440, 0, 0.815, 0.076, 0.021, 0.010)], ["hull", "hull", "light", "lip", "duct"], top="duct")
    b.box((0, 0.485, 0.815), (0.014, 0.036, 0.044), "lip")
    with b.at(loc=(0, -0.240, 0.580), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.090, 0, "dark"), (0.092, 0.110, "dark"), (0.064, 0.110, "jet"), (0, 0.050, "jet")], 8)
    strut(b, 0, 0.660, 0.24, foot=(0.056, 0.120), width=0.048, lean=0.02)


def xloft(b, x0, a, x1, c, part):
    """Block between two outlines of (y, z), counter-clockwise seen from +X."""
    b.loft([[(x0, y, z) for y, z in a], [(x1, y, z) for y, z in c]], part)


def wing(b):
    """Right wing block with its open bay."""
    roof = [(-0.045, 0.590), (0.530, 0.590), (0.530, 0.655), (-0.045, 0.655)]
    xloft(b, 0.170, roof, 0.795, [(y, z - 0.022) for y, z in roof], "hull")
    # Front: dark body, thick armour ribs over it, claws in the gaps.
    xloft(b, 0.170, [(0.465, 0.275), (0.535, 0.275), (0.625, 0.460), (0.530, 0.620), (0.465, 0.620)], 0.785, [(0.465, 0.275), (0.535, 0.275), (0.625, 0.450), (0.530, 0.600), (0.465, 0.600)], "dark")
    for x0, x1, k in ((0.180, 0.295, 0), (0.405, 0.540, 0.004), (0.650, 0.800, 0.010)):
        rib = [(0.462, 0.250), (0.560, 0.250), (0.690, 0.445 - k), (0.660, 0.520 - k), (0.555, 0.672 - k), (0.440, 0.672 - k)]
        xloft(b, x0, rib, x1, rib, "rib")
    for x in (0.350, 0.595):
        hull(b, [(0.480, x, 0.530, 0.040, 0.050, 0.014), (0.650, x, 0.520, 0.042, 0.044, 0.018), (0.672, x, 0.512, 0.030, 0.030, 0.014)], "rib")
        b.loft([[(x + sx * h, y, z) for sx, y in ((-1, y0), (1, y0), (1, y1), (-1, y1))] for h, y0, y1, z in
                ((0.028, 0.555, 0.640, 0.225), (0.040, 0.545, 0.680, 0.255), (0.043, 0.540, 0.715, 0.400), (0.034, 0.550, 0.690, 0.455))], "rib")
        b.lathe((x, 0.603, 0.0), [(0, 0.186, "gun"), (0.026, 0.186, "gun"), (0.030, 0.230, "gun")], 6)
    # Back wedge and the inside of the bay.
    xloft(b, 0.170, [(-0.060, 0.260), (0.020, 0.260), (0.020, 0.640), (-0.045, 0.640), (-0.150, 0.460)], 0.800, [(-0.050, 0.260), (0.020, 0.260), (0.020, 0.620), (-0.045, 0.620), (-0.120, 0.450)], "rib")
    v = lambda *pts: b.face([b.bm.verts.new(p) for p in pts], "pit")
    v((0.265, 0.020, 0.225), (0.265, 0.462, 0.225), (0.265, 0.462, 0.590), (0.265, 0.020, 0.590))
    v((0.265, 0.020, 0.588), (0.265, 0.462, 0.588), (0.795, 0.462, 0.567), (0.795, 0.020, 0.567))
    b.beam((0.780, 0.020, 0.290), (0.780, 0.462, 0.290), 0.022, 0.030, "dark")
    # Air intake along the block, sloping down to the boom; low plate beside it with two hinge claws of the door.
    hull(b, [(-0.340, 0.430, 0.585, 0.070, 0.040, 0.025), (-0.100, 0.438, 0.698, 0.146, 0.076, 0.040), (0.440, 0.440, 0.712, 0.155, 0.084, 0.040),
             (0.560, 0.440, 0.704, 0.148, 0.074, 0.035, 0, 0.35), (0.660, 0.440, 0.690, 0.142, 0.064, 0.030, 0, 0.35), (0.666, 0.440, 0.690, 0.120, 0.043, 0.022, 0, 0.35), (0.500, 0.440, 0.690, 0.116, 0.040, 0.022, 0, 0.35)],
         ["hull", "olive", "olive", "olive", "olive", "duct"], 2, top="duct")
    b.prism([(0.615, -0.015, 0.630), (0.780, -0.015, 0.625), (0.780, 0.430, 0.625), (0.615, 0.430, 0.630)],
            [(0.625, 0.000, 0.668), (0.765, 0.000, 0.660), (0.765, 0.415, 0.660), (0.625, 0.415, 0.668)], "light")
    strut(b, 0.500, -0.015, 0.28, foot=(0.066, 0.130), width=0.052)


def door(b, name):
    b.bone = f"door_{name}"
    with b.at(loc=(HINGE[0], 0, HINGE[1]), rot=(0, DROOP, 0)):
        b.box((SPAN / 2, 0.240, 0), (SPAN, 0.500, 0.034), "door", floor=True)
        for y in (0.005, 0.475):
            b.box((SPAN / 2 + 0.010, y, 0.006), (SPAN - 0.010, 0.034, 0.062), "olive", floor=True)
        for y in (0.105, 0.375):
            b.box((0.030, y, 0.030), (0.140, 0.036, 0.030), "dark")
    b.bone = f"flap_{name}"
    with b.at(loc=(KNEE[0], 0, KNEE[1]), rot=(0, FLAP, 0)):
        shape_ = [(0, -0.012), (0.235, 0.000), (0.300, 0.420), (0.265, 0.492), (0, 0.492)]
        b.slab(shape_, "z", -0.016, 0.018, "door")
        for y in (0.120, 0.360):
            b.box((0.105, y, 0.028), (0.170, 0.034, 0.024), "dark")
        b.box((0.004, 0.240, 0.004), (0.034, 0.480, 0.046), "olive", floor=True)
    b.bone = "hull"


def tail(b):
    """Right boom with its fin."""
    x = BOOM
    def round_(y, z, r, k=1.0):
        return (y, x, z, r, r * k, r * min(k, 1) * 0.92)

    b.loft([[(x + r * math.cos(a), -1.225 - d, 0.645 + r * math.sin(a)) for a in (math.tau * k / 6 for k in range(6))] for r, d in ((0.038, 0), (0.030, 0.050))], "dark", top="white", floor=False)
    hull(b, [round_(-1.230, 0.645, 0.050), round_(-1.050, 0.638, 0.064), round_(-0.480, 0.568, 0.118), round_(-0.060, 0.520, 0.142)], "hull", 2)
    # Half of the cross bar, wider at the boom.
    def bar(px, y0, y1, h):
        return [(px, y0, 0.640), (px, y0 + 0.35 * (y1 - y0), 0.640 - h), (px, y1 - 0.2 * (y1 - y0), 0.640 - h), (px, y1, 0.640),
                (px, y1 - 0.2 * (y1 - y0), 0.640 + h), (px, y0 + 0.35 * (y1 - y0), 0.640 + h)]
    b.loft([bar(0, -1.165, -1.000, 0.022), bar(0.280, -1.165, -1.000, 0.022), bar(0.385, -1.215, -0.910, 0.030)], "light", floor=False, cap=False)
    with b.at(loc=FIN, rot=(0, LEAN, 0)):
        def sheet(rows, part):
            """Lens-shaped sections (z, back, front, half thickness)."""
            b.loft([[(-w, 0.45 * y0 + 0.55 * y1, z), (0, y0, z), (w, 0.45 * y0 + 0.55 * y1, z), (0, y1, z)] for z, y0, y1, w in rows], part)

        sheet([(-0.020, -1.275, -0.930, 0.034), (0.330, -1.350, -1.110, 0.026), (0.430, -1.375, -1.230, 0.018)], "fin")
        for side in (1, -1):
            with b.at(loc=(0, FIN_FAN[0], FIN_FAN[1]), rot=(0, 90 * side, 0)):
                r = FIN_R
                b.lathe((0, 0, 0), [(r, 0.0, "olive"), (r * 0.98, 0.050, "olive"), (r * 0.82, 0.050, "duct"), (0, 0.018, "duct")], 8)
    with b.at(loc=(FIN[0], 0, 0.640), rot=(0, 112, 0)):
        b.loft([[(-w, 0.45 * y0 + 0.55 * y1, z), (0, y0, z), (w, 0.45 * y0 + 0.55 * y1, z), (0, y1, z)] for z, y0, y1, w in ((0.020, -1.270, -1.000, 0.028), (0.180, -1.310, -1.130, 0.020), (0.270, -1.350, -1.270, 0.010))], "fin")


def cheek(b):
    """Intake like an ear beside the cockpit."""
    hull(b, [(0.440, 0.245, 0.400, 0.045, 0.085, 0.040), (0.800, 0.268, 0.400, 0.076, 0.134, 0.068, 0.4, 0.15), (0.925, 0.250, 0.396, 0.058, 0.108, 0.054, 0.4, 0.15),
             (0.929, 0.248, 0.396, 0.040, 0.088, 0.038, 0.4, 0.15), (0.840, 0.250, 0.398, 0.038, 0.086, 0.036, 0.4, 0.15)], ["light", "light", "lip", "duct"], 2, top="duct")


def bombs(b):
    def one(x, z, segs, r=0.058):
        with b.at(loc=(x, 0.040, z), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0, 0, "bomb"), (r, 0.065, "bomb"), (r, 0.315, "bomb"), (0, 0.412, "bomb")], segs)

    b.bone = "bombs"
    for x in (0.340, 0.465, 0.590, 0.715):
        one(x, 0.292, 6)
    b.bone = "hull"
    one(0.700, 0.440, 6)


def shape(b, variant):
    b.bone = "hull"
    middle(b)
    for s, name, colour in ((-1, "l", "red"), (1, "r", "green")):
        with b.at(mirror=s < 0):
            wing(b)
            cheek(b)
            tail(b)
            bombs(b)
            door(b, name)
            # Yoke of the fan and two strakes on its housing.
            b.box((0.515, -0.470, 0.515), (0.090, 0.340, 0.150), "dark", floor=True)
            for a in (-65, 25):
                e = (math.cos(math.radians(a)), math.sin(math.radians(a)))
                q = [(FANS["r"][0] + r * e[0], FANS["r"][1] + r * e[1], z) for r, z in ((0.300, 0.365), (0.375, 0.400), (0.385, 0.500), (0.325, 0.560))]
                t = (-0.016 * e[1], 0.016 * e[0])
                b.loft([[(px + k * t[0], py + k * t[1], pz) for px, py, pz in q] for k in (1, -1)], "light")
            bulb(b, (1.205, -0.470, 0.505), 0.020, colour, (1, 0, 0.35))
    b.bone = "beacon"
    bulb(b, (0, 0.050, 0.842), 0.022, "red")
    for name, at in FANS.items():
        b.bone = f"pod_{name}"
        with b.at(loc=at):
            housing(b, FAN_R, -0.115, 0.085, 18, 0.30, "hull")
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            blades(b, FAN_R, 0.010, 11, height=0.070)
    for s, name in ((-1, "tl"), (1, "tr")):
        b.bone = f"fan_{name}"
        with b.at(mirror=s < 0):
            with b.at(loc=FIN, rot=(0, LEAN, 0)):
                for side in (1, -1):
                    with b.at(loc=(0, FIN_FAN[0], FIN_FAN[1]), rot=(0, 90 * side, 0)):
                        for k in range(5):
                            a, w = math.tau * k / 5, 0.38
                            b.face([b.bm.verts.new((r * math.cos(a + c), r * math.sin(a + c), z)) for r, c, z in ((0.018, -w, 0.030), (0.076, -w, 0.030), (0.076, w, 0.044), (0.018, w, 0.044))], "blade")
                        b.lathe((0, 0, 0), [(0.022, 0.030, "hub"), (0, 0.054, "hub")], 6)
    unseen(b, ("pit", "bomb", "bombs", "door_l", "door_r", "flap_l", "flap_r", "fan_l", "fan_r"))


JOINTS = {"hull": (None, (0, 0.05, 0.45)), "bombs": ("hull", (0, 0.24, 0.292)), "beacon": ("hull", (0, 0.050, 0.830)),
          **{f"pod_{n}": ("hull", at) for n, at in FANS.items()}, **{f"fan_{n}": (f"pod_{n}", at) for n, at in FANS.items()},
          **{f"fan_t{n}": ("hull", fin_fan(s)) for n, s in (("l", -1), ("r", 1))},
          **{f"door_{n}": ("hull", (s * HINGE[0], 0.24, HINGE[1])) for n, s in (("l", -1), ("r", 1))},
          **{f"flap_{n}": (f"door_{n}", (s * KNEE[0], 0.24, KNEE[1])) for n, s in (("l", -1), ("r", 1))}}


def about(axis, degrees):
    from mathutils import Quaternion, Vector

    return ((0, 0, 0), [math.degrees(a) for a in Quaternion(Vector(axis), math.radians(degrees)).to_euler("XYZ")])


def doors(pose, lift, open_):
    """lift: the doors rise, open_: the flaps swing out; both in degrees."""
    for name, s in (("l", -1), ("r", 1)):
        pose[f"door_{name}"] = ((0, 0, 0), (0, -s * lift, 0))
        pose[f"flap_{name}"] = ((0, 0, 0), (0, -s * open_, 0))
    return pose


def fly(t, turns, tilt):
    pose = {"fan_l": spin(t, turns), "fan_r": spin(t, -turns)}
    for name, s in (("tl", -1), ("tr", 1)):
        pose[f"fan_{name}"] = about((s * AXIS[0], 0, AXIS[2]), 360 * s * (turns + 1) * t)
    pose["pod_l"] = pose["pod_r"] = ((0, 0, 0), (-tilt, 0, 0))
    pose["beacon"] = ((0, 0, 0), (0, 0, 0), (1, 1, 1) if (2 * t) % 1 < 0.14 else (0.02, 0.02, 0.02))
    return pose


def idle(t):
    return doors(fly(t, 4, 0), 0, 1.2 * math.sin(math.tau * t))


def move(t):
    a = math.tau * t
    pose = {**fly(t, 5, 12), "hull": ((0, 0, 0.012 * math.sin(a)), (-4 + 0.4 * math.sin(a + 1), 0.8 * math.sin(a), 0))}
    return doors(pose, 1.0 * math.sin(2 * a), 6 + 2.0 * math.sin(2 * a + 1))


def fire(t):
    """The doors swing up, the lower bombs drop out of the belly, the lighter aircraft bobs up, the next ones sink into place."""
    wide = ease(0.0, 0.16, t) * ease(1.0, 0.74, t)
    up = ease(0.16, 0.34, t) * ease(0.90, 0.36, t)
    pose = doors({**fly(t, 1, 0), "hull": ((0, 0, 0.055 * up), (1.2 * up, 0, 0))}, 24 * wide, 38 * wide)
    if t < 0.14:
        pose["bombs"] = ((0, 0, 0), (0, 0, 0))
    elif t < 0.42:
        s = (t - 0.14) / 0.28
        pose["bombs"] = ((0, 0.10 * s, -0.75 * s * s), (-14 * s, 0, 0))
    elif t < 0.55:
        pose["bombs"] = ((0, 0, 0.12), (0, 0, 0), (0.02, 0.02, 0.02))
    else:
        s = ease(0.55, 0.85, t)
        pose["bombs"] = ((0, 0, 0.12 * (1 - s)), (0, 0, 0), (0.6 + 0.4 * s,) * 3)
    return pose


CLIPS = {"idle": (4.0, idle), "move": (2.0, move), "fire": (1.2, fire)}


def paint(t, variant):
    from gdi_titan import darken, print_on, warning
    from paint_lib import gdi_disc, gdi_emblem, line, metal, mix, noise, rgb, stamp, step, text_mask

    import numpy as np

    base_paint(t, glass=(14, 17, 24), sky=(62, 72, 88))
    p, n = t.p, t.n
    x, y, z = p.T
    ax, flip = np.abs(x), np.sign(x)
    skin(t, t["hull"], rgb(160, 130, 64))
    skin(t, t["nose"], rgb(172, 142, 74), 1.0, 3)
    skin(t, t["rib"], rgb(176, 146, 78), 1.0, 2)
    skin(t, t["light"], rgb(182, 154, 88), 1.0, 5)
    skin(t, t["door"], rgb(156, 130, 70), 1.0, 6)
    skin(t, t["olive"], rgb(116, 104, 64), 1.0, 7)
    skin(t, t["lip"], rgb(98, 88, 62), 1.0, 9)
    metal(t, t["blade"], rgb(118, 114, 102), 0.6, 0.42, 0.5)
    frames(t, t["glass"], canopy_lines(CANOPY), 0.012, (134, 134, 126))
    metal(t, t["pit"], rgb(46, 34, 30), 0.3, 0.8, 0.2)
    # Bombs: red with a yellow ring.
    s = t["bomb"]
    metal(t, s, rgb(182, 24, 20), 0.5, 0.36, 0.05)
    t.col[s] = mix(t.col[s], rgb(206, 160, 44), line(y[s] - 0.330, 9, 0.030))
    t.col[s] = mix(t.col[s], rgb(40, 34, 32), step(0.075, 0.068, y[s]))
    t.glow[s] = rgb(48, 5, 4) * 0.5
    # The owner's colour: fins and the top of the air intakes.
    colours_of(t, t["fin"])
    deck = t["olive"] & (n[:, 2] > 0.55) & (np.abs(ax - 0.440) < 0.125) & (y < 0.50) & (y > -0.09) & (z > 0.70)
    colours_of(t, deck)
    s = t["olive"] & (n[:, 2] > 0.4) & (ax < 0.62) & (ax > 0.26) & (z > 0.70)
    darken(t, s, np.maximum(line(y[s] - 0.505, 9, 0.010), step(0.007, 0.003, np.abs(np.abs(ax[s] - 0.440) - 0.128)) * (y[s] < 0.505)), 0.7)
    # GDI's sign in bright metal on the doors, upright for somebody behind the aircraft.
    c, sn = math.cos(math.radians(DROOP)), math.sin(math.radians(DROOP))
    s = t["door"] & (n[:, 2] > 0.8)
    along = (ax[s] - HINGE[0]) * c - (z[s] - HINGE[1]) * sn
    u, v = 0.5 + flip[s] * (along - 0.178) / 0.245, 0.5 + (y[s] - 0.240) / 0.245
    disc, sign = stamp(gdi_disc(), u, v), stamp(gdi_emblem(), u, v)
    rim = stamp(gdi_disc(), 0.5 + (u - 0.5) * 0.90, 0.5 + (v - 0.5) * 0.90)
    t.col[s] = mix(t.col[s], rgb(40, 36, 30), rim)
    t.col[s] = mix(t.col[s], rgb(74, 72, 66), disc)
    t.col[s] = mix(t.col[s], rgb(226, 224, 212), sign)
    t.metal[s], t.rough[s] = mix(t.metal[s], 0.35, disc), mix(t.rough[s], 0.42, disc)
    # Rivets along the edges of the doors.
    s = t["door"] & (n[:, 2] > 0.8)
    dots = (np.hypot((y[s] + 0.0125) % 0.025 - 0.0125, (along - 0.292)) < 0.0045) | (np.hypot((y[s] + 0.0125) % 0.025 - 0.0125, (along - 0.018)) < 0.0045)
    darken(t, s, dots * 1.0, 0.7, 0.002)
    # Red angle on the cheeks, louvres on the snout, print under the window.
    s = t["light"] & (np.abs(n[:, 0]) > 0.5) & (ax > 0.27) & (ax < 0.35) & (y > 0.5) & (z < 0.55)
    a, d = y[s] - 0.765, np.abs(z[s] - 0.400)
    angle = (np.abs(a + 0.9 * d - 0.060) < 0.015) & (d < 0.070)
    t.col[s] = mix(t.col[s], rgb(196, 40, 24), 0.95 * angle * (noise(p[s], 26, 3, 41) < 0.76))
    s = t["light"] & (np.abs(n[:, 0]) > 0.7) & (y > 1.07) & (ax < 0.12)
    slots = step(0.011, 0.008, np.abs((y[s] - 1.092) % 0.024 - 0.012)) * step(0.0095, 0.007, np.abs((z[s] - 0.398) % 0.021 - 0.0105))
    darken(t, s, slots * (np.abs(y[s] - 1.128) < 0.036) * (np.abs(z[s] - 0.4295) < 0.0315), 0.85, 0.004)
    s = t["nose"] & (np.abs(n[:, 0]) > 0.4)
    print_on(t, s, stamp(text_mask("ORCA B 27"), 0.5 + flip[s] * (y[s] - 0.700) / 0.150, (z[s] - 0.505) / 0.022))
    # Collars and seams of real joints: rings of the booms, hatch on the low plate, dark slots at the claws and hinges.
    s = t["hull"] & (np.abs(ax - BOOM) < 0.15) & (y < -0.20)
    darken(t, s, np.maximum.reduce([line(y[s] + o, 9, 0.007) for o in (0.270, 0.580, 0.690, 0.930, 1.050, 1.150)]), 0.7)
    darken(t, s, step(0.021, 0.017, np.abs(y[s] + 0.420)), 0.72, 0.003)
    s = t["light"] & (n[:, 2] > 0.7) & (ax > 0.60) & (y < 0.45)
    darken(t, s, outline(ax[s], y[s], 0.695, 0.208, 0.050, 0.180, 0.015, 0.008), 0.6)
    s = t["rib"] & (n[:, 1] > 0.2)
    darken(t, s, line(z[s] - 0.590, 9, 0.010), 0.55)
    s = t["rib"] & (ax > 0.70) & (np.abs(n[:, 0]) > 0.8)
    warning(t, s, y[s] + z[s], (z[s] < 0.305) & (y[s] > 0.3), 0.060)
    s = t["hull"] & (np.hypot(ax - FANS["r"][0], y - FANS["r"][1]) > 0.320) & (ax > 0.62) & (y < -0.10)
    round_ = np.degrees(np.arctan2(y[s] - FANS["r"][1], ax[s] - FANS["r"][0]))
    warning(t, s, round_ / 60 + 0.9 * z[s], (np.abs(z[s] - 0.500) < 0.024) & (np.abs(round_ + 20) < 26), 0.110)
    t.glow[t["jet"]] *= 0.35
    # Soot behind the nozzle.
    s = t["hull"] & (y < -0.10) & (ax < 0.24)
    t.col[s] = mix(t.col[s], rgb(40, 34, 28), 0.6 * step(-0.12, -0.28, y[s]))
