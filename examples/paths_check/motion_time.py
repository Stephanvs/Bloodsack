"""One bounded timing round. Run under the shared card runner after the coordinator's Go.

Each of six scenes takes turns raw/filtered (order reverses in alternate rounds), 16 warmup
frames followed by 24 moving frames. GPU timestamps include only submitted frame work.
No shader preparation, capture, CPU reference or readback runs in these measurements.
"""
import argparse
import ctypes
import json
from pathlib import Path
import statistics
import time

import motion

SCENES = ('cornell', 'doorway', 'street', 'panel', 'mover', 'columns')


def cpu():
    values = [ctypes.c_ulonglong() for _ in range(3)]
    if not ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(v) for v in values)):
        raise OSError('GetSystemTimes failed')
    return tuple(v.value for v in values)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--round', type=int, required=True)
    args = p.parse_args()
    before = cpu()
    time.sleep(5)
    after = cpu()
    idle, kernel, user = (b - a for a, b in zip(before, after))
    percent = 100 * (1 - idle / (kernel + user))
    result = {'source': motion.source(), 'round': args.round, 'cpu_percent_before': percent,
              'width': 1280, 'height': 720, 'warmup_frames': 16, 'measured_frames': 24, 'runs': [],
              'definition': 'GPU timestamps, each sample one moving frame, nested groups are not added twice'}
    if percent > 20:
        raise RuntimeError(f'not a quiet run: five-second CPU sample {percent:.2f}% exceeds20%')
    started = time.monotonic()
    for i, scene in enumerate(SCENES):
        order = ('raw', 'filtered') if (args.round + i) % 2 == 0 else ('filtered', 'raw')
        for mode in order:
            if time.monotonic() - started > 95:
                raise TimeoutError('split this card turn into smaller rounds')
            data = json.loads(motion.invoke(args.binary, 'motion-time', scene, mode, 1280, 720, 24, timeout=30))
            if len(data['frames']) != 24:
                raise ValueError('incomplete timing frames')
            keys = ('sample_ms', 'probes_ms', 'filter_ms', 'paths_ms', 'all_ms')
            data['medians'] = {key: statistics.median(f[key] for f in data['frames']) for key in keys}
            data['p95'] = {key: sorted(f[key] for f in data['frames'])[22] for key in keys}
            result['runs'].append(data)
            print(f'{scene} {mode}: paths={data["medians"]["paths_ms"]:.3f}ms filter={data["medians"]["filter_ms"]:.3f}ms', flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
