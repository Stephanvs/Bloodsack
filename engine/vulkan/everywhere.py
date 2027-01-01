"""Runs the engine's tests on the card through `engine/vulkan`, although no example depends on it.

    python engine/vulkan/everywhere.py [--step] [--judge] [--keep] [--only TEXT] [PACKAGE...]

It copies the workspace to a folder of its own. There it adds `vulkan.Backend` after `platform.Native` and
`platform.Plain` in every `provide` of the examples, and the package to their `deps`. Then it runs the packages that are
named, or this one, `tools/speed` and all examples whose tests open the card. It does so with `BLOODSACK_GPU=vulkan` and one
test at a time, because the card is shared with everything else on the computer.

It stops at the first test that fails and at the first new line in the log of the graphics driver.

    --step       waits for the card after every pass
    --judge      writes down every call, and `judge.py` goes through them after each package
    --only TEXT  takes the tests with this text in their names
    --keep       leaves the copy where it is

`BLOOD_DB` in the environment names a store for compiled code.
"""
import os, re, shutil, subprocess, sys, tempfile, time
import judge

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEP = '        Dep { name: "vulkan", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }\n'
SKIPPED = {".git", ".scratch", ".blood", "target"}
# Large, and needed by no test. Only at the root, because a game may have a folder of that name.
SKIPPED_AT_THE_ROOT = {"website", "art"}


def named(text, layers):
    """The source with `layers` named after the platform in every `provide`. Lists of layers may have braces in them."""
    out, at = [], 0
    for m in re.finditer(r"\bprovide \{", text):
        end, depth = m.end(), 1
        while depth: depth += {"{": 1, "}": -1}.get(text[end], 0); end += 1
        # Code in a `provide` inside of another one is not in its list.
        if m.start() < at: continue
        supplied = text[m.end():end]
        if re.search(r'\bvulkan\.Backend\b', supplied):
            supplied = re.sub(r'\bvulkan\.Backend\b', lambda _: layers, supplied)
        else:
            supplied = re.sub(r"\bplatform\.(Native|Plain)\b", lambda p: p.group(0) + ", " + layers, supplied)
        out += [text[at:m.end()], supplied]
        at = end
    return "".join(out) + text[at:]


def with_backend(package, platform):
    """Some examples already use the native backend; keep their existing dependency grant."""
    if re.search(r'\bDep\s*\{\s*name:\s*"vulkan"', package):
        return package
    return package.replace(platform, platform + DEP)


def test_environment(package, step=False):
    """The backend's own tests choose their policy, including whether SDL may replace software Vulkan."""
    env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1", BLOOD_JOBS="1")
    if package.replace("\\", "/").rstrip("/") in ("engine/vulkan", "vulkan"):
        env.pop("BLOODSACK_GPU", None)
        env["BLOODSACK_TEST_VULKAN"] = "1"
    else:
        env["BLOODSACK_GPU"] = "vulkan-step" if step else "vulkan"
    return env


def compile_environment():
    """Compilation preparation never requests the physical tests, even when the caller opted in."""
    env = dict(os.environ, BLOODSACK_GPU="none", BLOOD_NO_VERDICT_CACHE="1")
    env.pop("BLOODSACK_TEST_VULKAN", None)
    return env


def copy(to, layers):
    """The workspace with the backend in it. Gives the packages that got it, and those of them whose tests open the card."""
    shutil.copytree(ROOT, to, ignore=lambda folder, names: [x for x in names if x in SKIPPED or folder == ROOT and x in SKIPPED_AT_THE_ROOT])
    changed, tested = [], []
    for folder, _, names in os.walk(os.path.join(to, "examples")):
        if "package.blood" not in names: continue
        about = os.path.join(folder, "package.blood")
        with open(about, encoding="utf-8", newline="") as f: package = f.read()
        found = re.search(r'        Dep \{ name: "platform"[^\n]*\n', package)
        if not found: continue
        any_ = False
        for name in names:
            if not name.endswith(".blood") or name == "package.blood": continue
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8", newline="") as f: before = f.read()
            after = named(before, layers)
            if after == before and not re.search(r'\bplatform\.(Native|Plain)\b', before): continue
            with open(path, "w", encoding="utf-8", newline="") as f: f.write(after)
            any_ = True
            if name.endswith("_tests.blood"): tested.append(os.path.relpath(folder, to).replace("\\", "/"))
        if any_:
            with open(about, "w", encoding="utf-8", newline="") as f: f.write(with_backend(package, found.group(0)))
            changed.append(os.path.relpath(folder, to).replace("\\", "/"))
    return changed, sorted(set(tested))


def driver_log(since):
    """Lines that the drivers of graphics cards wrote into the log of Windows since then."""
    ask = ("$e = @(Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='nvlddmkm','Display','amdkmdag','igfx'; "
           "StartTime=[datetime]'" + since + "'} -ErrorAction SilentlyContinue); $e.Count")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, text=True)
    if not out.stdout.strip().isdigit(): sys.exit("everywhere.py: the log of the graphics driver cannot be read\n" + out.stderr)
    return int(out.stdout)


def has_layer():
    """Whether Vulkan's validation layer is installed. Only with it does `debug` find mistakes in the calls."""
    if any("VK_LAYER_PATH" == x or "VK_ADD_LAYER_PATH" == x for x in os.environ): return True
    import winreg
    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(root, r"SOFTWARE\Khronos\Vulkan\ExplicitLayers") as key:
                for i in range(winreg.QueryInfoKey(key)[1]):
                    if "khronos_validation" in winreg.EnumValue(key, i)[0].lower(): return True
        except OSError: pass
    return False


def main():
    words, only = sys.argv[1:], []
    if "--only" in words:
        i = words.index("--only")
        if i + 1 == len(words): sys.exit("everywhere.py: `--only` needs a text")
        only = ["-k", words[i + 1]]
        del words[i:i + 2]
    step, keep, judged = "--step" in words, "--keep" in words, "--judge" in words
    wanted = [x for x in words if not x.startswith("--")]
    start = time.time()
    base = tempfile.mkdtemp(prefix="vulkan-everywhere-")
    to = os.path.join(base, "bloodsack")
    try:
        traces = os.path.join(base, "traces"); os.mkdir(traces)
        layers = f'vulkan.Libraries, vulkan.Traced("{traces}"), vulkan.Beside'.replace("\\", "/") if judged else "vulkan.Backend"
        changed, tested = copy(to, layers)
        wanted = wanted or ["engine/vulkan"] + tested + ["tools/speed"]
        missing = [x for x in wanted if x.startswith("examples/") and x not in changed]
        if missing: sys.exit("everywhere.py: these never open a card with the platform: " + ", ".join(missing))
        # The cache of verdicts would skip what passed before.
        store = judge.store_of()
        # Compiles with all workers first. No backend has that name, so every test that wants the card fails at once.
        ready = compile_environment()
        for package in wanted: subprocess.run(["blood", *store, "test", package, *only], cwd=to, env=ready, capture_output=True)
        print(f"compiled in {time.time() - start:.0f} s", flush=True)
        for f in os.listdir(traces): os.remove(os.path.join(traces, f))
        for package in wanted:
            since, began = time.strftime("%Y-%m-%dT%H:%M:%S"), time.time()
            run = subprocess.run(["blood", *store, "test", package, "--fail-fast", *only], cwd=to, env=test_environment(package, step), capture_output=True, text=True, encoding="utf-8", errors="replace")
            time.sleep(1)
            lines = driver_log(since)
            told = [x for x in run.stdout.splitlines() + run.stderr.splitlines() if "listed=" in x]
            print(f"{package}: {told[-1] if told else 'nothing ran'}, {time.time() - began:.0f} s, new lines in the driver's log: {lines}", flush=True)
            if run.returncode != 0 or lines or not told:
                print(run.stdout[-6000:] + run.stderr[-3000:])
                sys.exit(1)
            files = [os.path.join(traces, f) for f in os.listdir(traces)]
            if files and judge.judge_all(sorted(files, key=os.path.getsize, reverse=True))[2]: sys.exit(1)
            for f in files: os.remove(f)
        if not has_layer(): print("the validation layer of Vulkan is not installed, so none of its rules were checked while this ran")
        print("all passed on the native backend" + (", one pass at a time" if step else ""))
    finally:
        if keep: print("the copy is in " + to)
        else: judge.remove(base)


if __name__ == "__main__":
    main()
