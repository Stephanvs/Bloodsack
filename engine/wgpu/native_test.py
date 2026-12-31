"""Build and run the standalone native-host checks; --stress adds three 100000-submit runs.

Run GPU timing through the team's GPU scheduler. This script does not acquire a lock.
"""
from pathlib import Path
import os
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
package = root / "engine" / "wgpu"
vendor = package / "vendor" / "wgpu"
out = root / ".scratch" / "wgpu"
out.mkdir(parents=True, exist_ok=True)
windows = os.name == "nt"
exe = out / ("native_tests.exe" if windows else "native_tests")
command = ["clang", "-std=gnu17", "-O1", "-I", str(vendor / "include"),
           str(package / "native_tests.c"), "-o", str(exe)]
if windows:
    command += ["-D_CRT_SECURE_NO_WARNINGS", str(vendor / "lib" / "wgpu_native.lib")]
    command += [f"-l{x}" for x in (
        "ws2_32", "bcrypt", "d3dcompiler", "opengl32", "gdi32", "user32", "ole32",
        "oleaut32", "propsys", "runtimeobject", "userenv", "ntdll", "advapi32", "shell32")]
else:
    command += [str(vendor / "lib" / "libbloodsack_wgpu.a"), "-ldl", "-lpthread", "-lm"]
subprocess.run(command, cwd=root, check=True)
subprocess.run([str(exe), *sys.argv[1:]], cwd=root, check=True)
