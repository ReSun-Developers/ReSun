"""Nod Artillery dug in, 1x1 cell. It faces +Y, the upper right of the screen, like the original sprite.

After the sprite (GAARTY) and its buildup: the vehicle stays as it is, a pale stabiliser leg swings out of the gap in the
middle of each pod and comes down beside it, short jacks slide out at the four corners, two spades at the back. The
original adds the gun as a voxel turret; here it goes up on its mount. Everything comes from nod_artillery.py.

The turret of the finished building is a model of its own, but the buildup clip has only the parts of the body. So the
body carries a second gun below the ground, which only the buildup brings up."""
import math

import nod_artillery as art
from kit import prune

NAME = "nod_deployed_artillery"
FOLDER, ART = "structures/nod", "structures/nod/nod_deployed_artillery_art.tres"
SIZE = {"": 1024, "damaged": 1024, "turret": 512}
AO_IN_COLOUR = art.AO_IN_COLOUR
BEVEL = art.BEVEL
SHARP = art.SHARP
VARIANTS = ("", "damaged", "turret")
PARTS = art.PARTS

LIFT, PITCH = 0.31, 24.0  # how far the gun goes up and points up
LEG = (35.0, 1.0)
SPARE = (0.0, 0.0, -2.15)  # the gun for the buildup
C, S = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
TRUNNION = (0.0, art.TRUNNION[1], art.TRUNNION[2] + LIFT)
BACK = 0.15  # the hull ends up so far behind the middle of the cell, like the original; until shape() moves it all is in the vehicle's axes
# The game puts the muzzle straight in front of the socket, so the socket is as high as the raised muzzle.
RING = (0.0, round(art.TRUNNION[1] - BACK, 3), round(TRUNNION[2] + art.MUZZLE * S + art.BORE * C, 3))
SOCKETS = [("main", "turret", RING, round(art.MUZZLE * C - art.BORE * S, 2))]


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
                b.box((0.655, y, 0.1925), (0.080, 0.084, 0.335), "leg", floor=True, taper=0.006)
                b.box((0.668, y, 0.020), (0.110, 0.150, 0.040), "pad", floor=True, taper=0.012)
    b.bone = "spade"
    for x in (-0.110, 0.110):
        b.prism([(x - 0.035, -1.075, 0.0), (x + 0.035, -1.075, 0.0), (x + 0.035, -1.020, 0.0), (x - 0.035, -1.020, 0.0)],
                [(x - 0.030, -1.015, 0.215), (x + 0.030, -1.015, 0.215), (x + 0.030, -0.970, 0.215), (x - 0.030, -0.970, 0.215)], "pad", floor=True)
    if not damaged:
        with b.at(loc=SPARE):
            raised(b, ("base", "lift", "gun"))
        return
    b.bone = "hull"
    # The end of the leg, bent at a crack, the side plate and splinters lie beside the hull.
    with b.at(loc=FALLEN[0], rot=(0, 3, FALLEN[1])):
        with b.at(loc=(-0.02, 0.004, 0), rot=(0, 0, -24)):
            b.loft([[(x, -0.024, -0.022), (x, 0.024, -0.022), (x, 0.024, 0.022), (x, -0.024, 0.022)] for x in (-0.170, 0.012)], "leg")
        b.loft([[(x, -0.024, -0.022), (x, 0.024, -0.022), (x, 0.024, 0.022), (x, -0.024, 0.022)] for x in (-0.030, 0.165)], "leg")
        b.box((0.180, 0, 0.0), (0.050, 0.160, 0.095), "pad", floor=True, taper=0.012)
    with b.at(loc=(0.735, 0.70, 0.105), rot=(0, 62, 8)):
        b.slab([(-0.17, -0.20), (0.13, -0.24), (0.15, 0.12), (0.06, 0.20), (0.02, 0.13), (-0.08, 0.24), (-0.15, 0.10)], "z", -0.040, 0.040, "skirt")
    for x, y, yaw, lx, ly, part in ((0.80, -0.80, 25, 0.15, 0.09, "team"), (0.76, -0.38, 70, 0.10, 0.07, "team"), (0.94, 0.52, -15, 0.09, 0.06, "track")):
        with b.at(loc=(x, y, 0.035), rot=(12, 10, yaw)):
            b.slab([(-lx / 2, -ly / 2), (lx * 0.35, -ly / 2), (lx / 2, 0), (lx * 0.2, ly / 2), (-lx * 0.4, ly * 0.35)], "z", -0.022, 0.022, part)


FALLEN = ((0.98, 0.16, 0.050), 38)  # the lost end of the leg: place, degrees


def crown(origin, turn, x, seed, wide=0.075, far=0.12):
    """Cutter for a bar along its own +X: takes away what lies beyond x, with a jagged edge. turn: matrix from the bar to the building."""
    import numpy as np

    rng, count = np.random.default_rng(seed), 9
    rings = []
    for at, jag in ((x, 0.048), (x + far, 0.0)):
        rings.append([tuple(np.array(origin) + turn @ np.array((at + jag * (1 if i % 2 else -1) * rng.uniform(0.4, 1.2), wide * math.cos(math.tau * i / count), wide * math.sin(math.tau * i / count))))
                      for i in range(count)])
    return rings


def torn_off(b):
    """What broke: the leg, its lost end, the headlight box with the corner of its lid."""
    import numpy as np
    from nod_deployed_tick_tank import broken

    def turned(yaw, pitch=0.0):
        c, s, k, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        return np.array(((c, -s, 0), (s, c, 0), (0, 0, 1))) @ np.array(((k, 0, q), (0, 1, 0), (-q, 0, k)))

    broken(b, "leg steel", [crown(art.HIP, turned(0, LEG[0]), art.SLEEVE - 0.075, 4)], lambda c: c.x > 0.50 and abs(c.y) < (0.060 if c.x > 0.70 else 0.043))
    at, yaw = FALLEN
    start = np.array(at) + turned(yaw) @ np.array((-0.02, 0.004, 0.0))
    broken(b, "leg", [crown(start, turned(yaw - 24 + 180), 0.140, 6)], lambda c: c.x > 0.75 and c.z < 0.12 and np.linalg.norm(np.array((c.x, c.y)) - start[:2]) < 0.24)
    jag = [(0.300, 1.10), (0.385, 0.985), (0.370, 0.930), (0.455, 0.905), (0.440, 0.850), (0.520, 0.840), (0.530, 0.775), (0.66, 0.735)]
    rows = [[(x + 0.018 * math.sin(2.1 * i + 1.9 * k), y + 0.022 * math.sin(2.7 * i + 2.3 * k), z) for k, (x, y) in enumerate(jag)] + [(0.75, 0.735, z), (0.75, 1.10, z)]
            for i, z in enumerate((0.345, 0.385, 0.425, 0.460, 0.56))]
    broken(b, "box team lamp", [rows], lambda c: c.x > 0.2 and c.y > 0.70)


def shape(b, variant):
    if variant == "turret":
        with b.at(loc=(0, -art.TRUNNION[1], -RING[2])):
            raised(b)
        return
    body(b, variant == "damaged")
    if variant == "damaged":
        torn_off(b)
    # Last of all: Builder.at() counts vertices, so nothing may be built with it after faces are gone.
    prune(b, keep=("spade", "base", "lift", "gun", *(f"{n}_{side}" for n in ("leg", "slide", "pad", "jack") for side in "rl")), turns=24, ups=(8, 30, 60))
    if variant == "damaged":
        from nod_deployed_tick_tank import wound

        b.bone = "hull"
        wound(b, (0.445, -0.708, 0.480), (0, 1, 0), 0.03, (0.170, 0.115), 0.110, 5)
    for v in b.bm.verts:
        v.co.y -= BACK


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
        bones[f"jack_{side}"] = Bone((0, 0, 0), lambda f, s=s: ((-s * 0.120 * (1 - ramp(f, 4, 6.5)), 0, 0), 0, (1, 1, 1)))
    bones["spade"] = Bone((0, 0, 0), lambda f: ((0, 0.130 * (1 - ramp(f, 12.5, 14.5)), 0.120 * (1 - ramp(f, 14, 15.5))), 0, (1, 1, 1)))

    def lift(f):
        return (0, 0, -SPARE[2] - LIFT * (1 - ramp(f, 6, 12, "smooth"))), 0, (1, 1, 1)

    def gun(f):
        return lift(f)[0], math.radians(PITCH) * (ramp(f, 8, 15, "smooth") - 1), (1, 1, 1)

    bones["base"] = Bone(SPARE, lambda f: ((0, 0, -SPARE[2]), 0, (1, 1, 1)))
    bones["lift"] = Bone(SPARE, lift)
    bones["gun"] = Bone(tuple(a + b for a, b in zip(SPARE, TRUNNION)), gun, "X")

    def backwards(pose):
        """The vehicle stands in the middle of the cell; first it rolls back to its place."""
        def moved(f):
            (x, y, z), *rest = pose(f)
            return ((x, y + BACK * (1 - ramp(f, 1, 4.5, "smooth")), z), *rest)

        return moved

    for bone in bones.values():
        bone.pivot, bone.pose = (bone.pivot[0], bone.pivot[1] - BACK, bone.pivot[2]), backwards(bone.pose)
    return 16, bones


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import fractures, noise, step

    if variant == "turret":
        art.paint_gun(t, np.ones(len(t.p), bool), (0, 0, TRUNNION[2] - RING[2]), PITCH)
        return
    m.edge_distance(t)
    t.p[:, 1] += BACK
    spare = t.p[:, 2] < -0.12
    t.ao[spare] = np.maximum(t.ao[spare], 0.80)
    # The armour behind the jacks and the legs is open when the buildup starts, so no shadow of theirs may stay on it.
    x, y, z = t.p.T
    s = t["skirt"] & (np.abs(t.n[:, 0]) > 0.6) & (z > -0.1) & np.any([np.abs(y - at) < 0.13 for at in art.JACKS], axis=0)
    t.ao[s], t.bend[s] = np.maximum(t.ao[s], 0.90), 0
    art.paint_gun(t, spare, tuple(a + b for a, b in zip(TRUNNION, SPARE)), PITCH)
    art.paint_hull(t, ~spare)
    if variant == "damaged":
        from nod_deployed_tick_tank import torn_metal
        from scipy.spatial import cKDTree

        p, torn = t.p, t["torn"]
        skin = ~torn & ~t["track hull"]
        d = np.minimum(cKDTree(p[torn][::4]).query(p, distance_upper_bound=0.5, workers=8)[0], 0.5)
        end = np.linalg.norm((p - np.array((0.62, 0.46, 0.22))) / np.array((1, 0.8, 1.3)), axis=1)
        whole = ~torn & (x < 0.90)
        m.wounds(t, whole, np.minimum(d * 1.8, end * 1.5)[whole] + 0.06)
        mask = fractures(p * 2.2) * t["team skirt hull dark ridge box"] * 0.8 * step(0.18, 0.04, np.minimum(d, end)) * step(0.47, 0.58, noise(p, 5.0, 2, 77))
        m.cracks(t, slice(None), mask)
        torn_metal(t, torn, p, skin)
        # The right headlights and the tail lamps are dead.
        dead = t["tail"] | t["lamp"] & (x > 0)
        t.glow[dead] = 0
        t.col[dead] *= 0.35
    t.p[:, 1] -= BACK


