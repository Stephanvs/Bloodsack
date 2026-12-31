"""Compare `bounce-field` with `bounce-reference` in the same folder. No third-party modules."""
import json
import math
from pathlib import Path
import struct
import sys
import zlib

folder = Path(sys.argv[1])
reference = json.loads((folder / 'bounce_reference.json').read_text())
actual = json.loads((folder / 'bounce_field.json').read_text())
assert len(reference) == len(actual) == 192 * 108 * 3
errors, expected, rows = [], [], []
for y in range(108):
    row = bytearray([0])
    for x in range(192):
        wx, wy = (x + .5) * .125 - 12, 6.75 - (y + .5) * .125
        # The room's air, at least .3 m from the partition and 1.5 m from the point lamp.
        keep = abs(wx) <= 10.5 and abs(wy) <= 5.5 and math.hypot(wx + 5, wy - 1.5) >= 1.5
        keep = keep and not (abs(wx) < .65 and (wy < -.8 or wy > 1.7))
        i = (y * 192 + x) * 3
        error = [abs(actual[i+k] - reference[i+k]) for k in range(3)]
        if keep:
            errors.extend(error)
            expected.extend(reference[i:i+3])
        # Orange is .02 absolute RGB error; unjudged places are dark grey.
        v = min(255, round(max(error) / .02 * 255)) if keep else 0
        row.extend((v, round(v * .35), 0) if keep else (12, 12, 12))
    rows.append(row)
rms = math.sqrt(sum(x*x for x in errors) / len(errors))
brightness = math.sqrt(sum(x*x for x in expected) / len(expected))
print(f'{len(errors)//3} probes, RGB RMS {rms:.9f}, max {max(errors):.9f}, relative RMS {rms/brightness:.3%}')

def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', 192, 108, 8, 2, 0, 0, 0))
png += chunk(b'IDAT', zlib.compress(b''.join(rows))) + chunk(b'IEND', b'')
(folder / 'bounce_error.png').write_bytes(png)
