"""Validate requested WGSL modules and compute layouts without dispatching GPU work.

python engine/wgpu/shader_test.py --profile native|baseline
The baseline profile uses WebGPU's default limits with the same available optional
features as the native host. It is not a browser run. Graphics stages get module
validation; compute entries also get a real implicit-layout pipeline.
"""
from pathlib import Path
import argparse
import json
import os
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "engine" / "wgpu"
PACKAGES = ("render", "lens", "light", "air", "vfx", "light2", "gpu", "liquid")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("native", "baseline"), default="native")
    args = parser.parse_args()
    output = ROOT / ".scratch" / "wgpu" / "shaders"
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    manifest = []
    for package in PACKAGES:
        source = (PACKAGE / f"web_{package}.blood").read_text(encoding="utf-8")
        pattern = r'^        "([^"]+)" => \(("(?:[^"\\]|\\.)*"), ("(?:[^"\\]|\\.)*")\)'
        for entry, code, why in re.findall(pattern, source, re.M):
            code, why = json.loads(code), json.loads(why)
            row = {"key": f"{package}.{entry}", "translated": bool(code), "compiler_error": why}
            rows.append(row)
            if code:
                path = output / f"{package}-{entry}.wgsl"
                path.write_text(code, encoding="utf-8", newline="\n")
                compute = int("@compute" in code)
                row["stage"] = "compute" if compute else "graphics"
                manifest.append(f"{compute} {entry} {row['key']} {path.relative_to(ROOT).as_posix()}\n")
    path = output / "manifest.txt"
    path.write_text("".join(manifest), encoding="utf-8", newline="\n")
    vendor = PACKAGE / "vendor" / "wgpu"
    windows = os.name == "nt"
    exe = output / ("shader_tests.exe" if windows else "shader_tests")
    command = ["clang", "-std=gnu17", "-O1", "-I", str(vendor / "include"),
               str(PACKAGE / "shader_tests.c"), "-o", str(exe)]
    if windows:
        command += ["-D_CRT_SECURE_NO_WARNINGS", str(vendor / "lib" / "wgpu_native.lib")]
        command += [f"-l{x}" for x in (
            "ws2_32", "bcrypt", "d3dcompiler", "opengl32", "gdi32", "user32", "ole32",
            "oleaut32", "propsys", "runtimeobject", "userenv", "ntdll", "advapi32", "shell32")]
    else:
        command += [str(vendor / "lib" / "libbloodsack_wgpu.a"), "-ldl", "-lpthread", "-lm"]
    subprocess.run(command, cwd=ROOT, check=True)
    result = subprocess.run([str(exe), args.profile, str(path.relative_to(ROOT))],
                            cwd=ROOT, check=True, capture_output=True, text=True)
    (output / f"{args.profile}.log").write_text(result.stdout + result.stderr, encoding="utf-8", newline="\n")
    checked = {}
    for line in result.stdout.splitlines():
        if line.startswith("LIMITS\t"):
            print(line)
            continue
        status, key, phase, why = line.split("\t", 3)
        checked[key] = {"status": status, "phase": phase, "error": why}
    for row in rows:
        if row["translated"]:
            row.update(checked[row["key"]])
    (output / f"{args.profile}.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    for package in PACKAGES:
        part = [r for r in rows if r["key"].startswith(package + ".")]
        translated = sum(r["translated"] for r in part)
        valid = sum(r.get("status") == "PASS" for r in part)
        print(f"{package}: {translated}/{len(part)} translated; {valid}/{translated} modules/compute layouts accepted")
        for row in part:
            if row.get("status") == "FAIL":
                print(f"  FAIL {row['key']}: {row['error'][:1200]}")


if __name__ == "__main__":
    main()
