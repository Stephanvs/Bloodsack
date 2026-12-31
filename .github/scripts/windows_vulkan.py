"""Private software Vulkan for runtime proofs. Only --register changes a disposable GitHub runner."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import urllib.parse
from windows_tools import find_tool


# Mesa's release asset digest; Khronos' official tagged source archives are pinned below.
MESA = ("https://github.com/pal1000/mesa-dist-win/releases/download/26.3.3/mesa3d-26.3.3-release-msvc.7z",
        "13e1eac06eae95235d9fc539479e76249aae620073db2a9f3724c25a4d92f48c")
SOURCES = {
    "Vulkan-Headers": ("vulkan-sdk-1.4.370.0", "e5c30210ffe513138552c12f5e3cc98224c9982df6ed93a4b7c76e7a8524ac1e"),
    "Vulkan-Loader": ("vulkan-sdk-1.4.370.0", "9cee8f35624609197e5d9893867bd49b6be2c527099925bf782c916883abaff3"),
}


def download(url, expected, folder, name=None):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (name or Path(urllib.parse.urlsplit(url).path).name)
    if not path.exists():
        pending = path.with_suffix(".partial")
        # Use the normal command-line client identity, with no browser headers or bot exceptions.
        subprocess.run([find_tool("curl"), "--fail", "--location", "--silent", "--show-error", "--retry", "3", "--connect-timeout", "30", "--max-time", "120", "--output", str(pending), url], check=True)
        pending.replace(path)
    with path.open("rb") as source:
        actual = hashlib.file_digest(source, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(f"{path.name}: SHA-256 mismatch: {actual}")
    print(f"Verified {path.name}: {actual}", flush=True)
    return path


def audit_loader(path):
    report = subprocess.check_output([find_tool("llvm-readobj"), "--file-header", "--coff-imports", str(path)], text=True)
    if "IMAGE_FILE_MACHINE_AMD64" not in report:
        raise SystemExit("the cached Vulkan loader is not x86-64")
    names = re.findall(r"^\s+Name: (\S+)\s*$", report, re.M)
    if any(name.lower().startswith(("vcruntime", "msvcp", "concrt", "vcomp")) for name in names):
        raise SystemExit(f"Vulkan loader still imports an optional VC runtime: {names}")
    print(f"Verified x64 static-runtime loader imports: {', '.join(names)}", flush=True)


def build_loader(cache, downloads, work):
    pins = {"sources": {repo: list(pin) for repo, pin in SOURCES.items()}, "arch": "x64", "configuration": "Release", "static_crt": True}
    output, manifest = cache / "vulkan-1.dll", cache / "source.json"
    if output.is_file() and manifest.is_file():
        saved = json.loads(manifest.read_text())
        with output.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        if saved == {**pins, "sha256": digest}:
            audit_loader(output)
            print("Reused the source-verified Khronos loader cache", flush=True)
            return output
    began = time.monotonic()
    work.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="khronos-loader-", dir=work))
    sources = {}
    for repo, (tag, digest) in SOURCES.items():
        archive = download(f"https://github.com/KhronosGroup/{repo}/archive/refs/tags/{tag}.tar.gz", digest, downloads, name=f"{repo}-{tag}.tar.gz")
        destination = root / repo
        destination.mkdir()
        with tarfile.open(archive) as source:
            # Drop the archive wrapper to keep MSVC paths short. Tests/docs are not built; the
            # loader's fuzz corpus also contains names beyond Windows' normal path limit.
            members = []
            for member in source.getmembers():
                parts = member.name.split("/")
                if len(parts) > 1 and parts[1] not in ("tests", "docs", ".github"):
                    members.append(member.replace(name="/".join(parts[1:]), deep=False))
            source.extractall(destination, members=members, filter="data")
        sources[repo] = destination
    version = subprocess.check_output([find_tool("vswhere"), "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationVersion"], text=True).strip()
    major = version.split(".", 1)[0]
    generator = {"17": "Visual Studio 17 2022", "18": "Visual Studio 18 2026"}.get(major)
    if not generator:
        raise SystemExit(f"expected an installed x64 Visual Studio C++ toolchain, found version '{version}'")
    cmake = find_tool("cmake")
    common = ["-G", generator, "-A", "x64"]
    prefix = root / "headers-install"
    subprocess.run([cmake, "-S", str(sources["Vulkan-Headers"]), "-B", str(root / "headers-build"), *common, f"-DCMAKE_INSTALL_PREFIX={prefix}", "-DVULKAN_HEADERS_ENABLE_TESTS=OFF", "-DVULKAN_HEADERS_ENABLE_MODULE=OFF"], check=True)
    subprocess.run([cmake, "--install", str(root / "headers-build"), "--config", "Release"], check=True, stdout=subprocess.DEVNULL)
    build = root / "loader-build"
    subprocess.run([cmake, "-S", str(sources["Vulkan-Loader"]), "-B", str(build), *common, f"-DCMAKE_PREFIX_PATH={prefix}", "-DBUILD_TESTS=OFF", "-DUPDATE_DEPS=OFF", "-DDYNAMIC_LINK_MSVC_RUNTIME_LIBRARY=OFF"], check=True)
    subprocess.run([cmake, "--build", str(build), "--config", "Release", "--target", "vulkan", "--parallel", os.environ.get("JOBS", "2")], check=True)
    made = build / "loader/Release/vulkan-1.dll"
    audit_loader(made)
    cache.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(made, output)
    with output.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    manifest.write_text(json.dumps({**pins, "sha256": digest}, indent=2))
    print(f"Built pinned Khronos x64 Release loader with static CRT in {time.monotonic() - began:.2f}s", flush=True)
    return output


def install(folder, downloads, register=False, cache=None):
    if os.name != "nt":
        raise SystemExit("this proof driver is for Windows x86-64")
    if register and (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise SystemExit("--register is restricted to a disposable GitHub-hosted runner")
    mesa = download(*MESA, downloads)
    loader = build_loader(cache or folder / "loader-cache", downloads, folder / "build")
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run([find_tool("7z"), "x", str(mesa), f"-o{folder / 'mesa'}", "x64\\*", "-y"], check=True, stdout=subprocess.DEVNULL)
    loader_file = folder / "vulkan-1.dll"
    shutil.copyfile(loader, loader_file)
    icd = folder / "mesa/x64/lvp_icd.x86_64.json"
    if not icd.is_file():
        raise SystemExit("Mesa archive has no x86-64 lavapipe ICD")
    if register:
        import winreg
        shutil.copyfile(loader_file, Path(os.environ["SystemRoot"]) / "System32/vulkan-1.dll")
        with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\Khronos\\Vulkan\\Drivers", access=winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as key:
            winreg.SetValueEx(key, str(icd.resolve()), 0, winreg.REG_DWORD, 0)
        print("Registered the graphics loader and software ICD on this disposable runner. No VC runtime was installed.", flush=True)
    if os.environ.get("GITHUB_ENV"):
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as target:
            target.write(f"WINDOWS_VULKAN_LOADER={loader_file.resolve()}\nWINDOWS_VULKAN_ICD={icd.resolve()}\n")
    return loader_file.resolve(), icd.resolve()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--downloads", type=Path, default=Path(".ci-cache/downloads"))
    parser.add_argument("--register", action="store_true")
    parser.add_argument("--loader-cache", type=Path)
    args = parser.parse_args()
    install(args.folder.resolve(), args.downloads.resolve(), args.register, args.loader_cache.resolve() if args.loader_cache else None)
