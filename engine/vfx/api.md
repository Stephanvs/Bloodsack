# API of `vfx`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Plays and draws the effects of `engine/fx` on the graphics card. The comment in [`package.blood`](package.blood) says how to begin. These are the 22 types and 89
functions of the package, in the namespace `vfx`.

| File | What it holds |
|---|---|
| `vfx` | Effects on the graphics card |
| `check` | Measures the card against the processor |
| `fog` | Smoke in a fog grid: the volume particles of `engine/fx` as scattering, extinction and light for each cell of a grid in front of the camera |
| `preparation` | The same pipeline specifications for loading and drawing effects |
| `seen` | What the cameras saw of the scene in the last picture, for particles that bounce off it: the force `fx.scene` |
| `shaders` | `shaders` |
| `simulate` | Plays the orders of an `fx.Stage` in compute shaders |
| `solid` | Particles that are solid models: `fx.Look.Model { model: 0 }` is the first mesh the game gives |
| `view` | Where a picture is seen from, and the light around the effects in it |

## `vfx.blood`: Effects on the graphics card

```blood
/// How much the card makes room for. The stage's `budget` says how many particles.
@derive(Copy)
pub struct Options {
    /// The most effects that play at once.
    pub effects: u32 = 512
    /// The most particles that drag a trail at once. One born past it lives without its trail.
    pub trails: u32 = 16384
    /// The most quads in a picture. Every sprite is one, and every piece of a trail. 0 is enough for
    /// the whole budget and a trail of ten pieces for one particle in four.
    pub quads: u32 = 0
    /// What effects are drawn into.
    pub format: gpu.Format = gpu.Format.Rgba16Float
}

/// The effects of one stage, on the card.
pub struct Vfx {
    // private state
}

/// Makes room on the card for the stage's budget, and has the stage leave its particles to the card
/// from now on. Set `stage.budget` first. What plays already moves over.
pub fn Vfx.open(mut g: gpu.Gpu, mut stage: fx.Stage, how: Options = Options {}) -> Vfx needs { gpu.Driver } fails { Trouble }

/// `open` for a stage that its game has moved to the card already, with `Stage.move_to_card`.
pub fn Vfx.open_for<S: fx.Playable>(mut g: gpu.Gpu, stage: S, how: Options = Options {}) -> Vfx needs { gpu.Driver } fails { Trouble }

/// Releases everything it has on the card.
pub fn Vfx.close(mut g: gpu.Gpu, move v: Vfx) needs { gpu.Driver }

/// Plays the steps that the stage has taken since the last call. Call it once a frame, before
/// drawing. Particles that bounce off the scene go by the last call of `see`.
pub fn Vfx.play(mut v: Vfx, mut g: gpu.Gpu, mut c: gpu.Commands, mut stage: fx.Stage) needs { gpu.Driver } fails { Trouble }

/// `play` for orders that `fx.Stage.hand_over` set aside, so the stage itself stays as it is. Like `look`, it takes the
/// stage or the `fx.Sheet` that the stage has written.
pub fn Vfx.play_orders<S: fx.Playable>(mut v: Vfx, mut g: gpu.Gpu, mut c: gpu.Commands, stage: S, move orders: fx.Orders) needs { gpu.Driver } fails { Trouble }

/// Keeps what a camera sees, for particles that bounce off the scene: the force `fx.scene`. Call it in every picture when the solid things
/// are drawn, and the next `play` goes by it. `depth` is theirs, larger for what is closer or the other way round, as `view` has it. With
/// several cameras call it for each of them: `cards.see(mut gpu, mut c, view, depth, n: 1, of: 2)`. At most eight
/// count.
///
/// One of them may look from straight above, with a `view` that is `flat`. It shows the roof over a camera that looks straight ahead. Its
/// depth is then ordinary, 1 where there is nothing.
///
/// Without an effect that has this force it is not needed.
pub fn Vfx.see(mut v: Vfx, mut g: gpu.Gpu, mut c: gpu.Commands, view: View, depth: gpu.Texture, place: Place = Place {}) needs { gpu.Driver } fails { Trouble }

/// Gives the card the game's own pictures. `fx.Sprite.Image(0)` is the first of them. Colours are
/// sRGB, and cover is not multiplied in.
pub fn Vfx.pictures(mut v: Vfx, mut g: gpu.Gpu, pictures: [image.Image]) needs { gpu.Driver } fails { Trouble }

/// Gives the card the game's meshes for solid particles. `fx.Look.Model { model: 0 }` is the first of
/// them. `format` and `depth` are those of the picture and the depth they are drawn into.
pub fn Vfx.meshes(mut v: Vfx, mut g: gpu.Gpu, meshes: [Mesh], depth: gpu.Format = gpu.Format.Depth32) needs { gpu.Driver } fails { Trouble }

/// Draws the solid particles of the last `look` into the scene, with depth where larger is closer.
/// Call it with the scene's other solid things, before `draw`.
pub fn Vfx.draw_solids(mut v: Vfx, mut g: gpu.Gpu, mut c: gpu.Commands, onto: gpu.Texture, depth: gpu.Texture) needs { gpu.Driver }

/// Makes the quads of one view, and the lists of the lights in it. Call it after `play`, and before
/// what the scene is lit by, if particles light it. It may be called for several views, each
/// followed by its `draw`.
pub fn Vfx.look<S: fx.Playable>(mut v: Vfx, mut g: gpu.Gpu, mut c: gpu.Commands, stage: S, view: View, around: Around, style: Style = Style {}) needs { gpu.Driver } fails { Trouble }

/// What `draw` reads besides the quads.
@derive(Copy)
pub struct Behind {
    /// The depth of the scene. Particles fade where they meet it, and hide behind it. Without it they
    /// are in front of everything.
    pub depth: Option<gpu.Texture> = .None
    /// Haze and fog before the camera, as `render.World.veil` has them: a volume that `veil.slangh` reads. Without it the air is
    /// clear.
    pub air: Option<gpu.Texture> = .None
}

/// Draws the effects over a picture of the scene, in linear light.
pub fn Vfx.draw(mut v: Vfx, mut g: gpu.Gpu, mut c: gpu.Commands, onto: gpu.Texture, behind: Behind = Behind {}) needs { gpu.Driver } fails { Trouble }

/// Writes the smoke of the last `look` into a fog grid: the effects whose look is `.Volume`. Whoever
/// lights and draws the fog reads the result. With a `Style.smoke` that has cards behind the grid, give the grid the same `ends`. The cards
/// get their light here.
pub fn Vfx.smoke(mut v: Vfx, mut g: gpu.Gpu, mut c: gpu.Commands, grid: FogGrid) -> Smoke needs { gpu.Driver } fails { Trouble }

/// The lights of the last `look`, those of particles included, for whoever lights the scene. The
/// layout is in `shaders/show.slang`.
pub fn Vfx.lamps(v: Vfx) -> gpu.Buffer

/// The numbers of the last `look`, as the uniform `Show` of `shaders/show.slang`.
pub fn Vfx.show(v: Vfx) -> [f32]

/// One particle as the card has it, for tests and tools.
@derive(Copy)
pub struct Held {
    pub slot: u32
    pub id: u32
    pub pos: math.Vec3
    pub vel: math.Vec3
    pub age: f32
    pub life: f32
    /// Its trail, or `fx.NONE`.
    pub trail: u32
}

/// Reads the particles back. It waits for the card, so it is for tests and tools.
pub fn Vfx.read(v: Vfx, g: gpu.Gpu) -> Vec<Held> needs { gpu.Driver } fails { gpu.Error }

/// Totals that the card keeps.
@derive(Copy, Eq, Show)
pub struct Counts { pub alive: u32, pub refused: u32, pub pressed: u32, pub free_trails: u32 }

/// Reads the totals back. It waits for the card.
pub fn Vfx.counts(v: Vfx, g: gpu.Gpu) -> Counts needs { gpu.Driver } fails { gpu.Error }

/// The places of a trail, for tests and tools.
pub fn Vfx.read_trail(v: Vfx, g: gpu.Gpu, trail: u32, points: u32) -> Vec<math.Vec3> needs { gpu.Driver } fails { gpu.Error }
```

## `check.blood`: Measures the card against the processor

```blood
/// How far the particles on the card are from those of a stage that the processor played with the
/// same calls.
pub struct Gap {
    /// Particles compared.
    pub n: u64 = 0
    /// Particles that only one of them has, or that differ in number, age or life.
    pub wrong: u64 = 0
    /// Particles of which any bit of the place or the speed differs.
    pub inexact: u64 = 0
    /// The largest distance between the two places of a particle.
    pub far: f32 = 0.0
    /// The first difference, in words. Empty when there is none.
    pub first: str = ""
}

/// Compares every particle, in order.
pub fn gap(cpu: fx.Stage, held: Vec<Held>) -> Gap

/// How well the card sorted the quads of the last `look`.
@derive(Copy, Show)
pub struct SortErrors {
    pub quads: u64
    /// Neighbours in the list of which the closer one is drawn first.
    pub swapped: u64
    /// The largest such mistake, as a part of the distance.
    pub worst: f32
}

/// Quads in the last picture, and how many it wanted.
pub fn Vfx.quads(v: Vfx, device: gpu.Gpu) -> (u32, u32) needs { gpu.Driver } fails { gpu.Error }

/// Checks the order of the last `look` against the exact distances.
pub fn Vfx.sort_errors(v: Vfx, device: gpu.Gpu, view: View) -> SortErrors needs { gpu.Driver } fails { gpu.Error }

/// Sorts the quads of the last `look` on the processor, by their exact distance, for a picture to
/// compare others with.
pub fn Vfx.sort_exactly(mut v: Vfx, mut device: gpu.Gpu, view: View) needs { gpu.Driver } fails { gpu.Error }

/// How bright smoke is in light that comes from everywhere alike, over all the shapes of a puff, weighed
/// by how much each pixel shows. 1 is as bright as its colour says.
pub fn Vfx.smoke_brightness(v: Vfx, g: gpu.Gpu) -> f32 needs { gpu.Driver } fails { gpu.Error }

/// Numbers of the quads that the last `look` made, 32 bits each. A quad starts with its place.
pub fn Vfx.quad_words(v: Vfx, g: gpu.Gpu, first: u32, count: u32) -> Vec<u32> needs { gpu.Driver } fails { gpu.Error }

/// The lights in the list of the last `look`, as place, range and the sum of their colours.
pub fn Vfx.lights(v: Vfx, g: gpu.Gpu) -> Vec<(math.Vec3, f32, f32)> needs { gpu.Driver } fails { gpu.Error }

/// One density source and the sunlight it receives, before cards combine their light. For an independent volume reference.
@derive(Copy)
pub struct SmokeSource { pub pos: math.Vec3, pub radius: f32, pub density: f32, pub color: sack.Color, pub sunlight: f32 }

/// Reads the smoke sources and their sunlight after `look` and `smoke` have been submitted. It waits for the GPU and is for tests and tools.
pub fn Vfx.smoke_sources(v: Vfx, g: gpu.Gpu) -> Vec<SmokeSource> needs { gpu.Driver } fails { gpu.Error }
```

## `fog.blood`: Smoke in a fog grid: the volume particles of `engine/fx` as scattering, extinction and light for each cell of a grid in front of the camera

```blood
/// Where the slices of a fog grid lie. The part `s` of its depth, from 0 to 1, is at the distance
/// `scale * (exp(steep * s) - start)`.
@derive(Copy)
pub struct Slices {
    pub scale: f32
    pub steep: f32
    pub start: f32
    /// Distances run along the ray through a pixel, and not straight ahead.
    pub by_ray: bool
}

/// Slices that grow by the same factor from `near` to `far`, as in the architecture document.
pub fn Slices.growing(near: f32, far: f32) -> Slices

/// Slices that start at the eye and reach `far` metres along every ray. `steep` 3.5 is what the
/// package `air` uses.
pub fn Slices.from_eye(far: f32, steep: f32 = 3.5) -> Slices

/// A fog grid to write smoke into.
@derive(Copy)
pub struct FogGrid {
    /// A stable number for this camera. Each of the last eight views keeps its own textures.
    pub view: u64 = 0
    pub across: u32
    pub down: u32
    pub deep: u32 = 64
    pub slices: Slices
    /// What is in the grid already. Smoke is added to it. Red, green and blue scatter, and the fourth
    /// is extinction, each for a metre. `.None` is clear air.
    pub media: Option<gpu.Texture> = .None
    /// The light the grid gives off already.
    pub glow: Option<gpu.Texture> = .None
    /// Lumps finer than the particles, so many to a metre. 0 leaves them out.
    pub detail: f32 = 2.6
    /// Weighs sunlight by density before interpolation, for `air.Passes.prepare_smoke`.
    pub weighted_shade: bool = false
    /// Between these distances in metres the smoke fades out of the grid. See `Style.smoke`.
    pub ends: math.Vec2 = math.Vec2 { x: 1.0e9, y: 2.0e9 }
}

/// A grid with the smoke in it. Both are 3D textures of `Rgba16Float`.
@derive(Copy)
pub struct Smoke {
    /// Scattering in red, green and blue, and extinction in the fourth, for a metre.
    pub media: gpu.Texture
    /// Light that the smoke gives off for a metre, and in the fourth how much of the sun gets through
    /// the smoke to the cell. With `FogGrid.weighted_shade` it holds this times extinction; divide by `media.a` after sampling.
    pub glow: gpu.Texture
}

/// Counts of smoke-list entries that found no room, read a few frames late without waiting for the GPU.
/// Call before recording this frame, so the copy reads submitted work. A scene without smoke starts no copy.
pub fn Vfx.smoke_problems(mut v: Vfx, g: gpu.Gpu) -> Vec<str> needs { gpu.Driver } fails { gpu.Error }
```

## `preparation.blood`: The same pipeline specifications for loading and drawing effects

```blood
/// Programs the learned bank can need, including effects that have not played. This makes no card resources or steps.
/// Hosts put these codes into their loading inventory. A bank kept on the processor needs none.
/// Pass the device's packed-float-target support so weighted blending prepares the same core fallback as drawing.
pub fn programs<S: fx.Playable>(stage: S, format: gpu.Format = .Rgba16Float, models: bool = false, depth: gpu.Format = .Depth32, packed_float_targets: bool = true) -> Vec<gpu.PipelineCode>
```

## `seen.blood`: What the cameras saw of the scene in the last picture, for particles that bounce off it: the force `fx.scene`

```blood
/// One camera among several that look at the same effects.
@derive(Copy)
pub struct Place {
    /// Which one it is, from 0. Keep it from picture to picture.
    pub n: u32 = 0
    /// How many there are.
    pub of: u32 = 1
}
```

## `shaders.blood`: `shaders`

```blood
/// `begin_cs` of `shaders/clerk.slang`.
pub fn begin_cs() -> gpu.Shader

/// `want_cs` of `shaders/clerk.slang`.
pub fn want_cs() -> gpu.Shader

/// `share_cs` of `shaders/clerk.slang`.
pub fn share_cs() -> gpu.Shader

/// `thin_cs` of `shaders/clerk.slang`.
pub fn thin_cs() -> gpu.Shader

/// `press_cs` of `shaders/clerk.slang`.
pub fn press_cs() -> gpu.Shader

/// `trim_cs` of `shaders/clerk.slang`.
pub fn trim_cs() -> gpu.Shader

/// `tally_cs` of `shaders/clerk.slang`.
pub fn tally_cs() -> gpu.Shader

/// `items_cs` of `shaders/clerk.slang`.
pub fn items_cs() -> gpu.Shader

/// `allot_cs` of `shaders/clerk.slang`.
pub fn allot_cs() -> gpu.Shader

/// `place_cs` of `shaders/clerk.slang`.
pub fn place_cs() -> gpu.Shader

/// `move_cs` of `shaders/crowd.slang`.
pub fn move_cs() -> gpu.Shader

/// `mark_cs` of `shaders/crowd.slang`.
pub fn mark_cs() -> gpu.Shader

/// `drop_cs` of `shaders/crowd.slang`.
pub fn drop_cs() -> gpu.Shader

/// `count_cs` of `shaders/crowd.slang`.
pub fn count_cs() -> gpu.Shader

/// `bear_cs` of `shaders/crowd.slang`.
pub fn bear_cs() -> gpu.Shader

/// `keep_cs` of `shaders/crowd.slang`.
pub fn keep_cs() -> gpu.Shader

/// `join_cs` of `shaders/crowd.slang`.
pub fn join_cs() -> gpu.Shader

/// `arrive_cs` of `shaders/crowd.slang`.
pub fn arrive_cs() -> gpu.Shader

/// `size_up_cs` of `shaders/dress.slang`.
pub fn size_up_cs() -> gpu.Shader

/// `dress_cs` of `shaders/dress.slang`.
pub fn dress_cs() -> gpu.Shader

/// `editor_reset_cs` of `shaders/edit.slang`.
pub fn editor_reset_cs() -> gpu.Shader

/// `open_frame_cs` of `shaders/frame.slang`.
pub fn open_frame_cs() -> gpu.Shader

/// `close_frame_cs` of `shaders/frame.slang`.
pub fn close_frame_cs() -> gpu.Shader

/// `keep_depth_fs` of `shaders/keep.slang`.
pub fn keep_depth_fs() -> gpu.Shader

/// `clear_lamps_cs` of `shaders/lamps.slang`.
pub fn clear_lamps_cs() -> gpu.Shader

/// `merge_lamps_cs` of `shaders/lamps.slang`.
pub fn merge_lamps_cs() -> gpu.Shader

/// `list_lamps_cs` of `shaders/lamps.slang`.
pub fn list_lamps_cs() -> gpu.Shader

/// `grid_lamps_cs` of `shaders/lamps.slang`.
pub fn grid_lamps_cs() -> gpu.Shader

/// `over_vs` of `shaders/over.slang`.
pub fn over_vs() -> gpu.Shader

/// `over_fs` of `shaders/over.slang`.
pub fn over_fs() -> gpu.Shader

/// `clear_puffs_cs` of `shaders/puffs.slang`.
pub fn clear_puffs_cs() -> gpu.Shader

/// `collect_puffs_cs` of `shaders/puffs.slang`.
pub fn collect_puffs_cs() -> gpu.Shader

/// `size_box_cs` of `shaders/puffs.slang`.
pub fn size_box_cs() -> gpu.Shader

/// `count_box_cs` of `shaders/puffs.slang`.
pub fn count_box_cs() -> gpu.Shader

/// `list_puffs_cs` of `shaders/puffs.slang`.
pub fn list_puffs_cs() -> gpu.Shader

/// `box_density_cs` of `shaders/puffs.slang`.
pub fn box_density_cs() -> gpu.Shader

/// `box_shade_cs` of `shaders/puffs.slang`.
pub fn box_shade_cs() -> gpu.Shader

/// `box_light_cs` of `shaders/puffs.slang`.
pub fn box_light_cs() -> gpu.Shader

/// `fill_fog_cs` of `shaders/puffs.slang`.
pub fn fill_fog_cs() -> gpu.Shader

/// `quad_vs` of `shaders/quads.slang`.
pub fn quad_vs() -> gpu.Shader

/// `quad_fs` of `shaders/quads.slang`.
pub fn quad_fs() -> gpu.Shader

/// `quad_weighted_fs` of `shaders/quads.slang`.
pub fn quad_weighted_fs() -> gpu.Shader

/// `sum_blocks_cs` of `shaders/scan.slang`.
pub fn sum_blocks_cs() -> gpu.Shader

/// `sum_over_blocks_cs` of `shaders/scan.slang`.
pub fn sum_over_blocks_cs() -> gpu.Shader

/// `sum_inside_cs` of `shaders/scan.slang`.
pub fn sum_inside_cs() -> gpu.Shader

/// `solid_vs` of `shaders/solid.slang`.
pub fn solid_vs() -> gpu.Shader

/// `solid_fs` of `shaders/solid.slang`.
pub fn solid_fs() -> gpu.Shader

/// `solids_cs` of `shaders/solids.slang`.
pub fn solids_cs() -> gpu.Shader

/// `count_digits_cs` of `shaders/sort.slang`.
pub fn count_digits_cs() -> gpu.Shader

/// `scatter_cs` of `shaders/sort.slang`.
pub fn scatter_cs() -> gpu.Shader

/// `smoke_source_cs` of `shaders/source.slang`.
pub fn smoke_source_cs() -> gpu.Shader

/// `sprite_vs` of `shaders/sprites.slang`.
pub fn sprite_vs() -> gpu.Shader

/// `sprite_fs` of `shaders/sprites.slang`.
pub fn sprite_fs() -> gpu.Shader

/// `puff_light_fs` of `shaders/sprites.slang`.
pub fn puff_light_fs() -> gpu.Shader
```

## `simulate.blood`: Plays the orders of an `fx.Stage` in compute shaders

```blood
/// Why effects could not play on the card.
@derive(Eq, Show)
pub enum Trouble {
    /// The graphics interface refused something.
    Gpu { what: str, why: str }
    /// Something is larger than what `Options` made room for.
    TooSmall { what: str, fix: str }
    /// An effect that the shaders cannot play. The processor still can.
    Unfit { effect: str, why: str }
    /// Calls in an order that cannot work.
    Misused { what: str, fix: str }
}

/// The whole message.
pub fn Trouble.text(e: Trouble) -> str
```

## `solid.blood`: Particles that are solid models: `fx.Look.Model { model: 0 }` is the first mesh the game gives

```blood
/// A mesh for solid particles, about a unit wide. Each vertex is a place and a normal, six `f32`s.
@derive(Copy)
pub struct Mesh {
    pub vertices: gpu.Buffer
    /// `u32` indices.
    pub indices: gpu.Buffer
    pub count: u32
}
```

## `view.blood`: Where a picture is seen from, and the light around the effects in it

```blood
/// A camera and the size of its picture.
@derive(Copy)
pub struct View {
    /// World to clip. Depth runs from 0 to 1, in either direction.
    pub to_clip: math.Mat4
    pub eye: math.Vec3
    /// To the right on the screen, up on it and into it, each of length 1.
    pub right: math.Vec3
    pub up: math.Vec3
    pub ahead: math.Vec3
    pub width: u32
    pub height: u32
    /// The size of a pixel in the world at distance 1, or anywhere in a flat view.
    pub pixel: f32
    /// Looks at a plane without perspective, as a 2D game does.
    pub flat: bool = false
}

/// A camera at `eye` that looks at `target`. `fov` is the vertical field of view in radians. Its
/// depth is 1 at the near plane and falls to 0 far away, as the engine's main camera has it.
pub fn View.looking(eye: math.Vec3, target: math.Vec3, fov: f32, width: u32, height: u32, near: f32 = 0.05) -> View

/// The view of the engine's 3D camera: `vfx.View.of(cx.scene.eye, 1920, 1080)`.
pub fn View.of(eye: sack.Eye3, width: u32, height: u32) -> View

/// The view of the engine's 2D camera, in a picture of its size.
pub fn View.of_2d(camera: sack.Camera2) -> View

/// The plane `z = 0` of a 2D game: `center` in the middle, and `tall` units from top to bottom.
pub fn View.plane(center: math.Vec2, tall: f32, width: u32, height: u32) -> View

/// A shadow map of the sun: ordinary depth, smaller is closer to the sun.
@derive(Copy)
pub struct Shadow {
    pub map: gpu.Texture
    /// World to the map's clip space.
    pub to_clip: math.Mat4
    pub bias: f32 = 0.002
    /// How far around a place it looks, in texels.
    pub soft: f32 = 2.0
}

/// A light of the scene.
@derive(Copy)
pub struct Lamp {
    pub pos: math.Vec3
    pub color: sack.Color
    /// How far it reaches.
    pub range: f32
    /// Multiplies the colour.
    pub power: f32 = 1.0
}

/// The shade of clouds on smoke. The map is on the ground around `middle`, with half-width `reach`.
@derive(Copy)
pub struct SmokeLight {
    pub clouds: gpu.Texture
    pub middle: math.Vec2
    pub reach: f32
    /// Sunlight outside the map, or 0 without clouds.
    pub outside: f32
    /// Mean sky light, times exposure, as the fog grid uses it.
    pub ambient: sack.Color
}

/// What lights the particles that cover: smoke, dust and snow. What adds light needs none.
pub struct Around {
    /// Light shared with a fog grid. It affects volume smoke cards; other particles keep their usual light.
    pub smoke: Option<SmokeLight> = .None
    /// Toward the sun, of length 1.
    pub sun: math.Vec3 = math.Vec3.Y
    /// Black is no sun.
    pub sun_color: sack.Color = sack.Color.BLACK
    pub shadow: Option<Shadow> = .None
    /// Light from above and from below.
    pub sky: sack.Color = sack.Color.WHITE
    pub ground: sack.Color = sack.Color.WHITE
    /// The lights of the scene. The ones that particles cast join them on the card. At most 768.
    pub lamps: Vec<Lamp> = []
}

/// How particles that overlap are put together.
@derive(Copy, Eq, Show)
pub enum Order {
    /// Every quad from back to front, across all effects. Exact.
    Sorted
    /// In any order, with an average weighted toward the viewer. Cheaper, and wrong where thick layers
    /// of different colours overlap.
    Weighted
}

/// Where the light on smoke is worked out.
@derive(Copy, Eq, Show)
pub enum LitBy {
    /// Once for each particle.
    Particle
    /// In every pixel, so the shadow of a wall cuts through a cloud.
    Pixel
}

/// How a picture is made.
@derive(Copy)
pub struct Style {
    pub order: Order = Order.Sorted
    pub lit_by: LitBy = LitBy.Particle
    /// Closer to the eye than this, particles fade away.
    pub near: f32 = 0.2
    /// Seconds between the moment shown and the last step, for a stage that you step yourself. With 0 the stage says it: that
    /// of a `fx.Part` shows its particles on their way between two steps, as the picture shows all other things.
    pub lag: f32 = 0.0
    /// Smoke with real thickness, the look `.Volume`, as cards from here on, in metres, and wholly as cards from there on. In between a
    /// `FogGrid` with the same `ends` shows the rest. Equal numbers are no cards at all, and `ALL_CARDS` is nothing else.
    pub smoke: math.Vec2 = math.Vec2.ZERO
    /// Only effects in these layers. A 2D game draws the ones behind a sprite, then the sprite, then
    /// the rest.
    pub lowest: i32 = -32768
    pub highest: i32 = 32767
}

/// For `Style.smoke`, where nobody has a grid of fog.
pub const ALL_CARDS: math.Vec2 = math.Vec2 { x: -1.0, y: 0.0 }

/// What this view sees, for `fx.Stage.watch`: effects far from it give way first when the budget is
/// full, and endless ones out of it sleep.
pub fn View.sight(v: View) -> fx.Sight
```
