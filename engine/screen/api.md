# API of `screen`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Shows a game's menus: it draws what `engine/gui` built, over the engine's picture. The comment in [`package.blood`](package.blood) says how to begin. These are the 7 types and 18
functions of the package, in the namespace `screen`.

| File | What it holds |
|---|---|
| `screen` | What a game lends, and the pass that draws it |
| `captions` | The same temporary caption plate or reserved band for window and browser hosts |
| `painter` | The UI's painter outside a render plan |
| `shaders` | `shaders` |

## `screen.blood`: What a game lends, and the pass that draws it

```blood
/// Lends the UI for the next picture. Call it once for each, as the package's example does.
pub fn show(ui: gui.Ui) needs { Easel }

/// Takes what a game lends. The layer `screen.Screen` provides it, so a compiler that asks for `screen.Easel`
/// wants that layer in `main`.
pub service Easel { fn lend(ui: gui.Ui) }

/// Name it in `main` after `platform.Native`, and after the layers whose work the menus cover.
/// A host may supply keep_screen through render.Retained to keep its atlas across provide scopes.
pub layer Screen: render.Passes, Easel needs { render.Passes, gpu.Driver, render.LayerState }

/// Keeps screen.Screen state for a host whose provide scope ends between pictures.
pub fn keep_screen() -> u64 fails { gpu.Error }

/// Releases kept screen.Screen state after the GPU and its provide scopes have closed.
pub fn drop_screen(kept: u64)

/// Lends the UI of a tool, which lies over the game and over its menus. In a picture for which nobody does, there
/// is none.
pub fn show_over(ui: gui.Ui) needs { Glass }

/// How large the things of a picture are, which only the renderer knows: images in pixels, and models as a box in
/// their own space. By the path that the game uses.
pub struct Sizes { pub images: Map<str, math.Vec2> = Map.new(), pub models: Map<str, math.Aabb> = Map.new() }

/// What a tool lends to the renderer, and what it wants to know from it. The layer `screen.Over` provides it.
pub service Glass {
    fn lay(ui: gui.Ui);
    /// Asks how large the things of this scene are. What is known is in the answer of a later picture.
    fn sizes(scene: sack.Scene) -> Sizes;
}

/// `Screen` for a tool. A game has its own, and the two do not know each other.
pub layer Over: render.Passes, Glass needs { render.Passes, gpu.Driver }
```

## `captions.blood`: The same temporary caption plate or reserved band for window and browser hosts

```blood
/// Allocates no UI or GPU resources until captions are enabled. Close before discarding a band that has drawn.
pub struct CaptionBand {
    pub fit: Option<sack.CaptionFit> = .None
    // private state
}

/// An empty band. Off keeps no GUI or device resources.
pub fn CaptionBand.new() -> CaptionBand

/// Returns the unchanged-size game target. Off returns the host target and releases any previous band.
pub fn CaptionBand.prepare(mut b: CaptionBand, mut g: gpu.Gpu, target: gpu.Texture, wishes: sack.Wishes, density: f32, bottom: f32 = 0.0) -> gpu.Texture needs { gpu.Driver } fails { gpu.Error }

/// Shows translated descriptions on a temporary plate or in the player's reserved band. `bottom` clears host controls in physical pixels.
pub fn CaptionBand.draw(mut b: CaptionBand, mut g: gpu.Gpu, mut c: gpu.Commands, target: gpu.Texture, lines: [str], language: str, density: f32, pixel_art: bool = false, bottom: f32 = 0.0) needs { gpu.Driver } fails { gpu.Error }

/// Layout and missing-glyph diagnostics of the current caption picture. Off has none.
pub fn CaptionBand.problems(b: CaptionBand) -> Vec<str>

/// Returns this band's GPU resources. CPU caption lines belong to the host and survive graphics recovery.
pub fn CaptionBand.close(move b: CaptionBand, mut g: gpu.Gpu) needs { gpu.Driver }

/// Builds the shared plate or reserved band. Empty plate captions paint only the full game image; `bottom` clears host controls.
pub fn caption_picture(mut ui: gui.Ui, fit: sack.CaptionFit, lines: [str], density: f32, bottom: f32 = 0.0)
```

## `painter.blood`: The UI's painter outside a render plan

```blood
/// Adds the shared menu and caption painter to a host's pipeline inventory, using its output format.
pub fn prepare_painter(mut p: render.Preparation, order: render.LoadOrder)

/// One texture in the order of `Painter.images`. An absent texture leaves its place empty.
pub struct PaintedImage {
    pub texture: Option<gpu.Texture> = .None
    /// Picks one source pixel for each whole output pixel, without mixing its neighbours.
    pub pixel_art: bool = false
}

/// How the target starts. By default the lent UI lies over its existing contents.
pub struct PaintHow {
    /// A clear colour in linear RGBA, when the UI is the whole picture rather than an overlay.
    pub clear: Option<[f32; 4]> = .None
}

/// Keeps the UI's letters, quads and pipelines between frames. Call `close` before discarding one that has drawn.
pub struct Painter {
    // private state
}

/// An empty painter. No GPU work is done until a lent UI is drawn.
pub fn Painter.new() -> Painter

/// Lends one frame, including only the atlas rows that changed since the previous one.
pub fn Painter.lend(mut p: Painter, ui: gui.Ui) needs { gpu.Driver }

/// Image paths of the lent picture, in the order that `draw` takes their textures.
pub fn Painter.images(p: Painter) -> Vec<str>

/// Draws the lent UI once, in the target's format. Keeps its contents unless `clear` is given. Missing image textures leave empty places.
pub fn Painter.draw(mut p: Painter, mut g: gpu.Gpu, mut c: gpu.Commands, target: gpu.Texture, images: [PaintedImage] = [], how: PaintHow = PaintHow {}) needs { gpu.Driver } fails { gpu.Error }

/// Gives back this painter's textures, buffers, sampler, staging and every pipeline. A lost device has already given its own back.
pub fn Painter.close(move p: Painter, mut g: gpu.Gpu) needs { gpu.Driver }
```

## `shaders.blood`: `shaders`

```blood
/// `screen_vs` of `shaders/screen.slang`.
pub fn screen_vs() -> gpu.Shader

/// `screen_fs` of `shaders/screen.slang`.
pub fn screen_fs() -> gpu.Shader
```
