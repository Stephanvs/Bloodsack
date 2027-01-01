#!/usr/bin/env python3
"""Usage: python tools/core/design_view.py SACK [--out DIR] [--prepare-only]

Prepare an isolated game copy, then capture native offscreen inspector pictures
over Hopper, the guide's yard, and two player views. It opens no game window and
never runs audio. The output folder and compiler data are retained for reuse.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def prepare(sack, workspace):
    if not (workspace / "workspace.blood").exists():
        subprocess.run([str(sack), "new", str(workspace), "--3d"], cwd=ROOT,
                       env={**os.environ, "BLOODSACK": str(ROOT)}, check=True)
    pin = re.search(r'toolchain: "(.*?)"', (ROOT / "workspace.blood").read_text(encoding="utf-8")).group(1)
    write(workspace / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: ["engine/*", "tools/*", "game"]
}}
''')
    for package in ("worlds", "phys2", "phys3"):
        if not (workspace / "engine" / package / "package.blood").exists():
            subprocess.run([str(sack), "add", package], cwd=workspace,
                           env={**os.environ, "BLOODSACK": str(ROOT)}, check=True)
    for source in (ROOT / "engine/inspect").glob("*.blood"):
        if not source.name.endswith("_tests.blood"):
            shutil.copyfile(source, workspace / "engine/inspect" / source.name)
    hopper = workspace / "hopper"
    write(hopper / "hopper.blood", (ROOT / "examples/hopper/hopper.blood").read_text(encoding="utf-8"))
    write(hopper / "package.blood", '''Package {
    name: "hopper"
    caps: []
    deps: [Dep { name: "sack" }, Dep { name: "worlds" }, Dep { name: "phys2" }, Dep { name: "pages" }, Dep { name: "gui" }, Dep { name: "math", source: .Blood }]
}
''')
    guide = (ROOT / "docs/guide.md").read_text(encoding="utf-8")
    found = re.search(r"<!-- program: yard -->\s*```blood\n(.*?)\n```", guide, re.S)
    if found is None:
        raise RuntimeError("the guide's yard program is missing")
    source = found.group(1).split('\ntest "', 1)[0] + "\n"
    write(workspace / "yard/yard.blood", source)
    write(workspace / "yard/package.blood", '''Package {
    name: "guide_yard"
    caps: []
    deps: [Dep { name: "sack" }, Dep { name: "phys3" }, Dep { name: "math", source: .Blood }]
}
''')
    write(workspace / "capture/main.blood", (ROOT / "tools/core/design-view-pictures.blood.in").read_text(encoding="utf-8"))
    write(workspace / "capture/package.blood", '''Package {
    name: "placement_pictures"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "sack" }, Dep { name: "inspect" }, Dep { name: "hopper" }, Dep { name: "guide_yard" }, Dep { name: "gui" }, Dep { name: "screen" }, Dep { name: "render" }, Dep { name: "gpu" }, Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "math", source: .Blood }, Dep { name: "image", source: .Blood }]
}
''')
    write(workspace / "workspace.blood", f'''Workspace {{
    toolchain: "{pin}"
    members: ["engine/*", "tools/*", "game", "hopper", "yard", "capture"]
}}
''')
    (workspace / "assets").mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "examples/hopper/assets/hollow.level", workspace / "assets/hollow.level")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sack", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / ".scratch/design-view-pictures")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    workspace = ROOT / ".scratch/design_view_capture"
    prepare(args.sack.resolve(), workspace)
    if args.prepare_only:
        print(f"prepared {workspace}")
        return
    program = workspace / "build/design-view-capture.exe"
    subprocess.run(["blood", "build", "placement_pictures.main", "--dev", "-o", str(program)], cwd=workspace, check=True)
    subprocess.run([str(program), str(output)], cwd=workspace, check=True)
    for name in ("hopper.png", "yard.png", "two-players.png"):
        if not (output / name).is_file():
            raise RuntimeError(f"missing picture {name}")
        print(output / name)


if __name__ == "__main__":
    main()
