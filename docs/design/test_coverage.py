#!/usr/bin/env python3
"""Run the root tests supported here and name every omitted test. The policy is coverage.json."""
import glob
import json
import os
from pathlib import Path
import re
import subprocess
import sys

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


def windows(policy, packages):
    # Ask the compiler for actual test names, including tests in ordinary source files.
    listed = subprocess.run(["blood", "--json", "test", "--list", "--all-reaching", *packages], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if listed.returncode:
        print(listed.stdout + listed.stderr)
        return listed.returncode
    choices = json.loads(listed.stdout)["choices"]
    paths = {test["path"] for test in choices}
    test_names = {test["name"] for test in choices}
    stale = (set(policy["files"]) - paths) | (set(policy["tests"]) - test_names)
    if stale:
        raise SystemExit(f"coverage list has tests that no longer exist: {sorted(stale)}")
    selected, omitted = [], []
    for test in choices:
        reason = policy["files"].get(test["path"]) or policy["tests"].get(test["name"])
        if reason:
            omitted.append(f'{test["name"]} ({test["path"]}): {reason}')
        else:
            selected.append(test["name"])
    if not selected:
        raise SystemExit("no Windows tests selected")
    print(f"coverage: {len(selected)} Windows test definitions selected", flush=True)
    result = 0
    try:
        # Exact filters keep the runnable tests in a mixed file. Limit command length on Windows.
        command = ["blood", "test", "--all-reaching", "--exact"]
        for name in selected:
            if sum(len(arg) + 3 for arg in command) + len(name) > 12000:
                result = subprocess.call(command, cwd=ROOT) or result
                command = ["blood", "test", "--all-reaching", "--exact"]
            command.extend(["-k", name])
        result = subprocess.call(command, cwd=ROOT) or result
    finally:
        report(omitted, policy["reason"] + " WARP pictures are not covered: SDL 3.4.22 has no option to select the WARP adapter; it selects the highest-performance DXGI adapter.")
    return result


def main():
    host = sys.argv[1]
    policies = json.loads((ROOT / "docs/design/coverage.json").read_text(encoding="utf-8"))
    policy = policies[host]
    if host == "windows":
        return windows(policy, policies["linux"]["packages"])
    excluded = set(policy["packages"])
    known = members()
    if missing := excluded - set(known):
        raise SystemExit(f"coverage list has packages that no longer exist: {sorted(missing)}")
    selected = [path for path in known if path not in excluded]
    if not selected:
        raise SystemExit("no packages selected")
    print(f"coverage: {len(selected)} packages selected; new packages are included by default", flush=True)
    result = 1
    try:
        result = subprocess.call(["blood", "test", "--all-reaching", *selected], cwd=ROOT)
    finally:
        report(names(sorted(excluded)), policy["reason"])
    return result


if __name__ == "__main__":
    sys.exit(main())
