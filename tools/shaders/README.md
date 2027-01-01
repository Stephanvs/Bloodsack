# Shaders

`blood run tools/shaders/shaders.blood`, from the workspace root, compiles the `shaders/*.slang` files of every package under `engine/`, `examples/` and `tools/`. It writes `shaders.blood` into each package and skips packages whose shaders did not change. Large banks continue in `shaders_2.blood` and later parts, keeping complete factories below Blood's source-file limit. Test parts retain the `_tests.blood` suffix. Commit the written files. Building a game needs neither Slang nor this tool.

`blood run tools/shaders/shaders.blood -- check` compiles nothing and does not need Slang. It names the packages whose files were made from other shaders, headers or options than the ones that are there now, and ends with status 1 if there are any. It reads the stamp in the first line of a generated file and not the code below it, so it does not notice a change that somebody made there by hand.

`compile.blood` owns translation, options and source tracking; `parts.blood` owns source-file packing.
Packing changes do not invalidate shader stamps. A small compatibility boundary reconstructs the
former packing text only while hashing the translation source, preserving existing bank stamps.
The file command above loads the package through a small standalone entry. A missing, changed or
stale generated part makes its bank out of date; shrinking a bank removes only owned generated parts.

## What it needs

- **Slang v2026.24.2**, from `slang-2026.24.2-windows-x86_64.zip` in the [official releases](https://github.com/shader-slang/slang/releases/tag/v2026.24.2). SHA-256 `fb138ece3d9d67ecd34006a19cd08e60e089e3bbe2fab6949f6ae7f09bada757`. Copy its `bin` folder to `tools/shaders/slang`, or name `slangc` in the environment variable `SLANGC`.
- **`dxcompiler.dll`** from the Windows SDK. The newest installed SDK is used. The environment variable `DXC_DIR` names another folder.

## How to write a shader

Include `pass.slangh` for a pass of the renderer. It brings the frame's camera, sun, sky and size, and helpers for depth and normals. `surface.slangh` adds the surface formula, and `shadow.slangh` the sun's shadow. A shader that needs none of that includes `sdl.slangh`. Declare each resource with one of its macros. The macro puts the resource where SDL's GPU API looks for it on Direct3D 12 and on Vulkan. The tool counts the resources and refuses a wrong order. A vertex and a fragment shader can share a file. A compute shader needs its own, because its slots overlap with theirs.

The tool compiles with `-fp-mode precise`, which forbids the driver to regroup arithmetic. One driver was seen to replace a shader while a program ran, and the new version rounded differently. Equal runs then gave pictures that were not equal. This was seen on one card and one driver, so the option is no promise for others. The comment on `BACKENDS` in [`compile.blood`](compile.blood) has the numbers.

A compute shader that casts rays can have a second half for cards that answer rays themselves. When its source, or a file that it includes, names `RAYS_HARDWARE`, the tool compiles it once more with that defined, for Vulkan alone, and `gpu.Shader.rays` holds the result. Both halves declare the same resources in the same slots. Where the first has the buffer with its trees, the second has a `RaytracingAccelerationStructure`. The backend takes the second half when a ray scene is bound there.

Put shaders that only tests use in a file named `*_tests.slang`. They go to `shaders_tests.blood`, which builds leave out.

## Metal preparation

`python3 tools/shaders/metal.py PACKAGE...` optionally emits Slang Metal source into `.scratch/metal`. `--write` updates the generated Blood files before a Mac build, preserving their DXIL, SPIR-V and WGSL. It uses SDL's Metal resource order and keeps each translation refusal in `msl_why`. Normal generation removes these additions, so rerun the step afterwards. No generated Metal data is committed. The Mac CI runner has compiled and drawn through this path on an Apple Paravirtual device; [the macOS page](../../docs/macos.md) names what has and has not run.
## WebGPU

The tool also asks Slang for WGSL and writes it into `engine/wgpu/web_*.blood`.
Ordinary shaders carry only `gpu.Shader.wgsl_key`, so games without that package
do not carry the WGSL bodies or compiler diagnostics. Manual `Shader.wgsl` is
still supported. WGSL compilation uses a
separate invocation with `SACK_WGSL` defined: a combined sampler occupies two
bindings, unlike Vulkan's combined-image-sampler descriptor. Resource slot `n`
uses binding `2*n`, and its sampler uses `2*n+1`. Uniform bindings retain their
slot number. Graphics stages keep groups 0/1 for vertex resources/uniforms and
2/3 for fragment resources/uniforms. Compute uses groups 0/1/2 for read/write/
uniform resources.

WGSL always uses the software ray path. If Slang refuses a WGSL translation,
the registry holds an empty WGSL body and its diagnostic; the existing DXIL and
SPIR-V remain available. A successful translation still needs validation by a
WebGPU implementation: storage image formats, shader buffer layout and enabled
device limits must agree with the resources of the pass.
