# macOS preparation

**Never compiled or run on a Mac.** The macOS arm64 link section, SDL build script, Metal shader generation and SDL's Metal shader selection are prepared. They need validation on macOS 15 or newer with Xcode tools and CMake:

```sh
sh tools/platform/build-sdl-macos.sh /absolute/private-build-folder
SLANGC=/path/to/slangc python3 tools/shaders/metal.py --write
blood run harbour.main -- --offscreen --frames 3 --png harbour.png
blood run harbour.main
```

SDL is linked statically, with Apple's frameworks. The source pin and checksum are the same as Windows and Linux. Win32 loading and Direct3D startup do not run on this target. Files and saves use SDL's paths, including `~/Library/Application Support/GAME` for saves. The engine's native Vulkan backend is not a macOS backend; SDL chooses Metal.

Metal is an optional build step; normal shader generation is unchanged. `python3 tools/shaders/metal.py PACKAGE...` emits candidate Blood files into `.scratch/metal` without editing packages. `--write` adds them to the existing generated shader files before a Mac build; repeat it after normal shader generation. It needs Slang 2026.24.2 but no DXIL compiler. Do not commit the generated Metal data. The repository adds **0 MB of generated Metal text**. The first Windows emission produced 2.668 MB of Metal text across the engine and examples.

The step remaps storage slots into SDL's Metal order: uniforms, read-only storage buffers, then writable storage buffers; textures and samplers have their own slots. Only macOS keeps the generated strings, and SDL receives each shader's own entry name. The Windows emission accepted 232 of 236 entry points. Refused translations keep an empty `msl` and the reason in `msl_why`: `light.forget_cs`, `gallery.shadow_at_cs`, and the `shadow_test_cs` and `trace_test_cs` shaders of `light_check` call `StructuredBuffer.GetDimensions`, which this Slang Metal target refuses. They are listed in `.scratch/metal/results.json`, without changing those shaders. A successful emission still needs Apple's Metal compiler and a picture comparison.

On a Mac, run the GPU and platform package tests and `python3 tools/shaders/metal_test.py`, then compare the pictures from `python3 tools/platform/games.py` with Linux and Windows. It chooses Metal on macOS and Vulkan on the other two systems. Audio devices, input, Retina sizing, presentation, application bundles, signing and notarization remain untested. `sack pack` deliberately refuses macOS until that packaging work is done.
