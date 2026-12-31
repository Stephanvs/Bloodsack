#!/usr/bin/env python3
"""Install the official pinned Slang release for the macOS arm64 rendering checks."""
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import urllib.request

VERSION = "2026.24.2"
NAME = f"slang-{VERSION}-macos-aarch64.tar.gz"
# Digest of this asset in shader-slang/slang's official v2026.24.2 release.
SHA256 = "e32ec16326f23a1fe707d8006c185497f74e85075645ecf87c628d7d7b1f362f"


def install(root):
    if platform.system() != "Darwin" or platform.machine().lower() not in ("arm64", "aarch64"):
        raise SystemExit("this Slang archive is for macOS arm64")
    downloads = root / ".ci-cache/downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    archive = downloads / NAME
    if not archive.exists():
        pending = archive.with_suffix(".partial")
        url = f"https://github.com/shader-slang/slang/releases/download/v{VERSION}/{NAME}"
        with urllib.request.urlopen(url, timeout=120) as source, pending.open("wb") as target:
            shutil.copyfileobj(source, target)
        pending.replace(archive)
    with archive.open("rb") as source:
        actual = hashlib.file_digest(source, "sha256").hexdigest()
    if actual != SHA256:
        raise SystemExit(f"{NAME}: SHA-256 mismatch (expected {SHA256}, got {actual})")
    destination = root / ".ci-tools/slang"
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    with tarfile.open(archive) as source:
        source.extractall(destination, filter="data")
    executable = destination / "bin/slangc"
    if not executable.exists():
        executable = destination / "slangc"
    # slangc writes its version to the error stream.
    reported = subprocess.check_output(
        [str(executable), "-version"], text=True, stderr=subprocess.STDOUT
    ).strip()
    if not re.search(rf"\b{re.escape(VERSION)}\b", reported):
        raise SystemExit(f"unexpected Slang version: {reported}")
    print(f"Verified {NAME}: {actual}\n{reported}", flush=True)
    if "GITHUB_ENV" in os.environ:
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as target:
            target.write(f"SLANGC={executable.resolve()}\n")
    return executable


if __name__ == "__main__":
    install(Path(__file__).resolve().parents[2])
