"""Capture/replay the real loading history, retaining default rendering quality. Not timing."""
from pathlib import Path
import json
import subprocess
import sys

from games import png

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-loading'
BODY = 'base'


def run(case, tag, mode, tape=None):
    report = DEST / (tag + '.json')
    args = [str(DEST / 'probe.exe'), case, str(report), '720', BODY if mode == 'capture' else 'base', mode]
    if tape:
        args.append(str(tape))
    got = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, timeout=90)
    (DEST / (tag + '.log')).write_text(got.stdout + got.stderr, encoding='utf-8')
    assert got.returncode == 0, (tag, got.stderr[-2000:])
    return report, json.loads(report.read_text())


def compare(original, replay):
    rows = []
    for path in sorted(DEST.glob(original.stem + '.json*.png')):
        if path.name.endswith(('.host.png', '.loading-ui.png')):
            continue
        other = DEST / path.name.replace(original.stem, replay.stem)
        assert other.exists(), other
        a, b = path.read_bytes(), other.read_bytes()
        if a == b:
            maximum = misses = 0
        else:
            x, y = png(path), png(other)
            assert x[:2] == y[:2]
            delta = [abs(c - d) for c, d in zip(x[2], y[2])]
            maximum = max(delta)
            misses = sum(max(delta[i:i + 3]) > 6 for i in range(0, len(delta), 3))
        rows.append({'picture': path.name, 'bytesEqual': a == b, 'maxChannel': maximum, 'pixelsOver6': misses})
    assert rows
    return rows


def main():
    global DEST, BODY
    case = sys.argv[1]
    assert case in {'starter3', 'fx3d', 'outdoor3'}
    if '--ui' in sys.argv:
        DEST = ROOT / '.scratch/sdl-ui'
    if '--body' in sys.argv:
        BODY = sys.argv[sys.argv.index('--body') + 1]
        marker = Path(BODY) / 'submitted-to-driver.txt'
        try:
            with marker.open('x', encoding='utf-8') as file:
                file.write('functional loading UI capture, not accepted timing\n')
        except FileExistsError:
            pass
    if '--trimmed' in sys.argv:
        DEST = ROOT / '.scratch/sdl-trimmed'
    original, data = run(case, 'proof-' + case, 'capture')
    prefix = next(p['frame'] for p in data['pictures'] if not p['loading']) - 1
    tape = DEST / ('proof-' + case + '.txt')
    text = data['tape']
    assert not any(line.startswith('skip ') for line in text.splitlines())
    tape.write_text(text.replace('sack recording 1\n', f'sack recording 1\nskip {prefix}\n', 1), encoding='utf-8', newline='\n')
    replay, again = run(case, 'replay-' + case, 'replay', tape)
    rows = compare(original, replay)
    states = Path(str(original) + '.state.json').read_bytes() == Path(str(replay) + '.state.json').read_bytes()
    result = {'scenario': case, 'loadingPrefix': prefix, 'pictures': rows, 'stateBytesEqual': states,
              'defaultQualityAndJitter': True, 'method': 'Replay exact recorded FrameIn values; skip the same prefix of minimal loading submissions. Preload the same chosen programs before the first full draw, preserving the initial basic-light transition. Screenshot runs are excluded from timing.'}
    (DEST / ('proof-result-' + case + '.json')).write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    assert states
    assert all(row['pixelsOver6'] == 0 for row in rows), result
    print(f'PASS {case}: {len(rows)} pictures, max={max(row["maxChannel"] for row in rows)}, state exact, skipped={prefix}', flush=True)


if __name__ == '__main__':
    main()
