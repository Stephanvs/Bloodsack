"""Audit and start a packed 3D game with app-local VC runtime blockers, including a negative control."""
import argparse
import ctypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from windows_tools import find_tool


RUNTIMES = ("VCRUNTIME140.dll", "VCRUNTIME140_1.dll")


def run(args, cwd, env=None, expected=0):
    result = subprocess.run([str(x) for x in args], cwd=cwd, env=env, text=True, capture_output=True, timeout=180)
    if result.returncode != expected:
        print(result.stdout + result.stderr, flush=True)
        raise SystemExit(f"{Path(args[0]).name}: exit {result.returncode & 0xffffffff:#x}, wanted {expected:#x}")
    return result


def imports(path):
    text = subprocess.check_output([find_tool("llvm-readobj"), "--coff-imports", str(path)], text=True)
    return re.findall(r"^\s+Name: (\S+)\s*$", text, re.M)


def audit(path):
    names = imports(path)
    print(f"{path.name}: {', '.join(names)}", flush=True)
    forbidden = [name for name in names if name.lower().startswith(("vcruntime", "msvcp", "concrt", "vcomp"))]
    if forbidden:
        raise SystemExit(f"{path.name} still imports optional Microsoft runtimes: {forbidden}")


def prove(program, loader, icd, work):
    # Children inherit this process error mode. Loader errors must never open a desktop dialog.
    ctypes.WinDLL("kernel32", use_last_error=True).SetErrorMode(0x0001 | 0x0002 | 0x8000)
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="no-vcruntime-", dir=work, delete=False) as temporary:
        root = Path(temporary)
        packed = root / "packed"
        shutil.copytree(program.parent, packed)
        exe = packed / program.name
        audit(exe)
        for dll in packed.glob("*.dll"):
            audit(dll)
        audit(loader)
        audit(icd.parent / "vulkan_lvp.dll")
        shutil.copyfile(loader, packed / "vulkan-1.dll")
        (root / "poison.c").write_text("void bloodsack_runtime_blocker(void) {}\n")
        run([find_tool("clang"), "-c", "poison.c", "-o", "poison.obj"], root)
        run([find_tool("lld-link"), "/dll", "/noentry", "/nodefaultlib", "/export:bloodsack_runtime_blocker", "/out:blocker.dll", "poison.obj"], root)
        (root / "control.c").write_text("__declspec(dllimport) void __C_specific_handler(void);\nint main(void) { void (*volatile imported)(void) = __C_specific_handler; return imported ? 0 : 1; }\n")
        run([find_tool("clang"), "control.c", "-fuse-ld=lld", "-fms-runtime-lib=dll", "-o", "control.exe"], root)
        if "VCRUNTIME140.dll" not in imports(root / "control.exe"):
            raise SystemExit("negative control has lost its VC runtime dependency")
        run([root / "control.exe"], root)
        for name in RUNTIMES:
            shutil.copyfile(root / "blocker.dll", packed / name)
        shutil.copyfile(root / "control.exe", packed / "control.exe")
        # A valid DLL with no CRT exports wins app-local lookup over System32. A dependent image
        # fails at load time with STATUS_ENTRYPOINT_NOT_FOUND; no system DLL is hidden or changed.
        run([packed / "control.exe"], root, expected=0xC0000139)
        print("PASS negative control: the app-local blocker prevents loading the installed VC runtime.", flush=True)
        env = {"SystemRoot": os.environ["SystemRoot"], "VK_DRIVER_FILES": str(icd),
               "VK_LOADER_LAYERS_DISABLE": "~all~", "SDL_AUDIO_DRIVER": "dummy", "LP_NUM_THREADS": "2"}
        for attempt in range(2):
            picture = root / f"frame-{attempt}.png"
            result = run([exe, "--offscreen", "--frames", "3", "--png", picture], root, env=env)
            if not picture.is_file() or picture.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
                raise SystemExit("the packed game produced no PNG")
            print(f"PASS packed game: three frames with private lavapipe, no PATH, no VC runtime, attempt {attempt + 1}.", flush=True)
        for extra in (["--backend-link"], ["--backend-link", "--webgpu"]):
            run([exe, *extra], root, env=env)
        print("PASS native Vulkan and WebGPU initialization beside SDL and voice, with VC runtime blocked.", flush=True)
        trapped = subprocess.run([exe, "--runtime-trap"], cwd=root, env=env, text=True, capture_output=True, timeout=30)
        trace = trapped.stdout + trapped.stderr
        if trapped.returncode == 0 or "runtime_trap" not in trace:
            print(trace, flush=True)
            raise SystemExit("Blood's intentional assertion did not retain its named stack trace")
        print("PASS Blood assertion stack trace: runtime_trap remains named with static vcruntime.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    parser.add_argument("--loader", type=Path, required=True)
    parser.add_argument("--icd", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    prove(args.program.resolve(), args.loader.resolve(), args.icd.resolve(), args.work.resolve())
