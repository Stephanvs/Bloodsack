"""Run one first-command proof with its own empty cache and a pristine project.

Source the pinned toolchain environment. Prepare FIXTURE once with `sack new PATH/first_game`.
Run each case under the usual native test timeout; no window or sound opens.
python tools/sack/first_commands.py SACK CASE FIXTURE OUT [--offline]
CASE is new, run, check, web, pack or shot. OUT must not exist.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import time


def main():
    tool, case, fixture, target = sys.argv[1:5]
    assert case in {"new", "run", "check", "web", "pack", "shot"}
    tool, fixture, target = Path(tool).resolve(), Path(fixture).resolve(), Path(target).resolve()
    target.mkdir(parents=True, exist_ok=False)
    cache = target / "cache"
    cache.mkdir()
    game = target / "first_game"
    if case != "new":
        assert not target.is_relative_to(fixture), "OUT must be outside FIXTURE"
        shutil.copytree(fixture, game, ignore=shutil.ignore_patterns("build", ".blood", ".git", ".scratch"))
    env = {**os.environ, "BLOOD_CACHE_DIR": str(cache)}
    if "--offline" in sys.argv:
        env["BLOOD_OFFLINE"] = "1"
    args = {
        "new": ["new", str(game)],
        "run": ["run", "--offscreen", "--frames", "2"],
        "check": ["check"],
        "web": ["build", "--web"],
        "pack": ["pack"],
        "shot": ["shot", "--png", "first.png"],
    }[case]
    assert not list(cache.iterdir()), "The first command must start with an empty cache"
    began = time.monotonic()
    run = subprocess.run([str(tool), *args], cwd=target if case == "new" else game,
                         env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8")
    seconds = time.monotonic() - began
    (target / "output.txt").write_text(run.stdout, encoding="utf-8")
    result = {"case": case, "args": args, "exit": run.returncode, "wall_s": seconds,
              "offline": "--offline" in sys.argv, "cache_started_empty": True}
    (target / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if "--offline" in sys.argv and case != "new":
        assert run.returncode != 0 and "blood pkg fetch" in run.stdout, run.stdout[-3000:]
    else:
        assert run.returncode == 0, run.stdout[-3000:]
        if case == "new":
            assert (game / "game/game.blood").is_file()
        elif case == "check":
            assert "ok: all is well" in run.stdout
        elif case == "web":
            assert (game / "build/web/first_game/game.wasm").read_bytes().startswith(b"\0asm")
        elif case == "pack":
            suffix = ".exe" if os.name == "nt" else ""
            assert (game / f"build/first_game/first_game{suffix}").is_file()
        elif case == "shot":
            assert (game / "first.png").read_bytes().startswith(b"\x89PNG")
    print(f"PASS first command {case}{' offline' if '--offline' in sys.argv else ''}: {seconds:.2f}s, exit {run.returncode}", flush=True)


if __name__ == "__main__":
    main()
