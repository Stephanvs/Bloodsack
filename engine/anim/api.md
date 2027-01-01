# API of `anim`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Animation for 2D and 3D games. The comment in [`package.blood`](package.blood) says how to begin. These are the 64 types and 165
functions of the package, in the namespace `anim`.

| File | What it holds |
|---|---|
| `rig` | A skeleton with the motions that can be played on it |
| `clip` | Keyed motion, and how to describe it |
| `player` | Playing motions, one after the other, with fades |
| `graph` | State machines as data |
| `matching` | Choosing a clip by pose and the wanted path |
| `module` | The component, the layers and the systems for a world |
| `sprite` | Sprite strips and sheets |
| `skeleton` | Joints, the rest pose, matrices and masks |
| `pose` | Transforms, matrices and poses |
| `blend` | Mixing poses, and blend spaces |
| `feet` | Feet that stay where they stand |
| `gait` | Finding the steps in a clip that has no marks |
| `ik` | Reaching with a limb, looking, and planting feet |
| `chain` | Reaching with a row of joints, and the limits of joints |
| `sway` | Bones that trail behind |
| `skin` | Skinning on the CPU |
| `travel` | The movement that a clip gives the character |
| `save` | Saving an animator and bringing it back |
| `problems` | Mix-ups in words, and joints by name |
| `tween` | Tweens and springs for single values |
| `inertia` | The fade that keeps velocities |

## `rig.blood`: A skeleton with the motions that can be played on it

```blood
/// Something a rig can play: one clip, or a blend space that mixes several. A rig hands them out when a
/// clip or a blend space is added, counting from 0, so a game may also write them as constants.
///
/// A motion that a rig handed out remembers the name of its clip and the joints of its rig. Another rig
/// plays it only when it has a clip of the same name in the same place, on the same joints. A constant
/// such as `Motion.Clip(0)` remembers nothing, so any rig with that many clips plays it. Ask
/// `Motion.place` for the plain number, because the number inside also holds what is remembered.
@derive(Copy, sack.Saved)
pub enum Motion { Clip(u32), Line(u32), Plane(u32) }

/// Which clip or blend space of the rig it is, counting from 0.
pub fn Motion.place(m: Motion) -> u32

/// The motion in words, such as `clip 3`.
pub fn Motion.label(m: Motion) -> str

/// A skeleton with its clips and blend spaces. Many characters share one rig, and it holds no state.
pub struct Rig {
    pub skeleton: Skeleton
    // private state
}

/// A rig without motions.
pub fn Rig.new(move skeleton: Skeleton) -> Rig

/// Adds a clip and returns the motion that plays it.
pub fn Rig.add(mut r: Rig, source: ClipSource) -> Motion fails { Error }

/// Adds a blend space along one number, such as the speed of walking and running. Each point is the
/// number at which its clip plays alone.
///
/// The clips play in step. When all of them loop and have marks of the same names in the same order, such
/// as `left down` and `right down`, they pass each of those marks together, wherever it is in each clip.
/// Without such marks, each clip is at the same part of its length, so their feet should touch the ground
/// at the same part.
pub fn Rig.add_line(mut r: Rig, points: [(f32, Motion)]) -> Motion fails { Error }

/// Adds a blend space over a plane, such as the direction and speed of walking. Each point is where its
/// clip plays alone. The points may lie anywhere, and no two may be the same.
pub fn Rig.add_plane(mut r: Rig, points: [(math.Vec2, Motion)]) -> Motion fails { Error }

/// The motion that plays the clip called `name`.
pub fn Rig.motion(r: Rig, name: str) -> Option<Motion>

/// The motion that plays the clip called `name`. The refusal lists the names that the rig has.
pub fn Rig.find(r: Rig, name: str) -> Motion fails { Error }

/// The clip in place `i`, which is below `Rig.len`. `Motion.place` and `Share.clip` give such a place.
pub fn Rig.clip(r: Rig, i: u32) -> view Clip

/// How many clips the rig has.
pub fn Rig.len(r: Rig) -> u64

/// Whether the rig can play `m`. `Rig.problem` says why not.
pub fn Rig.has(r: Rig, m: Motion) -> bool

/// Whether the rig has something in the place of `m`, and it is not what `m` was made for.
pub fn Rig.is_foreign(r: Rig, m: Motion) -> bool

/// Why the rig cannot play `m`, and what to do about it. `None` when it can.
pub fn Rig.problem(r: Rig, m: Motion) -> Option<str>

/// The clips that `m` mixes when it is steered to `at`. A line takes the X of `at`. A motion that the
/// rig does not have gives nothing.
pub fn Rig.shares(r: Rig, m: Motion, at: math.Vec2, mut out: Vec<Share>)
```

## `clip.blood`: Keyed motion, and how to describe it

```blood
/// What a track moves. The number is the joint.
@derive(Eq, Show)
pub enum Target { Pos(u32), Rotation(u32), Scale(u32), Value(str) }

/// The target in words, such as `the rotation of joint 3`.
pub fn Target.label(t: Target) -> str

/// What happens between two keys.
@derive(Copy, Eq, Show)
pub enum Curve {
    /// Holds each key until the next one.
    Step,
    /// A straight line, or for a rotation the shortest arc at constant speed.
    Linear,
    /// A curve through the keys. The slopes come from the keys beside each key.
    Smooth,
    /// A cubic whose slopes are given, in glTF's layout: for each key the slope before it, the key and
    /// the slope after it. Slopes are per second.
    Cubic,
}

/// The keys of one part of one joint, as flat numbers, the way glTF stores them. A position and a scale
/// have 3 numbers a key, a rotation has 4 (`x y z w`) and a value has 1.
pub struct Track {
    pub target: Target
    /// Seconds from the start of the clip, rising.
    pub times: Vec<f32>
    pub values: Vec<f32>
    pub curve: Curve = Curve.Linear
}

/// A track that moves `joint` through `keys`, each a time in seconds and a place.
pub fn pos_track(joint: u32, keys: [(f32, math.Vec3)], curve: Curve = Curve.Linear) -> Track

/// A track that scales `joint` through `keys`.
pub fn scale_track(joint: u32, keys: [(f32, math.Vec3)], curve: Curve = Curve.Linear) -> Track

/// A track that turns `joint` through `keys`.
pub fn rotation_track(joint: u32, keys: [(f32, math.Quat)], curve: Curve = Curve.Linear) -> Track

/// A track that changes the value called `name` through `keys`.
pub fn value_track(name: str, keys: [(f32, f32)], curve: Curve = Curve.Linear) -> Track

/// Something that happens at a moment of a clip, such as a footstep.
@derive(Eq, Show)
pub struct Mark {
    /// Seconds from the start of the clip.
    pub at: f32
    pub name: str
}

/// Which part of a joint's movement carries the whole character.
@derive(Copy, Eq, Show)
pub enum Carry {
    /// Across the ground, along X and Z, and the turn about Y. Height stays in the pose.
    Ground,
    /// Along X only, for a 2D game seen from the side.
    Side,
}

/// Takes the movement of `joint` out of the pose, so the game can move the character by it.
@derive(Copy, Eq, Show)
pub struct Travel {
    pub joint: u32
    pub carry: Carry = Carry.Ground
}

/// A clip as a game describes it, or as it converts one from a file.
pub struct ClipSource {
    pub name: str
    pub seconds: f32
    /// True when the clip starts again after its end. The seam is closed for you. A track that ends at
    /// another value than it starts with has the difference spread over the whole clip.
    pub loops: bool = false
    /// True for a clip that is added on top of another motion, such as breathing or a recoil. Every
    /// track then holds the difference from its first key.
    pub additive: bool = false
    pub tracks: Vec<Track> = []
    pub marks: Vec<Mark> = []
    pub travel: Option<Travel> = .None
}

/// A clip, checked against its skeleton and laid out to be sampled. It never changes.
pub struct Clip {
    pub name: str
    pub seconds: f32
    pub loops: bool
    pub additive: bool
    // private state
}

/// Checks `source` against `skeleton` and makes a clip of it.
pub fn Clip.build(source: ClipSource, skeleton: Skeleton) -> Clip fails { Error }

/// The moment of the clip at `seconds` after its start. A loop goes round, and a clip that plays once
/// stops at its ends.
pub fn Clip.wrap(c: Clip, seconds: f32) -> f32

/// Writes the pose `seconds` after the start of the clip into `out`.
pub fn Clip.sample(c: Clip, seconds: f32, mut out: Pose)

/// Adds the marks that are passed while the clip plays from `from` to `to`, both seconds inside the clip,
/// going over the seam `laps` times. A mark at `from` counts and one at `to` does not, so the next call
/// has it. With `ended`, a mark at `to` counts too.
pub fn Clip.marks_between(c: Clip, from: f32, to: f32, laps: u32, ended: bool, mut out: Vec<str>)
```

## `player.blood`: Playing motions, one after the other, with fades

```blood
/// How a new motion takes over from the old one.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Style {
    /// The new motion plays at once and the difference to the old one dies away. It keeps the velocity
    /// of every joint and samples one motion only.
    Inertial,
    /// Both motions play, and the weight moves from the old one to the new one.
    Cross,
}

/// How to start a motion. The defaults suit most changes.
@derive(Copy, Eq)
pub struct Play {
    /// Seconds until only the new motion shows. 0 cuts.
    pub fade: f32 = 0.2
    pub style: Style = Style.Inertial
    /// The part of the motion to start at, from 0 to 1.
    pub from: f32 = 0.0
    /// Starts at the part that the old motion is at, so a walk and a run keep their feet together.
    pub in_step: bool = false
    pub speed: f32 = 1.0
    /// Starts over when the motion plays already. Without it, playing the same motion again does
    /// nothing, so a game may call `play` every step.
    pub again: bool = false
}

/// Room to work in, for `Animator.advance_with` and `Player.advance_with`. It holds nothing that lasts
/// from one step to the next, so one is enough for all characters. The module's part has one.
pub struct Scratch {
    // private state
}

/// Room to work in.
pub fn Scratch.new() -> Scratch

/// Plays motions of one rig and holds the pose that shows. It needs no entity and no world.
pub struct Player {
    /// The pose that shows.
    pub pose: Pose = Pose {}
    /// How far the motion carried the character in the last step, seen from where it stood:
    /// `place = place.mul(player.travel)`.
    pub travel: Transform = Transform.IDENTITY
    /// Why the last thing it was asked to do was not done, and what to do about it. `None` when all is
    /// well. It stays until a motion starts that the rig has.
    pub problem: Option<str> = .None
    // private state
}

/// A player that plays nothing yet.
pub fn Player.new() -> Player

/// Plays `motion` from the next step on: `player.play(run, fade: 0.2)`.
pub fn Player.play(mut p: Player, motion: Motion, how: Play = Play {})

/// Steers the blend space that plays: the speed for a line, or the point for a plane.
pub fn Player.steer(mut p: Player, at: math.Vec2)

/// Sets how fast the newest motion plays. 1 is as made, and a negative speed plays backwards.
pub fn Player.set_speed(mut p: Player, speed: f32)

/// The newest motion.
pub fn Player.playing(p: Player) -> Option<Motion>

/// The part of the newest motion that shows, from 0 to 1.
pub fn Player.phase(p: Player) -> f32

/// Whether the newest motion plays once and is over.
pub fn Player.ended(p: Player) -> bool

/// Whether an older motion still shows through.
pub fn Player.fading(p: Player) -> bool

/// The names of the marks that were passed since the last call, such as footsteps. Only the newest
/// motion makes marks, and in a blend space only its heaviest clip.
pub fn Player.drain(mut p: Player) -> Vec<str>

/// `drain` for a game with many characters: it adds the marks to `out` and keeps the memory of both.
pub fn Player.drain_into(mut p: Player, mut out: Vec<str>)

/// Moves on by `dt` seconds. It writes `pose` and `travel` and collects marks. `rig` must be the same
/// one every time. When the rig does not have the motion that `play` asked for, the player goes on with
/// what it played before, and `Player.problem` says why.
pub fn Player.advance(mut p: Player, rig: Rig, dt: f32)

/// `advance` with room to work in that many players share. It gives the same poses, and with a thousand
/// characters it is faster, because less memory goes through the processor's cache.
pub fn Player.advance_with(mut p: Player, rig: Rig, dt: f32, mut w: Scratch)
```

## `graph.blood`: State machines as data

```blood
/// A way out of a state. The first way out that is open is taken.
pub struct Exit<S, Q> {
    pub to: S
    /// The questions that all have to be answered with yes. Without one the way is always open.
    pub when: Vec<Q> = []
    /// Waits until the state's motion is over. For a motion that plays once.
    pub at_end: bool = false
    /// Seconds until only the new state's motion shows.
    pub fade: f32 = 0.2
    pub style: Style = Style.Inertial
    /// Starts the new motion at the part that the old one is at.
    pub in_step: bool = false
}

/// One state: what it plays and how to leave it. A motion that is a blend space follows `Player.steer`, which
/// the game calls after `Graph.step`: `player.steer(math.Vec2.new(speed, 0.0))`.
pub struct State<S, Q> {
    pub id: S
    pub motion: Motion
    /// How fast the motion plays. For a speed that changes, call `Player.set_speed` after `Graph.step`.
    pub speed: f32 = 1.0
    pub exits: Vec<Exit<S, Q>> = []
}

/// A state machine as data. The first state is the one it starts in. Many characters share a graph.
pub struct Graph<S, Q> {
    pub states: Vec<State<S, Q>>
    /// Ways into a state from every other state, such as being hit. They are tried first.
    pub always: Vec<Exit<S, Q>> = []
}

/// One line for each state, and one for the ways from everywhere: `Move.Stand plays clip 0, to Move.Jump when
/// Ask.Jumps`.
pub fn Graph.lines<S: Copy + Eq + Show, Q: Copy + Show>(g: Graph<S, Q>) -> Vec<str>

/// Where one character is in a graph. It is a component: `sack.Store<anim.Machine<Move>>`.
@derive(Copy, Eq)
pub struct Machine<S> {
    /// The state. Set it to jump there without a condition.
    pub state: S
    /// Seconds since the state was entered.
    pub seconds: f32 = 0.0
    // private state
}

/// A machine that starts in `state`.
pub fn Machine.at<S: Copy>(state: S) -> Machine<S>

/// A machine that has been in `state` for `seconds`, to go on after a save. The state's motion is not
/// started again, because the saved player plays it already.
pub fn Machine.resume<S: Copy>(state: S, seconds: f32) -> Machine<S>

/// Takes at most one way out, and plays what the state plays. Call it before the player advances. `answer` says
/// yes or no to the questions of the state's ways out, and is asked only as far as it matters. It returns whether
/// the state changed. A state whose motion does not play starts it again, so a character cannot get stuck without
/// one.
pub fn Graph.step<S: Copy + Eq, Q: Copy>(g: Graph<S, Q>, mut m: Machine<S>, mut player: Player, dt: f32, answer: Q -> bool) -> bool

/// What is wrong with the graph: a state that is described twice, a way out to a state that is not
/// there, a motion that the rig does not have or that comes from another rig, a state that nothing leads to,
/// and a way out that never opens: behind one that is always open, back to the state itself, or at the end of a
/// motion that loops. Empty when all is well. Ask it in a test.
pub fn Graph.problems<S: Copy + Eq + Show, Q: Copy + Show>(g: Graph<S, Q>, rig: Rig) -> Vec<str>
```

## `matching.blood`: Choosing a clip by pose and the wanted path

```blood
/// The wanted position and facing at 0.2, 0.5 and 1 second ahead, in the character's coordinates.
/// Prefer `velocity` or `way`: both accept world coordinates and do the conversion themselves.
@derive(Copy)
pub struct Trajectory {
    pub positions: [math.Vec3; 3] = [math.Vec3.ZERO; 3]
    pub directions: [math.Vec3; 3] = [math.Vec3.Z; 3]
    // private state
}

/// A world-space stick request in metres a second. `follow` bends the predicted path from the current
/// velocity and turn towards this request, with a critically damped response of `response` seconds.
pub fn Trajectory.velocity(wanted: math.Vec3, place: sack.Transform3, response: f32 = 0.3) -> Trajectory

/// The next second of a navigation route. Pass the remaining `nav.Route.points`, starting at the next
/// corner, the actual character transform, and metres a second. The prediction stops at the last point.
/// No navigation package is needed by animation.
pub fn Trajectory.way(points: [math.Vec3], place: sack.Transform3, speed: f32) -> Trajectory

/// A shared, immutable search asset, baked once after loading the clips and registering two feet.
/// It contains no character state. A world snapshot checks its fingerprint rather than saving it again.
pub struct MotionSet {
    // private state
}

/// A set that is not loaded yet. `Matcher.follow` reports a problem until a baked set replaces it.
pub fn MotionSet.empty() -> MotionSet

/// Bakes hips, soles, velocities, contacts and the next second of root travel at 30 Hz, then builds an
/// exact bounding-box search. Give ordinary, non-additive clips of `rig`, including idle and stops.
/// The rig must have exactly two registered feet. Rebuild the set if the rig's clips or feet change.
pub fn MotionSet.build(rig: Rig, clips: [Motion]) -> MotionSet fails { Error }

/// How many baked poses the set can choose from.
pub fn MotionSet.len(s: MotionSet) -> u64

/// Bytes occupied by the sample and tree payloads, excluding vector headers, names and allocator slack.
pub fn MotionSet.bytes(s: MotionSet) -> u64

/// One character's motion selection. Add it beside `Animator`; call `follow` before the usual animate,
/// carry, stand and skin steps. All fields are saved. The inspector explains the last selection.
@derive(sack.Component)
pub struct Matcher {
    /// Seconds for the inertial transition. The existing player keeps joint velocity through it.
    pub fade: f32 = 0.2
    /// The chosen clip's name and time, and squared quantized pose/contact and path errors.
    pub clip: str = ""
    pub second: f32 = 0.0
    pub pose_distance: u64 = 0
    pub path_distance: u64 = 0
    /// Samples actually examined by the last search, and searches made so far.
    pub visited: u64 = 0
    pub searches: u64 = 0
    pub changed: bool = false
    pub problem: Option<str> = .None
    // private state
}

/// A selector for one character. For a crowd, `for_entity` also spreads the periodic searches.
pub fn Matcher.new() -> Matcher

/// Spreads the periodic searches of a crowd over six fixed steps, deterministically by entity index.
pub fn Matcher.for_entity(entity: sack.Id) -> Matcher

/// Chooses a clip and time for the requested world-space path. Call once per fixed update, then advance
/// the ordinary animator. Stops, starts and turns over 45 degrees search immediately. Other searches
/// are spread by `Matcher.for_entity`. Root travel and foot locking remain the animator's work.
pub fn Matcher.follow(mut m: Matcher, set: MotionSet, rig: Rig, mut a: Animator, request: Trajectory)
```

## `module.blood`: The component, the layers and the systems for a world

```blood
/// Everything this module stores. A game puts one in its world: `pub anim: anim.Part = anim.Part {}`.
@derive(sack.Part)
pub struct Part {
    pub rigs: Rigs = Rigs {}
    pub animator: sack.Store<Animator> = sack.Store.new()
    /// Room that `animate` works in.
    pub scratch: Scratch = Scratch {}
}

/// This module's systems.
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}

/// Names one rig of `Rigs`.
@derive(Copy, Eq, Show, sack.Dump)
pub struct RigId { pub index: u32 = 0 }

/// The rigs of a game. They are assets, so the state dump only counts them.
pub struct Rigs {
    // private state
}

/// Keeps a rig for as long as the game runs.
pub fn Rigs.add(mut r: Rigs, move rig: Rig) -> RigId

/// The rig that `id` names. It must come from `Rigs.add` of the same world. `Rigs.find` is for an id
/// that may be wrong.
pub fn Rigs.get(r: Rigs, id: RigId) -> view Rig

/// The rig that `id` names, or `None` when there is no such rig.
pub fn Rigs.find(r: Rigs, id: RigId) -> Option<view Rig> from

/// Why no rig has this id, or `None` when one does.
pub fn Rigs.problem(r: Rigs, id: RigId) -> Option<str>

/// A second motion on top of the first: over a part of the body, or added to all of it.
pub struct Layer {
    pub player: Player = Player {}
    /// The joints it takes. Empty for all of them.
    pub mask: Mask = Mask {}
    pub weight: f32 = 1.0
    // private state
}

/// A layer that plays nothing yet and takes the joints of `mask`, or the whole body.
pub fn Layer.new(move mask: Mask = Mask {}) -> Layer

/// Plays `motion` on the layer and lets the layer come in. A motion that plays once lets the layer go
/// out again at its end. An additive clip is added, and any other one takes over.
pub fn Layer.play(mut l: Layer, motion: Motion, how: Play = Play {})

/// Lets the layer go out over `fade` seconds.
pub fn Layer.stop(mut l: Layer, fade: f32 = 0.2)

/// Moves the layer on by `dt` seconds and puts it on `pose`.
pub fn Layer.advance(mut l: Layer, rig: Rig, mut pose: Pose, dt: f32)

/// `advance` with room to work in that many layers share.
pub fn Layer.advance_with(mut l: Layer, rig: Rig, mut pose: Pose, dt: f32, mut w: Scratch)

/// Animates an entity, in 2D or in 3D: `Animator { rig }`.
pub struct Animator {
    pub rig: RigId
    /// What the whole body plays, and how far it carried the character: `animator.player.travel`.
    pub player: Player = Player {}
    /// What plays on top, in order.
    pub layers: Vec<Layer> = []
    pub sway: Sway = Sway {}
    /// Where the feet stand, for `Animator.stand`.
    pub steps: Steps = Steps {}
    /// The pose with every layer. A game may change it before the matrices are made.
    pub pose: Pose = Pose {}
    /// Where every joint is in the model. A sword goes on `animator.model[HAND]`.
    pub model: Vec<Matrix> = []
    /// One matrix a joint, ready for a GPU buffer.
    pub skin: Vec<Matrix> = []
    /// Why the entity is not animated at all. `Animator.problem` asks this and everything below it.
    pub lost: Option<str> = .None
}

/// Why something that the animator was asked to do was not done, and what to do about it: a motion of
/// another rig, a joint that is not there, a pose that does not fit. `None` when all is well.
/// `anim.Part.problems` collects them for the whole world.
pub fn Animator.problem(a: Animator) -> Option<str>

/// What is wrong with the animators now, one line for each entity that has a problem, and at most 32. Empty in
/// a game without mistakes. The system `animate` passes them on to `cx.problems`, so the terminal and a test
/// show them without being asked.
pub fn Part.problems(p: Part) -> Vec<str>

/// Forgets what the animators were refused so far.
pub fn Part.clear_problems(mut p: Part)

/// Plays `motion` on the whole body from the next step on: `animator.play(run, fade: 0.2)`.
pub fn Animator.play(mut a: Animator, motion: Motion, how: Play = Play {})

/// The marks that the body and every layer passed since the last call, such as footsteps.
pub fn Animator.drain(mut a: Animator) -> Vec<str>

/// `drain` for a game with many characters: it adds the marks to `out` and keeps the memory of both.
pub fn Animator.drain_into(mut a: Animator, mut out: Vec<str>)

/// Moves on by `dt` seconds and writes `pose`. It needs no world.
pub fn Animator.advance(mut a: Animator, rig: Rig, dt: f32)

/// `advance` with room to work in that all animators share, as the system `animate` does it.
pub fn Animator.advance_with(mut a: Animator, rig: Rig, dt: f32, mut w: Scratch)

/// Keeps the feet where they stand. Call it after `advance` and after the character has moved, and before
/// `finish`. `place` is where the character is in the world. `ground` gives the height of the ground and
/// the way it faces under a point of the world: `a.stand(rig, place, time.dt) { at => ground_under(at) }`.
/// The rig needs `Rig.add_feet` once.
pub fn Animator.stand(mut a: Animator, rig: Rig, place: Transform, dt: f32, ground: math.Vec3 -> Ground)

/// Makes `model` and `skin` from `pose`.
pub fn Animator.finish(mut a: Animator, rig: Rig)

/// A number that differs when any joint or value of the pose does, for comparing two runs.
pub fn Pose.fingerprint(p: Pose) -> u64

/// Moves every animator on by one step and writes its pose.
pub fn animate(mut animator: sack.Store<Animator>, mut scratch: Scratch, rigs: Rigs, time: sack.Time, mut problems: sack.Problems)

/// Makes the matrices for drawing from every pose.
pub fn skin(mut animator: sack.Store<Animator>, rigs: Rigs)

/// Moves every 3D entity by the travel of its motion. A game with physics moves its body instead.
pub fn carry(mut cx: sack.Ctx, mut transform: sack.Store<sack.Transform3>, animator: sack.Store<Animator>)

/// Lets the loose bones of every 3D entity trail behind. Call it last before `skin`.
pub fn trail(mut cx: sack.Ctx, mut animator: sack.Store<Animator>, rigs: Rigs, transform: sack.Store<sack.Transform3>)
```

## `sprite.blood`: Sprite strips and sheets

```blood
/// A named run of frames on a sheet.
pub struct Strip {
    pub name: str
    /// The frames in the order they show. A frame may show more than once.
    pub frames: Vec<u32>
    /// Frames a second.
    pub rate: f32 = 12.0
    pub loops: bool = true
    /// Marks by their place in `frames`: `[(2, "step")]`.
    pub marks: Vec<(u32, str)> = []
}

/// A run of `count` frames that starts at `first`.
pub fn frames(first: u32, count: u32) -> Vec<u32>

/// The name of the value that holds the frame.
pub const FRAME: str = "frame"

/// A rig without joints that plays `strips`. Strip 0 is `Motion.Clip(0)`, and so on. Change strips with
/// `fade: 0.0`. A frame is never mixed, whatever the fade.
pub fn sprite_rig(strips: [Strip]) -> Rig fails { Error }

/// The clip that shows a strip. Add it to a rig that has the value `FRAME`, such as a 2D rig whose
/// face is a sprite.
pub fn strip_clip(s: Strip) -> ClipSource fails { Error }

/// The frame that `pose` shows. `slot` is where the rig has the value `FRAME`, which is 0 for a rig
/// from `sprite_rig`.
pub fn Pose.frame(p: Pose, slot: u64 = 0) -> u32

/// A sheet of equal cells. Frame 0 is at the top left, and frames go along a row first.
@derive(Copy, Eq, sack.Component)
pub struct Sheet {
    pub columns: u32 = 1
    pub rows: u32 = 1
}

/// The part of an image that one frame shows, from 0 to 1, with the origin at the top left.
@derive(Copy, Eq, Show)
pub struct Cell { pub left: f32, pub top: f32, pub right: f32, pub bottom: f32 }

/// Where `frame` is on the sheet.
pub fn Sheet.cell(s: Sheet, frame: u32) -> Cell
```

## `skeleton.blood`: Joints, the rest pose, matrices and masks

```blood
/// One joint, as a game describes it. The order of the joints is the order that vertices name them in,
/// and a parent may come after its child.
pub struct Joint {
    pub name: str
    /// The place of the parent in the list of joints. `None` for a root.
    pub parent: Option<u32> = .None
    /// Where the joint is when nothing moves it, seen from its parent.
    pub rest: Transform = Transform.IDENTITY
    /// From the model to this joint in the pose the mesh was made in. `None` takes the rest pose.
    pub inverse_bind: Option<Matrix> = .None
}

/// A number that clips animate beside the joints, such as how far a mouth is open.
pub struct Value {
    pub name: str
    /// What it is when no clip moves it.
    pub rest: f32 = 0.0
    /// True for a value that must not be mixed, such as the index of a sprite frame.
    pub whole: bool = false
}

/// The joints and the named values of a rig, checked and ready to pose. It never changes.
pub struct Skeleton {
    // private state
}

/// Checks `joints` and `values` and makes a skeleton of them.
pub fn Skeleton.build(joints: [Joint], values: [Value] = []) -> Skeleton fails { Error }

/// How many joints there are.
pub fn Skeleton.len(s: Skeleton) -> u64

/// The joint called `name`.
pub fn Skeleton.joint(s: Skeleton, name: str) -> Option<u32>

/// The place of the value called `name` in `Pose.values`.
pub fn Skeleton.value(s: Skeleton, name: str) -> Option<u64>

/// The name of joint `joint`, which is below `Skeleton.len`.
pub fn Skeleton.name(s: Skeleton, joint: u32) -> view str

/// The parent of `joint`, or `None` for a root and for a joint that the skeleton does not have.
pub fn Skeleton.parent(s: Skeleton, joint: u32) -> Option<u32>

/// The pose that nothing moves.
pub fn Skeleton.rest(s: Skeleton) -> view Pose

/// Whether `joint` is `ancestor` or hangs below it.
pub fn Skeleton.is_below(s: Skeleton, joint: u32, ancestor: u32) -> bool

/// Where every joint of `pose` is in the model. A pose with another number of joints, such as an empty
/// one, gives the rest pose, and `Skeleton.problem` says what is wrong with it.
pub fn Skeleton.to_model(s: Skeleton, pose: Pose, mut out: Vec<Matrix>)

/// The matrices that move the vertices of a mesh, one for each joint, from where the joints are in the
/// model. Copy them into a GPU buffer as they are. A `model` with another number of matrices than the
/// skeleton has joints gives matrices that move nothing.
pub fn Skeleton.to_skin(s: Skeleton, model: [Matrix], mut out: Vec<Matrix>)

/// Where one joint of `pose` is in the model, without working out the others. A joint that the skeleton
/// does not have, or a pose that does not fit it, gives the model's origin.
pub fn Skeleton.place(s: Skeleton, pose: Pose, joint: u32) -> Transform

/// Turns `joint` so that its rotation in the model becomes `rotation`.
pub fn Skeleton.face(s: Skeleton, mut pose: Pose, joint: u32, rotation: math.Quat)

/// How much of a layer each joint takes, from 0 to 1.
@derive(Eq, sack.Dump)
pub struct Mask {
    pub weights: Vec<f32> = []
    /// Why the mask takes no joint, and what to do about it. `None` when all is well.
    pub problem: Option<str> = .None
}

/// A mask that takes `joint` and everything below it. The weight grows over `soften` joints, so an
/// upper body does not bend at one joint only.
pub fn Skeleton.mask_below(s: Skeleton, joint: u32, soften: u32 = 0) -> Mask
```

## `pose.blood`: Transforms, matrices and poses

```blood
/// Why a clip, a skeleton or a rig cannot be built. The text names the part that is wrong.
@derive(Eq, Show)
pub struct Error { pub why: str }

/// The whole message.
pub fn Error.text(e: Error) -> str

/// Where a joint is, seen from its parent. A point is scaled first, then turned, then moved.
@derive(Copy, Eq, sack.Dump)
pub struct Transform {
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub rotation: math.Quat = math.Quat.IDENTITY
    pub scale: math.Vec3 = math.Vec3.ONE
}

pub const Transform.IDENTITY: Transform

/// A transform that only moves.
pub fn Transform.at(pos: math.Vec3) -> Transform

/// A transform for a 2D rig: moved to `pos` and turned by `radians`, anticlockwise.
pub fn Transform.flat(pos: math.Vec2, radians: f32) -> Transform

/// `child`, seen from the parent of `parent`. It is exact when `parent` scales every axis alike.
pub fn Transform.mul(parent: Transform, child: Transform) -> Transform

/// The transform that undoes `t`. It is exact when `t` scales every axis alike.
pub fn Transform.inverse(t: Transform) -> Transform

/// Where the point `p` of the child lands in the parent.
pub fn Transform.point(t: Transform, p: math.Vec3) -> math.Vec3

/// `a` at `weight` 0 and `b` at 1. The rotation takes the short way round.
pub fn Transform.blend(a: Transform, b: Transform, weight: f32) -> Transform

/// The transform as a matrix.
pub fn Transform.matrix(t: Transform) -> Matrix

/// The top three rows of a 4 by 4 matrix whose last row is `0 0 0 1`, in 48 bytes. A shader reads it
/// as three `vec4`s and moves a point with `dot(row, vec4(p, 1))`, so no layout rule can swap rows
/// and columns.
@derive(Copy, Eq)
pub struct Matrix {
    pub x: math.Vec4 = math.Vec4.X
    pub y: math.Vec4 = math.Vec4.Y
    pub z: math.Vec4 = math.Vec4.Z
}

pub const Matrix.IDENTITY: Matrix

/// `child` first, then `parent`.
pub fn Matrix.mul(parent: Matrix, child: Matrix) -> Matrix

/// Where the matrix takes the point `p`.
pub fn Matrix.point(m: Matrix, p: math.Vec3) -> math.Vec3

/// Where the matrix takes the direction `v`: turned and scaled, not moved.
pub fn Matrix.direction(m: Matrix, v: math.Vec3) -> math.Vec3

/// Where the matrix puts the origin. For a joint in the model, that is where the joint is.
pub fn Matrix.pos(m: Matrix) -> math.Vec3

/// The matrix as four columns, for glTF's inverse bind matrices and for a `mat4x4` in a shader.
pub fn Matrix.to_mat4(m: Matrix) -> math.Mat4

/// A matrix from four columns. The last row of `m` is taken to be `0 0 0 1`.
pub fn Matrix.from_mat4(m: math.Mat4) -> Matrix

/// The matrix that undoes `m`, or `None` when `m` flattens space.
pub fn Matrix.inverse(m: Matrix) -> Option<Matrix>

/// One moment of a rig: where every joint is, seen from its parent, and every named value.
@derive(Eq, sack.Dump)
pub struct Pose {
    pub joints: Vec<Transform> = []
    pub values: Vec<f32> = []
    /// Why the last function that should have changed this pose left it alone, and what to do about it.
    /// `None` when all is well. An `Animator` hands it on through `Animator.problem`.
    pub problem: Option<str> = .None
}

/// Makes `p` equal to `from` and keeps the memory `p` already has.
pub fn Pose.copy_from(mut p: Pose, from: Pose)
```

## `blend.blood`: Mixing poses, and blend spaces

```blood
/// Moves `pose` toward `other`: at `weight` 0 it stays, and at 1 it is `other`. Rotations take the short
/// way. A value that is `whole` is not mixed. It becomes `other`'s as soon as the weight is above 0.
pub fn Skeleton.blend(s: Skeleton, mut pose: Pose, other: Pose, weight: f32)

/// `blend`, with each joint's weight multiplied by its weight in `mask`. Values are left as they are.
/// An empty mask takes every joint.
pub fn Skeleton.blend_masked(s: Skeleton, mut pose: Pose, other: Pose, weight: f32, mask: Mask)

/// What has to be added to `reference` to get `pose`. Two poses of different shapes have no difference,
/// and `Pose.problem` of the empty result says so.
pub fn difference(pose: Pose, reference: Pose) -> Pose

/// Adds `extra`, made by `difference` or by an additive clip, on top of `pose`. An empty mask takes
/// every joint. A `whole` value is left as it is.
pub fn Skeleton.add(s: Skeleton, mut pose: Pose, extra: Pose, weight: f32, mask: Mask = Mask {})

/// How much of a clip a blend takes. The number is the clip's place in its rig.
@derive(Copy, Eq, Show)
pub struct Share { pub clip: u32, pub weight: f32 }

/// The shares of the clips on a line of numbers, such as speeds. `points` rise. Beyond the ends, the
/// nearest clip plays alone.
pub fn line_shares(points: [(f32, u32)], x: f32, mut out: Vec<Share>)

/// The shares of the clips around a point of a plane, such as a direction and speed of walking. At a
/// clip's own point it plays alone, the shares always add up to 1, and they change without a jump.
///
/// This is gradient band interpolation, from Rune Skovbo Johansen's thesis "Automated Semi-Procedural
/// Animation for Character Locomotion" (2009). It needs no triangles, so the points may lie anywhere.
pub fn plane_shares(points: [(math.Vec2, u32)], at: math.Vec2, mut out: Vec<Share>)
```

## `feet.blood`: Feet that stay where they stand

```blood
/// One foot of a rig, for `Rig.add_feet`.
pub struct Foot {
    /// The hip, the knee and the ankle.
    pub limb: Limb
    /// The mark of the clips at which the foot is on the ground, and the one at which it leaves.
    pub down: str
    pub up: str
    /// The joint that stays on the ground while the heel rises, such as the ball of the foot. `None`
    /// takes the ankle.
    pub toe: Option<u32> = .None
    /// The way the knee points, in the model. `None` keeps the bend that the clip has.
    pub knee: Option<math.Vec3> = .None
}

/// Says which joints of the rig are feet. `hips` is the joint that carries both legs. The rest pose must
/// stand on the ground, with the soles at height 0.
///
/// Add the clips first. A clip that has none of a foot's marks keeps that foot on the ground all the time,
/// which suits a clip that stands. Clips that are added later are covered too.
pub fn Rig.add_feet(mut r: Rig, hips: u32, feet: [Foot]) fails { Error }

/// The feet of one character: which of them stand, and where. One for each `Foot` of the rig.
@derive(Eq)
pub struct Steps {
    // private state
}

/// Feet that have not touched the ground yet.
pub fn Steps.new() -> Steps

/// Forgets where the feet stand. Call it when the character is moved to another place at once.
pub fn Steps.reset(mut st: Steps)

/// Whether foot `i` stands.
pub fn Steps.is_down(st: Steps, i: u64) -> bool

/// Where the sole of foot `i` is in the world, for dust and footprints.
pub fn Steps.sole(st: Steps, i: u64) -> Option<math.Vec3>

/// Moves the feet on by `dt` seconds and changes `pose` so that they stand. Call it after
/// `player.advance` and after the character has moved by `player.travel`.
///
/// `place` is where the character is in the world, with Y up. `ground` gives the height of the ground, in
/// the world, and the way it faces, under a point of the world. A ray cast from the game's physics answers
/// it. It is asked about 8 times a step for each foot in the air, and once for each foot that stands.
pub fn Steps.advance(mut st: Steps, rig: Rig, player: Player, mut pose: Pose, place: Transform, dt: f32, ground: math.Vec3 -> Ground)
```

## `gait.blood`: Finding the steps in a clip that has no marks

```blood
/// What `find_steps` found.
pub struct Gait {
    /// How fast the character goes over the ground while the clip plays, in units a second, in the model.
    /// Zero for a clip that stands, or that moves its root by itself.
    pub velocity: math.Vec3
    /// The marks of the feet, at the moments when they land and leave.
    pub marks: Vec<Mark>
}

/// Finds when each foot stands. A foot that stands is low and does not swing forward. The speed of the
/// character is how fast such a foot goes back, at the middle of all moments sorted by speed, because in
/// many clips the body goes faster and slower within a step. A foot that never leaves the ground gets no
/// marks, which `Rig.add_feet` takes as standing all the time.
///
/// It suits walks, runs, jumps and gestures on level ground. Look at the result for anything else, and
/// write the marks by hand where it is wrong.
pub fn find_steps(source: ClipSource, skeleton: Skeleton, feet: [Foot]) -> Gait fails { Error }

/// Gives a clip the marks and the speed that `find_steps` found, so it carries the character. `root` is
/// the joint that moves with the whole body, which is the top one of the skeleton. A clip that already
/// travels or stands keeps its movement and gets the marks only.
pub fn ClipSource.take_gait(mut c: ClipSource, gait: Gait, skeleton: Skeleton, root: u32) fails { Error }
```

## `ik.blood`: Reaching with a limb, looking, and planting feet

```blood
/// A limb of two bones, such as a thigh and a shin: the hip, the knee and the ankle.
@derive(Copy, Eq, Show)
pub struct Limb { pub upper: u32, pub lower: u32, pub end: u32 }

/// How a limb reaches.
@derive(Copy, Eq)
pub struct Reach {
    /// 0 leaves the pose alone, and 1 reaches the target.
    pub weight: f32 = 1.0
    /// The way the knee or the elbow points, in the model. `None` keeps the bend that the pose has.
    pub pole: Option<math.Vec3> = .None
    /// Slows the last part of the way to full stretch, in units, so a knee does not snap straight.
    pub soft: f32 = 0.0
    /// True keeps the foot or the hand turned as the pose has it. False lets it turn with the limb.
    pub keep_end: bool = true
}

/// Bends a limb so that its end is at `target`, or as near as the bones allow. It returns the distance
/// that is left at full weight. When the limb or the pose does not fit the skeleton, the pose stays as
/// it is, `Pose.problem` says why, and the distance is infinite.
pub fn Skeleton.reach(s: Skeleton, mut pose: Pose, limb: Limb, target: math.Vec3, how: Reach = Reach {}) -> f32

/// How a head or a body turns to look at something.
@derive(Copy, Eq)
pub struct Look {
    /// The way the last joint looks, in its own space.
    pub forward: math.Vec3 = math.Vec3.Z
    /// The farthest it turns away from where the pose looks, in radians.
    pub limit: f32 = 1.4
    pub weight: f32 = 1.0
}

/// Turns `joints` so that the last one looks at `target`. Each joint comes with its share of the turn
/// that is left, from the body up to the head: `[(CHEST, 0.2), (NECK, 0.4), (HEAD, 1.0)]`. With a share
/// of 1, the last joint looks exactly at the target, if the limit allows.
pub fn Skeleton.look(s: Skeleton, mut pose: Pose, joints: [(u32, f32)], target: math.Vec3, how: Look = Look {})

/// A leg that stands on the ground.
@derive(Copy, Eq)
pub struct Leg {
    pub limb: Limb
    /// The way the knee points, in the model.
    pub knee: math.Vec3 = math.Vec3.Z
}

/// The ground under one foot, in the model: how much higher it is than the ground the clips were made
/// on, and which way it faces. A ray cast from the game's physics finds it.
@derive(Copy, Eq)
pub struct Ground {
    pub height: f32 = 0.0
    pub normal: math.Vec3 = math.Vec3.Y
}

/// How feet are put on the ground.
@derive(Copy, Eq)
pub struct Plant {
    pub weight: f32 = 1.0
    /// The most the hips sink or rise, in units.
    pub hips_limit: f32 = 0.5
    /// The most a foot tilts with the ground, in radians.
    pub tilt_limit: f32 = 0.7
}

/// Puts the feet on uneven ground. The hips move with the lowest foot, so that its leg can reach, and
/// the other knees bend. Each foot keeps its height above its own ground and tilts with it.
/// `grounds` has one entry a leg.
pub fn Skeleton.plant(s: Skeleton, mut pose: Pose, hips: u32, legs: [Leg], grounds: [Ground], how: Plant = Plant {})

/// The ground under a character's feet, smoothed over time, so a foot does not jump at the edge of a
/// step. Give `Skeleton.plant` what `advance` returns.
pub struct Footing {
    /// How the feet follow the ground.
    pub how: motion.Spring = motion.Spring { duration: 0.25, bounce: 0.0 }
    // private state
}

/// Feet that have not touched the ground yet.
pub fn Footing.new() -> Footing

/// Moves on by `dt` seconds toward `grounds`. The first call starts there.
pub fn Footing.advance(mut f: Footing, grounds: [Ground], dt: f32) -> Vec<Ground>
```

## `chain.blood`: Reaching with a row of joints, and the limits of joints

```blood
/// How far one joint may turn away from its rest pose. Angles are in radians.
@derive(Copy, Eq)
pub enum Limit {
    /// Any way and any distance.
    Free,
    /// Any way, at most this far.
    Turn(f32),
    /// About one axis only, such as a knee or a door. The axis is in the joint's own space. `from` is
    /// 0 or below, and `to` is 0 or above.
    Hinge { axis: math.Vec3, from: f32, to: f32 },
    /// A ball joint, such as a shoulder: the bone swings at most `swing` away from its rest, and turns
    /// about itself by at most `twist`.
    Ball { swing: f32, twist: f32 },
}

/// A row of joints that bends as one, such as a tail, a tentacle or a spine.
pub struct Chain {
    /// From the first joint that turns to the tip. Each is the parent of the next. `skeleton.chain(first,
    /// tip)` finds them by name.
    pub joints: Vec<u32>
    /// By joint, the farthest it turns away from its rest pose, in radians. Empty for no limits.
    pub limits: Vec<f32> = []
    /// By joint, what kind of joint it is. Where this has an entry, it counts instead of the one in
    /// `limits`.
    pub kinds: Vec<Limit> = []
    /// Near enough, in units.
    pub tolerance: f32 = 0.000_5
    /// The most rounds it takes from one start. It stops sooner when the tip is near enough.
    pub rounds: u32 = 24
    /// How often a chain that is stuck may start over from another bend. Such a start can end in another
    /// shape than the step before, so a chain that follows a moving target smoothly may want 0.
    pub restarts: u32 = 12
}

/// How a chain did.
@derive(Copy, Eq, Show)
pub enum Outcome {
    /// The tip is at the target.
    Reached,
    /// The target is farther from the first joint than all bones in a row are long.
    TooFar,
    /// The target is so near to the first joint that the longest bone cannot fold back to it.
    TooNear,
    /// The bones are long enough, and no bend was found that the limits allow.
    Limited,
    /// The chain or the pose does not fit the skeleton. `Pose.problem` says why, and nothing changed.
    Refused,
}

/// Where a chain ended: how far the tip is from the target at full weight, in units, and why.
@derive(Copy, Eq, Show)
pub struct Reached { pub left: f32, pub outcome: Outcome }

/// Bends a chain so that its tip is at `target`, or as near as the bones and the limits allow. It
/// returns the distance that is left at full weight. `Skeleton.solve_chain` also says why there is any.
pub fn Skeleton.reach_chain(s: Skeleton, mut pose: Pose, chain: Chain, target: math.Vec3, weight: f32 = 1.0) -> f32

/// Bends a chain so that its tip is at `target`, and says whether it got there. When it cannot, the pose
/// is the nearest that was found.
pub fn Skeleton.solve_chain(s: Skeleton, mut pose: Pose, chain: Chain, target: math.Vec3, weight: f32 = 1.0) -> Reached

/// How far a joint of `pose` is turned beyond what `kind` allows, in radians. 0 when it is allowed.
/// `joint` is not the tip of its chain, and `next` is the joint after it.
pub fn Skeleton.beyond_limit(s: Skeleton, pose: Pose, joint: u32, next: u32, kind: Limit) -> f32
```

## `sway.blood`: Bones that trail behind

```blood
/// A row of bones that sways.
pub struct Strand {
    /// From the first joint that turns to the tip. Each is the parent of the next.
    pub joints: Vec<u32>
    /// How the bones come back to the pose. A longer duration trails more, and bounce swings.
    pub spring: motion.Spring = motion.Spring { duration: 0.45, bounce: 0.35 }
    /// The pull on the bones, in units a second squared, in the world.
    pub gravity: math.Vec3 = math.Vec3.ZERO
    /// The farthest a bone turns away from the pose, in radians.
    pub limit: f32 = 1.2
    /// How thick the bones are where they touch a ball.
    pub radius: f32 = 0.0
}

/// A ball on a joint that the bones do not go through, such as a head under hair.
@derive(Copy, Eq)
pub struct Ball {
    pub joint: u32
    pub at: math.Vec3 = math.Vec3.ZERO
    pub radius: f32
}

/// The swaying bones of one character and how they move.
pub struct Sway {
    pub strands: Vec<Strand> = []
    pub balls: Vec<Ball> = []
    // private state
}

/// Swaying bones, at rest until the first step.
pub fn Sway.new(move strands: Vec<Strand>, move balls: Vec<Ball> = []) -> Sway

/// Forgets the motion, so the bones start from the pose. Call it when the character is moved to another
/// place at once.
pub fn Sway.reset(mut w: Sway)

/// Moves the bones on by `dt` seconds and turns the joints of `pose`. `place` is where the character is
/// in the world. Call it after everything else has changed the pose.
///
/// The end of each bone is a weight on a spring between it and where the pose has it. The spring is
/// solved in closed form, so no step is too long for it. Then the end is put back at the length of the bone.
pub fn Sway.advance(mut w: Sway, s: Skeleton, mut pose: Pose, place: Transform, dt: f32)
```

## `skin.blood`: Skinning on the CPU

```blood
/// A vertex of a mesh and the four joints that move it. The weights add up to 1.
@derive(Copy, Eq)
pub struct Vertex {
    pub pos: math.Vec3
    pub normal: math.Vec3 = math.Vec3.Z
    pub joints: [u32; 4] = [0, 0, 0, 0]
    pub weights: [f32; 4] = [1.0, 0.0, 0.0, 0.0]
}

/// Moves `vertices` with the matrices from `Skeleton.to_skin`. The normals are right when each joint
/// scales every axis alike. A joint that `skin` does not have moves nothing, and `mesh_problem` finds it.
pub fn skin_mesh(vertices: [Vertex], skin: [Matrix], mut pos: Vec<math.Vec3>, mut normals: Vec<math.Vec3>)

/// The first vertex that names a joint which the skeleton does not have, or whose weights do not add up
/// to 1, in words. `None` when the mesh fits. Ask it once, when the mesh is loaded.
pub fn Skeleton.mesh_problem(s: Skeleton, vertices: [Vertex]) -> Option<str>

/// A point of a flat mesh and the four joints that move it.
@derive(Copy, Eq)
pub struct Vertex2 {
    pub pos: math.Vec2
    pub joints: [u32; 4] = [0, 0, 0, 0]
    pub weights: [f32; 4] = [1.0, 0.0, 0.0, 0.0]
}

/// Bends a flat mesh with a 2D rig. The rig's joints lie in the XY plane and turn about Z.
pub fn skin_mesh2(vertices: [Vertex2], skin: [Matrix], mut out: Vec<math.Vec2>)

/// A track that turns a joint of a 2D rig through `keys`, each a time and an angle in radians,
/// anticlockwise. On a linear track it turns as far as the angles say, also more than once around.
pub fn angle_track(joint: u32, keys: [(f32, f32)], curve: Curve = Curve.Linear) -> Track
```

## `travel.blood`: The movement that a clip gives the character

```blood
/// Whether the clip carries the character.
pub fn Clip.travels(c: Clip) -> bool

/// How fast the clip carries the character over the ground on average, in units a second. It is the
/// number for a clip on a line of speeds: `rig.add_line([(rig.speed(walk), walk), (rig.speed(run), run)])`.
pub fn Clip.speed(c: Clip) -> f32

/// How fast the clip `m` carries the character, in units a second. 0 for a blend space, and for a motion
/// that the rig does not have.
pub fn Rig.speed(r: Rig, m: Motion) -> f32

/// How far the clip carries the character while it plays from `from` to `to`, both seconds inside the
/// clip, going over the seam `laps` times. The step is seen from where the character stands at `from`:
/// add it with `place = place.mul(step)`.
pub fn Clip.travel_between(c: Clip, from: f32, to: f32, laps: u32) -> Transform
```

## `save.blood`: Saving an animator and bringing it back

```blood
/// Everything the animator is doing, as bytes: what plays, every fade, the layers with their masks, where
/// the feet stand, the loose bones and the poses. The rig is not in it, only its number, because a rig is
/// an asset. All numbers are little endian, so the bytes are the same on every machine.
pub fn Animator.save(a: Animator) -> Vec<u8>

/// Brings back what `Animator.save` wrote. Bytes that are cut off, changed or of another version are
/// refused, and never stop the program. A motion that the game's rigs no longer have is noticed at the
/// next step, by `Animator.problem`.
pub fn Animator.restore(bytes: [u8]) -> Animator fails { Error }
```

## `problems.blood`: Mix-ups in words, and joints by name

```blood
/// Why the skeleton cannot use `pose`, or `None` when it can.
pub fn Skeleton.problem(s: Skeleton, pose: Pose) -> Option<str>

/// Why `joint` is not a joint of the skeleton, or `None` when it is.
pub fn Skeleton.joint_problem(s: Skeleton, joint: u32) -> Option<str>

/// Why `limb` is not a limb of the skeleton, or `None` when it is one. The knee must hang below the hip,
/// and the ankle below the knee.
pub fn Skeleton.limb_problem(s: Skeleton, limb: Limb) -> Option<str>

/// Why `joints` are not a chain of the skeleton, or `None` when they are. Each must be the parent of the
/// next.
pub fn Skeleton.chain_problem(s: Skeleton, joints: [u32]) -> Option<str>

/// The limb whose joints have these names, checked.
pub fn Skeleton.limb(s: Skeleton, upper: str, lower: str, end: str) -> Limb fails { Error }

/// The joints from the one called `first` out to the one called `tip`, both included.
pub fn Skeleton.chain(s: Skeleton, first: str, tip: str) -> Vec<u32> fails { Error }

/// The joint called `name`. The refusal lists names that the skeleton does have.
pub fn Skeleton.named(s: Skeleton, name: str) -> u32 fails { Error }
```

## `tween.blood`: Tweens and springs for single values

```blood
/// A value of up to four numbers that a tween or a spring can move.
pub trait Lanes {
    fn to_lanes(x: Self) -> [f32; 4]
    fn from_lanes(a: [f32; 4]) -> Self
}

/// What a tween does at its end.
@derive(Copy, Eq, Show, sack.Dump, sack.Saved)
pub enum Repeat {
    Once,
    /// Jumps back to the start.
    Loop,
    /// Goes back the way it came.
    PingPong,
}

/// How a tween moves. The defaults suit something that arrives.
@derive(Copy)
pub struct Timing {
    pub ease: motion.Ease = motion.Ease.Bezier { x1: 0.16, y1: 1.0, x2: 0.30, y2: 1.0 }
    /// Seconds to wait before it starts.
    pub delay: f32 = 0.0
    pub repeat: Repeat = Repeat.Once
}

/// A value on its way from one place to another in a set time. Use a `Spring` when the target may
/// change on the way.
@derive(Copy)
pub struct Tween<T> {
    pub from: T
    pub to: T
    pub seconds: f32
    pub how: Timing
    // private state
}

/// A tween from `from` to `to`: `anim.tween(0.0, 1.0, 0.3)`.
pub fn tween<T: Copy + Lanes>(from: T, to: T, seconds: f32, how: Timing = Timing {}) -> Tween<T>

/// Moves on by `dt` seconds and returns the value.
pub fn Tween.advance<T: Copy + Lanes>(mut t: Tween<T>, dt: f32) -> T

/// The value now.
pub fn Tween.value<T: Copy + Lanes>(t: Tween<T>) -> T

/// Whether it has arrived. A tween that repeats never does.
pub fn Tween.done<T>(t: Tween<T>) -> bool

/// A value that follows a target like a weight on a spring. The target may change at any time, and
/// neither the value nor its speed jumps. The steps may have any length and give the same motion.
@derive(Copy)
pub struct Spring<T> {
    pub to: T
    /// `duration` is about the seconds it takes, and `bounce` above 0 overshoots. `motion.SNAP.enter`,
    /// `motion.POP.enter` and the other presets fit here.
    pub how: motion.Spring
    // private state
}

/// A spring at rest at `x`: `anim.spring(0.0, motion.SNAP.enter)`.
pub fn spring<T: Copy + Lanes>(x: T, how: motion.Spring) -> Spring<T>

/// Moves on by `dt` seconds toward `to` and returns the value.
pub fn Spring.advance<T: Copy + Lanes>(mut s: Spring<T>, dt: f32) -> T

/// The value now.
pub fn Spring.value<T: Lanes>(s: Spring<T>) -> T

/// How fast the value changes, a second.
pub fn Spring.speed<T: Lanes>(s: Spring<T>) -> T

/// Adds to the speed, for a hit or a recoil.
pub fn Spring.kick<T: Lanes>(mut s: Spring<T>, speed: T)

/// Puts the value and the target at `x`, at rest.
pub fn Spring.jump<T: Copy + Lanes>(mut s: Spring<T>, x: T)

/// Whether it is within `off` of the target in every number and slower than `off` a second.
pub fn Spring.settled<T: Lanes>(s: Spring<T>, off: f32 = 0.001) -> bool
```

## `inertia.blood`: The fade that keeps velocities

```blood
/// The difference between what was shown and what plays now, on its way to nothing.
@derive(Eq)
pub struct Inertia {
    // private state
}

/// No difference.
pub fn Inertia.new() -> Inertia

/// Starts to blend from what was shown to what plays now, over `seconds`.
///
/// `shown` is the last pose and `before` the one `gap` seconds earlier. `now` is the new motion at the
/// moment of `shown`, and `next` is the new motion `gap` seconds later. The four give the offset and its
/// speed, so neither the pose nor its velocity jumps.
pub fn Inertia.start(mut n: Inertia, shown: Pose, before: Pose, now: Pose, next: Pose, gap: f32, seconds: f32)

/// Whether there is still a difference to blend away.
pub fn Inertia.active(n: Inertia) -> bool

/// Moves on by `dt` seconds and adds what is left of the difference to `pose`. Values that are `whole`
/// in the skeleton are left as they are.
pub fn Inertia.apply(mut n: Inertia, s: Skeleton, mut pose: Pose, dt: f32)
```
