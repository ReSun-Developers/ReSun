"""Orca bomber, 2.6 m long and 2.4 m wide. Front is +Y.

After Westwood's renders of the final version part by part (ob_canyn, ob_lftof; cockpit, claws, doors and tail also from orca000 to orca005):
blunt snout over a pair of lights, flat-paned canopy, intakes like ears on the cheeks, two wide wing blocks with armour ribs and claws in front,
a big air intake on each, two lift fans behind the blocks, two booms joined by a cross bar, a small fan in each fin. The player preferred the two-piece covers of the earlier model. Each side
folds out over the open bay on two hinges, following ob_canyn and ob_lftof. Length, width and height after
the original voxel model (ORCAB, 0.059 m per voxel). Solids, fans and paint of the family come from gdi_orca_fighter.py."""
import math

from gdi_orca_fighter import blades, border, bulb, canopy, ease, fittings, fly, housing, hull, low, orca_paint, panes, strut, trunk
from kit import prune

NAME = "gdi_orca_bomber"
FOLDER = "aircraft/gdi"
ART = "aircraft/gdi_orca_bomber_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
SHARP = 38
PARTS = ["hull", "nose", "light", "olive", "rib", "door", "flap", "team", "glass", "steel", "dark", "duct", "blade", "hub", "pit", "bomb", "jet", "lamp", "red", "green", "white", "gun"]
BEVEL = 0.007
FANS = {"l": (-0.850, -0.470, 0.500), "r": (0.850, -0.470, 0.500)}
FAN_R = 0.345
CANOPY = [(0.080, 1.090, 0.475), (0.208, 0.820, 0.530), (0.098, 0.780, 0.765), (0.230, 0.545, 0.570), (0.220, 0.470, 0.690), (0.112, 0.450, 0.798)]
BOOM = 0.420
# Fin: foot on the boom, lean to the outside, middle of its fan along the fin.
FIN, LEAN, FIN_FAN, FIN_R = (BOOM + 0.010, 0, 0.660), 23.0, (-1.185, 0.215), 0.098
AXIS = (math.cos(math.radians(LEAN)), 0, -math.sin(math.radians(LEAN)))
HINGE = (0.809, 0.626)
SPAN, SLOPE, DROP = 0.302, 26.0, 83.0
ELBOW = (HINGE[0] + SPAN * math.cos(math.radians(SLOPE)), HINGE[1] - SPAN * math.sin(math.radians(SLOPE)))
BOMBS = [(0.700, 0.330, "bombs"), (0.555, 0.330, "bombs"), (0.690, 0.468, "hull")]  # x, z, bone; the lower ones drop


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
    hull(b, [(1.060, 0, 0.428, 0.098, 0.062, 0.035), (1.150, 0, 0.430, 0.100, 0.066, 0.035), (1.236, 0, 0.420, 0.070, 0.042, 0.030)], "light")
    hull(b, [(0.960, 0, 0.325, 0.060, 0.034, 0.012), (1.120, 0, 0.330, 0.072, 0.036, 0.014)], "steel")
    for x in (-0.036, 0.036):
        with b.at(loc=(x, 1.115, 0.330), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.032, 0, "gun"), (0.026, 0.022, "lamp"), (0, 0.030, "lamp")], 8)
    # Spine: roof intake, hump, ribbed nozzle at its end.
    hull(b, [(-0.260, 0, 0.665, 0.070, 0.045, 0.030), (-0.080, 0, 0.755, 0.092, 0.060, 0.035), (0.250, 0, 0.800, 0.098, 0.048, 0.030), (0.500, 0, 0.815, 0.092, 0.034, 0.018),
             (0.505, 0, 0.815, 0.076, 0.021, 0.010), (0.440, 0, 0.815, 0.076, 0.021, 0.010)], ["hull", "hull", "light", "olive", "duct"], top="duct")
    b.box((0, 0.482, 0.815), (0.028, 0.040, 0.046), "olive")
    with b.at(loc=(0, -0.240, 0.580), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.090, 0, "dark"), (0.092, 0.110, "dark"), (0.064, 0.110, "jet"), (0, 0.050, "jet")], 8)
    strut(b, 0, 0.660, 0.24, lean=0.02)


def xloft(b, x0, a, x1, c, part):
    """Block between two outlines of (y, z), counter-clockwise seen from +X."""
    b.loft([[(x0, y, z) for y, z in a], [(x1, y, z) for y, z in c]], part)


def wing(b):
    """Right wing block with its open bay."""
    roof = [(-0.045, 0.590), (0.530, 0.590), (0.530, 0.668), (-0.045, 0.668)]
    xloft(b, 0.170, roof, 0.820, [(y, z - 0.012) for y, z in roof], "hull")
    # Front: dark body, thick armour ribs over it, claws in the gaps.
    xloft(b, 0.170, [(0.465, 0.275), (0.535, 0.275), (0.625, 0.460), (0.530, 0.620), (0.465, 0.620)], 0.785, [(0.465, 0.275), (0.535, 0.275), (0.625, 0.450), (0.530, 0.600), (0.465, 0.600)], "dark")
    for x0, x1, k in ((0.180, 0.295, 0), (0.405, 0.540, 0.004), (0.650, 0.800, 0.010)):
        rib = [(0.462, 0.250), (0.560, 0.250), (0.690, 0.445 - k), (0.660, 0.520 - k), (0.555, 0.654 - k), (0.440, 0.654 - k)]
        xloft(b, x0, rib, x1, rib, "rib")
    for x in (0.350, 0.595):
        hull(b, [(0.480, x, 0.530, 0.040, 0.050, 0.014), (0.650, x, 0.520, 0.042, 0.044, 0.018), (0.672, x, 0.512, 0.030, 0.030, 0.014)], "rib")
        b.loft([[(x + sx * h, y, z) for sx, y in ((-1, y0), (1, y0), (1, y1), (-1, y1))] for h, y0, y1, z in
                ((0.030, 0.552, 0.650, 0.205), (0.043, 0.540, 0.715, 0.400), (0.034, 0.550, 0.690, 0.455))], "rib")
    # Back wedge and the inside of the bay.
    xloft(b, 0.170, [(-0.060, 0.260), (0.020, 0.260), (0.020, 0.640), (-0.045, 0.640), (-0.150, 0.460)], 0.800, [(-0.050, 0.260), (0.020, 0.260), (0.020, 0.620), (-0.045, 0.620), (-0.120, 0.450)], "rib")
    v = lambda *pts: b.face([b.bm.verts.new(p) for p in pts], "pit")
    v((0.460, 0.020, 0.260), (0.460, 0.462, 0.260), (0.460, 0.462, 0.590), (0.460, 0.020, 0.590))
    # Leave the bottom open for the bombs, as in the liftoff render.
    # Air intake along the block, sloping down to the boom.
    hull(b, [(-0.340, 0.430, 0.585, 0.070, 0.040, 0.025), (-0.100, 0.438, 0.698, 0.146, 0.076, 0.040), (0.440, 0.440, 0.712, 0.155, 0.084, 0.040),
             (0.560, 0.440, 0.704, 0.148, 0.074, 0.035, 0, 0.35), (0.660, 0.440, 0.690, 0.142, 0.064, 0.030, 0, 0.35), (0.666, 0.440, 0.702, 0.120, 0.036, 0.022, 0, 0.35), (0.490, 0.440, 0.706, 0.116, 0.034, 0.022, 0, 0.35)],
         ["hull", "olive", "olive", "olive", "olive", "duct"], top="duct")
    strut(b, 0.500, -0.015, 0.28)


def door(b, name):
    """Right bay cover. Both leaves are closed solids since the underside shows as the outer panel swings out."""
    b.bone = f"door_{name}"
    with b.at(loc=(HINGE[0], 0, HINGE[1]), rot=(0, SLOPE, 0)):
        b.slab([(-0.018, -0.024), (SPAN, -0.024), (SPAN, 0.505), (-0.018, 0.505)], "z", -0.027, 0.027, "door")
    b.tube([(ELBOW[0], -0.026, ELBOW[1]), (ELBOW[0], 0.507, ELBOW[1])], 0.037, 6, "dark", cap=True)
    b.bone = f"flap_{name}"
    with b.at(loc=(ELBOW[0], 0, ELBOW[1]), rot=(0, DROP, 0)):
        b.slab([(0, -0.013), (0.213, -0.013), (0.302, 0.405), (0.252, 0.493), (0, 0.493)], "z", -0.027, 0.027, "flap")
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
    b.loft([bar(0, -1.175, -0.990, 0.036), bar(0.280, -1.175, -0.990, 0.036), bar(0.385, -1.215, -0.910, 0.040)], "light", floor=False, cap=False)
    with b.at(loc=FIN, rot=(0, LEAN, 0)):
        def sheet(rows, part):
            """Lens-shaped sections (z, back, front, half thickness)."""
            b.loft([[(-w, 0.45 * y0 + 0.55 * y1, z), (0, y0, z), (w, 0.45 * y0 + 0.55 * y1, z), (0, y1, z)] for z, y0, y1, w in rows], part)

        sheet([(-0.020, -1.275, -0.930, 0.046), (0.330, -1.350, -1.110, 0.038), (0.430, -1.375, -1.215, 0.030)], "team")
        for side in (1, -1):
            with b.at(loc=(0, FIN_FAN[0], FIN_FAN[1]), rot=(0, 90 * side, 0)):
                r = FIN_R
                b.lathe((0, 0, 0), [(r, 0.0, "olive"), (r * 0.98, 0.050, "olive"), (r * 0.82, 0.050, "duct"), (0, 0.018, "duct")], 7)
    with b.at(loc=(FIN[0], 0, 0.640), rot=(0, 112, 0)):
        b.loft([[(-w, 0.45 * y0 + 0.55 * y1, z), (0, y0, z), (w, 0.45 * y0 + 0.55 * y1, z), (0, y1, z)] for z, y0, y1, w in ((0.020, -1.270, -1.000, 0.040), (0.180, -1.310, -1.110, 0.034), (0.270, -1.350, -1.235, 0.026))], "team")


def cheek(b):
    """Intake like an ear beside the cockpit."""
    hull(b, [(0.440, 0.245, 0.400, 0.045, 0.085, 0.040), (0.800, 0.268, 0.400, 0.076, 0.134, 0.068, 0.4, 0.15), (0.925, 0.250, 0.396, 0.058, 0.108, 0.054, 0.4, 0.15),
             (0.929, 0.248, 0.396, 0.040, 0.088, 0.038, 0.4, 0.15), (0.840, 0.250, 0.398, 0.038, 0.086, 0.036, 0.4, 0.15)], ["light", "light", "olive", "duct"], top="duct")


def bombs(b):
    for x, z, bone in BOMBS:
        b.bone = bone
        with b.at(loc=(x, 0.040, z), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0, 0, "bomb"), (0.064, 0.065, "bomb"), (0.064, 0.315, "bomb"), (0, 0.412, "bomb")], 6)
    b.bone = "hull"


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
            # Yoke of the fan.
            b.box((0.515, -0.470, 0.515), (0.090, 0.340, 0.150), "dark", floor=True)
            bulb(b, (1.205, -0.470, 0.505), 0.020, colour, (1, 0, 0.35))
    b.bone = "beacon"
    bulb(b, (0, 0.050, 0.842), 0.022, "red")
    for name, at in FANS.items():
        b.bone = f"pod_{name}"
        with b.at(loc=at):
            housing(b, FAN_R, -0.115, 0.090, 16, 0.30, "hull", "olive")
        b.bone = f"fan_{name}"
        with b.at(loc=at):
            blades(b, FAN_R, 0.010, 8, height=0.070)
    for s, name in ((-1, "tl"), (1, "tr")):
        b.bone = f"fan_{name}"
        with b.at(mirror=s < 0):
            with b.at(loc=FIN, rot=(0, LEAN, 0)):
                for side in (1, -1):
                    with b.at(loc=(0, FIN_FAN[0], FIN_FAN[1]), rot=(0, 90 * side, 0)):
                        for k in range(4):
                            a, w = math.tau * k / 4, 0.42
                            b.face([b.bm.verts.new((r * math.cos(a + c), r * math.sin(a + c), z)) for r, c, z in ((0.018, -w, 0.030), (0.076, -w, 0.030), (0.076, w, 0.044), (0.018, w, 0.044))], "blade")
                        b.lathe((0, 0, 0), [(0.022, 0.030, "hub"), (0, 0.054, "hub")], 6)
    prune(b, keep=("pit", "bomb", "bombs", "door_l", "door_r", "flap_l", "flap_r", "fan_l", "fan_r", "jet"), spare=lambda bone, part, normal: part in ("rib", "dark") and abs(normal.y) > 0.9, turns=24, ups=(3, 14, 32, 60))


JOINTS = {"hull": (None, (0, 0.05, 0.45)), "bombs": ("hull", (0, 0.24, 0.330)), "beacon": ("hull", (0, 0.050, 0.830)),
          **{f"pod_{n}": ("hull", at) for n, at in FANS.items()}, **{f"fan_{n}": (f"pod_{n}", at) for n, at in FANS.items()},
          **{f"fan_t{n}": ("hull", fin_fan(s)) for n, s in (("l", -1), ("r", 1))},
          **{f"door_{n}": ("hull", (s * HINGE[0], 0.24, HINGE[1])) for n, s in (("l", -1), ("r", 1))},
          **{f"flap_{n}": (f"door_{n}", (s * ELBOW[0], 0.24, ELBOW[1])) for n, s in (("l", -1), ("r", 1))}}


def about(axis, degrees):
    from mathutils import Quaternion, Vector

    return ((0, 0, 0), [math.degrees(a) for a in Quaternion(Vector(axis), math.radians(degrees)).to_euler("XYZ")])


def flying(t, turns, tilt, lift=0.0, unfold=0.0):
    """fly() of the family with the fans in the fins and the doors, angles relative to each hinge."""
    pose = fly(t, turns, tilt, tail=False)
    for name, s in (("tl", -1), ("tr", 1)):
        pose[f"fan_{name}"] = about((s * AXIS[0], 0, AXIS[2]), 360 * s * turns * t)
        pose[f"door_{name[1]}"] = ((0, 0, 0), (0, -s * lift, 0))
        pose[f"flap_{name[1]}"] = ((0, 0, 0), (0, -s * unfold, 0))
    return pose


def idle(t):
    """Hangs on its fans: their housings balance, the hull follows."""
    a = math.tau * t
    pose = {**flying(t, 4, 0), "hull": ((0, 0, 0.010 * math.sin(a)), (0.4 * math.sin(a + 1), 0.7 * math.sin(a), 0))}
    for name, k in (("l", 1), ("r", -1)):
        pose[f"pod_{name}"] = ((0, 0, 0), (2.5 * k * math.sin(a + 0.5), 0, 0))
    return pose


def move(t):
    a = math.tau * t
    return {**flying(t, 4, 16), "hull": ((0, 0, 0.012 * math.sin(a)), (-4 + 0.4 * math.sin(2 * a + 1), 0.8 * math.sin(a), 0))}


def fire(t):
    """Open on release, hold through the salvo, tuck the lower leaves in before the covers settle."""
    # Bomb salvos restart this clip every 10 or 11 ticks. The renderer blends in
    # from the previous pose for four ticks, so keep the covers out on a repeat.
    tick = t * 45
    lift = 39 * ease(0, 1, tick) * ease(44.5, 33, tick)
    unfold = 38 * ease(0, 1.4, tick) * ease(41, 31.5, tick)
    up = ease(0, 5, tick) * ease(32, 13, tick)
    pose = {**flying(t, 2, 0, lift, unfold), "hull": ((0, 0, 0.045 * up), (1.2 * up, 0, 0))}
    # Release the lower pair immediately. Hide them as they pass below the
    # aircraft, then seat the replacement pair before the next shot.
    if tick < 6.5:
        s = tick / 6
        pose["bombs"] = ((0, 0, -0.72 * s * (0.25 + 0.75 * s)), (-8 * s, 0, 0))
    elif tick < 7.5:
        pose["bombs"] = ((0, 0, -0.88), (-8, 0, 0), (1, 0.02, 0.02))
    else:
        s = ease(8, 10, tick)
        pose["bombs"] = ((0, 0, 0.10 * (1 - s)), (0, 0, 0), (1, 0.02 + 0.98 * s, 0.02 + 0.98 * s))
    return pose


CLIPS = {"idle": (3.0, idle), "move": (3.0, move), "fire": (1.5, fire)}


def layout(t):
    import materials as m
    import numpy as np
    from gdi_disruptor import emblem, letters
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, side = np.abs(x), np.sign(x)
    m.coat(t, t["hull"], "gdi_main", 2)
    m.coat(t, t["nose"], "gdi_light", 0)
    m.coat(t, t["light"], "gdi_light", 2)
    m.coat(t, t["rib"], "gdi_light", 0)
    m.coat(t, t["door flap"], "gdi_main", 0)
    m.coat(t, t["olive"], "gdi_dark", 0)
    m.coat(t, t["team"], "team")
    fittings(t)
    # Bombs: red with a yellow ring.
    s = t["bomb"]
    t.col[s], t.rough[s], t.metal[s], t.glow[s] = rgb(150, 22, 18), 0.42, 0.0, rgb(34, 4, 3)
    t.col[s] = mix(t.col[s], m.P["warning"], step(0.018, 0.014, np.abs(y[s] - 0.330)))
    # The owner's colour: the backs of the two air intakes.
    s = t["olive"] & (n[:, 2] > 0.25) & (ax > 0.26) & (ax < 0.62) & (z > 0.66) & (y > -0.34) & (y < 0.66)
    border(t, s, m.box(ax[s], y[s], 0.318, 0.560, -0.120, 0.505, 0.04))
    # Roundel faces aft. Both arms of the hinge are painted onto the covers.
    s = t["door"] & (n[:, 2] > 0.75)
    across = (ax[s] - HINGE[0]) * math.cos(math.radians(SLOPE)) - (z[s] - HINGE[1]) * math.sin(math.radians(SLOPE))
    emblem(t, s, side[s] * (across - 0.138), y[s] - 0.240, 0.217)
    for at in (0.040, 0.440):
        band = step(0.024, 0.019, np.abs(y[s] - at))
        m.darken(t, s, 17 * band)
        t.h[s] += 0.003 * band
    s = t["flap"] & (np.abs(n[:, 0]) > 0.8)
    for at in (0.108, 0.372):
        band = step(0.025, 0.020, np.abs(y[s] - at)) * step(0.300, 0.316, z[s])
        m.darken(t, s, 18 * band)
        t.h[s] += 0.003 * band
    # Joints of the booms, the back of the roof, the ribs in front.
    s = t["hull"] & (np.abs(ax - BOOM) < 0.15) & (y < -0.16) & (z < 0.78)
    for at in (0.270, 0.560, 0.690, 0.930, 1.060):
        m.seam(t, s, y[s] + at, "flap")
    m.darken(t, s, 6 * step(-0.560, -0.572, y[s]) * step(-0.702, -0.690, y[s]))
    m.darken(t, s, -5 * step(-0.930, -0.942, y[s]))
    s = t["hull"] & (n[:, 2] > 0.7) & (ax > 0.58) & (y > -0.05)
    m.seam(t, s, y[s] - 0.330, "flap")
    m.darken(t, s, -5 * step(0.322, 0.334, y[s]))
    s = t["rib"] & (n[:, 1] > 0.2)
    m.seam(t, s, z[s] - 0.560, "flap")
    s = t["rib"] & (ax > 0.30) & (ax < 0.64) & (z < 0.27)
    m.darken(t, s, 10)
    # Slots beside the intakes, the number on the booms, the red angle on the cheeks.
    s = t["olive"] & (np.abs(n[:, 0]) > 0.6) & (ax > 0.50) & (y > -0.10) & (y < 0.45) & (z > 0.62)
    m.vent(t, s, y[s] + 0.25 * z[s], z[s], (0.140, 0.300, 0.668, 0.752), 0.019, 0.016)
    s = t["hull"] & (n[:, 0] * side > 0.55) & (np.abs(ax - BOOM) < 0.15) & (y < -0.70) & (y > -0.93)
    letters(t, s, "27", side[s] * (y[s] + 0.812), z[s] - 0.615, 0.095, worn=0.08, plate=False)
    s = t["light"] & (np.abs(n[:, 0]) > 0.5) & (ax > 0.27) & (ax < 0.35) & (y > 0.5) & (z < 0.55)
    a, d = y[s] - 0.765, np.abs(z[s] - 0.400)
    w = step(0.024, 0.019, np.abs(a + 0.9 * d - 0.050)) * (d < 0.082) * step(0.22, 0.30, noise(p[s], 24, 3, 41))
    t.col[s] = mix(t.col[s], rgb(150, 36, 22), 0.95 * w)
    # Soot behind the nozzle of the spine.
    s = t["hull"] & (y < -0.10) & (ax < 0.24)
    m.smudge(t, s, "gap", 0.6 * step(-0.12, -0.28, y[s]))


TONES = (("hull", "top", -12, 1.22), ("hull", "side", -12, 1.22), ("nose", "all", -11, 1.20), ("light", "all", -11, 1.20), ("rib", "all", -13, 1.22), ("door flap", "all", -13, 1.22), ("olive", "all", -7, 1.16))


def paint(t, variant):
    orca_paint(t, layout, "hull nose light rib door flap olive team", TONES)
    panes(t, CANOPY, 0.012)
