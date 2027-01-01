#!/usr/bin/env python3
"""Concurrent launch proof: python tools/sack/run_tests.py SACK.

A tiny fake compiler makes real executables whose lifetimes are controlled by
files. No game window, sound, desktop input or long compiler build is needed.
--old-run checks the original blood-run path, which chooses its own executable.
--real-compiler uses the installed compiler for the same minimal native program.
"""
import contextlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil

from progress import CHILD, make_compiler


@contextlib.contextmanager
def held(path):
    """An unrelated reader refuses writes and replacement on Windows."""
    if os.name != "nt":
        yield
        return
    import ctypes as c
    from ctypes import wintypes as w
    k = c.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, c.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
    k.CreateFileW.restype = w.HANDLE
    k.CloseHandle.argtypes = [w.HANDLE]
    handle = k.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x80, None)
    assert handle not in (None, c.c_void_p(-1).value), c.WinError(c.get_last_error())
    try:
        yield
    finally:
        k.CloseHandle(handle)


def main():
    program = str(Path(sys.argv[1]).resolve())
    old = "--old-run" in sys.argv
    real = "--real-compiler" in sys.argv
    roots_only = "--project-roots" in sys.argv
    with tempfile.TemporaryDirectory(prefix="sack-runs-") as temporary:
        root = Path(temporary)
        compiler = Path(shutil.which("blood")) if real else make_compiler(root)
        game = root / "playing with spaces"
        (game / "game").mkdir(parents=True)
        (game / "game/package.blood").write_text('Package { name: "progress_game", caps: [.Fs, .Stdio, .Env, .Clock, .Process] }', encoding="utf-8")
        (game / "workspace.blood").write_text('Workspace { toolchain: "0.0.27", members: ["game"] }', encoding="utf-8")
        source = game / "game/game.blood"
        native_source = CHILD.replace("namespace progress_child", "namespace progress_game").replace("GAME_STARTED", "GAME_STARTED version one")
        source.write_text(native_source if real else "version one", encoding="utf-8")
        library = game / "engine/platform/vendor/sdl3/bin/SDL3.dll"
        library.parent.mkdir(parents=True)
        library.write_bytes(b"first SDL")
        for platform in ("linux-static", "macos-arm64"):
            mock = game / f"engine/platform/vendor/sdl3/{platform}/lib/libSDL3.a"
            mock.parent.mkdir(parents=True)
            mock.write_bytes(b"mock")
        children = []

        def launch(project=None):
            release = root / f"release-{len(children)}"
            args = [program, "run"] + ([] if project is None else [project]) + ["--offscreen", "--hold", str(release)]
            p = subprocess.Popen(args, cwd=game if project is None else root,
                                 env={**os.environ, "BLOOD": str(compiler)}, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True, encoding="utf-8")
            children.append((p, release))
            return p

        def started(p):
            while True:
                line = p.stdout.readline()
                if not line:
                    rest, err = p.communicate(timeout=5)
                    raise AssertionError(f"launch failed with {p.returncode}: {rest}\n{err}")
                assert not line.startswith(("sack:", "ok: built ")), "tool status leaked into the game's stdout"
                if line.startswith("EXE:"):
                    return Path(line[4:].strip())

        def end(*ps):
            for p, release in children:
                if p in ps:
                    release.touch()
            for p in ps:
                out, err = p.communicate(timeout=10)
                assert p.returncode == 0, (p.returncode, out, err)

        try:
            if roots_only:
                for project in [str(game), game.name]:
                    p = launch(project)
                    executable = started(p)
                    assert executable.is_relative_to(game / "build"), "the game built outside its own project"
                    end(p)
                print("runs: absolute and relative project roots with spaces use the target workspace and build folder")
                return
            # Edit and change SDL while the first executable is still loaded.
            first = launch()
            one = started(first)
            source.write_text(native_source.replace("version one", "version two") if real else "version two", encoding="utf-8")
            library.write_bytes(b"second SDL")
            second = launch()
            two = started(second)
            if not old or real:
                assert one != two, "a live executable was reused after an edit"
            if not old:
                assert (one.parent / "SDL3.dll").read_bytes() == b"first SDL"
                assert (two.parent / "SDL3.dll").read_bytes() == b"second SDL"
            end(first, second)

            # No edit; a second player starts while the first is still there.
            first = launch()
            reused = started(first)
            second = launch()
            two = started(second)
            if not old:
                assert reused == one, "a free first slot was not reused"
            if not old or real:
                assert reused != two, "two live games share an executable"
            end(first, second)

            # Two terminals ask at once, before either has built its executable.
            first, second = launch(), launch()
            one, two = started(first), started(second)
            if not old or real:
                assert one != two, "simultaneous launches claimed the same slot"
            end(first, second)

            if not old and os.name == "nt":
                # Files may be held by something that never used our lease.
                for target in (reused, reused.parent / "SDL3.dll"):
                    before = target.read_bytes()
                    with held(target):
                        p = launch()
                        assert started(p) != reused, "a held-open executable or SDL file was replaced"
                        end(p)
                        assert target.read_bytes() == before
                p = launch()
                assert started(p) == reused, "a released file slot was not reused"
                end(p)
            print(f"runs: {'real' if real else 'fake'} compiler; edit, unchanged and simultaneous launches pass" + ("" if old else "; free slots reused; held files and older SDL left intact"))
        finally:
            for p, release in children:
                release.touch()
            for p, _ in children:
                if p.poll() is None:
                    p.communicate(timeout=10)


if __name__ == "__main__":
    main()
