# API of `scenery`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Shows what a game has besides models and sprites, in the same frame. The comment in [`package.blood`](package.blood) says how to begin. These are the 2 types and 3
functions of the package, in the namespace `scenery`.

| File | What it holds |
|---|---|
| `scenery` | What a game lends, and what the passes keep between frames |
| `passes` | The passes |

## `scenery.blood`: What a game lends, and what the passes keep between frames

```blood
/// What there is to show. All of it is optional.
pub struct Shown {
    /// `w.fx.stage`: every effect. Its particles must be on the card.
    pub effects: Option<view fx.Stage> = .None
    /// A learned bank that will be shown later. Loading prepares its programs without playing or consuming its steps.
    /// An ordinary `effects` loan already declares its bank, even when it has no particles yet.
    pub known: Option<view fx.Stage> = .None
}

/// Lends it for the next picture. Call it once for each, as the package's example does. A test that steps a game by
/// hand steps one frame, calls this, and steps the next. A stage that is new, or that a snapshot brought back, begins
/// with an empty card: what flew is gone, and what streams fills up again.
pub fn show(s: Shown) needs { Shelf }

/// Takes what a game lends. Call `show`, which fills in what you leave out. The layer `scenery.Scenery` provides it,
/// so a compiler that asks for `scenery.Shelf` wants that layer in `main`.
pub service Shelf { fn lend(effects: Option<view fx.Stage>, known: Option<view fx.Stage>); }

/// Keeps Scenery's learned bank, pending steps and card resources across separate host frame calls.
pub fn keep_scenery() -> u64 fails { gpu.Error }

/// Releases kept Scenery state after its GPU and provide scopes have closed.
pub fn drop_scenery(kept: u64)
```

## `passes.blood`: The passes

```blood
/// Name it in `main` after `platform.Native`.
pub layer Scenery: render.Passes, Shelf needs { render.Passes, gpu.Driver, render.LayerState }
```
