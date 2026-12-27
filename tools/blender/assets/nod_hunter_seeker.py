"""Nod Hunter-Seeker droid, 1.2 m high. Front is +Y.

The original used one droid for both sides, so this one is a close cousin of gdi_hunter_seeker.py (flat curved head, camera on a
double stalk, thin neck, small pointed body with thrusters and probe wires). As on the picture in the game it flies on two fans
in the owner's colour, on arms at the sides. Nod's shapes: a sharp, hooded head with one red eye, and a body made of four folded
claws that open a little like fingers."""
import math

from gdi_hunter_seeker import fan, fan_and_camera, leg, lens, neck, plate, shared, shell, spin, thruster
from gdi_titan import darken

NAME = "nod_hunter_seeker"
FOLDER, ART = "vehicles/nod", "vehicles/nod_hunter_seeker_art.tres"
SIZE = 1024
PARTS = ["hull", "limb", "team", "steel", "dark", "gun", "eye", "lens", "jet", "tail"]
CLAWS = {f"claw{k}": 45 + 90 * k for k in range(4)}
HINGE = (0.132, 0.508)  # distance from the middle and height
FANS = {"rotor_l": -1, "rotor_r": 1}
ARM = (0.292, -0.075, 0.985)
TILT = (6, 26)  # each fan leans back and outwards

# Outer line of a folded claw, from its hinge down to the tip: distance from the middle, height, half width, thickness.
CLAW = [(0.150, 0.557, 0.088, 0.026), (0.171, 0.509, 0.104, 0.035), (0.164, 0.422, 0.091, 0.038), (0.138, 0.326, 0.068, 0.036),
        (0.106, 0.231, 0.044, 0.031), (0.068, 0.157, 0.023, 0.022), (0.023, 0.092, 0.004, 0.005)]


def claw(b):
    """One claw on +Y: a keeled plate that follows the body and hooks in under it."""
    rings = []
    for i, (y, z, w, d) in enumerate(CLAW):
        (y0, z0), (y1, z1) = CLAW[max(i - 1, 0)][:2], CLAW[min(i + 1, len(CLAW) - 1)][:2]
        k = math.hypot(y1 - y0, z1 - z0)
        u, v = -(z1 - z0) / k, (y1 - y0) / k  # points out of the body
        back = w * w * 0.9 / max(y, 0.05)     # the plate bends round the body
        rings.append([(-w, y - back - u * d, z - v * d), (w, y - back - u * d, z - v * d), (w, y - back, z), (w * 0.35, y + 0.006 * u, z + 0.006 * v),
                      (-w * 0.35, y + 0.006 * u, z + 0.006 * v), (-w, y - back, z)][::-1])
    b.loft(rings, ["limb", "hull", "hull", "hull", "limb", "steel"])
    # Raised rib in the owner's colour on the shoulder of the claw.
    b.loft([[(x * s, y0, z0) for x, y0, z0 in ((-0.026, y, z), (-0.026, y + 0.018, z + 0.002), (0.026, y + 0.018, z + 0.002), (0.026, y, z))]
            for y, z, s in ((0.173, 0.513, 1.0), (0.169, 0.448, 0.9), (0.153, 0.378, 0.55))], "team")


def shape(b, variant):
    b.bone = "base"
    b.lathe((0, 0, 0), [(0, 0.205, "gun"), (0.026, 0.210, "dark"), (0.061, 0.283, "dark"), (0.085, 0.335, "jet"), (0.090, 0.350, "dark"), (0.120, 0.457, "dark"), (0.127, 0.548, "limb"),
                        (0.157, 0.561, "limb"), (0.157, 0.578, "limb"), (0.139, 0.578, "dark"), (0.122, 0.508, "gun"), (0, 0.508, "gun")], 16)
    for a in (0, 90, 180, 270):
        with b.at(rot=(0, 0, a)):
            thruster(b, 0.110, 0.365, 0.043, "dark")
    for a in (60, 180, 300):  # probe wires
        leg(b, a, 0.240, 0.085)
    for name, a in CLAWS.items():
        b.bone = name
        with b.at(rot=(0, 0, a)):
            claw(b)
    b.bone = "base"
    neck(b)
    # Head: long and flat, with a hood over one deep eye and a hooked beak under it.
    b.loft([shell(-0.205, 0.866, 0.892, 0.034), shell(-0.130, 0.852, 0.918, 0.086), shell(-0.020, 0.838, 0.944, 0.132), shell(0.120, 0.812, 0.962, 0.156), shell(0.250, 0.790, 0.962, 0.150),
            shell(0.360, 0.782, 0.940, 0.122), shell(0.430, 0.786, 0.910, 0.092)], "hull")
    b.loft([shell(0.180, 0.772, 0.812, 0.120), shell(0.340, 0.756, 0.798, 0.104), shell(0.460, 0.742, 0.784, 0.062), shell(0.545, 0.706, 0.732, 0.010)], "limb")
    b.loft([shell(0.250, 0.940, 0.976, 0.112), shell(0.380, 0.920, 0.958, 0.098), shell(0.478, 0.898, 0.920, 0.052)], "limb")
    plate(b, 0.000, 0.260, 0.984, 0.082, "team")
    lens(b, (0, 0.432, 0.848), (4, 0, 0), 0.055, deep=0.05, segs=12)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            lens(b, (0.106, 0.385, 0.846), (4, 0, -62), 0.020, "lens", 0.03, 7)
            b.prism([(0.060, -0.120, 0.862), (0.128, 0.040, 0.860), (0.128, 0.040, 0.906), (0.060, -0.120, 0.916)],
                    [(0.196, -0.108, 0.990), (0.200, -0.044, 0.990), (0.200, -0.044, 1.022), (0.196, -0.108, 1.022)], "limb")
    for name, s in FANS.items():
        fan(b, (ARM[0] * s, ARM[1], ARM[2]), (TILT[0], TILT[1] * s, 0), 0.70, "team", name, "team")
    fan_and_camera(b, ring=False)
    b.bm.normal_update()


JOINTS = {"base": (None, (0, 0, 0.45)), "head": ("base", (0, 0, 0.62)), "camera": ("head", (0, -0.120, 1.140)), **{n: ("head", (ARM[0] * s, ARM[1], ARM[2])) for n, s in FANS.items()},
          **{n: ("base", (-HINGE[0] * math.sin(math.radians(a)), HINGE[0] * math.cos(math.radians(a)), HINGE[1])) for n, a in CLAWS.items()}}


def grip(pose, degrees):
    """Opens the claws, each around its own hinge."""
    for n, a in CLAWS.items():
        r = math.radians(a)
        pose[n] = ((0, 0, 0), (degrees * math.cos(r), degrees * math.sin(r), 0))
    return pose


def idle(t):
    a = math.tau * t
    look = 18 * math.sin(a)
    return grip({"base": ((0, 0, 0.040 + 0.022 * math.sin(2 * a)), (1.6 * math.sin(2 * a + 1), 1.6 * math.sin(a), 0)), "head": ((0, 0, 0), (1.5 * math.sin(2 * a), 0, look)),
                 "camera": ((0, 0, 0), (0, 0, -1.8 * look)), **{n: spin(8 * t, TILT[0], TILT[1] * s) for n, s in FANS.items()}}, 5 - 5 * math.cos(2 * a))


def move(t):
    a = math.tau * t
    return grip({"base": ((0, 0, 0.060 + 0.014 * math.sin(a)), (-14 + 1.2 * math.sin(a + 1), 2.4 * math.sin(a), 0)), "head": ((0, 0, 0), (9, 0, 3 * math.sin(a + 0.6))),
                 "camera": ((0, 0, 0), (4 * math.sin(a), 0, 10 * math.sin(a))), **{n: spin(4 * t, TILT[0], TILT[1] * s) for n, s in FANS.items()}}, 2 + 2 * math.sin(a))


CLIPS = {"idle": (4.0, idle), "move": (1.2, move)}


def paint(t, variant):
    from paint_lib import armour, line, mix, nod_emblem, nod_shield, rgb, stamp, step, team_paint

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    armour(t, t["hull"], rgb(62, 62, 68), 1.0, 0.4, 1.6)
    armour(t, t["limb"], rgb(98, 100, 110), 1.0, 0.4, 1.6)
    s = t["hull limb"]
    t.metal[s] = np.maximum(t.metal[s], 0.35)
    shared(t, rgb(255, 60, 34), rgb(235, 26, 12))
    team_paint(t, t["team"], 0.88, 0.70)
    s = t["jet"]
    t.col[s], t.rough[s], t.glow[s] = rgb(240, 80, 40), 0.4, rgb(235, 52, 20)
    # Emblem on the cheeks in the owner's colour, a seam behind the hood.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.45) & (y > 0) & (z > 0.70)
    u, v = 0.5 + (y[s] - 0.168) * np.sign(x[s]) / 0.156, 0.5 + (z[s] - 0.878) / 0.156
    m = stamp(nod_emblem(), u, v)
    t.col[s] = mix(mix(t.col[s], rgb(20, 20, 22), stamp(nod_shield(), u, v)), rgb(216, 216, 216), m)
    t.team[s] = np.maximum(t.team[s], m)
    s = t["hull"] & (y > -0.15) & (z > 0.70)
    darken(t, s, line(y[s] - 0.262, 9, 0.010), 0.65, 0.004)
    s = t["hull"] & (z < 0.6)
    darken(t, s, line(z[s] - 0.335, 9, 0.012), 0.6, 0.004)
    t.col[s] *= (1 - 0.35 * step(0.36, 0.20, z[s]))[:, None]
