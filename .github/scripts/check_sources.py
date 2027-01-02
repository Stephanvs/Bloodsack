"""Cheap source checks previously performed only while joining a swarm round."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
# These are host-driven browser probes, not playable example games. Their real-host
# coverage is outside this guard; do not silently treat it as a replay test.
HOST_PROBES = {
    "web_checkpoint_check": "host-driven checkpoint probe; no headless replay coverage is claimed",
    "web_touch_check": "host-driven touch probe; no headless replay coverage is claimed",
}
GAME = re.compile(r"^impl (?:sack\.)?Game for", re.M)
CONFLICT = re.compile(r"^(?:<<<<<<< |>>>>>>> )", re.M)


def problems(root):
    wrong = []
    for folder in ("docs", "engine", "examples", "tools"):
        for path in (root / folder).rglob("*"):
            if not path.is_file() or path.suffix not in (".md", ".blood", ".mjs"):
                continue
            if CONFLICT.search(path.read_text(encoding="utf-8")):
                wrong.append(f"{path.relative_to(root).as_posix()}: unresolved merge marker")
    for folder in sorted((root / "examples").glob("*")):
        if not (folder / "package.blood").is_file():
            continue
        sources = list(folder.rglob("*.blood"))
        if not any(GAME.search(path.read_text(encoding="utf-8")) for path in sources):
            continue
        if folder.name in HOST_PROBES:
            continue
        tests = (path for path in sources if path.name.endswith("_tests.blood"))
        if not any(re.search(r"try_game<|headless<", path.read_text(encoding="utf-8")) for path in tests):
            wrong.append(f"{folder.relative_to(root).as_posix()}: game needs a try_game or headless replay test")
    return wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    root = args.root.resolve()
    wrong = problems(root)
    for message in wrong:
        print("RED " + message)
    for name, reason in HOST_PROBES.items():
        if (root / "examples" / name).is_dir():
            print(f"Not a replay test: examples/{name}: {reason}")
    if not wrong:
        print("PASS source guards: no merge markers; ordinary example games have replay witnesses")
    return int(bool(wrong))


if __name__ == "__main__":
    raise SystemExit(main())
