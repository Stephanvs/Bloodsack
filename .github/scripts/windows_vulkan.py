"""Private software Vulkan for runtime proofs. Only --register changes a disposable GitHub runner."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import urllib.request
import zipfile


# Digests published in the GitHub release assets and https://vulkan.lunarg.com/sdk/files.json.
MESA = ("https://github.com/pal1000/mesa-dist-win/releases/download/26.3.3/mesa3d-26.3.3-release-msvc.7z",
        "13e1eac06eae95235d9fc539479e76249aae620073db2a9f3724c25a4d92f48c")
LOADER = ("https://sdk.lunarg.com/sdk/download/1.4.370.0/windows/VulkanRT-X64-1.4.370.0-Components.zip",
          "c6da9e9a9cd77302e93fa4d1c5e1bbe7587abad80108d5dbebebe0d9ee9dd82f")


def download(url, expected, folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / url.rsplit("/", 1)[1]
    if not path.exists():
        with urllib.request.urlopen(url, timeout=120) as source, path.with_suffix(".partial").open("wb") as target:
            shutil.copyfileobj(source, target)
        path.with_suffix(".partial").replace(path)
    actual = hashlib.file_digest(path.open("rb"), "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(f"{path.name}: SHA-256 mismatch: {actual}")
    print(f"Verified {path.name}: {actual}", flush=True)
    return path


def install(folder, downloads, register=False):
    if os.name != "nt":
        raise SystemExit("this proof driver is for Windows x86-64")
    if register and (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise SystemExit("--register is restricted to a disposable GitHub-hosted runner")
    mesa = download(*MESA, downloads)
    loader = download(*LOADER, downloads)
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run([shutil.which("7z") or "C:/Program Files/7-Zip/7z.exe", "x", str(mesa), f"-o{folder / 'mesa'}", "x64\\*", "-y"], check=True, stdout=subprocess.DEVNULL)
    loader_file = folder / "vulkan-1.dll"
    with zipfile.ZipFile(loader) as archive:
        loader_file.write_bytes(archive.read("VulkanRT-X64-1.4.370.0-Components/x64/vulkan-1.dll"))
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
    args = parser.parse_args()
    install(args.folder.resolve(), args.downloads.resolve(), args.register)
