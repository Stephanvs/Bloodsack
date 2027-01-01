"""Offscreen reflection comparison. Picture runs are functional checks, never timings.

Build lens_check.sheen.main. Preserve a binary from each revision. Frozen references
average the same raw screen-search estimator; they cannot reveal its shared bias.
Each command captures one scene or a small slice of its frozen references.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'examples' / 'paths_check'))
from motion import error, invoke, light, pfm, strip

MOMENTS = (11, 30, 31, 32, 33, 34, 35, 59)


def capture(a):
    folder = a.out / a.label / a.scene
    if a.part == 'truth':
        for moment in a.moments[a.start:a.start + a.count]:
            print(invoke(a.binary, a.scene, 'truth', folder / 'truth', a.samples, moment,
                         a.width, a.height, 'lens_rays'), flush=True)
    else:
        source = 'lens_rays' if a.part == 'raw' else ('beauty' if a.part in ('beauty', 'off') else 'lens_mirror')
        mode = a.part if a.part in ('gone', 'off', 'jitter') else 'moving'
        print(invoke(a.binary, a.scene, mode, folder / a.part, 72, 35, a.width, a.height, source), flush=True)
    folder.mkdir(parents=True, exist_ok=True)
    metadata = {'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                'binary_sha256': hashlib.sha256(a.binary.read_bytes()).hexdigest(),
                'scene': a.scene, 'width': a.width, 'height': a.height, 'samples': a.samples,
                'moments': a.moments, 'reference': 'same raw SSR; shared search and feedback bias invisible'}
    (folder / f'{a.part}-{a.start}.json').write_text(json.dumps(metadata, indent=2) + '\n')


def analyse(a):
    result = {'scene': a.scene, 'moments': a.moments, 'frames': [], 'reference': a.truth_label or a.before}
    previous = {}
    for moment in a.moments:
        truth = pfm(a.out / (a.truth_label or a.before) / a.scene / 'truth' / f'{moment}.pfm')
        row = {'moment': moment}
        pictures = []
        for label in (a.before, a.after):
            picture = pfm(a.out / label / a.scene / 'filtered' / f'{moment}.pfm')
            row[label] = error(picture, truth)
            residual = [x - y for x, y in zip(light(picture[2]), light(truth[2]))]
            if label in previous and moment == previous[label][0] + 1:
                old = previous[label][1]
                row[label]['consecutive_error_change_rms'] = math.sqrt(sum((x - y) ** 2 for x, y in zip(residual, old)) / len(old))
            previous[label] = (moment, residual)
            pictures.append(picture)
        result['frames'].append(row)
        strip(pictures + [truth], a.out / a.after / a.scene / f'{moment}-before-after-truth.png', a.exposure)
    result['means'] = {label: {key: statistics.mean(f[label][key] for f in result['frames'] if key in f[label])
                             for key in ('relative_rgb_l1', 'relative_mean_light', 'rmse', 'consecutive_error_change_rms')}
                       for label in (a.before, a.after)}
    target = a.out / a.after / a.scene / 'comparison.json'
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result['means'], indent=2))


def main():
    p = argparse.ArgumentParser(__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    for command in ('capture', 'analyse'):
        x = sub.add_parser(command)
        x.add_argument('--out', type=Path, default=ROOT / '.scratch' / 'mirrors')
        x.add_argument('--scene', default='door')
        x.add_argument('--moments', type=int, nargs='+', default=MOMENTS)
        if command == 'capture':
            x.add_argument('--binary', type=Path, required=True)
            x.add_argument('--label', default='after')
            x.add_argument('--part', choices=('filtered', 'raw', 'truth', 'gone', 'beauty', 'off', 'jitter'), default='filtered')
            x.add_argument('--start', type=int, default=0)
            x.add_argument('--count', type=int, default=1)
            x.add_argument('--samples', type=int, default=1024)
            x.add_argument('--width', type=int, default=320)
            x.add_argument('--height', type=int, default=180)
        else:
            x.add_argument('--before', default='before')
            x.add_argument('--after', default='local')
            x.add_argument('--truth-label')
            x.add_argument('--exposure', type=float, default=1)
    a = p.parse_args()
    (capture if a.command == 'capture' else analyse)(a)


if __name__ == '__main__':
    main()
