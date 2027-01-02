#!/usr/bin/env python3
"""Run every whole-way test of the level builder, in the copy that `sack run --inspect` makes.

Usage: python tools/core/design_live.py SACK [--fixture DIR] [-k WORDS]
An `engine/*/*_live_tests.blood.in` needs the copied level reader, so no ordinary test run has it. This one takes them all, also a
new one that nobody named here. It opens no window and makes no sound.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from design_save import ROOT, prepare_engine

# Packages whose whole-way tests need a game or an effect bank of their own; their own proofs run them.
ELSEWHERE = ("scenery",)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--fixture", type=Path, default=ROOT / ".scratch/design_live")
    parser.add_argument("-k", default="")
    parser.add_argument("--bootstrap-dev", action="store_true", help="Use development for the initial offscreen picture; all live tests still run")
    args = parser.parse_args()
    generated, _, env = prepare_engine(args.sack.resolve(), args.fixture.resolve(), packages=("worlds", "fx", "phys2", "phys3"), bootstrap_dev=args.bootstrap_dev)
    for package in ("inspect", "fx"):
        for source in (ROOT / "engine" / package).glob("*_tests.blood"):
            shutil.copyfile(source, generated / "engine" / package / source.name)
    shutil.copyfile(ROOT / "engine/inspect/package.blood", generated / "engine/inspect/package.blood")
    wanted = sorted(p for p in ROOT.glob("engine/*/*_live_tests.blood.in") if p.parent.name not in ELSEWHERE)
    if not wanted:
        sys.exit("RED no whole-way authoring test templates were discovered")
    missing = [p.name for p in wanted if not (generated / p.relative_to(ROOT).with_suffix("")).exists()]
    if missing:
        sys.exit(f"RED the copy has no {', '.join(missing)}. Name it in tools/sack/placements_copy.blood")
    tests = [str(p.relative_to(ROOT).with_suffix("")).replace("\\", "/") for p in wanted]
    run = subprocess.run(["blood", "test", *tests, *(["-k", args.k] if args.k else [])], cwd=generated, env=env)
    if run.returncode:
        sys.exit("RED a whole-way test of the level builder")
    print(f"PASS {len(tests)} files of whole-way tests")


if __name__ == "__main__":
    main()
