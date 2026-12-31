"""Fetch only the pinned wgpu-native files into this package. No cache cleanup or system installation."""
import argparse
import hashlib
from pathlib import Path
import sys
import urllib.request
import zipfile

VERSION = "v29.0.1.1"
PINS = {
    "windows": ("wgpu-windows-x86_64-msvc-release.zip", "7e67d7445c42aeb85e30f88930fd8d7d83ee769e3390aeb1ada75ebf3cf78132"),
    "linux": ("wgpu-linux-x86_64-release.zip", "95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", choices=PINS, default="windows" if sys.platform == "win32" else "linux")
    parser.add_argument("--archive", type=Path, help="verify an already downloaded archive")
    args = parser.parse_args()
    name, expected = PINS[args.platform]
    target = Path(__file__).resolve().parent / "vendor" / "wgpu"
    target.mkdir(parents=True, exist_ok=True)
    archive = args.archive or target / name
    if not archive.exists():
        urllib.request.urlretrieve(f"https://github.com/gfx-rs/wgpu-native/releases/download/{VERSION}/{name}", archive)
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit("wgpu-native checksum mismatch; no files extracted")
    with zipfile.ZipFile(archive) as source:
        for item in source.infolist():
            parts = Path(item.filename).parts
            if not parts or parts[0] not in ("include", "lib") or ".." in parts or item.is_dir():
                continue
            # A distinct archive name makes -l select static linking even when the release also has a .so.
            if args.platform == "linux" and parts == ("lib", "libwgpu_native.a"):
                path = target / "lib" / "libbloodsack_wgpu.a"
            elif args.platform == "linux" and parts[0] == "lib":
                continue
            else:
                path = target.joinpath(*parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read(item))
    print(f"wgpu-native {VERSION}: {args.platform}, SHA-256 verified")


if __name__ == "__main__":
    main()
