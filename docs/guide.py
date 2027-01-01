#!/usr/bin/env python3
"""Usage: python3 docs/guide.py [--marks] [NAME...]

Takes the programs out of docs/guide.md and runs them. A block of code after `<!-- program: NAME -->` is
a file that must pass `blood check` and `blood test`, and must have a test. A block after
`<!-- refused: TEXT -->` is a file that `blood check` must refuse with TEXT. Any other block of Blood in
the guide is an error, because nothing would run it. A block after `<!-- window: NAME -->` is the `main` of
that program, and must pass `blood check` in a workspace that also has `platform`. A block after `<!-- file: PATH -->` must be that file, which the
tests of its own package run. With names it runs only those programs. `--marks` looks at the markers only and runs nothing.

The programs are checked together, in one package. Each mistake has a package of its own. Three lanes
work side by side, or as many as JOBS says. Needs `blood` on PATH.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCK = re.compile(r"(?:<!-- (program|refused|window|file): (.*?) -->\n)?```blood\n(.*?)```", re.S)
PACKAGE = 'Package {\n    name: "guide"\n    caps: []\n    deps: [DEPS, Dep { name: "math", source: .Blood }]\n}\n'
# What `main` needs to open a window, as `sack new` writes it.
WINDOW = """Package {
    name: "guide"
    entry: "guide.yard.main"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [
        Dep { name: "sack" }
        Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }
        Dep { name: "phys3" }
        Dep { name: "math", source: .Blood }
    ]
}
"""


def workspace(folder, files, manifest=None, engine=("sack",)):
    """A workspace with a copy of the engine and a package that has `files`. It gets the packages that they name."""
    os.makedirs(f"{folder}/guide")
    if manifest is None:
        named = {n for text in files.values() for n in re.findall(r"\b([a-z]\w*)\.\w", text) if os.path.isfile(f"{ROOT}/engine/{n}/package.blood")}
        manifest = PACKAGE.replace("DEPS", ", ".join(f'Dep {{ name: "{n}" }}' for n in sorted(named | {"sack"})))
        engine = sorted({d for n in named | {"sack"} for d in with_deps(n)})
    for name in engine:
        shutil.copytree(f"{ROOT}/engine/{name}", f"{folder}/{name}", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(f"{ROOT}/package.lock", folder)
    with open(f"{ROOT}/workspace.blood", encoding="utf-8") as f:
        pin = re.search(r'toolchain: "(.*?)"', f.read()).group(1)
    write(f"{folder}/workspace.blood", f'Workspace {{\n    toolchain: "{pin}"\n    members: [{", ".join(f'"{m}"' for m in (*engine, "guide"))}]\n}}\n')
    write(f"{folder}/guide/package.blood", manifest)
    for name, text in files.items():
        write(f"{folder}/guide/{name}.blood", text)


def with_deps(name):
    """An engine package and every engine package that it needs. Those of Blood have a `source`."""
    out, todo = [], [name]
    while todo:
        at = todo.pop()
        if at not in out:
            out.append(at)
            with open(f"{ROOT}/engine/{at}/package.blood", encoding="utf-8") as f:
                manifest = re.sub(r"^\s*//.*$", "", f.read(), flags=re.M)
            todo += re.findall(r'Dep \{ name: "(\w+)"(?![^}]*source:)', manifest)
    return out


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def blood(folder, *args):
    run = subprocess.run(["blood", "--db", f"{folder}/db", *args], cwd=folder, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    return run.returncode, run.stdout


def programs(tmp, files):
    folder = f"{tmp}/programs"
    # A test block is allowed in a file whose name ends in `_tests`.
    workspace(folder, {f"{name}_tests": text for name, text in files.items()})
    code, out = blood(folder, "check")
    if code != 0:
        return [f"the programs do not pass blood check:\n{out}"]
    code, out = blood(folder, "test", "guide")
    if code != 0:
        return [f"the programs do not pass blood test:\n{out}"]
    print(f"guide: {len(files)} programs pass, {re.search(r'passed=(\d+)', out).group(1)} tests")
    return []


def windows(tmp, files, mains):
    """The programs with their `main` compile."""
    folder = f"{tmp}/windows"
    programs = {name: files[name] + "\n" + main for name, main in mains.items()}
    named = {n for text in programs.values() for n in re.findall(r"\b([a-z]\w*)\.\w", text) if os.path.isfile(f"{ROOT}/engine/{n}/package.blood")}
    extra = "".join(f'        Dep {{ name: "{n}" }}\n' for n in sorted(named - {"sack", "platform", "phys3"}))
    manifest = WINDOW.replace('        Dep { name: "phys3" }\n', '        Dep { name: "phys3" }\n' + extra)
    namespace = re.search(r"^namespace (\S+)", next(iter(programs.values())), re.M).group(1)
    manifest = manifest.replace('entry: "guide.yard.main"', f'entry: "{namespace}.main"')
    engine = sorted({d for n in named | {"sack", "platform", "phys3"} for d in with_deps(n)})
    workspace(folder, programs, manifest, engine)
    code, out = blood(folder, "check")
    if code != 0:
        return [f"a program with its main does not pass blood check:\n{out[:3000]}"]
    print(f"guide: {len(mains)} program compiles for a window")
    return []


def mistakes(tmp, lane, cases):
    wrong = []
    folder = f"{tmp}/lane{lane}"
    for at, (want, text) in enumerate(cases):
        if at == 0:
            workspace(folder, {"mistake": text})
        write(f"{folder}/guide/mistake.blood", text)
        code, out = blood(folder, "check")
        if code == 0:
            wrong.append(f"the compiler must refuse the mistake with: {want}")
        elif want not in out:
            wrong.append(f"a mistake is refused, but not with: {want}\n{out[:1500]}")
        else:
            print(f"guide: refused as the page says: {want[:90]}")
    return wrong


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__)
        return
    with open(f"{ROOT}/docs/guide.md", encoding="utf-8") as f:
        page = f.read()
    only = set(sys.argv[1:]) - {"--marks"}
    files, mains, cases, wrong = {}, {}, [], []
    for kind, what, text in BLOCK.findall(page):
        if kind == "program":
            if "\ntest " not in text:
                wrong.append(f"the program {what} has no test")
            if not only or what in only:
                files[what] = text
        elif kind == "window":
            if what in files:
                mains[what] = text
        elif kind == "refused":
            cases.append((what, text))
        elif kind == "file":
            with open(f"{ROOT}/{what}", encoding="utf-8") as f:
                if f.read() != text:
                    wrong.append(f"the page shows {what} as it no longer is. Run python3 examples/stroll/make_guide.py")
        else:
            wrong.append(f"no marker says how to run this block:\n{text[:200]}")
    if only - set(files):
        wrong.append(f"the guide has no program {', '.join(sorted(only - set(files)))}")
    # A mistake in the page itself is said at once, and not after minutes of running programs.
    if wrong or "--marks" in sys.argv:
        for w in wrong:
            print(f"guide: {w}")
        if not wrong:
            print("guide: every block has its marker")
        sys.exit(1 if wrong else 0)
    jobs = max(int(os.environ.get("JOBS", "3")), 2)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadPoolExecutor(jobs) as pool:
        runs = [pool.submit(programs, tmp, files)]
        if mains:
            runs.append(pool.submit(windows, tmp, files, mains))
        if not only:
            runs += [pool.submit(mistakes, tmp, n, cases[n :: jobs - 1]) for n in range(jobs - 1)]
        for run in runs:
            wrong += run.result()
    for w in wrong:
        print(f"guide: {w}")
    if wrong:
        sys.exit(1)
    print("guide: ok")


main()
