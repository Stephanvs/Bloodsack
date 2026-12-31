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

The step remaps storage slots into SDL's Metal order: uniforms, read-only storage buffers, then writable storage buffers; textures and samplers have their own slots. Only macOS keeps the generated strings, and SDL receives each shader's own entry name. The emission accepted 232 of 236 entry points. Refused translations keep an empty `msl` and the reason in `msl_why`: `light.forget_cs`, `gallery.shadow_at_cs`, and the `shadow_test_cs` and `trace_test_cs` shaders of `light_check` call `StructuredBuffer.GetDimensions`, which this Slang Metal target refuses. They are listed in `.scratch/metal/results.json`. The engine's refusal prevents the dynamic 3D light field, bounced light and ray-shadow resets from running on Metal; the other three are checks of shadows and rays, not shaders used to draw a game.

The pictures compare with same-commit Linux lavapipe read-backs. Swarm's flat `(0.1, 0.1, 0.14)` background becomes `(26, 26, 36)` on Vulkan and `(25, 25, 36)` on Metal: one byte of quantization in red and green, over most of the picture. The comparison allows at most one byte per channel only where the reference is uniform over a 3 by 3 area outside the edge band. A two-byte change on even one such pixel fails. The existing limits still check detail, edges and the whole picture. `tools/platform/compare.py` reports both the raw errors and this bounded allowance.

On a Mac, run the GPU and platform package tests and `python3 tools/shaders/metal_test.py`, then compare the pictures from `python3 tools/platform/games.py` with Linux and Windows. It chooses Metal on macOS and Vulkan on the other two systems. Real audio and input devices, Retina sizing and visible presentation remain untested. Application bundles and signing are not ready yet; `sack pack` still refuses macOS. No notarization has been attempted.
