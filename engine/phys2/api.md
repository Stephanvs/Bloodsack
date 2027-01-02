# API of `phys2`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

2D rigid bodies for platformers, physics puzzles and games seen from above. The comment in [`package.blood`](package.blood) says how to begin. These are the 44 types and 150
functions of the package, in the namespace `phys2`.

| File | What it holds |
|---|---|
| `part` | Physics as a module of a game: components, storage and the systems that run it |
| `body` | What a game says about a body and its colliders |
| `bytes` | A space as bytes, and back |
| `hold` | Picking up, carrying, dropping and throwing dynamic things with the solver's bounded grab |
| `joint` | Joints: what ties two bodies together |
| `joint_break` | Joints break after a step, while their solver rows are no longer in use |
| `mover` | A character that a player steers |
| `pose` | Rotations, poses and boxes: the small geometry that everything else in `phys2` is written with |
| `problems` | What a space refuses, and what it says about it |
| `query` | Questions about a space: what a line meets, what a shape would meet, what is here and what is near |
| `shape` | Shapes, in the frame of the body that carries them |
| `solve` | One step: find pairs, touch, solve, move, and put what rests to sleep |
| `space` | The space that bodies live in: adding, removing, reading and writing them |
| `thickness` | Length inside solid colliders, including a line whose endpoints are inside them |
| `tiles` | Tile-map collision kept in the physics part, independent of the map's storage package |

## `part.blood`: Physics as a module of a game: components, storage and the systems that run it

```blood
/// Ground made of joined edges, for an entity with a `phys2.Body`. See `Space.add_chain`.
@derive(sack.Component)
pub struct Chain {
    /// In the entity's own frame. The surface faces left on the way from the first point to the last,
    /// so a floor listed from left to right faces up.
    pub points: Vec<math.Vec2>
    /// The last point joins the first.
    pub closed: bool = false
    /// More lines of the same ground, all of them closed. `Chain.around` fills it.
    pub rings: Vec<Vec<math.Vec2>> = []
    pub friction: f32 = 0.6
    pub bounce: f32 = 0.0
    pub layer: u32 = 1
    pub mask: u32 = 0xffff_ffff
}

/// Ground inside of closed lines, for a whole tile map in one entity. The solid side is on the right of each
/// line, as `worlds` gives them:
///
/// `Ground { transform, body: phys2.Body.fixed(), chain: phys2.Chain.around(map.outlines(0)) }`
///
/// It has no joints to catch on, and only its surface is there. What begins inside of the ground is not pushed
/// out, as it is by the boxes of `TileMap.boxes`.
pub fn Chain.around(lines: Vec<Vec<math.Vec2>>) -> Chain

/// More colliders for the body of an entity, beside its `phys2.Collider` or without one: a hammer of a
/// head and a handle, a ship with a sensor around it.
@derive(sack.Component)
pub struct Colliders { pub list: Vec<Collider> = [] }

/// Ties the bodies of two entities together. It can sit on either of them or on an entity of its own.
/// The joint goes when this component or either body goes.
/// After it breaks, changing this component or leaving it absent for a step and adding it again rearms it.
@derive(Copy, Eq, sack.Component)
pub struct Tie {
    pub a: sack.Id
    pub b: sack.Id
    pub joint: Joint
}

/// Two entities started or stopped touching in the last step.
@derive(Copy, sack.Saved)
pub struct Bump {
    pub phase: Phase
    pub a: sack.Id
    pub b: sack.Id
    /// One of the two is a sensor.
    pub sensor: bool
    /// Where, in the world. Zero for `Ended` and for a sensor.
    pub point: math.Vec2
    /// From `a` to `b`. Zero for `Ended` and for a sensor.
    pub normal: math.Vec2
    /// How fast they closed in.
    pub speed: f32
}

/// The other entity, when `e` is one of the two.
pub fn Bump.other(b: Bump, e: sack.Id) -> Option<sack.Id>

/// A tie that broke in the last step, naming the entity that has its `Tie` component.
@derive(Copy, sack.Saved)
pub struct Break { pub tie: sack.Id, pub a: sack.Id, pub b: sack.Id, pub force: f32 }

/// What touched, parted or broke in the last step. The next step replaces it.
@derive(sack.Saved)
pub struct Bumps {
    pub list: Vec<Bump> = []
    pub broken: Vec<Break> = []
}

/// Which entity has which body.
@derive(sack.Saved)
pub struct Owners {
    // private state
}

/// Everything this module stores. A game puts one in its world.
@derive(sack.Part)
pub struct Part {
    pub body: sack.Store<Body> = sack.Store.new()
    pub collider: sack.Store<Collider> = sack.Store.new()
    pub colliders: sack.Store<Colliders> = sack.Store.new()
    pub chain: sack.Store<Chain> = sack.Store.new()
    pub tie: sack.Store<Tie> = sack.Store.new()
    pub mover: sack.Store<Mover> = sack.Store.new()
    /// Gravity, the solver's settings, and every query.
    pub space: Space = Space {}
    /// What touched in the last step.
    pub bumps: Bumps = Bumps {}
    pub owners: Owners = Owners {}
}

/// The body of an entity in `Part.space`, for queries, kicks and forces. It exists after the first
/// step that saw the entity.
pub fn Part.body_of(p: Part, e: sack.Id) -> Option<BodyId>

/// The entity a body in `Part.space` belongs to.
pub fn Part.entity_of(p: Part, b: BodyId) -> Option<sack.Id>

/// The body of an entity.
pub fn Owners.body_of(o: Owners, e: sack.Id) -> Option<BodyId>

/// The entity a body belongs to, for a system that was handed the space and the owners. The stand-in of a
/// mover belongs to the mover's entity.
pub fn Owners.entity_of(o: Owners, s: Space, b: BodyId) -> Option<sack.Id>

/// Calls `f` with every entity whose surface is within `reach` of `at`, and its distance. See `Space.near`.
///
/// `owners.near(space, t.pos, 3.0, phys2.Filter { mask: FOES }) { e, distance => health.edit(e) { mut h => h.left += 1.0 } }`
pub fn Owners.near(o: Owners, s: Space, at: math.Vec2, reach: f32, filter: Filter = Filter {}, f: (sack.Id, f32) -> ())

/// The nearest entity within `reach` of `at` for which `ok` answers true, and its distance. Ask for a mark
/// by its store: `owners.nearest(space, t.pos, 20.0, phys2.Filter {}) { e => keeper.has(e) }`.
///
/// A layer in the filter is quicker than a store in `ok`, because a hidden body is not looked at.
pub fn Owners.nearest(o: Owners, s: Space, at: math.Vec2, reach: f32, filter: Filter = Filter {}, ok: sack.Id -> bool) -> Option<(sack.Id, f32)>

/// Runs this module's systems in order: the bodies, then the movers. A game calls it once from
/// `fixed_update`.
///
/// What the space refused goes to `cx.problems`, so the terminal and a test show it without being asked.
pub fn step(mut p: Part, mut transform: sack.Store<sack.Transform2>, mut cx: sack.Ctx)

/// `step` with seconds of the game's own: half of `cx.time.dt` for slow motion, 0 to hold the picture. To
/// slow everything but one, give the others `phys2.Body { time: 0.3 }` and leave the one alone.
pub fn step_for(mut p: Part, mut transform: sack.Store<sack.Transform2>, mut cx: sack.Ctx, seconds: f32)

/// Moves every body by one step and writes transforms and velocities back.
pub fn simulate(
    mut space: Space, mut owners: Owners, mut bumps: Bumps, mut transform: sack.Store<sack.Transform2>, mut body: sack.Store<Body>,
    collider: sack.Store<Collider>, colliders: sack.Store<Colliders>, chain: sack.Store<Chain>, tie: sack.Store<Tie>, seconds: f32,
)

/// Moves every character. It runs after the bodies, so a mover rides on what just moved.
pub fn walk(mut space: Space, mut owners: Owners, mut mover: sack.Store<Mover>, mut transform: sack.Store<sack.Transform2>, body: sack.Store<Body>, seconds: f32)
```

## `body.blood`: What a game says about a body and its colliders

```blood
/// What moves a body.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Kind {
    /// Gravity, contacts, joints and its own velocity.
    Dynamic
    /// Its own velocity only. It pushes dynamic bodies and nothing pushes it: a lift, a door. It turns about its
    /// own place, wherever its colliders sit, so a door with its hinge there has a collider beside it.
    Kinematic
    /// Nothing: the level.
    Fixed
}

/// A rigid body. In a world it stands beside a `sack.Transform2` and a `phys2.Collider`.
@derive(Copy, Eq, sack.Component)
pub struct Body {
    pub kind: Kind = Kind.Dynamic
    /// Units a second, of the centre of mass. The step writes it back, and a game may set it at any time.
    pub velocity: math.Vec2 = math.Vec2.ZERO
    /// Radians a second, anticlockwise. The step writes it back.
    pub spin: f32 = 0.0
    /// How strongly gravity pulls it: 0 floats, 1 falls as the space says.
    pub gravity: f32 = 1.0
    /// How fast it loses speed by itself, per second. A top-down game sets it to about 5.
    pub drag: f32 = 0.0
    /// How fast it loses spin by itself, per second.
    pub spin_drag: f32 = 0.0
    /// Its mass. `None` takes it from the colliders and their density.
    pub mass: Option<f32> = Option.None
    /// It never turns.
    pub upright: bool = false
    /// It is also kept from passing through other moving bodies, which costs more. Every body is kept
    /// from passing through fixed and kinematic ones.
    pub bullet: bool = false
    /// It may fall asleep when it rests.
    pub may_sleep: bool = true
    /// How fast time runs for it: 1 is normal, 0.25 is slow motion and 0 stands still. `velocity` stays
    /// its own, so a body at 0.25 with a velocity of 8 gets 2 units further in a second. Others feel it
    /// as heavier, by 1 over the square: 16 times at 0.25.
    pub time: f32 = 1.0
    /// Off, it is out of the space: nothing touches it, no query sees it, and it does not move. It keeps
    /// its place, its velocity and its joints for when it comes back.
    pub enabled: bool = true
}

/// A body that nothing moves.
pub fn Body.fixed() -> Body

/// A body that moves at `velocity` whatever it meets.
pub fn Body.kinematic(velocity: math.Vec2) -> Body

/// The outline of a body, what it is made of and what it meets. A body can carry several.
@derive(Copy, Eq, sack.Component)
pub struct Collider {
    pub shape: Shape
    /// Where the shape is on the body.
    pub at: Pose = Pose {}
    /// Mass per unit of area.
    pub density: f32 = 1.0
    /// 0 is ice. Two surfaces meet at the square root of the product.
    pub friction: f32 = 0.6
    /// 0 stops dead and 1 bounces back at full speed. The livelier of two surfaces counts.
    pub bounce: f32 = 0.0
    /// The layers it is on, one bit each.
    pub layer: u32 = 1
    /// The layers it meets. Two colliders meet when each one's mask holds a layer of the other.
    pub mask: u32 = 0xffff_ffff
    /// It pushes nothing and only reports what is inside it.
    pub sensor: bool = false
    /// Solid from above only, along the body's own up. For platforms to jump through. What is in it already goes on
    /// through it, and is never held inside.
    pub one_way: bool = false
}

/// A collider with this shape and everything else at its default.
pub fn Collider.of(shape: Shape) -> Collider

/// Everything within `radius` of the line from `a` to `b` on the body: an arm, a beam with round ends.
pub fn Collider.capsule_between(a: math.Vec2, b: math.Vec2, radius: f32) -> Collider

/// A collider that only reports.
pub fn Collider.sensor(shape: Shape) -> Collider

/// Which colliders a query sees.
@derive(Copy, Eq)
pub struct Filter {
    /// The layers the query is on, matched against each collider's mask.
    pub layer: u32 = 0xffff_ffff
    /// The layers it sees.
    pub mask: u32 = 0xffff_ffff
    /// It sees sensors too.
    pub sensors: bool = false
    /// It does not see this body, for a query that starts inside one.
    pub except: Option<BodyId> = Option.None
}

/// Names a body in a space. It goes stale when the body is removed, and never names a later one.
///
/// It belongs to the space that made it and to every copy of that space. Another space refuses it when
/// the two were filled differently, or were made with different numbers, see `Space.numbered`.
@derive(Copy, Eq, Show, Keep, std.Default, sack.Saved)
pub struct BodyId {
    // private state
}

/// Names a collider in a space. It lasts as long as the collider.
@derive(Copy, Eq, Show, Keep, std.Default, sack.Saved)
pub struct ColliderId {
    // private state
}

/// Names a joint in a space. It lasts as long as the joint.
@derive(Copy, Eq, Show, Keep, std.Default, sack.Saved)
pub struct JointId {
    // private state
}

/// How the solver works. The defaults suit bodies from a tenth of a unit to ten units.
@derive(Copy, Eq, Keep, std.Default)
pub struct Config {
    /// How many small steps one step is made of. More is stiffer and slower.
    pub substeps: u32 = 6
    /// The size of a metre in the game's units. A game that counts in pixels sets 50 or 100.
    pub unit: f32 = 1.0
    /// How stiff contacts are, in cycles a second. It is held to a quarter of the substep rate.
    ///
    /// Softer is calmer and stiffer stands taller. A crooked tower of 20 boxes buckles at 45 and stands
    /// at 60, and a wide pile shakes at 60 with 4 substeps and is still with 6 (measured). At 64 bodies sink
    /// an eighth less into each other than at 60, and the tower leans a third less.
    pub contact_hertz: f32 = 64.0
    /// The same for contacts with something that does not give way, held to half the substep rate.
    pub ground_hertz: f32 = 128.0
    /// How strongly contacts are damped, where 1 stops without swinging.
    pub contact_damping: f32 = 2.0
    /// The fastest that overlap is pushed out, in metres a second.
    pub push_out: f32 = 3.0
    /// How stiff joints are, in cycles a second. It is held to half the substep rate. A chain of hinges between two
    /// things that do not move, such as a bridge, is four times as stiff, while its gaps add up to less than half a
    /// hundredth of its length. A bridge that is too short for its banks gets softer, and keeps the gap that is missing.
    pub joint_hertz: f32 = 120.0
    pub joint_damping: f32 = 5.0
    /// How often a substep goes over the joints. More holds long chains and heavy loads better.
    pub joint_passes: u32 = 6
    /// Slower impacts than this do not bounce, in metres a second.
    pub bounce_above: f32 = 1.0
    /// Bodies slower than this may fall asleep, in metres a second.
    pub sleep_below: f32 = 0.05
    /// How long a group of touching bodies must rest before it sleeps, in seconds.
    pub sleep_after: f32 = 0.5
    pub sleeping: bool = true
    /// Keeps fast bodies from passing through thin ones.
    pub continuous: bool = true
}
```

## `bytes.blood`: A space as bytes, and back

```blood
/// Why bytes are not a space.
@derive(Eq)
pub struct BadBytes { pub why: str }

/// The whole message.
pub fn BadBytes.text(e: BadBytes) -> str

/// Bytes on their way back.
pub struct Source {
    // private state
}

/// The whole space as bytes. They are for the same version of the engine: another one refuses them and
/// says so.
pub fn Space.to_bytes(s: Space) -> Vec<u8>

/// The space that was written with `to_bytes`. It fails, and says why, for bytes of something else, of
/// another version, or with damage.
pub fn Space.from_bytes(bytes: [u8]) -> Space fails { BadBytes }

/// Writes and reads every field in the order in which the struct has them.
pub fn derive_keep(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `hold.blood`: Picking up, carrying, dropping and throwing dynamic things with the solver's bounded grab

```blood
/// Why a held thing was let go. `text` gives words for a test or a game's own message.
@derive(Copy, Eq, Show, sack.Saved)
pub enum Release { Dropped, Thrown, Gone, Unavailable, Stuck, NoJoint, Invalid }

/// A short explanation of a release.
pub fn Release.text(r: Release) -> str

/// One hand. Keep it in the world; the helper owns its fixed hook and grab and saves with the physics part.
@derive(sack.Saved)
pub struct Hold {
    /// Search distance from `from`, in world units, to the thing's surface.
    pub reach: f32 = 2.3
    /// The most force the hand can use, in newtons.
    pub strength: f32 = 1000.0
    /// A larger gap to the target counts as stuck, after `wait` seconds.
    pub distance: f32 = 0.75
    /// Seconds allowed beyond `distance` before releasing a stuck thing.
    pub wait: f32 = 0.5
    // private state
}

/// An empty hand. Set `strength` or its reach and release settings when the defaults do not fit the game.
pub fn Hold.new() -> Hold

/// The entity held now, or none. `update` notices when a body or its grab is gone.
pub fn Hold.held(h: Hold) -> Option<sack.Id>

/// The last release since this was asked, once. Picking something up clears an older release.
pub fn Hold.released(mut h: Hold) -> Option<Release>

/// Picks the nearest enabled dynamic thing in `candidates` for which `ok` accepts its component.
/// `from` is where to search from and `target` where the hand will carry it. Call while the hand is empty.
pub fn Hold.pick_nearest<C>(mut h: Hold, mut p: Part, from: math.Vec2, target: math.Vec2, candidates: sack.Store<C>, ok: C -> bool) -> Option<sack.Id>

/// Moves the grab target before physics. A gap above `distance` for `wait` seconds releases a stuck thing.
/// Missing, disabled or changed bodies, a lost grab and invalid hand data release at once.
pub fn Hold.update(mut h: Hold, mut p: Part, target: math.Vec2, time: sack.Time)

/// Lets go with gravity and motion intact. Removes the helper's hook as well as the grab.
pub fn Hold.drop(mut h: Hold, mut p: Part)

/// Lets go, then adds a world impulse in newton seconds. Existing motion stays.
pub fn Hold.throw(mut h: Hold, mut p: Part, impulse: math.Vec2)
```

## `joint.blood`: Joints: what ties two bodies together

```blood
/// What a joint allows.
@derive(Copy, Eq, Show, sack.Dump)
pub enum JointKind {
    /// Keeps two points `length` apart. A rod, or a spring, or a rope with a limit.
    Distance
    /// Pins two points together and lets the bodies turn. A hinge, a wheel without suspension.
    Hinge
    /// Lets the second body slide along a line of the first, without turning. A lift, a piston.
    Slider
    /// Holds the two bodies together.
    Weld
    /// Lets the second body spin freely and move along a line of the first. A car's wheel.
    Wheel
    /// Pulls a point of the second body to a place in the world, with bounded force.
    Grab
}

/// How far a joint may move: radians for a hinge, units for the others.
@derive(Copy, Eq, sack.Dump, Keep, std.Default)
pub struct Limit { pub lo: f32, pub hi: f32 }

/// Drives a joint at `speed` with at most `strength`: radians a second and torque for a hinge or a
/// wheel joint, units a second and force for the others.
@derive(Copy, Eq, sack.Dump, Keep, std.Default)
pub struct Motor { pub speed: f32, pub strength: f32 }

/// Makes a joint give. `hertz` is how often it swings in a second, and `damping` 1 stops it without
/// swinging.
@derive(Copy, Eq, sack.Dump, Keep, std.Default)
pub struct Spring { pub hertz: f32, pub damping: f32 }

/// A bounded motor that returns towards `at`, with the frequency and damping of a spring.
@derive(Copy, Eq, sack.Dump, Keep, std.Default)
pub struct Aim { pub at: f32, pub hertz: f32, pub damping: f32, pub strength: f32 }

/// A joint, before it is put between two bodies with `Space.join`. The anchors are in each body's own
/// frame.
@derive(Copy, Eq, sack.Dump, Keep, std.Default)
pub struct Joint {
    pub kind: JointKind
    pub anchor_a: math.Vec2 = math.Vec2.ZERO
    pub anchor_b: math.Vec2 = math.Vec2.ZERO
    /// The line of a slider or wheel joint, in the frame of the first body.
    pub axis: math.Vec2 = math.Vec2.X
    /// How the second body is turned against the first when the joint reads 0.
    pub rotation: f32 = 0.0
    pub length: f32 = 1.0
    pub limit: Option<Limit> = Option.None
    pub motor: Option<Motor> = Option.None
    pub aim: Option<Aim> = Option.None
    pub spring: Option<Spring> = Option.None
    /// Where a grab pulls to, in the world.
    pub target: math.Vec2 = math.Vec2.ZERO
    /// The most force a grab uses, and the most torque when `facing` is set.
    pub strength: f32 = 1000.0
    /// A grab's wished angle in the world. `None` lets the body turn freely.
    pub facing: Option<f32> = Option.None
    /// Breaks after a step whose peak point force exceeds this many newtons. `None` never breaks.
    pub break_force: Option<f32> = Option.None
    /// Whether the two bodies still collide with each other.
    pub collide: bool = false
}

/// A rod of `length` between two points.
pub fn Joint.distance(anchor_a: math.Vec2, anchor_b: math.Vec2, length: f32) -> Joint

/// A hinge that pins two points together.
pub fn Joint.hinge(anchor_a: math.Vec2 = math.Vec2.ZERO, anchor_b: math.Vec2 = math.Vec2.ZERO) -> Joint

/// A slide along `axis` of the first body.
pub fn Joint.slider(axis: math.Vec2, anchor_a: math.Vec2 = math.Vec2.ZERO, anchor_b: math.Vec2 = math.Vec2.ZERO) -> Joint

/// Glue.
pub fn Joint.weld(anchor_a: math.Vec2 = math.Vec2.ZERO, anchor_b: math.Vec2 = math.Vec2.ZERO) -> Joint

/// A wheel on a suspension along `axis` of the first body.
pub fn Joint.wheel(anchor_a: math.Vec2, anchor_b: math.Vec2, axis: math.Vec2, spring: Spring) -> Joint

/// Pulls `anchor_b` towards `target`, with at most `strength`. Set `facing` to hold a world angle too.
pub fn Joint.grab(anchor_b: math.Vec2, target: math.Vec2, strength: f32) -> Joint

/// The same joint that moves only between `lo` and `hi`.
pub fn Joint.limited(j: Joint, lo: f32, hi: f32) -> Joint

/// The same joint with a motor.
pub fn Joint.driven(j: Joint, speed: f32, strength: f32) -> Joint

/// Drives a hinge or slider towards `at`, using at most `strength` newton metres or newtons.
pub fn Joint.aimed(j: Joint, at: f32, hertz: f32, damping: f32, strength: f32) -> Joint

/// Lets a joint break when its point force exceeds `force` newtons. Pure torque does not count.
pub fn Joint.breaks(j: Joint, force: f32) -> Joint

/// The same joint with some give.
pub fn Joint.sprung(j: Joint, hertz: f32, damping: f32) -> Joint

/// Ties `b` to `a`. A grab does not use `a`, which can then be any body.
///
/// It ties nothing, the id names nothing, and `problems()` says why, when an id is stale, when both are the
/// same body, when neither can move, or when a number in `spec` is out of range.
pub fn Space.join(mut s: Space, a: BodyId, b: BodyId, spec: Joint) -> JointId

/// Ties `b` to `a` at the point `at` in the world, the way the two stand now. The anchors, the axis and the
/// rotation of `spec` are worked out: its `axis` is read as a direction in the world.
///
/// `space.join_at(lamp, post, at, phys2.Joint.hinge().limited(-0.5, 0.5))`
pub fn Space.join_at(mut s: Space, a: BodyId, b: BodyId, at: math.Vec2, spec: Joint) -> JointId

/// A hinge at the point `at` in the world, where both bodies are now.
pub fn Space.hinge(mut s: Space, a: BodyId, b: BodyId, at: math.Vec2) -> JointId

/// Lets `b` slide against `a` along `axis`, a direction in the world, from where both are now.
pub fn Space.slide(mut s: Space, a: BodyId, b: BodyId, at: math.Vec2, axis: math.Vec2) -> JointId

/// Holds two bodies together the way they stand now.
pub fn Space.glue(mut s: Space, a: BodyId, b: BodyId) -> JointId

/// Every joint there is, in the order of their places.
pub fn Space.joints(s: Space) -> Vec<JointId>

/// Whether `id` still names a joint. It ends when either body is removed.
pub fn Space.has_joint(s: Space, id: JointId) -> bool

/// Takes a joint out. Does nothing when it is already gone.
pub fn Space.unjoin(mut s: Space, id: JointId)

/// Changes a joint: `space.retune(id) { mut j => j.motor = .Some(phys2.Motor { speed: 3.0, strength: 50.0 }) }`.
pub fn Space.retune(mut s: Space, id: JointId, change: (mut Joint) -> ())

/// How far a joint has moved: the angle of a hinge, the distance along the line of a slider or a
/// wheel joint, the length of a distance joint. The angle counts whole turns, so a wheel that
/// went round twice reads 12.57. 0 when the joint is gone.
pub fn Space.joint_position(s: Space, id: JointId) -> f32

/// How far a joint is from where it should be, in units. 0 for a grab and for a spring.
pub fn Space.joint_error(s: Space, id: JointId) -> f32

/// How hard a joint held in the last step, as a point force. `.breaks(force)` checks substep peaks too.
pub fn Space.joint_load(s: Space, id: JointId) -> f32

/// How far a joint is outside its limit, in the units of `joint_position`. 0 without a limit.
pub fn Space.joint_beyond(s: Space, id: JointId) -> f32
```

## `joint_break.blood`: Joints break after a step, while their solver rows are no longer in use

```blood
/// A joint that broke in the last step. Its id no longer names a live joint.
@derive(Copy, Keep, std.Default)
pub struct Broken { pub joint: JointId, pub a: BodyId, pub b: BodyId, pub force: f32 }

/// Takes the broken joints of the last step once. The next step replaces this list too.
pub fn Space.take_broken(mut s: Space) -> Vec<Broken>
```

## `mover.blood`: A character that a player steers

```blood
/// A walking character. Set `velocity` and call `Space.walk` once after each step. The game also adds
/// gravity to `velocity` while the mover is not `grounded`, so it decides how a jump feels.
///
/// It stands upright and does not turn. What falls on it lands on it, sensors notice it, and other movers
/// walk into it. It pushes bodies with at most `strength`, and those who stand on them go along. Nothing pushes it while
/// it stands on solid ground. On something that gives way it is a body, and can be pushed off.
///
/// A game that puts it somewhere else, at a door or a checkpoint, also sets `grounded` to false and `stands_on` to
/// `None`. Else it arrives with the speed of the cart that it stood on.
///
/// Known limits: when somebody pushes a crate again and again with pauses, whoever stands on it slips back by up to
/// 20 centimetres.
@derive(Copy, sack.Component)
pub struct Mover {
    pub shape: Shape = Shape.capsule(height: 1.8, radius: 0.3)
    /// Where it wants to go, in units a second. The walk takes away what a wall or a floor stopped. On the ground
    /// it is the speed along the ground, up a hill as on the flat, and the walk leaves nothing upwards in it. So
    /// whatever a game puts upwards is a jump.
    pub velocity: math.Vec2 = math.Vec2.ZERO
    /// The steepest slope it can walk up and stand on, in radians.
    pub steepest: f32 = 0.87
    /// The highest step it climbs without a jump.
    pub step_up: f32 = 0.3
    /// How far it follows the ground down, so it does not hop off slopes and steps. Where nothing is below it
    /// that near, it runs off the edge at its speed and begins to fall from there.
    pub follow_down: f32 = 0.3
    /// The most force it puts on a dynamic body in its way.
    pub strength: f32 = 20.0
    /// Its mass. On what gives way it is what a box of this mass would be in its place: it bends a bridge, lands on a
    /// seesaw with this force, and a cart with a driver is slower to start and rolls further. `None` takes it from its
    /// outline, as if it had a density of 1. With 0 it weighs nothing. More than 100 times what is below it counts as that.
    pub mass: Option<f32> = Option.None
    pub layer: u32 = 1
    pub mask: u32 = 0xffff_ffff
    /// It falls through one-way platforms. Set it while the player holds down. A short press is enough, because
    /// it goes on through a platform that it is in.
    pub drop: bool = false
    /// Bodies, sensors and other movers see it. Off, it is a ghost that walks on the ground and weighs nothing.
    pub solid: bool = true
    /// Written by the walk: it stands on something it can walk on.
    pub grounded: bool = false
    /// Written by the walk: out of the ground it stands on, or zero.
    pub ground: math.Vec2 = math.Vec2.ZERO
    /// Written by the walk: out of the wall it ran into, or zero.
    pub wall: math.Vec2 = math.Vec2.ZERO
    /// Written by the walk: it hit its head.
    pub ceiling: bool = false
    /// Written by the walk: the body it stands on, which carries it along.
    pub stands_on: Option<BodyId> = Option.None
    /// Written by the walk: the kinematic body that others see in its place, while it is `solid`. Remove it
    /// from the space together with the mover. In a world that happens by itself.
    pub stand_in: Option<BodyId> = Option.None
}

/// A character with this outline.
pub fn Mover.of(shape: Shape) -> Mover

/// Moves a character that stands at `pos` by one step and answers where it is then. Up is against
/// gravity, or `+Y` when there is none.
///
/// It rides on what it stands on, slides along walls, climbs steps up to `step_up`, and pushes dynamic
/// bodies out of its way. A mover that rises, because the game made it jump, leaves the ground.
///
/// While it is `solid`, a kinematic body of the space stands where it stands, so that others see it.
pub fn Space.walk(mut s: Space, mut m: Mover, pos: math.Vec2, dt: f32) -> math.Vec2

/// Makes a mover lower or taller, with its feet where they are: 1.1 to crouch, 1.8 to stand up. Answers
/// where it is then. Without room above it nothing changes, and `m.shape` stays as it was.
///
/// `t.pos = space.set_height(mut m, t.pos, 1.1)`
pub fn Space.set_height(s: Space, mut m: Mover, pos: math.Vec2, height: f32) -> math.Vec2
```

## `pose.blood`: Rotations, poses and boxes: the small geometry that everything else in `phys2` is written with

```blood
/// A rotation, kept as its cosine and sine so that turning a vector needs no trigonometry.
@derive(Copy, Eq, Keep, std.Default, sack.Dump)
pub struct Rot {
    pub c: f32 = 1.0
    pub s: f32 = 0.0
}

/// No turn at all.
pub const Rot.IDENTITY: Rot = Rot { c: 1.0, s: 0.0 }

/// The rotation by `radians`, anticlockwise.
pub fn Rot.of(radians: f32) -> Rot

/// The angle in radians, from minus pi to pi.
pub fn Rot.angle(q: Rot) -> f32

/// Turns `v`.
pub fn Rot.turn(q: Rot, v: math.Vec2) -> math.Vec2

/// Turns `v` back.
pub fn Rot.turn_back(q: Rot, v: math.Vec2) -> math.Vec2

/// First `q`, then `then`.
pub fn Rot.and_then(q: Rot, then: Rot) -> Rot

/// The rotation that takes `from` to `to`.
pub fn Rot.between(from: Rot, to: Rot) -> Rot

/// Where something is and which way it faces.
@derive(Copy, Eq, Keep, std.Default, sack.Dump)
pub struct Pose {
    pub pos: math.Vec2 = math.Vec2.ZERO
    pub rotation: Rot = Rot.IDENTITY
}

/// A pose at `pos`, turned by `rotation` in radians.
pub fn Pose.at(pos: math.Vec2, rotation: f32 = 0.0) -> Pose

/// Takes a point from this pose's own frame to the world.
pub fn Pose.to_world(p: Pose, v: math.Vec2) -> math.Vec2

/// Takes a point from the world to this pose's own frame.
pub fn Pose.to_local(p: Pose, v: math.Vec2) -> math.Vec2

/// Turns a direction of this pose's own frame to the world, without moving it.
pub fn Pose.turn(p: Pose, v: math.Vec2) -> math.Vec2

/// Turns a direction of the world to this pose's own frame.
pub fn Pose.turn_back(p: Pose, v: math.Vec2) -> math.Vec2

/// A box with sides along the axes.
@derive(Copy, Eq, Keep, std.Default)
pub struct Bounds {
    pub min: math.Vec2 = math.Vec2.ZERO
    pub max: math.Vec2 = math.Vec2.ZERO
}

/// Whether two boxes share a point.
pub fn Bounds.overlaps(a: Bounds, b: Bounds) -> bool

/// Whether `inner` lies wholly inside.
pub fn Bounds.contains(a: Bounds, inner: Bounds) -> bool

/// The box with this middle and these half sizes.
pub fn Bounds.around(center: math.Vec2, half: math.Vec2) -> Bounds

/// The smallest box around both.
pub fn Bounds.join(a: Bounds, b: Bounds) -> Bounds

/// The box with every side moved out by `by`.
pub fn Bounds.grown(a: Bounds, by: f32) -> Bounds

/// The middle.
pub fn Bounds.center(a: Bounds) -> math.Vec2
```

## `problems.blood`: What a space refuses, and what it says about it

```blood
/// What the space refused so far, one line each, oldest first and at most 32. Empty in a game without
/// mistakes.
pub fn Space.problems(s: Space) -> Vec<str>

/// Forgets them, for a tool that has shown them.
pub fn Space.clear_problems(mut s: Space)

/// What the module refused so far, one line each: the problems of the space, and entities that lack a
/// component they need. Empty in a game without mistakes.
pub fn Part.problems(p: Part) -> Vec<str>

/// Forgets the problems of the module and of its space.
pub fn Part.clear_problems(mut p: Part)

/// Why `id` names no body of this space, and "" when it names one. A read with such an id answers zero,
/// so this is how to find out.
pub fn Space.explain(s: Space, id: BodyId) -> str

/// How a message names a body: `b3v1`, the place and how often it was used.
pub fn BodyId.label(id: BodyId) -> str
```

## `query.blood`: Questions about a space: what a line meets, what a shape would meet, what is here and what is near

```blood
/// What a ray or a moved shape met first.
@derive(Copy)
pub struct Hit {
    pub body: BodyId
    pub collider: ColliderId
    /// Where, in the world.
    pub point: math.Vec2
    /// Out of what was met, at length 1. Zero when a moved shape started deep inside.
    pub normal: math.Vec2
    /// How far along the way, from 0 to 1.
    pub fraction: f32
    /// The same in units.
    pub distance: f32
}

/// A collider that a query found.
@derive(Copy)
pub struct Found {
    pub body: BodyId
    pub collider: ColliderId
}

/// The surface nearest to a point.
@derive(Copy)
pub struct Close {
    pub body: BodyId
    pub collider: ColliderId
    /// The point on the surface. The asked point itself when that is inside.
    pub point: math.Vec2
    /// 0 inside.
    pub distance: f32
}

/// The first thing on the line between two points: what an eye sees, or a laser. It does not see what it
/// starts inside of, nor the back of a chain.
///
/// For something that flies through a step use `sweep`. A ray from where a shot was to where it is misses
/// what moved over the shot in the meantime, and what the shot is already inside of.
pub fn Space.ray(s: Space, from: math.Vec2, to: math.Vec2, filter: Filter = Filter {}) -> Option<Hit>

/// Everything on the line between two points, nearest first. Like `ray` it leaves out what the line starts
/// inside of, and it is not for shots: use `sweep`, which has both.
pub fn Space.ray_all(s: Space, from: math.Vec2, to: math.Vec2, filter: Filter = Filter {}) -> Vec<Hit>

/// The first thing `shape` meets on its way from the pose `from` to the place `to`, without turning. The
/// shape stops a hair before it, so the place it stops at is free.
pub fn Space.cast(s: Space, shape: Shape, from: Pose, to: math.Vec2, filter: Filter = Filter {}) -> Option<Hit>

/// Every collider that overlaps `shape` at `at`.
pub fn Space.overlap(s: Space, shape: Shape, at: Pose, filter: Filter = Filter {}) -> Vec<Found>

/// Every collider that holds the point, for picking with a pointer.
pub fn Space.at_point(s: Space, p: math.Vec2, filter: Filter = Filter {}) -> Vec<Found>

/// Every collider whose box meets `bounds`. Quick, and only as exact as a box.
pub fn Space.in_box(s: Space, bounds: Bounds, filter: Filter = Filter {}) -> Vec<Found>

/// The surface nearest to `p`, when one is within `reach`.
pub fn Space.closest(s: Space, p: math.Vec2, reach: f32, filter: Filter = Filter {}) -> Option<Close>

/// Something that a shot met on its way through a step.
@derive(Copy)
pub struct Strike {
    pub body: BodyId
    pub collider: ColliderId
    /// Where the shot was when it met it, in the world.
    pub point: math.Vec2
    /// Out of what was met, at length 1. Against the way of the shot when it began inside.
    pub normal: math.Vec2
    /// How far along the way, from 0 to 1. 0 when it began inside.
    pub fraction: f32
    /// The shot was already inside at the start of its way. A foe who touches the shooter is met so, and
    /// so is the shooter: leave them out with `Filter.except` or a mask.
    pub inside: bool
}

/// Everything that a shot meets on its way through one step, in the order in which it meets it. For
/// whatever flies: bullets, arrows, sparks.
///
/// Give the way of this step, from where the shot was to where it is going, and its size. Do it once in
/// every step, after `step`:
///
/// `for hit in space.sweep(from, from.add(velocity.scale(time.dt)), 0.1, phys2.Filter { mask: FOES }) { .. }`
///
/// Between the two places everything else moved too, and the sweep takes that into account. So a foe that
/// steps over a shot is hit wherever the steps fall, which a `ray` misses. What the shot begins inside of
/// comes first and is marked, which a `ray` leaves out. The back of a chain and of a one-way platform
/// lets it through.
pub fn Space.sweep(s: Space, from: math.Vec2, to: math.Vec2, radius: f32 = 0.0, filter: Filter = Filter {}) -> Vec<Strike>

/// A body near a place.
@derive(Copy)
pub struct Near {
    pub body: BodyId
    /// From the place to the surface of the body. 0 inside.
    pub distance: f32
    /// Where the body's centre is.
    pub center: math.Vec2
    /// The body's own number, see `Space.set_tag`.
    pub tag: u64
}

/// Calls `f` for every body whose surface is within `reach` of `at`, in no useful order. This is the quick
/// way to ask who is near: it makes no list, and a round body costs a few operations.
///
/// `space.near(at, 3.0, phys2.Filter { mask: FOES }) { n => heal(n.body) }`
///
/// A body with several colliders is met once for each that is near.
pub fn Space.near(s: Space, at: math.Vec2, reach: f32, filter: Filter = Filter {}, f: (Near) -> ())

/// The nearest body within `reach` of `at` for which `ok` answers true. It looks near `at` first and
/// stops when nothing nearer can come, so it stays quick in a crowd and with a long reach.
///
/// `space.nearest(at, 50.0, phys2.Filter { mask: FOES }) { b => !struck.contains(b) }`
pub fn Space.nearest(s: Space, at: math.Vec2, reach: f32, filter: Filter = Filter {}, ok: BodyId -> bool) -> Option<Near>
```

## `shape.blood`: Shapes, in the frame of the body that carries them

```blood
/// The outline of a collider. Build one with `Shape.circle`, `Shape.capsule`, `Shape.rect` or
/// `Shape.polygon`. For ground made of many joined edges see `Space.add_chain`.
@derive(Copy, Eq, std.Default, sack.Saved)
pub struct Shape {
    // private state
}

/// A circle around the body's origin.
pub fn Shape.circle(radius: f32) -> Shape

/// The whole size of a capsule, round ends included.
@derive(Copy, Eq)
pub struct CapsuleSize { pub height: f32, pub radius: f32 }

/// An upright capsule around the body's origin. A good character:
/// `Shape.capsule(height: 1.8, radius: 0.3)`.
pub fn Shape.capsule(size: CapsuleSize) -> Shape

/// A box around the body's origin with these whole sizes.
pub fn Shape.rect(width: f32, height: f32) -> Shape

/// The convex outline around `points`. It is `.None` when they enclose no area, or when the outline
/// needs more than `MAX_CORNERS` corners.
pub fn Shape.polygon(points: [math.Vec2]) -> Option<Shape>

/// The same shape with its corners rounded outwards by `radius`.
pub fn Shape.rounded(s: Shape, radius: f32) -> Shape

/// The box around this shape at `at`.
pub fn Shape.bounds(s: Shape, at: Pose) -> Bounds
```

## `solve.blood`: One step: find pairs, touch, solve, move, and put what rests to sleep

```blood
/// Moves everything on by `dt` seconds. Call it with the same `dt` every time, such as
/// `sack.Time.dt` in a fixed step. 0 moves nothing, and only the touches of the last step go. A negative
/// step, or one longer than a second, does nothing, and `problems()` says so.
pub fn Space.step(mut s: Space, dt: f32)
```

## `space.blood`: The space that bodies live in: adding, removing, reading and writing them

```blood
/// Whether two colliders started to touch or stopped.
@derive(Copy, Eq, Show, sack.Saved)
pub enum Phase { Began, Ended }

/// Two colliders started or stopped touching. Take them with `Space.take_touches` after a step.
@derive(Copy, Keep, std.Default)
pub struct Touch {
    pub phase: Phase
    pub a: BodyId
    pub b: BodyId
    pub collider_a: ColliderId
    pub collider_b: ColliderId
    /// One of the two is a sensor.
    pub sensor: bool
    /// Where, in the world. Zero for `Ended` and for a sensor.
    pub point: math.Vec2 = math.Vec2.ZERO
    /// From `a` to `b`. Zero for `Ended` and for a sensor.
    pub normal: math.Vec2 = math.Vec2.ZERO
    /// How fast they closed in, for the volume of a sound.
    pub speed: f32 = 0.0
}

/// One body pushing on another right now.
@derive(Copy)
pub struct Push {
    pub other: BodyId
    pub point: math.Vec2
    /// Towards the body that was asked about.
    pub normal: math.Vec2
    /// What it gives in a step at the rate of the last substep, as mass times speed. For a body at rest that
    /// is its weight times the seconds of the step. 0 when the two only stand close. `Touch.speed` tells how
    /// hard a blow was.
    pub impulse: f32
}

/// Bodies, their colliders and joints, and all that the solver remembers about them.
@derive(Keep)
pub struct Space {
    /// Units a second, each second.
    pub gravity: math.Vec2 = math.Vec2 { x: 0.0, y: -10.0 }
    pub config: Config = Config {}
    // Optional waiting state follows the old fields, keeping ordinary solver offsets unchanged.
    // private state
}

/// An empty space. `phys2.Space.new()` has gravity of 10 downwards.
pub fn Space.new() -> Space

/// An empty space without gravity, for a game seen from above.
pub fn Space.top_down() -> Space

/// An empty space beside another one, such as a preview beside the level. Give each its own number, 1 to
/// 255, and neither takes an id of the other, even when both hold the same things.
pub fn Space.numbered(number: u8) -> Space

/// How many bodies there are.
pub fn Space.len(s: Space) -> u64

/// Every body, in the order of their places. A new body can take the place of one that is gone.
pub fn Space.bodies(s: Space) -> Vec<BodyId>

/// How many bodies the next step works on.
pub fn Space.awake_len(s: Space) -> u64

/// What a space holds and what the last step looked at, for tools and for tests of a budget.
@derive(Copy)
pub struct Counts {
    pub bodies: u64
    pub awake: u64
    pub colliders: u64
    /// Pairs whose boxes overlap.
    pub contacts: u64
    pub joints: u64
    /// How many neighbours the last step looked at to find new pairs. It grows with the bodies that move,
    /// and not with their square.
    pub asked: u64
    /// The memory that all rows need, in bytes. Plan with 700 for a body with one collider and 200 for
    /// a contact.
    pub bytes: u64
}

/// Counts what a space holds.
pub fn Space.counts(s: Space) -> Counts

/// How many pairs of colliders touch, sleeping ones too.
pub fn Space.touching_len(s: Space) -> u64

/// Adds a body at `at`. Give it an outline with `attach`.
///
/// When a number in `body` or `at` is not one, nothing is added, the id names nobody, and `problems()` says
/// why.
pub fn Space.add(mut s: Space, body: Body, at: Pose) -> BodyId

/// Gives a body an outline. Its mass follows from all it carries.
///
/// A shape that encloses nothing, or a density, friction or bounce out of range, is refused. The body
/// then stays as it was, the id names nothing, and `problems()` says why.
pub fn Space.attach(mut s: Space, body: BodyId, c: Collider) -> ColliderId

/// Adds a body with one collider. The common case. When either is refused, no body is made.
pub fn Space.put(mut s: Space, body: Body, c: Collider, at: Pose) -> BodyId

/// Gives a body a line of joined edges, for ground. The surface faces left on the way from the first
/// point to the last, so a floor listed from left to right faces up. Things slide over the joints
/// without catching, and pass through from behind. With `closed` the last point joins the first.
/// `like` says what it is made of, and its shape is not used.
///
/// Two points in the same place are taken as one.
pub fn Space.add_chain(mut s: Space, body: BodyId, points: [math.Vec2], closed: bool, like: Collider)

/// Whether `id` still names a body. A disabled one counts.
pub fn Space.has(s: Space, id: BodyId) -> bool

/// Whether `id` still names a collider.
pub fn Space.has_collider(s: Space, id: ColliderId) -> bool

/// The colliders of a body, the last attached first.
pub fn Space.colliders_of(s: Space, id: BodyId) -> Vec<ColliderId>

/// What a collider is made of now.
pub fn Space.collider(s: Space, id: ColliderId) -> Option<Collider>

/// Makes a collider into another one in place: a player who ducks, a door that turns to ice. What goes on
/// touching goes on without a new `Began`. Turning a sensor into something solid, or back, ends its
/// touches and begins them again.
pub fn Space.change_collider(mut s: Space, id: ColliderId, c: Collider)

/// Takes one collider off its body. Does nothing when it is already gone.
pub fn Space.detach(mut s: Space, id: ColliderId)

/// Takes a body out, with its colliders, contacts and joints. What it touched wakes up. Does nothing
/// when it is already gone. An id of another space is a mistake, see `problems()`.
pub fn Space.remove(mut s: Space, id: BodyId)

/// Takes a body out of the space for a while, or brings it back: a level of a tower that is not on the
/// screen, a pickup that comes back. See `Body.enabled`.
pub fn Space.set_enabled(mut s: Space, id: BodyId, on: bool)

/// Whether a body is in the space and not disabled.
pub fn Space.enabled(s: Space, id: BodyId) -> bool

/// Lets time run slower or faster for one body. See `Body.time`.
pub fn Space.set_time(mut s: Space, id: BodyId, share: f32)

/// How fast time runs for a body. 0 when the id names nobody.
pub fn Space.time_of(s: Space, id: BodyId) -> f32

/// Makes a body into another one in place: its kind, its velocity and all else that `Body` says. It keeps
/// its id, its place, its colliders and its joints.
pub fn Space.change(mut s: Space, id: BodyId, body: Body)

/// Where a body is. Reads with an id that names nobody answer zero, here and below, and `explain(id)`
/// says why.
pub fn Space.pose(s: Space, id: BodyId) -> Pose

/// Where a body's centre of mass is. A kinematic or fixed body has its own place for it.
pub fn Space.center(s: Space, id: BodyId) -> math.Vec2

/// How fast a body's centre of mass moves, in its own time.
pub fn Space.velocity(s: Space, id: BodyId) -> math.Vec2

/// How fast a body turns, in radians a second of its own time.
pub fn Space.spin(s: Space, id: BodyId) -> f32

/// How fast the point `at` in the world moves when it is fixed to the body.
pub fn Space.velocity_at(s: Space, id: BodyId, at: math.Vec2) -> math.Vec2

/// The mass of a dynamic body. 0 for the other kinds.
pub fn Space.mass(s: Space, id: BodyId) -> f32

/// How hard a dynamic body is to turn. 0 for the other kinds.
pub fn Space.inertia(s: Space, id: BodyId) -> f32

/// Whether a body is asleep. It wakes when something touches it or changes it. A disabled body does not
/// count as asleep.
pub fn Space.asleep(s: Space, id: BodyId) -> bool

/// A number of the game's own on a body, such as an index below 2^32. 0 at first. In a world the module
/// keeps the entity here.
pub fn Space.tag(s: Space, id: BodyId) -> u64

/// Gives a body a number of the game's own.
pub fn Space.set_tag(mut s: Space, id: BodyId, tag: u64)

/// Sets how fast a body moves and wakes it. A fixed body stays where it is.
pub fn Space.set_velocity(mut s: Space, id: BodyId, v: math.Vec2)

/// Sets how fast a body turns and wakes it.
pub fn Space.set_spin(mut s: Space, id: BodyId, w: f32)

/// Puts a body somewhere else at once. It does not sweep the way between, so it can land inside
/// something, which then pushes it out. To move a lift, set its velocity instead: then it carries what
/// stands on it.
pub fn Space.teleport(mut s: Space, id: BodyId, to: Pose)

/// Moves a kinematic body so that it is at `to` after `seconds`, and carries what stands on it: a lift that
/// follows a path of the game's own. Call it before every step. A body with another kind gets the speed too.
pub fn Space.drive_to(mut s: Space, id: BodyId, to: Pose, seconds: f32)

/// Pushes on a body at its centre of mass during the next step, in mass times units a second each
/// second. Call it before every step for a steady push.
pub fn Space.add_force(mut s: Space, id: BodyId, force: math.Vec2)

/// `add_force` at a point in the world, so that it turns the body too.
pub fn Space.add_force_at(mut s: Space, id: BodyId, force: math.Vec2, at: math.Vec2)

/// Turns a body during the next step.
pub fn Space.add_torque(mut s: Space, id: BodyId, torque: f32)

/// Changes a body's velocity at once by `impulse` over its mass: a jump, a blow.
pub fn Space.kick(mut s: Space, id: BodyId, impulse: math.Vec2)

/// `kick` at a point in the world, so that it turns the body too.
pub fn Space.kick_at(mut s: Space, id: BodyId, impulse: math.Vec2, at: math.Vec2)

/// Wakes a body and all that it sleeps with.
pub fn Space.wake(mut s: Space, id: BodyId)

/// What pushes on a body now.
pub fn Space.pushes(s: Space, id: BodyId) -> Vec<Push>

/// The deepest overlap of any two bodies as the last step found it, in units. 0 when nothing overlaps.
/// A measure of how well the solver keeps up.
pub fn Space.deepest(s: Space) -> f32

/// Whether something holds the body up: a push that points at most `steepest` radians away from `up`.
pub fn Space.stands(s: Space, id: BodyId, up: math.Vec2, steepest: f32) -> bool

/// The touches that began or ended since the last step began, oldest first, to look at. Several systems
/// can read them, and the next step replaces them.
pub fn Space.touches(s: Space) -> [Touch]

/// The other body, when `id` is one of the two.
pub fn Touch.other(t: Touch, id: BodyId) -> Option<BodyId>

/// Takes the touches out, so that nobody handles one twice. The next step drops the ones nobody took.
pub fn Space.take_touches(mut s: Space) -> Vec<Touch>

/// A number that depends on every bit of the state of every body. Two runs that agree give the same
/// one.
pub fn Space.digest(s: Space) -> u64
```

## `thickness.blood`: Length inside solid colliders, including a line whose endpoints are inside them

```blood
/// Metres of solid matter on the segment. Overlapping colliders count once and air gaps count zero.
/// Includes endpoints inside circles, capsules and convex polygons. Chain edges have no solid thickness.
/// The usual layer, sensor and excluded-body filter applies. A zero-length or non-finite segment returns zero.
pub fn Space.thickness(s: Space, from: math.Vec2, to: math.Vec2, filter: Filter = Filter {}) -> f32
```

## `tiles.blood`: Tile-map collision kept in the physics part, independent of the map's storage package

```blood
/// Which map layer supplies collision, and the duration to reserve for a stream. Use the same seconds as step.
/// Tile one-way flags remain on their individual edges.
@derive(Copy)
pub struct TileOptions { pub layer: u64 = 0, pub seconds: f32 = sack.TICK }

/// Keeps loaded tiles solid before step, with their own Transform2 and real neighbours across chunk ends.
/// Only changed chunks rebuild. An unchanged ordinary-map call allocates nothing and changes no physics state.
/// A stream pins swept bodies and movers; waiting pages hold whole contact/joint groups before solving.
/// Removing an ordinary map, its transform or a chunk removes its collision and wakes what it held.
/// A stream with a missing transform retains its collision and holds bodies with a named problem.
/// A map with an author's own Chain keeps that chain instead. No Body or Chain component is needed otherwise.
/// The same call may refresh a stopped picture without advancing a physics step.
pub fn Part.stand_on_tiles<G: sack.TileGround + std.Storable>(mut p: Part, mut maps: sack.Store<G>, transform: sack.Store<sack.Transform2>, how: TileOptions = TileOptions {})
```
