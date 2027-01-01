"""One bounded accepted loading turn. Arrange quiet and invoke through card.py."""
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def main():
    number = int(sys.argv[1])
    assert number in {1, 2, 3}
    deadline = time.monotonic() + 115
    corrected = ['--trimmed'] if '--trimmed' in sys.argv else []
    cases = ['starter3', 'fx3d'] if number % 2 else ['fx3d', 'starter3']
    for case in cases + ['flat']:
        for flags in ([[], ['--warm']] if case != 'flat' else [[]]):
            remaining = deadline - time.monotonic()
            assert remaining > 0, 'card turn expired'
            subprocess.run([sys.executable, 'tools/platform/loading_use_runs.py', case, str(number), *flags, *corrected],
                           cwd=ROOT, check=True, timeout=min(90, remaining))
    print(f'PASS loading turn {number}, released within 115 seconds', flush=True)


if __name__ == '__main__':
    main()
