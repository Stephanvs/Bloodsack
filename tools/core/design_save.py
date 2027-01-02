#!/usr/bin/env python3
"""Usage: python tools/core/design_save.py SACK [--out DIR]

Prove a real Hopper coin edit through the generated inspector and native file
host. The isolated fixture retains build data. It opens no window or audio.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def gpu_command(command):
    """Use a caller-supplied GPU runner; no machine-specific path belongs in the proof."""
    runner = os.environ.get("BLOODSACK_CARD_RUNNER")
    return [sys.executable, runner, os.environ.get("BLOODSACK_CARD_SLICE", "3"), "--", *command] if runner else command


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def prepare_engine(sack, fixture, packages=("worlds", "phys2", "play"), three_d=False, extra_members=(), customize=None, bootstrap_dev=False, source_only=False):
    """Keep sack's manifests and generate the source-aware inspector before adding witnesses."""
    env = {**os.environ, "BLOODSACK": str(ROOT)}
    if not (fixture / "workspace.blood").exists():
        subprocess.run([str(sack), "new", str(fixture), *(["--3d"] if three_d else [])], cwd=ROOT, env=env, check=True)
    write(fixture / "build/inspect-proof", "The copy with the inspector takes the repository's own tests too.\n")
    pin = re.search(r'toolchain: "(.*?)"', (ROOT / "workspace.blood").read_text(encoding="utf-8")).group(1)
    members = ", ".join(json.dumps(name) for name in ("engine/*", "tools/*", "game", *extra_members))
    write(fixture / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: [{members}]
}}
''')
    # Repository-only inspector fixtures use these optional packages. Ordinary game copies do not take the fixtures.
    for package in dict.fromkeys((*packages, "worlds", "phys3")):
        # A new game has the files of some packages that it does not use, such as worlds for the tile maker.
        if f'name: "{package}"' not in (fixture / "game/package.blood").read_text(encoding="utf-8"):
            subprocess.run([str(sack), "add", package], cwd=fixture, env=env, check=True)
    # Keep the manifests sack wrote: their test-only dependencies have been removed.
    for dest in (fixture / "engine").iterdir():
        source_root = ROOT / "engine" / dest.name
        if not dest.is_dir() or not source_root.is_dir():
            continue
        for source in source_root.rglob("*"):
            rel = source.relative_to(source_root)
            if not source.is_file() or "vendor" in rel.parts or source.name == "package.blood":
                continue
            if source.name.endswith(("_tests.blood", "_bench.blood")):
                continue
            if source.suffix not in (".blood", ".in", ".slang", ".slangh", ".wgsl"):
                continue
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    shutil.copyfile(ROOT / "package.lock", fixture / "package.lock")
    if customize:
        customize(fixture)
    generated = fixture / "build/.inspect" / fixture.name
    if source_only:
        return generated, pin, env
    inputs = [p for p in (fixture / "engine").rglob("*") if p.is_file() and "vendor" not in p.parts and p.suffix in (".blood", ".in", ".slang", ".slangh", ".wgsl")]
    inputs.append(fixture / "game/package.blood")
    inputs += [p for name in extra_members for p in (fixture / name).rglob("*.blood")]
    if customize:
        inputs += list((fixture / "game").rglob("*.blood"))
    inputs += [ROOT / "tools/sack" / name for name in ("profile.blood", "placements_copy.blood", "effects_copy.blood", "surfaces_copy.blood")]
    fingerprint = {str(p.relative_to(fixture) if p.is_relative_to(fixture) else p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    fingerprint["bootstrap-profile"] = "dev" if bootstrap_dev else "release"
    stamp = fixture / "design-save-source.json"
    previous = json.loads(stamp.read_text(encoding="utf-8")) if stamp.exists() else {}
    if fingerprint != previous or not (generated / "engine/platform/level_files.blood").exists():
        subprocess.run(gpu_command([str(sack), "run", "--inspect", *(["--dev"] if bootstrap_dev else []), "--offscreen", "--frames", "2"]), cwd=fixture, env=env, check=True)
        write(stamp, json.dumps(fingerprint, sort_keys=True))
    return generated, pin, env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / ".scratch/design-view-save-proof")
    args = parser.parse_args()
    sack, out = args.sack.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fixture = ROOT / ".scratch/design_view_save"
    generated, pin, env = prepare_engine(sack, fixture)
    for name in ("hopper.blood", "package.blood"):
        target = generated / "hopper" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "examples/hopper" / name, target)
    write(generated / "proof/main.blood", (ROOT / "tools/core/design-save-proof.blood.in").read_text(encoding="utf-8"))
    write(generated / "proof/package.blood", '''Package {
    name: "design_save_proof"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "sack" }, Dep { name: "inspect" }, Dep { name: "worlds" }, Dep { name: "hopper", caps: [.Fs, .Stdio, .Env, .Scheduler] }, Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "math", source: .Blood }]
}
''')
    workspace = (generated / "workspace.blood").read_text(encoding="utf-8")
    pin = re.search(r'toolchain: "(.*?)"', workspace).group(1)
    write(generated / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: ["engine/*", "tools/*", "game", "hopper", "proof"]
}}
''')
    assets = generated / "assets"
    assets.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "examples/hopper/assets/hollow.level", assets / "hollow.level")
    readonly = assets / "readonly.level"
    readonly.write_bytes(b"keep")
    program = generated / "build/design-save-proof.exe"
    subprocess.run(["blood", "build", "design_save_proof.main", "--dev", "-o", str(program)], cwd=generated, env=env, check=True)
    os.chmod(readonly, stat.S_IREAD)
    try:
        subprocess.run([str(program), str(out)], cwd=generated, env=env, check=True)
    finally:
        os.chmod(readonly, stat.S_IWRITE | stat.S_IREAD)
    # This package uses the original, untransformed worlds and sack sources.
    for name in ("hopper.blood", "package.blood"):
        target = fixture / "hopper" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "examples/hopper" / name, target)
    write(fixture / "compat/main.blood", (ROOT / "tools/core/design-save-replay.blood.in").read_text(encoding="utf-8"))
    write(fixture / "compat/package.blood", '''Package {
    name: "design_save_replay"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "sack" }, Dep { name: "hopper", caps: [.Fs, .Stdio, .Env, .Scheduler] }]
}
''')
    write(fixture / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: ["engine/*", "tools/*", "game", "hopper", "compat"]
}}
''')
    replay = fixture / "build/design-save-replay.exe"
    subprocess.run(["blood", "build", "design_save_replay.main", "--dev", "-o", str(replay)], cwd=fixture, env=env, check=True)
    subprocess.run([str(replay), str(out)], cwd=fixture, env=env, check=True)
    compared = subprocess.run(["git", "diff", "--no-index", "--numstat", str(out / "before.level"), str(out / "after.level")], capture_output=True, text=True, encoding="utf-8")
    if compared.returncode != 1 or not compared.stdout.startswith("1\t1\t"):
        raise RuntimeError(f"expected one changed Hopper line: {compared.stdout}{compared.stderr}")
    report = {"compiler": pin, "changed_lines": {"added": 1, "removed": 1}, "hopper_restart": "passed", "undo_after_save": "passed", "readonly_original": "preserved", "external_change": "preserved", "save_copy": "passed", "two_levels": "passed", "ordinary_replay_and_snapshot": "passed", "window": False, "audio": False}
    write(out / "result.json", json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
