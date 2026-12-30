#!/usr/bin/env python3
"""Usage: python3 tools/core/systems.py [--db DIR] [PACKAGE_DIR...]
       python3 tools/core/systems.py [--db DIR] --prove

Finds the systems that no hook of a game calls. A system that somebody wrote and forgot to call does
nothing, and neither `blood check` nor `blood lint` says so. Without a directory it looks at every package
under examples/ that has a game. Run it from the workspace root.

It asks the compiler who calls each system's twin, and follows the callers up to a game. So it does not
matter behind which condition the call is. For the modules that a game uses it prints how many of their
systems the game reaches. That is a note and not an error, because a game may not need them all.

--prove checks the check, on a small game with three forgotten systems.
"""
import os
import re
import sys
import tempfile

sys.dont_write_bytecode = True
from ask import callers, games_in, scratch, sources

TRAIT = re.compile(r"@deriver\((?:sack\.)?derive_wired\)\s*(?:///[^\n]*\s*)*(?:pub |priv )?trait (\w+)")
# A namespace, or a function with its attributes, on the same line or above it, and with comments in between.
PIECE = re.compile(r"^namespace ([\w.]+)|^((?:@\w[\w.]*(?:\([^\n]*?\))?[ \t]*\n?|//[^\n]*\n)+)(?:pub |priv )?fn (\w+)", re.M)
DEP = re.compile(r'Dep \{ name: "(\w+)" \}')


def systems_of(cwd, folder, traits):
    """The systems in a package: (the twin's name, the system's name, file, line)."""
    for path, text in sources(os.path.join(cwd, folder)):
        if path.endswith("_tests.blood"):
            continue
        path = os.path.relpath(path, cwd).replace("\\", "/")
        namespace = ""
        for m in PIECE.finditer(text):
            if m.group(1):
                namespace = m.group(1)
                continue
            attributes = re.sub(r"^\s*//.*$", "", m.group(2), flags=re.M)
            for derive in re.findall(r"@derive\((.*?)\)", attributes):
                for name in (part.strip().split(".")[-1] for part in derive.split(",")):
                    if name in traits:
                        line = text.count("\n", 0, m.start(3)) + 1
                        yield f"{namespace}.{name}_for_{m.group(3)}", f"{namespace}.{m.group(3)}", path, line


def packages(cwd, folder, seen):
    """The packages of this workspace that `folder` depends on, by name."""
    with open(os.path.join(cwd, folder, "package.blood"), encoding="utf-8") as f:
        names = DEP.findall(f.read())
    for name in names:
        for home in ("engine", "examples", "."):
            path = name if home == "." else f"{home}/{name}"
            if name not in seen and name != "sack" and os.path.exists(os.path.join(cwd, path, "package.blood")):
                seen[name] = path
                packages(cwd, path, seen)
    return seen


def unread(cwd, folder, traits, found):
    """Derives of a system that `systems_of` did not read, because they are written in a way that it does not know."""
    said = 0
    for path, text in sources(os.path.join(cwd, folder)):
        if not path.endswith("_tests.blood"):
            for derive in re.findall(r"^\s*@derive\((.*?)\)", text, re.M):
                said += len([p for p in derive.split(",") if p.strip().split(".")[-1] in traits])
    return said - len(found)


def check(db, cwd, folders):
    """Complaints and notes about the games in `folders`."""
    wrong, notes, count = [], [], 0
    uses = {folder: packages(cwd, folder, {}) for folder in folders}
    everything = sorted({p for used in uses.values() for p in used.values()} | set(folders))
    traits = {"Unbound"}
    for folder in everything:
        for _, text in sources(os.path.join(cwd, folder)):
            traits |= set(TRAIT.findall(text))
    systems = {folder: list(systems_of(cwd, folder, traits)) for folder in everything}
    for folder in everything:
        if unread(cwd, folder, traits, systems[folder]):
            wrong.append(f"{folder}: this script does not see every system here. Write `@derive(..)` right above `fn`, or teach it the other way")
    # Who calls whom, from the twins up.
    above, wave = {}, {twin for found in systems.values() for twin, *_ in found}
    where = {}
    while wave:
        names = sorted(wave)
        for start in range(0, len(names), 80):
            above.update(callers(db, names[start:start + 80], cwd))
        for name in names:
            above.setdefault(name, [])
            for caller, _kind, file, _line in above[name]:
                where[caller] = file
        wave = {c[0] for name in names for c in above[name] if c[1] == "fn"} - set(above)

    def games_over(name):
        reach, todo = set(), [name]
        while todo:
            at = todo.pop()
            if at not in reach:
                reach.add(at)
                todo += [c[0] for c in above.get(at, [])]
        return {n for n in reach if "sack_Game_for_" in n and not where.get(n, "").endswith("_tests.blood")}

    for folder in folders:
        for twin, name, file, line in systems[folder]:
            count += 1
            if not games_over(twin):
                wrong.append(f"{file}:{line}: no hook of a game reaches the system `{name}`, so it never runs. "
                             f"Call `{twin}(mut w, mut cx)` in a hook, or delete the system.")
        for name, path in sorted(uses[folder].items()):
            found = systems[path]
            here = [s for s in found if any(where.get(g, "").startswith(folder + "/") for g in games_over(s[0]))]
            if found and len(here) < len(found):
                missing = ", ".join(s[1] for s in found if s not in here)
                notes.append(f"{folder} calls {len(here)} of the {len(found)} systems of `{name}`. Not these: {missing}")
    return wrong, notes, count


PROOF = """namespace mill

@derive(sack.World)
pub struct Mill { pub ids: sack.Entities = sack.Entities.new(), pub n: u64 = 0 }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Mill, mut cx: sack.Ctx) }

@derive(System)
fn grind(mut n: u64) { n += 1 }

/// Called by a function that a hook calls, past a plain `if`.
@derive(System)
fn sift(mut n: u64) { n += 2 }

/// Forgotten.
@derive(System)
fn bag(mut n: u64) { n += 3 }

@derive(System) fn haul(mut n: u64) { n += 4 }

@derive(System)
// A comment in between hides nothing.
fn sell(mut n: u64) { n += 5 }

/// No system. This is how one looks:
///
/// @derive(System)
/// fn shout() {}
fn plain() {}

fn late(mut w: Mill, mut cx: sack.Ctx) { if w.n > 1000 { System_for_sift(mut w, mut cx) } }

impl sack.Game for Mill {
    fn start(mut cx: sack.Ctx) -> Mill { Mill {} }
    fn fixed_update(mut w: Mill, mut cx: sack.Ctx) {
        System_for_grind(mut w, mut cx)
        late(mut w, mut cx)
    }
}
"""


def main():
    args = sys.argv[1:]
    db = args.pop(args.index("--db") + 1) if "--db" in args else None
    args = [a for a in args if a != "--db"]
    if "-h" in args or "--help" in args:
        print(__doc__)
        return
    if "--prove" in args:
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            scratch(root, tmp, "mill", {"mill.blood": PROOF})
            wrong, _, count = check(f"{tmp}/db", tmp, ["case"])
        for w in wrong:
            print(w)
        lines = [i + 1 for i, text in enumerate(PROOF.split("\n")) if re.search(r"fn (bag|haul|sell)\(", text)]
        if count != 5 or [int(w.split(":")[1]) for w in wrong] != lines:
            sys.exit(f"systems: of five systems those at lines {lines} are never called, and the check said the above")
        print("systems: found the three forgotten systems, and nothing else")
        return
    folders = [a.rstrip("/") for a in args] or games_in("examples")
    wrong, notes, count = check(db, ".", folders)
    for n in notes:
        print(f"note: {n}")
    for w in wrong:
        print(w)
    if wrong:
        sys.exit(1)
    print(f"systems: ok, hooks reach all {count} systems of {len(folders)} packages")


main()
