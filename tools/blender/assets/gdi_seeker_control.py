"""GDI Seeker Control (GAPLUG2, sprite GAPLUG_E), a plug-in of the GDI Upgrade Center: a ball with a cap and two aerials on a
turntable, a thick barrel with a round lamp and a cluster of lenses, armour blocks and fins at both sides.

After Westwood's render (gdi_upgrade_center/renders/westwood_plugs.jpg, left) at the size of the sprite. Origin: the middle of the
lid it stands on (MOUNTS of gdi_upgrade_center.py), front towards -Y; the rim of the mount is 4 cm higher than the lid, so
everything wider than FOOT begins above that. One model with everything that moves, in one clip "idle", because the game draws
an upgrade that way (UpgradeVisual.gd). The two other plug-ins import the helpers from here."""
import math

from gdi_component_tower import grooves, prune, solid, torn, wounds
from gdi_construction_yard import bevelled

NAME = "gdi_seeker_control"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_seeker_control_art.tres"
SIZE = 512
VARIANTS = ("", "damaged")
PARTS = ["sand", "gold", "brown", "olive", "shell", "steel", "dark", "glass", "lens", "cluster", "lamp", "shine", "torn"]
BEVEL = 0.010
SHARP = 30.0
GROUND = False

FOOT = 0.545  # what stands inside the rim of the mount (LID_R 0.555)
TABLE = 0.215  # upper side of the turntable
BALL, R = 0.60, 0.385  # height of its middle, radius
LAMP = (-0.120, -0.735, 0.475)
CLUSTER = (0.142, -0.660, 0.485)


# --- What the three plug-ins share -------------------------------------------------------------------------------------------


STEP = 4 / 15  # seconds per picture: 900 / Rate(220) = 4 ticks of 1/15 s


class Hidden(dict):
    """LOOPS of a model that has no moving parts of its own: the pipeline finds the bones of the damaged body, but install.py,
    which makes one clip of every entry, sees nothing."""

    def items(self):
        return ()


def pictures(t, values, ease=0.35):
    """Value at t (0 to 1) of a row with one value per picture of the sprite: holds it, then changes quickly to the next."""
    f = (t % 1.0) * len(values)
    i = int(f)
    s = max(0.0, (f - i - 1 + ease) / ease)
    s = s * s * (3 - 2 * s)
    return values[i] + (values[(i + 1) % len(values)] - values[i]) * s


def smooth(t, values):
    """The same for a movement: glides through the pictures."""
    f = (t % 1.0) * len(values)
    i = int(f)
    a, b_, c, d = (values[(i + k) % len(values)] for k in (-1, 0, 1, 2))
    s = f - i
    if b_ == c:
        return b_
    m0, m1 = (0 if a == b_ else (c - a) / 2), (0 if c == d else (d - b_) / 2)
    return (2 * s**3 - 3 * s**2 + 1) * b_ + (s**3 - 2 * s**2 + s) * m0 + (-2 * s**3 + 3 * s**2) * c + (s**3 - s**2) * m1


def turntable(b, layers, segs=20):
    """Stack of round plates: (radius, z, part) from the lid up; the last one closes the top."""
    r, z, part = layers[-1]
    b.lathe((0, 0, 0), layers + [(0, z, part)], segs, back=135 + 180 / segs)


def ball(b, centre, r, low, high, bands, segs, part):
    """Part of a sphere between two angles (degrees above its middle)."""
    line = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), part) for a in (low + (high - low) * i / bands for i in range(bands + 1))]
    b.lathe(centre, line, segs, back=135 + 180 / segs)


def burst(b, first, inside, middle, depth=0.045, rough=0.03, seed=3, part="torn"):
    """Blows a hole into the faces made since number `first`: drops those whose middle is inside(), makes the edge ragged and
    gives it a thickness towards `middle`."""
    import random

    import bmesh
    from mathutils import Vector

    rng, bm, middle = random.Random(seed), b.bm, Vector(middle)
    bm.faces.ensure_lookup_table()
    near = [f for f in bm.faces[first:] if len(f.verts) > 3 and any(inside(v.co) for v in f.verts)]
    cut = bmesh.ops.triangulate(bm, faces=near)["faces"]
    bm.faces.ensure_lookup_table()
    shell = set(bm.faces[first:]) | set(cut)
    gone = [f for f in shell if inside(f.calc_center_median())]
    edges = {e for f in gone for e in f.edges}
    keep = [e for e in edges if any(f not in gone for f in e.link_faces)]
    bmesh.ops.delete(bm, geom=gone, context="FACES_ONLY")
    hollow = sum((v.co for e in keep for v in e.verts), Vector()) / max(1, 2 * len(keep))
    verts = {v for e in keep for v in e.verts}
    for v in verts:
        reach = (v.co - middle).length
        v.co += (hollow - v.co).normalized() * rng.uniform(-0.4, 1.0) * rough
        v.co = middle + (v.co - middle).normalized() * reach
    deep = {v: bm.verts.new(v.co + (middle - v.co).normalized() * depth) for v in verts}
    for e in keep:
        f = e.link_faces[0]
        loop = next(x for x in f.loops if x.edge == e)
        p, q = loop.vert, loop.link_loop_next.vert
        b.face((q, p, deep[p], deep[q]), part)
        b._seam(p, q)
    bm.verts.ensure_lookup_table()


def chunks(b, places):
    """Rubble: (x, y, z of the floor, size, turn, part)."""
    for x, y, z, s, yaw, part in places:
        b.box((x, y, z + s * 0.28), (s, s * 0.75, s * 0.6), part, yaw=yaw, taper=s * 0.17)


def plates(t, sel, tones, size=0.30, seed=1, dirt=0.8):
    """Worn armour like that of the War Factory (worn), at the scale of a plug-in: large plates with a tone of their own, thin
    joints, runs of dirt, bright edges against dark corners."""
    import numpy as np
    from gdi_war_factory import flat, patches
    from paint_lib import mix, noise, rgb, step

    if not sel.any():
        return
    p, n = t.p[sel], t.n[sel]
    pick, near = patches(*flat(t, sel), size, seed)
    c = np.array([rgb(*x) for x in tones], np.float32)[(pick * len(tones)).astype(int).clip(0, len(tones) - 1)]
    big, mid, fine = noise(p, 3.5, 4, 21 + seed), noise(p, 13, 3, 22 + seed), noise(p, 50, 3, 23)
    c = c * (0.80 + 0.36 * big + 0.12 * (fine - 0.5))[:, None]
    joint = step(0.0075, 0.003, near) * (0.55 + 0.45 * step(0.35, 0.55, mid))
    c = c * (1 - 0.42 * joint)[:, None]
    wall = 1 - np.abs(n[:, 2]) ** 2
    dark = rgb(58, 50, 42)
    c = mix(c, dark, 0.62 * dirt * wall * step(0.55, 0.74, noise(p, (24, 24, 3.0), 4, 24)))
    c = mix(c, dark, 0.50 * dirt * step(0.60, 0.70, 0.6 * noise(p, (9, 9, 17), 4, 25) + 0.4 * noise(p, (5, 26, 11), 3, 26)))
    c = mix(c, c * 0.30, 0.85 * step(0.62, 0.15, t.ao[sel]))
    edge = t.edge[sel]
    c = mix(c, np.minimum(c * 1.60 + 0.06, 1), 0.85 * edge * step(0.28, 0.52, mid))
    chip = step(0.76, 0.82, fine * 0.55 + 0.45 * edge) * step(0.44, 0.58, mid)
    t.col[sel] = mix(c, rgb(84, 80, 76), 0.8 * chip)
    t.rough[sel] = 0.68 + 0.22 * (big - 0.5)
    t.metal[sel] = 0.5 * chip
    t.h[sel] += 0.0008 * mid - 0.0022 * joint - 0.0010 * chip


def common(t):
    """Paint of the parts that all three have."""
    from gdi_war_factory import BROWN, GOLD, SAND
    from paint_lib import metal, noise, rgb

    plates(t, t["sand"], SAND, 0.28, 3)
    t.col[t["sand"]] *= (0.97, 0.90, 0.76)
    plates(t, t["gold"], GOLD, 0.30, 5)
    plates(t, t["brown"], BROWN, 0.30, 7)
    t.col[t["brown"]] *= (0.70, 0.67, 0.56)
    plates(t, t["olive"], ((126, 121, 98), (142, 135, 108), (134, 128, 104)), 0.60, 9, 0.6)
    metal(t, t["steel"], rgb(118, 121, 128), 1.0, 0.48, 0.55)
    metal(t, t["dark"], rgb(40, 40, 43), 0.9, 0.6, 0.4)
    torn(t, t["torn"])
    s = t["torn"]
    t.col[s] *= 0.75 + 0.3 * noise(t.p[s], 30, 2, 5)[:, None]


# --- The Seeker Control -------------------------------------------------------------------------------------------------------


def oval(y, hx, hz, cx=0.0, cz=0.0, n=14, power=2.8):
    """Rounded outline in a plane y = const."""
    out = []
    for i in range(n):
        a = math.tau * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        out.append((cx + hx * math.copysign(abs(c) ** (2 / power), c), y, cz + hz * math.copysign(abs(s) ** (2 / power), s)))
    return out


def barrel(b, damaged):
    z = 0.480
    with solid(b):
        # The sleeve that comes out of the ball, and the thick collar around the mouth.
        b.loft([oval(-0.18, 0.245, 0.205, 0, z), oval(-0.46, 0.260, 0.215, 0, z)], "brown", floor=False, cap=False)
    with solid(b):
        b.loft([oval(-0.45, 0.245, 0.200, 0, z), oval(-0.45, 0.300, 0.238, 0, z), oval(-0.475, 0.315, 0.250, 0, z), oval(-0.665, 0.315, 0.250, 0, z), oval(-0.695, 0.298, 0.232, 0, z),
                oval(-0.695, 0.266, 0.200, 0, z), oval(-0.610, 0.256, 0.190, 0, z)], ["gold", "gold", "gold", "sand", "sand", "dark"], "dark", floor=False)
    # The lamp in its thick housing, and the cluster of four lenses beside it.
    x, y, h = LAMP
    with b.at(loc=(x, y, h), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.126, -0.13, "steel"), (0.126, -0.03, "steel"), (0.110, 0.0, "steel"), (0.098, 0.0, "dark"), (0.094, -0.022, "lens"), (0, -0.012, "lens")], 14)
    x, y, h = CLUSTER
    with b.at(loc=(x, y, h), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.112, -0.05, "steel"), (0.110, 0.0, "steel"), (0.104, 0.004, "cluster"), (0, 0.012, "cluster")], 14)


def side(b, broken):
    """Blocks and fin on the right; the left side is the mirror image."""
    bevelled(b, [(0.28, TABLE - 0.01), (0.565, TABLE - 0.01), (0.565, 0.40), (0.50, 0.475), (0.28, 0.475)], "y", -0.15, 0.27, "gold", 0.025, 0.022)
    bevelled(b, [(0.33, TABLE - 0.01), (0.520, TABLE - 0.01), (0.520, 0.315), (0.475, 0.355), (0.33, 0.355)], "y", -0.36, -0.13, "sand", 0.02, 0.018)
    b.box((0.40, -0.40, TABLE + 0.012), (0.17, 0.10, 0.045), "dark", taper=0.008)
    if broken:
        bevelled(b, [(0.31, 0.45), (0.43, 0.45), (0.475, 0.55), (0.40, 0.53), (0.36, 0.59)], "y", -0.07, 0.19, "torn", 0.01, 0.004)
        return
    # The fin leans outwards.
    bevelled(b, [(0.27, 0.42), (0.430, 0.42), (0.590, 0.660), (0.665, 0.925), (0.500, 0.830), (0.300, 0.62)], "y", -0.09, 0.21, "sand", 0.025, 0.022)


def aerial(b, broken):
    b.lathe((0.345, 0.06, 0.835), [(0.045, -0.075, "steel"), (0.072, -0.02, "shine"), (0.060, 0.045, "shine"), (0.022, 0.075, "dark")], 8)
    top = 1.02 if broken else 1.60
    b.tube([(0.345, 0.06, 0.88), (0.345 + 0.03 * broken, 0.06, top)], [0.023, 0.015 if broken else 0.011], 4, "dark", cap=True)


def shape(b, variant):
    damaged = variant == "damaged"
    b.bone = "foot"
    turntable(b, [(FOOT, 0.0, "dark"), (FOOT, 0.052, "olive"), (0.605, 0.060, "olive"), (0.605, 0.100, "olive"), (0.590, 0.115, "dark")])
    b.bone = "head"
    turntable(b, [(0.565, 0.112, "dark"), (0.565, 0.142, "olive"), (0.622, 0.146, "olive"), (0.622, 0.195, "olive"), (0.600, TABLE, "olive")])
    first = len(b.bm.faces)
    ball(b, (0, 0, BALL), R, -52, 48, 5, 16, "shell")
    # Cap: a dark groove and a dome of its own.
    cap = [(0.262, 0.275, "dark"), (0.262, 0.300, "olive"), (0.285, 0.305, "olive"), (0.270, 0.350, "olive"), (0.185, 0.420, "olive"), (0.080, 0.452, "olive"), (0, 0.458, "olive")]
    b.lathe((0, 0, BALL), cap, 16, back=135 + 180 / 16)
    if damaged:
        def hole(c):
            d = c - spot
            return d.length < 0.295

        from mathutils import Vector

        spot = Vector((0.27, -0.10, BALL + 0.33))
        burst(b, first, hole, (0, 0, BALL), 0.05, 0.035, 5)
        b.lathe((0, 0, BALL), [(0.300, -0.12, "torn"), (0.330, 0.02, "torn"), (0.290, 0.16, "torn"), (0.225, 0.27, "torn"), (0.150, 0.37, "torn"), (0, 0.40, "torn")], 12)
        for p, q in (((0.05, -0.05, 0.75), (0.30, -0.16, 1.00)), ((0.10, 0.05, 0.75), (0.17, 0.12, 1.06)), ((0.20, -0.10, 0.70), (0.41, -0.05, 0.86))):
            b.beam(p, q, 0.030, 0.030, "steel")
    barrel(b, damaged)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            side(b, damaged and s > 0)
            if not (damaged and s > 0):
                aerial(b, False)
    if damaged:
        chunks(b, [(0.40, -0.45, TABLE, 0.13, 25, "sand"), (0.50, 0.40, TABLE, 0.10, 60, "sand"), (0.25, -0.53, TABLE, 0.07, 80, "olive"), (0.20, 0.50, TABLE, 0.08, 10, "gold")])
    b.bone = "lamp"
    x, y, h = LAMP
    with b.at(loc=(x, y - 0.010, h), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.092, -0.004, "lamp"), (0, 0.010, "lamp")], 12)
    prune(b, ("lens", "lamp"))


# 14 pictures: it swings towards the player, the lamp blinks three times, it swings back.
YAW = [5, 18, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 18, 5]
LIGHT = [0.90, 0.95, 1.0, 0.55, 0.02, 0.50, 1.0, 0.60, 0.02, 0.50, 1.0, 1.0, 0.92, 0.88]


def idle(t):
    s = pictures(t, LIGHT)
    return {"head": ((0, 0, 0), (0, 0, smooth(t, YAW))), "lamp": ((0, 0, 0), (0, 0, 0), (s, 1, s))}


JOINTS = {"foot": (None, (0, 0, 0)), "head": (None, (0, 0, 0)), "lamp": ("head", (LAMP[0], LAMP[1], LAMP[2]))}
CLIPS = {"idle": (len(YAW) * STEP, idle)}
LOOPS = Hidden(damaged=(JOINTS, CLIPS))


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    common(t)
    # Turntable: marks around the edge, a worn track where the blocks stand.
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    s = t["olive"] & (z < TABLE + 0.01) & (np.abs(n[:, 2]) < 0.5)
    grooves(t, s, line(a[s], 24, 1.4), 0.55, 0.004)
    s = t["olive"] & (n[:, 2] > 0.9) & (z < TABLE + 0.01) & (z > TABLE - 0.01)
    grooves(t, s, step(0.010, 0.004, np.abs(r[s] - 0.555)), 0.45, 0.003)
    # Cap: one seam.
    s = t["olive"] & (z > BALL + 0.28)
    t.col[s] *= np.array((1.10, 1.09, 1.02))
    grooves(t, s, step(0.010, 0.004, np.abs(r[s] - 0.185)), 0.5, 0.003)
    # The ball: grey shell, in front a window in a golden frame, dark glass above the barrel.
    s = t["shell"]
    plates(t, s, ((122, 119, 104), (136, 132, 114), (112, 109, 97)), 0.42, 13, 0.7)
    ang = np.degrees(np.arctan2(x[s], -y[s]))
    up = z[s] - BALL
    d = np.sqrt((ang / 62.0) ** 2 + ((up + 0.03) / 0.265) ** 2)
    glass = step(1.0, 0.985, d)
    sheen = noise(p[s], (3, 3, 9), 4, 6)
    pane = mix(rgb(52, 40, 22), rgb(206, 164, 84), step(0.42, 0.75, sheen + 0.9 * up))
    t.col[s] = mix(t.col[s], pane, glass)
    t.rough[s], t.metal[s] = mix(t.rough[s], 0.16, glass), mix(t.metal[s], 0.15, glass)
    rim = step(0.985, 1.0, d) * step(1.13, 1.11, d)
    t.col[s] = mix(t.col[s], rgb(236, 196, 116) * (0.75 + 0.4 * noise(p[s], 14, 3, 8))[:, None], rim)
    grooves(t, s, step(0.035, 0.015, np.abs(d - 1.15)) + 0.8 * step(0.02, 0.01, np.abs(d - 0.985)), 0.65, 0.004)
    t.h[s] += 0.004 * rim
    # Spokes behind the lamp.
    s = t["dark"] & (n[:, 1] < -0.8) & (np.abs(x) < 0.3) & (y < -0.55)
    u, v = x[s] - LAMP[0], z[s] - LAMP[2]
    spoke = step(0.016, 0.010, np.abs(((np.degrees(np.arctan2(v, u)) / 45 + 0.5) % 1 - 0.5) * np.radians(45) * np.hypot(u, v)))
    t.col[s] = mix(rgb(120, 96, 52), rgb(24, 24, 26), spoke)
    s = t["lens"]
    metal(t, s, rgb(108, 120, 122), 0, 0.2, 0.3)
    q = np.hypot(x[s] - LAMP[0], z[s] - LAMP[2]) / 0.094
    t.col[s] *= (0.55 + 0.6 * step(1.0, 0.2, q))[:, None]
    t.glow[s] = rgb(40, 44, 40)
    s = t["lamp"]
    q = np.hypot(x[s] - LAMP[0], z[s] - LAMP[2]) / 0.092
    t.col[s], t.rough[s] = rgb(244, 248, 246), 0.3
    t.glow[s] = mix(rgb(236, 244, 240), rgb(150, 170, 160), step(0.5, 1.0, q))
    s = t["shine"]
    metal(t, s, rgb(206, 208, 206), 0.4, 0.4, 0.2)
    # Four lenses, with a red and a green light between them.
    s = t["cluster"]
    u, v = x[s] - CLUSTER[0], z[s] - CLUSTER[2]
    metal(t, s, rgb(96, 100, 108), 0.4, 0.4, 0.5)
    dead = variant == "damaged"
    for cx, cy in ((0, 0.060), (0, -0.060), (0.060, 0), (-0.060, 0)):
        d = np.hypot(u - cx, v - cy)
        t.col[s] = mix(t.col[s], rgb(26, 28, 32), step(0.042, 0.038, d))
        t.col[s] = mix(t.col[s], rgb(190, 198, 206) * (0.65 + 5 * np.clip(v - cy + 0.03, 0, 0.09))[:, None], step(0.034, 0.030, d))
        if not dead:
            t.glow[s] = np.maximum(t.glow[s], rgb(58, 64, 72) * step(0.034, 0.028, d)[:, None])
    for cx, cy, c in ((-0.058, -0.062, rgb(230, 40, 24)), (0.062, -0.060, rgb(40, 200, 60))):
        d = step(0.016, 0.010, np.hypot(u - cx, v - cy))
        t.col[s] = mix(t.col[s], c, d)
        if not dead:
            t.glow[s] = mix(t.glow[s], c, d)
    if dead:
        wounds(t, t["gold sand brown olive"], ((0.27, -0.12, 0.93, 0.26), (0.42, 0.05, 0.52, 0.16), (0.30, -0.55, 0.70, 0.16, 0.6)), 1.6)
