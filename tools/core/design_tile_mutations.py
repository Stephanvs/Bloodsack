#!/usr/bin/env python3
"""Prove that focused tile-collision checks catch broken marks, ghosts and carrying.

Run with the workspace's pinned Blood compiler. No GPU is used. Each source is
restored byte for byte before the next case, including on failure.
"""
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def main():
    path = ROOT / "engine/phys2/tiles.blood"
    cases = [
        ("revision", "chunk.mark != mark", "false", "tile collision is placed"),
        ("ghosts", "chain_edge(edge.before, edge.a, edge.b, edge.after)", "chain_edge(edge.a.add(right(edge.b.sub(edge.a))), edge.a, edge.b, edge.b.add(right(edge.b.sub(edge.a))))", "tile chunk seam contacts"),
        ("carrying", "tile_riders(p.space, chunk.body, edges, row.at, at, true, mut lifts)", "if false { tile_riders(p.space, chunk.body, edges, row.at, at, true, mut lifts) }", "sleeping crate wakes"),
    ]
    for label, before, after, chosen in cases:
        original = path.read_bytes()
        text = original.decode("utf-8")
        if text.count(before) != 1:
            raise RuntimeError(f"{label}: expected exactly one mutation site")
        try:
            path.write_text(text.replace(before, after), encoding="utf-8", newline="\n")
            result = subprocess.run(["blood", "test", "engine/phys2/tiles_tests.blood", "-k", chosen], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        finally:
            path.write_bytes(original)
        output = result.stdout + result.stderr
        (ROOT / ".scratch" / f"design-tile-break-{label}.log").write_text(output, encoding="utf-8", newline="\n")
        if result.returncode == 0 or not re.search(r"failed=[1-9]", output) or re.search(r"refused=[1-9]", output):
            raise RuntimeError(f"{label}: the intended assertion did not fail")
        print(f"PASS intentional break: {label}", flush=True)


if __name__ == "__main__":
    main()
