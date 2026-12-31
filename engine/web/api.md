# API of `web`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

A browser host. The comment in [`package.blood`](package.blood) says how to begin. These are the 2 types and 13
functions of the package, in the namespace `web`.

| File | What it holds |
|---|---|
| `web` | The browser drives one frame at a time |
| `draw` | The engine's 2D painter and its Slang shaders over the same gpu.Driver as a desktop |

## `web.blood`: The browser drives one frame at a time

```blood
/// Answered by host.mjs. Every byte range is borrowed only until the call returns.
pub extern service Browser {
    fn message(kind: u32, bytes: [u8]) = "sack_web_message";
    fn samples(samples: [f32], channels: u32, volume: f32, pan: f32, pitch: f32) = "sack_web_samples";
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
}

/// Turns browser messages into the engine's input. Unknown event names are refused.
pub fn input(events: Vec<Event>) -> Vec<sack.InputEvent> fails { std.Malformed }

/// Starts a game with the page's saved entries. The opaque handle belongs to this wasm instance.
pub fn open<G: sack.Game + sack.World + std.Storable>(seed: u64, saves: [u8], driver: u64, format: u32) -> u64 needs { Browser, gpu.Driver, wgpu.Host }

/// The kept driver state for an export to provide before it calls this host.
pub fn driver<G: sack.Game + sack.World + std.Storable>(id: u64) -> u64

/// Queues a batch of input for the next frame. 0 refuses the entire batch, 1 accepts it.
pub fn events<G: sack.Game + sack.World + std.Storable>(id: u64, bytes: [u8]) -> u32

/// A fetch result, including a failure, arrives as part of the next frame.
pub fn file<G: sack.Game + sack.World + std.Storable>(id: u64, path: [u8], baked: [u8], bytes: [u8], why: [u8], look: u32) -> u32

/// Advances and presents one frame. 0 is an invalid handle, 1 continues, 2 ends the game.
pub fn frame<G: sack.Game + sack.World + std.Storable>(id: u64, ns: u64, width: f32, height: f32) -> u32 needs { Browser, gpu.Driver }

/// Advances a frame and lends the same menus that the game's main shows. The callback receives the world and an opaque painter handle.
pub fn frame_with<G: sack.Game + sack.World + std.Storable>(id: u64, ns: u64, width: f32, height: f32, shown: (G, u64) -> ()) -> u32 needs { Browser, gpu.Driver }

/// Sends the complete state to the page's inspector, outside the game's hooks.
pub fn inspect<G: sack.Game + sack.World + std.Storable>(id: u64) -> u32 needs { Browser }

/// Releases this game's world. Call before discarding an instance that has not trapped.
pub fn close<G: sack.Game + sack.World + std.Storable>(id: u64) -> bool needs { gpu.Driver }
```

## `draw.blood`: The engine's 2D painter and its Slang shaders over the same gpu.Driver as a desktop

```blood
/// Lends a menu to the painter handle supplied by `frame_with`. The game source still lends it with screen.show in main.
pub fn menu(painter: u64, ui: gui.Ui)

/// Shows a supplied scene through this session's painter, without advancing or changing the game. For host previews and picture tests.
pub fn show<G: sack.Game + sack.World + std.Storable>(id: u64, scene: sack.Scene) -> u32 needs { gpu.Driver, Browser }

/// Adds a decoded image to the browser painter, outside game state. Rows are tightly packed RGBA8 in sRGB.
pub fn image<G: sack.Game + sack.World + std.Storable>(id: u64, path: [u8], width: u32, height: u32, bytes: [u8]) -> u32 needs { gpu.Driver, Browser }

/// Decodes PNG bytes as the native host does. Canvas decoding loses the colour of transparent edge texels.
pub fn picture<G: sack.Game + sack.World + std.Storable>(id: u64, path: [u8], bytes: [u8]) -> u32 needs { gpu.Driver, Browser }
```
