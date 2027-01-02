#!/usr/bin/env python3
"""Prove ordinary sculpting in sack new --3d's yard, without desktop input or sound."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from design_save import ROOT, gpu_command, prepare_engine, write


def customize(fixture):
    source = fixture / "game/game.blood"
    original = fixture / "starter-game.blood.txt"
    if not original.exists():
        shutil.copyfile(source, original)
    text = original.read_text(encoding="utf-8")
    text = text.replace("pub struct World {", """pub struct World {
    pub terrain: sack.Store<worlds.Terrain> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
    pub rolling: Option<sack.Id> = .None""")
    text = text.replace("let w = World { front }", """let w = World { front }
    let land = w.ids.spawn()
    let t = worlds.Terrain.with_edits(32, 0.5, "yard.edits")
    t.materials = [worlds.Material { name: "grass" }, worlds.Material { name: "path", weight: 0.0 }]
    w.terrain.add(land, move t)
    w.transform.add(land, sack.Transform3.at(math.Vec3.new(-8.0, 0.0, -8.0)))
    let ball = w.ids.spawn()
    w.rolling = .Some(ball)
    w.transform.add(ball, sack.Transform3.at(math.Vec3.new(3.9, 3.2, -1.0)))
    w.mesh.add(ball, sack.Mesh { model: sack.BALL, color: sack.Color.rgb(1.0, 0.35, 0.06), stretch: math.Vec3.splat(0.6) })
    w.phys.body.add(ball, phys3.Body {})
    w.phys.collider.add(ball, phys3.Collider.of(phys3.Shape.ball(0.3)))""")
    text = text.replace("System_for_steer(mut w, mut cx)", """w.phys.stand_on(w.terrain, w.transform)
        phys3.step(mut w.phys, mut w.transform, mut cx)
        System_for_steer(mut w, mut cx)""")
    text = text.replace("sack.draw_meshes(mut cx, w.transform, w.mesh)", """sack.draw_meshes(mut cx, w.transform, w.mesh)
        // The house follows the tool-authored flat site, without writing the ground.
        let base = yard_height(w, -2.0, 1.0)
        cx.scene.model(sack.BOX, sack.Transform3.at(math.Vec3.new(-2.0, base + 0.5, 1.0)), stretch: math.Vec3.new(1.5, 1.0, 1.2), color: sack.Color.rgb(0.75, 0.55, 0.3))
        cx.scene.model(sack.BOX, sack.Transform3.at(math.Vec3.new(-2.0, base + 1.08, 1.0)), stretch: math.Vec3.new(1.8, 0.2, 1.5), color: sack.Color.rgb(0.34, 0.09, 0.05))""")
    text = "\n".join(line for line in text.splitlines() if "scene.model(sack.BOX, sack.Transform3.at(math.Vec3.new(0.0, -0.5" not in line)
    text += """
/// Height used only to place the house and point the proof's brush at the current surface.
pub fn yard_height(w: World, x: f32, z: f32) -> f32 {
    let e = w.terrain.entities()[0]
    let t = w.terrain.get(e) ?? { return 0.0 }
    t.height(x + 8.0, z + 8.0) ?? 0.0
}
/// The same two plain materials in stopped and ordinary pictures.
pub fn yard_style() -> ground.Style {
    ground.Style { layers: [ground.Layer { color: sack.Color.rgb(0.18, 0.32, 0.09) }, ground.Layer { color: sack.Color.rgb(0.58, 0.38, 0.14) }] }
}
"""
    text = text.replace("platform.Native, screen.Screen", "platform.Native, screen.Screen, ground.Show")
    text = text.replace("screen.show(w.front.ui) }", "screen.show(w.front.ui); ground.show(w.terrain, w.transform, design_view_sculpt.yard_style()) }")
    write(source, text)
    # Older retained fixtures may contain the proof's former separate entry point.
    if (fixture / "game/main.blood").exists():
        write(fixture / "game/main.blood", "")
    package = fixture / "game/package.blood"
    manifest = package.read_text(encoding="utf-8")
    if 'name: "ground"' not in manifest:
        manifest = manifest.replace("deps: [", 'deps: [Dep { name: "ground", allow_ffi: true }, Dep { name: "worlds" }, Dep { name: "phys3" }, ')
    write(package, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--bench", action="store_true")
    parser.add_argument("--prepared", action="store_true", help="reuse an already generated inspector copy")
    parser.add_argument("--out", type=Path, default=ROOT / ".scratch/design-view-sculpt-proof")
    args = parser.parse_args()
    fixture = ROOT / ".scratch/design_view_sculpt"
    if args.prepared:
        generated = fixture / "build/.inspect" / fixture.name
        pin = re.search(r'toolchain: "(.*?)"', (fixture / "workspace.blood").read_text(encoding="utf-8")).group(1)
        env = {**os.environ, "BLOODSACK": str(ROOT)}
    else:
        generated, pin, env = prepare_engine(args.sack.resolve(), fixture, packages=("worlds", "phys3", "ground"), three_d=True, customize=customize)
    if args.prepare:
        print(generated)
        return
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (generated / "assets").mkdir(exist_ok=True)
    if args.bench:
        write(generated / "bench/main.blood", (ROOT / "tools/core/design-sculpt-bench.blood.in").read_text(encoding="utf-8"))
        write(generated / "bench/package.blood", '''Package {
    name: "design_sculpt_bench"
    caps: [.Fs, .Stdio, .Env, .Scheduler, .Clock]
    deps: [Dep { name: "sack" }, Dep { name: "inspect" }, Dep { name: "worlds" }, Dep { name: "math", source: .Blood }]
}
''')
        write(generated / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: ["engine/*", "tools/*", "game", "bench"]
}}
''')
        program = generated / "build/design-sculpt-bench.exe"
        subprocess.run(["blood", "build", "design_sculpt_bench.main", "-o", str(program)], cwd=generated, env=env, check=True)
        subprocess.run([str(program), str(out / "largest.csv")], cwd=generated, env=env, check=True)
        return
    write(generated / "proof/main.blood", (ROOT / "tools/core/design-sculpt-proof.blood.in").read_text(encoding="utf-8"))
    host_case = (ROOT / "engine/platform/level_files_tests.blood.in").read_text(encoding="utf-8").split('test "level Save')[0]
    host_case = host_case.replace('test "ground edits Create is exclusive and later Save compares exact original bytes"', 'pub fn sculpt_file_proof() needs { std.sys.Fs, std.sys.Env } fails { std.sys.IoError }')
    host_case = host_case.replace("namespace platform", "namespace design_sculpt_proof").replace("level_file_in(", "platform.level_file_in(")
    write(generated / "proof/host.blood", host_case)
    (generated / "engine/platform/sculpt_file_proof.blood").unlink(missing_ok=True)
    write(generated / "proof/package.blood", '''Package {
    name: "design_sculpt_proof"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "sack" }, Dep { name: "inspect" }, Dep { name: "design_view_sculpt", allow_ffi: true, caps: [.Fs, .Stdio, .Env, .Scheduler] }, Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "ground", allow_ffi: true }, Dep { name: "render", allow_ffi: true }, Dep { name: "gpu", allow_ffi: true }, Dep { name: "screen", allow_ffi: true }, Dep { name: "image", source: .Blood }, Dep { name: "math", source: .Blood }]
}
''')
    write(generated / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: ["engine/*", "tools/*", "game", "proof"]
}}
''')
    program = generated / "build/design-sculpt-proof.exe"
    subprocess.run(["blood", "build", "design_sculpt_proof.main", "--dev", "-o", str(program)], cwd=generated, env=env, check=True)
    subprocess.run(gpu_command([str(program), str(out)]), cwd=generated, env=env, check=True)
    shutil.copyfile(generated / "assets/yard.edits", fixture / "assets/yard.edits")
    write(fixture / "compat/main.blood", (ROOT / "tools/core/design-sculpt-replay.blood.in").read_text(encoding="utf-8"))
    write(fixture / "compat/package.blood", '''Package {
    name: "design_sculpt_replay"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "sack" }, Dep { name: "design_view_sculpt", allow_ffi: true, caps: [.Fs, .Stdio, .Env, .Scheduler] }]
}
''')
    write(fixture / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: ["engine/*", "tools/*", "game", "compat"]
}}
''')
    replay = fixture / "build/design-sculpt-replay.exe"
    subprocess.run(["blood", "build", "design_sculpt_replay.main", "--dev", "-o", str(replay)], cwd=fixture, env=env, check=True)
    subprocess.run([str(replay), str(out)], cwd=fixture, env=env, check=True)
    # The game is the binary root again; the compatibility witness depended on it as a library.
    write(fixture / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: ["engine/*", "tools/*", "game"]
}}
''')
    ordinary = fixture / "build/design-sculpt-ordinary.exe"
    subprocess.run(["blood", "build", "design_view_sculpt.main", "--dev", "-o", str(ordinary)], cwd=fixture, env=env, check=True)
    subprocess.run(gpu_command([str(ordinary), "--offscreen", "--hand", str(out / "compatibility.txt"), "--frames", "90", "--png", str(out / "desktop.png"), "--problems"]), cwd=fixture, env=env, check=True)
    print(json.dumps({"compiler": pin, "starter": "sack new --3d", "out": str(out)}))


if __name__ == "__main__":
    main()
