#!/usr/bin/env python3
"""Install the workspace's pinned official Blood archive, verifying it even on a cache hit."""
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile


# From anomalyco/blood v0.0.30's SHA256SUMS.txt and release asset digests.
RELEASES = {
    "0.0.30": {
        "Linux": ("linux-x86_64.tar.gz", "634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab"),
        "Windows": ("windows-x86_64.zip", "cd2afe5aeeb4a63d72cf7800b27bb349a99b069ddbae7592852778dbf9fddbec"),
        "Darwin": ("macos-arm64.tar.gz", "302e8fa1c7cdf15822870f8c4577eb7fd1f4796f06beedba6f545f2ac55007ed"),
    }
}


def install(root):
    version = re.search(r'^\s*toolchain: "([^"]+)"$', (root / "workspace.blood").read_text(), re.M).group(1)
    system, machine = platform.system(), platform.machine().lower()
    architectures = ("arm64", "aarch64") if system == "Darwin" else ("amd64", "x86_64")
    if system not in RELEASES[version] or machine not in architectures:
        raise SystemExit(f"CI has no verified Blood release for {system}/{machine}")
    suffix, expected = RELEASES[version][system]
    name = f"blood-{version}-{suffix}"
    downloads = root / ".ci-cache" / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    archive = downloads / name
    if not archive.exists():
        pending = archive.with_suffix(".partial")
        with urllib.request.urlopen(f"https://github.com/anomalyco/blood/releases/download/v{version}/{name}", timeout=120) as source, pending.open("wb") as target:
            shutil.copyfileobj(source, target)
        pending.replace(archive)
    with archive.open("rb") as source:
        actual = hashlib.file_digest(source, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(f"{name}: SHA-256 mismatch (expected {expected}, got {actual})")
    # Never trust a cached extracted executable or std-store. Only archives are cached.
    destination = root / ".ci-tools" / "blood"
    if os.name == "nt":
        # The release's std-store has long content-addressed paths.
        destination = Path("\\\\?\\" + str(destination.resolve()))
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as source:
            source.extractall(destination)
    else:
        with tarfile.open(archive) as source:
            source.extractall(destination, filter="data")
    binary = "blood.exe" if os.name == "nt" else "blood"
    executable = destination / "bin" / binary
    if not executable.exists():
        executable = destination / binary
    reported = subprocess.check_output([str(executable), "--version"], text=True).strip()
    if not re.search(rf"\b{re.escape(version)}\b", reported):
        raise SystemExit(f"unexpected compiler version: {reported}")
    print(f"Verified {name}: {actual}\n{reported}", flush=True)
    if "GITHUB_PATH" in os.environ:
        with open(os.environ["GITHUB_PATH"], "a", encoding="utf-8") as target:
            target.write(str(executable.parent).removeprefix("\\\\?\\") + "\n")
    return executable


if __name__ == "__main__":
    install(Path(__file__).resolve().parents[2])
