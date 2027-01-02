#!/usr/bin/env python3
"""Compare ordinary starter size with the step-three baseline, retaining build data.

Usage: python tools/core/design_build_size.py BASE SCRATCH_WORKSPACE [--effects]
Both builds use current unchanged sources and differ only in this step's ordinary files.
"""
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
FILES = [f"engine/sack/{name}.blood" for name in ("arrangement", "world", "marks", "edits", "record")]
FILES += [f"engine/{name}/part.blood" for name in ("phys2", "phys3", "sound", "worlds")]


def sizes(path):
    b = path.read_bytes()
    pe = struct.unpack_from("<I", b, 60)[0]
    count = struct.unpack_from("<H", b, pe + 6)[0]
    extra = struct.unpack_from("<H", b, pe + 20)[0]
    out = {"executable": len(b)}
    for i in range(count):
        at = pe + 24 + extra + i * 40
        if b[at:at + 8].rstrip(b"\0") == b".text":
            out.update(text_virtual=struct.unpack_from("<I", b, at + 8)[0], text_raw=struct.unpack_from("<I", b, at + 16)[0])
    return out


def main():
    base, workspace = sys.argv[1], Path(sys.argv[2]).resolve()
    effects = "--effects" in sys.argv
    files = FILES + (["engine/sack/snapshot.blood"] + [f"engine/fx/{name}.blood" for name in ("changed", "editing", "orders", "part", "sheet", "stage")] + ["engine/vfx/simulate.blood", "engine/scenery/passes.blood", "engine/scenery/scenery.blood"] if effects else [])
    if not workspace.is_relative_to(ROOT / ".scratch"):
        raise RuntimeError("use a retained scratch game in this checkout")
    # Keep untouched engine files current too: an upstream field addition must be the same on both sides.
    for package in (workspace / "engine").iterdir():
        source_root = ROOT / "engine" / package.name
        if not package.is_dir() or not source_root.is_dir():
            continue
        for source in source_root.glob("*.blood"):
            if source.name == "package.blood" or source.name.endswith(("_tests.blood", "_bench.blood")):
                continue
            shutil.copyfile(source, package / source.name)
    entry = re.search(r'entry: "(.*?)"', (workspace / "game/package.blood").read_text(encoding="utf-8")).group(1)
    current = {name: (ROOT / name).read_bytes() for name in files if (workspace / name).parent.is_dir()}
    before = workspace / "build/design-view-arrangement-before.exe"
    after = workspace / "build/design-view-arranged.exe"
    try:
        for name in current:
            result = subprocess.run(["git", "show", f"{base}:{name}"], cwd=ROOT, capture_output=True)
            if result.returncode:
                if name not in ("engine/sack/arrangement.blood", "engine/fx/changed.blood"):
                    raise RuntimeError(result.stderr.decode("utf-8"))
                (workspace / name).unlink(missing_ok=True)
            else:
                (workspace / name).write_bytes(result.stdout)
        subprocess.run(["blood", "build", entry, "--dev", "-o", str(before)], cwd=workspace, check=True)
    finally:
        for name, data in current.items():
            (workspace / name).write_bytes(data)
    subprocess.run(["blood", "build", entry, "--dev", "-o", str(after)], cwd=workspace, check=True)
    report = {"base": base, "before": sizes(before), "after": sizes(after)}
    report_file = ".scratch/design-view-step-four-size.json" if effects else ".scratch/design-view-step-three-size.json"
    (ROOT / report_file).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
