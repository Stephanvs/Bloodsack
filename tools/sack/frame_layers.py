"""Prove check/build name a removed frame service before invoking the compiler.

python tools/sack/frame_layers.py SACK
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile


def main():
    tool = str(Path(sys.argv[1]).resolve())
    scratch = Path(os.environ.get("TMPDIR") or Path(__file__).resolve().parents[2] / ".scratch")
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sack-frame-migration-", dir=scratch) as temp:
        folder = Path(temp)
        (folder / "workspace.blood").write_text('Workspace { toolchain: "0.0.27", members: ["."] }', encoding="utf-8")
        (folder / "package.blood").write_text('Package { name: "old_frame", entry: "old_frame.main" }', encoding="utf-8")
        (folder / "old.blood").write_text('namespace old_frame\npub layer Old: render.Prepares needs { render.Prepares } {}\n', encoding="utf-8")
        env = {**os.environ, "BLOOD": str(folder / "compiler-must-not-run.exe")}
        for args in [("check", "."), ("build", ".", "--web")]:
            run = subprocess.run([tool, *args], cwd=folder, env=env, capture_output=True, text=True, encoding="utf-8", timeout=10)
            answer = run.stdout + run.stderr
            assert run.returncode == 1, (args, run.returncode, answer)
            assert "old.blood uses removed service `render.Prepares`" in answer, answer
            assert "one `render.Passes`" in answer and "`..`" in answer, answer
    print("PASS frame migration: check and build name the file and repair before starting Blood")


if __name__ == "__main__":
    main()
