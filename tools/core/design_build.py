#!/usr/bin/env python3
"""Build Hopper's next level through inspector controls, save, reopen and replay.

Usage: python tools/core/design_build.py SACK [--out DIR] [--prepare-only] [--next]
The retained fixture opens no window and sends no audio to a device.
"""
import argparse
import json
import os
import re
from pathlib import Path
import shutil
import subprocess

from design_save import gpu_command, prepare_engine, write

ROOT = Path(__file__).resolve().parents[2]


def prepare(sack, fixture, next_level=False, bootstrap_dev=False):
    # First, because `sack new` refuses a folder that holds something.
    manifest = fixture / "game/package.blood"
    prepare_engine(sack, fixture, packages=("worlds", "phys2", "play", "fx"), source_only=True)
    # These are inputs to sack's real copy generator, so Hopper gets its automatic adapter.
    source = (ROOT / "examples/hopper/hopper.blood").read_text(encoding="utf-8")
    write(fixture / "hopper/hopper.blood", source.split("\npub fn main()", 1)[0] + "\n")
    write(fixture / "hopper/package.blood", '''Package {
    name: "hopper"
    caps: []
    deps: [Dep { name: "sack" }, Dep { name: "worlds" }, Dep { name: "phys2" }, Dep { name: "pages" }, Dep { name: "gui" }, Dep { name: "math", source: .Blood }]
}
''')
    write(fixture / "cases/cases.blood", (ROOT / "tools/core/design-build-cases.blood.in").read_text(encoding="utf-8"))
    write(fixture / "cases/package.blood", '''Package {
    name: "arranging_cases"
    caps: []
    deps: [Dep { name: "sack" }, Dep { name: "worlds" }, Dep { name: "fx" }, Dep { name: "math", source: .Blood }]
}
''')
    text = manifest.read_text(encoding="utf-8")
    for package in ("hopper", "arranging_cases"):
        text = text.replace(f'        Dep {{ name: "{package}" }}\n', "")
    original_manifest = text
    for package in ("hopper", "arranging_cases"):
        if f'name: "{package}"' not in text:
            text = text.replace("    deps: [", f'    deps: [\n        Dep {{ name: "{package}" }}', 1)
    write(manifest, text)
    try:
        generated, pin, env = prepare_engine(sack, fixture, packages=("worlds", "phys2", "play", "fx"), extra_members=("hopper", "cases"), bootstrap_dev=bootstrap_dev)
    finally:
        write(manifest, original_manifest)
    template = "design-build-next-proof.blood.in" if next_level else "design-build-proof.blood.in"
    write(generated / "proof/main.blood", (ROOT / "tools/core" / template).read_text(encoding="utf-8"))
    write(generated / "proof/package.blood", '''Package {
    name: "design_build_proof"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "sack" }, Dep { name: "inspect" }, Dep { name: "hopper" }, Dep { name: "arranging_cases" }, Dep { name: "worlds" }, Dep { name: "gui" }, Dep { name: "screen" }, Dep { name: "render" }, Dep { name: "gpu" }, Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "math", source: .Blood }, Dep { name: "image", source: .Blood }]
}
''')
    members = ["engine/*", "tools/*", "game", "hopper", "cases", "proof"]
    write(generated / "workspace.blood", f'Workspace {{\n    toolchain: "{pin}"\n    members: {json.dumps(members)}\n}}\n')
    (generated / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "examples/hopper/assets/hollow.level", generated / "assets/hollow.level")
    return generated, pin, env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / ".scratch/design-view-step-three-proof")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--bootstrap-dev", action="store_true", help="Use development for the initial offscreen picture; Save and ordinary replay proofs still run")
    parser.add_argument("--next", action="store_true", help="repeat the same target using persistent placement and group edits")
    parser.add_argument("--fixture", type=Path, default=ROOT / ".scratch/design_view_save")
    args = parser.parse_args()
    fixture = args.fixture.resolve()
    generated, pin, env = prepare(args.sack.resolve(), fixture, args.next, args.bootstrap_dev)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.prepare_only:
        print(generated)
        return
    program = generated / "build/design-build-proof.exe"
    program.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["blood", "build", "design_build_proof.main", "--dev", "-o", str(program)], cwd=generated, env=env, check=True)
    subprocess.run(gpu_command([str(program), str(out)]), cwd=generated, env=env, check=True)
    write(fixture / "compat/main.blood", (ROOT / "tools/core/design-build-replay.blood.in").read_text(encoding="utf-8"))
    write(fixture / "compat/package.blood", '''Package {
    name: "design_build_replay"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "sack" }, Dep { name: "hopper" }, Dep { name: "arranging_cases" }, Dep { name: "gui" }, Dep { name: "screen" }, Dep { name: "render" }, Dep { name: "gpu" }, Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "math", source: .Blood }, Dep { name: "image", source: .Blood }]
}
''')
    write(fixture / "workspace.blood", f'Workspace {{\n    toolchain: "{pin}"\n    members: ["engine/*", "tools/*", "game", "hopper", "cases", "compat"]\n}}\n')
    replay = fixture / "build/design-build-replay.exe"
    subprocess.run(["blood", "build", "design_build_replay.main", "--dev", "-o", str(replay)], cwd=fixture, env=env, check=True)
    subprocess.run(gpu_command([str(replay), str(out)]), cwd=fixture, env=env, check=True)
    diff = subprocess.run(["git", "diff", "--no-index", "--unified=0", "--", "before.level", "after.level"], cwd=out, capture_output=True, text=True, encoding="utf-8")
    if diff.returncode != 1:
        raise RuntimeError(diff.stderr or "Hopper did not change")
    write(out / "hopper.diff", diff.stdout)
    before = (out / "before.level").read_text(encoding="utf-8")
    after = (out / "after.level").read_text(encoding="utf-8")
    if after.count("Coin {") - before.count("Coin {") != 7 or after.count("Spike {") - before.count("Spike {") != -1 or after.count("Ledge {") - before.count("Ledge {") != 2:
        raise RuntimeError("the saved kind counts differ from the tool exercise")
    work = {}
    if args.next:
        # Entity names assigned to additions are immaterial; every line and value must match.
        def layout(text):
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            props = re.compile(r"^(Coin|Ledge|Spike)(?: [^ {]+)? \{")
            fixed = [line for line in lines if not props.match(line)]
            placed = sorted(re.sub(r"^(Coin|Ledge|Spike) [^ {]+ ", r"\1 ", line) for line in lines if props.match(line))
            return fixed, placed
        expected = (ROOT / "tools/core/fixtures/design-view-next.level").read_text(encoding="utf-8")
        if layout(after) != layout(expected):
            raise RuntimeError("the repeated layout differs from the accepted target")
        work = json.loads((out / "work.json").read_text(encoding="utf-8"))
    report = {"compiler": pin, "added": 10, "removed": 2, "moved": 3, "save_restart": "passed", "ordinary_replay": "passed", "fx_stage": "ordinary snapshot restore passed", "desktop_input": False, "speaker_audio": False}
    if args.next:
        report.update({"baseline_activations": 46, "work": work, "identical_target": "passed"})
    write(out / "result.json", json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
