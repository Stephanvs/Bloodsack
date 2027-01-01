"""Reproduce the opt-in moving path-filter experiment without a window.

Build paths_check.main first. Captures are functional checks, never timings. Frozen truths
use the unchanged Still estimator with least=most=4096. Shared-integrator bias is invisible.
Run one case per command; each keeps 12 fixed moments of a 72-frame path.
"""
import argparse
from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import struct
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
MOMENTS = tuple(range(5, 72, 6))
CASES = {
    'camera': ('camera', 'cornell'),
    'light': ('light', 'cornell'),
    'object': ('object', 'cornell'),
    'texture': ('camera', 'mover'),
    'street': ('camera', 'street'),
    'off': ('off', 'cornell'),
    'flicker': ('flicker', 'cornell'),
}


def invoke(binary, *args, timeout=90):
    env = dict(os.environ, BLOODSACK_GPU='vulkan', SDL_AUDIO_DRIVER='dummy')
    run = subprocess.run([str(binary.resolve()), *map(str, args)], cwd=ROOT, env=env,
                         text=True, encoding='utf-8', capture_output=True, timeout=timeout)
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr)
    return run.stdout.strip()


def pfm(path):
    with path.open('rb') as f:
        if f.readline().strip() != b'PF':
            raise ValueError(f'not an RGB PFM: {path.name}')
        w, h = map(int, f.readline().split())
        scale = float(f.readline())
        values = array('f')
        values.frombytes(f.read())
    if len(values) != w * h * 3 or not scale:
        raise ValueError('damaged PFM')
    if (scale < 0) != (sys.byteorder == 'little'):
        values.byteswap()
    if any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError('negative or non-finite radiance')
    return w, h, values


def write_pfm(path, picture):
    w, h, data = picture
    path.write_bytes(f'PF\n{w} {h}\n{-1 if sys.byteorder == "little" else 1}\n'.encode() + data.tobytes())


def light(a):
    return [a[i] * .2126 + a[i + 1] * .7152 + a[i + 2] * .0722 for i in range(0, len(a), 3)]


def error(p, t):
    if p[:2] != t[:2]:
        raise ValueError('different dimensions')
    a, b = p[2], t[2]
    la, lb = light(a), light(b)
    energy = sum(b)
    absolute = sum(abs(x - y) for x, y in zip(a, b))
    return {'relative_rgb_l1': absolute / max(energy, 1e-20), 'absolute_rgb_l1': absolute,
            'relative_mean_light': sum(la) / max(sum(lb), 1e-20) if sum(lb) else (1 if sum(la) == 0 else None),
            'truth_light': sum(lb), 'candidate_light': sum(la), 'truth_rgb': energy,
            'rmse': math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) / len(a))}


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))


def strip(pictures, path, exposure):
    w, h = pictures[0][:2]
    if any(p[:2] != (w, h) for p in pictures):
        raise ValueError('different strip dimensions')
    def channel(x):
        x = max(0, min(1, x * exposure))
        return int(max(0, min(255, (12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055) * 255 + .5)))
    rows = bytearray()
    # PFM is bottom-up; PNG is top-down. No tone mapper, matching reference.Picture.to_png.
    for y in range(h - 1, -1, -1):
        rows.append(0)
        for _, _, a in pictures:
            rows.extend(channel(x) for x in a[y * w * 3:(y + 1) * w * 3])
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w * len(pictures), h, 8, 2, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(bytes(rows))) + chunk(b'IEND', b''))


def source():
    names = ['engine/paths/tracer.blood', 'engine/paths/moving.blood', 'engine/paths/shaders.blood',
             'examples/paths_check/motion.blood', 'examples/paths_check/motion.py']
    return {'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'files': {n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in names}}


def capture(args):
    path, scene = CASES[args.case]
    folder = args.out / args.case
    folder.mkdir(parents=True, exist_ok=True)
    if args.part == 'moving':
        for mode in ('raw', 'filtered'):
            print(invoke(args.binary, 'motion', path, scene, mode, folder / mode, args.width, args.height, 72), flush=True)
    else:
        for moment in MOMENTS[args.start:args.start + args.count]:
            text = invoke(args.binary, 'motion', path, scene, 'truth', folder / 'truth', args.width, args.height, 4096, moment)
            if not re.search(r'\bsamples=4096\b', text):
                raise ValueError('truth did not trace all 4096 paths: ' + text)
            print(text, flush=True)
    (folder / f'{args.part}-{args.start}.json').write_text(json.dumps({'source': source(), 'case': args.case,
        'width': args.width, 'height': args.height, 'truth_spp': 4096, 'moments': MOMENTS,
        'seed': 'existing Still sequence; moving independent sample index 0..71',
        'truth_limit': 'same integrator as candidate; shared bias invisible'}, indent=2) + '\n')


def analyse(args):
    path, scene = CASES[args.case]
    folder = args.out / args.case
    result = {'case': args.case, 'scene': scene, 'path': path, 'source': source(), 'moments': list(MOMENTS), 'frames': []}
    previous = {}
    for moment in MOMENTS:
        truth = pfm(folder / 'truth' / f'{moment}.pfm')
        pictures = []
        frame = {'moment': moment}
        for mode in ('raw', 'filtered'):
            image = pfm(folder / mode / f'{moment}.pfm')
            frame[mode] = error(image, truth)
            if args.reference:
                score = json.loads(invoke(args.reference, 'compare', folder / 'truth' / f'{moment}.pfm',
                                          folder / mode / f'{moment}.pfm', '--json'))
                frame[mode]['flip'] = score['flip']
            # Temporal error difference in screen space, six frames apart. Truth removes the intended change.
            # This includes edge motion and is not motion-compensated or a claim about consecutive-frame flicker.
            diff = [x - y for x, y in zip(light(image[2]), light(truth[2]))]
            if mode in previous:
                old = previous[mode]
                frame[mode]['error_change_rms'] = math.sqrt(sum((x - y) ** 2 for x, y in zip(diff, old)) / len(diff))
            previous[mode] = diff
            pictures.append(image)
        if moment in (11, 35, 59, 71):
            strip(pictures + [truth], folder / f'{moment}-raw-filter-truth.png', args.exposure)
        result['frames'].append(frame)
    result['means'] = {mode: {key: statistics.mean(f[mode][key] for f in result['frames'] if key in f[mode])
                            for key in ('relative_rgb_l1', 'rmse', 'error_change_rms', 'flip')
                            if any(key in f[mode] for f in result['frames'])}
                       for mode in ('raw', 'filtered')}
    # Do not average 0/0 ratios when a moving lamp is outside a sealed room. Weight relative errors by reference energy.
    for mode in ('raw', 'filtered'):
        frames = [f[mode] for f in result['frames']]
        result['means'][mode]['relative_mean_light'] = sum(f['candidate_light'] for f in frames) / max(sum(f['truth_light'] for f in frames), 1e-20)
        result['means'][mode]['relative_rgb_l1'] = sum(f['absolute_rgb_l1'] for f in frames) / max(sum(f['truth_rgb'] for f in frames), 1e-20)
    result['hashes'] = {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(folder.rglob('*')) if p.suffix in ('.pfm', '.png')}
    (folder / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result['means']), flush=True)


def cpu_score(args):
    folder = args.out
    a = pfm(folder / 'a/cornell.pfm')
    b = pfm(folder / 'b/cornell.pfm')
    candidate = pfm(folder / 'still/0.pfm')
    w, h = a[:2]
    average = array('f', ((x + y) * .5 for x, y in zip(a[2], b[2])))
    usual = sum(light(average)) / (w * h)
    # Exactly Truth.without_lamps in bench.blood: visible lamps missing from raster geometry, and their 1-pixel rim.
    lamps = [a[2][i * 3 + 1] > usual * 4 and abs(a[2][i * 3 + 1] - b[2][i * 3 + 1]) < a[2][i * 3 + 1] * .001 for i in range(w * h)]
    excluded = 0
    for y in range(h):
        for x in range(w):
            if any(lamps[yy * w + xx] for yy in range(max(y - 1, 0), min(y + 2, h)) for xx in range(max(x - 1, 0), min(x + 2, w))):
                excluded += 1
                for c in range(3):
                    candidate[2][(y * w + x) * 3 + c] = average[(y * w + x) * 3 + c]
    write_pfm(folder / 'mean.pfm', (w, h, average))
    write_pfm(folder / 'still-masked.pfm', candidate)
    result = {'width': w, 'height': h, 'cpu_spp': 1024, 'seeds': [1, 2], 'threads': 4, 'still_spp': 4096,
              'excluded_lamp_pixels': excluded, 'total_pixels': w * h, 'linear': error(candidate, (w, h, average)),
              'noise': json.loads(invoke(args.reference, 'compare', folder / 'a/cornell.pfm', folder / 'b/cornell.pfm', '--json')),
              'score': json.loads(invoke(args.reference, 'compare', folder / 'mean.pfm', folder / 'still-masked.pfm', '--json'))}
    result['hashes'] = {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob('*.pfm'))}
    (folder / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'hashes'}), flush=True)


def events(args):
    folder = args.out
    lit = pfm(folder / 'off/truth/35.pfm')
    dark = pfm(folder / 'off/truth/41.pfm')
    scale = sum(light(lit[2]))
    result = {'off_definition': 'L1 luminance error <=5% of the former lit picture; event frame counts as zero delay',
              'flicker_definition': 'mean luminance within5% of target level; null means none of six frames', 'modes': {}}
    for mode in ('raw', 'filtered'):
        frames = []
        for frame in range(36, 54):
            image = pfm(folder / f'off/{mode}/{frame}.pfm')
            e = sum(abs(x - y) for x, y in zip(light(image[2]), light(dark[2]))) / scale
            frames.append({'frame': frame, 'error_over_on_light': e})
        flicker = []
        for event in (24, 30, 36, 42, 48):
            target = .05 if event % 12 == 0 else 1
            values = [{'frame': frame, 'ratio': sum(light(pfm(folder / f'flicker/{mode}/{frame}.pfm')[2])) / scale} for frame in range(event, event + 6)]
            settled = next((v['frame'] - event for v in values if abs(v['ratio'] - target) <= .05 * target), None)
            flicker.append({'event': event, 'target': target, 'first_within_5_percent_of_target': settled, 'frames': values})
        result['modes'][mode] = {'first_off_within_5_percent': next((v['frame'] - 36 for v in frames if v['error_over_on_light'] <= .05), None), 'off': frames, 'flicker': flicker}
    (folder / 'events.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    cpu = sub.add_parser('cpu-score')
    cpu.add_argument('--out', type=Path, required=True)
    cpu.add_argument('--reference', type=Path, required=True)
    event = sub.add_parser('events')
    event.add_argument('--out', type=Path, required=True)
    for action in ('capture', 'analyse'):
        c = sub.add_parser(action)
        c.add_argument('case', choices=CASES)
        c.add_argument('--out', type=Path, required=True)
        if action == 'capture':
            c.add_argument('--binary', type=Path, required=True)
            c.add_argument('--part', choices=('moving', 'truth'), default='moving')
            c.add_argument('--width', type=int, default=320)
            c.add_argument('--height', type=int, default=180)
            c.add_argument('--start', type=int, default=0)
            c.add_argument('--count', type=int, default=4)
        else:
            c.add_argument('--exposure', type=float, default=.01)
            c.add_argument('--reference', type=Path)
    args = p.parse_args()
    if args.command == 'cpu-score':
        cpu_score(args)
    elif args.command == 'events':
        events(args)
    elif args.command == 'capture':
        capture(args)
    else:
        analyse(args)


if __name__ == '__main__':
    main()
