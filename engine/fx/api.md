# API of `fx`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Particle effects: described as plain data, baked to a flat binary form, and simulated from it. The comment in [`package.blood`](package.blood) says how to begin. These are the 60 types and 162
functions of the package, in the namespace `fx`.

| File | What it holds |
|---|---|
| `part` | Effects in a game's world |
| `bake` | Turns the description of an effect into its flat form |
| `bed` | The particles of one emitter, with one list for each property, and how they move |
| `chance` | Chance without state |
| `curl` | A smooth, turbulent velocity field that neither gathers nor thins out what drifts in it |
| `curve` | Numbers and colours that change over a particle's life, which runs from 0 to 1 |
| `editing` | The numbers an inspector can change |
| `effect` | The description of an effect |
| `flat` | The flat form of an effect: one list of 32-bit words that a compute shader can bind as a storage buffer |
| `fog` | A grid of density that smoke and mist are written into, for a renderer that marches through it |
| `force` | What acts on a particle while it lives |
| `library` | Finished effects |
| `orders` | What a stage hands to a graphics card that plays its particles |
| `picture` | What a playing effect looks like at one moment, ready for instance buffers |
| `run` | One playing effect |
| `sheet` | The little of a stage that a graphics card needs for a picture |
| `sight` | What a camera sees of the effects: far ones count for less, and ones out of view sleep |
| `sprite` | The built-in pictures, computed instead of loaded |
| `stage` | All effects of a game together: the ones it knows, the ones that play, and one budget for them |

## `part.blood`: Effects in a game's world

```blood
/// An effect on an entity. It follows the entity's transform. When the entity dies or loses this
/// component, births end and the particles that are alive live on.
@derive(Copy, sack.Component)
pub struct Playing {
    pub effect: Kind
    /// What gameplay changes while it plays.
    pub params: Params = Params {}
    /// Where it plays, from the entity's place, turned with the entity.
    pub offset: math.Vec3 = math.Vec3.ZERO
    /// Set it to false to end its births. Set back to true, it starts anew.
    pub on: bool = true
}

/// `fx.Playing.of(torch)`.
pub fn Playing.of(effect: Kind) -> Playing

/// Everything this module stores. A game puts one in its world.
@derive(sack.Part)
pub struct Part {
    pub playing: sack.Store<Playing> = sack.Store.new()
    pub stage: Stage = Stage {}
}

/// Effects whose particles belong to the picture. Call `step2` or `step3` explicitly and lend the stage to Scenery.
/// The world prepares the loan after its updates; no `move_to_card` or `hand_over` call is needed.
pub fn Part.for_picture() -> Part

/// What the stage refused so far: see `Stage.problems`.
pub fn Part.problems(p: Part) -> Vec<str>

/// Forgets what was refused so far.
pub fn Part.clear_problems(mut p: Part)

/// This module's systems. `step2` and `step3` run them in order.
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}

/// Starts, moves and stops the effects of entities in 2D.
pub fn follow2(mut cx: sack.Ctx, mut stage: Stage, playing: sack.Store<Playing>, transform: sack.Store<sack.Transform2>)

/// Starts, moves and stops the effects of entities in 3D.
pub fn follow3(mut cx: sack.Ctx, mut stage: Stage, playing: sack.Store<Playing>, transform: sack.Store<sack.Transform3>)

/// Moves all particles by one step.
pub fn simulate(mut cx: sack.Ctx, mut stage: Stage)

/// Runs this module's systems for a 2D game. Call it from `fixed_update`, after what moves things.
pub fn step2(mut part: Part, transform: sack.Store<sack.Transform2>, mut cx: sack.Ctx)

/// Runs this module's systems for a 3D game. Call it from `fixed_update`, after what moves things.
pub fn step3(mut part: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)

/// Shows the effects of a 2D game in the engine's picture, a disc for each particle. This is for
/// tests and for a renderer that has no particles. `Stage.picture` has everything.
pub fn draw_discs(mut cx: sack.Ctx, stage: Stage)

/// Puts the lights that particles cast in the engine's picture.
pub fn draw_glows(mut cx: sack.Ctx, stage: Stage)
```

## `bake.blood`: Turns the description of an effect into its flat form

```blood
/// The flat form of `e`. Curves become tables, times become steps, and constant forces become
/// numbers that are ready to use.
pub fn bake(e: Effect) -> Flat
```

## `bed.blood`: The particles of one emitter, with one list for each property, and how they move

```blood
/// The particles of one emitter, oldest first. The lists are at least `len` long, and their length
/// is a multiple of 8, so eight particles go through at a time.
@derive(sack.Saved)
pub struct Bed {
    // private state
}
```

## `chance.blood`: Chance without state

```blood
/// What a random number is for. Each property of a particle has its own numbers.
pub const FOR_PLACE: u32 = 1
pub const FOR_AIM: u32 = 2
pub const FOR_START: u32 = 3
pub const FOR_TURN: u32 = 4
pub const FOR_TINT: u32 = 5
pub const FOR_THINNING: u32 = 6
pub const FOR_CHILD: u32 = 7
pub const FOR_COUNT: u32 = 8

/// Three random words from three words. This is `pcg3d` from Jarzynski and Olano, "Hash functions
/// for GPU rendering", Journal of Computer Graphics Techniques 9(3), 2020.
pub fn scramble(seed: u32, id: u32, property: u32) -> (u32, u32, u32)

/// The top 24 bits of a word as a number in `[0, 1)`. Exact.
pub fn unit(word: u32) -> f32

/// Three independent numbers in `[0, 1)`.
pub fn roll(seed: u32, id: u32, property: u32) -> (f32, f32, f32)

/// The cosine and the sine of `turns` whole turns, from additions and multiplications only, so a
/// shader computes the same. The error is below 0.000001.
pub fn turn(turns: f32) -> (f32, f32)
```

## `curl.blood`: A smooth, turbulent velocity field that neither gathers nor thins out what drifts in it

```blood
/// A moment of a field that changes over time. The field blends between two sets of random vectors.
/// The weights keep the speed even: their squares add up to 1.
@derive(Copy)
pub struct Moment {
    pub from: u32
    pub to: u32
    pub from_weight: f32
    pub to_weight: f32
}

/// The field `at` lattice moments after the start.
pub fn Moment.new(seed: u32, at: f32) -> Moment

/// Eight 3D vectors.
@derive(Copy)
pub struct Vec3x8 {
    pub x: simd<f32, 8>
    pub y: simd<f32, 8>
    pub z: simd<f32, 8>
}

/// One octave at `p`, in lattice units.
pub fn curl3(p: Vec3x8, m: Moment) -> Vec3x8

/// One octave of a field in the plane, from the potential `fade(p - c) * dot(g, p - c)` with a random
/// `g` at every corner. Its `z` is 0.
pub fn curl2(p: Vec3x8, m: Moment) -> Vec3x8

/// The velocity of the field at one point and moment, for tools and tests. `speed` 1.
pub fn curl_at(p: math.Vec3, m: Moment, plane: bool) -> math.Vec3
```

## `curve.blood`: Numbers and colours that change over a particle's life, which runs from 0 to 1

```blood
/// A number over a life. Without keys it is 1 throughout.
@derive(Eq)
pub struct Curve {
    /// Pairs of a time in `[0, 1]` and a value, in order of time.
    pub keys: Vec<(f32, f32)> = []
    /// Eases in and out of every key instead of going straight.
    pub eased: bool = false
}

/// Straight lines through `keys`: `fx.curve([(0.0, 0.0), (0.2, 1.0), (1.0, 0.0)])`.
pub fn curve(move keys: Vec<(f32, f32)>) -> Curve

/// `curve`, easing in and out of every key.
pub fn eased(move keys: Vec<(f32, f32)>) -> Curve

/// From 1 to 0.
pub fn shrink() -> Curve

/// From `from` to 1, fast at first, as a cloud spreads.
pub fn grow(from: f32) -> Curve

/// The value at `t`.
pub fn Curve.at(c: Curve, t: f32) -> f32

/// A colour over a life. Without stops it is white throughout.
@derive(Eq)
pub struct Gradient {
    /// Pairs of a time in `[0, 1]` and a colour, in order of time.
    pub stops: Vec<(f32, sack.Color)> = []
}

/// Colours at given times: `fx.gradient([(0.0, fx.hex(0xffffff)), (0.8, fx.hex(0x2040ff))])`.
pub fn gradient(move stops: Vec<(f32, sack.Color)>) -> Gradient

/// Colours spaced evenly over the life.
pub fn fade(colors: Vec<sack.Color>) -> Gradient

/// The colour at `t`.
pub fn Gradient.at(g: Gradient, t: f32) -> sack.Color

/// The colour `f` of the way from `a` to `b`.
pub fn blend(a: sack.Color, b: sack.Color, f: f32) -> sack.Color

@derive(Copy)
pub struct HexOptions {
    /// How much it covers, 0 to 1.
    pub a: f32 = 1.0
}

/// A colour as it is written in a design tool: `fx.hex(0xff8a20)`, `fx.hex(0xff8a20, a: 0.5)`. The
/// digits are sRGB. The result holds linear light, which is what adds up.
pub fn hex(rgb: u32, how: HexOptions = HexOptions {}) -> sack.Color
```

## `editing.blood`: The numbers an inspector can change

```blood
/// A numeric field of an emitter, including the value to which Revert returns.
@derive(std.Json)
pub struct EffectField {
    pub path: str
    pub name: str
    pub value: f32
    pub original: f32
    pub least: f32 = 0.0
    pub most: f32 = 1.0
    pub step: f32 = 0.01
}

/// One colour stop and the numeric fields beside its swatch.
@derive(std.Json)
pub struct EffectStop { pub color: Vec<f32>, pub fields: Vec<EffectField> }

/// One emitter as editable numbers and the Blood lines that differ from its original description.
@derive(std.Json)
pub struct EffectEmitter { pub number: u32, pub fields: Vec<EffectField>, pub stops: Vec<EffectStop>, pub lines: str }

/// One learned effect in the inspector.
@derive(std.Json)
pub struct EffectEntry { pub number: u32, pub name: str, pub emitters: Vec<EffectEmitter>, pub playing: bool }

/// The effects of one stage, as an inspector resource reply.
@derive(std.Json)
pub struct EffectEditor { pub effects: Vec<EffectEntry> = [], pub selected: Option<u32> = .None, pub looping: bool = true }

/// A numeric edit. The inspector sends its validated form through the ordinary recorded edit queue.
@derive(std.Json, Eq, sack.Saved)
pub struct EffectChange { pub effect: u32, pub emitter: u32 = 0, pub field: str = "", pub value: f32 = 0.0 }

/// Where a preview should play when the game has no instance of the effect yet.
@derive(std.Json, sack.Saved)
pub struct EffectPreview { pub effect: u32, pub looping: bool = true, pub x: f32 = 0.0, pub y: f32 = 0.0, pub z: f32 = 0.0 }

/// Makes one numeric change in an authoring description, or returns why it cannot be made. An invalid change leaves it alone.
pub fn change_effect(mut effect: Effect, emitter: u32, field: str, value: f32) -> str

/// Every emitter, including children, in the same order as its flat form.
pub fn effect_emitters(now: Effect, original: Effect) -> Vec<EffectEmitter>

/// The editable rows of an emitter, with its existing colour stops. Structure and curves remain fixed.
pub fn emitter_editor(number: u32, now: Emitter, original: Emitter) -> EffectEmitter

/// Only the lines whose values changed, ready to paste inside the original `fx.Emitter` literal.
pub fn changed_emitter_lines(now: Emitter, original: Emitter) -> str
```

## `effect.blood`: The description of an effect

```blood
/// Whether an effect fills space or lies in the plane `z = 0`.
@derive(Copy, Eq, Show)
pub enum Space { Two, Three }

/// A whole effect: emitters that play together.
pub struct Effect {
    pub name: str
    pub emitters: Vec<Emitter>
    pub space: Space = Space.Three
    /// The most particles it ever has alive. Past it, the emitters thin out by their importance.
    pub budget: u32 = 4096
    /// Its share when all effects together run into the total budget. Higher keeps more.
    pub importance: f32 = 1.0
    /// Seconds it has already played when it starts, so smoke is there at once.
    pub warm_up: f32 = 0.0
    /// Its description is in world coordinates and already contains its height. A stage refuses a moved, turned or
    /// scaled root and names it in `problems`. Weather uses this so a cloud transform cannot raise its ground too.
    pub world_origin: bool = false
    /// With `world_origin`, allow the root to move in X and Z while keeping Y=0, no rotation and scale 1.
    /// Flat rain uses this to follow a player. Sampled-ground rain keeps its world grid anchored.
    pub allow_xz: bool = false
}

/// A stream of particles that share one behaviour and one look.
pub struct Emitter {
    // When particles are born.
    /// Particles a second.
    pub rate: f32 = 0.0
    /// Particles for each unit of length that the effect moves.
    pub per_unit: f32 = 0.0
    pub bursts: Vec<Burst> = []
    /// Seconds before it starts.
    pub delay: f32 = 0.0
    /// Seconds the rate lasts. 0 is until the effect is stopped.
    pub lasts: f32 = 0.0

    // Where, and which way.
    pub shape: Shape = Shape.Point
    /// Where the shape is, from where the effect plays.
    pub at: math.Vec3 = math.Vec3.ZERO
    /// Where the shape's `+Y` points.
    pub up: math.Vec3 = math.Vec3.Y
    /// Spaces particles evenly over a disc, a line or a sphere instead of at random.
    pub even: bool = false
    pub aim: Aim = Aim.Out
    /// Radians by which a particle's direction may stray from its aim.
    pub spread: f32 = 0.0
    /// How much it takes of the speed of what it comes from, the moving effect or its parent
    /// particle. 1 takes all of it.
    pub carry: f32 = 0.0

    // How a particle starts.
    pub life: Range = Range { lo: 1.0, hi: 1.0 }
    pub speed: Range = Range { lo: 0.0, hi: 0.0 }
    /// Its width.
    pub size: Range = Range { lo: 0.1, hi: 0.1 }
    pub angle: Range = Range { lo: 0.0, hi: 0.0 }
    /// Radians a second.
    pub spin: Range = Range { lo: 0.0, hi: 0.0 }
    /// Each particle picks a colour between these two. It multiplies `color`.
    pub tint: Tint = Tint {}
    /// Takes the same pick as its parent particle, so a shell and its stars match.
    pub kin: bool = false

    // How it changes over its life.
    /// Multiplies `size`.
    pub size_over: Curve = Curve {}
    pub color: Gradient = Gradient {}
    /// Multiplies the colour's light, not its cover. Above 1 it blooms.
    pub glow: f32 = 1.0
    pub forces: Vec<Force> = []

    // How it looks.
    pub look: Look = Look.Sprite
    pub sprite: Sprite = Sprite.Soft
    /// `.Add` for fire and magic, `.Cover` for smoke, dust and snow. The other two of `sack.Blend` work where an effect is drawn on
    /// the processor, as `draw_discs` does.
    pub blend: sack.Blend = sack.Blend.Add
    /// Particles move along with the effect instead of staying behind in the world.
    pub attached: bool = false

    /// Its share when the effect runs into its budget. Higher keeps more.
    pub importance: f32 = 1.0
    /// Emitters fed by this one's particles.
    pub then: Vec<Child> = []
}

/// A number picked for each particle.
@derive(Copy, Eq, Show)
pub struct Range { pub lo: f32, pub hi: f32 }

/// The same number for every particle.
pub fn just(x: f32) -> Range
pub fn between(lo: f32, hi: f32) -> Range

/// Two colours to pick between.
@derive(Copy, Eq)
pub struct Tint {
    pub from: sack.Color = sack.Color.WHITE
    pub to: sack.Color = sack.Color.WHITE
}

/// Each particle picks a colour on the way from `from` to `to`.
pub fn tints(from: sack.Color, to: sack.Color) -> Tint

/// Particles born at one moment.
@derive(Copy, Eq, Show)
pub struct Burst {
    pub count: u32
    /// The most, when bursts differ. 0 is always `count`.
    pub up_to: u32 = 0
    /// Seconds after the emitter starts.
    pub at: f32 = 0.0
    /// How often it happens. 0 is without end.
    pub times: u32 = 1
    /// Seconds between two of them.
    pub every: f32 = 1.0
}

/// How a burst differs from one that happens once, at the start.
@derive(Copy)
pub struct BurstOptions { pub up_to: u32 = 0, pub at: f32 = 0.0, pub times: u32 = 1, pub every: f32 = 1.0 }

/// `fx.burst(40)`, or `fx.burst(1, times: 0, every: 0.8)` for one every 0.8 s without end.
pub fn burst(count: u32, how: BurstOptions = BurstOptions {}) -> Burst

/// Where particles are born. In 2D a sphere is a circle, a box a rectangle, a cone a wedge, and a
/// disc a circle that faces the viewer.
pub enum Shape {
    Point,
    /// `hollow` 0 fills it. 1 uses its surface only.
    Sphere { radius: f32, hollow: f32 },
    Box { half: math.Vec3 },
    /// Opens along `up` from a disc of `radius`, to `angle` radians off it.
    Cone { radius: f32, angle: f32 },
    /// Flat, across `up`. `hollow` 1 is a ring.
    Disc { radius: f32, hollow: f32 },
    /// From the emitter's place to `to`.
    Line { to: math.Vec3 },
    /// Triangles, three corners each. Born evenly over their area, along their normals.
    Surface { corners: Vec<math.Vec3> },
}

/// Which way a particle starts.
@derive(Copy)
pub enum Aim {
    /// As the shape says: away from a sphere's middle, up a cone, off a surface.
    Out,
    /// One way, before the effect's own rotation.
    Toward(math.Vec3),
}

/// What draws a particle.
@derive(Copy)
pub enum Look {
    /// A picture that faces the camera.
    Sprite,
    /// A picture that lies flat across the emitter's `up`, like a ring on the floor. In 2D it is the
    /// same as `Sprite`.
    Lying,
    /// Drawn out along its path, over the distance it covers in `seconds`.
    Streak { seconds: f32 },
    /// Plays the frames of a sheet and blends each into the next.
    Flipbook { columns: u32, rows: u32, fps: f32 },
    /// A solid 3D model that tumbles. `model` counts the game's own list.
    Model { model: u32 },
    /// A light that shines on the scene as far as `range`.
    Light { range: f32 },
    /// Density written into a fog grid.
    Volume { density: f32 },
    /// One band through all particles, in the order they were born.
    Ribbon,
    /// Each particle drags a band that shows where it was during the last `seconds`.
    Trail { points: u32, seconds: f32 },
    /// Not drawn. For a particle that only feeds others.
    Hidden,
}

/// The picture on a particle. `sprite_cover` draws all but the last, so no effect needs an asset.
@derive(Copy, Eq)
pub enum Sprite {
    /// A round glow that fades to its edge.
    Soft,
    /// A hot middle with a wide, faint halo.
    Spark,
    /// A disc with a firm edge.
    Dot,
    /// A lump of smoke. Its frames differ, so a flipbook of it boils.
    Puff,
    /// A thin circle.
    Ring,
    /// Four long points.
    Star,
    /// Six arms.
    Flake,
    /// A tongue of fire.
    Flame,
    /// A picture of the game's own, by its place in the game's list.
    Image(u32),
}

/// What makes a parent particle feed a child emitter.
@derive(Copy, Eq, Show)
pub enum When { Birth, Death, Hit, Along }

/// An emitter that the particles of another one feed. Its own `rate` and `bursts` do not count.
pub struct Child {
    pub when: When
    /// Particles for each time it happens. For `Along`, particles a second.
    pub count: Range
    /// The emitter it feeds. Always exactly one.
    pub emitter: Vec<Emitter>
}

/// `count` particles where a parent is born.
pub fn on_birth(count: Range, move emitter: Emitter) -> Child

/// `count` particles where a parent's life ends.
pub fn on_death(count: Range, move emitter: Emitter) -> Child

/// `count` particles where a parent hits a floor or the ground. The child's `up` points off it.
pub fn on_hit(count: Range, move emitter: Emitter) -> Child

/// `rate` particles a second along the path of every parent.
pub fn along(rate: f32, move emitter: Emitter) -> Child
```

## `flat.blood`: The flat form of an effect: one list of 32-bit words that a compute shader can bind as a storage buffer

```blood
/// `SFX1` in little-endian order.
pub const MAGIC: u32 = 0x3158_4653

/// The version of the layout that this package writes and reads.
pub const VERSION: u32 = 1

/// Stands for "no such thing" where an offset or an index is expected.
pub const NONE: u32 = 0xffff_ffff

/// Samples in a baked curve or gradient.
pub const SAMPLES: u32 = 64

/// The length of one step of every effect, in seconds.
pub const STEP: f32 = sack.TICK
pub const LOOK_HIDDEN: u32 = 0
pub const LOOK_SPRITE: u32 = 1
pub const LOOK_STREAK: u32 = 2
pub const LOOK_FLIPBOOK: u32 = 3
pub const LOOK_MODEL: u32 = 4
pub const LOOK_LIGHT: u32 = 5
pub const LOOK_VOLUME: u32 = 6
pub const LOOK_RIBBON: u32 = 7
pub const LOOK_TRAIL: u32 = 8
pub const LOOK_LYING: u32 = 9

/// An effect in its flat form. `bake` makes one, and `from_bytes` checks one that was stored.
@derive(Eq)
pub struct Flat {
    // private state
}

/// Bytes that are not an effect this package can run.
@derive(Copy, Eq, Show)
pub struct Malformed {
    /// The byte where the first fault is.
    pub at: u64
}

/// The whole message.
pub fn Malformed.text(e: Malformed) -> str

/// One emitter, as the flat form states it. The fields are explained in the table above.
///
/// Decay, reach and rise solve `v' = a + pull - grip * v` over one step exactly for a steady `a`:
/// `v1 = v0 * decay + a * reach` and `p1 = p0 + v0 * reach + a * rise`.
pub struct Row {
    pub look: u32
    pub shape: u32
    pub flags: u32
    pub raises: u32
    pub parent: u32
    pub fed_on: u32
    pub force_first: u32
    pub force_count: u32
    pub burst_first: u32
    pub burst_count: u32
    pub start: u32
    pub steps: u32
    pub rate: f32
    pub per_unit: f32
    pub peak: u32
    pub importance: f32
    pub count: Range
    pub ends_after: u32
    pub sprite: u32
    pub at: math.Vec3
    pub spread: f32
    pub up: math.Quat
    pub aim: math.Vec3
    pub carry: f32
    pub form: [f32; 4]
    pub life: Range
    pub speed: Range
    pub size: Range
    pub angle: Range
    pub spin: Range
    pub size_table: u32
    pub color_table: u32
    pub look_numbers: [f32; 4]
    pub tint_from: sack.Color
    pub tint_to: sack.Color
    pub glow: f32
    pub decay: f32
    pub reach: f32
    pub rise: f32
    pub pull: math.Vec3
    pub grip: f32
    pub triangle_first: u32
    pub triangle_count: u32
}

/// One force, as the flat form states it.
@derive(Copy)
pub struct ForceRow {
    pub kind: u32
    pub table: u32
    pub flags: u32
    pub grip: f32
    pub n: [f32; 12]
}

/// One burst, as the flat form states it.
@derive(Copy)
pub struct BurstRow { pub start: u32, pub every: u32, pub times: u32, pub lo: u32, pub hi: u32 }

/// How many emitters it has, children included.
pub fn Flat.emitters(f: Flat) -> u32

/// Whether it lies in a plane.
pub fn Flat.is_plane(f: Flat) -> bool

/// The most particles it may have alive.
pub fn Flat.budget(f: Flat) -> u32

/// The most particles it can have alive if nothing thins it, or `.None` when that has no limit, as
/// with children for every bounce or births by distance. A budget of at least this much never thins the effect and lets
/// `Run.seek` skip ahead.
pub fn Flat.peak(f: Flat) -> Option<u64>

/// Steps it has already played when it starts.
pub fn Flat.warm_up(f: Flat) -> u32

/// The words, for a storage buffer.
pub fn Flat.words(f: Flat) -> [u32]

/// Emitter `i`.
pub fn Flat.row(f: Flat, i: u32) -> Row

/// Force `i` of the whole effect.
pub fn Flat.force(f: Flat, i: u32) -> ForceRow

/// Burst `i` of the whole effect.
pub fn Flat.burst(f: Flat, i: u32) -> BurstRow

/// The value of a table of numbers at `t` in `[0, 1]`. `NONE` is 1 throughout.
pub fn Flat.number(f: Flat, table: u32, t: f32) -> f32

/// The value of a table of colours at `t` in `[0, 1]`. `NONE` is white.
pub fn Flat.shade(f: Flat, table: u32, t: f32) -> sack.Color

/// The flat form as bytes, for a file or a network.
pub fn Flat.to_bytes(f: Flat) -> Vec<u8>

/// Reads what `to_bytes` wrote. It checks every offset, index and number, so an effect from outside
/// cannot make the simulator read out of bounds or loop without end.
pub fn Flat.from_bytes(bytes: [u8]) -> Flat fails { Malformed }
```

## `fog.blood`: A grid of density that smoke and mist are written into, for a renderer that marches through it

```blood
/// Density and colour in cells of equal size.
pub struct Fog {
    /// Its lowest corner.
    pub low: math.Vec3
    /// The side of a cell.
    pub cell: f32
    pub nx: u32
    pub ny: u32
    pub nz: u32
    /// Density in each cell, `x` running fastest, then `y`.
    pub density: Vec<f32>
    /// Red, green and blue of what is in each cell, times its density.
    pub color: Vec<f32>
}

/// An empty grid of `nx * ny * nz` cells.
pub fn Fog.new(low: math.Vec3, cell: f32, nx: u32, ny: u32, nz: u32) -> Fog

/// Takes all density out.
pub fn Fog.clear(mut g: Fog)

/// Writes every puff of a picture into the grid.
pub fn Fog.add_all(mut g: Fog, p: Picture)

/// Writes one ball of density. It falls off as `(1 - d * d / r * r)` squared. A ball smaller than a
/// cell is spread over one, with the same mass, so distant smoke neither flickers nor disappears.
pub fn Fog.add(mut g: Fog, p: Puff)

/// The density at a place, blended between cells. 0 outside.
pub fn Fog.at(g: Fog, p: math.Vec3) -> f32
```

## `force.blood`: What acts on a particle while it lives

```blood
/// One force, and how strong it is over a particle's life.
pub struct Force {
    pub does: Does
    /// Multiplies its strength. It does not apply to `Drag`, `Orbit`, `Limit`, `Floor`,
    /// `Ground` and `Scene`.
    pub over: Curve = Curve {}
}

/// The kinds of force.
pub enum Does {
    Pull { acceleration: math.Vec3 },
    Drag { grip: f32 },
    Wind { velocity: math.Vec3, grip: f32 },
    Curl { speed: f32, scale: f32, change: f32, grip: f32, octaves: u32 },
    Vortex { speed: f32, center: math.Vec3, axis: math.Vec3, radius: f32, inward: f32, lift: f32, grip: f32 },
    Attract { strength: f32, center: math.Vec3, radius: f32 },
    Orbit { turns: f32, center: math.Vec3, axis: math.Vec3 },
    Limit { speed: f32 },
    Floor { point: math.Vec3, normal: math.Vec3, hit: Bounce },
    Ground { ground: Ground, hit: Bounce },
    Scene { hit: Bounce },
}

/// What happens to a particle that hits something.
@derive(Copy, Eq)
pub struct Bounce {
    /// The part of its speed off the surface that it keeps. 1 loses nothing.
    pub bounce: f32 = 0.3
    /// The part of its speed along the surface that it loses.
    pub friction: f32 = 0.2
    /// Ends its life there.
    pub dies: bool = false
}

/// The same force, with its strength following `over`.
pub fn Force.following(move f: Force, move over: Curve) -> Force

/// Falls with `down` units per second squared. A negative value rises.
pub fn gravity(down: f32) -> Force

/// A steady acceleration.
pub fn pull(acceleration: math.Vec3) -> Force

/// Slows down in still air.
pub fn drag(grip: f32) -> Force

/// Drifts along with a steady wind.
pub fn wind(velocity: math.Vec3, grip: f32) -> Force

@derive(Copy)
pub struct CurlOptions {
    /// The size of a swirl.
    pub scale: f32 = 1.0
    /// How many times a second the swirls become different ones.
    pub change: f32 = 0.5
    pub grip: f32 = 2.0
    /// Each octave adds swirls of half the size and half the speed. Up to 4.
    pub octaves: u32 = 1
}

/// Turbulence. `speed` is the typical speed in the swirls.
pub fn curl(speed: f32, how: CurlOptions = CurlOptions {}) -> Force

@derive(Copy)
pub struct VortexOptions {
    pub center: math.Vec3 = math.Vec3.ZERO
    pub axis: math.Vec3 = math.Vec3.Y
    /// Where it turns fastest.
    pub radius: f32 = 1.0
    /// Speed toward the axis.
    pub inward: f32 = 0.0
    /// Speed along the axis.
    pub lift: f32 = 0.0
    pub grip: f32 = 3.0
}

/// A whirl around an axis. `speed` is the speed at its radius.
pub fn vortex(speed: f32, how: VortexOptions = VortexOptions {}) -> Force

@derive(Copy)
pub struct AttractOptions {
    pub center: math.Vec3 = math.Vec3.ZERO
    /// Where it pulls hardest. It fades to nothing in the middle, so nothing is flung out.
    pub radius: f32 = 1.0
}

/// Pulls toward a point. `strength` is the acceleration at its radius. A negative one pushes away.
pub fn attract(strength: f32, how: AttractOptions = AttractOptions {}) -> Force

@derive(Copy)
pub struct OrbitOptions {
    pub center: math.Vec3 = math.Vec3.ZERO
    pub axis: math.Vec3 = math.Vec3.Y
}

/// Carries particles around an axis like a turntable, `turns` times a second.
pub fn orbit(turns: f32, how: OrbitOptions = OrbitOptions {}) -> Force

/// Never faster than `speed`.
pub fn limit(speed: f32) -> Force

/// A level floor through the place the effect plays at.
pub fn floor(hit: Bounce = Bounce {}) -> Force

/// An endless flat wall through `point`. Particles stay on the side `normal` points to.
pub fn wall(point: math.Vec3, normal: math.Vec3, hit: Bounce = Bounce {}) -> Force

/// Uneven ground.
pub fn ground(move shape: Ground, hit: Bounce = Bounce {}) -> Force

/// Bounces off whatever the camera sees: walls, tables, people. Only a graphics card knows that, so
/// an effect that the processor plays passes through. It is for looks, and gameplay must not count on
/// it. It does nothing to an attached emitter. With `scenery.Scenery` there is nothing else to write, and its package says what holds
/// and what does not.
pub fn scene(hit: Bounce = Bounce {}) -> Force

/// The height of the ground over a square, in rows of samples.
@derive(Eq)
pub struct Ground {
    /// Half the length of the square's side.
    pub half: f32
    /// Samples along one side, at least 2.
    pub side: u32
    /// `side * side` heights. The first row lies at `z = -half` and runs along `x`.
    pub heights: Vec<f32>
}

/// Samples a height function: `fx.Ground.sampled(4.0, 33) { x, z => x * 0.2 }`.
pub fn Ground.sampled(half: f32, side: u32, height: (f32, f32) -> f32) -> Ground
```

## `library.blood`: Finished effects

```blood
/// Every effect of the library. Those whose comment begins with `2D.` are flat, and the others fill space.
/// Try: let effects = fx.library()
pub fn library() -> Vec<Effect>

/// A small wood fire with flames, embers, smoke and the light it casts.
/// Try: let fire = stage.learn(fx.campfire())
pub fn campfire() -> Effect

/// A shower of hot metal that bounces over the floor.
pub fn sparks() -> Effect

/// Thick smoke that rises and leans with the wind, written into a fog grid.
/// Try: let smoke = stage.learn(fx.smoke_column())
pub fn smoke_column() -> Effect

/// Rain with splashes and rings on the world-Y=0 floor. Its cloud is already six metres up. The effect's root
/// may follow a player in X and Z; keep Y=0, no turn and scale 1. For terrain and water use `rain_on`.
pub fn rain() -> Effect

/// Rain with splashes on sampled terrain and water heights, in world coordinates. Keep the effect's Transform3
/// at the world origin. For example: `fx.rain_on(fx.Ground.sampled(16.0, 65) { x, z => highest_surface(x, z) })`.
/// Its cloud spans the sampled square. Sampling once costs no work per frame. Learn a new description after changing the ground.
pub fn rain_on(ground: Ground) -> Effect

/// Large slow flakes that swirl on their way down and stay on the ground for a while.
pub fn snow() -> Effect

/// A shell that climbs on a trail, bursts into a ball of stars, and crackles as they go out.
pub fn firework() -> Effect

/// A blast: a flash, a ball of fire that cools to smoke, a ring over the ground, and debris that
/// drags smoke behind it. In a flat game, and in one seen from above, take `blast`.
pub fn explosion() -> Effect

/// A standing gate: motes stream around its rim, spiral inward, and light wells up in the middle.
pub fn portal() -> Effect

/// Motes that spiral up around whoever stands in it, over a ring of light.
pub fn healing() -> Effect

/// The dust that something heavy throws up where it lands.
pub fn landing_dust() -> Effect

/// A jet of water that breaks into drops, bounces off the basin and leaves mist.
pub fn fountain() -> Effect

/// Small lights that wander over a meadow at night and breathe.
pub fn fireflies() -> Effect

/// A flying ball of cold fire. Its tail follows the way it moves, so it does nothing while it rests
/// but glow.
pub fn comet() -> Effect

/// 2D. A blow that lands: a flash, a ring, and shards along the blow, which goes to `+X`.
pub fn slash_hit() -> Effect

/// 2D. The reward for taking a coin: a ring of stars that spreads, slows and falls, and glitter.
pub fn pickup() -> Effect

/// 2D. A blast as seen from above, about three units wide: a flash, a ring, fire that cools to smoke, and sparks to all sides. Nothing
/// falls, because a game seen from above has no down.
pub fn blast() -> Effect
```

## `orders.blood`: What a stage hands to a graphics card that plays its particles

```blood
/// Emitters can feed one another this many deep on a graphics card.
pub const MOST_LEVELS: u32 = 8

/// One order, and how much of it there is, so its reader can size its work.
@derive(Copy, Eq, Show, sack.Saved)
pub struct Order {
    /// Its first word.
    pub at: u32
    /// Whether time moves by a step.
    pub steps: bool
    /// Whether the effects are fitted into the budget. Not when particles only arrive.
    pub fits: bool
    pub runs: u32
    /// One more than the highest slot in use.
    pub slots: u32
    pub levels: u32
    /// Particles that join from outside, such as those of a warm-up.
    pub arriving: u32
}

/// The orders since the last time somebody took them.
@derive(sack.Saved)
pub struct Orders {
    /// Arrival rows replace their slots' particles, including an empty row that retires an owner.
    pub replacing: bool = false
    /// The card has to let go of every particle before the first order, because the orders begin a new story: a
    /// stage that just moved to it, or one that lost what it had there.
    pub afresh: bool = false
    pub list: Vec<Order> = []
    pub words: Vec<u32> = []
    /// Particles that arrive, 16 words each: place and age, speed and life, id, slot, where in
    /// `past` its trail starts or `NONE`, zero, the place one step ago, zero.
    pub particles: Vec<u32> = []
    /// The trails of arriving particles, three numbers for each place.
    pub past: Vec<f32> = []
}

/// Takes the orders out of the stage.
pub fn Stage.take_orders(mut s: Stage) -> Orders

/// Sets this frame's orders aside for whoever draws it. Derived worlds do this automatically before draw.
/// Existing games may still call it in `update`; a standalone tool may manage its own loans.
pub fn Stage.hand_over(mut s: Stage)

/// The orders that `hand_over` set aside.
pub fn Stage.handed_over(s: Stage) -> view Orders

/// A number that stands for all orders that were handed over so far, one after the other. Two stages with the same
/// number have told a card the same orders. Whether they also have the same effects says `known`.
pub fn Stage.story(s: Stage) -> u64

/// `story` before the last `hand_over`. A card that has played up to there can go on with `handed_over`, and no other.
pub fn Stage.story_before(s: Stage) -> u64

/// Orders for a card that has none of the stage's particles, such as after a snapshot came back. What flew is gone.
/// What streams fills up again with the orders that follow.
pub fn Stage.from_here(s: Stage) -> Orders

/// The flat forms of all effects the stage has learned, one after another. The orders name places
/// in it. It only grows.
pub fn Stage.book(s: Stage) -> Vec<u32>

/// How many effects the stage has learned.
pub fn Stage.learned(s: Stage) -> u64

/// The flat form of a learned effect.
pub fn Stage.flat(s: Stage, kind: Kind) -> view Flat

/// The run of the effect that started `i`th among those that play now, for tools and tests.
pub fn Stage.run(s: Stage, i: u64) -> view Run

/// What the effect that started `i`th among those that play now is.
pub fn Stage.kind_of(s: Stage, i: u64) -> Kind

/// The places its emitters have on the graphics card, in the order of the emitters.
pub fn Stage.slots_of(s: Stage, i: u64) -> [u32]

/// Words for each slot in `Stage.looks`.
pub const LOOK_WORDS: u32 = 32

/// What drawing needs to know about each bed, 32 words at the place its slot names. Slots that
/// nobody uses hold zeros.
///
/// | Word | Type | Meaning |
/// |---|---|---|
/// | 0 | u | 1 when the slot is in use |
/// | 1, 2 | u | Its emitter and its flat form, by their first word in `Stage.book` |
/// | 3 | u | The key of its random numbers |
/// | 4 | u | The seed of its run |
/// | 5 | u | Its run |
/// | 6 | i | The layer it is drawn in |
/// | 7 | f | How important it is |
/// | 8 | 3f | Place |
/// | 11 | f | Scale |
/// | 12 | 4f | Rotation |
/// | 16 | 4f | Colour that multiplies |
/// | 20, 21 | f | Size and light that multiply |
/// | 22 | u | The newest place in a trail |
/// | 23 | f | How far the next one is |
/// | 24 | 3f | Which way it faces when it lies in the scene, or zero |
/// | 27 | u | Whether it lies in a plane |
/// | 28 | 3f | Place once more |
///
/// Places and ways to face are the ones that the picture shows. A shader blends 8 with 28 by how late a picture is, and that
/// is done here for all of them, with the rotation too.
pub fn Stage.looks(s: Stage) -> Vec<u32>

/// `looks` for a picture that shows `share` of the last step, of a stage that a game steps by itself.
pub fn Stage.looks_at(s: Stage, share: f32) -> Vec<u32>

/// The looks of the emitters that play now, one bit for each `LOOK_` number, so a renderer can
/// leave out what nobody needs.
pub fn Stage.shows(s: Stage) -> u32

/// Whether a graphics card has the particles, and how many orders wait for it.
pub fn Stage.is_on_card(s: Stage) -> bool
pub fn Stage.waiting(s: Stage) -> u64

/// Leaves the particles to a graphics card from now on. What is alive goes there at once.
pub fn Stage.move_to_card(mut s: Stage)
```

## `picture.blood`: What a playing effect looks like at one moment, ready for instance buffers

```blood
/// A run of draws of one kind that share their state.
@derive(Copy, Eq)
pub struct Batch {
    /// `LOOK_SPRITE`, `LOOK_STREAK`, `LOOK_FLIPBOOK`, `LOOK_MODEL`, `LOOK_LIGHT`, `LOOK_VOLUME`,
    /// `LOOK_RIBBON`, `LOOK_TRAIL` or `LOOK_LYING`. It says which list `first` counts in.
    pub look: u32
    pub blend: sack.Blend
    /// The sprite, numbered as in the flat form.
    pub sprite: u32
    pub first: u32
    pub count: u32
}

/// A flat picture: sprites, streaks, flipbooks and lying ones.
@derive(Copy)
pub struct Card {
    pub pos: math.Vec3
    pub size: f32
    /// The path it is drawn out along. Zero for one that is not.
    pub along: math.Vec3
    /// The way it faces when it lies in the scene. Zero for one that faces the camera.
    pub facing: math.Vec3
    /// Its angle in turns, anticlockwise.
    pub angle: f32
    /// Light in `r`, `g` and `b`, not yet multiplied by the cover in `a`.
    pub color: sack.Color
    /// The frame of a flipbook. The part after the point is how much of the next frame shows.
    pub frame: f32
}

/// One point of a band that faces the camera: ribbons and trails.
@derive(Copy)
pub struct BandPoint {
    pub pos: math.Vec3
    pub width: f32
    pub color: sack.Color
    /// Whether it continues the band from the point before it.
    pub joins: bool
}

/// One solid model.
@derive(Copy)
pub struct Solid {
    pub model: u32
    pub pos: math.Vec3
    pub rotation: math.Quat
    pub scale: f32
    pub color: sack.Color
}

/// One light that a particle casts.
@derive(Copy)
pub struct Glow {
    pub pos: math.Vec3
    pub color: sack.Color
    pub range: f32
}

/// One ball of density for a fog grid.
@derive(Copy)
pub struct Puff {
    pub pos: math.Vec3
    pub radius: f32
    pub density: f32
    pub color: sack.Color
}

/// Everything effects show in one frame.
pub struct Picture {
    pub batches: Vec<Batch> = []
    pub cards: Vec<Card> = []
    pub bands: Vec<BandPoint> = []
    pub solids: Vec<Solid> = []
    pub glows: Vec<Glow> = []
    pub puffs: Vec<Puff> = []
}

/// Empties it and keeps its memory.
pub fn Picture.clear(mut p: Picture)

/// Adds what the effect shows now.
pub fn Run.draw(r: Run, f: Flat, mut out: Picture)

/// A box around everything the effect shows, for culling. Empty when nothing is alive. An effect out
/// of sight can stop playing, and `Run.seek` brings it up to date when it returns.
pub fn Run.bounds(r: Run, f: Flat) -> math.Aabb
```

## `run.blood`: One playing effect

```blood
/// What gameplay changes while an effect plays. The defaults leave the effect as it was described.
@derive(Copy, Eq, sack.Dump)
pub struct Params {
    /// Multiplies the births by rate and by distance.
    pub rate: f32 = 1.0
    /// Multiplies the speed that new particles start with.
    pub speed: f32 = 1.0
    /// Multiplies the size of all particles.
    pub size: f32 = 1.0
    /// Multiplies the light of all particles.
    pub glow: f32 = 1.0
    /// Multiplies the colour of all particles.
    pub color: sack.Color = sack.Color.WHITE
    /// The air's own speed. It carries every particle that has a drag or another grip.
    pub wind: math.Vec3 = math.Vec3.ZERO
    /// Multiplies the effect's importance. A game lowers it for what is far away.
    pub importance: f32 = 1.0
    /// The layer it is drawn in, among the sprites of a 2D game. Higher is in front.
    pub layer: i32 = 100
}

/// The state of one playing effect. It holds no description: each call takes the `Flat` it plays.
@derive(sack.Saved)
pub struct Run {
    /// Where it plays. Assign it to move the effect. Its scale holds for the whole run.
    pub place: sack.Transform3
    pub params: Params = Params {}
    // private state
}

/// Starts an effect at `place`. The same seed gives the same effect. The warm-up is already played.
pub fn Run.new(f: Flat, seed: u32, place: sack.Transform3) -> Run

/// Steps since it started, the warm-up included.
pub fn Run.steps(r: Run) -> u32

/// How many particles are alive.
pub fn Run.len(r: Run) -> u64

/// How many births found no room so far.
pub fn Run.refused(r: Run) -> u64

/// Ends all births. What is alive lives on.
pub fn Run.stop(mut r: Run)
pub fn Run.is_stopped(r: Run) -> bool

/// Whether nothing is alive and nothing will be born.
pub fn Run.is_over(r: Run, f: Flat) -> bool

/// Plays one step of 1/60 s, with nothing else to share the budget with.
pub fn Run.advance(mut r: Run, f: Flat)

/// The part of each of several crowds to keep, so that together they fit in `room`. Crowds of equal
/// weight lose the same part of their particles. One of twice the weight keeps twice the part, up to
/// all of them, and what it does not need goes to the others.
pub fn share(want: Vec<f32>, weight: Vec<f32>, room: f32) -> Vec<f32>

/// Plays it as if it had been at this place, with these parameters, for `steps` steps. When nothing
/// is thinned it skips the time that no living particle remembers, so a seek costs no more than the
/// longest life in the effect. The result equals playing every step.
pub fn Run.seek(mut r: Run, f: Flat, steps: u32)

/// A number that differs when anything in the state of the particles does.
pub fn Run.digest(r: Run) -> u64

/// One particle as numbers, for tests, tools and gameplay that reacts to one.
@derive(Copy)
pub struct Particle {
    pub id: u32
    /// In the world, or in the effect's own space when its emitter is attached.
    pub pos: math.Vec3
    pub vel: math.Vec3
    pub age: f32
    pub life: f32
}

/// How many particles emitter `i` has. Children follow their parent in the numbering.
pub fn Run.count(r: Run, i: u32) -> u64

/// Particle `k` of emitter `i`, oldest first.
pub fn Run.particle(r: Run, i: u32, k: u64) -> Particle

/// The bytes that the particles alive now take.
pub fn Run.bytes(r: Run) -> u64
```

## `sheet.blood`: The little of a stage that a graphics card needs for a picture

```blood
/// What a card asks of the effects it plays. A `Stage` answers it, and so does the `Sheet` that it leaves for whoever
/// draws later.
pub trait Playable {
    /// The most particles alive in all effects together.
    fn budget(s: Self) -> u32
    /// Whether a card has the particles, and how many steps were not handed to it yet.
    fn is_on_card(s: Self) -> bool
    fn waiting(s: Self) -> u64
    /// How many effects are known, what each is called, and its flat form.
    fn learned(s: Self) -> u64
    fn name(s: Self, kind: Kind) -> str
    fn flat(s: Self, kind: Kind) -> view Flat
    /// See `Stage.looks` and `Stage.shows`.
    fn looks(s: Self) -> Vec<u32>
    fn shows(s: Self) -> u32
    /// How much of the last step the picture shows. 1 is all of it.
    fn share(s: Self) -> f32 { 1.0 }
    /// See `Stage.looks_at`. A sheet has the looks of the moment when it was written.
    fn looks_at(s: Self, share: f32) -> Vec<u32> { Playable.looks(s) }
}

/// What a picture needs of a stage besides its orders: where its emitters are and how they look, without particles.
/// Whoever draws later than the game steps keeps one, and brings it up to date with `Stage.write_sheet`.
pub struct Sheet {
    // private state
}

/// An empty one, for `Stage.write_sheet`.
pub fn Sheet.new() -> Sheet

/// Brings a sheet up to this moment. The effects themselves are copied only when the stage knows another number of
/// them, or with `anew`, which is for a sheet that may be of another stage.
pub fn Stage.write_sheet(s: Stage, mut out: Sheet, anew: bool = false)

/// Whether a stage has the effects of this sheet, as the same ones and in the same order. It may have learned more since. Two versions of an
/// effect can play the same orders, and only this tells them apart. `originals` compares their original learned assets,
/// so a renderer can keep unrelated particles when recorded numeric changes replace only named slots.
pub fn Sheet.fits(s: Sheet, stage: Stage, originals: bool = false) -> bool
```

## `sight.blood`: What a camera sees of the effects: far ones count for less, and ones out of view sleep

```blood
/// A place to see from, and the sides of the view.
@derive(Copy)
pub struct Sight {
    pub eye: math.Vec3
    /// The sides of the view and its front, as a direction into it and a distance: a point `p` is
    /// inside when `dot(xyz, p) + w` is not negative.
    pub sides: [[f32; 4]; 5]
    /// At this distance an effect counts for half of its importance.
    pub half: f32 = 15.0
}

/// How far from its place the effect can show anything, at a scale of 1. It is an upper limit from its
/// speeds, forces and lives, as if they all pointed the same way. Turbulence counts with twice its
/// typical speed.
pub fn Flat.reach(f: Flat) -> f32

/// Whether a particle of it bounces off what the cameras saw: the force `scene`. Whoever plays the effect then has to keep what they see.
/// With `attached` it answers for the emitters whose particles stay with the effect. The force does nothing there.
pub fn Flat.meets_scene(f: Flat, attached: bool = false) -> bool

/// Whether it lies in the plane of a 2D game: `Effect.space` is `.Two`.
pub fn Flat.is_flat(f: Flat) -> bool

/// Whether births never end by themselves, as those of a torch.
pub fn Flat.is_endless(f: Flat) -> bool

/// Tells the stage what the camera sees, for the steps that follow. Effects far away then get a
/// smaller part of a budget that is full, and endless effects out of view sleep: they stay as they
/// are until they come into view. An explosion goes on out of view, so it is over when somebody looks.
///
/// What effects do then depends on the camera. Leave it out where two runs must be the same.
///
/// With several cameras, as in a split screen, call `watch_all`. Two calls of `watch` leave only the second one.
pub fn Stage.watch(mut s: Stage, sight: Sight)

/// `watch` for several who see the same effects: an effect sleeps when nobody sees it, and the one who is closest says how much it counts.
/// Without anybody it is as if `watch` had never been called, and nothing sleeps.
pub fn Stage.watch_all(mut s: Stage, sights: [Sight])

/// How many effects sleep because they are out of view.
pub fn Stage.sleeping(s: Stage) -> u64
```

## `sprite.blood`: The built-in pictures, computed instead of loaded

```blood
/// How many frames a boiling puff has before it repeats.
pub const PUFF_FRAMES: u32 = 16

/// How much of a particle's colour the built-in sprite shows at `u`, `v`, which run from -1 to 1
/// with `+v` up. `frame` tells puffs and flames apart. `sprite` is numbered as in the flat form.
pub fn sprite_cover(sprite: u32, u: f32, v: f32, frame: u32) -> f32

/// Smooth noise in `[0, 1]` with finer and finer detail.
pub fn cloud(p: math.Vec3, octaves: u32) -> f32
```

## `stage.blood`: All effects of a game together: the ones it knows, the ones that play, and one budget for them

```blood
/// Names an effect that a stage has learned.
@derive(Copy, Eq, Show, sack.Dump)
pub struct Kind { pub index: u32 = 0 }

/// The effects that a game knows and plays.
///
/// ```blood
/// let sparks = w.fx.stage.learn(sparks())
/// w.fx.stage.burst(sparks, sack.Transform3 { pos: hit })
/// ```
@derive(sack.Saved)
pub struct Stage {
    /// The most particles alive in all effects together. Past it, effects thin out by importance.
    pub budget: u32 = 50000
    /// Everything random in the effects follows from it.
    pub seed: u32 = 1
    // private state
}

/// A stage that knows no effects yet.
pub fn Stage.new() -> Stage

/// A stage whose particles belong to the picture. The world prepares its orders automatically; call `step` as usual.
/// Use `Stage.new` when gameplay reads particles on the processor. Existing `move_to_card` calls remain valid.
pub fn Stage.for_picture() -> Stage

/// Learns an effect. Do it once, when the game starts.
pub fn Stage.learn(mut s: Stage, e: Effect) -> Kind

/// Stands for the first `count` effects that it has learned, whatever it has played. Another stage has the same when these are the same there,
/// in the same order. 0 for more than it knows.
pub fn Stage.known(s: Stage, count: u64) -> u64

/// The effect with this name.
pub fn Stage.find(s: Stage, name: str) -> Option<Kind>

/// What a learned effect is called.
pub fn Stage.name(s: Stage, kind: Kind) -> str

/// Plays an effect once at a place. It is gone when its last particle is. An effect without an end
/// plays on until `stop_all`.
pub fn Stage.burst(mut s: Stage, kind: Kind, place: sack.Transform3, params: Params = Params {})

/// `burst` in a 2D game: `stage.burst2(blast, t.pos)`. One that has a direction, such as `slash_hit`, goes to `+X`. Turn it with
/// `burst` and a `sack.Transform3`.
pub fn Stage.burst2(mut s: Stage, kind: Kind, pos: math.Vec2, params: Params = Params {})

/// Plays an effect as if it had started `seconds` ago, for a cut in a film or a door that opens on a
/// fire that burns. It costs no more than the longest life in the effect.
pub fn Stage.burst_since(mut s: Stage, kind: Kind, place: sack.Transform3, seconds: f32)

/// What the stage refused so far, one line each, and at most 32. Empty in a game without mistakes. `step2` and
/// `step3` pass them on to `cx.problems`.
pub fn Stage.problems(s: Stage) -> Vec<str>

/// Forgets what was refused so far.
pub fn Stage.clear_problems(mut s: Stage)

/// Ends the births of every effect. What is alive lives on.
pub fn Stage.stop_all(mut s: Stage)

/// How many effects play.
pub fn Stage.playing(s: Stage) -> u64

/// How many particles are alive.
pub fn Stage.len(s: Stage) -> u64

/// The particles of all effects of one kind.
pub fn Stage.alive(s: Stage, kind: Kind) -> u64

/// The particles of the effect that follows `e`.
pub fn Stage.count_of(s: Stage, e: sack.Id) -> u64

/// Plays one step of every effect and drops the ones that are over. Important effects take what they
/// need first.
pub fn Stage.step(mut s: Stage)

/// What all effects show now. In `update`, `late_update` and `draw` the particles of a `fx.Part` are on their way through the
/// last step, where the picture shows all other things too.
pub fn Stage.picture(s: Stage) -> Picture

/// `picture`, added to one that is there already.
pub fn Stage.draw(s: Stage, mut out: Picture)

/// A number that differs when anything in the state of any effect does.
pub fn Stage.digest(s: Stage) -> u64

/// Moves the effect that started `i`th among those that play now. An effect on an entity follows it
/// by itself, so this is for tools and for games without entities. Moved in `fixed_update` it is shown on its way, and in a later hook it
/// is there at once.
pub fn Stage.move_to(mut s: Stage, i: u64, place: sack.Transform3)
```
