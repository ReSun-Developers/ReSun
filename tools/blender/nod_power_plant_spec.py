"""Numbers shared by the builder and the painter of the Nod Power Plant, measured in the original sprite (NAPOWR)."""
import math

TOWER = (0.0, 0.58)  # axis of the tower
PLATE = (0.0, 0.16)  # centre of the round plate; it sticks out towards the player's lower left
PLATE_RADIUS, PLATE_EDGE, PLATE_TOP = 1.65, 0.60, 0.70
PARTS = [
    "tower", "band", "ring", "inside", "foot", "plate", "under", "fin", "leg", "box", "pipe", "sleeve", "hose", "conduit",
    "wall",
]

CONE_BOTTOM, CONE_TOP = (1.0, 0.60), (0.655, 2.32)  # radius, height
RING_BOTTOM, TOP = 2.50, 2.845

# Azimuth (-45 faces the player), height at the tower's wall, distance of the tip from the axis.
FINS = {"left": (-90, 1.02, 2.56), "front": (-45, 0.90, 2.26), "right": (45, 0.72, 2.0),
        "far_left": (-135, 0.95, 2.28), "back": (135, 0.90, 1.98)}
FIN_THICKNESS = 0.11

# Lamps of NAPOWR_A: three rows of the columns 0 to 2 the player sees; two more columns are behind.
LAMP_ROWS = (1.19, 1.71, 2.16)
LAMP_AZIMUTHS = (-93, -14, 35, 108, 165)
LAMP_HALF_ANGLE = 2.6
CYCLE_SECONDS = 2.4  # 9 frames of int(900 / 200) = 4 ticks
# NAPOWR_AD lost the column on the right and one lamp on the left: (row, column).
DEAD_LAMPS = {(1, 0), (0, 2), (1, 2), (2, 2), (0, 4), (1, 4), (2, 4)}

# --- Damaged state ---
# The split in the chimney: height, azimuths of its left and right side. Below its foot it goes on as a crack.
SPLIT = [
    (1.86, -19, -19), (1.98, -25, -20), (2.09, -21, -13), (2.20, -29, -17), (2.32, -24, -9), (2.42, -32, -14),
    (2.50, -27, -9), (2.60, -34, -5), (2.70, -29, -10), (2.78, -36, -4), (2.85, -33, -1),
]
CRACK_BELOW = [(1.10, -31), (1.24, -24), (1.36, -29), (1.52, -18), (1.66, -24), (1.76, -16), (1.94, -23)]
# The bite out of the plate: azimuth, half width.
BITE = (-128, 50)


def cone_radius(z):
    (r0, z0), (r1, z1) = CONE_BOTTOM, CONE_TOP
    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)


def plate_edge(azimuth):
    """Radius of the damaged plate."""
    off = abs((azimuth - BITE[0] + 180) % 360 - 180)
    if off >= BITE[1]:
        return PLATE_RADIUS
    tooth = 0.5 + 0.5 * math.sin(azimuth * 0.71) * math.cos(azimuth * 0.31 + 0.8)
    return PLATE_RADIUS - (0.18 + 0.34 * tooth) * min(1.0, (1 - off / BITE[1]) * 3)
