#!/usr/bin/env python3
"""Real-copy engine update proof: python tools/core/update.py SACK OLD_COMMIT.

Exports the real older commit locally, builds its tool once, and makes actual old
projects. No window, network, GPU, game build or full repository check is used.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]


def run(program, folder, *words, home=None, ok=0):
    result = subprocess.run([str(program), *map(str, words)], cwd=folder,
                            env={**os.environ, "BLOODSACK": str(home or ROOT)},
                            capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == ok, (words, result.returncode, result.stdout, result.stderr)
    return result.stdout + result.stderr


def authored(folder):
    paths = [*folder.joinpath("game").rglob("*"), *folder.joinpath("assets").rglob("*"),
             folder / ".gitignore", folder / "save.dat"]
    return {str(p.relative_to(folder)): p.read_bytes() for p in paths if p.is_file()}


def assert_transaction(folder, backup, side):
    job = json.loads((folder / backup / "transaction.json").read_text())
    for file in job["files"]:
        target = folder / file["path"]
        if file[side] is None:
            assert not target.exists(), file["path"]
        else:
            assert target.read_bytes() == (folder / backup / side / file["path"]).read_bytes(), file["path"]


def main():
    program = Path(sys.argv[1]).resolve()
    old_commit = sys.argv[2]
    with tempfile.TemporaryDirectory(prefix="engine-update-") as temporary:
        temporary = Path(temporary)
        old = temporary / "old-engine"
        old.mkdir()
        archive = temporary / "old.tar"
        with archive.open("wb") as output:
            subprocess.run(["git", "archive", old_commit, "engine", "tools/sack", "tools/platform", "docs",
                            "workspace.blood", "package.lock", "THIRD_PARTY.md"], cwd=ROOT, stdout=output, check=True)
        with tarfile.open(archive) as source:
            source.extractall(old, filter="data")
        old_tool = old / ("sack-old.exe" if os.name == "nt" else "sack-old")
        build = subprocess.run(["blood", "build", "sack_tool.main", "-o", str(old_tool)], cwd=old,
                               capture_output=True, text=True, encoding="utf-8")
        assert build.returncode == 0, build.stdout + build.stderr

        def project(name):
            run(old_tool, temporary, "new", name, home=old)
            folder = temporary / name
            (folder / "save.dat").write_bytes(b"authored save stays")
            # A real older copy has no new receipt. It refuses to guess its baseline.
            text = run(program, folder, "update", "--from", ROOT, ok=1)
            assert "--record --from ENGINE" in text
            run(program, folder, "update", "--record", "--from", old)
            return folder

        folder = project("plain")
        protected = authored(folder)
        receipt = (folder / ".sack-engine.json").read_bytes()
        before = {p: (folder / p).read_bytes() for p in (f["path"] for f in json.loads(receipt)["files"])}
        text = run(program, folder, "update", "--from", ROOT, "--dry-run")
        assert "No files changed." in text and not (folder / "build").exists()
        assert (folder / ".sack-engine.json").read_bytes() == receipt
        assert all((folder / p).read_bytes() == data for p, data in before.items())
        text = run(program, folder, "update", "--from", ROOT)
        assert "then run sack check" in text and "sack update --undo" in text
        backup = (folder / "build/engine-update-last").read_text().strip()
        assert_transaction(folder, backup, "after")
        assert authored(folder) == protected
        run(program, folder, "update", "--undo")
        assert_transaction(folder, backup, "before")
        assert authored(folder) == protected
        print("update: real unchanged older project updates, dry-runs without writes, and undoes exactly", flush=True)

        unchanged = next(p.relative_to(old) for p in (old / "engine/sack").glob("*.blood")
                         if not p.name.endswith("_tests.blood") and p.name != "package.blood"
                         and (ROOT / p.relative_to(old)).read_bytes() == p.read_bytes())
        folder = project("local")
        local = folder / unchanged
        local.write_bytes(local.read_bytes() + b"\n// author-only change\n")
        mine = local.read_bytes()
        changed = Path("engine/inspect/sculpting.blood")
        (folder / changed).write_bytes((folder / changed).read_bytes() + b"\n// overlapping author change\n")
        overlap = (folder / changed).read_bytes()
        protected = authored(folder)
        text = run(program, folder, "update", "--from", ROOT, ok=1)
        assert "new engine changed too" in text and not (folder / "build").exists()
        assert local.read_bytes() == mine and (folder / changed).read_bytes() == overlap
        text = run(program, folder, "update", "--from", ROOT, "--keep-mine")
        assert "only you changed it" in text
        assert local.read_bytes() == mine and (folder / changed).read_bytes() == overlap
        assert authored(folder) == protected
        print("update: author-only change is named and kept; overlap refuses every write, keep-mine preserves it", flush=True)

        folder = project("deleted")
        (folder / unchanged).unlink()
        text = run(program, folder, "update", "--from", ROOT)
        assert str(unchanged).replace("\\", "/") in text and "only you changed it" in text
        assert not (folder / unchanged).exists()
        print("update: an author-deleted engine file stays deleted", flush=True)

        for undo in (False, True):
            folder = project("cutundo" if undo else "cutresume")
            protected = authored(folder)
            process = subprocess.Popen([str(program), "update", "--from", str(ROOT)], cwd=folder,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
            backup = None
            prefix = ""
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                line = process.stdout.readline()
                prefix += line
                if line.startswith("Backup: "):
                    backup = line.split(": ", 1)[1].strip()
                    break
                if not line and process.poll() is not None:
                    break
            assert backup is not None, prefix
            job = json.loads((folder / backup / "transaction.json").read_text())
            targets = [f for f in job["files"] if f["path"] != ".sack-engine.json"]
            changed_count = 0
            while time.monotonic() < deadline and process.poll() is None:
                for file in targets:
                    path = folder / file["path"]
                    after = folder / backup / "after" / file["path"]
                    if (file["after"] is None and not path.exists()) or (file["after"] is not None and path.exists() and path.read_bytes() == after.read_bytes()):
                        changed_count += 1
                        break
                if changed_count:
                    process.terminate()
                    break
                time.sleep(0.001)
            process.communicate(timeout=10)
            assert changed_count and (folder / "build/engine-update-pending").exists(), "update completed before the controlled cut"
            # Demonstrate the kill landed between actual replacements, not merely before staging.
            after_count = sum((folder / f["path"]).exists() and f["after"] is not None
                              and (folder / f["path"]).read_bytes() == (folder / backup / "after" / f["path"]).read_bytes()
                              for f in targets)
            assert 0 < after_count < len(targets), (after_count, len(targets))
            text = run(program, folder, "update", "--from", ROOT, ok=1)
            assert "was interrupted" in text and "--resume" in text and "--undo" in text
            run(program, folder, "update", "--undo" if undo else "--resume")
            assert_transaction(folder, backup, "before" if undo else "after")
            assert authored(folder) == protected
            print(f"update: killed after {after_count}/{len(targets)} replacements; interrupted run detected; {'undo' if undo else 'resume'} exact", flush=True)


if __name__ == "__main__":
    main()
