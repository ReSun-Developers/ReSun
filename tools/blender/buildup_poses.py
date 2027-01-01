"""How the parts of a building move while it is built. No Blender needed, so asset files can import it."""
import math

import numpy as np


def mix(a, b, t):
    return a + (b - a) * t


def ramp(f, start, end, ease="out"):
    """0 to 1 between two sprite frames (1 to 20)."""
    t = min(1.0, max(0.0, (f - start) / (end - start)))
    if ease == "out":
        return 1 - (1 - t) ** 2
    return t * t * (3 - 2 * t)


class Bone:
    """pose(sprite frame) gives location, angle around `axis` and scale, relative to the finished building."""

    def __init__(self, pivot, pose, axis="Y"):
        self.pivot, self.pose, self.axis = pivot, pose, axis


def rise(depth, start, end, spread=1.0, spread_from=None, ease="smooth"):
    """Comes up from below; from `spread_from` on it also widens from `spread` to full size."""

    def pose(f):
        s = mix(spread, 1, ramp(f, start if spread_from is None else spread_from, end))
        return (0, 0, -depth * (1 - ramp(f, start, end, ease))), 0, (s, s, 1)

    return pose


def disc(start, end):
    def pose(f):
        s = max(0.02, ramp(f, start, end))
        return (0, 0, -0.08 * (1 - ramp(f, start - 0.2, start))), 0, (s, s, 1)

    return pose


def late(depth, start, end):
    """Like rise, but stays far below until it starts: for parts higher than their way up."""
    up = rise(depth, start, end)
    return lambda f: up(f) if f >= start else ((0, 0, -30.0), 0, (1, 1, 1))


# --- Clips made of matrices: pose(sprite frame) gives {bone: 4x4}, where the finished building is the unit matrix.

def move(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = x, y, z
    return m


def turn(axis, degrees, at=(0, 0, 0)):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    i, j = {"X": (1, 2), "Y": (2, 0), "Z": (0, 1)}[axis]
    m = np.eye(4)
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return move(*at) @ m @ move(*(-np.asarray(at, float)))


def grow(x=1.0, y=1.0, z=1.0, at=(0, 0, 0)):
    """Never quite 0, which would leave no direction to come back from."""
    m = np.diag([max(x, 1e-3), max(y, 1e-3), max(z, 1e-3), 1.0])
    return move(*at) @ m @ move(*(-np.asarray(at, float)))


GONE = grow(0, 0, 0, (0, 0, -0.3))  # a speck under the ground
