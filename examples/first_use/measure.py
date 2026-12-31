"""Run one scenario group on all three backends, saving the complete frame and pipeline records.

Run the whole command through the team's GPU scheduler. This script never takes or removes a lock.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("group", choices=("core", "lens", "other", "vfx"))
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--backends", nargs="+", choices=("dx", "vk", "native"), default=["dx", "vk", "native"])
    parser.add_argument("--out", type=Path, default=Path(".scratch/first-use"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    exe = args.exe.resolve()
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    all_rows = []
    for turn in range(args.rounds):
        order = args.backends[turn % len(args.backends):] + args.backends[:turn % len(args.backends)]
        for backend in order:
            run = subprocess.run([str(exe), backend, args.group, "1"], capture_output=True, text=True, timeout=180, creationflags=flags)
            path = args.out / f"{args.group}-{turn}-{backend}.jsonl"
            path.write_text(run.stdout, encoding="utf-8")
            if run.stderr:
                path.with_suffix(".stderr.txt").write_text(run.stderr, encoding="utf-8")
            if run.returncode:
                print(run.stderr, file=sys.stderr, flush=True)
                return run.returncode
            rows = [json.loads(line) for line in run.stdout.splitlines()]
            assert rows, "the group produced no measurements"
            all_rows.extend(rows)
            worst = max(rows, key=lambda x: x["largest_ms"])
            print(f"round {turn + 1} {backend} {args.group}: {len(rows)} cases; largest {worst['name']} {worst['largest_ms']:.3f} ms", flush=True)
    (args.out / f"{args.group}-all.json").write_text(json.dumps(all_rows, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
