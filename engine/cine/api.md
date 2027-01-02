# API of `cine`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Cameras and cutscenes for 2D and 3D. The comment in [`package.blood`](package.blood) says how to begin. These are the 49 types and 113
functions of the package, in the namespace `cine`.

| File | What it holds |
|---|---|
| `part` | Cameras in a game's world |
| `blend` | Changes from one camera to another that keep the velocity of the picture |
| `cue` | Cues: what a timeline starts at a time |
| `feel` | What a camera does on top of its view: shakes, recoil and changes of the field of view |
| `flat` | Cameras for 2D games |
| `path` | Curves through space, measured by the way along them |
| `script` | The text form of a timeline |
| `smooth` | Smoothing that gives the same result at any frame rate |
| `solid` | Cameras for 3D games: behind the hero, around it, through its eyes, on a tripod, on a rail, and framing a group |
| `timeline` | Cutscenes as plain data: which camera is live when, numbers and places that change over time, cues that the game acts on, and moments that wait for the player |
| `trouble` | What is wrong with the cameras |
| `view` | What a camera sees: plain values that can be mixed, moved and drawn from |
| `walls` | Walls between the camera and its subject |

## `part.blood`: Cameras in a game's world

```blood
/// A thing that cameras look at.
@derive(Copy, sack.Component)
pub struct Subject {
    /// Cameras film the subjects of one group. Give the hero 0 and a boss 1 to film them apart.
    pub group: u32 = 0
    /// The room it needs around it, in world units.
    pub radius: f32 = 0.0
    /// Set it to false while the thing jumps or falls, for a `Cam2` with `ground`.
    pub grounded: bool = true
}

/// One camera in the mix that a timeline asks for.
@derive(Eq, Show, sack.Dump)
pub struct Turn {
    /// The `name` of the camera.
    pub cam: str
    /// How much of the picture it takes from the ones before it. 1 takes all.
    pub weight: f32 = 1.0
}

/// What a timeline asks of the cameras. While it holds turns, priorities do not count.
@derive(sack.Dump)
pub struct Script {
    pub turns: Vec<Turn> = []
    /// Seconds from the game's camera to the first turn.
    pub enter: f32 = 0.0
    /// Seconds back to the game's camera, once `turns` is empty.
    pub leave: f32 = 1.0
    /// Names in `turns` that no camera has. Look here when a shot does not show.
    pub missing: Vec<str> = []
    /// Those of them that were missing in the step before too. A cutscene may spawn the camera it shows, which exists
    /// one step later, so only these are a mistake. Kept by the module.
    pub lost: Vec<str> = []
    pub absent: sack.Missing = sack.Missing.new()
    /// The cameras of the mix one step ago, and how far each one was turned from what is below it.
    /// Kept by the module.
    pub before: Vec<str> = []
    pub turned: Vec<f32> = []
}

/// The 2D picture.
@derive(Copy, sack.Dump)
pub struct Live2 {
    /// Lines pixel art up with the pixels of the screen.
    pub pixels: bool = false
    /// The camera that is live. `None` without cameras, and while a timeline runs.
    pub cam: Option<sack.Id> = .None
    pub scripted: bool = false
    /// The last step in which the picture is that of a film: see `HOLDS`.
    pub film: u64 = 0
    /// The view without shakes, now and one step ago.
    pub base: View2 = View2 {}
    pub was: View2 = View2 {}
    pub change: Change2 = Change2 {}
    /// `base` one step ago, or now after a cut.
    pub calm: View2 = View2 {}
    /// The view on screen, now and one step ago.
    pub shown: View2 = View2 {}
    pub before: View2 = View2 {}
    /// Whether that one step was the last one of the engine.
    pub stepped: sack.Stepped = sack.Stepped.new()
    pub any: bool = false
}

/// The 3D picture.
@derive(Copy, sack.Dump)
pub struct Live3 {
    /// The camera that is live. `None` without cameras, and while a timeline runs.
    pub cam: Option<sack.Id> = .None
    pub scripted: bool = false
    /// The last step in which the picture is that of a film: see `HOLDS`.
    pub film: u64 = 0
    /// The view as if there were no walls, now and one step ago.
    pub open: View3 = View3 {}
    pub open_was: View3 = View3 {}
    pub change: Change3 = Change3 {}
    /// How much walls count. Tripods and rails stand where they are put, but on the way to one and
    /// back a camera keeps out of walls.
    pub firm: f32 = 0.0
    /// The change goes to another subject, so its way may lead through walls.
    pub through: bool = false
    /// The change began where a wall hides the subject. There is no clean way, so the next step cuts.
    pub blocked: bool = false
    pub radius: f32 = 0.25
    pub boom: Boom = Boom {}
    /// True in a step in which the picture cut.
    pub cut: bool = false
    /// The view between the walls and without shakes, now, and one step ago or now after a cut.
    pub base: View3 = View3 {}
    pub calm: View3 = View3 {}
    /// The view on screen, now and one step ago.
    pub shown: View3 = View3 {}
    pub before: View3 = View3 {}
    /// Whether that one step was the last one of the engine.
    pub stepped: sack.Stepped = sack.Stepped.new()
    pub any: bool = false
}

/// Everything this module stores. A game puts one in its world: `pub cine: cine.Part = cine.Part {}`.
@derive(sack.Part)
pub struct Part {
    pub subject: sack.Store<Subject> = sack.Store.new()
    pub cam2: sack.Store<Cam2> = sack.Store.new()
    pub cam3: sack.Store<Cam3> = sack.Store.new()
    pub live2: Live2 = Live2 {}
    pub live3: Live3 = Live3 {}
    pub feel: Feel = Feel {}
    pub sight: Sight = Sight {}
    pub rails: Rails = Rails {}
    pub script: Script = Script {}
}

/// This module's systems.
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}

/// Moves every 2D camera and picks the one that is live.
pub fn film2(mut cx: sack.Ctx, mut cam2: sack.Store<Cam2>, mut live2: Live2, mut script: Script, mut feel: Feel, subject: sack.Store<Subject>, transform: sack.Store<sack.Transform2>)

/// Moves every 3D camera, picks the one that is live, changes between cameras, and writes down what
/// to ask about walls.
pub fn film3(mut cx: sack.Ctx, mut cam3: sack.Store<Cam3>, mut live3: Live3, mut sight: Sight, mut script: Script, rails: Rails, subject: sack.Store<Subject>, transform: sack.Store<sack.Transform3>)

/// Takes the answers about walls, and puts shakes on top.
pub fn settle3(mut live3: Live3, mut sight: Sight, mut feel: Feel, time: sack.Time)

/// Hands the live 2D view to the engine. Call it from `late_update`.
///
/// **A film borrows `cx.camera` for each picture.** `draw` finds the view of the film there, and every other hook the camera of the game, which
/// goes on. So what the game says of its camera during a film counts, and the picture after the film is where the game would be without it.
/// `cx.seen_camera()` is the view of the film meanwhile. A `Cam2` of the game's own that is on stands in `cx.camera` for good.
///
/// Shakes and kicks lie on top of it as `camera.nudge`, so the pointer and the game see a camera that stands still, and somebody who
/// wishes less motion sees it too.
pub fn show2(live2: Live2, mut views: sack.Views, time: sack.Time)

/// Shows the 3D picture through the live view, without shakes and kicks for somebody who wishes less motion. Call it from `draw`. It
/// takes the place of `sack.look_through`. In a game that looks through a `sack.Camera3` of its own, and has a camera of `cine` for films alone,
/// call it after `sack.look_through`: it changes nothing while no film runs.
pub fn show3(live3: Live3, mut scene: sack.Scene, time: sack.Time)

/// Fades the meshes that stand between the camera and its subject, through the alpha of their colour.
pub fn fade_meshes(mut cx: sack.Ctx, mut mesh: sack.Store<sack.Mesh>, sight: Sight)

/// Runs the cameras of a 2D game for one step. Call it from `fixed_update`, after what moves things.
pub fn step2(mut part: Part, transform: sack.Store<sack.Transform2>, mut cx: sack.Ctx)

/// Runs the cameras of a 3D game without walls for one step. Call it from `fixed_update`, after what
/// moves things.
pub fn step3(mut part: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)

/// The first half of `step3`, for a game with walls. It leaves questions in `cine.Sight`. The game
/// answers them in a system of its own, and the second half takes the answers:
///
/// ```blood
/// cine.aim3(mut w.cine, w.transform, mut cx)
/// System_for_see(mut w, mut cx)
/// cine.System_for_settle3(mut w.cine, mut cx)
///
/// @derive(System)
/// fn see(mut sight: cine.Sight, walls: Walls) { sight.answer { ask => cine.Answer.wall(walls.cast(ask.from, ask.way())) } }
/// ```
///
/// With `phys3` a ball finds the walls, and a mask leaves out the hero, in whom it begins:
///
/// ```blood
/// @derive(System)
/// fn see(mut sight: cine.Sight, space: phys3.Space) {
/// sight.answer { ask =>
/// let hit = space.cast(phys3.Shape.ball(ask.radius), phys3.Pose.at(ask.from), ask.to, phys3.Filter { mask: LEVEL })
/// if hit is .Some(h) { cine.Answer.ball(h.distance, ask) } else { cine.Answer.open() }
/// }
/// }
/// ```
pub fn aim3(mut part: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)
```

## `blend.blood`: Changes from one camera to another that keep the velocity of the picture

```blood
/// A difference that fades away.
@derive(Copy, Eq, sack.Dump)
pub struct Fading {
    pub from: f32 = 0.0
    /// How fast it changed at the start, a second.
    pub speed: f32 = 0.0
}

/// What is left of it `age` seconds after the start of a change that lasts `length` seconds.
pub fn Fading.at(f: Fading, age: f32, length: f32) -> f32

/// Eases from 0 to 1 with no speed and no pull at either end.
pub fn ease(t: f32) -> f32

/// A change of 2D camera that is under way.
@derive(Copy, Eq, sack.Dump)
pub struct Change2 {
    pub age: f32 = 0.0
    pub length: f32 = 0.0
    pub x: Fading = Fading {}
    pub y: Fading = Fading {}
    pub zoom: Fading = Fading {}
    pub roll: Fading = Fading {}
}

/// Starts a change that lasts `length` seconds. `was` and `old` are the last two views on screen, and
/// `before` and `new` are the views of the new camera at the same two moments, `dt` seconds apart.
pub fn Change2.start(was: View2, old: View2, before: View2, new: View2, length: f32, dt: f32) -> Change2
pub fn Change2.running(c: Change2) -> bool

/// The view on screen, from the view of the new camera.
pub fn Change2.over(c: Change2, v: View2) -> View2

/// A change of 3D camera that is under way.
@derive(Copy, Eq, sack.Dump)
pub struct Change3 {
    pub age: f32 = 0.0
    pub length: f32 = 0.0
    pub x: Fading = Fading {}
    pub y: Fading = Fading {}
    pub z: Fading = Fading {}
    pub yaw: Fading = Fading {}
    pub pitch: Fading = Fading {}
    pub distance: Fading = Fading {}
    pub roll: Fading = Fading {}
    pub fov: Fading = Fading {}
    pub focus_x: Fading = Fading {}
    pub focus_y: Fading = Fading {}
    pub focus_z: Fading = Fading {}
}

/// `Change2.start` in 3D.
pub fn Change3.start(was: View3, old: View3, before: View3, new: View3, length: f32, dt: f32) -> Change3
pub fn Change3.running(c: Change3) -> bool

/// The view on screen, from the view of the new camera.
pub fn Change3.over(c: Change3, v: View3) -> View3
```

## `cue.blood`: Cues: what a timeline starts at a time

```blood
/// What a timeline can start. Derive it for an enum whose fields are numbers, text, `bool` or vectors.
@deriver(cine.derive_cue)
pub trait Cue {
    /// The cue with this name, its fields taken from `words`. `None` when no cue has the name.
    fn read(name: str, mut words: Words) -> Option<Self>
    /// Writes the cue as text that `read` understands.
    fn write(x: Self, mut out: str)
    /// Every cue with its fields: `Say who= line=`.
    fn choices(probe: Option<Self>) -> Vec<str>
}

/// A field of a cue that a timeline's text can hold.
pub trait Field {
    fn take(mut words: Words, key: str) -> Self
    fn put(x: Self, mut out: str)
}

/// The fields on one line of text. `Field` takes them out, and what goes wrong is written down.
pub struct Words {
    /// The first thing that was wrong.
    pub trouble: Option<str> = .None
    // private state
}

/// The text of `key`, or a note that it is missing.
pub fn Words.find(mut w: Words, key: str) -> Option<str>
pub fn derive_cue(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `feel.blood`: What a camera does on top of its view: shakes, recoil and changes of the field of view

```blood
/// The most a shake moves the picture, at full trauma.
@derive(Copy, Eq, sack.Dump)
pub struct Reach {
    /// Degrees up, down, left and right, in 3D.
    pub turn: f32 = 3.0
    /// Degrees of roll, in 2D and in 3D.
    pub roll: f32 = 2.0
    /// World units, in 3D. Keep it below the camera's `radius`, or a shake reaches into walls.
    pub place: f32 = 0.08
    /// Shares of the picture's height, in 2D.
    pub slide: f32 = 0.03
}

/// The shake and the kicks. A game has one, in `cine.Part`.
@derive(Copy, Eq, sack.Dump)
pub struct Feel {
    /// How much of it the game wants, from 0 for none to 1 for all of it. What the player wishes counts besides.
    pub strength: f32 = 1.0
    /// From 0 to 1. `shake` adds to it.
    pub trauma: f32 = 0.0
    /// Trauma that drains in a second.
    pub calm: f32 = 1.2
    /// How fast it shakes, in swings a second.
    pub pace: f32 = 12.0
    pub reach: Reach = Reach {}
    /// Seconds in which a kick springs back.
    pub spring: f32 = 0.16
    /// The kick now, in degrees in 3D and in hundredths of the picture's height in 2D.
    pub right: Glide = Glide {}
    pub up: Glide = Glide {}
    /// Degrees that the field of view is wider now. In 2D, percent that the zoom is smaller.
    pub wide: Glide = Glide {}
    /// Seconds of shaking so far.
    pub clock: f32 = 0.0
}

/// Shakes the picture. 0.3 is a hit, 0.6 an explosion, and 1 is as much as there is.
pub fn Feel.shake(mut f: Feel, trauma: f32)

/// `shake` for something `away` units from the camera. Nothing is felt from `reach` units on.
pub fn Feel.shake_from(mut f: Feel, trauma: f32, away: f32, reach: f32)

/// Kicks the picture `right` and `up`, and lets it spring back. In 3D these are degrees. In 2D they
/// are hundredths of the picture's height.
pub fn Feel.kick(mut f: Feel, right: f32, up: f32)

/// Widens the field of view by `degrees` and lets it spring back. Negative narrows it.
pub fn Feel.punch(mut f: Feel, degrees: f32)

/// Moves on by `dt` seconds.
pub fn Feel.advance(mut f: Feel, dt: f32)

/// The view with everything on top, for a 2D picture of `size` pixels.
pub fn Feel.over2(f: Feel, v: View2, size: math.Vec2) -> View2

/// The view with everything on top. The camera turns where it stands.
pub fn Feel.over3(f: Feel, v: View3) -> View3
```

## `flat.blood`: Cameras for 2D games

```blood
/// One thing for a 2D camera to look at.
@derive(Copy)
pub struct Seen2 {
    pub pos: math.Vec2
    /// The room it needs around it, in world units.
    pub radius: f32 = 0.0
    /// False while it jumps or falls. Only a camera with `ground` asks.
    pub grounded: bool = true
}

/// An upright box in the world.
@derive(Copy, Eq, Show, sack.Dump)
pub struct Area {
    pub left: f32
    pub bottom: f32
    pub right: f32
    pub top: f32
}

/// The area around `middle` that reaches `half` to each side.
pub fn Area.around(middle: math.Vec2, half: math.Vec2) -> Area

/// A 2D camera. It is a component on an entity of its own, and it films every `cine.Subject` of its
/// group. The camera with the highest `priority` that is `on` is live.
///
/// Sizes in the picture are shares of the way from its middle to its edge, so 0.2 is a fifth of the
/// way, whatever the screen.
@derive(sack.Component)
pub struct Cam2 {
    /// What a timeline calls it.
    pub name: str = ""
    pub on: bool = true
    /// The highest wins. Between equals the camera that is live stays live.
    pub priority: i32 = 0
    /// Seconds the picture takes to change to this camera. 0 cuts.
    pub blend: f32 = 0.6
    /// It films the subjects of this group.
    pub group: u32 = 0
    /// It films this one alone, when set.
    pub only: Option<sack.Id> = .None
    /// From the subject to the middle of the picture, in world units.
    pub offset: math.Vec2 = math.Vec2.ZERO
    /// Pixels per world unit. With several subjects, the closest it goes.
    pub zoom: f32 = 1.0
    /// How far it zooms out to show every subject. Whoever is too far from the others even for that is left out until they are nearer
    /// again. Of two the first one counts.
    pub zoom_least: f32 = 0.25
    /// Room around the outermost subjects, in world units.
    pub margin: f32 = 0.0
    /// The dead zone. The subject moves in it without moving the camera.
    pub zone: math.Vec2 = math.Vec2 { x: 0.12, y: 0.2 }
    /// The subject never leaves this part of the picture.
    pub limits: math.Vec2 = math.Vec2 { x: 0.75, y: 0.75 }
    /// Seconds the camera trails behind, sideways and up. 0 follows at once.
    pub lag: math.Vec2 = math.Vec2 { x: 0.18, y: 0.3 }
    /// Seconds it looks ahead of a moving subject.
    pub lead: math.Vec2 = math.Vec2 { x: 0.35, y: 0.0 }
    /// Seconds a change of zoom trails behind. It widens three times as fast, so nobody is cut off. It comes closer only after nobody has
    /// needed the room for a second, so the picture does not breathe when somebody jumps. `sack.Calm` is that rule.
    pub zoom_lag: f32 = 0.5
    /// Platform snapping: it keeps its height while the subject jumps, and moves when it lands.
    pub ground: bool = false
    /// It never shows what is outside, if the view fits in. Change it when the hero changes rooms.
    pub room: Option<Area> = .None
    /// Kept by the module.
    pub state: State2 = State2 {}
}

/// What a `Cam2` remembers between steps. The module keeps it.
@derive(Copy, Eq, sack.Dump)
pub struct State2 {
    pub view: View2 = View2 {}
    /// The view one step ago.
    pub was: View2 = View2 {}
    /// False until the first step, and after `cut`.
    pub ready: bool = false
    /// True in a step in which it jumped and did not glide.
    pub jumped: bool = false
    pub count: u64 = 0
    /// The middle of the subjects.
    pub middle: math.Vec2 = math.Vec2.ZERO
    /// Moves only when the subject pushes the dead zone.
    pub anchor: math.Vec2 = math.Vec2.ZERO
    /// Trails the anchor. Its speed says where to look ahead.
    pub trail: Glide2 = Glide2 {}
    pub pos: Glide2 = Glide2 {}
    /// The logarithm of the zoom.
    pub zoom: Glide = Glide {}
    /// How high the picture is going to be, in world units.
    pub calm: sack.Calm = sack.Calm {}
    /// Somebody is left out.
    pub few: bool = false
    pub roomy: bool = false
    pub low: Glide2 = Glide2 {}
    pub high: Glide2 = Glide2 {}
}

/// Goes straight to its subject in the next step, without a glide. For a respawn or a teleport.
pub fn Cam2.cut(mut c: Cam2)

/// Moves on by `dt` seconds. It needs no world: `size` is the picture in pixels.
pub fn Cam2.advance(mut c: Cam2, seen: [Seen2], size: math.Vec2, dt: f32)
```

## `path.blood`: Curves through space, measured by the way along them

```blood
/// A place on a path.
@derive(Copy, Eq)
pub struct Spot {
    pub pos: math.Vec3
    /// The way the path goes, of length 1.
    pub ahead: math.Vec3
    /// Square to `ahead`. It turns no more than the path makes it, so nothing that rides along twists.
    pub up: math.Vec3
}

/// A curve through space. Make one with `Path.through` or `Path.bezier`.
@derive(sack.Saved)
pub struct Path {
    // private state
}

/// How a path is made.
@derive(Copy)
pub struct PathOptions {
    /// Goes back to the first point at the end.
    pub closed: bool = false
}

/// A smooth curve through every point: a centripetal Catmull-Rom spline, which makes no loops of its
/// own. One point, or none, gives a path of length 0.
pub fn Path.through(points: [math.Vec3], how: PathOptions = PathOptions {}) -> Path

/// A chain of cubic Bezier curves: a point, two handles, a point, two handles, a point and so on. What
/// does not fill a whole curve at the end is left out.
pub fn Path.bezier(points: [math.Vec3]) -> Path

/// How long the path is.
pub fn Path.length(p: Path) -> f32
pub fn Path.is_closed(p: Path) -> bool

/// The place `along` units from the start. A closed path goes round and round. An open one stops at
/// its ends.
pub fn Path.at(p: Path, along: f32) -> Spot

/// How far along the path the place nearest to `to` is.
pub fn Path.nearest(p: Path, to: math.Vec3) -> f32
```

## `script.blood`: The text form of a timeline

```blood
/// One thing that is wrong in a timeline's text.
@derive(Eq, Show)
pub struct Problem {
    /// Counted from 1.
    pub line: u64
    pub why: str
}

/// Everything that is wrong in a timeline's text, from top to bottom.
@derive(Eq)
pub struct Problems { pub all: Vec<Problem> }

/// One line for each problem: `line 7: there is no "shoot". Did you mean "shot"?`
pub fn Problems.text(p: Problems) -> str

/// Reads a timeline from its text. Text from anywhere is safe to read. When something is wrong, it
/// says everything that is, each with its line.
pub fn Timeline.parse<C: Cue>(text: str) -> Timeline<C> fails { Problems }

/// Writes a timeline as text that `Timeline.parse` reads back.
pub fn Timeline.to_text<C: Cue>(t: Timeline<C>) -> str

/// The cameras a timeline names that are not in `names`, for a test of the game's own cutscenes.
pub fn Timeline.unknown_cameras<C>(t: Timeline<C>, names: Vec<str>) -> Vec<str>
```

## `smooth.blood`: Smoothing that gives the same result at any frame rate

```blood
/// A number that glides after a goal without overshooting a goal that stands still.
@derive(Copy, Eq, Show, sack.Dump)
pub struct Glide {
    pub at: f32 = 0.0
    /// Units a second.
    pub speed: f32 = 0.0
    /// The goal at the end of the last step.
    pub goal: f32 = 0.0
}

/// At rest on `x`.
pub fn Glide.rest(x: f32) -> Glide

/// Moves on by `dt` seconds towards `goal`. Behind a goal that moves evenly it ends up `lag` seconds
/// late. A `lag` of 0 follows exactly.
pub fn Glide.follow(mut g: Glide, goal: f32, lag: f32, dt: f32)

/// Moves everything by `by` at once, so a teleport or a wrapped world does not show.
pub fn Glide.shift(mut g: Glide, by: f32)

/// A `Glide` in the plane.
@derive(Copy, Eq, sack.Dump)
pub struct Glide2 {
    pub x: Glide = Glide {}
    pub y: Glide = Glide {}
}

pub fn Glide2.rest(p: math.Vec2) -> Glide2
pub fn Glide2.at(g: Glide2) -> math.Vec2
pub fn Glide2.speed(g: Glide2) -> math.Vec2

/// `Glide.follow` with a lag for each axis.
pub fn Glide2.follow(mut g: Glide2, goal: math.Vec2, lag: math.Vec2, dt: f32)

/// A `Glide` in space.
@derive(Copy, Eq, sack.Dump)
pub struct Glide3 {
    pub x: Glide = Glide {}
    pub y: Glide = Glide {}
    pub z: Glide = Glide {}
}

pub fn Glide3.rest(p: math.Vec3) -> Glide3
pub fn Glide3.at(g: Glide3) -> math.Vec3
pub fn Glide3.speed(g: Glide3) -> math.Vec3

/// `Glide.follow` with a lag for each axis.
pub fn Glide3.follow(mut g: Glide3, goal: math.Vec3, lag: math.Vec3, dt: f32)
```

## `solid.blood`: Cameras for 3D games: behind the hero, around it, through its eyes, on a tripod, on a rail, and framing a group

```blood
/// One thing for a 3D camera to look at.
@derive(Copy)
pub struct Seen3 {
    pub pos: math.Vec3
    /// The room it needs around it, in world units.
    pub radius: f32 = 0.0
    /// The way it faces: radians about the up axis, 0 along `-Z`.
    pub yaw: f32 = 0.0
}

/// Names one path of `Rails`.
@derive(Copy, Eq, Show, sack.Dump)
pub struct RailId { pub index: u32 = 0 }

/// The paths that cameras ride on.
@derive(sack.Saved)
pub struct Rails {
    // private state
}

/// Keeps a path for as long as the game runs.
pub fn Rails.add(mut r: Rails, move path: Path) -> RailId

/// The path that `id` names, or `None` when there is none.
pub fn Rails.get(r: Rails, id: RailId) -> Option<view Path>

/// How a 3D camera is placed.
@derive(Copy, Eq, sack.Saved)
pub enum Way {
    /// Behind the subject at a distance, moved to the side by `shoulder` (right, up). It swings behind
    /// a moving subject within about `behind` seconds. With 0 only the game turns it.
    Follow { distance: f32, shoulder: math.Vec2, behind: f32 }
    /// At the subject itself, looking where `yaw` and `pitch` point.
    Eyes
    /// It stands at a place and turns to the subject.
    Tripod { at: math.Vec3 }
    /// It rides on a path at the place nearest to the subject, plus `ahead` units, and turns to it.
    Rail { rail: RailId, ahead: f32 }
    /// It rides on a path, `along` units from its start, and turns to the subject.
    Dolly { rail: RailId, along: f32 }
    /// It looks along `yaw` and `pitch` and backs away until every subject is in the picture. Whoever is too far from the others even
    /// at `most` is left out until they are nearer again. It comes closer only after nobody has needed the room for a second.
    Group { least: f32, most: f32 }
}

/// A 3D camera. It is a component on an entity of its own, and it films every `cine.Subject` of its
/// group. The camera with the highest `priority` that is `on` is live.
///
/// Make one with `Cam3.follow`, `Cam3.orbit`, `Cam3.eyes`, `Cam3.tripod`, `Cam3.rail`, `Cam3.dolly` or
/// `Cam3.framing`, and change its fields as needed. Places in the picture run from -1 to 1.
@derive(sack.Component)
pub struct Cam3 {
    /// What a timeline calls it.
    pub name: str = ""
    pub on: bool = true
    /// The highest wins. Between equals the camera that is live stays live.
    pub priority: i32 = 0
    /// Seconds the picture takes to change to this camera. 0 cuts. It also cuts when a wall hides the
    /// subject from the camera before, because the way would lead through the wall.
    pub blend: f32 = 0.8
    /// It films the subjects of this group.
    pub group: u32 = 0
    /// It films this one alone, when set.
    pub only: Option<sack.Id> = .None
    pub way: Way = Way.Follow { distance: 4.0, shoulder: math.Vec2 { x: 0.0, y: 0.0 }, behind: 0.0 }
    /// Radians. `turn` changes them within `lowest` and `highest`.
    pub yaw: f32 = 0.0
    pub pitch: f32 = -0.25
    pub lowest: f32 = -1.2
    pub highest: f32 = 1.0
    /// Vertical field of view in degrees.
    pub fov: f32 = 60.0
    /// From the place of the subject to the point the camera cares about, such as its head.
    pub offset: math.Vec3 = math.Vec3 { x: 0.0, y: 1.5, z: 0.0 }
    /// Seconds its place trails behind, sideways and up.
    pub lag: math.Vec2 = math.Vec2 { x: 0.12, y: 0.22 }
    /// Seconds its angles trail behind.
    pub turn_lag: f32 = 0.1
    /// Seconds it looks ahead of a moving subject.
    pub lead: f32 = 0.0
    /// Where a tripod or a rail camera puts the subject in the picture.
    pub screen: math.Vec2 = math.Vec2.ZERO
    /// Around `screen`, the subject moves this far without turning a tripod or a rail camera.
    pub zone: math.Vec2 = math.Vec2 { x: 0.08, y: 0.08 }
    /// The subject never leaves this part of the picture.
    pub limits: math.Vec2 = math.Vec2 { x: 0.8, y: 0.8 }
    /// Comes closer when a wall is in the way. The game says what is, through `Sight`. See `aim3`.
    pub solid: bool = true
    /// The room the camera needs around itself.
    pub radius: f32 = 0.25
    /// Kept by the module.
    pub state: State3 = State3 {}
}

/// Behind the subject, over its right shoulder. It swings behind a subject that moves, in about 1.2 seconds. With `orbit` only the
/// player turns the camera.
///
/// It begins behind the subject, and a subject faces along `+Z`. For a level that goes another way turn the subject there before the
/// first step: `transform.look_at(goal)`.
pub fn Cam3.follow(distance: f32 = 4.0) -> Cam3

/// Around the subject, and never by itself: only `cam.turn(right, up)` turns it, with what the mouse or the stick says. For a game in
/// which the player looks around. It begins behind the subject, as `follow` does.
pub fn Cam3.orbit(distance: f32 = 5.0) -> Cam3

/// Through the eyes of the subject. Nothing trails behind, so aiming feels direct.
pub fn Cam3.eyes() -> Cam3

/// Stands at a place and turns to the subject.
pub fn Cam3.tripod(at: math.Vec3) -> Cam3

/// Rides on a path beside the subject.
pub fn Cam3.rail(rail: RailId) -> Cam3

/// Rides on a path to where the game puts it.
pub fn Cam3.dolly(rail: RailId, along: f32) -> Cam3

/// Frames all of its subjects, from `least` to `most` units away.
pub fn Cam3.framing(least: f32 = 4.0, most: f32 = 40.0) -> Cam3

/// Turns the camera by radians to the right and up, as a stick or a pointer asks.
pub fn Cam3.turn(mut c: Cam3, right: f32, up: f32)

/// What a `Cam3` remembers between steps. The module keeps it.
@derive(Copy, Eq, sack.Dump)
pub struct State3 {
    pub view: View3 = View3 {}
    /// The view one step ago.
    pub was: View3 = View3 {}
    /// False until the first step, and after `cut`.
    pub ready: bool = false
    /// True in a step in which it jumped and did not glide.
    pub jumped: bool = false
    pub count: u64 = 0
    /// The middle of the subjects, with the offset.
    pub focus: math.Vec3 = math.Vec3.ZERO
    /// Trails the focus. Its speed says where to look ahead.
    pub trail: Glide3 = Glide3 {}
    pub place: Glide3 = Glide3 {}
    pub yaw: Glide = Glide {}
    pub pitch: Glide = Glide {}
    /// The logarithm of the distance, or the way along a rail.
    pub reach: Glide = Glide {}
    /// How far away from a group it is going to be, and whether somebody is left out.
    pub calm: sack.Calm = sack.Calm {}
    pub few: bool = false
    /// Where a group rests in the picture. It moves only when somebody would be cut off, or stands too far from its middle.
    pub rest: math.Vec3 = math.Vec3.ZERO
    /// Where a tripod or a rail camera wants to point.
    pub aim: math.Vec2 = math.Vec2.ZERO
}

/// Goes straight to its subject in the next step, without a glide. For a respawn or a teleport.
pub fn Cam3.cut(mut c: Cam3)

/// Moves on by `dt` seconds, as if there were no walls. It needs no world: `aspect` is the width of the
/// picture over its height.
pub fn Cam3.advance(mut c: Cam3, seen: [Seen3], rails: Rails, aspect: f32, dt: f32)
```

## `timeline.blood`: Cutscenes as plain data: which camera is live when, numbers and places that change over time, cues that the game acts on, and moments that wait for the player

```blood
/// From `at` on, the camera named `cam` is live.
@derive(Eq, Show)
pub struct Shot {
    pub at: f32
    /// The `name` of a `Cam2` or a `Cam3`.
    pub cam: str
    /// Seconds the picture takes to change to it. 0 cuts.
    pub blend: f32 = 0.0
}

/// How a curve gets to a key from the one before.
@derive(Copy, Eq, Show)
pub enum Ease { Hold, Line, Smooth, Spline }

/// The value of a curve at one time.
@derive(Copy, Eq)
pub struct Key {
    pub at: f32
    /// A number is in `x`.
    pub value: math.Vec3
    pub ease: Ease = Ease.Line
}

/// A number or a place that changes over time. The game reads it by its name.
@derive(Eq)
pub struct Curve {
    pub name: str
    /// Three numbers, and not one.
    pub wide: bool = false
    pub keys: Vec<Key> = []
}

/// The value at a time. Before the first key it is the first, and after the last key the last.
pub fn Curve.at(c: Curve, t: f32) -> math.Vec3

/// A cue at a time.
pub struct CueAt<C> {
    pub at: f32
    pub what: C
    /// Seconds it goes on, for `Player.active`.
    pub lasts: f32 = 0.0
    /// It is also handed out when the player skips the timeline. For what must happen, such as a door
    /// that opens.
    pub always: bool = false
}

/// A moment at which the timeline stands still until the game calls `Player.answer`.
@derive(Eq, Show)
pub struct Wait {
    pub at: f32
    pub name: str
}

/// A cutscene. Write it as text and read it with `Timeline.parse`, or build it here.
pub struct Timeline<C> {
    pub name: str = ""
    /// Seconds. 0 means until the last thing in it has ended.
    pub length: f32 = 0.0
    /// Seconds in which the picture goes back to the game's own camera.
    pub leave: f32 = 1.0
    pub shots: Vec<Shot> = []
    pub curves: Vec<Curve> = []
    pub cues: Vec<CueAt<C>> = []
    pub waits: Vec<Wait> = []
}

/// How long it is, in seconds.
pub fn Timeline.seconds<C>(t: Timeline<C>) -> f32

/// Plays a timeline. A game keeps one in its world as a resource: `pub scene: cine.Player<Cue>`.
pub struct Player<C> {
    pub timeline: Timeline<C>
    // private state
}

/// A player that has not started. What is out of order in the timeline is put in order.
pub fn Player.new<C>(move timeline: Timeline<C>) -> Player<C>

/// Starts from the beginning.
pub fn Player.play<C>(mut p: Player<C>)

/// Stands still until `resume`.
pub fn Player.pause<C>(mut p: Player<C>)
pub fn Player.resume<C>(mut p: Player<C>)

/// Ends at once, and hands out nothing more.
pub fn Player.stop<C>(mut p: Player<C>)

/// Ends at once as if it had played: the cues marked `always` that were still to come are handed out.
pub fn Player.skip<C>(mut p: Player<C>)

/// Goes to a time, forwards or backwards. The state is then the one that playing to it gives. The cues
/// in between are not handed out. `active` says which ones are going on.
///
/// This holds for the timeline. A camera that trails behind a moving subject, or that a wall holds
/// close, remembers the last second, and settles to the same picture within about two seconds. To get the
/// whole game as it was, seek in a recorded run with the package `replay`.
pub fn Player.scrub<C>(mut p: Player<C>, seconds: f32)

/// Goes on past the wait with this name. Says whether it was waiting for it.
pub fn Player.answer<C>(mut p: Player<C>, name: str) -> bool

/// Moves on by one fixed step. Call it once in `fixed_update`.
pub fn Player.advance<C>(mut p: Player<C>)

/// The cues that came up since the last call, in order. The game acts on them.
pub fn Player.drain<C: std.Clone>(mut p: Player<C>) -> Vec<C>

/// True from `play` until the end, also while it is paused or waits.
pub fn Player.playing<C>(p: Player<C>) -> bool

/// Seconds since the start.
pub fn Player.time<C>(p: Player<C>) -> f32

/// The name of the wait it stands at, if it does.
pub fn Player.waiting<C>(p: Player<C>) -> Option<str>

/// The number curve with this name, now. `None` when there is none, or when it holds places.
pub fn Player.number<C>(p: Player<C>, name: str) -> Option<f32>

/// The curve of places with this name, now.
pub fn Player.vector<C>(p: Player<C>, name: str) -> Option<math.Vec3>

/// A cue that is going on.
@derive(Copy, Eq, Show)
pub struct Going {
    /// Its place in `player.timeline.cues`.
    pub cue: u64
    /// Seconds since it came up.
    pub age: f32
}

/// The cues that are going on now, for a game that sets its state after a `scrub`.
pub fn Player.active<C>(p: Player<C>) -> Vec<Going>

/// The cameras in the mix now, each on top of the ones before it.
pub fn Player.turns<C>(p: Player<C>) -> Vec<Turn>

/// Tells the cameras what to show. Call it each step, before `cine.step2` or `cine.step3`:
/// `w.scene.direct(mut w.cine.script)`.
pub fn Player.direct<C>(p: Player<C>, mut script: Script)
```

## `trouble.blood`: What is wrong with the cameras

```blood
/// What no game wants, in a camera or in the timeline, one line each and at most 32. Empty in a game without
/// mistakes. `step2` and `step3` pass them on to `cx.problems`, so the terminal and a test show them without
/// being asked. They go away with the mistake, so there is nothing to clear. A camera that a cutscene spawns is
/// not there in its first step, and that is no mistake.
pub fn Part.problems(p: Part) -> Vec<str>

/// Everything that is wrong with the 2D cameras, with what to do about it. Empty when all is well. Call
/// it after a frame.
pub fn trouble2(part: Part, transform: sack.Store<sack.Transform2>, cx: sack.Ctx) -> Vec<str>

/// Everything that is wrong with the 3D cameras, with what to do about it. `scene` is the picture of
/// the last frame.
pub fn trouble3(part: Part, transform: sack.Store<sack.Transform3>, scene: sack.Scene) -> Vec<str>
```

## `view.blood`: What a camera sees: plain values that can be mixed, moved and drawn from

```blood
/// A 2D view.
@derive(Copy, Eq, sack.Dump)
pub struct View2 {
    /// The middle of the picture.
    pub pos: math.Vec2 = math.Vec2.ZERO
    /// Pixels per world unit.
    pub zoom: f32 = 1.0
    /// Radians, anticlockwise.
    pub roll: f32 = 0.0
}

/// Between two views. `t` 0 is `a` and 1 is `b`. The zoom changes by equal factors in equal times.
pub fn View2.mix(a: View2, b: View2, t: f32) -> View2

/// Half of what the view shows, in world units, for a picture of `size` pixels.
pub fn View2.half(v: View2, size: math.Vec2) -> math.Vec2

/// Where a point is in the picture: 0, 0 is the middle, and 1 is the right or the top edge.
pub fn View2.screen(v: View2, p: math.Vec2, size: math.Vec2) -> math.Vec2

/// The view moved to where picture and pixels line up, for pixel art. The zoom becomes a whole number.
pub fn View2.on_pixels(v: View2, size: math.Vec2) -> View2

/// A 3D view. It is a point to look at and a place around it, so that mixing two views of one thing
/// moves around the thing and never through it.
@derive(Copy, Eq, sack.Dump)
pub struct View3 {
    /// The point in the middle of the picture.
    pub look: math.Vec3 = math.Vec3.ZERO
    /// Radians about the up axis. 0 looks along `-Z`, and more turns left.
    pub yaw: f32 = 0.0
    /// Radians. More looks up.
    pub pitch: f32 = 0.0
    /// From the camera to `look`. Always above 0.
    pub distance: f32 = 5.0
    /// Radians, anticlockwise as the player sees the camera turn.
    pub roll: f32 = 0.0
    /// Vertical field of view in degrees.
    pub fov: f32 = 60.0
    /// The point that walls must not hide, such as the head of the hero.
    pub focus: math.Vec3 = math.Vec3.ZERO
}

/// The steepest a camera looks up or down, just short of straight, so that "up" stays defined.
pub const STEEPEST: f32 = 1.55

/// The angle in `[-PI, PI)` that points the same way.
pub fn wrap(radians: f32) -> f32

/// The way a camera with these angles looks.
pub fn ahead_of(yaw: f32, pitch: f32) -> math.Vec3

/// The yaw and the pitch that look along `d`. A `d` of zero looks along `-Z`.
pub fn angles_of(d: math.Vec3) -> (f32, f32)

/// A view from one point to another.
pub fn View3.between(from: math.Vec3, look: math.Vec3, fov: f32 = 60.0) -> View3
pub fn View3.ahead(v: View3) -> math.Vec3

/// The way that is right in the picture, without the roll.
pub fn View3.right(v: View3) -> math.Vec3

/// The way that is up in the picture, without the roll.
pub fn View3.up(v: View3) -> math.Vec3

/// Where the camera is.
pub fn View3.pos(v: View3) -> math.Vec3

/// How the camera is turned, as the rotation of a thing that faces where the camera looks. Ears that hear what the camera
/// sees get it.
pub fn View3.rotation(v: View3) -> math.Quat

/// Between two views. `t` 0 is `a` and 1 is `b`.
pub fn View3.mix(a: View3, b: View3, t: f32) -> View3

/// `View3.mix` that goes on past both ends: 2 is where the view is after another step like the one
/// from `a` to `b`, and -1 is where it was before.
pub fn View3.onward(a: View3, b: View3, t: f32) -> View3

/// How far the picture reaches to the right and up at distance 1.
pub fn reach_of(fov: f32, aspect: f32) -> math.Vec2

/// Where a point is in the picture: 0, 0 is the middle, and 1 is the right or the top edge. `None`
/// when it is behind the camera. The roll is left out.
pub fn View3.screen(v: View3, p: math.Vec3, aspect: f32) -> Option<math.Vec2>

/// The yaw and the pitch that put something in direction `d` at `screen` in the picture.
pub fn aim_at(d: math.Vec3, screen: math.Vec2, fov: f32, aspect: f32) -> (f32, f32)
```

## `walls.blood`: Walls between the camera and its subject

```blood
/// A question for the game: how far is it from `from` towards `to` to the first wall? The answer goes to the wall itself. The module
/// then keeps the camera `radius` away from there.
@derive(Copy, sack.Saved)
pub struct Ask {
    pub from: math.Vec3
    pub to: math.Vec3
    /// The room that the camera needs around itself. A game that casts a ball of this size answers with `Answer.ball`, and one that
    /// casts a ray with `Answer.wall`.
    pub radius: f32
    /// Its place in the fan. 0 is the straight line to the camera.
    pub ray: u32
}

pub fn Ask.length(a: Ask) -> f32

/// The way it goes, of length 1.
pub fn Ask.way(a: Ask) -> math.Vec3

/// What the game says about one `Ask`.
pub struct Answer {
    /// The distance from `from` to the first thing a camera cannot be in. Anything longer than the ray
    /// means that it is clear.
    pub clear: f32 = 1.0e30
    /// Things in the way that the camera may look through. They fade while they are in the way.
    pub veils: Vec<sack.Id> = []
}

/// Nothing is in the way.
pub fn Answer.open() -> Answer

/// A wall is `away` units from the start, as a ray finds it.
pub fn Answer.wall(away: f32) -> Answer

/// A ball of the size `ask.radius` went `away` units and met a wall there: `cine.Answer.ball(hit.distance, ask)`. The middle of a ball
/// stops its radius before the wall.
pub fn Answer.ball(away: f32, ask: Ask) -> Answer

/// How much of one thing is shown.
@derive(Copy, Eq, sack.Dump, sack.Saved)
pub struct Fade {
    pub who: sack.Id
    /// From `Sight.faint` to 1.
    pub shown: f32
}

/// The questions of this step, the answers, and what fades.
@derive(sack.Saved)
pub struct Sight {
    pub asks: Vec<Ask> = []
    /// One for each ask: how far it is clear. The game fills it with `answer`.
    pub clear: Vec<f32> = []
    pub veils: Vec<sack.Id> = []
    pub fades: Vec<Fade> = []
    /// How much of a thing is left while the camera looks through it.
    pub faint: f32 = 0.25
}

/// Answers every ask with `look`, from a system of the game: `sight.answer { ask => cast(walls, ask) }`.
pub fn Sight.answer(mut s: Sight, look: Ask -> Answer)

/// How much of `e` to draw, from 0 to 1.
pub fn Sight.shown(s: Sight, e: sack.Id) -> f32

/// Moves every fade on by `dt` seconds.
pub fn Sight.advance(mut s: Sight, dt: f32)

/// Adds the rays between what a view looks at and its camera to `out`: the whole fan, or with
/// `whole` false only the straight line, which finds what has to fade. `was` is the view `dt` seconds
/// ago.
pub fn fan(v: View3, was: View3, radius: f32, whole: bool, dt: f32, mut out: Vec<Ask>)

/// How far out the camera is on its line from the subject.
@derive(Copy, Eq, sack.Dump)
pub struct Boom {
    /// The share of the way that walls leave.
    pub share: f32 = 1.0
    /// How fast it changes, a second.
    pub speed: f32 = 0.0
    /// Seconds since a wall was last in the way.
    pub cleared: f32 = 1.0
    /// False until the first step.
    pub ready: bool = false
}

/// The view, as close as walls ask for. `clear` holds the answers to `fan`, in order, and an empty one
/// means that there are no walls. `firm` is how much walls count, from 0 to 1.
pub fn Boom.hold(mut b: Boom, v: View3, clear: [f32], radius: f32, firm: f32, dt: f32) -> View3
```
