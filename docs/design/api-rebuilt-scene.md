# API of the `rebuilt-scene` sketch

This file is generated. Do not edit it. Run `sh docs/design/verify.sh --write` to rebuild it from
`docs/design/sketches/rebuilt-scene/engine`.

It lists every public type and signature of the sketch's engine package. Everything is in the
namespace `sack`. The sketch has 68 types and 126 functions. Bodies exist in the
sketch sources. Platform backends are stubs.

| Module | What it holds |
|---|---|
| `game` | The contract, the context, and the frame |
| `time` | Time, timers, and chance |
| `input` | Keyboard, pointer, and gamepad |
| `pool` | Entity storage and collision queries |
| `shape` | Shapes |
| `scene` | The picture and the UI |
| `devices` | Sound, saves, assets, window, cameras, and particles |
| `physics` | Rigid bodies |
| `sim` | Headless runs |
| `host` | The platform boundary |
| `math` | Vectors, rotations, and colour |

## `game.blood`: The contract, the context, and the frame

```blood
/// A game: one owned state type and the hooks that change it.
///
/// Trait hooks cannot declare `needs`, so gameplay that reads the clock, a file or the network
/// does not compile. Every run is therefore a function of its seed, saves and input.
pub trait Game {
    /// Builds the world once.
    fn start(mut cx: Ctx) -> Self

    /// Gameplay. Runs 0 or more times a frame, always covering 1/60 s. Skipped while paused.
    fn fixed_update(mut g: Self, mut cx: Ctx) {}

    /// Lists the rigid bodies in the state, for games that use physics. Runs after `fixed_update`.
    fn bodies(mut g: Self, mut all: Bodies) {}

    /// Once a frame, also while paused: menus, pause, camera aim.
    fn update(mut g: Self, mut cx: Ctx) {}

    /// Once a frame, after the engine has moved the cameras.
    fn late_update(mut g: Self, mut cx: Ctx) {}

    /// Describes the picture. It gets the state read-only, so drawing cannot change the game.
    fn draw(g: Self, cx: Ctx, mut scene: Scene)
}

/// Every engine subsystem. Plain data: it can be dumped, compared and restored with the game.
@derive(std.Json)
pub struct Ctx {
    pub time: Time = Time {}
    pub input: Input = Input {}
    pub audio: Audio = Audio {}
    pub assets: Assets = Assets {}
    pub save: Save = Save {}
    pub window: Window = Window {}
    pub camera: Camera2 = Camera2 {}
    pub camera3: Camera3 = Camera3 {}
    pub physics2: Physics2 = Physics2 {}
    pub physics3: Physics3 = Physics3 {}
    pub particles: Particles = Particles {}
    pub ui: Clicks = Clicks {}
    pub rng: Rng = Rng {}
}

/// What the outside world did since the last frame.
pub struct FrameIn {
    pub elapsed_ns: u64 = TICK_NS
    pub events: Vec<InputEvent> = []
    pub view: Vec2 = Vec2 { x: 1280.0, y: 720.0 }
    /// Preloaded files that have not arrived.
    pub missing_assets: u64 = 0
    pub closed: bool = false
    /// Asks for `FrameOut.snapshot`, for a state dump or a restart that keeps state.
    pub snapshot: bool = false
    /// Shows the last fixed step as it is, instead of blending towards it. Headless runs set it.
    pub exact: bool = false
}

/// What one frame asks of the outside world.
pub struct FrameOut {
    pub scene: Scene
    pub cues: Vec<Cue>
    pub saves: Vec<SaveEntry>
    pub snapshot: Option<str>
}

/// The one owned state type a hot reload carries.
@derive(std.Json)
pub struct App<G> {
    pub game: G
    pub cx: Ctx
}

/// Runs one frame: input, fixed steps and physics, update, cameras, particles, late update, draw, UI.
pub fn advance<G: Game>(mut game: G, mut cx: Ctx, input: FrameIn) -> FrameOut

/// The whole program state as JSON. `parse_app` reads it back.
pub fn dump<G: std.Json>(game: G, cx: Ctx) -> str

/// Reads a dump, also one from an older build: a field the text lacks takes its default, and a
/// field the type lost is skipped. Fails when a field changed type or was added without a default.
pub fn parse_app<G: std.Json>(text: str) -> App<G> fails { std.json.Bad }
```

## `time.blood`: Time, timers, and chance

```blood
/// One fixed step in nanoseconds: 1/60 s.
pub const TICK_NS: u64 = 16_666_667

/// One fixed step in seconds.
pub const TICK: f32 = 0.016666667

@derive(Copy, Eq, std.Json)
pub struct Time {
    /// Seconds this call covers: `TICK` in `fixed_update`, the scaled frame time in `update` and `late_update`,
    /// 0 in `update` while paused.
    pub dt: f32 = 0.0
    /// Unscaled frame time. Use it for menus that move while the game is paused.
    pub real_dt: f32 = 0.0
    /// Simulated seconds since the start. Stops while paused.
    pub now: f64 = 0.0
    /// Fixed steps so far.
    pub tick: u64 = 0
    /// Frames so far.
    pub frame: u64 = 0
    /// Set it to stop `fixed_update`, physics and particles. `update` and `draw` still run.
    pub paused: bool = false
    /// 0.5 is slow motion.
    pub scale: f32 = 1.0
    // private state
}

/// Which frame of a looping sprite sheet to show now.
pub fn Time.cycle(t: Time, fps: f32, frames: u64) -> u64

/// A moment in simulated time. It is a value, so nothing has to count it down.
@derive(Copy, Eq, std.Json)
pub struct Timer {
    // private state
}

/// A timer that is not running.
pub fn Timer.new() -> Timer

/// Runs for `seconds` from now, rounded up to whole fixed steps.
pub fn Timer.start(mut t: Timer, time: Time, seconds: f32)
pub fn Timer.running(t: Timer, time: Time) -> bool

/// Seconds left, 0 when done.
pub fn Timer.left(t: Timer, time: Time) -> f32

/// True at most once per `seconds`: `if held && reload.every(cx.time, 0.15) { fire() }`.
pub fn Timer.every(mut t: Timer, time: Time, seconds: f32) -> bool

/// A seeded generator (SplitMix64). `cx.rng` is the only source of chance a game can reach.
@derive(Eq, std.Json)
pub struct Rng {
    // private state
}

pub fn Rng.seeded(seed: u64) -> Rng
pub fn Rng.next_u64(mut r: Rng) -> u64

/// A whole number in `0..n`. `n` must not be 0.
pub fn Rng.below(mut r: Rng, n: u64) -> u64

/// A number in `[0, 1)`.
pub fn Rng.unit(mut r: Rng) -> f32
pub fn Rng.range(mut r: Rng, lo: f32, hi: f32) -> f32
pub fn Rng.chance(mut r: Rng, p: f32) -> bool
```

## `input.blood`: Keyboard, pointer, and gamepad

```blood
/// Every digital input on every device, so `held`, `pressed` and `released` cover them all.
/// Keys are physical positions named by their US label. Pad buttons follow `PadSouth` = Xbox A.
@derive(Copy, Eq, Ord, Show, std.Json)
pub enum Button {
    A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z,
    Digit0, Digit1, Digit2, Digit3, Digit4, Digit5, Digit6, Digit7, Digit8, Digit9,
    F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12,
    Space, Enter, Escape, Tab, Backspace, Shift, Control, Alt,
    ArrowUp, ArrowDown, ArrowLeft, ArrowRight,
    MouseLeft, MouseRight, MouseMiddle,
    PadSouth, PadEast, PadWest, PadNorth, PadUp, PadDown, PadLeft, PadRight,
    PadL1, PadR1, PadL2, PadR2, PadL3, PadR3, PadStart, PadSelect,
}

@derive(Copy, Eq, Show, std.Json)
pub enum Side { Left, Right }

/// What a platform backend or a test script reports. Game code reads `Input` instead.
@derive(Copy, Eq, Show, std.Json)
pub enum InputEvent {
    Down(Button)
    Up(Button)
    /// Pixels from the top left corner of the view.
    Pointer(Vec2)
    Scroll(f32)
    Stick { side: Side, value: Vec2 }
    /// The window lost focus: everything held is let go.
    FocusLost
}

@derive(std.Json)
pub struct Input {
    /// The pointer in view pixels, `+Y` down. `cx.camera.to_world(cx.input.pointer)` places it.
    pub pointer: Vec2 = Vec2.ZERO
    // private state
}

pub fn Input.held(i: Input, b: Button) -> bool

/// Went down since this hook last ran. Right in `fixed_update` and in `update`.
pub fn Input.pressed(i: Input, b: Button) -> bool
pub fn Input.released(i: Input, b: Button) -> bool

/// Pointer travel since this hook last ran. Works while the cursor is locked.
pub fn Input.pointer_delta(i: Input) -> Vec2
pub fn Input.scroll(i: Input) -> f32

/// A stick with its dead zone removed: `+Y` is up, and the length is at most 1.
pub fn Input.stick(i: Input, side: Side) -> Vec2

/// WASD, the arrow keys, the d-pad and the left stick as one direction of length at most 1.
pub fn Input.move_dir(i: Input) -> Vec2

/// Four buttons as a direction, for keys the player can rebind.
pub fn Input.vector(i: Input, left: Button, right: Button, down: Button, up: Button) -> Vec2

/// -1, 0 or 1 from two buttons.
pub fn Input.axis(i: Input, minus: Button, plus: Button) -> f32

/// True when the last thing touched was a gamepad. Use it for aiming and for button prompts.
pub fn Input.using_pad(i: Input) -> bool
```

## `pool.blood`: Entity storage and collision queries

```blood
/// Names one entity of kind `T`. It goes stale when the entity is removed, and never names a
/// later one. An `Id<Shot>` does not fit where an `Id<Enemy>` is expected.
@derive(Copy, Eq, std.Json)
pub struct Id<T> {
    // private state
}

/// Every entity of one kind, packed in one `Vec`. Loop over `items` to read or change them;
/// add and remove only through the pool.
@derive(std.Json)
pub struct Pool<T> {
    pub items: Vec<T>
    // private state
}

pub fn Pool.new<T>() -> Pool<T>
pub fn Pool.len<T>(p: Pool<T>) -> u64
pub fn Pool.is_empty<T>(p: Pool<T>) -> bool
pub fn Pool.add<T>(mut p: Pool<T>, move x: T)

/// `add`, for when something has to refer to the new entity later.
pub fn Pool.spawn<T>(mut p: Pool<T>, move x: T) -> Id<T>

/// Where `id` is in `items` right now, or `.None` once it has been removed.
pub fn Pool.index<T>(p: Pool<T>, id: Id<T>) -> Option<u64>
pub fn Pool.has<T>(p: Pool<T>, id: Id<T>) -> bool
pub fn Pool.get<T>(p: Pool<T>, id: Id<T>) -> Option<view T>

/// Changes one entity in place. Does nothing when it is gone.
pub fn Pool.edit<T>(mut p: Pool<T>, id: Id<T>, change: (mut T) -> ())

/// Removes an entity. Does nothing when it is gone, so removing twice is harmless.
pub fn Pool.remove<T>(mut p: Pool<T>, id: Id<T>)

/// Removes an entity and hands it over.
pub fn Pool.take<T>(mut p: Pool<T>, id: Id<T>) -> Option<T>

/// Keeps the entities `keep` answers true for.
pub fn Pool.retain<T>(mut p: Pool<T>, keep: T -> bool)
pub fn Pool.clear<T>(mut p: Pool<T>)

/// Two entities that touch.
@derive(Copy)
pub struct Overlap<A, B> {
    pub a: Id<A>
    pub b: Id<B>
}

/// Every touching pair, ordered by position in `a`, then in `b`. Near-linear in the pool sizes.
pub fn Pool.overlaps<A: Collide2, B: Collide2>(a: Pool<A>, b: Pool<B>) -> Vec<Overlap<A, B>>

/// Every entity that touches `x`, which is anything with a shape.
pub fn Pool.touching<T: Collide2, X: Collide2>(p: Pool<T>, x: X) -> Vec<Id<T>>
pub fn Pool.first_touching<T: Collide2, X: Collide2>(p: Pool<T>, x: X) -> Option<Id<T>>

/// The entity whose centre is closest to `to`.
pub fn Pool.nearest<T: Collide2>(p: Pool<T>, to: Vec2) -> Option<Id<T>>

/// The first entity a ray reaches, and how far away it is.
pub fn Pool.cast_ray<T: Collide2>(p: Pool<T>, from: Vec2, dir: Vec2, max: f32) -> Option<RayHit<T>>

@derive(Copy)
pub struct RayHit<T> {
    pub id: Id<T>
    pub distance: f32
}
```

## `shape.blood`: Shapes

```blood
/// What a kind of entity collides as. Implement it to use the collision queries on `Pool`.
pub trait Collide2 {
    fn shape(x: Self) -> Shape2
}

/// A circle or an upright box, placed in the world.
@derive(Copy, Eq, Show, std.Json)
pub struct Shape2 {
    pub pos: Vec2
    /// Half the size of the box around it. A circle's radius, twice.
    pub half: Vec2
    pub round: bool
}

pub fn Shape2.circle(pos: Vec2, radius: f32) -> Shape2
pub fn Shape2.rect(pos: Vec2, half: Vec2) -> Shape2
pub fn Shape2.touches(a: Shape2, b: Shape2) -> bool

/// The shortest move that takes `a` out of `b`, or `.None` when they are apart.
pub fn Shape2.push_out(a: Shape2, b: Shape2) -> Option<Vec2>

/// Distance along the unit direction `dir` to the shape, or `.None` for a miss.
pub fn Shape2.ray(s: Shape2, from: Vec2, dir: Vec2) -> Option<f32>

/// A ball or an upright box in 3D.
@derive(Copy, Eq, Show, std.Json)
pub struct Shape3 {
    pub pos: Vec3
    pub half: Vec3
    pub round: bool
}

pub fn Shape3.ball(pos: Vec3, radius: f32) -> Shape3
pub fn Shape3.box(pos: Vec3, half: Vec3) -> Shape3
```

## `scene.blood`: The picture and the UI

```blood
@derive(Copy)
pub struct Sprite {
    pub pos: Vec2 = Vec2.ZERO
    /// The velocity it moves with. The renderer uses it to place the sprite between fixed steps,
    /// which keeps motion smooth on displays faster than 60 Hz.
    pub vel: Vec2 = Vec2.ZERO
    pub rotation: f32 = 0.0
    pub scale: Vec2 = Vec2.ONE
    pub color: Color = Color.WHITE
    /// Higher draws on top. Equal layers draw in the order they were added.
    pub layer: i32 = 0
    pub frame: u64 = 0
}

@derive(Copy)
pub struct ShapeStyle {
    pub color: Color = Color.WHITE
    pub vel: Vec2 = Vec2.ZERO
    pub layer: i32 = 0
}

@derive(Copy)
pub struct TextStyle {
    pub pos: Vec2 = Vec2.ZERO
    pub size: f32 = 20.0
    pub color: Color = Color.WHITE
    pub layer: i32 = 0
}

/// How a 3D thing is placed. `pos`, `rotation` and `scale` mean what they do in Three.js.
pub struct Placed {
    pub pos: Vec3 = Vec3.ZERO
    pub vel: Vec3 = Vec3.ZERO
    pub rotation: Quat = Quat.IDENTITY
    pub scale: f32 = 1.0
    pub color: Color = Color.WHITE
    pub anim: Anim = Anim {}
}

@derive(Copy)
pub struct Style3 {
    pub color: Color = Color.WHITE
    pub rotation: Quat = Quat.IDENTITY
}

/// Which clip a model plays and since when. The pose is worked out from the time, so no code
/// advances an animation.
@derive(Eq, std.Json)
pub struct Anim {
    pub clip: str = ""
    pub since: f64 = 0.0
    /// The clip it is fading out of.
    pub from: str = ""
    pub from_since: f64 = 0.0
}

/// Switches to `clip` with a short cross-fade. Calling it every frame with the same clip is fine.
pub fn Anim.play(mut a: Anim, clip: str, time: Time)

@derive(Copy, Eq, Show)
pub enum Light {
    Ambient
    Directional(Vec3)
    Point { pos: Vec3, range: f32 }
}

@derive(Copy)
pub struct LightStyle {
    pub color: Color = Color.WHITE
    pub intensity: f32 = 1.0
}

/// What a 2D draw shows. Images and text are indices into the scene's tables.
@derive(Copy, Eq, Show)
pub enum Look2 { Image(u32), Shape(Shape2), Text(u32) }

/// One 2D draw, ready for an instance buffer.
pub struct Draw2 {
    pub look: Look2
    pub place: Sprite
    pub size: f32 = 0.0
}

@derive(Copy, Eq, Show)
pub enum Look3 { Model(u32), Shape(Shape3) }

pub struct Draw3 {
    pub look: Look3
    pub place: Placed
}

@derive(Copy)
pub struct Lamp {
    pub light: Light
    pub how: LightStyle
}

/// Everything one frame shows. Game code writes it through the methods; a renderer, a test or a
/// screenshot tool reads the fields.
pub struct Scene {
    pub background: Color = Color.BLACK
    pub ui: Ui = Ui {}
    pub camera: Camera2 = Camera2 {}
    pub camera3: Camera3 = Camera3 {}
    pub draws2: Vec<Draw2> = []
    pub draws3: Vec<Draw3> = []
    pub lights: Vec<Lamp> = []
    pub images: Vec<Image> = []
    pub models: Vec<Model> = []
    pub texts: Vec<str> = []
    // private state
}

/// `scene.sprite(ENEMY, pos: e.pos, vel: e.vel)`.
pub fn Scene.sprite(mut s: Scene, image: Image, how: Sprite)

/// A filled shape: debug views, and art before there is art.
pub fn Scene.shape(mut s: Scene, shape: Shape2, how: ShapeStyle = ShapeStyle {})

/// Text in the 2D world. For a HUD, use `scene.ui.text`.
pub fn Scene.text(mut s: Scene, text: str, how: TextStyle)

/// `scene.model(FOX, pos: g.pos, rotation: turn)`. A whole level is one model and one call.
pub fn Scene.model(mut s: Scene, model: Model, how: Placed = Placed {})
pub fn Scene.shape3(mut s: Scene, shape: Shape3, how: Style3 = Style3 {})
pub fn Scene.light(mut s: Scene, light: Light, how: LightStyle = LightStyle {})

/// How many times `image` is drawn.
pub fn Scene.count(s: Scene, image: Image) -> u64

/// Whether `text` appears in the HUD or the world.
pub fn Scene.shows(s: Scene, text: str) -> bool
@derive(Copy, Eq, Show, std.Json)
pub enum Anchor { TopLeft, Top, TopRight, Left, Center, Right, BottomLeft, Bottom, BottomRight }

@derive(Copy)
pub struct UiStyle {
    pub at: Anchor = Anchor.TopLeft
    pub size: f32 = 20.0
    pub color: Color = Color.WHITE
}

/// One laid-out piece of UI, in view pixels from the top left.
pub struct Widget {
    /// The name `cx.ui.clicked` answers for. Empty for plain text.
    pub button: str
    pub text: str
    pub how: UiStyle
    pub box: Shape2 = Shape2.rect(Vec2.ZERO, Vec2.ZERO)
}

/// Screen-space UI. Widgets that share an anchor stack in the order they were added.
pub struct Ui {
    pub widgets: Vec<Widget> = []
}

pub fn Ui.text(mut u: Ui, text: str, how: UiStyle = UiStyle {})

/// A button. `cx.ui.clicked(name)` is true in the next `update` after a click.
pub fn Ui.button(mut u: Ui, name: str, text: str, how: UiStyle = UiStyle {})

/// Which buttons were clicked. A click on a button never also reaches `cx.input`.
@derive(std.Json)
pub struct Clicks {
    // private state
}

pub fn Clicks.clicked(c: Clicks, name: str) -> bool
```

## `devices.blood`: Sound, saves, assets, window, cameras, and particles

```blood
/// A file of a known kind. Declare assets as constants: a misspelled name does not compile, a
/// sound does not fit where an image goes, and no handle has to survive a hot reload.
@derive(Eq, Show, std.Json)
pub struct Image {
    pub path: str
    /// Sprite sheet layout. `Sprite.frame` counts along rows from the top left.
    pub columns: u64 = 1
    pub rows: u64 = 1
}

@derive(Eq, Show, std.Json)
pub struct Sound { pub path: str }

/// A glTF file, with its materials and animation clips.
@derive(Eq, Show, std.Json)
pub struct Model { pub path: str }

/// Assets load on first use. Preload what must not pop in.
@derive(std.Json)
pub struct Assets {
    // private state
}

pub fn Assets.preload(mut a: Assets, path: str)

/// True once everything preloaded has arrived. Always true in headless runs.
pub fn Assets.ready(a: Assets) -> bool

@derive(Copy, std.Json)
pub struct Play {
    pub volume: f32 = 1.0
    pub pitch: f32 = 1.0
    /// Where it comes from in the 2D world. Without it the sound is not positional.
    pub at: Option<Vec2> = .None
}

/// One sound the game asked for this frame.
@derive(std.Json)
pub struct Cue {
    pub sound: Sound
    pub how: Play
}

@derive(std.Json)
pub struct Audio {
    /// Master volume, 0 to 1.
    pub volume: f32 = 1.0
    /// The looping track that should be playing. Assign another to cross-fade.
    pub music: Option<Sound> = .None
    // private state
}

/// Plays a sound once: `cx.audio.play(HIT)` or `cx.audio.play(HIT, volume: 0.5)`.
pub fn Audio.play(mut a: Audio, sound: Sound, how: Play = Play {})

@derive(Eq, Show, std.Json)
pub struct SaveEntry {
    pub key: str
    pub text: str
}

/// Save data by key. Reads come from memory; the host writes changes after the frame.
@derive(std.Json)
pub struct Save {
    // private state
}

/// The saved value, or `.None` when the key is missing or holds something else.
pub fn Save.read<T: std.Json>(s: Save, key: str) -> Option<T>
pub fn Save.write<T: std.Json>(mut s: Save, key: str, value: T)

@derive(Copy, Eq, Show, std.Json)
pub enum Cursor {
    Shown
    Hidden
    /// Hidden and held in place: read `cx.input.pointer_delta()`.
    Locked
}

/// The window the game wants. Assign a field and the host follows.
@derive(std.Json)
pub struct Window {
    pub title: str = "Bloodsack"
    pub size: Vec2 = Vec2 { x: 1280.0, y: 720.0 }
    pub fullscreen: bool = false
    pub cursor: Cursor = Cursor.Shown
    // private state
}

/// Ends `run` after this frame.
pub fn Window.close(mut w: Window)

/// The 2D camera. Aim `target`; the engine moves `pos` after `update`.
@derive(Copy, Eq, std.Json)
pub struct Camera2 {
    pub target: Vec2 = Vec2.ZERO
    /// Seconds to close about two thirds of the distance. 0 follows exactly.
    pub smoothing: f32 = 0.0
    /// Pixels per world unit.
    pub zoom: f32 = 1.0
    /// Where it is now. Assign it to cut instead of glide.
    pub pos: Vec2 = Vec2.ZERO
    /// The view in pixels, kept by the engine.
    pub view: Vec2 = Vec2 { x: 1280.0, y: 720.0 }
}

/// From view pixels (`+Y` down) to the world (`+Y` up).
pub fn Camera2.to_world(c: Camera2, pixel: Vec2) -> Vec2
pub fn Camera2.to_view(c: Camera2, world: Vec2) -> Vec2

/// A perspective camera at `pos` looking at `target`.
@derive(Copy, Eq, std.Json)
pub struct Camera3 {
    pub pos: Vec3 = Vec3 { x: 0.0, y: 2.0, z: 5.0 }
    pub target: Vec3 = Vec3.ZERO
    /// Vertical field of view in degrees.
    pub fov: f32 = 60.0
    pub near: f32 = 0.1
    pub far: f32 = 1000.0
    /// As on `Camera2`, for `eye` and `focus`.
    pub smoothing: f32 = 0.0
    /// Where the engine has moved it, and what it looks at now.
    pub eye: Vec3 = Vec3 { x: 0.0, y: 2.0, z: 5.0 }
    pub focus: Vec3 = Vec3.ZERO
}

@derive(Copy, std.Json)
pub struct Burst {
    pub count: u64 = 12
    pub color: Color = Color.WHITE
    pub speed: f32 = 160.0
    pub seconds: f32 = 0.4
    pub size: f32 = 3.0
}

/// Decorative particles. The engine moves, draws and forgets them; gameplay cannot read them.
@derive(std.Json)
pub struct Particles {
    // private state
}

/// A puff at `pos`: `cx.particles.burst(e.pos, count: 20, color: sack.Color.RED)`.
pub fn Particles.burst(mut p: Particles, pos: Vec2, how: Burst = Burst {})
```

## `physics.blood`: Rigid bodies

```blood
@derive(Copy, Eq, Show, std.Json)
pub enum BodyKind {
    /// Moved by gravity, velocity and contacts.
    Dynamic
    /// Moved only by its velocity; pushes dynamic bodies.
    Kinematic
}

@derive(Copy, Eq, std.Json)
pub struct Body2 {
    pub pos: Vec2 = Vec2.ZERO
    pub vel: Vec2 = Vec2.ZERO
    pub half: Vec2 = Vec2 { x: 0.5, y: 0.5 }
    pub round: bool = false
    pub kind: BodyKind = BodyKind.Dynamic
    pub mass: f32 = 1.0
    /// 0 stops dead, 1 bounces back at full speed.
    pub bounce: f32 = 0.0
    pub gravity_scale: f32 = 1.0
    /// Written by the engine each step: it stands on something.
    pub grounded: bool = false
    /// Written by the engine each step: the hardest hit, as a change of speed.
    pub impact: f32 = 0.0
}

pub fn Body2.circle(pos: Vec2, radius: f32) -> Body2
pub fn Body2.rect(pos: Vec2, half: Vec2) -> Body2
pub fn Body2.shape(b: Body2) -> Shape2

/// SKETCH: moves under gravity and velocity. Contacts are not implemented for 3D yet.
@derive(Copy, Eq, std.Json)
pub struct Body3 {
    pub pos: Vec3 = Vec3.ZERO
    pub vel: Vec3 = Vec3.ZERO
    pub rotation: Quat = Quat.IDENTITY
    pub half: Vec3 = Vec3 { x: 0.5, y: 0.5, z: 0.5 }
    pub kind: BodyKind = BodyKind.Dynamic
    pub mass: f32 = 1.0
    pub gravity_scale: f32 = 1.0
}

/// The world bodies move in: gravity and the level's fixed shapes.
@derive(std.Json)
pub struct Physics2 {
    pub gravity: Vec2 = Vec2.ZERO
    // private state
}

/// Adds a piece of the level that never moves.
pub fn Physics2.add_static(mut p: Physics2, s: Shape2)

/// Empties the level, for loading the next one.
pub fn Physics2.clear_statics(mut p: Physics2)

/// Distance to the level along a ray. For entities, use `Pool.cast_ray`.
pub fn Physics2.cast_ray(p: Physics2, from: Vec2, dir: Vec2, max: f32) -> Option<f32>

@derive(Copy, std.Json)
pub struct Physics3 {
    pub gravity: Vec3 = Vec3.ZERO
}

/// Collects the game's bodies before a physics step and hands them back after it. `Game.bodies`
/// runs once for each, so it must list the same bodies in the same order both times.
pub struct Bodies {
    // private state
}

pub fn Bodies.add2(mut all: Bodies, mut b: Body2)
pub fn Bodies.add3(mut all: Bodies, mut b: Body3)
```

## `sim.blood`: Headless runs

```blood
pub struct Headless {
    pub seed: u64 = 1
    pub saves: Vec<SaveEntry> = []
}

/// A running game with no window. Read `game`, `cx` and `scene` directly.
pub struct Sim<G> {
    pub game: G
    pub cx: Ctx
    /// The picture from the last frame.
    pub scene: Scene
    /// Every sound so far.
    pub heard: Vec<Cue>
    // private state
}

/// `let t = sack.headless<Swarm>()`.
pub fn headless<G: Game>(how: Headless = Headless {}) -> Sim<G>

/// Runs `n` frames of exactly one fixed step each. The picture shows the last step exactly.
pub fn Sim.step<G: Game>(mut t: Sim<G>, n: u64)

/// Runs one frame of any length as a display would, for testing what depends on its rate.
pub fn Sim.frame<G: Game>(mut t: Sim<G>, elapsed_ns: u64)

/// Input arrives at the start of the next frame.
pub fn Sim.send<G>(mut t: Sim<G>, e: InputEvent)
pub fn Sim.hold<G>(mut t: Sim<G>, b: Button)
pub fn Sim.release<G>(mut t: Sim<G>, b: Button)
pub fn Sim.tap<G>(mut t: Sim<G>, b: Button)

/// Points at a place in the 2D world, as the camera sees it now.
pub fn Sim.point_at<G>(mut t: Sim<G>, world: Vec2)

/// Clicks a UI button from the last frame. Traps when it was not on screen.
pub fn Sim.click<G>(mut t: Sim<G>, name: str)
pub fn Sim.heard<G>(t: Sim<G>, sound: Sound) -> u64

/// The whole state as text: compare two runs with `a.dump() == b.dump()`.
pub fn Sim.dump<G: std.Json>(t: Sim<G>) -> str

/// Does what a restart-based hot reload does: writes the state out, reads it back, carries on.
pub fn Sim.reload<G: std.Json>(mut t: Sim<G>) fails { std.json.Bad }

/// Quits and starts again with the same save data.
pub fn Sim.relaunch<G: Game>(t: Sim<G>) -> Sim<G>
```

## `host.blood`: The platform boundary

```blood
@derive(Show)
pub struct HostError { pub why: str }

/// What the platform knows before the first frame.
pub struct Boot {
    pub seed: u64 = 1
    pub saves: Vec<SaveEntry> = []
    /// A snapshot from the process this one replaces.
    pub session: Option<str> = .None
}

/// Everything a platform supplies. A port is one layer with these four functions.
pub service Host default Host.Desktop {
    fn boot() -> Boot fails { HostError };
    /// Makes the window match `window`, waits for the display, and reports what happened.
    fn next_frame(window: Window) -> FrameIn fails { HostError };
    /// Draws the scene, starts the sounds, stores the saves. `audio` holds the volume and track.
    fn present(out: FrameOut, audio: Audio) fails { HostError };
    fn log(line: str);
}

/// STUB: the desktop backend does not exist yet, so a real `run` fails with this message.
pub layer Host.Desktop: Host

/// Runs a game until the player closes it. This is a game's whole `main`.
pub fn run<G: Game + std.Json + std.Storable>() needs { Host } fails { HostError }
```

## `math.blood`: Vectors, rotations, and colour

```blood
@derive(Copy, Eq, Show, std.Json)
pub struct Vec2 {
    pub x: f32 = 0.0
    pub y: f32 = 0.0
}

pub const Vec2.ZERO: Vec2 = Vec2 { x: 0.0, y: 0.0 }
pub const Vec2.ONE: Vec2 = Vec2 { x: 1.0, y: 1.0 }
pub const Vec2.X: Vec2 = Vec2 { x: 1.0, y: 0.0 }
pub const Vec2.Y: Vec2 = Vec2 { x: 0.0, y: 1.0 }
pub fn Vec2.new(x: f32, y: f32) -> Vec2
pub fn Vec2.splat(v: f32) -> Vec2
pub fn Vec2.from_angle(radians: f32) -> Vec2
pub fn Vec2.add(a: Vec2, b: Vec2) -> Vec2
pub fn Vec2.sub(a: Vec2, b: Vec2) -> Vec2
pub fn Vec2.scale(a: Vec2, s: f32) -> Vec2

/// `a + b * s`: one step of motion is `pos.add_scaled(vel, dt)`.
pub fn Vec2.add_scaled(a: Vec2, b: Vec2, s: f32) -> Vec2
pub fn Vec2.neg(a: Vec2) -> Vec2
pub fn Vec2.dot(a: Vec2, b: Vec2) -> f32
pub fn Vec2.length(a: Vec2) -> f32
pub fn Vec2.distance(a: Vec2, b: Vec2) -> f32

/// Unit length, or `fallback` when `a` has no direction. There is no NaN-producing `normalize`.
pub fn Vec2.normalize_or(a: Vec2, fallback: Vec2) -> Vec2
pub fn Vec2.clamp_length(a: Vec2, max: f32) -> Vec2
pub fn Vec2.clamp(a: Vec2, lo: Vec2, hi: Vec2) -> Vec2
pub fn Vec2.lerp(a: Vec2, b: Vec2, t: f32) -> Vec2
pub fn Vec2.angle(a: Vec2) -> f32

@derive(Copy, Eq, Show, std.Json)
pub struct Vec3 {
    pub x: f32 = 0.0
    pub y: f32 = 0.0
    pub z: f32 = 0.0
}

pub const Vec3.ZERO: Vec3 = Vec3 { x: 0.0, y: 0.0, z: 0.0 }
pub const Vec3.Y: Vec3 = Vec3 { x: 0.0, y: 1.0, z: 0.0 }
pub fn Vec3.new(x: f32, y: f32, z: f32) -> Vec3

/// The ground direction a model faces after `Quat.from_heading(radians)`. Heading 0 is `-Z`.
pub fn Vec3.from_heading(radians: f32) -> Vec3
pub fn Vec3.add(a: Vec3, b: Vec3) -> Vec3
pub fn Vec3.sub(a: Vec3, b: Vec3) -> Vec3
pub fn Vec3.scale(a: Vec3, s: f32) -> Vec3
pub fn Vec3.add_scaled(a: Vec3, b: Vec3, s: f32) -> Vec3
pub fn Vec3.dot(a: Vec3, b: Vec3) -> f32
pub fn Vec3.cross(a: Vec3, b: Vec3) -> Vec3
pub fn Vec3.length(a: Vec3) -> f32
pub fn Vec3.normalize_or(a: Vec3, fallback: Vec3) -> Vec3
pub fn Vec3.lerp(a: Vec3, b: Vec3, t: f32) -> Vec3

/// A rotation in 3D. Build one from an axis and an angle; do not write its fields.
@derive(Copy, Eq, Show, std.Json)
pub struct Quat {
    pub x: f32 = 0.0
    pub y: f32 = 0.0
    pub z: f32 = 0.0
    pub w: f32 = 1.0
}

pub const Quat.IDENTITY: Quat = Quat { x: 0.0, y: 0.0, z: 0.0, w: 1.0 }
pub fn Quat.from_axis_angle(axis: Vec3, radians: f32) -> Quat

/// A turn about the up axis: `Quat.from_heading(h)` faces along `Vec3.from_heading(h)`.
pub fn Quat.from_heading(radians: f32) -> Quat

/// The rotation that applies `b`, then `a`.
pub fn Quat.mul(a: Quat, b: Quat) -> Quat
pub fn Quat.rotate(q: Quat, v: Vec3) -> Vec3

@derive(Copy, Eq, Show, std.Json)
pub struct Color {
    pub r: f32 = 1.0
    pub g: f32 = 1.0
    pub b: f32 = 1.0
    pub a: f32 = 1.0
}

pub const Color.WHITE: Color = Color { r: 1.0, g: 1.0, b: 1.0, a: 1.0 }
pub const Color.BLACK: Color = Color { r: 0.0, g: 0.0, b: 0.0, a: 1.0 }
pub const Color.RED: Color = Color { r: 0.9, g: 0.2, b: 0.2, a: 1.0 }
pub const Color.GREEN: Color = Color { r: 0.3, g: 0.7, b: 0.3, a: 1.0 }
pub const Color.BLUE: Color = Color { r: 0.2, g: 0.4, b: 0.9, a: 1.0 }
pub fn Color.rgb(r: f32, g: f32, b: f32) -> Color
pub fn Color.rgba(r: f32, g: f32, b: f32, a: f32) -> Color
```
