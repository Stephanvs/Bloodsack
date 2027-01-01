"""Run the existing first-light and gallery picture checks on SDL and native Vulkan.

The engine stays unchanged. A private copy adds the same backend provider as
engine/vulkan/everywhere.py. Small test wrappers save read-backs before calling
the existing fixture comparison functions, so failed pictures remain available.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from games import png

ROOT = Path(__file__).resolve().parents[2]
FILTER = 'CI backend picture'

FIRST = r'''namespace first_light

test "CI backend picture compares first-light on the same driver with the existing limits" {
    provide { platform.Native, vulkan.Backend, std.sys.Host } {
        let folder = std.sys.Env.var("BLOODSACK_PICTURES") ?? ""
        let got = drawn(.Vulkan, false, 40.0 / 60.0)?
        std.sys.Fs.make_dir_all(folder)?
        std.sys.Fs.write("$folder/first-light.png", image.png_encode(got)?)?
        // The golden was made on Windows hardware. Lavapipe is compared with
        // SDL on this same driver, using the unchanged NEAR and MISSES limits.
        let other = std.sys.Env.var("BLOODSACK_FIRST_REFERENCE") ?? ""
        if other != "" {
            let want = image.decode(std.sys.Fs.read(other)?, image.Caps.default())?
            assert matches(want, got)?
        }
        if std.os.windows() {
            let want = image.decode(std.sys.Fs.read(GOLDEN)?, image.Caps.default())?
            assert matches(want, got)?
        }
    }
}
'''

GALLERY = r'''namespace gallery

test "CI backend pictures use the existing gallery references and limits" {
    provide { platform.Plain, vulkan.Backend, gpu.Checked, std.sys.Host } {
        let folder = std.sys.Env.var("BLOODSACK_PICTURES") ?? ""
        let got = shoot(every(), backend: .Vulkan)?
        std.sys.Fs.make_dir_all(folder)?
        for i in 0..NAMES.len() { std.sys.Fs.write("$folder/gallery-${NAMES[i]}.png", image.png_encode(got[i])?)? }
        assert all_match(got)? == ""
    }
}
'''

START = r'''namespace ci_native_start

pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Plain, vulkan.Backend } {
        try {
            if std.os.args().contains("no-gpu") {
                std.sys.Stdio.write_out("STARTED without opening graphics\n")?
                return 0
            }
            let p = platform.start(video: false)?
            defer platform.stop(move p)
            match move try platform.open_gpu(p, backend: .NativeVulkan, or_sdl: false) {
                .Ok(g) => { g.close(); return 1 }
                .Err(e) => {
                    if e.why != "this computer has no Vulkan driver" { return 1 }
                    std.sys.Stdio.write_out("FRIENDLY missing Vulkan loader\n")?
                    0
                }
            }
        } catch { _ => 1 }
    }
}
'''


def prepare(folder):
    """Use tracked sources and the existing fetched native libraries only."""
    if folder.exists():
        raise ValueError('prepare needs a new source folder')
    names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    for name in names:
        if not name or name.startswith(('website/', 'art/')):
            continue
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    for name in ['engine/platform/vendor/sdl3', 'engine/vulkan/vendor']:
        shutil.copytree(ROOT / name, folder / name, dirs_exist_ok=True)
    spec = importlib.util.spec_from_file_location('everywhere', ROOT / 'engine/vulkan/everywhere.py')
    sys.path.insert(0, str(ROOT / 'engine/vulkan'))
    everywhere = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(everywhere)
    for package, test in [('first_light', FIRST), ('gallery', GALLERY)]:
        base = folder / 'examples' / package
        about = base / 'package.blood'
        text = about.read_text(encoding='utf-8')
        dep = re.search(r'        Dep \{ name: "platform"[^\n]*\n', text)
        if not dep:
            raise ValueError(package + ' has no platform dependency')
        about.write_text(everywhere.with_backend(text, dep.group(0)), encoding='utf-8')
        for source in base.glob('*.blood'):
            if source != about:
                source.write_text(everywhere.named(source.read_text(encoding='utf-8'), 'vulkan.Backend'), encoding='utf-8')
        (base / 'native_ci_tests.blood').write_text(test, encoding='utf-8')
    # This older helper predates expect_backend. Strengthen its identity check in
    # the test copy so a missing native backend cannot quietly pass through SDL.
    first = folder / 'examples/first_light/first_light_tests.blood'
    text = first.read_text(encoding='utf-8')
    old = 'let g = platform.open_gpu(p, backend: backend, debug: debug)?\n    defer g.close()'
    if text.count(old) != 1:
        raise ValueError('first-light helper changed; update the strict-backend hook')
    first.write_text(text.replace(old, 'let g = platform.open_gpu(p, backend: backend, debug: debug, or_sdl: false)?\n    defer g.close()\n    p.expect_backend(g, backend)?'), encoding='utf-8')
    startup = folder / 'examples/ci_native_start'
    startup.mkdir()
    (startup / 'startup.blood').write_text(START, encoding='utf-8')
    (startup / 'package.blood').write_text('''Package {
    name: "ci_native_start"
    version: "0.1.0"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "vulkan", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }]
}
''', encoding='utf-8')


def difference(a, b):
    """Record RGB differences; first-light's existing limit is 6 and 1/1000."""
    if a[:2] != b[:2]:
        raise ValueError('different picture sizes')
    deltas = [abs(x - y) for x, y in zip(a[2], b[2])]
    pixels = a[0] * a[1]
    over = sum(max(deltas[i:i + 3]) > 6 for i in range(0, len(deltas), 3))
    return {'pixels': pixels, 'changed_channels': sum(d != 0 for d in deltas),
            'max_rgb_delta': max(deltas), 'mean_rgb_error': sum(deltas) / len(deltas),
            'pixels_over_6': over, 'within_first_light_limits': over * 1000 <= pixels}


def record_differences(folder, out):
    report = {}
    sdl, native = out / 'sdl/first-light.png', out / 'native/first-light.png'
    golden = folder / 'examples/first_light/golden/frame_40.png'
    if sdl.exists() and native.exists():
        report['native_vs_sdl'] = difference(png(native), png(sdl))
    for backend in ['sdl', 'native']:
        picture = out / backend / 'first-light.png'
        if picture.exists():
            report[backend + '_vs_hardware_golden'] = difference(png(picture), png(golden))
    (out / 'differences.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


def run(folder, out, packages=('first_light', 'gallery')):
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for backend in ['sdl', 'native']:
        pictures = out / backend
        pictures.mkdir(exist_ok=True)
        env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', BLOODSACK_PICTURES=str(pictures), BLOOD_JOBS='1')
        env.pop('BLOODSACK_GPU', None)
        env.pop('BLOODSACK_FIRST_REFERENCE', None)
        if backend == 'native':
            env['BLOODSACK_GPU'] = 'vulkan'
            env['BLOODSACK_FIRST_REFERENCE'] = str(out / 'sdl/first-light.png')
        for package in packages:
            command = ['blood', 'test', 'examples/' + package, '-k', FILTER, '--fail-fast']
            result = subprocess.run(command, cwd=folder, env=env, text=True, capture_output=True, timeout=180)
            text = result.stdout + result.stderr
            (out / f'{backend}-{package}.log').write_text(text, encoding='utf-8')
            lines = [line for line in text.splitlines() if 'executed=' in line]
            executed = any(int(m.group(1)) > 0 for line in lines if (m := re.search(r'executed=(\d+)', line)))
            passed = result.returncode == 0 and executed and bool(list(pictures.glob('first-light.png' if package == 'first_light' else 'gallery-*.png')))
            results.append({'backend': backend, 'package': package, 'passed': passed, 'summary': lines})
            (out / 'results.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
            print(f'{"PASS" if passed else "FAIL"} {backend} {package}: {lines[-1] if lines else "no tests ran"}', flush=True)
            if not passed:
                print(text[-6000:], flush=True)
    record_differences(folder, out)
    if not all(x['passed'] for x in results):
        raise ValueError('a backend picture failed; see saved pictures and logs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    prepare(args.folder.resolve())
    if not args.prepare_only:
        if args.out is None:
            parser.error('--out is required unless --prepare-only')
        run(args.folder.resolve(), args.out.resolve())
