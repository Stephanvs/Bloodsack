#!/usr/bin/env python3
"""Usage: python3 tools/core/starts.py
       python3 tools/core/starts.py --prove

Checks that every game under examples/ can be started. It finds the games by itself: each `impl sack.Game for X`
outside of a test. For each it writes a test that runs five pictures with `sack.run` and a host without a
window, and a function that calls `platform.play` and `replay.film`, which only has to compile. A test of a game
mostly uses `sack.headless`, which asks less of a game than those do, so without this nobody would see a game
that no player can start or record.

A package of the engine may have a game around a game, such as `net.Solo<G>`. Each example that derives what such
a game asks for is started in it too.

--prove checks the check: a game that stops in `start`, one whose job stops on a thread, one with a function in its world,
and one with a function in the type of a field, must each be named.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

GAME = re.compile(r"^(?:namespace ([\w.]+)|impl sack\.Game for (\w+) )", re.M)
AROUND = re.compile(r"^(?:namespace ([\w.]+)|impl<G: ([^>]*)> sack\.Game for (\w+)<G> )", re.M)
# What every game has.
COMMON = {"sack.Game", "sack.World", "std.Clone", "Storable", "std.Storable"}

HOST = """/// Starts every game of the examples. `tools/core/starts.py` wrote this.
namespace started

priv fn drop_count(move held: std.sync.Shared<std.sync.Mutex<u64>>) { std.sync.Shared.release_mutex(move held) }

/// A host without a window, which closes the game with the fifth picture.
layer Five: sack.Host {
    let shown: std.sync.Shared<std.sync.Mutex<u64>> = std.sync.Shared.new_mutex(0u64);
    defer drop_count(move shown);
    fn boot() -> sack.Boot fails { sack.HostError } { sack.Boot {} }
    fn next_frame(_window: sack.Window) -> sack.FrameIn fails { sack.HostError } {
        let n = std.sync.Shared.with_mutex(shown) { mut n => { n += 1; n } }
        sack.FrameIn { closed: n >= 5 }
    }
    fn present(_out: sack.FrameOut) fails { sack.HostError } {}
    fn log(_line: str) {}
}
"""


def blood(db, *args, cwd):
    """What a `blood` command answers as JSON."""
    command = ["blood", "--db", db, "--json", *args]
    run = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    try:
        return json.JSONDecoder().raw_decode(run.stdout[run.stdout.find("{"):])[0]
    except ValueError:
        sys.exit(f"{' '.join(command)} gave no answer:\n{run.stdout[:2000]}")


def sources(folder):
    for name in sorted(os.listdir(folder)):
        if name.endswith(".blood"):
            with open(f"{folder}/{name}", encoding="utf-8") as f:
                yield f"{folder}/{name}", f.read()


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


def games_around(root):
    """The games of the engine that hold a game: (package, name, the traits they ask of it)."""
    out = []
    for package in sorted(os.listdir(f"{root}/engine")):
        if not os.path.isfile(f"{root}/engine/{package}/package.blood"):
            continue
        for path, text in sources(f"{root}/engine/{package}"):
            space = ""
            for m in AROUND.finditer(text if not path.endswith(("_tests.blood", "_bench.blood")) else ""):
                if m.group(1):
                    space = m.group(1)
                    continue
                asked = {t.strip() for t in m.group(2).split("+")} - COMMON
                out.append((package, f"{space}.{m.group(3)}", {t if "." in t else f"{space}.{t}" for t in asked}))
    return out


def derived(folder, game):
    """The traits that the struct of a game derives."""
    for _, text in sources(folder):
        m = re.search(rf"@derive\(([^)]*)\)\s*pub struct {game.split('.')[-1]}\b", text)
        if m:
            return {t.strip() for t in m.group(1).split(",")}
    return set()


def manifest(packages, engine):
    """The package that depends on all of them, and grants each what it asks for."""
    deps = "".join(f'        Dep {{ name: "{name}", allow_ffi: true, caps: [{", ".join(sorted(caps))}] }}\n' for name, caps in packages)
    own = sorted({c for _, caps in packages for c in caps} | {".Scheduler"} | ({".Fs", ".Stdio", ".Env"} if engine else set()))
    window = '        Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }\n        Dep { name: "replay" }\n' if engine else ""
    caps = ", ".join(own)
    return f'Package {{\n    name: "started"\n    version: "0.1.0"\n    caps: [{caps}]\n    test_caps: [{caps}]\n    deps: [\n        Dep {{ name: "sack" }}\n{window}{deps}    ]\n}}\n'


def packages_in(folder):
    """The packages below `folder` that have a game: (name, capabilities, games, where it is)."""
    out = []
    for name in sorted(os.listdir(folder)):
        path = f"{folder}/{name}/package.blood"
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            text = "\n".join(line for line in f.read().split("\n") if not line.strip().startswith("//"))
        found = games_of(f"{folder}/{name}")
        if found:
            caps = {c for part in re.findall(r"\bcaps: \[([^\]]*)\]", text) for c in part.replace(" ", "").split(",") if c}
            out.append((re.search(r'\bname: "([^"]+)"', text).group(1), caps, found, f"{folder}/{name}"))
    return out


def start_all(work, folder, window):
    """What is wrong with the games of the packages in `folder` of the workspace `work`, how many games and packages
    there are, and how many games of the engine around one of them."""
    packages = packages_in(f"{work}/{folder}")
    games = [g for _, _, found, _ in packages for g in found]
    count = (len(games), len(packages))
    if window:
        homes = {g: home for _, _, found, home in packages for g in found}
        for package, around, asked in games_around(work):
            fits = [g for g in homes if asked <= derived(homes[g], g)]
            if not fits:
                return [f"no example fits into {around}, which asks for {', '.join(sorted(asked))}"], *count, 0
            games += [f"{around}<{g}>" for g in fits]
            if not any(name == package for name, _, _, _ in packages):
                packages.append((package, set(), [], ""))
    here = f"{work}/{folder}/started"
    os.makedirs(here)
    with open(f"{here}/package.blood", "w", encoding="utf-8", newline="\n") as f:
        f.write(manifest([(name, caps) for name, caps, _, _ in packages], window))
    with open(f"{here}/started_tests.blood", "w", encoding="utf-8", newline="\n") as f:
        f.write(HOST)
        for g in games:
            f.write(f'\ntest "{g}" {{ provide {{ Five, std.tasks.PoolTasks }} {{ sack.run<{g}>()? }} }}\n')
    if window:
        with open(f"{here}/started.blood", "w", encoding="utf-8", newline="\n") as f:
            f.write("namespace started\n")
            for i, g in enumerate(games):
                f.write(f'\npub fn window_{i}() -> u8 needs {{ platform.Computer, platform.Plain }} {{ platform.play<{g}>("started") }}\n')
                f.write(f"pub fn film_{i}(r: sack.Recording) -> bool fails {{ sack.BadRecording }} {{ let film = replay.film<{g}>(r, 60.0)?; film.next()?.is_some() }}\n")
    wrong = []
    # This package alone. The others have a `main` that asks for more than a dependency may have.
    checked = blood(f"{work}/db", "check", f"{folder}/started", "--all-errors", cwd=work)
    if not checked.get("ok"):
        told = checked.get("diagnostics") or [r.get("why") for r in checked.get("refusals", [])] or [str(checked)]
        wrong += [f"does not compile: {t}" for t in told]
    ran = blood(f"{work}/db", "test", f"{folder}/started", cwd=work)
    seen = set()
    for c in ran.get("choices", []):
        name, o = c["name"].removeprefix("started."), c.get("observation") or {}
        seen.add(name)
        if c.get("refusal"):
            wrong.append(f"{name} cannot be started: {c['refusal']}")
        elif o.get("stop") != "Complete" or o.get("detail"):
            wrong.append(f"{name} was started and stopped: {o.get('detail') or o.get('stop')}")
    wrong += [f"{g} was not tried" for g in games if g not in seen and not wrong]
    return wrong, *count, len(games) - count[0]


def copy_of(root, work, folders):
    """A workspace with the engine and these folders."""
    os.makedirs(work, exist_ok=True)
    for name in ("engine", *folders):
        shutil.copytree(f"{root}/{name}", f"{work}/{name}", ignore=shutil.ignore_patterns(".blood", "*_tests.blood", "refusals", "render-refusals"))
        # A package that holds only tests is nothing without them, and Blood refuses a workspace with an empty one.
        for package in os.listdir(f"{work}/{name}"):
            folder = f"{work}/{name}/{package}"
            if os.path.isdir(folder) and not any(f.endswith(".blood") and f != "package.blood" for _, _, files in os.walk(folder) for f in files):
                shutil.rmtree(folder)
    shutil.copy(f"{root}/package.lock", work)
    with open(f"{root}/workspace.blood", encoding="utf-8") as f:
        pin = re.search(r'toolchain: "(.*?)"', f.read()).group(1)
    members = ", ".join(f'"{name}/*"' for name in ("engine", *(folders or ["case"])))
    with open(f"{work}/workspace.blood", "w", encoding="utf-8", newline="\n") as f:
        f.write(f'Workspace {{\n    toolchain: "{pin}"\n    members: [{members}]\n}}\n')


WORLD = """@derive(sack.World)
pub struct Bad { pub ids: sack.Entities = sack.Entities.new()FIELD }

impl sack.Game for Bad {
    fn start(mut cx: sack.Ctx) -> Bad { START }
}
"""

# Games that nobody can start, and what the check has to say about them. `blood check` on the game itself says more
# about a function, which the cases in `engine/refusals/` look at.
BROKEN = [
    ("stops", "", "assert cx.time.tick == 7\n        Bad {}", "bad.Bad was started and stopped"),
    ("function", ", pub rule: Rule", "Bad { rule: Rule { next: half } }", "field `rule`: field `next`: a closure (started.bad.Bad)"),
    # A thread does the job beside the frames. One that the first step wants already is done in the step itself: see `Sent.may_go`.
    ("digs", ", pub digs: sack.Jobs<Dig> = sack.Jobs.new()", "let w = Bad {}\n        w.digs.send(Dig {}, cx.time, seconds: 5.0)\n        w", "bad.sack_Job_for_Dig"),
    ("typed", ", pub deck: Deck<fn(u64) -> u64>", "Bad { deck: Deck { top: half } }", "field `deck`: field `top`: a closure (started.bad.Bad)"),
]


def prove(root):
    """Each of the games in BROKEN is named."""
    for name, field, start, want in BROKEN:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            copy_of(root, tmp, [])
            # The folder has another name than the package, as it may.
            os.makedirs(f"{tmp}/case/folder")
            with open(f"{tmp}/case/folder/package.blood", "w", encoding="utf-8", newline="\n") as f:
                f.write('Package {\n    name: "bad"\n    version: "0.1.0"\n    caps: []\n    deps: [Dep { name: "sack" }]\n}\n')
            with open(f"{tmp}/case/folder/bad.blood", "w", encoding="utf-8", newline="\n") as f:
                f.write("namespace bad\n\npub struct Rule { pub next: fn(u64) -> u64 }\npub struct Deck<T> { pub top: T }\npriv fn half(n: u64) -> u64 { n / 2 }\n\n"
                        + "@derive(sack.Dump)\npub struct Dig { pub deep: u64 = 0 }\nimpl sack.Job for Dig { fn run(mut d: Dig) { assert d.deep == 7 } }\n\n"
                        + WORLD.replace("FIELD", field).replace("START", start))
            _, _, found, home = packages_in(f"{tmp}/case")[0]
            if derived(home, found[0]) != {"sack.World"}:
                sys.exit(f"starts: what {found[0]} derives was not found in {home}")
            wrong, _, _, _ = start_all(tmp, "case", False)
        if not any(want in w for w in wrong):
            sys.exit(f"starts: the game that {name} was not named: {wrong}")
        print(f"starts: named the broken game `{name}`: {next(w for w in wrong if want in w).splitlines()[0][:160]}", flush=True)


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__)
        return
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if "--prove" in sys.argv:
        prove(root)
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        copy_of(root, tmp, ["examples", "tools"])
        wrong, games, packages, held = start_all(tmp, "examples", True)
    for w in wrong:
        print(f"starts: {w}")
    if wrong:
        sys.exit(1)
    print(f"starts: ok, all {games} games in {packages} packages and {held} around one of them run with `sack.run`, and compile with `platform.play` and `replay.film`")


main()
