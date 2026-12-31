# macOS

The macOS 15 arm64 CI runner has built and run the GPU and platform package tests through SDL Metal, and Swarm, Harbour and the 3D cube have each drawn three fixed steps. [The first successful rendering run](https://github.com/Stephanvs/Bloodsack/actions/runs/53035291459) used an **Apple Paravirtual device**, with Mac GPU family 2 and no Metal 3 support. It proves this virtual device, without a window seen by a person or sound heard. A local build needs macOS 15 or newer, Xcode tools and CMake:

```sh
sh tools/platform/build-sdl-macos.sh /absolute/private-build-folder
SLANGC=/path/to/slangc python3 tools/shaders/metal.py --write
blood run harbour.main -- --offscreen --frames 3 --png harbour.png
blood run harbour.main
```

SDL is linked statically, with Apple's frameworks. The source pin and checksum are the same as Windows and Linux. Win32 loading and Direct3D startup do not run on this target. Files and saves use SDL's paths, including `~/Library/Application Support/GAME` for saves. The engine's native Vulkan backend is not a macOS backend; SDL chooses Metal.

Metal is an optional build step; normal shader generation is unchanged. `python3 tools/shaders/metal.py PACKAGE...` emits candidate Blood files into `.scratch/metal` without editing packages. `--write` adds them to the existing generated shader files before a Mac build; repeat it after normal shader generation. It needs Slang 2026.24.2 but no DXIL compiler. Do not commit the generated Metal data. The repository adds **0 MB of generated Metal text**. The first Windows emission produced 2.668 MB of Metal text across the engine and examples.

The step remaps storage slots into SDL's Metal order: uniforms, read-only storage buffers, then writable storage buffers; textures and samplers have their own slots. Only macOS keeps the generated strings, and SDL receives each shader's own entry name. The four original refusals were `light.forget_cs`, `gallery.shadow_at_cs`, and the `shadow_test_cs` and `trace_test_cs` shaders of `light_check`: this Slang Metal target cannot ask a structured buffer for its length. Their callers now supply the exact element counts. The engine's shader clears old samples after a cut or resize, and initializes light-field and ray-shadow history; the other three check shadows and rays without a game picture. All 236 original entry points now emit Metal source. Any future refusal keeps an empty `msl` and its reason in `msl_why`, and is listed in `.scratch/metal/results.json`.

The bounded reset read-back has passed on Windows and Linux Vulkan, including a zero count, a partial workgroup, a second dispatch row and an untouched tail. It is included in Mac CI; that new reset and complete dynamic 3D lighting have not yet run on the Mac at this revision.

The pictures compare with same-commit Linux lavapipe read-backs. Swarm's flat `(0.1, 0.1, 0.14)` background becomes `(26, 26, 36)` on Vulkan and `(25, 25, 36)` on Metal: one byte of quantization in red and green, over most of the picture. The comparison allows at most one byte per channel only where the reference is uniform over a 3 by 3 area outside the edge band. A two-byte change on even one such pixel fails. The existing limits still check detail, edges and the whole picture. `tools/platform/compare.py` reports both the raw errors and this bounded allowance.

On a Mac, run the GPU and platform package tests and `python3 tools/shaders/metal_test.py`, then compare the pictures from `python3 tools/platform/games.py` with Linux and Windows. It chooses Metal on macOS and Vulkan on the other two systems. Real audio and input devices, Retina sizing and visible presentation remain untested. Application bundles and signing are not ready yet; `sack pack` still refuses macOS. No notarization has been attempted.
