"""Compare all three desktop read-backs, preserving a result even when a picture is missing."""
import argparse
import json
from pathlib import Path

from games import GAMES, compare


def pictures(reference, actual, output):
    results = {}
    for name, _, _ in GAMES:
        try:
            metrics = compare(actual / f'{name}.png', reference / f'{name}.png')
            results[name] = {'status': 'passed', **metrics}
            print(f'PASS {name}: {json.dumps(metrics)}', flush=True)
        except (OSError, ValueError) as error:
            results[name] = {'status': 'failed', 'error': str(error)}
            print(f'FAIL {name}: {error}', flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    return 1 if any(result['status'] != 'passed' for result in results.values()) else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('actual', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(pictures(args.reference, args.actual, args.out))
