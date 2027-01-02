# API of `web`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

A browser host. The comment in [`package.blood`](package.blood) says how to begin. These are the 4 types and 24
functions of the package, in the namespace `web`.

| File | What it holds |
|---|---|
| `web` | The browser drives one frame at a time |
| `caption_painter` | The build lends the shared Painter only to a game that uses wishes or menus |
| `draw` | The shared renderer and passes over the browser gpu.Driver |
| `models` | The same asset decoder and model conversion as the desktop, fed by asynchronous browser fetches |

## `web.blood`: The browser drives one frame at a time

```blood
/// Answered by host.mjs. Every byte range is borrowed only until the call returns.
///
/// | Message kind | Meaning |
/// |---|---|
/// | 1 | One game frame finished |
/// | 2 | Save entries |
/// | 3 | Fetch a file |
/// | 4 | Developer problem |
/// | 5 | Play a sound file |
/// | 6 | Inspector state snapshot |
/// | 7 | A complete game picture was submitted: one byte 1, or 0 for loading or a refused picture |
/// | 8 | Fetch image paths |
/// | 9 | Discard a partial picture |
/// | 10 | Window request |
/// | 11 | Pipeline mode: one byte, 1 for preparation, 0 for drawing demand |
/// | 12 | Accessible reading: stop, text and language as JSON |
/// | 13 | Text input position and language |
/// | 14 | Controller rumble request |
/// | 15 | The named reason a complete game picture could not be submitted |
/// | 16 | Fetch a model file or relative dependency through the shared asset decoder |
/// | 17 | A model actually reached the renderer: path and loaded material/skin counts |
/// | 18 | A binary checkpoint made by the engine's ordinary snapshot writer |
/// | 19 | A checkpoint or continuation could not be made, with its named reason |
/// | 20 | Inspector-only painted widget centres for real pointer/touch proofs |
/// | 21 | A bounded immutable-store request: eight-byte reply limit, then the binary overlay packet |
pub extern service Browser {
    fn message(kind: u32, bytes: [u8]) = "sack_web_message";
    fn samples(samples: [f32], channels: u32, volume: f32, pan: f32, pitch: f32) = "sack_web_samples";
    /// Physical pixels occupied by the page's visible thumb controls, outside the game's state.
    fn caption_bottom() -> f32 = "sack_web_caption_bottom";
}

/// An event from the page. Coordinates are canvas pixels, and pad numbers count from one.
@derive(std.Json)
pub struct Event {
    pub kind: str
    pub button: Option<sack.Button> = .None
    pub x: f32 = 0.0
    pub y: f32 = 0.0
    pub number: u32 = 0
    pub pad: u8 = 0
    /// Committed text or the input method's current preview, according to kind.
    pub text: str = ""
    /// A composition selection's Unicode-scalar offset and length. Absent for older text-only hosts.
    pub start: Option<u32> = .None
    pub length: u32 = 0
}

/// Turns browser messages into the engine's input. Unknown event names are refused.
pub fn input(events: Vec<Event>) -> Vec<sack.InputEvent> fails { std.Malformed }

/// Starts a game with the page's saved entries. The opaque handle belongs to this wasm instance.
pub fn open<G: sack.Game + sack.World + std.Storable>(seed: u64, saves: [u8], driver: u64, format: u32, touch_left: bool = false, touch_right: bool = false) -> u64 needs { CaptionPainter, Browser, gpu.Driver, wgpu.Host, Drawing }

/// The kept driver state for an export to provide before it calls this host.
pub fn driver<G: sack.Game + sack.World + std.Storable>(id: u64) -> u64

/// Caps near sun-shadow maps for a host detail choice. Zero restores the renderer's normal size.
pub fn shadow_limit<G: sack.Game + sack.World + std.Storable>(id: u64, side: u32) -> u32

/// Attaches a kept layer handle owned and dropped by the generated entry. A name can be attached only once.
pub fn keep_layer<G: sack.Game + sack.World + std.Storable>(id: u64, name: str, kept: u64) -> bool

/// Reads a generated entry's kept layer handle. A closed game or absent layer returns zero.
pub fn layer<G: sack.Game + sack.World + std.Storable>(id: u64, name: str) -> u64

/// Closes only the graphics. The live world, clock, files, saves and queued input remain in this session.
pub fn suspend<G: sack.Game + sack.World + std.Storable>(id: u64) -> u32 needs { CaptionPainter, gpu.Driver, Drawing }

/// Attaches a new device and renderer to a suspended game, before its host attaches new kept layers.
pub fn resume<G: sack.Game + sack.World + std.Storable>(id: u64, driver: u64, format: u32) -> u32 needs { CaptionPainter, Browser, gpu.Driver, wgpu.Host, Drawing }

/// Queues a batch of input for the next frame. 0 refuses the entire batch, 1 accepts it.
pub fn events<G: sack.Game + sack.World + std.Storable>(id: u64, bytes: [u8]) -> u32

/// Selects gradual glyph preparation for the animation loop. Manual and exact runs leave it off.
/// This changes only the host's picture policy, outside the game's state and recording.
pub fn live_picture<G: sack.Game + sack.World + std.Storable>(id: u64, on: bool) -> u32

/// Reports the page's size in points and pixels per point. The next frame takes the desktop resize path.
pub fn resize<G: sack.Game + sack.World + std.Storable>(id: u64, width: f32, height: f32, scale: f32) -> u32

/// A fetch result, including a failure, arrives as part of the next frame.
pub fn file<G: sack.Game + sack.World + std.Storable>(id: u64, path: [u8], baked: [u8], bytes: [u8], why: [u8], look: u32) -> u32

/// Advances and presents one frame. 0 is an invalid handle, 1 continues, 2 ends the game.
pub fn frame<G: sack.Game + sack.World + std.Storable>(id: u64, ns: u64, width: f32, height: f32) -> u32 needs { CaptionPainter, Browser, gpu.Driver, gpu.PipelinePlanning, gpu.PipelineCompiler, render.Passes, Drawing }

/// Advances a frame and lends the same menus that the game's main shows. The callback receives the world and an opaque display handle.
pub fn frame_with<G: sack.Game + sack.World + std.Storable>(id: u64, ns: u64, width: f32, height: f32, shown: (G, u64) -> ()) -> u32 needs { CaptionPainter, Browser, gpu.Driver, gpu.PipelinePlanning, gpu.PipelineCompiler, render.Passes, Drawing }

/// Redraws the last scene and original UI callback after recovery, without advancing the game or its clock.
pub fn redraw_with<G: sack.Game + sack.World + std.Storable>(id: u64, shown: (G, u64) -> ()) -> u32 needs { CaptionPainter, Browser, gpu.Driver, gpu.PipelinePlanning, gpu.PipelineCompiler, render.Passes, Drawing }

/// Sends the complete state to the page's inspector, outside the game's hooks.
pub fn inspect<G: sack.Game + sack.World + std.Storable>(id: u64) -> u32 needs { Browser }

/// Saves the current run outside its hooks, using the same snapshot writer as desktop save/continue.
/// The page stores at most 2 MiB. A game that cannot snapshot stays playable and gets a named save status.
pub fn checkpoint<G: sack.Game + sack.World + std.Storable>(id: u64) -> u32 needs { Browser }

/// Restores a checkpoint before play resumes. An incompatible or damaged run leaves the new game unchanged.
pub fn continue_run<G: sack.Game + sack.World + std.Storable>(id: u64, bytes: [u8]) -> u32 needs { Browser }

/// Releases this game's world. Call before discarding an instance that has not trapped.
pub fn close<G: sack.Game + sack.World + std.Storable>(id: u64) -> bool needs { CaptionPainter, gpu.Driver, Drawing }

/// Best-effort pagehide exchange. One zero-time unfocused update flushes saved sources without a picture,
/// sound output or graphics services. Closing the page may still abort its transaction; Save and quit polls saved().
pub fn flush_saved<G: sack.Game + sack.World + std.Storable>(id: u64) -> u32 needs { Browser }
```

## `caption_painter.blood`: The build lends the shared Painter only to a game that uses wishes or menus

```blood
/// A kept caption compositor outside game state. The generated entry supplies the shared Screen implementation.
pub service CaptionPainter default NoCaptionPainter {
    /// Keeps one display's compositor. A plain game returns zero.
    fn open() -> u64 fails { gpu.Error };
    /// Drops that compositor while its GPU is still open.
    fn close(id: u64, mut g: gpu.Gpu);
    /// Chooses the unchanged-size game target before the renderer draws.
    fn prepare(id: u64, mut g: gpu.Gpu, target: gpu.Texture, wishes: sack.Wishes, density: f32, bottom: f32 = 0.0) -> gpu.Texture fails { gpu.Error };
    /// Shows a plate or reserved band, clearing the visible thumb controls by `bottom` physical pixels.
    fn draw(id: u64, mut g: gpu.Gpu, mut c: gpu.Commands, target: gpu.Texture, lines: [str], language: str, density: f32, pixel_art: bool, bottom: f32) fails { gpu.Error };
    /// Reports caption layout and missing letters.
    fn problems(id: u64) -> Vec<str>;
    /// Whether this build has menus or speech for the accessible live region.
    fn reads() -> bool;
}

/// An ordinary game without wishes keeps its original target, with no caption resources.
pub layer NoCaptionPainter: CaptionPainter
```

## `draw.blood`: The shared renderer and passes over the browser gpu.Driver

```blood
/// Selects geometry preparation in the shared renderer. The generated entry chooses it for the game.
pub service Drawing {
    fn open(mut g: gpu.Gpu) -> render.Renderer fails { gpu.Error };
    fn draw(mut r: render.Renderer, mut g: gpu.Gpu, mut c: gpu.Commands, scene: sack.Scene, target: gpu.Texture) fails { gpu.Error };
    /// Host-side model loading is linked only by the spatial implementation.
    fn open_models() -> u64;
    /// Releases the model loader after graphics are closed.
    fn close_models(id: u64);
    /// Requests files, decodes a bounded portion and uploads ready models. False while files are pending.
    fn models(id: u64, scene: sack.Scene, mut r: render.Renderer, mut g: gpu.Gpu) -> bool fails { gpu.Error };
}

/// Flat preparation without built-in 3D models. Pair with render.Flat2.
pub layer FlatDrawing: Drawing needs { gpu.Driver, render.Passes }

/// Complete geometry preparation. Pair with render.Engine.
pub layer SpatialDrawing: Drawing needs { gpu.Driver, render.Passes, Browser }

/// Draws a supplied fixture through the complete engine renderer.
pub fn show<G: sack.Game + sack.World + std.Storable>(id: u64, scene: sack.Scene) -> u32 needs { CaptionPainter, gpu.Driver, gpu.PipelinePlanning, gpu.PipelineCompiler, render.Passes, Drawing, Browser }

/// Adds raw RGBA to the renderer's existing image arrival path.
pub fn image<G: sack.Game + sack.World + std.Storable>(id: u64, path: [u8], width: u32, height: u32, bytes: [u8]) -> u32 needs { CaptionPainter, gpu.Driver, Browser, Drawing }

/// Preserves PNG texels exactly as the native host does.
pub fn picture<G: sack.Game + sack.World + std.Storable>(id: u64, path: [u8], bytes: [u8]) -> u32 needs { CaptionPainter, gpu.Driver, Browser, Drawing }
```

## `models.blood`: The same asset decoder and model conversion as the desktop, fed by asynchronous browser fetches

```blood
/// Delivers one model file or one of its relative dependencies to the host's pending asset requests.
/// The generated spatial wrapper exports this; flat games link no model decoder.
pub fn model_file<G: sack.Game + sack.World + std.Storable>(id: u64, path: [u8], bytes: [u8], why: [u8]) -> u32
```
