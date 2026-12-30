# Shaders

`blood run tools/shaders/shaders.blood`, from the workspace root, compiles the `shaders/*.slang` files of every package under `engine/`, `examples/` and `tools/`. It writes `shaders.blood` into each package and skips packages whose shaders did not change. Commit the written file. Building a game needs neither Slang nor this tool.

## What it needs

- **Slang v2026.24.2**, from `slang-2026.24.2-windows-x86_64.zip` in the [official releases](https://github.com/shader-slang/slang/releases/tag/v2026.24.2). SHA-256 `fb138ece3d9d67ecd34006a19cd08e60e089e3bbe2fab6949f6ae7f09bada757`. Copy its `bin` folder to `tools/shaders/slang`, or name `slangc` in the environment variable `SLANGC`.
- **`dxcompiler.dll`** from the Windows SDK. The newest installed SDK is used. The environment variable `DXC_DIR` names another folder.

## How to write a shader

Include `pass.slangh` for a pass of the renderer. It brings the frame's camera, sun, sky and size, and helpers for depth and normals. `surface.slangh` adds the surface formula, and `shadow.slangh` the sun's shadow. A shader that needs none of that includes `sdl.slangh`. Declare each resource with one of its macros. The macro puts the resource where SDL's GPU API looks for it on Direct3D 12 and on Vulkan. The tool counts the resources and refuses a wrong order. A vertex and a fragment shader can share a file. A compute shader needs its own, because its slots overlap with theirs.

Put shaders that only tests use in a file named `*_tests.slang`. They go to `shaders_tests.blood`, which builds leave out.
