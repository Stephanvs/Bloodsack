"""Write the three existing procedural Swarm sprites from first_light.swarm as portable PNG assets."""
import math
import pathlib
import struct
import zlib

def png(name, size, color, distance):
    raw = bytearray()
    byte = lambda x: int(max(0, min(1, x)) * 255 + .5)
    for y in range(size):
        raw.append(0)
        for x in range(size):
            d = distance(x + .5 - size / 2, y + .5 - size / 2)
            rim = max(0, min(1, d + 2.5)) * .45
            raw.extend([*(byte(v + (1 - v) * rim) for v in color), byte(.5 - d)])
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    data = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    target = pathlib.Path(__file__).parent / 'art' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)

png('player.png', 44, (.45,.85,1), lambda x,y: max((x + abs(y) * 1.9 - 16) * .47, -13 - x + (6 - abs(y) * .6)))
png('enemy.png', 40, (1,.42,.36), lambda x,y: max(math.hypot(x,y) - 14, -(math.hypot(x - 5,abs(y) - 5) - 2.6)))
png('shot.png', 20, (1,.9,.55), lambda x,y: math.hypot(max(abs(x) - 4,0),y) - 2.6)
