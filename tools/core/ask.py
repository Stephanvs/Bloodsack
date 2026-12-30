"""What the scripts beside this file ask the compiler and the source tree."""
import json
import os
import re
import shutil
import subprocess
import sys
import time

GAME = re.compile(r"^(?:namespace ([\w.]+)|impl sack\.Game for (\w+) )", re.M)


def blood(db, *args, cwd="."):
    """What a `blood` command answers as JSON."""
    command = ["blood"] + (["--db", os.path.abspath(db)] if db else []) + ["--json", *args]
    since = time.time()
    run = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    if os.environ.get("PURE_TIMES"):
        print(f"{time.time() - since:.1f}s {' '.join(command)[:120]}", file=sys.stderr)
    start = run.stdout.find("{")
    try:
        return json.JSONDecoder().raw_decode(run.stdout[start:])[0]
    except ValueError:
        sys.exit(f"{' '.join(command)} gave no answer:\n{run.stdout[:2000]}")


def sources(folder):
    for name in sorted(os.listdir(folder)):
        if name.endswith(".blood"):
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8") as f:
                yield path.replace("\\", "/"), f.read()


def games_of(folder):
    """The games of a package outside of its tests, each with its namespace."""
    out = []
    for path, text in sources(folder):
        if path.endswith(("_tests.blood", "_bench.blood")):
            continue
        space = ""
        for m in GAME.finditer(text):
            if m.group(1):
                space = m.group(1)
            else:
                out.append(f"{space}.{m.group(2)}")
    return out


ASKED = {}


def callers(db, names, cwd):
    """By name, who calls it directly: (name, kind, file, line). The same question is asked once."""
    key = (db, cwd, tuple(names))
    if key in ASKED:
        return ASKED[key]
    found = ASKED[key] = {}
    answer = blood(db, "show", "--callers", *names, cwd=cwd)
    for item in answer.get("items", [answer]):
        if "callers" in item:
            found[item["target"]] = [(c["name"], c["kind"], c["file"], c["line"]) for c in item["callers"]]
    return found


def games_in(folder):
    """The packages below `folder` that have a game outside their tests."""
    out = []
    for name in sorted(os.listdir(folder)):
        path = f"{folder}/{name}"
        if os.path.isdir(path) and games_of(path):
            out.append(path)
    return out


def scratch(root, folder, package, files):
    """A workspace in `folder` with a copy of the engine and a package `case` that has `files`."""
    os.makedirs(f"{folder}/case")
    shutil.copytree(f"{root}/engine/sack", f"{folder}/sack", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(f"{root}/package.lock", folder)
    with open(f"{root}/workspace.blood", encoding="utf-8") as f:
        pin = re.search(r'toolchain: "(.*?)"', f.read()).group(1)
    files = dict(files)
    files["package.blood"] = f'Package {{\n    name: "{package}"\n    caps: []\n    deps: [Dep {{ name: "sack" }}]\n}}\n'
    for name, text in files.items():
        with open(f"{folder}/case/{name}", "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    with open(f"{folder}/workspace.blood", "w", encoding="utf-8", newline="\n") as f:
        f.write(f'Workspace {{\n    toolchain: "{pin}"\n    members: ["sack", "case"]\n}}\n')
