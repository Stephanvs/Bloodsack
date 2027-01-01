# API of `light2`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Light in flat games: lamps with soft shadows, one diffuse bounce, and the dark between them. The comment in [`package.blood`](package.blood) says how to begin. These are the 7 types and 24
functions of the package, in the namespace `light2`.

| File | What it holds |
|---|---|
| `by_hand` | The same light, worked out by the processor: for pictures without a graphics card, and for tests that hold the shaders to it |
| `lamps` | The layer that works out the light on flat things |
| `pick` | Which lamps shine in a picture, and how softly their shadows end |
| `shaders` | `shaders` |
| `transport` | Light that travels between the diffuse sources of a flat scene |
| `transport_gpu` | The same light transport on the card |

## `by_hand.blood`: The same light, worked out by the processor: for pictures without a graphics card, and for tests that hold the shaders to it

```blood
/// How much each cell of the mask is covered, from 0 to 1, row by row from the top.
pub struct Mask {
    pub width: u64
    pub height: u64
    pub cover: Vec<f32>
}

/// An empty mask for one part of a picture and its rim.
pub fn Mask.of(r: Region) -> Mask

/// The light on each cell of one part of the picture, red, green and blue, linear, where 1 is daylight. The mask is that of this part.
pub fn light_by_hand(d: render.Dusk, sheet: Sheet, part: u64, m: Mask) -> Vec<f32>
```

## `lamps.blood`: The layer that works out the light on flat things

```blood
/// Lamps, their shadows and the dark in flat pictures. `platform.Native` holds it. A picture that is as bright as day everywhere and has
/// no lamps costs nothing: no pass, no texture and no other shader.
/// A host may supply keep_lamps through render.Retained to keep its card state across provide scopes.
pub layer Lamps: render.Passes, render.Prepares needs { render.Passes, render.Prepares, gpu.Driver, render.LayerState }

/// Keeps light2.Lamps state for a host whose provide scope ends between pictures.
pub fn keep_lamps() -> u64 fails { gpu.Error }

/// Releases kept light2.Lamps state after the GPU and its provide scopes have closed.
pub fn drop_lamps(kept: u64)
```

## `pick.blood`: Which lamps shine in a picture, and how softly their shadows end

```blood
/// Places from which rays start, in one picture. `MOST_ROWS` in `cells.slangh` has the same number.
pub const ROWS: u64 = 1024

/// The most lamps of one picture that shine. Those that matter least are left out.
pub const LAMPS: u64 = 1024

/// Places on the disc of a lamp that has a size.
pub const SOFT: u64 = 8

/// How the light of a picture is laid out. A cell is one pixel, or a few on a large screen.
pub struct Sheet {
    /// Pixels along one side of a cell.
    pub cell: u32
    /// Cells of the picture.
    pub width: u32
    pub height: u32
    pub parts: Vec<Region>
}

/// One part of the picture, and where it lies in the mask of what throws shadows. Parts lie below each other there, and each is whole
/// patches of 64 cells.
@derive(Copy, Eq, Show)
pub struct Region {
    /// Its first cell in the picture, and how many it has.
    pub x: u32
    pub y: u32
    pub width: u32
    pub height: u32
    /// Cells around it in which things still throw shadows into it.
    pub rim_x: u32
    pub rim_y: u32
    /// Its first row in the mask, and its cells there, with the rim.
    pub top: u32
    pub across: u32
    pub down: u32
}

/// `parts` are in pixels: left, top, width and height. The mask never gets larger than a texture may be: many parts below each other have
/// smaller rims, and when that is not enough the cells are larger.
pub fn Sheet.of(width: u32, height: u32, parts: [[u32; 4]]) -> Sheet

/// Cells of the whole mask.
pub fn Sheet.mask(s: Sheet) -> (u32, u32)

/// One lamp as the shaders get it. Lengths are cells, and places are in its part of the mask.
@derive(Copy)
pub struct Shining {
    pub at: math.Vec2
    pub range: f32
    pub radius: f32
    /// Linear, where 1 is daylight at one metre.
    pub light: [f32; 3]
    /// The way a spot shines, with `y` down, and the cosines of its cone: outer and inner. A lamp that shines all around has -2.
    pub toward: math.Vec2
    pub outer: f32 = -2.0
    pub inner: f32 = -1.0
    /// How many places its rays start from.
    pub places: u64 = 1
    /// How much it matters in this picture.
    matters: f32 = 0.0
}

/// The lamps of one picture.
pub struct Chosen {
    pub lamps: Vec<Shining> = []
    /// Lamps that reach the picture and are left out.
    pub dark: u64 = 0
}

/// Picks the lamps of a part of the picture. The order of `d.lamps` does not matter. The parts share the room evenly.
pub fn choose(d: render.Dusk, s: Sheet, part: u64) -> Chosen
```

## `shaders.blood`: `shaders`

```blood
/// `bounce_add_fs` of `shaders/bounce_add.slang`.
pub fn bounce_add_fs() -> gpu.Shader

/// `bounce_sources_cs` of `shaders/bounce_sources.slang`.
pub fn bounce_sources_cs() -> gpu.Shader

/// `blocks_cs` of `shaders/cells.slang`.
pub fn blocks_cs() -> gpu.Shader

/// `lamp_vs` of `shaders/lamps.slang`.
pub fn lamp_vs() -> gpu.Shader

/// `lamp_fs` of `shaders/lamps.slang`.
pub fn lamp_fs() -> gpu.Shader

/// `near_cs` of `shaders/near.slang`.
pub fn near_cs() -> gpu.Shader

/// `places_cs` of `shaders/places.slang`.
pub fn places_cs() -> gpu.Shader

/// `transport_extend_cs` of `shaders/transport_extend.slang`.
pub fn transport_extend_cs() -> gpu.Shader

/// `transport_merge_cs` of `shaders/transport_merge.slang`.
pub fn transport_merge_cs() -> gpu.Shader

/// `transport_smooth_cs` of `shaders/transport_smooth.slang`.
pub fn transport_smooth_cs() -> gpu.Shader

/// `transport_sum_cs` of `shaders/transport_sum.slang`.
pub fn transport_sum_cs() -> gpu.Shader

/// `transport_trace_cs` of `shaders/transport_trace.slang`.
pub fn transport_trace_cs() -> gpu.Shader

/// `ways_cs` of `shaders/ways.slang`.
pub fn ways_cs() -> gpu.Shader
```

## `transport.blood`: Light that travels between the diffuse sources of a flat scene

```blood
/// A square of cells for diffuse light transport. Each source sends RGB light per unit distance, and `takes` is extinction per cell.
/// `origin` is the world grid coordinate of its first cell. Keeping this coordinate makes the probes stay in the world when a camera moves.
pub struct BounceField {
    pub side: u32
    pub origin: [i64; 2] = [0, 0]
    pub sends: Vec<f32>
    pub takes: Vec<f32>
}

/// Bounced light as RGB for each cell, by the same cascades as the card. Empty for an invalid side or array length.
/// A tool may use up to 1024 cells on a side. This is slow and belongs to a picture, never a fixed step.
pub fn bounce_by_hand(field: BounceField, smooth: bool = true) -> Vec<f32>
```

## `transport_gpu.blood`: The same light transport on the card

```blood
/// A square of diffuse light transport. It keeps no past frame. The GPU owns its pipelines; `close` frees its buffers.
pub struct Transport {
    pub side: u32
    /// One float4 per cell: RGB source density and extinction. Fill it before `run`.
    pub source: gpu.Buffer
    /// One float4 per cell: mean incoming RGB light and an unused fourth number. `run` overwrites it.
    pub light: gpu.Buffer
    /// The same after the paper's cross filter. It does not blend a wall with the air before it.
    pub filtered: gpu.Buffer
    // private state
}

/// Makes room for a power-of-two square, from 8 to 512 cells on a side. Nothing is allocated for games that do not ask for it.
pub fn Transport.open(mut g: gpu.Gpu, side: u32) -> Transport needs { gpu.Driver } fails { gpu.Error }

/// Releases this transport's memory. Its GPU must still be open.
pub fn Transport.close(move t: Transport, mut g: gpu.Gpu) needs { gpu.Driver }

/// Records all four quadrants of transport. `origin` is the world grid coordinate of the first cell, not a camera-relative counter.
/// A tool outside the renderer first calls `c.compute_floats(0, render.View {}.numbers())`.
pub fn Transport.run(t: Transport, mut c: gpu.Commands, origin: [i32; 2]) needs { gpu.Driver }
```
