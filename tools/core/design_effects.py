#!/usr/bin/env python3
"""Prove mixed effects authoring and snapshots across inspector and ordinary builds.

Set BLOODSACK_CARD_RUNNER to the approved card.py when preparing GPU fixtures.
"""
import argparse
from pathlib import Path
import shutil
import subprocess

from design_build import prepare
from design_save import ROOT, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--fixture", type=Path, default=ROOT / ".scratch/design_view_save")
    parser.add_argument("--out", type=Path, default=ROOT / ".scratch/design-view-step-four-effects")
    parser.add_argument("--prepared", action="store_true", help="reuse an already generated source fixture")
    parser.add_argument("--tests", action="store_true", help="add repository-only test fixtures and run focused generated tests")
    args = parser.parse_args()
    fixture, out = args.fixture.resolve(), args.out.resolve()
    if args.prepared:
        generated, env = fixture / "build/.inspect" / fixture.name, None
    else:
        generated, _, env = prepare(args.sack.resolve(), fixture)
    out.mkdir(parents=True, exist_ok=True)
    for workspace, name, template in [
        (generated, "design_effects_proof", "design-effects-proof.blood.in"),
        (fixture, "design_effects_replay", "design-effects-replay.blood.in"),
    ]:
        write(workspace / "effectproof/main.blood", (ROOT / "tools/core" / template).read_text(encoding="utf-8"))
        deps = ['Dep { name: "sack" }', 'Dep { name: "arranging_cases" }', 'Dep { name: "fx" }']
        write(workspace / "effectproof/package.blood", f'Package {{\n    name: "{name}"\n    caps: [.Fs, .Stdio, .Env, .Scheduler]\n    deps: [{", ".join(deps)}]\n}}\n')
        manifest = (workspace / "workspace.blood").read_text(encoding="utf-8")
        if '"effectproof"' not in manifest:
            write(workspace / "workspace.blood", manifest.replace("members: [", 'members: ["effectproof", ', 1))
        program = workspace / "build/effectproof.exe"
        subprocess.run(["blood", "build", f"{name}.main", "--dev", "-o", str(program)], cwd=workspace, env=env, check=True)
        subprocess.run([str(program), str(out)], cwd=workspace, env=env, check=True)
    subprocess.run([str(generated / "build/effectproof.exe"), str(out), "restore-only"], cwd=generated, env=env, check=True)
    if args.tests:
        # Shipped game copies omit test dependencies and ordinary test sources. Retain them only in this proof.
        for package in ("fx", "inspect"):
            for source in (ROOT / "engine" / package).glob("*_tests.blood"):
                shutil.copyfile(source, generated / "engine" / package / source.name)
        write(generated / "engine/inspect/package.blood", (ROOT / "engine/inspect/package.blood").read_text(encoding="utf-8"))
        tests = ["engine/fx/editing_live_tests.blood", "engine/fx/changed_tests.blood", "engine/inspect/effects_live_tests.blood", "engine/inspect/building_fx_live_tests.blood", "engine/worlds/arranging_live_tests.blood"]
        subprocess.run(["blood", "test", *tests], cwd=generated, env=env, check=True)


if __name__ == "__main__":
    main()
