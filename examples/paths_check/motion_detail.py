"""Small, reproducible ceiling and curved-surface controls for moving reconstruction.

These are functional pictures, never timings. Coordinates are for the existing 320x180
camera paths at frame 59. All RGB calculations use linear PFM values, before exposure.
"""
import argparse
import json
import math
from pathlib import Path
import statistics
import struct

import motion


def ball_pixels():
    # Projection of the first rough street ball; keep its central 60% away from silhouette mixing.
    return [(x, y) for y in range(180) for x in range(320)
            if (x + .5 - 96.04127) ** 2 + (y + .5 - 126.04637) ** 2 < (8.52567 * .6) ** 2]


def ball(folder, frame=59):
    w, h, a = motion.pfm(folder / f'{frame}.pfm')
    if (w, h) != (320, 180):
        raise ValueError('ball control needs 320x180')
    points = ball_pixels()
    rgb = [statistics.mean(a[((h - 1 - y) * w + x) * 3 + c] for x, y in points) for c in range(3)]
    result = {'pixels': len(points), 'rgb': rgb, 'red_over_green': rgb[0] / rgb[1], 'blue_over_green': rgb[2] / rgb[1]}
    path = folder / f'{frame}-statistics.bin'
    if path.exists():
        data = path.read_bytes()
        stats = struct.unpack('<' + str(len(data) // 4) + 'f', data)
        counts = [stats[(y * w + x) * 4 + 2] for x, y in points]
        result['history'] = {'mean': statistics.mean(counts), 'median': statistics.median(counts),
                             'min': min(counts), 'max': max(counts)}
    return result


def ceiling(path):
    w, h, data = motion.pfm(path)
    if (w, h) != (320, 180):
        raise ValueError('ceiling control needs 320x180')
    a = motion.light(data)
    residuals, parity = [], [[] for _ in range(4)]
    # Interior of the documented (104,8), 80x20 crop. A four-neighbour residual removes smooth gradients.
    for y in range(9, 27):
        for x in range(105, 183):
            i = (h - 1 - y) * w + x
            r = a[i] - (a[i - 1] + a[i + 1] + a[i - w] + a[i + w]) * .25
            residuals.append(r)
            parity[(y % 2) * 2 + x % 2].append(r)
    return {'high_frequency_rms': math.sqrt(statistics.mean(v * v for v in residuals)),
            'parity_mean_rms': math.sqrt(statistics.mean(statistics.mean(g) ** 2 for g in parity))}


def control(binary, kind, out):
    out.mkdir(parents=True, exist_ok=True)
    if kind == 'ceiling':
        motion.invoke(binary, 'motion', 'camera', 'cornell', 'filtered', out, 320, 180, 60)
        result = ceiling(out / '59.pfm')
        # The uncorrected 1,2,4,8 sequence gives 1.928; the fine finish gives 0.331 nits.
        result['pass'] = result['high_frequency_rms'] < .5
    elif kind == 'ball':
        motion.invoke(binary, 'motion', 'camera', 'street', 'stages', out, 320, 180, 60)
        result = ball(out)
        # Underlying surface is roughness .9. A replay approximation must not reset it almost every frame.
        result['pass'] = result['history']['median'] > 3 and result['blue_over_green'] < .64
    else:
        motion.invoke(binary, 'motion', 'camera', 'street', 'stages', out, 320, 180, 120, 59, 'proof', 'hold')
        result = ball(out, 119)
        # A static same-point replay must compare the same one- or two-path estimator.
        result['pass'] = result['history']['min'] >= 24
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary', type=Path, required=True)
    p.add_argument('--kind', choices=('ceiling', 'ball', 'frozen'), required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = control(args.binary, args.kind, args.out)
    (args.out / 'control.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    if not result['pass']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
