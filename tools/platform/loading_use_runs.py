"""One accepted native-loading process; call only through card.py after arranging quiet."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-loading'


def main():
    global DEST
    trimmed = '--trimmed' in sys.argv
    if trimmed:
        DEST = ROOT / '.scratch/sdl-trimmed'
    case, number = sys.argv[1], int(sys.argv[2])
    assert case in {'starter3', 'fx3d', 'flat'} and number in {1, 2, 3}
    build = json.loads((DEST / 'build.json').read_text())
    assert build['build'] == 'optimized'
    assert hashlib.sha256((DEST / 'probe.exe').read_bytes()).hexdigest() == build['executableSha256']
    warm = '--warm' in sys.argv
    base = (700 if trimmed else 600) + (0 if case == 'starter3' else 10)
    body = ROOT / f'.scratch/sdl-fresh/{case}-{base + number}'
    if case == 'flat':
        argument = 'base'
        tag = f'control-{number}-flat'
    else:
        marker = body / 'submitted-to-driver.txt'
        if warm:
            assert marker.exists(), 'warm follows the corresponding fresh process'
        else:
            with marker.open('x', encoding='utf-8') as file:
                file.write('final SDL loading experiment\n')
        argument = str(body)
        tag = f'{"warm" if warm else "fresh"}-{number}-{case}'
    report = DEST / (tag + '.json')
    run = subprocess.run([str(DEST / 'probe.exe'), case, str(report), '720' if case != 'flat' else '360', argument], cwd=ROOT, text=True, capture_output=True, timeout=90)
    (DEST / (tag + '.log')).write_text(run.stdout + run.stderr, encoding='utf-8')
    assert run.returncode == 0, (tag, run.returncode, run.stderr[-2500:])
    data = json.loads(report.read_text())
    assert not data['missing'] and all(row['okay'] for row in data['creations'])
    if case != 'flat':
        assert data['inventory'] and data['replaced']
        assert any(p['loading'] for p in data['pictures'])
        assert any(not p['loading'] for p in data['pictures'])
        if case == 'starter3':
            assert any(p['phase'] == 'Page.Play' for p in data['pictures'])
        else:
            assert len({p['phase'] for p in data['pictures']} - {'effects opening'}) == 13
    else:
        assert not data['inventory'] and not any(p['loading'] for p in data['pictures'])
        assert len(data['creations']) == 1
    ordinary = [c for c in data['creations'] if not c['optional']]
    optional = [c for c in data['creations'] if c['optional']]
    first = next(p for p in data['pictures'] if not p['loading'])
    late = [p for p in data['pictures'] if not p['loading'] and p['frame'] > first['frame'] and p['ns'] > 1e9 / 60]
    print(json.dumps({'tag': tag, 'frames': len(data['pictures']), 'firstSubmittedMs': data['first_present_ns'] / 1e6,
        'firstGameFrame': first['frame'], 'loadingFrames': sum(p['loading'] for p in data['pictures']),
        'selectedCalls': len(ordinary), 'selectedCreationMs': sum(c['ns'] for c in ordinary) / 1e6,
        'optionalCalls': len(optional), 'optionalCreationMs': sum(c['ns'] for c in optional) / 1e6,
        'creationsAfterFirstGame': sum(c['frame'] > first['frame'] for c in ordinary),
        'lateAfterFirstGame': [{'frame': p['frame'], 'phase': p['phase'], 'ms': p['ns'] / 1e6} for p in late]}), flush=True)


if __name__ == '__main__':
    main()
