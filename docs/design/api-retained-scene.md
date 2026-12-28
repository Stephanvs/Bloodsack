# API of the `retained-scene` sketch

This file is generated. Do not edit it. Run `sh docs/design/verify.sh --write` to rebuild it from
`docs/design/sketches/retained-scene/engine`.

It lists every public type and signature of the sketch's engine package. Everything is in the
namespace `sack`. The sketch has 29 types and 39 functions. Bodies exist in the
sketch sources. Platform backends are stubs.

| Module | What it holds |
|---|---|
| `runtime` | The contract, scheduling, sessions, and the platform boundary |
| `scene` | Objects, collision queries, and cameras |
| `io` | Input, assets, sound, saves, and the HUD |

## `runtime.blood`: The contract, scheduling, sessions, and the platform boundary

```blood
@derive(Copy, Eq)
pub struct Time {
    pub tick: u64 = 0
    pub fixed_dt: f32 = 0.016666667
    pub frame_dt: f32 = 0.0
    pub alpha: f32 = 0.0
}

@derive(Eq)
pub struct World {
    pub scene: Scene = Scene {}
    pub input: Input = Input {}
    pub time: Time = Time {}
    pub physics2: Physics2 = Physics2 {}
    pub physics3: Physics3 = Physics3 {}
    pub assets: Assets = Assets {}
    pub audio: Audio = Audio {}
    pub storage: Storage = Storage {}
    pub camera: Camera = Camera {}
    pub ui: Ui = Ui {}
    pub paused: bool = false
}

/// Static lifecycle. No callback or platform resource lives in game state.
pub trait Game {
    fn create(mut w: World) -> Self;
    fn input(mut g: Self, mut w: World) {}
    fn fixed_update(mut g: Self, mut w: World) {}
    fn update(mut g: Self, mut w: World) {}
    fn late_update(g: Self, mut w: World) {}
}

@derive(Copy, Eq)
pub struct Frame {
    pub elapsed_ns: u64 = 16_666_667
    pub input: Input = Input {}
}

@derive(Eq)
pub struct Script { pub frames: Vec<Frame> = [] }
pub fn Script.repeat(input: Input, frames: u64) -> Script
pub fn Script.push(mut s: Script, input: Input)

@derive(Eq)
pub struct DrawFrame {
    pub objects: Vec<DrawObject> = []
    pub lights: Vec<(math.Vec3, f32)> = []
    pub camera: Camera = Camera {}
    pub hud: Vec<str> = []
}

@derive(Eq)
pub struct Recording {
    pub frames: u64 = 0
    pub sounds: Vec<Sound> = []
    pub last_draw: DrawFrame = DrawFrame {}
}

pub fn Recording.sound_count(r: Recording, path: str) -> u64

@derive(Eq)
pub struct Session<S> {
    pub game: S
    pub world: World
    pub recording: Recording = Recording {}
    // private state
}

pub fn Session.new<S: Game + Storable>() -> Session<S>
pub fn Session.with_storage<S: Game + Storable>(move storage: Storage) -> Session<S>
pub fn Session.play<S: Game>(mut s: Session<S>, script: Script)
pub fn headless<S: Game + Storable>(script: Script) -> Session<S>
@derive(Eq, Show)
pub struct PlatformError { pub message: str }

/// Backends exchange domain snapshots and commands, never graphics handles.
pub service Platform {
    fn restore() -> Storage fails { PlatformError };
    fn next_frame() -> Option<Frame> fails { PlatformError };
    fn present(frame: DrawFrame) fails { PlatformError };
    fn play(sound: Sound) fails { PlatformError };
    fn store(storage: Storage) fails { PlatformError };
}

/// Compile-only platform placeholder. It opens no window and supplies no frames.
pub layer Platform.Stub: Platform
pub fn run<S: Game + Storable>() needs { Platform } fails { PlatformError }
```

## `scene.blood`: Objects, collision queries, and cameras

```blood
@derive(Copy, Eq)
pub enum Color { Blue, Red, Gold, White }

@derive(Copy, Eq)
pub struct Object2 {
    // private state
}

@derive(Copy, Eq)
pub struct Object3 {
    // private state
}

@derive(Eq)
pub enum Geometry { Disc, Model { path: str } }

@derive(Eq)
pub struct DrawObject {
    pub position: math.Vec3 = math.Vec3.ZERO
    pub radius: f32 = 1.0
    pub color: Color = .White
    pub geometry: Geometry = .Disc
}

@derive(Eq)
pub struct Scene {
    // private state
}

pub fn Scene.disc(mut s: Scene, position: math.Vec2, radius: f32, color: Color, group: u32 = 0) -> Object2
pub fn Scene.model(mut s: Scene, model: Model, position: math.Vec3) -> Object3
pub fn Scene.directional_light(mut s: Scene, direction: math.Vec3, intensity: f32)
pub fn Scene.contains2(s: Scene, object: Object2) -> bool
pub fn Scene.contains3(s: Scene, object: Object3) -> bool
pub fn Scene.remove2(mut s: Scene, object: Object2)
pub fn Scene.remove3(mut s: Scene, object: Object3)
pub fn Scene.position2(s: Scene, object: Object2) -> math.Vec2
pub fn Scene.position3(s: Scene, object: Object3) -> math.Vec3
pub fn Scene.set_position2(mut s: Scene, object: Object2, position: math.Vec2)
pub fn Scene.set_velocity2(mut s: Scene, object: Object2, velocity: math.Vec2)
pub fn Scene.set_velocity3(mut s: Scene, object: Object3, velocity: math.Vec3)
pub fn Scene.translate3(mut s: Scene, object: Object3, delta: math.Vec3)
pub fn Scene.clear(mut s: Scene)
@derive(Copy, Eq)
pub struct Physics2 {}
@derive(Copy, Eq)
pub struct Physics3 {}
pub fn Physics2.intersects(_p: Physics2, scene: Scene, a: Object2, b: Object2) -> bool
pub fn Physics3.intersects(_p: Physics3, scene: Scene, a: Object3, b: Object3) -> bool

@derive(Copy, Eq)
pub struct Camera {
    pub position: math.Vec3 = math.Vec3.new(0.0, 0.0, 10.0)
    pub fov_degrees: f32 = 0.0
    // private state
}

pub fn Camera.follow2(mut c: Camera, target: Object2, smoothing: f32)
pub fn Camera.perspective(mut c: Camera, position: math.Vec3, fov_degrees: f32)

/// Stable cell order, then scene slot order. Removed handles are skipped immediately.
pub fn Physics2.intersections(_p: Physics2, mut scene: Scene, object: Object2, group: u32) -> Vec<Object2>
```

## `io.blood`: Input, assets, sound, saves, and the HUD

```blood
@derive(Copy, Eq)
pub struct Keyboard {
    pub w: bool = false
    pub a: bool = false
    pub s: bool = false
    pub d: bool = false
    pub space: bool = false
    pub escape: bool = false
    pub enter: bool = false
}

@derive(Copy, Eq)
pub struct Pointer {
    pub position: math.Vec2 = math.Vec2.X
    pub fire: bool = false
}

@derive(Copy, Eq)
pub struct Gamepad {
    pub left_stick: math.Vec2 = math.Vec2.ZERO
    pub right_stick: math.Vec2 = math.Vec2.ZERO
    pub fire: bool = false
    pub start: bool = false
}

@derive(Copy, Eq)
pub struct Input {
    pub keyboard: Keyboard = Keyboard {}
    pub pointer: Pointer = Pointer {}
    pub gamepad: Gamepad = Gamepad {}
    pub pause_edge: bool = false
    pub restart_edge: bool = false
}

pub fn Input.movement(i: Input) -> math.Vec2
pub fn Input.aim_from(i: Input, position: math.Vec2) -> math.Vec2
pub fn Input.fire_held(i: Input) -> bool
pub fn Input.pause_pressed(i: Input) -> bool
pub fn Input.restart_pressed(i: Input) -> bool

@derive(Eq)
pub struct Sound {
    // private state
}

@derive(Eq)
pub struct Model {
    // private state
}

@derive(Copy, Eq)
pub struct Assets {}
pub fn Assets.sound(_a: Assets, path: str) -> Sound
pub fn Assets.gltf(_a: Assets, path: str) -> Model
pub fn Sound.path(s: Sound) -> str

@derive(Eq)
pub struct Audio {
    // private state
}

pub fn Audio.play(mut a: Audio, sound: Sound)

@derive(Eq, std.Json)
pub struct Storage {
    // private state
}

pub fn Storage.get_u64(s: Storage, key: str, fallback: u64) -> u64
pub fn Storage.put_u64(mut s: Storage, key: str, value: u64)

@derive(Eq)
pub struct Ui {
    // private state
}

pub fn Ui.label(mut ui: Ui, text: str)
```
