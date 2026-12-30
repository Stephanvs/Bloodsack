#!/usr/bin/env python3
"""Usage: python3 tools/core/mutations.py [NAME...]

Breaks the engine on purpose, one place at a time, and checks that its tests notice. Each break is made in
a copy, must still pass the compiler, and must make a test of the named file fail. The same file must
pass with the engine as it is, because a test that fails anyway would notice everything. A break that no test
notices is a hole in the tests. Some changes must not even compile, and the compiler must say why. With names
it tries only those. Three lanes work side by side, or as many
as JOBS says. Needs `blood` on PATH.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Name, file, what is there, what is there instead, the test file that must notice. A file without a folder is in
# engine/sack. With one, such as `phys3/part.blood`, it is in that package, and so are its tests.
BREAKS = [
    ("a piece of physics is not done", "phys3/part.blood", "{ run_job(p.space, mut desk.space.work.hand) }", "{}", "heavy"),
    ("the first hook is lost", "game.blood", "    Game.fixed_update(mut world, mut cx)\n", "", "heavy"),
    ("work is left for the end of the step", "game.blood", "{ fixed_step_with(mut world, mut cx, tick) { mut w => World.work_alone(mut w) } }", "{ fixed_step_with(mut world, mut cx, tick) { mut _w => () } }", "heavy"),
    ("the second module does the pieces of the first", "world.blood", "$third - $before) } else { $trade }", "$third) } else { $trade }", "heavy"),
    ("alive ignores the generation", "entity.blood", "es.live[at] && es.gens[at] == e.gen", "es.live[at]", "ids"),
    ("the numbers of worlds are dropped", "entity.blood", "Entities { world: world.to_u32() << GEN_BITS }", "Entities {}", "ids"),
    ("a dead entity keeps what it was given", "store.blood", "        if !es.alive(e) { s.remove(e) }\n", "", "ids"),
    ("a lookup ignores the generation", "store.blood", "s.sparse[at].gen == e.gen { .Some", "s.sparse[at].gen != 0 { .Some", "ids"),
    ("an old id wins over a new one", "store.blood", "{ return e.gen >= gen }", "{ return true }", "ids"),
    ("a removal forgets what it moved", "store.blood", "    s.sparse[moved.slot.to_u64()].place = i.to_u32()\n", "", "ids"),
    ("a join trusts the order of its stores", "store.blood", "    off == 0\n", "    off == 0 || at > 0\n", "ids"),
    ("the finder mixes up cells", "collide.blood", "f.keys[i] == key && ", "", "engine"),
    ("a long frame simulates all of it", "game.blood", "MAX_STEPS: u64 = 5", "MAX_STEPS: u64 = 500", "engine"),
    ("presses in a pause fire after it", "game.blood", "    if cx.time.paused || away { input_drop_tick(mut cx.input) }\n", "", "engine"),
    ("an event is heard again and again", "events.blood", "    q.shown[at] = q.to\n", "", "queued"),
    ("a state is entered in every run", "state.blood", "    s.last[at] = .Some(s.current.clone())\n", "", "queued"),
    ("a snapshot forgets the random numbers", "kept.blood", '"Ctx.time" | "Ctx.rng" => .Some(.Game)', '"Ctx.time" => .Some(.Game)\n        "Ctx.rng" => .Some(.Gone)', "snapshot"),
    ("a key that was held at the save is stuck", "kept.blood", '| "Input.for_frame" => .Some(.Game)', '| "Input.for_frame" | "Input.down" => .Some(.Game)', "snapshot"),
    ("a file that was on its way is not asked for again", "kept.blood", "for s in f.slots if s.file.is_none() ]", "for s in f.slots if false ]", "snapshot"),
    ("a snapshot forgets who heard an event", "snapshot.blood", "q.shown[i] = from.u64()?", "let _ = from.u64()?", "snapshot"),
    ("a button that came up in between is never let go", "input.blood", "if i.down.contains(b) { continue }", "if i.down.contains(b) || true { continue }", "snapshot"),
    ("the player's keys go back with the run", "kept.blood", '"Input.now" | "Input.for_tick"', '"Input.bindings" | "Input.now" | "Input.for_tick"', "snapshot"),
    ("a shape hides that nobody wrote it", "snapshot.blood", "    if shapeless(shape) is .Some(at) { fail unsaved().within(at) }\n", "", "snapshot"),
    ("a type is described without its arguments", "snapshot.blood", "    s.now = s.now[..from].clone()\n    s.enter(path)", "    s.now = s.now[..from].clone()\n    s.enter(path.split(\"<\")[0])", "snapshot"),
    ("the dead hang on the living", "links.blood", "        if !ids.alive(e) && !is_dying(ids, e) {", "        if false {", "links"),
    ("the trial never comes back to the window", "trial.blood", "[.FocusGained]", "[]", "trial"),
    ("a gate that is asked early hides a system", "design.blood", "FEW_GATES: u64 = 10", "FEW_GATES: u64 = 0", "design"),
    ("a store takes the first id for one of its world", "store.blood", "{ gen >> GEN_BITS == 0 } else", "{ false } else", "ids"),
    ("nobody hears of a write between the halves", "phys3/part.blood", "            note_written(mut owners, e, \"phys3.Body\")\n", "", "heavy"),
    ("a write between the halves counts", "phys3/part.blood", "    undo_writes(mut p.owners, mut transform, mut p.body)\n", "", "heavy"),
    ("what is missing is a mistake at once", "problems.blood", "    m.before.contains(line)\n", "    true\n", "problems"),
    ("a second look in one hook counts", "problems.blood", "        if hook == m.hook { return }\n", "", "problems"),
    ("a step that runs twice is no mistake", "heavy.blood", "if c.whole && c.moved > cx.time.dt * 1.001 {", "if false {", "heavy"),
    ("a restore counts the hooks anew", "snapshot.blood", "    cx.run.hooks = hooks\n", "", "heavy"),
    ("the last numbers of a list are lost", "snapshot.blood", "    for k in wide..xs.len() { out.bytes.put_u32_le(at + k * 4, xs[k].to_bits()) }\n", "", "snapshot"),
    ("a ring that grows forgets what it held", "sound/reverb.blood", "old[base + (head - age) % had] }", "0.0 }", "effects"),
    ("an echo takes a time that its ring does not hold", "sound/reverb.blood", "d.faded == 0 && (silent || ring_holds(d.since, d.head, want))", "d.faded == 0", "effects"),
    ("a room takes a size that its lines do not hold", "sound/reverb.blood", "ring_holds(r.lines_since, r.head, line_len(LINES - 1, size) + 1)", "true", "effects"),
    ("an echo that is silent keeps its old time", "sound/reverb.blood", "let silent = d.loud <= d.since || d.head - d.loud >= want", "let silent = false", "effects"),
    ("children outlive their parent", "links.blood", "&& !ids.alive(x.parent) { ids.kill", "&& false { ids.kill", "links"),
    ("a grandchild is carried before its parent", "links.blood", "{ moved.push(l.order[i]) }", "{}", "links"),
]

# Name, file, what is there, what is there instead, what the compiler must say. Such a change is no mistake
# that a test could notice, so the engine must not compile.
REFUSED = [
    ("a new field in the window", "devices.blood", "pub struct Window {\n", "pub struct Window {\n    pub gamma: f32 = 1.0\n",
     "no snapshot knows what to do with `Window.gamma`"),
    ("a new field in the context", "game.blood", "pub struct Ctx {\n", "pub struct Ctx {\n    pub weather: u32 = 0\n",
     "no snapshot knows what to do with `Ctx.weather`"),
]


def blood(folder, *args):
    run = subprocess.run(["blood", "--db", f"{folder}/db", *args], cwd=folder, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    return run.returncode, run.stdout


def split(file):
    """The package and the file in it: `phys3/part.blood`, and `world.blood` for the core."""
    package, _, name = file.rpartition("/")
    return package or "sack", name


def with_needs(packages):
    """These packages and every package of the engine that they need."""
    found, open_ones = set(), list(packages)
    while open_ones:
        package = open_ones.pop()
        if package in found or not os.path.isdir(f"{ROOT}/engine/{package}"):
            continue
        found.add(package)
        with open(f"{ROOT}/engine/{package}/package.blood", encoding="utf-8") as f:
            open_ones += re.findall(r'^[^/]*?Dep \{ name: "(\w+)" \}', f.read(), re.M)
    return sorted(found)


def workspace(folder, packages=("sack",)):
    """A workspace with nothing but the engine's core, and these packages on top of it."""
    os.makedirs(folder)
    members = with_needs({"sack", *packages})
    for package in members:
        shutil.copytree(f"{ROOT}/engine/{package}", f"{folder}/{package}")
    shutil.copy(f"{ROOT}/package.lock", folder)
    with open(f"{ROOT}/workspace.blood", encoding="utf-8") as f:
        pin = re.search(r'toolchain: "(.*?)"', f.read()).group(1)
    with open(f"{folder}/workspace.blood", "w") as f:
        f.write(f'Workspace {{\n    toolchain: "{pin}"\n    members: [{", ".join(f'"{m}"' for m in members)}]\n}}\n')


def refused(folder, changes):
    """What compiled among `changes`, or was refused with another text."""
    workspace(folder)
    wrong = []
    for name, file, old, new, text in changes:
        path = f"{folder}/sack/{file}"
        with open(path, encoding="utf-8") as f:
            whole = f.read()
        if whole.count(old) != 1:
            wrong.append(f"{name}: {file} has the text {whole.count(old)} times, and it must be there once: {old.strip()}")
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(whole.replace(old, new))
        code, out = blood(folder, "check", "sack")
        if code == 0 or text not in out:
            wrong.append(f"{name}: the compiler must say \"{text}\", and it says:\n{out[:1200]}")
        else:
            print(f"mutations: refused: {name}", flush=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(whole)
    return wrong


def lane(folder, breaks):
    """What went unnoticed among `breaks`, each tried in the workspace `folder`."""
    workspace(folder, {split(b[1])[0] for b in breaks})
    wrong = []
    for package, tests in sorted({(split(b[1])[0], b[4]) for b in breaks}):
        code, out = blood(folder, "test", f"{package}/{tests}_tests.blood")
        if code != 0:
            return [f"{package}/{tests}_tests.blood fails without any break, so nothing can be learned from it:\n{out[:1200]}"]
    for name, file, old, new, tests in breaks:
        package, inside = split(file)
        path = f"{folder}/{package}/{inside}"
        with open(path, encoding="utf-8") as f:
            whole = f.read()
        if whole.count(old) != 1:
            wrong.append(f"{name}: {file} has the text {whole.count(old)} times, and it must be there once: {old.strip()}")
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(whole.replace(old, new))
        _code, out = blood(folder, "test", f"{package}/{tests}_tests.blood")
        failed = re.search(r"failed=(\d+) skipped=\d+ refused=(\d+)", out)
        if not failed or failed.group(2) != "0":
            wrong.append(f"{name}: the broken engine does not compile, so this proves nothing:\n{out[:1200]}")
        elif failed.group(1) == "0":
            wrong.append(f"{name}: no test in {tests}_tests.blood notices")
        else:
            where = re.search(r"assert failed in .*? \((\S+?)\)|blood trap: (\S+)", out)
            print(f"mutations: noticed: {name} ({where.group(1) or where.group(2) if where else 'failed'})", flush=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(whole)
    return wrong


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__)
        return
    breaks = [b for b in BREAKS if not sys.argv[1:] or b[0] in sys.argv[1:]]
    changes = [r for r in REFUSED if not sys.argv[1:] or r[0] in sys.argv[1:]]
    if not breaks and not changes:
        sys.exit("mutations: no break has that name. They are:\n" + "\n".join(b[0] for b in BREAKS + REFUSED))
    jobs = min(int(os.environ.get("JOBS", "3")), max(len(breaks), 1))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadPoolExecutor(jobs) as pool:
        # Breaks with the same test file go to one lane, so that each lane compiles as little as it can.
        breaks.sort(key=lambda b: (split(b[1])[0], b[4]))
        size = max(-(-len(breaks) // jobs), 1)
        runs = [pool.submit(refused, f"{tmp}/refused", changes)] if changes else []
        runs += [pool.submit(lane, f"{tmp}/lane{n}", breaks[n * size:(n + 1) * size]) for n in range(jobs) if breaks]
        wrong = [w for run in runs for w in run.result()]
    for w in wrong:
        print(f"mutations: {w}")
    if wrong:
        sys.exit(1)
    print(f"mutations: ok, the tests notice all {len(breaks)} breaks, and {len(changes)} changes do not compile")


main()
