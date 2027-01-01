#!/usr/bin/env python3
"""Make the rough landscape's four periodic materials: python rough_textures.py ASSET_FOLDER.

Only Python's standard library is needed. No pictures or other input data are read.
Colour maps are sRGB; normals and height maps are linear data. All coordinates wrap.
"""

import math
from pathlib import Path
import random
import struct
import sys
import zlib


SIZE = 128


def png(path, pixels):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    scan = b"".join(b"\0" + bytes(pixels[y * SIZE * 3:(y + 1) * SIZE * 3]) for y in range(SIZE))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", SIZE, SIZE, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(scan, 9)) + chunk(b"IEND", b""))


def field(seed):
    rng = random.Random(seed)
    layers = [(n, [rng.random() for _ in range(n * n)], gain)
              for n, gain in [(4, .52), (8, .25), (16, .13), (32, .07), (64, .03)]]

    def value(x, y):
        result = 0.0
        for n, grid, gain in layers:
            u, v = x * n / SIZE, y * n / SIZE
            ix, iy = math.floor(u), math.floor(v)
            a, b = u - ix, v - iy
            a = a * a * (3 - 2 * a)
            b = b * b * (3 - 2 * b)
            row = lambda dy: grid[((iy + dy) % n) * n + ix % n] * (1 - a) + grid[((iy + dy) % n) * n + (ix + 1) % n] * a
            result += ((1 - b) * row(0) + b * row(1)) * gain
        return result

    return value


def cells(seed):
    rng = random.Random(seed)
    n = 8
    points = [(rng.random(), rng.random()) for _ in range(n * n)]

    def value(x, y):
        u, v = x * n / SIZE, y * n / SIZE
        ix, iy = math.floor(u), math.floor(v)
        distances = []
        for dz in range(-1, 2):
            for dx in range(-1, 2):
                px, py = points[((iy + dz) % n) * n + (ix + dx) % n]
                distances.append(math.hypot(ix + dx + px - u, iy + dz + py - v))
        distances.sort()
        return min(1.0, (distances[1] - distances[0]) * 3.0)

    return value


def byte(x):
    return round(max(0.0, min(1.0, x)) * 255)


def srgb(x):
    return x * 12.92 if x <= .0031308 else 1.055 * max(0.0, x) ** (1 / 2.4) - .055


def material(folder, name, seed, base, strength):
    noise = field(seed)
    grain = cells(seed + 83)

    def surface(x, y):
        v = noise(x, y)
        if name == "grass":
            blade = max(0.0, math.sin(x * 2 * math.pi * 17 / SIZE + v * 18.0)) ** 12
            blade *= max(0.0, math.sin(y * 2 * math.pi * 7 / SIZE + v * 9.0)) ** 2
            return .3 * v + .015 * blade, .86 + .28 * v + .025 * blade
        if name == "rock":
            plate = grain(x, y)
            return .4 * v + .28 * plate, .68 + .55 * v - .2 * (1 - plate)
        if name == "scree":
            stone = grain(x, y) ** .35
            return .5 * v + .25 * stone, .62 + .6 * v + .1 * stone
        ridge = math.sin(y * 2 * math.pi * 11 / SIZE + v * 2.0)
        return .25 * v + .04 * ridge, .90 + .16 * v + .015 * ridge

    # Check the periodic function itself, including its noninteger coordinates.
    for x, y in [(0.0, 19.25), (3.125, -2.0), (71.75, 120.5)]:
        a, b, c = surface(x, y), surface(x + SIZE, y), surface(x, y + SIZE)
        assert max(abs(p - q) for p, q in zip(a, b)) < 1e-12
        assert max(abs(p - q) for p, q in zip(a, c)) < 1e-12
    heights = [[surface(x, y)[0] for x in range(SIZE)] for y in range(SIZE)]
    colour, normal, height = [], [], []
    for y in range(SIZE):
        for x in range(SIZE):
            _, shade = surface(x, y)
            colour.extend(byte(srgb(c * shade)) for c in base)
            dx = (heights[y][(x + 1) % SIZE] - heights[y][(x - 1) % SIZE]) * strength * SIZE / 2
            dy = (heights[(y + 1) % SIZE][x] - heights[(y - 1) % SIZE][x]) * strength * SIZE / 2
            length = math.sqrt(dx * dx + dy * dy + 1)
            # Green points against picture +V, matching ground's normal-map convention.
            normal.extend([byte(.5 - dx / length * .5), byte(.5 + dy / length * .5), byte(.5 + .5 / length)])
            height.extend([byte(heights[y][x])] * 3)
    for suffix, data in [("", colour), ("-normal", normal), ("-height", height)]:
        png(folder / f"{name}{suffix}.png", data)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("rough_textures.py ASSET_FOLDER")
    folder = Path(sys.argv[1]) / "rough"
    folder.mkdir(parents=True, exist_ok=True)
    for row in [("grass", 501, (.16, .25, .055), .035), ("rock", 719, (.28, .29, .26), .14),
                ("scree", 983, (.34, .29, .23), .12), ("snow", 1193, (.80, .84, .86), .025)]:
        material(folder, *row)
    print("rough textures: 12 periodic 128 by 128 PNGs; colour, normal and height for grass, rock, scree and snow")


if __name__ == "__main__":
    main()
