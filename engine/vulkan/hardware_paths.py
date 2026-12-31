"""Build the native Vulkan overlay, then compare fixed path-tracer work under card.py.

python engine/vulkan/hardware_paths.py prepare .scratch/native-rays
python PATH/TO/card.py 3 -- python engine/vulkan/hardware_paths.py compare .scratch/native-rays --out .scratch/ray-results

One comparison checks linear HDR pictures, then measures six alternating software/hardware pairs
at 1920x1080. A sample is one whole fixed path per pixel after four warm-up frames. Exit 3 means
the measured ray work gained less than 2x; stop expansion there. No performance is inferred from
program startup. The comparison finishes within 110 seconds, or asks for a smaller separate run.
"""
import argparse
from array import array
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

import everywhere


def binary(folder):
    return folder / 'build' / ('hardware-paths.exe' if os.name == 'nt' else 'hardware-paths')


def prepare(folder, trace=False):
    if folder.exists():
        raise ValueError('prepare needs a new folder; existing build copies are left alone')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=everywhere.ROOT, text=True).strip()
    dirty = subprocess.check_output(['git', 'status', '--porcelain'], cwd=everywhere.ROOT, text=True).strip()
    trace_folder = folder / 'ray-traces'
    layers = f'vulkan.Libraries, vulkan.Traced("{trace_folder.as_posix()}"), vulkan.Beside' if trace else 'vulkan.Backend'
    everywhere.copy(str(folder), layers)
    if trace:
        trace_folder.mkdir()
    binary(folder).parent.mkdir(exist_ok=True)
    subprocess.run(['blood', 'build', 'paths_check.main', '-o', str(binary(folder))], cwd=folder, check=True)
    (folder / 'hardware-source.json').write_text(json.dumps({'commit': commit, 'dirty': bool(dirty),
        'overlay': 'native Vulkan provider and dependency injection', 'trace': trace}, indent=2) + '\n')
    print(f'PASS prepared {commit}, dirty={bool(dirty)}', flush=True)


def pfm(path):
    with path.open('rb') as stream:
        if stream.readline().strip() != b'PF':
            raise ValueError('expected an RGB PFM')
        width, height = map(int, stream.readline().split())
        scale = float(stream.readline())
        pixels = array('f')
        pixels.frombytes(stream.read())
    if width <= 0 or height <= 0 or len(pixels) != width * height * 3 or scale == 0:
        raise ValueError('damaged PFM size')
    if (scale < 0) != (sys.byteorder == 'little'):
        pixels.byteswap()
    if any(not math.isfinite(x) or x < 0 for x in pixels):
        raise ValueError('non-finite or negative radiance')
    return width, height, pixels


def quality(software, hardware):
    a, b = pfm(software), pfm(hardware)
    if a[:2] != b[:2]:
        raise ValueError('different HDR picture sizes')
    energy = sum(a[2])
    if energy <= 0:
        raise ValueError('empty HDR picture')
    l1 = sum(abs(x - y) for x, y in zip(a[2], b[2])) / energy
    light = lambda pixels: sum(sum(pixels[i + c] * weight for c, weight in enumerate((0.2126, 0.7152, 0.0722))) for i in range(0, len(pixels), 3))
    mean_change = abs(light(b[2]) / light(a[2]) - 1)
    # Existing paths_check checks allow 0.004 for transformed light and 0.005 for light linearity.
    # Use those bounds here on the same fixed samples; do not widen them for the hardware path.
    if mean_change > 0.004 or l1 > 0.005:
        raise ValueError(f'HDR differs: mean light {mean_change:.6f}, relative RGB L1 {l1:.6f}')
    return {'relative_mean_light_change': mean_change, 'relative_rgb_l1': l1}


def invoke(folder, mode, scene, width, height, frames, deadline, prefix=None):
    remaining = deadline - time.monotonic()
    if remaining <= 1:
        raise TimeoutError('split this card turn into a smaller run')
    args = [str(binary(folder)), 'card', mode, scene, str(width), str(height), str(frames)]
    if prefix is not None:
        args.append(str(prefix))
    env = dict(os.environ, BLOODSACK_GPU='vulkan', SDL_AUDIO_DRIVER='dummy')
    run = subprocess.run(args, cwd=folder, env=env, capture_output=True, text=True,
                         encoding='utf-8', timeout=min(remaining, 60))
    if run.returncode:
        raise ValueError(run.stdout + run.stderr)
    data = json.loads(run.stdout)
    if data['driver'] != 'native vulkan' or data['mode'] != mode or data['acceleration_scene'] != (mode == 'card'):
        raise ValueError('the requested backend or ray mode was not used')
    return data


def compare(folder, out, scene, pairs):
    source = json.loads((folder / 'hardware-source.json').read_text())
    if source['dirty']:
        raise ValueError('commit the source before preparing a measured build')
    if source.get('trace'):
        raise ValueError('traced allocation runs cannot be used for timing')
    out.mkdir(parents=True, exist_ok=True)
    result = {'source': source, 'scene': scene, 'width': 1920, 'height': 1080,
              'pairs': pairs, 'order': [], 'runs': [], 'status': 'incomplete'}
    destination = out / 'results.json'
    deadline = time.monotonic() + 105
    try:
        for mode in ('trees', 'card'):
            data = invoke(folder, mode, scene, 320, 180, 64, deadline, out / mode)
            (out / f'{mode}.json').write_text(json.dumps(data, indent=2) + '\n')
        result['quality'] = quality(out / 'trees.pfm', out / 'card.pfm')
        print('PASS fixed-sample HDR comparison', flush=True)
        for pair in range(pairs):
            order = ('trees', 'card') if pair % 2 == 0 else ('card', 'trees')
            for mode in order:
                data = invoke(folder, mode, scene, 1920, 1080, 1, deadline)
                result['order'].append(mode)
                result['runs'].append(data)
                destination.write_text(json.dumps(result, indent=2) + '\n')
        devices = {run['device'] for run in result['runs']}
        if len(devices) != 1:
            raise ValueError('both modes must use the same GPU')
        medians = {}
        for mode in ('trees', 'card'):
            frames = [run['frames'][0] for run in result['runs'] if run['mode'] == mode]
            medians[mode] = {key: statistics.median(frame[key] for frame in frames) for key in ('paths_ms', 'scene_ms', 'frame_ms')}
            medians[mode]['ray_work_ms'] = statistics.median(frame['paths_ms'] + frame['scene_ms'] for frame in frames)
        result['medians'] = medians
        result['speedup'] = medians['trees']['ray_work_ms'] / medians['card']['ray_work_ms']
        result['status'] = 'passed' if result['speedup'] >= 2 else 'stop: below 2x'
        print(json.dumps({'device': next(iter(devices)), 'medians': medians, 'speedup': result['speedup'], 'status': result['status']}), flush=True)
        return 0 if result['speedup'] >= 2 else 3
    finally:
        destination.write_text(json.dumps(result, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    build = commands.add_parser('prepare')
    build.add_argument('folder', type=Path)
    build.add_argument('--trace', action='store_true', help='record allocation accounting; never use this build for timing')
    run = commands.add_parser('compare')
    run.add_argument('folder', type=Path)
    run.add_argument('--out', type=Path, required=True)
    run.add_argument('--scene', default='street')
    run.add_argument('--pairs', type=int, default=6)
    args = parser.parse_args()
    if args.command == 'prepare':
        prepare(args.folder.resolve(), args.trace)
        return 0
    if args.pairs <= 0:
        parser.error('--pairs must be positive')
    return compare(args.folder.resolve(), args.out.resolve(), args.scene, args.pairs)


if __name__ == '__main__':
    raise SystemExit(main())
