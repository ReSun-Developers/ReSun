#!/usr/bin/env python3
"""Generates the placeholder ground textures of the LATs.

Usage: python tools/ground_placeholders.py [output folder]
Needs numpy and Pillow. The format is described in
games/ts/assets/textures/ground/README.md.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 256
DEFAULT_OUT = Path(__file__).parent.parent / "games/ts/assets/textures/ground"


def noise(seed, low, high):
    """Seamless noise between 0 and 1 with `low` to `high` waves per repeat."""
    spectrum = np.fft.fft2(np.random.default_rng(seed).normal(size=(SIZE, SIZE)))
    freq = np.fft.fftfreq(SIZE) * SIZE
    radius = np.hypot(*np.meshgrid(freq, freq))
    band = (radius >= low) & (radius <= high)
    field = np.fft.ifft2(spectrum * band / np.maximum(radius, 1)).real
    field = (field - field.mean()) / field.std()
    return np.clip(field * 0.2 + 0.5, 0, 1)


def cells(seed, count):
    """Seamless cell pattern: distance to the border between random points."""
    points = np.random.default_rng(seed).random((count, 2)) * SIZE
    grid = np.stack(np.meshgrid(np.arange(SIZE), np.arange(SIZE)), -1)[:, :, None]
    delta = np.abs(grid - points)
    dist = np.sort(np.linalg.norm(np.minimum(delta, SIZE - delta), axis=-1), axis=-1)
    return dist[..., 1] - dist[..., 0]


def ramp(value, *colors):
    """Colour gradient over 0..1 through the given RGB colours."""
    stops = np.linspace(0, 1, len(colors))
    return np.stack([np.interp(value, stops, [c[i] for c in colors]) for i in range(3)], -1)


def clear():
    height = noise(1, 2, 60)
    return ramp(noise(2, 1, 40), (74, 72, 44), (98, 94, 58), (122, 112, 74)), height, 0.95, 5


def rough():
    stones = np.clip(cells(3, 160) / 9, 0, 1)
    height = stones * 0.6 + noise(4, 3, 60) * 0.4
    return ramp(height, (44, 34, 26), (86, 68, 50), (112, 94, 72)), height, 0.95, 9


def sand():
    y = np.arange(SIZE)[:, None] / SIZE
    ripples = 0.5 + 0.5 * np.sin(2 * np.pi * (12 * y + 1.6 * noise(5, 1, 5)))
    height = ripples * 0.7 + noise(6, 8, 90) * 0.3
    return ramp(height, (164, 136, 88), (190, 162, 110), (206, 180, 128)), height, 0.9, 4


def pavement():
    # Slabs of 2 m: one per cell at a repeat of 8 m.
    line = np.minimum(np.arange(SIZE) % 64, 63 - np.arange(SIZE) % 64)
    slab = np.clip(np.minimum(line[None, :], line[:, None]) / 2, 0, 1)
    tint = np.kron(np.random.default_rng(7).random((4, 4)), np.ones((64, 64)))
    value = slab * (0.55 + 0.2 * tint + 0.25 * noise(8, 6, 90))
    return ramp(value, (52, 53, 56), (104, 106, 110), (150, 152, 156)), slab, 0.75, 4


def green():
    blades = noise(9, 20, 100)
    color = ramp(blades * 0.6 + noise(10, 1, 12) * 0.4, (26, 48, 18), (52, 88, 32), (92, 126, 52))
    return color, blades, 0.95, 7


def crystal():
    shards = np.clip(cells(11, 90) / 14, 0, 1)
    color = ramp(shards * 0.75 + noise(12, 2, 30) * 0.25, (40, 74, 96), (92, 140, 164), (178, 212, 224))
    return color, shards, 0.35, 8


def mold():
    blobs = noise(13, 3, 14)
    height = np.clip((blobs - 0.4) * 4, 0, 1)
    color = ramp(height * 0.7 + noise(14, 10, 80) * 0.3, (58, 40, 52), (96, 62, 100), (148, 104, 142))
    return color, height, 0.7, 6


def save(folder, name, color, height, roughness, strength):
    def write(kind, data, colors):
        image = Image.fromarray(np.clip(data, 0, 255).astype(np.uint8))
        if image.mode == "RGB":
            # A palette keeps the files small.
            image = image.quantize(colors)
        image.save(folder / f"{name}_{kind}.png", optimize=True)

    write("albedo", color, 64)
    # OpenGL convention: green points up in the image.
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength / 2
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength / 2
    normal = np.stack([-dx, dy, np.ones_like(dx)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    write("normal", normal * 127.5 + 127.5, 128)
    write("roughness", (roughness + (0.5 - height) * 0.1) * 255 // 8 * 8, 0)


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    folder.mkdir(parents=True, exist_ok=True)
    for make in (clear, rough, sand, pavement, green, crystal, mold):
        save(folder, make.__name__, *make())


if __name__ == "__main__":
    main()
