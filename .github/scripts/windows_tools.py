"""Resolve Windows proof tools explicitly; export absolute paths for subsequent runner steps."""
import os
from pathlib import Path
import shutil
import subprocess


ENV = {"clang": "BLOOD_CC", "lld-link": "BLOODSACK_LLD_LINK", "llvm-readobj": "BLOODSACK_LLVM_READOBJ", "7z": "BLOODSACK_7Z", "curl": "BLOODSACK_CURL", "cmake": "BLOODSACK_CMAKE", "vswhere": "BLOODSACK_VSWHERE"}


def find_tool(name):
    override = os.environ.get(ENV.get(name, ""), "")
    if override:
        found = shutil.which(override)
        if not found:
            raise SystemExit(f"{name}: configured path does not exist: {override}")
        return str(Path(found).resolve())
    candidates = []
    if name in ("lld-link", "llvm-readobj"):
        candidates.append(Path(find_tool("clang")).parent / f"{name}.exe")
    found = shutil.which(name)
    if found:
        candidates.append(Path(found))
    if name == "7z":
        candidates.append(Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "7-Zip/7z.exe")
    if name == "vswhere":
        candidates.append(Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Microsoft Visual Studio/Installer/vswhere.exe")
    for path in candidates:
        if path.is_file():
            return str(path.resolve())
    raise SystemExit(f"{name}: not found in PATH or its standard installation folder; cannot run the portability proof")


def main():
    for name in (*ENV, "blood"):
        path = find_tool(name)
        option = "i" if name == "7z" else "-help" if name == "vswhere" else "--version"
        report = subprocess.check_output([path, option], text=True, errors="replace", timeout=30)
        first = next((line for line in report.splitlines() if any(c.isdigit() for c in line)), report.strip())
        print(f"{name}: {path}\n  {first}", flush=True)
        if name in ENV and os.environ.get("GITHUB_ENV"):
            with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as target:
                target.write(f"{ENV[name]}={path}\n")


if __name__ == "__main__":
    main()
