# platform

The desktop backend. It reaches a window, input, a GPU and a sound device through SDL3, and it is the only package of the engine that calls C. It needs no `std.Unsafe` and has no C code of its own.

## Run a game in a window

```blood
pub fn main() needs { std.sys.Fs, std.sys.Stdio } fails { platform.Error, sack.HostError } {
    provide { platform.Native, platform.Desktop(platform.DesktopOptions {}) } { sack.run<MyGame>()? }
}
```

The package of `main` lists `Dep { name: "platform", allow_ffi: true }`. A game that fetches this package from outside also lists `allow_callbacks: ["bloodsack_on_log"]`. Ship `SDL3.dll` beside the program.

`DesktopOptions` can hide the window, script the input, stop after a number of frames and save the last one as a PNG.

## Draw with the GPU

```blood
let gpu = platform.Gpu.open(p, debug: true)?
let buffer = gpu.buffer(4096, vertex: true, compute_write: true)?
let c = gpu.commands()?
let pass = c.render([platform.ColorTarget { texture, clear: .Some([0.0, 0.0, 0.0, 1.0]) }])
pass.bind(pipeline)
pass.draw(3)
pass.end()
c.submit()?
```

- The compiler refuses a pass without `end` and commands without `submit`.
- Recording never fails on the spot. `submit` reports the first thing that went wrong.
- `Gpu.close` releases every resource.
- With `debug: true`, `Platform.complaints` lists what SDL and the validation layer found. A test asserts that it is empty.

## Shaders

`tools/shaders` compiles Slang and writes a function per entry point into `shaders.blood`. That function carries the code for both backends and the resource counts, so nobody counts bindings.

- Take instance data from a per-instance vertex attribute, not from `SV_InstanceID`.
- Pass `depth_fs()` as the fragment shader of a depth-only pass. NVIDIA's Vulkan driver 621.47 crashes on an empty one.
- Anisotropic filtering differs between backends. Turn it off in pictures that a test compares.

## What SDL's GPU API cannot do

The header of 3.4.22 has no function for these: a draw count read from a buffer, timestamp queries, bindless resource tables, mesh shaders, ray tracing and a separate compute queue. A culling pass therefore writes records with zero instances, or packs its survivors into one instanced record as `examples/first_light` does.

## Checks

- `blood test engine/platform` draws offscreen on Direct3D 12, with its validation layer, and on Vulkan. The layer needs the optional Windows feature "Graphics Tools".
- `layout_tests.blood` compares struct sizes with the ones clang gives for SDL's header.
