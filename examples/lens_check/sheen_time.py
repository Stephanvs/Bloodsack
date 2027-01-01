"""One short card.py turn of matched reflection timings. No other timing path is supported.

Run three turns with --round 0, 1, 2. Each process warms 48 frames and records 24
single-frame native Vulkan GPU timestamps. Order reverses between rounds. Results
are rough pass costs; report medians and ranges rather than precise speedups.
"""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'examples' / 'paths_check'))
from motion import invoke


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--before', type=Path, required=True)
    p.add_argument('--after', type=Path, required=True)
    p.add_argument('--round', type=int, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--before-quality', choices=('high', 'low'), default='high')
    p.add_argument('--after-quality', choices=('high', 'low'), default='high')
    p.add_argument('--before-source', choices=('screen', 'scene'), default='screen')
    p.add_argument('--after-source', choices=('screen', 'scene'), default='screen')
    p.add_argument('--lighting', choices=('basic', 'high', 'medium'), default='basic')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    order = [('before', a.before), ('after', a.after)]
    if a.round % 2:
        order.reverse()
    results = []
    for scene in ('door', 'floor'):
        for width, height in ((1280, 720), (2560, 1440)):
            for label, binary in order:
                quality = a.before_quality if label == 'before' else a.after_quality
                source = a.before_source if label == 'before' else a.after_source
                result = json.loads(invoke(binary, scene, 'time', a.out, 24, 35, width, height, 'beauty', quality, source, a.lighting))
                if source == 'scene' and result.get('rays_waiting', 1):
                    raise RuntimeError('timing still has incomplete ray models')
                result.update(label=label, round=a.round, binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
                result['median'] = {key: statistics.median(f[key] for f in result['frames']) for key in ('search', 'filter', 'resolve', 'all')}
                results.append(result)
                print(f'{label} {scene} {width}x{height}: ' + json.dumps(result['median']), flush=True)
    (a.out / f'round-{a.round}.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
