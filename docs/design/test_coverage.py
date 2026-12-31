#!/usr/bin/env python3
"""Run the root tests supported here and name every omitted test. The policy is coverage.json."""
import glob
import contextlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def members():
    source = (ROOT / "workspace.blood").read_text(encoding="utf-8")
    patterns = re.findall(r'"([^"]+)"', re.search(r"members:\s*\[([^]]+)\]", source).group(1))
    return sorted({Path(path).relative_to(ROOT).as_posix() for pattern in patterns
                   for path in glob.glob(str(ROOT / pattern)) if (Path(path) / "package.blood").is_file()})


def names(packages):
    found = []
    for package in packages:
        for path in sorted((ROOT / package).rglob("*.blood")):
            text = path.read_text(encoding="utf-8")
            space = re.search(r"^namespace\s+(\S+)", text, re.M)
            for name in re.findall(r'^test "((?:[^"\\]|\\.)*)"', text, re.M):
                found.append(f"{space.group(1) if space else package}.{name} ({path.relative_to(ROOT).as_posix()})")
    return found


def report(omitted, reason):
    lines = [f"not covered here: {len(omitted)} named tests", reason, *omitted]
    print("\n".join(lines), flush=True)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as target:
            target.write(f"\n### Tests not covered here ({len(omitted)})\n\n{reason}\n\n")
            target.write("<details><summary>Test names</summary>\n\n" + "\n".join(f"- {name}" for name in omitted) + "\n\n</details>\n")


def inventory():
    listed = subprocess.run(["blood", "--json", "test", "--list"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if listed.returncode:
        raise SystemExit(listed.stdout + listed.stderr)
    return json.loads(listed.stdout)


def in_packages(test, packages):
    return any(test["path"].startswith(package + "/") for package in packages)


def exact(selected):
    if not selected:
        raise SystemExit("no tests selected")
    base = ["blood", "test", "--all-reaching", "--exact"]
    command = base.copy()
    result = 0
    limit = 12000 if os.name == "nt" else 1000000
    for name in selected:
        if sum(len(arg) + 3 for arg in command) + len(name) > limit:
            result = subprocess.call(command, cwd=ROOT) or result
            command = base.copy()
        command.extend(["-k", name])
    return subprocess.call(command, cwd=ROOT) or result


def shards(tests, count=4):
    # Keep packages whole and place larger packages first. New packages join automatically.
    groups = {}
    for test in tests:
        package = "/".join(test["path"].split("/")[:2])
        groups.setdefault(package, []).append(test)
    out = [[] for _ in range(count)]
    for package, group in sorted(groups.items(), key=lambda item: (-len(item[1]), item[0])):
        lane = min(range(count), key=lambda index: (len(out[index]), index))
        out[lane].extend(group)
    return out


def filtered(policy, packages, label):
    # Ask the compiler for actual test names, including tests in ordinary source files.
    listing = inventory()
    choices = [test for test in listing["choices"] if in_packages(test, packages)]
    test_names = {test["name"] for test in choices}
    stale = {path for path in policy["files"] if not (ROOT / path).is_file()} | ((set(policy["tests"]) | set(policy.get("allow_tests", []))) - test_names)
    if stale:
        raise SystemExit(f"coverage list has tests that no longer exist: {sorted(stale)}")
    selected, omitted = [], []
    unavailable = {}
    # A symlink test otherwise returns without an assertion on a restricted Windows account.
    for name in policy.get("symlink_tests", []):
        try:
            with tempfile.TemporaryDirectory(prefix="bloodsack-ci-link-") as folder:
                path = Path(folder)
                (path / "target").write_text("probe")
                (path / "link").symlink_to("target")
        except OSError:
            unavailable[name] = "this runner cannot create symbolic links"
    for test in choices:
        reason = unavailable.get(test["name"]) or policy["tests"].get(test["name"])
        if not reason and test["name"] not in policy.get("allow_tests", []):
            reason = policy["files"].get(test["path"])
        if reason:
            omitted.append(f'{test["name"]} ({test["path"]}): {reason}')
        else:
            selected.append(test["name"])
    if not selected:
        raise SystemExit("no tests selected")
    for excluded in listing.get("exclusions", []):
        if isinstance(excluded, dict) and excluded.get("name"):
            omitted.append(f'{excluded["name"]}: {excluded.get("why", excluded.get("reason", "compiler target exclusion"))}')
    print(f"coverage: {len(selected)} {label} test definitions selected", flush=True)
    result = 0
    try:
        result = exact(selected)
    finally:
        report(omitted, policy["reason"])
    return result


def windows(policy, packages):
    return filtered(policy, packages, "Windows")


def windows_scope(policy, packages, part):
    if part == "all":
        return policy, packages
    if part == "native":
        packages = [path for path in packages if path.startswith("engine/")]
    elif part == "phys3":
        packages = ["examples/phys3_check"]
    elif part == "games":
        packages = [path for path in packages if not path.startswith("engine/") and path != "examples/phys3_check"]
    else:
        raise SystemExit(f"unknown Windows part: {part}")
    spaces = [re.search(r'\bname:\s*"([^"]+)"', (ROOT / path / "package.blood").read_text(encoding="utf-8")).group(1) for path in packages]
    policy = {**policy, "files": {path: why for path, why in policy["files"].items() if any(path.startswith(package + "/") for package in packages)},
              "tests": {name: why for name, why in policy["tests"].items() if any(name.startswith(space + ".") for space in spaces)},
              "allow_tests": [name for name in policy.get("allow_tests", []) if any(name.startswith(space + ".") for space in spaces)],
              "symlink_tests": [name for name in policy.get("symlink_tests", []) if any(name.startswith(space + ".") for space in spaces)]}
    return policy, packages


def main():
    host = sys.argv[1]
    policies = json.loads((ROOT / "docs/design/coverage.json").read_text(encoding="utf-8"))
    if host == "tools-packages":
        known = members()
        excluded = set(policies["linux"].get("optional_packages", [])) & set(known)
        with contextlib.redirect_stdout(sys.stderr):
            if excluded:
                report(names(sorted(excluded)), policies["linux"]["optional_reason"])
        print("\n".join(path for path in known if path.startswith(("engine/", "examples/")) and path not in excluded))
        return 0
    policy = policies[host]
    if host == "windows":
        portable = policies["linux"]
        optional = set(portable.get("optional_packages", []))
        policy, packages = windows_scope(policy, [path for path in portable["packages"] if path not in optional], sys.argv[2] if len(sys.argv) > 2 else "all")
        try:
            return windows(policy, packages)
        finally:
            if optional:
                report(names(sorted(optional & set(members()))), portable["optional_reason"])
    if host == "linux-native":
        return filtered(policy, policy["packages"], "Linux SDL")
    excluded = set(policy["packages"])
    known = members()
    if missing := excluded - set(known):
        raise SystemExit(f"coverage list has packages that no longer exist: {sorted(missing)}")
    optional = set(policy.get("optional_packages", [])) & set(known)
    excluded |= optional
    selected = [path for path in known if path not in excluded]
    if not selected:
        raise SystemExit("no packages selected")
    print(f"coverage: {len(selected)} packages selected; new packages are included by default", flush=True)
    listing = inventory()
    tests = [test for test in listing["choices"] if in_packages(test, selected)]
    if len(sys.argv) > 2:
        shard = int(sys.argv[2])
        if shard not in range(4):
            raise SystemExit("root shard must be 0, 1, 2 or 3")
        tests = shards(tests)[shard]
        print(f"coverage: shard {shard + 1}/4, {len(tests)} exact test definitions", flush=True)
    result = 1
    try:
        result = exact([test["name"] for test in tests])
    finally:
        reason = policy["reason"] + (" " + policy["optional_reason"] if optional else "")
        report(names(sorted(excluded)), reason)
    return result


if __name__ == "__main__":
    sys.exit(main())
