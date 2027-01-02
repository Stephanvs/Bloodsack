#!/usr/bin/env python3
"""Paint a second Hopper room through the generated inspector; save, reopen and replay.

Usage: python tools/core/design_tiles.py SACK [--prepare-only] [--out DIR]
The retained fixture opens no window and sends no audio to a device.
"""
import argparse
import json
from pathlib import Path
import subprocess

from design_build import prepare
from design_save import gpu_command, write

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--fixture", type=Path, default=ROOT / ".scratch/design_view_save")
    parser.add_argument("--out", type=Path, default=ROOT / ".scratch/design-view-step-five-proof")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    fixture = args.fixture.resolve()
    generated, pin, env = prepare(args.sack.resolve(), fixture)
    write(generated / "proof/main.blood", (ROOT / "tools/core/design-tiles-proof.blood.in").read_text(encoding="utf-8"))
    if args.prepare_only:
        print(generated)
        return
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    program = generated / "build/design-tiles-proof.exe"
    subprocess.run(["blood", "build", "design_build_proof.main", "--dev", "-o", str(program)], cwd=generated, env=env, check=True)
    subprocess.run(gpu_command([str(program), str(out)]), cwd=generated, env=env, check=True)
    write(fixture / "compat/main.blood", (ROOT / "tools/core/design-tiles-replay.blood.in").read_text(encoding="utf-8"))
    write(fixture / "compat/package.blood", '''Package {
    name: "design_tiles_replay"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "sack" }, Dep { name: "hopper" }, Dep { name: "gui" }, Dep { name: "screen" }, Dep { name: "render" }, Dep { name: "gpu" }, Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "math", source: .Blood }, Dep { name: "image", source: .Blood }]
}
''')
    write(fixture / "workspace.blood", f'Workspace {{\n    toolchain: "{pin}"\n    members: ["engine/*", "tools/*", "game", "hopper", "cases", "compat"]\n}}\n')
    replay = fixture / "build/design-tiles-replay.exe"
    subprocess.run(["blood", "build", "design_tiles_replay.main", "--dev", "-o", str(replay)], cwd=fixture, env=env, check=True)
    subprocess.run(gpu_command([str(replay), str(out)]), cwd=fixture, env=env, check=True)
    diff = subprocess.run(["git", "diff", "--no-index", "--unified=2", "--", "before.level", "after.level"], cwd=out, capture_output=True, text=True, encoding="utf-8")
    if diff.returncode != 1:
        raise RuntimeError(diff.stderr or "The tile room did not change")
    write(out / "hopper.diff", diff.stdout)
    before = (out / "before.level").read_text(encoding="utf-8")
    after = (out / "after.level").read_text(encoding="utf-8")
    # Every byte outside Cave stays, including the other kinds and their comments.
    if before[before.index("\nPlayer "):] != after[after.index("\nPlayer "):]:
        raise RuntimeError("Tile painting changed another kind")
    report = {"compiler": pin, "painted_room_bounds": [39, 0, 54, 11], "gestures": json.loads((out / "work.json").read_text(encoding="utf-8")), "save_reopen": "passed", "ordinary_replay_snapshot": "passed", "renderer_problems": 0, "desktop_input": False, "speaker_audio": False}
    write(out / "result.json", json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
