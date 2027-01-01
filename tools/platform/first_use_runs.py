"""One bounded card turn of fresh processes. Invoke only after arranging CPU quiet, through card.py."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-firstuse'


def main():
    number = int(sys.argv[1])
    scenarios = ['starter3', 'harbour', 'fx3d', 'fx2d', 'flat']
    if number % 2 == 0:
        scenarios.reverse()
    for scenario in scenarios:
        report = DEST / f'round-{number}-{scenario}.json'
        result = subprocess.run([str(DEST / 'probe.exe'), scenario, str(report)], cwd=ROOT, text=True, capture_output=True, timeout=40)
        (DEST / f'round-{number}-{scenario}.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        if result.returncode:
            print(f'FAIL {number} {scenario} status={result.returncode}', flush=True)
            print(result.stderr[-2000:], flush=True)
            raise SystemExit(1)
        data = json.loads(report.read_text(encoding='utf-8'))
        assert data['pictures'] and data['creations']
        assert all(row['okay'] for row in data['creations'])
        print(json.dumps({'round': number, 'scenario': scenario, 'frames': len(data['pictures']), 'creations': len(data['creations']), 'worstCreationMs': max(row['ns'] for row in data['creations']) / 1e6, 'worstFrameMs': max(row['ns'] for row in data['pictures']) / 1e6, 'lastPhase': data['pictures'][-1]['phase'], 'gameSeconds': data['pictures'][-1]['game_seconds']}), flush=True)


if __name__ == '__main__':
    main()
