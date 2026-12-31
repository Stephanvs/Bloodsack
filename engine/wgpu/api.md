# API of `wgpu`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

An experimental WebGPU backend. The comment in [`package.blood`](package.blood) says how to begin. These are the 2 types and 4
functions of the package, in the namespace `wgpu`.

| File | What it holds |
|---|---|
| `driver` | The GPU contract over the flat host boundary, beside the driver already provided |
| `host` | The same flat boundary in native C and in the browser |
| `state` | CPU recording and staging |
| `window` | The native window seam |

## `driver.blood`: The GPU contract over the flat host boundary, beside the driver already provided

```blood
/// A game names this after `platform.Native` and selects `platform.Backend.WebGpu`.
pub bundle Backend = { Host, Fresh, Driver, Windows }

/// Opens a WebGPU device without a window. `vulkan` selects Vulkan underneath wgpu-native.
pub fn open(vulkan: bool = false) -> gpu.Gpu needs { Host } fails { gpu.Error }

/// Adopts the canvas chosen by a browser host. `format` is its configured colour view format.
pub fn canvas(g: gpu.Gpu, format: gpu.Format = .Bgra8Srgb) -> gpu.Surface needs { Host } fails { gpu.Error }

/// Records commands in CPU memory. GPU operations and mappings remain in the host.
pub layer Driver: gpu.Driver needs { Host, gpu.Driver, DriverState }
```

## `host.blood`: The same flat boundary in native C and in the browser

```blood
/// Foreign operations. Games use `Backend` and the engine's GPU contract.
pub extern service Host {
    fn open(flags: u32) -> u32 = "sack_wgpu_open";
    fn info(device: u32, mut out: [u32]) -> i32 = "sack_wgpu_info";
    fn error(device: u32, mut out: [u8]) -> u64 = "sack_wgpu_error";
    fn create(device: u32, kind: u32, words: [u32], data: [u8]) -> u32 = "sack_wgpu_create";
    fn drop(device: u32, kind: u32, id: u32) = "sack_wgpu_drop";
    fn submit(device: u32, words: [u32], bytes: [u8]) -> u32 = "sack_wgpu_submit";
    fn read(device: u32, kind: u32, id: u32, words: [u32]) -> u32 = "sack_wgpu_read";
    fn poll(device: u32, ticket: u32) -> i32 = "sack_wgpu_poll";
    fn take(device: u32, ticket: u32, mut out: [u8]) -> i32 = "sack_wgpu_take";
    fn acquire(device: u32, surface: u32, mut out: [u32]) -> u32 = "sack_wgpu_acquire";
    fn address(mut bytes: [u8]) -> u64 = "sack_wgpu_address";
    fn put(at: u64, bytes: [u8]) = "sack_wgpu_put";
    fn now() -> u64 = "sack_wgpu_now";
    fn yield_cpu() = "sack_wgpu_yield";
}
```

## `state.blood`: CPU recording and staging

```blood
/// Keeps CPU staging and command state across separate browser frame calls. Pass it to `Persistent(kept)`.
pub fn keep_driver() -> u64 fails { gpu.Error }

/// Releases kept CPU state after every GPU using it has closed and no `Persistent(kept)` is active.
pub fn drop_driver(kept: u64)

/// Selects CPU state for `Driver`. `Fresh` owns one native scope; `Persistent` borrows a browser session's.
pub service DriverState {
    fn kept() -> u64;
    /// A native drawable size. Zero lets a browser host use its own canvas size.
    fn picture_size(surface: u64) -> (u32, u32);
}

/// Owns the CPU state of one native `provide` scope. Included by `Backend`.
pub layer Fresh: DriverState needs { platform.Sdl }

/// Reuses a handle returned by `keep_driver` across browser exports. The session calls `drop_driver` at its end.
pub layer Persistent(id: u64): DriverState
```

## `window.blood`: The native window seam

```blood
/// Attaches the engine GPU to Win32, X11 or Wayland windows. Other requested backends go to the provider below.
pub layer Windows: platform.Cards needs { Host, DriverState, platform.Cards, platform.Sdl }
```
