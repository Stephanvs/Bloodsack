# API of `platform`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

The desktop backend: a window, input, a GPU and a sound device through SDL3 (zlib licence). The comment in [`package.blood`](package.blood) says how to begin. These are the 28 types and 53
functions of the package, in the namespace `platform`.

| File | What it holds |
|---|---|
| `platform` | The desktop platform: SDL3 behind typed Blood values |
| `play` | A game's whole `main`: a window for the player, and switches for tests, tools and coding agents |
| `audio` | The sound device |
| `backend` | Which backend draws, and the seam for a package that brings one of its own |
| `careful` | Keeping calls away from a graphics card that is lost |
| `desktop` | `sack.Host` on a desktop: a game that calls `sack.run` gets a window, input, files, pictures, sound and saves |
| `events` | Turns SDL's events into the engine's input events |
| `gpu_codes` | How a GPU opens, and SDL's numbers for the contract's enums |
| `in_turn` | One open list of work at a time, for SDL's Vulkan without a window |
| `log` | What SDL and the GPU's validation layer complained about |
| `models` | Models from the asset folder, for `cx.scene.model(..)` and the component `sack.Mesh` |
| `pace` | Frame times: what the game is told, and how even they were |
| `reader` | Reads the game's files, and writes its saves, on a thread of its own, so a slow disk never delays a frame |
| `recover` | Going on after the graphics card was lost |
| `sdl` | The C surface of SDL3 (zlib licence) for windows, input, time, memory, logging and sound |
| `sdl_driver` | SDL's GPU API as the engine's GPU contract |
| `sdl_gpu` | The C surface of SDL's GPU API: the structs it reads and the functions this package calls |
| `sounds` | The way from the game's sound to the device, as plain functions over samples |
| `window` | The window |

## `platform.blood`: The desktop platform: SDL3 behind typed Blood values

```blood
/// What a game's `main` provides once: everything this package calls outside Blood, the renderer, and the
/// camera of `engine/lens`, which gives smooth edges, an exposure that adapts, mirror images and film colours. A
/// game in 2D and a run without pictures pay nothing for it. `light2.Lamps` lights flat games that have lamps, and the others pay
/// nothing for that. It also holds `rays.Tracing`, so that a package which casts
/// rays needs no second line in the game. Until one asks for rays, that layer makes nothing and does nothing.
pub bundle Native = { Plain, light2.Lamps, lens.Film, rays.Tracing, lens.SceneReflections }

/// The same without the camera, for tools and tests that look at the renderer's own picture.
pub bundle Plain = { VoiceCalls, Loader, Sdl, SdlGpu, SdlDriver, InTurn, Careful, gpu.ImmediatePlans, gpu.ImmediateCompiler, render.Engine, vgeo.Clustered, std.tasks.PoolTasks }

/// A platform call that failed: what the engine tried, and what SDL said.
@derive(Eq, Show)
pub struct Error {
    pub what: str
    pub why: str
}

/// The whole message: `could not open the window: ..`.
pub fn Error.text(e: Error) -> str

/// The parts of SDL to start. Events and the clock are always on.
@derive(Copy)
pub struct Parts {
    pub video: bool = false
    /// No visible window is wanted. On Linux, video may use SDL's offscreen driver when no display opens.
    pub hidden: bool = false
    pub audio: bool = false
    /// Sound runs at its real rate and nothing is heard. For tests.
    pub silent: bool = false
    pub gamepad: bool = false
}

/// Proof that SDL is loaded and running. Windows, GPUs and sound devices ask for it, so nothing can
/// reach SDL before `start`. Give it back with `stop`.
pub linear struct Platform {
    // private state
}

/// The version of SDL these bindings were written against, as `SDL_GetVersion` counts it.
pub const SDL_VERSION: i32 = 3_004_022

/// Loads SDL and starts the parts asked for.
pub fn start(parts: Parts) -> Platform needs { Plain } fails { Error }

/// Shuts SDL down. Close windows, GPUs and sound devices first.
pub fn stop(move p: Platform) needs { Sdl }

/// Nanoseconds since SDL started. It never goes backwards.
pub fn Platform.now_ns(_p: Platform) -> u64 needs { Sdl }

/// Sleeps for `ns`, more exactly than the scheduler alone.
pub fn Platform.sleep_ns(_p: Platform, ns: u64) needs { Sdl }

/// The folder the program is in, with a separator at the end. Empty when the system does not say.
pub fn Platform.home(_p: Platform) -> str needs { Sdl }

/// The folder for the player's data of the game `name`, made when it was not there, with a separator
/// at the end. `%APPDATA%` on Windows, `~/.local/share` on Linux, `Application Support` on macOS.
pub fn Platform.saves_folder(_p: Platform, name: str) -> str needs { Sdl } fails { Error }
```

## `play.blood`: A game's whole `main`: a window for the player, and switches for tests, tools and coding agents

```blood
/// What a game's `main` needs from the computer: files, the console, its arguments and threads.
/// The game itself reaches none of it.
pub bundle Computer = { std.sys.Fs, std.sys.Stdio, std.sys.Env, std.sys.Threads }

/// Runs a game and gives the program's exit code: 0 when it ended well, 1 when it could not run, 2 when
/// the arguments are wrong.
///
/// ```blood
/// pub fn main() -> u8 needs { platform.Computer } {
/// provide { platform.Native } { platform.play<MyGame>("my_game") }
/// }
/// ```
///
/// `name` names the folder for the player's saves. `--help` lists what the program understands.
pub fn play<G: sack.Game + sack.World + std.Clone + std.Portable + std.Shareable + std.Storable>(name: str, how: DesktopOptions = DesktopOptions {}) -> u8 needs { Computer, Plain }

/// `play` for a game that shows more than the engine's scene holds. It lends the world to `each` before every
/// picture, also in a run without a window and in one that is played back:
///
/// ```blood
/// pub fn main() -> u8 needs { platform.Computer } {
/// provide { platform.Native, scenery.Scenery } {
/// platform.play_with<Camp>("camp", platform.DesktopOptions {}) { w => scenery.show(seen(w)) }
/// }
/// }
/// ```
///
/// `seen` is a function of the game beside `draw`. It borrows from the world and says what there is.
pub fn play_with<G: sack.Game + sack.World + std.Clone + std.Portable + std.Shareable + std.Storable>(name: str, how: DesktopOptions, each: (G) -> ()) -> u8 needs { Computer, Plain }
```

## `audio.blood`: The sound device

```blood
/// Frames per second of every sound stream.
pub const SAMPLE_RATE: u32 = 48000

/// The default sound device, playing interleaved stereo `f32` at `SAMPLE_RATE`. SDL converts to
/// whatever the hardware wants. Give it back with `close`.
pub linear struct Speaker {
    // private state
}

/// Opens the default device. It is silent until samples are pushed.
pub fn Speaker.open(_p: Platform, volume: f32 = 1.0) -> Speaker needs { Sdl } fails { Error }

/// Queues interleaved stereo samples, left first. SDL copies them before this returns.
pub fn Speaker.push(s: Speaker, samples: [f32]) needs { Sdl } fails { Error }

/// Stereo frames pushed and not yet taken by the device.
pub fn Speaker.queued(s: Speaker) -> u64 needs { Sdl }

/// The volume of the whole stream. 1 leaves samples as they are.
pub fn Speaker.set_volume(s: Speaker, volume: f32) needs { Sdl }

/// Frames the device takes at once.
pub fn Speaker.piece(s: Speaker) -> u64 needs { Sdl }

/// Which system interface SDL plays through, such as `wasapi`.
pub fn Speaker.driver(_s: Speaker) -> str needs { Sdl }

/// Stops the sound at once and closes the device.
pub fn Speaker.close(move s: Speaker) needs { Sdl }
```

## `backend.blood`: Which backend draws, and the seam for a package that brings one of its own

```blood
/// Why the native backend does not open in a game that has none.
pub const WITHOUT_VULKAN: str = "this game was built without `engine/vulkan`. `sack add vulkan` brings it, and `main` names `vulkan.Backend` after `platform.Native`"

/// What `gpu.Caps.driver` says of the engine's own Vulkan backend.
pub const NATIVE_VULKAN: str = "native vulkan"

/// What a program asks for after `BLOODSACK_GPU` had its say. An explicit `.Direct3d12` stays, so a test can still compare
/// two backends.
pub fn GpuOptions.asked(how: GpuOptions) -> GpuOptions needs { Sdl } fails { Error }

/// Opens the GPU. Without a `backend`, SDL picks one that takes the shaders this package ships.
pub fn open_gpu(_p: Platform, how: GpuOptions = GpuOptions {}) -> gpu.Gpu needs { Cards, Sdl } fails { Error }

/// Why the GPU that was opened last is not the one that was asked for. `.None` when it is.
pub fn Platform.gpu_note(_p: Platform) -> Option<str> needs { Sdl }

/// Keeps a line for `Platform.gpu_remark`. The layer of a backend calls it in `Cards.open`.
pub fn remark(line: str) needs { Sdl }

/// What somebody who works on the game should know about the GPU that was opened last, although it draws as asked: that
/// `debug` was wanted and nothing checks the calls. The host prints it. A test that asserts `complaints() == []` says
/// nothing about mistakes while this is there.
pub fn Platform.gpu_remark(_p: Platform) -> Option<str> needs { Sdl }

/// Fails unless `g` draws through the backend that was asked for. For tests and measurements, where a quiet change
/// to SDL would give a result about the wrong backend. `BLOODSACK_GPU` counts here too.
pub fn Platform.expect_backend(p: Platform, g: gpu.Gpu, asked: Backend) needs { gpu.Driver, Sdl } fails { Error }

/// The desktop system that owns an SDL window.
@derive(Copy, Eq, Show)
pub enum WindowSystem { Win32, X11, Wayland }

/// The native window and its connection: HWND/HINSTANCE, XID/Display, or wl_surface/wl_display.
@derive(Copy)
pub struct WindowHandles { pub window: u64, pub program: u64, pub system: WindowSystem = .Win32 }

/// The current drawable size of an SDL window given to `Cards.attach`. Vulkan's Wayland surface
/// leaves the extent to the application, so a native backend asks again before each picture.
pub fn window_pixels(window: u64) -> (u32, u32) needs { Sdl }

/// The handles of a window that `Cards.attach` got. Other video drivers, including offscreen, have none.
pub fn window_handles(window: u64) -> Option<WindowHandles> needs { Sdl }
```

## `careful.blood`: Keeping calls away from a graphics card that is lost

```blood
/// A card that was opened: its number, and what `answers` asks.
@derive(Copy)
pub struct OpenCard {
    pub device: u64
    pub proof: u64
}

/// Opens graphics cards and gives them windows. `SdlDriver` does it, and `Careful` lies over it. A test can put cards
/// in memory in its place.
pub service Cards {
    /// Whether these are cards of this computer, and not pretended ones. Then it helps to wake one beforehand.
    fn are_real() -> bool;
    fn open(how: GpuOptions) -> OpenCard fails { Error };
    /// False once the card is lost. It is asked some hundred times in a frame.
    fn answers(device: u64, proof: u64) -> bool;
    /// `window` is the backend's number of a window.
    fn attach(device: u64, window: u64, vsync: bool) -> gpu.Surface fails { Error };
    /// Takes the window back, from a lost card too, because a window shows the pictures of one card at a time. No list
    /// holds its picture any more.
    fn detach(device: u64, window: u64);
    /// Gives back what `Gpu` knows nothing of, before the device closes: the proof, lists that were never submitted, and
    /// downloads that nobody took. It must not use the card. A `proof` of 0 is none.
    fn let_go(device: u64, proof: u64, lists: [u64], reads: [gpu.Reading]);
    /// What a backend of its own was told by its driver or validation layer since the program started.
    fn mistakes() -> Vec<str>;
}

/// Lies over a driver and the `Cards` that open it, as the comment above tells. `platform.Plain` holds it.
pub layer Careful: gpu.Driver, Cards needs { gpu.Driver, Cards }
```

## `desktop.blood`: `sack.Host` on a desktop: a game that calls `sack.run` gets a window, input, files, pictures, sound and saves

```blood
/// An image a game names, made in code instead of loaded from a file.
pub struct Picture {
    /// The path the game uses.
    pub path: str
    pub image: image.Image
}

/// A model a game names, loaded or made in code.
pub struct NamedModel {
    /// The path the game uses.
    pub path: str
    pub model: render.Model
}

/// A sound a game names: interleaved stereo at `SAMPLE_RATE`.
pub struct Clip {
    pub path: str
    pub samples: Vec<f32>
}

/// A sound that was made in code, under the name that the game has for it: `platform.Clip.of(SPARK, sound.slide(from: 900.0,
/// to: 300.0).for_device())`.
pub fn Clip.of(sound: sack.Sound, move samples: Vec<f32>) -> Clip

/// An input event that arrives at a set frame, for runs that nobody watches.
@derive(Copy)
pub struct Scripted {
    pub frame: u64
    pub event: sack.InputEvent
}

/// How a player keeps a good moment, or shows a bug: a button that stores the last seconds of the run
/// as a recording. `--replay` plays the file, and `sack.Recording.parse` reads it.
pub struct Keep {
    pub button: sack.Button = .F9
    pub seconds: f32 = 30.0
    /// Where the files go: `moment-1.txt`, `moment-2.txt` and so on.
    pub folder: str = "moments"
}

pub struct DesktopOptions {
    /// Names the folder for the player's saves. Empty keeps no saves between runs.
    pub name: str = ""
    /// The asset folder, seen from the working folder. A folder of this name beside the program comes
    /// first, which is where a packed game has it.
    pub assets: str = "assets"
    /// Looked up before files.
    pub pictures: Vec<Picture> = []
    pub models: Vec<NamedModel> = []
    pub clips: Vec<Clip> = []
    pub seed: u64 = 1
    /// Ends the run after this many frames. 0 runs until the player closes the window.
    pub frames: u64 = 0
    /// Shows no window, opens no sound device and gives every frame one fixed step. Files then arrive
    /// one frame after the game asks, so the run always ends the same.
    pub hidden: bool = false
    /// With `hidden`: runs by the real clock at 60 frames a second, with the sound device at volume 0.
    /// For measuring. Add `silent` on a computer without a device.
    pub real_time: bool = false
    /// Prepares chosen programs behind loading. A flat game without a loading page keeps its on-demand opening path.
    pub prepare_pipelines: bool = true
    /// Plays without a sound device that anyone hears.
    pub silent: bool = false
    /// How many players the keyboard and the mouse play, one after the other: F7 hands them to the next, and the picture
    /// says who has them. For trying a game for several alone. A gamepad is a player of its own beside them.
    pub players: u64 = 1
    pub script: Vec<Scripted> = []
    /// Does what happens in this recording as if the player did it, in the same frames. `play` puts it into `script`.
    pub hand: str = ""
    /// The version of a hand-authored input recording, when `play` has read one. No snapshot state.
    pub hand_movement: Option<u64> = .None
    /// Runs the recording in this file instead of listening to the player, then ends.
    pub replay: str = ""
    /// Hands the recording of `replay` over with `Played.recording`, and goes on reporting what the player does. For a
    /// tool that plays the recording itself, such as `sack run --inspect`, where somebody works the panel meanwhile.
    pub apart: bool = false
    /// Writes everything that happens to this file, for `replay` and `sack.replay`.
    pub record: str = ""
    /// Lets the player keep the last seconds of the run. The whole run is then in memory, which takes 5
    /// to 16 MB for an hour. `.None` keeps nothing and costs nothing.
    pub keep: Option<Keep> = .None
    /// The `sack.world_shape` of the game, for the recordings. `play` fills it in.
    pub shape: u64 = 0
    /// The game's opening-page order. `play` fills it in; ordinary games leave it at 0.
    pub opening: u64 = 0
    /// Writes the state at the end of the run here, as JSON.
    pub dump: str = ""
    /// Saves the last frame as a PNG here.
    pub png: str = ""
    /// Saves a picture every so many seconds of the game too, beside `png` and with the time in the name: `walk-0060s.png`. 0
    /// saves none.
    pub png_every: f32 = 0.0
    /// Shows a picture, a model or a sound in its new form when its file changes, for the time in which you make the
    /// game. It needs a run by the clock, so not `hidden` alone and no `replay`.
    pub watch: bool = false
    /// The file that keeps save data, in place of the one that `name` leads to.
    pub saves: str = ""
    /// Prints what the packages of the game refused, also in a packed game. Without it a packed game is
    /// silent, because its player can do nothing about it, and any other run prints them.
    pub problems: bool = false
    /// Prints how even the frames and the sound were when the run ends.
    pub report: bool = false
    /// Shows what the systems cost over the picture, and writes the numbers of the whole run to this file, for
    /// `profile.parse`. F8 hides them. The build has to measure, and `sack run --profile` makes one that does.
    pub profile: str = ""
    /// The packages that draw what they know over the picture, by the names of `sack.debug_names`, or `all`. F5 hides
    /// that and shows it again. What the game draws with `cx.debug` always shows. A packed game draws neither.
    pub show: Vec<str> = []
    /// With `debug` on, the first thing the validation layer reports ends the run.
    pub gpu: GpuOptions = GpuOptions {}
    pub after_loss: AfterLoss = AfterLoss {}
}

/// The recording that a run was asked to replay, for a tool that plays it itself: see `DesktopOptions.apart`.
pub service Played { fn recording() -> Option<sack.Recording>; }

/// The desktop host. Give it the pictures and sounds a game makes in code, or none.
pub layer Desktop(how: DesktopOptions): sack.Host, Played needs { Plain, std.sys.Fs, std.sys.Stdio, std.sys.Threads } fails { Error }
```

## `events.blood`: Turns SDL's events into the engine's input events

```blood
/// What the pads and keys last reported. SDL sends one stick axis at a time and triggers as axes,
/// while the engine wants whole sticks and buttons.
@derive(Copy, Eq)
pub struct Devices {
    // private state
}

/// Nothing held and every stick at rest.
pub fn Devices.new() -> Devices

/// What one turn of the event pump saw.
pub struct Pumped {
    pub events: Vec<sack.InputEvent> = []
    /// The player asked to close the window.
    pub closed: bool = false
    /// The window has a new size. Ask it for `pixels`.
    pub resized: bool = false
    /// Pads that arrived and left since the last turn, by SDL's id.
    pub pads_added: Vec<u32> = []
    pub pads_removed: Vec<u32> = []
}

/// Reads every waiting event. New pads are opened, so they start to report.
pub fn Platform.pump(_p: Platform, mut devices: Devices) -> Pumped needs { Sdl }

/// Shakes a pad for `ms` milliseconds. `low` and `high` are the two motors, 0 to 1.
pub fn Platform.rumble(_p: Platform, pad: u32, low: f32, high: f32, ms: u32) -> bool needs { Sdl }
```

## `gpu_codes.blood`: How a GPU opens, and SDL's numbers for the contract's enums

```blood
/// Which graphics interface to use. `.Any` lets SDL choose. `.Direct3d12` and `.Vulkan` go through SDL.
/// `.NativeVulkan` is the engine's own backend from `engine/vulkan`.
@derive(Copy, Eq, Show)
pub enum Backend { Any, Direct3d12, Vulkan, NativeVulkan, WebGpu }

/// How a GPU opens.
@derive(Copy)
pub struct GpuOptions {
    pub backend: Backend = Backend.Any
    /// Checks every call and turns the system's validation layer on. `Platform.complaints` lists what it says, and
    /// `Platform.gpu_remark` says when there is none.
    pub debug: bool = false
    /// Waits for the card after every pass, where the backend can. `debug` does it too. It is slow, and a pass that loses
    /// the card is then known by its name.
    pub step: bool = false
    /// Where `.NativeVulkan` cannot run on hardware, SDL draws, and `Platform.gpu_note` says why.
    /// This includes initial renderer, shader and resource setup. The game world keeps its state.
    /// False also permits software or virtual cards, for an explicit Vulkan request or a test.
    /// `--gpu vulkan` and `BLOODSACK_GPU=vulkan` turn this off.
    pub or_sdl: bool = true
}
```

## `in_turn.blood`: One open list of work at a time, for SDL's Vulkan without a window

```blood
/// Lies between SDL's driver and `Careful`.
pub layer InTurn: gpu.Driver, Cards needs { gpu.Driver, Cards }
```

## `log.blood`: What SDL and the GPU's validation layer complained about

```blood
/// SDL calls this for every log line. It counts warnings and errors in an SDL atomic and keeps the
/// text of the first 64 in SDL's global properties, so no Blood state is shared between threads.
pub fn on_log(user: Address, _category: i32, priority: i32, message: std.ffi.CStr) needs { Sdl }

/// Every warning and error since the program started, oldest first: at most 64 of SDL's, behind those of a backend of
/// its own. A test asserts that it is empty.
pub fn Platform.complaints(_p: Platform) -> Vec<str> needs { Sdl, Cards }
```

## `models.blood`: Models from the asset folder, for `cx.scene.model(..)` and the component `sack.Mesh`

```blood
/// A model out of the bytes of one file, for tools and tests: a GLB with its pictures inside, or a baked
/// one. `path` names it in messages.
pub fn read_model(path: str, move bytes: Vec<u8>) -> render.Model fails { Error }

/// A loaded model as the renderer takes it. Every node that holds a mesh becomes parts, in the place it
/// has at rest. The store must have loaded it, with the pictures it needs.
pub fn model_from(store: assets.Assets, handle: assets.Handle<assets.Model>) -> render.Model fails { Error }
```

## `pace.blood`: Frame times: what the game is told, and how even they were

```blood
/// Turns measured frame times into even ones.
///
/// A display shows a picture every 16.67 ms, but the program wakes up a little early or late. Told the
/// raw times, a game now and then runs two steps in one frame and none in the next, and motion
/// stutters. The pacer tells it whole pictures, and pays the difference back a little at a time, so
/// the game's clock never drifts from the real one.
@derive(Copy)
pub struct Pacer {
    // private state
}

pub fn Pacer.new(refresh_ns: u64) -> Pacer

/// The time to tell the game for a frame that took `raw` nanoseconds.
pub fn Pacer.even(mut p: Pacer, raw: u64) -> u64

/// How even the frames of a run were.
@derive(Copy)
pub struct PaceReport {
    pub frames: u64 = 0
    pub mean_ms: f64 = 0.0
    /// The standard deviation.
    pub spread_ms: f64 = 0.0
    pub worst_ms: f64 = 0.0
    /// Frames that took more than one and a half pictures.
    pub late: u64 = 0
    /// Milliseconds the engine and the game worked in a frame, without waiting for the display.
    pub work_ms: f64 = 0.0
    /// The same for the frame that took longest. A game hangs when this is longer than a picture.
    pub worst_work_ms: f64 = 0.0
    /// Which frame that was, counted from 1.
    pub worst_frame: u64 = 0
}
```

## `reader.blood`: Reads the game's files, and writes its saves, on a thread of its own, so a slow disk never delays a frame

```blood
/// Reads a file of the folder `root`: the baked form when there is one, else the file itself.
pub fn read_inside(root: str, want: sack.FileWant) -> sack.File needs { std.sys.Fs }
```

## `recover.blood`: Going on after the graphics card was lost

```blood
/// What a run does when the graphics card stopped answering and everything on it is gone. In a window the game always
/// goes on.
@derive(Copy)
pub struct AfterLoss {
    /// Goes on in a hidden run too, for a test with `gpu.Losing`. Such a run then shows its pictures in the hidden
    /// window as well, so all of the way back is tried. Without it a hidden run ends, because a test must not take what
    /// is left for a good result.
    pub go_on: bool = false
    /// Seconds that the card may take to come back. Right after a reset the driver refuses for a while.
    pub patience: f32 = 10.0
}
```

## `sdl.blood`: The C surface of SDL3 (zlib licence) for windows, input, time, memory, logging and sound

```blood
/// SDL outside its GPU API.
pub extern service Sdl {








    // private state
}
```

## `sdl_driver.blood`: SDL's GPU API as the engine's GPU contract

```blood
/// Gives the GPU a window to draw in. The picture takes linear light where the system allows it, like
/// every `Srgb` texture. With `vsync` a frame waits for the display.
pub fn attach(g: gpu.Gpu, w: Window, vsync: bool = true) -> gpu.Surface needs { Cards } fails { Error }

/// Takes the window back. Do it before the window closes.
pub fn detach(g: gpu.Gpu, w: Window) needs { Cards }

/// `gpu.Driver` through SDL. `platform.Native` holds it, with `Careful` over it.
pub layer SdlDriver: gpu.Driver, Cards needs { Sdl, SdlGpu }
```

## `sdl_gpu.blood`: The C surface of SDL's GPU API: the structs it reads and the functions this package calls

```blood
/// SDL's GPU API.
pub extern service SdlGpu {








    // private state
}
```

## `sounds.blood`: The way from the game's sound to the device, as plain functions over samples

```blood
/// What a run's sound was like.
@derive(Copy)
pub struct SoundReport {
    /// How often the device ran out of sound while the game was running.
    pub gaps: u64 = 0
    /// Milliseconds from `cx.audio.play` until the device gets the first sample, on average and at most.
    pub latency_ms: f64 = 0.0
    pub worst_ms: f64 = 0.0
    /// Milliseconds the store is meant to hold when a frame begins.
    pub store_ms: f64 = 0.0
    /// Seconds of sound handed to the device.
    pub seconds: f64 = 0.0
}

/// Decides how much sound goes to the device in each frame.
pub struct Feeder {
    // private state
}

/// A feeder for a device that takes `piece` frames at once.
pub fn Feeder.new(piece: u64) -> Feeder

/// One frame of the game. `game` is the sound it made, `queued` the frames that wait at the device,
/// and `running` whether its fixed steps run. The answer goes to the device: interleaved stereo.
pub fn Feeder.feed(mut f: Feeder, game: [f32], queued: u64, running: bool) -> Vec<f32>

/// What the sound was like so far.
pub fn Feeder.report(f: Feeder) -> SoundReport

/// Decodes a WAV or FLAC file to interleaved stereo at `SAMPLE_RATE`.
pub fn decode_sound(bytes: [u8]) -> Vec<f32> fails { Error }
```

## `window.blood`: The window

```blood
/// How a window opens.
@derive(Copy)
pub struct WindowOptions {
    /// Never shown. Tests and offscreen renders use it.
    pub hidden: bool = false
    pub resizable: bool = true
    pub fullscreen: bool = false
}

/// An open window. Give it back with `close`.
pub linear struct Window {
    // private state
}

/// Opens a window of `width` by `height` points.
pub fn Window.open(_p: Platform, title: str, width: u32, height: u32, how: WindowOptions = WindowOptions {}) -> Window needs { Sdl } fails { Error }

/// Closes the window. Detach it from its GPU first.
pub fn Window.close(move w: Window) needs { Sdl }

/// Changes the title bar.
pub fn Window.set_title(w: Window, title: str) needs { Sdl }

/// Asks for a size in points. The new size arrives with a later event.
pub fn Window.set_size(w: Window, width: u32, height: u32) needs { Sdl }

/// Enters or leaves borderless fullscreen.
pub fn Window.set_fullscreen(w: Window, on: bool) needs { Sdl }

/// Shows the cursor, hides it, or holds it in place and reports only how the mouse moves.
pub fn Window.set_cursor(w: Window, cursor: sack.Cursor) needs { Sdl }

/// Starts or ends text input. While it is on, a phone shows its keyboard.
pub fn Window.set_typing(w: Window, on: bool) needs { Sdl }

/// Positions input-method candidates by the painted caret, given in drawable pixels.
pub fn Window.set_typing_area(w: Window, caret: math.Vec4) needs { Sdl }

/// Nanoseconds between two pictures on the window's display. 60 Hz when the display does not say.
pub fn Window.refresh_ns(w: Window) -> u64 needs { Sdl }

/// The drawable size in pixels.
pub fn Window.pixels(w: Window) -> (u32, u32) needs { Sdl }

/// The size in points, which is the unit of pointer positions.
pub fn Window.points(w: Window) -> (u32, u32) needs { Sdl }

/// Whether the window was opened hidden or has been hidden since.
pub fn Window.hidden(w: Window) -> bool needs { Sdl }
```
