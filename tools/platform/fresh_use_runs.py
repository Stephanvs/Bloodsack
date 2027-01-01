"""One card turn of novel programs; compile/check modes do not open a GPU."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-fresh'
CASES = ['starter3', 'harbour', 'fx3d', 'fx2d', 'flat']


def nonce(case, round):
    return 500 + CASES.index(case) * 10 + round


def main():
    number = int(sys.argv[1])
    cases = CASES if number % 2 else list(reversed(CASES))
    for case in cases:
        folder = DEST / f'{case}-{nonce(case, number)}'
        if '--compile' in sys.argv:
            subprocess.run([sys.executable, 'tools/platform/fresh_shaders.py', case, str(nonce(case, number))], cwd=ROOT, check=True)
            continue
        build = json.loads((DEST / 'build.json').read_text(encoding='utf-8'))
        assert build['build'] == 'optimized'
        assert hashlib.sha256((DEST / 'probe.exe').read_bytes()).hexdigest() == build['executableSha256']
        if '--selftest' in sys.argv:
            subprocess.run([str(DEST / 'probe.exe'), 'selftest', str(folder)], cwd=ROOT, check=True, timeout=10)
            print(f'PASS exact-byte substitution selftest {case}', flush=True)
            continue
        frames = 360 if case in {'flat', 'fx2d'} else 720
        mode = 'exact' if '--pictures' in sys.argv else 'timed'
        body = 'base' if '--base' in sys.argv else str(folder)
        tag = f'{mode}-{number}-{case}' + ('-base' if '--base' in sys.argv else '')
        report = DEST / (tag + '.json')
        if mode == 'timed':
            # Never rerun an already-used nonce and label it fresh.
            used = folder / 'submitted-to-driver.txt'
            with used.open('x', encoding='utf-8') as file:
                file.write(tag + '\n')
        result = subprocess.run([str(DEST / 'probe.exe'), case, str(report), str(frames), body, mode], cwd=ROOT, text=True, capture_output=True, timeout=40)
        (DEST / (tag + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
        assert result.returncode == 0, (tag, result.returncode, result.stderr[-2000:])
        data = json.loads(report.read_text(encoding='utf-8'))
        assert not data['missing'], (tag, data['missing'])
        assert data['creations'] and all(row['okay'] for row in data['creations'])
        assert data['replaced'] or '--base' in sys.argv
        assert not any(row['name'] == 'unbalanced' for row in data['costs'])
        phases = {row['phase'] for row in data['pictures']}
        if case in {'starter3', 'harbour'}:
            assert 'Page.Play' in phases
        if case == 'fx3d':
            assert len(phases - {'effects opening'}) == 13
            assert any(row['frame'] > 20 for row in data['creations'])
        if case == 'fx2d':
            assert phases - {'effects opening'} == {'slash_hit', 'pickup', 'blast'}
        late = [row for row in data['pictures'] if row['ns'] > 1e9 / 60]
        print(json.dumps({'scenario': case, 'round': number, 'frames': len(data['pictures']), 'creations': len(data['creations']), 'replacedBodies': len(data['replaced']), 'worstCreationMs': max(row['ns'] for row in data['creations']) / 1e6, 'worstFrameMs': max(row['ns'] for row in data['pictures']) / 1e6, 'lateFrames': [row['frame'] for row in late], 'lastPhase': data['pictures'][-1]['phase']}), flush=True)


if __name__ == '__main__':
    main()
