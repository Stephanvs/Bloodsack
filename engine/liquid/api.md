# API of `liquid`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Pools, pours and open sea. The comment in [`package.blood`](package.blood) says how to begin. These are the 17 types and 63
functions of the package, in the namespace `liquid`.

| File | What it holds |
|---|---|
| `part` | Liquid as a module of a game |
| `card` | The visual height field on the card |
| `check` | Known-answer GPU checks |
| `look` | Lending the CPU story to a renderer, without putting GPU results into the world |
| `matter` | What a liquid is made of |
| `pool` | Calm volumes and buoyancy that gameplay may ask about |
| `sea` | An open water surface |
| `sea_check` | `sea_check` |
| `shaders` | `shaders` |
| `surface` | A conservative height field |

## `part.blood`: Liquid as a module of a game

```blood
/// CPU volumes, portions in flight, and orders for a future picture. A snapshot retains all of them.
@derive(sack.Dump)
pub struct Water {
    // private state
}

/// Put `pub liquid: liquid.Part = liquid.Part {}` in a world.
@derive(sack.Part)
pub struct Part {
    pub pool: sack.Store<Pool> = sack.Store.new()
    pub pour: sack.Store<Pour> = sack.Store.new()
    pub floating: sack.Store<Float> = sack.Store.new()
    pub water: Water = Water {}
}

/// Calm height at a world point, for rules such as swimming and drowning. It never consults the card.
pub fn Part.height(p: Part, at: math.Vec3) -> Option<f32>

/// The authoritative volume of one pool, after the first step that saw its entity.
pub fn Part.volume(p: Part, entity: sack.Id) -> Option<Volume>

/// Unsupported descriptions and missing components. A repeated mistake is listed once.
pub fn Part.problems(p: Part) -> Vec<str>

/// Forgets earlier diagnostics. Existing mistakes will be reported by the next step again.
pub fn Part.clear_problems(mut p: Part)

/// Takes one fixed step of pools and pours without bodies. Floating things need `step_with`.
pub fn step(mut p: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)

/// Choices for a fixed liquid step with bodies. The sea stays a plain saved value owned by the game.
@derive(Copy)
pub struct Step {
    /// Sample this sea at `cx.time.now` for floating bodies. A supported pool owns each sample in its XZ footprint,
    /// including an empty pool; the sea supplies only the remaining samples. Omit for unchanged pool behaviour.
    pub sea: Option<Sea> = .None
}

/// Exchanges body motion and buoyancy in one call. Call before the physics step. Own physics implements `sack.Bodies`.
/// With `sea: .Some(w.sea)`, the same eight-point Float also rides the sea's fixed-step gravity waves.
pub fn step_with<B: sack.Bodies>(mut p: Part, transform: sack.Store<sack.Transform3>, mut bodies: B, mut cx: sack.Ctx, how: Step = Step {})

/// Pools and pours without a context, for headless tests and applications with their own fixed loop.
pub fn simulate(mut w: Water, pool: sack.Store<Pool>, pour: sack.Store<Pour>, transform: sack.Store<sack.Transform3>, seconds: f32)
```

## `card.blood`: The visual height field on the card

```blood
/// A GPU surface. Use it in rendering code, never to decide a fixed step. There is deliberately no public
/// download of its heights. Tests of the solver live in this package and may inspect its private buffer.
pub struct Card {
    // private state
}

/// Makes a card from the reference surface. GPU resources belong to `g`; `close` frees its buffers early.
pub fn Card.open(mut g: gpu.Gpu, initial: Surface) -> Card needs { gpu.Driver } fails { gpu.Error }

/// Advances the picture by the same four substeps as `Surface.step`. A bad input records a useful error.
pub fn Card.step(b: Card, mut c: gpu.Commands, seconds: f32, matter: Matter = Matter.water()) needs { gpu.Driver }

/// Adds volume over a round footprint, at least two cells in radius. No gameplay volume changes.
pub fn Card.pour(b: Card, mut c: gpu.Commands, x: u32, z: u32, volume: f32, radius: f32 = 0.0) needs { gpu.Driver }

/// Couples face speeds towards a bounded visual wake without changing water volume or gameplay forces.
/// Use the fixed interval in `seconds`, at most 1/30 second. Repeated motion cannot accumulate momentum.
pub fn Card.wake(b: Card, mut c: gpu.Commands, x: u32, z: u32, velocity: math.Vec3, radius: f32, seconds: f32 = 0.016666668) needs { gpu.Driver }

/// Gives back this surface's buffers and compute pipelines once submitted work no longer needs them.
pub fn Card.close(move b: Card, mut g: gpu.Gpu) needs { gpu.Driver }
```

## `check.blood`: Known-answer GPU checks

```blood
/// Numerical errors from the card. These are measurements, never heights or forces for a game.
pub struct Proof {
    pub cells: u64 = 0
    pub height_error: f32 = 0.0
    pub volume_error: f64 = 0.0
    pub rest_exact: bool = true
    pub fall_error: f32 = 0.0
    pub mound_height: f32 = 0.0
    pub mound_slope: f32 = 0.0
    pub mound_volume_error: f64 = 0.0
    pub wake_height: f32 = 0.0
    pub wake_rest: f32 = 0.0
    pub wake_volume_error: f64 = 0.0
}

/// What exceeds the test tolerance. The volume tolerance is two parts in 100,000, heights 0.2 mm,
/// free fall 0.02 mm, and a calm surface must stay bit-for-bit equal. Thirty-second thick pours
/// must retain their volume, stay at or below their mouth and have slopes below 45 degrees.
pub fn Proof.problems(p: Proof) -> Vec<str>

/// Runs a calm column, a dam break, a viscous mound, a wake, known free fall, 30-second mud/lava pours
/// and 60-second body wakes in a long channel, followed by five seconds at rest. It submits and
/// reads back, so use it in a test program, with no game world or fixed-update hook.
pub fn quality(mut g: gpu.Gpu) -> Proof needs { gpu.Driver } fails { gpu.Error }
```

## `look.blood`: Lending the CPU story to a renderer, without putting GPU results into the world

```blood
/// A game lends its liquids once per picture. `liquid.Show` provides this service, so forgetting that
/// layer in `main` is a compile-time error.
pub service Shelf {
    /// Lends pool descriptions and fixed-step orders for one picture.
    fn lend(p: Part, transform: sack.Store<sack.Transform3>);
    /// Lends an open sea for one picture.
    fn sea(s: Sea);
}

/// Lends the pool descriptions and fixed-step orders. Call with `platform.play_with`, under
/// `provide { platform.Native, liquid.Show }`. The renderer simulates once and draws once per view.
pub fn show(p: Part, transform: sack.Store<sack.Transform3>) needs { Shelf }

/// Lends one endless water surface for this picture, under `liquid.Show`. Its time comes from the gathered
/// scene, which interpolates game time and stands still when paused. At a fixed step it agrees with `Sea.height`.
/// With default coastal water, take the seabed about 8 m below the mean surface before ending its mesh; multiply by `clearness`.
pub fn show_sea(s: Sea) needs { Shelf }

/// Keeps liquid.Show's pool uploads and fixed-step orders across separate host frame calls.
pub fn keep_liquid() -> u64 fails { gpu.Error }

/// Releases kept liquid.Show state after its GPU and provide scopes have closed.
pub fn drop_liquid(kept: u64)

/// Adds liquids to the engine frame. Without pools or a sea it keeps the standard plan and adds no GPU resources.
/// Glass and pool surfaces share the engine's sorting by centre distance. Intersecting see-through
/// surfaces have the same ordering limitation as intersecting glass models.
pub layer Show: render.Passes, Shelf needs { render.Passes, gpu.Driver, render.LayerState }
```

## `matter.blood`: What a liquid is made of

```blood
/// Physical properties and a look. Start from `Matter.water`, `honey`, `mud` or `lava`.
@derive(Copy, Eq, sack.Dump)
pub struct Matter {
    /// Kilograms per cubic metre.
    pub density: f32 = 1000.0
    /// Pascal seconds. The surface model uses this to damp the flow.
    pub viscosity: f32 = 0.001
    /// Pascal. A slope must overcome this before it flows, for thick mud.
    pub yield_stress: f32 = 0.0
    /// Linear colour of light scattered inside the liquid.
    pub color: math.Vec3 = math.Vec3.new(0.025, 0.14, 0.18)
    /// Absorption per metre, for red, green and blue light.
    pub absorb: math.Vec3 = math.Vec3.new(0.8, 0.2, 0.12)
    /// Extra body colour from light scattered inside, 0..1. Independent of viscosity; 0 keeps clear liquids clear.
    pub scattering: f32 = 0.0
    pub roughness: f32 = 0.06
    pub ior: f32 = 1.333
    pub opaque: bool = false
    /// Linear light emitted by the surface, before exposure.
    pub glow: math.Vec3 = math.Vec3.ZERO
}

/// Clear water at room temperature.
pub fn Matter.water() -> Matter

/// A slow amber liquid.
pub fn Matter.honey() -> Matter

/// Thick opaque mud that can retain a small mound.
pub fn Matter.mud() -> Matter

/// Hot opaque lava. Its light is visual; temperature and damage belong to the game.
pub fn Matter.lava() -> Matter

/// What to fix in custom matter. Empty for a supported material.
pub fn Matter.problems(m: Matter) -> Vec<str>
```

## `pool.blood`: Calm volumes and buoyancy that gameplay may ask about

```blood
/// A closed upright pool. Its transform is the middle of its floor; its size is the whole box.
/// `depth` is read when it is made. Pours subsequently change its retained volume.
@derive(Copy, Eq, sack.Component)
pub struct Pool {
    pub size: math.Vec3 = math.Vec3.new(4.0, 2.0, 4.0)
    pub depth: f32 = 0.6
    /// Approximate metres per visual cell. The actual field fits the pool's sides.
    pub cell: f32 = 0.1
    pub matter: Matter = Matter.water()
}

/// A stream into one pool. It falls from the entity's transform. A stream outside that pool is lost.
/// One deterministic portion is born in each fixed step. Its flight, arrival and volume are CPU state.
@derive(Copy, sack.Component)
pub struct Pour {
    pub into: sack.Id
    /// Cubic metres per second, at most 1.
    pub rate: f32 = 0.01
    pub velocity: math.Vec3 = math.Vec3.ZERO
    /// Visual radius at its mouth, in metres. Thick materials draw a continuous tube.
    pub radius: f32 = 0.04
}

/// A closed box whose displacement lifts its body. `liquid.step_with` reads that body's mass and motion
/// through `sack.Bodies` and applies the forces before the physics step.
/// Eight vertical sample prisms approximate the box when it is tilted. In a pool it does not change the
/// calm height, and visual ripples fade to within 2 cm there. With a sea it follows the shared gameplay waves.
@derive(Copy, sack.Component)
pub struct Float {
    pub size: math.Vec3 = math.Vec3.ONE
    /// Per second, of the submerged share. Bounded so drag cannot reverse the point's motion.
    pub drag: f32 = 3.0
}

/// A calm pool at a place, without a world. Same inputs give the same buoyancy and surface height.
@derive(Copy, sack.Dump)
pub struct Volume {
    pub pool: Pool
    pub floor: math.Vec3
    // private state
}

/// Makes a volume after checking its dimensions and matter.
pub fn Volume.of(pool: Pool, floor: math.Vec3 = math.Vec3.ZERO) -> Option<Volume>

/// Unsupported or invalid descriptions, before any resource is allocated.
pub fn Pool.problems(p: Pool) -> Vec<str>

/// Cubic metres retained in the pool. Displacement of bodies does not change it.
pub fn Volume.retained(v: Volume) -> f32

/// Height of the calm surface in world metres, even while the GPU picture has ripples.
pub fn Volume.level(v: Volume) -> f32

/// Calm height here, or `None` outside the pool's XZ rectangle or when it is empty.
pub fn Volume.height(v: Volume, at: math.Vec3) -> Option<f32>

/// Adds volume and returns what fit. An invalid amount changes nothing. The caller decides what
/// overflowing liquid means to the game; this model has no pool-to-pool mixing.
pub fn Volume.add(mut v: Volume, cubic_metres: f32) -> f32

/// An impulse at a world point, for `kick_at` of the body's own physics.
@derive(Copy, Eq, sack.Dump)
pub struct Lift { pub impulse: math.Vec3, pub at: math.Vec3 }

/// Archimedes lift and bounded drag for eight samples of a box. Rotation moves the sample centres;
/// each sample keeps half of the box's vertical size. This is an approximation when tilted.
/// Zero gravity gives no lift; gravity must point down the upright pool.
pub fn Volume.lifts(v: Volume, f: Float, body: sack.BodyMotion, at: math.Vec3, rotation: math.Quat, seconds: f32, gravity: f32 = 9.81) -> Vec<Lift>
```

## `sea.blood`: An open water surface

```blood
/// Endless upright water. Wind is metres per second; direction is its horizontal travel direction.
/// The saved seed fixes the phases. Waves do not depend on the camera, frame rate or graphics card.
/// Height and slope describe gravity waves of at least 2.5 m. Smaller drawn ripples change the normal only.
@derive(Copy, Eq, sack.Dump)
pub struct Sea {
    pub level: f32 = 0.0
    pub wind: f32 = 6.0
    pub direction: math.Vec2 = math.Vec2.new(1.0, 0.35)
    pub seed: u32 = 1
    /// Coastal water hides its bed at about 8 m. A factor of 4 gives clear tropical water and needs about 32 m of bed.
    /// This scales the default matter's absorption distance; custom matter can change that rule. Finite, 0.1..100.
    pub clearness: f32 = 1.0
    pub matter: Matter = Matter { absorb: math.Vec3.new(2.4, 1.1, 0.9) }
}

/// Surface height and its X/Z derivatives, in world metres. The upward normal is `(-slope.x, 1, -slope.y)` normalised.
@derive(Copy, Eq)
pub struct SeaSample { pub height: f32, pub slope: math.Vec2 }

/// Surface height at the game's own time. It stops while paused and agrees with the drawn waves at a fixed step.
/// Invalid inputs return the finite mean level, or zero when that level is invalid. `problems` names bad descriptions.
pub fn Sea.height(s: Sea, at: math.Vec3, time: sack.Time) -> f32

/// X and Z derivatives of the same height function, for a boat's tilt or a floating object's waterline.
pub fn Sea.slope(s: Sea, at: math.Vec3, time: sack.Time) -> math.Vec2

/// Archimedes lift and bounded point drag for the same eight Float prisms as pools, on gravity-wave height at game time.
/// Returns impulses for `time.dt`; `step_with` turns them into body forces before physics. No picture or GPU is read.
/// Tilted hulls are an approximation of the closed box. Invalid inputs return no impulses.
pub fn Sea.lifts(s: Sea, f: Float, body: sack.BodyMotion, at: math.Vec3, rotation: math.Quat, time: sack.Time, gravity: f32 = 9.81) -> Vec<Lift>

/// Height and slope together, without repeating the wave evaluation. No frame or wall clock is consulted.
pub fn Sea.sample(s: Sea, at: math.Vec3, time: sack.Time) -> SeaSample

/// Unsupported descriptions, before a drawing resource or a physics force is made.
pub fn Sea.problems(s: Sea) -> Vec<str>
```

## `sea_check.blood`: `sea_check`

```blood
/// Maximum CPU/card differences, for rendering tools. No card answer is used by a world or fixed step.
pub struct SeaProof {
    pub samples: u64 = 0
    pub height_error: f32 = 0.0
    pub slope_error: f32 = 0.0
    pub variance_error: f32 = 0.0
}

/// Heights must agree within 0.2 mm, slopes within 0.002, and unresolved slope energy within 0.00001.
pub fn SeaProof.problems(p: SeaProof) -> Vec<str>

/// Compares the actual wave kernel with CPU heights, slopes and filtered energy, including ten hours and 20 km.
/// Submits and reads back, so call in a rendering tool, outside a game world.
pub fn sea_quality(mut g: gpu.Gpu) -> SeaProof needs { gpu.Driver } fails { gpu.Error }
```

## `shaders.blood`: `shaders`

```blood
/// `liquid_clip_cs` of `shaders/clip.slang`.
pub fn liquid_clip_cs() -> gpu.Shader

/// `liquid_depth_cs` of `shaders/depth.slang`.
pub fn liquid_depth_cs() -> gpu.Shader

/// `liquid_vs` of `shaders/draw.slang`.
pub fn liquid_vs() -> gpu.Shader

/// `liquid_stream_vs` of `shaders/draw.slang`.
pub fn liquid_stream_vs() -> gpu.Shader

/// `liquid_shadow_vs` of `shaders/draw.slang`.
pub fn liquid_shadow_vs() -> gpu.Shader

/// `liquid_stream_shadow_vs` of `shaders/draw.slang`.
pub fn liquid_stream_shadow_vs() -> gpu.Shader

/// `liquid_fs` of `shaders/draw.slang`.
pub fn liquid_fs() -> gpu.Shader

/// `liquid_fall_cs` of `shaders/fall.slang`.
pub fn liquid_fall_cs() -> gpu.Shader

/// `liquid_flow_cs` of `shaders/flow.slang`.
pub fn liquid_flow_cs() -> gpu.Shader

/// `liquid_height_cs` of `shaders/height.slang`.
pub fn liquid_height_cs() -> gpu.Shader

/// `liquid_limit_cs` of `shaders/limit.slang`.
pub fn liquid_limit_cs() -> gpu.Shader

/// `liquid_pour_cs` of `shaders/pour.slang`.
pub fn liquid_pour_cs() -> gpu.Shader

/// `liquid_sea_vs` of `shaders/sea_draw.slang`.
pub fn liquid_sea_vs() -> gpu.Shader

/// `liquid_sea_horizon_vs` of `shaders/sea_draw.slang`.
pub fn liquid_sea_horizon_vs() -> gpu.Shader

/// `liquid_sea_fs` of `shaders/sea_draw.slang`.
pub fn liquid_sea_fs() -> gpu.Shader

/// `liquid_sea_mean_fs` of `shaders/sea_draw.slang`.
pub fn liquid_sea_mean_fs() -> gpu.Shader

/// `liquid_sea_horizon_fs` of `shaders/sea_draw.slang`.
pub fn liquid_sea_horizon_fs() -> gpu.Shader

/// `liquid_sea_probe_cs` of `shaders/sea_probe.slang`.
pub fn liquid_sea_probe_cs() -> gpu.Shader

/// `liquid_wake_cs` of `shaders/wake.slang`.
pub fn liquid_wake_cs() -> gpu.Shader
```

## `surface.blood`: A conservative height field

```blood
/// A surface on the processor, independent of any GPU surface. Heights are metres above a flat floor.
/// It is a shallow-water approximation: one height per cell, closed walls, no overturning or layers.
@derive(sack.Dump)
pub struct Surface {
    pub across: u32
    pub along: u32
    pub cell: f32
    // private state
}

/// Makes a level surface. Refuses unreasonable dimensions before allocating any memory.
pub fn Surface.level(across: u32, along: u32, cell: f32, height: f32) -> Option<Surface>

/// The height of every cell, row by row along X, with rows along Z.
pub fn Surface.heights(s: Surface) -> [f32] from

/// Cubic metres inside the closed field. Uses a wide sum so a test measures the solver, not the sum.
pub fn Surface.volume(s: Surface) -> f64

/// Adds cubic metres over a round footprint, at least two cells in radius. Edges retain the full amount.
/// Returns false without changing heights for a bad input or insufficient room below 100 metres.
pub fn Surface.pour(mut s: Surface, x: u32, z: u32, volume: f32, radius: f32 = 0.0) -> bool

/// Couples face speeds towards a bounded visual wake, without adding water. Repeated body motion
/// does not accumulate unbounded momentum. `seconds` is the fixed interval, at most 1/30 second.
pub fn Surface.wake(mut s: Surface, x: u32, z: u32, velocity: math.Vec3, radius: f32, seconds: f32 = 0.016666668) -> bool

/// Advances by up to 1/30 second. The caller chooses fixed inputs; no clocks or threads are read.
/// Four substeps and an outgoing limiter keep a dry cell from giving away water it does not have.
pub fn Surface.step(mut s: Surface, seconds: f32, matter: Matter = Matter.water()) -> bool

/// A falling portion of a pour, before it meets the surface. Its volume never changes in flight.
@derive(Copy, sack.Dump)
pub struct Drop {
    pub pos: math.Vec3
    pub velocity: math.Vec3 = math.Vec3.ZERO
    pub volume: f32
}

/// Exact constant-acceleration flight over a fixed interval. Returns false for bad units or values.
pub fn Drop.fall(mut d: Drop, seconds: f32) -> bool
```
