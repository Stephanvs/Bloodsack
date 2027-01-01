"""A tiny asymmetric atlas for animation, mirrors and a standing shadow caster."""
import pathlib
import struct
import zlib

raw = bytearray()
for y in range(16):
    raw.append(0)
    for x in range(16):
        cell, u, v = (y // 8) * 2 + x // 8, x % 8, y % 8
        arrow = (1 <= u <= 4 and 3 <= v <= 4) or (4 <= u <= 6 and abs(v - 3.5) <= 6 - u)
        solid = (1 <= u <= 5 and 1 <= v <= 6) if cell == 3 else arrow
        color = [(245, 90, 45), (45, 145, 245), (55, 225, 85), (245, 215, 65)][cell]
        raw.extend((*color, 255 if solid else 0))

def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 16, 16, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
pathlib.Path(__file__).with_name('tiles.png').write_bytes(png)
