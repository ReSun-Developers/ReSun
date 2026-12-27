"""Nod Artillery dug in, 1x1 cell. It faces +Y, the upper right of the screen, like the original sprite.

After the sprite (GAARTY) and its buildup: the vehicle stays as it is, a pale stabiliser leg swings out of the gap in the
middle of each pod and comes down beside it, short jacks slide out at the four corners, two spades at the back. The
original adds the gun as a voxel turret; here it goes up on its mount. Everything comes from nod_artillery.py.

The turret of the finished building is a model of its own, but the buildup clip has only the parts of the body. So the
body carries a second gun below the ground, which only the buildup brings up."""
import math

import nod_artillery as art

NAME = "nod_deployed_artillery"
FOLDER, ART = "structures/nod", "structures/nod/nod_deployed_artillery_art.tres"
SIZE = {"": 1024, "damaged": 1024, "turret": 512}
VARIANTS = ("", "damaged", "turret")
PARTS = art.PARTS

LIFT, PITCH = 0.31, 24.0  # how far the gun goes up and points up
LEG = (35.0, 1.0)
SPARE = (0.0, 0.0, -2.15)  # the gun for the buildup
C, S = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
TRUNNION = (0.0, art.TRUNNION[1], art.TRUNNION[2] + LIFT)
# The game puts the muzzle straight in front of the socket, so the socket is as high as the raised muzzle.
RING = (0.0, art.TRUNNION[1], round(TRUNNION[2] + 1.81 * S + 0.18 * C, 3))
SOCKETS = [("main", "turret", RING, round(1.81 * C - 0.18 * S, 2))]


def raised(b, bones=None):
    art.mount(b, LIFT, bones and bones[:2])
    if bones:
        b.bone = bones[2]
    with b.at(loc=TRUNNION, rot=(PITCH, 0, 0)):
        art.gun(b)


def body(b, damaged):
    b.bone = "hull"
    art.hull(b, torn=damaged)
    art.stabilisers(b, *LEG, bones=True, broken=("r",) if damaged else ())
    for s, side in ((1, "r"), (-1, "l")):
        b.bone = f"jack_{side}"
        with b.at(mirror=s < 0):
            for y in art.JACKS:
                if damaged and s > 0 and y > 0:
                    continue
                b.box((0.640, y, 0.1925), (0.040, 0.058, 0.335), "leg", floor=True, taper=0.004)
                b.box((0.645, y, 0.016), (0.075, 0.110, 0.032), "pad", floor=True, taper=0.010)
    b.bone = "spade"
    for x in (-0.110, 0.110):
        b.prism([(x - 0.035, -1.075, 0.0), (x + 0.035, -1.075, 0.0), (x + 0.035, -1.020, 0.0), (x - 0.035, -1.020, 0.0)],
                [(x - 0.030, -1.015, 0.215), (x + 0.030, -1.015, 0.215), (x + 0.030, -0.970, 0.215), (x - 0.030, -0.970, 0.215)], "pad", floor=True)
    if not damaged:
        with b.at(loc=SPARE):
            raised(b, ("base", "lift", "gun"))
        return
    from nod_deployed_tick_tank import wound

    b.bone = "hull"
    wound(b, (0.445, -0.708, 0.480), (0, 1, 0), 0.03, (0.170, 0.115), 0.110, 5)
    # The end of the leg, the side plate and splinters lie beside the hull.
    with b.at(loc=(0.96, 0.17, 0.052), rot=(0, 3, 38)):
        with b.at(loc=(-0.18, 0, 0)):
            art.slider(b)
        b.box((0.180, 0, 0.0), (0.050, 0.160, 0.095), "pad", floor=True, taper=0.012)
    with b.at(loc=(0.735, 0.70, 0.105), rot=(0, 62, 8)):
        b.slab([(-0.17, -0.20), (0.13, -0.24), (0.15, 0.12), (0.06, 0.20), (0.02, 0.13), (-0.08, 0.24), (-0.15, 0.10)], "z", -0.013, 0.013, "skirt")
    for x, y, yaw, lx, ly, part in ((0.80, -0.80, 25, 0.15, 0.09, "team"), (0.76, -0.38, 70, 0.10, 0.07, "team"), (0.94, 0.52, -15, 0.09, 0.06, "track")):
        with b.at(loc=(x, y, 0.035), rot=(12, 10, yaw)):
            b.slab([(-lx / 2, -ly / 2), (lx * 0.35, -ly / 2), (lx / 2, 0), (lx * 0.2, ly / 2), (-lx * 0.4, ly * 0.35)], "z", -0.014, 0.014, part)


def shape(b, variant):
    if variant == "turret":
        with b.at(loc=[-v for v in RING]):
            raised(b)
    else:
        body(b, variant == "damaged")


def buildup():
    """The first frame is the vehicle."""
    from buildup_poses import Bone, mix, ramp

    def leg(f):
        """Angle below level and how far it is out: up over the level, then down to the ground."""
        up = ramp(f, 1.5, 7, "smooth")
        angle = mix(art.STOWED[0], -10.0, up) if f < 7.5 else mix(-10.0, LEG[0], ramp(f, 7.5, 13, "smooth"))
        return angle, ramp(f, 5, 9, "smooth")

    bones = {"hull": Bone((0, 0, 0), lambda f: ((0, 0, 0), 0, (1, 1, 1)))}
    end = math.radians(LEG[0])
    for s, side in ((1, "r"), (-1, "l")):
        def turn(f, s=s):
            return (0, 0, 0), s * math.radians(leg(f)[0] - LEG[0]), (1, 1, 1)

        def slide(f, s=s):
            angle, out = leg(f)
            a, r = math.radians(angle), art.SLIDE * (out - LEG[1])
            return (s * r * math.cos(a), 0, -r * math.sin(a)), s * (a - end), (1, 1, 1)

        def foot(f, s=s):
            (x, z), (ex, ez) = art.leg_at(*leg(f)), art.leg_at(*LEG)
            return (s * (x - ex), 0, z - ez), 0, (1, 1, 1)

        hip = (s * art.HIP[0], art.HIP[1], art.HIP[2])
        bones[f"leg_{side}"], bones[f"slide_{side}"] = Bone(hip, turn), Bone(hip, slide)
        bones[f"pad_{side}"] = Bone(hip, foot)
        bones[f"jack_{side}"] = Bone((0, 0, 0), lambda f, s=s: ((-s * 0.120 * (1 - ramp(f, 2, 4.5)), 0, 0), 0, (1, 1, 1)))
    bones["spade"] = Bone((0, 0, 0), lambda f: ((0, 0.130 * (1 - ramp(f, 12.5, 14.5)), 0.120 * (1 - ramp(f, 14, 15.5))), 0, (1, 1, 1)))

    def lift(f):
        return (0, 0, -SPARE[2] - LIFT * (1 - ramp(f, 6, 12, "smooth"))), 0, (1, 1, 1)

    def gun(f):
        return lift(f)[0], math.radians(PITCH) * (ramp(f, 8, 15, "smooth") - 1), (1, 1, 1)

    bones["base"] = Bone(SPARE, lambda f: ((0, 0, -SPARE[2]), 0, (1, 1, 1)))
    bones["lift"] = Bone(SPARE, lift)
    bones["gun"] = Bone(tuple(a + b for a, b in zip(SPARE, TRUNNION)), gun, "X")
    return 16, bones


def paint(t, variant):
    import numpy as np
    from paint_lib import fractures, mix, noise, rgb, step

    every = np.ones(len(t.p), bool)
    art.paint_parts(t, every)
    if variant == "turret":
        art.paint_gun(t, every, tuple(a - b for a, b in zip(TRUNNION, RING)), PITCH)
        return
    spare = t.p[:, 2] < -0.12
    art.paint_gun(t, spare, tuple(a + b for a, b in zip(TRUNNION, SPARE)), PITCH)
    t.ao[spare] = np.maximum(t.ao[spare], 0.80)
    # Dust depends on the height, so the feet are done while the second gun is left out.
    art.paint_hull(t, ~spare)
    s = t["torn"]
    p = t.p
    t.col[s] = rgb(66, 62, 60) * (0.30 + 0.9 * noise(p[s], 22, 4, 76))[:, None]
    t.rough[s], t.metal[s] = 0.8, 0.3
    if variant == "damaged":
        crack = fractures(p * 1.8) * t["team hull skirt dark ridge steel"] * step(0.44, 0.54, noise(p, 2.2, 2, 77))
        t.col *= 1 - 0.8 * crack[:, None]
        t.h -= 0.004 * crack
        for spot, r in (((0.44, -0.68, 0.50), 0.32), ((0.62, 0.72, 0.22), 0.36), ((0.05, 0.35, 0.36), 0.24)):
            d = np.linalg.norm(p - np.array(spot), axis=1)
            soot = step(r, r * 0.55, d + 0.20 * (noise(p, 9, 4, 78) - 0.5))
            t.col[:] = mix(t.col, rgb(24, 23, 25), 0.80 * soot)
            t.rough[:] = np.maximum(t.rough, 0.9 * soot)
        # The right headlight and the tail lamps are dead.
        dead = t["tail"] | t["lamp"] & (p[:, 0] > 0)
        t.glow[dead] = 0
        t.col[dead] *= 0.35
