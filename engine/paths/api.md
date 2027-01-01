# API of `paths`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Path traced pictures while a game stands still. The comment in [`package.blood`](package.blood) says how to begin. These are the 5 types and 10
functions of the package, in the namespace `paths`.

| File | What it holds |
|---|---|
| `shaders` | `shaders` |
| `tracer` | The layer that traces paths, and the service that a menu or a photo mode talks to |

## `shaders.blood`: `shaders`

```blood
/// `compose_cs` of `shaders/compose.slang`.
pub fn compose_cs() -> gpu.Shader

/// `meter_cs` of `shaders/meter.slang`.
pub fn meter_cs() -> gpu.Shader

/// `moving_cs` of `shaders/moving.slang`.
pub fn moving_cs() -> gpu.Shader

/// `over_cs` of `shaders/over.slang`.
pub fn over_cs() -> gpu.Shader

/// `paths_cs` of `shaders/paths.slang`.
pub fn paths_cs() -> gpu.Shader

/// `probes_cs` of `shaders/probes.slang`.
pub fn probes_cs() -> gpu.Shader

/// `show_fs` of `shaders/show.slang`.
pub fn show_fs() -> gpu.Shader

/// `spatial_weights_cs` of `shaders/spatial.slang`.
pub fn spatial_weights_cs() -> gpu.Shader

/// `spatial_cs` of `shaders/spatial.slang`.
pub fn spatial_cs() -> gpu.Shader

/// `temporal_cs` of `shaders/temporal.slang`.
pub fn temporal_cs() -> gpu.Shader
```

## `tracer.blood`: The layer that traces paths, and the service that a menu or a photo mode talks to

```blood
/// When the picture is path traced.
@derive(Copy, Eq, Show)
pub enum Tracing {
    /// Never. The game has its own light, and nothing here costs anything.
    Off
    /// While everything stands still. The picture gets better with each frame, and the game keeps its pace.
    Still
    /// Always. While something moves there is grain, and a frame takes as long as it needs.
    Always
}

/// What a player or a photo mode may choose.
@derive(Copy)
pub struct Player {
    pub tracing: Tracing = Tracing.Still
    /// How often light may bounce, from 1 to 64. Chance ends most paths long before, and that is right on average. Fewer
    /// bounces make closed bright rooms darker than they are: with 8 by some hundredths.
    pub bounces: u32 = 32
    /// The most accumulated paths for each pixel. The picture is done earlier when no pixel gets visibly better. The moving
    /// filter instead traces each frame, adding a second path where history is short, and never declares convergence.
    pub most: u32 = 8192
    /// The least paths before measured convergence may end a picture. Zero keeps the usual adaptive stop.
    pub least: u32 = 0
    /// Reconstructs one or two paths per moving frame. Experimental, only for `.Always`; `.Still` keeps its exact accumulation.
    pub filter: bool = false
}

/// How far the picture is.
pub struct Progress {
    /// Paths that every pixel has had.
    pub samples: u32 = 0
    /// The share of the pixels that have more grain than an eye sees, from 1 down to 0. At 0.01 the picture begins to show.
    pub grain: f32 = 1.0
    /// How much of the traced picture is shown, from 0 to 1.
    pub shown: f32 = 0.0
    /// Paths that every pixel gets in one frame. Below 1, a frame does a part of the picture.
    pub pace: f32 = 0.0
    /// All of the traced picture is shown, it is as good as it gets, and the card has nothing more to do.
    pub done: bool = false
    /// What keeps the picture from starting, such as "the model `hero` of the entity 12v0 bends". Empty while it is being
    /// traced.
    pub waits_for: str = ""
}

/// The latest moving sample, for diagnostic captures after submission and before the next frame. The textures belong to
/// `device`. Signal and emission RGB store `log2(1 + light)`; response is linear. Available with `inspect_stages(true)`.
@derive(Copy)
pub struct Inspection {
    pub device: u64
    pub signal: gpu.Texture
    pub response: gpu.Texture
    pub emission: gpu.Texture
    /// Optional per-group sums for raw, temporal before clipping, clipped, and spatial strides 1, 2, 4, 8, 1 and 1. Four floats
    /// per group are RGB radiance sums and pixel count. Each stage has `stage_groups` consecutive groups.
    pub means: Option<gpu.Buffer> = .None
    pub stage_groups: u32 = 0
    /// Retained moments are log-encoded in xy, history length is z, and w is the finite half identity code.
    pub statistics: gpu.Texture
    /// Sparse transport differences and their surface guide for a diagnostic readback.
    pub gradients: gpu.Texture
}

/// The path tracer. `Traced` answers.
pub service Tracer {
    fn set_player(player: Player);
    fn progress() -> Progress;
    /// The latest unfiltered moving sample, available while `inspect_stages(true)` is enabled.
    fn inspect() -> Option<Inspection>;
    /// Records stage means and raw inspection maps. Off by default; enabling it adds GPU work, a texture and a readback buffer.
    fn inspect_stages(on: bool);
}

pub layer Traced: render.Passes, render.Prepares, Tracer needs { render.Passes, render.Prepares, rays.Rays, gpu.Driver }
```
