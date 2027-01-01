#!/usr/bin/env python3
"""Exercise sack's progress with a fake compiler: python tools/sack/progress.py SACK.

Builds one tiny fake compiler, with no window or sound. Each child has a 35-second deadline. Large writes
to both pipes catch a wait loop that forgets to drain captured compiler output.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


CHILD = r'''
namespace progress_child

pub fn main() -> u8 needs { std.sys.Stdio, std.sys.Env, std.sys.Clock } fails { std.sys.IoError } {
    let args = std.os.args()
    if args.contains("--json") {
        std.sys.Stdio.write_out("{\"ok\":true,\"name\":\"progress_game\",\"source\":{\"kind\":\"workspace\",\"path\":\"game\"}}")?
        return 0
    }
    let out = std.bytes.Bytes.new()
    out.push_str("OUT:")
    for _ in 0..131072 { out.push_byte('x') }
    std.sys.Stdio.write_out(out.view_of())?
    let err = std.bytes.Bytes.new()
    err.push_str("ERR:")
    for _ in 0..131072 { err.push_byte('y') }
    std.sys.Stdio.write_err_bytes(err.view_of())?
    let slow = std.sys.Env.var("PROGRESS_SLOW") is .Some(_)
    if slow { std.sys.Clock.sleep(std.time.millis(10300)) }
    if slow { 1 } else { 0 }
}
'''


def run(program, compiler, root, command, slow):
    env = {**os.environ, "BLOOD": str(compiler)}
    if slow:
        env["PROGRESS_SLOW"] = "1"
    return subprocess.run(
        [program, command], cwd=root, env=env,
        capture_output=True, text=True, encoding="utf-8", timeout=35,
    )


def main():
    program = str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory(prefix="sack-progress-") as folder:
        root = Path(folder)
        driver = root / "driver"
        driver.mkdir()
        (driver / "package.blood").write_text('Package { name: "progress_child", caps: [.Stdio, .Env, .Clock] }', encoding="utf-8")
        (driver / "workspace.blood").write_text('Workspace { toolchain: "0.0.27", members: ["."] }', encoding="utf-8")
        child = driver / "child.blood"
        child.write_text(CHILD, encoding="utf-8")
        compiler = root / ("child.exe" if os.name == "nt" else "child")
        subprocess.run(["blood", "build", "progress_child.main", "--dev", "-o", str(compiler)], cwd=driver, check=True, timeout=60)
        (root / "game").mkdir()
        (root / "game/package.blood").write_text('Package { name: "progress_game" }', encoding="utf-8")
        log = root / "build/sack-progress.log"
        quick = run(program, compiler, root, "test", False)
        assert quick.returncode == 0, quick.stderr[-1000:]
        assert "sack: running" not in quick.stderr and not log.exists(), "quick commands must stay quiet"
        for command in ("test", "check"):
            before = log.read_text(encoding="utf-8") if log.exists() else ""
            slow = run(program, compiler, root, command, True)
            assert slow.returncode == 1, slow.stderr[-1000:]
            assert "OUT:" + "x" * 131072 in slow.stdout, "stdout was lost or deadlocked"
            combined = slow.stdout + slow.stderr
            assert "ERR:" + "y" * 131072 in combined, "stderr was lost or deadlocked"
            assert "sack: running" in slow.stderr and "10s elapsed" in slow.stderr, "long command was silent"
            assert "sack: finished" in slow.stderr, "long command has no final status"
            assert log.exists(), "long command has no persistent log"
            saved = log.read_text(encoding="utf-8")
            assert saved.startswith(before), "a later step replaced the log"
            assert "sack: running" in saved[len(before):] and "sack: finished" in saved[len(before):]
            assert "sack: running" not in slow.stdout, "progress polluted captured stdout"
        print("progress: quick commands quiet; inherited and captured pipes drained; failures and append log preserved")


if __name__ == "__main__":
    main()
