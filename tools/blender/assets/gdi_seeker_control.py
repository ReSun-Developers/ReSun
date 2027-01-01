"""GDI Seeker Control (GAPLUG2, sprite GAPLUG_E), a plug-in of the GDI Upgrade Center: a ball with a cap and two aerials on a
turntable, a thick barrel with a round lamp and a cluster of lenses, armour blocks and fins at both sides.

After Westwood's render (gdi_upgrade_center/renders/westwood_plugs.jpg, left) at the size of the sprite. Origin: the middle of the
lid it stands on (MOUNTS of gdi_upgrade_center.py), front towards -Y; the rim of the mount is 4 cm higher than the lid, so
everything wider than FOOT begins above that. One model with everything that moves, in one clip "idle", because the game draws
an upgrade that way (UpgradeVisual.gd). What the three plug-ins share lies in kit.py and materials_gdi.py."""
import math

from kit import FOOT, STEP, Hidden, ball, bevelled, burst, chunks, pictures, prune, smooth, solid, turntable

NAME = "gdi_seeker_control"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_seeker_control_art.tres"
SIZE = 512
VARIANTS = ("", "damaged")
PARTS = ["sand", "gold", "brown", "olive", "shell", "steel", "dark", "glass", "lens", "cluster", "lamp", "shine", "torn"]
BEVEL = 0.010
SHARP = 30.0
GROUND = False
AO_IN_COLOUR, DOUBLE = 0.0, True

TABLE = 0.215  # upper side of the turntable
BALL, R = 0.60, 0.385  # height of its middle, radius
LAMP = (-0.120, -0.735, 0.475)
CLUSTER = (0.142, -0.660, 0.485)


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
    b.lathe((0.345, 0.06, 0.835), [(0.050, -0.075, "steel"), (0.080, -0.02, "shine"), (0.068, 0.045, "shine"), (0.030, 0.075, "dark")], 8)
    top = 1.02 if broken else 1.60
    b.tube([(0.345, 0.06, 0.88), (0.345 + 0.03 * broken, 0.06, top)], [0.036, 0.030 if broken else 0.024], 6, "dark", cap=True)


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
        b.lathe((0, 0, 0), [(0.078, -0.004, "lamp"), (0, 0.010, "lamp")], 12)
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

    import materials as m
    import materials_gdi as g

    p, n = t.p, t.n
    x, y, z = p.T
    g.plugin_paint(t)
    # Turntable: marks around the edge, a worn track where the blocks stand.
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    s = t["olive"] & (z < TABLE + 0.01) & (np.abs(n[:, 2]) < 0.5)
    g.grooves(t, s, line(a[s], 24, 1.4), 0.55, 0.004)
    s = t["olive"] & (n[:, 2] > 0.9) & (z < TABLE + 0.01) & (z > TABLE - 0.01)
    g.grooves(t, s, step(0.010, 0.004, np.abs(r[s] - 0.555)), 0.45, 0.003)
    # Cap: one seam.
    s = t["olive"] & (z > BALL + 0.28)
    g.grooves(t, s, step(0.010, 0.004, np.abs(r[s] - 0.185)), 0.5, 0.003)
    g.plugin_seal(t, t["glass lens cluster lamp shine"], variant == "damaged")
    # The ball: grey shell, in front a window in a golden frame, dark glass above the barrel.
    s = t["shell"]
    m.coat(t, s, "gdi_olive", 9)
    m.retint(t, s, to=(98, 9))
    m.smudge(t, s, "gdi_shade", 0.4 * step(0.50, 0.66, noise(p[s], 5, 4, 13)))
    ang = np.degrees(np.arctan2(x[s], -y[s]))
    up = z[s] - BALL
    d = np.sqrt((ang / 62.0) ** 2 + ((up + 0.03) / 0.265) ** 2)
    glass = step(1.0, 0.985, d)
    sheen = noise(p[s], (3, 3, 9), 4, 6)
    pane = mix(rgb(46, 38, 24), rgb(150, 124, 70), step(0.42, 0.75, sheen + 0.9 * up))
    t.col[s] = mix(t.col[s], pane, glass)
    t.rough[s], t.metal[s] = mix(t.rough[s], 0.16, glass), mix(t.metal[s], 0.15, glass)
    rim = step(0.985, 1.0, d) * step(1.13, 1.11, d)
    t.col[s] = mix(t.col[s], rgb(170, 142, 82) * (0.75 + 0.4 * noise(p[s], 14, 3, 8))[:, None], rim)
    g.grooves(t, s, step(0.035, 0.015, np.abs(d - 1.15)) + 0.8 * step(0.02, 0.01, np.abs(d - 0.985)), 0.65, 0.004)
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
    q = np.hypot(x[s] - LAMP[0], z[s] - LAMP[2]) / 0.078
    t.col[s], t.rough[s] = mix(rgb(222, 226, 218), rgb(112, 116, 110), step(0.35, 1.0, q)), 0.4
    t.glow[s] = mix(rgb(118, 122, 118), rgb(26, 28, 26), step(0.25, 0.95, q))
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
