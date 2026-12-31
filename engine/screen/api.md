# API of `screen`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Shows a game's menus: it draws what `engine/gui` built, over the engine's picture. The comment in [`package.blood`](package.blood) says how to begin. These are the 4 types and 9
functions of the package, in the namespace `screen`.

| File | What it holds |
|---|---|
| `screen` | What a game lends, and the pass that draws it |
| `shaders` | `shaders` |

## `screen.blood`: What a game lends, and the pass that draws it

```blood
/// Lends the UI for the next picture. Call it once for each, as the package's example does.
pub fn show(ui: gui.Ui) needs { Easel }

/// Takes what a game lends. The layer `screen.Screen` provides it, so a compiler that asks for `screen.Easel`
/// wants that layer in `main`.
pub service Easel { fn lend(ui: gui.Ui) }

/// Name it in `main` after `platform.Native`, and after the layers whose work the menus cover.
pub layer Screen: render.Passes, Easel needs { render.Passes, gpu.Driver }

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

/// Keeps the menu's letters and quads between frames. The GPU owns its resources; close the painter before the GPU.
pub struct Painter {
    // private state
}

/// An empty painter. No GPU work is done until somebody lends a UI.
pub fn Painter.new() -> Painter

/// Lends one frame, including only the atlas rows that changed since the previous one.
pub fn Painter.lend(mut p: Painter, ui: gui.Ui)

/// Image paths of the lent picture, in the order that `draw` takes their textures.
pub fn Painter.images(p: Painter) -> Vec<str>

/// Draws the lent UI over a target, preserving its contents. An absent image leaves its place empty.
pub fn Painter.draw(mut p: Painter, mut g: gpu.Gpu, mut c: gpu.Commands, target: gpu.Texture, images: Vec<Option<gpu.Texture>>) needs { gpu.Driver } fails { gpu.Error }

/// Releases its staging memory. The GPU owns the buffers, textures and pipeline.
pub fn Painter.close(move p: Painter, g: gpu.Gpu) needs { gpu.Driver }
```

## `shaders.blood`: `shaders`

```blood
/// `screen_vs` of `shaders/screen.slang`.
pub fn screen_vs() -> gpu.Shader

/// `screen_fs` of `shaders/screen.slang`.
pub fn screen_fs() -> gpu.Shader
```
