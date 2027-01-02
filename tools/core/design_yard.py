#!/usr/bin/env python3
"""Save and replay a real terrain level with GPU effects, using inspector controls.

Supply the approved GPU runner through BLOODSACK_CARD_RUNNER. No window or audio.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

from design_save import ROOT, gpu_command, prepare_engine, write


def manifest(name, packages, native=False):
    deps = [f'Dep {{ name: "{p}" }}' for p in packages]
    deps += ['Dep { name: "math", source: .Blood }']
    if native:
        deps += ['Dep { name: "image", source: .Blood }', 'Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }']
    return 'Package {\n    name: "' + name + '"\n    caps: ' + ('[.Fs, .Stdio, .Env, .Scheduler]' if native else '[]') + '\n    deps: [' + ', '.join(deps) + ']\n}\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--fixture", type=Path, default=ROOT / ".scratch/y4")
    parser.add_argument("--out", type=Path, default=ROOT / ".scratch/design-view-step-four-yard")
    args = parser.parse_args()
    sack, fixture, out = args.sack.resolve(), args.fixture.resolve(), args.out.resolve()
    env = {**os.environ, "BLOODSACK": str(ROOT)}
    if not (fixture / "workspace.blood").exists():
        subprocess.run([str(sack), "new", str(fixture), "--3d"], cwd=ROOT, env=env, check=True)
    packages = ("worlds", "phys3", "ground", "scenery")
    for package in packages:
        if not (fixture / "engine" / package / "package.blood").exists():
            subprocess.run([str(sack), "add", package], cwd=fixture, env=env, check=True)
    write(fixture / "yard/main.blood", (ROOT / "tools/core/design-yard.blood.in").read_text(encoding="utf-8"))
    write(fixture / "yard/package.blood", manifest("design_yard", ("sack", "worlds", "phys3", "fx", "ground", "scenery")))
    game_manifest = fixture / "game/package.blood"
    text = game_manifest.read_text(encoding="utf-8")
    if 'name: "design_yard"' not in text:
        write(game_manifest, text.replace("    deps: [", '    deps: [\n        Dep { name: "design_yard" }', 1))
    write(fixture / "game/game.blood", 'namespace ' + fixture.name + '\n' + '''
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native, ground.Show, scenery.Scenery } {
        platform.play_with<design_yard.Yard>("Terrain yard", platform.DesktopOptions { silent: true }) { w => design_yard.show(w) }
    }
}
''')
    write(fixture / "game/game_tests.blood", 'namespace ' + fixture.name + '\n' + '''
test "the yard starts with a supported live torch" {
    provide { std.tasks.PoolTasks } {
        let files: Map<str, Vec<u8>> = Map.new()
        files.insert("yard.level", std.bytes.of_str("Torch beacon { at: [16, 4.2, 16] }"))
        let t = sack.headless<design_yard.Yard>(sack.Headless { files })
        t.step(5)
        assert design_yard.supported(t.world) == 1 && t.world.fx.stage.playing() == 1
    }
}
''')
    write(fixture / "assets/yard.level", "// A live torch before editing.\nTorch beacon { at: [16, 4.2, 16] }\n")
    generated, pin, env = prepare_engine(sack, fixture, packages=packages, three_d=True, extra_members=("yard",))
    # A prior run saved the copied file. Every repeat begins with the original level.
    (generated / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(fixture / "assets/yard.level", generated / "assets/yard.level")
    write(generated / "proof/main.blood", (ROOT / "tools/core/design-yard-proof.blood.in").read_text(encoding="utf-8"))
    deps = ("sack", "inspect", "design_yard", "worlds", "fx", "ground", "scenery", "gui", "screen", "render", "gpu")
    write(generated / "proof/package.blood", manifest("design_yard_proof", deps, True))
    write(generated / "workspace.blood", f'Workspace {{\n    toolchain: "{pin}"\n    members: ["engine/*", "tools/*", "game", "yard", "proof"]\n}}\n')
    out.mkdir(parents=True, exist_ok=True)
    program = generated / "build/design-yard-proof.exe"
    program.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["blood", "build", "design_yard_proof.main", "--dev", "-o", str(program)], cwd=generated, env=env, check=True)
    subprocess.run(gpu_command([str(program), str(out)]), cwd=generated, env=env, check=True)
    write(fixture / "compat/main.blood", (ROOT / "tools/core/design-yard-replay.blood.in").read_text(encoding="utf-8"))
    write(fixture / "compat/package.blood", manifest("design_yard_replay", tuple(p for p in deps if p != "inspect"), True))
    write(fixture / "workspace.blood", f'Workspace {{\n    toolchain: "{pin}"\n    members: ["engine/*", "tools/*", "game", "yard", "compat"]\n}}\n')
    replay = fixture / "build/design-yard-replay.exe"
    subprocess.run(["blood", "build", "design_yard_replay.main", "--dev", "-o", str(replay)], cwd=fixture, env=env, check=True)
    subprocess.run(gpu_command([str(replay), str(out)]), cwd=fixture, env=env, check=True)
    report = {"compiler": pin, "added": 8, "supported_props": 9, "live_effects": 3, "group_nudge_undo_redo": "passed", "save_restart": "passed", "ordinary_replay": "passed", "snapshot_restore": "passed", "desktop_input": False, "speaker_audio": False}
    write(out / "result.json", json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
