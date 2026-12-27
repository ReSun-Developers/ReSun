"""Numbers shared by the builder and the painter of the GDI Power Plant."""

D = 1.05  # distance of the tower and the round bases from the centre, one in each cell
BODY_PARTS = [
    "concrete", "rim", "lid", "collar", "cone", "cone_inside", "bracket", "insulator", "hub", "dome",
    "pipe", "plaza", "roof", "cabinet", "ledge",
    # only in the damaged body: the hollow below a lid, broken concrete, edges of broken steel
    "pit", "torn", "shard",
]
TURBINE_PARTS = ["shell", "rib", "glow", "cap", "shell_top"]

# Every round base ends at the same height, the foot of the tower too. A lid lies 0.045 above that.
LID_HEIGHT = 0.40
WALL_TOP = LID_HEIGHT - 0.045  # upper edge of the concrete: where the rim lies on it, and the ledge of the tower


def base_radius(z):
    """Outer wall of the four round bases, the foot of the tower too: a little steeper in its upper half."""
    knee = 0.4835 * WALL_TOP
    return 0.86 - 0.11 * z / knee if z < knee else 0.75 - 0.105 * (z - knee) / (WALL_TOP - knee)


# The collar stands on the foot. Door and louvres in it: middle and half of the height of their boxes.
COLLAR_TOP = WALL_TOP + 0.61
DOOR = (WALL_TOP + 0.31, 0.21)

# The cone of the tower is one straight wall. Its plates are painted: the heights of their seams.
CONE_BOTTOM, CONE_TOP = (0.645, COLLAR_TOP + 0.04), (0.365, 2.82)  # radius, height
CONE_SEAMS = (1.37, 1.68, 2.14, 2.59)


def cone_radius(z):
    (r0, z0), (r1, z1) = CONE_BOTTOM, CONE_TOP
    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)


# Tower lamps, bottom row first: height, and azimuths in degrees (-45 faces the player). The three lamps
# on the player's side are where GAPOWR_A has them; two more are behind.
LAMP_ROWS = [
    (1.346, (-102, -25, 12, 100, 170)),
    (1.656, (-98, -28, 8, 100, 170)),
    (2.116, (-96, -33, -1, 100, 170)),
    (2.566, (-87, -38, -12, 100, 170)),
]
LAMP_HALF_ANGLE = 5.0
# GAPOWR_A and GAPOWR_B run at Rate=220: int(900 / 220) = 4 ticks of 1/15 s per frame, 12 frames.
CYCLE_SECONDS = 3.2
# The turbine moves on by two ribs per cycle, clockwise seen from above.
TURBINE_RIBS = 8
TURBINE_TURN_SECONDS = TURBINE_RIBS / 2 * CYCLE_SECONDS

# The turbine model's origin is the middle of a lid, so one file serves every slot. Engine axes, for
# AnimClipData.offset. The first is built with the plant; the others are the Power Turbine add-on, in
# the order of PowerUp1Loc and PowerUp2Loc in art.ini.
TURBINE_SLOTS = {
    "built_in": (D, LID_HEIGHT, -D),  # right
    "add_on_1": (D, LID_HEIGHT, D),  # front
    "add_on_2": (-D, LID_HEIGHT, D),  # left
}

# --- Damaged state (sprite frame 1) ---
# GAPOWR_A frames 12-23: the lamps that still work, as (row, index in LAMP_ROWS).
WORKING_LAMPS = {(0, 0), (0, 1), (0, 2), (1, 1), (3, 2)}
# Hole in the side of the cone: azimuth, height, radius.
CONE_HOLE = (-84, 1.74, 0.15)
# The two free slots are broken: azimuth of the gap in the rim; the broken upper edge of the concrete there as (degrees
# from that azimuth, height as a share of WALL_TOP), its lowest point first in a crack that runs to the ground; breaks
# through the rest of the rim (degrees from the gap); seed of the pattern of cracks in the lid.
BREAKS = {
    "front": (-58, ((-27, 1.0), (-24, 0.87), (-16, 0.89), (-12, 0.70), (-6, 0.74), (0, 0.48), (4, 0.66), (10, 0.63),
                    (15, 0.82), (22, 0.85), (25, 1.0)), (92, 205), 4),
    "left": (-108, ((-24, 1.0), (-21, 0.86), (-13, 0.81), (-8, 0.64), (-2, 0.67), (2, 0.55), (7, 0.76), (14, 0.74),
                    (19, 0.89), (26, 0.90), (30, 1.0)), (75, 160, 232), 11),
}


def crack_line(name):
    """Crack from the lowest point of the gap to the ground, as (azimuth, height)."""
    at, edge, _, seed = BREAKS[name]
    low = min(edge, key=lambda p: p[1])
    side = 1 if seed % 2 else -1
    steps = ((0, low[1]), (4, 0.42), (-1, 0.31), (6, 0.18), (3, 0.0))
    return [(at + low[0] + side * d, z * WALL_TOP) for d, z in steps]


def broken_top(azimuth):
    """Height of the chimney's broken edge. The gap is on the left of the corner that faces the player."""
    import math

    d = abs((azimuth + 72 + 180) % 360 - 180)
    tooth = 0.5 + 0.5 * math.sin(azimuth * 0.55) * math.cos(azimuth * 0.23 + 1.3)
    if d < 44:
        return 2.26 + 0.24 * tooth
    if d < 66:
        return 2.50 + 0.22 * tooth
    return 2.70 + 0.12 * tooth
