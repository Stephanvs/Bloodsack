#!/usr/bin/env python3
"""Prove group selection and atomic level gestures in a real inspector copy.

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
    parser.add_argument("--fixture", type=Path, default=ROOT / ".scratch/m4")
    parser.add_argument("--mutations", action="store_true")
    args = parser.parse_args()
    generated, _, env = prepare_engine(args.sack.resolve(), args.fixture.resolve(), packages=("worlds", "fx"))
    for package in ("inspect", "fx"):
        for source in (ROOT / "engine" / package).glob("*_tests.blood"):
            shutil.copyfile(source, generated / "engine" / package / source.name)
    shutil.copyfile(ROOT / "engine/inspect/package.blood", generated / "engine/inspect/package.blood")
    tests = ["engine/inspect/selection_tests.blood", "engine/inspect/selection_live_tests.blood"]
    subprocess.run(["blood", "test", *tests], cwd=generated, env=env, check=True)
    if not args.mutations:
        return
    cases = [
        ("Shift selection", "engine/inspect/run.blood", "if i.selecting.add { selection_toggle(mut i, found[next]) } else { i.choose(found[next]) }", "i.choose(found[next])", tests[0], "Shift click adds"),
        ("selection pivot", "engine/inspect/selection.blood", "pivot.add(rotation.mul_vec3(before.pos.sub(pivot)))", "before.pos", tests[0], "Shift click adds"),
        ("whole batch", "engine/inspect/building.blood", "if selected.len() > 1 &&", "if false && selected.len() > 1 &&", tests[1], "Duplicate and Delete keep"),
        ("Delete identities", "engine/inspect/building.blood", "let selected = if action is .Delete &&", "let selected = if false && action is .Delete &&", tests[1], "a refused batch"),
        ("selection frame", "engine/inspect/selection.blood", "if center.x >= low.x &&", "if false && center.x >= low.x &&", tests[0], "an empty ground frame"),
    ]
    for label, name, before, after, test, chosen in cases:
        path = generated / name
        original = path.read_bytes()
        text = original.decode("utf-8")
        if text.count(before) != 1:
            raise RuntimeError(f"{label}: expected exactly one mutation site")
        try:
            write(path, text.replace(before, after))
            result = subprocess.run(["blood", "test", test, "-k", chosen], cwd=generated, env=env, capture_output=True, text=True, encoding="utf-8")
        finally:
            path.write_bytes(original)
        output = result.stdout + result.stderr
        write(ROOT / ".scratch" / f"design-multi-break-{label.replace(' ', '-')}.log", output)
        if result.returncode == 0 or not re.search(r"failed=[1-9]", output) or re.search(r"refused=[1-9]", output):
            raise RuntimeError(f"{label}: the intended assertion did not fail")
        print(f"PASS intentional break: {label}", flush=True)


if __name__ == "__main__":
    main()
