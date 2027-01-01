# platform

The desktop backend. It reaches a window, input, files, a GPU and a sound device through SDL3, and it is the only package of the engine that calls C. It needs no `std.Unsafe` and has no C code of its own.

## Run a game in a window

```blood
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native } { platform.play<MyGame>("my_game") }
}
```

The package of `main` lists `.Fs`, `.Stdio`, `.Env` and `.Scheduler` in its `caps`, and this dependency:

```blood
Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }
```

A game that fetches this package from outside also lists `allow_callbacks: ["bloodsack_on_log"]`. `sack new` writes all of this. `sack pack` puts `SDL3.dll` beside a Windows program; on Linux, [SDL is linked statically](../../docs/linux.md).

`play` gives the program switches for tests and tools. `--help` lists them. The most useful ones:

| Switches | What happens |
|---|---|
| `--offscreen --frames 120 --png shot.png` | Runs without a window and saves the last picture |
| `--record run.txt` | Writes down everything that happens |
| `--replay run.txt --dump state.json` | Runs it again and writes the state at the end. The state is always the same, with a window or without one |
| `--keep moments` | The player presses F9, and the last 30 seconds are a recording in that folder. `--replay` shows them |
| `--watch` | Shows a picture, a model, a sound or a compiled sprite shader in its new form while the game runs. `sack run --watch` also compiles changed sprite sources and their includes. Failed shader compilation or a changed component layout keeps the last good picture; layout changes need a restart. Every asset store loads its changed files again too. A run in which that happened cannot be played back |
| `--measure 600` | Runs by the clock, unseen and unheard, and prints how even the frames and the sound were |

`DesktopOptions` has the same settings for a program that provides `platform.Desktop` itself. Its `keep` also chooses the button and the seconds. A game that ships with it writes `platform.play<MyGame>("my_game", keep: .Some(platform.Keep {}))`.

A moment holds the input of the whole run, because a run can only be built from its start. Playing it first runs the frames that lead up to the moment, unseen and as fast as the computer can.

## Files

- A game asks with `cx.files.read(LEVEL)`, where `LEVEL` is a `sack.Asset`. A thread of the host reads the file, and the answer is part of a later frame.
- The asset folder is `assets` beside the program, or else `assets` in the working folder.
- Nothing outside that folder can be read. A path with `..`, a drive or a leading `/` is refused, and so is a link that leads out.
- A name must have the same capitals as the file. Windows would find it anyway, and Linux would not.
- Every file that cannot be read is named once on the error stream, with what to do.

## Pictures and models

- A game names a picture or a model, and the host loads the file: `cx.scene.model(sack.Model { path: "models/fox.glb" }, ..)`, a `sack.Mesh` or a `sack.Sprite`. Nothing has to be loaded first.
- Models are glTF 2.0, `.glb` or `.gltf`, with their pictures inside or beside them. `sack bake` and `sack pack` write a baked form, and the host reads that one when it is there.
- A second thread reads and decodes models, so a large one holds up neither music nor levels. The renderer then copies 8 MB to the graphics card in each frame. Until a model is whole nothing is drawn for it.
- A model gets simpler versions of itself, which the renderer shows when it is far away. A baked one brings them along. For one that is not baked a thread makes them, one model at a time and only while no model is on its way. Nobody waits for them. A run that must end the same every time makes none.
- The first picture waits up to two seconds for what it shows, so a game does not begin with holes. Under a loading page it does not wait, so the bar moves at once. There the renderer copies 32 MB in each frame, and the page stays until the picture behind it is whole. `cx.files.await_picture` is how a page asks for that, and [`engine/pages`](../pages/package.blood) does it by itself.
- A pink box stands for a model that cannot be shown, and pink and black squares for a picture. The error stream says why.
- `DesktopOptions.models` and `.pictures` take what a game makes in code. `platform.read_model` reads a model for a tool or a test.

`render.Renderer` draws the picture. To add a pass of your own, name its layer between the two: `provide { platform.Native, Vignette, platform.Desktop(..) }`. The package doc of `engine/render` shows one.

## Sound

- `cx.audio.play(HIT)` loads and plays a WAV or FLAC file.
- A game with a mixer calls `cx.audio.push(samples)` once in each fixed step.
- The host keeps a store of about 20 to 30 ms in front of the device. It holds more when frames are uneven and gives it back when they are not. It bends the speed by at most 0.5 % to follow the device's clock.
- Without a device the game runs in silence.

## Saves

`cx.save.write` ends in one file in the player's own folder: `%APPDATA%\my_game` on Windows, `~/.local/share/my_game` on Linux, and `~/Library/Application Support/my_game` on macOS. The thread writes a second file, waits for the disk, and renames it over the first. Runs with `--offscreen` or `--replay` do not touch it. A file that is damaged all the same is copied to `saves.damaged.json` first, and what is whole in it is read.

## Draw with the GPU

The calls belong to `engine/gpu`, the engine's own contract. This package opens the device and implements the contract's service, `gpu.Driver`, with SDL. `platform.Native` holds that layer, and no SDL type leaves this package.

```blood
let g = platform.open_gpu(p, debug: true)?
let buffer = g.buffer(4096, vertex: true, compute_write: true)?
let c = g.commands()?
let pass = c.render([gpu.ColorTarget { texture, clear: .Some([0.0, 0.0, 0.0, 1.0]) }])
pass.bind(pipeline)
pass.draw(3)
pass.end()
c.submit()?
```

- Call the device `g`. A variable called `gpu` hides the package of that name.
- `sh engine/gpu/from_platform.sh FILE...` moves a pass that was written against the old `platform.Gpu`.

- The compiler refuses a pass without `end` and commands without `submit`.
- Recording never fails on the spot. `submit` reports the first thing that went wrong.
- `Gpu.close` releases every resource.
- With `debug: true`, `Platform.complaints` lists what SDL and the validation layer found. A test asserts that it is empty.
- `provide { platform.Native, gpu.Checked }` checks every call and says what to do about a mistake. `gpu.Sim` does the same without a GPU.

## When the graphics card is lost

Windows starts the graphics driver again when a shader runs for about two seconds, or when the driver is updated. Every program then loses what it had on the card. A game that starts with `platform.play` goes on: the picture stands still for one to three seconds, the models and images load again, and a line in the log says so. The game's world is in the computer's memory and loses nothing.

- A hidden run, or one with `--debug`, ends with a message instead. A test must not take what is left for a good result.
- A sixth loss within a minute ends the game, because then the game itself is the likely cause.
- `Gpu.lost` tells a tool that draws without `play`. Close the GPU and open it again, in that order: Direct3D 12 opens no second device while anything of the lost one is left.
- A player who closes the window does not wait for the card. After a loss in the last frame the game just ends, and it says so when `--png` asked for that picture.
- A pass that keeps something on the card between frames compares `g.id()` with the number it saw last, and makes it again when that is another one. No two GPUs of a program have the same number. What has to be released, such as `gpu.Staging`, a `gpu.Download` or a `vgeo.Renderer`, is released with the new `g`. That does nothing to the new card. Work that still uses something of the lost card fails in `submit`, with words that say so.
- `provide { platform.Native, gpu.Losing([gpu.Loss { submits: 300 }]), platform.Desktop(options) }` pretends a loss after 300 lists of work. The real card notices nothing. In a hidden run, set `after_loss: platform.AfterLoss { go_on: true }` in the options.
- `sh engine/platform/lose/lose.sh` really takes the card away from a test, a few times. Read [its page](lose/README.md) first.

SDL 3.4.22 crashes when uniform data goes to a lost device, and `make_mips` and `blit` send some of their own. The layer `Careful` asks the card before each such call and keeps the call away. `careful.blood` says what is left of the gap. One more is SDL's own: a device that is lost while `SDL_CreateGPUDevice` still runs ends the program, because SDL then reads memory that it has just freed.

**No list of work may be open while another one ends and memory is tidied up.** SDL 3.4.22 tidies up the memory of the card on Vulkan at the end of a list, and then it copies buffers and textures without what another open list has drawn or computed. With a window it does so only at the list that shows the picture. Without one, as in tests and in tools that save pictures, any list will do, so a pass that asked the card for a number in the middle of a frame lost what the frame had done so far. So did a pass that made a texture there, because SDL sends a small list for each new one. The layer `InTurn` sends the open list first and lets it go on under the same number. No pass has to know of it. `engine/vulkan` cannot do the same: there a buffer keeps its place for as long as it lives. Neither can SDL's Direct3D 12, which never moves memory.

## Shaders

`tools/shaders` compiles Slang and writes a function per entry point into `shaders.blood`. That function carries the code for both backends and the resource counts, so nobody counts bindings.

- Take instance data from a per-instance vertex attribute, not from `SV_InstanceID`.
- Pass `gpu.depth_fs()` as the fragment shader of a depth-only pass. NVIDIA's Vulkan driver 621.47 crashes on an empty one.
- Do not open a window on Vulkan in a process that has opened Direct3D 12 with `debug: true`. NVIDIA's Vulkan driver 621.47 shows windows through Direct3D, and the debug layer then stops the program.
- Anisotropic filtering differs between backends. Turn it off in pictures that a test compares.

## What SDL's GPU API cannot do

The header of 3.4.22 has no function for these: a draw count read from a buffer, timestamp queries, bindless resource tables, mesh shaders, ray tracing and a separate compute queue. A culling pass therefore writes records with zero instances, or packs its survivors into one instanced record as `examples/first_light` does.

## Checks

- `blood test engine/platform` draws offscreen on Direct3D 12, with its validation layer, and on Vulkan. The layer needs the optional Windows feature "Graphics Tools".
- `recover_tests.blood` loses the card at many moments of a game, on a card in memory. `LOSE_AT_EVERY_CALL=0..160 blood test engine/platform -k "every single call"` tries each call of the first frame.
- `layout_tests.blood` compares struct sizes with the ones clang gives for SDL's header.

## Another way to the graphics card

SDL draws with Direct3D 12. A package can bring a backend of its own, as `engine/vulkan` does: a layer that is a `gpu.Driver` and a `platform.Cards`, named after `platform.Native`. `backend.blood` says what such a layer has to do.

- `--gpu vulkan` or `--gpu direct3d12` picks a backend, and so does `platform.GpuOptions { backend: .. }`. `.Vulkan` there is Vulkan through SDL, and `.NativeVulkan` is `engine/vulkan`. The examples' own switches called `vulkan` mean the one through SDL.
- SDL draws where the other backend cannot open the card, cannot show pictures, or fails to create its initial renderer, shaders or resources. Initial scene drawing is retried once without rerunning the game update, saves or sound. `Platform.gpu_note` says why. Explicit Vulkan requests keep their errors, and an SDL setup failure ends the attempt. After loss the existing recovery window still gives the requested backend time first. A game built without the requested backend always gets an error.
- `Platform.gpu_remark` has a line for whoever works on the game, such as that `debug` was asked for and no validation layer is installed. While it is there, an empty `Platform.complaints` says nothing about mistakes.
- A test or a measurement calls `p.expect_backend(g, asked)?` after `open_gpu`. It fails when another backend draws.
- `BLOODSACK_GPU` in the environment changes what a program asks for, without a change to it. It takes `vulkan`, `vulkan-step` or `direct3d12`, and any other word is an error.
