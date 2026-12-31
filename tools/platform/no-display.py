"""Check automatic offscreen startup and explicit driver precedence on Linux.

python3 tools/platform/no-display.py /absolute/pictures/cube
Use the cube executable that tools/platform/games.py builds. Needs no display.
"""
import os
from pathlib import Path
import subprocess
import sys


def check(cube):
    env = dict(os.environ, SDL_AUDIO_DRIVER="dummy")
    for key in ("DISPLAY", "WAYLAND_DISPLAY", "SDL_VIDEO_DRIVER", "SDL_VIDEODRIVER"):
        env.pop(key, None)
    missing = "bloodsack_missing_driver"
    cases = (
        ("automatic offscreen", {}, True, 0, "2 frames"),
        ("visible run names --offscreen", {}, False, 1, "--offscreen"),
        ("SDL_VIDEO_DRIVER is preserved", {"SDL_VIDEO_DRIVER": missing}, True, 1, missing),
        ("legacy SDL_VIDEODRIVER is preserved", {"SDL_VIDEODRIVER": missing}, True, 1, missing),
        ("SDL_VIDEO_DRIVER precedes the legacy spelling", {"SDL_VIDEO_DRIVER": "offscreen", "SDL_VIDEODRIVER": missing}, True, 0, "2 frames"),
        ("legacy offscreen still works", {"SDL_VIDEODRIVER": "offscreen"}, True, 0, "2 frames"),
    )
    for name, choices, hidden, code, message in cases:
        args = [str(cube), "--frames", "2", "--size", "64x64"]
        if hidden:
            args.append("--offscreen")
        run = subprocess.run(args, env={**env, **choices}, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, timeout=30)
        if run.returncode != code or message not in run.stdout:
            raise ValueError(f"{name}: expected exit {code} and {message!r}, got {run.returncode}:\n{run.stdout}")
        print(f"PASS {name}", flush=True)


if __name__ == "__main__":
    if not sys.platform.startswith("linux") or len(sys.argv) != 2:
        sys.exit(__doc__)
    check(Path(sys.argv[1]).resolve())
