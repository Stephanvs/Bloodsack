# vulkan

A second way to the graphics card for `engine/gpu`: the engine's own Vulkan backend, without SDL between. It needs Windows or Linux and a driver with Vulkan 1.3, 16-bit numbers in shaders, and shaders that read and write textures without naming their format.

On Linux, build SDL as [the Linux guide](../../docs/linux.md) says. The native backend opens `libvulkan.so.1` at run time, or `vulkan-1.dll` on Windows. It links neither library and needs no Vulkan SDK or headers. Every entry point is resolved through the loader for its own instance or device. A card keeps immutable device functions, so recording takes no loader lock and searches no handle table. A missing loader does not prevent `main`: an explicit native request gives a readable error and a normal exit. With fallback allowed, SDL is tried and `gpu_note()` records a successful handover. On Linux SDL also needs a Vulkan loader, so a system without it cannot draw through either backend. Both X11 and Wayland window handles are supported; visible Linux behaviour remains subject to CI and physical-desktop checks.

It is a choice and never the default. It has not run under Vulkan's validation layer yet, and its windows have only been tried hidden. Direct3D 12 through SDL stays what a game gets when it names nothing.

## Use it

`sack add vulkan` copies the package into a project and shows the two lines that a game needs:

```blood
Dep { name: "vulkan", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }
```

```blood
provide { platform.Native, vulkan.Backend } { platform.play<MyGame>("my_game") }
```

The layer comes after `platform.Native`. Then `--gpu vulkan` picks it, and so does `platform.GpuOptions { backend: .NativeVulkan }`. A game without the package says so when it is asked for Vulkan.

It works only in the workspace of the game, which is where `sack add` puts it. Blood refuses it in a package that is fetched from another repository, because `guarded.blood` provides `std.Unsafe` for itself.

## What it does

- Every pass of the engine runs on it unchanged. `Gpu.caps().driver` is `native vulkan`.
- SDL draws where it cannot run. `Platform.gpu_note` says why, and a game started with `play` prints that line. After a loss the native backend gets a third of the time to come back, and then SDL takes over.
- Initial renderer, shader and resource failures also hand over once when `or_sdl` permits it. The scene is retried while the world, saves and sound keep their current state. An SDL failure ends the attempt. A full 64 MiB block refused for host or device memory is retried once at the resource's aligned size; failure of that smaller allocation is reported normally.
- New buffers hold zeros, and a shader that reads past the end of a buffer gets zeros where the card can do that. Direct3D 12 behaves the same.
- Mistakes that could hang the card make `submit` fail and never reach it: indirect arguments without the use `indirect` or written by the same pass, copies past an end, more than 65535 groups, and targets or a `resolve` that do not fit each other. A shader that needs something the card lacks fails where its pipeline is made.
- When the system takes the surface of a window away, the next picture makes another one.
- `debug: true` turns the validation layer on. Where it is not installed `Platform.gpu_remark` says so, and a game started with `play` prints that line.
- `Gpu.time_groups(true)` turns the card's own clock on, and `Gpu.group_times()` gives the time of each `Commands.group`. `Gpu.caps().timestamps` says whether a backend can do it. SDL cannot.
- A game goes on when the driver gives up on the card. `Platform.complaints` then lists what the driver knows about the loss. With `debug: true` or `BLOODSACK_GPU=vulkan-step` an NVIDIA card also names the shader that it had begun.
- `BLOODSACK_GPU=vulkan-step` or `debug: true` submits every pass by itself and waits for it. It is slow. A pass that loses the card is then known by its name.

## Rays that the card answers

Where the card can, `Gpu.caps().rays` is true, and `gpu.RayShape` and `Gpu.ray_scene` work. `engine/rays` does not use them yet. It walks its trees in compute shaders on every card. The doc of `engine/gpu/rays.blood` has the rules.

What it costs, measured with `speed.exe rays 9 1000000` on an RTX 3090, driver 621.47, on 2026-12-30, in milliseconds by the card's own clock. Other programs kept the card busy all the time. So the first number is the lowest of all, which is about what the card needs alone, and the others are the range of the medians of six runs.

| Triangles | Build a shape that stays | Build a shape that bends | Bend it |
|---|---|---|---|
| 1,000 | 0.17, 0.18 to 0.20 | 0.16, 0.16 to 0.18 | 0.04, 0.04 to 0.05 |
| 10,000 | 0.27, 0.27 to 0.31 | 0.26, 0.26 to 0.29 | 0.09, 0.09 to 0.10 |
| 100,000 | 1.2, 1.5 to 2.9 | 1.1, 1.5 to 2.5 | 0.11, 0.11 to 0.12 |
| 1,000,000 | 4.9, 7.3 to 11.9 | 4.1, 4.9 to 7.9 | 0.39, 0.4 to 3.1 |

To fill a scene takes 0.07 for 100 things, 0.14 for 1,000 and 0.2 for 8,192. To record 8,192 things takes up to 0.45 on the processor.

A card can be lost over a scene whose shapes changed. So the backend notes what each list builds, fills and asks, and `submit` refuses a list that asks such a scene.

## What it gains

Time on the processor. The card takes the same time either way. Measured with `tools/speed` on an RTX 3090 and a Ryzen 9 5950X, driver 621.47, on 2026-12-30, while other programs used about half of the processor. The times are medians of nine rounds in which the ways took turns, in milliseconds. The share compares the native backend with Direct3D 12 in the same round.

| A frame of | Processor, Direct3D 12 through SDL | Processor, native | Share | Card, Direct3D 12 | Card, native |
|---|---|---|---|---|---|
| 10,000 balls with a shadowed sun, 1920 by 1080 | 2.39 | 1.43 | 0.63 | 3.50 | 3.46 |
| `vgeo`, the canyon at 0.3, 2560 by 1440 | 0.50 | 0.32 | 0.56 | 1.08 | 1.12 |
| 10,000 sprites, 1920 by 1080 | 0.96 | 0.89 | 0.87 | 0.14 | 0.13 |

Vulkan through SDL is as fast as Direct3D 12 through SDL in all of them, as far as this can show.

## How it is checked

- `pretend_tests.blood` is a Vulkan in memory that draws nothing. The head of the file lists the rules that it knows, such as that nothing goes while the card may use it. `chance_tests.blood` plays 1,750 sequences of chance against it, also with a lost card, with a driver that refuses calls for want of memory, and on a card without rays. They need no card.
- `rays_tests.blood` plays 400 games of chance with rays, each on this backend and in `gpu.Sim`. Both must refuse the same commands, so a frame that passes in a test is not lost on the card.
- `judge.py` goes through every Vulkan call of 100 such games in the order in which the card would get them, and checks what each barrier waits for and makes visible, and many of the rules that the validation layer has. It follows ray shapes and scenes too: what builds them, what they read, and what waits for that. It also spoils good games to show that it notices. It needs no card. Run it after a change to the backend.
- `everywhere.py` runs the engine's tests of pictures and shaders on the real card through this backend, one at a time. It stops at the first line in the log of the graphics driver. `--step` does it with a wait after every pass, and `--judge` lets the judge look at every call that was made.
- `tools/speed` compares pictures and times with the two ways through SDL. `speed.exe uploads 7 10000` times many small uploads, and `speed.exe rays 9 1000000` the rays.

The judge is no validation layer. It knows the rules that somebody wrote into it, and its own head says what it does not see. Nobody can take a Vulkan device away on purpose without harm to other programs, so the tests pretend that loss.

## The files

| File | What it holds |
|---|---|
| `driver.blood` | The layer. Calls whose numbers are not of this backend go to the driver below |
| `open.blood`, `messages.blood` | Opening a card, and what the driver says about mistakes |
| `state.blood` | What it remembers of each card, and when something dropped may really go |
| `heap.blood`, `resources.blood` | Memory, buffers, images, samplers, uploads and downloads |
| `lists.blood`, `passes.blood`, `barriers.blood` | Recording and submitting |
| `pipelines.blood` | Shaders, and the shapes of what they read |
| `window.blood` | Showing pictures |
| `rays.blood` | Shapes and scenes for rays |
| `clock.blood`, `fault.blood` | The card's clock, and what is known about a loss |
| `calls.blood`, `structs.blood`, `codes.blood`, `system.blood` | Vulkan and C as Blood sees them |
| `trace.blood` | A layer that writes down every call, for the judge. No game names it |
| `guarded.blood` | The only file with `std.Unsafe`: calls through addresses that the driver gives |
| `loader.blood` | Opens the loader, resolves functions and copies an immutable device table into each card |
