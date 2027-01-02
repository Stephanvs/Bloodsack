#!/usr/bin/env python3
"""Prove persistent placement, remembered forms and Shift-toggle in an inspector copy.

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
    tests = ["engine/inspect/persistent_tests.blood", "engine/inspect/persistent_live_tests.blood", "engine/inspect/building_tests.blood", "engine/inspect/selection_tests.blood", "engine/inspect/selection_live_tests.blood"]
    subprocess.run(["blood", "test", *tests], cwd=generated, env=env, check=True)
    if not args.mutations:
        return
    cases = [
        ("repeated click", "engine/inspect/building.blood", "i.building.actions.push(.Pointer(i.pointer, i.alt))", "i.building.actions.push(.Pointer(i.pointer, i.alt)); i.building.armed = false", tests[1], "one Arm places", 1),
        ("kind mode", "engine/inspect/building.blood", "i.building.selected = n", "i.building.selected = n; i.building.armed = false", tests[0], "kind changes keep", 1),
        ("form memory", "engine/inspect/building.blood", "if i.building.forms.lookup(i.building.info.kinds[n].name) is .Some(form)", "if false && i.building.forms.lookup(i.building.info.kinds[n].name) is .Some(form)", tests[0], "kind changes keep", 1),
        ("required choice", "engine/inspect/building.blood", "if !building_ready(i.building) {", "if false && !building_ready(i.building) {", tests[1], "one Arm places", 3),
        ("Shift removal", "engine/inspect/selection.blood", "if chosen.contains(e) {", "if false && chosen.contains(e) {", tests[0], "Shift list", 1),
        ("Go ends placement", "engine/inspect/placing.blood", "    i.building.armed = false\n    i.building.remove.clear()", "    i.building.remove.clear()", tests[1], "one Arm places", 1),
    ]
    for label, name, before, after, test, chosen, count in cases:
        path = generated / name
        original = path.read_bytes()
        text = original.decode("utf-8")
        if text.count(before) != count:
            raise RuntimeError(f"{label}: expected {count} mutation sites")
        try:
            write(path, text.replace(before, after))
            result = subprocess.run(["blood", "test", test, "-k", chosen], cwd=generated, env=env, capture_output=True, text=True, encoding="utf-8")
        finally:
            path.write_bytes(original)
        output = result.stdout + result.stderr
        write(ROOT / ".scratch" / f"design-persistent-break-{label.replace(' ', '-')}.log", output)
        if result.returncode == 0 or not re.search(r"failed=[1-9]", output) or re.search(r"refused=[1-9]", output):
            raise RuntimeError(f"{label}: the intended assertion did not fail")
        print(f"PASS intentional break: {label}", flush=True)


if __name__ == "__main__":
    main()
