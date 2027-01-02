#!/usr/bin/env python3
"""Check tile guards, literal source saves and one-gesture Undo in an inspector proof copy.

Usage: python tools/core/design_tile_paint_mutations.py COPY
Each copied source is restored byte for byte, including on failure. No GPU is used.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    copy = Path(sys.argv[1]).resolve()
    cases = [
        ("stale", "engine/worlds/painting.blood", "original.revision() != packet.before", "false", "engine/worlds/painting_tests.blood", "tile packet refusal"),
        ("rows", "engine/worlds/painting_live.blood", "if changed != paint.before.rows[n]", "if false", "engine/worlds/painting_live_tests.blood", "tile source saves only changed"),
        ("undo", "engine/inspect/painting.blood", "i.placing.undo.push(PlacementChange { before: [], after: i.late.edits.clone(), before_queue: .Some(d.queue.clone()) })", "if false { i.placing.undo.push(PlacementChange { before: [], after: i.late.edits.clone(), before_queue: .Some(d.queue.clone()) }) }", "engine/inspect/painting_live_tests.blood", "tile tools make one undo"),
    ]
    for label, source, before, after, target, chosen in cases:
        path = copy / source
        original = path.read_bytes()
        text = original.decode("utf-8")
        if text.count(before) != 1:
            raise RuntimeError(f"{label}: expected exactly one mutation site")
        try:
            path.write_text(text.replace(before, after), encoding="utf-8", newline="\n")
            result = subprocess.run(["blood", "test", target, "-k", chosen], cwd=copy, capture_output=True, text=True, encoding="utf-8")
        finally:
            path.write_bytes(original)
        output = result.stdout + result.stderr
        (ROOT / ".scratch" / f"design-paint-break-{label}.log").write_text(output, encoding="utf-8", newline="\n")
        if result.returncode == 0 or not re.search(r"failed=[1-9]", output) or re.search(r"refused=[1-9]", output):
            raise RuntimeError(f"{label}: the intended assertion did not fail")
        print(f"PASS intentional break: {label}", flush=True)


if __name__ == "__main__":
    main()
