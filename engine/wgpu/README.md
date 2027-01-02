# WebGPU experiment

The engine's GPU contract through wgpu-native, with the same flat host ABI for
a browser. The loaded Swarm sprites and the gallery's 2D sheet, shapes, text,
layers and four blend modes have matched Direct3D 12 byte for byte at 480x270.
The simple 3D gallery matches within the existing tolerance on Windows and
Linux lavapipe. Windows also presents both real scenes through a hidden window.
Win32, X11 and Wayland presentation and resize have passed on the same scenes.
Advanced 3D effects remain experimental.

Run `python engine/wgpu/fetch.py` before a native build. It verifies the pinned
release checksum and writes only this package's ignored `vendor/wgpu` folder.
A build without a dependency on this package does not fetch or link it.
Linux links the pinned static archive, with no runtime loader configuration.
The notices for distribution are in the root `THIRD_PARTY.md`.

A game adds this dependency:

```blood
Dep { name: "wgpu", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }
```

Then it names the backend after the platform and selects it:

```blood
provide { platform.Native, wgpu.Backend } {
    platform.play<MyGame>("my_game", gpu: platform.GpuOptions { backend: .WebGpu })
}
```

`--gpu webgpu` and `BLOODSACK_GPU=webgpu` select it in a program that provides
the bundle. Existing choices still reach the provider below. Native Linux uses
Vulkan under wgpu-native. Drawable sizes follow SDL on X11 and Wayland, with no
SDL dependency in the portable driver or browser state provider.

For browser exports, `keep_driver()` allocates CPU state once for the session.
Each export provides `{ wgpu.Host, wgpu.Persistent(kept), wgpu.Driver }` above
the default GPU service. Close the GPU in that scope, then call `drop_driver`.
`canvas(g, format)` adopts the canvas chosen by the host. The JavaScript host
must have requested its adapter/device before entering Blood. `ABI.md` defines
every descriptor and command.

GPU mapping and completion never block in the host. Native Blood polls tickets
with CPU yields. On a browser, synchronous reads and `submit_and_wait` fail
with an explanation of the ticket path. `Gpu.wait` returns at once there.
`gpu.Readback.take` already checks readiness. Hardware rays and wireframe are
unsupported. Mipmaps and blits support flat textures and 2D arrays with matching
layer counts and one sample; volume and cube blits remain unsupported. GPU timestamps
are not implemented.

Shaders are built by `tools/shaders`. The WGSL bodies and compiler diagnostics
live in this package's generated `web_*.blood` registry. Other packages carry a
small `Shader.wgsl_key`, so games without this package do not carry the WGSL.
Manual `Shader.wgsl` remains supported. Native DXIL and SPIR-V bytes are unchanged.

Full verification remains for CI. The experiment's evidence and open gaps are
in `docs/design/webgpu-fit.md`.

`python engine/wgpu/native_test.py` checks the native host's slot generations,
readback lifetime, mipmap pixels, every slice of array mipmaps and resized array
blits, blit cache and repeated close. `--stress` adds
three runs of 100000 actual command-buffer submissions and reports the mean
CPU submission time for the first and last 10000 of each run. Run timing through
your team's GPU scheduler; this script does not reserve the GPU itself.


`blood run wgpu_check.cli.main` opens a small, silent window, draws Swarm and
solids, resizes from 480x270 to 512x288, compares both readbacks and closes it.
Use `-- --hidden` on Windows. On Linux select `SDL_VIDEODRIVER=x11` or `wayland`
to exercise that window system. Offscreen tests remain in `wgpu_check`.
