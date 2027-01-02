"""Plant small faults, require a failing test, and restore every source in finally.

Run with the pinned Blood on PATH. Pass --gpu to rebuild a broken shader and
require the offscreen picture comparison to reject it too. Use card.py for that.
"""
import argparse
import os
import re
import re
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
P = argparse.ArgumentParser()
P.add_argument('--gpu', action='store_true')
args = P.parse_args()

def run(command, succeeds=True):
    result = subprocess.run(command, capture_output=True, text=True)
    if (result.returncode == 0) != succeeds:
        raise RuntimeError(f'{command}: unexpected exit {result.returncode}\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}')
    if not succeeds and len(command) > 1 and command[1] == 'test':
        assert re.search(r'failed=[1-9]', result.stdout) and 'refused=0' in result.stdout, result.stdout + result.stderr
    if not succeeds and len(command) > 1 and command[1] == 'test':
        assert re.search(r'failed=[1-9]', result.stdout) and 'refused=0' in result.stdout, result.stdout + result.stderr
    return result

def plant(path, before, after, check):
    file = ROOT / path
    original = file.read_bytes()
    text = original.decode()
    assert before in text, before
    try:
        file.write_text(text.replace(before, after))
        check()
        print('caught:', path, before[:70], flush=True)
    finally:
        file.write_bytes(original)

test = ['blood', 'test', 'engine/render/shapes_tests.blood']
plant('engine/render/shapes.blood', '.scale(w)', '.scale(std.num.clamp(w, 0.0, 1.0))', lambda: run(test + ['-k', 'signed'], False))
plant('engine/render/shapes.blood', 'std.f32.from_bits(x)', 'std.f32.from_bits(if x == before { now } else { x })', lambda: run(test + ['-k', 'nonzero bases'], False))
plant('engine/render/world.blood', 'radius += extra *', 'radius += 0.0 * extra *', lambda: run(test + ['-k', 'nonzero bases'], False))

if args.gpu:
    regenerate = ['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/render']
    build = ['blood', 'build', 'shapes_check.main', '-o', '.scratch/shapes-check.exe']
    def broken_picture():
        run(regenerate)
        run(build)
        run([str(ROOT / '.scratch/shapes-check.exe'), 'd3d12'], False)
    try:
        plant('engine/render/shaders/shapes.slangh', 'p += d.xyz * now;', 'p += d.xyz * 0;', broken_picture)
    finally:
        run(regenerate)
        run(build)

run(test)
print('PASS mutations caught and source restored', flush=True)
