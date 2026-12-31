"""Make the same isolated newcomer game for Windows and old-Linux runtime proofs."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import time


ROOT = Path(__file__).resolve().parents[2]
WINDOWS_MAIN = '''priv fn runtime_trap() { assert false }

pub fn main() -> u8 needs { platform.Computer } {
    let args = std.os.args()
    if args.contains("--runtime-trap") { runtime_trap() }
    if args.contains("--backend-link") {
        provide { platform.Plain, vulkan.Backend, wgpu.Backend } { return backend_link() }
    }
    let png: str = ""
    for i in 0..args.len() { if args[i] == "--png" && i + 1 < args.len() { png = args[i + 1].clone() } }
    let how = platform.DesktopOptions { name: "runtime_trial", hidden: true, frames: 3, png, gpu: platform.GpuOptions { backend: .NativeVulkan, or_sdl: false } }
    try {
        provide { platform.Native, vulkan.Backend, screen.Screen, platform.Desktop(how) } {
            sack.run_with<World> { w => screen.show(w.front.ui) }?
        }
        0
    } catch {
        platform.Error { what, why } => { std.sys.Stdio.eprintln("runtime trial: $what: $why"); 1 }
        sack.HostError { why } => { std.sys.Stdio.eprintln("runtime trial: $why"); 1 }
    }
}
'''
BACKENDS = '''
priv fn backend_link() -> u8 needs { platform.Computer, platform.Plain, wgpu.Host } {
    try {
        let p = platform.start(video: false)?
        defer platform.stop(move p)
        let g = if std.os.args().contains("--webgpu") { wgpu.open(true)? } else { platform.open_gpu(p, backend: .NativeVulkan, or_sdl: false)? }
        defer g.close()
        0
    } catch { _ => 1 }
}
'''


def command(args, cwd):
    began = time.monotonic()
    subprocess.run([str(x) for x in args], cwd=cwd, check=True)
    print(f"PASS {' '.join(str(x) for x in args[:3])}: {time.monotonic() - began:.2f}s", flush=True)


def prepare(tool, game, windows):
    command([tool, "new", game, "--3d"], ROOT)
    if windows:
        command([tool, "add", "vulkan", "wgpu"], game)
        shutil.copytree(ROOT / "engine/wgpu/vendor", game / "engine/wgpu/vendor", dirs_exist_ok=True)
        manifest = game / "game/package.blood"
        manifest.write_text(manifest.read_text().replace('    version: "0.1.0"', '    version: "0.1.0"\n    ffi: Ffi {}'))
    source = game / "game/game.blood"
    text = source.read_text()
    text = text.replace("pub fn main() -> u8 needs { platform.Computer } {", '''priv fn runtime_trap() { assert false }

pub fn main() -> u8 needs { platform.Computer } {
    if std.os.args().contains("--runtime-trap") { runtime_trap() }''')
    if windows:
        text = text[:text.index("priv fn runtime_trap()")] + WINDOWS_MAIN + BACKENDS
    source.write_text(text)


def build(work, windows):
    work.mkdir(parents=True, exist_ok=True)
    tool = work / ("sack.exe" if windows else "sack")
    command(["blood", "build", "sack_tool.main", "--dev", "-o", tool], ROOT)
    game = work / "runtime_trial"
    prepare(tool, game, windows)
    if windows:
        dev = work / "dev"
        dev.mkdir()
        command(["blood", "build", "runtime_trial.main", "--dev", "-o", dev / "runtime_trial.exe"], game)
        shutil.copyfile(game / "engine/platform/vendor/sdl3/bin/SDL3.dll", dev / "SDL3.dll")
    command([tool, "pack", "release"], game)
    print(f"Packed game: {game / 'release'}", flush=True)
    return game / "release"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    build(args.work.resolve(), os.name == "nt")
