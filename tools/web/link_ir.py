"""Compile Blood's wasm --emit ir directory, or link objects built on another machine.

python tools/web/link_ir.py probe.ll objects --objects
python tools/web/link_ir.py probe.ll objects --link probe.wasm
This uses installed clang/wasm-ld, changes no toolchain and preserves the manifest's flags.
"""
import argparse
import concurrent.futures
import pathlib
import shlex
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("ir", type=pathlib.Path)
p.add_argument("objects", type=pathlib.Path)
p.add_argument("--objects", action="store_true", dest="compile")
p.add_argument("--link", type=pathlib.Path)
p.add_argument("--library", action="store_true")
a = p.parse_args()
manifest = (a.ir / "MANIFEST.txt").read_text()
flags = shlex.split(next(x.removeprefix("cflags: ") for x in manifest.splitlines() if x.startswith("cflags: ")))
assert any(x.startswith("--target=wasm32") for x in flags), "not a wasm manifest"
names = [x.split()[0] for x in manifest.splitlines() if x[:4].isdigit() and x.split()[0].endswith(".ll")]
a.objects.mkdir(parents=True, exist_ok=True)
if a.compile:
    def compile_one(name):
        subprocess.run(["clang", "-c", *flags, str(a.ir / name), "-o", str(a.objects / (name + ".o"))], check=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(compile_one, names))
    print(f"compiled {len(names)} wasm objects")
if a.link:
    args = ["wasm-ld", "--gc-sections", "--stack-first", "-z", "stack-size=1048576", "--export-memory", "--export-if-defined=__wasm_call_ctors"]
    if a.library:
        args += ["--no-entry", "--allow-undefined"]
    subprocess.run([*args, *(str(a.objects / (name + ".o")) for name in names), "-o", str(a.link)], check=True)
    print(f"linked {a.link}: {a.link.stat().st_size} bytes")
