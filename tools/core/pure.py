#!/usr/bin/env python3
"""Usage: python3 tools/core/pure.py [--db DIR] [PACKAGE_DIR...]
       python3 tools/core/pure.py [--db DIR] --prove

Checks that games are a function of their seed, their saves and their input. Without a directory it
checks every package under examples/ that has a game. Run it with the tests, from the workspace root.

It does not run a game twice and compare. The compiler works out what each test can reach, on every
path, also one that the test does not take. It calls a test pure when nothing in reach reads a clock, a
counter, an address, a thread or the system. A test that runs a game with `sack.headless` reaches all
of the game's hooks, so one pure test proves the game. This check asks for each game that there is one.
When there is none, it names the function and the line that spoil it. Other tests of the package may read
files or count allocations.

--prove checks the check: every game in tools/core/impure must be caught, at the line marked `// leak`.
"""
import os
import re
import sys
import tempfile

sys.dont_write_bytecode = True
from ask import GAME, blood, callers, games_in, scratch, sources

# What a function without a `needs` row can call that is not a function of its arguments, and what to
# use in a game. This list only finds the line. The compiler decides whether a test is pure.
LEAKS = {
    "std.perf.now_ns": ("reads a clock", "Use `cx.time.now`, or `cx.time.tick`."),
    "std.perf.heap_allocs": ("counts allocations of the thread", "Measure from a benchmark or `main`, not from a hook."),
    "std.perf.heap_bytes": ("counts allocated bytes of the thread", "Measure from a benchmark or `main`, not from a hook."),
    "std.perf.buffer_copies": ("counts copies of the thread", "Measure from a benchmark or `main`, not from a hook."),
    "std.perf.steps": ("counts steps of the virtual machine", "Count fixed steps with `cx.time.tick`."),
    "std.perf.thread_id": ("tells which thread runs", "A hook has no thread of its own. Use an entity's id."),
    "std.perf.span_mark": ("reads a clock", "Use `cx.time.now`, or `cx.time.tick`."),
    "std.perf.Span.end": ("reads a clock", "Use `cx.time.now`, or `cx.time.tick`."),
    "std.tasks.job_id": ("tells which task runs", "A hook has no task of its own. Use an entity's id."),
    "std.Vec.cap": ("depends on the allocator", "Use `len()`."),
    "std.bytes.Bytes.cap": ("depends on the allocator", "Use `len()`."),
    "std.Vec.sort_unstable": ("may order equal items differently in another build", "Use `sort()`."),
    "std.Vec.sort_unstable_by": ("may order equal items differently in another build", "Use `sort_by`."),
    "std.slice.sort_unstable": ("may order equal items differently in another build", "Use `sort()`."),
    "std.slice.sort_unstable_by": ("may order equal items differently in another build", "Use `sort_by`."),
}

# Calls of that kind inside the packages that come with Blood. Somebody has read each of them, and the text
# says why it changes nothing. The compiler cannot know that, so a game that reaches one is not proven. The
# check then names the game, and still looks for every leak in LEAKS.
READ = {
    "image.image_try_write_out_u8": "It looks whether its buffer has room for the picture, and takes a new one if not. The picture is the same",
    "image.png_decode_frame_into": "It looks whether its buffer has room, and unpacks in place or in a new one. The picture is the same",
    "image.png.inflate_rows_into": "It looks how much room its buffer has before it asks for more. The bytes are the same",
    "image.tiff_check_chain": "It sorts the places of the pages to see whether two overlap. Two equal places overlap in any order",
}


def line_of(cwd, file, start, leak):
    """The line of the call, at or after the line where the function starts."""
    word = re.compile(r"\b" + re.escape(leak.split(".")[-1]) + r"\b")
    with open(os.path.join(cwd, file), encoding="utf-8") as f:
        lines = f.read().split("\n")
    for at in range(max(start - 1, 0), len(lines)):
        if word.search(lines[at].split("//")[0]):
            return at + 1, lines[at].strip()
        if at >= start and lines[at].startswith("}"):
            break
    return start, lines[start - 1].strip() if 0 < start <= len(lines) else ""


def culprits(db, cwd, spoiled):
    """The calls that spoil the tests in `spoiled`: (file, line, text, function, leak, tests). And those in
    Blood's own packages: (function, leak, the folders whose code reaches it)."""
    known = callers(db, [n for n in LEAKS], cwd)
    direct = [(leak, c) for leak, found in known.items() for c in found if not c[2].startswith("std/")]
    places = {c[0]: c[2] for _, c in direct}
    # Walks up from each function that has such a call to the tests and hooks that reach it.
    above = {}
    wave = {c[0] for _, c in direct}
    while wave:
        for name, found in callers(db, sorted(wave), cwd).items():
            above[name] = found
            places.update({c[0]: c[2] for c in found})
        for name in wave:
            above.setdefault(name, [])
        wave = {c[0] for name in wave for c in above[name] if c[1] == "fn"} - set(above)
    out, inside = [], []
    for leak, (name, kind, file, start) in direct:
        # A test that measures something itself says nothing about a game.
        if kind == "test" and name not in spoiled:
            continue
        reach, todo = set(), [name]
        while todo:
            at = todo.pop()
            if at not in reach:
                reach.add(at)
                todo += [c[0] for c in above.get(at, [])]
        # Blood 0.0.27 gives the whole path of a package that was fetched.
        if file.startswith(".blood/") or os.path.isabs(file):
            inside.append((name, leak, {"/".join(places[n].split("/")[:2]) for n in reach}))
            continue
        tests = sorted(reach & spoiled)
        # A hook is called through its trait, so no caller of it is known.
        hooked = any(not above.get(n) and n not in spoiled for n in reach)
        if (tests or hooked) and not file.endswith("_bench.blood") and not any(n.split(".")[-1] == "main" for n in reach):
            at, text = line_of(cwd, file, start, leak)
            out.append((file, at, text, name, leak, tests))
    return sorted(set((f, a, t, n, l, tuple(ts)) for f, a, t, n, l, ts in out)), inside


def tests_of(files):
    """The tests of a package: (name with its namespace, the text of the test)."""
    for path, text in files:
        if not path.endswith("_tests.blood"):
            continue
        namespace = ""
        for part in re.split(r"^(?=namespace |test \")", text, flags=re.M):
            if part.startswith("namespace "):
                namespace = part.split()[1]
            elif part.startswith('test "'):
                name = re.match(r'test "((?:[^"\\]|\\.)*)"', part).group(1)
                yield f"{namespace}.{name}", part


def check(db, cwd, folders):
    """The complaints about the games in `folders`, how many games there are, and which are not proven."""
    wrong, runs = [], {}
    for folder in folders:
        files = list(sources(os.path.join(cwd, folder)))
        tests = list(tests_of(files))
        for path, text in files:
            for game in GAME.findall("" if path.endswith(("_tests.blood", "_bench.blood")) else text):
                # Also inside another one, as in `try_game<net.Solo<Garden>>`.
                named = re.compile(r"(headless|try_game)<((\w+\.)*\w+<)?(\w+\.)*" + game + ">")
                runs[f"{folder}: `{game}`"] = [name for name, body in tests if named.search(body)]
    for game, tests in runs.items():
        if not tests:
            name = game.split("`")[1]
            wrong.append(f"{game}: no test runs it, so nothing is known about it. Add: "
                         f'test "{name} holds together" {{ assert sack.try_game<{name}>() == "" }}')
    # Runs the tests, or takes their results from before. `--list` does not say from Blood 0.0.26 on whether a test is pure.
    answer = blood(db, "test", *folders, cwd=cwd)
    told = {c["name"] for c in answer.get("choices", []) if c["tier"]}
    for r in answer.get("refusals", []):
        # A server cannot link a test that opens a window. The compiler still says whether that test is pure.
        if r["name"] not in told:
            wrong.append(f"{r['name']}: {r['why']}")
    if "choices" not in answer:
        wrong.append(f"blood test failed: {str(answer)[:1000]}")
        return wrong, len(runs), []
    tier = {c["name"]: c["tier"] for c in answer["choices"]}
    # One pure test proves its game. A second test may measure memory or read a file.
    pure = ("Pure", "TargetPure", "Sandboxed")
    spoiled = {t: tier.get(t, "not listed") for tests in runs.values() if tests and not any(tier.get(t) in pure for t in tests) for t in tests}
    if not spoiled:
        return wrong, len(runs), []
    explained, unproven = set(), []
    leaks, inside = culprits(db, cwd, set(spoiled))
    for file, line, text, name, leak, tests in leaks:
        why, instead = LEAKS[leak]
        wrong.append(f"{file}:{line}: `{name}` calls `{leak}`, which {why}. Two runs with the same seed and input can differ. {instead}\n    {text}")
        explained |= set(tests) or set(spoiled)
    for game, tests in runs.items():
        met = sorted({(name, leak) for name, leak, places in inside if game.split(":")[0] in places})
        if not met or not (set(tests) & set(spoiled)) - explained:
            continue
        explained |= set(tests)
        for name, leak in met:
            if name in READ:
                unproven.append(f"{game}: `{name}`, which comes with Blood, calls `{leak}`. {READ[name]}")
            else:
                wrong.append(f"{game}: `{name}`, which comes with Blood, calls `{leak}`, which {LEAKS[leak][0]}. "
                             "Read what it does with the answer, and add it to READ in tools/core/pure.py if two runs cannot differ by it")
    for test in sorted(set(spoiled) - explained):
        wrong.append(f"{test}: this test reaches something outside its input ({spoiled[test]}), and it is not a call this tool knows. "
                     "Look for what is new in the systems that it runs.")
    return wrong, len(runs), unproven


def prove(db, root):
    """Every game in tools/core/impure is caught at its marked line, and the clean one is not."""
    with open(f"{root}/tools/core/impure/games.blood", encoding="utf-8") as f:
        text = f.read()
    games, tests = text[: text.index('test "')], text[text.index('test "'):]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        scratch(root, tmp, "leaks", {"games.blood": games, "games_tests.blood": f"namespace leaks\n\n{tests}"})
        wrong, _, _ = check(f"{tmp}/db", tmp, ["case"])
    marked = {i + 1 for i, line in enumerate(games.split("\n")) if line.endswith("// leak")}
    caught = {int(m.group(1)) for w in wrong if (m := re.match(r"case/games\.blood:(\d+):", w))}
    for w in wrong:
        print(w)
    if caught != marked or len(wrong) != len(marked):
        sys.exit(f"pure: the marked lines are {sorted(marked)}, and the check named {sorted(caught)}")
    print(f"pure: caught all {len(marked)} leaks at their lines, and nothing else")


def main():
    args = sys.argv[1:]
    db = args.pop(args.index("--db") + 1) if "--db" in args else None
    args = [a for a in args if a != "--db"]
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if "-h" in args or "--help" in args:
        print(__doc__)
        return
    if "--prove" in args:
        prove(db, root)
        return
    folders = args or games_in("examples")
    wrong, games, unproven = check(db, ".", folders)
    for u in unproven:
        print(f"pure: not proven: {u}")
    for w in wrong:
        print(w)
    if wrong:
        sys.exit(1)
    open_ones = len({u.split(": `")[0] for u in unproven})
    print(f"pure: ok, {games - open_ones} games in {len(folders)} packages are a function of their seed, saves and input"
          + (f", and {open_ones} cannot be proven" if open_ones else ""))


main()
