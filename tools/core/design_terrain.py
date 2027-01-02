#!/usr/bin/env python3
"""Prove terrain placement in a real generated inspector, without desktop input.

Supply the approved GPU runner through BLOODSACK_CARD_RUNNER for preparation.
"""
import argparse
from pathlib import Path
import re
import shutil
import subprocess

from design_save import ROOT, prepare_engine, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--fixture", type=Path, default=ROOT / ".scratch/design_view_four")
    parser.add_argument("--mutations", action="store_true")
    args = parser.parse_args()
    generated, _, env = prepare_engine(args.sack.resolve(), args.fixture.resolve(), packages=("worlds", "phys3", "scenery"), three_d=True)
    # Shipped copies omit ordinary test fixtures and their dependencies.
    for package in ("inspect", "fx"):
        for source in (ROOT / "engine" / package).glob("*_tests.blood"):
            shutil.copyfile(source, generated / "engine" / package / source.name)
    shutil.copyfile(ROOT / "engine/inspect/package.blood", generated / "engine/inspect/package.blood")
    tests = ["engine/inspect/surfaces_live_tests.blood", "engine/inspect/surfaces_tests.blood", "engine/inspect/building_tests.blood"]
    subprocess.run(["blood", "test", *tests], cwd=generated, env=env, check=True)
    if not args.mutations:
        return
    cases = [
        ("terrain", "engine/worlds/terrain.blood", "if t.ray(from, toward, reach) is .Some(hit)", "if false && t.ray(from, toward, reach) is .Some(hit)", "placement meets a loaded hill"),
        ("prop support", "engine/inspect/building.blood", "support = kind.dims == 3 && !bare", "support = false", "real Add"),
        ("ground clearance", "engine/inspect/surfaces.blood", ".Some(math.Vec3.new(to.x, to.y + after - before, to.z))", ".Some(to)", "real Add"),
    ]
    for label, name, before, after, chosen in cases:
        path = generated / name
        original = path.read_bytes()
        text = original.decode("utf-8")
        if text.count(before) != 1:
            raise RuntimeError(f"{label}: expected exactly one mutation site")
        try:
            write(path, text.replace(before, after))
            result = subprocess.run(["blood", "test", tests[0], "-k", chosen], cwd=generated, env=env, capture_output=True, text=True, encoding="utf-8")
        finally:
            path.write_bytes(original)
        output = result.stdout + result.stderr
        write(ROOT / ".scratch" / f"design-terrain-break-{label.replace(' ', '-')}.log", output)
        if result.returncode == 0 or not re.search(r"failed=[1-9]", output) or re.search(r"refused=[1-9]", output):
            raise RuntimeError(f"{label}: the intended assertion did not fail")
        print(f"PASS intentional break: {label}", flush=True)


if __name__ == "__main__":
    main()
