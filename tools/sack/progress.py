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
import time


CHILD = r'''
namespace progress_child

pub fn main() -> u8 needs { std.sys.Fs, std.sys.Stdio, std.sys.Env, std.sys.Clock, std.sys.Process } fails { std.sys.IoError } {
    let args = std.os.args()
    if args.contains("--json") {
        std.sys.Stdio.write_out("{\"ok\":true,\"name\":\"progress_game\",\"source\":{\"kind\":\"workspace\",\"path\":\"game\"}}")?
        return 0
    }
    if !args.is_empty() && args[0] == "build" {
        if std.sys.Env.var("PROGRESS_BUILD_WAIT") is .Some(_) {
            if std.sys.Env.var("PROGRESS_PID_FILE") is .Some(path) { std.sys.write_text(path, "${std.sys.Process.pid()}")? }
            std.sys.Stdio.write_out("PID:${std.sys.Process.pid()}\n")?
            std.sys.Clock.sleep(std.time.millis(10300))
        }
        for i in 0..args.len() {
            if args[i] == "-o" && i + 1 < args.len() {
                std.sys.Fs.make_dir_all(std.path.parent(args[i + 1]) ?? ".")?
                let _ = std.sys.Fs.copy_file_with(std.sys.Process.self_path()?, args[i + 1], std.sys.CopyOptions {})?
            }
        }
        return 0
    }
    if args.contains("--hold") {
        std.sys.Stdio.write_out("GAME_STARTED\n")?
        std.sys.Stdio.write_out("EXE:${std.sys.Process.self_path()?}\n")?
        let release = ""
        for i in 0..args.len() { if args[i] == "--hold" && i + 1 < args.len() { release = args[i + 1].clone() } }
        let began = std.sys.Clock.now()
        while !(std.sys.Fs.exists(release) ?? false) && std.sys.Clock.now() - began < 30_000_000_000 {
            std.sys.Clock.sleep(std.time.millis(10))
        }
        return if std.sys.Fs.exists(release) ?? false { 0 } else { 99 }
    }
    if args.contains("--fake-long") {
        std.sys.Stdio.write_out("GAME_STARTED\n")?
        std.sys.Stdio.write_out("PID:${std.sys.Process.pid()}\n")?
        std.sys.Stdio.write_out("ARGS:${std.json.encode(args)}\n")?
        std.sys.Stdio.write_out("CWD:${std.sys.Fs.resolve(".")?}\n")?
        std.sys.Clock.sleep(std.time.millis(10300))
        return 2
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


def make_compiler(root):
    driver = root / "driver"
    driver.mkdir()
    (driver / "package.blood").write_text('Package { name: "progress_child", caps: [.Fs, .Stdio, .Env, .Clock, .Process] }', encoding="utf-8")
    (driver / "workspace.blood").write_text('Workspace { toolchain: "0.0.30", members: ["."] }', encoding="utf-8")
    (driver / "child.blood").write_text(CHILD, encoding="utf-8")
    compiler = root / ("child.exe" if os.name == "nt" else "child")
    subprocess.run(["blood", "build", "progress_child.main", "--dev", "-o", str(compiler)], cwd=driver, check=True, timeout=60)
    return compiler


def interrupt_game(program, compiler, root, building=False):
    """Send Ctrl+C to a private hidden console, without desktop input."""
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    startup = subprocess.STARTUPINFO()
    startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    env = {**os.environ, "BLOOD": str(compiler)}
    if building:
        env["PROGRESS_BUILD_WAIT"] = "1"
        env["PROGRESS_PID_FILE"] = str(root / "building.pid")
    game = subprocess.Popen([program, "run", "--offscreen", "--fake-long"], cwd=root,
                            env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, creationflags=subprocess.CREATE_NEW_CONSOLE,
                            startupinfo=startup)
    pid = None
    child = None
    try:
        if building:
            path = root / "building.pid"
            deadline = time.monotonic() + 8
            while not path.exists() and time.monotonic() < deadline:
                assert game.poll() is None, "compiler ended before the interrupt test"
                time.sleep(0.01)
            assert path.exists(), "compiler never reached its interrupt gate"
            pid = int(path.read_text(encoding="utf-8"))
        else:
            while True:
                line = game.stdout.readline()
                assert line, "game ended before the interrupt test"
                if line.startswith("PID:"):
                    pid = int(line[4:])
                    break
        child = k.OpenProcess(0x100001, False, pid)
        k.FreeConsole()
        assert k.AttachConsole(game.pid), ctypes.WinError(ctypes.get_last_error())
        try:
            assert k.SetConsoleCtrlHandler(None, True)
            assert k.GenerateConsoleCtrlEvent(0, 0), ctypes.WinError(ctypes.get_last_error())
            time.sleep(0.2)
        finally:
            k.FreeConsole()
            k.SetConsoleCtrlHandler(None, False)
        game.wait(timeout=5)
        if building:
            assert "GAME_STARTED" not in game.stdout.read(), "interrupt test reached the game instead of the compiler"
        if child:
            assert k.WaitForSingleObject(child, 0) == 0, "Ctrl+C left the child running"
    finally:
        if child:
            if k.WaitForSingleObject(child, 0) != 0:
                k.TerminateProcess(child, 99)
                k.WaitForSingleObject(child, 5000)
            k.CloseHandle(child)
        if game.poll() is None:
            game.kill()
            game.wait(timeout=5)


def main():
    program = str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory(prefix="sack-progress-") as folder:
        root = Path(folder)
        compiler = make_compiler(root)
        (root / "game").mkdir()
        (root / "game/package.blood").write_text('Package { name: "progress_game" }', encoding="utf-8")
        log = root / "build/sack-progress.log"
        quick = run(program, compiler, root, "test", False)
        assert quick.returncode == 0, quick.stderr[-1000:]
        assert "so far" not in quick.stderr and not log.exists(), "quick commands must stay quiet"
        for command in (() if "--game-only" in sys.argv else ("test", "check")):
            before = log.read_text(encoding="utf-8") if log.exists() else ""
            slow = run(program, compiler, root, command, True)
            assert slow.returncode == 1, slow.stderr[-1000:]
            assert "OUT:" + "x" * 131072 in slow.stdout, "stdout was lost or deadlocked"
            combined = slow.stdout + slow.stderr
            assert "ERR:" + "y" * 131072 in combined, "stderr was lost or deadlocked"
            assert "10 s so far" in slow.stderr, "long command was silent"
            assert "sack: finished" in slow.stderr, "long command has no final status"
            assert log.exists(), "long command has no persistent log"
            saved = log.read_text(encoding="utf-8")
            assert saved.startswith(before), "a later step replaced the log"
            assert "so far" in saved[len(before):] and "sack: finished" in saved[len(before):]
            assert "s so far" not in slow.stdout, "progress polluted captured stdout"
        # A long game must not create build progress after its quick build.
        playing = root / "playing"
        (playing / "game").mkdir(parents=True)
        (playing / "game/package.blood").write_text('Package { name: "progress_game" }', encoding="utf-8")
        (playing / "engine/platform/vendor/sdl3/bin").mkdir(parents=True)
        (playing / "engine/platform/vendor/sdl3/bin/SDL3.dll").write_bytes(b"mock")
        game = subprocess.run([program, "run", "--offscreen", "--fake-long", "--saves", "path with spaces.json"], cwd=playing,
                              env={**os.environ, "BLOOD": str(compiler)}, capture_output=True, text=True, timeout=35)
        assert game.returncode == 2, game.stderr
        assert "GAME_STARTED" in game.stdout and '"path with spaces.json"' in game.stdout, game.stdout
        assert f"CWD:{playing}" in game.stdout, game.stdout
        assert not (playing / "build/sack-progress.log").exists(), "sack reported progress while the game was playing"
        assert "so far" not in game.stderr and "sack: finished" not in game.stderr, game.stderr
        assert "sack: starting your game" in game.stderr and "sack:" not in game.stdout, game.stderr
        interrupt_game(program, compiler, playing)
        interrupt_game(program, compiler, playing, building=True)
        print("progress: quick commands quiet; both pipes drained; failures and append log preserved; long game quiet; arguments, cwd, exit 2 and build/game Ctrl+C intact")


if __name__ == "__main__":
    main()
